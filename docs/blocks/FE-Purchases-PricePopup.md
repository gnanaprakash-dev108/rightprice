# FE-Purchases-PricePopup: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-purchases-pricepopup). The price popup (price over time for one fabric code), opened from anywhere, and Right cost's Fab group cell.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## The new look (13 Dec 2026, branch look13-track4-purchases)

- The tiles: one figure and one short line each, the rest behind an ⓘ beside the label; Open Fab group and Close as Web Awesome buttons. The popup's own markup (.pdialog, its × and its history step) is as it was. check_browser clicks Open Fab group as a wa-button.

Checked: check_browser.py on these blocks (RIGHTPRICE_CHECK_BLOCKS), blocks_check, ruff, node --check; screenshots on made-up data at 1366 x 800 and an iPhone 13.

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

The should-cost footnote moved into an ⓘ beside "Purchases of this code".

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## The block split (7 Dec 2026, branch split-pur; GP approved: one front-end block a page)

Made from FE-Purchases (web/purchases.js), moved as is: nothing a person sees or does changed. Its earlier history is in [FE-Purchases-Shared](FE-Purchases-Shared.md).
