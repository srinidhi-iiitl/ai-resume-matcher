from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.errors import AuthenticationError, ResAiError
from app.core.rate_limit import check_rate_limit
from app.core.security import create_access_token, hash_password, verify_password
from app.db.models import User
from app.db.session import get_db
from app.schemas.api import LoginRequest, RegisterRequest, UserSettingsUpdate
from app.services.matcher import validate_and_normalize_weights

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _user_dict(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "ai_consent": user.ai_consent,
        "preferred_weights": user.preferred_weights,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


@router.post("/register", status_code=201)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    check_rate_limit(request, bucket="auth", limit_override=20)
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
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)
    return {"access_token": token, "token_type": "bearer", "user": _user_dict(user)}


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    check_rate_limit(request, bucket="auth", limit_override=20)
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise AuthenticationError("Invalid email or password.")

    token = create_access_token(user.id)
    return {"access_token": token, "token_type": "bearer", "user": _user_dict(user)}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"user": _user_dict(user)}


@router.patch("/settings")
def update_settings(
    payload: UserSettingsUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.ai_consent is not None:
        user.ai_consent = payload.ai_consent
    if payload.preferred_weights is not None:
        w = payload.preferred_weights.model_dump(exclude_none=True)
        norm = validate_and_normalize_weights(w)
        user.preferred_weights = {k: round(v, 4) for k, v in norm.items()}
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"user": _user_dict(user)}


@router.delete("/data")
def delete_all_user_data(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permanently delete user account and all associated resumes, analyses, and sessions."""
    db.delete(user)
    db.commit()
    return {"deleted": True, "message": "Your account and all stored resume/analysis data have been permanently deleted."}
