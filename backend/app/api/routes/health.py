from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.services.embeddings import embedding_service
from app.services.taxonomy import get_taxonomy_summary

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health():
    settings = get_settings()
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "tagline": settings.app_tagline,
        "environment": settings.environment,
        "embedding_backend": embedding_service.active_backend,
        "embedding_cache": embedding_service.cache_stats,
        "gemini_configured": settings.gemini_configured,
        "gemini_model": settings.gemini_model if settings.gemini_configured else None,
        "job_discovery_configured": bool(
            (settings.adzuna_app_id and settings.adzuna_app_key) or settings.jsearch_api_key
        ),
        "job_discovery_providers": {
            "adzuna": bool(settings.adzuna_app_id and settings.adzuna_app_key),
            "jsearch": bool(settings.jsearch_api_key),
        },
        "ocr_enabled": settings.enable_ocr,
        "default_weights": {k: round(v * 100, 1) for k, v in settings.default_weights.items()},
    }


@router.get("/health/ready")
def readiness(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ready", "database": "connected"}


@router.get("/meta/taxonomy")
def taxonomy_meta():
    return get_taxonomy_summary()
