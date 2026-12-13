# FE-Purchases-Plan: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-purchases-plan). Purchases > Plan purchases (`#plan`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

Agreed by, Changed by, the history (ⓘ and the card's fold) and the phone card's line: the name, the e-mail in its hover (RP.kit.byWho); search, sort and export by the name. Look only on the pages: no figure, rate or costing rule changed.

## Fixes after the cold review (13 Dec 2026, branch look13-stage2)

- No sort of its own: the rows in the server's order by default, as before (the default "Agreed on, newest first" dropped).
- History: the count of changes and an ⓘ beside it that opens each change (a click, a tap or Enter: FE-Kit's infoBtn), in place of a hover only.
- Download Excel: RP_PUR.waBtn (a plain button until Web Awesome is in, or if it never comes).
- checks/calculator_browser.py (2-calc): four made-up rows answered in the browser: the server's order, a like search, the Mill filter, a sort by a heading, the history opened by keyboard.

Checked: the browser sections 1c, 2-calc, 2-supplier, 2-groups, 2-library, 2-files, f25 and g-rc; blocks_check; ruff; node --check.

## The new look (13 Dec 2026, branch look13-track4-purchases)

- The rows in the one table design: Right cost's table with the rows held in the browser (RP.table local: search, Showing X of Y, saved views, sort, a Mill filter, the Columns panel, a phone's cards). Columns: Fabric code, Mill, Items group, Agreed Rs/m, Metres, Value, Agreed by, Agreed on, Changed by (in Columns), Changed on, History (its count, each change in the hover; a card folds them). No Export as shown: the server has no address for it under page:plan_purchases; Download Excel stays, a Web Awesome button beside the one line.
- How a row comes here is behind the ⓘ beside the title (it was folded under the line).

Checked: check_browser.py on these blocks (RIGHTPRICE_CHECK_BLOCKS), blocks_check, ruff, node --check; screenshots on made-up data at 1366 x 800 and an iPhone 13.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- Purchases' one tab row (FE-Shell) sits as near the title as the frame's own tab row.

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## One block per page (7 Dec 2026, branch split-rc; GP's decision "one block per page"; not merged)

Split from FE-NegoDesk (GP: each page its own front-end block): `web/pages/plan.js`, unchanged. Its history before this is [FE-NegoDesk.md](FE-NegoDesk.md).
