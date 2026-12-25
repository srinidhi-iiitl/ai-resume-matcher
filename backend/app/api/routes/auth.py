from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.errors import AuthenticationError, ResAiError
from app.core.rate_limit import check_rate_limit
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.db.models import (
    AnalysisRecord,
    CoverLetterRecord,
    InterviewSession,
    JobDescriptionRecord,
    ResumeRecord,
    RevokedToken,
    User,
)
from app.db.session import get_db
from app.schemas.api import (
    ChangePasswordRequest,
    DeleteAccountRequest,
    LoginRequest,
    OnboardingUpdateRequest,
    RegisterRequest,
    UserSettingsUpdate,
)
from app.services.matcher import validate_and_normalize_weights

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _clean_preferences(raw: dict | None) -> dict | None:
    if not raw:
        return None
    cleaned = {}
    for k in ("target_role", "experience_level", "preferred_location", "job_type"):
        val = raw.get(k)
        if isinstance(val, str):
            val = val.strip()
            if val:
                cleaned[k] = val
    return cleaned or None


def _user_dict(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "ai_consent": user.ai_consent,
        "onboarding_completed": bool(getattr(user, "onboarding_completed", False)),
        "onboarding_skipped": bool(getattr(user, "onboarding_skipped", False)),
        "career_preferences": getattr(user, "career_preferences", None),
        "preferred_weights": user.preferred_weights,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


@router.post("/register", status_code=201)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    check_rate_limit(request, bucket="auth_register", limit_override=10)
    email = payload.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise ResAiError("Please provide a valid email address.", status_code=400, code="invalid_email")

    if db.query(User).filter(User.email == email).first():
        raise ResAiError("An account with this email already exists.", status_code=409, code="email_exists")

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        ai_consent=False,
        onboarding_completed=False,
        onboarding_skipped=False,
        token_version=0,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, token_version=user.token_version)
    return {"access_token": token, "token_type": "bearer", "user": _user_dict(user)}


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    check_rate_limit(request, bucket="auth_login", limit_override=15)
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise AuthenticationError("Invalid email or password.")

    token = create_access_token(user.id, token_version=getattr(user, "token_version", 0))
    return {"access_token": token, "token_type": "bearer", "user": _user_dict(user)}


@router.post("/logout")
def logout(request: Request, db: Session = Depends(get_db)):
    """Revoke the caller's current JWT so it can no longer be reused."""
    check_rate_limit(request, bucket="auth_logout", limit_override=30)
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        raw_token = auth_header[7:].strip()
        payload = decode_access_token(raw_token)
        if payload and payload.get("jti") and payload.get("exp"):
            now = datetime.now(timezone.utc)
            # Prune already-expired revocations opportunistically
            db.query(RevokedToken).filter(RevokedToken.expires_at < now).delete(synchronize_session=False)
            if db.query(RevokedToken.jti).filter(RevokedToken.jti == payload["jti"]).first() is None:
                db.add(
                    RevokedToken(
                        jti=payload["jti"],
                        expires_at=datetime.fromtimestamp(int(payload["exp"]), tz=timezone.utc),
                    )
                )
            db.commit()
    return {"logged_out": True}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"user": _user_dict(user)}


@router.post("/onboarding")
def update_onboarding(
    payload: OnboardingUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Persist onboarding completion or skip choice along with optional preferences."""
    user.onboarding_completed = bool(payload.completed)
    user.onboarding_skipped = bool(payload.skipped)
    if payload.career_preferences is not None:
        user.career_preferences = _clean_preferences(payload.career_preferences.model_dump(exclude_none=True))
    if payload.ai_consent is not None:
        user.ai_consent = bool(payload.ai_consent)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"user": _user_dict(user)}


@router.patch("/settings")
def update_settings(
    payload: UserSettingsUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        name = payload.full_name.strip()
        if len(name) < 2:
            raise ResAiError("Display name must be at least 2 characters.", status_code=400, code="invalid_name")
        user.full_name = name
    if payload.ai_consent is not None:
        user.ai_consent = bool(payload.ai_consent)
    if payload.preferred_weights is not None:
        w = payload.preferred_weights.model_dump(exclude_none=True)
        norm = validate_and_normalize_weights(w)
        user.preferred_weights = {k: round(v, 4) for k, v in norm.items()}
    if payload.career_preferences is not None:
        user.career_preferences = _clean_preferences(payload.career_preferences.model_dump(exclude_none=True))
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"user": _user_dict(user)}


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Change password, invalidate all previously issued tokens, and return a fresh token."""
    check_rate_limit(request, bucket="auth_password", limit_override=10, subject_key=f"user:{user.id}")
    if not verify_password(payload.current_password, user.password_hash):
        raise AuthenticationError("Current password is incorrect.")
    if payload.new_password == payload.current_password:
        raise ResAiError("New password must be different from your current password.", status_code=400, code="same_password")
    user.password_hash = hash_password(payload.new_password)
    user.token_version = int(getattr(user, "token_version", 0)) + 1
    db.add(user)
    db.commit()
    db.refresh(user)
    new_token = create_access_token(user.id, token_version=user.token_version)
    return {
        "updated": True,
        "access_token": new_token,
        "token_type": "bearer",
        "message": "Password updated successfully. All earlier sessions have been signed out.",
    }


@router.get("/export")
def export_personal_data(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Export all data owned by the authenticated user as a downloadable JSON archive."""
    check_rate_limit(request, bucket="auth_export", limit_override=10, subject_key=f"user:{user.id}")

    resumes = (
        db.query(ResumeRecord)
        .filter(ResumeRecord.user_id == user.id)
        .order_by(ResumeRecord.created_at.desc())
        .all()
    )
    analyses = (
        db.query(AnalysisRecord)
        .filter(AnalysisRecord.user_id == user.id)
        .order_by(AnalysisRecord.created_at.desc())
        .all()
    )
    saved_jds = (
        db.query(JobDescriptionRecord)
        .filter(JobDescriptionRecord.user_id == user.id)
        .order_by(JobDescriptionRecord.created_at.desc())
        .all()
    )
    interviews = (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == user.id)
        .order_by(InterviewSession.created_at.desc())
        .all()
    )
    cover_letters = (
        db.query(CoverLetterRecord)
        .filter(CoverLetterRecord.user_id == user.id)
        .order_by(CoverLetterRecord.created_at.desc())
        .all()
    )

    bundle = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "profile": _user_dict(user),
        "resumes": [
            {
                "id": r.id,
                "label": r.label,
                "original_filename": r.original_filename,
                "file_type": r.file_type,
                "version_number": r.version_number,
                "skill_count": r.skill_count,
                "quality_score": r.quality_score,
                "parsed_json": r.parsed_json,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in resumes
        ],
        "analyses": [
            {
                "id": a.id,
                "resume_id": a.resume_id,
                "job_title": a.job_title,
                "company": a.company,
                "jd_text": a.jd_text,
                "overall_score": a.overall_score,
                "match_tier": a.match_tier,
                "embedding_backend": a.embedding_backend,
                "result_json": a.result_json,
                "quality_json": a.quality_json,
                "ai_feedback_json": a.ai_feedback_json,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in analyses
        ],
        "saved_job_descriptions": [
            {
                "id": j.id,
                "title": j.title,
                "company": j.company,
                "raw_text": j.raw_text,
                "analysis_json": j.analysis_json,
                "created_at": j.created_at.isoformat() if j.created_at else None,
            }
            for j in saved_jds
        ],
        "interview_sessions": [
            {
                "id": s.id,
                "analysis_id": s.analysis_id,
                "difficulty": s.difficulty,
                "questions_json": s.questions_json,
                "progress_json": s.progress_json,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in interviews
        ],
        "cover_letters": [
            {
                "id": c.id,
                "analysis_id": c.analysis_id,
                "company_name": c.company_name,
                "job_role": c.job_role,
                "tone": c.tone,
                "content": c.content,
                "mode": c.mode,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in cover_letters
        ],
    }

    return JSONResponse(
        content=bundle,
        headers={
            "Content-Disposition": f'attachment; filename="resai_personal_data_{user.id[:8]}.json"',
        },
    )


@router.delete("/data")
def delete_all_user_data(
    payload: DeleteAccountRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permanently delete user account and all associated records after password reauthentication."""
    check_rate_limit(request, bucket="auth_delete", limit_override=10, subject_key=f"user:{user.id}")
    if not verify_password(payload.password, user.password_hash):
        raise AuthenticationError("Password confirmation failed. Please enter your current password.")
    db.delete(user)
    db.commit()
    return {"deleted": True, "message": "Your account and all stored resume/analysis data have been permanently deleted."}
