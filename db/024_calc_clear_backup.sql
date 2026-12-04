-- RightPrice database: part F2, the backup of an upload cleared (the security review of 3 Dec 2026). Clear removes an
-- upload's rows for good (the fabric list's rows too), and the first start files the whole pre-F2 live list under uploads;
-- so before anything is removed, the rows (every column of quote, calc_row and calc_upload, the upload's file apart) are
-- written into a .zip of CSV files kept here, in the same transaction, for an admin to download (as purge_backup does for
-- the purchase lines deleted).
--
-- Applied once, at start, by store.py. The SQL is in data_calculator.py. Every statement only adds.
CREATE TABLE IF NOT EXISTS calc_clear_backup (
    id          @ID@,
    at          TEXT NOT NULL,
    by_whom     TEXT NOT NULL DEFAULT '',
    filename    TEXT NOT NULL,
    uploads     TEXT NOT NULL,          -- JSON: the uploads cleared (id, label, file name, rows)
    rows_kept   BIGINT NOT NULL,        -- the fabric-list rows written into the backup (and then removed)
    file        @BLOB@ NOT NULL
);
