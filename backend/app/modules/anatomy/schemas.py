"""Anatomy API schemas (OpenAPI: AnatomySystem, StructureSummary, StructureDetail, SearchResult)."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel

Side = Literal["left", "right", "none"]


class AnatomySystemOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    is_available: bool


class Names(BaseModel):
    latin: str
    uz: str | None = None
    en: str | None = None
    ru: str | None = None
    kaa: str | None = None


class StructureSummary(BaseModel):
    id: uuid.UUID
    code: str
    side: Side
    parent_id: uuid.UUID | None
    # Extension (ADR-062): "skeletal" | "muscular", for layer toggles in the explorer.
    system: str
    region: str
    group: str
    sort_order: int
    names: Names
    # Extension to the Phase 2 contract (ADR-028): "draft" while any shown name is unreviewed.
    review_status: Literal["approved", "draft"]
    is_demo: bool


class StructureContent(BaseModel):
    location: str | None = None
    structure: str | None = None
    function: str | None = None


class Relation(BaseModel):
    type: Literal["articulates_with", "attaches_to", "part_of", "adjacent_to"]
    structure: StructureSummary


class ReferenceOut(BaseModel):
    id: uuid.UUID
    title: str
    authors: str | None
    publisher: str | None
    year: int | None
    edition: str | None
    url: str | None
    license: str | None
    pages: str | None


class StructureDetail(StructureSummary):
    content_locale: str
    content_status: Literal["approved", "fallback_en", "unavailable"]
    content: StructureContent
    relations: list[Relation]
    references: list[ReferenceOut]
    bookmarked: bool | None = None


class SearchResult(BaseModel):
    structure: StructureSummary
    matched_text: str
    matched_locale: Literal["la", "uz", "en", "ru", "kaa"]
    score: float
    model_codes: list[str]
