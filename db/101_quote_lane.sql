-- RightPrice database: Bulk upload's freight lane (IA v3 part H, GP's answer 49, 9 Dec 2026). A quote file imported from Bulk
-- upload with Freight included ticked is one mill's: its Mill and Plant give every row's freight lane, though each row keeps
-- its own Supplier. Kept with the upload (calc_upload, DB-Calculator's table); 0 for every upload before, so nothing kept
-- changes. Written by data_calculator.py, read by rules/calculator.py price_items.
--
-- Idempotent and safe on the live database: one column added, nothing existing is changed.

ALTER TABLE calc_upload ADD COLUMN IF NOT EXISTS lane_from_upload INTEGER NOT NULL DEFAULT 0;
