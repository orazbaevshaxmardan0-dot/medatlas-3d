"""Quiz bank generated from the anatomy seed (PRD E6).

Every question is built only from data already in the database: Latin names, uz/en names and
group membership of the structures. No new scientific claims are invented here. Questions
inherit the review state of that content: they are created as `draft` and must be approved by a
reviewer (visible to students only while CONTENT_EXPOSE_DRAFTS=true, ADR-028).

Ids are derived from stable keys (uuid5), so re-seeding updates rows instead of duplicating them.
Questions a reviewer already touched (status other than draft) are left alone.
"""

from __future__ import annotations

import random
import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.types import BodySide, ContentStatus
from app.modules.anatomy.groups import GROUP_NAMES
from app.modules.anatomy.models import AnatomyStructure
from app.modules.quiz.models import Answer, Question, QuestionType, Quiz

_NS = uuid.UUID("2b0e6c1e-8a77-4f0b-9a7c-5d0f3c1a9e42")
DISTRACTORS = 3
MATCH_PAIRS = 4
LIST_EPOCH = datetime(2026, 1, 1, tzinfo=UTC)

# Quizzes over the full skeleton ask "find in 3D" only where this model is installed: the bank
# keeps find_in_3d to structures mapped in the quiz model (service.eligible_question_ids), so a
# server without the BodyParts3D skeleton (ADR-027) still gets the text questions.
SKELETON_MODEL = "skeleton"
MUSCLE_MODEL = "musculoskeletal"
VISCERA_MODEL = "viscera"

QUIZZES: list[dict[str, Any]] = [
    {
        "code": "upper_limb",
        "titles": {"uz": "Yuqori muchalar suyaklari", "en": "Bones of the upper limb"},
        "descriptions": {
            "uz": "Yelka kamaridan barmoq falangalarigacha.",
            "en": "From the shoulder girdle to the phalanges.",
        },
        "model_code": "demo_upper_limb",
        "question_count": 10,
        "time_limit_sec": 600,
        "filter": {"region": "upper_limb", "system": "skeletal"},
    },
    {
        "code": "carpus",
        "titles": {"uz": "Kaft usti suyaklari", "en": "Carpal bones"},
        "descriptions": {"uz": "Sakkizta kaft usti suyagi.", "en": "The eight carpal bones."},
        "model_code": "demo_upper_limb",
        "question_count": 8,
        "time_limit_sec": 480,
        "filter": {"group": "carpus"},
    },
    {
        "code": "lower_limb",
        "titles": {"uz": "Pastki muchalar suyaklari", "en": "Bones of the lower limb"},
        "descriptions": {
            "uz": "Chanoq suyagidan oyoq barmoqlarigacha.",
            "en": "From the hip bone to the toes.",
        },
        "model_code": SKELETON_MODEL,
        "question_count": 10,
        "time_limit_sec": 600,
        "filter": {"region": "lower_limb", "system": "skeletal"},
    },
    {
        "code": "skull",
        "titles": {"uz": "Bosh skeleti suyaklari", "en": "Bones of the skull"},
        "descriptions": {
            "uz": "Miya qutisi, yuz skeleti va til osti suyagi.",
            "en": "Neurocranium, viscerocranium and the hyoid bone.",
        },
        "model_code": SKELETON_MODEL,
        "question_count": 10,
        "time_limit_sec": 600,
        "filter": {"region": "skull", "system": "skeletal"},
    },
    {
        "code": "vertebral_column",
        "titles": {"uz": "Umurtqa pogʻonasi", "en": "Vertebral column"},
        "descriptions": {
            "uz": "Boʻyin, koʻkrak va bel umurtqalari, dumgʻaza va dum suyagi.",
            "en": "Cervical, thoracic and lumbar vertebrae, sacrum and coccyx.",
        },
        "model_code": SKELETON_MODEL,
        "question_count": 10,
        "time_limit_sec": 600,
        "filter": {"region": "vertebral_column", "system": "skeletal"},
    },
    {
        "code": "thorax",
        "titles": {"uz": "Koʻkrak qafasi suyaklari", "en": "Bones of the thorax"},
        "descriptions": {
            "uz": "Toʻsh suyagi qismlari va qovurgʻalar.",
            "en": "Parts of the sternum and the ribs.",
        },
        "model_code": SKELETON_MODEL,
        "question_count": 10,
        "time_limit_sec": 600,
        "filter": {"region": "thorax", "system": "skeletal"},
    },
    {
        "code": "upper_limb_muscles",
        "titles": {"uz": "Yuqori muchalar mushaklari", "en": "Muscles of the upper limb"},
        "descriptions": {
            "uz": "Yelka kamaridan qoʻl panjasigacha.",
            "en": "From the pectoral girdle to the hand.",
        },
        "model_code": MUSCLE_MODEL,
        "question_count": 10,
        "time_limit_sec": 600,
        "filter": {"region": "upper_limb", "system": "muscular"},
    },
    {
        "code": "lower_limb_muscles",
        "titles": {"uz": "Pastki muchalar mushaklari", "en": "Muscles of the lower limb"},
        "descriptions": {
            "uz": "Chanoq-son boʻgʻimidan oyoq panjasigacha.",
            "en": "From the hip to the foot.",
        },
        "model_code": MUSCLE_MODEL,
        "question_count": 10,
        "time_limit_sec": 600,
        "filter": {"region": "lower_limb", "system": "muscular"},
    },
    {
        "code": "trunk_muscles",
        "titles": {"uz": "Tana mushaklari", "en": "Muscles of the trunk"},
        "descriptions": {
            "uz": "Orqa, koʻkrak va qorin mushaklari, diafragma.",
            "en": "Back, thoracic and abdominal muscles, the diaphragm.",
        },
        "model_code": MUSCLE_MODEL,
        "question_count": 10,
        "time_limit_sec": 600,
        "filter": {"region": "trunk", "system": "muscular"},
    },
    {
        "code": "head_neck_muscles",
        "titles": {"uz": "Bosh va boʻyin mushaklari", "en": "Muscles of the head and neck"},
        "descriptions": {
            "uz": "Boʻyin, ensa osti va koʻz mushaklari.",
            "en": "Neck, suboccipital and extraocular muscles.",
        },
        "model_code": MUSCLE_MODEL,
        "question_count": 10,
        "time_limit_sec": 600,
        "filter": {"region": "head_neck", "system": "muscular"},
    },
    {
        "code": "landmarks",
        "titles": {"uz": "Suyak belgilari", "en": "Bone landmarks"},
        "descriptions": {
            "uz": "Doʻmboqlar, oʻsimtalar va toʻpiqlar: skeletda toping.",
            "en": "Tubercles, processes and malleoli: find them on the skeleton.",
        },
        "model_code": SKELETON_MODEL,
        "question_count": 10,
        "time_limit_sec": 600,
        "filter": {"system": "landmark"},
    },
    {
        "code": "organs",
        "titles": {"uz": "Ichki aʼzolar", "en": "Internal organs"},
        "descriptions": {
            "uz": "Yurak, jigar, ichaklar, buyraklar: modelda toping.",
            "en": "Heart, liver, intestines, kidneys: find them on the model.",
        },
        "model_code": VISCERA_MODEL,
        "question_count": 10,
        "time_limit_sec": 600,
        "filter": {"system": "visceral"},
    },
    {
        "code": "vessels",
        "titles": {"uz": "Qon tomirlar", "en": "Blood vessels"},
        "descriptions": {
            "uz": "Aorta, kovak venalar, mucha tomirlari: modelda toping.",
            "en": "Aorta, venae cavae, limb vessels: find them on the model.",
        },
        "model_code": VISCERA_MODEL,
        "question_count": 10,
        "time_limit_sec": 600,
        "filter": {"system": "vascular"},
    },
    {
        "code": "mixed",
        "titles": {"uz": "Aralash test", "en": "Mixed quiz"},
        "descriptions": {"uz": "Barcha mavzulardan.", "en": "All topics."},
        "model_code": "demo_upper_limb",
        "question_count": 15,
        "time_limit_sec": 900,
        "filter": {},
    },
]


@dataclass(frozen=True)
class Item:
    id: uuid.UUID
    code: str
    region: str
    group: str
    latin: str
    uz: str
    en: str
    system: str = "skeletal"


def _qid(key: str) -> uuid.UUID:
    return uuid.uuid5(_NS, f"question:{key}")


def _aid(key: str, n: int) -> uuid.UUID:
    return uuid.uuid5(_NS, f"answer:{key}:{n}")


def _distractors(item: Item, pool: list[Item], rng: random.Random, k: int) -> list[Item]:
    """Prefer structures of the same group, then of the same region and system (a muscle
    among bone names would give the answer away)."""
    same_group = [p for p in pool if p.group == item.group and p.code != item.code]
    same_region = [
        p
        for p in pool
        if p.region == item.region and p.system == item.system and p.group != item.group
    ]
    rng.shuffle(same_group)
    rng.shuffle(same_region)
    return (same_group + same_region)[:k]


def build_questions(items: list[Item]) -> list[dict[str, Any]]:
    """Plain dicts (testable without a database)."""
    out: list[dict[str, Any]] = []
    for item in items:
        rng = random.Random(item.code)  # deterministic per structure  # noqa: S311
        explanation = {
            "uz": f"{item.latin} — {item.uz} ({GROUP_NAMES.get(item.group, {}).get('uz', '')}).",
            "en": f"{item.latin} — {item.en} ({GROUP_NAMES.get(item.group, {}).get('en', '')}).",
        }
        wrong = _distractors(item, items, rng, DISTRACTORS)
        if len(wrong) == DISTRACTORS:
            out.append(
                {
                    "key": f"latin_of:{item.code}",
                    "type": QuestionType.single,
                    "structure_id": item.id,
                    "difficulty": 1,
                    "prompt": {
                        "uz": f"«{item.uz}» ning lotincha nomi qaysi?",
                        "en": f"What is the Latin name of the {item.en.lower()}?",
                    },
                    "explanation": explanation,
                    "answers": [({"uz": item.latin, "en": item.latin}, True)]
                    + [({"uz": w.latin, "en": w.latin}, False) for w in wrong],
                }
            )
            out.append(
                {
                    "key": f"name_of:{item.code}",
                    "type": QuestionType.single,
                    "structure_id": item.id,
                    "difficulty": 2,
                    "prompt": {
                        "uz": f"{item.latin} oʻzbekcha qanday ataladi?",
                        "en": f"What is {item.latin} called in English?",
                    },
                    "explanation": explanation,
                    "answers": [({"uz": item.uz, "en": item.en}, True)]
                    + [({"uz": w.uz, "en": w.en}, False) for w in wrong],
                }
            )
        out.append(
            {
                "key": f"find:{item.code}",
                "type": QuestionType.find_in_3d,
                "structure_id": item.id,
                "difficulty": 2,
                "prompt": {
                    "uz": f"Modelda toping: {item.latin} ({item.uz})",
                    "en": f"Find on the model: {item.latin} ({item.en})",
                },
                "explanation": explanation,
                "answers": [],
            }
        )

    groups: dict[str, list[Item]] = defaultdict(list)
    for item in items:
        groups[item.group].append(item)
    for group, members in sorted(groups.items()):
        if len(members) < 3:
            continue
        rng = random.Random(group)  # noqa: S311
        names = GROUP_NAMES.get(group, {"uz": group, "en": group})
        correct = rng.sample(members, 3)
        first = members[0]
        others = [
            i
            for i in items
            if i.region == first.region and i.system == first.system and i.group != group
        ]
        if len(others) >= 2:
            wrong = rng.sample(others, 2)
            out.append(
                {
                    "key": f"group_multi:{group}",
                    "type": QuestionType.multi,
                    "structure_id": members[0].id,
                    "difficulty": 2,
                    "prompt": {
                        "uz": f"Qaysilari «{names['uz']}» guruhiga kiradi? (bir nechta javob)",
                        "en": f"Which of these belong to the {names['en'].lower()}? "
                        "(several answers)",
                    },
                    "explanation": {
                        "uz": f"«{names['uz']}»: " + ", ".join(m.latin for m in members) + ".",
                        "en": f"{names['en']}: " + ", ".join(m.latin for m in members) + ".",
                    },
                    "answers": [({"uz": c.latin, "en": c.latin}, True) for c in correct]
                    + [({"uz": w.latin, "en": w.latin}, False) for w in wrong],
                }
            )
        pairs = rng.sample(members, min(MATCH_PAIRS, len(members)))
        out.append(
            {
                "key": f"group_match:{group}",
                "type": QuestionType.match,
                "structure_id": members[0].id,
                "difficulty": 3,
                "prompt": {
                    "uz": f"«{names['uz']}»: lotincha va oʻzbekcha nomlarni moslang",
                    "en": f"{names['en']}: match the Latin and English names",
                },
                "explanation": None,
                "match_pairs": [
                    {
                        "id": f"p{n}",
                        "left": {"uz": p.latin, "en": p.latin},
                        "right": {"uz": p.uz, "en": p.en},
                    }
                    for n, p in enumerate(pairs, start=1)
                ],
                "answers": [],
            }
        )
    return out


async def load_items(session: AsyncSession) -> list[Item]:
    rows = await session.scalars(
        select(AnatomyStructure)
        .where(AnatomyStructure.side == BodySide.none)
        .order_by(AnatomyStructure.region, AnatomyStructure.sort_order)
    )
    items = []
    for s in rows:
        names = {t.locale: t.name for t in s.translations}
        if names.get("uz") and names.get("en"):
            items.append(
                Item(
                    s.id,
                    s.code,
                    s.region,
                    s.group_code,
                    s.latin_name,
                    names["uz"],
                    names["en"],
                    s.system.code,
                )
            )
    return items


async def seed_quizzes(session: AsyncSession) -> tuple[int, int]:
    """Upsert the generated bank and the quizzes. Returns (questions, quizzes)."""
    specs = build_questions(await load_items(session))
    for spec in specs:
        qid = _qid(spec["key"])
        question = await session.get(Question, qid)
        if question is not None and question.status != ContentStatus.draft:
            continue  # a reviewer has taken over this question
        if question is None:
            question = Question(id=qid, type=spec["type"], prompt=spec["prompt"])
            session.add(question)
        question.type = spec["type"]
        question.structure_id = spec["structure_id"]
        question.difficulty = spec["difficulty"]
        question.prompt = spec["prompt"]
        question.explanation = spec["explanation"]
        question.match_pairs = spec.get("match_pairs")
        question.answers = [
            Answer(id=_aid(spec["key"], n), content=content, is_correct=ok, sort_order=n)
            for n, (content, ok) in enumerate(spec["answers"])
        ]
    for position, data in enumerate(QUIZZES):
        quiz = await session.scalar(select(Quiz).where(Quiz.code == data["code"]))
        if quiz is None:
            quiz = Quiz(id=uuid.uuid5(_NS, f"quiz:{data['code']}"), code=data["code"])
            session.add(quiz)
        for field, value in data.items():
            setattr(quiz, field, value)
        quiz.is_published = True
        # list order (GET /quizzes sorts by created_at): the order of QUIZZES, PRD US-601
        quiz.created_at = LIST_EPOCH + timedelta(seconds=position)
    await session.flush()
    return len(specs), len(QUIZZES)
