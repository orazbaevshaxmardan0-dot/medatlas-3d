"""SMTP sender (ADR-047) and Prometheus metrics (Phase 10)."""

from __future__ import annotations

import smtplib
import ssl
from typing import Any, ClassVar

import pytest
from httpx import AsyncClient

from app.core import email as email_module
from app.core.config import Settings
from app.core.email import EmailMessage, SmtpEmailSender, build_email_sender


class FakeSMTP:
    instances: ClassVar[list[FakeSMTP]] = []
    fail: ClassVar[bool] = False

    def __init__(self, host: str, port: int, timeout: float, **kwargs: Any) -> None:
        self.host, self.port, self.timeout, self.kwargs = host, port, timeout, kwargs
        self.calls: list[str] = []
        self.sent: list[Any] = []
        FakeSMTP.instances.append(self)

    def __enter__(self) -> FakeSMTP:
        return self

    def __exit__(self, *exc: object) -> None:
        self.calls.append("quit")

    def starttls(self, context: ssl.SSLContext) -> None:
        assert context.verify_mode == ssl.CERT_REQUIRED
        self.calls.append("starttls")

    def login(self, user: str, password: str) -> None:
        self.calls.append(f"login:{user}")

    def send_message(self, msg: Any) -> None:
        if FakeSMTP.fail:
            raise smtplib.SMTPRecipientsRefused({})
        self.calls.append("send")
        self.sent.append(msg)


@pytest.fixture
def fake_smtp(monkeypatch: pytest.MonkeyPatch) -> type[FakeSMTP]:
    FakeSMTP.instances = []
    FakeSMTP.fail = False
    monkeypatch.setattr(email_module.smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(email_module.smtplib, "SMTP_SSL", FakeSMTP)
    return FakeSMTP


MESSAGE = EmailMessage(to="talaba@example.com", subject="Tasdiqlash", body="Havola: https://x\n")


async def test_smtp_starttls_login_and_send(fake_smtp: type[FakeSMTP]) -> None:
    sender = SmtpEmailSender(
        host="smtp.example.com",
        port=587,
        sender="MedAtlas <no-reply@medatlas.example>",
        username="apikey",
        password="secret",
    )
    await sender.send(MESSAGE)
    smtp = fake_smtp.instances[0]
    assert (smtp.host, smtp.port) == ("smtp.example.com", 587)
    assert smtp.calls == ["starttls", "login:apikey", "send", "quit"]
    msg = smtp.sent[0]
    assert msg["To"] == "talaba@example.com" and msg["Subject"] == "Tasdiqlash"
    assert msg["Message-ID"].endswith("@medatlas.example>")
    assert msg.get_content().startswith("Havola:")


async def test_smtp_implicit_tls_without_login(fake_smtp: type[FakeSMTP]) -> None:
    sender = SmtpEmailSender(host="h", port=465, sender="a@b.example", security="ssl")
    await sender.send(MESSAGE)
    smtp = fake_smtp.instances[0]
    assert "context" in smtp.kwargs and smtp.calls == ["send", "quit"]


async def test_smtp_failure_is_raised_without_the_link(
    fake_smtp: type[FakeSMTP], caplog: pytest.LogCaptureFixture
) -> None:
    fake_smtp.fail = True
    sender = SmtpEmailSender(host="h", port=587, sender="a@b.example")
    with pytest.raises(smtplib.SMTPException):
        await sender.send(MESSAGE)
    assert "https://x" not in caplog.text


def test_build_smtp_sender_needs_host() -> None:
    settings = Settings(_env_file=None, email_provider="smtp")  # type: ignore[call-arg]
    with pytest.raises(ValueError, match="SMTP_HOST"):
        build_email_sender("smtp", ".outbox", settings)
    ok = settings.model_copy(update={"smtp_host": "smtp.example.com"})
    assert isinstance(build_email_sender("smtp", ".outbox", ok), SmtpEmailSender)


async def test_metrics_use_route_templates(client: AsyncClient) -> None:
    await client.get("/api/v1/health")
    await client.get("/api/v1/no-such-path-123")
    body = (await client.get("/metrics")).text
    assert 'medatlas_http_requests_total{method="GET",route="/health",status="200"}' in body
    assert 'route="unmatched",status="404"' in body
    assert "no-such-path-123" not in body
    assert 'route="/metrics"' not in body
    assert "medatlas_http_request_duration_seconds_bucket" in body
