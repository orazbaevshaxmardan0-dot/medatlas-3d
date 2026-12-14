from __future__ import annotations

import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.modules.quiz.schemas import AttemptSummary
from app.modules.users.schemas import StrictModel


class ViewItem(StrictModel):
    structure_id: uuid.UUID
    seconds: int = Field(ge=0, le=3600)


class ViewBatch(StrictModel):
    items: list[ViewItem] = Field(min_length=1, max_length=50)


class DayTime(BaseModel):
    date: date
    seconds: int


class GroupMastery(BaseModel):
    group: str
    name: str
    mastery: float


class Recommendation(BaseModel):
    kind: Literal["review_group", "take_quiz", "explore_model"]
    title: str
    target: str | None = None


class ProgressSummary(BaseModel):
    overall_mastery: float
    structures_viewed: int
    structures_total: int
    quizzes_taken: int
    avg_score: float | None
    time_spent_sec: int
    weekly_time: list[DayTime]
    groups: list[GroupMastery]
    recent_attempts: list[AttemptSummary]
    recommendations: list[Recommendation]
