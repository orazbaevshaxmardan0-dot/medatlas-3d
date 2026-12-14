"""Load extracted reference sections into the knowledge base (knowledge_documents/chunks).

    uv run python -m app.knowledge.ingest            # knowledge-base/grays1918/*.md
    uv run python -m app.knowledge.ingest --force    # re-embed even unchanged sections

Idempotent: a section is re-chunked and re-embedded only when its text, the chunking rules or
the embedding model changed (content_hash). Needs the anatomy seed (structure codes) first.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import sys
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.db import create_engine, create_session_factory
from app.core.types import BodySide, ContentStatus
from app.modules.ai import chunking
from app.modules.ai.models import KnowledgeChunk, KnowledgeDocument
from app.modules.ai.providers import EmbeddingProvider, build_embeddings
from app.modules.anatomy.models import (
    AnatomyReference,
    AnatomyStructure,
    AnatomyStructureReference,
)

DEFAULT_DIR = Path(__file__).resolve().parents[3] / "knowledge-base" / "grays1918"
SOURCE_TYPE = "reference_text"
# Stable ids for sections: same file → same knowledge_documents.source_id on every run.
_NAMESPACE = uuid.UUID("6f1c9a52-6a7e-4c1e-9a43-1c3f0b6c2d11")
CHUNKING_VERSION = (
    f"v1:{chunking.TARGET_TOKENS}:{chunking.MAX_TOKENS}:"
    f"{chunking.OVERLAP}:{chunking.TOKENS_PER_WORD}"
)


class IngestError(Exception):
    pass


@dataclass
class Section:
    slug: str
    meta: dict[str, str]
    paragraphs: list[str]

    @property
    def body(self) -> str:
        return "\n\n".join(self.paragraphs)


@dataclass
class IngestReport:
    documents: int = 0
    embedded: int = 0
    unchanged: int = 0
    chunks: int = 0
    linked: list[str] = field(default_factory=list)


def read_section(path: Path) -> Section:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise IngestError(f"{path.name}: missing front matter")
    front, _, body = text[4:].partition("\n---\n")
    meta = {}
    for line in front.splitlines():
        key, sep, value = line.partition(":")
        if not sep:
            raise IngestError(f"{path.name}: bad front matter line {line!r}")
        meta[key.strip()] = value.strip()
    paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
    if "slug" not in meta or not paragraphs:
        raise IngestError(f"{path.name}: slug or text missing")
    return Section(meta["slug"], meta, paragraphs)


def chunk_header(section: Section, structure: AnatomyStructure | None) -> str:
    """First line of every chunk: our names (incl. the modern term) + the source."""
    year = section.meta.get("reference_year", "")
    source = f"Gray's Anatomy ({year})" if year else section.meta.get("reference_title", "")
    if structure is not None:
        names = {t.locale: t.name for t in structure.translations}
        label = " / ".join(n for n in (structure.latin_name, names.get("en"), names.get("uz")) if n)
    else:
        label = f"Group: {section.meta.get('structure_group', '').replace('_', ' ')}"
    note = section.meta.get("term_note")
    return f"{label} — {source}" + (f" — {note}" if note else "")


async def upsert_reference(session: AsyncSession, meta: dict[str, str]) -> AnatomyReference:
    title, edition = meta["reference_title"], meta.get("reference_edition")
    ref = await session.scalar(
        select(AnatomyReference).where(
            AnatomyReference.title == title, AnatomyReference.edition == edition
        )
    )
    if ref is None:
        ref = AnatomyReference(
            title=title,
            edition=edition,
            # Reviewed by nobody yet: the OCR text stays "draft" until an expert checks it
            # (visible only while CONTENT_EXPOSE_DRAFTS=true, ADR-028).
            status=ContentStatus.draft,
        )
        session.add(ref)
    ref.authors = meta.get("reference_authors")
    ref.publisher = meta.get("reference_publisher")
    ref.year = int(meta["reference_year"]) if meta.get("reference_year") else None
    ref.url = meta.get("reference_url")
    ref.license = meta.get("reference_license")
    ref.is_open_license = True
    await session.flush()
    return ref


async def ingest_sections(
    session: AsyncSession,
    sections: list[Section],
    embeddings: EmbeddingProvider,
    *,
    model_name: str,
    force: bool = False,
) -> IngestReport:
    report = IngestReport()
    if not sections:
        return report
    reference = await upsert_reference(session, sections[0].meta)
    for section in sections:
        code = section.meta.get("structure_code") or None
        structure = None
        if code:
            structure = await session.scalar(
                select(AnatomyStructure).where(
                    AnatomyStructure.code == code, AnatomyStructure.side == BodySide.none
                )
            )
            if structure is None:
                raise IngestError(f"{section.slug}: unknown structure code {code} (seed first)")
            link = await session.get(AnatomyStructureReference, (structure.id, reference.id))
            if link is None:
                session.add(
                    AnatomyStructureReference(structure_id=structure.id, reference_id=reference.id)
                )
                report.linked.append(code)

        header = chunk_header(section, structure)
        digest = hashlib.sha256(
            "\n".join([CHUNKING_VERSION, model_name, header, section.body]).encode()
        ).hexdigest()
        source_id = uuid.uuid5(_NAMESPACE, f"{reference.title}:{reference.edition}:{section.slug}")
        doc = await session.scalar(
            select(KnowledgeDocument).where(
                KnowledgeDocument.source_type == SOURCE_TYPE,
                KnowledgeDocument.source_id == source_id,
                KnowledgeDocument.locale == "en",
            )
        )
        report.documents += 1
        if doc is not None and doc.content_hash == digest and not force:
            report.unchanged += 1
            continue
        if doc is None:
            doc = KnowledgeDocument(
                source_type=SOURCE_TYPE, source_id=source_id, locale="en", content_hash=digest
            )
            session.add(doc)
        doc.reference_id = reference.id
        doc.title = f"{reference.title} ({reference.year}) — {section.slug.replace('_', ' ')}"
        doc.license = reference.license
        doc.content_hash = digest
        await session.flush()
        await session.execute(delete(KnowledgeChunk).where(KnowledgeChunk.document_id == doc.id))

        texts = [f"{header}\n{body}" for body in chunking.chunk_paragraphs(section.paragraphs)]
        vectors = await embeddings.embed(texts, "document")
        for text, vector in zip(texts, vectors, strict=True):
            session.add(
                KnowledgeChunk(
                    document_id=doc.id,
                    structure_id=structure.id if structure else None,
                    structure_group=section.meta.get("structure_group") or None,
                    locale="en",
                    section=None,
                    content=text,
                    token_count=chunking.estimate_tokens(text),
                    embedding=vector,
                )
            )
        doc.indexed_at = datetime.now(UTC)
        report.embedded += 1
        report.chunks += len(texts)
    await session.flush()
    return report


def embedding_label(settings: Settings) -> str:
    if settings.embedding_provider == "fake":
        return "fake"
    return (
        f"{settings.embedding_provider}:{settings.embedding_model}:{settings.embedding_dimension}"
    )


def read_dir(directory: Path) -> list[Section]:
    paths = sorted(directory.glob("*.md"))
    if not paths:
        raise IngestError(f"no sections in {directory} (run app.knowledge.grays1918 first)")
    return [read_section(p) for p in paths]


async def run(settings: Settings, directory: Path, *, force: bool) -> IngestReport:
    engine = create_engine(settings)
    try:
        async with create_session_factory(engine)() as session:
            report = await ingest_sections(
                session,
                read_dir(directory),
                build_embeddings(settings),
                model_name=embedding_label(settings),
                force=force,
            )
            await session.commit()
            return report
    finally:
        await engine.dispose()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Load reference sections into the knowledge base")
    parser.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    settings = get_settings()
    try:
        report = asyncio.run(run(settings, args.dir, force=args.force))
    except IngestError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(
        f"embeddings={embedding_label(settings)} "
        f"documents={report.documents} embedded={report.embedded} "
        f"unchanged={report.unchanged} chunks={report.chunks} new_links={len(report.linked)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
