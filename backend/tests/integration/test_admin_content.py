"""Content admin (PRD US-801, US-804..807) and pilot feedback (Phase 10)."""

from __future__ import annotations

import csv
import io
import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import delete, select, text

from app.core.config import Settings
from app.core.db import create_engine, create_session_factory
from app.core.types import uuid7
from app.modules.audit.models import AuditLog
from app.modules.feedback.models import ProductFeedback
from app.modules.quiz.models import Question, Quiz
from app.modules.users.models import User
from tests.integration.test_admin import user_with
from tests.integration.test_auth import PASSWORD, bearer, register

pytestmark = pytest.mark.integration

API = "/api/v1"


async def _audit_actions(settings: Settings) -> list[str]:
    engine = create_engine(settings)
    async with create_session_factory(engine)() as s:
        rows = list(await s.scalars(select(AuditLog.action).order_by(AuditLog.id)))
    await engine.dispose()
    return rows


async def _structure(client: AsyncClient, h: dict[str, str], q: str) -> dict[str, Any]:
    page = (await client.get(f"{API}/admin/structures", params={"q": q}, headers=h)).json()
    assert page["total"] >= 1
    return dict(page["items"][0])


async def test_students_cannot_use_content_admin(client: AsyncClient) -> None:
    h = bearer((await register(client, email="student@example.com"))["access_token"])
    for method, path in (
        ("GET", "/admin/references"),
        ("POST", "/admin/references"),
        ("GET", "/admin/models"),
        ("GET", "/admin/knowledge"),
        ("POST", "/admin/knowledge/reindex"),
        ("POST", "/admin/questions"),
        ("GET", "/admin/product-feedback"),
        ("GET", "/admin/product-feedback/export.csv"),
    ):
        r = await client.request(method, API + path, headers=h, json={})
        assert r.status_code == 403, (method, path, r.status_code)


async def test_structure_fields_are_edited_with_audit(
    client: AsyncClient, db_settings: Settings
) -> None:
    h = await user_with(client, db_settings, "rev@example.com", "content_reviewer")
    s = await _structure(client, h, "scaphoideum")
    url = f"{API}/admin/structures/{s['id']}"
    try:
        r = await client.patch(url, json={"latin_name": "Os scaphoideum (test)"}, headers=h)
        assert r.status_code == 200, r.text
        assert r.json()["latin_name"] == "Os scaphoideum (test)"
        # code and side are keys for 3D mappings and quizzes: not editable
        assert (await client.patch(url, json={"code": "x"}, headers=h)).status_code == 422
        assert (await client.patch(url, json={"latin_name": None}, headers=h)).status_code == 422
        assert "structure.update" in await _audit_actions(db_settings)
    finally:
        await client.patch(url, json={"latin_name": s["latin_name"]}, headers=h)


async def test_reference_crud_and_links(client: AsyncClient, db_settings: Settings) -> None:
    h = await user_with(client, db_settings, "rev@example.com", "content_reviewer")
    body = {
        "title": "Test Atlas of Anatomy",
        "authors": "A. Author",
        "year": 2020,
        "url": "https://example.org/atlas",
        "license": "CC BY 4.0",
        "is_open_license": True,
    }
    created = await client.post(f"{API}/admin/references", json=body, headers=h)
    assert created.status_code == 201, created.text
    ref = created.json()
    assert ref["status"] == "draft" and ref["structure_count"] == 0
    assert (
        await client.post(
            f"{API}/admin/references", json={**body, "url": "javascript:x"}, headers=h
        )
    ).status_code == 422

    listed = await client.get(f"{API}/admin/references", params={"q": "Test Atlas"}, headers=h)
    assert [r["id"] for r in listed.json()["items"]] == [ref["id"]]

    s = await _structure(client, h, "lunatum")
    links = f"{API}/admin/structures/{s['id']}/references"
    before = (await client.get(links, headers=h)).json()
    keep = [{"reference_id": x["reference_id"], "pages": x["pages"]} for x in before]
    try:
        put = await client.put(
            links,
            json={"items": [*keep, {"reference_id": ref["id"], "pages": "12-14"}]},
            headers=h,
        )
        assert put.status_code == 200, put.text
        assert {"reference_id": ref["id"], "title": body["title"], "pages": "12-14"} in put.json()

        busy = await client.delete(f"{API}/admin/references/{ref['id']}", headers=h)
        assert busy.status_code == 409 and busy.json()["code"] == "REFERENCE_IN_USE"

        unknown = {"items": [{"reference_id": str(uuid.uuid4())}]}
        assert (await client.put(links, json=unknown, headers=h)).status_code == 404
    finally:
        await client.put(links, json={"items": keep}, headers=h)

    updated = await client.put(
        f"{API}/admin/references/{ref['id']}", json={**body, "edition": "2nd"}, headers=h
    )
    assert updated.json()["edition"] == "2nd" and updated.json()["status"] == "draft"
    assert (
        await client.delete(f"{API}/admin/references/{ref['id']}", headers=h)
    ).status_code == 204
    actions = await _audit_actions(db_settings)
    for action in ("reference.create", "structure.references", "reference.update"):
        assert action in actions


def _single(structure_id: str | None = None, correct: int = 0) -> dict[str, Any]:
    return {
        "type": "single",
        "structure_id": structure_id,
        "difficulty": 2,
        "prompt": {"uz": "Qaysi suyak?", "en": "Which bone?"},
        "explanation": {"uz": "Izoh", "en": "Explanation"},
        "answers": [
            {"content": {"uz": f"Javob {n}", "en": f"Answer {n}"}, "is_correct": n == correct}
            for n in range(3)
        ],
    }


async def _delete_question(settings: Settings, qid: str) -> None:
    engine = create_engine(settings)
    async with engine.begin() as conn:
        await conn.execute(text("DELETE FROM attempt_questions WHERE question_id = :q"), {"q": qid})
        await conn.execute(delete(Question).where(Question.id == uuid.UUID(qid)))
    await engine.dispose()


async def _answered_by_someone(settings: Settings, qid: str, email: str) -> None:
    """A quiz attempt that contains the question (as if a student had taken it)."""
    engine = create_engine(settings)
    async with create_session_factory(engine)() as s:
        user = await s.scalar(select(User).where(User.email == email))
        quiz = await s.scalar(select(Quiz).limit(1))
        assert user is not None and quiz is not None
        attempt_id = uuid7()
        await s.execute(
            text("INSERT INTO quiz_attempts (id, user_id, quiz_id) VALUES (:id, :u, :q)"),
            {"id": attempt_id, "u": user.id, "q": quiz.id},
        )
        await s.execute(
            text(
                "INSERT INTO attempt_questions (attempt_id, question_id, position) "
                "VALUES (:a, :q, 1)"
            ),
            {"a": attempt_id, "q": uuid.UUID(qid)},
        )
        await s.commit()
    await engine.dispose()


async def test_question_editor(client: AsyncClient, db_settings: Settings) -> None:
    h = await user_with(client, db_settings, "rev@example.com", "content_reviewer")
    url = f"{API}/admin/questions"

    two_correct = _single()
    two_correct["answers"][1]["is_correct"] = True
    assert (await client.post(url, json=two_correct, headers=h)).status_code == 422
    no_target = {"type": "find_in_3d", "prompt": {"uz": "Toping", "en": "Find"}}
    assert (await client.post(url, json=no_target, headers=h)).status_code == 422

    created = await client.post(url, json=_single(), headers=h)
    assert created.status_code == 201, created.text
    q = created.json()
    qid = q["id"]
    try:
        assert q["status"] == "draft" and len(q["answers"]) == 3 and q["answers"][0]["is_correct"]

        # Wording of existing answers can always change; ids are kept.
        edit = _single()
        for a, old in zip(edit["answers"], q["answers"], strict=True):
            a["id"] = old["id"]
        edit["answers"][0]["content"] = {"uz": "Tahrirlangan", "en": "Edited"}
        await _answered_by_someone(db_settings, qid, "rev@example.com")
        ok = await client.put(f"{url}/{qid}", json=edit, headers=h)
        assert ok.status_code == 200, ok.text
        assert [a["id"] for a in ok.json()["answers"]] == [a["id"] for a in q["answers"]]
        assert ok.json()["answers"][0]["content"]["en"] == "Edited"

        # Which answer is correct decides past scores: refused once students answered.
        moved = {
            **edit,
            "answers": [{**a, "is_correct": i == 1} for i, a in enumerate(edit["answers"])],
        }
        refused = await client.put(f"{url}/{qid}", json=moved, headers=h)
        assert refused.status_code == 409 and refused.json()["code"] == "QUESTION_IN_USE"
        fewer = {**edit, "answers": edit["answers"][:2]}
        assert (await client.put(f"{url}/{qid}", json=fewer, headers=h)).status_code == 409

        foreign = {
            **edit,
            "answers": [{**edit["answers"][0], "id": str(uuid.uuid4())}, *edit["answers"][1:]],
        }
        assert (await client.put(f"{url}/{qid}", json=foreign, headers=h)).status_code == 422
    finally:
        await _delete_question(db_settings, qid)

    match = {
        "type": "match",
        "prompt": {"uz": "Moslang", "en": "Match"},
        "match_pairs": [
            {"left": {"uz": "Os A", "en": "Os A"}, "right": {"uz": "A", "en": "A"}},
            {"left": {"uz": "Os B", "en": "Os B"}, "right": {"uz": "B", "en": "B"}},
        ],
    }
    m = await client.post(url, json=match, headers=h)
    assert m.status_code == 201, m.text
    try:
        assert [p["id"] for p in m.json()["match_pairs"]] == ["p1", "p2"]
        assert "question.create" in await _audit_actions(db_settings)
    finally:
        await _delete_question(db_settings, m.json()["id"])


async def test_models_and_mesh_mapping(client: AsyncClient, db_settings: Settings) -> None:
    reviewer = await user_with(client, db_settings, "rev@example.com", "content_reviewer")
    admin = await user_with(client, db_settings, "admin@example.com", "admin")
    models = (await client.get(f"{API}/admin/models", headers=reviewer)).json()
    assert models, "seeded demo model expected"
    model = models[0]
    assert model["mapped_meshes"] == len(model["mappings"]) > 0
    assert model["license"] and model["attribution_text"]
    first = model["mappings"][0]
    other = next(m for m in model["mappings"] if m["structure_id"] != first["structure_id"])
    url = f"{API}/admin/models/{model['id']}/mappings/{first['mesh_key']}"

    body = {"structure_id": other["structure_id"]}
    assert (await client.put(url, json=body, headers=reviewer)).status_code == 403
    try:
        r = await client.put(url, json=body, headers=admin)
        assert r.status_code == 200, r.text
        changed = next(m for m in r.json()["mappings"] if m["mesh_key"] == first["mesh_key"])
        assert changed["structure_code"] == other["structure_code"]
        missing = f"{API}/admin/models/{model['id']}/mappings/no.such.mesh"
        assert (await client.put(missing, json=body, headers=admin)).status_code == 404
    finally:
        await client.put(url, json={"structure_id": first["structure_id"]}, headers=admin)
    assert "model.mapping" in await _audit_actions(db_settings)


async def test_knowledge_status_and_reindex(client: AsyncClient, db_settings: Settings) -> None:
    reviewer = await user_with(client, db_settings, "rev@example.com", "content_reviewer")
    admin = await user_with(client, db_settings, "admin@example.com", "admin")
    assert (
        await client.post(f"{API}/admin/knowledge/reindex", headers=reviewer)
    ).status_code == 403

    first = await client.post(f"{API}/admin/knowledge/reindex", headers=admin)
    assert first.status_code == 200, first.text
    again = (await client.post(f"{API}/admin/knowledge/reindex", headers=admin)).json()
    # Incremental: nothing changed since the first run.
    assert again["documents"] == first.json()["documents"] == again["unchanged"] > 0
    assert again["embedded"] == 0

    status = (await client.get(f"{API}/admin/knowledge", headers=reviewer)).json()
    assert status["documents"] >= again["documents"] and status["chunks"] > 0
    assert status["last_indexed_at"] and status["embedding_model"] == "fake"
    assert "knowledge.reindex" in await _audit_actions(db_settings)


async def test_pilot_feedback(client: AsyncClient, db_settings: Settings) -> None:
    session = await register(client, email="pilot@example.com")
    student = bearer(session["access_token"])
    post = f"{API}/feedback/product"
    ok = await client.post(
        post,
        json={
            "category": "idea",
            "rating": 4,
            "message": "=HYPERLINK(1) foydali",
            "page": "/explorer?x=1",
        },
        headers=student,
    )
    assert ok.status_code == 201, ok.text
    assert (
        await client.post(post, json={"category": "bug", "message": "Ishlamadi"}, headers=student)
    ).status_code == 201
    bad = await client.post(post, json={"category": "spam", "message": "x" * 5}, headers=student)
    assert bad.status_code == 422
    assert (await client.post(post, json={"category": "bug", "message": "abc"})).status_code == 401

    reviewer = await user_with(client, db_settings, "rev@example.com", "content_reviewer")
    admin = await user_with(client, db_settings, "admin@example.com", "admin")
    page = (await client.get(f"{API}/admin/product-feedback", headers=reviewer)).json()
    assert page["total"] == 2
    assert page["summary"] == {
        "total": 2,
        "open": 2,
        "rated": 1,
        "average_rating": 4.0,
        "by_category": {"idea": 1, "bug": 1},
    }
    idea = next(i for i in page["items"] if i["category"] == "idea")
    assert idea["page"] == "/explorer" and idea["locale"] == "uz"

    done = await client.patch(
        f"{API}/admin/product-feedback/{idea['id']}",
        json={"status": "resolved", "resolution_note": "Rejaga qo'shildi"},
        headers=reviewer,
    )
    assert done.json()["status"] == "resolved"
    only_open = (
        await client.get(
            f"{API}/admin/product-feedback", params={"status": "open"}, headers=reviewer
        )
    ).json()
    assert only_open["total"] == 1

    assert (
        await client.get(f"{API}/admin/product-feedback/export.csv", headers=reviewer)
    ).status_code == 403
    export = await client.get(f"{API}/admin/product-feedback/export.csv", headers=admin)
    assert export.status_code == 200
    assert export.headers["content-type"].startswith("text/csv")
    rows = list(csv.DictReader(io.StringIO(export.text.lstrip("﻿"))))
    assert len(rows) == 2 and "pilot@example.com" not in export.text
    assert {r["message"] for r in rows} == {"'=HYPERLINK(1) foydali", "Ishlamadi"}

    # Deleting the account keeps the feedback but drops the link to the person.
    deleted = await client.request(
        "DELETE", f"{API}/me", json={"password": PASSWORD}, headers=student
    )
    assert deleted.status_code == 204, deleted.text
    engine = create_engine(db_settings)
    async with create_session_factory(engine)() as s:
        owners = list(await s.scalars(select(ProductFeedback.user_id)))
        assert len(owners) == 2 and owners == [None, None]
    await engine.dispose()
