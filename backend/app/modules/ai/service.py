"""AI tutor: conversations, quota and the RAG answer pipeline (SRS §3.8)."""

from __future__ import annotations

import json
import re
import time
import uuid
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from datetime import time as dtime
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.errors import AppError
from app.core.metrics import AI_ANSWERS
from app.core.ratelimit import Counter
from app.core.types import ContentStatus, uuid7
from app.modules.ai import guard
from app.modules.ai.models import AiConversation, AiMessage, AiMessageFeedback, AiRole
from app.modules.ai.providers import EmbeddingProvider, LLMProvider, LLMResult, ProviderError
from app.modules.ai.retrieval import Retrieved, is_sufficient, retrieve
from app.modules.ai.schemas import (
    AskRequest,
    CitationOut,
    ConversationCreate,
    ConversationDetail,
    ConversationOut,
    ConversationPage,
    FeedbackRequest,
    MessageOut,
    QuotaOut,
)
from app.modules.anatomy.models import AnatomyReference, AnatomyStructure
from app.modules.anatomy.schemas import ReferenceOut
from app.modules.anatomy.service import visible_statuses
from app.modules.users.models import User

PROMPT_VERSION = "tutor_v1"
SYSTEM_PROMPT = (Path(__file__).parent / "prompts" / f"{PROMPT_VERSION}.md").read_text(
    encoding="utf-8"
)
HISTORY_MESSAGES = 6
SNIPPET_CHARS = 280
LANGUAGES = {"uz": "Uzbek (Latin script)", "en": "English", "ru": "Russian", "kaa": "Karakalpak"}
_CITE_RE = re.compile(r"\[(\d{1,2})\]")

CONVERSATION_NOT_FOUND = "CONVERSATION_NOT_FOUND"


# ── quota ─────────────────────────────────────────────────────────────────────
def quota_key(user_id: uuid.UUID, day: date) -> str:
    return f"ai:quota:{user_id}:{day.isoformat()}"


def _next_midnight(now: datetime) -> datetime:
    return datetime.combine(now.date() + timedelta(days=1), dtime.min, tzinfo=UTC)


async def get_quota(counter: Counter, settings: Settings, user: User) -> QuotaOut:
    now = datetime.now(UTC)
    used = await counter.get(quota_key(user.id, now.date()))
    return QuotaOut(limit=settings.ai_daily_limit, used=max(0, used), resets_at=_next_midnight(now))


async def reserve_quota(counter: Counter, settings: Settings, user: User) -> str:
    """Take one unit now (so parallel requests cannot overshoot); released if not charged."""
    now = datetime.now(UTC)
    key = quota_key(user.id, now.date())
    reset_in = int((_next_midnight(now) - now).total_seconds()) + 1
    if await counter.incr(key, reset_in + 3600) > settings.ai_daily_limit:
        await counter.decr(key)
        raise AppError(
            429,
            "AI_QUOTA_EXCEEDED",
            "Daily AI message limit reached.",
            headers={"Retry-After": str(reset_in)},
        )
    return key


# ── conversations ─────────────────────────────────────────────────────────────
def _conversation_out(c: AiConversation) -> ConversationOut:
    return ConversationOut(
        id=c.id,
        title=c.title,
        structure_id=c.structure_id,
        level=c.level,
        created_at=c.created_at,
    )


async def get_structure(session: AsyncSession, structure_id: uuid.UUID) -> AnatomyStructure:
    structure = await session.get(AnatomyStructure, structure_id)
    if structure is None:
        raise AppError(404, "STRUCTURE_NOT_FOUND", "Structure not found.")
    return structure


async def create_conversation(
    session: AsyncSession, user: User, body: ConversationCreate
) -> ConversationOut:
    if body.structure_id is not None:
        await get_structure(session, body.structure_id)
    conversation = AiConversation(user_id=user.id, structure_id=body.structure_id, level=body.level)
    session.add(conversation)
    await session.commit()
    await session.refresh(conversation)
    return _conversation_out(conversation)


async def list_conversations(
    session: AsyncSession, user: User, page: int, page_size: int
) -> ConversationPage:
    total = await session.scalar(
        select(func.count()).select_from(AiConversation).where(AiConversation.user_id == user.id)
    )
    rows = await session.scalars(
        select(AiConversation)
        .where(AiConversation.user_id == user.id)
        .order_by(AiConversation.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return ConversationPage(items=[_conversation_out(c) for c in rows], total=total or 0)


async def get_owned(
    session: AsyncSession, user: User, conversation_id: uuid.UUID
) -> AiConversation:
    conversation = await session.get(AiConversation, conversation_id)
    # Someone else's conversation is reported exactly like a missing one.
    if conversation is None or conversation.user_id != user.id:
        raise AppError(404, CONVERSATION_NOT_FOUND, "Conversation not found.")
    return conversation


def _reference_out(ref: AnatomyReference) -> ReferenceOut:
    return ReferenceOut(
        id=ref.id,
        title=ref.title,
        authors=ref.authors,
        publisher=ref.publisher,
        year=ref.year,
        edition=ref.edition,
        url=ref.url,
        license=ref.license,
        pages=None,
    )


def _citations_out(
    stored: Sequence[dict[str, Any]], refs: dict[uuid.UUID, AnatomyReference]
) -> list[CitationOut]:
    out = []
    for item in stored:
        ref = refs.get(uuid.UUID(item["reference_id"])) if item.get("reference_id") else None
        if ref is None:
            continue
        out.append(
            CitationOut(
                index=item["index"],
                reference=_reference_out(ref),
                structure_id=uuid.UUID(item["structure_id"]) if item.get("structure_id") else None,
                snippet=item["snippet"],
                review_status="approved" if ref.status == ContentStatus.approved else "draft",
            )
        )
    return out


async def _references(
    session: AsyncSession, ids: set[uuid.UUID]
) -> dict[uuid.UUID, AnatomyReference]:
    if not ids:
        return {}
    rows = await session.scalars(select(AnatomyReference).where(AnatomyReference.id.in_(ids)))
    return {r.id: r for r in rows}


def _message_out(m: AiMessage, refs: dict[uuid.UUID, AnatomyReference]) -> MessageOut:
    return MessageOut(
        id=m.id,
        role=m.role.value,
        content=m.content,
        citations=_citations_out(m.citations, refs),
        grounded=m.grounded,
        refusal=m.refusal,
        created_at=m.created_at,
    )


async def conversation_detail(
    session: AsyncSession, conversation: AiConversation
) -> ConversationDetail:
    messages = list(
        await session.scalars(
            select(AiMessage)
            .where(AiMessage.conversation_id == conversation.id)
            .order_by(AiMessage.created_at, AiMessage.id)
        )
    )
    ref_ids = {
        uuid.UUID(c["reference_id"]) for m in messages for c in m.citations if c.get("reference_id")
    }
    refs = await _references(session, ref_ids)
    return ConversationDetail(
        **_conversation_out(conversation).model_dump(),
        messages=[_message_out(m, refs) for m in messages],
    )


async def delete_conversation(session: AsyncSession, conversation: AiConversation) -> None:
    await session.delete(conversation)
    await session.commit()


async def save_feedback(
    session: AsyncSession, user: User, message_id: uuid.UUID, body: FeedbackRequest
) -> None:
    message = await session.get(AiMessage, message_id)
    conversation = await session.get(AiConversation, message.conversation_id) if message else None
    if (
        message is None
        or message.role != AiRole.assistant
        or conversation is None
        or conversation.user_id != user.id
    ):
        raise AppError(404, "MESSAGE_NOT_FOUND", "Message not found.")
    await session.merge(
        AiMessageFeedback(
            message_id=message_id, user_id=user.id, rating=body.rating, comment=body.comment
        )
    )
    await session.commit()


# ── answering ─────────────────────────────────────────────────────────────────
def sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"


def _escape(text: str) -> str:
    """User text and sources cannot open or close our XML-like blocks (SRS AI-04)."""
    return text.replace("<", "\u2039").replace(">", "\u203a")  # single angle quotes


def build_user_turn(
    question: str,
    results: Sequence[Retrieved],
    *,
    level: str,
    locale: str,
    structure: AnatomyStructure | None,
) -> str:
    sources = "\n".join(
        f'<source index="{i}">\n{_escape(r.content)}\n</source>'
        for i, r in enumerate(results, start=1)
    )
    parts = [f"<context>\n{sources}\n</context>"]
    if structure is not None:
        names = {t.locale: t.name for t in structure.translations}
        label = " / ".join(n for n in (structure.latin_name, names.get("en"), names.get("uz")) if n)
        parts.append(f"<selected_structure>{_escape(label)}</selected_structure>")
    parts.append(f"<student_level>{level}</student_level>")
    parts.append(f"<answer_language>{LANGUAGES.get(locale, 'Uzbek')}</answer_language>")
    parts.append(f"<question>\n{_escape(question)}\n</question>")
    return "\n".join(parts)


def _history(messages: Sequence[AiMessage]) -> list[dict[str, Any]]:
    """Last turns as plain text; old citation numbers are dropped (they pointed to other
    sources). Consecutive same-role messages (e.g. after an error) are merged."""
    out: list[dict[str, Any]] = []
    for m in messages[-HISTORY_MESSAGES:]:
        content = _CITE_RE.sub("", m.content) if m.role == AiRole.assistant else m.content
        role = m.role.value
        if out and out[-1]["role"] == role:
            out[-1]["content"] += "\n\n" + content
        else:
            out.append({"role": role, "content": content})
    while out and out[0]["role"] != "user":
        out.pop(0)
    return out


def check_citations(text: str, n_sources: int) -> tuple[list[int], bool]:
    """Indices cited (first-use order) and whether every cited index exists (SRS step 6)."""
    seen: list[int] = []
    valid = True
    for match in _CITE_RE.finditer(text):
        index = int(match.group(1))
        if not 1 <= index <= n_sources:
            valid = False
        elif index not in seen:
            seen.append(index)
    return seen, valid


def _snippet(content: str) -> str:
    body = content.split("\n", 1)[1] if "\n" in content else content
    if body.startswith("… ") and "\n\n" in body:
        body = body.split("\n\n", 1)[1]  # skip the overlap carried over from the last chunk
    body = " ".join(body.split())
    return body if len(body) <= SNIPPET_CHARS else body[: SNIPPET_CHARS - 1].rstrip() + "…"


@dataclass
class AskContext:
    user_id: uuid.UUID
    statuses: tuple[ContentStatus, ...]
    locale: str
    level: str
    conversation_id: uuid.UUID
    structure_id: uuid.UUID | None
    question: str
    quota_key: str


def ask_context(
    settings: Settings, user: User, conversation: AiConversation, body: AskRequest, quota: str
) -> AskContext:
    """Everything the stream needs, read while the request's session is still open."""
    locale = body.locale or user.locale or "uz"
    return AskContext(
        user_id=user.id,
        statuses=visible_statuses(settings, user),
        locale=locale,
        level=conversation.level,
        conversation_id=conversation.id,
        structure_id=body.structure_id or conversation.structure_id,
        question=body.content,
        quota_key=quota,
    )


async def answer(
    ctx: AskContext,
    *,
    settings: Settings,
    session_factory: async_sessionmaker[AsyncSession],
    llm: LLMProvider,
    embeddings: EmbeddingProvider,
    counter: Counter,
) -> AsyncIterator[str]:
    """SSE stream: meta → delta* → citations → done (or error). The quota unit reserved by the
    caller is kept only when the LLM produced an answer (AI-06: failures are not charged)."""
    started = time.monotonic()
    charged = False
    try:
        async with session_factory() as session:
            intent = guard.classify(ctx.question)
            previous = list(
                await session.scalars(
                    select(AiMessage)
                    .where(AiMessage.conversation_id == ctx.conversation_id)
                    .order_by(AiMessage.created_at, AiMessage.id)
                )
            )
            session.add(
                AiMessage(
                    conversation_id=ctx.conversation_id,
                    role=AiRole.user,
                    content=ctx.question,
                    intent=intent,
                )
            )
            conversation = await session.get(AiConversation, ctx.conversation_id)
            if conversation is not None and not conversation.title:
                conversation.title = " ".join(ctx.question.split())[:80]
            await session.commit()

            message_id = uuid7()
            yield sse("meta", {"message_id": str(message_id)})

            structure = None
            if ctx.structure_id is not None:
                structure = await session.get(AnatomyStructure, ctx.structure_id)

            refusal: guard.Refusal | None = "clinical" if intent == "clinical_request" else None
            results: list[Retrieved] = []
            if refusal is None:
                vector = (await embeddings.embed([ctx.question], "query"))[0]
                results = await retrieve(
                    session,
                    vector,
                    ctx.question,
                    statuses=ctx.statuses,
                    structure_id=structure.id if structure else None,
                    structure_group=structure.group_code if structure else None,
                    extra_terms=_structure_terms(structure),
                )
                if not is_sufficient(results, settings.ai_min_similarity):
                    refusal = "no_context"

            if refusal is not None:
                text = guard.template(refusal, ctx.locale)
                yield sse("delta", {"text": text})
                await _save_assistant(
                    session, ctx, message_id, text, refusal=refusal, intent=intent, started=started
                )
                AI_ANSWERS.labels(refusal).inc()
                yield sse("done", {"grounded": None, "refusal": refusal})
                return

            prompt_messages = [
                *_history(previous),
                {
                    "role": "user",
                    "content": build_user_turn(
                        ctx.question,
                        results,
                        level=ctx.level,
                        locale=ctx.locale,
                        structure=structure,
                    ),
                },
            ]
            if prompt_messages[0]["role"] != "user" or (
                len(prompt_messages) > 1 and prompt_messages[-2]["role"] == "user"
            ):
                prompt_messages = prompt_messages[-1:]

            full = ""
            emitted = False
            result: LLMResult | None = None
            async for item in llm.stream(SYSTEM_PROMPT, prompt_messages):
                if isinstance(item, LLMResult):
                    result = item
                    continue
                full += item
                if emitted:
                    yield sse("delta", {"text": item})
                elif not _may_be_marker(full):
                    emitted = True
                    yield sse("delta", {"text": full})

            if result is None:
                raise ProviderError("stream ended without a result")
            if result.stop_reason == "refusal":
                # The whole model chain declined (rare for anatomy). Partial text is discarded.
                AI_ANSWERS.labels("declined").inc()
                yield sse("error", _problem(502, "AI_DECLINED", "The AI declined to answer."))
                return

            charged = True
            marker = None if emitted else guard.marker_of(full)
            if marker is not None:
                text = guard.template(marker, ctx.locale)
                yield sse("delta", {"text": text})
                await _save_assistant(
                    session,
                    ctx,
                    message_id,
                    text,
                    refusal=marker,
                    intent=intent,
                    started=started,
                    result=result,
                )
                AI_ANSWERS.labels(marker).inc()
                yield sse("done", {"grounded": None, "refusal": marker})
                return
            if not emitted:
                yield sse("delta", {"text": full})

            cited, all_valid = check_citations(full, len(results))
            stored = [
                {
                    "index": i,
                    "chunk_id": str(results[i - 1].chunk_id),
                    "reference_id": str(results[i - 1].reference_id)
                    if results[i - 1].reference_id
                    else None,
                    "structure_id": str(results[i - 1].structure_id)
                    if results[i - 1].structure_id
                    else None,
                    "snippet": _snippet(results[i - 1].content),
                }
                for i in cited
            ]
            grounded = bool(cited) and all_valid
            await _save_assistant(
                session,
                ctx,
                message_id,
                full,
                intent=intent,
                started=started,
                result=result,
                citations=stored,
                grounded=grounded,
            )
            refs = await _references(
                session, {uuid.UUID(str(c["reference_id"])) for c in stored if c["reference_id"]}
            )
            items = [c.model_dump(mode="json") for c in _citations_out(stored, refs)]
            yield sse("citations", {"items": items})
            AI_ANSWERS.labels("grounded" if grounded else "ungrounded").inc()
            yield sse("done", {"grounded": grounded, "refusal": None})
    except ProviderError:
        AI_ANSWERS.labels("provider_error").inc()
        yield sse(
            "error",
            _problem(503, "AI_UNAVAILABLE", "The AI service is unavailable. Try again later."),
        )
    finally:
        if not charged:
            await counter.decr(ctx.quota_key)


def _may_be_marker(text: str) -> bool:
    """Hold output back while it could still turn out to be a [[MARKER]]."""
    stripped = text.lstrip()
    if not stripped:
        return True
    return stripped.startswith(guard.MARKER_PREFIX[: len(stripped)]) and (
        len(stripped) <= guard.MARKER_MAX + 2
    )


def _structure_terms(structure: AnatomyStructure | None) -> list[str]:
    if structure is None:
        return []
    names = {t.locale: t.name for t in structure.translations}
    return [structure.latin_name, names.get("en", "")]


def _problem(status: int, code: str, detail: str) -> dict[str, Any]:
    return {
        "type": "about:blank",
        "title": detail,
        "status": status,
        "code": code,
        "detail": detail,
    }


async def _save_assistant(
    session: AsyncSession,
    ctx: AskContext,
    message_id: uuid.UUID,
    text: str,
    *,
    intent: str,
    started: float,
    refusal: str | None = None,
    result: LLMResult | None = None,
    citations: list[dict[str, Any]] | None = None,
    grounded: bool | None = None,
) -> None:
    session.add(
        AiMessage(
            id=message_id,
            conversation_id=ctx.conversation_id,
            role=AiRole.assistant,
            content=text,
            citations=citations or [],
            grounded=grounded,
            refusal=refusal,
            intent=intent,
            model=result.model if result else None,
            prompt_version=PROMPT_VERSION if result else None,
            tokens_in=result.tokens_in if result else None,
            tokens_out=result.tokens_out if result else None,
            latency_ms=int((time.monotonic() - started) * 1000),
        )
    )
    conversation = await session.get(AiConversation, ctx.conversation_id)
    if conversation is not None:
        conversation.updated_at = datetime.now(UTC)
    await session.commit()
