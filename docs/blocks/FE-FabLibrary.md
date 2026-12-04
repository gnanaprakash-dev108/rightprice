# FE-FabLibrary: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-fablibrary). Purchases > Fab library: every PLM fabric code, found by its code, with its construction, Fab group and purchases; a new list uploaded.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Part F3-A, one table tool on the big lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision: grow Right cost's table into one shared table tool and use it on the five big lists (Right cost's list, the Supplier list, the Fab groups, Purchase lines, the Fab library). No figure, rule or permission changed; the desktop side panel is as it was. The Fab library's codes are the shared table (`web/library.js`), under Find a code: every code from the start (it used to wait for a search), searched, filtered (bought or not), sorted by code or by purchases on the server, paged, the purchases' figures as columns to tick (lines, metres, last price, last bought), Export as shown (`GET /api/fab-library/download`). The code typed exactly still comes first. A phone shows cards. Checked: check_browser section f3 and sections 1, 2-library.

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

Fab library: Purchases' tabs under the crumb, and "Purchase codes to complete" with the Excel download
(`/api/purchases/plm-missing`).

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Also in other notes and the history

Sections that mention this block's files (`library.js`):

- [Front-end split (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-split; GP approved)](FE-Shell.md#front-end-split-1-dec-2026-branch-claudesleepy-dirac-dknzrp-split-gp-approved) (FE-Shell)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
