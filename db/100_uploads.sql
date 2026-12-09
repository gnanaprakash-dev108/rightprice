-- RightPrice database: the Uploads page's log (IA v3 part H, 9 Dec 2026; DB-Uploads, written by data_uploads.py, decided by
-- rules/uploads.py and rules/quote_job.py).
--
-- One row (a batch, shown U-0001 on) for every file brought in from this release on, from every place that takes one, on the
-- screens and through the Claude connector: Right cost quotes, Fabric list, Cost template, Purchase file, Fab library, Mill
-- cost sheet, Yarn prices (Bring in prices), Blend yarn template, Freight charges, Exchange rates. A quote file is held here
-- (file) while it is costed line by line in the background and waits for Import (30 days at most: then Expired, the file
-- let go); nothing of it is kept anywhere else until Import. A purchase file and a Fab library list are read by their own
-- jobs: their row names that job's upload (ref_kind, ref_id), and its status and counts are read from there.
--
-- Idempotent (IF NOT EXISTS) and safe on the live database: new tables only, nothing existing is changed.
-- Applied once, at start, by store.py (see 001_files_moved_in.sql for the @...@ words).

CREATE TABLE IF NOT EXISTS upload_log (
    id            @ID@,                         -- the batch: U-0001 on
    object        TEXT NOT NULL,                -- what was brought in (rules/uploads.py OBJECTS)
    filename      TEXT NOT NULL DEFAULT '',     -- the file's name (a web page or price service: its address)
    status        TEXT NOT NULL DEFAULT 'queued',
    uploaded_by   TEXT NOT NULL DEFAULT '',     -- who, as the change record writes it ("AI assistant", "<name> via Claude", an e-mail)
    owner_email   TEXT NOT NULL DEFAULT '',     -- whose upload it is (shown to them and to admins); '' = the fixed key's: admins only
    uploaded_at   TEXT NOT NULL,                -- Imported On (UTC, ISO)
    started_at    TEXT,
    completed_at  TEXT,                         -- Completed On: when the last line was done (UTC, ISO)
    alive_at      TEXT,                         -- a quote job's last sign of life (a job stopped by a restart is told apart by it)
    runner        TEXT,                         -- the machine and process costing it
    step          TEXT NOT NULL DEFAULT '',
    lines_total   BIGINT,                       -- Records Processed: done | total (null: not known yet)
    lines_done    BIGINT NOT NULL DEFAULT 0,
    failed        BIGINT,                       -- Summary: failed | passed
    passed        BIGINT,
    error         TEXT,                         -- Validation Failed: why the file could not be taken
    summary       TEXT NOT NULL DEFAULT '{}',   -- JSON: the counts by status, the importable rows, what Import added, the reading's words
    ref_kind      TEXT,                         -- purchase | library: the job's own upload that reads it
    ref_id        BIGINT,
    file          @BLOB@,                       -- a quote file held until Import (let go at Import, Discard or Expired)
    sha256        TEXT,
    payload       TEXT NOT NULL DEFAULT '{}',   -- JSON: a quote file's terms, mill, plant and column mapping, as Check the file sent them
    held_until    TEXT,                         -- a quote batch ready to import: Expired after this (UTC, ISO)
    imported_at   TEXT,
    imported_by   TEXT,
    CONSTRAINT upload_log_status_ok CHECK (status IN ('queued', 'working', 'ready', 'completed', 'failed', 'expired', 'discarded'))
);
CREATE INDEX IF NOT EXISTS upload_log_owner ON upload_log (owner_email);
CREATE INDEX IF NOT EXISTS upload_log_waiting ON upload_log (status);
CREATE INDEX IF NOT EXISTS upload_log_ref ON upload_log (ref_kind, ref_id);

-- a batch's lines: a quote file's every line as the job costs it; another object's lines that were refused, with why
CREATE TABLE IF NOT EXISTS upload_log_line (
    log_id        BIGINT NOT NULL REFERENCES upload_log(id) ON DELETE CASCADE,
    n             INTEGER NOT NULL,             -- its place in the file (1 on)
    line          INTEGER,                      -- its row in the workbook, as the file shows it
    fabric        TEXT NOT NULL DEFAULT '',
    should        @REAL@,                       -- Should-cost Rs/m, as today's check costs it
    status        TEXT NOT NULL DEFAULT 'waiting',   -- waiting | costed | not_costed | left_out | already
    why           TEXT NOT NULL DEFAULT '',
    seen_key      TEXT,                         -- the line's key (SHA-256 of what makes two lines the same): a restart tells a
                                                -- repeat of an earlier line without checking that line again
    PRIMARY KEY (log_id, n),
    CONSTRAINT upload_log_line_status_ok CHECK (status IN ('waiting', 'costed', 'not_costed', 'left_out', 'already'))
);
