"""Shared FastAPI dependencies: settings, DB session, current user, RBAC (SRS AU-06)."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.email import EmailSender
from app.core.errors import AppError
from app.core.ratelimit import RateLimiter, too_many_requests
from app.core.security import decode_access_token
from app.modules.users.models import User

_bearer = HTTPBearer(auto_error=False)


def get_settings_dep(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    factory = getattr(request.app.state, "session_factory", None)
    if factory is None:
        raise AppError(503, "DATABASE_UNAVAILABLE", "Database is not configured.")
    async with factory() as session:
        yield session


def get_rate_limiter(request: Request) -> RateLimiter:
    limiter: RateLimiter = request.app.state.rate_limiter
    return limiter


def get_email_sender(request: Request) -> EmailSender:
    sender: EmailSender = request.app.state.email_sender
    return sender


SettingsDep = Annotated[Settings, Depends(get_settings_dep)]
SessionDep = Annotated[AsyncSession, Depends(get_session)]
LimiterDep = Annotated[RateLimiter, Depends(get_rate_limiter)]
EmailDep = Annotated[EmailSender, Depends(get_email_sender)]


def client_ip(request: Request) -> str:
    # Behind Nginx (Phase 10) uvicorn's --proxy-headers sets request.client from X-Forwarded-For.
    return request.client.host if request.client else "unknown"


async def get_optional_user(
    session: SessionDep,
    settings: SettingsDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User | None:
    if credentials is None:
        return None
    claims = decode_access_token(settings, credentials.credentials)
    if claims is None:
        raise AppError(401, "AUTH_INVALID_TOKEN", "Access token is invalid or expired.")
    user = await session.get(User, claims.user_id)
    if user is None or not user.is_active or user.deleted_at is not None:
        raise AppError(401, "AUTH_INVALID_TOKEN", "Access token is invalid or expired.")
    return user


async def get_current_user(user: Annotated[User | None, Depends(get_optional_user)]) -> User:
    if user is None:
        raise AppError(
            401,
            "AUTH_REQUIRED",
            "Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


OptionalUser = Annotated[User | None, Depends(get_optional_user)]
CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: str) -> Callable[[User], Awaitable[User]]:
    """Dependency factory: the user must hold at least one of `roles` (checked in the DB)."""

    async def checker(user: CurrentUser) -> User:
        if not set(roles) & set(user.roles):
            raise AppError(403, "FORBIDDEN", "You do not have permission for this action.")
        return user

    return checker


def rate_limit(scope: str, per_minute: Callable[[Settings], int]) -> Callable[..., Awaitable[None]]:
    """Per-IP limit for anonymous endpoints (SRS SEC-01)."""

    async def dependency(request: Request, limiter: LimiterDep, settings: SettingsDep) -> None:
        retry = await limiter.hit(f"{scope}:{client_ip(request)}", per_minute(settings), 60)
        if retry is not None:
            raise too_many_requests(retry)

    return dependency
