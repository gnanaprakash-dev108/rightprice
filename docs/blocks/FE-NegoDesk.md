# FE-NegoDesk: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-negodesk). Right cost's Negotiation desk tab (since 7 Dec 2026; until then also Plan purchases, the meeting sheets and club orders, now FE-Purchases-Plan, FE-Meeting and FE-Club).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Plain words on Right cost and New cost (16 Dec 2026, branch claude/plain-words; GP's "Stage 4"; not merged)

GP: "the build needs to be bridged to humans in a simple way without compromising the result". Only the words a person reads change: no stored value, API field, filter or saved-view key, upload template column, assistant answer or figure. The desk: Upload group (heading, search words, empty state), "Not sure: ..." for "Tool unsure: ...", each code's "highest you should pay" for walk-away. Checked: the browser checks of these blocks.

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

Last changed (table and card) and each change in History: the name, the e-mail in its hover (RP.kit.byWho); "someone" as before when the viewer may not see who. Look only on the pages: no figure, rate or costing rule changed.

## Look v2, step 2, group "home" (10 Dec 2026, branch look-g1 from claude/look-1796912143; GP approved after the cold UI/UX review; not merged)

Meeting sheet (a link) looks and sits as the buttons beside it: not underlined, centred, the same height; the desk bar's
links likewise. The download line 12 px (was 12.5).

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3, part G: Right cost (9 Dec 2026, branch claude/peaceful-gates-22pf80-t5-rightcost; GP's spec docs/specs/ia-v3.md part G and answers 2, 3, 6, 7, 11-14, 17, 18, 41; not merged)

The desk's ⋮ holds the Negotiation pack (page:pack) and Download Excel, today's menu (GP's answers 2 and 3). Checked: check_browser g-rc.

## One block per page (7 Dec 2026, branch split-rc; GP's decision "one block per page"; not merged)

GP: each page its own front-end block, its code moved as is. This block is now the Negotiation desk tab alone: the desk's part F2.5 (its links, ladders and re-quote count) moved as it was from `web/pages/rightcost-nego.js` to the end of `web/pages/rightcost-desk.js`; the pages #meeting and #club are FE-Meeting and FE-Club, Plan purchases FE-Purchases-Plan, a fabric's ladder and quote history FE-Fabric-Page, the shared helpers FE-RightCost-Shared. Nothing a person sees or does changed.

## Part P1, the cold review of PR 68 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`web/pages/rightcost-nego.js`: "Rival offers ..." is said once (above the ladder; the ladder's words without it); the meeting sheet's sums say the quotes above the range without metres apart.
Checked: check_browser p1 (the card says it once).

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

The ladder's walk-away subtitle says when it stops at the top of the range (the rival above its own range) or when no quote is sure; the rival not counted ("Rival offers Rs X (not counted: why)") and the quotes set aside, on the ladder card and the meeting sheet; the desk's columns named for what they are against, Rs above the top of the range beside.
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Part F3-B, the table tool on the small lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

The Negotiation desk, the meeting sheets' mills and quotes to re-quote, and a fabric's quote history in the shared table, held in the browser (their answers read as before): sort by a heading, the search, Status, Step, Mill and Against the range on the desk, Columns…, Export as shown (`POST /api/lists/rightcost/download`), a phone's cards (the desk's with its step, status, remarks and buttons, as before), the view kept. The desk's and the history's order is the server's until a heading is clicked. Left as they are: a mill's meeting sheet (a printable A4 page with a box per fabric for the agreed price: a form, not a list), the counter ladder (three figures), and each club's table of its codes (a breakdown inside the club's card, two or three rows). Checked: check_browser sections f3b and f25 (its meeting list's "3 fabrics" read from the mill's row or card).

The first cold review of F3-B: the desk's Status filter tests the status itself (an agreed row shows "Agreed at Rs …"); a saved Mill no longer on the desk is dropped from the view.

## Part F2.5, the cold review of PR 63 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

The meeting sheet's agreed-price box is off for a row with no tracker row of its own mill, saying why; the quote history's
reason also shows its notes ("Can't tell whether its yarn rates moved: ..."). Checked: check_browser f25.

## Part F2.5, the desk's ladders, meeting sheets and club orders (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

`web/pages/rightcost-nego.js` and `web/pages/nego.css` (loaded by rightcost.html after rightcost-desk.js). The Negotiation
desk gets a bar (Meeting sheets, Club orders, the count of quotes to re-quote), each row's ladder under its codes, and a
Meeting sheet button. New pages: `#meeting` (each mill, and the quotes to re-quote with their reason) and `#meeting/<mill>`
(the sheet: Print on A4, Download Excel, the agreed prices typed and saved with the meeting's date), `#club` and
`#club/<Items group>`. On a phone the sheet is one fabric under another, the boxes a finger high, the club table as cards.
Checked: check_browser f25.

## Part F2, the Calculator (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f2)

One row per Items group and mill, kept for good and shared: step (Sourcing leads, Negotiate, Confirm), status (Open, Negotiation completed; Agreed by an admin), remarks, History (who and when), Draft (a mail and a WhatsApp in GP's voice, nothing sent), Agree / Open again for an admin. A table on a computer, cards on a phone (controls 44 px). Plan purchases under Purchases: one row per fabric code and mill, with its history and a download. Checked: check_browser 1 and 2-calc.
