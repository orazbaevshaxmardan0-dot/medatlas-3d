"""AI tutor endpoints (docs/api/openapi.yaml, tag AI)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import StreamingResponse

from app.core.deps import CurrentUser, SessionDep, SettingsDep
from app.core.errors import AppError
from app.core.ratelimit import Counter
from app.modules.ai import service
from app.modules.ai.providers import EmbeddingProvider, LLMProvider
from app.modules.ai.schemas import (
    AskRequest,
    ConversationCreate,
    ConversationDetail,
    ConversationOut,
    ConversationPage,
    FeedbackRequest,
    QuotaOut,
)

router = APIRouter(prefix="/ai", tags=["AI"])


def get_counter(request: Request) -> Counter:
    counter: Counter = request.app.state.ai_counter
    return counter


def get_llm(request: Request) -> LLMProvider:
    llm: LLMProvider = request.app.state.llm
    return llm


def get_embeddings(request: Request) -> EmbeddingProvider:
    embeddings: EmbeddingProvider = request.app.state.embeddings
    return embeddings


CounterDep = Annotated[Counter, Depends(get_counter)]


@router.get("/quota", response_model=QuotaOut)
async def quota(user: CurrentUser, settings: SettingsDep, counter: CounterDep) -> QuotaOut:
    return await service.get_quota(counter, settings, user)


@router.get("/conversations", response_model=ConversationPage)
async def list_conversations(
    user: CurrentUser,
    session: SessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ConversationPage:
    return await service.list_conversations(session, user, page, page_size)


@router.post("/conversations", response_model=ConversationOut, status_code=201)
async def create_conversation(
    body: ConversationCreate, user: CurrentUser, session: SessionDep
) -> ConversationOut:
    return await service.create_conversation(session, user, body)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> ConversationDetail:
    conversation = await service.get_owned(session, user, conversation_id)
    return await service.conversation_detail(session, conversation)


@router.delete("/conversations/{conversation_id}", status_code=204)
async def delete_conversation(
    conversation_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> Response:
    conversation = await service.get_owned(session, user, conversation_id)
    await service.delete_conversation(session, conversation)
    return Response(status_code=204)


@router.post(
    "/conversations/{conversation_id}/messages",
    response_class=StreamingResponse,
    responses={200: {"content": {"text/event-stream": {}}}},
)
async def ask(
    conversation_id: uuid.UUID,
    body: AskRequest,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
    settings: SettingsDep,
    counter: CounterDep,
    llm: Annotated[LLMProvider, Depends(get_llm)],
    embeddings: Annotated[EmbeddingProvider, Depends(get_embeddings)],
) -> StreamingResponse:
    if user.email_verified_at is None:
        raise AppError(403, "EMAIL_NOT_VERIFIED", "Verify your email to use the AI tutor.")
    conversation = await service.get_owned(session, user, conversation_id)
    if body.structure_id is not None:
        await service.get_structure(session, body.structure_id)
    quota_key = await service.reserve_quota(counter, settings, user)
    ctx = service.ask_context(settings, user, conversation, body, quota_key)
    stream = service.answer(
        ctx,
        settings=settings,
        session_factory=request.app.state.session_factory,
        llm=llm,
        embeddings=embeddings,
        counter=counter,
    )
    return StreamingResponse(
        stream,
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/messages/{message_id}/feedback", status_code=204)
async def feedback(
    message_id: uuid.UUID, body: FeedbackRequest, user: CurrentUser, session: SessionDep
) -> Response:
    await service.save_feedback(session, user, message_id, body)
    return Response(status_code=204)
