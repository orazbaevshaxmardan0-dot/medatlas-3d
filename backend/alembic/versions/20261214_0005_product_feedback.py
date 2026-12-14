"""Pilot product feedback (Phase 10).

DDL copied from docs/architecture/database_schema.sql (product_feedback).

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-14
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# One statement per op.execute (asyncpg runs a single prepared statement).
CREATE_TABLE = r"""
CREATE TABLE product_feedback (
    id              uuid PRIMARY KEY,
    user_id         uuid REFERENCES users(id) ON DELETE SET NULL,
    category        varchar(20) NOT NULL
                    CONSTRAINT ck_product_category
                    CHECK (category IN ('bug', 'idea', 'content', 'praise', 'other')),
    rating          smallint CONSTRAINT ck_product_rating CHECK (rating IS NULL OR rating BETWEEN 1 AND 5),
    message         varchar(2000) NOT NULL,
    page            varchar(200),                         -- route path only, no query string
    locale          varchar(5),
    status          feedback_status NOT NULL DEFAULT 'open',
    resolution_note varchar(2000),
    resolved_by     uuid REFERENCES users(id) ON DELETE SET NULL,
    created_at      timestamptz NOT NULL DEFAULT now(),
    resolved_at     timestamptz
)
"""
CREATE_INDEX = (
    "CREATE INDEX ix_product_feedback_status ON product_feedback (status, created_at DESC)"
)

DOWNGRADE_SQL = "DROP TABLE IF EXISTS product_feedback;"


def upgrade() -> None:
    op.execute(CREATE_TABLE)
    op.execute(CREATE_INDEX)


def downgrade() -> None:
    op.execute(DOWNGRADE_SQL)
