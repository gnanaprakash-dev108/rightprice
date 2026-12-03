"""The SQL of part F0's tables (db/031_audit_flags_errors.sql): the record of admin changes (audit_log, made generic),
the feature switches (feature_flag) and the error log (error_log). The rules are in foundation/ (audit.py, flags.py,
errors.py); nothing here decides anything.

These writes move no page's figures, so they take no writer's lock and no version (store.LOCKS_WITH: None, set below):
an audit row or an error row must land even while a long job holds its kind's lock."""
import json

import store

AUDIT, FLAGS, ERRORS = "audit", "flags", "errors"
for _k in (AUDIT, FLAGS, ERRORS):
    store.LOCKS_WITH.setdefault(_k, None)       # a write of its own: no lock of a kind, no version moved

AUDIT_COLS = ("id", "at", "who", "action", "subject", "detail", "entity", "entity_id", "before", "after")
ERROR_COLS = ("id", "at", "request_id", "source", "method", "path", "status", "error_type", "message", "trace", "who")


def _dicts(c, sql, params=()):
    cur = c.run(sql, params).cur
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def _j(v):
    return None if v is None else json.dumps(v, default=str, sort_keys=True)


# ------------------------------------------------------------------ audit_log
def add_audit(c, at, who, entity, entity_id, action, before=None, after=None, detail=None):
    c.run("INSERT INTO audit_log (at, who, action, subject, detail, entity, entity_id, before, after) "
          "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
          (at, who or "", action, str(entity_id), json.dumps(detail or {}, default=str), entity, str(entity_id), _j(before), _j(after)))


def audit_rows(c, limit=200, entity="", entity_id="", before_id=None, since=""):
    where, args = [], []
    if entity:
        where.append("entity = %s")
        args.append(entity)
    if entity_id:
        where.append("entity_id = %s")
        args.append(entity_id)
    if before_id:
        where.append("id < %s")
        args.append(int(before_id))
    if since:
        where.append("at >= %s")
        args.append(since)
    sql = f"SELECT {', '.join(AUDIT_COLS)} FROM audit_log" + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY id DESC LIMIT %s"
    rows = _dicts(c, sql, args + [int(limit)])
    for r in rows:
        for k in ("detail", "before", "after"):
            try:
                r[k] = json.loads(r[k]) if r[k] else None
            except ValueError:
                pass
    return rows


def audit_entities(c):
    return [(e, n) for e, n in c.all("SELECT entity, count(*) FROM audit_log GROUP BY entity ORDER BY entity")]


# ------------------------------------------------------------------ feature_flag
def flags(c):
    return {r["name"]: r for r in _dicts(c, "SELECT name, enabled, changed_at, changed_by, note FROM feature_flag")}


def set_flag(c, name, enabled, at, who, note=""):
    c.run("INSERT INTO feature_flag (name, enabled, changed_at, changed_by, note) VALUES (%s, %s, %s, %s, %s) "
          "ON CONFLICT (name) DO UPDATE SET enabled = EXCLUDED.enabled, changed_at = EXCLUDED.changed_at, "
          "changed_by = EXCLUDED.changed_by, note = EXCLUDED.note", (name, bool(enabled), at, who or "", note or ""))
    _moved(c)


def clear_flag(c, name):
    c.run("DELETE FROM feature_flag WHERE name = %s", (name,))
    _moved(c)


def _moved(c):
    """The switches' counter (store_state 'flags', db/031) moves with every change, as each kind's version does."""
    c.run("UPDATE store_state SET version = version + 1 WHERE kind = %s", (FLAGS,))


# ------------------------------------------------------------------ error_log
def add_error(c, row):
    cols = [k for k in ERROR_COLS if k != "id" and k in row]
    c.run(f"INSERT INTO error_log ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))})", [row[k] for k in cols])


def errors(c, limit=100, since=""):
    if since:
        return _dicts(c, f"SELECT {', '.join(ERROR_COLS)} FROM error_log WHERE at >= %s ORDER BY id DESC LIMIT %s", (since, int(limit)))
    return _dicts(c, f"SELECT {', '.join(ERROR_COLS)} FROM error_log ORDER BY id DESC LIMIT %s", (int(limit),))


def error_counts(c, since):
    return c.one("SELECT count(*), max(at) FROM error_log WHERE at >= %s", (since,))


def trim_errors(c, older_than, keep):
    """Rows older than `older_than` go, and all but the newest `keep`. Returns how many went."""
    n = c.run("DELETE FROM error_log WHERE at < %s", (older_than,)).cur.rowcount
    top = c.one("SELECT id FROM error_log ORDER BY id DESC OFFSET %s LIMIT 1", (int(keep),))
    if top:
        n += c.run("DELETE FROM error_log WHERE id <= %s", (top[0],)).cur.rowcount
    return n
