-- RightPrice database: part F2 stage two, a quote's terms (the gap study of 3 Dec 2026, iFactory's quote form). An upload's
-- prices may be written a kilo (Rs/kg: put a metre as x the fabric's kg a metre); the tick is kept with the upload, as its
-- freight and GST ticks are. A quote's own terms (Price unit, GST included, Freight included) are kept with its row's inputs.
--
-- Applied once, at start, by store.py. The SQL is in data_calculator.py. Every statement only adds: nothing of the live
-- database is changed or removed.

ALTER TABLE calc_upload ADD COLUMN IF NOT EXISTS per_kg INTEGER NOT NULL DEFAULT 0;   -- 1: the prices are Rs a kilo
