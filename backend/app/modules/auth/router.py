"""/auth endpoints (OpenAPI tag `auth`)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Request, Response, status

from app.core.config import Settings
from app.core.deps import (
    CurrentUser,
    EmailDep,
    SessionDep,
    SettingsDep,
    rate_limit,
)
from app.core.errors import AppError
from app.modules.auth import service
from app.modules.auth.schemas import (
    AuthResponse,
    EmailRequest,
    LoginRequest,
    Message,
    RegisterRequest,
    ResetPasswordRequest,
    TokenRequest,
)
from app.modules.users.schemas import UserOut

REFRESH_COOKIE = "ma_refresh"
REFRESH_COOKIE_PATH = "/api/v1/auth"


def _auth_limit(settings: Settings) -> int:
    return settings.auth_rate_limit_per_minute


def _refresh_limit(settings: Settings) -> int:
    return settings.refresh_rate_limit_per_minute


AuthLimit = Depends(rate_limit("auth", _auth_limit))
RefreshLimit = Depends(rate_limit("refresh", _refresh_limit))
router = APIRouter(prefix="/auth", tags=["auth"])


def _set_refresh_cookie(response: Response, settings: Settings, raw: str) -> None:
    response.set_cookie(
        REFRESH_COOKIE,
        raw,
        max_age=settings.jwt_refresh_ttl_days * 86400,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite="strict",
    )


def _clear_refresh_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        REFRESH_COOKIE,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite="strict",
    )


def _check_origin(request: Request, settings: Settings) -> None:
    """SRS AU-05: cookie-authenticated endpoints accept only our own frontend origins."""
    origin = request.headers.get("origin")
    if origin is None or origin not in settings.app_cors_origins:
        raise AppError(403, "ORIGIN_NOT_ALLOWED", "Request origin is not allowed.")


def _auth_response(response: Response, settings: Settings, s: service.Session) -> AuthResponse:
    _set_refresh_cookie(response, settings, s.refresh_token)
    return AuthResponse(
        access_token=s.access_token,
        expires_in=settings.jwt_access_ttl_seconds,
        user=UserOut.of(s.user),
    )


RefreshCookie = Annotated[str | None, Cookie(alias=REFRESH_COOKIE)]


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=AuthResponse,
    dependencies=[AuthLimit],
)
async def register(
    body: RegisterRequest,
    request: Request,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
    sender: EmailDep,
) -> AuthResponse:
    s = await service.register(session, settings, sender, request, body)
    return _auth_response(response, settings, s)


@router.post("/login", response_model=AuthResponse, dependencies=[AuthLimit])
async def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
) -> AuthResponse:
    s = await service.login(session, settings, request, body.email, body.password)
    return _auth_response(response, settings, s)


@router.post("/refresh", response_model=AuthResponse, dependencies=[RefreshLimit])
async def refresh(
    request: Request,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
    ma_refresh: RefreshCookie = None,
) -> AuthResponse:
    _check_origin(request, settings)
    try:
        s = await service.rotate(session, settings, request, ma_refresh)
    except AppError as err:
        if err.status == 401:
            # The browser keeps a dead cookie otherwise; clear it on the error response.
            headers = dict(err.headers or {})
            cleared = Response()
            _clear_refresh_cookie(cleared, settings)
            headers["Set-Cookie"] = cleared.headers["set-cookie"]
            raise AppError(err.status, err.code, err.detail, headers=headers) from None
        raise
    return _auth_response(response, settings, s)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
    ma_refresh: RefreshCookie = None,
) -> Response:
    _check_origin(request, settings)
    await service.logout(session, ma_refresh)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    _clear_refresh_cookie(response, settings)
    return response


@router.post("/verify-email", status_code=status.HTTP_204_NO_CONTENT, dependencies=[AuthLimit])
async def verify_email(
    body: TokenRequest, request: Request, session: SessionDep, settings: SettingsDep
) -> Response:
    await service.verify_email(session, settings, request, body.token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/resend-verification",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=Message,
    dependencies=[AuthLimit],
)
async def resend_verification(
    user: CurrentUser, session: SessionDep, settings: SettingsDep, sender: EmailDep
) -> Message:
    await service.resend_verification(session, settings, sender, user)
    return Message(message="If the email is not verified yet, a new link has been sent.")


@router.post(
    "/forgot-password",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=Message,
    dependencies=[AuthLimit],
)
async def forgot_password(
    body: EmailRequest, session: SessionDep, settings: SettingsDep, sender: EmailDep
) -> Message:
    await service.forgot_password(session, settings, sender, body.email)
    return Message(message="If an account exists for this email, a reset link has been sent.")


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT, dependencies=[AuthLimit])
async def reset_password(
    body: ResetPasswordRequest, request: Request, session: SessionDep, settings: SettingsDep
) -> Response:
    await service.reset_password(session, settings, request, body.token, body.password)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
