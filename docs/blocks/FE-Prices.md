# FE-Prices: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-prices). The Prices menu's pages: yarn and cotton prices, exchange rates, bringing prices in, dated yarn rates, the rate tables, the mill rate card, mill cost sheets, calculation settings and Create cost checks (limits, weave merges).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Blend yarns (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-blends; not merged)

`web/pages/blendyarns.js`, Prices > Rate master > Blend yarns: every fibre and blended yarn with its rate, whether it is
confirmed, a box for a new rate and its source (an admin or a rates editor), the Excel template and its upload (rows not
taken listed by number; a large move asked to confirm), a new yarn by family and count, the prices asked for, every change.
Create cost's result and the purchase page (field "Fibres costed") say which fibres were costed on confirmed rates and which
on rates not confirmed yet. The page is not a tab of the Prices section (`tab: false`, parent Rate tables): another tab
wrapped the Prices tabs and pushed the yarn master's table off page 1 on paper (check_browser "Yarn prices on paper").

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

New page Prices > Freight rates (`web/pages/freight.js`, `#freight`): every lane of the bulk purchases with its rate in force,
a new rate per row and a supplier's factory location for an editor, the template download and upload with its rejects, every
rate entered. The per-metre and per-kg freight settings first added to Calculation settings were dropped for the table.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Also in other notes and the history

Sections that mention this block's files (`yarn.js`, `cotton.js`, `fx.js`, `intake.js`, `rates.js`, `ratecard.js`, `costsheets.js`, `settings.js`, `costchecks.js`, `dated.js`, `dated.css`):

- [Architecture since 26 Nov (read before touching the front end)](FE-Shell.md#architecture-since-26-nov-read-before-touching-the-front-end) (FE-Shell)
- [UI package D: plain words, one style, Create cost's checks (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiD)](FE-Kit.md#ui-package-d-plain-words-one-style-create-costs-checks-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uid) (FE-Kit)
- [UI package B: numbers that could mislead a buyer (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiB)](BE-RightCost.md#ui-package-b-numbers-that-could-mislead-a-buyer-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uib) (BE-RightCost)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
