"""Spaced repetition of missed questions: a Leitner system (ADR-070).

A wrong answer puts the question in box 1, due at once. Each right answer moves it up one box
and schedules it further away; a right answer in the last box retires the card. A wrong answer
in any box sends it back to box 1. Unanswered questions leave the card as it is.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.quiz.models import ReviewCard

MAX_BOX = 5
# Wait before the next review after a right answer moves a card into this box.
INTERVALS: dict[int, timedelta] = {
    2: timedelta(days=1),
    3: timedelta(days=3),
    4: timedelta(days=7),
    5: timedelta(days=14),
}


@dataclass(frozen=True)
class Step:
    box: int | None  # None: the card is retired
    due_at: datetime | None
    lapsed: bool


def next_step(box: int | None, correct: bool, now: datetime) -> Step | None:
    """Where a card goes after one answer. `box` None means there is no card yet;
    the result None means nothing changes (a right answer to a question with no card)."""
    if not correct:
        return Step(box=1, due_at=now, lapsed=True)
    if box is None:
        return None
    if box >= MAX_BOX:
        return Step(box=None, due_at=None, lapsed=False)
    return Step(box=box + 1, due_at=now + INTERVALS[box + 1], lapsed=False)


@dataclass(frozen=True)
class Answered:
    question_id: uuid.UUID
    correct: bool
    model_code: str | None


async def record(
    session: AsyncSession, user_id: uuid.UUID, answers: list[Answered], now: datetime
) -> None:
    """Update the student's cards in the caller's transaction."""
    for answer in answers:
        card = await session.get(ReviewCard, (user_id, answer.question_id))
        step = next_step(card.box if card else None, answer.correct, now)
        if step is None:
            continue
        if step.box is None:
            assert card is not None
            await session.delete(card)
            continue
        assert step.due_at is not None
        if card is None:
            card = ReviewCard(user_id=user_id, question_id=answer.question_id, lapses=0)
            session.add(card)
        card.box = step.box
        card.due_at = step.due_at
        card.lapses = (card.lapses or 0) + (1 if step.lapsed else 0)
        if answer.model_code:
            card.model_code = answer.model_code
    await session.flush()
