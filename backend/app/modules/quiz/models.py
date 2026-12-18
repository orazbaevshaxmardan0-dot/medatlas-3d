"""Quiz tables (database_schema.sql § Quiz)."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.types import CONTENT_STATUS, ContentStatus, created_at, pg_enum, updated_at, uuid_pk


class QuestionType(enum.StrEnum):
    single = "single"
    multi = "multi"
    find_in_3d = "find_in_3d"
    match = "match"


class AttemptStatus(enum.StrEnum):
    in_progress = "in_progress"
    submitted = "submitted"
    expired = "expired"


QUESTION_TYPE = pg_enum(QuestionType, "question_type")
ATTEMPT_STATUS = pg_enum(AttemptStatus, "attempt_status")


class Quiz(Base):
    __tablename__ = "quizzes"
    __table_args__ = (
        CheckConstraint("question_count BETWEEN 1 AND 100"),
        CheckConstraint("time_limit_sec IS NULL OR time_limit_sec BETWEEN 60 AND 7200"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    titles: Mapped[dict[str, str]] = mapped_column(JSONB, nullable=False)
    descriptions: Mapped[dict[str, str] | None] = mapped_column(JSONB)
    model_code: Mapped[str | None] = mapped_column(String(50))
    question_count: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    time_limit_sec: Mapped[int | None] = mapped_column(Integer)
    randomize: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    filter: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    is_published: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at: Mapped[datetime] = created_at()


class Question(Base):
    __tablename__ = "questions"
    __table_args__ = (
        CheckConstraint("difficulty BETWEEN 1 AND 3"),
        CheckConstraint(
            "type <> 'find_in_3d' OR structure_id IS NOT NULL", name="ck_find_in_3d_target"
        ),
        CheckConstraint(
            "reviewed_by IS NULL OR reviewed_by <> updated_by", name="ck_q_reviewer_not_editor"
        ),
        Index("ix_questions_structure", "structure_id"),
        Index("ix_questions_type_status", "type", "status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    type: Mapped[QuestionType] = mapped_column(QUESTION_TYPE, nullable=False)
    structure_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("anatomy_structures.id")
    )
    side_sensitive: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    difficulty: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="2")
    prompt: Mapped[dict[str, str]] = mapped_column(JSONB, nullable=False)
    explanation: Mapped[dict[str, str] | None] = mapped_column(JSONB)
    match_pairs: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    status: Mapped[ContentStatus] = mapped_column(
        CONTENT_STATUS, nullable=False, server_default="draft"
    )
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    answers: Mapped[list[Answer]] = relationship(
        lazy="selectin", order_by="Answer.sort_order", cascade="all, delete-orphan"
    )


class Answer(Base):
    __tablename__ = "answers"
    __table_args__ = (Index("ix_answers_question", "question_id"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False
    )
    content: Mapped[dict[str, str]] = mapped_column(JSONB, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    sort_order: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    quiz_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("quizzes.id", ondelete="CASCADE"), primary_key=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("questions.id", ondelete="RESTRICT"), primary_key=True
    )
    sort_order: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    __table_args__ = (
        Index("ix_attempts_user_started", "user_id", text("started_at DESC")),
        Index(
            "ix_attempts_open",
            "deadline_at",
            postgresql_where=text("status = 'in_progress'::attempt_status"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    quiz_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("quizzes.id"), nullable=False
    )
    status: Mapped[AttemptStatus] = mapped_column(
        ATTEMPT_STATUS, nullable=False, server_default="in_progress"
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    deadline_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    score: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    max_score: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    duration_sec: Mapped[int | None] = mapped_column(Integer)


class AttemptQuestion(Base):
    __tablename__ = "attempt_questions"
    __table_args__ = (
        UniqueConstraint("attempt_id", "position", name="ux_attempt_position"),
        Index("ix_attempt_questions_question", "question_id"),
    )

    attempt_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("quiz_attempts.id", ondelete="CASCADE"), primary_key=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("questions.id"), primary_key=True
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    option_order: Mapped[list[uuid.UUID] | None] = mapped_column(ARRAY(UUID(as_uuid=True)))
    given: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    points: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    is_correct: Mapped[bool | None] = mapped_column(Boolean)
    # 3D model of a find_in_3d question in a review attempt, whose quiz has none (ADR-070).
    model_code: Mapped[str | None] = mapped_column(String(50))


class ReviewCard(Base):
    """Spaced repetition: a question the student got wrong, kept in a Leitner box (ADR-070)."""

    __tablename__ = "review_cards"
    __table_args__ = (
        CheckConstraint("box BETWEEN 1 AND 5", name="ck_review_box"),
        Index("ix_review_cards_due", "user_id", "due_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True
    )
    box: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="1")
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    model_code: Mapped[str | None] = mapped_column(String(50))
    lapses: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    updated_at: Mapped[datetime] = updated_at()
