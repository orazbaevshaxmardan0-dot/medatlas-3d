from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.main import create_app

Check = Callable[[], Awaitable[None]]


async def ok_check() -> None:
    return None


async def failing_check() -> None:
    raise ConnectionError("unreachable")


@pytest.fixture
def settings() -> Settings:
    return Settings(app_env="test", _env_file=None)  # type: ignore[call-arg]


def build_app(settings: Settings, checks: dict[str, Check] | None = None) -> FastAPI:
    return create_app(
        settings, readiness_checks=checks or {"database": ok_check, "redis": ok_check}
    )


@pytest.fixture
async def client(settings: Settings) -> AsyncIterator[AsyncClient]:
    app = build_app(settings)
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as c:
            yield c
