"""Public anatomy endpoints (OpenAPI tag `anatomy`)."""

from __future__ import annotations

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Query

from app.core.deps import OptionalUser, SessionDep, SettingsDep
from app.core.locale import LocaleDep
from app.modules.anatomy import service
from app.modules.anatomy.schemas import (
    AnatomySystemOut,
    SearchResult,
    StructureDetail,
    StructureSummary,
)

router = APIRouter(tags=["anatomy"])


@router.get("/systems", response_model=list[AnatomySystemOut])
async def list_systems(session: SessionDep, locale: LocaleDep) -> list[AnatomySystemOut]:
    return await service.list_systems(session, locale)


@router.get("/structures", response_model=list[StructureSummary])
async def list_structures(
    session: SessionDep,
    settings: SettingsDep,
    user: OptionalUser,
    system: Annotated[str | None, Query(max_length=50)] = None,
    region: Annotated[
        Literal[
            "upper_limb",
            "lower_limb",
            "skull",
            "vertebral_column",
            "thorax",
            "trunk",
            "head_neck",
            "abdomen",
            "pelvis",
        ]
        | None,
        Query(),
    ] = None,
    model: Annotated[str | None, Query(max_length=50)] = None,
) -> list[StructureSummary]:
    statuses = service.visible_statuses(settings, user)
    return await service.list_structures(
        session, statuses, system=system, region=region, model=model
    )


@router.get("/structures/{structure_id}", response_model=StructureDetail)
async def get_structure(
    structure_id: uuid.UUID,
    session: SessionDep,
    settings: SettingsDep,
    user: OptionalUser,
    locale: LocaleDep,
) -> StructureDetail:
    statuses = service.visible_statuses(settings, user)
    return await service.get_structure(session, statuses, structure_id, locale)


@router.get("/search", response_model=list[SearchResult])
async def search(
    session: SessionDep,
    settings: SettingsDep,
    user: OptionalUser,
    q: Annotated[str, Query(min_length=2, max_length=100)],
    limit: Annotated[int, Query(ge=1, le=20)] = 10,
) -> list[SearchResult]:
    statuses = service.visible_statuses(settings, user)
    return await service.search(session, statuses, q, limit)
