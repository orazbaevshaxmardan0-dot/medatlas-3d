"""Account deletion, data export and purge (SRS retention: purged within 30 days)."""

from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import Request
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import hash_password_async, verify_password_async
from app.modules.ai.models import AiConversation, AiMessage, AiMessageFeedback
from app.modules.anatomy.models import AnatomyStructure, AnatomyTranslation, ContentVersion
from app.modules.audit.service import record
from app.modules.feedback.models import ContentFeedback, ProductFeedback
from app.modules.progress.models import StudentProgress, StudyTimeDaily
from app.modules.quiz.models import Question, Quiz, QuizAttempt, ReviewCard
from app.modules.users.models import EmailToken, RefreshToken, User

RETENTION = timedelta(days=30)


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


async def delete_account(
    session: AsyncSession, settings: Settings, request: Request, user: User, password: str
) -> None:
    """Anonymise now; learning data and AI chats are removed at once. The empty user row is
    purged by `python -m app.modules.users.purge` after RETENTION."""
    if not await verify_password_async(user.password_hash, password):
        # 403, not 401: the session is valid, only the re-entered password is wrong (a 401
        # would make the client refresh its token and retry).
        raise AppError(403, "INVALID_PASSWORD", "Password is incorrect.")
    for model in (
        AiConversation,
        QuizAttempt,
        ReviewCard,
        StudentProgress,
        StudyTimeDaily,
        EmailToken,
    ):
        await session.execute(delete(model).where(model.user_id == user.id))
    await session.execute(delete(AiMessageFeedback).where(AiMessageFeedback.user_id == user.id))
    await session.execute(
        update(ContentFeedback).where(ContentFeedback.user_id == user.id).values(user_id=None)
    )
    await session.execute(
        update(ProductFeedback).where(ProductFeedback.user_id == user.id).values(user_id=None)
    )
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    user.email = f"deleted-{user.id}@deleted.invalid"
    user.full_name = "Deleted user"
    user.course_year = None
    user.faculty = None
    user.institution_id = None
    user.password_hash = await hash_password_async(secrets.token_urlsafe(32))  # unusable
    user.is_active = False
    user.deleted_at = datetime.now(UTC)
    record(
        session,
        settings,
        request,
        action="user.delete_account",
        entity_type="user",
        entity_id=user.id,
        actor_id=user.id,
    )
    await session.commit()


async def export_data(session: AsyncSession, user: User) -> dict[str, Any]:
    codes = dict((await session.execute(select(AnatomyStructure.id, AnatomyStructure.code))).all())
    progress = await session.scalars(
        select(StudentProgress).where(StudentProgress.user_id == user.id)
    )
    days = await session.scalars(
        select(StudyTimeDaily).where(StudyTimeDaily.user_id == user.id).order_by(StudyTimeDaily.day)
    )
    attempts = await session.execute(
        select(QuizAttempt, Quiz.code)
        .join(Quiz, Quiz.id == QuizAttempt.quiz_id)
        .where(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.started_at)
    )
    conversations = list(
        await session.scalars(
            select(AiConversation)
            .where(AiConversation.user_id == user.id)
            .order_by(AiConversation.created_at)
        )
    )
    messages = await session.scalars(
        select(AiMessage)
        .where(AiMessage.conversation_id.in_([c.id for c in conversations]))
        .order_by(AiMessage.created_at)
    )
    by_conv: dict[Any, list[dict[str, Any]]] = {}
    for m in messages:
        by_conv.setdefault(m.conversation_id, []).append(
            {"role": m.role.value, "content": m.content, "created_at": _iso(m.created_at)}
        )
    reports = await session.scalars(
        select(ContentFeedback).where(ContentFeedback.user_id == user.id)
    )
    product = await session.scalars(
        select(ProductFeedback).where(ProductFeedback.user_id == user.id)
    )
    cards = await session.scalars(
        select(ReviewCard).where(ReviewCard.user_id == user.id).order_by(ReviewCard.due_at)
    )
    return {
        "exported_at": datetime.now(UTC).isoformat(),
        "profile": {
            "email": user.email,
            "full_name": user.full_name,
            "locale": user.locale,
            "course_year": user.course_year,
            "faculty": user.faculty,
            "roles": user.roles,
            "created_at": _iso(user.created_at),
            "email_verified_at": _iso(user.email_verified_at),
            "terms_accepted_at": _iso(user.terms_accepted_at),
        },
        "progress": [
            {
                "structure": codes.get(p.structure_id),
                "view_count": p.view_count,
                "time_spent_sec": p.time_spent_sec,
                "mastery_score": float(p.mastery_score),
                "bookmarked": p.bookmarked,
                "last_viewed_at": _iso(p.last_viewed_at),
            }
            for p in progress
        ],
        "study_time_daily": [{"day": d.day.isoformat(), "seconds": d.seconds} for d in days],
        "quiz_attempts": [
            {
                "quiz": code,
                "status": a.status.value,
                "started_at": _iso(a.started_at),
                "submitted_at": _iso(a.submitted_at),
                "score": float(a.score) if a.score is not None else None,
                "max_score": float(a.max_score) if a.max_score is not None else None,
            }
            for a, code in attempts.all()
        ],
        "review_cards": [
            {
                "question_id": str(c.question_id),
                "box": c.box,
                "due_at": _iso(c.due_at),
                "lapses": c.lapses,
            }
            for c in cards
        ],
        "ai_conversations": [
            {
                "title": c.title,
                "structure": codes.get(c.structure_id) if c.structure_id else None,
                "created_at": _iso(c.created_at),
                "messages": by_conv.get(c.id, []),
            }
            for c in conversations
        ],
        "content_reports": [
            {
                "entity_type": r.entity_type,
                "comment": r.comment,
                "status": r.status.value,
                "created_at": _iso(r.created_at),
            }
            for r in reports
        ],
        "product_feedback": [
            {
                "category": p.category,
                "rating": p.rating,
                "message": p.message,
                "page": p.page,
                "created_at": _iso(p.created_at),
            }
            for p in product
        ],
    }


async def purge_deleted(session: AsyncSession, now: datetime | None = None) -> int:
    """Hard-delete accounts anonymised more than RETENTION ago. Returns the count."""
    cutoff = (now or datetime.now(UTC)) - RETENTION
    ids = list(
        await session.scalars(
            select(User.id).where(User.deleted_at.is_not(None), User.deleted_at < cutoff)
        )
    )
    if not ids:
        return 0
    # Editorial references have no ON DELETE rule: detach them first (audit_logs keep the action).
    nullable_refs = [
        (AnatomyTranslation, "updated_by"),
        (AnatomyTranslation, "reviewed_by"),
        (ContentVersion, "approved_by"),
        (Question, "updated_by"),
        (Question, "reviewed_by"),
        (Quiz, "created_by"),
        (ContentFeedback, "resolved_by"),
        (ProductFeedback, "resolved_by"),
    ]
    for model, column in nullable_refs:
        await session.execute(
            update(model).where(getattr(model, column).in_(ids)).values({column: None})
        )
    await session.execute(delete(User).where(User.id.in_(ids)))
    await session.commit()
    return len(ids)
