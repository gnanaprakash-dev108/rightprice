-- RightPrice database: Gujcot's spot rate switched on (GP, 19 Dec 2026, "Ok follow gujcot"; DB-Rates, rules/cotton_sites.py).
--
-- Shankar-6 follows Gujcot Trade Association's daily spot rate from now on, CAI as the backup. Gujcot's switch on Cotton >
-- Bring in prices starts on (an Admin can still switch it off there). A switch already set is left as it is.
-- Additive and safe on the live database: one row, nothing else changed.
-- Applied once, at start, by store.py (no semicolon or double dash inside a string below: the file is split on them).

INSERT INTO cotton_site (site, on_off, changed_at, changed_by) VALUES ('gujcot', TRUE, '2026-12-19T07:00:00', 'GP (19 Dec 2026, follow Gujcot)')
ON CONFLICT (site) DO NOTHING;
