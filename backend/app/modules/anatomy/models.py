"""Anatomy content tables (database_schema.sql § Anatomy content)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.types import (
    BODY_SIDE,
    CONTENT_STATUS,
    BodySide,
    ContentStatus,
    created_at,
    updated_at,
    uuid_pk,
)


class AnatomySystem(Base):
    __tablename__ = "anatomy_systems"

    id: Mapped[uuid.UUID] = uuid_pk()
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    sort_order: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    is_published: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    names: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class AnatomyStructure(Base):
    __tablename__ = "anatomy_structures"
    __table_args__ = (
        UniqueConstraint("code", "side", name="ux_structures_code_side"),
        Index("ix_structures_system", "system_id"),
        Index("ix_structures_parent", "parent_id"),
        Index("ix_structures_region_group", "region", "group_code"),
        Index(
            "ix_structures_latin_trgm",
            "latin_name",
            postgresql_using="gin",
            postgresql_ops={"latin_name": "gin_trgm_ops"},
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    system_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("anatomy_systems.id"), nullable=False
    )
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("anatomy_structures.id")
    )
    code: Mapped[str] = mapped_column(String(100), nullable=False)
    side: Mapped[BodySide] = mapped_column(BODY_SIDE, nullable=False, server_default="none")
    region: Mapped[str] = mapped_column(String(50), nullable=False)
    group_code: Mapped[str] = mapped_column(String(50), nullable=False)
    latin_name: Mapped[str] = mapped_column(String(200), nullable=False)
    fma_id: Mapped[int | None] = mapped_column(Integer)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    translations: Mapped[list[AnatomyTranslation]] = relationship(
        lazy="selectin", back_populates="structure", cascade="all, delete-orphan"
    )
    system: Mapped[AnatomySystem] = relationship(lazy="selectin")


class AnatomyTranslation(Base):
    __tablename__ = "anatomy_translations"
    __table_args__ = (
        CheckConstraint("locale IN ('uz','en','ru','kaa')"),
        UniqueConstraint("structure_id", "locale", name="ux_translations_structure_locale"),
        CheckConstraint(
            "reviewed_by IS NULL OR reviewed_by <> updated_by", name="ck_reviewer_not_editor"
        ),
        Index("ix_translations_status", "status"),
        Index(
            "ix_translations_name_trgm",
            "name",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops"},
        ),
        Index("ix_translations_synonyms", "synonyms", postgresql_using="gin"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    structure_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("anatomy_structures.id", ondelete="CASCADE"), nullable=False
    )
    locale: Mapped[str] = mapped_column(String(5), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    synonyms: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=text("'{}'")
    )
    location_md: Mapped[str | None] = mapped_column(Text)
    structure_md: Mapped[str | None] = mapped_column(Text)
    function_md: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ContentStatus] = mapped_column(
        CONTENT_STATUS, nullable=False, server_default="draft"
    )
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    structure: Mapped[AnatomyStructure] = relationship(back_populates="translations")


class ContentVersion(Base):
    __tablename__ = "content_versions"
    __table_args__ = (
        UniqueConstraint("entity_type", "entity_id", "version", name="ux_content_versions"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    entity_type: Mapped[str] = mapped_column(String(30), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at()


class AnatomyRelation(Base):
    __tablename__ = "anatomy_relations"
    __table_args__ = (
        CheckConstraint(
            "relation_type IN ('articulates_with','attaches_to','part_of','adjacent_to')"
        ),
        CheckConstraint("from_id <> to_id"),
        Index("ix_relations_to", "to_id"),
    )

    from_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("anatomy_structures.id", ondelete="CASCADE"),
        primary_key=True,
    )
    to_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("anatomy_structures.id", ondelete="CASCADE"),
        primary_key=True,
    )
    relation_type: Mapped[str] = mapped_column(String(30), primary_key=True)


class AnatomyReference(Base):
    __tablename__ = "anatomy_references"

    id: Mapped[uuid.UUID] = uuid_pk()
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    authors: Mapped[str | None] = mapped_column(String(300))
    publisher: Mapped[str | None] = mapped_column(String(200))
    year: Mapped[int | None] = mapped_column(SmallInteger)
    edition: Mapped[str | None] = mapped_column(String(50))
    url: Mapped[str | None] = mapped_column(Text)
    license: Mapped[str | None] = mapped_column(String(100))
    is_open_license: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    status: Mapped[ContentStatus] = mapped_column(
        CONTENT_STATUS, nullable=False, server_default="draft"
    )
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()


class AnatomyStructureReference(Base):
    __tablename__ = "anatomy_structure_references"
    __table_args__ = (Index("ix_structure_refs_ref", "reference_id"),)

    structure_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("anatomy_structures.id", ondelete="CASCADE"),
        primary_key=True,
    )
    reference_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("anatomy_references.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    pages: Mapped[str | None] = mapped_column(String(50))
