"""The reference yarn indexes, their readings and the mills' own cost break-ups (db/022_yarn_claim.sql, part F2 stage two).
Only SQL: what they mean is rules/yarn_claim.py and rules/whatif.py. Every function takes the cursor of a transaction opened
with store.get().tx(); writes with write=KIND."""
import json

KIND = "desk"               # store.KINDS: written under the Negotiation desk's kind (the Calculator's own data)
INDEX = "id, name, kind, source, unit, basket, made_by, made_at"
READING = "id, index_id, on_date, value, source_note, by_whom, at"


def _dicts(c, sql, params=()):
    cur = c.run(sql, params).cur
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def indexes(c):
    out = _dicts(c, f"SELECT {INDEX} FROM yarn_index WHERE removed_at IS NULL ORDER BY name")
    for r in out:
        r["basket"] = json.loads(r["basket"] or "[]")
    return out


def add_index(c, name, kind, source, unit, basket, who, at):
    c.run("INSERT INTO yarn_index (name, kind, source, unit, basket, made_by, made_at) VALUES (%s, %s, %s, %s, %s, %s, %s)",
          (name, kind, source or "", unit or "", json.dumps(list(basket or [])), who or "", at))
    return c.one("SELECT id FROM yarn_index WHERE name = %s", (name,))[0]


def index_by_name(c, name):
    r = c.one("SELECT id FROM yarn_index WHERE lower(name) = lower(%s) AND removed_at IS NULL", (name,))
    return r[0] if r else None


def readings(c, index_id=None):
    where, params = (" AND index_id = %s", (index_id,)) if index_id is not None else ("", ())
    return _dicts(c, f"SELECT {READING} FROM yarn_index_reading WHERE removed_at IS NULL{where} ORDER BY index_id, on_date, id", params)


def add_reading(c, index_id, on_date, value, note, who, at):
    c.run("INSERT INTO yarn_index_reading (index_id, on_date, value, source_note, by_whom, at) VALUES (%s, %s, %s, %s, %s, %s)",
          (index_id, on_date, value, note or "", who or "", at))


def remove_reading(c, reading_id, who, at):
    return c.run("UPDATE yarn_index_reading SET removed_at = %s, removed_by = %s WHERE id = %s AND removed_at IS NULL",
                 (at, who or "", reading_id)).cur.rowcount


def dated_rates(c):
    """RightPrice's own dated yarn rates (yarn_rate_dated, stage 5): (yarn key, month, Rs/kg), oldest first."""
    return c.all("SELECT yarn_key, valid_from, rate FROM yarn_rate_dated WHERE removed_at IS NULL ORDER BY yarn_key, valid_from, id")


def breakups(c, row_key=None):
    where, params = (" WHERE row_key = %s", (row_key,)) if row_key else ("", ())
    out = _dicts(c, f"SELECT id, row_key, code, mill, lines, by_whom, at FROM mill_breakup{where} ORDER BY id", params)
    for r in out:
        r["lines"] = json.loads(r["lines"] or "{}")
    return out


def add_breakup(c, row_key, code, mill, lines, who, at):
    c.run("INSERT INTO mill_breakup (row_key, code, mill, lines, by_whom, at) VALUES (%s, %s, %s, %s, %s, %s)",
          (row_key, code or "", mill or "", json.dumps(lines, sort_keys=True), who or "", at))
