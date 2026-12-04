# FE-Purchases: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-purchases). The purchase history: Purchase files, Purchase lines, the list of Fab groups and a Fab group's page, and the price popup (price over time for a code) opened from anywhere.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Part F3-A, the cold review of 3239262 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

Purchase lines: a filter chosen or typed but not yet applied is kept while the table draws itself again; "Clear filters" when the server refuses the filters. Fab groups: the merge box finds each group by its code exactly (`GET /api/groups?code=`). The count still says "1 group" (check_server's text check follows the new code; check_browser section f3 sees it). Checked: check_browser section f3, check_server part f3 and stage2.

## Part F3-A, one table tool on the big lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision: grow Right cost's table into one shared table tool and use it on the five big lists (Right cost's list, the Supplier list, the Fab groups, Purchase lines, the Fab library). No figure, rule or permission changed; the desktop side panel is as it was. The Fab groups and Purchase lines lists are the shared table (`web/purchases.js`). Fab groups: searched, filtered (bought in the last 12 months or not), sorted and paged on the server, Orders a column to tick, Export as shown (`GET /api/groups/download`); the merge box asks the server for the two names. Purchase lines: sorted by any heading on the server, paged by offset and limit, its own filters (folded) under the toolbar and kept in the address and in the saved view, Export as shown (`GET /api/purchases/lines/download` with the columns and the sort). Previous, Next and the "Download Excel (what is filtered)" link are gone: the table's paging and Export replace them. A phone shows both as cards. Checked: check_browser section f3, and sections 1, 2-groups, 2-files, phones, package_d (some selectors changed: see the CHECKS note).

## Part F2.5, club orders from a group's page (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

A Fab group's page has a "Club orders" button (to `#club/<the group>`) for those who may see Right cost. Checked:
check_server club (the route behind it).

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

The page's own confirm box is now the shell's one (`confirmBox`, its words in the page's styles); taking a file's figures or keeping the history's asks in it too (was a native confirm()).

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026): Samples vs bulk

GP: samples (321, M70) never in prices, but shown to learn from. Purchases > Fabric > **Samples vs bulk** (`#samples`, in
`web/purchases.js`): a Fab group (the most sampled first) and a mill: sample and bulk lines over time on the price popup's own
chart, the should-cost and the bulk median as lines; tiles (medians, samples against bulk); a table by mill
(`GET /api/purchases/samples`, `purchases.samples_vs_bulk`; MCP `samples_vs_bulk`).

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

Purchases has tabs **Order** (Purchase lines, Purchase files) · **Fabric** (Fab library, Fab groups) · **Supplier** (the
supplier list), drawn under every Purchases page's crumb (`purchTabs`, FE-Shell). Group numbers F0001; the search reads
Fab-0001 too; merge boxes say F0012. Purchase files shows the brain's progress and the series kept; an upload's page says how
many rows of other series were not kept. "Load the purchase orders that came with RightPrice" is gone. A mill's name links to
its page whenever the role may see it. The group page and the price popup state the freight basis and compare medians with
should-cost plus freight; the group page shows returns to the supplier.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Also in other notes and the history

Sections that mention this block's files (`purchases.js`, `purchases.css`):

- [Front-end split (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-split; GP approved)](FE-Shell.md#front-end-split-1-dec-2026-branch-claudesleepy-dirac-dknzrp-split-gp-approved) (FE-Shell)
- [UI package A: Right cost made readable (30 Nov, branch claude/sleepy-dirac-dknzrp-uiA)](FE-RightCost-List.md#ui-package-a-right-cost-made-readable-30-nov-branch-claudesleepy-dirac-dknzrp-uia) (FE-RightCost-List)
