-- RightPrice database: Bulk upload's failed rows (improvement round, 10 Dec 2026; DB-Uploads, written by data_uploads.py, decided
-- by rules/quote_job.py). When a quote batch has been costed line by line, the lines that failed (not costed, left out) are
-- kept as a small Excel file in the file's own layout with a Reason column, so the buyer can download them, fix them and
-- upload them again. Kept after Import (the held file itself is let go then, as before); let go at Discard and Expired.
--
-- Idempotent and safe on the live database: one column added, nothing existing is changed.

ALTER TABLE upload_log ADD COLUMN IF NOT EXISTS failed_file @BLOB@;
