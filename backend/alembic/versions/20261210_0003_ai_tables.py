"""AI tutor tables: knowledge base (pgvector) and conversations (SRS §3.8).

DDL copied from docs/architecture/database_schema.sql ("AI tutor & knowledge base").
Extension against the original schema: knowledge_chunks.structure_group (ADR-031).

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-10
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UPGRADE_SQL = r"""
CREATE TYPE ai_role AS ENUM ('user', 'assistant');

CREATE TABLE knowledge_documents (
    id           uuid PRIMARY KEY,
    source_type  varchar(30) NOT NULL,                   -- translation, reference_text
    source_id    uuid NOT NULL,
    reference_id uuid REFERENCES anatomy_references(id),
    locale       varchar(5) NOT NULL,
    title        varchar(300) NOT NULL,
    license      varchar(100),
    content_hash char(64) NOT NULL,                      -- skip re-embedding unchanged docs
    indexed_at   timestamptz,
    CONSTRAINT ux_knowledge_source UNIQUE (source_type, source_id, locale)
);

CREATE TABLE knowledge_chunks (
    id           uuid PRIMARY KEY,
    document_id  uuid NOT NULL REFERENCES knowledge_documents(id) ON DELETE CASCADE,
    structure_id uuid REFERENCES anatomy_structures(id),
    -- ADR-031: sections about a whole group (e.g. "carpus", "hand_phalanges") have no single
    -- structure; retrieval boosts them for any structure of that group
    structure_group varchar(50),
    locale       varchar(5) NOT NULL,
    section      varchar(30),                            -- location, structure, function
    content      text NOT NULL,
    token_count  integer NOT NULL,
    embedding    vector(1024) NOT NULL,                  -- dimension fixed once the model is chosen
    -- unaccent() is not IMMUTABLE, so it cannot be used in a generated column;
    -- the application normalises apostrophes/diacritics before insert.
    tsv          tsvector GENERATED ALWAYS AS (to_tsvector('simple', content)) STORED
);
CREATE INDEX ix_chunks_embedding ON knowledge_chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX ix_chunks_tsv ON knowledge_chunks USING gin (tsv);
CREATE INDEX ix_chunks_structure ON knowledge_chunks (structure_id);

CREATE TABLE ai_conversations (
    id           uuid PRIMARY KEY,
    user_id      uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    structure_id uuid REFERENCES anatomy_structures(id),
    title        varchar(200) NOT NULL DEFAULT '',
    level        varchar(20) NOT NULL DEFAULT 'intermediate' CHECK (level IN ('basic','intermediate','advanced')),
    created_at   timestamptz NOT NULL DEFAULT now(),
    updated_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_ai_conversations_user ON ai_conversations (user_id, updated_at DESC);

CREATE TABLE ai_messages (
    id              uuid PRIMARY KEY,
    conversation_id uuid NOT NULL REFERENCES ai_conversations(id) ON DELETE CASCADE,
    role            ai_role NOT NULL,
    content         text NOT NULL,
    citations       jsonb NOT NULL DEFAULT '[]',          -- [{index, chunk_id, reference_id}]
    grounded        boolean,
    refusal         varchar(20) CHECK (refusal IN ('no_context','clinical','off_topic')),
    intent          varchar(30),
    model           varchar(100),
    prompt_version  varchar(30),
    tokens_in       integer,
    tokens_out      integer,
    latency_ms      integer,
    created_at      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_ai_messages_conversation ON ai_messages (conversation_id, created_at);

CREATE TABLE ai_message_feedback (
    message_id uuid NOT NULL REFERENCES ai_messages(id) ON DELETE CASCADE,
    user_id    uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    rating     varchar(10) NOT NULL CHECK (rating IN ('up','down','error')),
    comment    varchar(1000),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (message_id, user_id)
);
"""

TABLES = (
    "ai_message_feedback",
    "ai_messages",
    "ai_conversations",
    "knowledge_chunks",
    "knowledge_documents",
)
TYPES = ("ai_role",)


def _statements(sql: str) -> list[str]:
    """Split on statement-ending semicolons; asyncpg prepares one statement at a time."""
    body = "\n".join(line.split("--", 1)[0] for line in sql.splitlines())
    return [stmt.strip() for stmt in body.split(";") if stmt.strip()]


def upgrade() -> None:
    for statement in _statements(UPGRADE_SQL):
        op.execute(statement)


def downgrade() -> None:
    for table in TABLES:
        op.execute(f"DROP TABLE IF EXISTS {table}")
    for type_name in TYPES:
        op.execute(f"DROP TYPE IF EXISTS {type_name}")
