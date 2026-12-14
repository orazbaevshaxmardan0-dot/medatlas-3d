"""Content admin endpoints (PRD US-801, US-804..807; docs/api/openapi.yaml, tag admin).

Reviewers and admins edit content; mesh mappings and re-indexing are admin only."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi import Path as PathParam

from app.core.deps import SessionDep, SettingsDep
from app.knowledge import ingest
from app.modules.admin import content_service as service
from app.modules.admin.content_schemas import (
    AdminModel,
    KnowledgeStatus,
    MappingWrite,
    QuestionBody,
    ReferenceOut,
    ReferencePage,
    ReferenceWrite,
    ReindexResult,
    StructurePatch,
    StructureReferenceOut,
    StructureReferences,
)
from app.modules.admin.router import Admin, Page, PageSize, Reviewer
from app.modules.admin.schemas import AdminQuestion, AdminStructure
from app.modules.ai.providers import EmbeddingProvider

router = APIRouter(prefix="/admin", tags=["admin"])


def get_embeddings(request: Request) -> EmbeddingProvider:
    provider: EmbeddingProvider = request.app.state.embeddings
    return provider


Embeddings = Annotated[EmbeddingProvider, Depends(get_embeddings)]


# ── structures


@router.patch("/structures/{structure_id}", response_model=AdminStructure)
async def patch_structure(
    structure_id: uuid.UUID,
    body: StructurePatch,
    request: Request,
    actor: Reviewer,
    session: SessionDep,
    settings: SettingsDep,
) -> AdminStructure:
    return await service.patch_structure(session, settings, request, actor, structure_id, body)


@router.get("/structures/{structure_id}/references", response_model=list[StructureReferenceOut])
async def get_structure_references(
    structure_id: uuid.UUID, _: Reviewer, session: SessionDep
) -> list[StructureReferenceOut]:
    return await service.structure_references(session, structure_id)


@router.put("/structures/{structure_id}/references", response_model=list[StructureReferenceOut])
async def put_structure_references(
    structure_id: uuid.UUID,
    body: StructureReferences,
    request: Request,
    actor: Reviewer,
    session: SessionDep,
    settings: SettingsDep,
) -> list[StructureReferenceOut]:
    return await service.put_structure_references(
        session, settings, request, actor, structure_id, body
    )


# ── references


@router.get("/references", response_model=ReferencePage)
async def references(
    _: Reviewer,
    session: SessionDep,
    q: Annotated[str | None, Query(max_length=100)] = None,
    page: Page = 1,
    page_size: PageSize = 20,
) -> ReferencePage:
    items, total = await service.list_references(session, q, page, page_size)
    return ReferencePage(items=items, total=total)


@router.post("/references", response_model=ReferenceOut, status_code=201)
async def create_reference(
    body: ReferenceWrite,
    request: Request,
    actor: Reviewer,
    session: SessionDep,
    settings: SettingsDep,
) -> ReferenceOut:
    return await service.create_reference(session, settings, request, actor, body)


@router.put("/references/{reference_id}", response_model=ReferenceOut)
async def update_reference(
    reference_id: uuid.UUID,
    body: ReferenceWrite,
    request: Request,
    actor: Reviewer,
    session: SessionDep,
    settings: SettingsDep,
) -> ReferenceOut:
    return await service.update_reference(session, settings, request, actor, reference_id, body)


@router.delete("/references/{reference_id}", status_code=204)
async def delete_reference(
    reference_id: uuid.UUID,
    request: Request,
    actor: Reviewer,
    session: SessionDep,
    settings: SettingsDep,
) -> Response:
    await service.delete_reference(session, settings, request, actor, reference_id)
    return Response(status_code=204)


# ── questions


@router.post("/questions", response_model=AdminQuestion, status_code=201)
async def create_question(
    body: QuestionBody,
    request: Request,
    actor: Reviewer,
    session: SessionDep,
    settings: SettingsDep,
) -> AdminQuestion:
    return await service.create_question(session, settings, request, actor, body)


@router.put("/questions/{question_id}", response_model=AdminQuestion)
async def replace_question(
    question_id: uuid.UUID,
    body: QuestionBody,
    request: Request,
    actor: Reviewer,
    session: SessionDep,
    settings: SettingsDep,
) -> AdminQuestion:
    return await service.replace_question(session, settings, request, actor, question_id, body)


# ── 3D models


@router.get("/models", response_model=list[AdminModel])
async def models(_: Reviewer, session: SessionDep) -> list[AdminModel]:
    return await service.list_models(session)


@router.put("/models/{model_id}/mappings/{mesh_key}", response_model=AdminModel)
async def put_mapping(
    model_id: uuid.UUID,
    mesh_key: Annotated[str, PathParam(max_length=128)],
    body: MappingWrite,
    request: Request,
    actor: Admin,
    session: SessionDep,
    settings: SettingsDep,
) -> AdminModel:
    return await service.put_mapping(
        session, settings, request, actor, model_id, mesh_key, body.structure_id
    )


# ── knowledge base


@router.get("/knowledge", response_model=KnowledgeStatus)
async def knowledge(_: Reviewer, session: SessionDep, settings: SettingsDep) -> KnowledgeStatus:
    return await service.knowledge_status(session, settings)


@router.post("/knowledge/reindex", response_model=ReindexResult)
async def reindex(
    request: Request,
    actor: Admin,
    session: SessionDep,
    settings: SettingsDep,
    embeddings: Embeddings,
) -> ReindexResult:
    directory = Path(settings.knowledge_dir) if settings.knowledge_dir else ingest.DEFAULT_DIR
    return await service.reindex(session, settings, request, actor, embeddings, directory)
