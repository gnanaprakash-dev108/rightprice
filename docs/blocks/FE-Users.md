# FE-Users: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-users). Users and roles (`#users`): who may use RightPrice and what each role may do.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

The Users and roles page's code moved, as is, out of `web/access.js` into `web/pages/users.js`, and its look out of `web/access.css` into `web/pages/users.css`. `web/access.js` (who this person is, what they may do, the menus hidden by role) and `web/access.css` (a page not open to the role) are FE-Shell's now.

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Switching a person off or on asks in the one confirm box (was a two-tap "Sure?"). Checked: check_browser section p2 (the box itself).

## Also in other notes and the history

Sections that mention this block's files (`access.js`, `access.css`):

- [UI package E: the phone app follows Mailhub's (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiE)](FE-Shell.md#ui-package-e-the-phone-app-follows-mailhubs-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uie) (FE-Shell)
- [UI package C: phones and offline (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiC)](FE-Shell.md#ui-package-c-phones-and-offline-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uic) (FE-Shell)
- [Architecture since 26 Nov (read before touching the front end)](FE-Shell.md#architecture-since-26-nov-read-before-touching-the-front-end) (FE-Shell)
