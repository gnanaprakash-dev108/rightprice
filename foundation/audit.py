"""One record of every admin change (part F0, 3 Dec 2026): who, when, what kind of thing (entity), which one
(entity_id), what was done (action), and what it was and became (before, after: JSON). Kept in audit_log (db/003, made
generic by db/031), beside the users' and roles' own rows, and only added to. Read on Settings and account > Change
record (admins), at GET /api/admin/audit, and by the AI assistant's tool change_record.

Use it from a rule that changes something an admin would want to look back on:
    from foundation import audit
    audit.record("freight_rate", lane, "rate added", before=None, after=row, who=who, c=c)
Inside the rule's own transaction (c given), the record is kept with the change or not at all. Without c it is written
on its own, after the change, and a failure to write it never undoes the change or fails the request: it goes to the
error log instead (foundation/errors.py). `who` left out: the signed-in person of the request (foundation/context.py).

What writes here (docs/blocks/BE-Platform.md keeps the list): app settings (Calculation settings, Create cost checks),
freight rates and factory locations, order types, the deletion of the series not kept, users and roles (data_users.py),
feature switches. The rate master needs none: every save is a version of its own (rate_version), as are dated yarn
rates, exchange rates and Fab group merges (each kept with who and when in its own table)."""
import store
import data_foundation as dfd
from foundation import context

ENTITIES = {
    "setting": "Calculation settings and Create cost checks",
    "freight_rate": "Freight rates",
    "supplier_location": "Factory locations of supplier codes",
    "order_type": "Order types",
    "purchase_purge": "Purchase lines deleted for good",
    "user": "People let in",
    "role": "What each role may do",
    "feature_flag": "Feature switches",
}


def record(entity, entity_id, action, before=None, after=None, who=None, c=None, detail=None):
    """Keep one change. Returns True when it was written (with c: when the statement ran)."""
    who = context.who.get() if who is None else who
    at = store._now()
    if c is not None:
        dfd.add_audit(c, at, who, entity, entity_id, action, before, after, detail)
        return True
    try:
        with store.get().tx(write=dfd.AUDIT) as c2:
            dfd.add_audit(c2, at, who, entity, entity_id, action, before, after, detail)
        return True
    except Exception as e:          # the change stands; the missing record is itself an error to see
        from foundation import errors
        errors.note(e, source="background: audit record", path=f"{entity}/{entity_id}")
        return False


def rows(limit=200, entity="", entity_id="", before_id=None, since=""):
    limit = max(1, min(1000, int(limit or 200)))
    with store.get().tx() as c:
        out = dfd.audit_rows(c, limit, str(entity or ""), str(entity_id or ""), before_id, str(since or ""))
        kinds = dfd.audit_entities(c)
    return {"rows": out, "entities": [{"entity": e, "label": ENTITIES.get(e, e), "rows": n} for e, n in kinds],
            "more": len(out) == limit, "note": "Every admin change, newest first: who, when, what it was and what it became. Only added to."}
