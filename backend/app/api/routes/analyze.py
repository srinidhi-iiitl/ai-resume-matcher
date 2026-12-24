import json
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.core.errors import NotFoundError, ResAiError
from app.core.logging import get_logger
from app.core.rate_limit import check_rate_limit
from app.core.security import sanitize_text_input, validate_upload_bytes
from app.db.models import AnalysisRecord, ResumeRecord, User
from app.db.session import get_db
from app.schemas.api import AnalyzeTextRequest, MultiJDRequest
from app.services.career_service import rank_multiple_jds
from app.services.matcher import run_hybrid_match
from app.services.quality_checker import check_resume_quality
from app.services.resume_parser import parse_resume_bytes, parse_resume_text

logger = get_logger("analyze")
router = APIRouter(prefix="/api", tags=["analyze"])


def _persist_and_format(
    db: Session,
    user: Optional[User],
    parsed_dict: dict,
    jd_text: str,
    job_title: str,
    company: str,
    original_filename: str,
    resume_label: str,
    custom_weights: Optional[dict],
    save_to_history: bool,
    parent_resume_id: Optional[str] = None,
) -> dict:
    match_result = run_hybrid_match(parsed_dict, jd_text, custom_weights=custom_weights)
    quality_result = check_resume_quality(parsed_dict)

    resume_id: Optional[str] = None
    analysis_id: Optional[str] = None

    if save_to_history:
        version_num = 1
        if parent_resume_id:
            prev = db.query(ResumeRecord).filter(ResumeRecord.id == parent_resume_id).first()
            if prev:
                version_num = prev.version_number + 1
        elif user:
            existing_count = db.query(ResumeRecord).filter(ResumeRecord.user_id == user.id).count()
            version_num = existing_count + 1

        resume_rec = ResumeRecord(
            user_id=user.id if user else None,
            label=resume_label[:160],
            original_filename=original_filename[:255],
            file_type=parsed_dict.get("file_type", "txt"),
            version_number=version_num,
            parent_resume_id=parent_resume_id,
            parsed_json=parsed_dict,
            skill_count=len(parsed_dict.get("skills", [])),
            quality_score=quality_result.get("quality_score"),
        )
        db.add(resume_rec)
        db.flush()

        analysis_rec = AnalysisRecord(
            user_id=user.id if user else None,
            resume_id=resume_rec.id,
            job_title=(job_title or match_result["jd_analysis"].get("role_category") or "Target Role")[:180],
            company=company[:140] if company else None,
            jd_text=jd_text,
            overall_score=match_result["overall_score"],
            match_tier=match_result["match_tier"],
            embedding_backend=match_result["embedding_backend"],
            result_json=match_result,
            quality_json=quality_result,
        )
        db.add(analysis_rec)
        db.commit()
        db.refresh(resume_rec)
        db.refresh(analysis_rec)
        resume_id = resume_rec.id
        analysis_id = analysis_rec.id

    # Avoid shipping raw_text twice unnecessarily, keep a trimmed preview for UI inspection
    parsed_summary = {k: v for k, v in parsed_dict.items() if k != "raw_text"}
    parsed_summary["text_preview"] = parsed_dict.get("raw_text", "")[:1200]

    return {
        "analysis_id": analysis_id,
        "resume_id": resume_id,
        "job_title": job_title or match_result["jd_analysis"].get("role_category") or "Target Role",
        "company": company,
        "guest_mode": user is None,
        "parsed_resume": parsed_summary,
        "match": match_result,
        "quality": quality_result,
    }


@router.post("/analyze")
async def analyze_upload(
    request: Request,
    resume: UploadFile = File(...),
    job_description: str = Form(...),
    job_title: str = Form("Target Role"),
    company: str = Form(""),
    resume_label: str = Form(""),
    custom_weights: str = Form(""),
    parent_resume_id: str = Form(""),
    save_to_history: bool = Form(True),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    check_rate_limit(request, bucket="analyze", limit_override=30)

    jd_clean = sanitize_text_input(job_description, max_length=40000)
    if len(jd_clean) < 20:
        raise ResAiError("Please provide a job description of at least 20 characters.", status_code=400)

    data = await resume.read()
    ext = validate_upload_bytes(resume.filename or "", resume.content_type, data)
    parsed = parse_resume_bytes(data, ext)
    parsed_dict = parsed.to_dict()

    weights_dict = None
    if custom_weights.strip():
        try:
            weights_dict = json.loads(custom_weights)
        except json.JSONDecodeError:
            raise ResAiError("custom_weights must be valid JSON.", status_code=400)
    elif user and user.preferred_weights:
        weights_dict = user.preferred_weights

    label = resume_label.strip() or (resume.filename or "Uploaded Resume")
    logger.info("Analyzed uploaded resume", extra={"extra_data": {"file_type": ext, "authenticated": user is not None}})

    return _persist_and_format(
        db=db,
        user=user,
        parsed_dict=parsed_dict,
        jd_text=jd_clean,
        job_title=job_title.strip(),
        company=company.strip(),
        original_filename=resume.filename or f"resume{ext}",
        resume_label=label,
        custom_weights=weights_dict,
        save_to_history=save_to_history,
        parent_resume_id=parent_resume_id.strip() or None,
    )


@router.post("/analyze/text")
def analyze_text(
    payload: AnalyzeTextRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    check_rate_limit(request, bucket="analyze", limit_override=30)
    parsed = parse_resume_text(payload.resume_text, file_type="txt")
    weights = (
        payload.custom_weights.model_dump(exclude_none=True)
        if payload.custom_weights
        else (user.preferred_weights if user else None)
    )
    return _persist_and_format(
        db=db,
        user=user,
        parsed_dict=parsed.to_dict(),
        jd_text=sanitize_text_input(payload.job_description, max_length=40000),
        job_title=payload.job_title.strip(),
        company=payload.company.strip(),
        original_filename="pasted_resume.txt",
        resume_label=payload.resume_label.strip() or "Pasted Resume",
        custom_weights=weights,
        save_to_history=payload.save_to_history,
    )


@router.post("/analyze/multi-jd")
def multi_jd_rank(
    payload: MultiJDRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    check_rate_limit(request, bucket="analyze", limit_override=20)
    parsed_dict: Optional[dict] = None
    if payload.resume_id:
        rec = db.query(ResumeRecord).filter(ResumeRecord.id == payload.resume_id).first()
        if not rec:
            raise NotFoundError("Resume not found.")
        if rec.user_id and (not user or rec.user_id != user.id):
            raise NotFoundError("Resume not found.")
        parsed_dict = rec.parsed_json
    elif payload.resume_text:
        parsed_dict = parse_resume_text(payload.resume_text).to_dict()
    else:
        raise ResAiError("Provide either resume_id or resume_text.", status_code=400)

    jds = [{"title": j.title, "company": j.company, "text": sanitize_text_input(j.text)} for j in payload.job_descriptions]
    return rank_multiple_jds(parsed_dict, jds)


@router.get("/analyses")
def list_analyses(
    limit: int = 30,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    q = db.query(AnalysisRecord)
    if user:
        q = q.filter(AnalysisRecord.user_id == user.id)
    else:
        # Guest sessions only see unowned analyses created locally
        q = q.filter(AnalysisRecord.user_id.is_(None))
    rows = q.order_by(AnalysisRecord.created_at.desc()).limit(min(100, max(1, limit))).all()
    return {
        "analyses": [
            {
                "id": r.id,
                "resume_id": r.resume_id,
                "job_title": r.job_title,
                "company": r.company,
                "overall_score": r.overall_score,
                "match_tier": r.match_tier,
                "embedding_backend": r.embedding_backend,
                "quality_score": r.quality_json.get("quality_score") if r.quality_json else None,
                "required_coverage": r.result_json.get("coverage", {}).get("required_skill_coverage"),
                "preferred_coverage": r.result_json.get("coverage", {}).get("preferred_skill_coverage"),
                "matched_skill_count": len(r.result_json.get("skill_gap", {}).get("matched_skills", [])),
                "missing_required_count": len(r.result_json.get("skill_gap", {}).get("missing_required_skills", [])),
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


@router.get("/analyses/{analysis_id}")
def get_analysis(
    analysis_id: str,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == analysis_id).first()
    if not rec:
        raise NotFoundError("Analysis record not found.")
    if rec.user_id and (not user or rec.user_id != user.id):
        raise NotFoundError("Analysis record not found.")

    parsed_summary = {}
    if rec.resume and rec.resume.parsed_json:
        parsed_summary = {k: v for k, v in rec.resume.parsed_json.items() if k != "raw_text"}
        parsed_summary["text_preview"] = rec.resume.parsed_json.get("raw_text", "")[:1200]

    return {
        "analysis_id": rec.id,
        "resume_id": rec.resume_id,
        "job_title": rec.job_title,
        "company": rec.company,
        "jd_text": rec.jd_text,
        "created_at": rec.created_at.isoformat() if rec.created_at else None,
        "parsed_resume": parsed_summary,
        "match": rec.result_json,
        "quality": rec.quality_json,
        "ai_feedback": rec.ai_feedback_json,
    }


@router.delete("/analyses/{analysis_id}")
def delete_analysis(
    analysis_id: str,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == analysis_id).first()
    if not rec:
        raise NotFoundError("Analysis record not found.")
    if rec.user_id and (not user or rec.user_id != user.id):
        raise NotFoundError("Analysis record not found.")
    db.delete(rec)
    db.commit()
    return {"deleted": True, "id": analysis_id}
