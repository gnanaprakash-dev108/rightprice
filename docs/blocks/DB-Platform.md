# DB-Platform: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#db-platform). The database's own rules on every table (db/030) and the tables of the foundation: the change record (`audit_log`, made generic), feature switches (`feature_flag`), the error log (`error_log`) (db/031, `data_foundation.py`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Part F0, the foundation (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f0)

- **db/030_integrity.sql:** 22 rules, every one added NOT VALID (no scan, cannot fail at start; docs/adr/0009): 9
  references to uploads, Fab library uploads and forecast fetches; statuses, order type categories and 0/1 switches from
  the code's lists; exchange and dated yarn rates above 0 with months as YYYY-MM-01; freight not negative; purchase dates
  YYYY-MM-DD; Fab group EPI, PPI and width above 0. Six indexes for the purchase lines' page, prices held to check, lines
  removed, regroupings, a file's SHA-256 and forecast readings. `foundation/integrity.py` validates them after start.
- **db/031_audit_flags_errors.sql:** `audit_log` gains entity, entity_id, before, after (the users' and roles' rows given
  their entity); `feature_flag`; `error_log` with its index on time. No percent sign in db files (psycopg reads it as a
  placeholder: the first try of 031 failed on `LIKE 'permission%'`).
- **On a copy of the seed** (`rp_seed`: 114,350 purchase lines, 418,877 Fab library codes, 41,728 fabrics, 3 uploads),
  migrated to 031: every rule validated (31 to 187 ms each), the unique index built; no row breaks a rule; no data
  changed. What the data showed, and so was left out: 45 negative quantities (returns) and 44,936 zero prices (no rule on
  quantities or prices); paid and RBI exchange rates share months (no unique month); repeated forecast readings (no unique
  reading). Also left out: a reference from `po_costing.basis` (the brain's write order), freight `valid_from` form (the
  code accepts 20261203), `pg_trgm` for the library search (Azure's extension allow-list; GP's decision).
- **Ten years:** plans on the seed grown to 1,143,500 lines, before and after the indexes, in docs/adr/0011 (lines page
  0.87 to 0.13 ms; held count 67.7 to 0.05 ms; whole-history totals 90 to 240 ms, unchanged). No partitioning yet; when
  to partition is in the ADR.
