"""Content error reports (database_schema.sql content_feedback; PRD US-401, US-810)."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, SmallInteger, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.types import created_at, pg_enum, uuid_pk


class FeedbackStatus(enum.StrEnum):
    open = "open"
    resolved = "resolved"
    rejected = "rejected"


FEEDBACK_STATUS = pg_enum(FeedbackStatus, "feedback_status")
ENTITY_TYPES = ("structure", "translation", "question", "ai_message")


class ContentFeedback(Base):
    __tablename__ = "content_feedback"
    __table_args__ = (
        CheckConstraint("entity_type IN ('structure','translation','question','ai_message')"),
        Index("ix_feedback_status", "status", text("created_at DESC")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    entity_type: Mapped[str] = mapped_column(String(30), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    comment: Mapped[str] = mapped_column(String(2000), nullable=False)
    status: Mapped[FeedbackStatus] = mapped_column(
        FEEDBACK_STATUS, nullable=False, server_default="open"
    )
    resolution_note: Mapped[str | None] = mapped_column(String(2000))
    resolved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    created_at: Mapped[datetime] = created_at()
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


PRODUCT_CATEGORIES = ("bug", "idea", "content", "praise", "other")


class ProductFeedback(Base):
    """Pilot feedback about the product itself (Phase 10). No contact data: the optional
    user link is removed when the account is deleted."""

    __tablename__ = "product_feedback"
    __table_args__ = (
        CheckConstraint(
            "category IN ('bug','idea','content','praise','other')", name="ck_product_category"
        ),
        CheckConstraint("rating IS NULL OR rating BETWEEN 1 AND 5", name="ck_product_rating"),
        Index("ix_product_feedback_status", "status", text("created_at DESC")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    rating: Mapped[int | None] = mapped_column(SmallInteger)
    message: Mapped[str] = mapped_column(String(2000), nullable=False)
    page: Mapped[str | None] = mapped_column(String(200))
    locale: Mapped[str | None] = mapped_column(String(5))
    status: Mapped[FeedbackStatus] = mapped_column(
        FEEDBACK_STATUS, nullable=False, server_default="open"
    )
    resolution_note: Mapped[str | None] = mapped_column(String(2000))
    resolved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = created_at()
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
