"""Pilot feedback for the team (Phase 10): list, summary, triage and CSV export.

The export carries no user identity: id, time, category, rating, page, locale, text, status."""

from __future__ import annotations

import csv
import io
import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import SessionDep, SettingsDep
from app.modules.admin import service as review
from app.modules.admin.router import Admin, Page, PageSize, Reviewer
from app.modules.audit.service import record
from app.modules.feedback.models import FeedbackStatus, ProductFeedback
from app.modules.feedback.schemas import ProductCategory
from app.modules.users.schemas import StrictModel

router = APIRouter(prefix="/admin", tags=["admin"])

EXPORT_LIMIT = 10_000


class ProductFeedbackItem(BaseModel):
    id: uuid.UUID
    category: str
    rating: int | None
    message: str
    page: str | None
    locale: str | None
    status: Literal["open", "resolved", "rejected"]
    resolution_note: str | None
    created_at: datetime
    resolved_at: datetime | None


class ProductFeedbackSummary(BaseModel):
    total: int
    open: int
    rated: int
    average_rating: float | None
    by_category: dict[str, int]


class ProductFeedbackPage(BaseModel):
    items: list[ProductFeedbackItem]
    total: int
    summary: ProductFeedbackSummary


class ProductFeedbackResolve(StrictModel):
    status: Literal["resolved", "rejected"]
    resolution_note: str | None = Field(default=None, max_length=2000)


def _out(f: ProductFeedback) -> ProductFeedbackItem:
    return ProductFeedbackItem(
        id=f.id,
        category=f.category,
        rating=f.rating,
        message=f.message,
        page=f.page,
        locale=f.locale,
        status=f.status.value,
        resolution_note=f.resolution_note,
        created_at=f.created_at,
        resolved_at=f.resolved_at,
    )


def _filtered(
    status: FeedbackStatus | None, category: ProductCategory | None
) -> Select[ProductFeedback]:
    stmt = select(ProductFeedback)
    if status is not None:
        stmt = stmt.where(ProductFeedback.status == status)
    if category is not None:
        stmt = stmt.where(ProductFeedback.category == category)
    return stmt


async def summary(session: AsyncSession) -> ProductFeedbackSummary:
    row = (
        await session.execute(
            select(
                func.count(),
                func.count().filter(ProductFeedback.status == FeedbackStatus.open),
                func.count(ProductFeedback.rating),
                func.avg(ProductFeedback.rating),
            )
        )
    ).one()
    categories = await session.execute(
        select(ProductFeedback.category, func.count()).group_by(ProductFeedback.category)
    )
    by_category = {str(category): int(n) for category, n in categories.all()}
    return ProductFeedbackSummary(
        total=int(row[0]),
        open=int(row[1]),
        rated=int(row[2]),
        average_rating=round(float(row[3]), 2) if row[3] is not None else None,
        by_category=by_category,
    )


@router.get("/product-feedback", response_model=ProductFeedbackPage)
async def list_product_feedback(
    _: Reviewer,
    session: SessionDep,
    status: FeedbackStatus | None = None,
    category: ProductCategory | None = None,
    page: Page = 1,
    page_size: PageSize = 20,
) -> ProductFeedbackPage:
    stmt = _filtered(status, category)
    total = await review._count(session, stmt)
    rows = await session.scalars(
        review._paged(
            stmt.order_by(ProductFeedback.created_at.desc(), ProductFeedback.id), page, page_size
        )
    )
    return ProductFeedbackPage(
        items=[_out(f) for f in rows], total=total, summary=await summary(session)
    )


@router.patch("/product-feedback/{feedback_id}", response_model=ProductFeedbackItem)
async def resolve_product_feedback(
    feedback_id: uuid.UUID,
    body: ProductFeedbackResolve,
    request: Request,
    actor: Reviewer,
    session: SessionDep,
    settings: SettingsDep,
) -> ProductFeedbackItem:
    f = await session.get(ProductFeedback, feedback_id)
    if f is None:
        raise review.NOT_FOUND
    f.status = FeedbackStatus(body.status)
    f.resolution_note = body.resolution_note
    f.resolved_by = actor.id
    f.resolved_at = datetime.now(UTC)
    record(
        session,
        settings,
        request,
        action=f"product_feedback.{body.status}",
        entity_type="product_feedback",
        entity_id=f.id,
        actor_id=actor.id,
    )
    await session.commit()
    await session.refresh(f)
    return _out(f)


def _csv_safe(value: str) -> str:
    """Spreadsheet formula injection: a cell starting with = + - @ is shown as text."""
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


@router.get("/product-feedback/export.csv", response_class=Response)
async def export_product_feedback(
    _: Admin,
    session: SessionDep,
    status: FeedbackStatus | None = None,
    category: Annotated[ProductCategory | None, Query()] = None,
) -> Response:
    rows = await session.scalars(
        _filtered(status, category).order_by(ProductFeedback.created_at).limit(EXPORT_LIMIT)
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["id", "created_at", "category", "rating", "page", "locale", "status", "message"]
    )
    for f in rows:
        writer.writerow(
            [
                str(f.id),
                f.created_at.isoformat(),
                f.category,
                f.rating if f.rating is not None else "",
                _csv_safe(f.page or ""),
                f.locale or "",
                f.status.value,
                _csv_safe(f.message),
            ]
        )
    # BOM so that Excel opens UTF-8 (Uzbek letters) correctly.
    return Response(
        content="﻿" + buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="product-feedback.csv"'},
    )
