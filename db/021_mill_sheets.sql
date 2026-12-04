-- RightPrice database: part F2, mill price sheets (GP, 3 Dec 2026). A mill's own price sheet (base price + upcharges ->
-- ex-mill) has its arithmetic checked, and the rate card it was priced on (base at the standard EPI x PPI, Rs an extra end,
-- Rs an extra pick) is kept per mill, so a later sheet can be set against it. A sheet in any other layout is read through a
-- named column mapping (a template), kept per mill or per uploader; the columns it does not map, and a mill sheet's status
-- and comments, are kept with each row as information.
--
-- Applied once, at start, by store.py. The SQL is in data_calculator.py. Every statement only adds: nothing of the live
-- database is changed or removed.

-- each row's notes from the mill's sheet (status, comments, delivery date, the C2FO price, the columns no field took): JSON
ALTER TABLE calc_row ADD COLUMN IF NOT EXISTS info TEXT;

-- a column mapping's name (a template), and whose it is: a mill's (mill_key is the mill's) or an uploader's (mill_key 'by:<who>')
ALTER TABLE calc_mapping ADD COLUMN IF NOT EXISTS name TEXT NOT NULL DEFAULT '';
ALTER TABLE calc_mapping ADD COLUMN IF NOT EXISTS headings TEXT NOT NULL DEFAULT '';     -- JSON: the sheet's headings it was made on

-- the rate card a mill's sheet was priced on, worked back from its rows (mill_sheet.implied_card), one per upload
CREATE TABLE IF NOT EXISTS mill_rate_card (
    id          @ID@,
    mill_key    TEXT NOT NULL,                -- the mill, one however written (rules/mills.mill_key)
    mill        TEXT NOT NULL,
    upload_id   BIGINT,                       -- the upload it came with (kept when the upload is cleared: the card stays)
    upload      TEXT NOT NULL DEFAULT '',     -- that upload's label, as it was
    base        @REAL@,                       -- Rs a metre at the standard construction
    std_epi     @REAL@,
    std_ppi     @REAL@,
    per_end     @REAL@,                       -- Rs a metre for one end over the standard
    per_pick    @REAL@,                       -- Rs a metre for one pick over the standard
    rows_used   INTEGER NOT NULL DEFAULT 0,   -- how many of the sheet's rows gave a card
    rows_off    INTEGER NOT NULL DEFAULT 0,   -- how many of them did not add up, or used another rate
    at          TEXT NOT NULL,
    by_whom     TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS mill_rate_card_mill ON mill_rate_card (mill_key);

-- an Items group for a construction no purchase has (a quote's new construction): numbered N0001 onward, apart from the Fab
-- groups (F0001 ...), which stay the purchase history's own; once a purchase of the same construction makes a Fab group, the
-- rows are shown in it (rules/calculator.py group_names)
CREATE TABLE IF NOT EXISTS calc_new_group (
    signature  TEXT PRIMARY KEY,                 -- the nine fields of a Fab group, as fab_groups.signature_of gives them
    code       TEXT NOT NULL UNIQUE,             -- N0001 ...
    name       TEXT NOT NULL DEFAULT '',
    fields     TEXT NOT NULL DEFAULT '{}',       -- JSON: the construction
    made_at    TEXT NOT NULL
)
