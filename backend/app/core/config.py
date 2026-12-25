from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_ENV = Path(__file__).resolve().parents[2] / ".env"
_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Environment-driven configuration for ResAi 2.0."""

    model_config = SettingsConfigDict(
        env_file=(str(_ROOT_ENV), str(_BACKEND_ENV)),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # App metadata
    app_name: str = "ResAi 2.0"
    app_tagline: str = "Analyze Smarter. Improve Faster. Build Your Career."
    app_version: str = "2.0.0"
    environment: str = "development"
    debug: bool = False

    # Security & auth
    secret_key: str = "change-me-in-production-use-a-long-random-secret-key"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 120
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Database (PostgreSQL in production/Docker, SQLite fallback for local dev/tests)
    database_url: str = "sqlite:///./resai_v2.db"

    # Upload limits & privacy
    max_upload_size_mb: int = 10
    allowed_extensions: str = ".pdf,.docx,.txt"
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60
    trusted_proxy_ips: str = "127.0.0.1,::1,172.16.0.0/12,10.0.0.0/8,192.168.0.0/16"

    # NLP & embedding models
    enable_sentence_transformers: bool = True
    embedding_model_name: str = "all-MiniLM-L6-v2"
    enable_cross_encoder: bool = False
    cross_encoder_model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    enable_spacy: bool = True
    spacy_model_name: str = "en_core_web_sm"
    enable_ocr: bool = False
    embedding_cache_size: int = 512

    # Generative AI (Gemini)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash"
    ai_request_timeout_seconds: int = 45
    ai_max_retries: int = 2
    ai_total_deadline_seconds: int = 60

    # Optional real job listing APIs (Adzuna or RapidAPI JSearch)
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    adzuna_country: str = "in"
    jsearch_api_key: str = ""

    # Default scoring weights (must sum to 1.0)
    weight_semantic: float = 0.30
    weight_skills: float = 0.30
    weight_experience: float = 0.15
    weight_projects: float = 0.10
    weight_keywords: float = 0.10
    weight_structure: float = 0.05

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def allowed_extension_set(self) -> set[str]:
        return {e.strip().lower() for e in self.allowed_extensions.split(",") if e.strip()}

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def default_weights(self) -> dict[str, float]:
        return {
            "semantic_similarity": self.weight_semantic,
            "technical_skills": self.weight_skills,
            "experience_relevance": self.weight_experience,
            "project_relevance": self.weight_projects,
            "keyword_matching": self.weight_keywords,
            "resume_structure": self.weight_structure,
        }

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key and self.gemini_api_key.strip())


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
