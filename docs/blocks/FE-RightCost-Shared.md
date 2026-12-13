# FE-RightCost-Shared: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rightcost-shared). Not a page: what Right cost's pages share: the page's head and tabs, the Calculator's data and tiles, Upload quotes, Download Excel, the negotiation parts' helpers, and Right cost's CSS. Was FE-Calculator until 7 Dec 2026; its history before that is below (FE-Calculator's, which also covered Mills, What-if and Uploads).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Fixes after the cold review (13 Dec 2026, branch look14-b; not merged)

- Right cost's ⓘ (made once and reused) is closed as the page is left (an address change away from Right cost, or found detached when the head is drawn again), so it never comes back open and its listeners on the document go with it.
- Checked: checks/rcviews_browser.py (opened, the page left by its address, closed on coming back).

## The one page frame on Right cost (13 Dec 2026, branch look14-b, look review package B; not merged)

- GP: Right cost had no breadcrumb and no ⓘ. renderRightCost now draws the crumb (Home › Right cost) over the title, and an ⓘ
  beside the title with what the page is (made once and moved into each new head, so an opened ⓘ stays open while the list
  is drawn again). "+ New cost" keeps its place on the tab row on a phone (IA v3 Q4).
- Checked: rcviews_browser.py (g-rc) reads the crumb and the ⓘ.

## The Columns panel stays open when Right cost's list is drawn again (13 Dec 2026, branch claude/project-thread-uk0rgw, PR 95; GitHub's browser 5/6)

- **Why:** GitHub's browser 5/6 failed on main (since 524765b) and on PR 95: checks/all_uploads_browser.py waited 60 s for
  `.colpanel` after the Buyer's click on Right cost's Columns rail. The cause was the app: the list is drawn again whenever
  late figures arrive (the cost groups, the quote alerts, the statuses, the 30 s looks), and each drawing replaced the table's
  box with the open Columns panel inside it. A drawing that landed within a few ms of the click took the panel away before
  the check saw it, and nothing opened it again. A person could see the same: the panel vanishing as the figures came in.
  It did not happen locally because the timing differs there.
- **web/pages/rightcost-shared.js renderRightCost:** an open Columns panel (on a computer) is moved into the new table's box,
  as the one table already does for the other list pages (web/pages/rightcost-table.js paint). Nothing else changes.
- **Check:** checks/rcviews_browser.py (section g-rc) opens Columns, draws the list again and checks for one panel in the new
  box with the same columns. Without the fix it reads `[0, False, []]`.

Checked: a render forced 0 ms after the Columns click in the uploads section, without the fix: ".colpanel never appeared",
the same as on GitHub. With the fix: ALL OK. Section g-rc with the fix ALL OK, without it MISMATCH. Shard 5/6 (setup,
package_e, f25, p2, suppliers, ordergroups, g-rc, uploads, blocks) ALL OK. ruff ALL OK.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- Group items' Coming soon look moved to FE-Kit's one rule for every tab not built yet.

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2, group "home" (10 Dec 2026, branch look-g1 from claude/look-1796912143; GP approved after the cold UI/UX review; not merged)

Group items (not built) looks disabled: faint, no hover fill; "Coming soon" still shows only on hover or a click (the
shell's soonOn). The ladder's labels are 12/500 in sentence case (were 11.5/700 upper case). On a phone the active tab is
not scrolled into view yet: the tab row is the shell's (`rcTabStrip`, FE-Shell), left to step 1.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3, part G: Right cost (9 Dec 2026, branch claude/peaceful-gates-22pf80-t5-rightcost; GP's spec docs/specs/ia-v3.md part G and answers 2, 3, 6, 7, 11-14, 17, 18, 41; not merged)

The page's head is the plain heading "Right cost" (GP's answer 7): the path, the class menu, the tiles, the price basis line and the buttons over the list are gone on every tab (part G3; the basis is behind the Should-cost header's ⓘ, the buttons in the ⋮). The Mills tab is gone (its block FE-RightCost-Mills and its files removed, part G1; Mills stays in Download Excel; Conversion price by construction leaves the screen, GP's answer 18). What-if has its own ⋮ with Download Excel (GP's answer 2). Checked: check_browser 2-calc, g-rc.

## IA v3 part H: Upload quotes opens Bulk upload (9 Dec 2026, branch claude/peaceful-gates-22pf80-t6-screens; GP's spec docs/specs/ia-v3.md part H; not merged)

Upload quotes (`calcUpload`) now opens New cost > Bulk upload (FE-BulkUpload) instead of its own dialog; the dialog and its
import check table (`calcCheckTable`) are gone. The column form for a mill's own layout is kept here as
`calcColumnsForm(m, name, onGo)`, which Bulk upload shows on drop, and the template link as `calcTemplateLink`. The dialog's
old rules in rightcost-shared.css are left as they were (another track's tidy). Checked: check_browser 2-calc, uploads.

## Each page its own style file (7 Dec 2026, branch claude/page-styles-179666801320071; GP's rule "each page has its own style file"; not merged)

`web/pages/calculator.css` and `web/pages/nego.css` (this block's, mixing the rules of several pages) are cut into one file
per page, each rule moved as it was: `rightcost-shared.css` (this block: the head and tabs, the tiles, the actions, Upload
quotes, and every rule two or more pages use), `rightcost-whatif.css`, `rightcost-desk.css`
(FE-NegoDesk), `uploads.css`, `plan.css`, `rightcost-item.css` (FE-Fabric-Page), `rightcost-meeting.css`,
`rightcost-club.css`. A selector list naming two pages' parts is cut into each page's part, the same declarations. The
shell links them where the two files were, Uploads' first (its rules must come before the shared phone rules that win over
them), so no rule changed its place against a rule it meets. Checked: every page's screenshots, a computer and an iPhone 13
(and the meeting sheet printed), the same pixel for pixel before and after, and every element's computed style the same.

## One block per page (7 Dec 2026, branch split-rc; GP's decision "one block per page"; not merged)

GP: each page its own front-end block, its code moved as is. FE-Calculator is split: `web/pages/rightcost-calc.js` became `rightcost-shared.js` (this block: the data, the tiles, Upload quotes, Download Excel, the tabs' body, What-if's request body and sign that Download Excel reads too), `rightcost-mills.js` (FE-RightCost-Mills), `rightcost-whatif.js` (FE-RightCost-WhatIf), and the fabric's cost break-up went to `rightcost-item.js` (FE-Fabric-Page); `uploads.js` is FE-RightCost-Uploads. From `rightcost-nego.js` this block took `negoWhenShown`, `negoRival`, `negoSupplierLink` and the helpers the pages #meeting and #club share (`shown`, `notYet`, now `RP_RC`). The Right cost page's head and tabs, drawn by the shell's render() in `web/rightcost.js`, moved here as `renderRightCost(main)`. `calculator.css` and `nego.css` are this block's (they mix the pages' rules). Nothing a person sees or does changed.

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

The tiles (`rightcost-calc.js`): Current quotes, Quotes above the range, Rs above the top of the range (with the Rs above should-cost + freight beside), each one definition from the server, and each opens the rows behind it (the list's filter "In the totals", as the alerts' link). Mills: older quotes, above the range sure, Rs above the top of the range, Rs above should-cost + freight, labelled for what each is against.
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Part F3-B, the table tool on the small lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

Right cost's Mills tab (the mills, and the conversion price by construction) and the Uploads page (the uploads, the mills' rate cards and the layouts kept) in the shared table, held in the browser: sort, search, Columns…, Export as shown (`POST /api/lists/rightcost/download` and `POST /api/lists/uploads/download`), a phone's cards as before, the view kept; a mill's row opens its rows on the Items tab as its name did. The settings card is a form and stays one. Checked: check_browser sections f3b and 2-calc (Uploads on a computer: a row each, the check reading rows or cards).

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Clear (Right cost > Uploads) asks in the one confirm box, its button red (was a native confirm()).

## Part F2, GP's additions (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f2)

Upload quotes: "Priced a kilo" tick; on the check, the mill's rate card (and its earlier sheets'), the freight added to ex-mill
prices, the basis, the template used, each row's sheet notes; the mapping asks for a template name. Right cost: the basis over
the list; columns "C2FO price Rs/m" and "From the mill's sheet" (hidden while empty). Uploads: the mills' rate cards, the
layouts kept, and an admin's settings (price basis, C2FO %, who sees the new tabs). The Negotiation desk, Mills, What-if and
Uploads wait for the feature switch (admins first). What-if opens at yarn +5% and has "A new price for one count" (each
count in use, its placeholder today's price x the move); Download Excel has "One workbook: Range, Cost lines, Quotes, Rate
card". Checked: check_browser 2-calc, computer and iPhone 13.

## Part F2, the Calculator (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f2)

GP: Right cost becomes the bulk-upload calculator; the old Bulk upload page and the saved fabric list are retired into it. Upload quotes over every Right cost tab: the file, the mill, the receiving plant, the terms ticked (freight included, GST excluded by default; GST % when included), Check the file (each row kept, not costed or left out, and why), then Keep. A sheet in neither layout shows one drop-down per field (the tool's guess chosen; YD/NYD and 100% cotton can be a whole sheet's), and the choice is remembered for the mill (GP: missing inputs must not block). Tiles: fabrics costed, quotes above the range, Rs at stake (tool sure / unsure, lakh and crore), the average gap. Download Excel: range, Negotiate first, mills, what-if, the desk, in fixed formats. Mills and What-if tabs (yarn -25..+40%, conversion -20..+30%, a rise asked tested). `#uploads`: every upload with its terms, its file and the rows as uploaded; Clear and Clear all for an admin. `?new=bulk` and `#bulk` open Upload quotes. Checked: check_browser 1 and 2-calc (computer and iPhone 13), check_server calculator_checks.

## Before: FE-Bulk

This note was FE-Bulk's (New cost > Bulk upload: a mill sheet or the RightPrice template added to the fabric list, its rows, alerts and removal; `web/pages/bulk.js`, `web/pages/bulk.css`, deleted in part F2). No section of the old PROGRESS.md was about that block alone: see [Architecture since 26 Nov](FE-Shell.md#architecture-since-26-nov-read-before-touching-the-front-end) (FE-Shell).

## Part F2 stage two: iFactory v2 (GP's order of 3 Dec 2026)

What-if is iFactory's steps 1-5: (1) the move (yarn by a % or + Rs a kilo on every count, a count's new price, conversion)
and the switch "Overhead and margin stay the same in rupees (recommended)", on by default; (2) the mill's flat % claim, with
the red line; (3) the result for every fabric, Yarn kg/m and the justified rise, Download (CSV) and Download Excel; (4) a rise
asked on one fabric; (5) the index-linked clause: a reference index (or typed by hand), base date (blank: each fabric's order
date), base index, index date, index now, band, and the band rule (as set, or chosen); its verdict and a table; "Add a
reference index" and its readings for whoever edits rates. A Right cost fabric's Negotiation tab has "Mill's own cost
break-up" (the mill's Rs a metre per line, the gap red where the mill is higher and green where lower, "Lines given" totals,
"Save with <mill>'s quote"). Mills has "Conversion price by construction" under the mills' table. Upload quotes checks
before saving: "What this file holds" (each sheet), each row New, Updates yours, Repeat or Error with its should-cost, and
"Import N rows" (off at 0). On a phone the Items tab shows the list alone (the tiles on the other tabs, the actions in ⋮) and
the title and the four tabs share one row, so five rows come up above the bar.
