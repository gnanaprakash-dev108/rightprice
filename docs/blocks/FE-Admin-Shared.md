# FE-Admin-Shared: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-admin-shared). What the four admin pages share (`web/pages/admin-shared.js`). Until 7 Dec 2026 this was FE-Admin, the four pages in one file (`web/pages/admin.js`): its history below is of all four.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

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
