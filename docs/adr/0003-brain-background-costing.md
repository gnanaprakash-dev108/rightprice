# 0003 The brain costs every purchase in the background

Status: Accepted, GP, 1 Dec 2026 (part F1, pull request 55). Code: `rules/brain.py`, `db/011_po_costing.sql`.

**Decision.** Every fabric code bought in the last 12 months is costed once, by a background job on a connection of its own,
and the result is kept in the database (`po_costing`). Pages only read kept costings; no page costs a purchase while a buyer
waits. A run starts a short while after anything it rests on changes (a purchase file, a Fab library upload, a rate or
setting) and is resumable: a costing kept is never costed twice.

**Consequences.** Pages stay fast as the history grows. Figures move all at once when a run ends (the version of
"costings" moves once). A failed run is now written to the error log (part F0, [0012](0012-monitoring-and-error-log.md))
and shown on Database health.
