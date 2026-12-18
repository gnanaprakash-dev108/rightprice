# FE-Fabric-Page: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-fabric-page). A fabric's page: its tabs (Item, Costing, Negotiation), the quick view from the list, the negotiation tracker and the draft to the mill.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## The Log tab as WFX's change log (18 Dec 2026, branch claude/project-thread-kysmiv; not merged)

GP, 18 Dec 2026, with WFX's item log as the picture: a line is one line forever; a correction of its inputs only adds to its
log. The Log tab is now a compact table, newest first: When · Action · Changed by · Field · From · To · Where (New cost, Check
the inputs, the upload's name). A switch on the tab row (All · Inputs · Status · Negotiation) is WFX's "Show log for". Each
save gives a row per input changed and a "Should-cost Rs/m" row (was → now, in bold); the oldest row is the line's Created.
On a phone each change is one short card (field, from → to, then when, who, where). Styles in rightcost-item.css (lg-*).
Checked: check_browser sections check-inputs (pictures log-desktop.png, log-phone.png) and 2-packageb.

## A shared line's page is read only (17 Dec 2026, branch claude/share-lines; not merged)

A line shared with the person shows "Shared by <Admin>" under its title; no Edit status and remarks, no Remarks action, no
steps recorded or removed, no alert marked seen, no mill break-up saved (lineCan). The Admin sees "Shared with: A, B".
Styles in rightcost-item.css. Checked: check_browser section share.

## Plain words on Right cost and New cost (16 Dec 2026, branch claude/plain-words; GP's "Stage 4"; not merged)

GP: "the build needs to be bridged to humans in a simple way without compromising the result". Only the words a person reads change: no stored value, API field, filter or saved-view key, upload template column, assistant answer or figure. The Item tab: Process, Weave type, "How sure is the figure" (Sure / Not sure), "Similar fabrics" (group F0019) for the Fab group row, "Quote above (or below) should-cost + freight, Rs on the order", "Today's rates" for the server's "Today's rates: the rate master in use", the quote alert "Mill's figures don't add up", Upload group, a quote history's upload "Added from New cost"; Check the inputs' Route box labelled Process. The Negotiation tab: "Counter offers, step by step", its walk-away step "Highest you should pay" (the server's words shown with the same word). New: one line of what to do under the verdict in the head (Push, Fair, Below, Ask break-up, Check quote, Not costed; .fp-todo in rightcost-item.css). Checked: the browser checks of these blocks.

## Check the inputs (16 Dec 2026, branch claude/check-inputs; GP's "Stage 2"; not merged)

GP: "when the mill quote is more than 10% off, I want to edit the inputs and save, then and there review and close it." A
Right cost line's page has Check the inputs (on the Item tab and in the head's actions): a panel on the Item tab with EPI,
PPI, finished width, reed space, warp and weft yarn (with the Ne the costing reads), weave, route, finish and the quote; the
mill sheet's own figure beside ours where the line came from one. A change recosts at once (POST /api/cost) and shows the
should-cost, verdict and gap before and after; Save updates this same line (POST /api/list/add with _id, its Log naming the
change "in Check the inputs"); Close with Input corrected, Mill is high or Agreed (Open again undoes it). Read only for
anyone but the line's owner and Admin. The head shows "Check first" on a line to check. Checked: check_browser section
check-inputs.

## Saving from New cost updates the same line (16 Dec 2026, branch claude/newcost-save-same-line; GP's "Stage 1"; not merged)

The Log tab also lists each choice changed in New cost ("EPI 162 → 150 (who, in New cost)"), and asks the server again
once the line's choices or should-cost change. Checked: check_browser section 2-fabric (a line's EPI changed and saved in New
cost: same address, status and remarks kept, toast, the page's figure, the Log entry).

## "Open in New cost" (16 Dec 2026, branch claude/project-thread-xn4h4t)

- GP (16 Dec 2026): the fabric page's "Open in Create cost" icon is renamed "Open in New cost" and opens the fabric in New cost (the S1-S64 page). On the fabric page only: the icon and its phone Actions menu item, the Costing and Negotiation tabs' buttons ("Open in New cost", "Full brief in New cost") and the notes that named Create cost. The list's quick view (drawn from this file) and other pages keep their words' words are unchanged.
- Checked: check_browser.py with RIGHTPRICE_CHECK_BLOCKS=FE-Fabric-Page, all OK (the icon opens the popup on its New cost tab at the row's should-cost; the four actions on a computer and a phone).

## The phone's money strip with freight (13 Dec 2026, branch look14-de, fix after the cold review)

- A fabric whose gap is against should-cost + freight also shows the "Should-cost + freight Rs/m" row (with its freight) in the phone's strip, as the Item tab does (the row now in moneyFields, shared by both), so the strip's figures add up. No figure or rule changed.
- Checked: check_browser.py `look14_de` (package_e section): a fabric-list row given a made-up freight in the browser only shows the four rows, equal to its Item tab. Its tags gain FE-Rates-Settings and FE-Market-FXIn (it opens Calculation settings and Bring in exchange rates).

## A phone's first screen shows the money (13 Dec 2026, branch look14-de, look review package E; GP approved)

- On a phone, under the verdict: the mill's quote (or the price paid), should-cost and the gap ("Against should-cost"), the same words and figures as the Item tab (one helper, moneyFields, feeds both). The head's icon buttons fold into one Actions menu (the shared menu: a bottom sheet on a phone). A computer is unchanged: icon buttons, no strip. No figure or rule changed.
- Checked: check_browser.py `look14_de` (package_e section): the strip on the first screen and equal to the Item tab, the menu's four actions at 44 px, Remarks from it; the computer's head unchanged.

## Fixes after the cold review (13 Dec 2026, branch look13-stage2)

- Status and Remarks (fpSelect, fpText) are named by their own label (out of sight): a name on the host, or a label outside, did not reach the box inside.
- Drawn again once Web Awesome is in only when the reader is not at work on the page (a control focused, or words typed in a box): nothing typed is lost and nothing asked again.
- checks/rcviews_browser.py (g-rc): Status and Remarks read by their names.

Checked: the browser sections 1c, 2-calc, 2-supplier, 2-groups, 2-library, 2-files, f25 and g-rc; blocks_check; ruff; node --check.

## The new look (13 Dec 2026, branch look13-track3-rightcost; not merged)

The page frame: FE-Kit's breadcrumb (links, as every page's), the tabs through FE-Kit's tab row (slides sideways on a
phone, the picked tab in view). Web Awesome's controls once its components are in (the page is drawn again then): Status
(wa-select) and Remarks (wa-input), Edit / Save / Discard, the brief's Create cost and Draft buttons, Mark seen, Open this
quote, the tracker's What happened (wa-select), its note (wa-input) and Record, the break-up's Save, the quick view's
Open and Open in Create cost. The figure boxes (the tracker's price, the mill's cost lines) stay plain boxes; the draft
pop-up is unchanged. Each section's own help is behind an ⓘ by its heading (the steps' "Kept on the server...", the cost
lines', how every mill's quote is set side by side, the quote history's re-quote rule), one short line left; the
costing notes 12 px (were 11). Every mill's quote and the quote history are sections of the tab, not cards holding cards
or a table tool; the break-up's table has no box of its own inside its card; the quote cards a little wider so their
labels do not break a word a line. Figures and requests unchanged. Checks: check_browser's package B steps set Status
and Remarks whichever kind they are (SET_VALUE, WA_SETTLED); calculator_browser clicks the break-up's Save either way. checks/f3b_browser.py `drawn` waits for Web Awesome before
counting a table: the page drawn again once it is in asks the quote history again, and on a busy machine the count
landed mid-draw (0 of 2 on an iPhone 13).

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. The step's date box starts on India's today; the Log tab writes times as "09 Dec 26 9:05 PM". Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## One block per page (7 Dec 2026, branch split-rc; GP's decision "one block per page"; not merged)

GP: each page its own front-end block, its code moved as is. The parts of a fabric's Negotiation tab drawn with the Calculator's switch moved as they were to the end of `web/pages/rightcost-item.js`: the counter ladder and the quote history (from `rightcost-nego.js`) and the mill's own cost break-up (from `rightcost-calc.js`). Nothing a person sees or does changed.

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

The Item tab shows Should-cost + freight Rs/m and the gap against the labelled basis, the opening and aim of a Push, Rs above the top of the range, Firm's words beside a placeholder, "Older quote". The Negotiation tab reads the brief from `GET /api/costs/brief` (at the tracker's price when there is one), so its basis is the card's and the ladder's (it used to cost without freight). Every mill's quote: the server's summary, the quotes that count apart from those set aside (with why), and the badge "Lowest" or "Lowest that counts" only where the server gives one.
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Part F2.5 with part P2: the Negotiation tab's cards together (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

Main's P2 (3536eb4) merged in. The Negotiation tab, top to bottom: the brief, F2.5's counter ladder (what to say), P2's
"Every mill's quote" side by side (today's quotes the walk-away is chosen from), the mill's own break-up, the tracker, then
F2.5's quote history (every quote of the code over time). One rule for which quotes count (`walkaway.rival_test`): P2's
"Lowest" and "above the lowest" use it as the walk-away does, so a stale or unsure quote is never Lowest; it carries a
"Stale" or "Tool unsure" tag and "Not compared: stale: quoted ..., N days ago: older than 90 days" (or "Not compared:
unsure: ..."). Checked: check_server p2 and walkaway, check_browser f25 and p2.

## Part F2.5, the counter ladder and quote history (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

A fabric's Negotiation tab shows its counter ladder (opening, aim, walk-away, in words too) and the quote history of
its code from every mill, the newest first, re-quote flags with their reason (from `web/pages/rightcost-nego.js`, called
from rightcost-item.js). Checked: check_browser f25.

No section of the old PROGRESS.md was about this block alone, and none names its files; see [docs/HISTORY.md](../HISTORY.md).

## Part P2, the review of 3394deb (4 Dec 2026, PR 62, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Every mill's quote: the quote as the mill wrote it with its unit and terms, the label of the price basis used, "Above the lowest" for sure quotes only and, for an unsure one, why it is not compared. Checked: check_browser section p2.

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

The Costing tab keeps its cost groups and adds every cost line under them (`costLines`, from `GET /api/costs/lines`): how each is worked out (" x " shown as " × "), Rs a metre and its share of the should-cost, then the should-cost a kilo, the worked-out weight beside the spec sheet's (typed on Create cost, else the Fab library's PLM weight; a warning past 5% either way) and the yarn a metre, warp + weft = total. The Negotiation tab has "Every mill's quote" (`quotesCard`, `GET /api/costs/quotes`): each mill's latest quote of the code and its Items group as cards, on the should-cost's terms, the lowest marked only among the quotes the tool is sure of. Removing a tracker step asks in the one confirm box (it was a two-tap "Sure?"). Checked: check_server part p2, check_browser section p2 (computer and iPhone 13).
