"""User API schemas (OpenAPI: User, UserUpdate)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.users.models import User

Locale = Literal["uz", "en", "ru", "kaa"]
RoleCode = Literal["student", "teacher", "content_reviewer", "admin"]


class StrictModel(BaseModel):
    """Request bodies reject unknown fields (SRS SEC-02)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class UserOut(BaseModel):
    id: uuid.UUID
    full_name: str
    email: str
    locale: Locale
    roles: list[RoleCode]
    email_verified: bool
    is_active: bool
    course_year: int | None
    faculty: str | None
    onboarding_completed: bool
    created_at: datetime

    @classmethod
    def of(cls, user: User) -> UserOut:
        return cls(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            locale=user.locale,
            roles=user.roles,
            email_verified=user.email_verified_at is not None,
            is_active=user.is_active,
            course_year=user.course_year,
            faculty=user.faculty,
            onboarding_completed=user.onboarding_completed,
            created_at=user.created_at,
        )


class UserUpdate(StrictModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    locale: Locale | None = None
    course_year: int | None = Field(default=None, ge=1, le=7)
    faculty: str | None = Field(default=None, max_length=120)
    onboarding_completed: bool | None = None
