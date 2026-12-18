-- =====================================================================
-- MedAtlas 3D — MVP database schema (design reference, PostgreSQL 16)
-- Version 0.1 · 2026-12-09
--
-- STATUS: design document. NOT yet executed against a database.
-- The real schema will be created by Alembic migrations in Phase 6;
-- this file is the reference those migrations must match.
--
-- Conventions
--   * PK: uuid (application generates UUIDv7); audit_logs uses bigint identity
--   * All timestamps: timestamptz, UTC
--   * Content tables carry status (content_status) and is_demo
--   * Embedding dimension (1024) is a placeholder until the model is chosen
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS citext;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS vector;

-- ---------------------------------------------------------------------
-- Enums
-- ---------------------------------------------------------------------
CREATE TYPE content_status AS ENUM ('draft', 'in_review', 'changes_requested', 'approved', 'archived');
CREATE TYPE body_side      AS ENUM ('left', 'right', 'none');
CREATE TYPE question_type  AS ENUM ('single', 'multi', 'find_in_3d', 'match');
CREATE TYPE attempt_status AS ENUM ('in_progress', 'submitted', 'expired');
CREATE TYPE ai_role        AS ENUM ('user', 'assistant');
CREATE TYPE email_token_purpose AS ENUM ('verify_email', 'reset_password');
CREATE TYPE feedback_status AS ENUM ('open', 'resolved', 'rejected');

-- =====================================================================
-- Identity & access
-- =====================================================================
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

-- =====================================================================
-- Anatomy content
-- =====================================================================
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

-- =====================================================================
-- 3D models
-- =====================================================================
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

-- =====================================================================
-- Quiz
-- =====================================================================
CREATE TABLE quizzes (
    id             uuid PRIMARY KEY,
    code           varchar(50) NOT NULL UNIQUE,
    titles         jsonb NOT NULL,                       -- {"uz": "...", "en": "..."}
    descriptions   jsonb,
    model_code     varchar(50),                          -- models_3d.code used by find_in_3d questions
    question_count smallint NOT NULL CHECK (question_count BETWEEN 1 AND 100),
    time_limit_sec integer CHECK (time_limit_sec IS NULL OR time_limit_sec BETWEEN 60 AND 7200),
    randomize      boolean NOT NULL DEFAULT true,
    filter         jsonb NOT NULL DEFAULT '{}',          -- e.g. {"region":"upper_limb","group":"carpus","types":["single","find_in_3d"]}
    is_published   boolean NOT NULL DEFAULT false,
    created_by     uuid REFERENCES users(id),
    created_at     timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE questions (
    id             uuid PRIMARY KEY,
    type           question_type NOT NULL,
    structure_id   uuid REFERENCES anatomy_structures(id),
    side_sensitive boolean NOT NULL DEFAULT false,
    difficulty     smallint NOT NULL DEFAULT 2 CHECK (difficulty BETWEEN 1 AND 3),
    prompt         jsonb NOT NULL,                       -- locale → text
    explanation    jsonb,
    match_pairs    jsonb,                                -- for type = match
    status         content_status NOT NULL DEFAULT 'draft',
    is_demo        boolean NOT NULL DEFAULT false,
    version        integer NOT NULL DEFAULT 1,
    updated_by     uuid REFERENCES users(id),
    reviewed_by    uuid REFERENCES users(id),
    reviewed_at    timestamptz,
    created_at     timestamptz NOT NULL DEFAULT now(),
    updated_at     timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_find_in_3d_target CHECK (type <> 'find_in_3d' OR structure_id IS NOT NULL),
    CONSTRAINT ck_q_reviewer_not_editor CHECK (reviewed_by IS NULL OR reviewed_by <> updated_by)
);
CREATE INDEX ix_questions_structure ON questions (structure_id);
CREATE INDEX ix_questions_type_status ON questions (type, status);

CREATE TABLE answers (
    id          uuid PRIMARY KEY,
    question_id uuid NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    content     jsonb NOT NULL,                          -- locale → text
    is_correct  boolean NOT NULL,
    sort_order  smallint NOT NULL DEFAULT 0
);
CREATE INDEX ix_answers_question ON answers (question_id);

-- Optional fixed question sets (when quiz.randomize = false)
CREATE TABLE quiz_questions (
    quiz_id     uuid NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
    question_id uuid NOT NULL REFERENCES questions(id) ON DELETE RESTRICT,
    sort_order  smallint NOT NULL DEFAULT 0,
    PRIMARY KEY (quiz_id, question_id)
);

CREATE TABLE quiz_attempts (
    id           uuid PRIMARY KEY,
    user_id      uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    quiz_id      uuid NOT NULL REFERENCES quizzes(id),
    status       attempt_status NOT NULL DEFAULT 'in_progress',
    started_at   timestamptz NOT NULL DEFAULT now(),
    deadline_at  timestamptz,
    submitted_at timestamptz,
    score        numeric(6,2),
    max_score    numeric(6,2),
    duration_sec integer
);
CREATE INDEX ix_attempts_user_started ON quiz_attempts (user_id, started_at DESC);
CREATE INDEX ix_attempts_open ON quiz_attempts (deadline_at) WHERE status = 'in_progress';

-- Questions selected for an attempt (stable across reloads) + given answers
CREATE TABLE attempt_questions (
    attempt_id     uuid NOT NULL REFERENCES quiz_attempts(id) ON DELETE CASCADE,
    question_id    uuid NOT NULL REFERENCES questions(id),
    position       smallint NOT NULL,
    option_order   uuid[],                               -- shuffled answer ids shown to the student
    given          jsonb,                                -- GivenAnswer
    answered_at    timestamptz,
    points         numeric(5,2),
    is_correct     boolean,
    model_code     varchar(50),                          -- review attempts: 3D model per question (0006)
    PRIMARY KEY (attempt_id, question_id),
    CONSTRAINT ux_attempt_position UNIQUE (attempt_id, position)
);
CREATE INDEX ix_attempt_questions_question ON attempt_questions (question_id);

-- Spaced repetition (ADR-070, migration 0006): missed questions in Leitner boxes 1..5.
CREATE TABLE review_cards (
    user_id     uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_id uuid NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    box         smallint NOT NULL DEFAULT 1 CONSTRAINT ck_review_box CHECK (box BETWEEN 1 AND 5),
    due_at      timestamptz NOT NULL,
    model_code  varchar(50),                              -- 3D model for find_in_3d questions
    lapses      integer NOT NULL DEFAULT 0,               -- times answered wrong
    updated_at  timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, question_id)
);
CREATE INDEX ix_review_cards_due ON review_cards (user_id, due_at);

-- =====================================================================
-- Progress
-- =====================================================================
CREATE TABLE student_progress (
    user_id         uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    structure_id    uuid NOT NULL REFERENCES anatomy_structures(id) ON DELETE CASCADE,
    first_viewed_at timestamptz,
    last_viewed_at  timestamptz,
    view_count      integer NOT NULL DEFAULT 0,
    time_spent_sec  integer NOT NULL DEFAULT 0,
    mastery_score   numeric(4,3) NOT NULL DEFAULT 0 CHECK (mastery_score BETWEEN 0 AND 1),
    bookmarked      boolean NOT NULL DEFAULT false,
    updated_at      timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, structure_id)
);
CREATE INDEX ix_progress_bookmarks ON student_progress (user_id) WHERE bookmarked;

-- Daily study time (dashboard chart)
CREATE TABLE study_time_daily (
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    day     date NOT NULL,
    seconds integer NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, day)
);

-- =====================================================================
-- AI tutor & knowledge base
-- =====================================================================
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

-- =====================================================================
-- Feedback & audit
-- =====================================================================
CREATE TABLE content_feedback (
    id              uuid PRIMARY KEY,
    user_id         uuid REFERENCES users(id) ON DELETE SET NULL,
    entity_type     varchar(30) NOT NULL CHECK (entity_type IN ('structure','translation','question','ai_message')),
    entity_id       uuid NOT NULL,
    comment         varchar(2000) NOT NULL,
    status          feedback_status NOT NULL DEFAULT 'open',
    resolution_note varchar(2000),
    resolved_by     uuid REFERENCES users(id),
    created_at      timestamptz NOT NULL DEFAULT now(),
    resolved_at     timestamptz
);
CREATE INDEX ix_feedback_status ON content_feedback (status, created_at DESC);

-- Pilot product feedback (Phase 10, migration 0005). No contact data.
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
);
CREATE INDEX ix_product_feedback_status ON product_feedback (status, created_at DESC);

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

-- =====================================================================
-- Seed: roles (static reference data — safe in a migration)
-- =====================================================================
INSERT INTO roles (id, code) VALUES
    (1, 'student'), (2, 'teacher'), (3, 'content_reviewer'), (4, 'admin');

-- =====================================================================
-- Deferred to v0.2+ (designed in docs/01_PRODUCT_DISCOVERY.md §9):
-- institutions, student_profiles, teacher_profiles, groups, group_members,
-- lessons, laboratory_tasks, assignments, subscriptions, payments
-- =====================================================================
