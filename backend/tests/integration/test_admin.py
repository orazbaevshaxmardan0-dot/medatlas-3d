"""Content review workflow and minimal admin (SRS §3.9, PRD E8)."""

from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import delete, select, text

from app.core.config import Settings
from app.core.db import create_engine, create_session_factory
from app.modules.anatomy.models import AnatomyTranslation, ContentVersion
from app.modules.users.models import Role, User, UserRole
from tests.integration.test_auth import bearer, register

pytestmark = pytest.mark.integration

API = "/api/v1"


async def user_with(
    client: AsyncClient, settings: Settings, email: str, *roles: str
) -> dict[str, str]:
    session = await register(client, email=email)
    engine = create_engine(settings)
    async with create_session_factory(engine)() as s:
        user = await s.scalar(select(User).where(User.email == email))
        assert user is not None
        for code in roles:
            role = await s.scalar(select(Role).where(Role.code == code))
            assert role is not None
            s.add(UserRole(user_id=user.id, role_id=role.id))
        await s.commit()
    await engine.dispose()
    return bearer(session["access_token"])


async def restore_question(settings: Settings, qid: str) -> None:
    engine = create_engine(settings)
    async with engine.begin() as conn:
        await conn.execute(
            text(
                "UPDATE questions SET status = 'draft', version = 1, updated_by = NULL, "
                "reviewed_by = NULL, reviewed_at = NULL WHERE id = :id"
            ),
            {"id": qid},
        )
        await conn.execute(delete(ContentVersion).where(ContentVersion.entity_id == uuid.UUID(qid)))
    await engine.dispose()


async def test_students_are_forbidden(client: AsyncClient) -> None:
    h = bearer((await register(client, email="student@example.com"))["access_token"])
    for path in ("/admin/review-queue", "/admin/questions", "/admin/users", "/admin/audit-logs"):
        assert (await client.get(API + path, headers=h)).status_code == 403
    assert (await client.get(API + "/admin/review-queue")).status_code == 401


async def test_question_review_with_four_eyes(client: AsyncClient, db_settings: Settings) -> None:
    alice = await user_with(client, db_settings, "alice@example.com", "content_reviewer")
    bob = await user_with(client, db_settings, "bob@example.com", "content_reviewer")
    page = (
        await client.get(f"{API}/admin/questions", params={"type": "single"}, headers=alice)
    ).json()
    assert page["total"] > 0
    q = page["items"][0]
    qid = q["id"]
    assert q["status"] == "draft" and q["answers"]
    try:
        patched = await client.patch(
            f"{API}/admin/questions/{qid}",
            json={"difficulty": 3, "prompt": {"uz": "Savol matni?", "en": "Question text?"}},
            headers=alice,
        )
        assert patched.status_code == 200, patched.text
        assert patched.json()["difficulty"] == 3

        wf = f"{API}/admin/workflow/question/{qid}"
        early = await client.post(f"{wf}/approve", headers=bob)
        assert early.status_code == 409  # still draft
        assert (await client.post(f"{wf}/submit", headers=alice)).json()["status"] == "in_review"

        queue = (await client.get(f"{API}/admin/review-queue", headers=bob)).json()
        assert [i["entity_id"] for i in queue["items"]] == [qid]

        own = await client.post(f"{wf}/approve", headers=alice)
        assert own.status_code == 403 and own.json()["code"] == "FOUR_EYES"
        ok = await client.post(f"{wf}/approve", json={"comment": "OK"}, headers=bob)
        assert ok.json()["status"] == "approved"
        assert (await client.post(f"{wf}/archive", headers=bob)).status_code == 403  # admin only

        # editing approved content returns it to draft with a new version
        again = await client.patch(
            f"{API}/admin/questions/{qid}", json={"difficulty": 2}, headers=bob
        )
        assert again.json()["status"] == "draft" and again.json()["version"] == 2

        engine = create_engine(db_settings)
        async with create_session_factory(engine)() as s:
            versions = list(
                await s.scalars(
                    select(ContentVersion).where(ContentVersion.entity_id == uuid.UUID(qid))
                )
            )
        await engine.dispose()
        assert len(versions) == 1 and versions[0].snapshot["prompt"]["en"] == "Question text?"
    finally:
        await restore_question(db_settings, qid)


async def test_translation_edit_and_feedback_queue(
    client: AsyncClient, db_settings: Settings
) -> None:
    reviewer = await user_with(client, db_settings, "rev@example.com", "content_reviewer")
    student = bearer((await register(client, email="stud@example.com"))["access_token"])
    found = (
        await client.get(f"{API}/admin/structures", params={"q": "lunat"}, headers=reviewer)
    ).json()
    assert found["total"] == 1
    structure = found["items"][0]
    assert {t["locale"] for t in structure["translations"]} == {"en", "uz"}
    try:
        r = await client.put(
            f"{API}/admin/structures/{structure['id']}/translations/ru",
            json={"name": "Полулунная кость", "synonyms": []},
            headers=reviewer,
        )
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "draft" and r.json()["version"] == 1
    finally:
        engine = create_engine(db_settings)
        async with engine.begin() as conn:
            await conn.execute(
                delete(AnatomyTranslation).where(
                    AnatomyTranslation.structure_id == uuid.UUID(structure["id"]),
                    AnatomyTranslation.locale == "ru",
                )
            )
        await engine.dispose()

    report = {"entity_type": "structure", "entity_id": structure["id"], "comment": "Rasm noto'g'ri"}
    assert (await client.post(f"{API}/feedback", json=report, headers=student)).status_code == 201
    queue = (
        await client.get(f"{API}/admin/feedback", params={"status": "open"}, headers=reviewer)
    ).json()
    assert queue["total"] == 1
    fid = queue["items"][0]["id"]
    done = await client.patch(
        f"{API}/admin/feedback/{fid}",
        json={"status": "resolved", "resolution_note": "Tuzatildi"},
        headers=reviewer,
    )
    assert done.json()["status"] == "resolved"
    assert (
        await client.get(f"{API}/admin/feedback", params={"status": "open"}, headers=reviewer)
    ).json()["total"] == 0


async def test_admin_users_and_audit(client: AsyncClient, db_settings: Settings) -> None:
    admin = await user_with(client, db_settings, "admin@example.com", "admin")
    await register(client, email="target@example.com")
    users = (await client.get(f"{API}/admin/users", params={"q": "target"}, headers=admin)).json()
    assert users["total"] == 1
    target = users["items"][0]
    r = await client.patch(
        f"{API}/admin/users/{target['id']}",
        json={"roles": ["student", "content_reviewer"], "is_active": False},
        headers=admin,
    )
    assert r.status_code == 200
    assert r.json()["roles"] == ["content_reviewer", "student"] and r.json()["is_active"] is False

    me = (await client.get(f"{API}/me", headers=admin)).json()
    lockout = await client.patch(
        f"{API}/admin/users/{me['id']}", json={"roles": ["student"]}, headers=admin
    )
    assert lockout.status_code == 409

    logs = (
        await client.get(f"{API}/admin/audit-logs", params={"entity_type": "user"}, headers=admin)
    ).json()
    assert "user.admin_update" in {log["action"] for log in logs["items"]}
    bad = await client.post(f"{API}/admin/workflow/question/{uuid.uuid4()}/approve", headers=admin)
    assert bad.status_code == 404
