from __future__ import annotations

import uuid

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.engine import Connection

from app.core.config import Settings
from app.core.db import Base, create_engine, create_session_factory
from app.core.email import RecordingEmailSender
from app.modules.anatomy.models import AnatomyStructure
from app.modules.models3d.models import Model3D
from app.seeds.loader import SeedError, SeedReport, read_structures_csv, seed_model

from .conftest import DEMO_MODELS, make_client
from .test_auth import bearer, register

pytestmark = pytest.mark.integration


async def test_orm_models_match_migrated_schema(db_settings: Settings) -> None:
    engine = create_engine(db_settings)

    def diff(conn: Connection) -> list[object]:
        ctx = MigrationContext.configure(conn, opts={"compare_type": True})
        return list(compare_metadata(ctx, Base.metadata))

    async with engine.connect() as conn:
        differences = await conn.run_sync(diff)
    await engine.dispose()
    assert differences == []


async def test_systems_and_structures(client: AsyncClient) -> None:
    systems = (await client.get("/api/v1/systems?locale=en")).json()
    assert [(s["code"], s["name"], s["is_available"]) for s in systems] == [
        ("skeletal", "Skeletal system", True),
        ("muscular", "Muscular system", True),
        ("landmark", "Bone landmarks", True),
        ("visceral", "Internal organs", True),
        ("vascular", "Blood vessels", True),
    ]
    q = "/api/v1/structures?system=skeletal&region="
    upper = (await client.get(f"{q}upper_limb")).json()
    lower = (await client.get(f"{q}lower_limb")).json()
    assert len(upper) == 32
    assert len(lower) == 31
    # Muscles of the upper limb (ADR-062, draft names), filed under the muscular system.
    muscles = (await client.get("/api/v1/structures?system=muscular")).json()
    assert len(muscles) == 137
    assert {m["system"] for m in muscles} == {"muscular"}
    assert sum(m["region"] == "upper_limb" for m in muscles) == 48
    assert sum(m["region"] == "lower_limb" for m in muscles) == 48
    assert sum(m["region"] == "trunk" for m in muscles) == 14
    assert sum(m["region"] == "head_neck" for m in muscles) == 27
    # Bone landmarks (ADR-067): their own system, placed on the skeleton model as markers.
    landmarks = (await client.get("/api/v1/structures?system=landmark")).json()
    assert len(landmarks) == 24
    # Internal organs (ADR-068, draft names): 25, filed by body cavity.
    organs = (await client.get("/api/v1/structures?system=visceral")).json()
    assert len(organs) == 25
    by_region = {
        region: len(
            (await client.get(f"/api/v1/structures?system=visceral&region={region}")).json()
        )
        for region in ("thorax", "abdomen", "pelvis", "head_neck")
    }
    assert by_region == {"thorax": 5, "abdomen": 15, "pelvis": 4, "head_neck": 1}
    # Blood vessels (ADR-069, draft names): 52, arteries and veins by code prefix.
    vessels = (await client.get("/api/v1/structures?system=vascular")).json()
    assert len(vessels) == 52
    assert sum(v["code"].startswith("artery.") for v in vessels) == 30
    assert all(v["code"].startswith(("artery.", "vein.")) for v in vessels)
    liver = next(o for o in organs if o["code"] == "organ.liver")
    assert liver["names"]["latin"] == "Hepar" and liver["group"] == "digestive_organs"
    # The skeleton model is local only (ADR-027): CI has no BodyParts3D files.
    if any((DEMO_MODELS / "skeleton").glob("*/manifest.json")):
        on_skeleton = (await client.get("/api/v1/structures?model=skeleton")).json()
        assert sum(s["system"] == "landmark" for s in on_skeleton) == 24
    diaphragm = next(m for m in muscles if m["code"] == "muscle.diaphragm")
    assert diaphragm["side"] == "none"
    gastro = next(m for m in muscles if m["code"] == "muscle.gastrocnemius")
    assert gastro["group"] == "leg_posterior_muscles"
    deltoid = next(m for m in muscles if m["code"] == "muscle.deltoid")
    assert deltoid["names"]["latin"] == "Musculus deltoideus"
    assert deltoid["group"] == "shoulder_muscles" and deltoid["review_status"] == "draft"
    whole = (await client.get("/api/v1/structures?region=upper_limb")).json()
    assert len(whole) == 32 + 48 + 9 + 10  # bones, muscles, landmarks, vessels
    # Axial skeleton (draft names): 15 skull bones, 25 vertebrae + sacrum, sternum (3) + 12 ribs.
    axial = {
        region: (await client.get(f"/api/v1/structures?system=skeletal&region={region}")).json()
        for region in ("skull", "vertebral_column", "thorax")
    }
    assert {r: len(v) for r, v in axial.items()} == {
        "skull": 15,
        "vertebral_column": 26,
        "thorax": 15,
    }
    rib = next(s for s in axial["thorax"] if s["code"] == "bone.rib_1")
    assert rib["names"]["latin"] == "Costa I" and rib["names"]["uz"] == "Birinchi qovurgʻa"
    clavicle = upper[0]
    assert clavicle["code"] == "bone.clavicle"
    assert clavicle["names"] == {
        "latin": "Clavicula",
        "uz": "Oʻmrov suyagi",
        "en": "Clavicle",
        "ru": None,
        "kaa": None,
    }
    assert clavicle["review_status"] == "draft"
    assert clavicle["is_demo"] is False
    assert clavicle["system"] == "skeletal"
    mapped = (await client.get("/api/v1/structures?model=demo_upper_limb")).json()
    assert {s["code"] for s in mapped} == {s["code"] for s in upper}
    assert (await client.get("/api/v1/structures?region=head")).status_code == 422


async def test_structure_detail(client: AsyncClient) -> None:
    clavicle = (await client.get("/api/v1/structures?region=upper_limb")).json()[0]
    r = await client.get(f"/api/v1/structures/{clavicle['id']}", headers={"Accept-Language": "en"})
    assert r.status_code == 200
    detail = r.json()
    assert detail["names"]["latin"] == "Clavicula"
    # Only approved body text is shown; seeded names are drafts without text.
    assert detail["content_status"] == "unavailable"
    assert detail["content_locale"] == "en"
    assert detail["relations"] == [] and detail["references"] == []
    missing = await client.get(f"/api/v1/structures/{uuid.uuid4()}")
    assert missing.status_code == 404
    assert missing.json()["code"] == "STRUCTURE_NOT_FOUND"


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("o'mrov", "bone.clavicle"),
        ("Oʻmrov", "bone.clavicle"),
        ("o’mrov", "bone.clavicle"),
        ("clavicul", "bone.clavicle"),
        ("Humerus", "bone.humerus"),
        ("yelka suyagi", "bone.humerus"),
        ("scaphoideum", "bone.scaphoid"),
        ("femur", "bone.femur"),
        ("humerys", "bone.humerus"),  # typo: trigram similarity
    ],
)
async def test_search(client: AsyncClient, query: str, expected: str) -> None:
    r = await client.get("/api/v1/search", params={"q": query, "limit": 5})
    assert r.status_code == 200
    results = r.json()
    assert results, query
    assert results[0]["structure"]["code"] == expected
    assert results[0]["score"] >= results[-1]["score"]


async def test_search_reports_matched_locale_and_models(client: AsyncClient) -> None:
    top = (await client.get("/api/v1/search", params={"q": "clavicula"})).json()[0]
    assert top["matched_locale"] == "la"
    assert top["matched_text"] == "Clavicula"
    # upper_limb (BodyParts3D) is present too when built locally; it is git-ignored.
    assert "demo_upper_limb" in top["model_codes"]
    assert (await client.get("/api/v1/search", params={"q": "x"})).status_code == 422
    assert (await client.get("/api/v1/search", params={"q": "%%"})).json() == []


async def test_demo_model_is_public(client: AsyncClient) -> None:
    listing = (await client.get("/api/v1/models?locale=en")).json()
    assert {m["code"] for m in listing} >= {"demo_upper_limb"}
    r = await client.get("/api/v1/models/demo_upper_limb")
    assert r.status_code == 200
    model = r.json()
    assert model["is_demo_allowed"] is True
    assert [lod["level"] for lod in model["lods"]] == [0, 1]
    assert model["lods"][0]["url"] == "/models/demo_upper_limb/v1/lod0.glb"
    assert len(model["lods"][0]["sha256"]) == 64
    assert len(model["mesh_map"]) == 32
    assert model["mesh_map"]["bone.humerus.r"]["code"] == "bone.humerus"
    assert model["mesh_map"]["bone.humerus.r"]["side"] == "right"
    assert "not anatomical data" in model["attribution"]
    assert (await client.get("/api/v1/models/nope")).status_code == 404
    assert (await client.get("/api/v1/models/Bad-Code")).status_code == 422


async def test_non_demo_model_requires_login(client: AsyncClient, db_settings: Settings) -> None:
    """Uses a synthetic non-demo copy, so the test does not depend on local BodyParts3D files."""
    engine = create_engine(db_settings)
    async with create_session_factory(engine)() as s:
        demo = (await s.scalars(select(Model3D).where(Model3D.code == "demo_upper_limb"))).one()
        s.add(
            Model3D(
                code="test_private",
                version="1",
                system_id=demo.system_id,
                region="upper_limb",
                names={"en": "Private"},
                source_name="test",
                license="test",
                attribution_text="test",
                commercial_use_ok=True,
                is_demo_allowed=False,
                is_current=True,
            )
        )
        await s.commit()
    try:
        guest = await client.get("/api/v1/models/test_private")
        assert guest.status_code == 401
        assert guest.json()["code"] == "AUTH_REQUIRED"
        session = await register(client)
        authed = await client.get(
            "/api/v1/models/test_private", headers=bearer(session["access_token"])
        )
        assert authed.status_code == 200
    finally:
        async with create_session_factory(engine)() as s:
            row = (await s.scalars(select(Model3D).where(Model3D.code == "test_private"))).one()
            await s.delete(row)
            await s.commit()
        await engine.dispose()


async def test_drafts_hidden_from_students_when_exposure_is_off(
    db_settings: Settings, emails: RecordingEmailSender
) -> None:
    settings = db_settings.model_copy(update={"content_expose_drafts": False})
    async for c in make_client(settings, emails):
        guest = (await c.get("/api/v1/structures?region=upper_limb")).json()
        assert guest[0]["names"]["uz"] is None
        assert guest[0]["names"]["latin"] == "Clavicula"  # Latin is not a translation
        assert (await c.get("/api/v1/search", params={"q": "omrov"})).json() == []

        session = await register(c)
        student = await c.get(
            "/api/v1/structures?region=upper_limb", headers=bearer(session["access_token"])
        )
        assert student.json()[0]["names"]["uz"] is None


async def test_seed_rejects_unknown_codes(db_settings: Settings, tmp_path: object) -> None:
    from pathlib import Path

    root = Path(str(tmp_path))
    folder = root / "bad_model" / "1"
    folder.mkdir(parents=True)
    demo = (DEMO_MODELS / "demo_upper_limb" / "v1" / "manifest.json").read_text(encoding="utf-8")
    manifest = demo.replace('"model_code": "demo_upper_limb"', '"model_code": "bad_model"')
    manifest = manifest.replace('"code": "bone.humerus"', '"code": "bone.nonexistent"', 1)
    (folder / "manifest.json").write_text(manifest, encoding="utf-8")

    engine = create_engine(db_settings)
    async with create_session_factory(engine)() as s:
        with pytest.raises(SeedError, match=r"bone\.nonexistent"):
            await seed_model(s, folder / "manifest.json", root, SeedReport())
        await s.rollback()
        count = len((await s.scalars(select(AnatomyStructure))).all())
    await engine.dispose()
    assert count == 119 + 137 + 24 + 25 + 52

    bad_csv = root / "bad.csv"
    bad_csv.write_text("code,region\nbone.x,upper_limb\n", encoding="utf-8")
    with pytest.raises(SeedError, match="missing columns"):
        read_structures_csv(bad_csv)
    dup_csv = root / "dup.csv"
    header = "code,region,group,sort_order,latin_name,en_name,uz_name_draft"
    dup_csv.write_text(f"{header}\na,r,g,1,L,E,U\na,r,g,2,L,E,U\n", encoding="utf-8")
    with pytest.raises(SeedError, match="duplicate"):
        read_structures_csv(dup_csv)
