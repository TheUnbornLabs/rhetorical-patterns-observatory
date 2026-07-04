-- Rhetorical Patterns Observatory — initial schema (migration 001)
-- SQLite. Plain SQL, applied in filename order by analysis/storage.py.
--
-- Data-minimization note: we store ONLY text, timestamp, source, parent
-- linkage, and a salted-hash of the author (for dedup). No usernames, IDs,
-- profile links, flair, or avatars are ever stored. Hashed authors are
-- pseudonymized personal data and are purged with the raw text at 180 days.

-- ---------------------------------------------------------------------------
-- items: one row per unit of analysis (submission, comment, reply, headline)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS items (
    id            TEXT PRIMARY KEY,       -- content-hash (sha256 of normalized text + source)
    source        TEXT NOT NULL,          -- 'reddit' | 'rss' | 'youtube'
    source_detail TEXT NOT NULL,          -- subreddit name / feed name / channel
    item_type     TEXT NOT NULL,          -- 'submission' | 'comment' | 'reply' | 'headline'
    text          TEXT NOT NULL,          -- raw text (git-ignored db only; purged at 180d)
    created_utc   INTEGER NOT NULL,       -- source timestamp (unix seconds)
    parent_id     TEXT,                   -- FK -> items.id; NULL for top-level items
    author_hash   TEXT,                   -- salted sha256 for dedup only; nullable
    lang          TEXT,                   -- detected language code ('en', or other)
    window_label  TEXT,                   -- time-window this item was retrieved in
    collected_at  INTEGER NOT NULL,       -- ingestion timestamp (unix seconds)
    FOREIGN KEY (parent_id) REFERENCES items(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_items_source      ON items(source, source_detail);
CREATE INDEX IF NOT EXISTS idx_items_created      ON items(created_utc);
CREATE INDEX IF NOT EXISTS idx_items_parent       ON items(parent_id);
CREATE INDEX IF NOT EXISTS idx_items_lang         ON items(lang);

-- ---------------------------------------------------------------------------
-- features: Layer-1 deterministic linguistic features (one row per item)
-- Descriptive + triage only. Does NOT classify the five patterns.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS features (
    item_id              TEXT PRIMARY KEY,
    token_count          INTEGER NOT NULL,
    hedging_density      REAL NOT NULL,   -- hedge tokens / tokens
    first_person_ratio   REAL NOT NULL,   -- 1st-person pronouns / pronouns
    second_person_ratio  REAL NOT NULL,   -- 2nd-person pronouns / pronouns
    third_person_ratio   REAL NOT NULL,   -- 3rd-person pronouns / pronouns
    second_person_density REAL NOT NULL,  -- 2nd-person pronouns / tokens
    emotion_density      REAL NOT NULL,   -- NRC emotion-lexicon hits / tokens
    negemo_density       REAL NOT NULL,   -- NRC negative-affect hits / tokens
    question_ratio       REAL NOT NULL,   -- question sentences / sentences
    imperative_ratio     REAL NOT NULL,   -- imperative sentences / sentences
    triage_score         REAL NOT NULL,   -- composite priority for Layer-2 (0..1)
    computed_at          INTEGER NOT NULL,
    FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------------
-- annotations: Layer-2 LLM annotations against the rubric.
-- Reproducibility contract: model_id AND rubric_version are NOT NULL.
-- The schema test asserts any insert missing either is rejected.
-- Cache key = (item_id, rubric_version, model_id).
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS annotations (
    item_id         TEXT NOT NULL,
    rubric_version  TEXT NOT NULL,        -- e.g. '0.1.0' (from rubric.json)
    model_id        TEXT NOT NULL,        -- e.g. 'claude-sonnet-5'

    -- Per-pattern verdicts (0/1) + one-line justification + confidence (0..1)
    p_misrepresentation      INTEGER NOT NULL CHECK (p_misrepresentation IN (0,1)),
    p_misrepresentation_just TEXT,
    p_misrepresentation_conf REAL,

    p_fear_obligation        INTEGER NOT NULL CHECK (p_fear_obligation IN (0,1)),
    p_fear_obligation_just   TEXT,
    p_fear_obligation_conf   REAL,

    p_concern_troll          INTEGER NOT NULL CHECK (p_concern_troll IN (0,1)),
    p_concern_troll_just     TEXT,
    p_concern_troll_conf     REAL,

    p_identity_dismissal     INTEGER NOT NULL CHECK (p_identity_dismissal IN (0,1)),
    p_identity_dismissal_just TEXT,
    p_identity_dismissal_conf REAL,

    p_statistical_distortion INTEGER NOT NULL CHECK (p_statistical_distortion IN (0,1)),
    p_statistical_distortion_just TEXT,
    p_statistical_distortion_conf REAL,

    -- Stance is itself a classification (see rubric.json stance definitions).
    stance          TEXT NOT NULL,        -- 'supportive' | 'critical' | 'mixed' | 'offtopic'
    stance_just     TEXT,
    stance_conf     REAL,
    -- target disentangles antinatalism vs. childfree-choice (rubric v0.2.0),
    -- so a critical stance toward antinatalist philosophy is not misread as
    -- hostility to childfree people. 'na' for offtopic/untargeted items.
    stance_target   TEXT,                 -- 'antinatalism' | 'childfree_choice' | 'both' | 'na'

    annotated_at    INTEGER NOT NULL,
    PRIMARY KEY (item_id, rubric_version, model_id),
    FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_annot_stance ON annotations(stance);

-- ---------------------------------------------------------------------------
-- aggregates: computed published numbers (audit trail of what the site shows).
-- The site itself is fed by findings.json; this table records the same
-- numbers with their generation metadata for reproducibility.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS aggregates (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    metric         TEXT NOT NULL,         -- e.g. 'pattern_freq_by_stance'
    dimension      TEXT,                  -- e.g. 'supportive/fear_obligation'
    n              INTEGER NOT NULL,
    k              INTEGER,               -- count of positives (for proportions)
    value          REAL,                  -- proportion or statistic
    ci_low         REAL,                  -- Wilson CI lower
    ci_high        REAL,                  -- Wilson CI upper
    rubric_version TEXT,
    model_id       TEXT,
    generated_at   INTEGER NOT NULL
);

-- ---------------------------------------------------------------------------
-- coverage_log: what was actually retrieved per collection window. Central to
-- the honesty requirement — every published number cites a documented sample.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS coverage_log (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    source         TEXT NOT NULL,
    source_detail  TEXT NOT NULL,
    window_label   TEXT NOT NULL,
    window_start   INTEGER,
    window_end     INTEGER,
    requested      INTEGER,               -- items the listing/search offered
    retrieved      INTEGER,               -- items actually stored
    skipped_lang   INTEGER DEFAULT 0,     -- non-English items skipped
    skipped_dup    INTEGER DEFAULT 0,     -- duplicates skipped
    note           TEXT,
    logged_at      INTEGER NOT NULL
);

-- schema_version bookkeeping
CREATE TABLE IF NOT EXISTS schema_migrations (
    version    TEXT PRIMARY KEY,
    applied_at INTEGER NOT NULL
);
