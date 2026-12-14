"""Append-only audit trail (SRS §3.9, ruxsatlar matritsasi: faqat admin o'qiydi)."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import hash_ip
from app.modules.audit.models import AuditLog


def record(
    session: AsyncSession,
    settings: Settings,
    request: Request | None,
    *,
    action: str,
    entity_type: str,
    entity_id: str | uuid.UUID | None = None,
    actor_id: uuid.UUID | None = None,
    diff: dict[str, Any] | None = None,
) -> None:
    """Add an audit row to the current transaction (committed with the caller's change)."""
    ip = request.client.host if request is not None and request.client else None
    session.add(
        AuditLog(
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id is not None else None,
            diff=diff,
            ip_hash=hash_ip(settings, ip),
            request_id=getattr(request.state, "request_id", None) if request else None,
        )
    )
