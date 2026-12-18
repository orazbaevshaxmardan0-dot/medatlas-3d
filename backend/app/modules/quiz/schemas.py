from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.modules.users.schemas import StrictModel

QuestionTypeOut = Literal["single", "multi", "find_in_3d", "match"]
AttemptStatusOut = Literal["in_progress", "submitted", "expired"]


class QuizOut(BaseModel):
    id: uuid.UUID
    code: str
    title: str
    description: str | None
    question_count: int
    time_limit_sec: int | None
    model_code: str | None


class Option(BaseModel):
    id: str
    text: str


class PublicQuestion(BaseModel):
    """Never contains correctness data (SRS QZ-02)."""

    id: uuid.UUID
    order: int
    type: QuestionTypeOut
    prompt: str
    options: list[Option] | None = None
    match_left: list[Option] | None = None
    match_right: list[Option] | None = None
    model_code: str | None = None
    is_demo: bool = False
    review_status: str = "approved"  # draft/in_review shown with a badge (ADR-028, ADR-036)


class Pair(StrictModel):
    left: str = Field(max_length=64)
    right: str = Field(max_length=64)


class GivenAnswer(StrictModel):
    option_ids: list[uuid.UUID] | None = Field(default=None, max_length=10)
    structure_id: uuid.UUID | None = None
    pairs: list[Pair] | None = Field(default=None, max_length=20)


class StartAttempt(StrictModel):
    quiz_id: uuid.UUID


class AttemptSummary(BaseModel):
    id: uuid.UUID
    quiz_id: uuid.UUID
    quiz_title: str
    started_at: datetime
    submitted_at: datetime | None
    status: AttemptStatusOut
    score: float | None
    max_score: float | None


class AttemptPage(BaseModel):
    items: list[AttemptSummary]
    total: int


class AttemptInProgress(BaseModel):
    id: uuid.UUID
    quiz: QuizOut
    started_at: datetime
    deadline_at: datetime | None
    status: AttemptStatusOut
    questions: list[PublicQuestion]
    answers: dict[str, GivenAnswer]


class CorrectAnswer(BaseModel):
    option_ids: list[uuid.UUID] | None = None
    structure_id: uuid.UUID | None = None
    pairs: list[Pair] | None = None


class ResultItem(BaseModel):
    question: PublicQuestion
    given: GivenAnswer | None
    points: float
    correct: CorrectAnswer
    explanation: str | None
    structure_code: str | None = None  # find_in_3d: highlight the right mesh in the result view


class AttemptResult(BaseModel):
    attempt: AttemptSummary
    score: float
    max_score: float
    percent: float
    duration_sec: int
    items: list[ResultItem]


class ReviewStatus(BaseModel):
    """Spaced repetition summary for the student (ADR-070)."""

    due: int  # questions waiting for review now
    total: int  # all cards, due or not
    boxes: list[int]  # cards per Leitner box 1..5
    next_due_at: datetime | None  # when the next card that is not yet due becomes due
