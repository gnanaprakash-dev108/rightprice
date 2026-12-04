-- RightPrice database: part F2, stage two (GP's order of 3 Dec 2026: adopt iFactory's What-if steps 1-5, the mill's own
-- cost break-up and the conversion price by construction). The reference yarn indexes an index-linked price clause is set
-- against, with every reading typed in (who and when); and a mill's own cost break-up of a quote.
--
-- Applied once, at start, by store.py. The SQL is in data_yarn_claim.py. Every statement only adds: nothing of the live
-- database is changed or removed, and the code before it runs on it.

-- a reference index: a published one, its readings typed in (the default, GP 3 Dec 2026), or RightPrice's own dated yarn
-- rates (yarn_rate_dated) for a count or a basket of counts, weighted by each fabric's yarn mix, read with no typing
CREATE TABLE IF NOT EXISTS yarn_index (
    id         @ID@,
    name       TEXT NOT NULL UNIQUE,             -- "Cotton yarn 40s (published)", as the buyer names it
    kind       TEXT NOT NULL DEFAULT 'published', -- published | own
    source     TEXT NOT NULL DEFAULT '',          -- where its figures come from (a journal, an association)
    unit       TEXT NOT NULL DEFAULT '',          -- points, Rs/kg ...
    basket     TEXT NOT NULL DEFAULT '[]',        -- own: JSON list of the rate master's Yarn keys (empty: each fabric's own yarns)
    made_by    TEXT NOT NULL DEFAULT '',
    made_at    TEXT NOT NULL,
    removed_at TEXT,
    removed_by TEXT
);

-- a published index's readings: one figure on a date, with where it was read and who typed it, when
CREATE TABLE IF NOT EXISTS yarn_index_reading (
    id          @ID@,
    index_id    BIGINT NOT NULL,
    on_date     TEXT NOT NULL,                    -- 2026-11-01: the date the figure is for
    value       @REAL@ NOT NULL,
    source_note TEXT NOT NULL DEFAULT '',
    by_whom     TEXT NOT NULL DEFAULT '',
    at          TEXT NOT NULL,
    removed_at  TEXT,
    removed_by  TEXT
);
CREATE INDEX IF NOT EXISTS yarn_index_reading_on ON yarn_index_reading (index_id, on_date);

-- a mill's own cost break-up of one quote (Fabric detail): Rs a metre per cost line, as the mill gave it; each save kept
CREATE TABLE IF NOT EXISTS mill_breakup (
    id       @ID@,
    row_key  TEXT NOT NULL,                       -- the quote's row ("Fabric list|<id>")
    code     TEXT NOT NULL DEFAULT '',
    mill     TEXT NOT NULL DEFAULT '',
    lines    TEXT NOT NULL DEFAULT '{}',          -- JSON {cost line: Rs a metre} for the lines given
    by_whom  TEXT NOT NULL DEFAULT '',
    at       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS mill_breakup_row ON mill_breakup (row_key, id);
