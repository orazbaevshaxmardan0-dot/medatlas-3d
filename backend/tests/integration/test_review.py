"""Spaced repetition of missed questions (ADR-070) on the seeded question bank."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update

from app.core.config import Settings
from app.core.db import create_engine, create_session_factory
from app.modules.quiz import scoring
from app.modules.quiz.models import Question, QuestionType, ReviewCard
from tests.integration.test_auth import PASSWORD
from tests.integration.test_quiz import correct_answer, quiz_id, user_headers

pytestmark = pytest.mark.integration

API = "/api/v1"


async def wrong_answer(settings: Settings, attempt_id: str, qid: str) -> dict[str, Any]:
    engine = create_engine(settings)
    async with create_session_factory(engine)() as s:
        q = await s.get(Question, uuid.UUID(qid))
        assert q is not None
        if q.type in (QuestionType.single, QuestionType.multi):
            out: dict[str, Any] = {
                "option_ids": [str(next(a.id for a in q.answers if not a.is_correct))]
            }
        elif q.type == QuestionType.find_in_3d:
            out = {"structure_id": str(uuid.uuid4())}
        else:  # match: every left item paired with the next item's right side
            pairs = list(scoring.correct_pairs(q, uuid.UUID(attempt_id)).items())
            rights = [r for _, r in pairs]
            out = {
                "pairs": [
                    {"left": left, "right": rights[(i + 1) % len(rights)]}
                    for i, (left, _) in enumerate(pairs)
                ]
            }
    await engine.dispose()
    return out


async def answer_all(
    client: AsyncClient,
    settings: Settings,
    h: dict[str, str],
    attempt: dict[str, Any],
    *,
    right: bool,
    skip: int = 0,
) -> dict[str, Any]:
    """Answer every question but the last `skip`, then submit; returns the result."""
    questions = attempt["questions"][: len(attempt["questions"]) - skip]
    for q in questions:
        make = correct_answer if right else wrong_answer
        body = await make(settings, attempt["id"], q["id"])
        url = f"{API}/quiz/attempts/{attempt['id']}/answers/{q['id']}"
        assert (await client.put(url, json=body, headers=h)).status_code == 204
    r = await client.post(f"{API}/quiz/attempts/{attempt['id']}/submit", headers=h)
    assert r.status_code == 200, r.text
    return dict(r.json())


async def cards(settings: Settings) -> list[ReviewCard]:
    engine = create_engine(settings)
    async with create_session_factory(engine)() as s:
        rows = list(await s.scalars(select(ReviewCard).order_by(ReviewCard.question_id)))
    await engine.dispose()
    return rows


async def test_missed_questions_come_back_in_leitner_boxes(
    client: AsyncClient, db_settings: Settings
) -> None:
    h = await user_headers(client, "review@example.com")
    assert (await client.get(f"{API}/quiz/review")).status_code == 401
    empty = (await client.get(f"{API}/quiz/review", headers=h)).json()
    assert empty == {"due": 0, "total": 0, "boxes": [0, 0, 0, 0, 0], "next_due_at": None}
    nothing = await client.post(f"{API}/quiz/review", headers=h)
    assert nothing.status_code == 409
    assert nothing.json()["code"] == "REVIEW_EMPTY"

    # Miss 6 of 8 carpus questions and leave 2 unanswered: only the 6 become cards.
    carpus = await quiz_id(db_settings, "carpus")
    attempt = (
        await client.post(f"{API}/quiz/attempts", json={"quiz_id": carpus}, headers=h)
    ).json()
    result = await answer_all(client, db_settings, h, attempt, right=False, skip=2)
    assert result["score"] == 0
    missed = {q["id"] for q in attempt["questions"][:6]}
    status = (await client.get(f"{API}/quiz/review", headers=h)).json()
    assert status["due"] == 6 and status["total"] == 6
    assert status["boxes"] == [6, 0, 0, 0, 0]
    assert status["next_due_at"] is None
    stored = await cards(db_settings)
    assert {str(c.question_id) for c in stored} == missed
    assert all(c.lapses == 1 and c.box == 1 for c in stored)
    finds = [q for q in attempt["questions"][:6] if q["type"] == "find_in_3d"]
    for c in stored:
        if str(c.question_id) in {q["id"] for q in finds}:
            assert c.model_code == "demo_upper_limb"

    # The review attempt asks exactly the missed questions, under a hidden quiz.
    r = await client.post(f"{API}/quiz/review", headers=h)
    assert r.status_code == 201, r.text
    review = r.json()
    assert review["quiz"]["code"] == "review"
    assert review["deadline_at"] is None
    assert {q["id"] for q in review["questions"]} == missed
    for q in review["questions"]:
        if q["type"] == "find_in_3d":
            assert q["model_code"] == "demo_upper_limb"  # carried by the card
    listed = (await client.get(f"{API}/quizzes", headers=h)).json()
    assert "review" not in {q["code"] for q in listed}
    hidden = await client.post(
        f"{API}/quiz/attempts", json={"quiz_id": review["quiz"]["id"]}, headers=h
    )
    assert hidden.status_code == 404
    again = await client.post(f"{API}/quiz/review", headers=h)
    assert again.json()["id"] == review["id"]  # an open review attempt is resumed

    # Right answers move every card to box 2, due in one day.
    await answer_all(client, db_settings, h, review, right=True)
    status = (await client.get(f"{API}/quiz/review", headers=h)).json()
    assert status["due"] == 0 and status["boxes"] == [0, 6, 0, 0, 0]
    next_due = datetime.fromisoformat(status["next_due_at"])
    assert timedelta(hours=23) < next_due - datetime.now(UTC) <= timedelta(days=1)
    assert (await client.post(f"{API}/quiz/review", headers=h)).status_code == 409

    # Once due, a miss sends a card back to box 1 and counts a second lapse.
    engine = create_engine(db_settings)
    async with engine.begin() as conn:
        await conn.execute(
            update(ReviewCard).values(due_at=datetime.now(UTC) - timedelta(minutes=1))
        )
    await engine.dispose()
    review2 = (await client.post(f"{API}/quiz/review", headers=h)).json()
    assert review2["id"] != review["id"]
    first, rest = review2["questions"][0], review2["questions"][1:]
    url = f"{API}/quiz/attempts/{review2['id']}/answers/{first['id']}"
    body = await wrong_answer(db_settings, review2["id"], first["id"])
    assert (await client.put(url, json=body, headers=h)).status_code == 204
    for q in rest:
        url = f"{API}/quiz/attempts/{review2['id']}/answers/{q['id']}"
        body = await correct_answer(db_settings, review2["id"], q["id"])
        assert (await client.put(url, json=body, headers=h)).status_code == 204
    await client.post(f"{API}/quiz/attempts/{review2['id']}/submit", headers=h)
    status = (await client.get(f"{API}/quiz/review", headers=h)).json()
    assert status["boxes"] == [1, 0, 5, 0, 0]
    assert status["due"] == 1
    lapsed = next(c for c in await cards(db_settings) if str(c.question_id) == first["id"])
    assert lapsed.lapses == 2

    # Learning data: exported, and removed with the account.
    export = (await client.get(f"{API}/me/export", headers=h)).json()
    assert len(export["review_cards"]) == 6
    deleted = await client.request("DELETE", f"{API}/me", json={"password": PASSWORD}, headers=h)
    assert deleted.status_code == 204
    assert await cards(db_settings) == []


async def test_a_right_answer_in_the_last_box_retires_the_card(
    client: AsyncClient, db_settings: Settings
) -> None:
    h = await user_headers(client, "retire@example.com")
    carpus = await quiz_id(db_settings, "carpus")
    attempt = (
        await client.post(f"{API}/quiz/attempts", json={"quiz_id": carpus}, headers=h)
    ).json()
    await answer_all(client, db_settings, h, attempt, right=False, skip=7)
    engine = create_engine(db_settings)
    async with engine.begin() as conn:
        await conn.execute(
            update(ReviewCard).values(box=5, due_at=datetime.now(UTC) - timedelta(seconds=1))
        )
    await engine.dispose()
    review = (await client.post(f"{API}/quiz/review", headers=h)).json()
    assert len(review["questions"]) == 1
    await answer_all(client, db_settings, h, review, right=True)
    assert await cards(db_settings) == []
    status = (await client.get(f"{API}/quiz/review", headers=h)).json()
    assert status["total"] == 0
