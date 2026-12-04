# FE-CreateCost: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-createcost). New cost > Create cost: one fabric costed step by step, with what may be typed, its rates, the waterfall, "Paid for similar cloth", Print and Add to list.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. `web/pages/cost.js`: comments only (made-up fabric codes).

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

An optional "GSM on the spec sheet (g/m²)" in the step Name and compare (20 to 1,000; never costed): the result shows it beside the worked-out weight, with a warning past 5% either way to check the EPI, PPI and counts (`gsm_check` from `POST /api/cost`). Add to list keeps it, so the fabric's page shows it too. Checked: check_server part p2.

## Also in other notes and the history

Sections that mention this block's files (`cost.js`, `cost.css`):

- [Front-end split (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-split; GP approved)](FE-Shell.md#front-end-split-1-dec-2026-branch-claudesleepy-dirac-dknzrp-split-gp-approved) (FE-Shell)
- [UI package E: the phone app follows Mailhub's (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiE)](FE-Shell.md#ui-package-e-the-phone-app-follows-mailhubs-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uie) (FE-Shell)
- [UI package C: phones and offline (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiC)](FE-Shell.md#ui-package-c-phones-and-offline-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uic) (FE-Shell)
- [Architecture since 26 Nov (read before touching the front end)](FE-Shell.md#architecture-since-26-nov-read-before-touching-the-front-end) (FE-Shell)
- [UI package A: Right cost made readable (30 Nov, branch claude/sleepy-dirac-dknzrp-uiA)](FE-RightCost-List.md#ui-package-a-right-cost-made-readable-30-nov-branch-claudesleepy-dirac-dknzrp-uia) (FE-RightCost-List)
- [UI package B: numbers that could mislead a buyer (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiB)](BE-RightCost.md#ui-package-b-numbers-that-could-mislead-a-buyer-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uib) (BE-RightCost)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
