from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import Settings
from app.core.locale import parse_accept_language
from app.core.ratelimit import MemoryRateLimiter
from app.core.security import (
    JWT_ALGORITHM,
    create_access_token,
    decode_access_token,
    hash_ip,
    hash_opaque_token,
    hash_password,
    hash_password_async,
    new_opaque_token,
    verify_password,
    verify_password_async,
)
from app.core.text import normalize_search, normalize_uz_apostrophes
from app.core.types import uuid7
from app.modules.models3d.service import mesh_side

SECRET = "s" * 48


@pytest.fixture
def cfg() -> Settings:
    return Settings(app_env="test", jwt_secret=SECRET, _env_file=None)  # type: ignore[call-arg]


def test_argon2id_hash_and_verify() -> None:
    h = hash_password("correct horse battery")
    assert h.startswith("$argon2id$")
    assert verify_password(h, "correct horse battery")
    assert not verify_password(h, "wrong")
    assert not verify_password(None, "anything")  # unknown user: still runs a hash
    assert not verify_password("not-a-hash", "x")


def test_access_token_round_trip(cfg: Settings) -> None:
    uid = uuid.uuid4()
    claims = decode_access_token(cfg, create_access_token(cfg, uid, ["student"]))
    assert claims is not None
    assert claims.user_id == uid
    assert claims.roles == ("student",)


def test_access_token_rejects_expired_tampered_and_foreign(cfg: Settings) -> None:
    uid = uuid.uuid4()
    old = create_access_token(cfg, uid, ["admin"], now=datetime.now(UTC) - timedelta(hours=1))
    assert decode_access_token(cfg, old) is None
    good = create_access_token(cfg, uid, ["student"])
    assert decode_access_token(cfg, good[:-2] + ("A" if good[-1] != "A" else "B")) is None
    forged = jwt.encode(
        {"sub": str(uid), "roles": ["admin"], "iat": 0, "exp": 2**40, "jti": "x"},
        "another-secret-of-enough-length-000000",
        algorithm=JWT_ALGORITHM,
    )
    assert decode_access_token(cfg, forged) is None
    none_alg = jwt.encode({"sub": str(uid)}, key=None, algorithm="none")
    assert decode_access_token(cfg, none_alg) is None


def test_opaque_tokens_are_random_and_only_hash_is_stored() -> None:
    raw1, h1 = new_opaque_token()
    raw2, _ = new_opaque_token()
    assert raw1 != raw2
    assert len(raw1) >= 43  # 256 bits, base64url
    assert h1 == hash_opaque_token(raw1)
    assert raw1.encode() not in h1


def test_ip_hash_is_salted_and_stable(cfg: Settings) -> None:
    assert hash_ip(cfg, "10.0.0.1") == hash_ip(cfg, "10.0.0.1")
    assert hash_ip(cfg, "10.0.0.1") != "10.0.0.1"
    assert hash_ip(cfg, None) is None


def test_uuid7_is_versioned_and_time_ordered() -> None:
    a, b = uuid7(), uuid7()
    assert a.version == 7
    assert a.variant == uuid.RFC_4122
    assert a.int >> 80 <= b.int >> 80


def test_uz_apostrophes_and_search_key() -> None:
    assert normalize_uz_apostrophes("O'mrov") == "Oʻmrov"
    assert normalize_uz_apostrophes("ma'lumot") == "maʼlumot"
    for variant in ("O'mrov", "Oʻmrov", "O’mrov", "Oʼmrov", "o`mrov"):
        assert normalize_search(variant) == "omrov"
    assert normalize_search("  Os   Scaphoïdeum ") == "os scaphoideum"


def test_accept_language_parsing() -> None:
    assert parse_accept_language("en-US,en;q=0.9,uz;q=0.8") == "en"
    assert parse_accept_language("de, uz;q=0.5") == "uz"
    assert parse_accept_language("de, fr") is None
    assert parse_accept_language("en;q=0") is None
    assert parse_accept_language(None) is None


async def test_memory_rate_limiter_blocks_after_limit() -> None:
    limiter = MemoryRateLimiter()
    for _ in range(3):
        assert await limiter.hit("k", 3, 60) is None
    retry = await limiter.hit("k", 3, 60)
    assert retry is not None and 1 <= retry <= 61
    assert await limiter.hit("other", 3, 60) is None


def test_mesh_side_from_key() -> None:
    assert mesh_side("bone.humerus.r", "none") == "right"
    assert mesh_side("bone.humerus.l", "none") == "left"
    assert mesh_side("bone.sternum", "none") == "none"
    assert mesh_side("bone.x", "left") == "left"


async def test_password_hashing_does_not_block_the_event_loop() -> None:
    """Other requests keep running while Argon2 works (it runs in a thread)."""
    ticks = 0

    async def ticker() -> None:
        nonlocal ticks
        while True:
            ticks += 1
            await asyncio.sleep(0.005)

    task = asyncio.create_task(ticker())
    try:
        h = await hash_password_async("correct horse battery")
        assert await verify_password_async(h, "correct horse battery")
        assert not await verify_password_async(None, "x")
    finally:
        task.cancel()
    # ~3 hashes of ~60 ms each: a blocked loop would tick about once.
    assert ticks >= 5
