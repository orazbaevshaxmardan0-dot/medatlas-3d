"""Progress, dashboard, bookmarks, content reports and account deletion/export."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from app.core.config import Settings
from app.core.db import create_engine, create_session_factory
from app.modules.anatomy.models import AnatomyStructure
from app.modules.users.account import purge_deleted
from app.modules.users.models import User
from tests.integration.test_auth import PASSWORD, bearer, register

pytestmark = pytest.mark.integration

API = "/api/v1"


async def structure_ids(client: AsyncClient, n: int = 2) -> list[str]:
    r = await client.get(f"{API}/structures", params={"region": "upper_limb"})
    return [s["id"] for s in r.json()[:n]]


async def test_views_feed_the_dashboard(client: AsyncClient) -> None:
    h = bearer((await register(client, email="dash@example.com"))["access_token"])
    empty = (await client.get(f"{API}/progress/summary", params={"locale": "en"}, headers=h)).json()
    assert empty["structures_viewed"] == 0 and empty["quizzes_taken"] == 0
    assert empty["structures_total"] == 119 + 137 + 24 + 25 + 52
    assert len(empty["weekly_time"]) == 7
    kinds = [r["kind"] for r in empty["recommendations"]]
    assert kinds[0] == "take_quiz" and "explore_model" in kinds

    a, b = await structure_ids(client)
    body = {
        "items": [
            {"structure_id": a, "seconds": 30},
            {"structure_id": a, "seconds": 10},
            {"structure_id": b, "seconds": 5},
        ]
    }
    assert (await client.post(f"{API}/progress/views", json=body, headers=h)).status_code == 204
    s = (await client.get(f"{API}/progress/summary", params={"locale": "en"}, headers=h)).json()
    assert s["structures_viewed"] == 2
    assert s["time_spent_sec"] == 45
    assert s["weekly_time"][-1]["seconds"] == 45
    assert s["overall_mastery"] == pytest.approx(
        round(2 * 0.3 / (119 + 137 + 24 + 25 + 52), 3), abs=0.001
    )
    assert {g["name"] for g in s["groups"]} >= {"Carpus", "Tarsus"}

    unknown = {"items": [{"structure_id": str(uuid.uuid4()), "seconds": 1}]}
    assert (await client.post(f"{API}/progress/views", json=unknown, headers=h)).status_code == 404
    too_long = {"items": [{"structure_id": a, "seconds": 3601}]}
    assert (await client.post(f"{API}/progress/views", json=too_long, headers=h)).status_code == 422


async def test_bookmarks(client: AsyncClient) -> None:
    h = bearer((await register(client, email="bm@example.com"))["access_token"])
    a, _ = await structure_ids(client)
    assert (await client.put(f"{API}/bookmarks/{a}", headers=h)).status_code == 204
    assert (await client.put(f"{API}/bookmarks/{a}", headers=h)).status_code == 204
    listed = (await client.get(f"{API}/bookmarks", headers=h)).json()
    assert [x["id"] for x in listed] == [a]
    assert (await client.delete(f"{API}/bookmarks/{a}", headers=h)).status_code == 204
    assert (await client.get(f"{API}/bookmarks", headers=h)).json() == []
    missing = await client.put(f"{API}/bookmarks/{uuid.uuid4()}", headers=h)
    assert missing.status_code == 404


async def test_content_report(client: AsyncClient) -> None:
    h = bearer((await register(client, email="report@example.com"))["access_token"])
    a, _ = await structure_ids(client)
    ok = {"entity_type": "structure", "entity_id": a, "comment": "Lotincha nomda xato bor"}
    assert (await client.post(f"{API}/feedback", json=ok, headers=h)).status_code == 201
    missing = {**ok, "entity_id": str(uuid.uuid4())}
    assert (await client.post(f"{API}/feedback", json=missing, headers=h)).status_code == 404
    short = {**ok, "comment": "xato"}
    assert (await client.post(f"{API}/feedback", json=short, headers=h)).status_code == 422


async def test_export_delete_and_purge(client: AsyncClient, db_settings: Settings) -> None:
    session = await register(client, email="gone@example.com")
    h = bearer(session["access_token"])
    a, _ = await structure_ids(client)
    await client.post(
        f"{API}/progress/views", json={"items": [{"structure_id": a, "seconds": 3}]}, headers=h
    )
    export = await client.get(f"{API}/me/export", headers=h)
    assert export.status_code == 200
    assert "attachment" in export.headers["content-disposition"]
    data = export.json()
    assert data["profile"]["email"] == "gone@example.com"
    assert data["progress"][0]["view_count"] == 1

    wrong = await client.request("DELETE", f"{API}/me", json={"password": "nope"}, headers=h)
    assert wrong.status_code == 403
    ok = await client.request("DELETE", f"{API}/me", json={"password": PASSWORD}, headers=h)
    assert ok.status_code == 204
    assert (await client.get(f"{API}/me", headers=h)).status_code == 401
    login = await client.post(
        f"{API}/auth/login", json={"email": "gone@example.com", "password": PASSWORD}
    )
    assert login.status_code == 401
    # the e-mail is free again for a new account
    await register(client, email="gone@example.com")

    engine = create_engine(db_settings)
    async with create_session_factory(engine)() as s:
        deleted = await s.scalar(select(User).where(User.deleted_at.is_not(None)))
        assert deleted is not None and deleted.email.endswith("@deleted.invalid")
        assert await purge_deleted(s) == 0  # within the 30-day window
        assert await purge_deleted(s, now=datetime.now(UTC) + timedelta(days=31)) == 1
        left = await s.scalar(select(func.count()).select_from(User))
        assert left == 1
        assert (
            await s.scalar(select(func.count()).select_from(AnatomyStructure))
            == 119 + 137 + 24 + 25 + 52
        )
    await engine.dispose()
