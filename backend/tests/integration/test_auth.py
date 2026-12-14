from __future__ import annotations

import re
import uuid
from typing import Any

import pytest
from fastapi import APIRouter, Depends, FastAPI
from httpx import AsyncClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.db import create_engine, create_session_factory
from app.core.deps import require_roles
from app.core.email import RecordingEmailSender
from app.modules.audit.models import AuditLog
from app.modules.users.models import ROLE_IDS, UserRole

from .conftest import make_client

pytestmark = pytest.mark.integration

PASSWORD = "correct horse battery"


def register_body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "full_name": "Test Student",
        "email": "Student@Example.com",
        "password": PASSWORD,
        "locale": "uz",
        "accepted_terms": True,
    }
    body.update(overrides)
    return body


async def register(client: AsyncClient, **overrides: Any) -> dict[str, Any]:
    r = await client.post("/api/v1/auth/register", json=register_body(**overrides))
    assert r.status_code == 201, r.text
    return dict(r.json())


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def refresh_with(client: AsyncClient, raw: str | None) -> int:
    """Send a specific refresh cookie (an explicit Cookie header overrides the jar)."""
    r = await client.post("/api/v1/auth/refresh", headers={"Cookie": f"ma_refresh={raw}"})
    return r.status_code


def link_token(emails: RecordingEmailSender) -> str:
    match = re.search(r"#token=([A-Za-z0-9_-]+)", emails.sent[-1].body)
    assert match
    return match.group(1)


async def audit_actions(settings: Settings) -> list[str]:
    engine = create_engine(settings)
    async with create_session_factory(engine)() as s:
        rows = (await s.scalars(select(AuditLog.action).order_by(AuditLog.id))).all()
    await engine.dispose()
    return list(rows)


async def test_register_returns_tokens_cookie_and_student_role(client: AsyncClient) -> None:
    r = await client.post("/api/v1/auth/register", json=register_body())
    assert r.status_code == 201
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 900
    assert body["user"]["email"] == "student@example.com"
    assert body["user"]["roles"] == ["student"]
    assert body["user"]["email_verified"] is False
    cookie = r.headers["set-cookie"]
    for part in ("ma_refresh=", "HttpOnly", "Secure", "SameSite=strict", "Path=/api/v1/auth"):
        assert part.lower() in cookie.lower()
    assert "password" not in r.text


async def test_register_validation_and_duplicates(client: AsyncClient) -> None:
    await register(client)
    dup = await client.post(
        "/api/v1/auth/register", json=register_body(email="STUDENT@example.com")
    )
    assert dup.status_code == 409
    assert dup.json()["code"] == "EMAIL_TAKEN"
    for bad in (
        register_body(password="short"),
        register_body(accepted_terms=False),
        register_body(email="not-an-email"),
        register_body(role="admin"),  # extra fields are rejected (SEC-02)
    ):
        r = await client.post("/api/v1/auth/register", json=bad)
        assert r.status_code == 422, bad
        assert PASSWORD not in r.text and "short" not in r.text  # input is never echoed


async def test_login_and_me(client: AsyncClient, db_settings: Settings) -> None:
    await register(client)
    wrong = await client.post(
        "/api/v1/auth/login", json={"email": "student@example.com", "password": "nope-nope-nope"}
    )
    unknown = await client.post(
        "/api/v1/auth/login", json={"email": "ghost@example.com", "password": PASSWORD}
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["code"] == unknown.json()["code"] == "AUTH_INVALID_CREDENTIALS"

    r = await client.post(
        "/api/v1/auth/login", json={"email": "STUDENT@example.com", "password": PASSWORD}
    )
    assert r.status_code == 200
    me = await client.get("/api/v1/me", headers=bearer(r.json()["access_token"]))
    assert me.status_code == 200
    assert me.json()["full_name"] == "Test Student"
    assert (await client.get("/api/v1/me")).json()["code"] == "AUTH_REQUIRED"
    assert (await client.get("/api/v1/me", headers=bearer("garbage"))).status_code == 401
    assert await audit_actions(db_settings) == ["user.register", "auth.login"]


async def test_refresh_rotation_and_reuse_detection(
    db_settings: Settings, emails: RecordingEmailSender
) -> None:
    async for client in make_client(
        db_settings.model_copy(update={"refresh_reuse_grace_seconds": 0}), emails
    ):
        await _rotation_and_reuse(client)


async def _rotation_and_reuse(client: AsyncClient) -> None:
    await register(client)
    first = client.cookies.get("ma_refresh")
    assert first

    r1 = await client.post("/api/v1/auth/refresh")
    assert r1.status_code == 200
    second = client.cookies.get("ma_refresh")
    assert second and second != first

    # Replaying the rotated token revokes the whole family (SRS AU-04) ...
    replay = await client.post("/api/v1/auth/refresh", headers={"Cookie": f"ma_refresh={first}"})
    assert replay.status_code == 401
    assert replay.json()["code"] == "AUTH_TOKEN_REUSED"
    # ... so the legitimate latest token stops working too.
    assert await refresh_with(client, second) == 401


async def test_lost_refresh_response_is_reissued_within_grace(client: AsyncClient) -> None:
    """A reload while /auth/refresh is in flight: the browser keeps the old cookie."""
    await register(client)
    first = client.cookies.get("ma_refresh")
    assert (await client.post("/api/v1/auth/refresh")).status_code == 200
    lost = client.cookies.get("ma_refresh")  # the response the browser never stored

    retry = await client.post("/api/v1/auth/refresh", headers={"Cookie": f"ma_refresh={first}"})
    assert retry.status_code == 200, retry.text
    third = retry.cookies.get("ma_refresh")
    assert third and third not in (first, lost)
    assert await refresh_with(client, third) == 200  # session continues
    assert await refresh_with(client, lost) == 401  # the unused successor was retired


async def test_old_token_after_its_successor_was_used_is_still_reuse(client: AsyncClient) -> None:
    await register(client)
    first = client.cookies.get("ma_refresh")
    assert (await client.post("/api/v1/auth/refresh")).status_code == 200
    second = client.cookies.get("ma_refresh")
    assert await refresh_with(client, second) == 200  # successor used: browser had it
    replay = await client.post("/api/v1/auth/refresh", headers={"Cookie": f"ma_refresh={first}"})
    assert replay.json()["code"] == "AUTH_TOKEN_REUSED"


async def test_refresh_and_logout_require_our_origin(client: AsyncClient) -> None:
    await register(client)
    for path in ("/api/v1/auth/refresh", "/api/v1/auth/logout"):
        r = await client.post(path, headers={"Origin": "https://evil.example"})
        assert r.status_code == 403
        assert r.json()["code"] == "ORIGIN_NOT_ALLOWED"


async def test_logout_revokes_refresh_token(client: AsyncClient) -> None:
    await register(client)
    token = client.cookies.get("ma_refresh")
    r = await client.post("/api/v1/auth/logout")
    assert r.status_code == 204
    assert "ma_refresh=" in r.headers["set-cookie"]
    assert await refresh_with(client, token) == 401


async def test_email_verification_is_single_use(
    client: AsyncClient, emails: RecordingEmailSender
) -> None:
    session = await register(client)
    assert len(emails.sent) == 1
    assert emails.sent[0].to == "student@example.com"
    token = link_token(emails)

    assert (
        await client.post("/api/v1/auth/verify-email", json={"token": token})
    ).status_code == 204
    again = await client.post("/api/v1/auth/verify-email", json={"token": token})
    assert again.status_code == 400
    assert again.json()["code"] == "TOKEN_INVALID"
    me = await client.get("/api/v1/me", headers=bearer(session["access_token"]))
    assert me.json()["email_verified"] is True


async def test_resend_verification_retires_the_previous_link(
    client: AsyncClient, emails: RecordingEmailSender
) -> None:
    session = await register(client)
    old = link_token(emails)
    r = await client.post(
        "/api/v1/auth/resend-verification", headers=bearer(session["access_token"])
    )
    assert r.status_code == 202
    new = link_token(emails)
    assert new != old
    assert (await client.post("/api/v1/auth/verify-email", json={"token": old})).status_code == 400
    assert (await client.post("/api/v1/auth/verify-email", json={"token": new})).status_code == 204


async def test_password_reset_flow_revokes_sessions(
    client: AsyncClient, emails: RecordingEmailSender
) -> None:
    await register(client)
    refresh_before = client.cookies.get("ma_refresh")

    ghost = await client.post("/api/v1/auth/forgot-password", json={"email": "ghost@example.com"})
    real = await client.post("/api/v1/auth/forgot-password", json={"email": "student@example.com"})
    assert ghost.status_code == real.status_code == 202
    assert ghost.json() == real.json()  # no account enumeration
    assert len(emails.sent) == 2  # verification + reset; nothing for the ghost

    token = link_token(emails)
    new_password = "a brand new passphrase"
    r = await client.post(
        "/api/v1/auth/reset-password", json={"token": token, "password": new_password}
    )
    assert r.status_code == 204
    old_login = await client.post(
        "/api/v1/auth/login", json={"email": "student@example.com", "password": PASSWORD}
    )
    assert old_login.status_code == 401
    assert await refresh_with(client, refresh_before) == 401
    new_login = await client.post(
        "/api/v1/auth/login", json={"email": "student@example.com", "password": new_password}
    )
    assert new_login.status_code == 200


async def test_update_profile(client: AsyncClient) -> None:
    session = await register(client)
    h = bearer(session["access_token"])
    r = await client.patch("/api/v1/me", headers=h, json={"locale": "en", "course_year": 2})
    assert r.status_code == 200
    assert r.json()["locale"] == "en"
    assert r.json()["course_year"] == 2
    bad = await client.patch("/api/v1/me", headers=h, json={"email": "x@example.com"})
    assert bad.status_code == 422  # email is not editable here


async def test_auth_rate_limit(db_settings: Settings, emails: RecordingEmailSender) -> None:
    settings = db_settings.model_copy(update={"auth_rate_limit_per_minute": 3})
    async for c in make_client(settings, emails):
        statuses = [
            (
                await c.post(
                    "/api/v1/auth/login", json={"email": "a@example.com", "password": "x" * 10}
                )
            ).status_code
            for _ in range(4)
        ]
        assert statuses == [401, 401, 401, 429]
        last = await c.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "y"})
        assert last.json()["code"] == "RATE_LIMITED"
        assert int(last.headers["retry-after"]) >= 1


async def test_page_reloads_do_not_use_up_the_login_limit(
    db_settings: Settings, emails: RecordingEmailSender
) -> None:
    settings = db_settings.model_copy(
        update={"auth_rate_limit_per_minute": 2, "refresh_rate_limit_per_minute": 3}
    )
    async for c in make_client(settings, emails):
        origin = {"Origin": settings.app_cors_origins[0]}
        refreshes = [
            (await c.post("/api/v1/auth/refresh", headers=origin)).status_code for _ in range(4)
        ]
        assert refreshes == [401, 401, 401, 429]  # no cookie → 401; own bucket runs out
        login = await c.post(
            "/api/v1/auth/login", json={"email": "a@example.com", "password": "x" * 10}
        )
        assert login.status_code == 401  # login bucket untouched by the refreshes


async def test_require_roles(db_settings: Settings, emails: RecordingEmailSender) -> None:
    extra = FastAPI()
    router = APIRouter()

    @router.get("/api/v1/_admin_only", dependencies=[Depends(require_roles("admin"))])
    async def admin_only() -> dict[str, bool]:
        return {"ok": True}

    extra.include_router(router)
    async for c in make_client(db_settings, emails, extra=extra):
        session = await register(c)
        h = bearer(session["access_token"])
        assert (await c.get("/api/v1/_admin_only")).status_code == 401
        forbidden = await c.get("/api/v1/_admin_only", headers=h)
        assert forbidden.status_code == 403
        assert forbidden.json()["code"] == "FORBIDDEN"

        # Roles are read from the database on every request, not trusted from the token.
        engine = create_engine(db_settings)
        async with create_session_factory(engine)() as s:
            s.add(UserRole(user_id=uuid.UUID(session["user"]["id"]), role_id=ROLE_IDS["admin"]))
            await s.commit()
        await engine.dispose()
        assert (await c.get("/api/v1/_admin_only", headers=h)).status_code == 200
