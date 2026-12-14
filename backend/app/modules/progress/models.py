"""Progress tables (database_schema.sql § Progress)."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.types import updated_at


class StudentProgress(Base):
    __tablename__ = "student_progress"
    __table_args__ = (
        CheckConstraint("mastery_score BETWEEN 0 AND 1"),
        Index("ix_progress_bookmarks", "user_id", postgresql_where=text("bookmarked")),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    structure_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("anatomy_structures.id", ondelete="CASCADE"),
        primary_key=True,
    )
    first_viewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_viewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    view_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    time_spent_sec: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    mastery_score: Mapped[Decimal] = mapped_column(
        Numeric(4, 3), nullable=False, server_default="0"
    )
    bookmarked: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    updated_at: Mapped[datetime] = updated_at()


class StudyTimeDaily(Base):
    __tablename__ = "study_time_daily"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    seconds: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
