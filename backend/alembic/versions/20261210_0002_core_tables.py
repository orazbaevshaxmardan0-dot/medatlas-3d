"""Identity, anatomy content, 3D models and audit tables (copied from docs/architecture/database_schema.sql).

Quiz, progress, AI and feedback tables arrive with their phases (7-8).
The DDL is kept verbatim from the reference schema; tests/integration/test_schema.py checks
that the ORM models in app/modules/*/models.py match the migrated database.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-10
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UPGRADE_SQL = r"""
CREATE TYPE content_status AS ENUM ('draft', 'in_review', 'changes_requested', 'approved', 'archived');
CREATE TYPE body_side      AS ENUM ('left', 'right', 'none');
CREATE TYPE email_token_purpose AS ENUM ('verify_email', 'reset_password');

CREATE TABLE users (
    id                   uuid PRIMARY KEY,
    email                citext      NOT NULL,
    password_hash        text        NOT NULL,
    full_name            varchar(120) NOT NULL,
    locale               varchar(5)  NOT NULL DEFAULT 'uz' CHECK (locale IN ('uz','en','ru','kaa')),
    course_year          smallint    CHECK (course_year BETWEEN 1 AND 7),
    faculty              varchar(120),
    institution_id       uuid,                         -- FK added when institutions table arrives (v0.2)
    is_active            boolean     NOT NULL DEFAULT true,
    email_verified_at    timestamptz,
    onboarding_completed boolean     NOT NULL DEFAULT false,
    terms_accepted_at    timestamptz NOT NULL,
    created_at           timestamptz NOT NULL DEFAULT now(),
    updated_at           timestamptz NOT NULL DEFAULT now(),
    deleted_at           timestamptz                    -- set on account deletion (PII anonymised)
);
CREATE UNIQUE INDEX ux_users_email_active ON users (email) WHERE deleted_at IS NULL;

CREATE TABLE roles (
    id   smallint PRIMARY KEY,
    code varchar(32) NOT NULL UNIQUE                    -- student, teacher, content_reviewer, admin
);

CREATE TABLE user_roles (
    user_id    uuid     NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id    smallint NOT NULL REFERENCES roles(id),
    granted_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, role_id)
);

CREATE TABLE refresh_tokens (
    id          uuid PRIMARY KEY,
    user_id     uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    family_id   uuid NOT NULL,
    token_hash  bytea NOT NULL UNIQUE,                  -- SHA-256 of the raw token
    expires_at  timestamptz NOT NULL,
    revoked_at  timestamptz,
    replaced_by uuid REFERENCES refresh_tokens(id),
    user_agent  varchar(300),
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_refresh_tokens_user   ON refresh_tokens (user_id);
CREATE INDEX ix_refresh_tokens_family ON refresh_tokens (family_id);

CREATE TABLE email_tokens (
    id         uuid PRIMARY KEY,
    user_id    uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    purpose    email_token_purpose NOT NULL,
    token_hash bytea NOT NULL UNIQUE,
    expires_at timestamptz NOT NULL,
    used_at    timestamptz,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_email_tokens_user ON email_tokens (user_id, purpose);


CREATE TABLE anatomy_systems (
    id           uuid PRIMARY KEY,
    code         varchar(50) NOT NULL UNIQUE,           -- skeletal, muscular, ...
    sort_order   smallint    NOT NULL DEFAULT 0,
    is_published boolean     NOT NULL DEFAULT false,
    names        jsonb       NOT NULL                   -- {"uz": "...", "en": "...", "la": "..."} UI labels
);

CREATE TABLE anatomy_structures (
    id          uuid PRIMARY KEY,
    system_id   uuid NOT NULL REFERENCES anatomy_systems(id),
    parent_id   uuid REFERENCES anatomy_structures(id),
    code        varchar(100) NOT NULL,                   -- bone.humerus
    side        body_side    NOT NULL DEFAULT 'none',
    region      varchar(50)  NOT NULL,                   -- upper_limb, lower_limb
    group_code  varchar(50)  NOT NULL,                   -- carpus, tarsus, ...
    latin_name  varchar(200) NOT NULL,
    fma_id      integer,                                 -- Foundational Model of Anatomy ID
    sort_order  integer      NOT NULL DEFAULT 0,
    is_demo     boolean      NOT NULL DEFAULT false,
    created_at  timestamptz  NOT NULL DEFAULT now(),
    updated_at  timestamptz  NOT NULL DEFAULT now(),
    CONSTRAINT ux_structures_code_side UNIQUE (code, side)
);
CREATE INDEX ix_structures_system ON anatomy_structures (system_id);
CREATE INDEX ix_structures_parent ON anatomy_structures (parent_id);
CREATE INDEX ix_structures_region_group ON anatomy_structures (region, group_code);
CREATE INDEX ix_structures_latin_trgm ON anatomy_structures USING gin (latin_name gin_trgm_ops);

CREATE TABLE anatomy_translations (
    id             uuid PRIMARY KEY,
    structure_id   uuid NOT NULL REFERENCES anatomy_structures(id) ON DELETE CASCADE,
    locale         varchar(5) NOT NULL CHECK (locale IN ('uz','en','ru','kaa')),
    name           varchar(200) NOT NULL,
    synonyms       text[] NOT NULL DEFAULT '{}',
    location_md    text,
    structure_md   text,
    function_md    text,
    status         content_status NOT NULL DEFAULT 'draft',
    is_demo        boolean NOT NULL DEFAULT false,
    version        integer NOT NULL DEFAULT 1,
    updated_by     uuid REFERENCES users(id),
    reviewed_by    uuid REFERENCES users(id),
    reviewed_at    timestamptz,
    created_at     timestamptz NOT NULL DEFAULT now(),
    updated_at     timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ux_translations_structure_locale UNIQUE (structure_id, locale),
    CONSTRAINT ck_reviewer_not_editor CHECK (reviewed_by IS NULL OR reviewed_by <> updated_by)
);
CREATE INDEX ix_translations_status ON anatomy_translations (status);
CREATE INDEX ix_translations_name_trgm ON anatomy_translations USING gin (name gin_trgm_ops);
CREATE INDEX ix_translations_synonyms ON anatomy_translations USING gin (synonyms);

-- Snapshots of previously approved content (history / rollback)
CREATE TABLE content_versions (
    id          uuid PRIMARY KEY,
    entity_type varchar(30) NOT NULL,                    -- translation, question, reference
    entity_id   uuid NOT NULL,
    version     integer NOT NULL,
    snapshot    jsonb NOT NULL,
    approved_by uuid REFERENCES users(id),
    approved_at timestamptz,
    created_at  timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ux_content_versions UNIQUE (entity_type, entity_id, version)
);

CREATE TABLE anatomy_relations (
    from_id       uuid NOT NULL REFERENCES anatomy_structures(id) ON DELETE CASCADE,
    to_id         uuid NOT NULL REFERENCES anatomy_structures(id) ON DELETE CASCADE,
    relation_type varchar(30) NOT NULL CHECK (relation_type IN ('articulates_with','attaches_to','part_of','adjacent_to')),
    PRIMARY KEY (from_id, to_id, relation_type),
    CHECK (from_id <> to_id)
);
CREATE INDEX ix_relations_to ON anatomy_relations (to_id);

CREATE TABLE anatomy_references (
    id              uuid PRIMARY KEY,
    title           varchar(300) NOT NULL,
    authors         varchar(300),
    publisher       varchar(200),
    year            smallint,
    edition         varchar(50),
    url             text,
    license         varchar(100),
    is_open_license boolean NOT NULL DEFAULT false,
    status          content_status NOT NULL DEFAULT 'draft',
    created_at      timestamptz NOT NULL DEFAULT now(),
    updated_at      timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE anatomy_structure_references (
    structure_id uuid NOT NULL REFERENCES anatomy_structures(id) ON DELETE CASCADE,
    reference_id uuid NOT NULL REFERENCES anatomy_references(id) ON DELETE RESTRICT,
    pages        varchar(50),
    PRIMARY KEY (structure_id, reference_id)
);
CREATE INDEX ix_structure_refs_ref ON anatomy_structure_references (reference_id);


CREATE TABLE models_3d (
    id                uuid PRIMARY KEY,
    code              varchar(50) NOT NULL,              -- upper_limb
    version           varchar(20) NOT NULL,              -- 2026.12.0
    system_id         uuid NOT NULL REFERENCES anatomy_systems(id),
    region            varchar(50) NOT NULL,
    names             jsonb NOT NULL,
    source_name       varchar(200) NOT NULL,             -- BodyParts3D
    source_url        text,
    source_release    varchar(50),                       -- Release 4.0
    license           varchar(50) NOT NULL,              -- CC-BY-4.0
    attribution_text  text NOT NULL,
    commercial_use_ok boolean NOT NULL,
    review_status     content_status NOT NULL DEFAULT 'draft',
    is_demo_allowed   boolean NOT NULL DEFAULT false,
    is_current        boolean NOT NULL DEFAULT false,
    created_at        timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ux_models_code_version UNIQUE (code, version)
);
-- Only one current version per model code
CREATE UNIQUE INDEX ux_models_current ON models_3d (code) WHERE is_current;

CREATE TABLE model_files (
    id          uuid PRIMARY KEY,
    model_id    uuid NOT NULL REFERENCES models_3d(id) ON DELETE CASCADE,
    lod_level   smallint NOT NULL CHECK (lod_level IN (0, 1)),
    storage_key text NOT NULL,
    size_bytes  bigint NOT NULL,
    triangles   integer NOT NULL,
    sha256      char(64) NOT NULL,
    CONSTRAINT ux_model_files UNIQUE (model_id, lod_level)
);

CREATE TABLE model_mesh_mappings (
    id           uuid PRIMARY KEY,
    model_id     uuid NOT NULL REFERENCES models_3d(id) ON DELETE CASCADE,
    mesh_key     varchar(128) NOT NULL,
    structure_id uuid NOT NULL REFERENCES anatomy_structures(id),
    CONSTRAINT ux_mesh_mapping UNIQUE (model_id, mesh_key)
);
CREATE INDEX ix_mesh_mapping_structure ON model_mesh_mappings (structure_id);


CREATE TABLE audit_logs (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    actor_id    uuid REFERENCES users(id) ON DELETE SET NULL,
    action      varchar(60) NOT NULL,                    -- translation.approve, user.role_change, ...
    entity_type varchar(30) NOT NULL,
    entity_id   varchar(64),
    diff        jsonb,
    ip_hash     char(64),                                -- salted hash, not raw IP
    request_id  varchar(64),
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_audit_entity ON audit_logs (entity_type, entity_id);
CREATE INDEX ix_audit_actor ON audit_logs (actor_id);
CREATE INDEX ix_audit_created_brin ON audit_logs USING brin (created_at);

INSERT INTO roles (id, code) VALUES
    (1, 'student'), (2, 'teacher'), (3, 'content_reviewer'), (4, 'admin');
"""

TABLES = (
    "audit_logs",
    "model_mesh_mappings",
    "model_files",
    "models_3d",
    "anatomy_structure_references",
    "anatomy_references",
    "anatomy_relations",
    "content_versions",
    "anatomy_translations",
    "anatomy_structures",
    "anatomy_systems",
    "email_tokens",
    "refresh_tokens",
    "user_roles",
    "roles",
    "users",
)
TYPES = ("email_token_purpose", "body_side", "content_status")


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
