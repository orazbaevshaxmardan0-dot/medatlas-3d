"""Split source text into retrieval chunks (SRS §3.8 "Chunking": ~400-600 tokens, 15% overlap)."""

from __future__ import annotations

import math
import re

TARGET_TOKENS = 450
MAX_TOKENS = 600
OVERLAP = 0.15
# Words → tokens for English anatomy prose; only used for sizing, never for billing.
TOKENS_PER_WORD = 1.3

_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z(])")


def estimate_tokens(text: str) -> int:
    return math.ceil(len(text.split()) * TOKENS_PER_WORD)


def _pieces(paragraphs: list[str]) -> list[str]:
    """Paragraphs, with over-long ones split at sentence boundaries."""
    out: list[str] = []
    for para in paragraphs:
        if estimate_tokens(para) <= MAX_TOKENS:
            out.append(para)
            continue
        current = ""
        for sentence in _SENTENCE_RE.split(para):
            candidate = f"{current} {sentence}".strip()
            if current and estimate_tokens(candidate) > TARGET_TOKENS:
                out.append(current)
                current = sentence
            else:
                current = candidate
        if current:
            out.append(current)
    return out


def chunk_paragraphs(paragraphs: list[str]) -> list[str]:
    """Greedy packing on paragraph boundaries; each chunk after the first starts with the
    last ~15% of the previous chunk so facts that straddle a boundary stay retrievable."""
    chunks: list[str] = []
    current: list[str] = []
    for piece in _pieces([p for p in paragraphs if p.strip()]):
        candidate = "\n\n".join([*current, piece])
        if current and estimate_tokens(candidate) > TARGET_TOKENS:
            chunks.append("\n\n".join(current))
            words = chunks[-1].split()
            tail = " ".join(words[-max(1, int(len(words) * OVERLAP)) :])
            current = [f"… {tail}", piece]
        else:
            current.append(piece)
    if current:
        chunks.append("\n\n".join(current))
    return chunks
