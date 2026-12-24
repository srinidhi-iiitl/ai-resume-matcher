import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import analyze, assistant, auth, career, health, interview, jobs, reports, resumes
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.db.base import Base
from app.db.session import engine

settings = get_settings()
configure_logging(debug=settings.debug)
logger = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure database schema exists for local SQLite dev; production uses Alembic migrations
    Base.metadata.create_all(bind=engine)
    logger.info("ResAi 2.0 API started", extra={"extra_data": {"version": settings.app_version, "env": settings.environment}})
    yield
    logger.info("ResAi 2.0 API shutting down")


def create_app() -> FastAPI:
    app = FastAPI(
        title=f"{settings.app_name} API",
        description=(
            f"{settings.app_tagline} — Hybrid NLP Resume Intelligence, Explainable Scoring, "
            "Skill-Gap Analysis, AI Feedback, Interview Prep, and Career Recommendations."
        ),
        version=settings.app_version,
        lifespan=lifespan,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )

    @app.middleware("http")
    async def security_and_timing_middleware(request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
        response.headers["X-Request-ID"] = req_id
        response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(analyze.router)
    app.include_router(resumes.router)
    app.include_router(assistant.router)
    app.include_router(interview.router)
    app.include_router(career.router)
    app.include_router(jobs.router)
    app.include_router(reports.router)

    return app


app = create_app()
