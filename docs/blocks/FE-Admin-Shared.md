# FE-Admin-Shared: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-admin-shared). What the four admin pages share (`web/pages/admin-shared.js`). Until 7 Dec 2026 this was FE-Admin, the four pages in one file (`web/pages/admin.js`): its history below is of all four.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Cold review fixes, track 5 (13 Dec 2026, branch look13-track5-admin; not merged)

Fixes from the cold review: the list of names (kept 30 s) is let go at once when Users and roles saves a change (RP_ADM.forgetNames), so a rename shows on Change record straight after. Checked: check_browser admin (the new Users and roles check).

## New look, track 5 (13 Dec 2026, branch look13-track5-admin; GP approved the build on 13 Dec 2026; not merged)

RP_ADM gains btn (Web Awesome's button; its words for a screen reader in a visually hidden part, as wa-button passes no aria-label), names, whoText and whoNode (a person's name from GET /api/users where known, the e-mail in its hover) and waReady (the components in before a table with them fits its columns).

Look only: no figure, rate or rule changed. Checked: ruff, node --check, tools/blocks_check.py, check_browser for these blocks; screenshots at 1366 x 800 and an iPhone 13.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

`web/pages/admin.js` split into one file per page, moved as is: `admin-audit.js` (FE-Admin-ChangeRecord), `admin-errors.js` (FE-Admin-ErrorLog), `admin-switches.js` (FE-Admin-Switches), `admin-health.js` (FE-Admin-Health); the helpers they share (when, failed, shut) here in `admin-shared.js`, read as `window.RP_ADM`.

## Part F0, the foundation (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f0)

- **New pages** (`#audit`, `#errors`, `#switches`, `#health`), each the standard list (a heading, one plain line, a
  table with a filter); shown only to those who may see Users and roles (the four buttons under the user icon,
  `web/access.js`); only Feature switches has buttons (Switch on/off, Back to default; for those who may manage users).
  Loaded by one line in `web/rightcost.html`; the block names in `web/pages/blocks.js`.
- **Checked:** check_browser section "admin": an admin sees the four entries, switches `rate_limits` on the page and finds
  it in the change record, each page drawn on a computer and an iPhone 13 with no error and nothing sideways; a buyer has
  no entries and gets 403 from the addresses. The four pages are in the smoke test.
