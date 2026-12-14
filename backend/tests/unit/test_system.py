from __future__ import annotations

from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from tests.conftest import build_app, failing_check, ok_check


async def test_health_ok(client: AsyncClient) -> None:
    res = await client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "checks": {}}


async def test_ready_ok_when_all_checks_pass(client: AsyncClient) -> None:
    res = await client.get("/api/v1/ready")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "checks": {"database": "ok", "redis": "ok"}}


async def test_ready_503_when_a_dependency_fails(settings: Settings) -> None:
    app = build_app(settings, {"database": ok_check, "redis": failing_check})
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            res = await c.get("/api/v1/ready")
    assert res.status_code == 503
    assert res.json() == {"status": "down", "checks": {"database": "ok", "redis": "fail"}}


async def test_request_id_generated_and_security_headers(client: AsyncClient) -> None:
    res = await client.get("/api/v1/health")
    assert len(res.headers["x-request-id"]) == 32
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"
    assert res.headers["content-security-policy"] == "default-src 'none'; frame-ancestors 'none'"
    assert res.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert res.headers["cross-origin-resource-policy"] == "same-origin"
    assert "strict-transport-security" not in res.headers  # only in production


async def test_dev_docs_page_has_no_api_csp(client: AsyncClient) -> None:
    res = await client.get("/api/v1/docs")
    assert res.status_code == 200
    assert "content-security-policy" not in res.headers


async def test_valid_incoming_request_id_is_echoed(client: AsyncClient) -> None:
    res = await client.get("/api/v1/health", headers={"X-Request-ID": "abc-123"})
    assert res.headers["x-request-id"] == "abc-123"


async def test_malicious_request_id_is_replaced(client: AsyncClient) -> None:
    res = await client.get("/api/v1/health", headers={"X-Request-ID": "bad\nvalue<script>"})
    assert res.headers["x-request-id"] != "bad\nvalue<script>"
    assert len(res.headers["x-request-id"]) == 32
