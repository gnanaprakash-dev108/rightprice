"""The brain's tables (db/011_po_costing.sql): every purchase costed once and kept. Only SQL: what is costed, when and
how is rules/brain.py. Every function takes the cursor of a transaction opened with store.get().tx().

A costing (po_cost) is kept once for each distinct set of choices and order month on the rates in force, under its basis
(a SHA-256 of what it rests on); each fabric code bought (po_costing) points at one, with the verdict on its price paid."""
import json

import store

KIND = "costings"           # store.KINDS: the version moves once, when a run of the job ends
WORK = "costing_work"       # the job's writes: under the kind's lock, the version left as it is (store.LOCKS_WITH)
STATUS = "costing_status"   # a run's progress and signs of life: no lock, no version


def _chunks(items, n=500):
    items = list(items)
    for i in range(0, len(items), n):
        yield items[i:i + n]


def _dicts(c, sql, params=()):
    cur = c.run(sql, params).cur
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def _many(c, sql, rows):
    rows = [tuple(r) for r in rows]
    if rows:
        c.cur.executemany(sql, rows)


# ------------------------------------------------------------------ the costings, one for each distinct basis
def cost_bases(c):
    """Every basis held: {basis: whether it was costed (False: it failed, with an error)}."""
    return {b: err is None for b, err in c.all("SELECT basis, error FROM po_cost")}


def add_costs(c, rows, at):
    """rows: dicts with basis, month, choices, shown, res, error: costings worked out (a basis held already is kept)."""
    _many(c, "INSERT INTO po_cost (basis, month, choices, shown, res, error, costed_at) VALUES (%s, %s, %s, %s, %s, %s, %s) "
             "ON CONFLICT (basis) DO NOTHING",
          [(r["basis"], r["month"], json.dumps(r["choices"], sort_keys=True, default=str), None if r["shown"] is None else json.dumps(r["shown"], default=str),
            None if r["res"] is None else json.dumps(r["res"], default=str), r["error"], at) for r in rows])


def costs_shown(c):
    """{basis: {month, choices, shown, error}} for every costing a fabric code points at (what a row shows; not res)."""
    out = {}
    for b, month, ch, shown, err in c.all("SELECT p.basis, p.month, p.choices, p.shown, p.error FROM po_cost p "
                                          "WHERE p.basis IN (SELECT DISTINCT basis FROM po_costing WHERE basis IS NOT NULL)"):
        out[b] = {"month": month, "choices": json.loads(ch), "shown": json.loads(shown) if shown else None, "error": err}
    return out


def costs_res(c, bases):
    """{basis: (month, choices, res)} for these bases: what the brief reads."""
    out = {}
    for part in _chunks(sorted(set(bases))):
        for b, month, ch, res in c.all(f"SELECT basis, month, choices, res FROM po_cost WHERE basis IN {store._in(len(part))}", part):
            out[b] = (month, json.loads(ch), json.loads(res) if res else None)
    return out


def costs_full(c, bases):
    """{basis: {month, choices, shown, res, error}} for these bases, whether a code points at them or not (IA v3 F, answer
    26: the costings of a code's mills, before they are weighed into its one costing)."""
    out = {}
    for part in _chunks(sorted(set(bases))):
        for b, month, ch, shown, res, err in c.all(f"SELECT basis, month, choices, shown, res, error FROM po_cost WHERE basis IN {store._in(len(part))}", part):
            out[b] = {"month": month, "choices": json.loads(ch), "shown": json.loads(shown) if shown else None,
                      "res": json.loads(res) if res else None, "error": err}
    return out


def drop_unused_costs(c):
    """The costings no fabric code points at any more (the rates moved on, or a code's choices did)."""
    return c.run("DELETE FROM po_cost WHERE basis NOT IN (SELECT DISTINCT basis FROM po_costing WHERE basis IS NOT NULL)").cur.rowcount


# ------------------------------------------------------------------ the fabric codes bought
def index(c):
    """{fabric code: (basis, code_basis, verdict_basis)} of every code held."""
    return {code: (b, cb, vb) for code, b, cb, vb in c.all("SELECT fabric_code, basis, code_basis, verdict_basis FROM po_costing")}


CODE = ("fabric_code", "description", "supplier", "price", "metres", "po_lines", "basis", "problems", "extra", "code_basis")


def set_codes(c, rows, at):
    """rows: dicts with code, description, supplier, price, metres, po_lines, basis, problems, extra, code_basis: a code as
    bought and costed now (its verdict is worked out again)."""
    _many(c, f"INSERT INTO po_costing ({', '.join(CODE)}, verdict, verdict_basis, at) VALUES ({', '.join(['%s'] * len(CODE))}, NULL, NULL, %s) "
             "ON CONFLICT (fabric_code) DO UPDATE SET " + ", ".join(f"{k} = EXCLUDED.{k}" for k in CODE[1:]) + ", verdict = NULL, verdict_basis = NULL, at = EXCLUDED.at",
          [(r["code"], r["description"] or "", r["supplier"], r["price"], r["metres"], r["po_lines"], r["basis"], json.dumps(r["problems"] or []),
            json.dumps(r["extra"] or {}, default=str), r["code_basis"], at) for r in rows])


def drop_codes(c, codes):
    """Codes no longer bought in the period."""
    for part in _chunks(sorted(set(codes))):
        c.run(f"DELETE FROM po_costing WHERE fabric_code IN {store._in(len(part))}", part)


def set_verdicts(c, rows):
    """rows: (verdict dict or None, verdict_basis, code)."""
    _many(c, "UPDATE po_costing SET verdict = %s, verdict_basis = %s WHERE fabric_code = %s",
          [(None if v is None else json.dumps(v, default=str), vb, code) for v, vb, code in rows])


def codes(c):
    """{fabric code: {description, supplier, price, metres, po_lines, basis, problems, extra, verdict, verdict_basis}} of every code held."""
    out = {}
    for r in _dicts(c, f"SELECT {', '.join(CODE)}, verdict, verdict_basis FROM po_costing ORDER BY fabric_code"):
        r["problems"] = json.loads(r["problems"] or "[]")
        r["extra"] = json.loads(r["extra"]) if r["extra"] else {}
        r["verdict"] = json.loads(r["verdict"]) if r["verdict"] else None
        out[r.pop("fabric_code")] = r
    return out


# ------------------------------------------------------------------ the runs
def start_run(c, reason, at, runner, inputs):
    return c.one("INSERT INTO po_costing_run (reason, status, step, started_at, alive_at, runner, inputs) VALUES (%s, 'working', %s, %s, %s, %s, %s) "
                 "RETURNING id", (reason, "Starting", at, at, runner, inputs))[0]


def stop_stale(c, before, at):
    """Runs left 'working' by a process that stopped (no sign of life since `before`): marked 'stopped'. How many."""
    return c.run("UPDATE po_costing_run SET status = 'stopped', step = '', finished_at = %s WHERE status = 'working' AND "
                 "(alive_at IS NULL OR alive_at < %s)", (at, before)).cur.rowcount


def set_run(c, run_id, **fields):
    if fields:
        c.run(f"UPDATE po_costing_run SET {', '.join(k + ' = %s' for k in fields)} WHERE id = %s", list(fields.values()) + [run_id])


RUN = ("id, reason, status, step, started_at, finished_at, alive_at, runner, codes, costs_total, costs_new, costs_done, verdicts_new, "
       "seconds, error, inputs")


def last_fit(c):
    """The fit by fabric type of the last run that ended well (JSON text), or None."""
    r = c.one("SELECT fit FROM po_costing_run WHERE status = 'done' AND fit IS NOT NULL ORDER BY id DESC LIMIT 1")
    return json.loads(r[0]) if r else None


def runs(c, limit=10):
    return _dicts(c, f"SELECT {RUN} FROM po_costing_run ORDER BY id DESC LIMIT %s", (limit,))


def last_done(c):
    """The last run that ended well, or None."""
    r = _dicts(c, f"SELECT {RUN} FROM po_costing_run WHERE status = 'done' ORDER BY id DESC LIMIT 1")
    return r[0] if r else None


def counts(c):
    n = c.one("SELECT count(*), count(basis), count(verdict) FROM po_costing")
    return {"codes": n[0], "costed": n[1], "verdicts": n[2], "costings": c.one("SELECT count(*) FROM po_cost")[0]}
