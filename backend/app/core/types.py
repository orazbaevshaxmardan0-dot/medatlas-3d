"""Shared column types, enums and id generation."""

from __future__ import annotations

import enum
import os
import time
import uuid
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Mapped, mapped_column


def uuid7() -> uuid.UUID:
    """RFC 9562 UUIDv7: 48-bit unix ms timestamp + random bits (time-ordered PKs, SRS §4)."""
    ms = time.time_ns() // 1_000_000
    rand = int.from_bytes(os.urandom(10), "big")
    value = (ms & ((1 << 48) - 1)) << 80
    value |= 0x7 << 76  # version
    value |= ((rand >> 62) & 0xFFF) << 64  # rand_a (12 bits)
    value |= 0b10 << 62  # variant
    value |= rand & ((1 << 62) - 1)  # rand_b (62 bits)
    return uuid.UUID(int=value)


class ContentStatus(enum.StrEnum):
    draft = "draft"
    in_review = "in_review"
    changes_requested = "changes_requested"
    approved = "approved"
    archived = "archived"


class BodySide(enum.StrEnum):
    left = "left"
    right = "right"
    none = "none"


class EmailTokenPurpose(enum.StrEnum):
    verify_email = "verify_email"
    reset_password = "reset_password"  # noqa: S105  (enum value, not a secret)


def pg_enum(enum_cls: type[enum.StrEnum], name: str) -> postgresql.ENUM:
    """Map to an existing PostgreSQL enum type (created by the migration, never by the ORM)."""
    return postgresql.ENUM(
        enum_cls,
        name=name,
        create_type=False,
        values_callable=lambda members: [m.value for m in members],
    )


CONTENT_STATUS = pg_enum(ContentStatus, "content_status")
BODY_SIDE = pg_enum(BodySide, "body_side")
EMAIL_TOKEN_PURPOSE = pg_enum(EmailTokenPurpose, "email_token_purpose")


def uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(postgresql.UUID(as_uuid=True), primary_key=True, default=uuid7)


def created_at() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


def updated_at() -> Mapped[datetime]:
    return mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
