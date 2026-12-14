"""Schemas for the content admin (PRD US-801, US-804..807)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel, Field, HttpUrl, model_validator

from app.modules.admin.schemas import LocalizedText, Status
from app.modules.users.schemas import StrictModel

Side = Literal["none", "left", "right"]

# ── structures (US-801)


class StructurePatch(StrictModel):
    """Scientific identity fields. `code` and `side` are keys used by 3D mappings, quizzes and
    the knowledge base, so they are not editable here (ADR-045)."""

    latin_name: str | None = Field(default=None, min_length=2, max_length=200)
    fma_id: int | None = Field(default=None, ge=1, le=99_999_999)
    group: str | None = Field(default=None, pattern=r"^[a-z][a-z0-9_]{1,49}$")
    is_demo: bool | None = None


# ── references (US-804)


class ReferenceWrite(StrictModel):
    title: str = Field(min_length=2, max_length=300)
    authors: str | None = Field(default=None, max_length=300)
    publisher: str | None = Field(default=None, max_length=200)
    year: int | None = Field(default=None, ge=1500, le=2100)
    edition: str | None = Field(default=None, max_length=50)
    url: HttpUrl | None = None
    license: str | None = Field(default=None, max_length=100)
    is_open_license: bool = False


class ReferenceOut(BaseModel):
    id: uuid.UUID
    title: str
    authors: str | None
    publisher: str | None
    year: int | None
    edition: str | None
    url: str | None
    license: str | None
    is_open_license: bool
    status: Status
    structure_count: int
    document_count: int
    updated_at: datetime


class ReferencePage(BaseModel):
    items: list[ReferenceOut]
    total: int


class ReferenceLink(StrictModel):
    reference_id: uuid.UUID
    pages: str | None = Field(default=None, max_length=50)


class StructureReferences(StrictModel):
    items: list[ReferenceLink] = Field(max_length=50)


class StructureReferenceOut(BaseModel):
    reference_id: uuid.UUID
    title: str
    pages: str | None


# ── questions (US-805)

QuestionKind = Literal["single", "multi", "find_in_3d", "match"]


class AnswerWrite(StrictModel):
    id: uuid.UUID | None = None  # keep an existing answer (and its id in past attempts)
    content: LocalizedText
    is_correct: bool


class MatchPairWrite(StrictModel):
    id: str | None = Field(default=None, pattern=r"^p[0-9]{1,3}$")
    left: LocalizedText
    right: LocalizedText


class QuestionBody(StrictModel):
    """Full question as edited in the admin; validated per type."""

    type: QuestionKind
    structure_id: uuid.UUID | None = None
    difficulty: int = Field(default=2, ge=1, le=3)
    prompt: LocalizedText
    explanation: LocalizedText | None = None
    answers: list[AnswerWrite] = Field(default_factory=list, max_length=8)
    match_pairs: list[MatchPairWrite] = Field(default_factory=list, max_length=8)
    is_demo: bool = False

    @model_validator(mode="after")
    def _shape(self) -> Self:
        if self.type in ("single", "multi"):
            if not 2 <= len(self.answers) <= 8:
                raise ValueError("single/multi questions need 2 to 8 answers")
            correct = sum(a.is_correct for a in self.answers)
            if self.type == "single" and correct != 1:
                raise ValueError("a single-choice question needs exactly one correct answer")
            if self.type == "multi" and correct < 1:
                raise ValueError("a multiple-choice question needs at least one correct answer")
            if self.match_pairs:
                raise ValueError("match_pairs are only for match questions")
        elif self.type == "match":
            if not 2 <= len(self.match_pairs) <= 8:
                raise ValueError("match questions need 2 to 8 pairs")
            if self.answers:
                raise ValueError("match questions have pairs, not answers")
        else:  # find_in_3d
            if self.structure_id is None:
                raise ValueError("find_in_3d needs structure_id (the target)")
            if self.answers or self.match_pairs:
                raise ValueError("find_in_3d has no answers or pairs")
        return self


# ── 3D models (US-806)


class ModelFileOut(BaseModel):
    lod_level: int
    storage_key: str
    size_bytes: int
    triangles: int


class MeshMappingOut(BaseModel):
    mesh_key: str
    structure_id: uuid.UUID
    structure_code: str
    latin_name: str


class AdminModel(BaseModel):
    id: uuid.UUID
    code: str
    version: str
    region: str
    is_current: bool
    source_name: str
    source_url: str | None
    license: str
    attribution_text: str
    commercial_use_ok: bool
    review_status: Status
    is_demo_allowed: bool
    files: list[ModelFileOut]
    mapped_meshes: int
    region_structures: int
    structures_without_mesh: list[str]
    mappings: list[MeshMappingOut]


class MappingWrite(StrictModel):
    structure_id: uuid.UUID


# ── knowledge base (US-807)


class KnowledgeStatus(BaseModel):
    documents: int
    chunks: int
    last_indexed_at: datetime | None
    embedding_model: str
    sources: list[str]


class ReindexResult(BaseModel):
    documents: int
    embedded: int
    unchanged: int
    chunks: int
    new_links: int
