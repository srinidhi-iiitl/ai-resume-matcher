from typing import Optional

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.core.errors import NotFoundError, ResAiError
from app.core.rate_limit import check_rate_limit
from app.db.models import AnalysisRecord, CoverLetterRecord, User
from app.db.session import get_db
from app.schemas.api import ChatAssistantRequest, CoverLetterRequest, OptimizeRequest
from app.services.ai_assistant import generate_resume_improvements
from app.services.chat_assistant import answer_resume_chat
from app.services.cover_letter import generate_cover_letter
from app.services.jd_analyzer import analyze_job_description
from app.services.resume_parser import parse_resume_text
from app.services.skill_extractor import analyze_skill_gap_detailed

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


def _resolve_context(db: Session, user: Optional[User], analysis_id: Optional[str], resume_text: Optional[str], jd_text: Optional[str]):
    analysis_rec: Optional[AnalysisRecord] = None
    if analysis_id:
        analysis_rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == analysis_id).first()
        if not analysis_rec:
            raise NotFoundError("Analysis record not found.")
        if analysis_rec.user_id and (not user or analysis_rec.user_id != user.id):
            raise NotFoundError("Analysis record not found.")
        parsed = analysis_rec.resume.parsed_json if analysis_rec.resume else parse_resume_text(resume_text or "").to_dict()
        jd = analysis_rec.jd_text
        jd_analysis = analysis_rec.result_json.get("jd_analysis", analyze_job_description(jd, parsed))
        skill_gap = analysis_rec.result_json.get("skill_gap", analyze_skill_gap_detailed(parsed.get("raw_text", ""), jd))
        return analysis_rec, parsed, jd, jd_analysis, skill_gap

    if not resume_text or not jd_text:
        raise ResAiError("Provide either analysis_id or both resume_text and job_description.", status_code=400)
    parsed = parse_resume_text(resume_text).to_dict()
    jd_analysis = analyze_job_description(jd_text, parsed)
    skill_gap = analyze_skill_gap_detailed(parsed.get("raw_text", ""), jd_text, parsed.get("sections_raw"))
    return None, parsed, jd_text, jd_analysis, skill_gap


@router.post("/optimize")
def optimize_resume(
    payload: OptimizeRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    check_rate_limit(request, bucket="ai", limit_override=20)
    analysis_rec, parsed, jd, jd_analysis, skill_gap = _resolve_context(
        db, user, payload.analysis_id, payload.resume_text, payload.job_description
    )
    consent = bool(user.ai_consent) if user is not None else bool(payload.ai_consent)
    feedback = generate_resume_improvements(
        resume_parsed=parsed,
        jd_text=jd,
        jd_analysis=jd_analysis,
        skill_gap=skill_gap,
        use_gemini=payload.use_gemini,
        ai_consent=consent,
    )
    if analysis_rec is not None:
        analysis_rec.ai_feedback_json = feedback
        db.add(analysis_rec)
        db.commit()
    return feedback


@router.post("/cover-letter")
def create_cover_letter(
    payload: CoverLetterRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    check_rate_limit(request, bucket="ai", limit_override=20)
    analysis_rec, parsed, jd, jd_analysis, skill_gap = _resolve_context(
        db, user, payload.analysis_id, payload.resume_text, payload.job_description
    )
    consent = bool(user.ai_consent) if user is not None else bool(payload.ai_consent)
    result = generate_cover_letter(
        resume_parsed=parsed,
        jd_text=jd,
        jd_analysis=jd_analysis,
        skill_gap=skill_gap,
        company_name=payload.company_name,
        job_role=payload.job_role,
        tone=payload.tone,
        additional_notes=payload.additional_notes,
        use_gemini=payload.use_gemini,
        ai_consent=consent,
    )
    rec = CoverLetterRecord(
        user_id=user.id if user else None,
        analysis_id=analysis_rec.id if analysis_rec else None,
        company_name=payload.company_name[:160],
        job_role=payload.job_role[:160],
        tone=result["tone"],
        content=result["cover_letter"],
        mode=result["mode"],
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    result["id"] = rec.id
    return result


@router.get("/cover-letters")
def list_cover_letters(
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    if not user:
        return {"cover_letters": []}
    q = db.query(CoverLetterRecord).filter(CoverLetterRecord.user_id == user.id)
    rows = q.order_by(CoverLetterRecord.created_at.desc()).limit(25).all()
    return {
        "cover_letters": [
            {
                "id": r.id,
                "company_name": r.company_name,
                "job_role": r.job_role,
                "tone": r.tone,
                "mode": r.mode,
                "content": r.content,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


@router.post("/chat")
def resume_chat(
    payload: ChatAssistantRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    check_rate_limit(request, bucket="ai", limit_override=30)
    rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == payload.analysis_id).first()
    if not rec:
        raise NotFoundError("Analysis record not found.")
    if rec.user_id and (not user or rec.user_id != user.id):
        raise NotFoundError("Analysis record not found.")

    parsed = rec.resume.parsed_json if rec.resume else {}
    consent = bool(user.ai_consent) if user is not None else bool(payload.ai_consent)
    return answer_resume_chat(
        question=payload.question,
        parsed_resume=parsed,
        match_result=rec.result_json,
        quality_result=rec.quality_json,
        use_gemini=payload.use_gemini,
        ai_consent=consent,
    )
