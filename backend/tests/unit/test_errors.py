from __future__ import annotations

from fastapi import Query
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.core.errors import AppError
from tests.conftest import build_app


def _app_with_test_routes(settings: Settings):  # type: ignore[no-untyped-def]
    app = build_app(settings)

    @app.get("/api/v1/_test/app-error")
    async def app_error() -> None:
        raise AppError(409, "EMAIL_TAKEN", "Email already registered")

    @app.get("/api/v1/_test/validate")
    async def validate(n: int = Query(..., ge=1)) -> dict[str, int]:
        return {"n": n}

    @app.get("/api/v1/_test/boom")
    async def boom() -> None:
        raise RuntimeError("secret internal detail")

    return app


async def _client(settings: Settings) -> AsyncClient:
    app = _app_with_test_routes(settings)
    # raise_app_exceptions=False: let the 500 handler answer like in production
    return AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False), base_url="http://test"
    )


async def test_not_found_is_problem_json(settings: Settings) -> None:
    async with await _client(settings) as c:
        res = await c.get("/api/v1/does-not-exist")
    assert res.status_code == 404
    assert res.headers["content-type"].startswith("application/problem+json")
    body = res.json()
    assert body["code"] == "NOT_FOUND"
    assert body["status"] == 404
    assert body["instance"] == "/api/v1/does-not-exist"


async def test_app_error_uses_its_code(settings: Settings) -> None:
    async with await _client(settings) as c:
        res = await c.get("/api/v1/_test/app-error")
    body = res.json()
    assert res.status_code == 409
    assert body["code"] == "EMAIL_TAKEN"
    assert body["type"].endswith("/email-taken")
    assert body["detail"] == "Email already registered"


async def test_validation_error_lists_fields_without_echoing_input(settings: Settings) -> None:
    async with await _client(settings) as c:
        res = await c.get("/api/v1/_test/validate", params={"n": "-5"})
    body = res.json()
    assert res.status_code == 422
    assert body["code"] == "VALIDATION_ERROR"
    assert body["errors"][0]["loc"] == ["query", "n"]
    assert "-5" not in res.text


async def test_unhandled_error_hides_internals(settings: Settings) -> None:
    async with await _client(settings) as c:
        res = await c.get("/api/v1/_test/boom")
    assert res.status_code == 500
    assert res.json()["code"] == "INTERNAL_ERROR"
    assert "secret internal detail" not in res.text
