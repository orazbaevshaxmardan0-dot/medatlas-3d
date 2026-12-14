"""Passwords (SRS AU-01), access tokens (AU-02) and opaque tokens (AU-03, AU-07)."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import logging
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import lru_cache

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import Settings

logger = logging.getLogger("app.security")

JWT_ALGORITHM = "HS256"

# argon2-cffi defaults follow RFC 9106 "low memory" profile (t=3, m=64 MiB, p=4),
# which is above the OWASP minimum for Argon2id.
_hasher = PasswordHasher()

# Verified against when the email is unknown, so login timing does not reveal accounts.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    try:
        return _hasher.verify(password_hash or _DUMMY_HASH, password) and password_hash is not None
    except (VerificationError, InvalidHashError):
        return False


# Argon2 takes ~60 ms of CPU. Request handlers use these async versions so the hash runs in
# a worker thread (argon2-cffi releases the GIL) instead of stalling the event loop and every
# other request on the worker. The sync versions are for CLIs and tests.
async def hash_password_async(password: str) -> str:
    return await asyncio.to_thread(hash_password, password)


async def verify_password_async(password_hash: str | None, password: str) -> bool:
    return await asyncio.to_thread(verify_password, password_hash, password)


def password_needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


@lru_cache
def _dev_secret() -> str:
    logger.warning("JWT_SECRET is not set: using a random per-process secret (dev only)")
    return secrets.token_urlsafe(48)


def jwt_secret(settings: Settings) -> str:
    if settings.jwt_secret is not None and settings.jwt_secret.get_secret_value():
        return settings.jwt_secret.get_secret_value()
    return _dev_secret()  # production is rejected earlier by Settings validation


@dataclass(frozen=True)
class AccessClaims:
    user_id: uuid.UUID
    roles: tuple[str, ...]
    jti: str


def create_access_token(
    settings: Settings, user_id: uuid.UUID, roles: list[str], *, now: datetime | None = None
) -> str:
    issued = now or datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "roles": roles,
        "iat": int(issued.timestamp()),
        "exp": int((issued + timedelta(seconds=settings.jwt_access_ttl_seconds)).timestamp()),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, jwt_secret(settings), algorithm=JWT_ALGORITHM)


def decode_access_token(settings: Settings, token: str) -> AccessClaims | None:
    """Return the claims, or None for any invalid/expired/tampered token."""
    try:
        payload = jwt.decode(
            token,
            jwt_secret(settings),
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "roles", "iat", "exp", "jti"]},
        )
        roles = payload["roles"]
        if not isinstance(roles, list) or not all(isinstance(r, str) for r in roles):
            return None
        return AccessClaims(uuid.UUID(payload["sub"]), tuple(roles), str(payload["jti"]))
    except (jwt.PyJWTError, ValueError, KeyError):
        return None


def new_opaque_token() -> tuple[str, bytes]:
    """256-bit random token for the client and its SHA-256 for the database."""
    raw = secrets.token_urlsafe(32)
    return raw, hash_opaque_token(raw)


def hash_opaque_token(raw: str) -> bytes:
    return hashlib.sha256(raw.encode()).digest()


def hash_ip(settings: Settings, ip: str | None) -> str | None:
    """Salted HMAC of the client IP for audit logs (never the raw address)."""
    if not ip:
        return None
    salt = (
        settings.audit_ip_salt.get_secret_value()
        if settings.audit_ip_salt
        else jwt_secret(settings)
    )
    return hmac.new(salt.encode(), ip.encode(), hashlib.sha256).hexdigest()
