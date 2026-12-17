"""The supplier page: one mill, for the meeting with it."""
import re
from rules import common, costing, mills, pack, quote_totals, rightcost, tracker
from foundation import clock
import masters


# ------------------------------------------------------------------ supplier page
PO_QUESTIONS = 5        # the purchases to ask about: the largest sums paid above the usual range


def _mill_names(rows):
    """One mill's spellings, the one used most first."""
    n = {}
    for r in rows:
        if r["supplier"]:
            n[r["supplier"]] = n.get(r["supplier"], 0) + 1
    names = [k for k, _ in sorted(n.items(), key=lambda kv: (-kv[1], -len(kv[0])))]
    if names and len(names[0]) >= 23 and not re.search(r"(ltd|limited)\.?$", names[0].lower()):      # cut at 24 characters in the purchase orders
        fuller = [x for x in names if len(x) > len(names[0])] or [x for x in names if re.search(r"(ltd|limited)\.?$", x.lower())]
        if fuller:
            names.remove(fuller[0])
            names.insert(0, fuller[0])
    return names


def suppliers(viewer=None):
    """Every mill bought from or quoted by, one line each (a mill written two ways is one mill). The purchases are everyone's;
    the quotes the viewer's (H6; None: viewer_now()); a line shared with them to look at in none of it (Viewer.own)."""
    viewer = (rightcost.viewer_now() if viewer is None else viewer).own()
    d = rightcost.costs_for(viewer)
    by = {}
    for r in d["rows"]:
        k = mills.mill_key(r["supplier"])
        if not k:
            continue
        by.setdefault(k, []).append(r)
    won = {mills.mill_key(b["supplier"]): b for b in tracker.negotiations_summary(viewer)["suppliers"]}
    out = []
    for k, rows in by.items():
        # a code bought only on ZLOI orders is not counted as bought (GP, 27 Nov 2026: ZLOI in no figure)
        po = [r for r in rows if r["source"] == "Purchase orders" and r.get("price") is not None]
        fl = [r for r in rows if r["source"] == "Fabric list" and quote_totals.is_current(r)]
        t = won.get(k) or {}
        if not po and not fl:
            continue                    # bought only on ZLOI orders: its page still lists them apart, it counts as no purchase
        out.append({"key": k, "name": _mill_names(rows)[0], "bought": len(po), "quoted": len(fl),
                    "push": sum(1 for r in rows if r["band"] == "Push" and quote_totals.is_current(r)),
                    # the money above the range on Push rows the tool is sure of ranks the mills; the unsure rows' apart
                    "push_unsure": sum(1 for r in rows if r["band"] == "Push" and quote_totals.is_current(r) and not rightcost.firm(r)),
                    "above_range": round(sum(_above_range(r) for r in po + fl)),
                    "above_range_unsure": round(sum(_above_range(r, unsure=True) for r in po + fl)),
                    # the purchases alone (the supplier page's "Paid above the range" tile, the Dashboard): firm, and unsure apart
                    "bought_push": sum(1 for r in po if r["band"] == "Push" and rightcost.firm(r)),
                    "bought_above_range": round(sum(_above_range(r) for r in po)),
                    "bought_push_unsure": sum(1 for r in po if r["band"] == "Push" and not rightcost.firm(r)),
                    "bought_above_range_unsure": round(sum(_above_range(r, unsure=True) for r in po)),
                    "open": t.get("open", 0), "agreed": t.get("agreed", 0), "won": t.get("won", 0),
                    # Purchases > Supplier (part F1, moved from Right cost's Suppliers tab): the purchases' figures, one line a mill
                    **_bought_line(po)})
    # codes a mill sold only on letters of intent (ZLOI): not counted for it (GP, 27 Nov 2026), named by the ZLOI lines' own mill
    counted = {}
    for k, rows in by.items():
        counted[k] = {r["code"] for r in rows if r["source"] == "Purchase orders" and r.get("price") is not None}
    zl, names = {}, {}
    for r in d["rows"]:
        if r["source"] != "Purchase orders":
            continue
        for o in r.get("outliers") or []:
            k = mills.mill_key(o["mill"])
            if k and r["code"] not in counted.get(k, set()):
                zl.setdefault(k, set()).add(r["code"])
                names.setdefault(k, {}).setdefault(o["mill"], 0)
                names[k][o["mill"]] += 1
    from rules import brain
    for code, ls in brain.zloi().items():           # codes bought only on letters of intent have no row of their own
        for o in ls:
            k = mills.mill_key(o["mill"])
            if k and code not in counted.get(k, set()):
                zl.setdefault(k, set()).add(code)
                names.setdefault(k, {}).setdefault(o["mill"], 0)
                names[k][o["mill"]] += 1
    import data_purchases as dp
    import store
    with store.get().tx() as c:
        rts = dp.returns(c)
    back = {}
    for r in rts:                   # lines returned to the supplier (series 930), a quality flag on the mill's line
        back[r["mill_key"]] = back.get(r["mill_key"], 0) + 1
    for x in out:
        x["zloi"] = len(zl.get(x["key"], ()))
        x["returned"] = back.get(x["key"], 0)
    listed = {x["key"] for x in out}
    zloi_only = sorted(({"key": k, "name": max(names[k], key=lambda n: (names[k][n], len(n))), "codes": len(v)} for k, v in zl.items() if k not in listed),
                       key=lambda z: (-z["codes"], z["name"]))
    return {"ready": d["ready"], "updating": d.get("updating", False), "freight": _freight(), "suppliers": sorted(out, key=lambda s: (-s["above_range"], -s["bought"] - s["quoted"], s["name"])),
            "zloi_only": zloi_only}


def _bought_line(po):
    """A mill's line on Purchases > Supplier, from its purchases (the rows with a price paid): the metres, the price paid and
    the should-cost over the same metres, the average gap, and the verdicts (as the supplier page counts them)."""
    # the metres and the price paid on every purchase with a price, costed or not (a mill of non-cotton fabrics is still
    # one we bought from: the cold review of 2 Dec 2026); should-cost and the gap on the costed ones, over the same metres
    a_ = [r for r in po if r.get("metres") and r.get("price")]
    # a fabric costed on another route than its dye method (the data conflicts) counts as not costed (recheck 2)
    m = [r for r in a_ if r.get("should") is not None and not r.get("route_note") and not rightcost.blend_unsure(r)]
    met_all, met = sum(r["metres"] for r in a_), sum(r["metres"] for r in m)
    paid_all = sum(r["price"] * r["metres"] for r in a_) / met_all if met_all else None
    paid = sum(r["price"] * r["metres"] for r in m) / met if met else None
    should = sum((r["should"] + (r.get("freight") or 0.0)) * r["metres"] for r in m) / met if met else None
    # paid, should-cost and the gap on the same costed metres (the recheck of 2 Dec 2026: a gap must follow from the columns
    # beside it); the metres and price paid of the fabrics not costed apart
    un = [r for r in a_ if r.get("should") is None or r.get("route_note") or rightcost.blend_unsure(r)]
    firm_m = sum(r["metres"] for r in m if rightcost.firm(r))
    met_un = sum(r["metres"] for r in un)
    gap = None if not paid or not should else round((round(paid, 2) / round(should, 2) - 1) * 100, 1)
    # part P2 (gap study row 9, the review of 3394deb): the mill's own band, over exactly the rows its gap is over and weighted
    # as the gap is. The gap is paid over should-cost (+ freight) on the same metres, so each fabric's own gap counts by its
    # should-cost's rupees (should + freight) x metres; its band is each fabric's range against should-cost, weighted the
    # same. While any of those rows has no range yet (the brain still working it out), there is no band, said so, rather than
    # a band over fewer rows than the gap, which could flip its place as the brain goes on.
    lo = hi = against = None
    band_note = None
    if m and gap is not None:
        if all(r.get("range") for r in m):
            wt = [((r["should"] + (r.get("freight") or 0.0)) * r["metres"], r["range"]) for r in m]
            tot = sum(w for w, _ in wt)
            if tot > 0:
                lo, hi = sum(w * g[0] for w, g in wt) / tot, sum(w * g[1] for w, g in wt) / tot
                against = "above" if gap > round(hi, 1) else "below" if gap < round(lo, 1) else "inside"
        else:
            waiting = sum(1 for r in m if not r.get("range"))
            band_note = (f"The band is still being worked out ({waiting} of {len(m)} costed {'fabric has' if len(m) == 1 else 'fabrics have'} "
                         "no usual range yet)")
    return {"metres": round(met), "paid": None if paid is None else round(paid, 2),
            "should": None if should is None else round(should, 2),
            "gap": gap, "band_lo": None if lo is None else round(lo, 1), "band_hi": None if hi is None else round(hi, 1), "against": against,
            "band_note": band_note,
            # the tool unsure of most of those metres: the gap is marked so, as the mill's page and Home say (recheck 2)
            "gap_unsure": bool(met) and firm_m < met / 2,
            "metres_uncosted": round(met_un), "paid_uncosted": round(sum(r["price"] * r["metres"] for r in un) / met_un, 2) if met_un else None,
            "metres_all": round(met_all), "paid_all": None if paid_all is None else round(paid_all, 2),
            "bought_high": sum(1 for r in po if r["band"] == "Ask break-up, above range"),
            "bought_unsure": sum(1 for r in po if r["band"] == "Ask break-up"),
            "bought_not_costed": sum(1 for r in po if r["band"] in ("Not costed", "Working it out"))}


def _above_range(r, unsure=False):
    """Rupees above the top of the usual range, times the metres: sure, or with unsure the tool's unsure ones (shown apart,
    never added in). A quote (a Fabric list row) is quote_totals' (part P1, the cold review of PR 68: one rule with the cards,
    the Mills tab, Home, the desk and the meeting sheet: Push or Ask break-up above the range, an older quote or a blend on
    rates not confirmed yet in no sum). A purchase: a Push row, the price paid less the top of the range (both to the paisa,
    as the brief prints them); sure by rightcost.trust."""
    if r.get("source") == "Fabric list":
        return quote_totals.above_range_rs(r) if quote_totals.tally(r) == (quote_totals.ABOVE_UNSURE if unsure else quote_totals.ABOVE_SURE) else 0.0
    if r["band"] != "Push" or not r.get("range") or not r.get("metres") or r.get("should") is None or r.get("price") is None:
        return 0.0
    if rightcost.firm(r) == unsure:
        return 0.0
    # a price paid is set against should-cost + freight (GP, 1 Dec 2026; a quote's freight is 0)
    upper = round(round(r["should"] + (r.get("freight") or 0.0), 2) * (1 + r["range"][1] / 100), 2)     # freight: Rs a metre, this fabric's
    return max(0.0, round(round(r["price"], 2) - upper, 2)) * r["metres"]


def _bought_rates(po):
    """Which rates the purchases are costed on (stage 5): the yarn rates of each order month where a dated rate exists,
    today's otherwise. In words for the page, with the counts."""
    known = [r for r in po if (r.get("rates") or {}).get("month")]
    dated_n = sum(1 for r in known if r["rates"]["dated"])
    by = {}
    for r in known:
        by[r["rates"]["month"]] = by.get(r["rates"]["month"], 0) + 1
    months = ", ".join(f"{masters.month_label(k)}: {n}" for k, n in sorted(by.items()))
    if not po:
        text = ""
    elif not known:
        from rules import dated
        text = dated.costing_basis()
    elif dated_n == 0:
        from rules import dated
        text = dated.TODAY_ONLY
    else:
        from rules import dated
        text = dated.costing_basis() + f" {dated_n} of {len(known)} use at least one dated yarn rate (by order month, {months})."
    return {"of": len(po), "known": len(known), "dated": dated_n, "by_month": by, "text": text}


def _hold_counter(questions, ng, b, code):
    """A counter already made is the figure to hold: never ask for more than it."""
    c = ng.get("counter") if ng else None
    if c is None or b["stance"] != "push" or c >= b["settle_up_to"]:
        return questions
    first = (f"{code}: hold our counter of Rs {common._inr(c)}. The mill's Rs {common._inr(b['quote'])} is still Rs {common._inr(b['above_band'])} a metre above the top of "
             f"the range against should-cost (Rs {common._inr(b['settle_up_to'])}): what explains the difference? Do not go above Rs {common._inr(b['settle_up_to'])}.")
    return [first] + list(questions[1:])


def _side(rows):
    """The figures of one side of the page (bought, or quoted): verdict counts and the money, each kind apart and
    never netted. A fabric agreed in the tracker is closed: it is counted apart, not as money to push on."""
    live = [r for r in rows if quote_totals.is_current(r)]   # older quotes in no total (part P1)
    closed = [r for r in live if r.get("tracked") == "Agreed"]
    live = [r for r in live if r.get("tracked") != "Agreed"]
    cnt = {}
    for r in live:
        cnt[r["band"]] = cnt.get(r["band"], 0) + 1
    ex = lambda bands, sign=0, sure=None: round(sum(r["excess"] or 0 for r in live if r["band"] in bands and (sign == 0 or (r["excess"] or 0) * sign > 0)
                                                     and (sure is None or rightcost.firm(r) == sure)))
    push_unsure = [r for r in live if r["band"] == "Push" and not rightcost.firm(r)]
    with_m = [r for r in live + closed if r.get("metres") and r.get("price") and r.get("should") is not None]
    priced = [r for r in live + closed if r.get("metres") and r.get("price")]          # costed or not (the cold review of 2 Dec 2026)
    return {"fabrics": len(live) + len(closed), "duplicates": len(rows) - len(live) - len(closed), "counts": cnt,
            "metres": round(sum(r["metres"] for r in with_m)), "metres_all": round(sum(r["metres"] for r in priced)),
            "value": round(sum(r["price"] * r["metres"] for r in with_m)), "value_all": round(sum(r["price"] * r["metres"] for r in priced)),
            "should_value": round(sum((r["should"] + (r.get("freight") or 0.0)) * r["metres"] for r in with_m)),
            "above_range": round(sum(_above_range(r) for r in live)),      # summed unrounded, rounded once (as /api/suppliers)
            "push_excess": ex(("Push",), sure=True), "fair_excess": ex(("Fair",)), "below_saving": -ex(("Below",)),
            # Push rows the tool is unsure of (its Fab group always paid far more, or a placeholder could change the advice):
            # their money is shown apart and is in neither total above
            "push_unsure": len(push_unsure), "push_unsure_excess": ex(("Push",), sure=False),
            "above_range_unsure": round(sum(_above_range(r, unsure=True) for r in live)),
            "unsure_high": cnt.get("Ask break-up, above range", 0), "unsure_high_excess": ex(("Ask break-up, above range",), 1),
            "unsure_other": cnt.get("Ask break-up", 0), "check_excess": ex(("Check quote",)),
            "agreed": len(closed), "agreed_above_range": round(sum(_above_range(r) for r in closed)),
            "agreed_unsure": sum(1 for r in closed if str(r["band"]).startswith("Ask break-up")),
            "moved": sum(1 for r in live if r.get("tracked") == "Open"),
            "no_metres": sum(1 for r in live if r.get("price") and not r.get("metres"))}


def supplier(mill: str, viewer=None):
    """One mill, for the meeting with it: what was bought and what is quoted, each fabric's verdict, the money above
    the usual range, its sheets' sums that are off, where each negotiation stands, and the questions to take along. The
    quotes, negotiations and questions on them are the viewer's (H6; None: viewer_now()); a line shared with them to look at
    in none of it (Viewer.own)."""
    viewer = (rightcost.viewer_now() if viewer is None else viewer).own()
    key = mills.mill_key(mill)
    d = rightcost.costs_for(viewer)
    rows = [dict(r) for r in d["rows"] if mills.mill_key(r["supplier"]) == key]         # copies: the page changes its rows
    zl = _outliers(key) if key else []       # a mill of the purchase history with ZLOI lines only has a page too: 0 bought
    from rules import purchases
    to_check = purchases.to_check_for_mill(key) if key else []      # prices held apart to check in SAP: counted nowhere
    imports = _imports(key) if key else []
    held_name = purchases.mill_in_history(key) if key else None     # every mill of the purchase history has a page (an import mill too)
    from rules import fab_groups
    returned = fab_groups.returns_for_mill(key) if key else fab_groups.returns_summary([], {})     # GP, 1 Dec 2026: a quality flag
    if not key or (not rows and not zl and not to_check and not imports and not held_name and not returned["lines"]):
        raise common.Refused(404, "No fabric bought from or quoted by that mill")
    from rules import mill_cards
    m = mill_cards.masters_for(mill)        # IA v3 F5 (as named or by its card key, mill_cards.to_key): the mill's own card when it has one, else Standard rates
    po = [r for r in rows if r["source"] == "Purchase orders" and r.get("price") is not None]     # ZLOI-only codes: listed apart, not bought
    fl = [r for r in rows if r["source"] == "Fabric list"]
    negos = {k: tracker.nego_summary(v) for k, v in tracker._negos(viewer).items() if v.get("events")}

    # a quoted fabric with a price from the mill in the tracker is judged on that price: the agreed price, or the
    # mill's latest. Its verdict, its money above the range and its questions all follow it.
    live_q = []         # (row, brief, the sheet's own figures still apply)
    for r in fl:
        ng = negos.get(f"Fabric list|{r['id']}")
        ref = None if not ng else (ng["agreed"] if ng["status"] == "Agreed" else ng["latest"])
        if ref is None or r.get("duplicate_of") or r.get("problems") or not r.get("choices"):
            continue
        r["sheet_price"], r["tracked"], r["first_quote"] = r["price"], ng["status"], ng["first"]
        try:
            res = masters.cost(dict(r["choices"], **{"Quoted price (Rs/m)": ref}), m)
            b = costing.brief(res, m, r["metres"], (), r["choices"])
        except Exception:
            b = None
        if b is None:
            continue
        band = "Check quote" if b["implausible"] else rightcost.STANCE_BAND[b["stance"]]
        if band == "Ask break-up" and b["gap_pct"] * 100 > b["band"]["hi"] * 100:
            band = "Ask break-up, above range"
        r.update(price=b["quote"], gap=b["gap"], gap_pct=b["gap_pct"] * 100, band=band, excess=b["at_stake"],
                 range=[b["band"]["lo"] * 100, b["band"]["hi"] * 100], why_unsure=b["weak"], ask_first=b["ask_first"])
        # part F2: a quote's Items group is shown, but its trust is judged as before (no group), as Right cost judges it
        r["trust"] = rightcost.trust(dict(r, fab_group=None) if r.get("source") == "Fabric list" else r)
        if ng["status"] != "Agreed":
            live_q.append((r, b, abs(ref - (r["sheet_price"] or ref)) < 0.005))
    for r in rows:
        r["above_range"] = 0 if not quote_totals.is_current(r) else round(_above_range(r))
        r["above_range_unsure"] = 0 if not quote_totals.is_current(r) else round(_above_range(r, unsure=True))

    # the quoted side's sums and questions come from the negotiation pack of this mill's list rows
    quoted_q, sums, not_costed, sheets = [], [], [], 0
    moved = {r["id"]: (r, b, same) for r, b, same in live_q}
    if fl:
        try:
            p = pack.pack({"ids": [r["id"] for r in fl]}, viewer)
            not_costed = [{"code": n["code"], "why": n["why"]} for n in p["not_costed"]]
            sheets = sum(1 for r in p["rows"] if r.get("has_sheet"))
            for r in sorted(p["rows"], key=lambda r: -(r["above_range_money"] or 0)):
                if r["duplicate_of"]:
                    continue
                ng = negos.get(f"Fabric list|{r['id']}")
                if ng and ng["status"] == "Agreed":
                    continue            # agreed: nothing left to ask (it is in the negotiations table)
                if r["id"] in moved and not moved[r["id"]][2]:
                    # the mill has moved since its sheet: ask on the price it is at now
                    row, b, _ = moved[r["id"]]
                    first = row.get("first_quote")
                    lead = f"{r['code']}: the mill is now at Rs {common._inr(b['quote'])}" + (
                        f", up from its first quote of Rs {common._inr(first)}" if first is not None and b["quote"] > first + 0.005 else
                        f", down from its first quote of Rs {common._inr(first)}" if first is not None and b["quote"] < first - 0.005 else "") + (
                        f" (its sheet said Rs {common._inr(row['sheet_price'])})" if row.get("sheet_price") else "") + (
                        f"; our counter is Rs {common._inr(ng['counter'])}" if ng["counter"] is not None else "") + ". "
                    q_row = {"code": r["code"], "stance": "check" if b["implausible"] else b["stance"], "quote": b["quote"], "should": b["should"],
                             "gap": b["gap"], "gap_pct": b["gap_pct"], "upper": b["settle_up_to"], "above_band": b["above_band"], "sums": [],
                             "own_gap": None, "own_price": None, "quantity": row["metres"], "mill": {}, "from_mill": False, "inputs": row["choices"], "notes": []}
                    qs_ = pack._questions(q_row, b, m) if b["stance"] != "fair" else [f"{r['code']} is now inside its range against should-cost (up to Rs {common._inr(b['settle_up_to'])}): close it" + (
                        f" at the mill's Rs {common._inr(b['quote'])}, which is at or below our counter of Rs {common._inr(ng['counter'])}." if ng["counter"] is not None and b["quote"] <= ng["counter"] + 0.005
                        else f" at or near our counter of Rs {common._inr(ng['counter'])}." if ng["counter"] is not None else ".")]
                    quoted_q += [{"code": r["code"], "text": (lead if n == 0 else "") + q} for n, q in enumerate(x.replace(f"{r['code']}: hold our", "Hold our") for x in _hold_counter(qs_, ng, b, r["code"]))]
                    if r["own_price"] is not None and b["quote"] - r["own_price"] >= 0.01:      # its own build-up is below what it now asks
                        gap_ = round(b["quote"] - r["own_price"], 2)
                        sums.append({"code": r["code"], "sums": [f"its sheet priced it at Rs {common._inr(r['quote'])}; it now asks Rs {common._inr(b['quote'])}"], "quote": b["quote"],
                                     "own_price": r["own_price"], "own_gap": gap_, "own_at_stake": round(gap_ * row["metres"]) if row.get("metres") else None})
                    continue
                else:
                    quoted_q += [{"code": r["code"], "text": q} for q in (_hold_counter(r["questions"], ng, {"stance": r["stance"], "settle_up_to": r["upper"], "quote": r["quote"], "above_band": r["above_band"]}, r["code"]) if ng else r["questions"])]
                if r["sums"]:
                    sums.append({"code": r["code"], "sums": r["sums"], "quote": r["quote"], "own_price": r["own_price"],
                                 "own_gap": r["own_gap"], "own_at_stake": r["own_at_stake"]})
            for n in p["not_costed"]:
                if n["sums"]:
                    sums.append({"code": n["code"], "sums": n["sums"], "quote": None, "own_price": n["own_price"], "own_gap": n["own_gap"], "own_at_stake": None})
        except common.Refused:
            pass
    # the same cloth quoted at the same price under several codes: asked once
    merged, at = [], {}
    for q in quoted_q:
        body = q["text"].replace(q["code"], "\x00")
        if body in at:
            at[body]["also"].append(q["code"])
        else:
            at[body] = dict(q, also=[])
            merged.append(at[body])
    quoted_q = [{"code": q["code"], "also": list(dict.fromkeys(q["also"])), "text": q["text"] + (f" (The same holds for {', '.join(dict.fromkeys(q['also']))}.)" if q["also"] else "")} for q in merged]

    # the purchases to ask about: the largest sums paid above the usual range, with what would have to be true
    bought_q, same, cloth = [], {}, {}
    for r in po:
        if r["above_range"] > 0:
            cloth[(r["price"], round(r["should"], 2))] = cloth.get((r["price"], round(r["should"], 2)), 0) + r["above_range"]
    asked = set(sorted(cloth, key=lambda k: -cloth[k])[:PO_QUESTIONS])       # the same cloth at the same price under several codes is one question
    for r in sorted([r for r in po if r["above_range"] > 0], key=lambda r: (-cloth[(r["price"], round(r["should"], 2))], -r["above_range"])):
        if (r["price"], round(r["should"], 2)) not in asked:
            break
        try:
            # on the yarn rates of its order month, as Right cost works its verdict out (stage 5)
            res = masters.cost(r["choices"], m, on=(r.get("rates") or {}).get("month"))
            b = costing.brief(res, m, r["metres"], (), r["choices"])
            if b is None or b["stance"] != "push":
                continue
            row = {"code": r["code"], "stance": "push", "quote": b["quote"], "should": b["should"], "gap": b["gap"], "gap_pct": b["gap_pct"],
                   "upper": b["settle_up_to"], "above_band": b["above_band"], "sums": [], "own_gap": None, "own_price": None,
                   "quantity": r["metres"], "mill": {}, "from_mill": False, "inputs": r["choices"], "notes": []}
            twin = same.get((r["price"], round(r["should"], 2)))
            if twin is not None:        # the same cloth at the same price under another code: one question, the codes named
                twin["also"].append(r["code"])
                twin["above_range"] += r["above_range"]
                continue
            for n, q in enumerate(pack._questions(row, b, m)):
                item = {"code": r["code"], "text": f"Bought at Rs {common._inr(b['quote'])} a metre ({common._inr(r['metres'], 0)} m). " + q,
                        "above_range": r["above_range"], "also": []}
                bought_q.append(item)
                if n == 0:
                    same[(r["price"], round(r["should"], 2))] = item
        except Exception:
            continue
    for q in bought_q:
        if q["also"]:
            q["text"] += f" The same cloth at the same price was bought as {', '.join(q['also'])}; Rs {common._inr(q['above_range'], 0)} above the range on all of them."
    # fabrics that look high but that the tool is unsure of: name the largest, and ask for their break-up
    high = sorted([r for r in rows if r["band"] == "Ask break-up, above range" and quote_totals.is_current(r) and r.get("tracked") != "Agreed"],
                  key=lambda r: -(r["excess"] or 0))
    unsure_q = []
    if high:
        named = "; ".join(f"{r['code']} ({'quoted' if r['source'] == 'Fabric list' else 'bought at'} Rs {common._inr(r['price'])} against our cost of Rs {common._inr(r['should'])})" for r in high[:3])
        unsure_q.append(f"These look high, but our costing of this kind of cloth is not yet firm, so we need your break-up before we say more: {named}"
                        + (f"; and {len(high) - 3} more" if len(high) > 3 else "") + ". Please send the cost break-up (yarn count and rate, wastage, weaving per pick, dyeing per kilo, finish, margin).")

    # the tracker: where each negotiation with this mill stands
    dups = tracker._list_duplicates(blocking=True, viewer=viewer)
    track, won, lost, agreed, open_ = [], 0, 0, 0, 0
    for k, v in tracker._negos(viewer).items():
        if not v.get("events") or mills.mill_key(v.get("supplier")) != key:
            continue
        s_ = tracker.nego_summary(v)
        counted = s_["counted"] and k not in dups
        track.append({"key": k, "code": v.get("code") or k, "status": s_["status"], "first": s_["first"], "latest": s_["latest"], "agreed": s_["agreed"],
                      "counter": s_["counter"], "reopened": s_["reopened"], "won_per_m": s_["won_per_m"], "won": s_["won"] if counted else None,
                      "counted": counted, "warnings": s_["warnings"], "last_date": s_["last_date"], "metres": v.get("metres")})
        agreed += s_["status"] == "Agreed"
        open_ += s_["status"] != "Agreed"
        if counted:
            won += s_["won"]
            lost -= min(0, s_["won"])
    track.sort(key=lambda t: (t["status"] == "Agreed", t["last_date"] or ""), reverse=False)

    general = list(unsure_q)
    if returned["lines"]:           # the constructions the mill could not make to standard: asked about before ordering again
        first_ = returned["constructions"][0]
        general.append(f"Returned to you: {common.inr(returned['lines'])} {'line' if returned['lines'] == 1 else 'lines'} on "
                       f"{common.inr(len(returned['constructions']))} {'construction' if len(returned['constructions']) == 1 else 'constructions'} "
                       f"(the most: {first_['group'] or first_['codes'][0]}{', ' + first_['name'] if first_['name'] else ''}). What went wrong, "
                       "and what has changed so that the next order of these is made to standard?")
    b_side, q_side = _side(po), _side(fl)
    unsure = b_side["unsure_high"] + b_side["unsure_other"] + q_side["unsure_high"] + q_side["unsure_other"]
    hint = None
    if unsure:
        types = {}
        for r in rows:
            if str(r["band"]).startswith("Ask break-up") and quote_totals.is_current(r):
                t = f"{(r.get('route') or '').lower()} {(r.get('weave_group') or '').lower()}".strip() or "other"
                types[t] = types.get(t, 0) + 1
        top = sorted(types.items(), key=lambda kv: -kv[1])[:3]
        general.append(f"Please fill one cost sheet for each of these kinds of cloth: {', '.join(t for t, _ in top)}{' (and the others we buy from you, if you can)' if len(types) > 3 else ''}. "
                       "It should show the yarn, wastage, weaving per pick, dyeing, finish, overhead and margin.")
        hint = (f"The tool cannot judge {unsure} of this mill's fabrics yet ({', '.join(f'{t}: {n}' for t, n in top)}{', and others' if len(types) > 3 else ''}). "
                "The cost sheet template is on Rates and settings > Mill rate card > Mill cost sheets; a filled sheet from the mill firms up the rates.")
    for t in track:
        if t["status"] != "Agreed":
            where = f"the mill is at Rs {common._inr(t['latest'])}" if t["latest"] is not None else "the mill has not quoted"
            general.append(f"{t['code']} is still open: {where}" + (f", our counter is Rs {common._inr(t['counter'])}" if t["counter"] is not None else "") + ". Close it or agree the next step.")
    slim = lambda r: {k: r.get(k) for k in ("source", "id", "code", "description", "route", "weave_group", "should", "price", "gap", "gap_pct", "metres", "excess",
                                              "band", "range", "duplicate_of", "problems", "why_unsure", "placeholders", "above_range", "tracked", "sheet_price", "first_quote",
                                              "rates", "trust", "above_range_unsure", "weave", "warp", "weft", "epi", "ppi", "width", "route_note")}
    names = _mill_names(rows) if rows else [(zl or to_check or imports)[0]["mill"] if (zl or to_check or imports) else held_name]
    return {"key": key, "name": names[0], "names": names, "ready": d["ready"],
            # the mill's line as the supplier list gives it, the same function (recheck 3: one figure on the list, the page and Home)
            "line": _bought_line([r for r in po if r.get("price") is not None]),
            "bought": dict(b_side, rows=[slim(r) for r in sorted(po, key=lambda r: (-r["above_range"], -(r["excess"] or 0)))],
                           rates=_bought_rates(po) if d["ready"] else {"of": len(po), "known": 0, "dated": 0, "by_month": {}, "text": ""}),
            "quoted": dict(q_side, rows=[slim(r) for r in sorted(fl, key=lambda r: (r.get("tracked") == "Agreed", -r["above_range"]))], not_costed=not_costed, sheets=sheets),
            "sums": sums, "hint": hint, "today": common._day(clock.today_iso()),
            "tracker": {"fabrics": len(track), "agreed": agreed, "open": open_, "won": round(won), "lost": round(lost), "items": track},
            "questions": {"quoted": quoted_q, "bought": bought_q, "general": general},
            "outliers": zl, "to_check": to_check, "imports": imports,
            # returned to the supplier (series 930): the constructions it could not make to standard; learning, never prices
            "returned": returned,
            # the basis of every comparison of a price paid (GP, 1 Dec 2026): delivered, without GST; freight set or not
            "freight": _freight(),
            # bought from only on lines in no rupee figure (imports, sampling, stock transfers ...): said, not guessed
            "history_only": not rows,
            "rates_card": mill_cards.label_of_masters(m)}      # IA v3 F5: the rates its costings are on


def _imports(key):
    """The mill's import lines, converted on their month's exchange rate: in none of the figures above."""
    from rules import purchases
    return purchases.imports_for_mill(key)


def _outliers(key):
    """The mill's ZLOI order lines (letters of intent), shown apart; they are in none of the figures above."""
    from rules import purchases
    return purchases.outliers_for_mill(key)


def _freight():
    from rules import app_settings
    return app_settings.freight()
