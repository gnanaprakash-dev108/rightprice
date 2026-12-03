-- RightPrice database, part F0 (3 Dec 2026): the rules the code already keeps, written into the database, so a bug or a
-- hand-made change can never store what the pages would misread; and the indexes the purchase-line and costing queries
-- lean on as the history grows (ten years: about a million purchase lines; docs/adr/0011-ten-year-readiness.md).
--
-- Applied once, at start, by store.py (see 001_files_moved_in.sql for the @...@ words). Safe on the live database:
-- * Every constraint is added NOT VALID: PostgreSQL then checks every row written from now on, without reading the rows
--   already there (a brief lock, no table scan), so this file cannot fail on existing data. The rows already there are
--   checked afterwards, in the background, by foundation/integrity.py (VALIDATE CONSTRAINT: reads and writes go on
--   meanwhile); a row that breaks a rule is reported (Settings and account > Database health, /api/health/deep), never
--   changed. On a copy of the seed database every one of them validated (docs/blocks/DB-Platform.md).
-- * Each statement drops the constraint of the same name first (IF EXISTS), so running it twice changes nothing.
-- * Only rules the code keeps everywhere it writes: a status from its own list, a 0/1 switch, a reference to a row that
--   exists. No rule on prices or quantities (SAP sends returns as negative quantities) or on free text.
-- * Unique rules are not here (a unique index cannot be added NOT VALID): foundation/integrity.py adds them in the
--   background, CONCURRENTLY, and reports rather than fails where the data already breaks one.
-- Every name starts with f0_ so that foundation/integrity.py finds them.

-- references to rows that exist (nothing in the code deletes an upload, a library upload or a forecast reading)
ALTER TABLE purchase_line DROP CONSTRAINT IF EXISTS f0_purchase_line_state_upload,
    ADD CONSTRAINT f0_purchase_line_state_upload FOREIGN KEY (state_upload_id) REFERENCES upload(id) NOT VALID;
ALTER TABLE fab_group DROP CONSTRAINT IF EXISTS f0_fab_group_upload,
    ADD CONSTRAINT f0_fab_group_upload FOREIGN KEY (upload_id) REFERENCES upload(id) NOT VALID;
ALTER TABLE fabric_regroup DROP CONSTRAINT IF EXISTS f0_fabric_regroup_upload,
    ADD CONSTRAINT f0_fabric_regroup_upload FOREIGN KEY (upload_id) REFERENCES upload(id) NOT VALID;
ALTER TABLE fab_group_change DROP CONSTRAINT IF EXISTS f0_fab_group_change_upload,
    ADD CONSTRAINT f0_fab_group_change_upload FOREIGN KEY (upload_id) REFERENCES upload(id) NOT VALID;
ALTER TABLE fab_code DROP CONSTRAINT IF EXISTS f0_fab_code_upload,
    ADD CONSTRAINT f0_fab_code_upload FOREIGN KEY (upload_id) REFERENCES fab_library_upload(id) NOT VALID;
ALTER TABLE fab_code DROP CONSTRAINT IF EXISTS f0_fab_code_first_upload,
    ADD CONSTRAINT f0_fab_code_first_upload FOREIGN KEY (first_upload_id) REFERENCES fab_library_upload(id) NOT VALID;
ALTER TABLE fab_code DROP CONSTRAINT IF EXISTS f0_fab_code_seen_upload,
    ADD CONSTRAINT f0_fab_code_seen_upload FOREIGN KEY (seen_upload_id) REFERENCES fab_library_upload(id) NOT VALID;
ALTER TABLE fab_code_change DROP CONSTRAINT IF EXISTS f0_fab_code_change_upload,
    ADD CONSTRAINT f0_fab_code_change_upload FOREIGN KEY (upload_id) REFERENCES fab_library_upload(id) NOT VALID;
ALTER TABLE yarn_point DROP CONSTRAINT IF EXISTS f0_yarn_point_fetch,
    ADD CONSTRAINT f0_yarn_point_fetch FOREIGN KEY (fetch_id) REFERENCES yarn_fetch(id) NOT VALID;

-- a status or a switch from the code's own list
ALTER TABLE upload DROP CONSTRAINT IF EXISTS f0_upload_status,
    ADD CONSTRAINT f0_upload_status CHECK (status IN ('queued', 'working', 'done', 'failed')) NOT VALID;
ALTER TABLE fab_library_upload DROP CONSTRAINT IF EXISTS f0_fab_library_upload_status,
    ADD CONSTRAINT f0_fab_library_upload_status CHECK (status IN ('queued', 'working', 'done', 'failed')) NOT VALID;
ALTER TABLE line_disagreement DROP CONSTRAINT IF EXISTS f0_line_disagreement_settled_as,
    ADD CONSTRAINT f0_line_disagreement_settled_as CHECK (settled_as IS NULL OR settled_as IN ('file', 'kept')) NOT VALID;
ALTER TABLE order_type DROP CONSTRAINT IF EXISTS f0_order_type_category,
    ADD CONSTRAINT f0_order_type_category CHECK (category IN ('Bulk', 'Letter of intent', 'Sampling', 'Stock transfer', 'Return', 'Other')) NOT VALID;
ALTER TABLE app_user DROP CONSTRAINT IF EXISTS f0_app_user_active,
    ADD CONSTRAINT f0_app_user_active CHECK (active IN (0, 1)) NOT VALID;
ALTER TABLE role_permission DROP CONSTRAINT IF EXISTS f0_role_permission_allowed,
    ADD CONSTRAINT f0_role_permission_allowed CHECK (allowed IN (0, 1)) NOT VALID;

-- figures the pages read as positive, and the dates they compare as text (YYYY-MM-DD sorts as a date only in that form)
ALTER TABLE fx_rate DROP CONSTRAINT IF EXISTS f0_fx_rate_positive,
    ADD CONSTRAINT f0_fx_rate_positive CHECK (rate > 0) NOT VALID;
ALTER TABLE fx_rate DROP CONSTRAINT IF EXISTS f0_fx_rate_month,
    ADD CONSTRAINT f0_fx_rate_month CHECK (month ~ '^[0-9]{4}-[0-9]{2}-01$') NOT VALID;
ALTER TABLE yarn_rate_dated DROP CONSTRAINT IF EXISTS f0_yarn_rate_dated_positive,
    ADD CONSTRAINT f0_yarn_rate_dated_positive CHECK (rate > 0) NOT VALID;
ALTER TABLE yarn_rate_dated DROP CONSTRAINT IF EXISTS f0_yarn_rate_dated_month,
    ADD CONSTRAINT f0_yarn_rate_dated_month CHECK (valid_from ~ '^[0-9]{4}-[0-9]{2}-01$') NOT VALID;
ALTER TABLE freight_rate DROP CONSTRAINT IF EXISTS f0_freight_rate_not_negative,
    ADD CONSTRAINT f0_freight_rate_not_negative CHECK (rs_per_kg >= 0) NOT VALID;
ALTER TABLE purchase_line DROP CONSTRAINT IF EXISTS f0_purchase_line_doc_date,
    ADD CONSTRAINT f0_purchase_line_doc_date CHECK (doc_date IS NULL OR doc_date ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$') NOT VALID;
ALTER TABLE fab_group DROP CONSTRAINT IF EXISTS f0_fab_group_construction,
    ADD CONSTRAINT f0_fab_group_construction CHECK (epi > 0 AND ppi > 0 AND width_in > 0) NOT VALID;

-- indexes (each small; the largest, on purchase_line, takes about a second on 114,350 lines)
-- Purchase lines' page: newest first, ties in the page's own order (an OFFSET deep in the list no longer sorts each tie)
CREATE INDEX IF NOT EXISTS f0_purchase_line_listing ON purchase_line (doc_date DESC, po_number DESC, item);
-- prices held to check in SAP: few lines, read on every count of what counts
CREATE INDEX IF NOT EXISTS f0_purchase_line_held ON purchase_line (id) WHERE price_check IS NOT NULL;
-- lines a newer file removed: counted on Purchase files and in the price popup; also the reference to upload
CREATE INDEX IF NOT EXISTS f0_purchase_line_removed ON purchase_line (removed_upload_id) WHERE removed_upload_id IS NOT NULL;
-- a fabric's own regroupings (Fab library, a code's page)
CREATE INDEX IF NOT EXISTS f0_fabric_regroup_fabric ON fabric_regroup (fabric_id);
-- the same file uploaded twice is found by its SHA-256
CREATE INDEX IF NOT EXISTS f0_upload_sha256 ON upload (sha256);
-- the forecast's readings
CREATE INDEX IF NOT EXISTS f0_yarn_point_fetch ON yarn_point (fetch_id) WHERE fetch_id IS NOT NULL;
