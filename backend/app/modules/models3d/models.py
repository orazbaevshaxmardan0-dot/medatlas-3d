"""3D model tables (database_schema.sql § 3D models)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CHAR,
    BigInteger,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.types import CONTENT_STATUS, ContentStatus, created_at, uuid_pk


class Model3D(Base):
    __tablename__ = "models_3d"
    __table_args__ = (
        UniqueConstraint("code", "version", name="ux_models_code_version"),
        Index("ux_models_current", "code", unique=True, postgresql_where=text("is_current")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    version: Mapped[str] = mapped_column(String(20), nullable=False)
    system_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("anatomy_systems.id"), nullable=False
    )
    region: Mapped[str] = mapped_column(String(50), nullable=False)
    names: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    source_name: Mapped[str] = mapped_column(String(200), nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text)
    source_release: Mapped[str | None] = mapped_column(String(50))
    license: Mapped[str] = mapped_column(String(50), nullable=False)
    attribution_text: Mapped[str] = mapped_column(Text, nullable=False)
    commercial_use_ok: Mapped[bool] = mapped_column(Boolean, nullable=False)
    review_status: Mapped[ContentStatus] = mapped_column(
        CONTENT_STATUS, nullable=False, server_default="draft"
    )
    is_demo_allowed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    created_at: Mapped[datetime] = created_at()

    files: Mapped[list[ModelFile]] = relationship(
        lazy="selectin", cascade="all, delete-orphan", order_by="ModelFile.lod_level"
    )
    mappings: Mapped[list[ModelMeshMapping]] = relationship(
        lazy="selectin", cascade="all, delete-orphan"
    )


class ModelFile(Base):
    __tablename__ = "model_files"
    __table_args__ = (
        CheckConstraint("lod_level IN (0, 1)"),
        UniqueConstraint("model_id", "lod_level", name="ux_model_files"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    model_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("models_3d.id", ondelete="CASCADE"), nullable=False
    )
    lod_level: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    storage_key: Mapped[str] = mapped_column(Text, nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    triangles: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(CHAR(64), nullable=False)


class ModelMeshMapping(Base):
    __tablename__ = "model_mesh_mappings"
    __table_args__ = (
        UniqueConstraint("model_id", "mesh_key", name="ux_mesh_mapping"),
        Index("ix_mesh_mapping_structure", "structure_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    model_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("models_3d.id", ondelete="CASCADE"), nullable=False
    )
    mesh_key: Mapped[str] = mapped_column(String(128), nullable=False)
    structure_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("anatomy_structures.id"), nullable=False
    )
