"""FastAPI application factory.

Run locally (from backend/):
    uv run uvicorn app.main:app --reload
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis

from app.core.config import Settings, get_settings
from app.core.db import create_engine, create_session_factory, ping_database
from app.core.email import EmailSender, build_email_sender
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.core.metrics import router as metrics_router
from app.core.middleware import RequestContextMiddleware
from app.core.ratelimit import (
    Counter,
    MemoryCounter,
    MemoryRateLimiter,
    RateLimiter,
    RedisCounter,
    RedisRateLimiter,
)
from app.modules.admin.content_router import router as admin_content_router
from app.modules.admin.pilot import router as admin_pilot_router
from app.modules.admin.router import router as admin_router
from app.modules.ai.providers import (
    EmbeddingProvider,
    LLMProvider,
    build_embeddings,
    build_llm,
)
from app.modules.ai.router import router as ai_router
from app.modules.anatomy.router import router as anatomy_router
from app.modules.auth.router import router as auth_router
from app.modules.feedback.router import router as feedback_router
from app.modules.models3d.router import router as models_router
from app.modules.progress.router import router as progress_router
from app.modules.quiz.router import router as quiz_router
from app.modules.system.router import router as system_router
from app.modules.users.router import router as me_router

API_PREFIX = "/api/v1"

ReadinessChecks = dict[str, Callable[[], Awaitable[None]]]


def create_app(
    settings: Settings | None = None,
    *,
    readiness_checks: ReadinessChecks | None = None,
    rate_limiter: RateLimiter | None = None,
    email_sender: EmailSender | None = None,
    llm: LLMProvider | None = None,
    embeddings: EmbeddingProvider | None = None,
    ai_counter: Counter | None = None,
) -> FastAPI:
    """Build the app.

    Unit tests pass `readiness_checks` (no DB/Redis at all); integration tests use the real
    lifespan and may inject a rate limiter / email sender.
    """
    settings = settings or get_settings()
    configure_logging(settings.app_log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = settings
        app.state.email_sender = email_sender or build_email_sender(
            settings.email_provider, settings.email_outbox_dir, settings
        )
        app.state.llm = llm or build_llm(settings)
        app.state.embeddings = embeddings or build_embeddings(settings)
        if readiness_checks is not None:
            app.state.readiness_checks = readiness_checks
            app.state.rate_limiter = rate_limiter or MemoryRateLimiter()
            app.state.ai_counter = ai_counter or MemoryCounter()
            yield
            return

        engine = create_engine(settings)
        redis: Redis = Redis.from_url(settings.redis_url)
        app.state.engine = engine
        app.state.session_factory = create_session_factory(engine)
        app.state.redis = redis
        app.state.rate_limiter = rate_limiter or RedisRateLimiter(redis)
        app.state.ai_counter = ai_counter or RedisCounter(redis)

        async def check_db() -> None:
            await ping_database(engine)

        async def check_redis() -> None:
            await redis.ping()

        app.state.readiness_checks = {"database": check_db, "redis": check_redis}
        try:
            yield
        finally:
            await redis.aclose()
            await engine.dispose()

    is_prod = settings.app_env == "production"
    app = FastAPI(
        title="MedAtlas 3D API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None if is_prod else f"{API_PREFIX}/docs",
        redoc_url=None,
        openapi_url=None if is_prod else f"{API_PREFIX}/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.app_cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "Accept-Language", "X-Request-ID"],
        expose_headers=["X-Request-ID", "Retry-After"],
    )
    app.add_middleware(RequestContextMiddleware, hsts=is_prod, metrics=settings.metrics_enabled)
    register_error_handlers(app)

    for router in (
        system_router,
        auth_router,
        me_router,
        anatomy_router,
        models_router,
        ai_router,
        quiz_router,
        progress_router,
        feedback_router,
        admin_router,
        admin_content_router,
        admin_pilot_router,
    ):
        app.include_router(router, prefix=API_PREFIX)
    if settings.metrics_enabled:
        app.include_router(metrics_router)
    return app


app = create_app()
