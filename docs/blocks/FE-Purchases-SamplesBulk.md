# FE-Purchases-SamplesBulk: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-purchases-samplesbulk). Purchases > Samples vs bulk (#samples).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Fixes after the cold review (13 Dec 2026, branch look13-stage2)

- The pickers are named by their own label (out of sight), not by a name on the host that does not reach the box; size "s". By Fab group / By mill: the picked one's pressed state reaches the inner button a screen reader reads.
- check_browser (1c): the view buttons' pressed state and the Mill picker's name, as a screen reader reads them.

Checked: the browser sections 1c, 2-calc, 2-supplier, 2-groups, 2-library, 2-files, f25 and g-rc; blocks_check; ruff; node --check.

## The new look (13 Dec 2026, branch look13-track4-purchases)

- Its own style file (web/pages/purchases-samples.css). By Fab group / By mill are two buttons in the toolbar (no second tab row under Purchases' own); the pickers are Web Awesome selects once its components are in (the page draws again then; before, or offline, today's select). Tiles: one key figure and one short line. Tables hug their columns.
- check_browser: By mill tapped as a wa-button.

Checked: check_browser.py on these blocks (RIGHTPRICE_CHECK_BLOCKS), blocks_check, ruff, node --check; screenshots on made-up data at 1366 x 800 and an iPhone 13.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- No change to the page: section 1 of check_browser now checks its tab row (Check tags: 1 added).

Checked: blocks_check ALL OK.

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

One line under the title; the lead and the notes below the tables behind the ⓘ.

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## The block split (7 Dec 2026, branch split-pur; GP approved: one front-end block a page)

Made from FE-Purchases (web/purchases.js), moved as is: nothing a person sees or does changed. Its earlier history is in [FE-Purchases-Shared](FE-Purchases-Shared.md).
