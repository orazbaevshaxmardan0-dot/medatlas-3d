"""Quiz endpoints (docs/api/openapi.yaml, tag quiz)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.deps import CurrentUser, SessionDep, SettingsDep
from app.core.locale import LocaleDep
from app.modules.quiz import service
from app.modules.quiz.schemas import (
    AttemptInProgress,
    AttemptPage,
    AttemptResult,
    GivenAnswer,
    QuizOut,
    ReviewStatus,
    StartAttempt,
)

router = APIRouter(tags=["quiz"])


@router.get("/quizzes", response_model=list[QuizOut])
async def list_quizzes(session: SessionDep, locale: LocaleDep) -> list[QuizOut]:
    return await service.list_quizzes(session, locale)


@router.get("/quiz/attempts", response_model=AttemptPage)
async def list_attempts(
    user: CurrentUser,
    session: SessionDep,
    locale: LocaleDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> AttemptPage:
    return await service.list_attempts(session, user, locale, page, page_size)


@router.get("/quiz/review", response_model=ReviewStatus)
async def review_status(
    user: CurrentUser, session: SessionDep, settings: SettingsDep
) -> ReviewStatus:
    return await service.review_status(session, settings, user)


@router.post("/quiz/review", response_model=AttemptInProgress, status_code=201)
async def start_review(
    user: CurrentUser, session: SessionDep, settings: SettingsDep, locale: LocaleDep
) -> AttemptInProgress:
    return await service.start_review(session, settings, user, locale)


@router.post("/quiz/attempts", response_model=AttemptInProgress, status_code=201)
async def start_attempt(
    body: StartAttempt,
    user: CurrentUser,
    session: SessionDep,
    settings: SettingsDep,
    locale: LocaleDep,
) -> AttemptInProgress:
    return await service.start_attempt(session, settings, user, body.quiz_id, locale)


@router.get("/quiz/attempts/{attempt_id}", response_model=AttemptInProgress)
async def get_attempt(
    attempt_id: uuid.UUID, user: CurrentUser, session: SessionDep, locale: LocaleDep
) -> AttemptInProgress:
    return await service.get_attempt(session, user, attempt_id, locale)


@router.put("/quiz/attempts/{attempt_id}/answers/{question_id}", status_code=204)
async def save_answer(
    attempt_id: uuid.UUID,
    question_id: uuid.UUID,
    body: GivenAnswer,
    user: CurrentUser,
    session: SessionDep,
) -> Response:
    await service.save_answer(session, user, attempt_id, question_id, body)
    return Response(status_code=204)


@router.post("/quiz/attempts/{attempt_id}/submit", response_model=AttemptResult)
async def submit(
    attempt_id: uuid.UUID, user: CurrentUser, session: SessionDep, locale: LocaleDep
) -> AttemptResult:
    return await service.submit(session, user, attempt_id, locale)


@router.get("/quiz/attempts/{attempt_id}/result", response_model=AttemptResult)
async def result(
    attempt_id: uuid.UUID, user: CurrentUser, session: SessionDep, locale: LocaleDep
) -> AttemptResult:
    return await service.result(session, user, attempt_id, locale)
