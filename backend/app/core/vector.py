"""pgvector column type without the numpy dependency.

Vectors travel as pgvector's text form "[0.1,0.2,...]": asyncpg has no codec for the
extension type, and queries cast parameters explicitly (``CAST(:q AS vector)``).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from sqlalchemy.dialects.postgresql import base as postgresql_base
from sqlalchemy.types import UserDefinedType


def to_pgvector(values: Sequence[float]) -> str:
    return "[" + ",".join(repr(float(v)) for v in values) + "]"


def from_pgvector(value: str) -> list[float]:
    body = value.strip()[1:-1]
    return [float(v) for v in body.split(",")] if body else []


class Vector(UserDefinedType[list[float]]):
    cache_ok = True

    def __init__(self, dimension: int) -> None:
        self.dimension = dimension

    def get_col_spec(self, **_: Any) -> str:
        return f"vector({self.dimension})"

    def bind_processor(self, dialect: Any) -> Callable[[Any], str | None]:
        def process(value: Any) -> str | None:
            if value is None:
                return None
            if len(value) != self.dimension:
                raise ValueError(f"expected {self.dimension} dimensions, got {len(value)}")
            return to_pgvector(value)

        return process

    def result_processor(self, dialect: Any, coltype: Any) -> Callable[[Any], list[float] | None]:
        def process(value: Any) -> list[float] | None:
            return None if value is None else from_pgvector(str(value))

        return process


# Let schema reflection (alembic compare_metadata) recognise the type.
postgresql_base.ischema_names["vector"] = Vector
