"""LLM and embedding providers behind small interfaces (SRS AI-01, AI-02).

Keys live only in backend settings. "fake" providers are deterministic and offline: they are
used by tests and by development without keys, and are rejected in production (config.py).
"""

from __future__ import annotations

import hashlib
import math
import re
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from typing import Any, Literal, Protocol

import anthropic
import httpx

from app.core.config import Settings
from app.core.text import normalize_search

InputType = Literal["query", "document"]


class ProviderError(Exception):
    """The provider failed (network, timeout, quota, refusal). Shown to users generically."""


@dataclass(frozen=True)
class LLMResult:
    model: str
    stop_reason: str | None
    tokens_in: int | None
    tokens_out: int | None


class LLMProvider(Protocol):
    name: str

    def stream(self, system: str, messages: list[dict[str, Any]]) -> AsyncIterator[str | LLMResult]:
        """Yield text deltas, then exactly one LLMResult."""
        ...


class EmbeddingProvider(Protocol):
    name: str
    dimension: int

    async def embed(self, texts: Sequence[str], input_type: InputType) -> list[list[float]]: ...


# ── Anthropic ─────────────────────────────────────────────────────────────────
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class AnthropicLLM:
    """Claude via the official SDK, streamed. Server-side refusal fallback is enabled
    (``fallbacks="default"``): if the model declines, the API continues on a fallback model in
    the same stream; a refusal of the whole chain is reported as ``stop_reason="refusal"``."""

    name = "anthropic"

    def __init__(self, settings: Settings, client: anthropic.AsyncAnthropic | None = None) -> None:
        key = settings.llm_api_key.get_secret_value() if settings.llm_api_key else None
        # No key in settings: the SDK resolves ANTHROPIC_API_KEY or an `ant auth login` profile.
        self._client = client or anthropic.AsyncAnthropic(
            api_key=key,
            timeout=settings.ai_timeout_seconds,
            max_retries=2,
        )
        self._model = settings.llm_model
        self._max_tokens = settings.llm_max_tokens
        self._effort = settings.llm_effort

    async def stream(
        self, system: str, messages: list[dict[str, Any]]
    ) -> AsyncIterator[str | LLMResult]:
        try:
            async with self._client.beta.messages.stream(
                model=self._model,
                max_tokens=self._max_tokens,
                system=system,
                messages=messages,  # type: ignore[arg-type]
                output_config={"effort": self._effort},
                betas=[FALLBACK_BETA],
                fallbacks="default",
            ) as stream:
                async for text in stream.text_stream:
                    yield text
                final = await stream.get_final_message()
        except anthropic.APIError as exc:  # timeouts, connection, 4xx/5xx after SDK retries
            raise ProviderError(type(exc).__name__) from exc
        yield LLMResult(
            model=final.model,
            stop_reason=final.stop_reason,
            tokens_in=final.usage.input_tokens,
            tokens_out=final.usage.output_tokens,
        )


# ── Voyage AI ─────────────────────────────────────────────────────────────────
VOYAGE_URL = "https://api.voyageai.com/v1/embeddings"


class VoyageEmbeddings:
    """Voyage AI embeddings over its REST API (no SDK dependency needed)."""

    name = "voyage"
    batch_size = 128

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        if not settings.embedding_api_key:
            raise ProviderError("EMBEDDING_API_KEY is not set")
        self._key = settings.embedding_api_key.get_secret_value()
        self._model = settings.embedding_model
        self.dimension = settings.embedding_dimension
        self._client = client or httpx.AsyncClient(timeout=settings.ai_timeout_seconds)

    async def embed(self, texts: Sequence[str], input_type: InputType) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self.batch_size):
            batch = list(texts[start : start + self.batch_size])
            try:
                response = await self._client.post(
                    VOYAGE_URL,
                    headers={"Authorization": f"Bearer {self._key}"},
                    json={
                        "input": batch,
                        "model": self._model,
                        "input_type": input_type,
                        "output_dimension": self.dimension,
                    },
                )
                response.raise_for_status()
            except httpx.HTTPError as exc:
                raise ProviderError(f"voyage: {type(exc).__name__}") from exc
            data = sorted(response.json()["data"], key=lambda item: item["index"])
            vectors.extend(item["embedding"] for item in data)
        return vectors


# ── Fakes (tests, offline development) ────────────────────────────────────────
_TOKEN_RE = re.compile(r"[a-z0-9]{3,}")


class FakeEmbeddings:
    """Hashed bag of words: texts that share words get a high cosine similarity."""

    name = "fake"

    def __init__(self, dimension: int = 1024) -> None:
        self.dimension = dimension

    async def embed(self, texts: Sequence[str], input_type: InputType) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    def _vector(self, text: str) -> list[float]:
        vec = [0.0] * self.dimension
        for token in _TOKEN_RE.findall(normalize_search(text)):
            digest = hashlib.blake2b(token.encode(), digest_size=8).digest()
            vec[int.from_bytes(digest[:4], "big") % self.dimension] += 1.0
        if not any(vec):
            vec[0] = 1.0  # no words: any unit vector
        norm = math.sqrt(sum(v * v for v in vec))
        return [v / norm for v in vec]


class FakeLLM:
    """Echoes the first sentence of the first source with a citation, in small deltas."""

    name = "fake"
    model = "fake-llm"

    async def stream(
        self, system: str, messages: list[dict[str, Any]]
    ) -> AsyncIterator[str | LLMResult]:
        prompt = str(messages[-1]["content"])
        match = re.search(r'<source index="1"[^>]*>\s*(?:[^\n]*\n)?(.+?[.!?])', prompt, re.S)
        sentence = match.group(1).strip() if match else ""
        answer = f"{sentence} [1]" if sentence else "[[NO_CONTEXT]]"
        for i in range(0, len(answer), 24):
            yield answer[i : i + 24]
        yield LLMResult(self.model, "end_turn", len(prompt) // 4, len(answer) // 4)


def build_llm(settings: Settings) -> LLMProvider:
    return AnthropicLLM(settings) if settings.llm_provider == "anthropic" else FakeLLM()


def build_embeddings(settings: Settings) -> EmbeddingProvider:
    if settings.embedding_provider == "voyage":
        return VoyageEmbeddings(settings)
    return FakeEmbeddings(settings.embedding_dimension)
