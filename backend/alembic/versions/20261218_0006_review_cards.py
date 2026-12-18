"""Spaced repetition of missed questions (ADR-070).

DDL copied from docs/architecture/database_schema.sql (review_cards, attempt_questions.model_code).

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-18
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# One statement per op.execute (asyncpg runs a single prepared statement).
ADD_MODEL_CODE = "ALTER TABLE attempt_questions ADD COLUMN model_code varchar(50)"
CREATE_TABLE = r"""
CREATE TABLE review_cards (
    user_id     uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_id uuid NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    box         smallint NOT NULL DEFAULT 1 CONSTRAINT ck_review_box CHECK (box BETWEEN 1 AND 5),
    due_at      timestamptz NOT NULL,
    model_code  varchar(50),                              -- 3D model for find_in_3d questions
    lapses      integer NOT NULL DEFAULT 0,               -- times answered wrong
    updated_at  timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, question_id)
)
"""
CREATE_INDEX = "CREATE INDEX ix_review_cards_due ON review_cards (user_id, due_at)"


def upgrade() -> None:
    op.execute(ADD_MODEL_CODE)
    op.execute(CREATE_TABLE)
    op.execute(CREATE_INDEX)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS review_cards")
    op.execute("ALTER TABLE attempt_questions DROP COLUMN IF EXISTS model_code")
