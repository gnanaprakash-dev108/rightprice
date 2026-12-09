# FE-Market-CottonIn: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-market-cottonin). Cotton prices > Bring in prices (`#cotton-in`, `web/pages/cotton-in.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## IA v3 part D, Market prices (9 Dec 2026, branch claude/peaceful-gates-22pf80-t2-market; docs/specs/ia-v3.md D1-D11, picture 02, check round 36; not merged)

A block of its own: the form to add a Shankar-6 price moved here from Cotton prices as it was (date, Rs per candy, source; POST /api/cotton), for do:edit_rates; once saved, Cotton prices opens. Checked: check_browser 2-prices, package_d, market (a Viewer sees no Bring in tab).
