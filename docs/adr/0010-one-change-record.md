# 0010 One change record (audit_log) for every admin change

Status: Accepted, part F0, 3 Dec 2026. Files: `db/031_audit_flags_errors.sql`, `data_foundation.py`, `foundation/audit.py`.

**Decision.** `audit_log` (made for users and roles in db/003) becomes the one record: who, when, what kind of thing
(entity), which one, the action, and what it was and became (JSON). It is only added to. It is written in the same
transaction as the change wherever there is one, so a change and its record land together. Recorded now: app settings,
freight rates, supplier locations, freight template uploads, order types, the purchase-series deletion, users and roles,
feature switches. Rate tables need no row: every save of the rate master is a version of its own.

**Consequences.** Admins read it on Settings and account > Change record; the AI assistant through `change_record`. A new
admin write should call `foundation.audit.record(...)` with its transaction.
