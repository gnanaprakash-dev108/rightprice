-- RightPrice database: Right cost per person (part H2-H3, GP's decisions of 12 Dec 2026; DB-Calculator, written by
-- data_calculator.py and data_quote_history.py, decided by rules/rightcost.py).
--
-- Each quote line of Right cost (a fabric list row of source "Fabric list") has an owner: the e-mail of the person who added
-- it, lower case, or '' (nobody's: seen only by whoever sees everyone). It is kept on the line's calc_row, and on its quote
-- history row (written by quote_history.keep from the line's owner).
--
-- The lines already there are given their owner once, here (H3): the e-mail of the Uploads batch they came in with (the
-- batch whose summary names their calc_upload, when exactly one batch does), else the e-mail in their quote's added_by,
-- else their calc_upload's uploaded_by when that is an e-mail. Anything that is not an e-mail ("AI assistant",
-- "<name> via Claude", a bare name) leaves the line nobody's. A quote history row takes its line's owner; a row whose
-- line is gone stays nobody's.
--
-- Additive and safe on the live database: two columns added, and only the new columns are filled.
-- Applied once, at start, by store.py (no semicolon or double dash inside a string below: the file is split on them).

ALTER TABLE calc_row ADD COLUMN IF NOT EXISTS owner_email TEXT NOT NULL DEFAULT '';
ALTER TABLE quote_history ADD COLUMN IF NOT EXISTS owner_email TEXT NOT NULL DEFAULT '';
CREATE INDEX IF NOT EXISTS calc_row_owner ON calc_row (owner_email);

-- 1. the Uploads batch the line's upload came in with (its summary's upload_id), when exactly one batch names that upload
UPDATE calc_row r SET owner_email = lower(b.owner_email)
FROM (
    SELECT (substring(summary from '"upload_id": *([0-9]+)'))::bigint AS upload_id, min(owner_email) AS owner_email
    FROM upload_log
    WHERE object = 'Right cost quotes' AND substring(summary from '"upload_id": *([0-9]+)') IS NOT NULL
    GROUP BY 1
    HAVING count(*) = 1
) b
WHERE r.upload_id = b.upload_id AND r.owner_email = ''
  AND lower(b.owner_email) ~ '^[a-z0-9._+-]+@[a-z0-9-]+(\.[a-z0-9-]+)+$';

-- 2. else the e-mail in the line's quote's added_by (its live row)
UPDATE calc_row r SET owner_email = lower(trim(q.added_by))
FROM quote q
WHERE q.legacy_id = r.quote_id AND q.removed_at IS NULL AND r.owner_email = ''
  AND lower(trim(q.added_by)) ~ '^[a-z0-9._+-]+@[a-z0-9-]+(\.[a-z0-9-]+)+$';

-- 3. else its upload's uploaded_by, when that is an e-mail
UPDATE calc_row r SET owner_email = lower(trim(u.uploaded_by))
FROM calc_upload u
WHERE u.id = r.upload_id AND r.owner_email = ''
  AND lower(trim(u.uploaded_by)) ~ '^[a-z0-9._+-]+@[a-z0-9-]+(\.[a-z0-9-]+)+$';

-- each quote history row takes its line's owner (a row whose line is gone stays nobody's)
UPDATE quote_history h SET owner_email = r.owner_email
FROM calc_row r
WHERE r.quote_id = h.quote_id AND h.owner_email = '' AND r.owner_email <> '';
