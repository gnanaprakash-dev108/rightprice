# FE-Purchases-FabGroup: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-purchases-fabgroup). Purchases > Fab group: one Fab group's page (#group/<code>).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Fixes after the cold review (13 Dec 2026, branch look13-stage2)

- Freight not set: a small "Freight not set" warning tag beside the title. On paper, what is behind the title's ⓘ (what the group is, the freight basis, the method) is printed under it again, and each tile's detail under the tile. Buttons plain until Web Awesome is in (RP_PUR.waBtn).

Checked: the browser sections 1c, 2-calc, 2-supplier, 2-groups, 2-library, 2-files, f25 and g-rc; blocks_check; ruff; node --check.

## The new look (13 Dec 2026, branch look13-track4-purchases)

- Its own style file at last (web/pages/purchases-fab-group.css; CLAUDE.md "each page has its own style file").
- The title first: what the group is (codes, dates), the freight basis and the method behind the ⓘ; the construction the one line under it. Club orders and print as Web Awesome buttons; Show all a Web Awesome button.
- Each tile: one key figure and one short line, the rest behind an ⓘ beside its label. Tables hug their columns; no empty box under the Returned to supplier table. No figure changed.

Checked: check_browser.py on these blocks (RIGHTPRICE_CHECK_BLOCKS), blocks_check, ruff, node --check; screenshots on made-up data at 1366 x 800 and an iPhone 13.

## Dec 11 job, part J (12 Dec 2026, branch dec11-t5-purchases; GP's Purchases as Order / Fabric / Supplier, J4 and J9-J13)

- A Fab group's page: the crumb "Purchases › Fabric group › <group>" (its title, the group, kept).

Checked: check_server ordergroups and access, check_browser ordergroups (and the title and crumb checks moved to the new names), blocks_check, ruff, node --check.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- The tab row under the title block; the range tile's method is behind an ⓘ beside its note (a tap or a key opens it; it was a hover on a plain line with an aria-label); the title's ⓘ is named "About Fab group <code>".

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

The footnote at the foot moved into the title's ⓘ; the chart caption and the two section notes into ⓘ. The range tile shows its short figure, the full words in a tooltip.

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## The block split (7 Dec 2026, branch split-pur; GP approved: one front-end block a page)

Made from FE-Purchases (web/purchases.js), moved as is: nothing a person sees or does changed. Its earlier history is in [FE-Purchases-Shared](FE-Purchases-Shared.md).
