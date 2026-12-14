"""3D model read use cases (SRS 3D-02)."""

from __future__ import annotations

from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import AppError
from app.core.types import ContentStatus
from app.modules.anatomy.models import AnatomyStructure
from app.modules.models3d.models import Model3D
from app.modules.models3d.schemas import Lod, MeshRef, Model3DDetail, Model3DSummary
from app.modules.users.models import User

_SUFFIX_SIDE: dict[str, Literal["left", "right"]] = {"l": "left", "r": "right"}


def mesh_side(mesh_key: str, structure_side: str) -> Literal["left", "right", "none"]:
    """Mesh keys end with .l / .r (pipeline convention); otherwise use the structure's side."""
    suffix = mesh_key.rsplit(".", 1)[-1]
    if suffix in _SUFFIX_SIDE:
        return _SUFFIX_SIDE[suffix]
    return structure_side if structure_side in ("left", "right") else "none"  # type: ignore[return-value]


def _name(model: Model3D, locale: str) -> str:
    return str(model.names.get(locale) or model.names.get("en") or model.code)


def _summary(model: Model3D, locale: str) -> Model3DSummary:
    return Model3DSummary(
        id=model.id,
        code=model.code,
        name=_name(model, locale),
        region=model.region,
        is_demo_allowed=model.is_demo_allowed,
    )


async def list_models(session: AsyncSession, locale: str) -> list[Model3DSummary]:
    rows = (
        await session.scalars(select(Model3D).where(Model3D.is_current).order_by(Model3D.code))
    ).all()
    return [_summary(m, locale) for m in rows]


async def get_model(
    session: AsyncSession, settings: Settings, code: str, locale: str, user: User | None
) -> Model3DDetail:
    model = (
        await session.scalars(select(Model3D).where(Model3D.code == code, Model3D.is_current))
    ).one_or_none()
    if model is None:
        raise AppError(404, "MODEL_NOT_FOUND", "Model not found.")
    if user is None and not model.is_demo_allowed:
        raise AppError(
            401,
            "AUTH_REQUIRED",
            "Log in to open this model.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    structures = {
        s.id: s
        for s in (
            await session.scalars(
                select(AnatomyStructure).where(
                    AnatomyStructure.id.in_([m.structure_id for m in model.mappings])
                )
            )
        ).all()
    }
    base = settings.model_files_base_url.rstrip("/") + "/"
    return Model3DDetail(
        **_summary(model, locale).model_dump(),
        version=model.version,
        lods=[
            Lod(
                level=f.lod_level,
                url=base + f.storage_key,
                size_bytes=f.size_bytes,
                triangles=f.triangles,
                sha256=f.sha256,
            )
            for f in model.files
        ],
        mesh_map={
            m.mesh_key: MeshRef(
                structure_id=m.structure_id,
                code=structures[m.structure_id].code,
                side=mesh_side(m.mesh_key, structures[m.structure_id].side.value),
            )
            for m in sorted(model.mappings, key=lambda m: m.mesh_key)
        },
        attribution=model.attribution_text,
        license=model.license,
        source_name=model.source_name,
        review_status="approved" if model.review_status == ContentStatus.approved else "draft",
    )
