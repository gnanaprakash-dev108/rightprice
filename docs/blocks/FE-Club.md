# FE-Club: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-club). Club orders (`#club`, `#club/<an Items group>`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Look v2, step 2, group "home" (10 Dec 2026, branch look-g1 from claude/look-1796912143; GP approved after the cold UI/UX review; not merged)

The figures' line stays under the title; how it is worked out is behind the ⓘ.

## One block per page (7 Dec 2026, branch split-rc; GP's decision "one block per page"; not merged)

Split from FE-NegoDesk (GP: each page its own front-end block, its code moved as is): the page's code, moved as it was from `web/pages/rightcost-nego.js` to `web/pages/rightcost-club.js`; the helpers it shares with #meeting (`shown`, `notYet`) are `RP_RC` in `rightcost-shared.js`. Its history before this is [FE-NegoDesk.md](FE-NegoDesk.md).
