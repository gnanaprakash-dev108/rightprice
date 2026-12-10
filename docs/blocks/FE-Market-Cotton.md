# FE-Market-Cotton: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-market-cotton). Prices > Cotton prices (`#cotton`, `web/pages/cotton.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3 part D, Market prices (9 Dec 2026, branch claude/peaceful-gates-22pf80-t2-market; docs/specs/ia-v3.md D1-D11, picture 02, check round 36; not merged)

Cotton prices keeps the chart and figures; the form to add a price moved to Bring in prices (FE-Market-CottonIn, `#cotton-in`). The explanation behind the ⓘ. Checked: check_browser market, 2-prices (a price added on `#cotton-in`, then Cotton prices).

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).
