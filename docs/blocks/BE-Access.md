# BE-Access: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-access). Who may use RightPrice and what each role may do; the one gate every request passes.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

PAGE_USES: Right cost reads `GET /api/costs/brief` (its permission page:rightcost, as the fabric's other addresses).
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

A new permission, `do:restore_rates` (go back to an earlier version of the rates), fixed to admins (FIXED). PAGE_USES: Right cost reads `GET /api/costs/lines`, `/quotes`, `/groups`; Prices reads `GET /api/rates/versions`. Checked: check_server's access part and part p2.

## Also in other notes and the history

Sections that mention this block's files (`access.py`):

- [Where things stand](../HISTORY.md#where-things-stand) (history)
