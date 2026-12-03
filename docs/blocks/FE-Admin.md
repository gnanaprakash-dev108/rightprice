# FE-Admin: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-admin). The admin's foundation pages under Settings and account: Change record, Error log, Feature switches, Database health (`web/pages/admin.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Part F0, the foundation (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f0)

- **New pages** (`#audit`, `#errors`, `#switches`, `#health`), each the standard list (a heading, one plain line, a
  table with a filter); shown only to those who may see Users and roles (the four buttons under the user icon,
  `web/access.js`); only Feature switches has buttons (Switch on/off, Back to default; for those who may manage users).
  Loaded by one line in `web/rightcost.html`; the block names in `web/pages/blocks.js`.
- **Checked:** check_browser section "admin": an admin sees the four entries, switches `rate_limits` on the page and finds
  it in the change record, each page drawn on a computer and an iPhone 13 with no error and nothing sideways; a buyer has
  no entries and gets 403 from the addresses. The four pages are in the smoke test.
