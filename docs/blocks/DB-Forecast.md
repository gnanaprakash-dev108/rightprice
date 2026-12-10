# DB-Forecast: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#db-forecast). The yarn forecast's prices, series, readings, trainings and settings.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Its `data_*.py` (or the tables it keeps) are written with the one clock's UTC time (`store._now`); nothing stored is rewritten. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## Also in other notes and the history

Sections that mention this block's files (`008_yarn_forecast.sql`, `data_yarn.py`):

- [Stage 6 as built (29 Nov, branch claude/sleepy-dirac-dknzrp-stage6)](BE-Forecast.md#stage-6-as-built-29-nov-branch-claudesleepy-dirac-dknzrp-stage6) (BE-Forecast)
