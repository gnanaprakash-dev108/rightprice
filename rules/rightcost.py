"""Right cost: every costing in one list, the purchase-order costings of the pilot and the fabric list, each with
its verdict on today's rates."""
import io
import hashlib
import json
import os
import re
import sys
import threading
import time
import traceback
import pandas as pd
from rules import common, costing, dashboard, dated, fabric_list, mills
import data_dated
import masters
import mill_sheet
import store
import yarn_seed


_costs_memo = {"key": None, "val": None, "ask": None}


def _pilot_choices(r, patterns, contents):
    """The choices behind one purchase-order costing, so it can be opened in Cost a fabric."""
    sel = {"Fabric code": r["Fabric code"], "Description": r["Description"], "Supplier": r["Supplier"], "Content": contents[0],
           "Route": r["Route"], "Weave": r["Weave"], "Finish": r["Finish"], "Warp yarn": r["Warp yarn"], "Weft yarn": r["Weft yarn"],
           "EPI": r["EPI"], "PPI": r["PPI"], "Finished width (in)": r["Finished width (in)"], "Order size": r["Order size"],
           "Rate card quantity": r["Rate card quantity"], "Quoted price (Rs/m)": r["PO price Rs/m"], "Order quantity (m)": r["PO metres"],
           "Pattern": r["PLM pattern"] if r["PLM pattern"] in patterns else "Solid"}
    if r["Route"] == "Yarn Dyed":
        sel.update({"Warp yarn dyeing": "Medium", "Weft yarn dyeing": "Medium", "Weft (yarn dyed)": r["Weft (yarn dyed)"] or "Dyed"})
    if r["Route"] == "Piece Dyed":
        sel["Piece shade"] = "Medium"
    if r["Print method"]:
        sel["Print method"] = r["Print method"]
    return {k: v for k, v in sel.items() if v not in (None, "")}


_briefs = {"done": (None, None), "want": None, "running": False}     # done: (key, verdicts), replaced whole
_briefs_lock = threading.Lock()
RETRY_BRIEFS = (2, 120)         # seconds before a failed working-out is tried again: the first wait, doubled up to the second


def _pilot_briefs(rows, key, start=True):
    """The negotiation brief's verdict for every purchase-order costing, on the yarn rates of its order month (stage 5,
    GP's decision of 27 Nov 2026: a dated rate where there is one, today's rate otherwise, said per yarn) and today's
    other rates. About 12 ms a fabric, so it runs in the background and is kept until what it rests on changes (key).
    None until worked out. start=False: only what is worked out already (rows being replaced are not worked out: on a
    slow machine that delayed the verdicts of the new rows by a whole working-out, the CI run of 4e1f6f0)."""
    done_key, data = _briefs["done"]
    if done_key == key:
        return data
    if start:
        with _briefs_lock:
            _briefs["want"] = (rows, key)
            if _briefs["running"]:
                return None             # the one running takes this up when it ends
            _briefs["running"] = True
        try:
            threading.Thread(target=store.in_own("verdicts", _work_briefs), daemon=True, name="rightprice-purchase-order-verdicts").start()
        except Exception:
            with _briefs_lock:
                _briefs["running"] = False
            raise
    return None


def _work_briefs():
    """The verdicts worked out for the newest rows asked for, until they are; one that fails (the store busy or
    unreachable) is logged and tried again after a wait."""
    wait = RETRY_BRIEFS[0]
    while True:
        with _briefs_lock:
            rows, key = _briefs["want"]
            if _briefs["done"][0] == key:
                _briefs["running"] = False
                return
        try:
            _briefs["done"] = (key, _verdicts(rows))
            wait = RETRY_BRIEFS[0]
        except Exception:
            print(f"RightPrice: the verdicts of Right cost's purchase orders could not be worked out; tried again in {wait} s:\n"
                  + traceback.format_exc(limit=8), file=sys.stderr, flush=True)
            time.sleep(wait)
            wait = min(wait * 2, RETRY_BRIEFS[1])


_costed = {"hit": (None, None, {})}     # (the rate master, the dated rates, {(choices, order month): costing}) of the last one


def _verdicts(rows):
    """Every row's verdict. A row costed on the same choices in the same order month, on the same rates and dated rates,
    as at the last working-out keeps that costing (the costing is nearly all of the time: 1,696 of them took minutes on a
    slow machine, the stage 4 run of 28 Nov); its verdict is worked out again, as the usual ranges may have moved."""
    m, out = common.get_masters(), {}
    rk = common.rates_key()          # stage 6: today's yarn rates follow the Settings' scope too, not only the rate master
    months, table = dated.order_months(), data_dated.table()
    last_m, last_table, last = _costed["hit"]
    last = last if isinstance(last_m, tuple) and last_m[0] is m and last_m[1] == rk and last_table == table else {}
    now, give_way = {}, common.GiveWay()
    for r in rows:
        give_way()
        om = months.get(str(r["code"]))
        try:
            on = (json.dumps(r["choices"], sort_keys=True, default=str), om["month"] if om else None)
            res = now.get(on) or last.get(on) or masters.cost(r["choices"], m, on=on[1], dated=table)
            now[on] = res
            b = costing.brief(res, m, r["metres"], (), r["choices"])
            # the figures the row shows follow this costing, worked out as the pilot works them (masters.cost_many,
            # pilot.py): on the yarn rates of the order month (stage 5) and today's other rates, so a row, its verdict
            # and the price popup always agree (stage 2)
            v = {"should": round(res["total_per_m"], 2), "per_kg": round(res["per_kg"], 1), "gsm": round(res["gsm"], 1),
                 "buckets": {x["name"]: round(x["amount"], 2) for x in res["buckets"]},
                 "placeholders": ", ".join(res["placeholders"]) or None,
                 "gap": None if res["gap"] is None else round(res["gap"], 2),
                 "gap_pct": None if res["gap_pct"] is None else round(res["gap_pct"] * 100, 1),
                 "dated": bool((res.get("rates_of") or {}).get("dated")), "rates": dated.po_rates(r["code"], months, res)}
            if b is not None:
                v.update(stance=b["stance"], implausible=b["implausible"], lo=b["band"]["lo"] * 100, hi=b["band"]["hi"] * 100,
                         weak=b["weak"], ask_first=b["ask_first"])
            out[r["code"]] = v
        except Exception as e:      # a costing that no longer works on today's rates
            out[r["code"]] = {"stance": "error", "weak": [str(e)]}
    _costed["hit"] = ((m, rk), table, now)
    return out


# the words of the negotiation brief, so a row reads the same in Right cost, the list and the pack
STANCE_BAND = {"push": "Push", "fair": "Fair", "below": "Below", "ask": "Ask break-up", "error": "Not costed"}


# The trust flag (UI review of 30 Nov 2026): a verdict the tool is unsure of is said on the row, not only on the detail
# page, and its rupees are ranked apart from the firm ones. Unsure: the brief's own reasons (placeholder rates, a fabric
# type the tool fits poorly or has too few purchases of, an order size outside the cost's band), a placeholder that could
# change the advice ("ask the mill first"), a quote far below should-cost, and two Fab group rules whose thresholds are
# settings (rules/app_settings.py; GP, 30 Nov 2026: "keep all as in setting"):
# - its Fab group always paid far more: the group's cheapest purchase in the last 12 months, on at least trust_group_orders
#   (3) separate orders, at least trust_group_far (1.5) times the should-cost (the costing is then more likely wrong than
#   every purchase);
# - few purchases behind a large gap (GP's choice "Over 30%, under 3 buys"): the price more than trust_gap_pct (30%) above
#   should-cost, and its Fab group with fewer than trust_gap_purchases (3) purchases in the last 12 months, so nothing but
#   the costing says the price is wrong (Rajapalayam's 2/80s and 2/100s, +107% to +150%, on one or two purchases each).
NO_TRUST = ("No price", "Not costed", "Working it out")


def _why_short(w):
    w = str(w)
    if "placeholder rates" in w:
        return "placeholder rates"
    if "too few purchases" in w:
        return "too few purchases of this fabric type"
    if "within 10%" in w:
        return "fits this fabric type poorly"
    if "order quantity" in w:
        return "order size outside the cost's band"
    return "unsure"


def _n(x):
    return f"{x:g}"


PRINT_WORD = re.compile(r"\bprint", re.I)


def printed_unpriced(r):
    """A cloth whose pattern or description says print but whose costing has no printing in it: not on the Printed
    route and no print method chosen (the second review of package B, 30 Nov 2026: F327ASS810945, Piece Dyed with
    Pattern Print, read Push and Firm at +48%). The costing is left as it is; only the trust flag says so."""
    if not (PRINT_WORD.search(str(r.get("pattern") or "")) or PRINT_WORD.search(str(r.get("description") or ""))):
        return False
    if r.get("route") == "Printed":
        return False
    method = str((r.get("choices") or {}).get("Print method") or "").strip()
    return method in ("", "Not selected", "None")


def pattern_clash(r):
    """The PLM pattern and the pattern the costing used, when they disagree: (costed, PLM) or None. A PLM pattern not on the
    rate master's list of patterns is costed as Solid (its weaving uplift), so a check or stripe with a print reads "Solid"
    beside a reason that names the print (the cold review of the print costing, 30 Nov 2026: F327ALS810348)."""
    if r.get("source") != "Purchase orders":
        return None
    plm, costed = str(r.get("pattern") or "").strip(), str(r.get("pattern_costed") or "").strip()
    if not plm or not costed or plm.lower() == costed.lower():
        return None
    return costed, plm


def trust(r, group=None, cfg=None):
    """Whether the tool is sure of a row's verdict: {"level": "firm" | "unsure", "label", "short": [...], "reasons": [...]},
    or None for a row with no verdict (no price, not costed, still being worked out). group: the row's Fab group's
    purchases in the last 12 months (fab_groups.prices_in_period), or None (none in the period, or no group).
    cfg: app_settings.values() (read once by the caller for many rows), or None to read them."""
    if r.get("band") in NO_TRUST or r.get("price") is None or r.get("should") is None:
        return None
    if cfg is None:
        from rules import app_settings
        cfg = app_settings.values()
    short, long_ = [], []
    for w in r.get("why_unsure") or []:
        short.append(_why_short(w))
        long_.append(str(w)[0].upper() + str(w)[1:])
    if r.get("band") == "Check quote":
        short.append("quote far below should-cost")
        long_.append("The price is more than 30% below should-cost: almost always a different cloth, a typing slip or a price per "
                     "something other than a metre")
    if r.get("ask_first"):
        short.append("a placeholder could change the advice")
        long_.append("A placeholder rate is used and the price is close to the edge of the range against should-cost: if the "
                     "placeholder were off by half the advice could change, so ask the mill for its charge first")
    if printed_unpriced(r):
        short.append("printed cloth costed without printing")
        why_not = (" Its route was chosen when it was costed (Cost a fabric or a mill sheet): choose Printed, or a print method, to "
                   "cost the printing." if r.get("source") == "Fabric list" else
                   " A purchase order is costed with printing only where its PLM pattern says print and its PLM route is Piece Dyed or "
                   "Yarn Dyed (decided on 30 Nov 2026); this one is not, or its costing has not been worked out again yet.")
        long_.append(f"Its pattern or description says print ({r.get('pattern') or 'see the description'}), but it is costed on the "
                     f"{r.get('route') or 'its'} route with no printing step (no Printed route, no print method): the should-cost leaves "
                     "the printing out, so the gap is no case for a lower price until the printing is costed." + why_not)
    clash = pattern_clash(r)
    if clash:
        short.append(f"the fabric's pattern fields disagree ({clash[0]} vs {clash[1]})")
        long_.append(f"Its PLM pattern is {clash[1]}, which is not on the tool's list of patterns, so it is costed as {clash[0]} (the "
                     f"weaving rate's allowance for a {clash[0].lower()} pattern): the costing may miss what the pattern costs, so check it "
                     "before pushing")
    should = r["should"]
    far, orders = cfg["trust_group_far"], cfg["trust_group_orders"]
    if group and group.get("orders", 0) >= orders and should and group["low"] >= far * should:
        short.append("its Fab group always paid far more")
        long_.append(f"Every one of the {group['purchases']} purchases of its Fab group {r.get('fab_group')} in the last 12 months was "
                     f"Rs {common._inr(group['low'])} to Rs {common._inr(group['high'])} a metre, at least {_n(far)} times this "
                     f"should-cost of Rs {common._inr(should)} (the setting: {_n(far)} times, on {orders} orders or more): "
                     "the costing is more likely wrong than every purchase")
    gap, few = r.get("gap_pct"), cfg["trust_gap_purchases"]
    bought = (group or {}).get("purchases", 0)
    if r.get("fab_group") and gap is not None and gap > cfg["trust_gap_pct"] and bought < few:
        short.append("few purchases behind a large gap")
        long_.append(f"The price is {gap:.1f}% above should-cost, but its Fab group {r.get('fab_group')} has only {bought} "
                     f"{'purchase' if bought == 1 else 'purchases'} in the last 12 months (the setting: more than "
                     f"{_n(cfg['trust_gap_pct'])}% above, on fewer than {few} purchases): nothing but the costing says the price is "
                     "wrong, so check the costing's specification before pushing")
    short = list(dict.fromkeys(short))
    if not short:
        return {"level": "firm", "label": "Firm", "short": [], "reasons": []}
    return {"level": "unsure", "label": "Tool unsure: " + short[0] + (f" (+{len(short) - 1} more)" if len(short) > 1 else ""),
            "short": short, "reasons": long_}


def firm(r):
    """A row whose verdict the tool is sure of (its rupees count in the firm totals and the default ranking)."""
    return (r.get("trust") or {}).get("level") == "firm"


def _rows_fresh(pkey):
    """purchases.rows_up_to_date on what is held now, not on the versions kept at the answer's start (store.same_versions):
    on those, rows on rates changed meanwhile passed for up to date, and a verdict pass was started on the old rates."""
    from rules import purchases
    with store.same_versions(False):
        return purchases.rows_up_to_date(pkey)


def costs():
    """Right cost (_costs), each kind's version read once for the whole answer (store.same_versions)."""
    with store.same_versions():
        return _costs()


def _costs():
    """Right cost: every purchase-order fabric of the pilot (1,696), costed on the rates in use (the order month's dated yarn
    rate where there is one) and worked out again at every rate edit or applied cost-sheet draft (GP, 28 Nov 2026), plus the rows of the fabric list,
    each with what the list page shows and the choices to open it in Cost a fabric. Read-only."""
    m = common.get_masters()
    L = masters.lists(m)
    dashboard._warm_pilot()
    ins = common._cache.get(common.PILOT + "#insights")
    cats = {(c["route"], c["weave"]): c for c in (ins[1]["categories"] if ins and ins[1] else [])}
    from rules import fab_groups, purchases     # stage 2: Fab groups; the purchase-order rows worked out again, ZLOI left out
    gkey = fab_groups.version()
    pkey, pilot_rows = purchases.pilot_rows()
    dv = data_dated.version()           # stage 5: the purchase orders' verdicts follow the dated yarn rates too
    from rules import app_settings      # the trust flag's thresholds (settings, GP 30 Nov 2026)
    cfg = app_settings.values()
    memo = (common._state_key(), dv, _briefs["done"][0], _briefs["running"], gkey, pkey, purchases.rows_failing(), tuple(sorted(cfg.items())))
    hit = _costs_memo["val"]
    # kept while nothing it rests on changes; one not ready yet too, while its rows are as up to date as they were (a page
    # asking every half second while the verdicts are worked out otherwise works it all out each time, and on a slow
    # machine leaves the background work little time: the CI run of 4e1f6f0)
    if _costs_memo["key"] == memo and (hit["ready"] or hit["updating"] == (not _rows_fresh(pkey))):
        # rows up to date and no verdicts yet: their working-out is asked for again, so one is always going (an answer kept
        # "not ready, not updating" with none asked for stayed so: the stage 4 run of fed6d2f); done meanwhile: worked out
        if hit["ready"] or hit["updating"] or not _costs_memo["ask"] or _pilot_briefs(*_costs_memo["ask"]) is None:
            return hit
    out = []
    pm_rate = m["Print_Methods"].set_index("Print method")["Rs per metre"]
    def print_line(ch):
        """A print method's charge per metre, for the Costing tab's own "Printing (Rotary)" line (the cold review of 9aa559a)."""
        meth = (ch or {}).get("Print method")
        if not meth or meth == L["Print method"][0] or meth not in pm_rate.index:
            return None
        return {"label": f"Printing ({meth})", "amount": float(pm_rate[meth])}
    if os.path.exists(common.PILOT):
        for r in pilot_rows:
            gap = r["PO above should-cost %"]
            cat = cats.get((r["Route"], r["Weave group"]))
            hi = costing.BAND_MIN if cat is None else min(costing.BAND_MAX, max(costing.BAND_MIN, cat["p75"]))
            lo = -costing.BAND_MIN if cat is None else max(-costing.BAND_MAX, min(-costing.BAND_MIN, cat["p25"]))
            band = None             # set below from the brief, once it has been worked out
            out.append({
                "source": "Purchase orders", "code": r["Fabric code"], "description": r["Description"],
                "supplier": re.sub(r"^\d+\s+", "", str(r["Supplier"] or "")).title(), "route": r["Route"], "weave": r["Weave"],
                "weave_group": r["Weave group"], "finish": r["Finish"], "pattern": r["PLM pattern"], "warp": r["Warp yarn"], "weft": r["Weft yarn"],
                "epi": r["EPI"], "ppi": r["PPI"], "width": r["Finished width (in)"], "gsm": r["GSM"],
                "should": r["Should-cost Rs/m"], "per_kg": r["Should-cost Rs/kg"], "price": r["PO price Rs/m"],
                "gap": r["PO minus should-cost Rs/m"], "gap_pct": gap, "metres": r["PO metres"], "po_lines": r["PO lines"],
                "excess": r["Excess Rs"], "order_size": r["Order size"], "qty_band": r["Rate card quantity"],
                "placeholders": r["Placeholder rates used"], "held_back": bool(r["Held back"]), "band": band,
                "range": [lo, hi], "buckets": {b: r.get(f"{b} Rs/m") for b in dashboard.BUCKETS},
                # the choices the price popup costs too (stage 2): the purchase history's, from the code's PLM specification
                "choices": r["Costing choices"] if "Costing choices" in r else _pilot_choices(r, L["Pattern"], list(yarn_seed.CONTENTS)),
                "outliers": r["Outliers (ZLOI)"], "worked_out_again": r["Worked out again"],
                # GP, 30 Nov 2026: a print pattern on a Piece Dyed or Yarn Dyed fabric is costed with printing; why, on the row
                "route_note": r.get("Route note"), "pattern_costed": r.get("Pattern costed"),
                "print_line": print_line(r["Costing choices"] if "Costing choices" in r else None)})
    version = common.rates_key()
    po_rows = [r for r in out if r["source"] == "Purchase orders"]
    # the verdicts rest on each row's choices and metres (and the rates): rows served while new ones are worked out
    # (purchases.pilot_rows) with the same choices need no second round
    basis = hashlib.sha256(json.dumps([(r["code"], r["choices"], r["metres"]) for r in po_rows], sort_keys=True, default=str).encode()).hexdigest()
    # rows being replaced (worked out again in the background) get no verdicts worked out of their own, unless their pass
    # keeps failing: those of the new rows follow at once
    start = _rows_fresh(pkey) or purchases.rows_failing()
    bkey = (version, dv, len(out), bool(cats), basis, ins[0] if ins else None)
    verdicts = _pilot_briefs(po_rows, bkey, start) if out else {}
    for r in out:
        v = (verdicts or {}).get(r["code"])
        r["rates"] = None           # the rates the costing is on: the order month's (worked out with the verdict)
        r["why_unsure"] = None      # set with the verdict (none on a row with no price: there is nothing to judge)
        if v and "should" in v:
            r["rates"] = v["rates"]
            if r["should"] is not None and (v["dated"] or abs(v["should"] - r["should"]) >= 0.005):
                # the figures follow the costing the verdict rests on: a dated yarn rate of the order month (stage 5), or a
                # rate changed since the pilot (stage 2); the placeholder column too (a dated rate with no source is one)
                r.update(should=v["should"], per_kg=v["per_kg"], gsm=v["gsm"], buckets={b: v["buckets"].get(b) for b in dashboard.BUCKETS},
                         placeholders=v["placeholders"])
                if r["price"] is not None:
                    gap = v["gap"] if v["gap"] is not None else round(r["price"] - v["should"], 2)
                    r.update(gap=gap, gap_pct=v["gap_pct"] if v["gap_pct"] is not None else round((r["price"] / v["should"] - 1) * 100, 1),
                             excess=None if not r["metres"] else gap * r["metres"])
        if r["price"] is None:
            r["band"] = "No price"          # stage 2: bought only on ZLOI lines, left out of every figure
        elif v and "stance" in v:
            r["band"] = "Check quote" if v.get("implausible") else STANCE_BAND[v["stance"]]
            r["why_unsure"] = v["weak"]
            r["ask_first"] = bool(v.get("ask_first"))
            if "lo" in v:
                r["range"] = [v["lo"], v["hi"]]
        elif verdicts is None:
            r["band"] = "Working it out"
    listed = fabric_list.list_view({})["rows"]
    for i in listed:
        b, inp = i["brief"], i["inputs"] or {}
        st = None if b is None else ("Check quote" if b["implausible"] else STANCE_BAND[b["stance"]])
        out.append({
            "source": "Fabric list", "id": i["id"], "code": i["mill"].get("Fab Code") or inp.get("Fabric code") or "(no code)",
            "description": i["description"] or " ".join(str(i["mill"].get(c)) for c in ("Weave", "Variety") if i["mill"].get(c)),
            "supplier": i["supplier"] or "", "route": inp.get("Route"), "weave": inp.get("Weave"),
            "weave_group": m["Weaves"].set_index("Weave")["Weave group"].get(inp.get("Weave")) if inp.get("Weave") else None,
            "finish": inp.get("Finish"), "pattern": inp.get("Pattern"), "warp": inp.get("Warp yarn"), "weft": inp.get("Weft yarn"),
            "epi": inp.get("EPI"), "ppi": inp.get("PPI"), "width": inp.get("Finished width (in)"), "gsm": i.get("gsm"),
            "should": i["should_cost"], "per_kg": i.get("per_kg"), "price": inp.get("Quoted price (Rs/m)"),
            "gap": i["gap"], "gap_pct": None if i["gap_pct"] is None else i["gap_pct"] * 100, "metres": i["quantity"], "po_lines": None,
            "excess": i["at_stake"], "order_size": inp.get("Order size"), "qty_band": inp.get("Rate card quantity"),
            "placeholders": ", ".join(i["placeholders"]) or None, "held_back": None, "band": st or ("Not costed" if i["problems"] else "No price"),
            "range": None if b is None else [b["band"]["lo"] * 100, b["band"]["hi"] * 100], "buckets": None,
            "problems": i["problems"], "added": i["added"], "choices": inp, "why_unsure": None if b is None else b["weak"],
            "ask_first": bool(b and b.get("ask_first")),
            "rates": dated.today_rates()})
    # an unsure verdict on a price above the top of its usual range is still money above should-cost:
    # it is marked "Ask break-up, above range" so it is not lost among the unsure rows
    for r in out:
        if r["band"] == "Ask break-up" and r.get("range") and r.get("gap_pct") is not None and r["gap_pct"] > r["range"][1]:
            r["band"] = "Ask break-up, above range"
    # the same order twice in the fabric list (as the negotiation pack decides it)
    seen = {}
    for r, i in zip([x for x in out if x["source"] == "Fabric list"], listed):
        keys = []
        if r["metres"] and r["code"] != "(no code)":
            keys.append(("code", r["code"], r["metres"]))
        if i["from_mill"]:
            keys.append(("sheet", json.dumps({k: v for k, v in i["mill"].items() if k != "Fab Code"}, sort_keys=True, default=str)))
        r["duplicate_of"] = next((seen[k] for k in keys if k in seen), None)
        for k in keys:
            seen.setdefault(k, r["code"])
        if r["metres"] is None:
            q = mill_sheet._num(i["mill"].get("Total order qnty")) if i["mill"] else None
            r["metres"] = q if q and q > 0 else None
    for r in out:           # stage 5: which rates each costing is on, in a few words, for the list and the spreadsheet
        r["rates_of"] = "Working it out" if r["band"] == "Working it out" else dated.rates_label(r.get("rates"))
    mills._learn_mill_names({r["supplier"] for r in out})
    for r in out:
        r["mill"] = mills.mill_key(r["supplier"])
        for o in r.get("outliers") or []:  # each ZLOI line's own mill (the Suppliers tab names those, not the row's supplier)
            o["mill_key"] = mills.mill_key(o["mill"])
    groups = fab_groups.by_code()
    for r in out:           # stage 2: the purchase-order fabric's Fab group, from the purchase history
        if r["source"] == "Purchase orders":
            g = groups.get(str(r["code"])) or {}
            r["fab_group"], r["fab_group_name"] = g.get("code"), g.get("name") or g.get("why")
    paid = fab_groups.prices_in_period()
    for r in out:           # is the tool sure of the verdict? (the row's badge; unsure rows are ranked apart)
        r["trust"] = trust(r, paid.get(r.get("fab_group")) if r.get("fab_group") else None, cfg)
    fresh = _rows_fresh(pkey)       # the purchase-order rows are worked out again in the background after a change
    val = {"rows": out, "ready": verdicts is not None and fresh, "updating": not fresh, "counts": {"Purchase orders": sum(1 for r in out if r["source"] == "Purchase orders"),
                                    "Fabric list": sum(1 for r in out if r["source"] == "Fabric list")}}
    if verdicts is None and fresh and _pilot_briefs(po_rows, bkey) is not None:
        _costs_memo.update(key=None, val=None, ask=None)     # the rows were found up to date only now, and the verdicts done
        return val
    _costs_memo.update(key=memo, val=val, ask=(po_rows, bkey) if out else None)    # the key as it was before: anything that moved meanwhile is worked out again
    return val


def costs_download(payload: dict = None):
    """The Right cost rows asked for (codes), or all of one source, as Excel."""
    payload = payload or {}
    rows = [dict(r) for r in costs()["rows"]]
    src, order, extra = payload.get("source"), payload.get("keys") or [], payload.get("extra") or {}
    key = lambda r: f"{r['source']}|{r.get('id') or r['code']}"
    if order:           # the rows asked for, in the order the page shows them
        at = {key(r): r for r in rows}
        pick = [at[k] for k in order if k in at]
    else:
        pick = [r for r in rows if not src or r["source"] == src]
    for r in pick:
        e = extra.get(key(r)) or {}
        r["status"], r["remarks"] = e.get("status"), e.get("remarks")
        r["trust_label"] = "; ".join([r["trust"]["label"]] + r["trust"]["reasons"]) if r.get("trust") else None
    cols = [("source", "Source"), ("code", "Fabric code"), ("description", "Description"), ("supplier", "Supplier"), ("fab_group", "Fab group"), ("route", "Route"),
            ("weave", "Weave"), ("finish", "Finish"), ("warp", "Warp yarn"), ("weft", "Weft yarn"), ("epi", "EPI"), ("ppi", "PPI"),
            ("width", "Finished width (in)"), ("should", "Should-cost Rs/m"), ("price", "Price paid (purchase orders) or quoted (fabric list) Rs/m"),
            ("gap", "Above should-cost Rs/m"), ("gap_pct", "Above should-cost %"), ("metres", "Metres"),
            ("excess", "Above should-cost Rs (gap x metres; minus = below)"), ("band", "Verdict: against the range against should-cost"),
            ("placeholders", "Placeholder rates used"), ("trust_label", "Is the tool sure"), ("rates_of", "Rates of"), ("status", "Status"), ("remarks", "Remarks")]
    df = pd.DataFrame([{h: r.get(k) for k, h in cols} for r in pick], columns=[h for _, h in cols])
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    return common.Download(buf.getvalue(), "RightCost.xlsx")
