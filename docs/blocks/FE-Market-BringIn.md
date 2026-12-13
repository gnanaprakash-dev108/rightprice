# FE-Market-BringIn: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-market-bringin). Prices > Bring in prices (`#intake`, `web/pages/intake.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## The cold review's fixes (13 Dec 2026, branch claude/project-thread-uk0rgw, stage 1; the cold review of stage 1; not merged)

- Screen readers: the sheet and column pickers, the page address and price service boxes, and Whose prices carry their label attribute; Web Awesome's labels visually hidden in the flow (no longer display:none), the look unchanged.

Checked: check_browser 2-prices (the column pickers named).

## The new look (13 Dec 2026, branch look13-track2-market; GP's approval of the new look for the remaining pages, after the live review of 13 Dec 2026; not merged)

- Data sources as one table (the live review): the source's name a link to its page with its ⓘ (what it is, its terms, why it is off behind it), the switch (wa-tag), what is held, the last reading and its buttons. The table hugs its columns; the page scrolls (no box of its own). On a phone one card per source, the held line in full.
- Web Awesome's controls: the three ways' buttons, the page and price-service boxes (wa-input), the column mapping and Whose prices (wa-select; Whose is "mills" or "site:<name>"), every button. The review's and + Add prices' boxes stay plain (sheets).

Checked: check_browser (the Market blocks; wa_pick for the mapping selects); screenshots desktop and iPhone 13.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- Its one-left-edge workaround is gone (FE-Kit's shared rule).

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2: Market prices (10 Dec 2026, branch look-g2; GP's approval after the cold UI/UX review; not merged)

The review's note and the + Add prices form's note moved behind the ⓘ beside the title. The cards' own 15 px and 12.5 px sizes removed. One left edge with the title. On a phone Data sources, the review table and + Add prices are one card per row (each field with its name), and links, Terms, remove and the GST tick have 44 px hit areas. Checked: blocks_check ALL OK, ruff, node --check, check_browser for the Market blocks; screenshots before and after at 1440 and on an iPhone 13 (made-up data).

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Date and month boxes start on, or stop at, India's today. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3 part D, Market prices (9 Dec 2026, branch claude/peaceful-gates-22pf80-t2-market; docs/specs/ia-v3.md D1-D11, picture 02, check round 36; not merged)

Bring in prices: the three ways in as cards side by side (Upload a file, From a web page, From a price service; a page's address and the service's fields open behind their buttons), for do:edit_rates; then Data sources and Our mills' prices (with the price sites' data), moved here from the Yarn forecast in `web/pages/intake-yarn-data.js`, for page:forecast (`web/access.js`: either opens the page). `#forecast/sources` and `#forecast/mills` open `#intake/sources` and `#intake/mills`. Its own look in `web/pages/intake.css`. Checked: check_browser market (a Viewer sees Data sources and Our mills' prices, none of the three ways), 2-forecast.

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).
