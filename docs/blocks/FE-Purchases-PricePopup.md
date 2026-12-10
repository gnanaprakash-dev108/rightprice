# FE-Purchases-PricePopup: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-purchases-pricepopup). The price popup (price over time for one fabric code), opened from anywhere, and Right cost's Fab group cell.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

The should-cost footnote moved into an ⓘ beside "Purchases of this code".

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## The block split (7 Dec 2026, branch split-pur; GP approved: one front-end block a page)

Made from FE-Purchases (web/purchases.js), moved as is: nothing a person sees or does changed. Its earlier history is in [FE-Purchases-Shared](FE-Purchases-Shared.md).
