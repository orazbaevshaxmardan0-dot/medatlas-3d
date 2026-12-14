"""Liveness / readiness probes (SRS BE-09, OpenAPI tag `system`)."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Literal

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

logger = logging.getLogger("app.system")

router = APIRouter(tags=["system"])

Check = Callable[[], Awaitable[None]]
CHECK_TIMEOUT_SECONDS = 2.0


class HealthStatus(BaseModel):
    status: Literal["ok", "degraded", "down"]
    checks: dict[str, str] = {}


@router.get("/health", response_model=HealthStatus)
async def health() -> HealthStatus:
    """Liveness: the process is up. Does not touch dependencies."""
    return HealthStatus(status="ok")


async def _run_check(name: str, check: Check) -> tuple[str, str]:
    try:
        await asyncio.wait_for(check(), timeout=CHECK_TIMEOUT_SECONDS)
    except Exception as exc:  # report, never raise: readiness must answer
        logger.warning("readiness check failed", extra={"check": name, "error": type(exc).__name__})
        return name, "fail"
    return name, "ok"


@router.get(
    "/ready",
    response_model=HealthStatus,
    responses={503: {"model": HealthStatus, "description": "A dependency is unavailable"}},
)
async def ready(request: Request) -> JSONResponse:
    """Readiness: PostgreSQL and Redis answer within the timeout."""
    checks: dict[str, Check] = request.app.state.readiness_checks
    results = dict(await asyncio.gather(*(_run_check(n, c) for n, c in checks.items())))
    healthy = all(value == "ok" for value in results.values())
    body = HealthStatus(status="ok" if healthy else "down", checks=results)
    return JSONResponse(body.model_dump(), status_code=200 if healthy else 503)
