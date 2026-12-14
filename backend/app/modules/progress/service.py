"""Student progress and dashboard data (PRD E7, OpenAPI tag progress)."""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.core.types import ContentStatus
from app.modules.anatomy.groups import group_name, pick
from app.modules.anatomy.models import AnatomyStructure
from app.modules.anatomy.schemas import StructureSummary
from app.modules.anatomy.service import summarize
from app.modules.progress.models import StudentProgress, StudyTimeDaily
from app.modules.progress.schemas import (
    DayTime,
    GroupMastery,
    ProgressSummary,
    Recommendation,
    ViewBatch,
)
from app.modules.quiz.models import AttemptStatus, Quiz, QuizAttempt
from app.modules.quiz.service import summary as attempt_summary
from app.modules.quiz.service import update_mastery
from app.modules.users.models import User

DAY_CAP_SEC = 86_400
WEAK_GROUP = 0.6  # below this a group is recommended for review
STRUCTURE_NOT_FOUND = AppError(404, "STRUCTURE_NOT_FOUND", "Structure not found.")

TEXTS = {
    "review_group": {
        "uz": "{name}: {pct}% — takrorlash testini boshlang",
        "en": "{name}: {pct}% — start a review quiz",
    },
    "take_quiz": {"uz": "Birinchi testni topshiring: {name}", "en": "Take your first quiz: {name}"},
    "explore_model": {
        "uz": "3D modelda yana {n} ta suyakni oʻrganing",
        "en": "Explore {n} more bones in the 3D model",
    },
}


def _text(kind: str, locale: str, **kw: object) -> str:
    return pick(TEXTS[kind], locale).format(**kw)


def _today() -> date:
    return datetime.now(UTC).date()


async def record_views(session: AsyncSession, user: User, body: ViewBatch) -> None:
    seconds: dict[uuid.UUID, int] = defaultdict(int)
    for item in body.items:
        seconds[item.structure_id] += item.seconds
    known = set(
        await session.scalars(
            select(AnatomyStructure.id).where(AnatomyStructure.id.in_(list(seconds)))
        )
    )
    if known != set(seconds):
        raise STRUCTURE_NOT_FOUND
    now = datetime.now(UTC)
    for structure_id, secs in seconds.items():
        secs = min(secs, DAY_CAP_SEC)
        await session.execute(
            insert(StudentProgress)
            .values(
                user_id=user.id,
                structure_id=structure_id,
                first_viewed_at=now,
                last_viewed_at=now,
                view_count=1,
                time_spent_sec=secs,
            )
            .on_conflict_do_update(
                index_elements=["user_id", "structure_id"],
                set_={
                    "first_viewed_at": func.coalesce(StudentProgress.first_viewed_at, now),
                    "last_viewed_at": now,
                    "view_count": StudentProgress.view_count + 1,
                    "time_spent_sec": StudentProgress.time_spent_sec + secs,
                    "updated_at": func.now(),
                },
            )
        )
    total = min(sum(seconds.values()), DAY_CAP_SEC)
    await session.execute(
        insert(StudyTimeDaily)
        .values(user_id=user.id, day=_today(), seconds=total)
        .on_conflict_do_update(
            index_elements=["user_id", "day"],
            set_={"seconds": func.least(StudyTimeDaily.seconds + total, DAY_CAP_SEC)},
        )
    )
    await update_mastery(session, user.id, set(seconds))
    await session.commit()


async def _structure_or_404(session: AsyncSession, structure_id: uuid.UUID) -> None:
    if await session.get(AnatomyStructure, structure_id) is None:
        raise STRUCTURE_NOT_FOUND


async def set_bookmark(
    session: AsyncSession, user: User, structure_id: uuid.UUID, on: bool
) -> None:
    await _structure_or_404(session, structure_id)
    await session.execute(
        insert(StudentProgress)
        .values(user_id=user.id, structure_id=structure_id, bookmarked=on)
        .on_conflict_do_update(
            index_elements=["user_id", "structure_id"],
            set_={"bookmarked": on, "updated_at": func.now()},
        )
    )
    await session.commit()


async def list_bookmarks(
    session: AsyncSession, user: User, statuses: tuple[ContentStatus, ...]
) -> list[StructureSummary]:
    rows = await session.scalars(
        select(AnatomyStructure)
        .join(StudentProgress, StudentProgress.structure_id == AnatomyStructure.id)
        .where(StudentProgress.user_id == user.id, StudentProgress.bookmarked.is_(True))
        .order_by(AnatomyStructure.region, AnatomyStructure.sort_order)
    )
    return [summarize(s, statuses) for s in rows]


async def build_summary(session: AsyncSession, user: User, locale: str) -> ProgressSummary:
    structures = list(
        (await session.execute(select(AnatomyStructure.id, AnatomyStructure.group_code))).all()
    )
    progress = {
        p.structure_id: p
        for p in await session.scalars(
            select(StudentProgress).where(StudentProgress.user_id == user.id)
        )
    }
    by_group: dict[str, list[float]] = defaultdict(list)
    for sid, group in structures:
        p = progress.get(sid)
        by_group[group].append(float(p.mastery_score) if p else 0.0)
    groups = [
        GroupMastery(group=g, name=group_name(g, locale), mastery=round(sum(v) / len(v), 3))
        for g, v in by_group.items()
    ]
    all_scores = [s for v in by_group.values() for s in v]
    viewed = sum(1 for p in progress.values() if p.view_count > 0)

    finished = (
        select(QuizAttempt)
        .where(QuizAttempt.user_id == user.id, QuizAttempt.status != AttemptStatus.in_progress)
        .subquery()
    )
    taken, avg = (
        await session.execute(
            select(
                func.count(),
                func.avg(100 * finished.c.score / func.nullif(finished.c.max_score, 0)),
            ).select_from(finished)
        )
    ).one()
    recent_rows = await session.execute(
        select(QuizAttempt, Quiz)
        .join(Quiz, Quiz.id == QuizAttempt.quiz_id)
        .where(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.started_at.desc())
        .limit(5)
    )
    recent = [attempt_summary(a, q, locale) for a, q in recent_rows.all()]

    today = _today()
    start = today - timedelta(days=6)
    daily = dict(
        (
            await session.execute(
                select(StudyTimeDaily.day, StudyTimeDaily.seconds).where(
                    StudyTimeDaily.user_id == user.id, StudyTimeDaily.day >= start
                )
            )
        ).all()
    )
    total_time = await session.scalar(
        select(func.coalesce(func.sum(StudyTimeDaily.seconds), 0)).where(
            StudyTimeDaily.user_id == user.id
        )
    )
    quizzes = list(
        await session.scalars(
            select(Quiz).where(Quiz.is_published.is_(True)).order_by(Quiz.created_at, Quiz.code)
        )
    )
    return ProgressSummary(
        overall_mastery=round(sum(all_scores) / len(all_scores), 3) if all_scores else 0.0,
        structures_viewed=viewed,
        structures_total=len(structures),
        quizzes_taken=int(taken or 0),
        avg_score=round(float(avg), 1) if avg is not None else None,
        time_spent_sec=int(total_time or 0),
        weekly_time=[
            DayTime(date=start + timedelta(days=i), seconds=daily.get(start + timedelta(days=i), 0))
            for i in range(7)
        ],
        groups=sorted(groups, key=lambda g: g.name),
        recent_attempts=recent,
        recommendations=recommend(
            groups, int(taken or 0), viewed, len(structures), quizzes, progress, locale
        ),
    )


def recommend(
    groups: list[GroupMastery],
    taken: int,
    viewed: int,
    total: int,
    quizzes: list[Quiz],
    progress: dict[uuid.UUID, StudentProgress],
    locale: str,
) -> list[Recommendation]:
    """Rule-based, no AI (PRD US-701). At most three items."""
    out: list[Recommendation] = []
    if taken == 0 and quizzes:
        out.append(
            Recommendation(
                kind="take_quiz",
                title=_text("take_quiz", locale, name=pick(quizzes[0].titles, locale)),
                target=str(quizzes[0].id),
            )
        )
    if taken > 0:
        weak = sorted((g for g in groups if g.mastery < WEAK_GROUP), key=lambda g: g.mastery)
        by_group = {str((q.filter or {}).get("group")): q for q in quizzes}
        for g in weak[:2]:
            quiz = by_group.get(g.group)
            out.append(
                Recommendation(
                    kind="review_group",
                    title=_text("review_group", locale, name=g.name, pct=round(g.mastery * 100)),
                    target=str(quiz.id) if quiz else g.group,
                )
            )
    if viewed < total:
        out.append(
            Recommendation(
                kind="explore_model",
                title=_text("explore_model", locale, n=total - viewed),
                target="skeleton",
            )
        )
    return out[:3]
