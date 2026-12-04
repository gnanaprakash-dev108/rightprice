# BE-Access: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-access). Who may use RightPrice and what each role may do; the one gate every request passes.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

A new permission, `do:restore_rates` (go back to an earlier version of the rates), fixed to admins (FIXED). PAGE_USES: Right cost reads `GET /api/costs/lines`, `/quotes`, `/groups`; Prices reads `GET /api/rates/versions`. Checked: check_server's access part and part p2.

## Also in other notes and the history

Sections that mention this block's files (`access.py`):

- [Where things stand](../HISTORY.md#where-things-stand) (history)
