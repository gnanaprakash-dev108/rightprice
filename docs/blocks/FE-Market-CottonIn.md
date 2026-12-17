# FE-Market-CottonIn: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-market-cottonin). Cotton prices > Bring in prices (`#cotton-in`, `web/pages/cotton-in.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Market prices like a trading app, stage 3 (17 Dec 2026, branch dash17; GP's request of 17 Dec 2026; not merged)

- "Sites read every day": CAI (read), CCI, MCX and ICE / Cotlook (a link and a switch; Read now says Coming soon when clicked), each with how often and the last read; an Admin turns each on or off. Readings wait for a person's Keep or Discard the first time. The form to add a price is kept, folded under "Add a price".

Checked: ruff; check_server (BE-Notifications blocks: part market_today, notifications); check_browser market ("Market prices (GP 17 Dec 2026)"); blocks_check.

## The cold review's fixes (13 Dec 2026, branch claude/project-thread-uk0rgw, stage 1; the cold review of stage 1; not merged)

- Screen readers: each box carries its label attribute; Web Awesome's label visually hidden in the flow (no longer display:none), the look unchanged.

Checked: check_browser 2-prices.

## The new look (13 Dec 2026, branch look13-track2-market; GP's approval of the new look for the remaining pages, after the live review of 13 Dec 2026; not merged)

- Web Awesome's boxes (wa-input) and Add price (wa-button); Enter in a box still adds the price. The section title at 16-18/600.

Checked: check_browser (the Market blocks; the check fills `#cot-price input`).

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- Its own style file, `web/pages/cotton-in.css`: the form's columns moved out of the script; on a phone the date's calendar button is 44 px (was 34). The 16 px side inset gone (FE-Kit's one left edge).

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. The date box starts on India's today. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3 part D, Market prices (9 Dec 2026, branch claude/peaceful-gates-22pf80-t2-market; docs/specs/ia-v3.md D1-D11, picture 02, check round 36; not merged)

A block of its own: the form to add a Shankar-6 price moved here from Cotton prices as it was (date, Rs per candy, source; POST /api/cotton), for do:edit_rates; once saved, Cotton prices opens. Checked: check_browser 2-prices, package_d, market (a Viewer sees no Bring in tab).
