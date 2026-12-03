-- RightPrice database, part F0 (3 Dec 2026): one record of every admin change, the feature switches, and the error log.
--
-- Applied once, at start, by store.py (see 001_files_moved_in.sql for the @...@ words; no percent sign in these files:
-- the statements go through psycopg, which reads one as a placeholder). Read and written by
-- data_foundation.py; the rules are in foundation/ (audit.py, flags.py, errors.py). Times are kept as text in ISO form,
-- as in the other tables.

-- 1. audit_log (made by db/003 for users and roles) becomes the one record of every admin change: what kind of thing
-- changed (entity), which one (entity_id), and what it was and became (before/after, JSON). The users' and roles' own
-- rows keep their columns (who, at, action, subject, detail) and are given their entity here.
ALTER TABLE audit_log ADD COLUMN IF NOT EXISTS entity TEXT NOT NULL DEFAULT '';
ALTER TABLE audit_log ADD COLUMN IF NOT EXISTS entity_id TEXT NOT NULL DEFAULT '';
ALTER TABLE audit_log ADD COLUMN IF NOT EXISTS before TEXT;
ALTER TABLE audit_log ADD COLUMN IF NOT EXISTS after TEXT;
UPDATE audit_log SET entity = CASE WHEN left(action, 10) = 'permission' THEN 'role' ELSE 'user' END, entity_id = subject WHERE entity = '';
CREATE INDEX IF NOT EXISTS audit_log_entity ON audit_log (entity, entity_id, id);

-- 2. feature switches: a new part can be put on the live site switched off, and switched on (or off again) by an admin
-- without a deploy. A switch with no row here is at its default, which is in the code (foundation/flags.py FLAGS).
CREATE TABLE IF NOT EXISTS feature_flag (
    name        TEXT PRIMARY KEY,
    enabled     BOOLEAN NOT NULL,
    changed_at  TEXT NOT NULL,
    changed_by  TEXT NOT NULL DEFAULT '',
    note        TEXT NOT NULL DEFAULT ''
);
-- a counter that moves on every switch change (data_foundation.py), as every other kind's does: the AI assistant's checks
-- see a change of a switch as a write
INSERT INTO store_state (kind, version) VALUES ('flags', 0) ON CONFLICT (kind) DO NOTHING;

-- 3. the error log: a server error (500 and above) or a background job that failed, so it is seen without the Azure
-- portal (Settings and account > Error log; the AI assistant's recent_errors). No request body, no figures, no personal
-- data beyond the signed-in address. Kept 90 days and at most 50,000 rows (foundation/errors.py trims it).
CREATE TABLE IF NOT EXISTS error_log (
    id          @ID@,
    at          TEXT NOT NULL,
    request_id  TEXT NOT NULL DEFAULT '',
    source      TEXT NOT NULL DEFAULT 'request',   -- request | background: <job>
    method      TEXT NOT NULL DEFAULT '',
    path        TEXT NOT NULL DEFAULT '',          -- the address, without its query
    status      INTEGER,
    error_type  TEXT NOT NULL DEFAULT '',
    message     TEXT NOT NULL DEFAULT '',          -- at most 500 characters
    trace       TEXT NOT NULL DEFAULT '',          -- the last frames, at most 2,000 characters
    who         TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS error_log_at ON error_log (at);
