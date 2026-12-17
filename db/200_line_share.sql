-- RightPrice database: Right cost lines shared to look at (GP, 17 Dec 2026; DB-Calculator, written by data_line_share.py and
-- decided by rules/line_share.py).
--
-- An Admin may share chosen Right cost lines (a fabric list row, by its quote id, calc_row.quote_id) with any person on
-- Users and roles (their e-mail, lower case), to look at only: the person then sees the line beside their own, marked
-- "Shared by <the Admin>", and may not change it. One row a line and person. Delete forever of the line or of the person
-- takes its rows.
--
-- Additive and safe on the live database: one new table, nothing else changed.
-- Applied once, at start, by store.py (no semicolon or double dash inside a string below: the file is split on them).

CREATE TABLE IF NOT EXISTS line_share (
    line_id     TEXT NOT NULL,
    email       TEXT NOT NULL,
    shared_by   TEXT NOT NULL DEFAULT '',
    shared_at   TEXT NOT NULL,
    PRIMARY KEY (line_id, email)
);
CREATE INDEX IF NOT EXISTS line_share_email ON line_share (email);
