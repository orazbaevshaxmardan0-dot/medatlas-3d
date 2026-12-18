"""Quiz attempts (SRS QZ-01..07, PRD E6).

Correctness data never leaves the server before submission: PublicQuestion carries no
`is_correct`, no structure id for find_in_3d and only opaque, per-attempt ids for match items.
"""

from __future__ import annotations

import random
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import AppError
from app.core.types import ContentStatus
from app.modules.anatomy.groups import pick
from app.modules.anatomy.models import AnatomyStructure, AnatomySystem
from app.modules.anatomy.service import visible_statuses
from app.modules.models3d.models import Model3D, ModelMeshMapping
from app.modules.progress.models import StudentProgress
from app.modules.quiz import review, scoring
from app.modules.quiz.models import (
    AttemptQuestion,
    AttemptStatus,
    Question,
    QuestionType,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    ReviewCard,
)
from app.modules.quiz.schemas import (
    AttemptInProgress,
    AttemptPage,
    AttemptResult,
    AttemptSummary,
    CorrectAnswer,
    GivenAnswer,
    Option,
    Pair,
    PublicQuestion,
    QuizOut,
    ResultItem,
    ReviewStatus,
)
from app.modules.users.models import User

GRACE = timedelta(seconds=5)  # QZ-04: answers accepted until deadline + 5 s
MASTERY_WINDOW = 5  # PRD E7: last 5 answers per structure
REVIEW_CODE = "review"  # hidden quiz that owns review attempts (ADR-070)
REVIEW_SIZE = 20

QUIZ_NOT_FOUND = AppError(404, "QUIZ_NOT_FOUND", "Quiz not found.")
ATTEMPT_NOT_FOUND = AppError(404, "ATTEMPT_NOT_FOUND", "Attempt not found.")


def _now() -> datetime:
    return datetime.now(UTC)


def quiz_out(quiz: Quiz, locale: str) -> QuizOut:
    return QuizOut(
        id=quiz.id,
        code=quiz.code,
        title=pick(quiz.titles, locale),
        description=pick(quiz.descriptions, locale) or None,
        question_count=quiz.question_count,
        time_limit_sec=quiz.time_limit_sec,
        model_code=quiz.model_code,
    )


async def list_quizzes(session: AsyncSession, locale: str) -> list[QuizOut]:
    rows = await session.scalars(
        select(Quiz).where(Quiz.is_published.is_(True)).order_by(Quiz.created_at, Quiz.code)
    )
    return [quiz_out(q, locale) for q in rows]


async def _published_quiz(session: AsyncSession, quiz_id: uuid.UUID) -> Quiz:
    quiz = await session.get(Quiz, quiz_id)
    if quiz is None or not quiz.is_published:
        raise QUIZ_NOT_FOUND
    return quiz


async def eligible_question_ids(
    session: AsyncSession, quiz: Quiz, statuses: Sequence[ContentStatus]
) -> list[uuid.UUID]:
    """Question bank for a quiz: visible statuses + the quiz filter; find_in_3d only when the
    target structure has a mesh in the quiz model."""
    if not quiz.randomize:
        fixed = await session.scalars(
            select(QuizQuestion.question_id)
            .join(Question, Question.id == QuizQuestion.question_id)
            .where(QuizQuestion.quiz_id == quiz.id, Question.status.in_(statuses))
            .order_by(QuizQuestion.sort_order)
        )
        return list(fixed)
    stmt = (
        select(Question.id)
        .join(AnatomyStructure, AnatomyStructure.id == Question.structure_id, isouter=True)
        .where(Question.status.in_(statuses))
    )
    flt: dict[str, Any] = quiz.filter or {}
    if flt.get("region"):
        stmt = stmt.where(AnatomyStructure.region == flt["region"])
    if flt.get("group"):
        stmt = stmt.where(AnatomyStructure.group_code == flt["group"])
    if flt.get("system"):
        stmt = stmt.where(
            AnatomyStructure.system_id.in_(
                select(AnatomySystem.id).where(AnatomySystem.code == flt["system"])
            )
        )
    types = [QuestionType(t) for t in flt.get("types") or [t.value for t in QuestionType]]
    if quiz.model_code is None:
        types = [t for t in types if t != QuestionType.find_in_3d]
        stmt = stmt.where(Question.type.in_(types))
    else:
        mapped = (
            select(ModelMeshMapping.structure_id)
            .join(Model3D, Model3D.id == ModelMeshMapping.model_id)
            .where(Model3D.code == quiz.model_code)
        )
        others = [t for t in types if t != QuestionType.find_in_3d]
        cond: ColumnElement[bool] = Question.type.in_(others)
        if QuestionType.find_in_3d in types:
            cond = cond | (
                (Question.type == QuestionType.find_in_3d) & Question.structure_id.in_(mapped)
            )
        stmt = stmt.where(cond)
    return list(await session.scalars(stmt.order_by(Question.id)))


def _attempt_rng(attempt_id: uuid.UUID, question_id: uuid.UUID) -> random.Random:
    """Stable per attempt+question, so a reload shows the same order (US-607)."""
    return random.Random(f"{attempt_id}:{question_id}")  # noqa: S311  (not security-relevant)


async def start_attempt(
    session: AsyncSession, settings: Settings, user: User, quiz_id: uuid.UUID, locale: str
) -> AttemptInProgress:
    quiz = await _published_quiz(session, quiz_id)
    open_attempt = await session.scalar(
        select(QuizAttempt)
        .where(
            QuizAttempt.user_id == user.id,
            QuizAttempt.quiz_id == quiz.id,
            QuizAttempt.status == AttemptStatus.in_progress,
        )
        .order_by(QuizAttempt.started_at.desc())
        .limit(1)
    )
    if open_attempt is not None and not _past_grace(open_attempt):
        return await attempt_view(session, open_attempt, locale)  # resume (US-607)
    if open_attempt is not None:
        await _finalize(session, open_attempt, expired=True)

    pool = await eligible_question_ids(session, quiz, visible_statuses(settings, user))
    if not pool:
        raise AppError(409, "QUIZ_EMPTY", "This quiz has no questions yet.")
    chosen = (
        random.sample(pool, min(quiz.question_count, len(pool)))
        if quiz.randomize
        else pool[: quiz.question_count]
    )
    now = _now()
    attempt = QuizAttempt(
        user_id=user.id,
        quiz_id=quiz.id,
        started_at=now,
        deadline_at=now + timedelta(seconds=quiz.time_limit_sec) if quiz.time_limit_sec else None,
    )
    session.add(attempt)
    await session.flush()
    questions = {
        q.id: q for q in await session.scalars(select(Question).where(Question.id.in_(chosen)))
    }
    for position, qid in enumerate(chosen, start=1):
        question = questions[qid]
        order = [a.id for a in question.answers]
        _attempt_rng(attempt.id, qid).shuffle(order)
        session.add(
            AttemptQuestion(
                attempt_id=attempt.id,
                question_id=qid,
                position=position,
                option_order=order or None,
            )
        )
    await session.commit()
    return await attempt_view(session, attempt, locale)


async def _owned(session: AsyncSession, user: User, attempt_id: uuid.UUID) -> QuizAttempt:
    attempt = await session.get(QuizAttempt, attempt_id)
    if attempt is None or attempt.user_id != user.id:
        raise ATTEMPT_NOT_FOUND
    return attempt


def _past_grace(attempt: QuizAttempt, now: datetime | None = None) -> bool:
    return attempt.deadline_at is not None and (now or _now()) > attempt.deadline_at + GRACE


async def _items(
    session: AsyncSession, attempt: QuizAttempt
) -> list[tuple[AttemptQuestion, Question]]:
    rows = await session.execute(
        select(AttemptQuestion, Question)
        .join(Question, Question.id == AttemptQuestion.question_id)
        .where(AttemptQuestion.attempt_id == attempt.id)
        .order_by(AttemptQuestion.position)
    )
    return [(aq, q) for aq, q in rows.all()]


def public_question(
    aq: AttemptQuestion, question: Question, attempt: QuizAttempt, quiz: Quiz, locale: str
) -> PublicQuestion:
    out = PublicQuestion(
        id=question.id,
        order=aq.position,
        type=question.type.value,
        prompt=pick(question.prompt, locale),
        is_demo=question.is_demo,
        review_status=question.status.value,
    )
    if question.type in (QuestionType.single, QuestionType.multi):
        by_id = {a.id: a for a in question.answers}
        order = [i for i in (aq.option_order or []) if i in by_id] or list(by_id)
        out.options = [Option(id=str(i), text=pick(by_id[i].content, locale)) for i in order]
    elif question.type == QuestionType.match:
        pairs = list(question.match_pairs or [])
        rng = _attempt_rng(attempt.id, question.id)
        left = pairs[:]
        right = pairs[:]
        rng.shuffle(left)
        rng.shuffle(right)
        out.match_left = [Option(id=p["id"], text=pick(p["left"], locale)) for p in left]
        out.match_right = [
            Option(id=scoring.right_id(attempt.id, p["id"]), text=pick(p["right"], locale))
            for p in right
        ]
    else:
        out.model_code = aq.model_code or quiz.model_code
    return out


async def attempt_view(
    session: AsyncSession, attempt: QuizAttempt, locale: str
) -> AttemptInProgress:
    quiz = await session.get(Quiz, attempt.quiz_id)
    assert quiz is not None
    items = await _items(session, attempt)
    return AttemptInProgress(
        id=attempt.id,
        quiz=quiz_out(quiz, locale),
        started_at=attempt.started_at,
        deadline_at=attempt.deadline_at,
        status=attempt.status.value,
        questions=[public_question(aq, q, attempt, quiz, locale) for aq, q in items],
        answers={
            str(aq.question_id): GivenAnswer.model_validate(aq.given) for aq, _ in items if aq.given
        },
    )


async def get_attempt(
    session: AsyncSession, user: User, attempt_id: uuid.UUID, locale: str
) -> AttemptInProgress:
    attempt = await _owned(session, user, attempt_id)
    if attempt.status == AttemptStatus.in_progress and _past_grace(attempt):
        await _finalize(session, attempt, expired=True)
        await session.commit()
    return await attempt_view(session, attempt, locale)


async def save_answer(
    session: AsyncSession,
    user: User,
    attempt_id: uuid.UUID,
    question_id: uuid.UUID,
    body: GivenAnswer,
) -> None:
    """Idempotent: the last write wins (QZ-03)."""
    attempt = await _owned(session, user, attempt_id)
    if attempt.status != AttemptStatus.in_progress:
        raise AppError(409, "ATTEMPT_CLOSED", "This attempt is already submitted.")
    if _past_grace(attempt):
        raise AppError(409, "ATTEMPT_EXPIRED", "Time is up for this attempt.")
    aq = await session.get(AttemptQuestion, (attempt.id, question_id))
    question = await session.get(Question, question_id)
    if aq is None or question is None:
        raise AppError(404, "QUESTION_NOT_IN_ATTEMPT", "Question is not part of this attempt.")
    given = body.model_dump(mode="json", exclude_none=True)
    reason = scoring.validate(question, given, attempt.id)
    if reason is not None:
        raise AppError(422, "INVALID_ANSWER", reason)
    aq.given = given
    aq.answered_at = _now()
    await session.commit()


async def submit(
    session: AsyncSession, user: User, attempt_id: uuid.UUID, locale: str
) -> AttemptResult:
    attempt = await _owned(session, user, attempt_id)
    if attempt.status != AttemptStatus.in_progress:
        raise AppError(409, "ATTEMPT_CLOSED", "This attempt is already submitted.")
    await _finalize(session, attempt, expired=_past_grace(attempt))
    await session.commit()
    return await result(session, user, attempt_id, locale)


async def _finalize(session: AsyncSession, attempt: QuizAttempt, *, expired: bool) -> None:
    """Score every question and update student_progress in the caller's transaction (QZ-06)."""
    items = await _items(session, attempt)
    quiz = await session.get(Quiz, attempt.quiz_id)
    assert quiz is not None
    total = Decimal(0)
    answered: list[review.Answered] = []
    for aq, question in items:
        points = scoring.score(question, aq.given, attempt.id)
        aq.points = Decimal(str(round(points, 2)))
        aq.is_correct = points >= 1.0
        total += aq.points
        if aq.given:
            answered.append(
                review.Answered(question.id, aq.is_correct, aq.model_code or quiz.model_code)
            )
    now = _now()
    end = min(now, attempt.deadline_at) if expired and attempt.deadline_at else now
    attempt.status = AttemptStatus.expired if expired else AttemptStatus.submitted
    attempt.submitted_at = now
    attempt.score = total
    attempt.max_score = Decimal(len(items))
    attempt.duration_sec = max(0, int((end - attempt.started_at).total_seconds()))
    await session.flush()
    structures = {q.structure_id for _, q in items if q.structure_id is not None}
    await update_mastery(session, attempt.user_id, structures)
    await review.record(session, attempt.user_id, answered, now)


async def update_mastery(
    session: AsyncSession, user_id: uuid.UUID, structure_ids: set[uuid.UUID]
) -> None:
    """PRD E7: mastery = 0.3 * viewed + 0.7 * share correct of the last 5 answers."""
    for structure_id in structure_ids:
        recent = list(
            await session.scalars(
                select(AttemptQuestion.points)
                .join(QuizAttempt, QuizAttempt.id == AttemptQuestion.attempt_id)
                .join(Question, Question.id == AttemptQuestion.question_id)
                .where(
                    QuizAttempt.user_id == user_id,
                    QuizAttempt.status != AttemptStatus.in_progress,
                    Question.structure_id == structure_id,
                    AttemptQuestion.points.is_not(None),
                )
                .order_by(QuizAttempt.submitted_at.desc(), AttemptQuestion.position)
                .limit(MASTERY_WINDOW)
            )
        )
        progress = await session.get(StudentProgress, (user_id, structure_id))
        viewed = 1 if progress is not None and progress.view_count > 0 else 0
        share = (
            float(sum((p or Decimal(0) for p in recent), Decimal(0))) / len(recent)
            if recent
            else 0.0
        )
        mastery = Decimal(str(round(0.3 * viewed + 0.7 * share, 3)))
        await session.execute(
            insert(StudentProgress)
            .values(user_id=user_id, structure_id=structure_id, mastery_score=mastery)
            .on_conflict_do_update(
                index_elements=["user_id", "structure_id"],
                set_={"mastery_score": mastery, "updated_at": func.now()},
            )
        )


def summary(attempt: QuizAttempt, quiz: Quiz, locale: str) -> AttemptSummary:
    return AttemptSummary(
        id=attempt.id,
        quiz_id=quiz.id,
        quiz_title=pick(quiz.titles, locale),
        started_at=attempt.started_at,
        submitted_at=attempt.submitted_at,
        status=attempt.status.value,
        score=float(attempt.score) if attempt.score is not None else None,
        max_score=float(attempt.max_score) if attempt.max_score is not None else None,
    )


async def list_attempts(
    session: AsyncSession, user: User, locale: str, page: int, page_size: int
) -> AttemptPage:
    total = await session.scalar(
        select(func.count()).select_from(QuizAttempt).where(QuizAttempt.user_id == user.id)
    )
    rows = await session.execute(
        select(QuizAttempt, Quiz)
        .join(Quiz, Quiz.id == QuizAttempt.quiz_id)
        .where(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.started_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return AttemptPage(items=[summary(a, q, locale) for a, q in rows.all()], total=total or 0)


async def result(
    session: AsyncSession, user: User, attempt_id: uuid.UUID, locale: str
) -> AttemptResult:
    attempt = await _owned(session, user, attempt_id)
    if attempt.status == AttemptStatus.in_progress:
        if not _past_grace(attempt):
            raise AppError(409, "ATTEMPT_NOT_SUBMITTED", "Submit the attempt first.")
        await _finalize(session, attempt, expired=True)
        await session.commit()
    quiz = await session.get(Quiz, attempt.quiz_id)
    assert quiz is not None
    items = await _items(session, attempt)
    codes = {
        s.id: s.code
        for s in await session.scalars(
            select(AnatomyStructure).where(
                AnatomyStructure.id.in_([q.structure_id for _, q in items if q.structure_id])
            )
        )
    }
    out: list[ResultItem] = []
    for aq, question in items:
        correct = CorrectAnswer()
        if question.type in (QuestionType.single, QuestionType.multi):
            correct.option_ids = [a.id for a in question.answers if a.is_correct]
        elif question.type == QuestionType.find_in_3d:
            correct.structure_id = question.structure_id
        else:
            correct.pairs = [
                Pair(left=left, right=right)
                for left, right in scoring.correct_pairs(question, attempt.id).items()
            ]
        out.append(
            ResultItem(
                question=public_question(aq, question, attempt, quiz, locale),
                given=GivenAnswer.model_validate(aq.given) if aq.given else None,
                points=float(aq.points or 0),
                correct=correct,
                explanation=pick(question.explanation, locale) or None,
                structure_code=codes.get(question.structure_id)
                if question.type == QuestionType.find_in_3d and question.structure_id
                else None,
            )
        )
    score = float(attempt.score or 0)
    max_score = float(attempt.max_score or 0)
    return AttemptResult(
        attempt=summary(attempt, quiz, locale),
        score=score,
        max_score=max_score,
        percent=round(100 * score / max_score, 1) if max_score else 0.0,
        duration_sec=attempt.duration_sec or 0,
        items=out,
    )


def _due_cards(user: User, statuses: Sequence[ContentStatus], now: datetime) -> Any:
    return (
        select(ReviewCard)
        .join(Question, Question.id == ReviewCard.question_id)
        .where(
            ReviewCard.user_id == user.id,
            ReviewCard.due_at <= now,
            Question.status.in_(statuses),
        )
    )


async def review_status(session: AsyncSession, settings: Settings, user: User) -> ReviewStatus:
    """How many missed questions wait for review now, and how the rest are spread (ADR-070)."""
    statuses = visible_statuses(settings, user)
    now = _now()
    due = await session.scalar(
        select(func.count()).select_from(_due_cards(user, statuses, now).subquery())
    )
    rows = await session.execute(
        select(ReviewCard.box, func.count())
        .join(Question, Question.id == ReviewCard.question_id)
        .where(ReviewCard.user_id == user.id, Question.status.in_(statuses))
        .group_by(ReviewCard.box)
    )
    boxes = [0] * review.MAX_BOX
    for box, count in rows.all():
        boxes[box - 1] = count
    next_due = await session.scalar(
        select(func.min(ReviewCard.due_at))
        .join(Question, Question.id == ReviewCard.question_id)
        .where(
            ReviewCard.user_id == user.id,
            ReviewCard.due_at > now,
            Question.status.in_(statuses),
        )
    )
    return ReviewStatus(due=due or 0, total=sum(boxes), boxes=boxes, next_due_at=next_due)


async def _review_quiz(session: AsyncSession) -> Quiz:
    """The hidden quiz row review attempts belong to; created on first use."""
    await session.execute(
        insert(Quiz)
        .values(
            id=uuid.uuid4(),
            code=REVIEW_CODE,
            titles={"uz": "Takrorlash", "en": "Review"},
            descriptions={
                "uz": "Xato javob bergan savollaringiz, vaqti kelganda qayta.",
                "en": "Questions you missed, brought back when they are due.",
            },
            question_count=REVIEW_SIZE,
            randomize=False,
            is_published=False,
        )
        .on_conflict_do_nothing(index_elements=["code"])
    )
    quiz = await session.scalar(select(Quiz).where(Quiz.code == REVIEW_CODE))
    assert quiz is not None
    return quiz


async def start_review(
    session: AsyncSession, settings: Settings, user: User, locale: str
) -> AttemptInProgress:
    """A review attempt with the questions that are due, oldest first (ADR-070)."""
    quiz = await _review_quiz(session)
    open_attempt = await session.scalar(
        select(QuizAttempt)
        .where(
            QuizAttempt.user_id == user.id,
            QuizAttempt.quiz_id == quiz.id,
            QuizAttempt.status == AttemptStatus.in_progress,
        )
        .order_by(QuizAttempt.started_at.desc())
        .limit(1)
    )
    if open_attempt is not None:
        return await attempt_view(session, open_attempt, locale)  # resume; no time limit
    cards = list(
        await session.scalars(
            _due_cards(user, visible_statuses(settings, user), _now())
            .order_by(ReviewCard.due_at, ReviewCard.box, ReviewCard.question_id)
            .limit(REVIEW_SIZE)
        )
    )
    if not cards:
        await session.commit()
        raise AppError(409, "REVIEW_EMPTY", "Nothing is due for review.")
    attempt = QuizAttempt(user_id=user.id, quiz_id=quiz.id, started_at=_now())
    session.add(attempt)
    await session.flush()
    questions = {
        q.id: q
        for q in await session.scalars(
            select(Question).where(Question.id.in_([c.question_id for c in cards]))
        )
    }
    for position, card in enumerate(cards, start=1):
        order = [a.id for a in questions[card.question_id].answers]
        _attempt_rng(attempt.id, card.question_id).shuffle(order)
        session.add(
            AttemptQuestion(
                attempt_id=attempt.id,
                question_id=card.question_id,
                position=position,
                option_order=order or None,
                model_code=card.model_code,
            )
        )
    await session.commit()
    return await attempt_view(session, attempt, locale)
