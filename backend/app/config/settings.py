"""Application configuration — loaded from environment variables via Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, PostgresDsn, RedisDsn, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All application configuration.

    Values are loaded from environment variables (case-insensitive).
    Secrets must never be committed to source control — use .env.example
    as a reference and populate .env locally.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ──────────────────────────────────────────────────────────
    app_name: str = "Multi-Agent AI Research Platform"
    app_version: str = "0.1.0"
    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # ── Server ───────────────────────────────────────────────────────────────
    host: str = "0.0.0.0"
    port: int = Field(default=8000, ge=1, le=65535)
    workers: int = Field(default=1, ge=1)

    # ── Database ─────────────────────────────────────────────────────────────
    database_url: PostgresDsn | str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/research_platform"
    )
    db_pool_size: int = Field(default=10, ge=1, le=50)
    db_max_overflow: int = Field(default=20, ge=0, le=100)
    db_pool_timeout: int = Field(default=30, ge=5)
    db_echo: bool = False

    # ── Redis ────────────────────────────────────────────────────────────────
    redis_url: RedisDsn | str = Field(default="redis://localhost:6379/0")
    redis_max_connections: int = Field(default=20, ge=1)
    redis_session_ttl: int = Field(default=3600, ge=60)
    redis_cache_ttl: int = Field(default=300, ge=30)

    # ── Security ─────────────────────────────────────────────────────────────
    secret_key: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=60, ge=5)
    refresh_token_expire_days: int = Field(default=7, ge=1)
    api_key_header: str = "X-API-Key"

    # ── Rate Limiting ────────────────────────────────────────────────────────
    rate_limit_enabled: bool = True
    rate_limit_requests: int = Field(default=100, ge=1)
    rate_limit_window: int = Field(default=60, ge=10)

    # ── CORS ─────────────────────────────────────────────────────────────────
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]
    cors_allow_credentials: bool = True

    # ── LLM Gateway (Phase 3) ────────────────────────────────────────────────
    gemini_api_key: str = ""
    llm_primary_model: str = "gemini/gemini-2.0-flash-exp"
    llm_fallback_model: str = "gemini/gemini-1.5-pro"
    llm_max_retries: int = Field(default=3, ge=1)
    llm_timeout: int = Field(default=120, ge=10)

    # ── Web Search (Phase 3) ─────────────────────────────────────────────────
    tavily_api_key: str = ""
    search_timeout: int = Field(default=30, ge=5)
    search_max_results: int = Field(default=20, ge=1, le=100)

    # ── OpenTelemetry ────────────────────────────────────────────────────────
    otel_enabled: bool = False
    otel_exporter_endpoint: str = "http://localhost:4317"
    otel_service_name: str = "research-platform-backend"

    # ── Background Tasks ─────────────────────────────────────────────────────
    max_concurrent_tasks: int = Field(default=5, ge=1, le=50)
    task_step_limit: int = Field(default=25, ge=5, le=100)

    # ── Derived helpers ──────────────────────────────────────────────────────
    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def is_development(self) -> bool:
        return self.environment == "development"

    @property
    def database_url_str(self) -> str:
        return str(self.database_url)

    @property
    def redis_url_str(self) -> str:
        return str(self.redis_url)

    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        if v in ("CHANGE-ME", "secret", "changeme"):
            raise ValueError("SECRET_KEY must be changed from the default placeholder")
        return v

    @model_validator(mode="after")
    def warn_production_debug(self) -> Settings:
        if self.is_production and self.debug:
            raise ValueError("DEBUG must be False in production")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached singleton Settings instance.

    Use this in FastAPI dependencies:
        Depends(get_settings)
    Or import directly in non-DI contexts:
        settings = get_settings()
    """
    return Settings()


# Module-level singleton for non-DI imports (migrations, scripts)
settings: Settings = get_settings()
