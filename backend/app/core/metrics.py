"""Prometheus metrics (Phase 10 monitoring, NFR-03/NFR-05).

Labels use the route template without the /api/v1 prefix ("/structures/{structure_id}"),
never the raw path, so the number of series stays bounded. With several uvicorn workers set
PROMETHEUS_MULTIPROC_DIR (an empty directory per container start): every worker writes there
and /metrics merges them.
Nginx does not proxy /metrics; Prometheus scrapes the backend container directly.
"""

from __future__ import annotations

import os

from fastapi import APIRouter, Request, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
    multiprocess,
)

REQUESTS = Counter(
    "medatlas_http_requests_total",
    "HTTP requests by method, route template and status code.",
    ["method", "route", "status"],
)
LATENCY = Histogram(
    "medatlas_http_request_duration_seconds",
    "HTTP request duration by method and route template.",
    ["method", "route"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0),
)
AI_ANSWERS = Counter(
    "medatlas_ai_answers_total",
    "AI tutor answers by outcome: grounded, ungrounded, a refusal kind, declined, provider_error.",
    ["outcome"],
)
EMAILS = Counter("medatlas_emails_total", "Outgoing emails by result (sent, failed).", ["result"])

UNMATCHED = "unmatched"


def route_label(request: Request) -> str:
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    return path if isinstance(path, str) else UNMATCHED


def observe(request: Request, status: int, seconds: float) -> None:
    route = route_label(request)
    if route == "/metrics":
        return
    REQUESTS.labels(request.method, route, str(status)).inc()
    LATENCY.labels(request.method, route).observe(seconds)


router = APIRouter(include_in_schema=False)


@router.get("/metrics")
async def metrics() -> Response:
    if os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
        registry = CollectorRegistry()
        multiprocess.MultiProcessCollector(registry)  # type: ignore[no-untyped-call]
        body = generate_latest(registry)
    else:
        body = generate_latest()
    return Response(content=body, media_type=CONTENT_TYPE_LATEST)
