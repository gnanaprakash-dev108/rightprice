-- RightPrice database: part P1, one mill one record (rules/mills.py mill_key; GP's decision "P1", 4 Dec 2026).
--
-- A supplier written SAP's way ("1291088    MU KELLEY LOOMS") used to keep its vendor number in the key the quote side
-- stored ('1291088 mu kelley loom'), while the purchase side stripped it ('mu kelley loom'): one mill, two records, and the
-- supplier page, the meeting sheet, the desk and the walk-away did not join. mill_key now strips the vendor number on every
-- side. This file re-keys what was stored under the old key, so old rows join the same mill: the vendor number and the
-- spaces after it go from each stored key, and from the name shown (no vendor number, no runs of spaces).
--
-- Why a migration and not a re-key in Python at read time: the keys are columns other rows are matched on (the desk's
-- UNIQUE (items_group, mill_key), plan purchases, the column mappings, the rate cards, the quote history), so they are put
-- right once where they are kept, and every reader keeps matching on the stored column as before.
--
-- Additive and idempotent: only keys that start with digits and a space change, so a second run finds nothing to change.
-- Where a row under the stripped key is there already (a table that keeps one row per key), the old row is left as it was
-- (its key and its name) rather than merged: nothing is deleted. Applied once, at start, by store.py.

UPDATE nego_desk d SET mill_key = regexp_replace(d.mill_key, '^[0-9]+ +', '')
 WHERE d.mill_key ~ '^[0-9]+ '
   AND NOT EXISTS (SELECT 1 FROM nego_desk o WHERE o.items_group = d.items_group
                     AND o.mill_key = regexp_replace(d.mill_key, '^[0-9]+ +', ''));

UPDATE plan_purchase p SET mill_key = regexp_replace(p.mill_key, '^[0-9]+ +', '')
 WHERE p.mill_key ~ '^[0-9]+ '
   AND NOT EXISTS (SELECT 1 FROM plan_purchase o WHERE o.fabric_code = p.fabric_code
                     AND o.mill_key = regexp_replace(p.mill_key, '^[0-9]+ +', ''));

UPDATE calc_mapping m SET mill_key = regexp_replace(m.mill_key, '^[0-9]+ +', '')
 WHERE m.mill_key ~ '^[0-9]+ '
   AND NOT EXISTS (SELECT 1 FROM calc_mapping o WHERE o.mill_key = regexp_replace(m.mill_key, '^[0-9]+ +', ''));

UPDATE mill m SET key = regexp_replace(m.key, '^[0-9]+ +', '')
 WHERE m.key ~ '^[0-9]+ '
   AND NOT EXISTS (SELECT 1 FROM mill o WHERE o.key = regexp_replace(m.key, '^[0-9]+ +', ''));

UPDATE mill_rate_card SET mill_key = regexp_replace(mill_key, '^[0-9]+ +', '') WHERE mill_key ~ '^[0-9]+ ';

UPDATE quote_history SET mill_key = regexp_replace(mill_key, '^[0-9]+ +', '') WHERE mill_key ~ '^[0-9]+ ';

UPDATE nego_desk SET mill = regexp_replace(regexp_replace(mill, '^\s*[0-9]+\s+', ''), '\s+', ' ', 'g')
 WHERE (mill ~ '^\s*[0-9]+\s' OR mill ~ '\s\s') AND mill_key !~ '^[0-9]+ ';

UPDATE plan_purchase SET mill = regexp_replace(regexp_replace(mill, '^\s*[0-9]+\s+', ''), '\s+', ' ', 'g')
 WHERE (mill ~ '^\s*[0-9]+\s' OR mill ~ '\s\s') AND mill_key !~ '^[0-9]+ ';

UPDATE calc_mapping SET mill = regexp_replace(regexp_replace(mill, '^\s*[0-9]+\s+', ''), '\s+', ' ', 'g')
 WHERE (mill ~ '^\s*[0-9]+\s' OR mill ~ '\s\s') AND mill_key !~ '^[0-9]+ ';

UPDATE mill_rate_card SET mill = regexp_replace(regexp_replace(mill, '^\s*[0-9]+\s+', ''), '\s+', ' ', 'g')
 WHERE mill ~ '^\s*[0-9]+\s' OR mill ~ '\s\s';

UPDATE quote_history SET mill = regexp_replace(regexp_replace(mill, '^\s*[0-9]+\s+', ''), '\s+', ' ', 'g')
 WHERE mill ~ '^\s*[0-9]+\s' OR mill ~ '\s\s'
