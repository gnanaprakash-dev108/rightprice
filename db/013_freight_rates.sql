-- RightPrice database: freight rates by lane (GP, 1 Dec 2026). Prices paid (invoice prices) include freight and exclude GST,
-- so a price paid is set against should-cost plus the freight of its lane: from the mill's factory (its SAP supplier code,
-- and a factory location where one code serves several factories) to the receiving plant. A rate is never overwritten: a
-- new one is added with the date it holds from, and a purchase line takes the rate in force on its order date.
--
-- Applied once, at start, by store.py (see 001_files_moved_in.sql for the @...@ words). The SQL is in data_freight.py; what a
-- rate is and how a line finds its own is rules/freight.py.

-- the version counter (store.KINDS 'freight'): writers of it wait for each other
INSERT INTO store_state (kind, version) VALUES ('freight', 0);

CREATE TABLE freight_rate (
    id             @ID@,
    mill_group     TEXT NOT NULL,          -- the mill, one however written (rules/mills.mill_key)
    supplier_code  TEXT NOT NULL DEFAULT '',   -- the SAP supplier code (a factory, mostly); empty: the whole mill group
    location       TEXT NOT NULL DEFAULT '',   -- the factory's location, where one supplier code serves several; empty: any
    plant          TEXT NOT NULL,          -- the receiving plant (SAP's Plant on the purchase line: F0012 ...)
    rs_per_kg      @REAL@ NOT NULL,
    valid_from     TEXT NOT NULL,          -- the first day it holds (YYYY-MM-DD)
    note           TEXT NOT NULL DEFAULT '',
    updated_by     TEXT NOT NULL DEFAULT '',
    updated_at     TEXT NOT NULL
);
CREATE INDEX freight_rate_lane ON freight_rate (supplier_code, plant);

-- a supplier code's factory location, so its lines find a location without it being typed on every rate
CREATE TABLE supplier_location (
    supplier_code  TEXT PRIMARY KEY,
    location       TEXT NOT NULL,
    updated_by     TEXT NOT NULL DEFAULT '',
    updated_at     TEXT NOT NULL
);

-- the receiving plant of each purchase line (SAP's Plant), for its freight lane
ALTER TABLE purchase_line ADD COLUMN plant TEXT;
