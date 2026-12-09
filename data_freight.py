"""Freight rates by lane and the suppliers' factory locations (db/013_freight_rates.sql). Only SQL: what a rate is and how a
purchase line finds its own is rules/freight.py. Every function takes the cursor of a transaction opened with store.get().tx()."""
KIND = "freight"
RATE = "id, mill_group, supplier_code, location, plant, rs_per_kg, valid_from, note, updated_by, updated_at"


def _dicts(c, sql, params=()):
    cur = c.run(sql, params).cur
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def rates(c):
    """Every rate ever entered (a rate is never overwritten: a newer one holds from its own date), oldest first."""
    return _dicts(c, f"SELECT {RATE} FROM freight_rate ORDER BY valid_from, id")


def add_rates(c, rows, who, at):
    """rows: dicts with mill_group, supplier_code, location, plant, rs_per_kg, valid_from, note."""
    for r in rows:
        c.run("INSERT INTO freight_rate (mill_group, supplier_code, location, plant, rs_per_kg, valid_from, note, updated_by, updated_at) "
              "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)", (r["mill_group"], r["supplier_code"] or "", r["location"] or "", r["plant"],
                                                             float(r["rs_per_kg"]), r["valid_from"], r.get("note") or "", who or "", at))


def locations(c):
    return {r["supplier_code"]: r for r in _dicts(c, "SELECT supplier_code, location, updated_by, updated_at FROM supplier_location")}


def set_location(c, code, location, who, at):
    if location:
        c.run("INSERT INTO supplier_location (supplier_code, location, updated_by, updated_at) VALUES (%s, %s, %s, %s) "
              "ON CONFLICT (supplier_code) DO UPDATE SET location = EXCLUDED.location, updated_by = EXCLUDED.updated_by, updated_at = EXCLUDED.updated_at",
              (code, location, who or "", at))
    else:
        c.run("DELETE FROM supplier_location WHERE supplier_code = %s", (code,))


def lanes_bought(c, since=None, until=None):
    """Every (supplier as written, receiving plant) of the bulk lines that count (dated since..until when given: the 12
    months every page uses): lines, metres, the last order date."""
    import data_purchases as dp
    when, args = "", ()
    if since and until:
        when, args = " AND l.doc_date >= %s AND l.doc_date <= %s", (since, until)
    return c.all("SELECT l.supplier, COALESCE(l.plant, ''), count(*), sum(l.qty_m), max(l.doc_date) FROM purchase_line l "
                 f"WHERE l.removed_upload_id IS NULL AND l.fabric_id IS NOT NULL AND {dp._NOT_OUTLIER}{when} GROUP BY 1, 2 ORDER BY 1, 2", args)


# ------------------------------------------------------------------ Standard rates' default freight (IA v3 F4, db/090_mill_cards.sql)
DEFAULT = "id, rs_per_kg, valid_from, note, updated_by, updated_at"


def defaults(c):
    """Every default rate ever entered (never overwritten: a newer one holds from its own date), oldest first."""
    return _dicts(c, f"SELECT {DEFAULT} FROM freight_default ORDER BY valid_from, id")


def add_default(c, row, who, at):
    c.run("INSERT INTO freight_default (rs_per_kg, valid_from, note, updated_by, updated_at) VALUES (%s, %s, %s, %s, %s)",
          (float(row["rs_per_kg"]), row["valid_from"], row.get("note") or "", who or "", at))
