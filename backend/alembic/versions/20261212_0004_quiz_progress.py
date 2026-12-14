"""Quiz, progress and content feedback tables (SRS §3.7, PRD E6/E7, US-810).

DDL copied from docs/architecture/database_schema.sql ("Quiz", "Progress", content_feedback).

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-12
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UPGRADE_SQL = r"""
CREATE TYPE question_type  AS ENUM ('single', 'multi', 'find_in_3d', 'match');
CREATE TYPE attempt_status AS ENUM ('in_progress', 'submitted', 'expired');
CREATE TYPE feedback_status AS ENUM ('open', 'resolved', 'rejected');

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
    PRIMARY KEY (attempt_id, question_id),
    CONSTRAINT ux_attempt_position UNIQUE (attempt_id, position)
);
CREATE INDEX ix_attempt_questions_question ON attempt_questions (question_id);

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
"""

TABLES = (
    "content_feedback",
    "study_time_daily",
    "student_progress",
    "attempt_questions",
    "quiz_attempts",
    "quiz_questions",
    "answers",
    "questions",
    "quizzes",
)
TYPES = ("feedback_status", "attempt_status", "question_type")


def _statements(sql: str) -> list[str]:
    """Split on statement-ending semicolons; asyncpg prepares one statement at a time."""
    body = "\n".join(line.split("--", 1)[0] for line in sql.splitlines())
    return [stmt.strip() for stmt in body.split(";") if stmt.strip()]


def upgrade() -> None:
    for statement in _statements(UPGRADE_SQL):
        op.execute(statement)


def downgrade() -> None:
    for table in TABLES:
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
    for type_name in TYPES:
        op.execute(f"DROP TYPE IF EXISTS {type_name}")
