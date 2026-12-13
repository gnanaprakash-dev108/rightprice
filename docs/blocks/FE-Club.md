# FE-Club: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-club). Club orders (`#club`, `#club/<an Items group>`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Fixes after the cold review (13 Dec 2026, branch look13-stage2)

- Each club's table has an id of its own (its Items group and mill), so no two tables on the page share one.

Checked: the browser sections 1c, 2-calc, 2-supplier, 2-groups, 2-library, 2-files, f25 and g-rc; blocks_check; ruff; node --check.

## The new look (13 Dec 2026, branch look13-track3-rightcost; not merged)

Each club is a section of the page (its heading on the section size, its words, a line between clubs) and its codes are in
the one table (the table tool, RP.grid: AG Grid on a computer with the toolbar, Columns and Export; a card each on a
phone), in place of a plain table in a bordered box inside the club's card (no card inside a card). The same columns and
figures; the "unsure" tag and where the metres come from kept in their cells. negotiate_browser waits for the table's rows.

## Look v2, step 2, group "home" (10 Dec 2026, branch look-g1 from claude/look-1796912143; GP approved after the cold UI/UX review; not merged)

The figures' line stays under the title; how it is worked out is behind the ⓘ.

## One block per page (7 Dec 2026, branch split-rc; GP's decision "one block per page"; not merged)

Split from FE-NegoDesk (GP: each page its own front-end block, its code moved as is): the page's code, moved as it was from `web/pages/rightcost-nego.js` to `web/pages/rightcost-club.js`; the helpers it shares with #meeting (`shown`, `notYet`) are `RP_RC` in `rightcost-shared.js`. Its history before this is [FE-NegoDesk.md](FE-NegoDesk.md).
