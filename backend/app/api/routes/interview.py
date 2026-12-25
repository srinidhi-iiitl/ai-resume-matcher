from typing import Optional

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.core.errors import NotFoundError, ResAiError
from app.core.rate_limit import check_rate_limit
from app.db.models import AnalysisRecord, InterviewSession, User
from app.db.session import get_db
from app.schemas.api import InterviewEvaluateRequest, InterviewGenerateRequest
from app.services.interview_service import evaluate_interview_answer, generate_interview_questions
from app.services.jd_analyzer import analyze_job_description
from app.services.resume_parser import parse_resume_text
from app.services.skill_extractor import analyze_skill_gap_detailed

router = APIRouter(prefix="/api/interview", tags=["interview"])


@router.post("/generate")
def generate_pack(
    payload: InterviewGenerateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    check_rate_limit(request, bucket="ai", limit_override=20)
    analysis_id = None
    if payload.analysis_id:
        rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == payload.analysis_id).first()
        if not rec:
            raise NotFoundError("Analysis not found.")
        if rec.user_id and (not user or rec.user_id != user.id):
            raise NotFoundError("Analysis not found.")
        analysis_id = rec.id
        parsed = rec.resume.parsed_json if rec.resume else parse_resume_text(payload.resume_text or "").to_dict()
        jd = rec.jd_text
        jd_analysis = rec.result_json.get("jd_analysis", analyze_job_description(jd, parsed))
        skill_gap = rec.result_json.get("skill_gap", analyze_skill_gap_detailed(parsed.get("raw_text", ""), jd))
    elif payload.resume_text and payload.job_description:
        parsed = parse_resume_text(payload.resume_text).to_dict()
        jd = payload.job_description
        jd_analysis = analyze_job_description(jd, parsed)
        skill_gap = analyze_skill_gap_detailed(parsed.get("raw_text", ""), jd, parsed.get("sections_raw"))
    else:
        raise ResAiError("Provide either analysis_id or both resume_text and job_description.", status_code=400)

    consent = bool(user.ai_consent) if user is not None else bool(payload.ai_consent)
    pack = generate_interview_questions(
        resume_parsed=parsed,
        jd_text=jd,
        jd_analysis=jd_analysis,
        skill_gap=skill_gap,
        difficulty=payload.difficulty,
        categories=payload.categories,
        count=payload.count,
        use_gemini=payload.use_gemini,
        ai_consent=consent,
    )

    session = InterviewSession(
        user_id=user.id if user else None,
        analysis_id=analysis_id,
        difficulty=payload.difficulty,
        questions_json=pack["questions"],
        progress_json={},
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    pack["session_id"] = session.id
    return pack


@router.post("/evaluate")
def evaluate_answer(
    payload: InterviewEvaluateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    check_rate_limit(request, bucket="ai", limit_override=30)
    consent = bool(user.ai_consent) if user is not None else bool(payload.ai_consent)
    evaluation = evaluate_interview_answer(
        question=payload.question,
        user_answer=payload.user_answer,
        suggested_answer=payload.suggested_answer,
        concepts_to_revise=payload.concepts_to_revise,
        use_gemini=payload.use_gemini,
        ai_consent=consent,
    )

    if payload.session_id and payload.question_id:
        sess = db.query(InterviewSession).filter(InterviewSession.id == payload.session_id).first()
        if sess and (not sess.user_id or (user and sess.user_id == user.id)):
            progress = dict(sess.progress_json or {})
            progress[payload.question_id] = {
                "score": evaluation["score"],
                "rating": evaluation["rating"],
                "answer_length_words": len(payload.user_answer.split()),
            }
            sess.progress_json = progress
            db.add(sess)
            db.commit()

    return evaluation


@router.get("/sessions")
def list_sessions(
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    if not user:
        return {"sessions": []}
    q = db.query(InterviewSession).filter(InterviewSession.user_id == user.id)
    rows = q.order_by(InterviewSession.created_at.desc()).limit(20).all()
    return {
        "sessions": [
            {
                "id": s.id,
                "analysis_id": s.analysis_id,
                "difficulty": s.difficulty,
                "question_count": len(s.questions_json or []),
                "answered_count": len(s.progress_json or {}),
                "average_score": (
                    round(sum(v.get("score", 0) for v in s.progress_json.values()) / len(s.progress_json), 1)
                    if s.progress_json
                    else None
                ),
                "progress": s.progress_json or {},
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in rows
        ]
    }
