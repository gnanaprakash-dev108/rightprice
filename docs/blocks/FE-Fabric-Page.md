# FE-Fabric-Page: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-fabric-page). A fabric's page: its tabs (Item, Costing, Negotiation), the quick view from the list, the negotiation tracker and the draft to the mill.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Part F2.5, the counter ladder and quote history (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

A fabric's Negotiation tab shows its counter ladder (opening, aim, walk-away, in words too) and the quote history of
its code from every mill, the newest first, re-quote flags with their reason (from `web/pages/rightcost-nego.js`, called
from rightcost-item.js). Checked: check_browser f25.

No section of the old PROGRESS.md was about this block alone, and none names its files; see [docs/HISTORY.md](../HISTORY.md).
