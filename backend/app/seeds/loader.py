"""Idempotent loading of reference data: anatomy structures (CSV) and 3D model manifests.

Re-running updates rows in place (matched by code); it never deletes structures.
Demo and real data stay separate: the demo model is flagged is_demo_allowed and its
manifest is_demo; structure names come from the scientific CSV, not from the demo.
"""

from __future__ import annotations

import csv
import json
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.text import normalize_uz_apostrophes
from app.core.types import BodySide, ContentStatus, uuid7
from app.modules.anatomy.models import AnatomyStructure, AnatomySystem, AnatomyTranslation
from app.modules.models3d.models import Model3D, ModelFile, ModelMeshMapping
from app.seeds.quiz import seed_quizzes

SYSTEMS: dict[str, dict[str, Any]] = {
    "skeletal": {
        "sort_order": 1,
        "names": {"uz": "Skelet tizimi", "en": "Skeletal system", "la": "Systema skeletale"},
    },
    "muscular": {
        "sort_order": 2,
        "names": {"uz": "Mushak tizimi", "en": "Muscular system", "la": "Systema musculare"},
    },
    # Bone landmarks (ADR-067): points on bones, kept apart so bone quizzes stay bones only.
    "landmark": {
        "sort_order": 3,
        "names": {"uz": "Suyak belgilari", "en": "Bone landmarks", "la": "Puncta ossium"},
    },
    # Internal organs (ADR-068).
    "visceral": {
        "sort_order": 4,
        "names": {"uz": "Ichki aʼzolar", "en": "Internal organs", "la": "Splanchnologia"},
    },
    # Blood vessels (ADR-069): arteries ("artery.*") and veins ("vein.*").
    "vascular": {
        "sort_order": 5,
        "names": {"uz": "Qon tomirlar", "en": "Blood vessels", "la": "Angiologia"},
    },
}
# Systems that never decide which system a model is filed under.
MARKER_SYSTEMS = {"landmark"}
DEFAULT_SYSTEM = "skeletal"
MODEL_NAMES: dict[str, dict[str, str]] = {
    "demo_upper_limb": {"uz": "Yuqori mucha (sxematik demo)", "en": "Upper limb (schematic demo)"},
    "upper_limb": {"uz": "Yuqori mucha suyaklari", "en": "Upper limb bones"},
    "lower_limb": {"uz": "Pastki mucha suyaklari", "en": "Lower limb bones"},
    "skeleton": {"uz": "Inson skeleti (barcha suyaklar)", "en": "Human skeleton (all bones)"},
    "musculoskeletal": {"uz": "Suyaklar va mushaklar", "en": "Bones and muscles"},
    "viscera": {
        "uz": "Ichki aʼzolar, qon tomirlar va skelet",
        "en": "Internal organs, blood vessels and skeleton",
    },
}
CSV_COLUMNS = {"code", "region", "group", "sort_order", "latin_name", "en_name", "uz_name_draft"}


class SeedError(ValueError):
    pass


@dataclass
class SeedReport:
    structures: int = 0
    translations: int = 0
    models: list[str] = field(default_factory=list)
    questions: int = 0
    quizzes: int = 0


def read_structures_csv(path: Path | Sequence[Path]) -> list[dict[str, str]]:
    """One or several seed CSVs (bones, muscles, ...); codes must be unique across them."""
    rows: list[dict[str, str]] = []
    for p in [path] if isinstance(path, Path) else path:
        with p.open(encoding="utf-8", newline="") as fh:
            part = list(csv.DictReader(fh))
        if not part:
            raise SeedError(f"{p}: no rows")
        missing = CSV_COLUMNS - set(part[0])
        if missing:
            raise SeedError(f"{p}: missing columns {sorted(missing)}")
        for r in part:
            if (r.get("system") or DEFAULT_SYSTEM) not in SYSTEMS:
                raise SeedError(f"{p}: unknown system {r.get('system')!r} for {r['code']}")
        rows += part
    codes = [r["code"] for r in rows]
    if len(codes) != len(set(codes)):
        raise SeedError("duplicate structure codes")
    return rows


async def _systems(session: AsyncSession) -> dict[str, AnatomySystem]:
    existing = {s.code: s for s in (await session.scalars(select(AnatomySystem))).all()}
    for code, data in SYSTEMS.items():
        system = existing.get(code)
        if system is None:
            system = AnatomySystem(id=uuid7(), code=code)
            session.add(system)
            existing[code] = system
        system.sort_order = data["sort_order"]
        system.names = data["names"]
        system.is_published = True
    return existing


def _status(value: str | None) -> ContentStatus:
    try:
        return ContentStatus(value or "draft")
    except ValueError as err:
        raise SeedError(f"unknown review_status {value!r}") from err


async def seed_structures(
    session: AsyncSession, rows: list[dict[str, str]], report: SeedReport
) -> None:
    systems = await _systems(session)
    await session.flush()
    existing = {
        s.code: s
        for s in (
            await session.scalars(
                select(AnatomyStructure).where(AnatomyStructure.side == BodySide.none)
            )
        ).all()
    }
    for row in rows:
        s = existing.get(row["code"])
        if s is None:
            s = AnatomyStructure(id=uuid7(), code=row["code"], side=BodySide.none)
            s.translations = []
            session.add(s)
        s.system = systems[row.get("system") or DEFAULT_SYSTEM]
        s.region = row["region"]
        s.group_code = row["group"]
        s.latin_name = row["latin_name"]
        s.sort_order = int(row["sort_order"])
        s.fma_id = int(row["fma_id"]) if row.get("fma_id") else None
        s.is_demo = False
        status = _status(row.get("review_status"))
        names = {"en": row["en_name"], "uz": normalize_uz_apostrophes(row["uz_name_draft"])}
        by_locale = {t.locale: t for t in s.translations}
        for locale, name in names.items():
            if not name:
                continue
            t = by_locale.get(locale)
            if t is None:
                t = AnatomyTranslation(id=uuid7(), locale=locale)
                s.translations.append(t)
            # Never downgrade a reviewed translation from a re-run of the draft CSV.
            if t.status in (None, ContentStatus.draft) or t.name == name:
                t.name = name
                t.status = t.status if t.status == ContentStatus.approved else status
            report.translations += 1
        report.structures += 1
    await session.flush()


def _license_info(manifest: dict[str, Any]) -> tuple[str, str, bool]:
    lic = manifest["license"]
    attribution = str(lic["attribution"])
    if "BodyParts3D" in attribution:
        # CC BY 4.0 allows commercial use (MODEL_LICENSE_REGISTER); review stays draft.
        return "BodyParts3D (DBCLS)", "CC-BY-4.0", True
    if manifest.get("is_demo"):
        return "MedAtlas 3D (procedural demo)", str(lic["name"])[:50], True
    raise SeedError(f"{manifest['model_code']}: unknown model source, add it to the seed")


async def seed_model(
    session: AsyncSession, manifest_path: Path, models_root: Path, report: SeedReport
) -> None:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    code = manifest["model_code"]
    version = str(manifest["version"])
    folder = manifest_path.parent.relative_to(models_root).as_posix()
    source_name, license_code, commercial_ok = _license_info(manifest)

    structures = {
        s.code: s
        for s in (
            await session.scalars(
                select(AnatomyStructure).where(AnatomyStructure.side == BodySide.none)
            )
        ).all()
    }
    unknown = sorted({m["code"] for m in manifest["mesh_map"].values()} - set(structures))
    if unknown:
        raise SeedError(f"{code}: mesh_map codes not in structures: {unknown}")
    mapped = [structures[m["code"]] for m in manifest["mesh_map"].values()]
    regions = {s.region for s in mapped}
    # A model with muscles also carries the bones they attach to: file it under the
    # outermost system it shows (highest sort order).
    filed = [s.system for s in mapped if s.system.code not in MARKER_SYSTEMS]
    system_id = max(filed, key=lambda x: x.sort_order).id

    model = (
        await session.scalars(
            select(Model3D).where(Model3D.code == code, Model3D.version == version)
        )
    ).one_or_none()
    if model is None:
        model = Model3D(id=uuid7(), code=code, version=version)
        model.files = []
        model.mappings = []
        session.add(model)
    model.system_id = system_id
    model.region = regions.pop() if len(regions) == 1 else "mixed"
    model.names = MODEL_NAMES.get(code, {"en": code})
    model.source_name = source_name
    model.source_url = manifest["license"].get("source")
    model.license = license_code
    model.attribution_text = manifest["license"]["attribution"]
    model.commercial_use_ok = commercial_ok
    model.review_status = ContentStatus.draft
    model.is_demo_allowed = bool(manifest.get("is_demo"))

    model.files.clear()
    model.mappings.clear()
    await session.flush()
    for f in manifest["files"]:
        model.files.append(
            ModelFile(
                id=uuid7(),
                lod_level=int(f["lod"]),
                storage_key=f"{folder}/{f['url']}",
                size_bytes=int(f["bytes"]),
                triangles=int(f["triangles"]),
                sha256=f["sha256"],
            )
        )
    for mesh_key, ref in manifest["mesh_map"].items():
        model.mappings.append(
            ModelMeshMapping(id=uuid7(), mesh_key=mesh_key, structure_id=structures[ref["code"]].id)
        )
    # Exactly one current version per code (partial unique index ux_models_current).
    await session.execute(
        update(Model3D).where(Model3D.code == code, Model3D.id != model.id).values(is_current=False)
    )
    await session.flush()
    model.is_current = True
    await session.flush()
    report.models.append(f"{code}@{version}")


async def seed_all(
    session: AsyncSession, csv_path: Path | Sequence[Path], models_root: Path | None
) -> SeedReport:
    report = SeedReport()
    await seed_structures(session, read_structures_csv(csv_path), report)
    if models_root is not None and models_root.is_dir():
        for manifest_path in sorted(models_root.glob("*/*/manifest.json")):
            await seed_model(session, manifest_path, models_root, report)
    report.questions, report.quizzes = await seed_quizzes(session)
    await session.commit()
    return report
