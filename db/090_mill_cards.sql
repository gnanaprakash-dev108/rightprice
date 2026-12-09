-- RightPrice database: a rate card per mill (IA v3 part F, 9 Dec 2026; rules/mill_cards.py decides, data_mill_cards.py
-- holds the SQL). "Standard rates" is the rate master (rate_version), unchanged: nothing here touches it or its versions.
--
-- A mill's card holds only the figures changed on it (GP's answer 24): every other figure, and any row Standard adds later,
-- follows Standard. A changed figure carries its own source (answer 25), kept as that row's Basis. The card covers the 14
-- Rate card tables and, from Calculation settings, Finishing shrinkage only. Every save of a chip is one version of the card
-- (answer 38); removing a card is a version too (answer 39), so the card stays in its versions; going back copies an earlier
-- version in as a new one. A version is never changed or deleted.
--
-- Standard's default freight (F4, answers 29 to 32): a dated rupees a kilo, used for a purchase line or a quote whose lane has
-- no rate; never overwritten (a new one holds from its own day). Empty at first: freight then works exactly as before.
--
-- Idempotent (IF NOT EXISTS) and safe on the live database: new tables only.
-- Applied once, at start, by store.py (see 001_files_moved_in.sql for the @...@ words).

CREATE TABLE IF NOT EXISTS mill_card_version (
    id            @ID@,
    mill_key      TEXT NOT NULL,                -- the mill, one however written (rules/mills.mill_key)
    mill_name     TEXT NOT NULL,                -- the mill as chosen from the supplier list
    figures       TEXT NOT NULL DEFAULT '{}',   -- JSON: {table: {row key (JSON list): {"values": {column: figure}, "basis": source}}}
    removed       BOOLEAN NOT NULL DEFAULT FALSE,   -- this version removes the card: the mill goes back to Standard rates
    action        TEXT NOT NULL,                -- added | chip saved | removed | gone back
    chip          TEXT NOT NULL DEFAULT '',     -- the Rate card chip saved (yarn-dyeing, sizing, weaving ...)
    reason        TEXT NOT NULL DEFAULT '',
    rates_version BIGINT,                       -- Standard's rate_version in use when this version was saved
    saved_by      TEXT NOT NULL DEFAULT '',
    saved_at      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS mill_card_version_mill ON mill_card_version (mill_key, id);

CREATE TABLE IF NOT EXISTS freight_default (
    id            @ID@,
    rs_per_kg     @REAL@ NOT NULL,
    valid_from    TEXT NOT NULL,                -- the first day it holds (YYYY-MM-DD)
    note          TEXT NOT NULL DEFAULT '',
    updated_by    TEXT NOT NULL DEFAULT '',
    updated_at    TEXT NOT NULL
)
