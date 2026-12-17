# DB-Rates: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#db-rates). The rate master's versions, mill cost sheet rows, dated yarn rates, exchange rates.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Market prices like a trading app, stage 3 (17 Dec 2026, branch dash17; GP's request of 17 Dec 2026; not merged)

- `db/211_cotton_sites.sql`: cotton_site (switch, trusted, last read) and cotton_reading (the readings, waiting, kept or dropped).

Checked: ruff; check_server (BE-Notifications blocks: part market_today, notifications); check_browser market ("Market prices (GP 17 Dec 2026)"); blocks_check.

## Exchange rates fetched every working day (17 Dec 2026, branch fx17; GP's "Market prices like a trading app", stage 2, approved A-E; not merged)

`db/210_fx_daily.sql` (new, additive): fx_daily (one rate a currency and day, its source FBIL or ECB (backup)), fx_fetch (each fetch: when, what started it, its status, the rates it got; its slot claims a timer's try once), fx_daily_setting (the two switches). Checked: check_server part fx_daily.

## Yarn prices by month (14 Dec 2026, branch yarn-month-rules; not merged)

`data_dated.add_within`: dated rates written in the caller's rates transaction (the dated rates' lock taken after the rates' lock,
their version moved on), so a month's prices and Yarn_Rates are written together; `months_with_rates`. New sources of a dated rate:
"yarn prices", "migrated", "first fill", "costing". No table changed.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Its `data_*.py` (or the tables it keeps) are written with the one clock's UTC time (`store._now`); nothing stored is rewritten. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3 part F: a rate card per mill (9 Dec 2026, branch claude/peaceful-gates-22pf80-t4-millcards; GP's spec part F; not merged)

`db/090_mill_cards.sql`: mill_card_version (each version of a mill's card: its changed figures as JSON, removed or not, who,
when, the chip, why) and freight_default (Standard rates' default freight, dated, each kept). New tables only: the rate
master and its versions are untouched. `data_mill_cards.py` reads and writes them; `data_freight.py` the default.
Checked: check_server part millcards.

## Blend yarn price changes (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-blends; not merged)

`db/040_blend_yarn_uploads.sql`: `blend_yarn_entry` (how, file, rows taken with old and new rate and source, rows turned down
with their numbers, the rate version saved, who, when). A new table only, `IF NOT EXISTS`: safe on the live database. The
blend yarn rates themselves stay rate master rows (every version kept, rule 8).

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

`db/013_freight_rates.sql` (`data_freight.py`): `freight_rate` (mill group, supplier code, location, plant, Rs a kg,
valid_from, note, who, when; never overwritten), `supplier_location`, the store kind `freight`, and `purchase_line.plant`
(each line's receiving plant, read from the upload's file: at each upload, and once at start for lines read before).

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Also in other notes and the history

Sections that mention this block's files (`005_dated_rates.sql`, `data_dated.py`):

- [Stage 5 as built (27 Nov, branch claude/sleepy-dirac-dknzrp-stage5, pull request 27)](BE-Rates.md#stage-5-as-built-27-nov-branch-claudesleepy-dirac-dknzrp-stage5-pull-request-27) (BE-Rates)
