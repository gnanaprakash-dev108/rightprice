# 0009 Database rules are added NOT VALID and checked in the background

Status: Accepted, part F0, 3 Dec 2026. Files: `db/030_integrity.sql`, `foundation/integrity.py`.

**Context.** The code keeps rules the database did not (a status from a list, a 0/1 switch, a reference to an upload that
exists, a month written as YYYY-MM-01). A migration that fails at start leaves the live site saying "database not in use",
and `store.py` applies each `db/` file in one transaction with no procedural blocks.

**Decision.**
- Each rule is added `NOT VALID` (a short lock, no scan): every row written from then on is checked, so the file cannot
  fail on existing data. Every name starts `f0_`.
- After start, a background thread validates each (`VALIDATE CONSTRAINT`, autocommit, reads and writes go on) and builds
  unique indexes `CONCURRENTLY`. A row that breaks a rule is reported (error log, Database health, `/api/health/deep`),
  never changed.
- Only rules the code keeps everywhere: none on prices or quantities (SAP sends returns as negative quantities; 44,936 zero
  prices on the seed), none on free text.
- Not added, and why: `po_costing.basis` reference (written in an order the brain relies on); a unique month on `fx_rate`
  (paid and RBI rates coexist); unique readings on `yarn_point` (repeats allowed); freight `valid_from` form (the code
  accepts 20261203).

**Result on a copy of the seed (114,350 lines, 418,877 codes):** all 22 rules validated, 31 to 187 ms each; the unique
index on live dated yarn rates built. No data changed.
