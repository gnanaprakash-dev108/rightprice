# BE-Settings: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-settings). The app's own settings that are not rates: the trust flag's thresholds, Create cost's limits and the weave merges.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Dec 11 review: Tool unsure's figures by the one number rule (track 3, branch dec11-t3-sheets) (12 Dec 2026, branch dec11-t3-sheets; the lead's cold review; not merged)

POST /api/app-settings reads a figure with rules/rates.py typed_number: "1,45", "0x10", "1e2" and Infinity are refused ("a number, please"); real grouping such as 1,000 is read. Checks: checks/sheets_save_checks.py.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every "today" here is India's (`foundation/clock.py` `today_india`/`today_iso`), times kept stay UTC (`store._now`, now `clock.stamp`), and a time or day said in words is in the one style (`clock.when`/`clock.day`, `common._day`). Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

Freight settings (first per metre, then per kg) were added and then dropped the same day: GP made freight a table of rates
by lane (BE-Rates, `rules/freight.py`). `app_settings.freight()` now says the basis from that table; `kg_per_m` and
`freight_line` stay here.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Also in other notes and the history

Sections that mention this block's files (`app_settings.py`, `choices.py`):

- [UI package D: plain words, one style, Create cost's checks (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiD)](FE-Kit.md#ui-package-d-plain-words-one-style-create-costs-checks-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uid) (FE-Kit)
- [UI package B: numbers that could mislead a buyer (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiB)](BE-RightCost.md#ui-package-b-numbers-that-could-mislead-a-buyer-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uib) (BE-RightCost)
