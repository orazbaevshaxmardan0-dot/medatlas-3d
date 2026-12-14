"""Hybrid retrieval (SRS §3.8 step 3-4): vector top-20 + lexical top-20 → RRF → top-6."""

from __future__ import annotations

import re
import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.text import normalize_search
from app.core.types import ContentStatus
from app.core.vector import to_pgvector

CANDIDATES = 20
TOP_K = 6
RRF_K = 60
# The structure picked in the explorer (or its group) counts like ~10 places higher.
STRUCTURE_BOOST = 1 / (RRF_K + 1) - 1 / (RRF_K + 11)

_SQL = text(
    """
WITH visible AS (
    SELECT c.id, c.embedding, c.tsv
    FROM knowledge_chunks c
    JOIN knowledge_documents d ON d.id = c.document_id
    LEFT JOIN anatomy_references r ON r.id = d.reference_id
    WHERE r.id IS NULL OR r.status::text = ANY(:statuses)
),
vec AS (
    SELECT id, 1 - (embedding <=> CAST(:qvec AS vector)) AS similarity,
           row_number() OVER (ORDER BY embedding <=> CAST(:qvec AS vector)) AS rank
    FROM visible
    ORDER BY embedding <=> CAST(:qvec AS vector)
    LIMIT :n
),
lex AS (
    SELECT id, row_number() OVER (ORDER BY ts_rank(tsv, query) DESC) AS rank
    FROM visible, to_tsquery('simple', :tsquery) AS query
    WHERE :tsquery <> '' AND tsv @@ query
    ORDER BY ts_rank(tsv, query) DESC
    LIMIT :n
)
SELECT c.id, c.structure_id, c.structure_group, c.content, d.reference_id,
       vec.similarity, vec.rank AS vec_rank, lex.rank AS lex_rank
FROM knowledge_chunks c
JOIN knowledge_documents d ON d.id = c.document_id
LEFT JOIN vec ON vec.id = c.id
LEFT JOIN lex ON lex.id = c.id
WHERE vec.id IS NOT NULL OR lex.id IS NOT NULL
"""
)

_WORD_RE = re.compile(r"[a-z]{3,}")
# Frequent words that carry no topic (en + uz), kept out of the lexical query.
_STOP = frozenset(
    "the and for with what which where how does are this that from into its has have "
    "bone bones about tell explain describe nima qanday qaysi qayerda haqida suyak suyagi "
    "suyaklari bilan uchun ham yoki".split()
)


@dataclass(frozen=True)
class Retrieved:
    chunk_id: uuid.UUID
    structure_id: uuid.UUID | None
    structure_group: str | None
    reference_id: uuid.UUID | None
    content: str
    similarity: float | None
    lexical: bool
    score: float


def lexical_query(question: str, extra_terms: Sequence[str] = ()) -> str:
    """OR-query of distinctive words; Latin/English terms bridge Uzbek questions to English text."""
    words: list[str] = []
    for word in _WORD_RE.findall(normalize_search(" ".join([question, *extra_terms]))):
        if word not in _STOP and word not in words:
            words.append(word)
    return " | ".join(words[:24])


def fuse(
    rows: Sequence[dict[str, object]],
    *,
    structure_id: uuid.UUID | None,
    structure_group: str | None,
) -> list[Retrieved]:
    """Reciprocal Rank Fusion with a small boost for the structure being discussed."""
    scored: list[Retrieved] = []
    for row in rows:
        score = 0.0
        if row["vec_rank"] is not None:
            score += 1 / (RRF_K + int(str(row["vec_rank"])))
        if row["lex_rank"] is not None:
            score += 1 / (RRF_K + int(str(row["lex_rank"])))
        same = structure_id is not None and row["structure_id"] == structure_id
        same_group = (
            structure_group is not None
            and row["structure_id"] is None
            and row["structure_group"] == structure_group
        )
        if same or same_group:
            score += STRUCTURE_BOOST
        similarity = row["similarity"]
        scored.append(
            Retrieved(
                chunk_id=row["id"],  # type: ignore[arg-type]
                structure_id=row["structure_id"],  # type: ignore[arg-type]
                structure_group=row["structure_group"],  # type: ignore[arg-type]
                reference_id=row["reference_id"],  # type: ignore[arg-type]
                content=str(row["content"]),
                similarity=float(similarity) if similarity is not None else None,  # type: ignore[arg-type]
                lexical=row["lex_rank"] is not None,
                score=score,
            )
        )
    scored.sort(key=lambda r: r.score, reverse=True)
    return scored[:TOP_K]


def is_sufficient(results: Sequence[Retrieved], min_similarity: float) -> bool:
    """Step 4: answer only if something is close enough (or matched a term lexically)."""
    best = max((r.similarity or 0.0 for r in results), default=0.0)
    return best >= min_similarity or any(r.lexical for r in results)


async def retrieve(
    session: AsyncSession,
    query_vector: Sequence[float],
    question: str,
    *,
    statuses: Sequence[ContentStatus],
    structure_id: uuid.UUID | None = None,
    structure_group: str | None = None,
    extra_terms: Sequence[str] = (),
) -> list[Retrieved]:
    result = await session.execute(
        _SQL,
        {
            "qvec": to_pgvector(query_vector),
            "tsquery": lexical_query(question, extra_terms),
            "statuses": [s.value for s in statuses],
            "n": CANDIDATES,
        },
    )
    rows = [dict(r._mapping) for r in result]
    return fuse(rows, structure_id=structure_id, structure_group=structure_group)
