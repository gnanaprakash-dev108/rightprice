# FE-Fabric-Page: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-fabric-page). A fabric's page: its tabs (Item, Costing, Negotiation), the quick view from the list, the negotiation tracker and the draft to the mill.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

No section of the old PROGRESS.md was about this block alone, and none names its files; see [docs/HISTORY.md](../HISTORY.md).

## Part P2, the review of 3394deb (4 Dec 2026, PR 62, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Every mill's quote: the quote as the mill wrote it with its unit and terms, the label of the price basis used, "Above the lowest" for sure quotes only and, for an unsure one, why it is not compared. Checked: check_browser section p2.

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

The Costing tab keeps its cost groups and adds every cost line under them (`costLines`, from `GET /api/costs/lines`): how each is worked out (" x " shown as " × "), Rs a metre and its share of the should-cost, then the should-cost a kilo, the worked-out weight beside the spec sheet's (typed on Create cost, else the Fab library's PLM weight; a warning past 5% either way) and the yarn a metre, warp + weft = total. The Negotiation tab has "Every mill's quote" (`quotesCard`, `GET /api/costs/quotes`): each mill's latest quote of the code and its Items group as cards, on the should-cost's terms, the lowest marked only among the quotes the tool is sure of. Removing a tracker step asks in the one confirm box (it was a two-tap "Sure?"). Checked: check_server part p2, check_browser section p2 (computer and iPhone 13).
