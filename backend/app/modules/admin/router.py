"""Admin endpoints (docs/api/openapi.yaml, tag admin). Reviewer or admin; users/audit: admin."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.core.deps import SessionDep, SettingsDep, require_roles
from app.core.locale import LocaleCode
from app.core.types import ContentStatus
from app.modules.admin import service
from app.modules.admin.schemas import (
    Action,
    AdminQuestion,
    AdminQuestionPage,
    AdminStructurePage,
    AdminUserPage,
    AuditLogPage,
    EntityType,
    FeedbackItem,
    FeedbackPage,
    FeedbackResolve,
    QuestionPatch,
    ReviewPage,
    TranslationOut,
    TranslationWrite,
    UserPatch,
    WorkflowBody,
    WorkflowOut,
)
from app.modules.feedback.models import FeedbackStatus
from app.modules.quiz.models import QuestionType
from app.modules.users.models import User
from app.modules.users.schemas import UserOut

Reviewer = Annotated[User, Depends(require_roles("content_reviewer", "admin"))]
Admin = Annotated[User, Depends(require_roles("admin"))]
Page = Annotated[int, Query(ge=1)]
PageSize = Annotated[int, Query(ge=1, le=100)]

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/review-queue", response_model=ReviewPage)
async def review_queue(
    _: Reviewer, session: SessionDep, page: Page = 1, page_size: PageSize = 20
) -> ReviewPage:
    items, total = await service.review_queue(session, page, page_size)
    return ReviewPage(items=items, total=total)


@router.post("/workflow/{entity_type}/{entity_id}/{action}", response_model=WorkflowOut)
async def workflow(
    entity_type: EntityType,
    entity_id: uuid.UUID,
    action: Action,
    request: Request,
    actor: Reviewer,
    session: SessionDep,
    settings: SettingsDep,
    body: WorkflowBody | None = None,
) -> WorkflowOut:
    status = await service.transition(
        session,
        settings,
        request,
        actor,
        entity_type,
        entity_id,
        action,
        body.comment if body else None,
    )
    return WorkflowOut(status=status.value)


@router.get("/structures", response_model=AdminStructurePage)
async def structures(
    _: Reviewer,
    session: SessionDep,
    status: ContentStatus | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
    page: Page = 1,
    page_size: PageSize = 20,
) -> AdminStructurePage:
    items, total = await service.list_structures(session, status, q, page, page_size)
    return AdminStructurePage(items=items, total=total)


@router.put("/structures/{structure_id}/translations/{locale}", response_model=TranslationOut)
async def put_translation(
    structure_id: uuid.UUID,
    locale: LocaleCode,
    body: TranslationWrite,
    request: Request,
    actor: Reviewer,
    session: SessionDep,
    settings: SettingsDep,
) -> TranslationOut:
    return await service.put_translation(
        session, settings, request, actor, structure_id, locale, body
    )


@router.get("/questions", response_model=AdminQuestionPage)
async def questions(
    _: Reviewer,
    session: SessionDep,
    type: QuestionType | None = None,
    status: ContentStatus | None = None,
    page: Page = 1,
    page_size: PageSize = 20,
) -> AdminQuestionPage:
    items, total = await service.list_questions(
        session, type.value if type else None, status, page, page_size
    )
    return AdminQuestionPage(items=items, total=total)


@router.patch("/questions/{question_id}", response_model=AdminQuestion)
async def patch_question(
    question_id: uuid.UUID,
    body: QuestionPatch,
    request: Request,
    actor: Reviewer,
    session: SessionDep,
    settings: SettingsDep,
) -> AdminQuestion:
    return await service.patch_question(session, settings, request, actor, question_id, body)


@router.get("/feedback", response_model=FeedbackPage)
async def feedback(
    _: Reviewer,
    session: SessionDep,
    status: FeedbackStatus | None = None,
    page: Page = 1,
    page_size: PageSize = 20,
) -> FeedbackPage:
    items, total = await service.list_feedback(session, status, page, page_size)
    return FeedbackPage(items=items, total=total)


@router.patch("/feedback/{feedback_id}", response_model=FeedbackItem)
async def resolve_feedback(
    feedback_id: uuid.UUID,
    body: FeedbackResolve,
    request: Request,
    actor: Reviewer,
    session: SessionDep,
    settings: SettingsDep,
) -> FeedbackItem:
    return await service.resolve_feedback(
        session, settings, request, actor, feedback_id, body.status, body.resolution_note
    )


@router.get("/users", response_model=AdminUserPage)
async def users(
    _: Admin,
    session: SessionDep,
    q: Annotated[str | None, Query(max_length=100)] = None,
    page: Page = 1,
    page_size: PageSize = 20,
) -> AdminUserPage:
    rows, total = await service.list_users(session, q, page, page_size)
    return AdminUserPage(items=[UserOut.of(u) for u in rows], total=total)


@router.patch("/users/{user_id}", response_model=UserOut)
async def patch_user(
    user_id: uuid.UUID,
    body: UserPatch,
    request: Request,
    actor: Admin,
    session: SessionDep,
    settings: SettingsDep,
) -> UserOut:
    user = await service.patch_user(
        session, settings, request, actor, user_id, body.roles, body.is_active
    )
    return UserOut.of(user)


@router.get("/audit-logs", response_model=AuditLogPage)
async def audit_logs(
    _: Admin,
    session: SessionDep,
    entity_type: Annotated[str | None, Query(max_length=30)] = None,
    actor_id: uuid.UUID | None = None,
    start: Annotated[datetime | None, Query(alias="from")] = None,
    end: Annotated[datetime | None, Query(alias="to")] = None,
    page: Page = 1,
    page_size: PageSize = 50,
) -> AuditLogPage:
    items, total = await service.list_audit(
        session, entity_type, actor_id, start, end, page, page_size
    )
    return AuditLogPage(items=items, total=total)
