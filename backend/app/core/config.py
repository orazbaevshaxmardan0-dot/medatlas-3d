"""Application settings, loaded only from environment variables / .env (SRS BE-08)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_REPO_DIR = _BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Repo-root .env first, backend/.env may override it.
        env_file=(_REPO_DIR / ".env", _BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "test", "production"] = "development"
    app_debug: bool = False
    app_log_level: str = "INFO"
    # NoDecode: read the raw string from .env and split it ourselves (not JSON).
    app_cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173"]
    )

    jwt_secret: SecretStr | None = None
    jwt_access_ttl_seconds: int = 900
    jwt_refresh_ttl_days: int = 30
    # A rotated refresh token presented again within this many seconds, while its successor
    # is still unused, is a lost response (page reload mid-refresh), not theft: re-issue
    # instead of revoking the family. 0 = strict one-time use.
    refresh_reuse_grace_seconds: int = Field(default=30, ge=0, le=120)
    # Refresh cookie (SRS AU-03). Browsers accept Secure cookies on http://localhost.
    auth_cookie_secure: bool = True
    # SRS SEC-01: auth endpoints, requests per minute per IP
    auth_rate_limit_per_minute: int = 10
    # /auth/refresh runs on every page load; its own bucket so reloads never block login.
    # The refresh token is a 256-bit random value: this limit is against abuse, not guessing.
    refresh_rate_limit_per_minute: int = 60
    # Salt for hashing client IPs in audit logs (never store raw IPs)
    audit_ip_salt: SecretStr | None = None

    # Email (SRS AU-07). "smtp" sends through SMTP_HOST (production). Outside production only:
    # "console" logs the message, "file" writes it as JSON to EMAIL_OUTBOX_DIR (E2E tests).
    email_provider: Literal["console", "file", "smtp"] = "console"
    email_outbox_dir: str = ".outbox"
    email_from: str = "no-reply@localhost"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: SecretStr | None = None
    # "starttls" (port 587), "ssl" (port 465) or "none" (local relay only; refused in production)
    smtp_security: Literal["starttls", "ssl", "none"] = "starttls"
    smtp_timeout_seconds: float = 15.0
    # Public URL of the frontend, used in links inside emails
    app_public_url: str = "http://localhost:5173"

    # Draft anatomy names (expert review pending) are shown with a "draft" badge.
    # Must be switched off once reviewed content exists (ADR-028).
    content_expose_drafts: bool = True
    # Where LOD files are served from; storage_key is appended (S3 public URL later).
    model_files_base_url: str = "/models/"
    # Reference sections for the knowledge base (admin "re-index", US-807). Empty: the
    # repository's knowledge-base/grays1918.
    knowledge_dir: str = ""
    # Prometheus metrics at /metrics (Phase 10). Nginx does not expose it to the internet.
    metrics_enabled: bool = True

    # ── AI tutor (Phase 7, SRS §3.8) ─────────────────────────────────────────
    # "fake" providers are deterministic and offline (tests, development without keys).
    llm_provider: Literal["fake", "anthropic"] = "fake"
    llm_model: str = "claude-opus-5-5"
    # Empty: the Anthropic SDK resolves ANTHROPIC_API_KEY / `ant auth login` itself.
    llm_api_key: SecretStr | None = None
    llm_effort: Literal["low", "medium", "high"] = "medium"
    llm_max_tokens: int = 2000
    embedding_provider: Literal["fake", "voyage"] = "fake"
    embedding_model: str = "voyage-4"
    embedding_api_key: SecretStr | None = None
    # Must match knowledge_chunks.embedding vector(N)
    embedding_dimension: int = 1024
    ai_timeout_seconds: float = 60.0
    # Assistant answers per user per UTC day (PRD open question; placeholder value).
    ai_daily_limit: int = 20
    # Below this cosine similarity (and with no lexical hit) the tutor says "no data".
    ai_min_similarity: float = 0.35

    postgres_user: str = "medatlas"
    postgres_password: SecretStr = SecretStr("")
    postgres_db: str = "medatlas"
    # 127.0.0.1, not localhost: on Windows "localhost" tries ::1 first and stalls ~2s
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5432

    redis_url: str = "redis://127.0.0.1:6379/0"

    @field_validator("app_cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        # Allow a comma-separated string in .env: "http://a,http://b"
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @model_validator(mode="after")
    def _production_requirements(self) -> Settings:
        if self.app_env == "production":
            secret = self.jwt_secret.get_secret_value() if self.jwt_secret else ""
            if len(secret) < 32:
                raise ValueError("JWT_SECRET must be set (>= 32 chars) in production")
            if not self.postgres_password.get_secret_value():
                raise ValueError("POSTGRES_PASSWORD must be set in production")
            if self.app_debug:
                raise ValueError("APP_DEBUG must be false in production")
            if not self.auth_cookie_secure:
                raise ValueError("AUTH_COOKIE_SECURE must be true in production")
            if self.llm_provider == "fake" or self.embedding_provider == "fake":
                raise ValueError(
                    "LLM_PROVIDER/EMBEDDING_PROVIDER=fake is not allowed in production"
                )
            if self.email_provider in ("console", "file"):
                raise ValueError(
                    f"EMAIL_PROVIDER={self.email_provider} is not allowed in production"
                )
            if not self.smtp_host:
                raise ValueError("SMTP_HOST must be set in production")
            if self.smtp_security == "none":
                raise ValueError("SMTP_SECURITY=none is not allowed in production")
            if self.email_from.endswith("@localhost"):
                raise ValueError("EMAIL_FROM must be a real sender address in production")
            if not self.app_public_url.startswith("https://"):
                raise ValueError("APP_PUBLIC_URL must be https:// in production")
            if any(not o.startswith("https://") for o in self.app_cors_origins):
                raise ValueError("APP_CORS_ORIGINS must be https:// origins in production")
        return self

    @property
    def database_url(self) -> str:
        password = self.postgres_password.get_secret_value()
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
