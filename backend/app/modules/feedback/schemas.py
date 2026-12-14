from __future__ import annotations

import uuid
from typing import Literal

from pydantic import Field

from app.modules.users.schemas import StrictModel

EntityType = Literal["structure", "translation", "question", "ai_message"]


class FeedbackCreate(StrictModel):
    entity_type: EntityType
    entity_id: uuid.UUID
    comment: str = Field(min_length=5, max_length=2000)


ProductCategory = Literal["bug", "idea", "content", "praise", "other"]


class ProductFeedbackCreate(StrictModel):
    category: ProductCategory
    rating: int | None = Field(default=None, ge=1, le=5)
    message: str = Field(min_length=3, max_length=2000)
    # Route path only ("/explorer"); query strings and fragments are dropped server-side.
    page: str | None = Field(default=None, max_length=200, pattern=r"^/[^\s]*$")
