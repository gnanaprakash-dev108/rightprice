"""One mill key, once (part P1, GP's decision of 4 Dec 2026; the cold review of PR 68): the mill keys stored before part P1
kept SAP's vendor number ("1291088    MU KELLEY LOOMS" was keyed "1291088 mu kelley loom"), so a quote written SAP's way and
the purchase side's "Mu Kelley Looms" were two mills. rules/mills.mill_key now strips it; this step re-keys what was stored
that way with the very same function (never a SQL pattern of its own), once, at start.

- Which rows: a row whose stored key is exactly what the old rule gave for its stored name (mills._mill_base(name,
  strip=False)) and whose key by mills.mill_key differs: only rows keyed from a name in SAP's shape. A key learned from a
  name cut short, a mapping's "by:<who>", a name merely starting with a number: left as they are.
- Collisions (one mill under two vendor numbers, or a row already under the new key) merge into one row. On the desk the
  row that got furthest is kept (Agreed, then its step Confirm > Negotiate > Sourcing leads, then Negotiation completed >
  Open), then the latest change (updated_at, then the highest id); elsewhere the latest change (updated_at / saved_at). On the Negotiation desk the others' change history
  moves to it, their plan purchases point at it, an empty status note or agreed price is taken from the newest other that
  has one, and a "merged" line is written in its history; plan purchases merge the same way (their change history moves
  to the row kept); a mill's column mapping keeps the latest. The quote history and the rate cards are re-keyed (no rule
  makes them one row each). The purchase side's mill table is not touched: its keys were always made without the
  vendor number.
- Every change is in the change record (audit_log), who = "system: one mill key".
- Versioned like the SQL files: recorded in schema_migration as STEP once done, so it runs once; run again on its own
  result it changes nothing.
- All in one transaction, under the desk's lock and the lock of adding tables (the desk's version moves: cached desk
  pages are worked out again): on any error nothing is changed, the error is in the error log, and the app starts on the old
  keys (it is tried again at the next start). Never takes the store down."""
import json

from rules import mills

STEP = "070_one_mill_key.py"
WHO = "system: one mill key"


def _new_key(name):
    return mills.mill_key(name, {})


def _target(key, name):
    """The key this stored row moves to, or None when it stays."""
    if not name or key != mills._mill_base(name, strip=False):
        return None
    new = _new_key(name)
    return new if new and new != key else None


def _rank(r, at):
    return (str(r.get(at) or ""), int(r["id"]) if str(r.get("id") or "").isdigit() else 0)


def _progress(d):
    """How far a desk row got, in the desk's own order (rules/desk.py): Agreed, then the step (Confirm > Negotiate >
    Sourcing leads), then the status (Negotiation completed > Open)."""
    from rules import desk
    return (d.get("status") == desk.AGREED, desk.STEPS.index(d["step"]) if d.get("step") in desk.STEPS else -1,
            desk.STATUSES.index(d["status"]) if d.get("status") in desk.STATUSES else -1)


def _desk_rank(d):
    """The desk row kept of a merge: the one that got furthest, then the latest change (then the highest id)."""
    return (_progress(d),) + _rank(d, "updated_at")


def _dicts(c, table, cols):
    return [dict(zip(cols, r)) for r in c.all(f"SELECT {', '.join(cols)} FROM {table}")]


def rekey(c, who=WHO):
    """Re-key and merge in transaction c (the module's note); returns what changed: {table: [what, ...]}."""
    from foundation import audit
    done = {"nego_desk": [], "plan_purchase": [], "calc_mapping": [], "quote_history": [], "mill_rate_card": []}
    log = lambda table, rid, action, before, after: audit.record(table, str(rid), action, before=before, after=after, who=who, c=c)
    import store
    now = store._now()                              # the time as the app writes it (rules/desk.py's _now)

    # ---- the Negotiation desk: one row per Items group and mill
    desk = _dicts(c, "nego_desk", ["id", "items_group", "mill_key", "mill", "step", "status", "remarks", "agreed_price", "updated_at"])
    moving = {d["id"]: _target(d["mill_key"], d["mill"]) for d in desk}
    for g, new in {(d["items_group"], t) for d in desk for t in [moving[d["id"]]] if t}:
        group = [d for d in desk if d["items_group"] == g and (moving[d["id"]] == new or (d["mill_key"] == new and not moving[d["id"]]))]
        keep = max(group, key=_desk_rank)
        for d in sorted(group, key=_desk_rank, reverse=True):
            if d is keep:
                continue
            fill = {}
            if not (keep["remarks"] or "").strip() and (d["remarks"] or "").strip():
                fill["remarks"] = keep["remarks"] = d["remarks"]
            if keep["agreed_price"] is None and d["agreed_price"] is not None and _progress(d) >= _progress(keep):
                # an agreed price comes with the status and step it was agreed at: never an Open row with an agreed price
                for f_ in ("agreed_price", "status", "step"):
                    fill[f_] = keep[f_] = d[f_]
            for k_, v in fill.items():
                c.run(f"UPDATE nego_desk SET {k_} = %s WHERE id = %s", (v, keep["id"]))
            c.run("UPDATE nego_desk_change SET desk_id = %s WHERE desk_id = %s", (keep["id"], d["id"]))
            c.run("UPDATE plan_purchase SET desk_id = %s WHERE desk_id = %s", (keep["id"], d["id"]))
            c.run("INSERT INTO nego_desk_change (desk_id, at, by_whom, what, old, new) VALUES (%s, %s, %s, %s, %s, %s)",
                  (keep["id"], now, who, "merged", f"{d['mill']} ({d['mill_key']}), row {d['id']}, {d['status']}", f"{mills.display_name(keep['mill'])} ({new})"))
            c.run("DELETE FROM nego_desk WHERE id = %s", (d["id"],))
            log("nego_desk", d["id"], "merged into one mill", d, {"kept": keep["id"], "mill_key": new, **fill})
            done["nego_desk"].append(f"{d['id']} merged into {keep['id']}")
        if keep["mill_key"] != new:
            name = mills.display_name(keep["mill"])
            c.run("UPDATE nego_desk SET mill_key = %s, mill = %s WHERE id = %s", (new, name, keep["id"]))
            log("nego_desk", keep["id"], "re-keyed: one mill key", {"mill_key": keep["mill_key"], "mill": keep["mill"]}, {"mill_key": new, "mill": name})
            done["nego_desk"].append(f"{keep['id']} {keep['mill_key']} -> {new}")

    # ---- Plan purchases: one row per fabric code and mill; follows its desk row
    plan = _dicts(c, "plan_purchase", ["id", "fabric_code", "mill_key", "mill", "desk_id", "updated_at"])
    moving = {p["id"]: _target(p["mill_key"], p["mill"]) for p in plan}
    for code, new in {(p["fabric_code"], t) for p in plan for t in [moving[p["id"]]] if t}:
        group = [p for p in plan if p["fabric_code"] == code and (moving[p["id"]] == new or (p["mill_key"] == new and not moving[p["id"]]))]
        keep = max(group, key=lambda p: _rank(p, "updated_at"))
        for p in group:
            if p is keep:
                continue
            c.run("UPDATE plan_purchase_change SET plan_id = %s WHERE plan_id = %s", (keep["id"], p["id"]))
            c.run("INSERT INTO plan_purchase_change (plan_id, at, by_whom, what, old, new) VALUES (%s, %s, %s, %s, %s, %s)",
                  (keep["id"], now, who, "merged", f"{p['mill']} ({p['mill_key']}), row {p['id']}", f"{mills.display_name(keep['mill'])} ({new})"))
            c.run("DELETE FROM plan_purchase WHERE id = %s", (p["id"],))
            log("plan_purchase", p["id"], "merged into one mill", p, {"kept": keep["id"], "mill_key": new})
            done["plan_purchase"].append(f"{p['id']} merged into {keep['id']}")
        if keep["mill_key"] != new:
            name = mills.display_name(keep["mill"])
            c.run("UPDATE plan_purchase SET mill_key = %s, mill = %s WHERE id = %s", (new, name, keep["id"]))
            log("plan_purchase", keep["id"], "re-keyed: one mill key", {"mill_key": keep["mill_key"], "mill": keep["mill"]}, {"mill_key": new, "mill": name})
            done["plan_purchase"].append(f"{keep['id']} {keep['mill_key']} -> {new}")

    # ---- each mill's column mapping: one per mill; the latest saved is kept
    maps = _dicts(c, "calc_mapping", ["mill_key", "mill", "saved_at"])
    moving = {m["mill_key"]: _target(m["mill_key"], m["mill"]) for m in maps}
    for new in {t for t in moving.values() if t}:
        group = [m for m in maps if moving[m["mill_key"]] == new or (m["mill_key"] == new and not moving[m["mill_key"]])]
        keep = max(group, key=lambda m: (str(m["saved_at"] or ""), m["mill_key"]))
        for m in group:
            if m is not keep:
                c.run("DELETE FROM calc_mapping WHERE mill_key = %s", (m["mill_key"],))
                log("calc_mapping", m["mill_key"], "merged into one mill (the latest mapping kept)", m, {"kept": keep["mill_key"], "mill_key": new})
                done["calc_mapping"].append(f"{m['mill_key']} merged into {new}")
        if keep["mill_key"] != new:
            name = mills.display_name(keep["mill"])
            c.run("UPDATE calc_mapping SET mill_key = %s, mill = %s WHERE mill_key = %s", (new, name, keep["mill_key"]))
            log("calc_mapping", new, "re-keyed: one mill key", {"mill_key": keep["mill_key"], "mill": keep["mill"]}, {"mill_key": new, "mill": name})
            done["calc_mapping"].append(f"{keep['mill_key']} -> {new}")

    # ---- the quote history and the rate cards: re-keyed, row by row
    for table in ("quote_history", "mill_rate_card"):
        for r in _dicts(c, table, ["id", "mill_key", "mill"]):
            new = _target(r["mill_key"], r["mill"])
            if new:
                name = mills.display_name(r["mill"])
                c.run(f"UPDATE {table} SET mill_key = %s, mill = %s WHERE id = %s", (new, name, r["id"]))
                log(table, r["id"], "re-keyed: one mill key", {"mill_key": r["mill_key"], "mill": r["mill"]}, {"mill_key": new, "mill": name})
                done[table].append(f"{r['id']} {r['mill_key']} -> {new}")
    return done


def run_once(who=WHO):
    """At start: the step once (schema_migration), in one transaction. Never raises: on an error nothing is changed, the
    error is logged and the app goes on with the old keys. Returns what changed, None when already done, or the error."""
    import store
    try:
        st = store.get()
        # the desk's lock (as every desk writer takes it: its version moves, so cached desk pages are worked out again) and
        # then the lock of adding tables (store.migrate's), which no desk writer takes: no two writers wait for each other
        with st.tx(write="desk") as c:
            c.run("SELECT pg_advisory_xact_lock(%s)", (st.LOCK_KEY,))
            if c.one("SELECT name FROM schema_migration WHERE name = %s", (STEP,)):
                return None
            done = rekey(c, who)
            c.run("INSERT INTO schema_migration (name, applied_at) VALUES (%s, %s)", (STEP, store._now()))
            return done
    except Exception as e:
        try:
            from foundation import errors
            errors.note(e, source="startup: one mill key (rules/mill_rekey.py)", message="The mill keys were not re-keyed: the app goes "
                        "on with the keys as they were, and tries again at the next start. " + str(e)[:300])
        except Exception:
            pass
        return {"error": f"{type(e).__name__}: {e}"}


def dumps(done):
    return json.dumps(done, default=str)
