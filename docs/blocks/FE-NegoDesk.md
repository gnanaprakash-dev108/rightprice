# FE-NegoDesk: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-negodesk). Right cost's Negotiation desk tab and Purchases > Plan purchases.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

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
