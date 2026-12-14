"""Answer scoring (SRS QZ-05). Pure functions, no database."""

from __future__ import annotations

import hashlib
import uuid
from typing import Any

from app.modules.quiz.models import Question, QuestionType


def right_id(attempt_id: uuid.UUID, pair_id: str) -> str:
    """Opaque id of the right-hand item of a match pair, different per attempt, so the
    pairing cannot be read from the ids sent to the student."""
    return hashlib.sha256(f"{attempt_id}:{pair_id}".encode()).hexdigest()[:10]


def correct_option_ids(question: Question) -> set[uuid.UUID]:
    return {a.id for a in question.answers if a.is_correct}


def correct_pairs(question: Question, attempt_id: uuid.UUID) -> dict[str, str]:
    return {p["id"]: right_id(attempt_id, p["id"]) for p in question.match_pairs or []}


def score(question: Question, given: dict[str, Any] | None, attempt_id: uuid.UUID) -> float:
    """Points in [0, 1] for one answer; an unanswered question scores 0."""
    if not given:
        return 0.0
    if question.type in (QuestionType.single, QuestionType.multi):
        chosen = {uuid.UUID(str(x)) for x in given.get("option_ids") or []}
        right = correct_option_ids(question)
        if question.type == QuestionType.single:
            return 1.0 if len(chosen) == 1 and chosen == right else 0.0
        hits = len(chosen & right)
        misses = len(chosen - right)
        return max(0.0, (hits - misses) / len(right)) if right else 0.0
    if question.type == QuestionType.find_in_3d:
        picked = given.get("structure_id")
        return 1.0 if picked and str(picked) == str(question.structure_id) else 0.0
    # match: share of correct pairs; each left item counts once
    expected = correct_pairs(question, attempt_id)
    if not expected:
        return 0.0
    seen: dict[str, str] = {}
    for pair in given.get("pairs") or []:
        seen.setdefault(str(pair.get("left")), str(pair.get("right")))
    good = sum(1 for left, right in seen.items() if expected.get(left) == right)
    return good / len(expected)


def validate(question: Question, given: dict[str, Any], attempt_id: uuid.UUID) -> str | None:
    """Reason why an answer cannot belong to this question, or None if it is well-formed."""
    if question.type in (QuestionType.single, QuestionType.multi):
        ids = given.get("option_ids")
        if ids is None or given.get("structure_id") is not None or "pairs" in given:
            return "option_ids expected"
        allowed = {a.id for a in question.answers}
        if any(uuid.UUID(str(x)) not in allowed for x in ids):
            return "unknown option"
        if question.type == QuestionType.single and len(ids) > 1:
            return "single choice"
        return None
    if question.type == QuestionType.find_in_3d:
        if "option_ids" in given or "pairs" in given:
            return "structure_id expected"
        return None
    pairs = given.get("pairs")
    if pairs is None or "option_ids" in given or given.get("structure_id") is not None:
        return "pairs expected"
    expected = correct_pairs(question, attempt_id)
    rights = set(expected.values())
    for pair in pairs:
        if pair["left"] not in expected or pair["right"] not in rights:
            return "unknown match item"
    return None
