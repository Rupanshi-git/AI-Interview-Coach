-- Phase 5 personal history schema: compatible with SQLite and PostgreSQL.
-- Counts and aggregate scores are derived from question rows to avoid drift.
CREATE TABLE IF NOT EXISTS coach_interviews (
    interview_id TEXT PRIMARY KEY,
    completed_at TEXT NOT NULL,
    role TEXT NOT NULL,
    difficulty TEXT NOT NULL CHECK (difficulty IN ('Easy','Medium','Hard')),
    interview_type TEXT NOT NULL CHECK (interview_type IN ('Technical','HR','Behavioral','Mixed')),
    engine TEXT NOT NULL,
    question_engine TEXT NOT NULL,
    scoring_version TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS coach_answer_metrics (
    interview_id TEXT NOT NULL REFERENCES coach_interviews(interview_id) ON DELETE CASCADE,
    number INTEGER NOT NULL CHECK (number > 0),
    topic TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('Technical','HR','Behavioral')),
    concept_coverage INTEGER CHECK (concept_coverage BETWEEN 0 AND 100),
    relevance INTEGER CHECK (relevance BETWEEN 0 AND 100),
    specificity INTEGER CHECK (specificity BETWEEN 0 AND 100),
    structure INTEGER CHECK (structure BETWEEN 0 AND 100),
    CHECK (
        (concept_coverage IS NULL AND relevance IS NULL AND specificity IS NULL AND structure IS NULL)
        OR
        (concept_coverage IS NOT NULL AND relevance IS NOT NULL AND specificity IS NOT NULL AND structure IS NOT NULL)
    ),
    PRIMARY KEY (interview_id, number)
);
CREATE INDEX IF NOT EXISTS coach_history_completed_idx ON coach_interviews(completed_at);
