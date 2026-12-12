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


def kept_owners(c):
    """{quote id: its owner e-mail ('' nobody's)} of every quote kept."""
    return {r[0]: r[1] or "" for r in c.all("SELECT quote_id, owner_email FROM quote_history")}


def add(c, q, who, at):
    """One quote, once (a quote_id already kept is left as it was), with its line's owner (db/180: '' nobody's). A quote kept
    with no owner takes its line's owner when the line has one (a quote recorded before its line's owner was written)."""
    c.run("INSERT INTO quote_history (quote_id, code, mill_key, mill, items_group, quoted_on, price, price_written, metres, upload, facts, "
          "recorded_at, recorded_by, owner_email) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (quote_id) "
          "DO UPDATE SET owner_email = EXCLUDED.owner_email WHERE quote_history.owner_email = '' AND EXCLUDED.owner_email <> ''",
          (str(q["quote_id"]), q["code"], q.get("mill_key") or "", q.get("mill") or "", q.get("items_group") or "", q.get("quoted_on") or "",
           q.get("price"), q.get("price_written"), q.get("metres"), q.get("upload") or "", json.dumps(q.get("facts") or {}, default=str), at, who or "",
           str(q.get("owner_email") or "").strip().lower()))


def of_code(c, code):
    out = _dicts(c, f"SELECT {COLS} FROM quote_history WHERE code = %s ORDER BY id", (str(code),))
    for r in out:
        r["facts"] = json.loads(r["facts"] or "{}")
    return out


def others_by_row(c, email):
    """{(items group, mill key): (codes, the latest recorded_at)} of the quotes kept that are not this person's (H9: what a
    desk row's history may not show them)."""
    out = {}
    for g, k, code, at in c.all("SELECT items_group, mill_key, code, recorded_at FROM quote_history WHERE owner_email <> %s",
                                (str(email or "").strip().lower(),)):
        codes, last = out.get((g, k), (set(), ""))
        codes.add(str(code))
        out[(g, k)] = (codes, max(last, at or ""))
    return out


def own_codes_by_row(c, email):
    """{(items group, mill key): codes} of the quotes kept that are this person's (H9: the plan rows they may see)."""
    out = {}
    for g, k, code in c.all("SELECT items_group, mill_key, code FROM quote_history WHERE owner_email = %s", (str(email or "").strip().lower(),)):
        out.setdefault((g, k), set()).add(str(code))
    return out


def owners_of(c, quote_ids):
    """{quote id: owner e-mail} of these quote ids as the quote history last knew them (a line removed since)."""
    ids = [str(q) for q in quote_ids]
    if not ids:
        return {}
    marks = ", ".join(["%s"] * len(ids))
    return {str(q): o or "" for q, o in c.all(f"SELECT quote_id, owner_email FROM quote_history WHERE quote_id IN ({marks})", tuple(ids))}
