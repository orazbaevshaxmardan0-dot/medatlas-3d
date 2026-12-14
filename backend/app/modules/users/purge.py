"""Purge accounts deleted more than 30 days ago: `python -m app.modules.users.purge`.

Run daily (cron / scheduled container job)."""

from __future__ import annotations

import asyncio

from app.core.config import get_settings
from app.core.db import create_engine, create_session_factory
from app.modules.users.account import purge_deleted


async def main() -> int:
    engine = create_engine(get_settings())
    try:
        async with create_session_factory(engine)() as session:
            count = await purge_deleted(session)
    finally:
        await engine.dispose()
    print(f"purged accounts: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
