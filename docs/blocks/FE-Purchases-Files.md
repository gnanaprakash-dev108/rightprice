# FE-Purchases-Files: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-purchases-files). Purchases > Purchase files: the admin upload (#purchase-files).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

Who uploaded each purchase file and who settled each disagreement: the name, the e-mail in its hover (RP.kit.byWho). Look only on the pages: no figure, rate or costing rule changed.

## Fixes after the cold review (13 Dec 2026, branch look13-stage2)

- The DELETE box: a plain text box until Web Awesome is in (or for good if it never comes), then Web Awesome's, named by its own label (out of sight); never swapped while being typed in. Its buttons through RP_PUR.waBtn (plain first).

Checked: the browser sections 1c, 2-calc, 2-supplier, 2-groups, 2-library, 2-files, f25 and g-rc; blocks_check; ruff; node --check.

## The new look (13 Dec 2026, branch look13-track4-purchases)

- Its own style file (web/pages/purchases-files.css). Tiles: one key figure and one short line, the rest behind an ⓘ. Upload, Read them again, the dry run, Delete, Keep / Take and Show the first as Web Awesome buttons; the DELETE word box a wa-input. The uploads' table hugs its columns. The file box and its words (FILE BOX, TOO BIG) are unchanged.
- check_browser: Upload clicked as a wa-button; the review of f733785's wording check reads the page's text whole (the tile's detail is behind its ⓘ).

Checked: check_browser.py on these blocks (RIGHTPRICE_CHECK_BLOCKS), blocks_check, ruff, node --check; screenshots on made-up data at 1366 x 800 and an iPhone 13.

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

One line under the title; who may upload, the SAP columns and how the files are read moved behind the ⓘ. The purge note moved into an ⓘ.

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## The block split (7 Dec 2026, branch split-pur; GP approved: one front-end block a page)

Made from FE-Purchases (web/purchases.js), moved as is: nothing a person sees or does changed. Its earlier history is in [FE-Purchases-Shared](FE-Purchases-Shared.md).
