"""Home's money row and "Negotiate first" (part Home money, GP's decision of 3 Dec 2026; the iFactory gap study, the
Dashboard's P1 rows). Four tiles on top of Home and the list behind each, worked out from what the rest of the app already
holds, with no formula of its own:

- "Above the range, firm": the rupees paid above the range on the purchases of the last 12 months whose code's verdict in
  Right cost is Push and the tool is sure of (rightcost.firm: the supplier page's verdict), each purchase above its bar by
  the group page's own classifier (fab_groups.judged / classify / well_above: the bar is the higher of the top of what the
  Fab group usually pays and the code's own reliable should-cost plus freight; "well above" by the settings' minimum % and
  rupees). (price - bar) x metres, summed: the same rupees as each group page's "Priced well above the group" for those
  codes. A Push code none of whose purchases is above that bar (above the range against should-cost, inside what the group
  usually pays), or whose group has no range yet, is listed apart and not added; so are the Push codes the tool is unsure of.
- "n of m codes above the range": n the codes counted in the first tile; m the codes bought with a price and a reliable
  should-cost (the "fabrics costed and bought" of Home's accuracy tile).
- "Paid against should-cost": supplier._bought_line over every purchase row: the metres-weighted price paid over
  should-cost plus freight, less one, on the codes with a reliable should-cost: the Supplier list's own figure, all mills.
- "Every 1% = Rs X": 1% of the value bought in the last 12 months: every line that counts in prices (brain.lines(): the
  bulk series 331 and M33 in rupees per metre; samples, ZLOI, imports, per-kilo lines and prices held apart never),
  price x metres. Its base is said beside it.

Bulk only, the last 12 months (fab_groups.default_period()), as every verdict. Read only."""
from foundation.parts import Router
from rules import brain, dated, fab_groups, rightcost, supplier

router = Router("Home money")
TOP = 10                    # "Negotiate first" shows the ten largest; See all asks for the rest

# each tile's one line of how it is worked out (the tile shows it; TILE_HOW, folded under it, says it in full)
TILE_LINE = {
    "above": "(paid − bar) × metres, on firm Push purchases; bar = the higher of the group's usual top and should-cost + freight",
    "codes": "codes counted on the left, of every code bought with a reliable should-cost",
    "paid": "Σ paid × metres ÷ Σ (should-cost + freight) × metres − 1, reliable codes only",
    "lever": "1% of Σ price × metres bought: bulk 331/M33 in Rs a metre; samples and letters of intent (ZLOI) out",
}
TILE_HOW = {
    "above": ("Each purchase of the last 12 months of a fabric whose verdict is Push and the tool is sure of, less its bar, times "
              "its metres, added up. The bar is the higher of the top of what its Fab group usually pays and its own should-cost "
              "plus freight, as the Fab group page sets it; a purchase counts once it is above the bar by the settings' minimum. "
              "Push fabrics the tool is unsure of, and Push fabrics bought inside what their group usually pays, are shown apart "
              "and never added in."),
    "codes": ("The fabric codes counted in \"Above the range, firm\", out of every code bought in the last 12 months with a price "
              "paid and a should-cost the tool can rely on (the fabrics of the accuracy tile)."),
    "paid": ("The price paid times the metres, over should-cost plus freight times the same metres, less one: every code bought "
             "in the last 12 months with a should-cost the tool can rely on (a code whose dye route and pattern disagree is left "
             "out). The Supplier list's own figure, for all mills together."),
    "lever": ("1% of what was bought: price paid times metres on every line that counts in prices in the last 12 months. Bulk "
              "orders (series 331 and M33) in rupees per metre; samples (321, M70), letters of intent (ZLOI), imports, lines per "
              "kilo and prices held apart to check are not in it."),
}


def _period():
    p = fab_groups.period()
    return {"from": p["from"], "to": p["to"], "label": p["label"]}


def bought_base():
    """What the 1% rests on: every line that counts in prices dated in the last 12 months (brain.lines(), brain.window()):
    {value (Rs, price x metres), metres, lines, codes, from, to}."""
    win = fab_groups.default_period()
    _, by = brain.lines()
    value = metres = 0.0
    n = codes = 0
    for ls in by.values():
        got = brain.window(ls, win)
        codes += bool(got)
        for x in got:
            value += x[4] * x[5]
            metres += x[4]
            n += 1
    return {"value": round(value), "metres": round(metres), "lines": n, "codes": codes, "from": win[0], "to": win[1]}


def judge_codes(codes):
    """How the group pages judge these codes' purchases of the last 12 months (fab_groups.judged and well_above, the one
    classifier): {code: {group, group_name, enough (the group has a range), upper (its top), median, lines (the code's
    purchases judged), well (those priced well above the group, as its page lists them)}}. A code in no group is left out.
    Kept while the purchases, the rates, the costings, the settings and the period are unchanged."""
    import data_purchases as dp
    import data_dated
    from rules import app_settings, common
    codes = frozenset(codes)
    key = (fab_groups.version(), common.rates_key(), brain.version(), data_dated.version(), fab_groups.default_period(),
           tuple(sorted(app_settings.values().items())), codes)
    if _judged_memo.get("key") == key:
        return _judged_memo["val"]
    st = fab_groups.need_db()
    with st.tx() as c:
        groups = dp.groups(c)
        fabs = dp.fabrics(c, codes=sorted(codes), read=False)
        gid_of = {code: fab_groups.final(groups, f["fab_group_id"]) for code, f in fabs.items() if f.get("fab_group_id") is not None}
        got = {gid: fab_groups.gather(c, gid, groups) for gid in set(gid_of.values())}
    out = {}
    for gid, g in got.items():
        j = fab_groups.judged(g)
        well = fab_groups.well_above(j)
        rng = j["range"]
        for code in (k for k, v in gid_of.items() if v == gid):
            out[code] = {"group": groups[gid]["code"], "group_name": groups[gid]["name"], "enough": bool(rng.get("enough")),
                         "upper": rng.get("upper"), "median": rng.get("median"),
                         "lines": sum(1 for r in j["lines"] if r["fabric_code"] == code),
                         "well": [a for a in well if a["code"] == code]}
    _judged_memo.update(key=key, val=out)
    return out


_judged_memo = {}


def _rows(r, j):
    """One Push purchase code, as "Negotiate first" lists it: a row for each mill it was bought from above the range (one row,
    with no purchases, when none was). Each carries Right cost's verdict and gap for the code (its supplier page's own) and
    what its group page counts of that mill's purchases: those priced well above the group (each against the higher of the
    group's range top and the code's own should-cost plus freight), their bar and the rupees above it."""
    from rules import mills
    well = j["well"] if j else []
    upper = (j or {}).get("upper")
    by = {}
    for a in well:
        by.setdefault(mills.mill_key(a["mill"]) or a["mill"], []).append(a)
    code_row = {"key": rightcost.key_of(r), "code": r["code"], "description": r.get("description") or "",
                "fab_group": (j or {}).get("group") or r.get("fab_group"), "group_upper": upper,
                "band": r["band"], "firm": rightcost.firm(r), "trust": (r.get("trust") or {}).get("label"),
                # Right cost's own figures for the code (its supplier page's): the price paid over its metres, should-cost + freight
                "code_mill": r.get("supplier") or "", "code_mill_key": r.get("mill"), "price": r["price"], "should": r["should"],
                "freight": round(r.get("freight") or 0.0, 2), "delivered": round(r["should"] + (r.get("freight") or 0.0), 2),
                "gap": r.get("gap"), "gap_pct": r.get("gap_pct"), "metres": r.get("metres"), "rates_of": r.get("rates_of"),
                "above_range_vs_should": round(supplier._above_range(r) or supplier._above_range(r, unsure=True)),
                "purchases_in_period": (j or {}).get("lines", 0)}
    out = []
    for k, ws in sorted(by.items()) or [(r.get("mill"), [])]:
        met = sum(a["metres"] for a in ws)
        rs = sum(a["above_rs"] for a in ws)
        bars = sorted({a["against"] for a in ws})
        bar = bars[-1] if bars else None
        out.append(dict(code_row, mill=ws[0]["mill"] if ws else code_row["code_mill"], mill_key=k,
                        # a draft goes to the mill of the code's row (Right cost's, the most metres): only that mill's row offers one
                        draft=k == r.get("mill"),
                        purchases=len(ws), well_metres=round(met, 2), paid=round(sum(a["price"] * a["metres"] for a in ws) / met, 2) if met else None,
                        bar=bar, bars=bars, bar_is=None if not bars else ("range" if upper is not None and all(abs(b - upper) < 0.005 for b in bars) else
                                                                           "own" if all(upper is None or b > upper + 0.005 for b in bars) else "both"),
                        above_per_m=round(rs / met, 2) if met else None, above_pct=round(rs / met / bar * 100, 1) if met and bar else None,
                        above_range=round(rs), above_rs=rs))
    return out


def by_mill_bought():
    """The value bought in the last 12 months by mill, from the same lines as the 1% (bought_base): {mill key: {name, value,
    metres, lines}}, each line under the mill written on it."""
    from rules import mills
    win = fab_groups.default_period()
    _, by = brain.lines()
    out = {}
    for ls in by.values():
        for x in brain.window(ls, win):
            name = brain.mill_name(x[3])
            k = mills.mill_key(name) or name
            e = out.setdefault(k, {"key": k, "names": {}, "value": 0.0, "metres": 0.0, "lines": 0})
            e["names"][name] = e["names"].get(name, 0) + 1
            e["value"] += x[4] * x[5]
            e["metres"] += x[4]
            e["lines"] += 1
    return out


def figures():
    """Everything Home's money row shows (see the module's note)."""
    d = rightcost.costs()
    v = rightcost.viewer_now().own()        # H6: the figures are on purchases; a mill's name from the person's own rows (never a shared line's)
    every = [r for r in d["rows"] if v.sees_row(r)]
    po = [r for r in every if r["source"] == "Purchase orders" and r.get("price") is not None]
    push = [r for r in po if r["band"] == "Push"]
    firm_push = [r for r in push if rightcost.firm(r)]
    unsure_push = [r for r in push if not rightcost.firm(r)]
    judged = judge_codes(r["code"] for r in push) if push else {}
    rows = lambda rs: sorted((x for r in rs for x in _rows(r, judged.get(r["code"]))), key=lambda x: (-x["above_rs"], -x["above_range_vs_should"], x["code"], x["mill"]))
    firm_rows, unsure_rows = rows(firm_push), rows(unsure_push)
    counted = [x for x in firm_rows if x["purchases"]]
    costed = [r for r in po if r.get("should") is not None]          # a price and a reliable should-cost (dashboard.accuracy's "costed")
    # the mills, as the Supplier list has them (a mill's rows by its key; its name from all its rows, the list's own rule)
    by, named = {}, {}
    for r in every:
        if r.get("mill"):
            named.setdefault(r["mill"], []).append(r)
    for r in po:
        if r.get("mill"):
            by.setdefault(r["mill"], []).append(r)
    mills_ = []
    for k, rs in by.items():
        b = supplier._bought_line(rs)
        mills_.append({"key": k, "name": supplier._mill_names(named[k])[0], **{x: b[x] for x in ("paid", "should", "gap", "gap_unsure", "metres", "metres_all", "paid_all")},
                       # the Supplier list's own columns (against should-cost alone), for the reader to set beside Home's
                       "push": sum(1 for r in rs if r["band"] == "Push" and rightcost.firm(r)),
                       "above_range_vs_should": round(sum(supplier._above_range(r) for r in rs))})
    bought = by_mill_bought()
    above = {}
    for x in counted:
        e = above.setdefault(x["mill_key"], {"rs": 0.0, "codes": set(), "name": x["mill"]})
        e["rs"] += x["above_rs"]
        e["codes"].add(x["code"])
    bought_ = []
    for k in set(bought) | set(above):
        b, a = bought.get(k) or {}, above.get(k) or {}
        bought_.append({"key": k, "name": max(b["names"], key=lambda n: (b["names"][n], len(n))) if b else a["name"],
                        "value": round(b.get("value", 0.0)), "metres": round(b.get("metres", 0.0)), "lines": b.get("lines", 0),
                        "above_range": round(a.get("rs", 0.0)), "codes_above": len(a.get("codes", ()))})
    return {"ready": d["ready"], "updating": d.get("updating", False), "po": po, "counted": counted,
            "inside": [x for x in firm_rows if not x["purchases"] and judged.get(x["code"], {}).get("enough")],
            "no_range": [x for x in firm_rows if not x["purchases"] and not judged.get(x["code"], {}).get("enough")],
            "unsure": [x for x in unsure_rows if x["purchases"]], "firm_push": firm_push, "costed": costed,
            "line": supplier._bought_line(po), "base": bought_base(), "mills": mills_, "bought_by_mill": bought_}


def money(limit: int = TOP):
    """GET /api/home/money: the four tiles, each with how it is worked out, and the lists behind them ("Negotiate first":
    the codes counted, by rupees above the range, `limit` of them, 0 for all; the Push codes not counted, apart, and why;
    the mills)."""
    f = figures()
    limit = max(0, int(limit or 0))
    cut = (lambda xs: xs) if not limit else (lambda xs: xs[:limit])
    line, base = f["line"], f["base"]
    vs_should = round(sum(supplier._above_range(r) for r in f["firm_push"]))
    tiles = {
        "above": {"label": "Above the range, firm", "rs": round(sum(x["above_rs"] for x in f["counted"])), "codes": len({x["code"] for x in f["counted"]}),
                  "purchases": sum(x["purchases"] for x in f["counted"]),
                  "unsure_rs": round(sum(x["above_rs"] for x in f["unsure"])), "unsure_codes": len({x["code"] for x in f["unsure"]}),
                  "vs_should_rs": vs_should, "vs_should_codes": len(f["firm_push"]), "line": TILE_LINE["above"], "how": TILE_HOW["above"], "list": "negotiate"},
        "codes": {"label": "Codes above the range", "n": len({x["code"] for x in f["counted"]}), "m": len(f["costed"]), "inside": len(f["inside"]),
                  "no_range": len(f["no_range"]), "unsure": len({x["code"] for x in f["unsure"]}), "line": TILE_LINE["codes"], "how": TILE_HOW["codes"], "list": "codes"},
        "paid": {"label": "Paid against should-cost", "gap": line["gap"], "paid": line["paid"], "should": line["should"],
                 "metres": line["metres"], "metres_all": line["metres_all"], "unsure": line["gap_unsure"], "line": TILE_LINE["paid"], "how": TILE_HOW["paid"], "list": "mills"},
        "lever": {"label": "Every 1% on price", "one_pct": round(base["value"] / 100), "base": base["value"], "metres": base["metres"],
                  "lines": base["lines"], "codes": base["codes"], "from": base["from"], "to": base["to"], "line": TILE_LINE["lever"], "how": TILE_HOW["lever"], "list": "bought"},
    }
    codes_ = {}
    for x in f["counted"]:          # the list behind "n of m codes": one line a code, its mills' rows together
        e = codes_.setdefault(x["code"], {k: x[k] for k in ("key", "code", "description", "fab_group", "band", "gap_pct", "delivered", "price", "code_mill", "code_mill_key")}
                              | {"mills": [], "purchases": 0, "above_rs": 0.0})
        e["mills"].append(x["mill"])
        e["purchases"] += x["purchases"]
        e["above_rs"] += x["above_rs"]
    codes_ = sorted(({**e, "above_range": round(e["above_rs"])} for e in codes_.values()), key=lambda e: (-e["above_rs"], e["code"]))
    mills_ = sorted(f["mills"], key=lambda x: (-(x["gap"] if x["gap"] is not None else -1e9), x["name"]))
    bought_ = sorted(f["bought_by_mill"], key=lambda x: (-x["value"], x["name"]))
    return {"ready": f["ready"], "updating": f["updating"], "period": _period(), "basis": dated.costing_basis(),
            "freight": _freight_words(), "tiles": tiles,
            "negotiate": cut(f["counted"]), "negotiate_total": len(f["counted"]), "codes": cut(codes_), "codes_total": len(codes_),
            "unsure": cut(f["unsure"]), "unsure_total": len(f["unsure"]),
            "inside": cut(f["inside"]), "inside_total": len(f["inside"]),
            "no_range": cut(f["no_range"]), "no_range_total": len(f["no_range"]),
            "mills": mills_, "bought_by_mill": bought_, "limit": limit}


def _freight_words():
    from rules import app_settings
    try:
        return app_settings.freight()
    except Exception:           # no store: the words are not needed to read the figures
        return None


def install(app):
    """What Home reads (web/pages/dashboard.js hands this address to web/pages/home-money.js), so the check that
    access.PAGE_USES is what each page's code calls holds (as part F0 does for its pages)."""
    from rules import access
    uses = access.PAGE_USES.setdefault("page:dashboard", [])
    if "GET /api/home/money" not in uses:
        uses.append("GET /api/home/money")


@router.get("/api/home/money", "page:dashboard")
def home_money(limit: int = TOP):
    return money(limit)


def tools(tool, assistant):
    """The AI assistant's read-only tool for Home's money row (docs/adr/0017)."""

    @tool(mirrors="GET /api/home/money")
    def home_money_tiles(limit: int = TOP) -> dict:
        """Home's money row, as the Dashboard shows it, each tile with how it is worked out: (1) "Above the range, firm":
        rupees paid above the range on purchases of the last 12 months whose verdict is Push and the tool is sure of, each
        against the higher of its Fab group's usual top and its own should-cost plus freight (the group page's classifier);
        unsure ones apart, never added; also the supplier pages' figure against should-cost alone, for comparison; (2) n of m
        codes above the range; (3) paid against should-cost, metres-weighted, reliable codes only; (4) every 1% on price in
        rupees, with the value bought it rests on (bulk 331/M33, rupees per metre, last 12 months; samples, ZLOI, imports and
        per-kilo lines left out). Then "Negotiate first": the codes counted, the most rupees above the range first (limit of
        them, default 10; 0 for all), each with its mill, price paid, should-cost plus freight, the bar, metres and rupees
        above; the Push codes not counted (unsure, inside what the group usually pays, no range yet), apart; and the mills by
        value bought with their paid-against-should gap. Read only."""
        return money(limit)

    return [home_money_tiles]
