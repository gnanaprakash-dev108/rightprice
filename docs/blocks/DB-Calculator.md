# DB-Calculator: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#db-calculator). The Calculator's tables.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## db/200_line_share.sql (17 Dec 2026, branch claude/share-lines; not merged)

New table line_share (line_id, email lower case, shared_by, shared_at; one row a line and person) and `data_line_share.py`
(its SQL). Written under the "users" kind so each viewer's shared lines are read again on a change. Additive.

## Stage 2 review fix (12 Dec 2026, branch claude/dec12-stage2; not merged)

data_quote_history.py: add() fills a blank owner_email when the line has one (ON CONFLICT ... DO UPDATE only where it was ''); kept_owners() replaces kept_ids(). No table changed. Checked: check_server per_person.

## db/180_line_owner.sql (12 Dec 2026, dec11-t4-server; GP's Dec 11 job, parts H and I)

calc_row.owner_email and quote_history.owner_email (lower case, '' nobody's), an index on calc_row's. The lines already there
are given their owner once: the Uploads batch naming their upload (exactly one), else their quote's added_by, else their
upload's uploaded_by, each only when an e-mail. `data_calculator.add_rows` takes an owner, `owners(c)`; quote_history writes
it. Checks: per_person part (H3 on made-up rows, rolled back).

## Part P1, the re-check of f83ea1c (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`rules/mill_rekey.py`: on the desk, the row kept in a merge is the one that got furthest (Agreed, then Confirm > Negotiate > Sourcing leads, then Negotiation completed > Open; rules/desk.py's own order), then the latest change; an agreed price is carried only with its status and step, so a kept row is never Open with an agreed price. The step runs under the desk's lock (as every desk writer) and the lock of adding tables, and moves the desk's version so cached desk pages are worked out again. The "merged" history line is timed as the app writes times (store._now), not by the database.
Checked: check_server part p1 (an Agreed row under the old key and a fresh Open row under the new key merge into the Agreed row with its price and both histories).

## Part P1, the cold review of PR 68 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`db/070_one_mill_key.sql` is gone (never merged): its SQL pattern disagreed with mills.mill_key on names with punctuation after the digits, and two old keys stripping to one new key (one mill under two vendor numbers) broke the desk's, plan purchases' and the mappings' unique keys at start, so the store would not have started. In its place `rules/mill_rekey.py`, a one-time step run by server.py at start after the SQL files: it re-keys with mills.mill_key itself only the rows whose stored key is the old rule's for their stored name (SAP's shape only: five digits or more, then two spaces or a tab); merges collisions (the row with the latest change kept; the others' change history moved to it, their plan purchases pointed at it, an empty note or agreed price taken over, a "merged" line in its history; plan purchases the same; the latest column mapping kept); re-keys the quote history and rate cards; writes every change to audit_log (who = "system: one mill key"); is recorded in schema_migration as `070_one_mill_key.py`, so it runs once, and changes nothing run again; and runs in one transaction: on any error nothing changes, the error log has it, the app starts on the old keys and tries again at the next start (foundation/health.py lists it under tables.steps_not_applied until it is done). The purchase side's mill table is not touched (its keys were always made without the vendor number).
Checked: check_server part p1 (the merge of two vendor-numbered spellings and the plain one across nego_desk, plan_purchase, calc_mapping, quote_history, mill_rate_card with history and audit rows; the punctuation and leading-number names left as they are; a second run changing nothing; a forced error leaving every key as it was and the app up, then done at the next run).

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`db/070_one_mill_key.sql`: the stored mill keys of nego_desk, plan_purchase, calc_mapping, mill (where the stripped key is free) and mill_rate_card, quote_history re-keyed without SAP's vendor number, and their names shown cleaned (no vendor number, no runs of spaces). A migration rather than a re-key at read time: the keys are matched on (the desk's UNIQUE (items_group, mill_key) and the rest), so they are put right once where they are kept. Additive and idempotent; a row whose new key is taken is left as it was, nothing deleted.
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Part F2.5, quote_history (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

`db/060_quote_history.sql` (additive): quote_history, one row per quote ever in Right cost (quote_id unique; the code,
mill, Items group, quoted on, price as typed, metres, upload, and the figures it was made on as JSON; who and when). Its SQL
in `data_quote_history.py`. Checked: check_server quote_history, move, layer.

## Part F2, GP's additions (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f2)

`db/021_mill_sheets.sql` (additive and idempotent: ADD COLUMN IF NOT EXISTS, CREATE TABLE IF NOT EXISTS; the previous code runs
on it): calc_row.info (the mill sheet's notes on a row, JSON), calc_mapping.name and .headings (a template's name and the
headings it was made on; a mill's key, or 'by:<who>' for an uploader's), mill_rate_card (a mill's rate card per upload),
calc_new_group (the Items groups of new constructions, N0001 ...). The price basis, C2FO % and feature switch are rows of the
app's settings table (app_setting), with who and when. Checked: calculator_checks, layer and move parts.

## Part F2, the Calculator (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f2)

`db/020_calculator.sql` (idempotent: CREATE TABLE IF NOT EXISTS, safe on live): calc_upload (file, sha256, terms, who and when), calc_row (each fabric-list row's upload, Items group, plant), calc_mapping (each mill's column mapping), nego_desk and nego_desk_change, plan_purchase and plan_purchase_change; store_state's 'desk' row. SQL in `data_calculator.py`. Checked: check_server calculator_checks, layer and move parts.
