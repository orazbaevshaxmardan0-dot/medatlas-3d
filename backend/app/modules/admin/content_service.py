"""Content admin: structures, references, the question editor, 3D models and the knowledge
base (PRD US-801, US-804..807). Every change is written to audit_logs; reviewed content that is
edited goes back to draft (US-802, US-805)."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from fastapi import Request
from sqlalchemy import exists, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import AppError
from app.core.types import BodySide, ContentStatus, uuid7
from app.knowledge import ingest
from app.modules.admin import service as review
from app.modules.admin.content_schemas import (
    AdminModel,
    KnowledgeStatus,
    MeshMappingOut,
    ModelFileOut,
    QuestionBody,
    ReferenceOut,
    ReferenceWrite,
    ReindexResult,
    StructurePatch,
    StructureReferenceOut,
    StructureReferences,
)
from app.modules.admin.schemas import AdminQuestion, AdminStructure
from app.modules.ai.models import KnowledgeChunk, KnowledgeDocument
from app.modules.ai.providers import EmbeddingProvider
from app.modules.anatomy.models import (
    AnatomyReference,
    AnatomyStructure,
    AnatomyStructureReference,
)
from app.modules.audit.service import record
from app.modules.models3d.models import Model3D
from app.modules.quiz.models import Answer, AttemptQuestion, Question, QuestionType
from app.modules.users.models import User

S = ContentStatus
NOT_FOUND = review.NOT_FOUND
# Any constant works; it only has to be the same in every worker.
REINDEX_LOCK_KEY = 0x6D6564_6B62  # "med" "kb"


def _audit(
    session: AsyncSession,
    settings: Settings,
    request: Request,
    actor: User,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID | None,
    diff: dict[str, Any] | None = None,
) -> None:
    record(
        session,
        settings,
        request,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        actor_id=actor.id,
        diff=diff,
    )


# ── structures (US-801)


async def patch_structure(
    session: AsyncSession,
    settings: Settings,
    request: Request,
    actor: User,
    structure_id: uuid.UUID,
    body: StructurePatch,
) -> AdminStructure:
    s = await session.get(AnatomyStructure, structure_id)
    if s is None:
        raise NOT_FOUND
    changes = body.model_dump(exclude_unset=True)
    before = {
        "latin_name": s.latin_name,
        "fma_id": s.fma_id,
        "group": s.group_code,
        "is_demo": s.is_demo,
    }
    for field in ("latin_name", "is_demo"):
        if field in changes and changes[field] is None:
            raise AppError(422, "VALIDATION_ERROR", f"{field} cannot be empty.")
    if "latin_name" in changes:
        s.latin_name = changes["latin_name"]
    if "fma_id" in changes:
        s.fma_id = changes["fma_id"]
    if changes.get("group") is not None:
        s.group_code = changes["group"]
    if "is_demo" in changes:
        s.is_demo = changes["is_demo"]
    after = {
        "latin_name": s.latin_name,
        "fma_id": s.fma_id,
        "group": s.group_code,
        "is_demo": s.is_demo,
    }
    diff = {k: {"from": before[k], "to": after[k]} for k in before if before[k] != after[k]}
    if diff:
        _audit(session, settings, request, actor, "structure.update", "structure", s.id, diff)
        await session.commit()
        await session.refresh(s)
    return review.structure_out(s)


# ── references (US-804)


async def _reference_out(session: AsyncSession, r: AnatomyReference) -> ReferenceOut:
    structures = await session.scalar(
        select(func.count()).where(AnatomyStructureReference.reference_id == r.id)
    )
    documents = await session.scalar(
        select(func.count()).where(KnowledgeDocument.reference_id == r.id)
    )
    return ReferenceOut(
        id=r.id,
        title=r.title,
        authors=r.authors,
        publisher=r.publisher,
        year=r.year,
        edition=r.edition,
        url=r.url,
        license=r.license,
        is_open_license=r.is_open_license,
        status=r.status.value,
        structure_count=int(structures or 0),
        document_count=int(documents or 0),
        updated_at=r.updated_at,
    )


async def list_references(
    session: AsyncSession, q: str | None, page: int, page_size: int
) -> tuple[list[ReferenceOut], int]:
    stmt = select(AnatomyReference)
    if q:
        like = f"%{q.replace('%', '').replace('_', '')}%"
        stmt = stmt.where(AnatomyReference.title.ilike(like) | AnatomyReference.authors.ilike(like))
    total = await review._count(session, stmt)
    rows = await session.scalars(
        review._paged(stmt.order_by(AnatomyReference.title), page, page_size)
    )
    return [await _reference_out(session, r) for r in rows], total


def _apply_reference(r: AnatomyReference, body: ReferenceWrite) -> None:
    r.title = body.title
    r.authors = body.authors
    r.publisher = body.publisher
    r.year = body.year
    r.edition = body.edition
    r.url = str(body.url) if body.url else None
    r.license = body.license
    r.is_open_license = body.is_open_license


async def create_reference(
    session: AsyncSession, settings: Settings, request: Request, actor: User, body: ReferenceWrite
) -> ReferenceOut:
    r = AnatomyReference(title=body.title, status=S.draft)
    _apply_reference(r, body)
    session.add(r)
    await session.flush()
    _audit(session, settings, request, actor, "reference.create", "reference", r.id)
    await session.commit()
    await session.refresh(r)
    return await _reference_out(session, r)


async def update_reference(
    session: AsyncSession,
    settings: Settings,
    request: Request,
    actor: User,
    reference_id: uuid.UUID,
    body: ReferenceWrite,
) -> ReferenceOut:
    r = await session.get(AnatomyReference, reference_id)
    if r is None:
        raise NOT_FOUND
    if r.status == S.archived:
        raise AppError(409, "ARCHIVED", "Archived references cannot be edited.")
    _apply_reference(r, body)
    before = r.status
    r.status = S.draft  # a changed citation must be reviewed again
    _audit(
        session,
        settings,
        request,
        actor,
        "reference.update",
        "reference",
        r.id,
        {"status": {"from": before.value, "to": S.draft.value}},
    )
    await session.commit()
    await session.refresh(r)
    return await _reference_out(session, r)


async def delete_reference(
    session: AsyncSession,
    settings: Settings,
    request: Request,
    actor: User,
    reference_id: uuid.UUID,
) -> None:
    """Only an unused reference can be deleted; a used one is archived instead."""
    r = await session.get(AnatomyReference, reference_id)
    if r is None:
        raise NOT_FOUND
    used = await session.scalar(
        select(
            exists().where(AnatomyStructureReference.reference_id == r.id)
            | exists().where(KnowledgeDocument.reference_id == r.id)
        )
    )
    if used:
        raise AppError(
            409,
            "REFERENCE_IN_USE",
            "The reference is linked to structures or knowledge documents; archive it instead.",
        )
    _audit(
        session, settings, request, actor, "reference.delete", "reference", r.id, {"title": r.title}
    )
    await session.delete(r)
    await session.commit()


async def structure_references(
    session: AsyncSession, structure_id: uuid.UUID
) -> list[StructureReferenceOut]:
    if await session.get(AnatomyStructure, structure_id) is None:
        raise NOT_FOUND
    rows = await session.execute(
        select(AnatomyReference, AnatomyStructureReference.pages)
        .join(
            AnatomyStructureReference,
            AnatomyStructureReference.reference_id == AnatomyReference.id,
        )
        .where(AnatomyStructureReference.structure_id == structure_id)
        .order_by(AnatomyReference.title)
    )
    return [
        StructureReferenceOut(reference_id=r.id, title=r.title, pages=pages)
        for r, pages in rows.all()
    ]


async def put_structure_references(
    session: AsyncSession,
    settings: Settings,
    request: Request,
    actor: User,
    structure_id: uuid.UUID,
    body: StructureReferences,
) -> list[StructureReferenceOut]:
    """Replace the list of references cited for a structure."""
    if await session.get(AnatomyStructure, structure_id) is None:
        raise NOT_FOUND
    wanted = {item.reference_id: item.pages for item in body.items}
    if wanted:
        found = set(
            await session.scalars(
                select(AnatomyReference.id).where(AnatomyReference.id.in_(wanted))
            )
        )
        if missing := set(wanted) - found:
            raise AppError(404, "REFERENCE_NOT_FOUND", f"Unknown reference: {sorted(missing)[0]}")
    current = {
        link.reference_id: link
        for link in await session.scalars(
            select(AnatomyStructureReference).where(
                AnatomyStructureReference.structure_id == structure_id
            )
        )
    }
    for ref_id, link in current.items():
        if ref_id not in wanted:
            await session.delete(link)
    for ref_id, pages in wanted.items():
        if ref_id in current:
            current[ref_id].pages = pages
        else:
            session.add(
                AnatomyStructureReference(
                    structure_id=structure_id, reference_id=ref_id, pages=pages
                )
            )
    _audit(
        session,
        settings,
        request,
        actor,
        "structure.references",
        "structure",
        structure_id,
        {"references": [str(r) for r in wanted]},
    )
    await session.commit()
    return await structure_references(session, structure_id)


# ── questions (US-805)


async def _used_in_attempts(session: AsyncSession, question_id: uuid.UUID) -> bool:
    return bool(
        await session.scalar(select(exists().where(AttemptQuestion.question_id == question_id)))
    )


async def _check_target(session: AsyncSession, body: QuestionBody) -> None:
    if body.structure_id is not None:
        s = await session.get(AnatomyStructure, body.structure_id)
        if s is None:
            raise AppError(404, "STRUCTURE_NOT_FOUND", "Unknown structure.")


def _pairs(body: QuestionBody) -> list[dict[str, Any]] | None:
    if body.type != "match":
        return None
    out = []
    taken = {p.id for p in body.match_pairs if p.id}
    n = 1
    for p in body.match_pairs:
        pid = p.id
        if pid is None:
            while f"p{n}" in taken:
                n += 1
            pid = f"p{n}"
            taken.add(pid)
        out.append({"id": pid, "left": p.left.model_dump(), "right": p.right.model_dump()})
    if len({p["id"] for p in out}) != len(out):
        raise AppError(422, "VALIDATION_ERROR", "Pair ids must be unique.")
    return out


def _grading_key(q: Question) -> tuple[Any, ...]:
    """What decides the score of a past attempt; text changes are outside it."""
    return (
        q.type.value,
        q.structure_id if q.type == QuestionType.find_in_3d else None,
        tuple(sorted((str(a.id), a.is_correct) for a in q.answers)),
        tuple(sorted(p["id"] for p in (q.match_pairs or []))),
    )


def _set_answers(q: Question, body: QuestionBody) -> None:
    existing = {a.id: a for a in q.answers}
    unknown = [a.id for a in body.answers if a.id is not None and a.id not in existing]
    if unknown:
        raise AppError(422, "VALIDATION_ERROR", "An answer id does not belong to this question.")
    kept: list[Answer] = []
    for n, a in enumerate(body.answers):
        answer = existing.get(a.id) if a.id else None
        if answer is None:
            answer = Answer(id=uuid7(), question_id=q.id)
        answer.content = a.content.model_dump()
        answer.is_correct = a.is_correct
        answer.sort_order = n
        kept.append(answer)
    q.answers = kept


async def create_question(
    session: AsyncSession, settings: Settings, request: Request, actor: User, body: QuestionBody
) -> AdminQuestion:
    await _check_target(session, body)
    q = Question(
        id=uuid7(),
        type=QuestionType(body.type),
        structure_id=body.structure_id,
        difficulty=body.difficulty,
        prompt=body.prompt.model_dump(),
        explanation=body.explanation.model_dump() if body.explanation else None,
        match_pairs=_pairs(body),
        is_demo=body.is_demo,
        status=S.draft,
        version=1,
        updated_by=actor.id,
    )
    q.answers = []
    _set_answers(q, body)
    session.add(q)
    await session.flush()
    _audit(
        session, settings, request, actor, "question.create", "question", q.id, {"type": body.type}
    )
    await session.commit()
    await session.refresh(q)
    return review.question_out(q, await review._codes(session))


async def replace_question(
    session: AsyncSession,
    settings: Settings,
    request: Request,
    actor: User,
    question_id: uuid.UUID,
    body: QuestionBody,
) -> AdminQuestion:
    """Full edit. A question already used in attempts keeps what grades it (type, target,
    which answers are correct, pair ids): past results are computed from it (ADR-046)."""
    q = await session.get(Question, question_id)
    if q is None:
        raise NOT_FOUND
    if q.status == S.archived:
        raise AppError(409, "ARCHIVED", "Archived questions cannot be edited.")
    await _check_target(session, body)
    before_key = _grading_key(q)
    q.type = QuestionType(body.type)
    q.structure_id = body.structure_id
    q.difficulty = body.difficulty
    q.prompt = body.prompt.model_dump()
    q.explanation = body.explanation.model_dump() if body.explanation else None
    q.match_pairs = _pairs(body)
    q.is_demo = body.is_demo
    _set_answers(q, body)
    if _grading_key(q) != before_key and await _used_in_attempts(session, q.id):
        await session.rollback()
        raise AppError(
            409,
            "QUESTION_IN_USE",
            "Students have answered this question: the correct answers cannot change. "
            "Archive it and create a new question.",
        )
    if q.status == S.approved:
        q.version += 1
    q.status = S.draft
    q.reviewed_by = None
    q.reviewed_at = None
    q.updated_by = actor.id
    _audit(session, settings, request, actor, "question.update", "question", q.id, {"full": True})
    await session.commit()
    await session.refresh(q)
    return review.question_out(q, await review._codes(session))


# ── 3D models (US-806)


async def _model_out(session: AsyncSession, m: Model3D) -> AdminModel:
    region = list(
        await session.scalars(
            select(AnatomyStructure)
            .where(AnatomyStructure.region == m.region, AnatomyStructure.side == BodySide.none)
            .order_by(AnatomyStructure.sort_order)
        )
    )
    ids = {mp.structure_id for mp in m.mappings}
    structures = {
        s.id: s
        for s in await session.scalars(select(AnatomyStructure).where(AnatomyStructure.id.in_(ids)))
    }
    return AdminModel(
        id=m.id,
        code=m.code,
        version=m.version,
        region=m.region,
        is_current=m.is_current,
        source_name=m.source_name,
        source_url=m.source_url,
        license=m.license,
        attribution_text=m.attribution_text,
        commercial_use_ok=m.commercial_use_ok,
        review_status=m.review_status.value,
        is_demo_allowed=m.is_demo_allowed,
        files=[
            ModelFileOut(
                lod_level=f.lod_level,
                storage_key=f.storage_key,
                size_bytes=f.size_bytes,
                triangles=f.triangles,
            )
            for f in m.files
        ],
        mapped_meshes=len(m.mappings),
        region_structures=len(region),
        structures_without_mesh=[s.code for s in region if s.id not in ids],
        mappings=[
            MeshMappingOut(
                mesh_key=mp.mesh_key,
                structure_id=mp.structure_id,
                structure_code=structures[mp.structure_id].code,
                latin_name=structures[mp.structure_id].latin_name,
            )
            for mp in sorted(m.mappings, key=lambda x: x.mesh_key)
        ],
    )


async def list_models(session: AsyncSession) -> list[AdminModel]:
    rows = await session.scalars(select(Model3D).order_by(Model3D.code, Model3D.version))
    return [await _model_out(session, m) for m in rows]


async def put_mapping(
    session: AsyncSession,
    settings: Settings,
    request: Request,
    actor: User,
    model_id: uuid.UUID,
    mesh_key: str,
    structure_id: uuid.UUID,
) -> AdminModel:
    """Point an existing mesh at another structure. Meshes themselves come only from the asset
    pipeline (US-806), so an unknown mesh_key is a 404."""
    m = await session.get(Model3D, model_id)
    if m is None:
        raise NOT_FOUND
    mapping = next((mp for mp in m.mappings if mp.mesh_key == mesh_key), None)
    if mapping is None:
        raise AppError(404, "MESH_NOT_FOUND", "The model has no mesh with this key.")
    target = await session.get(AnatomyStructure, structure_id)
    if target is None:
        raise AppError(404, "STRUCTURE_NOT_FOUND", "Unknown structure.")
    if target.side != BodySide.none:
        raise AppError(422, "VALIDATION_ERROR", "Map meshes to side-less structures.")
    previous = mapping.structure_id
    if previous != structure_id:
        old_code = await session.scalar(
            select(AnatomyStructure.code).where(AnatomyStructure.id == previous)
        )
        mapping.structure_id = structure_id
        _audit(
            session,
            settings,
            request,
            actor,
            "model.mapping",
            "model",
            m.id,
            {"mesh_key": mesh_key, "from": old_code, "to": target.code},
        )
        await session.commit()
        await session.refresh(m)
    return await _model_out(session, m)


# ── knowledge base (US-807)


async def knowledge_status(session: AsyncSession, settings: Settings) -> KnowledgeStatus:
    documents = await session.scalar(select(func.count()).select_from(KnowledgeDocument))
    chunks = await session.scalar(select(func.count()).select_from(KnowledgeChunk))
    last = await session.scalar(select(func.max(KnowledgeDocument.indexed_at)))
    sources = list(
        await session.scalars(
            select(AnatomyReference.title)
            .where(
                AnatomyReference.id.in_(
                    select(KnowledgeDocument.reference_id).where(
                        KnowledgeDocument.reference_id.is_not(None)
                    )
                )
            )
            .order_by(AnatomyReference.title)
        )
    )
    return KnowledgeStatus(
        documents=int(documents or 0),
        chunks=int(chunks or 0),
        last_indexed_at=last,
        embedding_model=ingest.embedding_label(settings),
        sources=sources,
    )


async def reindex(
    session: AsyncSession,
    settings: Settings,
    request: Request,
    actor: User,
    embeddings: EmbeddingProvider,
    directory: Path,
) -> ReindexResult:
    """Incremental: only changed sections are re-embedded (content_hash), so the button is safe
    to press; a full re-embed stays a CLI command (`app.knowledge.ingest --force`). A
    transaction-level advisory lock keeps two workers from indexing at the same time."""
    locked = await session.scalar(
        text("SELECT pg_try_advisory_xact_lock(:key)"), {"key": REINDEX_LOCK_KEY}
    )
    if not locked:
        raise AppError(409, "REINDEX_RUNNING", "Re-indexing is already running.")
    try:
        sections = ingest.read_dir(directory)
        report = await ingest.ingest_sections(
            session, sections, embeddings, model_name=ingest.embedding_label(settings)
        )
    except ingest.IngestError as exc:
        await session.rollback()
        raise AppError(409, "REINDEX_FAILED", str(exc)) from exc
    result = ReindexResult(
        documents=report.documents,
        embedded=report.embedded,
        unchanged=report.unchanged,
        chunks=report.chunks,
        new_links=len(report.linked),
    )
    _audit(
        session,
        settings,
        request,
        actor,
        "knowledge.reindex",
        "knowledge",
        None,
        result.model_dump(),
    )
    await session.commit()
    return result
