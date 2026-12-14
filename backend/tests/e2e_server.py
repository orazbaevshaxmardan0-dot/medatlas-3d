"""Backend for Playwright E2E tests (frontend/e2e): a fresh database, then uvicorn.

Run with the E2E environment (frontend/playwright.config.ts sets it):
POSTGRES_DB=medatlas_e2e, LLM/EMBEDDING_PROVIDER=fake, EMAIL_PROVIDER=file.

    uv run python -m tests.e2e_server --port 8001 [--workers 4]

Every start drops and re-creates all tables, empties its Redis database (never db 0),
seeds reference data and ingests the knowledge base with the fake embedding provider.
Refuses to run outside APP_ENV=test or
against a database whose name does not end in "_e2e", so dev data cannot be wiped.
"""

from __future__ import annotations

import argparse
import asyncio
import subprocess
import sys

import asyncpg
import uvicorn
from redis.asyncio import Redis

from app.core.config import get_settings


async def ensure_database() -> None:
    s = get_settings()
    conn = await asyncpg.connect(
        user=s.postgres_user,
        password=s.postgres_password.get_secret_value(),
        host=s.postgres_host,
        port=s.postgres_port,
        database="postgres",
        timeout=5,
    )
    try:
        if not await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", s.postgres_db):
            await conn.execute(f'CREATE DATABASE "{s.postgres_db}"')
    finally:
        await conn.close()


async def reset_redis() -> None:
    """Rate-limit windows and AI quotas from an earlier run (k6, ZAP) must not leak in."""
    redis = Redis.from_url(get_settings().redis_url)
    try:
        await redis.flushdb()
    finally:
        await redis.aclose()


def run(*args: str) -> None:
    subprocess.run([sys.executable, *args], check=True)  # noqa: S603 - fixed module names


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8001)
    # Load tests (loadtest/api.js) measure with several workers, as production will run.
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args(argv)

    s = get_settings()
    if s.app_env != "test" or not s.postgres_db.endswith("_e2e"):
        print("refusing: needs APP_ENV=test and POSTGRES_DB ending in _e2e", file=sys.stderr)
        return 2
    if not s.redis_url.rstrip("/").split("/")[-1].isdigit() or s.redis_url.endswith("/0"):
        print("refusing: REDIS_URL must name a dedicated database, not 0", file=sys.stderr)
        return 2
    if s.llm_provider != "fake" or s.embedding_provider != "fake":
        print("refusing: E2E runs only with fake AI providers (no paid calls)", file=sys.stderr)
        return 2

    asyncio.run(ensure_database())
    asyncio.run(reset_redis())
    run("-m", "alembic", "downgrade", "base")
    run("-m", "alembic", "upgrade", "head")
    run("-m", "app.seeds")
    run("-m", "app.knowledge.ingest")
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=args.port,
        workers=args.workers,
        log_level="warning",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
