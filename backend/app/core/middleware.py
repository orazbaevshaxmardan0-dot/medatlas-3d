"""Request ID + access logging middleware (SRS BE-06) and security headers (SRS NFR-08)."""

from __future__ import annotations

import logging
import re
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.logging import request_id_var
from app.core.metrics import observe

logger = logging.getLogger("app.request")

# Accept a caller-supplied ID only if it is short and harmless.
_VALID_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "DENY",
    "Cross-Origin-Opener-Policy": "same-origin",
    # No page may load API responses as no-cors resources; CORP does not apply to the
    # frontend's CORS fetches, so the strictest value is safe.
    "Cross-Origin-Resource-Policy": "same-origin",
}
# The API only returns JSON: nothing may load or frame it. The dev-only Swagger page
# (/api/v1/docs) loads scripts from a CDN, so it is left without CSP.
API_CSP = "default-src 'none'; frame-ancestors 'none'"
# Only sent when served over TLS in production (Phase 10 puts Nginx with HTTPS in front).
HSTS = "max-age=31536000; includeSubDomains"


class RequestContextMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, *, hsts: bool = False, metrics: bool = True) -> None:
        super().__init__(app)
        self.hsts = hsts
        self.metrics = metrics

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        incoming = request.headers.get("x-request-id", "")
        request_id = incoming if _VALID_REQUEST_ID.match(incoming) else uuid.uuid4().hex
        token = request_id_var.set(request_id)
        request.state.request_id = request_id
        started = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            elapsed = time.perf_counter() - started
            elapsed_ms = round(elapsed * 1000, 1)
            request_id_var.reset(token)
        if self.metrics:
            # Streaming responses (AI tutor SSE) are timed to the first byte here.
            observe(request, response.status_code, elapsed)
        response.headers["X-Request-ID"] = request_id
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        if not request.url.path.endswith("/docs"):
            response.headers.setdefault("Content-Security-Policy", API_CSP)
        if self.hsts:
            response.headers.setdefault("Strict-Transport-Security", HSTS)
        logger.info(
            "request",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": elapsed_ms,
            },
        )
        return response
