"""Content error reports from students (PRD US-401, US-506 'Xato bor')."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response

from app.core.config import Settings
from app.core.deps import CurrentUser, SessionDep, rate_limit
from app.core.errors import AppError
from app.modules.ai.models import AiMessage
from app.modules.anatomy.models import AnatomyStructure, AnatomyTranslation
from app.modules.feedback.models import ContentFeedback, ProductFeedback
from app.modules.feedback.schemas import FeedbackCreate, ProductFeedbackCreate
from app.modules.quiz.models import Question

router = APIRouter(tags=["feedback"])


def _feedback_limit(settings: Settings) -> int:
    return settings.auth_rate_limit_per_minute


FeedbackLimit = Depends(rate_limit("feedback", _feedback_limit))

TARGETS = {
    "structure": AnatomyStructure,
    "translation": AnatomyTranslation,
    "question": Question,
    "ai_message": AiMessage,
}


@router.post("/feedback", status_code=201)
async def create_feedback(body: FeedbackCreate, user: CurrentUser, session: SessionDep) -> Response:
    if await session.get(TARGETS[body.entity_type], body.entity_id) is None:
        raise AppError(404, "ENTITY_NOT_FOUND", "The reported item does not exist.")
    session.add(
        ContentFeedback(
            user_id=user.id,
            entity_type=body.entity_type,
            entity_id=body.entity_id,
            comment=body.comment,
        )
    )
    await session.commit()
    return Response(status_code=201)


@router.post("/feedback/product", status_code=201, dependencies=[FeedbackLimit])
async def create_product_feedback(
    body: ProductFeedbackCreate, user: CurrentUser, session: SessionDep
) -> Response:
    """Pilot feedback about the product (Phase 10)."""
    page = body.page.split("?", 1)[0].split("#", 1)[0] if body.page else None
    session.add(
        ProductFeedback(
            user_id=user.id,
            category=body.category,
            rating=body.rating,
            message=body.message.strip(),
            page=page,
            locale=user.locale,
        )
    )
    await session.commit()
    return Response(status_code=201)
