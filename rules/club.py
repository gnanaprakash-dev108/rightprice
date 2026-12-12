"""Part F2.5, club orders to the next band (GP, 4 Dec 2026).

The rate master prices a small order higher: the order-size points on conversion (Order_Slab: below 1,000 m, 1,000 to
3,000 m, 3,000 m and above) or, on a mill's rate card, the quantity band (Quantity_Terms: a small-lot % on yarn-dyed
conversion under 800 m, a volume discount from 2,000 m). The upcharge is on conversion only, never on yarn (the engine's
rule, GP 3 Dec 2026). Fabrics of one Items group (the Fab group's construction) from one mill, ordered together, reach a
better band than each alone.

For each mill and Items group with two or more fabrics quoted (each code's latest quote) that the tool costs: each code's
metres (the quote's own; else Plan purchases'; else what was bought in the last 12 months, said which), each costed alone at
the band of its own metres and clubbed at the band of all their metres together, by the engine (masters.cost, on the same
choices and order month as its should-cost: whatif.costed's). The saving is should-cost alone less clubbed, a metre and
times the metres; shown only where some code moves to a better band. Sure and unsure rupees are added apart; a fabric whose
should-cost is not to be relied on is in no club. Read only."""
import threading

import data_calculator as dc
import masters
import store
import rate_card
from rules import brain, calculator, common, costing, fab_groups, walkaway

CARD, SLAB = "Rate card quantity", "Order size"
_kept = {"key": None, "val": {}}       # the engine's costings at a band, kept while Right cost's figures and the dated rates stay
_kept_lock = threading.Lock()


def _memo():
    """The costings memo for this request: the one kept from the last while nothing it rests on has changed (Right cost's
    figures: the fabric list, the rate master, the brain's costings, the settings; and the dated yarn rates), else a new one.
    Before Right cost has worked out its figures, a memo of this request alone."""
    from rules import rightcost
    rk = rightcost._costs_memo.get("key")
    if rk is None:
        return {}
    k = (rk, store.get().version("dated"))
    with _kept_lock:
        if _kept["key"] != k:
            _kept.update(key=k, val={})
        return _kept["val"]


def _bands(m, field):
    """[(label, lo, hi)] of the field's bands, the smallest first."""
    labels = m["Quantity_Terms"]["Quantity band"].tolist() if field == CARD else m["Order_Slab"]["Order size"].tolist()
    out = [(lab, *costing._qty_range(lab)) for lab in labels if costing._qty_range(lab)]
    return sorted(out, key=lambda x: x[1])


def band_of(bands, metres):
    """The band a quantity falls in (below the smallest band: the smallest; a gap between bands: the one below)."""
    pick = bands[0]
    for b in bands:
        if metres + 1e-9 >= b[1]:
            pick = b
    return pick


def _metres_bought():
    """{code: metres bought in the last 12 months} (brain.lines(): every line that counts in prices)."""
    win = fab_groups.default_period()
    _, by = brain.lines()
    return {code: sum(x[4] for x in brain.window(ls, win)) for code, ls in by.items()}


def same_order(r, codes):
    """The code of another fabric in the club this row repeats (the same mill's order typed twice: rightcost's duplicate_of,
    the same mill only), so its metres count once; None when it repeats nothing there (or only an older quote of its own code,
    which latest() already left out)."""
    d = r.get("duplicate_of")
    return d if d and str(d) != str(r.get("code")) and str(d) in codes else None


def _cost(ch, r, m, table, field, label, memo=None):
    """The engine's costing at a band; `memo`: the request's own {(choices, band, month): costing}, so the same costing is
    worked out once however many quotes rest on it."""
    from rules import mill_cards
    sel = dict(ch, **{field: label})
    m = mill_cards.masters_for_row(r, m)        # IA v3 F5: the quote's mill's card, as its should-cost (Standard without one)
    k = None
    if memo is not None:
        import json
        k = (json.dumps(sel, sort_keys=True, default=str), r.get("cost_month"), getattr(m, "card_key", None))
        if k in memo:
            return memo[k]
    got = masters.cost(sel, m, on=r.get("cost_month"), dated=table) if r.get("cost_month") else masters.cost(sel, m)
    if memo is not None:
        memo[k] = got
    return got


def clubs(group="", mill="", viewer=None):
    """Every club that saves: [{items_group, mill, field, codes: [...], metres, saving_sure, saving_unsure, ...}], of the
    viewer's own lines (H6, H10; None: viewer_now()). The costings memo (_memo) holds engine costings only: it stays shared."""
    import data_dated
    m = common.get_masters()
    lt = [r for r in walkaway.latest(viewer=viewer) if r.get("price") is not None or r.get("should") is not None]
    if group:
        lt = [r for r in lt if r.get("items_group") == group]
    if mill:
        from rules import mills
        mk = mills.mill_key(mill) or mill
        lt = [r for r in lt if walkaway.mill_of(r) == mk]
    by = {}
    for r in lt:
        if r.get("items_group") and walkaway.mill_of(r):
            by.setdefault((r["items_group"], walkaway.mill_of(r)), []).append(r)
    by = {k: v for k, v in by.items() if len(v) >= 2}
    if not by:
        return []
    with store.get().tx() as c:
        plan = {(p["fabric_code"], p["mill_key"]): p for p in dc.plan(c)}
    bought = None
    table = None
    memo = _memo()
    names = calculator.group_names(sorted({g for g, _ in by}))
    out = []
    for (g, mk), rs in sorted(by.items()):
        members, skipped = [], []
        here = {str(x.get("code")) for x in rs}
        for r in sorted(rs, key=lambda x: str(x.get("code"))):
            ch = r.get("cost_choices") or r.get("choices")
            twin = same_order(r, here)
            if twin:
                skipped.append({"code": r.get("code"), "why": f"the same order as {twin} (its metres counted once)"})
                continue
            if walkaway.left_out(r) or r.get("should") is None or not ch:
                skipped.append({"code": r.get("code"), "why": "its should-cost is not to be relied on" if walkaway.left_out(r) else "not costed"})
                continue
            q = r.get("metres")
            src = "the quote"
            if not q:
                pr = plan.get((str(r.get("code")), mk))
                q, src = (pr.get("metres"), "Plan purchases") if pr and pr.get("metres") else (None, None)
            if not q:
                bought = _metres_bought() if bought is None else bought
                q = round(bought.get(str(r.get("code"))) or 0) or None
                src = "bought in the last 12 months" if q else None
            if not q:
                skipped.append({"code": r.get("code"), "why": "no metres: not on the quote, Plan purchases or the purchases of the last 12 months"})
                continue
            members.append((r, ch, float(q), src))
        if len(members) < 2:
            continue
        card = [x for x in members if x[1].get(CARD) not in (None, "", rate_card.NO_QTY)]
        field = CARD if len(card) == len(members) else SLAB
        bands = _bands(m, field)
        total = sum(x[2] for x in members)
        club_band = band_of(bands, total)
        codes, fail = [], []
        if any(x[1].get("cost_month") for x in members) or any(x[0].get("cost_month") for x in members):
            table = data_dated.table() if table is None else table
        for r, ch, q, src in members:
            alone = band_of(bands, q)
            try:
                a, b_ = _cost(ch, r, m, table, field, alone[0], memo), _cost(ch, r, m, table, field, club_band[0], memo)
            except Exception as e:          # the engine refuses the band (a small-lot band on a fabric not yarn dyed)
                fail.append({"code": r.get("code"), "why": str(e)[:200]})
                continue
            per = round(a["total_per_m"] - b_["total_per_m"], 2)
            codes.append({"code": r.get("code"), "key": walkaway.key(r), "metres": round(q), "metres_from": src, "band_alone": alone[0],
                          "band_club": club_band[0], "should_alone": round(a["total_per_m"], 2), "should_club": round(b_["total_per_m"], 2),
                          "saving_per_m": per, "saving": round(per * q), "sure": calculator.sure(r), "quote": r.get("price"),
                          "moves": alone[0] != club_band[0]})
        if not any(x["moves"] and x["saving_per_m"] > 0.005 for x in codes):
            continue
        sure = [x for x in codes if x["sure"]]
        unsure = [x for x in codes if not x["sure"]]
        nxt = next((b for b in bands if b[1] > club_band[1]), None)
        mill_name = sorted({r.get("supplier") or mk for r in rs}, key=len)[-1]
        out.append({"items_group": g, "group_name": (names.get(g) or {}).get("name"), "mill_key": mk, "mill": mill_name, "field": field,
                    "codes": codes, "metres": round(total), "band_club": club_band[0], "left_out": skipped + fail,
                    "saving_sure": round(sum(x["saving"] for x in sure)), "saving_unsure": round(sum(x["saving"] for x in unsure)),
                    "next_band": None if nxt is None else {"band": nxt[0], "short_by": round(max(0.0, nxt[1] - total))},
                    "words": _words(codes, club_band[0], total, field)})
    out.sort(key=lambda x: (-x["saving_sure"], -x["saving_unsure"], x["items_group"], x["mill"]))
    return out


def _words(codes, band, total, field):
    moving = [x for x in codes if x["moves"]]
    what = "quantity band of the mill's rate card" if field == CARD else "order size"
    return (f"Ordered together, {len(codes)} fabrics come to {common._inr(total, 0)} m, "
            f"the {what} {band}: " + "; ".join(f"{x['code']} moves from {x['band_alone']} (Rs {common._inr(x['saving_per_m'])} a metre less)" for x in moving)
            + ". The upcharge is on conversion only, never on yarn.")


def view(group="", mill="", viewer=None):
    """GET /api/club?group=&mill=: the clubs that save, the most sure rupees first."""
    got = clubs(group or "", mill or "", viewer)
    return {"clubs": got, "count": len(got), "saving_sure": sum(x["saving_sure"] for x in got),
            "saving_unsure": sum(x["saving_unsure"] for x in got), "group": group or None,
            "how": ("Fabrics of one Items group from one mill, each costed alone at the band of its own metres and together at the "
                    "band of all their metres (the rate master's order size, or the mill's rate card quantity band). The upcharge "
                    "is on conversion only. Sure and unsure rupees are added apart.")}

