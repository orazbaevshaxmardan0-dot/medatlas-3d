"""Anatomy read use cases: systems, structures, details, search (SRS §3.6, §6)."""

from __future__ import annotations

import uuid
from collections import defaultdict
from collections.abc import Iterable, Sequence

from sqlalchemy import bindparam, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import AppError
from app.core.text import APOSTROPHES, normalize_search
from app.core.types import ContentStatus
from app.modules.anatomy.models import (
    AnatomyReference,
    AnatomyRelation,
    AnatomyStructure,
    AnatomyStructureReference,
    AnatomySystem,
    AnatomyTranslation,
)
from app.modules.anatomy.schemas import (
    AnatomySystemOut,
    Names,
    ReferenceOut,
    Relation,
    SearchResult,
    StructureContent,
    StructureDetail,
    StructureSummary,
)
from app.modules.models3d.models import Model3D, ModelMeshMapping
from app.modules.users.models import User

UNREVIEWED = (ContentStatus.draft, ContentStatus.in_review, ContentStatus.changes_requested)
REVIEWER_ROLES = {"content_reviewer", "admin"}


def visible_statuses(settings: Settings, user: User | None) -> tuple[ContentStatus, ...]:
    """Ruxsatlar matritsasi: drafts only for reviewers/admins, or for everyone while
    CONTENT_EXPOSE_DRAFTS is on (shown with a draft badge, ADR-028). Archived: never."""
    if settings.content_expose_drafts or (user is not None and REVIEWER_ROLES & set(user.roles)):
        return (ContentStatus.approved, *UNREVIEWED)
    return (ContentStatus.approved,)


def summarize(s: AnatomyStructure, statuses: Sequence[ContentStatus]) -> StructureSummary:
    shown = [t for t in s.translations if t.status in statuses]
    names = Names(latin=s.latin_name, **{t.locale: t.name for t in shown})
    approved = bool(shown) and all(t.status == ContentStatus.approved for t in shown)
    return StructureSummary(
        id=s.id,
        code=s.code,
        side=s.side.value,
        parent_id=s.parent_id,
        system=s.system.code,
        region=s.region,
        group=s.group_code,
        sort_order=s.sort_order,
        names=names,
        review_status="approved" if approved else "draft",
        is_demo=s.is_demo,
    )


async def list_systems(session: AsyncSession, locale: str) -> list[AnatomySystemOut]:
    rows = (await session.scalars(select(AnatomySystem).order_by(AnatomySystem.sort_order))).all()
    return [
        AnatomySystemOut(
            id=row.id,
            code=row.code,
            name=row.names.get(locale) or row.names.get("en") or row.code,
            is_available=row.is_published,
        )
        for row in rows
    ]


async def list_structures(
    session: AsyncSession,
    statuses: Sequence[ContentStatus],
    *,
    system: str | None = None,
    region: str | None = None,
    model: str | None = None,
) -> list[StructureSummary]:
    query = select(AnatomyStructure).order_by(
        AnatomyStructure.region, AnatomyStructure.sort_order, AnatomyStructure.code
    )
    if system:
        query = query.join(AnatomySystem).where(AnatomySystem.code == system)
    if region:
        query = query.where(AnatomyStructure.region == region)
    if model:
        mapped = (
            select(ModelMeshMapping.structure_id)
            .join(Model3D)
            .where(Model3D.code == model, Model3D.is_current)
        )
        query = query.where(AnatomyStructure.id.in_(mapped))
    rows = (await session.scalars(query)).all()
    return [summarize(row, statuses) for row in rows]


def _content(
    translations: Iterable[AnatomyTranslation], locale: str
) -> tuple[str, str, StructureContent]:
    """Body text is shown only when approved (drafts never reach students as content)."""
    approved = {t.locale: t for t in translations if t.status == ContentStatus.approved}
    for loc, status in ((locale, "approved"), ("en", "fallback_en")):
        t = approved.get(loc)
        if t and (t.location_md or t.structure_md or t.function_md):
            return (
                loc,
                status,
                StructureContent(
                    location=t.location_md, structure=t.structure_md, function=t.function_md
                ),
            )
    return locale, "unavailable", StructureContent()


async def get_structure(
    session: AsyncSession, statuses: Sequence[ContentStatus], structure_id: uuid.UUID, locale: str
) -> StructureDetail:
    s = await session.get(AnatomyStructure, structure_id)
    if s is None:
        raise AppError(404, "STRUCTURE_NOT_FOUND", "Structure not found.")
    content_locale, content_status, content = _content(s.translations, locale)

    rel_rows = (
        await session.execute(
            select(AnatomyRelation.relation_type, AnatomyStructure)
            .join(AnatomyStructure, AnatomyStructure.id == AnatomyRelation.to_id)
            .where(AnatomyRelation.from_id == s.id)
        )
    ).all()
    ref_rows = (
        await session.execute(
            select(AnatomyReference, AnatomyStructureReference.pages)
            .join(AnatomyStructureReference)
            .where(
                AnatomyStructureReference.structure_id == s.id,
                AnatomyReference.status == ContentStatus.approved,
            )
        )
    ).all()
    return StructureDetail(
        **summarize(s, statuses).model_dump(),
        content_locale=content_locale,
        content_status=content_status,
        content=content,
        relations=[
            Relation(type=rtype, structure=summarize(other, statuses)) for rtype, other in rel_rows
        ],
        references=[
            ReferenceOut(
                id=ref.id,
                title=ref.title,
                authors=ref.authors,
                publisher=ref.publisher,
                year=ref.year,
                edition=ref.edition,
                url=ref.url,
                license=ref.license,
                pages=pages,
            )
            for ref, pages in ref_rows
        ],
    )


_SEARCH_SQL = text(
    """
    WITH terms AS (
        SELECT s.id AS sid, 'la' AS loc, s.latin_name AS txt, 1.0 AS weight
          FROM anatomy_structures s
        UNION ALL
        SELECT t.structure_id, t.locale, t.name, 1.0
          FROM anatomy_translations t WHERE t.status::text = ANY(:statuses)
        UNION ALL
        SELECT t.structure_id, t.locale, syn, 0.9
          FROM anatomy_translations t, unnest(t.synonyms) AS syn
         WHERE t.status::text = ANY(:statuses)
    ),
    normalized AS (
        SELECT sid, loc, txt, weight, lower(translate(unaccent(txt), :apos, '')) AS n FROM terms
    ),
    scored AS (
        SELECT sid, loc, txt,
               weight * CASE WHEN n LIKE :prefix ESCAPE '\\' THEN 1.0 + similarity(n, :q)
                             WHEN n LIKE :contains ESCAPE '\\' THEN 0.5 + similarity(n, :q)
                             ELSE similarity(n, :q) END AS score
          FROM normalized
         WHERE n LIKE :contains ESCAPE '\\' OR similarity(n, :q) >= 0.3
    )
    SELECT DISTINCT ON (sid) sid, loc, txt, score FROM scored ORDER BY sid, score DESC
    """
).bindparams(bindparam("statuses"))


def _like_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


async def search(
    session: AsyncSession, statuses: Sequence[ContentStatus], q: str, limit: int
) -> list[SearchResult]:
    """SRS SR-01..03: prefix > substring > trigram similarity ≥ 0.3; synonyms weigh less."""
    key = normalize_search(q)
    if len(key) < 2:
        return []
    escaped = _like_escape(key)
    rows = (
        await session.execute(
            _SEARCH_SQL,
            {
                "statuses": [s.value for s in statuses],
                "apos": APOSTROPHES,
                "q": key,
                "prefix": f"{escaped}%",
                "contains": f"%{escaped}%",
            },
        )
    ).all()
    best = sorted(rows, key=lambda r: -float(r.score))[:limit]
    if not best:
        return []
    ids = [r.sid for r in best]
    structures = {
        s.id: s
        for s in (
            await session.scalars(select(AnatomyStructure).where(AnatomyStructure.id.in_(ids)))
        ).all()
    }
    models: dict[uuid.UUID, list[str]] = defaultdict(list)
    for sid, code in (
        await session.execute(
            select(ModelMeshMapping.structure_id, Model3D.code)
            .join(Model3D)
            .where(ModelMeshMapping.structure_id.in_(ids), Model3D.is_current)
            .distinct()
        )
    ).all():
        models[sid].append(code)
    return [
        SearchResult(
            structure=summarize(structures[r.sid], statuses),
            matched_text=r.txt,
            matched_locale=r.loc,
            score=round(float(r.score), 4),
            model_codes=sorted(models[r.sid]),
        )
        for r in best
    ]
