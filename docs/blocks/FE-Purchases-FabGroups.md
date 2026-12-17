# FE-Purchases-FabGroups: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-purchases-fabgroups). Purchases > Fab groups: every Fab group (#groups), and the admin merge.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## The count stays (17 Dec 2026, branch claude/project-thread-a0atyo; GP's 17 Dec 2026 plan "Market prices like a trading app", stage 1; not merged)

The count of groups stays under the tabs (a node to FE-Purchases-Shared's head, which moves words behind the ⓘ).

## Dec 11 job, part J (12 Dec 2026, branch dec11-t5-purchases; GP's Purchases as Order / Fabric / Supplier, J4 and J9-J13)

- Purchases › Fabric › Fabric group: the title Purchases, the crumb "Purchases › Fabric group", the browser tab "Fabric group · Purchases".

Checked: check_server ordergroups and access, check_browser ordergroups (and the title and crumb checks moved to the new names), blocks_check, ruff, node --check.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- While its list loads it shows its title and the tab row (as when loaded).

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

One line (the count) under the title; the how-it-works words behind the ⓘ. The table fills the page's width. The merge note moved into an ⓘ.

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## The block split (7 Dec 2026, branch split-pur; GP approved: one front-end block a page)

Made from FE-Purchases (web/purchases.js), moved as is: nothing a person sees or does changed. Its earlier history is in [FE-Purchases-Shared](FE-Purchases-Shared.md).
