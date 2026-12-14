"""Progress, dashboard and bookmarks (docs/api/openapi.yaml, tag progress)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Response

from app.core.deps import CurrentUser, SessionDep, SettingsDep
from app.core.locale import LocaleDep
from app.modules.anatomy.schemas import StructureSummary
from app.modules.anatomy.service import visible_statuses
from app.modules.progress import service
from app.modules.progress.schemas import ProgressSummary, ViewBatch

router = APIRouter(tags=["progress"])


@router.post("/progress/views", status_code=204)
async def record_views(body: ViewBatch, user: CurrentUser, session: SessionDep) -> Response:
    await service.record_views(session, user, body)
    return Response(status_code=204)


@router.get("/progress/summary", response_model=ProgressSummary)
async def progress_summary(
    user: CurrentUser, session: SessionDep, locale: LocaleDep
) -> ProgressSummary:
    return await service.build_summary(session, user, locale)


@router.get("/bookmarks", response_model=list[StructureSummary])
async def list_bookmarks(
    user: CurrentUser, session: SessionDep, settings: SettingsDep
) -> list[StructureSummary]:
    return await service.list_bookmarks(session, user, visible_statuses(settings, user))


@router.put("/bookmarks/{structure_id}", status_code=204)
async def add_bookmark(structure_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> Response:
    await service.set_bookmark(session, user, structure_id, True)
    return Response(status_code=204)


@router.delete("/bookmarks/{structure_id}", status_code=204)
async def remove_bookmark(
    structure_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> Response:
    await service.set_bookmark(session, user, structure_id, False)
    return Response(status_code=204)
