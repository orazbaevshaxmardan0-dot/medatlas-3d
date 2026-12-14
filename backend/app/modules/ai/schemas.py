from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.modules.anatomy.schemas import ReferenceOut
from app.modules.users.schemas import StrictModel

Level = Literal["basic", "intermediate", "advanced"]
RefusalOut = Literal["no_context", "clinical", "off_topic"]


class QuotaOut(BaseModel):
    limit: int
    used: int
    resets_at: datetime


class ConversationCreate(StrictModel):
    structure_id: uuid.UUID | None = None
    level: Level = "intermediate"


class ConversationOut(BaseModel):
    id: uuid.UUID
    title: str
    structure_id: uuid.UUID | None
    level: Level
    created_at: datetime


class ConversationPage(BaseModel):
    items: list[ConversationOut]
    total: int


class CitationOut(BaseModel):
    index: int = Field(ge=1)
    reference: ReferenceOut
    structure_id: uuid.UUID | None
    snippet: str = Field(max_length=300)
    # Extension (ADR-032): a draft (unreviewed) source is flagged in the UI.
    review_status: Literal["approved", "draft"]


class MessageOut(BaseModel):
    id: uuid.UUID
    role: Literal["user", "assistant"]
    content: str
    citations: list[CitationOut] = []
    grounded: bool | None = None
    refusal: RefusalOut | None = None
    created_at: datetime


class ConversationDetail(ConversationOut):
    messages: list[MessageOut]


class AskRequest(StrictModel):
    content: str = Field(min_length=1, max_length=2000)
    structure_id: uuid.UUID | None = None
    locale: Literal["uz", "en", "ru", "kaa"] | None = None


class FeedbackRequest(StrictModel):
    rating: Literal["up", "down", "error"]
    comment: str | None = Field(default=None, max_length=1000)
