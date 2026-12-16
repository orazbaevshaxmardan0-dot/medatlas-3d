"""Integration fixtures: a real PostgreSQL database `<POSTGRES_DB>_test`, migrated and seeded.

Needs `docker compose up -d` (db) locally. Without a reachable database these tests are
skipped, unless REQUIRE_INTEGRATION=1 (set in CI), where they fail instead.
"""

from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any

import asyncpg
import pytest
from alembic.config import Config
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

import app.models_registry  # noqa: F401
from alembic import command
from app.core import config as config_module
from app.core.config import Settings
from app.core.db import create_engine, create_session_factory
from app.core.email import RecordingEmailSender
from app.core.ratelimit import MemoryRateLimiter
from app.main import create_app
from app.seeds.loader import seed_all

BACKEND = Path(__file__).resolve().parents[2]
REPO = BACKEND.parent
SEED_CSV = [
    BACKEND / "seeds" / "verified" / "limb_bones_draft.csv",
    BACKEND / "seeds" / "verified" / "muscles_draft.csv",
    BACKEND / "seeds" / "verified" / "landmarks_draft.csv",
    BACKEND / "seeds" / "verified" / "organs_draft.csv",
    BACKEND / "seeds" / "verified" / "vessels_draft.csv",
]
DEMO_MODELS = REPO / "frontend" / "public" / "models"
ORIGIN = "http://localhost:5173"

pytestmark = pytest.mark.integration

# DELETE, not TRUNCATE ... CASCADE: translations reference users (updated_by), and
# TRUNCATE CASCADE would wipe the seeded anatomy content too.
PER_TEST_TABLES = (
    "audit_logs",
    "content_feedback",
    "product_feedback",
    "email_tokens",
    "refresh_tokens",
    "user_roles",
    "users",
)
# Editorial columns without ON DELETE: detach test users before deleting them.
DETACH_USERS = (
    "UPDATE anatomy_translations SET updated_by = NULL, reviewed_by = NULL",
    "UPDATE questions SET updated_by = NULL, reviewed_by = NULL",
    "UPDATE content_versions SET approved_by = NULL",
    "UPDATE quizzes SET created_by = NULL",
)


def _base_settings() -> Settings:
    return Settings(app_env="test")


def _test_db_name(base: Settings) -> str:
    return f"{base.postgres_db}_test"


async def _ensure_database(base: Settings, name: str) -> None:
    conn = await asyncpg.connect(
        user=base.postgres_user,
        password=base.postgres_password.get_secret_value(),
        host=base.postgres_host,
        port=base.postgres_port,
        database="postgres",
        timeout=3,
    )
    try:
        exists = await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", name)
        if not exists:
            await conn.execute(f'CREATE DATABASE "{name}"')
    finally:
        await conn.close()


@pytest.fixture(scope="session")
def db_settings() -> Iterator[Settings]:
    base = _base_settings()
    name = _test_db_name(base)
    try:
        asyncio.run(_ensure_database(base, name))
    except (OSError, asyncpg.PostgresError, TimeoutError) as err:
        if os.environ.get("REQUIRE_INTEGRATION") == "1":
            raise
        pytest.skip(
            f"PostgreSQL not reachable ({err.__class__.__name__}); run docker compose up -d"
        )

    settings = base.model_copy(
        update={
            "postgres_db": name,
            "content_expose_drafts": True,
            "auth_rate_limit_per_minute": 1000,
        }
    )
    # Alembic env.py reads get_settings(): point it at the test database.
    os.environ["POSTGRES_DB"] = name
    config_module.get_settings.cache_clear()
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")

    async def seed() -> None:
        engine = create_engine(settings)
        async with create_session_factory(engine)() as session:
            await seed_all(session, SEED_CSV, DEMO_MODELS)
        await engine.dispose()

    asyncio.run(seed())
    yield settings
    config_module.get_settings.cache_clear()


@pytest.fixture
def emails() -> RecordingEmailSender:
    return RecordingEmailSender()


async def _clean_users(settings: Settings) -> None:
    engine = create_engine(settings)
    async with engine.begin() as conn:
        for statement in DETACH_USERS:
            await conn.execute(text(statement))
        for table in PER_TEST_TABLES:
            await conn.execute(text(f"DELETE FROM {table}"))  # noqa: S608 (constant names)
    await engine.dispose()


async def make_client(
    settings: Settings,
    emails: RecordingEmailSender,
    *,
    extra: FastAPI | None = None,
    **app_kwargs: Any,
) -> AsyncIterator[AsyncClient]:
    await _clean_users(settings)
    app = create_app(settings, rate_limiter=MemoryRateLimiter(), email_sender=emails, **app_kwargs)
    if extra is not None:
        for route in extra.router.routes:
            app.router.routes.append(route)
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(
            transport=transport, base_url="https://test", headers={"Origin": ORIGIN}
        ) as client:
            yield client


@pytest.fixture
async def client(db_settings: Settings, emails: RecordingEmailSender) -> AsyncIterator[AsyncClient]:
    async for c in make_client(db_settings, emails):
        yield c
