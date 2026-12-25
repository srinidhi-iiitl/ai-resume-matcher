from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.core.errors import NotFoundError, ResAiError
from app.db.models import ResumeRecord, User
from app.db.session import get_db
from app.schemas.api import CareerRecommendRequest
from app.services.career_service import ROLE_PROFILES, recommend_careers
from app.services.resume_parser import parse_resume_text

router = APIRouter(prefix="/api/career", tags=["career"])


@router.get("/roles")
def list_roles():
    return {"roles": ROLE_PROFILES}


@router.post("/recommendations")
def career_recommendations(
    payload: CareerRecommendRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    if payload.resume_id:
        rec = db.query(ResumeRecord).filter(ResumeRecord.id == payload.resume_id).first()
        if not rec:
            raise NotFoundError("Resume not found.")
        if rec.user_id and (not user or rec.user_id != user.id):
            raise NotFoundError("Resume not found.")
        parsed = rec.parsed_json
    elif payload.resume_text:
        parsed = parse_resume_text(payload.resume_text).to_dict()
    else:
        raise ResAiError("Provide either resume_id or resume_text.", status_code=400)

    consent = bool(user.ai_consent) if user is not None else bool(payload.ai_consent)
    return recommend_careers(
        parsed,
        interests=payload.interests,
        use_gemini=payload.use_gemini,
        ai_consent=consent,
    )
