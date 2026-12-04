-- RightPrice database: part F2, a mill's rate card keeps its rate a pick above 90 picks (PR 61's third review, 4 Dec 2026).
-- A sheet's row above 90 picks is priced at the card's other rate a pick (mill_sheet.pick_rate); the card kept from a sheet
-- carries it, so a later sheet's row above 90 picks is compared with it.
--
-- Applied once, at start, by store.py. The SQL is in data_calculator.py. Every statement only adds: nothing of the live
-- database is changed or removed.

ALTER TABLE mill_rate_card ADD COLUMN IF NOT EXISTS per_pick90 @REAL@;   -- Rs a metre for one pick over the standard, above 90 picks
