-- RightPrice database: "Understood as" on each Bulk upload line (GP's answer Q14 of 15 Dec 2026, I3; DB-Uploads, written by
-- data_uploads.py and decided by rules/quote_job.py).
--
-- What RightPrice understood a quote line as: each side's yarn lines (the one count reader, counts.py), the width in inches,
-- the weave, finish, pattern and route as mapped, and what was assumed (the remarks). A JSON text, '' for a line from before.
--
-- Additive and safe on the live database: one column added, nothing else changed.
-- Applied once, at start, by store.py (no semicolon or double dash inside a string below: the file is split on them).

ALTER TABLE upload_log_line ADD COLUMN IF NOT EXISTS understood TEXT NOT NULL DEFAULT '';
