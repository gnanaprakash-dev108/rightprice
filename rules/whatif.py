"""Part F2 stage two: Right cost's What-if as iFactory's steps 1-5 (GP's order of 3 Dec 2026), on RightPrice's own costing.

Step 1, the move: yarn rates by a % (or +Rs a kilo on every count, iFactory's workbook form; or a new price for one count),
conversion by a %, with the switch "Overhead and margin stay the same in rupees" (on by default: the justified rise is the
change of the cost lines x the construction's own line carry; off: a full re-cost). Step 2, the mill's claim: a flat % on its
latest price, against the justified rise, the extra on the order, and the red line over every fabric. Step 3, the table over
every construction (Yarn kg/m, Justified rise), downloadable. Step 4, a rise asked on one fabric (calculator.whatif's). Step
5, an index-linked price clause on a reference index: a published one with its readings typed in, or RightPrice's own dated
yarn rates for a count or a basket. The arithmetic is rules/yarn_claim.py; every costing is masters.cost's (the engine)."""
import collections
import datetime as dt
import json
import math
import threading

import data_dated
import data_yarn_claim as dy
import engine
import masters
import store
from foundation import clock
from rules import common, yarn_claim as yc

# the conversion lines' rates (engine.compute's inputs): a conversion move scales them (yarn dyeing, sizing, weaving,
# piece dyeing, finishing: the costing's base less its yarn)
CONV_RATES = ("warp_dye", "weft_dye", "sizing_rate", "weaving_rate", "finishing_rate", "piece_dye_rate")

LIMITS = {"yarn": (-25.0, 40.0), "conv": (-20.0, 30.0), "rs_kg": (-100.0, 150.0), "claim": (0.0, 50.0), "band": (0.0, 25.0)}
NO_READING = "no reading of the index on or before that date"


NOT_A_NUMBER = "{what} is not a number: type a figure such as 5 or 2.5"


def _num(p, k, default=0.0, what=None):
    """A typed number of the What-if (a %, a move, a band): blank is the default; NaN or infinity is refused in plain words
    (it gets past every comparison, and the engine would read it as nothing)."""
    v = common._num_or_none((p or {}).get(k))
    if v is None:
        return default
    v = float(v)
    if not math.isfinite(v):
        raise common.Refused(400, NOT_A_NUMBER.format(what=what or ("That figure (" + k + ")")))
    return v


def positive(v, what):
    """A typed price or index: blank stays None; anything else must be a real number above zero."""
    v = common._num_or_none(v)
    if v is None:
        return None
    v = float(v)
    if not math.isfinite(v) or v <= 0:
        raise common.Refused(400, f"{what} must be a number above zero")
    return v


def _check(v, what, key):
    lo, hi = LIMITS[key]
    if not lo <= v <= hi:
        raise common.Refused(400, f"The {what} is between {lo:g} and {hi:g}")
    return v


def moves_of(p, today):
    """The yarn moves (% by yarn key, '*' for all) for the masters: a %, + Rs a kilo on every count, a new price for a count."""
    y = _check(_num(p, "yarn_pct", what="The yarn move (%)"), "yarn move (%)", "yarn")
    rs = _check(_num(p, "yarn_rs_kg", what="The yarn move (Rs a kilo)"), "yarn move (Rs a kilo)", "rs_kg")
    moves = {}
    if rs:
        moves["_rs"] = rs           # Rs a kilo on every count: a yarn with no rate today moves by the same rupees (rs_delta)
        for k, v in today.items():
            if v.get("rate"):
                moves[k] = round(rs / v["rate"] * 100, 6)
    elif y:
        moves["*"] = y
    for key, v in ((p or {}).get("yarn_prices") or {}).items():
        if v is None or str(v).strip() == "":
            continue
        price = positive(v, f"The new price of {key}")
        base = (today.get(key) or {}).get("rate")
        if not base:
            raise common.Refused(400, f"{key} has no price today to move from")
        moves[key] = round((price / base - 1) * 100, 6)
        if abs(moves[key]) > 50:
            raise common.Refused(400, f"The new price of {key} is more than 50% from today's Rs {base:,.2f} a kilo")
    return moves


def rs_delta(key, rate, moves, today):
    """Rupees a kilo a yarn moves by: the move's % of today's rate of that yarn (so +Rs 20 a kilo is Rs 20 on every count,
    and a % is the same rupees on a costing of any month); a yarn with no rate today moves by its % of the rate costed."""
    base = (today.get(key) or {}).get("rate") if key else None
    if moves.get("_rs") and not base:
        return float(moves["_rs"])         # + Rs a kilo is the same rupees on a yarn with no rate today
    x = moves.get(key, moves.get("*", 0.0)) if key else moves.get("*", 0.0)
    if not x:
        return 0.0
    return float(base or rate or 0.0) * x / 100


def unmoved(key, rate, moves, today):
    """A yarn a move was asked on that cannot move: no rate today and none in its costing (listed "not moved: no rate")."""
    asked = moves.get("_rs") or (moves.get(key, moves.get("*", 0.0)) if key else moves.get("*", 0.0))
    return bool(asked) and rs_delta(key, rate, moves, today) == 0.0


def costed(r, m, table=None):
    """(choices, the costing now) of a Right cost row, exactly as its should-cost was costed: the brain's own choices and
    order month for a code it holds, else the row's own choices on today's rates (the calculation review of 3 Dec 2026)."""
    from rules import mill_cards
    # IA v3 F5: on the row's mill's card, as its should-cost (Standard without one)
    return _cost_row(r, mill_cards.masters_for_row(r, m), table)


def _cost_row(r, mm, table=None):
    """costed() on the rates already found for the row (its mill's card or Standard)."""
    ch = r.get("cost_choices") or r.get("choices")
    month = r.get("cost_month")
    if month:
        return ch, masters.cost(dict(ch), mm, on=month, dated=table if table is not None else data_dated.table())
    return ch, masters.cost(dict(ch), mm)


_COSTED = costed            # (the checks put a stand-in in costed's place: kept_costed then calls the stand-in)

# the costings now of What-if's rows (kept_costed), the oldest dropped first past NOW_KEEP: kept for the rates object each
# was costed on and what memo_key() names, all forgotten when the Standard rates object or either of those moves (a new rate
# master, which a card's change also makes; dated rates; today's prices). Only the current Standard object is held.
_now_memo = {"key": None, "m": None, "costings": collections.OrderedDict()}
NOW_KEEP = 15000            # above the rows What-if has (a scan larger than the cap would never hit); ~5.4 KB each (_slim)
_now_lock = threading.Lock()     # requests at once: a get, move, insert or drop never meets another's
NOW_PARTS = ("inputs", "base", "total_per_m", "greige_kg", "process_wastage")
NOW_LINES = ("Warp yarn", "Weft yarn", "Weaving wastage", "Final process wastage")      # the lines compute and yarn_claim.carry read by name


def _slim(res):
    """What compute (and yarn_claim's justified, bucket, carry) reads of a costing now: its inputs, base, total, greige kg,
    process wastage, the cost groups (name, amount) and the lines read by name (NOW_LINES). The inputs keep every figure (moved_costing
    costs them again) but not their words (labels, sources: only the cost lines' text, which What-if never reads)."""
    out = {k: res[k] for k in NOW_PARTS if k in res}
    out["inputs"] = {k: v for k, v in res["inputs"].items() if k not in ("labels", "sources")}
    out["buckets"] = [{"name": b["name"], "amount": b["amount"], "lines": [{"name": ln["name"], "amount": ln["amount"]} for ln in b["lines"]
                                                                           if ln["name"].split(": ")[0] in NOW_LINES]} for b in res["buckets"]]
    return out


def kept_costed(r, m, table, keep):
    """costed(r, m, table) cut to what compute reads (_slim), kept (track 3: What-if costs every row again on each move asked)
    per the rates object the row is costed on (Standard or its mill's card), its choices and month, and keep (memo_key(m)).
    The costing kept is shared: read it, never change it."""
    from rules import mill_cards
    mm = mill_cards.masters_for_row(r, m)
    ch = r.get("cost_choices") or r.get("choices")
    k = (id(mm), json.dumps(ch, sort_keys=True, default=str), r.get("cost_month") or None) + keep
    with _now_lock:
        memo = _now_memo["costings"]
        hit = memo.get(k)
        if hit is not None and hit[0] is mm:
            memo.move_to_end(k)
            return hit[1]
    ch, res = _cost_row(r, mm, table) if costed is _COSTED else costed(r, m, table)
    got = (ch, _slim(res))
    with _now_lock:
        memo = _now_memo["costings"]
        memo[k] = (mm, got)
        while len(memo) > NOW_KEEP:
            memo.popitem(last=False)
    return got


def memo_key(m):
    """What a costing now rests on besides its rates object and its choices: the dated rates' version and today's yarn prices
    from the Settings' scope (stage 6). A new Standard rates object or a change of either forgets every costing kept."""
    from rules import yarn_data
    keep = (data_dated.version(), yarn_data.today_digest())
    with _now_lock:
        if _now_memo["key"] != (id(m),) + keep or _now_memo.get("m") is not m:
            _now_memo.update(key=(id(m),) + keep, m=m, costings=collections.OrderedDict())
    return keep


def moved_costing(now, ch, moves, today, conv_pct=0.0):
    """The same costing with the moves made: each yarn's rate by rs_delta, the conversion lines' rates by conv_pct; costed
    again by the engine (exact: overhead points, small lot and all). Refused when a move takes a rate to zero or below."""
    i = dict(now["inputs"])
    for side, key in (("warp_rate", ch.get("Warp yarn")), ("weft_rate", ch.get("Weft yarn"))):
        rate = float(i.get(side) or 0.0)
        d = rs_delta(key, rate, moves, today)
        if d and rate + d <= 0:
            raise common.Refused(400, f"That move takes {key or 'a yarn'} (Rs {rate:,.2f} a kilo) to zero or below: make the move smaller")
        i[side] = rate + d
    # a side of several yarns (GP, 15 Dec 2026) is costed on its lines' own rates: each yarn moves by its own rule, as the
    # list's moved rates (fabric_list.moved_masters) move every yarn of the costing
    for lk in ("warp_lines", "weft_lines"):
        if i.get(lk):
            moved_lines = []
            for ln in i[lk]:
                rate = float(ln.get("rate") or 0.0)
                d = rs_delta(ln.get("yarn"), rate, moves, today)
                if d and rate + d <= 0:
                    raise common.Refused(400, f"That move takes {ln.get('yarn') or 'a yarn'} (Rs {rate:,.2f} a kilo) to zero or below: make the move smaller")
                moved_lines.append(dict(ln, rate=rate + d))
            i[lk] = moved_lines
            # the side's flat rate is the lines' kg-weighted one (engine._split keeps the lines adding up to it): moved with them
            w = [float(x.get("share") or 0.0) / float(x.get("ne") or 1.0) for x in moved_lines]
            if sum(w) > 0:
                i[lk.replace("_lines", "_rate")] = sum(wi * x["rate"] for wi, x in zip(w, moved_lines)) / sum(w)
    if conv_pct:
        for k in CONV_RATES:
            if k in i:
                i[k] = float(i[k] or 0.0) * (1 + conv_pct / 100)
    return engine.compute(i)


def _lakh(v):
    from rules import desk
    return desk.lakh(v)


def _settings():
    from rules import calculator
    return calculator.settings()


def compute(p, rows, today, m=None):
    """Steps 1-3 for each costed row (rows: Right cost's fabric-list rows with a should-cost): now, after, the justified
    rise, Yarn kg/m, the carry; with a claim % the claim, the extra and the extra on the order; the red line."""
    from rules import calculator
    m = m or common.get_masters()
    keep = (p or {}).get("keep", True) not in (False, "false", 0, "0", "off")
    cv = _check(_num(p, "conv_pct", what="The conversion move (%)"), "conversion move", "conv")
    claim_pct = _check(_num(p, "claim_pct", what="The mill's claim (%)"), "mill's claim", "claim")
    moves = moves_of(p, today)
    table = None                # (the dated rates read by costed() only for a row costed on its order month)
    kept = memo_key(m)          # each row's costing now kept while its rates, dated rates and today's yarn prices stay (track 3)
    out, not_moved = [], {}
    for r in rows:
        if not (r.get("cost_choices") or r.get("choices")) or r.get("should") is None:
            continue
        try:
            ch, now = kept_costed(r, m, table, kept)
        except Exception:          # a costing the engine refuses today: left out of the What-if, as before
            continue
        moved = moved_costing(now, ch, moves, today, cv) if (moves or cv) else now
        for side, key in (("warp_rate", ch.get("Warp yarn")), ("weft_rate", ch.get("Weft yarn"))):
            if moves and unmoved(key, float(now["inputs"].get(side) or 0.0), moves, today):
                not_moved.setdefault(key or "(no yarn named)", []).append(r.get("code"))
        yarn_now = yc.bucket(now, "Yarn")
        # the switch on: the cost lines' change x the line carry; off: a real re-cost (the engine again, every point on it)
        just = yc.justified(now, moved, keep)
        q, fr = r.get("price"), r.get("freight") or 0.0
        after = round(r["should"] + just, 2)
        row = {"key": f"Fabric list|{r['id']}", "code": r.get("code"), "supplier": r.get("supplier"), "items_group": r.get("items_group"),
               "now": round(r["should"], 2), "after": after, "change": round(just, 2), "justified": round(just, 4),
               "justified_pct": round(just / r["should"] * 100, 2) if r["should"] else None, "yarn_kg": round(float(now["greige_kg"]), 4),
               "yarn": round(yarn_now, 2), "carry": round(yc.carry(now), 4), "freight": fr, "quote": q, "metres": r.get("metres"),
               "added": r.get("added"), "warp_key": ch.get("Warp yarn"), "weft_key": ch.get("Weft yarn"), "id": str(r.get("id") or ""),
               "duplicate": bool(r.get("duplicate_of")), "firm": calculator.sure(r),
               # a side of several yarns has a line a yarn, "Warp yarn: <yarn>" (GP, 15 Dec 2026)
               "warp_yarn": sum(l["amount"] for b in now["buckets"] for l in b["lines"] if l["name"].split(": ")[0] == "Warp yarn"),
               "weft_yarn": sum(l["amount"] for b in now["buckets"] for l in b["lines"] if l["name"].split(": ")[0] == "Weft yarn"),
               "gap_after": None if q is None else round(q - after - fr, 2),
               "gap_after_pct": None if q is None else round((q - after - fr) / (after + fr) * 100, 1)}
        if claim_pct:
            # the claim is a % of the mill's own price as it wrote it (iFactory's way), put a metre where it was a kilo
            cq = r.get("quote_written")
            row["claim_on"] = q if cq is None or (r.get("terms") or {}).get("per_kg") else cq
            cc = yc.claim_check(row["claim_on"], claim_pct, just, r.get("metres"))
            row.update(claim=None if cc["claim"] is None else round(cc["claim"], 2), extra=None if cc["extra"] is None else round(cc["extra"], 2),
                       extra_on_order=None if cc["extra_on_order"] is None else round(cc["extra_on_order"]))
        out.append(row)
    res = {"keep": keep, "conv_pct": cv, "claim_pct": claim_pct, "yarn_pct": _num(p, "yarn_pct"), "yarn_rs_kg": _num(p, "yarn_rs_kg"),
           "rows": out, "not_moved": [{"yarn": k, "codes": sorted(set(map(str, v))), "why": "not moved: no rate"}
                                      for k, v in sorted(not_moved.items())]}
    if claim_pct:
        # the red line: each fabric code once (its latest quote; a row repeating another left out), the rupees the tool is
        # sure of apart from the unsure ones (the calculation review of 3 Dec 2026)
        from rules import calculator
        one = calculator._latest([x for x in out if not x["duplicate"]], lambda x: (x.get("code"),))
        s = yc.claim_summary(one)
        sf = yc.claim_summary([x for x in one if x["firm"]])
        su = yc.claim_summary([x for x in one if not x["firm"]])
        # the headline is the sure rupees; the unsure (a blend on rates not confirmed yet included) beside it, never added
        # to it in one figure (as Home and the Supplier list; PR 61's third review)
        side = (f"; beside it, {_lakh(su['total'])} on {su['fabrics_over']} fabric{'s' if su['fabrics_over'] != 1 else ''} the tool is "
                "unsure of (a blend on rates not confirmed yet among them), not added in") if su["fabrics_over"] else ""
        res["claim"] = {"fabrics": s["fabrics"], "fabrics_over": s["fabrics_over"], "total_firm": round(sf["total"]),
                        "total_unsure": round(su["total"]), "fabrics_over_firm": sf["fabrics_over"], "fabrics_over_unsure": su["fabrics_over"],
                        "line": ((f"The mill's {claim_pct:g}% asks {_lakh(sf['total'])} more than the yarn change justifies on the "
                                  f"{sf['fabrics_over']} of {s['fabrics']} fabrics the tool is sure of" if sf["fabrics_over"] else
                                  f"The mill's {claim_pct:g}% asks nothing more than the yarn change justifies on the fabrics the tool is sure of")
                                 + side + " (each code's latest quote)") if s["fabrics_over"] else
                        f"The mill's {claim_pct:g}% is within what the yarn change justifies on all {s['fabrics']} fabrics (each code's latest quote)"}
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
    band = _check(_num(c, "band_pct", 3.0, what="The band (%)"), "band", "band")
    mode = c.get("mode") or _settings()["calc_index_band"]
    if mode not in ("beyond", "whole"):
        raise common.Refused(400, "The band rule is beyond or whole")
    on = str(c.get("index_date") or clock.today_iso())[:10]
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
    typed_base, typed_now = positive(c.get("base_index"), "The base index"), positive(c.get("index_now"), "The index now")
    if typed_base and typed_now and not 0.01 <= typed_now / typed_base <= 100:
        raise common.Refused(400, "The index now is more than 100 times the base index, or less than a hundredth of it: check the two figures")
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
_ENTITY = {"add index": "yarn_index", "add reading": "yarn_index_reading", "remove reading": "yarn_index_reading", "save break-up": "mill_breakup"}


def audit(action, detail, who, c, before=None):
    """Part F0's change record (foundation/audit.py, audit_log): each index, reading and break-up kept is written there too,
    in the same transaction as its own row (kept with it or not at all; the security review of 3 Dec 2026)."""
    from rules import calculator
    eid = str(detail.get("id") or detail.get("index_id") or detail.get("key") or "")
    return calculator.record(_ENTITY.get(action, "yarn_index"), eid, action, before=before, after=detail, who=who, c=c)


def finite(v):
    """v as a float when it is a real number (not blank, NaN or infinite), else None: a NaN kept would break every later page."""
    import math
    n = common._num_or_none(v)
    try:
        n = None if n is None else float(n)
    except (TypeError, ValueError):
        return None
    return n if n is not None and math.isfinite(n) else None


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
        iid = dy.add_index(c, name, kind, str(p.get("source") or ""), str(p.get("unit") or ""), basket, who, clock.stamp())
        audit("add index", {"id": iid, "name": name, "kind": kind}, who, c)
    return indexes_view()


def reading_add(payload, who=""):
    p = payload or {}
    v = finite(p.get("value"))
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
        dy.add_reading(c, idx["id"], day, float(v), str(p.get("source_note") or ""), who, clock.stamp())
        audit("add reading", {"index_id": idx["id"], "on_date": day, "value": v}, who, c)
    return indexes_view()


def reading_remove(payload, who=""):
    """POST /api/calculator/indexes/reading/remove {id}: a reading typed wrong taken out (kept, marked removed with who and
    when; the change record says what it was). Who edits rates does it, as they add one."""
    try:
        rid = int((payload or {}).get("id"))
    except (TypeError, ValueError):
        raise common.Refused(400, "Say which reading to remove (its id, from the index's readings)")
    with store.get().tx(write=dy.KIND) as c:
        was = next((r for r in dy.readings(c) if r["id"] == rid), None)
        if was is None or not dy.remove_reading(c, rid, who, clock.stamp()):
            raise common.Refused(404, "That reading is not there (removed already?): reload the page")
        audit("remove reading", {"id": rid, "index_id": was["index_id"], "removed": True}, who, c,
              before=dict(was))
    return indexes_view()


# ------------------------------------------------------------------ Fabric detail: the mill's own cost break-up
def breakup_view(key):
    """The should-cost's lines of one fabric-list row and the mill's break-ups saved for it (the latest first)."""
    from rules import rightcost
    r = next((x for x in rightcost.costs()["rows"] if f"{x['source']}|{x.get('id') or x['code']}" == key), None)
    if r is None or not r.get("choices") or not rightcost.viewer_now().sees_row(r):     # H9: another person's line: not found
        raise common.Refused(404, "No costed fabric with that key")
    from rules import mill_cards
    res = masters.cost(dict(r["choices"]), mill_cards.masters_for_row(r))      # on the row's mill's card (IA v3 F5)
    with store.get().tx() as c:
        saved = dy.breakups(c, key)
    lines = yc.breakup_lines(res)
    last = saved[-1]["lines"] if saved else {}
    return {"key": key, "code": r.get("code"), "mill": r.get("supplier"), "quote": r.get("price"), "lines": lines,
            "gap": yc.breakup_gap(lines, last), "saved": list(reversed(saved))}


def breakup_save(payload, who=""):
    p = payload or {}
    key = str(p.get("key") or "")
    from rules import rightcost
    rightcost.owned_or_404([key])           # a line shared to look at (GP, 17 Dec 2026) is not the person's to change
    v = breakup_view(key)
    names = {l["name"] for l in v["lines"]}
    lines = {}
    for k, x in (p.get("lines") or {}).items():
        if k not in names:
            raise common.Refused(400, f"{k} is not a cost line of this fabric")
        if x is None or str(x).strip() == "":
            continue
        n = finite(x)
        if n is None or n < 0:
            raise common.Refused(400, f"{k}: the mill's Rs a metre is a number, zero or more")
        lines[k] = n
    if not lines:
        raise common.Refused(400, "Type the mill's Rs a metre on at least one line")
    with store.get().tx(write=dy.KIND) as c:
        dy.add_breakup(c, key, v["code"] or "", v["mill"] or "", lines, who, clock.stamp())
        audit("save break-up", {"key": key, "lines": lines}, who, c)
    return breakup_view(key)


# ------------------------------------------------------------------ Mills: the conversion price by construction
def conversion_rows(rows, m=None):
    """Each mill's latest quote per construction (Items group) with the yarn taken out: the quote ex-mill (the lane's freight
    taken out; "(incl. freight)" where no lane is set), the yarn in it (yarn Rs/m x carry), the mill's conversion against the
    should-cost's; the lowest conversion per construction marked (when two mills or more quote it)."""
    from rules import calculator, mills
    m = m or common.get_masters()
    latest = {}
    # each mill's latest quote per construction: the row added last (by id), the mill as its name normalised (r["mill"])
    for r in sorted(rows, key=calculator.id_order):
        if r.get("should") is None or r.get("price") is None or not (r.get("cost_choices") or r.get("choices")) or r.get("duplicate_of"):
            continue
        latest[(r.get("items_group") or r.get("code"), r.get("mill") or mills.mill_key(r.get("supplier") or ""))] = r
    out = []
    table = None                # (the dated rates read by costed() only for a row costed on its order month)
    for (grp, _), r in latest.items():
        try:
            _, res = costed(r, m, table)
        except Exception:
            continue
        fr = r.get("freight") or 0.0
        # the price at the mill's gate, on any basis (C2FO apart): the row's own ex-mill figure
        ex_mill = float(r["ex_mill"]) if r.get("ex_mill") is not None else float(r["price"]) - fr
        incl = bool((r.get("terms") or {}).get("freight_included", True)) and not r.get("freight_set")
        cv = yc.conversion(ex_mill, yc.bucket(res, "Yarn"), yc.carry(res), r["should"])
        out.append({"items_group": grp, "code": r.get("code"), "mill": r.get("supplier"), "quote": r["price"], "ex_mill": round(ex_mill, 2),
                    "incl_freight": incl, "yarn_in": round(cv["yarn_in"], 2), "conversion": round(cv["conversion"], 2),
                    "should_conversion": round(cv["should_conversion"], 2), "firm": calculator.sure(r),
                    "against_pct": None if cv["against"] is None else round(cv["against"] * 100, 1)})
    by = {}
    for x in out:
        by.setdefault(x["items_group"], []).append(x)
    for xs in by.values():
        sure = [x for x in xs if x["firm"]]          # an unsure row is shown, never marked lowest
        low = min((x["conversion"] for x in sure), default=None)
        for x in xs:
            x["lowest"] = len(xs) > 1 and x["firm"] and x["conversion"] == low
    return sorted(out, key=lambda x: (str(x["items_group"]), x["conversion"]))
