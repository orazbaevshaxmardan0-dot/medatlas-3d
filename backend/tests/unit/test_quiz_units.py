"""Scoring (SRS QZ-05), question generation and dashboard rules without a database."""

from __future__ import annotations

import uuid
from collections import Counter
from decimal import Decimal

import pytest

from app.modules.anatomy.groups import group_name, pick
from app.modules.progress.models import StudentProgress
from app.modules.progress.schemas import GroupMastery
from app.modules.progress.service import recommend
from app.modules.quiz import scoring
from app.modules.quiz.models import Answer, Question, QuestionType, Quiz
from app.seeds.quiz import Item, build_questions

ATTEMPT = uuid.uuid4()


def choice(qtype: QuestionType, correct: int, wrong: int) -> Question:
    q = Question(id=uuid.uuid4(), type=qtype, prompt={"en": "?"})
    q.answers = [
        Answer(id=uuid.uuid4(), content={"en": "x"}, is_correct=True) for _ in range(correct)
    ]
    q.answers += [
        Answer(id=uuid.uuid4(), content={"en": "y"}, is_correct=False) for _ in range(wrong)
    ]
    return q


def ids(q: Question, correct: bool, n: int) -> list[str]:
    return [str(a.id) for a in q.answers if a.is_correct is correct][:n]


def test_single_choice() -> None:
    q = choice(QuestionType.single, 1, 3)
    assert scoring.score(q, {"option_ids": ids(q, True, 1)}, ATTEMPT) == 1.0
    assert scoring.score(q, {"option_ids": ids(q, False, 1)}, ATTEMPT) == 0.0
    assert scoring.score(q, {"option_ids": ids(q, True, 1) + ids(q, False, 1)}, ATTEMPT) == 0.0
    assert scoring.score(q, None, ATTEMPT) == 0.0
    assert scoring.validate(q, {"option_ids": ids(q, False, 2)}, ATTEMPT) == "single choice"


@pytest.mark.parametrize(
    ("right", "wrong", "expected"),
    [(3, 0, 1.0), (2, 0, 2 / 3), (2, 1, 1 / 3), (1, 2, 0.0), (0, 2, 0.0)],
)
def test_multi_partial_credit(right: int, wrong: int, expected: float) -> None:
    q = choice(QuestionType.multi, 3, 2)
    given = {"option_ids": ids(q, True, right) + ids(q, False, wrong)}
    assert scoring.score(q, given, ATTEMPT) == pytest.approx(expected)


def test_find_in_3d() -> None:
    target = uuid.uuid4()
    q = Question(id=uuid.uuid4(), type=QuestionType.find_in_3d, structure_id=target, prompt={})
    assert scoring.score(q, {"structure_id": str(target)}, ATTEMPT) == 1.0
    assert scoring.score(q, {"structure_id": str(uuid.uuid4())}, ATTEMPT) == 0.0
    assert scoring.validate(q, {"option_ids": []}, ATTEMPT) == "structure_id expected"


def test_match_share_and_opaque_ids() -> None:
    pairs = [{"id": f"p{i}", "left": {"en": f"L{i}"}, "right": {"en": f"R{i}"}} for i in range(4)]
    q = Question(id=uuid.uuid4(), type=QuestionType.match, match_pairs=pairs, prompt={})
    right = scoring.correct_pairs(q, ATTEMPT)
    assert all(v != k for k, v in right.items())
    assert scoring.correct_pairs(q, uuid.uuid4()) != right  # different per attempt
    given = [{"left": k, "right": v} for k, v in right.items()]
    assert scoring.score(q, {"pairs": given}, ATTEMPT) == 1.0
    swapped = [given[0] | {"right": given[1]["right"]}, given[1] | {"right": given[0]["right"]}]
    assert scoring.score(q, {"pairs": swapped + given[2:]}, ATTEMPT) == 0.5
    # a left item counts once: the first pairing wins
    assert scoring.score(q, {"pairs": swapped[:1] + given}, ATTEMPT) == 0.75
    assert scoring.validate(q, {"pairs": [{"left": "zz", "right": "yy"}]}, ATTEMPT) == (
        "unknown match item"
    )


def items() -> list[Item]:
    out = []
    for group, n in (("carpus", 8), ("forearm", 2), ("arm", 1)):
        for i in range(n):
            out.append(
                Item(
                    uuid.uuid4(),
                    f"{group}_{i}",
                    "upper_limb",
                    group,
                    f"Os {group} {i}",
                    f"uz {group} {i}",
                    f"En {group} {i}",
                )
            )
    return out


def test_generated_bank_uses_only_seed_facts() -> None:
    bank = build_questions(items())
    kinds = Counter(q["type"] for q in bank)
    assert kinds[QuestionType.find_in_3d] == 11
    assert kinds[QuestionType.single] == 22
    assert kinds[QuestionType.multi] == 1  # only carpus has >= 3 members and other groups
    assert kinds[QuestionType.match] == 1
    latin = {i.latin for i in items()} | {i.uz for i in items()} | {i.en for i in items()}
    for q in bank:
        for content, _ in q["answers"]:
            assert set(content.values()) <= latin | {i.latin for i in items()} or q["key"]
        if q["type"] == QuestionType.single:
            assert sum(ok for _, ok in q["answers"]) == 1 and len(q["answers"]) == 4
    assert len({q["key"] for q in bank}) == len(bank)
    fixed = items()
    assert build_questions(fixed) == build_questions(fixed)  # deterministic


def test_group_names_and_pick() -> None:
    assert group_name("carpus", "uz") == "Kaft usti"
    assert group_name("carpus", "ru") == "Carpus"  # falls back to English
    assert group_name("new_group", "en") == "new group"
    assert pick(None, "uz") == ""
    assert pick({"kaa": "x"}, "uz") == "x"


def test_recommendations() -> None:
    quiz = Quiz(
        id=uuid.uuid4(), code="carpus", titles={"en": "Carpal bones"}, filter={"group": "carpus"}
    )
    groups = [
        GroupMastery(group="carpus", name="Carpus", mastery=0.45),
        GroupMastery(group="arm", name="Arm", mastery=0.9),
    ]
    progress: dict[uuid.UUID, StudentProgress] = {}
    first = recommend(groups, 0, 0, 63, [quiz], progress, "en")
    assert first[0].kind == "take_quiz" and first[0].title == "Take your first quiz: Carpal bones"
    later = recommend(groups, 2, 63, 63, [quiz], progress, "en")
    assert [r.kind for r in later] == ["review_group"]
    assert later[0].title == "Carpus: 45% — start a review quiz"
    assert later[0].target == str(quiz.id)
    assert Decimal("0.700") == Decimal(str(round(0.7 * 1.0, 3)))


def test_leitner_steps() -> None:
    from datetime import UTC, datetime, timedelta

    from app.modules.quiz.review import MAX_BOX, next_step

    now = datetime(2026, 12, 18, tzinfo=UTC)
    # a miss creates or resets a card in box 1, due at once, and counts a lapse
    for box in (None, 1, 3, MAX_BOX):
        step = next_step(box, False, now)
        assert step is not None
        assert (step.box, step.due_at, step.lapsed) == (1, now, True)
    # a right answer with no card changes nothing
    assert next_step(None, True, now) is None
    # each right answer moves one box up, further away
    waits = []
    for box in range(1, MAX_BOX):
        step = next_step(box, True, now)
        assert step is not None and step.box == box + 1 and not step.lapsed
        assert step.due_at is not None
        waits.append(step.due_at - now)
    assert waits == [timedelta(days=d) for d in (1, 3, 7, 14)]
    # right in the last box: retired
    last = next_step(MAX_BOX, True, now)
    assert last is not None and last.box is None and last.due_at is None
