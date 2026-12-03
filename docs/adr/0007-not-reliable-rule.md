# 0007 Unreliable should-costs are never set against a price

Status: Accepted, the recheck of 2 Dec 2026 and F1 round 7 (pull request 56). Code: `rules/fab_groups.py`, `route_note`.

**Decision.** A code costed on another route than its own dye method (its pattern says print on a Piece Dyed or Yarn Dyed
fabric) has an unreliable should-cost: it is shown as "not reliable" with the reason and is never used in a mill-vs-should
figure, a group's should-cost, or to clear a purchase (such a purchase is judged against the range's top alone). When half
or more of a group's costed codes are unreliable, the group's should-cost is withheld altogether.

**Consequences.** Fewer figures, but none a buyer could be caught out by in a meeting with the mill.
