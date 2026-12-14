"""Content review workflow and minimal admin (SRS §3.9, PRD E8, permissions matrix).

draft/changes_requested → in_review (submit) → approved (approve, reviewer ≠ last editor)
                                             → changes_requested (request_changes)
approved → archived (archive, admin only)
Every transition is written to audit_logs; approve stores a snapshot in content_versions.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from fastapi import Request
from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import AppError
from app.core.types import ContentStatus
from app.modules.admin.schemas import (
    AdminAnswer,
    AdminQuestion,
    AdminStructure,
    AuditLogOut,
    FeedbackItem,
    QuestionPatch,
    ReviewItem,
    TranslationOut,
    TranslationWrite,
)
from app.modules.anatomy.groups import pick
from app.modules.anatomy.models import (
    AnatomyReference,
    AnatomyStructure,
    AnatomyTranslation,
    ContentVersion,
)
from app.modules.audit.models import AuditLog
from app.modules.audit.service import record
from app.modules.feedback.models import ContentFeedback, FeedbackStatus
from app.modules.quiz.models import Question
from app.modules.users.models import Role, User, UserRole

S = ContentStatus
TRANSITIONS: dict[str, tuple[tuple[ContentStatus, ...], ContentStatus]] = {
    "submit": ((S.draft, S.changes_requested), S.in_review),
    "approve": ((S.in_review,), S.approved),
    "request_changes": ((S.in_review,), S.changes_requested),
    "archive": ((S.approved,), S.archived),
}
MODELS: dict[str, type[AnatomyTranslation] | type[Question] | type[AnatomyReference]] = {
    "translation": AnatomyTranslation,
    "question": Question,
    "reference": AnatomyReference,
}
NOT_FOUND = AppError(404, "NOT_FOUND", "Item not found.")


def _now() -> datetime:
    return datetime.now(UTC)


def _paged(stmt: Select[Any], page: int, page_size: int) -> Select[Any]:
    return stmt.offset((page - 1) * page_size).limit(page_size)


async def _count(session: AsyncSession, stmt: Select[Any]) -> int:
    return int(await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0)


# ── workflow


def snapshot(entity: Any) -> dict[str, Any]:
    if isinstance(entity, AnatomyTranslation):
        return {
            "locale": entity.locale,
            "name": entity.name,
            "synonyms": entity.synonyms,
            "location_md": entity.location_md,
            "structure_md": entity.structure_md,
            "function_md": entity.function_md,
            "is_demo": entity.is_demo,
        }
    if isinstance(entity, Question):
        return {
            "type": entity.type.value,
            "structure_id": str(entity.structure_id) if entity.structure_id else None,
            "difficulty": entity.difficulty,
            "prompt": entity.prompt,
            "explanation": entity.explanation,
            "match_pairs": entity.match_pairs,
            "answers": [
                {"id": str(a.id), "content": a.content, "is_correct": a.is_correct}
                for a in entity.answers
            ],
        }
    return {"title": entity.title, "license": entity.license, "url": entity.url}


async def transition(
    session: AsyncSession,
    settings: Settings,
    request: Request,
    actor: User,
    entity_type: str,
    entity_id: uuid.UUID,
    action: str,
    comment: str | None,
) -> ContentStatus:
    entity: Any = await session.get(MODELS[entity_type], entity_id)
    if entity is None:
        raise NOT_FOUND
    allowed_from, target = TRANSITIONS[action]
    if entity.status not in allowed_from:
        raise AppError(
            409,
            "INVALID_TRANSITION",
            f"Cannot {action} from status {entity.status.value}.",
        )
    if action == "archive" and "admin" not in actor.roles:
        raise AppError(403, "FORBIDDEN", "Only an admin can archive content.")
    editor = getattr(entity, "updated_by", None)
    if action == "approve" and editor is not None and editor == actor.id:
        raise AppError(403, "FOUR_EYES", "You cannot approve your own change.")
    before = entity.status
    entity.status = target
    if action == "approve" and hasattr(entity, "reviewed_by"):
        entity.reviewed_by = actor.id
        entity.reviewed_at = _now()
    if action == "approve":
        session.add(
            ContentVersion(
                entity_type=entity_type,
                entity_id=entity.id,
                version=getattr(entity, "version", 1),
                snapshot=snapshot(entity),
                approved_by=actor.id,
                approved_at=_now(),
            )
        )
    record(
        session,
        settings,
        request,
        action=f"{entity_type}.{action}",
        entity_type=entity_type,
        entity_id=entity.id,
        actor_id=actor.id,
        diff={"from": before.value, "to": target.value, "comment": comment},
    )
    await session.commit()
    return target


async def review_queue(
    session: AsyncSession, page: int, page_size: int
) -> tuple[list[ReviewItem], int]:
    items: list[ReviewItem] = []
    translations = await session.execute(
        select(AnatomyTranslation, AnatomyStructure.latin_name)
        .join(AnatomyStructure, AnatomyStructure.id == AnatomyTranslation.structure_id)
        .where(AnatomyTranslation.status == S.in_review)
    )
    for t, latin in translations.all():
        items.append(
            ReviewItem(
                entity_type="translation",
                entity_id=t.id,
                title=f"{latin} — {t.name}",
                locale=t.locale,
                status="in_review",
                submitted_by=t.updated_by,
                submitted_at=t.updated_at,
            )
        )
    for q in await session.scalars(select(Question).where(Question.status == S.in_review)):
        items.append(
            ReviewItem(
                entity_type="question",
                entity_id=q.id,
                title=pick(q.prompt, "uz"),
                status="in_review",
                submitted_by=q.updated_by,
                submitted_at=q.updated_at,
            )
        )
    for r in await session.scalars(
        select(AnatomyReference).where(AnatomyReference.status == S.in_review)
    ):
        items.append(
            ReviewItem(
                entity_type="reference",
                entity_id=r.id,
                title=r.title,
                status="in_review",
                submitted_at=r.updated_at,
            )
        )
    items.sort(key=lambda i: i.submitted_at)
    start = (page - 1) * page_size
    return items[start : start + page_size], len(items)


# ── structures & translations


def translation_out(t: AnatomyTranslation) -> TranslationOut:
    return TranslationOut(
        id=t.id,
        locale=t.locale,
        name=t.name,
        synonyms=list(t.synonyms or []),
        location=t.location_md,
        structure=t.structure_md,
        function=t.function_md,
        status=t.status.value,
        is_demo=t.is_demo,
        version=t.version,
        updated_by=t.updated_by,
        reviewed_by=t.reviewed_by,
        reviewed_at=t.reviewed_at,
        updated_at=t.updated_at,
    )


def structure_out(s: AnatomyStructure) -> AdminStructure:
    return AdminStructure(
        id=s.id,
        code=s.code,
        latin_name=s.latin_name,
        side=s.side.value,
        region=s.region,
        group=s.group_code,
        is_demo=s.is_demo,
        translations=[translation_out(t) for t in sorted(s.translations, key=lambda t: t.locale)],
    )


async def list_structures(
    session: AsyncSession, status: ContentStatus | None, q: str | None, page: int, page_size: int
) -> tuple[list[AdminStructure], int]:
    stmt = select(AnatomyStructure)
    if status is not None:
        stmt = stmt.where(
            AnatomyStructure.id.in_(
                select(AnatomyTranslation.structure_id).where(AnatomyTranslation.status == status)
            )
        )
    if q:
        like = f"%{q.replace('%', '').replace('_', '')}%"
        stmt = stmt.where(
            or_(
                AnatomyStructure.latin_name.ilike(like),
                AnatomyStructure.code.ilike(like),
                AnatomyStructure.id.in_(
                    select(AnatomyTranslation.structure_id).where(
                        AnatomyTranslation.name.ilike(like)
                    )
                ),
            )
        )
    total = await _count(session, stmt)
    rows = await session.scalars(
        _paged(stmt.order_by(AnatomyStructure.region, AnatomyStructure.sort_order), page, page_size)
    )
    return [structure_out(s) for s in rows], total


async def put_translation(
    session: AsyncSession,
    settings: Settings,
    request: Request,
    actor: User,
    structure_id: uuid.UUID,
    locale: str,
    body: TranslationWrite,
) -> TranslationOut:
    """Create or replace; any edit returns the text to draft (US-802). Approved text is kept in
    content_versions from its approval, so the old version stays in the history."""
    structure = await session.get(AnatomyStructure, structure_id)
    if structure is None:
        raise NOT_FOUND
    t = await session.scalar(
        select(AnatomyTranslation).where(
            AnatomyTranslation.structure_id == structure_id, AnatomyTranslation.locale == locale
        )
    )
    created = t is None
    if t is None:
        t = AnatomyTranslation(structure_id=structure_id, locale=locale, name=body.name)
        session.add(t)
    elif t.status == S.approved:
        t.version += 1
    t.name = body.name
    t.synonyms = body.synonyms
    t.location_md = body.location
    t.structure_md = body.structure
    t.function_md = body.function
    t.is_demo = body.is_demo
    t.status = S.draft
    t.updated_by = actor.id
    t.reviewed_by = None
    t.reviewed_at = None
    await session.flush()
    record(
        session,
        settings,
        request,
        action="translation.create" if created else "translation.update",
        entity_type="translation",
        entity_id=t.id,
        actor_id=actor.id,
        diff={"structure": structure.code, "locale": locale},
    )
    await session.commit()
    await session.refresh(t)
    return translation_out(t)


# ── questions


def question_out(q: Question, codes: dict[uuid.UUID, str]) -> AdminQuestion:
    return AdminQuestion(
        id=q.id,
        type=q.type.value,
        structure_id=q.structure_id,
        structure_code=codes.get(q.structure_id) if q.structure_id else None,
        difficulty=q.difficulty,
        prompt=q.prompt,
        explanation=q.explanation,
        match_pairs=q.match_pairs,
        answers=[
            AdminAnswer(id=a.id, content=a.content, is_correct=a.is_correct) for a in q.answers
        ],
        status=q.status.value,
        is_demo=q.is_demo,
        version=q.version,
        updated_by=q.updated_by,
        reviewed_by=q.reviewed_by,
        updated_at=q.updated_at,
    )


async def _codes(session: AsyncSession) -> dict[uuid.UUID, str]:
    return dict((await session.execute(select(AnatomyStructure.id, AnatomyStructure.code))).all())


async def list_questions(
    session: AsyncSession,
    qtype: str | None,
    status: ContentStatus | None,
    page: int,
    page_size: int,
) -> tuple[list[AdminQuestion], int]:
    stmt = select(Question)
    if qtype:
        stmt = stmt.where(Question.type == qtype)
    if status is not None:
        stmt = stmt.where(Question.status == status)
    total = await _count(session, stmt)
    rows = await session.scalars(
        _paged(stmt.order_by(Question.type, Question.created_at, Question.id), page, page_size)
    )
    codes = await _codes(session)
    return [question_out(q, codes) for q in rows], total


async def patch_question(
    session: AsyncSession,
    settings: Settings,
    request: Request,
    actor: User,
    question_id: uuid.UUID,
    body: QuestionPatch,
) -> AdminQuestion:
    q = await session.get(Question, question_id)
    if q is None:
        raise NOT_FOUND
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    if not changes:
        return question_out(q, await _codes(session))
    if q.status == S.approved:
        q.version += 1
    if body.prompt is not None:
        q.prompt = body.prompt.model_dump()
    if body.explanation is not None:
        q.explanation = body.explanation.model_dump()
    if body.difficulty is not None:
        q.difficulty = body.difficulty
    q.status = S.draft
    q.reviewed_by = None
    q.reviewed_at = None
    q.updated_by = actor.id
    record(
        session,
        settings,
        request,
        action="question.update",
        entity_type="question",
        entity_id=q.id,
        actor_id=actor.id,
        diff={"fields": sorted(changes)},
    )
    await session.commit()
    await session.refresh(q)
    return question_out(q, await _codes(session))


# ── content feedback (US-810)


def feedback_out(f: ContentFeedback) -> FeedbackItem:
    return FeedbackItem(
        id=f.id,
        entity_type=f.entity_type,
        entity_id=f.entity_id,
        comment=f.comment,
        status=f.status.value,
        resolution_note=f.resolution_note,
        created_at=f.created_at,
        resolved_at=f.resolved_at,
    )


async def list_feedback(
    session: AsyncSession, status: FeedbackStatus | None, page: int, page_size: int
) -> tuple[list[FeedbackItem], int]:
    stmt = select(ContentFeedback)
    if status is not None:
        stmt = stmt.where(ContentFeedback.status == status)
    total = await _count(session, stmt)
    rows = await session.scalars(
        _paged(stmt.order_by(ContentFeedback.created_at.desc()), page, page_size)
    )
    return [feedback_out(f) for f in rows], total


async def resolve_feedback(
    session: AsyncSession,
    settings: Settings,
    request: Request,
    actor: User,
    feedback_id: uuid.UUID,
    status: str,
    note: str | None,
) -> FeedbackItem:
    f = await session.get(ContentFeedback, feedback_id)
    if f is None:
        raise NOT_FOUND
    f.status = FeedbackStatus(status)
    f.resolution_note = note
    f.resolved_by = actor.id
    f.resolved_at = _now()
    record(
        session,
        settings,
        request,
        action=f"feedback.{status}",
        entity_type="content_feedback",
        entity_id=f.id,
        actor_id=actor.id,
    )
    await session.commit()
    return feedback_out(f)


# ── users & audit (admin only)


async def list_users(
    session: AsyncSession, q: str | None, page: int, page_size: int
) -> tuple[list[User], int]:
    stmt = select(User).where(User.deleted_at.is_(None))
    if q:
        like = f"%{q.replace('%', '').replace('_', '')}%"
        stmt = stmt.where(or_(User.email.ilike(like), User.full_name.ilike(like)))
    total = await _count(session, stmt)
    rows = await session.scalars(_paged(stmt.order_by(User.created_at.desc()), page, page_size))
    return list(rows), total


async def patch_user(
    session: AsyncSession,
    settings: Settings,
    request: Request,
    actor: User,
    user_id: uuid.UUID,
    roles: Sequence[str] | None,
    is_active: bool | None,
) -> User:
    user = await session.get(User, user_id)
    if user is None or user.deleted_at is not None:
        raise NOT_FOUND
    if user.id == actor.id and (is_active is False or (roles is not None and "admin" not in roles)):
        raise AppError(409, "SELF_LOCKOUT", "You cannot remove your own admin access.")
    diff: dict[str, Any] = {}
    if roles is not None:
        role_ids = dict((await session.execute(select(Role.code, Role.id))).all())
        diff["roles"] = {"from": user.roles, "to": sorted(set(roles))}
        user.user_roles = [UserRole(role_id=role_ids[r]) for r in sorted(set(roles))]
    if is_active is not None:
        diff["is_active"] = {"from": user.is_active, "to": is_active}
        user.is_active = is_active
    record(
        session,
        settings,
        request,
        action="user.admin_update",
        entity_type="user",
        entity_id=user.id,
        actor_id=actor.id,
        diff=diff,
    )
    await session.commit()
    await session.refresh(user)
    return user


async def list_audit(
    session: AsyncSession,
    entity_type: str | None,
    actor_id: uuid.UUID | None,
    start: datetime | None,
    end: datetime | None,
    page: int,
    page_size: int,
) -> tuple[list[AuditLogOut], int]:
    stmt = select(AuditLog)
    if entity_type:
        stmt = stmt.where(AuditLog.entity_type == entity_type)
    if actor_id:
        stmt = stmt.where(AuditLog.actor_id == actor_id)
    if start:
        stmt = stmt.where(AuditLog.created_at >= start)
    if end:
        stmt = stmt.where(AuditLog.created_at < end)
    total = await _count(session, stmt)
    rows = await session.scalars(_paged(stmt.order_by(AuditLog.id.desc()), page, page_size))
    return [
        AuditLogOut(
            id=r.id,
            actor_id=r.actor_id,
            action=r.action,
            entity_type=r.entity_type,
            entity_id=r.entity_id,
            diff=r.diff,
            created_at=r.created_at,
        )
        for r in rows
    ], total
