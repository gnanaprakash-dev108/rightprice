# DB-Calculator: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#db-calculator). The Calculator's tables.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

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
