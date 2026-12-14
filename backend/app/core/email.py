"""Outgoing email: SMTP in production (any provider with SMTP), console/file in development."""

from __future__ import annotations

import asyncio
import json
import logging
import smtplib
import ssl
import time
import uuid
from dataclasses import dataclass, field
from email.message import EmailMessage as MimeMessage
from email.utils import formatdate, make_msgid
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from app.core.config import Settings

logger = logging.getLogger("app.email")


@dataclass(frozen=True)
class EmailMessage:
    to: str
    subject: str
    body: str


class EmailSender(Protocol):
    async def send(self, message: EmailMessage) -> None: ...


class ConsoleEmailSender:
    """Development only (production is rejected in Settings): prints the email to the log.

    The body contains a one-time link; this is acceptable on a developer machine only.
    """

    async def send(self, message: EmailMessage) -> None:
        logger.warning(
            "DEV EMAIL (not sent)",
            extra={"to": message.to, "subject": message.subject, "body": message.body},
        )


class FileEmailSender:
    """Development/E2E only (rejected in production): one JSON file per message in `outbox`."""

    def __init__(self, outbox: str | Path) -> None:
        self.outbox = Path(outbox)

    async def send(self, message: EmailMessage) -> None:
        self.outbox.mkdir(parents=True, exist_ok=True)
        name = f"{time.time_ns()}-{uuid.uuid4().hex[:8]}.json"
        payload = {"to": message.to, "subject": message.subject, "body": message.body}
        (self.outbox / name).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


class SmtpEmailSender:
    """Plain-text mail over SMTP with STARTTLS or implicit TLS (certificate verified).

    smtplib is blocking, so each message is sent in a worker thread. Delivery failures are
    logged and re-raised; auth logs it and still answers, as the change is committed
    and the user can request the link again (ADR-047).
    """

    def __init__(
        self,
        *,
        host: str,
        port: int,
        sender: str,
        username: str = "",
        password: str = "",
        security: str = "starttls",
        timeout: float = 15.0,
    ) -> None:
        self.host = host
        self.port = port
        self.sender = sender
        self.username = username
        self.password = password
        self.security = security
        self.timeout = timeout

    def build(self, message: EmailMessage) -> MimeMessage:
        mime = MimeMessage()
        mime["From"] = self.sender
        mime["To"] = message.to
        mime["Subject"] = message.subject
        mime["Date"] = formatdate(localtime=False)
        mime["Message-ID"] = make_msgid(domain=self.sender.rsplit("@", 1)[-1].strip(">"))
        mime.set_content(message.body)
        return mime

    def _send_blocking(self, mime: MimeMessage) -> None:
        context = ssl.create_default_context()
        smtp: smtplib.SMTP
        if self.security == "ssl":
            smtp = smtplib.SMTP_SSL(self.host, self.port, timeout=self.timeout, context=context)
        else:
            smtp = smtplib.SMTP(self.host, self.port, timeout=self.timeout)
        with smtp:
            if self.security == "starttls":
                smtp.starttls(context=context)
            if self.username:
                smtp.login(self.username, self.password)
            smtp.send_message(mime)

    async def send(self, message: EmailMessage) -> None:
        mime = self.build(message)
        try:
            await asyncio.to_thread(self._send_blocking, mime)
        except (OSError, smtplib.SMTPException) as exc:
            # The body holds a one-time link: never log it.
            logger.error(
                "email delivery failed",
                extra={"subject": message.subject, "error": type(exc).__name__},
            )
            raise


def build_email_sender(provider: str, outbox: str, settings: Settings | None = None) -> EmailSender:
    if provider == "file":
        return FileEmailSender(outbox)
    if provider == "smtp":
        if settings is None or not settings.smtp_host:
            raise ValueError("EMAIL_PROVIDER=smtp needs SMTP_HOST")
        return SmtpEmailSender(
            host=settings.smtp_host,
            port=settings.smtp_port,
            sender=settings.email_from,
            username=settings.smtp_username,
            password=settings.smtp_password.get_secret_value() if settings.smtp_password else "",
            security=settings.smtp_security,
            timeout=settings.smtp_timeout_seconds,
        )
    return ConsoleEmailSender()


@dataclass
class RecordingEmailSender:
    """Test double."""

    sent: list[EmailMessage] = field(default_factory=list)

    async def send(self, message: EmailMessage) -> None:
        self.sent.append(message)
