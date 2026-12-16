"""Quiz attempts end to end (SRS QZ-01..07) on the seeded, generated question bank."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update

from app.core.config import Settings
from app.core.db import create_engine, create_session_factory
from app.core.types import ContentStatus
from app.modules.anatomy.models import AnatomyStructure, AnatomySystem
from app.modules.models3d.models import Model3D, ModelMeshMapping
from app.modules.progress.models import StudentProgress
from app.modules.quiz import scoring
from app.modules.quiz.models import Question, QuestionType, Quiz, QuizAttempt
from app.modules.quiz.service import eligible_question_ids
from tests.integration.test_auth import bearer, register

pytestmark = pytest.mark.integration

API = "/api/v1"


async def user_headers(client: AsyncClient, email: str = "quiz@example.com") -> dict[str, str]:
    session = await register(client, email=email)
    return bearer(session["access_token"])


async def quiz_id(settings: Settings, code: str) -> str:
    engine = create_engine(settings)
    async with create_session_factory(engine)() as s:
        value = await s.scalar(select(Quiz.id).where(Quiz.code == code))
    await engine.dispose()
    return str(value)


async def correct_answer(settings: Settings, attempt_id: str, qid: str) -> dict[str, Any]:
    engine = create_engine(settings)
    async with create_session_factory(engine)() as s:
        q = await s.get(Question, uuid.UUID(qid))
        assert q is not None
        if q.type in (QuestionType.single, QuestionType.multi):
            out: dict[str, Any] = {"option_ids": [str(a.id) for a in q.answers if a.is_correct]}
        elif q.type == QuestionType.find_in_3d:
            out = {"structure_id": str(q.structure_id)}
        else:
            pairs = scoring.correct_pairs(q, uuid.UUID(attempt_id))
            out = {"pairs": [{"left": k, "right": v} for k, v in pairs.items()]}
    await engine.dispose()
    return out


async def test_quizzes_are_listed_for_guests(client: AsyncClient) -> None:
    r = await client.get(f"{API}/quizzes", params={"locale": "en"})
    assert r.status_code == 200
    codes = {q["code"]: q for q in r.json()}
    assert {"upper_limb", "carpus", "lower_limb", "mixed"} <= set(codes)
    assert codes["carpus"]["title"] == "Carpal bones"


async def test_full_attempt_scores_on_the_server(
    client: AsyncClient, db_settings: Settings
) -> None:
    h = await user_headers(client)
    carpus = await quiz_id(db_settings, "carpus")
    r = await client.post(f"{API}/quiz/attempts", json={"quiz_id": carpus}, headers=h)
    assert r.status_code == 201, r.text
    attempt = r.json()
    raw = r.text
    # QZ-02: no correctness data before submission
    assert "is_correct" not in raw and "structure_id" not in raw and "explanation" not in raw
    assert len(attempt["questions"]) == 8
    assert attempt["deadline_at"] is not None
    for q in attempt["questions"]:
        if q["type"] in ("single", "multi"):
            assert q["options"]
        if q["type"] == "find_in_3d":
            assert q["model_code"] == "demo_upper_limb"

    # US-607: starting again resumes the open attempt
    again = await client.post(f"{API}/quiz/attempts", json={"quiz_id": carpus}, headers=h)
    assert again.json()["id"] == attempt["id"]
    assert [q["id"] for q in again.json()["questions"]] == [q["id"] for q in attempt["questions"]]

    early = await client.get(f"{API}/quiz/attempts/{attempt['id']}/result", headers=h)
    assert early.status_code == 409

    for q in attempt["questions"]:
        body = await correct_answer(db_settings, attempt["id"], q["id"])
        url = f"{API}/quiz/attempts/{attempt['id']}/answers/{q['id']}"
        assert (await client.put(url, json=body, headers=h)).status_code == 204
        assert (await client.put(url, json=body, headers=h)).status_code == 204  # idempotent

    loaded = await client.get(f"{API}/quiz/attempts/{attempt['id']}", headers=h)
    assert len(loaded.json()["answers"]) == 8

    r = await client.post(f"{API}/quiz/attempts/{attempt['id']}/submit", headers=h)
    assert r.status_code == 200, r.text
    result = r.json()
    assert result["score"] == result["max_score"] == 8
    assert result["percent"] == 100
    assert result["attempt"]["status"] == "submitted"
    assert all(item["points"] == 1 for item in result["items"])
    finds = [i for i in result["items"] if i["question"]["type"] == "find_in_3d"]
    assert all(i["structure_code"] and i["correct"]["structure_id"] for i in finds)

    first = attempt["questions"][0]["id"]
    url = f"{API}/quiz/attempts/{attempt['id']}/answers/{first}"
    late = await client.put(url, json={"option_ids": []}, headers=h)
    assert late.status_code == 409
    assert (
        await client.post(f"{API}/quiz/attempts/{attempt['id']}/submit", headers=h)
    ).status_code == 409

    # QZ-06: mastery updated in the same transaction (not viewed: 0.7 x 1.0)
    engine = create_engine(db_settings)
    async with create_session_factory(engine)() as s:
        rows = list(await s.scalars(select(StudentProgress)))
    await engine.dispose()
    assert rows and all(float(p.mastery_score) == 0.7 for p in rows)

    listing = await client.get(f"{API}/quiz/attempts", headers=h)
    assert listing.json()["total"] == 1
    assert listing.json()["items"][0]["score"] == 8


async def test_wrong_and_partial_answers(client: AsyncClient, db_settings: Settings) -> None:
    h = await user_headers(client, "partial@example.com")
    r = await client.post(
        f"{API}/quiz/attempts", json={"quiz_id": await quiz_id(db_settings, "mixed")}, headers=h
    )
    attempt = r.json()
    q = next(x for x in attempt["questions"] if x["type"] in ("single", "multi"))
    url = f"{API}/quiz/attempts/{attempt['id']}/answers/{q['id']}"
    bad = await client.put(url, json={"option_ids": [str(uuid.uuid4())]}, headers=h)
    assert bad.status_code == 422
    assert bad.json()["code"] == "INVALID_ANSWER"
    wrong_shape = await client.put(url, json={"structure_id": str(uuid.uuid4())}, headers=h)
    assert wrong_shape.status_code == 422
    unknown_field = await client.put(url, json={"is_correct": True}, headers=h)
    assert unknown_field.status_code == 422

    result = (await client.post(f"{API}/quiz/attempts/{attempt['id']}/submit", headers=h)).json()
    assert result["score"] == 0
    assert result["max_score"] == 15
    assert all(i["given"] is None for i in result["items"])


async def test_deadline_and_ownership(client: AsyncClient, db_settings: Settings) -> None:
    h = await user_headers(client, "late@example.com")
    r = await client.post(
        f"{API}/quiz/attempts", json={"quiz_id": await quiz_id(db_settings, "carpus")}, headers=h
    )
    attempt = r.json()
    engine = create_engine(db_settings)
    async with engine.begin() as conn:
        await conn.execute(
            update(QuizAttempt)
            .where(QuizAttempt.id == uuid.UUID(attempt["id"]))
            .values(
                started_at=datetime.now(UTC) - timedelta(minutes=20),
                deadline_at=datetime.now(UTC) - timedelta(seconds=10),
            )
        )
    await engine.dispose()
    q = attempt["questions"][0]
    late = await client.put(
        f"{API}/quiz/attempts/{attempt['id']}/answers/{q['id']}",
        json=await correct_answer(db_settings, attempt["id"], q["id"]),
        headers=h,
    )
    assert late.status_code == 409
    assert late.json()["code"] == "ATTEMPT_EXPIRED"
    loaded = await client.get(f"{API}/quiz/attempts/{attempt['id']}", headers=h)
    assert loaded.json()["status"] == "expired"
    result = (await client.get(f"{API}/quiz/attempts/{attempt['id']}/result", headers=h)).json()
    # capped at the deadline (20 min - 10 s), not counted up to now
    assert 1180 <= result["duration_sec"] <= 1191

    other = await user_headers(client, "other@example.com")
    assert (
        await client.get(f"{API}/quiz/attempts/{attempt['id']}", headers=other)
    ).status_code == 404
    unknown = await client.post(
        f"{API}/quiz/attempts", json={"quiz_id": str(uuid.uuid4())}, headers=other
    )
    assert unknown.status_code == 404
    assert (await client.get(f"{API}/quiz/attempts")).status_code == 401


async def test_skeleton_quizzes_ask_find_in_3d_only_for_meshes_of_the_model(
    db_settings: Settings,
) -> None:
    """Skeleton-region quizzes use the `skeleton` model; find_in_3d questions are limited to
    structures with a mesh in it, so without the model (ADR-027) only text questions remain."""
    engine = create_engine(db_settings)
    async with create_session_factory(engine)() as s:
        model = await s.scalar(select(Model3D).where(Model3D.code == "skeleton"))
        mapped = set(
            await s.scalars(
                select(ModelMeshMapping.structure_id).where(
                    ModelMeshMapping.model_id == (model.id if model else None)
                )
            )
        )
        for code in ("lower_limb", "skull", "vertebral_column", "thorax"):
            quiz = await s.scalar(select(Quiz).where(Quiz.code == code))
            assert quiz is not None
            assert quiz.model_code == "skeleton"
            ids = await eligible_question_ids(s, quiz, [ContentStatus.draft])
            questions = list(await s.scalars(select(Question).where(Question.id.in_(ids))))
            assert questions
            find = [q for q in questions if q.type == QuestionType.find_in_3d]
            assert all(q.structure_id in mapped for q in find)
            if model is None:
                assert find == []
            else:
                assert find, code
            # A server without the model: same quiz, no 3D questions (not committed).
            quiz.model_code = "not_installed"
            ids = await eligible_question_ids(s, quiz, [ContentStatus.draft])
            types = set(await s.scalars(select(Question.type).where(Question.id.in_(ids))))
            assert types and QuestionType.find_in_3d not in types
            await s.rollback()
    await engine.dispose()


async def test_quizzes_keep_bones_and_muscles_apart(db_settings: Settings) -> None:
    """Bone quizzes ask only about bones, the muscle quiz only about muscles (ADR-062)."""
    engine = create_engine(db_settings)
    async with create_session_factory(engine)() as s:
        for code, system in (
            ("upper_limb", "skeletal"),
            ("lower_limb", "skeletal"),
            ("upper_limb_muscles", "muscular"),
            ("lower_limb_muscles", "muscular"),
            ("trunk_muscles", "muscular"),
            ("head_neck_muscles", "muscular"),
            ("landmarks", "landmark"),
            ("organs", "visceral"),
            ("vessels", "vascular"),
        ):
            quiz = await s.scalar(select(Quiz).where(Quiz.code == code))
            assert quiz is not None
            ids = await eligible_question_ids(s, quiz, [ContentStatus.draft])
            structures = set(
                await s.scalars(
                    select(AnatomySystem.code)
                    .join(AnatomyStructure, AnatomyStructure.system_id == AnatomySystem.id)
                    .join(Question, Question.structure_id == AnatomyStructure.id)
                    .where(Question.id.in_(ids))
                )
            )
            assert structures == {system}, code
        muscles = await s.scalar(select(Quiz).where(Quiz.code == "upper_limb_muscles"))
        assert muscles is not None and muscles.model_code == "musculoskeletal"
    await engine.dispose()
