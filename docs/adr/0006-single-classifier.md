# 0006 One classifier for every verdict

Status: Accepted, the recheck of 2 Dec 2026 (part F1). Code: `rules/fab_groups.py` `classify`.

**Context.** The group pages' sentences, tiles, tables and totals each worked out "above the range" on their own, and could
contradict one another.

**Decision.** Each bulk purchase of the period is put in exactly one bucket by one function: "well" above the bar (by the
settings' minimum % and rupees), "slight", "under its own should-cost", or "within the range". The bar is the higher of
the range's top and the code's own reliable should-cost plus freight. Every sentence and count is worked out from these
buckets alone.

**Consequences.** A page can never say two different things about the same purchase. Any new figure about "above the
range" must read the buckets, not recompute them.
