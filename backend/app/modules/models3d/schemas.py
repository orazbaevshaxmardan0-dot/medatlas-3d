"""3D model API schemas (OpenAPI: Model3DSummary, Model3DDetail)."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel


class Model3DSummary(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    region: str
    is_demo_allowed: bool
    thumbnail_url: str | None = None


class Lod(BaseModel):
    level: Literal[0, 1]
    url: str
    size_bytes: int
    triangles: int
    sha256: str


class MeshRef(BaseModel):
    structure_id: uuid.UUID
    code: str
    side: Literal["left", "right", "none"]


class Model3DDetail(Model3DSummary):
    version: str
    lods: list[Lod]
    mesh_map: dict[str, MeshRef]
    attribution: str
    license: str
    # Extensions (ADR-028): the source and whether its licence review is closed.
    source_name: str
    review_status: Literal["approved", "draft"]
