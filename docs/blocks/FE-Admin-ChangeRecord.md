# FE-Admin-ChangeRecord: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-admin-changerecord). Settings and account > Change record (`#audit`, `web/pages/admin-audit.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## New look, track 5 (13 Dec 2026, branch look13-track5-admin; GP approved the build on 13 Dec 2026; not merged)

Change record on the one table (RP.table with the rows held in the browser), no sideways scroll of the page; Who by name where known (the e-mail in its hover); the counts of each kind and "The newest 500 are shown" behind the ⓘ; filters What, Change, Who.

Look only: no figure, rate or rule changed. Checked: ruff, node --check, tools/blocks_check.py, check_browser for these blocks; screenshots at 1366 x 800 and an iPhone 13.

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

One line under the title; the full lead and the method behind the ⓘ.

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Admin-Shared](FE-Admin-Shared.md).
