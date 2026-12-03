# 0004 Only purchase series 331/M33, 321/M70 and 930 are kept

Status: Accepted, GP, 1 Dec 2026 (part F1). Code: `rules/purchases.py` (`SERIES`).

**Decision.** The order type comes from the purchase-order number's series, not SAP's type: 331 and M33 are bulk, 321 and
M70 sample, 930 return to supplier (kept as a quality flag, never in prices). Every other series is not wanted: its lines
are left out of an upload, and those already held are deleted by an admin after a dry run and an Excel backup.

**Consequences.** Prices rest on bulk lines only; samples are shown apart (Samples vs bulk). The deletion is recorded in
the change record since part F0 (entity "purchase_purge").
