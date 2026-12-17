# FE-Market-Cotton: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-market-cotton). Prices > Cotton prices (`#cotton`, `web/pages/cotton.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Market prices like a trading app, stage 3 (17 Dec 2026, branch dash17; GP's request of 17 Dec 2026; not merged)

- Rebuilt in the trading look: the picked cotton's price, change and chart (1W to All) on the left, every cotton with today's % and a month's sparkline on the right, and the sites read every day in short. Reads GET /api/market (no longer GET /api/cotton) and GET /api/cotton-sites.

Checked: ruff; check_server (BE-Notifications blocks: part market_today, notifications); check_browser market ("Market prices (GP 17 Dec 2026)"); blocks_check.

## The new look (13 Dec 2026, branch look13-track2-market; GP's approval of the new look for the remaining pages, after the live review of 13 Dec 2026; not merged)

- The chart breaks its line (and its shading) where readings are missing for more than 31 days, so no straight line across months with no readings reads as prices (the live review); a reading alone between gaps is a dot. Figures unchanged.
- The table of the last 60 prices hugs its columns and the page scrolls.

Checked: check_browser (the Market blocks); a made-up later price on the screenshot database shows the gap.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- Its own style file, `web/pages/cotton.css`: the period buttons' 44 px width moved out of the script. The chart's colour override (`--g1`) did nothing (the line is FE-Kit's `--rp-chart-1`) and is gone. The 16 px side inset gone (FE-Kit's one left edge).

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2: Market prices (10 Dec 2026, branch look-g2; GP's approval after the cold UI/UX review; not merged)

The chart's line in the palette's aqua (`--chart-1`, else `--rp-aqua`), set on the chart's box as this page has no style file; the 1Y / 3Y / All buttons at least 44 px wide. The left edge is left to step 1's frame: a style file of its own would need a line in the shell's `rightcost.html`, which this step may not touch. Checked: blocks_check ALL OK, ruff, node --check, check_browser for the Market blocks; screenshots before and after at 1440 and on an iPhone 13 (made-up data).

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3 part D, Market prices (9 Dec 2026, branch claude/peaceful-gates-22pf80-t2-market; docs/specs/ia-v3.md D1-D11, picture 02, check round 36; not merged)

Cotton prices keeps the chart and figures; the form to add a price moved to Bring in prices (FE-Market-CottonIn, `#cotton-in`). The explanation behind the ⓘ. Checked: check_browser market, 2-prices (a price added on `#cotton-in`, then Cotton prices).

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).
