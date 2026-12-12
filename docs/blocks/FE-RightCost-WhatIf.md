# FE-RightCost-WhatIf: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rightcost-whatif). Right cost's What-if tab: iFactory's steps 1-5.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## No finishing shrinkage on the warp (12 Dec 2026, GP; track 6, branch dec11-t6-yarn; not merged)

GP, 12 Dec 2026: no finishing shrinkage on the warp. The what-if's line-carry words no longer say the shrinkage is in the warp kg (`web/pages/rightcost-whatif.js`).

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## One block per page (7 Dec 2026, branch split-rc; GP's decision "one block per page"; not merged)

Split from FE-Calculator (GP: each page its own front-end block, its code moved as is): the What-if tab's code, moved as it was from `web/pages/rightcost-calc.js` to `web/pages/rightcost-whatif.js` (its request body and sign stay shared: Download Excel reads them too). Its history before this is FE-Calculator's, now [FE-RightCost-Shared.md](FE-RightCost-Shared.md).
