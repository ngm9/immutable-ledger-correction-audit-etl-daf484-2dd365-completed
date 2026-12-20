-- Deterministic bootstrap for the ClearLedger ledger ETL assessment.
-- Resets and recreates all task objects idempotently.

DROP SCHEMA IF EXISTS ledger CASCADE;
DROP SCHEMA IF EXISTS audit CASCADE;
DROP SCHEMA IF EXISTS reference CASCADE;

CREATE SCHEMA reference;
CREATE SCHEMA ledger;
CREATE SCHEMA audit;

CREATE TABLE reference.account (
    account_id       TEXT PRIMARY KEY,
    legal_name       TEXT NOT NULL,
    currency         TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'active'
);

-- Append-only, transaction-grain ledger fact surface.
-- entry_kind distinguishes original postings from later corrections.
CREATE TABLE ledger.fact_ledger_entry (
    entry_pk         BIGSERIAL PRIMARY KEY,
    source_event_id  TEXT NOT NULL,
    account_id       TEXT NOT NULL REFERENCES reference.account(account_id),
    amount           NUMERIC(18,2) NOT NULL,
    currency         TEXT NOT NULL,
    entry_kind       TEXT NOT NULL DEFAULT 'posting'
                       CHECK (entry_kind IN ('posting', 'reversal', 'restatement')),
    corrects_event_id TEXT,
    posted_at        TIMESTAMPTZ NOT NULL,
    source_file      TEXT NOT NULL,
    load_run_id      BIGINT NOT NULL,
    loaded_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Natural key for idempotency: an event from a given file loads at most once.
CREATE UNIQUE INDEX uq_fact_event_per_file
    ON ledger.fact_ledger_entry (source_file, source_event_id);

CREATE INDEX ix_fact_account ON ledger.fact_ledger_entry (account_id);
CREATE INDEX ix_fact_run ON ledger.fact_ledger_entry (load_run_id);

-- Per-delivery audit trail. One row per load of a source file.
CREATE TABLE audit.load_run (
    load_run_id      BIGSERIAL PRIMARY KEY,
    source_file      TEXT NOT NULL,
    rows_in          INTEGER NOT NULL,
    rows_accepted    INTEGER NOT NULL,
    rows_rejected    INTEGER NOT NULL,
    status           TEXT NOT NULL DEFAULT 'completed'
                       CHECK (status IN ('completed', 'failed')),
    started_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at      TIMESTAMPTZ
);

CREATE INDEX ix_load_run_file ON audit.load_run (source_file);

INSERT INTO reference.account (account_id, legal_name, currency, status) VALUES
    ('ACC-1001', 'Rivertown Community Bank', 'USD', 'active'),
    ('ACC-1002', 'Compañía Peñaranda S.A.', 'USD', 'active'),
    ('ACC-1003', 'O''Hara Lending Group', 'USD', 'active'),
    ('ACC-1004', 'Meridian Fintech LLC', 'USD', 'active'),
    ('ACC-1005', 'Blacklight Logistics Ltd', 'USD', 'suspended');
