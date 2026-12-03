"""Part F2 stage two: Right cost's What-if as iFactory's steps 1-5 (GP's order of 3 Dec 2026), on RightPrice's own costing.

Step 1, the move: yarn rates by a % (or +Rs a kilo on every count, iFactory's workbook form; or a new price for one count),
conversion by a %, with the switch "Overhead and margin stay the same in rupees" (on by default: the justified rise is the
change of the cost lines x the construction's own line carry; off: a full re-cost). Step 2, the mill's claim: a flat % on its
latest price, against the justified rise, the extra on the order, and the red line over every fabric. Step 3, the table over
every construction (Yarn kg/m, Justified rise), downloadable. Step 4, a rise asked on one fabric (calculator.whatif's). Step
5, an index-linked price clause on a reference index: a published one with its readings typed in, or RightPrice's own dated
yarn rates for a count or a basket. The arithmetic is rules/yarn_claim.py; every costing is masters.cost's (the engine)."""
import datetime as dt

import data_yarn_claim as dy
import masters
import store
from rules import common, yarn_claim as yc

LIMITS = {"yarn": (-25.0, 40.0), "conv": (-20.0, 30.0), "rs_kg": (-100.0, 150.0), "claim": (0.0, 50.0), "band": (0.0, 25.0)}
NO_READING = "no reading of the index on or before that date"


def _num(p, k, default=0.0):
    v = common._num_or_none((p or {}).get(k))
    return default if v is None else float(v)


def _check(v, what, key):
    lo, hi = LIMITS[key]
    if not lo <= v <= hi:
        raise common.Refused(400, f"The {what} is between {lo:g} and {hi:g}")
    return v


def moves_of(p, today):
    """The yarn moves (% by yarn key, '*' for all) for the masters: a %, + Rs a kilo on every count, a new price for a count."""
    y = _check(_num(p, "yarn_pct"), "yarn move (%)", "yarn")
    rs = _check(_num(p, "yarn_rs_kg"), "yarn move (Rs a kilo)", "rs_kg")
    moves = {}
    if rs:
        for k, v in today.items():
            moves[k] = round(rs / v["rate"] * 100, 6) if v.get("rate") else 0.0
    elif y:
        moves["*"] = y
    for key, v in ((p or {}).get("yarn_prices") or {}).items():
        price = common._num_or_none(v)
        if price is None or str(v).strip() == "":
            continue
        base = (today.get(key) or {}).get("rate")
        if not base or price <= 0:
            raise common.Refused(400, f"{key} has no price today to move from")
        moves[key] = round((price / base - 1) * 100, 6)
        if abs(moves[key]) > 50:
            raise common.Refused(400, f"The new price of {key} is more than 50% from today's Rs {base:,.2f} a kilo")
    return moves


def _lakh(v):
    from rules import desk
    return desk.lakh(v)


def _settings():
    from rules import calculator
    return calculator.settings()


def compute(p, rows, today, m=None):
    """Steps 1-3 for each costed row (rows: Right cost's fabric-list rows with a should-cost): now, after, the justified
    rise, Yarn kg/m, the carry; with a claim % the claim, the extra and the extra on the order; the red line."""
    from rules import fabric_list
    m = m or common.get_masters()
    keep = (p or {}).get("keep", True) not in (False, "false", 0, "0", "off")
    cv = _check(_num(p, "conv_pct"), "conversion move", "conv")
    claim_pct = _check(_num(p, "claim_pct"), "mill's claim", "claim")
    moves = moves_of(p, today)
    sim = fabric_list.moved_masters(m, moves) if moves else None
    out = []
    for r in rows:
        ch = r.get("choices")
        if not ch or r.get("should") is None:
            continue
        try:
            now = masters.cost(dict(ch), m)
            moved = masters.cost(dict(ch), sim) if sim is not None else now
        except Exception:          # a costing the engine refuses today: left out of the What-if, as before
            continue
        yarn_now = yc.bucket(now, "Yarn")
        dbase = (float(moved["base"]) - float(now["base"])) + (float(now["base"]) - yarn_now) * cv / 100
        just = yc.justified_delta(dbase, now, keep)
        q, fr = r.get("price"), r.get("freight") or 0.0
        after = round(r["should"] + just, 2)
        row = {"key": f"Fabric list|{r['id']}", "code": r.get("code"), "supplier": r.get("supplier"), "items_group": r.get("items_group"),
               "now": round(r["should"], 2), "after": after, "change": round(just, 2), "justified": round(just, 4),
               "justified_pct": round(just / r["should"] * 100, 2) if r["should"] else None, "yarn_kg": round(float(now["greige_kg"]), 4),
               "yarn": round(yarn_now, 2), "carry": round(yc.carry(now), 4), "freight": fr, "quote": q, "metres": r.get("metres"),
               "added": r.get("added"), "warp_key": ch.get("Warp yarn"), "weft_key": ch.get("Weft yarn"),
               "warp_yarn": sum(l["amount"] for b in now["buckets"] for l in b["lines"] if l["name"] == "Warp yarn"),
               "weft_yarn": sum(l["amount"] for b in now["buckets"] for l in b["lines"] if l["name"] == "Weft yarn"),
               "gap_after": None if q is None else round(q - after - fr, 2),
               "gap_after_pct": None if q is None else round((q - after - fr) / (after + fr) * 100, 1)}
        if claim_pct:
            cc = yc.claim_check(q, claim_pct, just, r.get("metres"))
            row.update(claim=None if cc["claim"] is None else round(cc["claim"], 2), extra=None if cc["extra"] is None else round(cc["extra"], 2),
                       extra_on_order=None if cc["extra_on_order"] is None else round(cc["extra_on_order"]))
        out.append(row)
    res = {"keep": keep, "conv_pct": cv, "claim_pct": claim_pct, "yarn_pct": _num(p, "yarn_pct"), "yarn_rs_kg": _num(p, "yarn_rs_kg"),
           "rows": out}
    if claim_pct:
        s = yc.claim_summary([dict(x, extra_on_order=x.get("extra_on_order")) for x in out])
        res["claim"] = dict(s, total=round(s["total"]), line=(f"The mill's {claim_pct:g}% asks {_lakh(s['total'])} more than the "
                                                              f"yarn change justifies, on {s['fabrics_over']} of {s['fabrics']} fabrics") if s["fabrics_over"] else
                            f"The mill's {claim_pct:g}% is within what the yarn change justifies on all {s['fabrics']} fabrics")
    return res


# ------------------------------------------------------------------ step 5: the index-linked price clause
def _at(points, day):
    """The latest (date, value) on or before day; None if none."""
    best = None
    for d, v in points:
        if str(d)[:10] <= str(day)[:10] and (best is None or str(d)[:10] >= str(best[0])[:10]):
            best = (d, v)
    return best


def _own_value(idx, row, dated, day):
    """RightPrice's own index for a fabric on a day: the basket's dated rates (a yarn's month figure on or before the day),
    weighted by the fabric's yarn mix (its warp and weft yarn Rs a metre); an empty basket is the fabric's own yarns."""
    basket = idx.get("basket") or []
    mix = [(row.get("warp_key"), row.get("warp_yarn") or 0.0), (row.get("weft_key"), row.get("weft_yarn") or 0.0)]
    use = [(k, w) for k, w in mix if k and (not basket or k in basket)]
    if not use:
        use = [(k, 1.0) for k in basket]
    tot, wsum = 0.0, 0.0
    for k, w in use:
        hit = _at(dated.get(k, []), day)
        if hit is None or w <= 0:
            continue
        tot, wsum = tot + hit[1] * w, wsum + w
    return None if wsum <= 0 else tot / wsum


def clause(p, wi_rows):
    """Step 5 over the What-if's rows: {index_id or base_index and index_now typed, base_date (blank: each fabric's order
    date), index_date (blank: today), band_pct, mode ('beyond' or 'whole'; blank: the setting)}."""
    c = (p or {}).get("index") or {}
    if not c:
        return None
    band = _check(_num(c, "band_pct", 3.0), "band", "band")
    mode = c.get("mode") or _settings()["calc_index_band"]
    if mode not in ("beyond", "whole"):
        raise common.Refused(400, "The band rule is beyond or whole")
    on = str(c.get("index_date") or dt.date.today().isoformat())[:10]
    idx, pts, dated = None, [], {}
    if c.get("index_id") not in (None, ""):
        with store.get().tx() as cur:
            idx = next((x for x in dy.indexes(cur) if str(x["id"]) == str(c["index_id"])), None)
            if idx is None:
                raise common.Refused(404, "No such reference index")
            if idx["kind"] == "own":
                for k, d, v in dy.dated_rates(cur):
                    dated.setdefault(k, []).append((d, float(v)))
            else:
                pts = [(x["on_date"], float(x["value"])) for x in dy.readings(cur, idx["id"])]
    typed_base, typed_now = common._num_or_none(c.get("base_index")), common._num_or_none(c.get("index_now"))
    out = []
    for r in wi_rows:
        base_day = str(c.get("base_date") or r.get("added") or on)[:10]
        if idx is None:
            b, n, why = typed_base, typed_now, None if typed_base and typed_now else "type the base index and the index now"
        elif idx["kind"] == "own":
            b, n = _own_value(idx, r, dated, base_day), _own_value(idx, r, dated, on)
            why = None if b and n else "no dated yarn rate of its yarns on or before that date"
        else:
            hb, hn = _at(pts, base_day), _at(pts, on)
            b, n = (hb[1] if hb else None), (hn[1] if hn else None)
            why = None if b and n else NO_READING
        x = {"key": r["key"], "code": r["code"], "supplier": r.get("supplier"), "base_date": base_day, "base_index": b, "index_now": n,
             "now": r["now"], "yarn": r["yarn"], "carry": r["carry"]}
        if why:
            out.append(dict(x, why=why))
            continue
        il = yc.index_linked(r["yarn"], r["carry"], r["now"], b, n, band, mode)
        out.append(dict(x, move_pct=round(il["move"] * 100, 2), within=il["within"], direction=il["direction"],
                        applied_pct=round(il["applied"] * 100, 2), change=round(il["change"], 2), new_price=round(il["new_price"], 2)))
    moved = [x for x in out if "change" in x and not x["within"]]
    up = [x for x in moved if x["change"] > 0]
    down = [x for x in moved if x["change"] < 0]
    inside = [x for x in out if x.get("within")]
    verdict = (f"{len(inside)} of {len(out)} fabrics inside the ±{band:g}% band: no change. "
               + (f"{len(up)} up, {len(down)} down" + (" (only the part beyond the band applies)" if mode == "beyond" else " (the whole move applies)") + "." if moved else "")
               + (f" {len(out) - len(inside) - len(moved)} without a reading." if len(out) - len(inside) - len(moved) else ""))
    return {"index": None if idx is None else {k: idx[k] for k in ("id", "name", "kind", "source", "unit")}, "band_pct": band, "mode": mode,
            "index_date": on, "rows": out, "verdict": verdict.strip()}


# ------------------------------------------------------------------ the reference indexes and their readings
def indexes_view():
    with store.get().tx() as c:
        idx, rd = dy.indexes(c), dy.readings(c)
    for x in idx:
        x["readings"] = [r for r in rd if r["index_id"] == x["id"]]
    return {"indexes": idx, "kinds": [["published", "A published index (its readings typed in)"], ["own", "RightPrice's own dated yarn rates (a count, or a basket)"]]}


# the change record's kinds for part F2 stage two (Settings and account > Change record names them so)
AUDIT_ENTITIES = {"yarn_index": "Reference yarn indexes (What-if's index clause)", "yarn_index_reading": "Readings of a reference index",
                  "mill_breakup": "Mills' own cost break-ups"}
_ENTITY = {"add index": "yarn_index", "add reading": "yarn_index_reading", "save break-up": "mill_breakup"}


def audit(action, detail, who):
    """Part F0's change record (foundation/audit.py, audit_log): each index, reading and break-up kept is written there too,
    after its own row (which keeps who and when itself); a failure to write it never undoes the change (F0's rule)."""
    try:
        from foundation import audit as f0_audit
    except ImportError:             # (a checkout without part F0)
        return None
    for k, v in AUDIT_ENTITIES.items():
        f0_audit.ENTITIES.setdefault(k, v)
    entity = _ENTITY.get(action, "yarn_index")
    eid = str(detail.get("id") or detail.get("index_id") or detail.get("key") or "")
    return f0_audit.record(entity, eid, action, before=None, after=detail, who=who or None)


def index_add(payload, who=""):
    p = payload or {}
    name = str(p.get("name") or "").strip()
    if not name:
        raise common.Refused(400, "Name the index")
    kind = p.get("kind") or "published"
    if kind not in ("published", "own"):
        raise common.Refused(400, "An index is published or own")
    basket = [str(k) for k in (p.get("basket") or []) if str(k).strip()]
    with store.get().tx(write=dy.KIND) as c:
        if dy.index_by_name(c, name) is not None:
            raise common.Refused(400, f"There is an index named {name} already")
        iid = dy.add_index(c, name, kind, str(p.get("source") or ""), str(p.get("unit") or ""), basket, who, dt.datetime.now().isoformat(timespec="seconds"))
    audit("add index", {"id": iid, "name": name}, who)
    return indexes_view()


def reading_add(payload, who=""):
    p = payload or {}
    v = common._num_or_none(p.get("value"))
    day = str(p.get("on_date") or "")[:10]
    try:
        dt.date.fromisoformat(day)
    except ValueError:
        raise common.Refused(400, "Give the reading's date (YYYY-MM-DD)")
    if v is None or v <= 0:
        raise common.Refused(400, "A reading is a number above zero")
    with store.get().tx(write=dy.KIND) as c:
        idx = next((x for x in dy.indexes(c) if str(x["id"]) == str(p.get("index_id"))), None)
        if idx is None:
            raise common.Refused(404, "No such reference index")
        if idx["kind"] == "own":
            raise common.Refused(400, "RightPrice's own index reads the dated yarn rates: nothing to type")
        dy.add_reading(c, idx["id"], day, float(v), str(p.get("source_note") or ""), who, dt.datetime.now().isoformat(timespec="seconds"))
    audit("add reading", {"index_id": idx["id"], "on_date": day, "value": v}, who)
    return indexes_view()


# ------------------------------------------------------------------ Fabric detail: the mill's own cost break-up
def breakup_view(key):
    """The should-cost's lines of one fabric-list row and the mill's break-ups saved for it (the latest first)."""
    from rules import rightcost
    r = next((x for x in rightcost.costs()["rows"] if f"{x['source']}|{x.get('id') or x['code']}" == key), None)
    if r is None or not r.get("choices"):
        raise common.Refused(404, "No costed fabric with that key")
    res = masters.cost(dict(r["choices"]), common.get_masters())
    with store.get().tx() as c:
        saved = dy.breakups(c, key)
    lines = yc.breakup_lines(res)
    last = saved[-1]["lines"] if saved else {}
    return {"key": key, "code": r.get("code"), "mill": r.get("supplier"), "quote": r.get("price"), "lines": lines,
            "gap": yc.breakup_gap(lines, last), "saved": list(reversed(saved))}


def breakup_save(payload, who=""):
    p = payload or {}
    key = str(p.get("key") or "")
    v = breakup_view(key)
    names = {l["name"] for l in v["lines"]}
    lines = {}
    for k, x in (p.get("lines") or {}).items():
        if k not in names:
            raise common.Refused(400, f"{k} is not a cost line of this fabric")
        n = common._num_or_none(x)
        if n is not None and str(x).strip() != "":
            lines[k] = float(n)
    if not lines:
        raise common.Refused(400, "Type the mill's Rs a metre on at least one line")
    with store.get().tx(write=dy.KIND) as c:
        dy.add_breakup(c, key, v["code"] or "", v["mill"] or "", lines, who, dt.datetime.now().isoformat(timespec="seconds"))
    audit("save break-up", {"key": key, "lines": lines}, who)
    return breakup_view(key)


# ------------------------------------------------------------------ Mills: the conversion price by construction
def conversion_rows(rows, m=None):
    """Each mill's latest quote per construction (Items group) with the yarn taken out: the quote ex-mill (the lane's freight
    taken out; "(incl. freight)" where no lane is set), the yarn in it (yarn Rs/m x carry), the mill's conversion against the
    should-cost's; the lowest conversion per construction marked (when two mills or more quote it)."""
    m = m or common.get_masters()
    latest = {}
    for r in sorted(rows, key=lambda x: str(x.get("added") or "")):
        if r.get("should") is None or r.get("price") is None or not r.get("choices"):
            continue
        latest[(r.get("items_group") or r.get("code"), r.get("mill_key") or r.get("supplier"))] = r
    out = []
    for (grp, _), r in latest.items():
        try:
            res = masters.cost(dict(r["choices"]), m)
        except Exception:
            continue
        fr = r.get("freight") or 0.0
        ex_mill = float(r["price"]) - fr
        cv = yc.conversion(ex_mill, yc.bucket(res, "Yarn"), yc.carry(res), r["should"])
        out.append({"items_group": grp, "code": r.get("code"), "mill": r.get("supplier"), "quote": r["price"], "ex_mill": round(ex_mill, 2),
                    "incl_freight": not r.get("freight_set"), "yarn_in": round(cv["yarn_in"], 2), "conversion": round(cv["conversion"], 2),
                    "should_conversion": round(cv["should_conversion"], 2),
                    "against_pct": None if cv["against"] is None else round(cv["against"] * 100, 1)})
    by = {}
    for x in out:
        by.setdefault(x["items_group"], []).append(x)
    for xs in by.values():
        low = min(x["conversion"] for x in xs)
        for x in xs:
            x["lowest"] = len(xs) > 1 and x["conversion"] == low
    return sorted(out, key=lambda x: (str(x["items_group"]), x["conversion"]))
