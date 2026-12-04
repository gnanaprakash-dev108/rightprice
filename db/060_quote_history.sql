-- RightPrice database: part F2.5, every quote a mill gives for a code, kept (rules/quote_history.py; GP, 4 Dec 2026).
--
-- Right cost's quotes are the fabric list's rows (the quote table), kept until an admin clears an upload. This table keeps
-- each of them once more, as it was when it came in: the code, the mill, the day it was saved on, the price on GP's terms
-- (delivered, before GST, a metre) and as the mill wrote it, the metres, the upload it came in with, and the should-cost
-- then. A quote stays here after Clear, so a fabric's page still shows what each mill quoted before. The latest is the one
-- with the highest quote_id (ids are numbers: calculator.id_order). Written by the Negotiation desk's sync (rules/desk.py
-- sync: after an upload is kept, after a quote is added, and before Clear), never by a page that only reads.
--
-- Idempotent (IF NOT EXISTS) and safe on the live database: a new table only, nothing existing is changed.
-- Applied once, at start, by store.py (see 001_files_moved_in.sql for the @...@ words). The SQL is in data_quote_history.py.

CREATE TABLE IF NOT EXISTS quote_history (
    id            @ID@,
    quote_id      TEXT NOT NULL UNIQUE,       -- the fabric list's row id ("Fabric list|<quote_id>" is its key)
    code          TEXT NOT NULL,
    mill_key      TEXT NOT NULL DEFAULT '',   -- the mill, one however written (rules/mills.mill_key)
    mill          TEXT NOT NULL DEFAULT '',   -- as it is shown
    items_group   TEXT NOT NULL DEFAULT '',
    quoted_on     TEXT NOT NULL DEFAULT '',   -- the day it was saved on (the quote's Saved on), ISO
    price         @REAL@,                     -- on GP's terms when it came in: delivered, before GST, Rs a metre
    price_written @REAL@,                     -- as the mill wrote it
    metres        @REAL@,
    upload        TEXT NOT NULL DEFAULT '',   -- the upload it came in with
    facts         TEXT NOT NULL DEFAULT '{}', -- JSON: terms_words, should_delivered, sure
    recorded_at   TEXT NOT NULL,
    recorded_by   TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS quote_history_code ON quote_history (code);
