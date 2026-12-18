"""The dashboard and its insights (on every purchase costed: rules/brain.py), the rate tables shown read-only, cotton prices."""
import json
import re
import pandas as pd
from foundation import clock
from rules import common, costing, mills, rates
import masters


def dashboard(viewer=None):
    """GET /api/dashboard. saved, saved_items and the average gap: the viewer's own lines (H6; None: viewer_now())."""
    from rules import rightcost
    m = common.get_masters()
    log = common.read_log()
    viewer = rightcost.viewer_now() if viewer is None else viewer
    if not viewer.all and "Id" in log.columns:
        own = rightcost.line_owners()
        log = log[log["Id"].map(lambda i: viewer.sees(own.get(str(i).split(".")[0], ""))).astype(bool)]     # own lines alone: a shared one in no figure (Viewer.own)
    gaps = pd.to_numeric(log["Gap %"], errors="coerce").dropna()
    cot = common.shankar6_prices(m["Cotton_Prices"])
    cotton = None
    if len(cot):
        last = cot.iloc[-1]
        prev = cot[cot["Date"] <= last["Date"] - pd.Timedelta(days=30)]
        cotton = {"price": common.clean(last["Price"]), "date": common.clean(last["Date"]), "source": str(last["Source"]),
                  "change_30d": None if prev.empty else float(last["Price"]) / float(prev.iloc[-1]["Price"]) - 1,
                  "age_days": int((pd.Timestamp(clock.today_india()) - last["Date"]).days)}
    mk = m["Market_Yarn"]
    cc = mk[mk["Yarn"] == "Cotton combed compact"]
    yarns = []
    for _, y in m["Yarn_Rates"].iterrows():
        if str(y["Blend"]) != "Cotton":
            continue
        hit = cc[cc["Count"].astype(str).str.lower() == str(y["Count"]).lower()]
        lo, hi = (float(hit["Low Rs/kg"].iloc[0]), float(hit["High Rs/kg"].iloc[0])) if len(hit) else (None, None)
        rate = common.clean(pd.to_numeric(y["Rate Rs/kg"], errors="coerce"))
        if rate is None:            # a yarn with no price yet (D14): left out
            continue
        rate = float(rate)
        pos = None if lo is None else ("inside" if lo <= rate <= hi else ("above" if rate > hi else "below"))
        yarns.append({"key": y["Yarn key"], "rate": rate, "date": common.clean(y["Rate date"]), "basis": str(y["Basis"]),
                      "market_low": lo, "market_high": hi, "position": pos})
    shown = log.iloc[::-1].reset_index(drop=True)
    items = []          # one per saved costing, newest first: its id and choices where it has them
    for _, r in shown.iterrows():
        raw = r.get("Inputs")
        try:
            inputs = json.loads(raw) if isinstance(raw, str) and raw else None
        except ValueError:
            inputs = None
        try:
            then = json.loads(r.get("Result")) if isinstance(r.get("Result"), str) and r.get("Result") else None
        except ValueError:
            then = None
        items.append({"id": None if pd.isna(r.get("Id")) else str(r.get("Id")).split(".")[0], "inputs": inputs,
                      "then": then, "saved_on": common.clean(r.get("Saved on"))})
    return {"saved": common.records(shown[[c for c in common.LOG_COLS if c in shown.columns]]), "saved_items": items,
            "saved_count": len(log),
            "avg_gap_pct": None if gaps.empty else float(gaps.mean()), "cotton": cotton, "yarns": yarns,
            "placeholders": costing.placeholder_count(m), "benchmarks": common.records(m["Supplier_Benchmarks"])}


# ------------------------------------------------------------------ dashboard insights
def trust(within10, median_gap):
    """How far the should-cost can be leaned on for a group of fabrics, from how it fits the prices paid.
    'firm': at least half land within 10% and the middle gap is small. Otherwise 'weak': the gap says
    more about the tool than about the supplier, and no colour should call it a good or bad deal."""
    return "firm" if within10 >= 0.5 and abs(median_gap) <= 6 else "weak"


BUCKETS = ["Yarn", "Yarn dyeing", "Sizing and weaving", "Dyeing and finishing", "Process wastage", "Overhead", "Margin",
           "Upcharges and quantity terms"]


def fit_stats(rows, usual):
    """The fit by fabric type and the Dashboard's panels from purchases costed (part F1, GP 1 Dec 2026: every purchase of
    the last 12 months, rules/brain.py; before, the first test's 1,696 fabrics): what was paid against should-cost by route
    and weave group (panel 1, whose middle half is the range against should-cost every verdict rests on), where the rupee
    goes by route, the mills and the order sizes. rows: {route, weave_group, supplier, metres, price, should, gap_pct,
    buckets}, each a fabric code with a price paid and a costing, on the purchases of `usual` (the last 12 months). None
    when there is none. Only numbers and words: what a run keeps and a page shows."""
    if not rows:
        return None
    f = pd.DataFrame(rows)
    gap = "gap_pct"
    for col in ["metres", "price", "should", gap]:
        f[col] = pd.to_numeric(f[col], errors="coerce")
    for b in BUCKETS:
        f[b] = [float((x or {}).get(b) or 0.0) for x in f["buckets"]]
    cats = []
    for (route, grp), d in f.groupby(["route", "weave_group"]):
        if len(d) >= 20:
            # averages over the metres bought, so paid, should-cost and the gap between them agree
            metres = d["metres"].sum()
            paid, should = (d["price"] * d["metres"]).sum() / metres, (d["should"] * d["metres"]).sum() / metres
            within = float((d[gap].abs() <= 10).mean())
            cats.append({"route": route, "weave": grp, "fabrics": len(d), "metres": float(metres), "paid": float(paid),
                         "should": float(should), "gap": float((paid / should - 1) * 100), "within10": within,
                         "median_gap": float(d[gap].median()), "trust": trust(within, float(d[gap].median())),
                         "p25": float(d[gap].quantile(0.25)), "p75": float(d[gap].quantile(0.75))})
    cats.sort(key=lambda c: (-c["fabrics"], c["route"], c["weave"]))
    split = []
    for route, d in f.groupby("route"):
        if len(d) >= 50:
            total = d["should"].sum()
            split.append({"route": route, "fabrics": len(d), "median_cost": float(d["should"].median()),
                          "shares": [{"name": b, "share": float(d[b].sum() / total)} for b in BUCKETS]})
    split.sort(key=lambda c: (-c["fabrics"], c["route"]))
    sup = []
    for name, d in f.groupby(f["supplier"].map(lambda x: re.sub(r"^\d+\s+", "", str(x or "")).strip().title())):
        if len(d) >= 15:
            within = float((d[gap].abs() <= 10).mean())
            mix = d.groupby(["route", "weave_group"]).size().sort_values(ascending=False)
            # THE mill gap (the recheck of 2 Dec 2026): paid against should-cost over the metres, as the supplier list and pages
            # give it; the median fabric's gap beside it, named so
            w_paid, w_should = (d["price"] * d["metres"]).sum() / d["metres"].sum(), (d["should"] * d["metres"]).sum() / d["metres"].sum()
            sup.append({"supplier": name, "key": mills.mill_key(name), "fabrics": len(d), "gap": float((round(w_paid, 2) / round(w_should, 2) - 1) * 100),
                        "median_gap": float(d[gap].median()),
                        "within10": within, "trust": trust(within, float(d[gap].median())),
                        "mostly": f"{mix.index[0][0]} {str(mix.index[0][1]).lower()}", "mostly_share": float(mix.iloc[0] / len(d))})
    sup.sort(key=lambda c: (-c["fabrics"], c["supplier"]))
    qty = []
    for label, lo, hi in (("Below 1,000 m", 0, 1000), ("1,000 to 3,000 m", 1000, 3000), ("3,000 m and above", 3000, 1e12)):
        d = f[(f["metres"] >= lo) & (f["metres"] < hi)]
        qty.append({"band": label, "fabrics": len(d), "paid": float(d["price"].median()) if len(d) else None})
    return {"categories": cats, "split": split, "suppliers": sup, "quantity": qty, "fabrics": len(f),
            "median_gap": float(f[gap].median()), "within10": float((f[gap].abs() <= 10).mean()),
            # the fit by fabric type (panel 1, and so every verdict's range) rests on the purchases of the last 12 months
            "period": dict(usual, fabrics=len(f), outside=0)}


def fit():
    """The fit by fabric type in force: the one the brain's last run worked out with the verdicts (rules/brain.py), or None
    before any run (then every range is 5% either side of should-cost, and says why)."""
    from rules import brain
    try:
        return brain.fit()
    except Exception:           # no database yet: no purchase history to set the ranges from
        return None


def insights():
    """The dashboard's own-data panels: what was paid and what it should cost by fabric type, where the
    rupee goes by route, the cotton price by year, and how far a yarn price move carries into a fabric."""
    m = common.get_masters()
    p = _same_mill_figures(fit())
    cot = common.shankar6_prices(m["Cotton_Prices"])
    years = [{"year": int(y), "average": float(d["Price"].mean()), "low": float(d["Price"].min()), "high": float(d["Price"].max()),
              "to": common.clean(d["Date"].max())} for y, d in cot.groupby(cot["Date"].dt.year)]
    ref = masters.cost(masters.EXAMPLE_ROW, m)
    ys = costing.yarn_sensitivity(ref)
    slab = m["Order_Slab"].set_index("Order size")["Overhead add (points)"].to_dict()
    import mill_sheet
    import rate_card
    fin = m["Finishing_Rates"].set_index("Finish")
    up = fin[rate_card.FIN_UP].to_dict() if rate_card.FIN_UP in fin.columns else {}
    terms = mill_sheet._terms_rows(m)       # the mill's per-end and per-pick figures (Mill_Sheet_Terms): data, never named in the code
    card = {"print": m["Print_Methods"].set_index("Print method")["Rs per metre"].to_dict(),
            "quantity": common.records(m["Quantity_Terms"][["Quantity band", "Small-lot upcharge %", "Volume discount Rs per metre"]]),
            "dobby": {f"{t} {v}": common.clean(rs) for t, v, rs in m["Dobby_Charges"][["Type", "Value", "Rs per metre"]].itertuples(index=False)},
            "finish": {k: common.clean(up.get(k)) for k in ("F- ETI Easy to Iron", "F- Easy Care", "F- LA Liquid Ammonia")},
            "sheet": None if not terms else {"mill": str(terms[0]["Mill"]), "end": common.clean(terms[0]["Per end Rs"]),
                                             "pick": common.clean(terms[0]["Per pick up to 90 Rs"]), "pick90": common.clean(terms[0]["Per pick above 90 Rs"])}}
    from rules import dated          # stage 5: which rates panels 1, 2 and 4 are on, beside Right cost's
    from rules import app_settings
    return {"fit": p, "fit_rates": dated.fit_rates_note() if p else None, "freight": app_settings.freight(), "accuracy": accuracy(p), "costing": _costing_now(),
            "cotton_years": years, "cotton_unit": str(cot["Unit"].iloc[-1]) if len(cot) else "",
            "reference": {"name": masters.EXAMPLE_ROW["Description"], "total": ref["total_per_m"], **ys},
            "order_slab": {k: common.clean(v) for k, v in slab.items()}, "card": card,
            "placeholders": costing.placeholder_count(m), "benchmarks": common.records(m["Supplier_Benchmarks"])}


def _same_mill_figures(p):
    """Home's mills carry the supplier list's own gap and its "tool unsure" mark (the recheck of 2 Dec 2026: one figure and one
    rule for a mill on Home, the list and its page): paid against should-cost over the costed metres, unsure when the tool is
    unsure of most of them."""
    if not p or not p.get("suppliers"):
        return p
    from rules import supplier as supplier_rules
    try:
        listed = {x["key"]: x for x in supplier_rules.suppliers()["suppliers"]}
    except Exception:
        return p
    sup = []
    for x in p["suppliers"]:
        y = listed.get(x["key"])
        if y and y.get("gap") is not None:
            x = dict(x, gap=y["gap"], trust="weak" if y.get("gap_unsure") else "firm", paid=y.get("paid"), should=y.get("should"))
        sup.append(x)
    return dict(p, suppliers=sup)


def _costing_now():
    """Whether the purchases are being costed now (the recheck: a cold start says "being worked out", not "none yet")."""
    from rules import brain
    try:
        st = brain.status()
        return {"working": bool(st["working"] or st["pending"]), "done": bool(st["last_done"]), "codes": (st.get("run") or {}).get("codes"),
                "step": (st.get("run") or {}).get("step")}
    except Exception:
        return None


def accuracy(p):
    """The Dashboard's first tile (the cold review of 2 Dec 2026): how near should-cost comes to the prices paid (the share
    within 10%, the median gap) and on what share of the costed purchases the tool is sure of its verdict."""
    if not p:
        return None
    from rules import rightcost
    try:
        rows = [r for r in rightcost.costs()["rows"] if r["source"] == "Purchase orders" and r.get("should") is not None and r.get("price") is not None]
    except Exception:
        rows = []
    sure = sum(1 for r in rows if rightcost.firm(r))
    return {"fabrics": p.get("fabrics"), "within10": p.get("within10"), "median_gap": p.get("median_gap"),
            "sure_share": round(sure / len(rows), 3) if rows else None, "costed": len(rows)}


def table(sheet: str):
    """A rate table, with the rate version it was read at (rate_version): a page sends it back with its save, so a save
    made by someone else since is refused, not overwritten (rules/rates.py save_table)."""
    at, m = common.get_masters_at()
    if sheet not in rates.TABLES or sheet not in m:
        raise common.Refused(404, "No such table")
    return {"label": rates.TABLES[sheet], **common.records(m[sheet]), "rate_version": at}


def _unit_source(df):
    last = df.iloc[-1] if len(df) else {}
    word = lambda c: "" if c not in last or pd.isna(last[c]) else str(last[c])  # noqa: E731
    return word("Unit"), word("Source")


def cotton():
    """Shankar-6's prices (points, unit, source), and every other variety kept (a CCI floor price, Cotlook's A Index) apart
    under others, each with its own unit: never mixed into Shankar-6's points."""
    allc = common.get_masters()["Cotton_Prices"]
    cot = common.shankar6_prices(allc)
    unit, source = _unit_source(cot)
    others = []
    if "Variety" in allc.columns:
        rest = allc.assign(Date=pd.to_datetime(allc["Date"], errors="coerce"), Price=pd.to_numeric(allc["Price"], errors="coerce"),
                           V=allc["Variety"].map(common.cotton_variety))
        rest = rest[rest["V"] != common.SHANKAR6].dropna(subset=["Date", "Price"]).sort_values("Date", kind="stable")
        for v, g in rest.groupby("V", sort=True):
            u, src = _unit_source(g)
            others.append({"variety": v, "unit": u, "source": src,
                           "points": [[common.clean(d), common.clean(p)] for d, p in zip(g["Date"], g["Price"])]})
    return {"points": [[common.clean(d), common.clean(p)] for d, p in zip(cot["Date"], cot["Price"])],
            "unit": unit, "source": source, "variety": common.SHANKAR6, "others": others}
