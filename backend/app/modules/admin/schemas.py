from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.modules.users.schemas import RoleCode, StrictModel, UserOut

Status = Literal["draft", "in_review", "changes_requested", "approved", "archived"]
EntityType = Literal["translation", "question", "reference"]
Action = Literal["submit", "approve", "request_changes", "archive"]


class WorkflowBody(StrictModel):
    comment: str | None = Field(default=None, max_length=2000)


class WorkflowOut(BaseModel):
    status: Status


class ReviewItem(BaseModel):
    entity_type: EntityType
    entity_id: uuid.UUID
    title: str
    locale: str | None = None
    status: Status
    submitted_by: uuid.UUID | None = None
    submitted_at: datetime


class ReviewPage(BaseModel):
    items: list[ReviewItem]
    total: int


class TranslationOut(BaseModel):
    id: uuid.UUID
    locale: str
    name: str
    synonyms: list[str]
    location: str | None
    structure: str | None
    function: str | None
    status: Status
    is_demo: bool
    version: int
    updated_by: uuid.UUID | None
    reviewed_by: uuid.UUID | None
    reviewed_at: datetime | None
    updated_at: datetime


class TranslationWrite(StrictModel):
    name: str = Field(min_length=1, max_length=200)
    synonyms: list[str] = Field(default_factory=list, max_length=20)
    location: str | None = Field(default=None, max_length=5000)
    structure: str | None = Field(default=None, max_length=10000)
    function: str | None = Field(default=None, max_length=5000)
    is_demo: bool = False


class AdminStructure(BaseModel):
    id: uuid.UUID
    code: str
    latin_name: str
    side: str
    region: str
    group: str
    is_demo: bool
    translations: list[TranslationOut]


class AdminStructurePage(BaseModel):
    items: list[AdminStructure]
    total: int


class AdminAnswer(BaseModel):
    id: uuid.UUID
    content: dict[str, str]
    is_correct: bool


class AdminQuestion(BaseModel):
    id: uuid.UUID
    type: str
    structure_id: uuid.UUID | None
    structure_code: str | None
    difficulty: int
    prompt: dict[str, str]
    explanation: dict[str, str] | None
    match_pairs: list[dict[str, Any]] | None
    answers: list[AdminAnswer]
    status: Status
    is_demo: bool
    version: int
    updated_by: uuid.UUID | None
    reviewed_by: uuid.UUID | None
    updated_at: datetime


class AdminQuestionPage(BaseModel):
    items: list[AdminQuestion]
    total: int


class LocalizedText(StrictModel):
    uz: str = Field(min_length=1, max_length=1000)
    en: str = Field(min_length=1, max_length=1000)


class QuestionPatch(StrictModel):
    """MVP: wording and difficulty. Changing answers needs the full editor (Phase 9)."""

    prompt: LocalizedText | None = None
    explanation: LocalizedText | None = None
    difficulty: int | None = Field(default=None, ge=1, le=3)


class FeedbackItem(BaseModel):
    id: uuid.UUID
    entity_type: str
    entity_id: uuid.UUID
    comment: str
    status: Literal["open", "resolved", "rejected"]
    resolution_note: str | None
    created_at: datetime
    resolved_at: datetime | None


class FeedbackPage(BaseModel):
    items: list[FeedbackItem]
    total: int


class FeedbackResolve(StrictModel):
    status: Literal["resolved", "rejected"]
    resolution_note: str | None = Field(default=None, max_length=2000)


class UserPatch(StrictModel):
    roles: list[RoleCode] | None = Field(default=None, min_length=1, max_length=4)
    is_active: bool | None = None


class AdminUserPage(BaseModel):
    items: list[UserOut]
    total: int


class AuditLogOut(BaseModel):
    id: int
    actor_id: uuid.UUID | None
    action: str
    entity_type: str
    entity_id: str | None
    diff: dict[str, Any] | None
    created_at: datetime


class AuditLogPage(BaseModel):
    items: list[AuditLogOut]
    total: int
