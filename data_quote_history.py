"""The quote history's table (db/060_quote_history.sql, part F2.5): every quote a mill gives for a code, kept as it came in,
after Clear too. Only SQL: what it means is rules/quote_history.py. Every function takes the cursor of a transaction opened
with store.get().tx()."""
import json

KIND = "desk"               # store.KINDS: written with the Negotiation desk (its sync), under the desk's lock
COLS = ("id, quote_id, code, mill_key, mill, items_group, quoted_on, price, price_written, metres, upload, facts, recorded_at, recorded_by, "
        "owner_email")


def _dicts(c, sql, params=()):
    cur = c.run(sql, params).cur
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def kept_ids(c):
    return {r[0] for r in c.all("SELECT quote_id FROM quote_history")}


def add(c, q, who, at):
    """One quote, once (a quote_id already kept is left as it was), with its line's owner (db/180: '' nobody's)."""
    c.run("INSERT INTO quote_history (quote_id, code, mill_key, mill, items_group, quoted_on, price, price_written, metres, upload, facts, "
          "recorded_at, recorded_by, owner_email) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (quote_id) DO NOTHING",
          (str(q["quote_id"]), q["code"], q.get("mill_key") or "", q.get("mill") or "", q.get("items_group") or "", q.get("quoted_on") or "",
           q.get("price"), q.get("price_written"), q.get("metres"), q.get("upload") or "", json.dumps(q.get("facts") or {}, default=str), at, who or "",
           str(q.get("owner_email") or "").strip().lower()))


def of_code(c, code):
    out = _dicts(c, f"SELECT {COLS} FROM quote_history WHERE code = %s ORDER BY id", (str(code),))
    for r in out:
        r["facts"] = json.loads(r["facts"] or "{}")
    return out
