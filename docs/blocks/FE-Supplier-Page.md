# FE-Supplier-Page: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-supplier-page). A supplier's page (#supplier/<a mill>), one mill, for the meeting with it.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Fixes after the cold review (13 Dec 2026, branch look13-stage2)

- Questions for the next meeting (S1): a rupee figure only on the first question of each purchase (the server's figure for it, a twin at the same price already added in by the server) and on the first question naming each quoted code (codes asked together, "the same holds for", summed); the other questions of the same purchase or code carry none, so no money is shown twice. A quoted question's code no longer said twice ("S-1: S-1: …").
- Freight not set: a small "Freight not set" warning tag beside the title (its words behind the ⓘ). On paper, what is behind the ⓘ is printed under the title again (the freight note, the other spellings, "As of", the method), and each tile's detail under the tile.
- Its buttons are plain until Web Awesome is in, or if it never comes (RP_PUR.waBtn, waIcon), then swapped in place; size "s".
- check_browser (2-supplier): the server's answer made up in the browser (a purchase asked in three questions with a twin; three quoted codes, two asked together): each purchase's and code's rupees shown once.

Checked: the browser sections 1c, 2-calc, 2-supplier, 2-groups, 2-library, 2-files, f25 and g-rc; blocks_check; ruff; node --check.

## The new look (13 Dec 2026, branch look13-track4-purchases; GP's live review of a supplier's page, 13 Dec 2026)

- The title first: the freight and GST note, the mill's other spellings and the "As of" line moved behind the ⓘ beside the title (the note sat above the title). One line under it: what was paid against should-cost.
- The header's actions are Web Awesome buttons (Draft a message to the mill, Meeting sheet with its address kept, print and "Show this mill's fabrics" as icon buttons).
- Each tile: one key figure (28/600) and one short line; the rest behind an ⓘ beside its label (RP_PUR.keyTile).
- Questions for the next meeting: a short numbered list; each question leads with its rupee figure in bold (a past purchase's rupees above the range; a quote's, from its row) and a short line, the whole question folded under "Details" (printed whole). No figure changed.
- Its own style file, web/pages/supplier-page.css. Tables hug their columns; no empty box under a short table.
- check_browser: the "apart:" words of the unsure Push are read in the tile's ⓘ as well as its line.

Checked: check_browser.py on these blocks (RIGHTPRICE_CHECK_BLOCKS), blocks_check, ruff, node --check; screenshots on made-up data at 1366 x 800 and an iPhone 13.

## Dec 11 job, part J (12 Dec 2026, branch dec11-t5-purchases; GP's Purchases as Order / Fabric / Supplier, J4 and J9-J13)

- A supplier's page: the crumb "Purchases › Suppliers › <mill>"; the note on a mill bought only in other units points to Purchases › Order.

Checked: check_server ordergroups and access, check_browser ordergroups (and the title and crumb checks moved to the new names), blocks_check, ruff, node --check.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- The crumb is FE-Kit's (its spaces round " › " were uneven); the tab row under the mill's title block; the title's ⓘ is named "About <the mill>". The crumb keeps the class noprint, as the old one had: the supplier page prints with no crumb (check_browser caught the crumb printing grey in dark).

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

The quotes footnote moved into the title's ⓘ. Crumb spaces fixed.

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## The block split (7 Dec 2026, branch split-pur; GP approved: one front-end block a page)

Made from FE-Suppliers (web/pages/rightcost-suppliers.js), moved as is: nothing a person sees or does changed. Its earlier history is in [FE-Suppliers](FE-Suppliers.md).
