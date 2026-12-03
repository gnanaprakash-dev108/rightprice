-- RightPrice database: part F2, the Calculator (GP's decisions of 3 Dec 2026). Right cost is the bulk-upload calculator: a
-- mill's quote or item sheet is checked, then kept on the server until an admin clears it; each row is costed by the brain.
-- The Negotiation desk keeps one row per Items group (F0001 ...) and mill, for good, with every change; an agreed one moves
-- to Plan purchases (one row per fabric code and mill).
--
-- The rows of an upload are the fabric list's rows (the quote table, as before, so every page that reads the list reads
-- them); calc_row says which upload each came in with and its Items group. Rows of the fabric list from before F2 are given
-- an upload at the first start (rules/calculator.py migrate(): one for each file they came in with), once.
--
-- Applied once, at start, by store.py (see 001_files_moved_in.sql for the @...@ words). The SQL is in data_calculator.py.
-- Every statement only adds: nothing of the live database is changed or removed.

-- the version counter (store.KINDS 'desk'): the Negotiation desk and Plan purchases; writers of it wait for each other
INSERT INTO store_state (kind, version) VALUES ('desk', 0) ON CONFLICT (kind) DO NOTHING;

-- an upload: the file as it came (kept in the database, for the download), the terms its prices are on
CREATE TABLE IF NOT EXISTS calc_upload (
    id                @ID@,
    label             TEXT NOT NULL UNIQUE,     -- what its rows carry in the fabric list's Upload column ('quotes.xlsx · 03 Dec 10:12:01')
    filename          TEXT NOT NULL,
    kind              TEXT NOT NULL,            -- mill sheet | RightPrice template | Create cost | fabric list before F2
    mill              TEXT NOT NULL DEFAULT '', -- the mill the prices are from, where the sheet does not name one on a row
    plant             TEXT NOT NULL DEFAULT '', -- the receiving plant (its freight lane), where the sheet does not say
    freight_included  INTEGER NOT NULL DEFAULT 1,   -- GP: quotes are delivered prices, freight in ...
    gst_included      INTEGER NOT NULL DEFAULT 0,   -- ... and GST out; ticked otherwise on the upload
    gst_pct           @REAL@ NOT NULL DEFAULT 5,
    file              @BLOB@,                   -- the workbook as it was uploaded (none for the rows moved in or added one at a time)
    sha256            TEXT,
    rows_total        INTEGER NOT NULL DEFAULT 0,
    rows_kept         INTEGER NOT NULL DEFAULT 0,
    uploaded_by       TEXT NOT NULL DEFAULT '',
    uploaded_at       TEXT NOT NULL
);

-- each row's upload and Items group (the row itself is the fabric list's quote row with that Id)
CREATE TABLE IF NOT EXISTS calc_row (
    quote_id    TEXT PRIMARY KEY,               -- quote.legacy_id
    upload_id   BIGINT NOT NULL REFERENCES calc_upload(id) ON DELETE CASCADE,
    items_group TEXT,                           -- the Fab group code (F0001 ...): the brain's grouping
    group_how   TEXT NOT NULL DEFAULT '',       -- how it was placed in it, in words
    plant       TEXT NOT NULL DEFAULT ''        -- the row's own receiving plant, where the sheet gives one
);
CREATE INDEX IF NOT EXISTS calc_row_upload ON calc_row (upload_id);

-- the Negotiation desk: one row per Items group and mill, kept for good (Clear never removes it)
CREATE TABLE IF NOT EXISTS nego_desk (
    id            @ID@,
    items_group   TEXT NOT NULL,
    mill_key      TEXT NOT NULL,                -- the mill, one however written (rules/mills.mill_key)
    mill          TEXT NOT NULL,                -- as it is shown
    step          TEXT NOT NULL DEFAULT 'Sourcing leads',   -- Sourcing leads | Negotiate | Confirm
    status        TEXT NOT NULL DEFAULT 'Open',              -- Open | Negotiation completed | Agreed (an admin's)
    remarks       TEXT NOT NULL DEFAULT '',
    facts         TEXT NOT NULL DEFAULT '{}',   -- JSON: the latest figures the uploads gave (codes, quote, should-cost, freight, metres)
    agreed_price  @REAL@,
    created_at    TEXT NOT NULL,
    created_by    TEXT NOT NULL DEFAULT '',
    updated_at    TEXT NOT NULL,
    updated_by    TEXT NOT NULL DEFAULT '',
    UNIQUE (items_group, mill_key)
);

-- every change on the desk: who, when, what, from and to
CREATE TABLE IF NOT EXISTS nego_desk_change (
    id        @ID@,
    desk_id   BIGINT NOT NULL REFERENCES nego_desk(id),
    at        TEXT NOT NULL,
    by_whom   TEXT NOT NULL DEFAULT '',
    what      TEXT NOT NULL,                    -- step | status | remarks | added | figures | moved from the tracker
    old       TEXT NOT NULL DEFAULT '',
    new       TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS nego_desk_change_desk ON nego_desk_change (desk_id);

-- Plan purchases (under Purchases): what was agreed, one row per fabric code and mill
CREATE TABLE IF NOT EXISTS plan_purchase (
    id           @ID@,
    fabric_code  TEXT NOT NULL,
    mill_key     TEXT NOT NULL,
    mill         TEXT NOT NULL,
    items_group  TEXT NOT NULL DEFAULT '',
    price        @REAL@,                        -- the agreed price, Rs a metre, delivered ex-GST
    metres       @REAL@,
    desk_id      BIGINT REFERENCES nego_desk(id),
    added_at     TEXT NOT NULL,
    added_by     TEXT NOT NULL DEFAULT '',
    updated_at   TEXT NOT NULL,
    updated_by   TEXT NOT NULL DEFAULT '',
    UNIQUE (fabric_code, mill_key)
);
CREATE TABLE IF NOT EXISTS plan_purchase_change (
    id        @ID@,
    plan_id   BIGINT NOT NULL REFERENCES plan_purchase(id),
    at        TEXT NOT NULL,
    by_whom   TEXT NOT NULL DEFAULT '',
    what      TEXT NOT NULL,
    old       TEXT NOT NULL DEFAULT '',
    new       TEXT NOT NULL DEFAULT ''
);

-- each mill's column mapping: a sheet in neither layout is read through it, chosen once on an upload, remembered per mill
CREATE TABLE IF NOT EXISTS calc_mapping (
    mill_key  TEXT PRIMARY KEY,
    mill      TEXT NOT NULL,
    mapping   TEXT NOT NULL,                     -- JSON: {field of a mill sheet: the sheet's heading, or {"value": "YD"}}
    saved_by  TEXT NOT NULL DEFAULT '',
    saved_at  TEXT NOT NULL
)
