# FE-Market-BringIn: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-market-bringin). Prices > Bring in prices (`#intake`, `web/pages/intake.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## IA v3 part D, Market prices (9 Dec 2026, branch claude/peaceful-gates-22pf80-t2-market; docs/specs/ia-v3.md D1-D11, picture 02, check round 36; not merged)

Bring in prices: the three ways in as cards side by side (Upload a file, From a web page, From a price service; a page's address and the service's fields open behind their buttons), for do:edit_rates; then Data sources and Our mills' prices (with the price sites' data), moved here from the Yarn forecast in `web/pages/intake-yarn-data.js`, for page:forecast (`web/access.js`: either opens the page). `#forecast/sources` and `#forecast/mills` open `#intake/sources` and `#intake/mills`. Its own look in `web/pages/intake.css`. Checked: check_browser market (a Viewer sees Data sources and Our mills' prices, none of the three ways), 2-forecast.

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).
