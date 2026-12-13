# FE-Users: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-users). Users and roles (`#users`): who may use RightPrice and what each role may do.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Cold review fixes, track 5 (13 Dec 2026, branch look13-track5-admin; not merged)

Fixes from the cold review: after a name or role is changed the focus stays on that person's box or drop-down (it jumped to the top of the page); who did a change reads through FE-Admin-Shared's one reading (RP_ADM.whoText / whoNode), so "<e-mail> via Claude" shows the name with its "via Claude"; a saved change lets go of the admin pages' list of names, so Change record shows a new name at once. Checked: check_browser admin (new check: each Web Awesome control's name for a screen reader, the focus kept, the new name in the change record; it fails on the code before the fix), 3, package_d, connector, rates; ruff; blocks_check.

## New look, track 5 (13 Dec 2026, branch look13-track5-admin; GP approved the build on 13 Dec 2026; not merged)

Users and roles: the one page frame (breadcrumb, title with its ⓘ, one line; the three paragraphs of the status, the always-admins and the app setting behind the ⓘ). Add a person with Web Awesome's text boxes, drop-down and Add button (its note behind an ⓘ). People and the record of changes on the one table (RP.table with the rows held in the browser: like and exact search, "Showing X of Y records", the sort, Role and Access filters, the Columns panel, a phone's cards); a person's name and role are Web Awesome's boxes in their cells; "Switch off" on one line. Added, Last change and Who show the person's name where the list knows it, the e-mail in its hover. What each role may do stays a sheet of tick boxes (Web Awesome's), its permission column kept in view sideways, its Save and Discard at its head. Every behaviour, request and permission check unchanged (look only). On a phone a person's card keeps its boxes inside the card (no box cut at the right edge).

Look only: no figure, rate or rule changed. Checked: ruff, node --check, tools/blocks_check.py, check_browser for these blocks; screenshots at 1366 x 800 and an iPhone 13.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- The ⓘ beside "What each role may do" is named "About what each role may do".

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

The roles grid's note moved into an ⓘ beside "What each role may do". Headers are 12 px, not uppercase; no weight 800, no 10 px or half-pixel sizes.

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

The Users and roles page's code moved, as is, out of `web/access.js` into `web/pages/users.js`, and its look out of `web/access.css` into `web/pages/users.css`. `web/access.js` (who this person is, what they may do, the menus hidden by role) and `web/access.css` (a page not open to the role) are FE-Shell's now.

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Switching a person off or on asks in the one confirm box (was a two-tap "Sure?"). Checked: check_browser section p2 (the box itself).

## Also in other notes and the history

Sections that mention this block's files (`access.js`, `access.css`):

- [UI package E: the phone app follows Mailhub's (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiE)](FE-Shell.md#ui-package-e-the-phone-app-follows-mailhubs-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uie) (FE-Shell)
- [UI package C: phones and offline (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiC)](FE-Shell.md#ui-package-c-phones-and-offline-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uic) (FE-Shell)
- [Architecture since 26 Nov (read before touching the front end)](FE-Shell.md#architecture-since-26-nov-read-before-touching-the-front-end) (FE-Shell)
