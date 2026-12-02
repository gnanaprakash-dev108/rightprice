-- RightPrice database: the one-time backup of purchase lines deleted for good (GP's decision of 1 Dec 2026, evening: only
-- the bulk series 331 / M33 and the sample series 321 / M70 are kept; every other series' lines are deleted from the
-- database by an admin, rules/purchases.py purge_other_series, never at start). Before anything is deleted, the lines are
-- written into an Excel workbook kept here, for GP to download.
--
-- Applied once, at start, by store.py (see 001_files_moved_in.sql for the @...@ words). The SQL is in data_purchases.py.
CREATE TABLE purge_backup (
    id          @ID@,
    at          TEXT NOT NULL,
    by_whom     TEXT NOT NULL DEFAULT '',
    filename    TEXT NOT NULL,
    rows_kept   BIGINT NOT NULL,        -- the lines written into the workbook (and then deleted)
    summary     TEXT NOT NULL,          -- JSON: what was deleted, per series and per table
    file        @BLOB@ NOT NULL
);
