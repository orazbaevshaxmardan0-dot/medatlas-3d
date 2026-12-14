"""Authentication use cases (SRS AU-01..AU-07)."""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from fastapi import Request
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.email import EmailMessage, EmailSender
from app.core.errors import AppError
from app.core.metrics import EMAILS
from app.core.security import (
    create_access_token,
    hash_opaque_token,
    hash_password_async,
    new_opaque_token,
    password_needs_rehash,
    verify_password_async,
)
from app.core.types import EmailTokenPurpose, uuid7
from app.modules.audit.service import record
from app.modules.auth.schemas import RegisterRequest
from app.modules.users.models import ROLE_IDS, EmailToken, RefreshToken, User, UserRole

logger = logging.getLogger("app.auth")

EMAIL_TOKEN_TTL = {
    EmailTokenPurpose.verify_email: timedelta(hours=24),
    EmailTokenPurpose.reset_password: timedelta(minutes=30),
}

INVALID_CREDENTIALS = AppError(401, "AUTH_INVALID_CREDENTIALS", "Email or password is incorrect.")
INVALID_REFRESH = AppError(401, "AUTH_INVALID_REFRESH", "Session expired, please log in again.")


@dataclass(frozen=True)
class Session:
    user: User
    access_token: str
    refresh_token: str


def _now() -> datetime:
    return datetime.now(UTC)


def _user_agent(request: Request) -> str | None:
    ua = request.headers.get("user-agent")
    return ua[:300] if ua else None


async def _active_user_by_email(session: AsyncSession, email: str) -> User | None:
    result = await session.execute(
        select(User).where(User.email == email, User.deleted_at.is_(None))
    )
    return result.scalar_one_or_none()


async def _issue(
    session: AsyncSession,
    settings: Settings,
    request: Request,
    user: User,
    family_id: uuid.UUID | None = None,
) -> tuple[RefreshToken, Session]:
    raw, digest = new_opaque_token()
    token = RefreshToken(
        id=uuid7(),
        user_id=user.id,
        family_id=family_id or uuid7(),
        token_hash=digest,
        expires_at=_now() + timedelta(days=settings.jwt_refresh_ttl_days),
        user_agent=_user_agent(request),
    )
    session.add(token)
    access = create_access_token(settings, user.id, user.roles)
    return token, Session(user, access, raw)


# ───────────────────────────── email tokens


async def _new_email_token(session: AsyncSession, user: User, purpose: EmailTokenPurpose) -> str:
    # Only the newest link works: older unused tokens of the same purpose are retired.
    await session.execute(
        update(EmailToken)
        .where(
            EmailToken.user_id == user.id,
            EmailToken.purpose == purpose,
            EmailToken.used_at.is_(None),
        )
        .values(used_at=_now())
    )
    raw, digest = new_opaque_token()
    session.add(
        EmailToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=digest,
            expires_at=_now() + EMAIL_TOKEN_TTL[purpose],
        )
    )
    return raw


async def _consume_email_token(session: AsyncSession, raw: str, purpose: EmailTokenPurpose) -> User:
    result = await session.execute(
        select(EmailToken)
        .where(EmailToken.token_hash == hash_opaque_token(raw), EmailToken.purpose == purpose)
        .with_for_update()
    )
    token = result.scalar_one_or_none()
    if token is None or token.used_at is not None or token.expires_at <= _now():
        raise AppError(400, "TOKEN_INVALID", "The link is invalid or has expired.")
    user = await session.get(User, token.user_id)
    if user is None or user.deleted_at is not None or not user.is_active:
        raise AppError(400, "TOKEN_INVALID", "The link is invalid or has expired.")
    token.used_at = _now()
    return user


_TEXTS = {
    EmailTokenPurpose.verify_email: {
        "uz": (
            "MedAtlas 3D: emailni tasdiqlang",
            "Emailingizni tasdiqlash uchun havola (24 soat amal qiladi):",
        ),
        "en": (
            "MedAtlas 3D: confirm your email",
            "Confirm your email with this link (valid for 24 hours):",
        ),
    },
    EmailTokenPurpose.reset_password: {
        "uz": (
            "MedAtlas 3D: parolni tiklash",
            "Yangi parol o'rnatish uchun havola (30 daqiqa amal qiladi):",
        ),
        "en": (
            "MedAtlas 3D: reset your password",
            "Set a new password with this link (valid for 30 minutes):",
        ),
    },
}
_PATHS = {
    EmailTokenPurpose.verify_email: "/verify-email",
    EmailTokenPurpose.reset_password: "/reset-password",
}


async def _send_link(
    sender: EmailSender, settings: Settings, user: User, purpose: EmailTokenPurpose, raw: str
) -> None:
    subject, intro = _TEXTS[purpose].get(user.locale, _TEXTS[purpose]["en"])
    # Token goes in the fragment (#), so it never reaches server access logs.
    link = f"{settings.app_public_url.rstrip('/')}{_PATHS[purpose]}#token={raw}"
    try:
        await sender.send(EmailMessage(to=user.email, subject=subject, body=f"{intro}\n{link}\n"))
        EMAILS.labels("sent").inc()
    except Exception:
        # Already committed (ADR-047): the request still succeeds.
        EMAILS.labels("failed").inc()
        # The user can ask for the link again (resend / forgot password); the sender logged
        # the cause without the link.
        logger.warning("email not sent", extra={"purpose": purpose.value})


# ───────────────────────────── use cases


async def register(
    session: AsyncSession,
    settings: Settings,
    sender: EmailSender,
    request: Request,
    data: RegisterRequest,
) -> Session:
    email = data.email.lower()
    if await _active_user_by_email(session, email) is not None:
        raise AppError(409, "EMAIL_TAKEN", "An account with this email already exists.")
    user = User(
        id=uuid7(),
        email=email,
        password_hash=await hash_password_async(data.password),
        full_name=data.full_name,
        locale=data.locale,
        course_year=data.course_year,
        faculty=data.faculty,
        terms_accepted_at=_now(),
        is_active=True,
        onboarding_completed=False,
        created_at=_now(),
    )
    user.user_roles = [UserRole(role_id=ROLE_IDS["student"])]
    session.add(user)
    await session.flush()
    await session.refresh(user, ["user_roles"])
    _, result = await _issue(session, settings, request, user)
    raw = await _new_email_token(session, user, EmailTokenPurpose.verify_email)
    record(
        session,
        settings,
        request,
        action="user.register",
        entity_type="user",
        entity_id=user.id,
        actor_id=user.id,
    )
    await session.commit()
    await _send_link(sender, settings, user, EmailTokenPurpose.verify_email, raw)
    return result


async def login(
    session: AsyncSession, settings: Settings, request: Request, email: str, password: str
) -> Session:
    user = await _active_user_by_email(session, email.lower())
    # verify_password runs even for unknown emails (constant-ish timing).
    if not await verify_password_async(user.password_hash if user else None, password) or (
        user is None
    ):
        raise INVALID_CREDENTIALS
    if not user.is_active:
        raise INVALID_CREDENTIALS
    if password_needs_rehash(user.password_hash):
        user.password_hash = await hash_password_async(password)
    _, result = await _issue(session, settings, request, user)
    record(
        session,
        settings,
        request,
        action="auth.login",
        entity_type="user",
        entity_id=user.id,
        actor_id=user.id,
    )
    await session.commit()
    return result


async def rotate(
    session: AsyncSession, settings: Settings, request: Request, raw: str | None
) -> Session:
    """SRS AU-04: one-time refresh tokens; reuse of a rotated token kills its whole family."""
    if not raw:
        raise INVALID_REFRESH
    result = await session.execute(
        select(RefreshToken)
        .where(RefreshToken.token_hash == hash_opaque_token(raw))
        .with_for_update()
    )
    token = result.scalar_one_or_none()
    if token is None:
        raise INVALID_REFRESH
    now = _now()
    if token.revoked_at is not None and await _lost_response(session, settings, token, now):
        # The browser never got the successor: retire it and issue a fresh one instead.
        successor = await session.get(RefreshToken, token.replaced_by, with_for_update=True)
        user = await session.get(User, token.user_id)
        if successor is not None and user is not None and user.is_active and not user.deleted_at:
            new_token, new_session = await _issue(session, settings, request, user, token.family_id)
            await session.flush()
            successor.revoked_at = now
            successor.replaced_by = new_token.id
            # A second retry with the same old cookie (rows are locked) finds the new one.
            token.replaced_by = new_token.id
            await session.commit()
            return new_session
    if token.revoked_at is not None:
        await session.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == token.family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        record(
            session,
            settings,
            request,
            action="auth.refresh_reuse",
            entity_type="user",
            entity_id=token.user_id,
            actor_id=token.user_id,
            diff={"family_id": str(token.family_id)},
        )
        await session.commit()
        raise AppError(401, "AUTH_TOKEN_REUSED", "Session was revoked, please log in again.")
    if token.expires_at <= now:
        raise INVALID_REFRESH
    user = await session.get(User, token.user_id)
    if user is None or not user.is_active or user.deleted_at is not None:
        raise INVALID_REFRESH
    new_token, new_session = await _issue(session, settings, request, user, token.family_id)
    await session.flush()
    token.revoked_at = now
    token.replaced_by = new_token.id
    await session.commit()
    return new_session


async def _lost_response(
    session: AsyncSession, settings: Settings, token: RefreshToken, now: datetime
) -> bool:
    """Rotated (not logged out or family-revoked) within the grace window, successor unused."""
    grace = settings.refresh_reuse_grace_seconds
    if grace <= 0 or token.replaced_by is None or token.revoked_at is None:
        return False
    if token.revoked_at < now - timedelta(seconds=grace) or token.expires_at <= now:
        return False
    successor = await session.get(RefreshToken, token.replaced_by)
    return successor is not None and successor.revoked_at is None


async def logout(session: AsyncSession, raw: str | None) -> None:
    if not raw:
        return
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.token_hash == hash_opaque_token(raw), RefreshToken.revoked_at.is_(None))
        .values(revoked_at=_now())
    )
    await session.commit()


async def verify_email(
    session: AsyncSession, settings: Settings, request: Request, raw: str
) -> None:
    user = await _consume_email_token(session, raw, EmailTokenPurpose.verify_email)
    if user.email_verified_at is None:
        user.email_verified_at = _now()
        record(
            session,
            settings,
            request,
            action="user.verify_email",
            entity_type="user",
            entity_id=user.id,
            actor_id=user.id,
        )
    await session.commit()


async def resend_verification(
    session: AsyncSession, settings: Settings, sender: EmailSender, user: User
) -> None:
    if user.email_verified_at is not None:
        return
    raw = await _new_email_token(session, user, EmailTokenPurpose.verify_email)
    await session.commit()
    await _send_link(sender, settings, user, EmailTokenPurpose.verify_email, raw)


async def forgot_password(
    session: AsyncSession, settings: Settings, sender: EmailSender, email: str
) -> None:
    """Always succeeds from the caller's view (no account enumeration)."""
    user = await _active_user_by_email(session, email.lower())
    if user is None or not user.is_active:
        return
    raw = await _new_email_token(session, user, EmailTokenPurpose.reset_password)
    await session.commit()
    await _send_link(sender, settings, user, EmailTokenPurpose.reset_password, raw)


async def reset_password(
    session: AsyncSession, settings: Settings, request: Request, raw: str, password: str
) -> None:
    user = await _consume_email_token(session, raw, EmailTokenPurpose.reset_password)
    user.password_hash = await hash_password_async(password)
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=_now())
    )
    record(
        session,
        settings,
        request,
        action="user.reset_password",
        entity_type="user",
        entity_id=user.id,
        actor_id=user.id,
    )
    await session.commit()
