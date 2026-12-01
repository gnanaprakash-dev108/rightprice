-- DB-Purchases (part F1 review, 2 Dec 2026): when each upload's file was read for its lines' receiving plants (rules/purchases.py
-- fill_plants), so a start reads only the uploads never read for them, even where a line's plant stays blank
ALTER TABLE upload ADD COLUMN plants_read TEXT;
