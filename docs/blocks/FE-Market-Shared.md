# FE-Market-Shared: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-market-shared). What several Prices pages share: the dated yarn rates card and Bring in prices' dated step (`web/dated.js`, `web/dated.css`), and Yarn forecast's and Budget's helpers (`web/pages/forecast-shared.js`). Until 7 Dec 2026 this was FE-Prices, every Prices page in one block: its history below is of all of them (each page's block now has its own note).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## The cold review's fixes (13 Dec 2026, branch claude/project-thread-uk0rgw, stage 1; the cold review of stage 1; not merged)

- wv (web/pages/forecast-shared.js): a defined Web Awesome control on the page is read by its value (a cleared one reads empty); the value attribute only before Web Awesome is defined or for a control kept off the page (a file's one sheet).

Checked: check_browser 2-prices, 2-forecast.

## The new look (13 Dec 2026, branch look13-track2-market; GP's approval of the new look for the remaining pages, after the live review of 13 Dec 2026; not merged)

- `web/pages/forecast-shared.js`: three helpers the Market pages share for Web Awesome's controls: `wv` (a control's value, read from its attribute until Web Awesome has defined it), `btn` (a wa-button, primary or outlined) and `pick` (a wa-select of value/words pairs). No other change.

## Plain before Siro; dated rows left out (12 Dec 2026, part K after the second review; track 6, branch dec11-t6-yarn; not merged)

`web/dated.js`: the rows left out for no price are named after a dated-rate intake.

## Yarn prices in GP's yarn list format; a yarn with no price yet (12 Dec 2026, GP, part K; track 6, branch dec11-t6-yarn; not merged)

Part K: the dated yarn rates leave out a yarn with no price yet (`web/dated.js`).

## Look v2, step 2: Market prices (10 Dec 2026, branch look-g2; GP's approval after the cold UI/UX review; not merged)

The dated yarn rates' charts in the palette's aqua (`--chart-1`, else `--rp-aqua`) instead of the browser blue; its tick boxes aqua; its sizes under 12 px raised to 12 and its 12.5 / 13 px sizes dropped to the shared scale; its tick-box rows 44 px high. Checked: blocks_check ALL OK, ruff, node --check, check_browser for the Market blocks; screenshots before and after at 1440 and on an iPhone 13 (made-up data).

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3 part D, Market prices (9 Dec 2026, branch claude/peaceful-gates-22pf80-t2-market; docs/specs/ia-v3.md D1-D11, picture 02, check round 36; not merged)

No change to this block's code: Dated yarn rates (`web/dated.js`) is drawn inside Yarn prices' folded card "Dated yarn rates", and Yarn forecast's helpers are read by `web/pages/intake-yarn-data.js` as well.

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

FE-Prices split into one block per page, moved as is (nothing on screen changed): FE-Prices-Yarn, -Cotton, -FX, -Freight, -BlendYarns, -Intake, -RateTables, -RateCard, -CostSheets, -Settings, -CostChecks; this block keeps `web/dated.js` and `web/dated.css`, and takes `web/pages/forecast-shared.js` (exp, sgn, err, note, stat moved from `web/pages/forecast.js`, read as `window.RP_FC` by Yarn forecast and Budget).

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. `web/pages/ratecard.js`: "the mill rate card in the rate master" in place of a mill's name.

## Part P2, the review of 3394deb (4 Dec 2026, PR 62, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Mill cost sheets: applying drafts asks in the one confirm box ("Change N rates in the rate master?"; it was a press-twice button). The rates' earlier versions say "the AI assistant can list them all" (no tool name). Checked: check_browser (Mill cost sheets: Escape keeps the draft, the box's button applies it; section p2).

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Rate tables, Mill rate card and Calculation settings say under the title who saved the rates in use and when ("Last saved 4 Dec 2026 at 14:05 by ...", `GET /api/rates/versions`); an admin (with user roles on) finds the versions before it under "Earlier versions of the rates", each with "Go back to this version", asked in the one confirm box (BE-Rates). Under Crimp, wastage, overhead and margin, Settings, Order size slabs and Mill tiers, a line for each allowance says what it is worked on (engine.py's arithmetic). Removing a dated rate, a blend yarn's large change and a mill cost sheet's rows ask in the one confirm box (native confirm() and the two-tap "Sure?" gone). Checked: check_browser section p2.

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
