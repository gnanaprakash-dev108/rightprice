"""Dated yarn rates (stage 5): the table yarn_rate_dated (db/005_dated_rates.sql), read and written through the data
layer. A costing on a date with no dated rate uses today's yarn rates and says so for each yarn.

What the rate of a month is, and who may enter one, is decided in rules/dated.py; this module only keeps the rows.
"""
import json
import threading

import store

COLS = ["id", "yarn_key", "valid_from", "rate", "low", "high", "entries", "basis", "source", "detail", "entered_by",
        "entered_at", "removed_at", "removed_by", "removed_why"]
_memo = {"key": None, "table": {}}
_lock = threading.Lock()


def version():
    """What the dated rates are at: the screens' memory keys on it."""
    return store.get().version("dated")


def _now():
    return store._now()


def _row(r):
    d = dict(zip(COLS, r))
    d["month"] = str(d["valid_from"])[:7]
    try:
        d["detail"] = json.loads(d["detail"] or "{}")
    except ValueError:
        d["detail"] = {}
    for k in ("rate", "low", "high"):
        d[k] = None if d[k] is None else float(d[k])
    return d


def rows(include_removed=False):
    """Every dated rate, by yarn and month (the removed and replaced ones too, when asked)."""
    where = "" if include_removed else " WHERE removed_at IS NULL"
    with store.get().tx() as c:
        return [_row(r) for r in c.all(f"SELECT {', '.join(COLS)} FROM yarn_rate_dated{where} ORDER BY yarn_key, valid_from, id")]


def table():
    """The dated rates in force: {yarn key: {'YYYY-MM': row}}. Read again only when they have changed."""
    key = version()
    with _lock:
        if _memo["key"] == key:
            return _memo["table"]
    out = {}
    for r in rows():
        out.setdefault(r["yarn_key"], {})[r["month"]] = r
    with _lock:
        _memo.update(key=key, table=out)
    return out


def add(entries, who="", keep=None):
    """Add dated rates, in one transaction. Each entry: yarn_key, month ('YYYY-MM'), rate, low, high, entries, basis,
    source, detail (a dict). An active rate for the same yarn and month is marked replaced and kept, unless keep(row, entry)
    says it must stay (then the entry is not added). Returns (added, kept back): the rows added, and the entries not
    added because of keep."""
    added, held = [], []
    with store.get().tx(write="dated") as c:
        for e in entries:
            vf = e["month"] + "-01"
            old = [_row(r) for r in c.all(f"SELECT {', '.join(COLS)} FROM yarn_rate_dated WHERE yarn_key = %s AND valid_from = %s "
                                          "AND removed_at IS NULL ORDER BY id", (e["yarn_key"], vf))]
            if keep and any(keep(o, e) for o in old):
                held.append(e)
                continue
            for o in old:
                c.run("UPDATE yarn_rate_dated SET removed_at = %s, removed_by = %s, removed_why = 'replaced' WHERE id = %s",
                      (_now(), who or "", o["id"]))
            c.run("INSERT INTO yarn_rate_dated (yarn_key, valid_from, rate, low, high, entries, basis, source, detail, entered_by, entered_at) "
                  "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                  (e["yarn_key"], vf, float(e["rate"]), None if e.get("low") is None else float(e["low"]),
                   None if e.get("high") is None else float(e["high"]), int(e.get("entries") or 1), e["basis"], e["source"],
                   json.dumps(e.get("detail") or {}, default=str), who or "", _now()))
            added.append(e)
    return added, held


def remove(rate_id, who=""):
    """Take one dated rate out (kept, marked removed). Returns how many were taken out (0 or 1)."""
    with store.get().tx(write="dated") as c:
        return c.run("UPDATE yarn_rate_dated SET removed_at = %s, removed_by = %s, removed_why = 'removed' "
                     "WHERE id = %s AND removed_at IS NULL", (_now(), who or "", int(rate_id))).rowcount


def add_within(c, entries, who=""):
    """Dated rates added in the caller's transaction (c: a cursor of store.tx(write="rates")), so a month's prices and the yarn
    master's rates are written together or not at all (Yarn prices by month, R2 and R6, GP 14 Dec 2026). Takes the dated rates'
    own lock (always after the rates' lock: no writer takes them the other way round) and moves their version on, as
    tx(write="dated") does. An active rate for the same yarn and month is marked replaced and kept. Returns how many were added."""
    st = store.get()
    c.run("SELECT pg_advisory_xact_lock(%s)", (st.LOCK_KEY + 1 + store.KINDS.index("dated"),))
    for e in entries:
        vf = e["month"] + "-01"
        c.run("UPDATE yarn_rate_dated SET removed_at = %s, removed_by = %s, removed_why = 'replaced' "
              "WHERE yarn_key = %s AND valid_from = %s AND removed_at IS NULL", (_now(), who or "", e["yarn_key"], vf))
        c.run("INSERT INTO yarn_rate_dated (yarn_key, valid_from, rate, low, high, entries, basis, source, detail, entered_by, entered_at) "
              "VALUES (%s, %s, %s, NULL, NULL, 1, %s, %s, %s, %s, %s)",
              (e["yarn_key"], vf, float(e["rate"]), e["basis"], e["source"], json.dumps(e.get("detail") or {}, default=str), who or "", _now()))
    c.run("UPDATE store_state SET version = version + 1 WHERE kind = 'dated'")
    return len(entries)


def months_with_rates(c=None, leave_out=()):
    """Every month ('YYYY-MM') any yarn has a dated rate in, oldest first; leave_out: sources whose rates do not count (Yarn
    prices by month leaves out the Rs 1 rows a costing added, rules/yarn_prices.py COSTING)."""
    q = ("SELECT DISTINCT substr(valid_from, 1, 7) FROM yarn_rate_dated WHERE removed_at IS NULL"
         + (" AND NOT (COALESCE(source, '') = ANY(%s))" if leave_out else "") + " ORDER BY 1")
    args = (list(leave_out),) if leave_out else ()
    if c is not None:
        return [r[0] for r in c.all(q, args)]
    with store.get().tx() as c2:
        return [r[0] for r in c2.all(q, args)]
