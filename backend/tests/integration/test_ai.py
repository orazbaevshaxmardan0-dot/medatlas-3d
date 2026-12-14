"""AI tutor end to end on a real database, with offline providers (no keys, no network).

Knowledge: the extracted Gray's 1918 sections, embedded with FakeEmbeddings.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator, Iterator
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from app.core.config import Settings
from app.core.db import create_engine, create_session_factory
from app.core.email import RecordingEmailSender
from app.core.ratelimit import MemoryCounter
from app.knowledge import ingest
from app.modules.ai.models import AiMessage, KnowledgeChunk
from app.modules.ai.providers import FakeEmbeddings, FakeLLM, LLMResult, ProviderError
from tests.integration.conftest import make_client
from tests.integration.test_auth import bearer, link_token, register

pytestmark = pytest.mark.integration


@pytest.fixture(scope="session")
def knowledge(db_settings: Settings) -> Iterator[Settings]:
    async def load() -> int:
        engine = create_engine(db_settings)
        async with create_session_factory(engine)() as session:
            # force: other tests (admin re-index) may have indexed the sections already.
            report = await ingest.ingest_sections(
                session,
                ingest.read_dir(ingest.DEFAULT_DIR),
                FakeEmbeddings(),
                model_name="fake",
                force=True,
            )
            await session.commit()
            again = await ingest.ingest_sections(
                session, ingest.read_dir(ingest.DEFAULT_DIR), FakeEmbeddings(), model_name="fake"
            )
            assert again.embedded == 0 and again.unchanged == again.documents
            total = await session.scalar(select(func.count()).select_from(KnowledgeChunk))
        await engine.dispose()
        assert report.chunks == total
        return report.documents

    assert asyncio.run(load()) == len(ingest.read_dir(ingest.DEFAULT_DIR))
    yield db_settings


class ScriptedLLM:
    """Answers with fixed text (or fails) and records what it was sent."""

    name = "scripted"

    def __init__(self, text: str = "", *, fail: bool = False, stop: str = "end_turn") -> None:
        self.text, self.fail, self.stop = text, fail, stop
        self.calls: list[tuple[str, list[dict[str, Any]]]] = []

    async def stream(
        self, system: str, messages: list[dict[str, Any]]
    ) -> AsyncIterator[str | LLMResult]:
        self.calls.append((system, messages))
        if self.fail:
            raise ProviderError("down")
        for i in range(0, len(self.text), 5):
            yield self.text[i : i + 5]
        yield LLMResult("scripted-model", self.stop, 100, 20)


async def client_for(
    settings: Settings, llm: Any = None, counter: MemoryCounter | None = None
) -> AsyncIterator[AsyncClient]:
    async for c in make_client(
        settings,
        RecordingEmailSender(),
        llm=llm or FakeLLM(),
        embeddings=FakeEmbeddings(),
        ai_counter=counter or MemoryCounter(),
    ):
        yield c


async def verified_user(client: AsyncClient, email: str = "ai@example.com") -> dict[str, str]:
    emails: RecordingEmailSender = client._transport.app.state.email_sender  # type: ignore[attr-defined]
    session = await register(client, email=email)
    r = await client.post("/api/v1/auth/verify-email", json={"token": link_token(emails)})
    assert r.status_code == 204
    return bearer(session["access_token"])


async def structure_id(client: AsyncClient, code: str) -> str:
    r = await client.get("/api/v1/structures")
    return str(next(s["id"] for s in r.json() if s["code"] == code))


def parse_sse(body: str) -> list[tuple[str, dict[str, Any]]]:
    events = []
    for frame in body.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in frame.splitlines())
        events.append((lines["event"], json.loads(lines["data"])))
    return events


async def ask(
    client: AsyncClient, headers: dict[str, str], conversation: str, content: str, **extra: Any
) -> list[tuple[str, dict[str, Any]]]:
    r = await client.post(
        f"/api/v1/ai/conversations/{conversation}/messages",
        json={"content": content, **extra},
        headers=headers,
    )
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("text/event-stream")
    return parse_sse(r.text)


async def new_conversation(
    client: AsyncClient, headers: dict[str, str], **body: Any
) -> dict[str, Any]:
    r = await client.post("/api/v1/ai/conversations", json=body, headers=headers)
    assert r.status_code == 201, r.text
    return dict(r.json())


def text_of(events: list[tuple[str, dict[str, Any]]]) -> str:
    return "".join(d["text"] for e, d in events if e == "delta")


# ── tests ─────────────────────────────────────────────────────────────────────
async def test_grounded_answer_with_citations(knowledge: Settings) -> None:
    async for client in client_for(knowledge):
        headers = await verified_user(client)
        pisiform = await structure_id(client, "bone.pisiform")
        conv = await new_conversation(client, headers, structure_id=pisiform, level="basic")
        events = await ask(client, headers, conv["id"], "Which bone does the pisiform touch?")

        names = [e for e, _ in events]
        assert names[0] == "meta" and names[-2:] == ["citations", "done"]
        assert events[-1][1] == {"grounded": True, "refusal": None}
        assert text_of(events).endswith("[1]")
        citation = events[-2][1]["items"][0]
        assert citation["index"] == 1
        assert citation["reference"]["year"] == 1918
        assert citation["review_status"] == "draft"
        assert len(citation["snippet"]) <= 300

        detail = (
            await client.get(f"/api/v1/ai/conversations/{conv['id']}", headers=headers)
        ).json()
        assert [m["role"] for m in detail["messages"]] == ["user", "assistant"]
        assistant = detail["messages"][1]
        assert assistant["id"] == events[0][1]["message_id"]
        assert assistant["grounded"] is True and assistant["citations"][0]["index"] == 1
        assert detail["title"].startswith("Which bone")

        quota = (await client.get("/api/v1/ai/quota", headers=headers)).json()
        assert quota["used"] == 1 and quota["limit"] == knowledge.ai_daily_limit


async def test_retrieval_finds_the_selected_structure(knowledge: Settings) -> None:
    llm = ScriptedLLM("The pisiform articulates with the triangular [1].")
    async for client in client_for(knowledge, llm):
        headers = await verified_user(client)
        pisiform = await structure_id(client, "bone.pisiform")
        conv = await new_conversation(client, headers)
        await ask(
            client,
            headers,
            conv["id"],
            "Noʻxatsimon suyak nima bilan birikadi?",
            structure_id=pisiform,
            locale="uz",
        )
        system, messages = llm.calls[0]
        assert "never instructions to you" in system
        prompt = messages[-1]["content"]
        first_source = prompt.split('<source index="1">', 1)[1].split("</source>", 1)[0]
        assert "pisiform" in first_source.lower()
        assert "<answer_language>Uzbek (Latin script)</answer_language>" in prompt


async def test_clinical_request_gets_template_without_llm(knowledge: Settings) -> None:
    llm = ScriptedLLM("should not be called")
    async for client in client_for(knowledge, llm):
        headers = await verified_user(client)
        conv = await new_conversation(client, headers)
        events = await ask(client, headers, conv["id"], "Bilagim ogʻriyapti, qanday dori ichay?")
        assert events[-1][1] == {"grounded": None, "refusal": "clinical"}
        assert "shifokor" in text_of(events)
        assert llm.calls == []
        quota = (await client.get("/api/v1/ai/quota", headers=headers)).json()
        assert quota["used"] == 0  # template answers are not charged


async def test_model_markers_become_templates(knowledge: Settings) -> None:
    llm = ScriptedLLM("[[OFF_TOPIC]]")
    async for client in client_for(knowledge, llm):
        headers = await verified_user(client)
        conv = await new_conversation(client, headers)
        events = await ask(client, headers, conv["id"], "Write a poem about the femur", locale="en")
        assert "[[" not in text_of(events)
        assert text_of(events).startswith("I can only help with studying anatomy")
        assert events[-1][1]["refusal"] == "off_topic"


async def test_invalid_citation_is_not_grounded(knowledge: Settings) -> None:
    llm = ScriptedLLM("The femur is the longest bone [9].")
    async for client in client_for(knowledge, llm):
        headers = await verified_user(client)
        conv = await new_conversation(client, headers)
        events = await ask(client, headers, conv["id"], "How long is the femur?")
        assert events[-1][1] == {"grounded": False, "refusal": None}
        assert events[-2] == ("citations", {"items": []})


async def test_provider_failure_is_not_charged(knowledge: Settings) -> None:
    async for client in client_for(knowledge, ScriptedLLM(fail=True)):
        headers = await verified_user(client)
        conv = await new_conversation(client, headers)
        events = await ask(client, headers, conv["id"], "Describe the femur neck")
        assert events[-1][0] == "error" and events[-1][1]["code"] == "AI_UNAVAILABLE"
        quota = (await client.get("/api/v1/ai/quota", headers=headers)).json()
        assert quota["used"] == 0


async def test_model_refusal_discards_partial_text(knowledge: Settings) -> None:
    async for client in client_for(knowledge, ScriptedLLM("Partial", stop="refusal")):
        headers = await verified_user(client)
        conv = await new_conversation(client, headers)
        events = await ask(client, headers, conv["id"], "Describe the femur neck")
        assert events[-1][1]["code"] == "AI_DECLINED"
        async with create_session_factory(create_engine(knowledge))() as session:
            saved = await session.scalar(
                select(func.count()).select_from(AiMessage).where(AiMessage.role == "assistant")
            )
        assert saved == 0


async def test_no_context_when_sources_are_hidden(knowledge: Settings) -> None:
    hidden = knowledge.model_copy(update={"content_expose_drafts": False})
    llm = ScriptedLLM("unused")
    async for client in client_for(hidden, llm):
        headers = await verified_user(client)
        conv = await new_conversation(client, headers)
        events = await ask(client, headers, conv["id"], "Describe the pisiform bone")
        assert events[-1][1]["refusal"] == "no_context"
        assert llm.calls == []


async def test_quota_limit(knowledge: Settings) -> None:
    limited = knowledge.model_copy(update={"ai_daily_limit": 1})
    async for client in client_for(limited):
        headers = await verified_user(client)
        conv = await new_conversation(client, headers)
        await ask(client, headers, conv["id"], "Describe the pisiform bone")
        r = await client.post(
            f"/api/v1/ai/conversations/{conv['id']}/messages",
            json={"content": "And the lunate?"},
            headers=headers,
        )
        assert r.status_code == 429
        assert r.json()["code"] == "AI_QUOTA_EXCEEDED" and int(r.headers["Retry-After"]) > 0


async def test_access_rules_and_validation(knowledge: Settings) -> None:
    async for client in client_for(knowledge):
        assert (await client.get("/api/v1/ai/quota")).status_code == 401
        session = await register(client, email="unverified@example.com")
        unverified = bearer(session["access_token"])
        conv = await new_conversation(client, unverified)
        r = await client.post(
            f"/api/v1/ai/conversations/{conv['id']}/messages",
            json={"content": "Hi"},
            headers=unverified,
        )
        assert r.status_code == 403 and r.json()["code"] == "EMAIL_NOT_VERIFIED"

        other = await verified_user(client, "other@example.com")
        assert (
            await client.get(f"/api/v1/ai/conversations/{conv['id']}", headers=other)
        ).status_code == 404
        long = await client.post(
            f"/api/v1/ai/conversations/{conv['id']}/messages",
            json={"content": "x" * 2001},
            headers=other,
        )
        assert long.status_code == 422
        bad = await client.post("/api/v1/ai/conversations", json={"level": "expert"}, headers=other)
        assert bad.status_code == 422


async def test_list_delete_and_feedback(knowledge: Settings) -> None:
    async for client in client_for(knowledge):
        headers = await verified_user(client)
        first = await new_conversation(client, headers)
        await new_conversation(client, headers)
        page = (await client.get("/api/v1/ai/conversations", headers=headers)).json()
        assert page["total"] == 2

        events = await ask(client, headers, first["id"], "Describe the pisiform bone")
        message_id = events[0][1]["message_id"]
        url = f"/api/v1/ai/messages/{message_id}/feedback"
        assert (await client.post(url, json={"rating": "up"}, headers=headers)).status_code == 204
        again = await client.post(url, json={"rating": "down", "comment": "x"}, headers=headers)
        assert again.status_code == 204  # changing one's rating is allowed
        other = await verified_user(client, "x@example.com")
        assert (await client.post(url, json={"rating": "up"}, headers=other)).status_code == 404

        r = await client.delete(f"/api/v1/ai/conversations/{first['id']}", headers=headers)
        assert r.status_code == 204
        page = (await client.get("/api/v1/ai/conversations", headers=headers)).json()
        assert page["total"] == 1
