from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.email import EmailMessage, build_email_sender


def make(**kwargs: object) -> Settings:
    return Settings(_env_file=None, **kwargs)  # type: ignore[arg-type]


def test_cors_origins_from_comma_separated_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_CORS_ORIGINS", "http://localhost:5173, https://app.example.org")
    assert make().app_cors_origins == ["http://localhost:5173", "https://app.example.org"]


def test_database_url_is_built_from_parts() -> None:
    s = make(
        postgres_user="u",
        postgres_password="p",
        postgres_host="h",
        postgres_port=1,
        postgres_db="d",
    )
    assert s.database_url == "postgresql+asyncpg://u:p@h:1/d"


def test_secrets_are_not_printed() -> None:
    s = make(postgres_password="topsecret", jwt_secret="x" * 40)
    assert "topsecret" not in repr(s)
    assert "x" * 40 not in repr(s)


def test_production_requires_strong_jwt_secret() -> None:
    with pytest.raises(ValidationError, match="JWT_SECRET"):
        make(app_env="production", postgres_password="p", jwt_secret="short")


def test_production_forbids_debug() -> None:
    with pytest.raises(ValidationError, match="APP_DEBUG"):
        make(app_env="production", postgres_password="p", jwt_secret="x" * 40, app_debug=True)


def test_production_rejects_console_email() -> None:
    # Console email would print one-time links to the log: never in production.
    with pytest.raises(ValidationError, match="EMAIL_PROVIDER"):
        make(
            app_env="production",
            postgres_password="p",
            jwt_secret="x" * 40,
            llm_provider="anthropic",
            embedding_provider="voyage",
        )


def test_production_rejects_fake_ai_providers() -> None:
    with pytest.raises(ValidationError, match="LLM_PROVIDER"):
        make(app_env="production", postgres_password="p", jwt_secret="x" * 40)


def test_production_requires_secure_cookie() -> None:
    with pytest.raises(ValidationError, match="AUTH_COOKIE_SECURE"):
        make(
            app_env="production",
            postgres_password="p",
            jwt_secret="x" * 40,
            auth_cookie_secure=False,
        )


def test_file_email_provider_rejected_in_production() -> None:
    with pytest.raises(ValidationError, match="EMAIL_PROVIDER=file"):
        make(
            app_env="production",
            jwt_secret="x" * 40,
            postgres_password="p",
            app_debug=False,
            auth_cookie_secure=True,
            llm_provider="anthropic",
            embedding_provider="voyage",
            email_provider="file",
        )


async def test_file_email_sender_writes_json(tmp_path: Path) -> None:
    sender = build_email_sender("file", str(tmp_path / "out"))
    await sender.send(EmailMessage(to="a@example.com", subject="S", body="link"))
    files = list((tmp_path / "out").glob("*.json"))
    assert len(files) == 1
    assert json.loads(files[0].read_text(encoding="utf-8"))["body"] == "link"


PROD_OK: dict[str, object] = {
    "app_env": "production",
    "postgres_password": "p",
    "jwt_secret": "x" * 40,
    "llm_provider": "anthropic",
    "embedding_provider": "voyage",
    "email_provider": "smtp",
    "smtp_host": "smtp.example.com",
    "email_from": "MedAtlas <no-reply@medatlas.example>",
    "app_public_url": "https://medatlas.example",
    "app_cors_origins": "https://medatlas.example",
}


def test_production_accepts_complete_smtp_https_config() -> None:
    settings = make(**PROD_OK)
    assert settings.email_provider == "smtp" and settings.smtp_security == "starttls"


@pytest.mark.parametrize(
    ("override", "message"),
    [
        ({"smtp_host": ""}, "SMTP_HOST"),
        ({"smtp_security": "none"}, "SMTP_SECURITY"),
        ({"email_from": "no-reply@localhost"}, "EMAIL_FROM"),
        ({"app_public_url": "http://medatlas.example"}, "APP_PUBLIC_URL"),
        ({"app_cors_origins": "http://medatlas.example"}, "APP_CORS_ORIGINS"),
    ],
)
def test_production_rejects_unsafe_delivery(override: dict[str, object], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        make(**{**PROD_OK, **override})
