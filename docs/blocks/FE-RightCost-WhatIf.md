# FE-RightCost-WhatIf: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rightcost-whatif). Right cost's What-if tab: iFactory's steps 1-5.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Plain words on Right cost and New cost (16 Dec 2026, branch claude/plain-words; GP's "Stage 4"; not merged)

GP: "the build needs to be bridged to humans in a simple way without compromising the result". Only the words a person reads change: no stored value, API field, filter or saved-view key, upload template column, assistant answer or figure. The what-if table's Items group heading reads Upload group. Checked: the browser checks of these blocks.

## Fixes after the cold review (13 Dec 2026, branch look13-stage2)

- Its pickers and text boxes are named by their own label (out of sight); its switch by the words inside it (out of sight; the words beside it are seen).
- Drawn again once Web Awesome is in only when the reader is not at work on the tab (a box focused, or words typed in one).
- checks/rcviews_browser.py (g-rc): Web Awesome held back while "12" is typed in the claim box, then let in: the box keeps its words and focus; "Move yarn by" and the switch read by their names. checks/calculator_browser.py reads the switch by its place.

Checked: the browser sections 1c, 2-calc, 2-supplier, 2-groups, 2-library, 2-files, f25 and g-rc; blocks_check; ruff; node --check.

## The new look (13 Dec 2026, branch look13-track3-rightcost; GP approved the build, live review notes; not merged)

GP's review: long help under each step, and on a phone two screens before any result. Now one line per step: what was
written under steps 1, 2, 4 and 5 (and under the switch) is behind an ⓘ by the step's title. On a phone, a link under the
page's line ("Result: justified +Rs x/m · n quotes still above ↓") takes one tap to step 3. On a computer the tab's body
now scrolls under Right cost's tabs: it was cut at the window's foot (Right cost's page is a fixed frame), so steps 3-5
could not be reached at 1366 x 800. Web Awesome's controls once its components are in (wa-select, wa-switch, wa-button,
wa-input for the words boxes; the figure boxes and the sliders stay plain, the sliders aqua); the result's three figures
are plain figures in the step, not cards inside its card; step numbers aqua with navy words; labels 12/500. Figures,
requests and what is worked out unchanged. Checked: checks/rcviews_browser.py `whatif_seen` (g-rc), calculator_browser's
What-if checks read the switch and the Download button whichever they are.

## No finishing shrinkage on the warp (12 Dec 2026, GP; track 6, branch dec11-t6-yarn; not merged)

GP, 12 Dec 2026: no finishing shrinkage on the warp. The what-if's line-carry words no longer say the shrinkage is in the warp kg (`web/pages/rightcost-whatif.js`).

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## One block per page (7 Dec 2026, branch split-rc; GP's decision "one block per page"; not merged)

Split from FE-Calculator (GP: each page its own front-end block, its code moved as is): the What-if tab's code, moved as it was from `web/pages/rightcost-calc.js` to `web/pages/rightcost-whatif.js` (its request body and sign stay shared: Download Excel reads them too). Its history before this is FE-Calculator's, now [FE-RightCost-Shared.md](FE-RightCost-Shared.md).
