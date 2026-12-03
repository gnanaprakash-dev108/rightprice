-- RightPrice database: blend yarn prices (3 Dec 2026, blends part; rules/blend_rates.py, blends.py).
--
-- A blend's fibre yarns (polyester, viscose, linen, elastane, wool ...) are rows of the rate master's Yarn_Rates, saved as
-- every rate is: a new rate version, the one before kept as it was (rate_version). What this file adds is the record of each
-- blend yarn price change made from Prices > Blend yarns, typed or uploaded in the Excel template: who, when, the file, every
-- row taken (yarn, old and new rate, the source given) and every row turned down with its row number and why. A rate's Basis
-- names its entry, so a figure can be traced back to the person and the document it came from.
--
-- Idempotent (IF NOT EXISTS) and safe on the live database: a new table only, nothing existing is changed.
-- Applied once, at start, by store.py (see 001_files_moved_in.sql for the @...@ words).

CREATE TABLE IF NOT EXISTS blend_yarn_entry (
    id            @ID@,
    how           TEXT NOT NULL,              -- typed | template | assistant
    filename      TEXT NOT NULL DEFAULT '',   -- the template's file name, for an upload
    rows_taken    TEXT NOT NULL DEFAULT '[]', -- JSON: [{row, yarn, family, count, old, new, date, source}]
    rows_refused  TEXT NOT NULL DEFAULT '[]', -- JSON: [{row, why}]
    rate_version  BIGINT,                     -- the rate master version the change was saved as (none when nothing was taken)
    entered_by    TEXT NOT NULL DEFAULT '',
    entered_at    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS blend_yarn_entry_at ON blend_yarn_entry (entered_at);
