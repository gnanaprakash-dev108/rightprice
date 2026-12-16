"""The fast costing lookups (track 3, 10 Dec 2026): masters.resolve keeps each table lookup it works out (masters._once),
once per table object. This check costs the same fabrics both ways, the lookups kept (masters.FAST = True) and worked out
again each time as before (FAST = False), and asks for the very same answer: every figure, every rate line, every word,
every error, to the last digit and the same Python types (the answers' repr compared).

The fabrics: the golden costing set, Qlty-1, every made-up fabric of the checks' PLM list (checks/fixtures/made_up.py)
through the purchase history's own choices, and a few hundred made-up variations (every route, weave, pattern, finish,
shade, tier, order size, rate card choice, typed counts in every count system, overrides, blends, wrong choices). Each on
Standard rates, on a mill's card (rules/mill_cards.py: made-up figures over Standard's), on a what-if copy (yarn moved),
and some on a month's dated rates. A table put in place of another on the same masters dict is followed at once.

Offline, on data/Rate_Master.xlsx, as check_engine.py (which runs it). Run alone: python checks/fast_resolve.py"""
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, os.path.join(HERE, "fixtures")):
    if p not in sys.path:
        sys.path.insert(0, p)

VARIATIONS = 400
MONTH = "2026-09"


def _answer(mm, sel, on=None, dated=None):
    import masters
    try:
        return repr(masters.cost(dict(sel), mm, on=on, dated=dated))
    except Exception as e:          # an error must be the same error, with the same words
        return f"{type(e).__name__}: {e}"


def _card(m):
    """Standard's tables with made-up figures over a few rows of each table a card may change (every 3rd row, x 1.1)."""
    from rules import mill_cards
    figures = {}
    for sheet in mill_cards.KEYS:
        if sheet not in m or sheet == "Mill_Sheet_Terms":
            continue
        df = mill_cards._rows_of(sheet, m[sheet])
        cols = [c for c in mill_cards.figure_columns(sheet, df) if mill_cards._num_col(m[sheet], c)] or (["Value"] if sheet == "Settings" else [])
        rows = {}
        for i, (_, r) in enumerate(df.iterrows()):
            if i % 3:
                continue
            vals = {}
            for c in cols:
                try:
                    vals[c] = round(float(r[c]) * 1.1, 4)
                except (TypeError, ValueError):
                    continue
            if vals:
                rows[mill_cards.row_key(sheet, r)] = {"values": vals, "basis": "Made-up mill card"}
        if rows:
            figures[sheet] = rows
    return mill_cards.apply(m, figures, "made-up-mill", "Made-up mill's card")


def _whatif(m):
    yr = m["Yarn_Rates"].copy()
    yr["Rate Rs/kg"] = [float(v) * 1.05 for v in yr["Rate Rs/kg"]]
    sim = dict(m)
    sim["Yarn_Rates"] = yr
    return sim


def _made_up(m):
    """Every made-up fabric of the PLM list, costed on the choices the purchase history works out for it."""
    import made_up
    import masters
    import pilot
    from rules import purchases
    ctx, patterns = pilot.inputs_context(m), masters.lists(m)["Pattern"]
    out = []
    for i, (spec, _, _) in enumerate(made_up.fabrics()):
        sel, _ = purchases.costing_choices(spec["article_code"], spec, [0, 650, 1500, 5000][i % 4], m, ctx, patterns, supplier="Made-up mill")
        if sel:
            out.append(sel)
    return out


def _variations(m, n):
    import blends
    import cost_table
    import masters
    L = masters.lists(m)
    rnd = random.Random(20261210)
    yarns = [y for y in L["Yarn"]]
    dobby = dict(zip(m["Weaves"]["Weave"], m["Weaves"]["Weave group"]))
    blend_mixes = [("65% Polyester 35% Viscose", "2/40", "2/40"), ("100% Linen", "60 lea", "60 lea"), ("55% Linen 45% Cotton", "40 lea", "40 lea"),
                   ("97% Cotton 3% Elastane", "40s", "40s"), ("65% Polyester 35% Cotton", "30s", "30s"), ("100% Polyester", "75D", "150D")]
    out = []
    for k in range(n):
        route = L["Route"][k % len(L["Route"])]
        sel = {"Fabric code": f"V{k:04d}", "Route": route, "Weave": rnd.choice(L["Weave"]), "Warp yarn": rnd.choice(yarns),
               "Weft yarn": rnd.choice(yarns), "EPI": rnd.choice([60, 96, 110, 132, 144, 176, 200]), "PPI": rnd.choice([44, 56, 72, 84, 100, 120]),
               "Finished width (in)": rnd.choice([44, 57.9, 58, 63, 120])}
        for field in ("Pattern", "Finish", "Loom type", "Mill tier", "Order size", "Piece shade"):
            if rnd.random() < 0.7:
                sel[field] = rnd.choice(L[field])
        if rnd.random() < 0.6:
            sel["Warp yarn dyeing"], sel["Weft yarn dyeing"] = rnd.choice(L["Yarn shade"]), rnd.choice(L["Yarn shade"])
        if rnd.random() < 0.3:
            sel["Print method"] = rnd.choice(L["Print method"])
        if rnd.random() < 0.3:          # GP's cost table (14 Dec 2026): a dyed share, a print's ground
            sel["Warp dyed %"], sel["Weft dyed %"] = rnd.choice([None, 0, 50, 100]), rnd.choice([None, 0, 30, 100])
        if rnd.random() < 0.3:
            sel["Print ground"] = rnd.choice(L["Print ground"])
        if dobby[sel["Weave"]] in cost_table.DOBBY_TYPES and rnd.random() < 0.6 or rnd.random() < 0.03:     # (now and then on a weave it does not fit)
            sel["Dobby shafts"], sel["Top beam"] = rnd.choice(L["Dobby shafts"]), rnd.choice(L["Top beam"])
        if rnd.random() < 0.4:
            sel["Weft (yarn dyed)"] = rnd.choice(L["Weft (yarn dyed)"])
        if rnd.random() < 0.35:
            sel["Rate card quantity"] = rnd.choice(L["Rate card quantity"] if route == "Yarn Dyed" or rnd.random() < 0.05 else
                                                   [q for q in L["Rate card quantity"] if not q.startswith(("500 ", "600 ", "700 "))])
        if rnd.random() < 0.25:         # a count typed in a count system (a hair over a band's limit too: Tex 14.7625)
            sel["Count system"] = rnd.choice(L["Count system"])
            sel["Warp count"], sel["Weft count"] = rnd.choice([14.7625, 20, 40, 60.5, 120]), rnd.choice([30, 40, 75])
        if rnd.random() < 0.15:
            sel["Warp count override (Ne)"] = rnd.choice([30, 40.007, 80])
        if rnd.random() < 0.2:
            sel["Reed space (in)"] = rnd.choice([62, 67, 70.5])
        if rnd.random() < 0.15:
            sel["Warp yarn price override"] = rnd.choice([300, 355.5])
        if rnd.random() < 0.1:
            sel["Weaving rate override (Rs/pick)"] = 0.21
        if rnd.random() < 0.15:
            sel["Extra charge (Rs/m)"] = 3.5
        if rnd.random() < 0.5:
            sel["Quoted price (Rs/m)"] = rnd.choice([0, 120, 177.43, 250])
        if rnd.random() < 0.08:         # a blend: its counts read, the yarns left blank
            mix, warp, weft = rnd.choice(blend_mixes)
            sel.update({"Blend": mix, "Warp yarn": None, "Weft yarn": None})
            for side, t in (("Warp", warp), ("Weft", weft)):
                c = blends.read_count(t)
                sel.update({f"{side} count": c["value"], f"{side} count system": c["system"], f"{side} yarn kind": c["kind"]})
                if c["ply"]:
                    sel[f"{side} yarn ply"] = "Yes"
        if rnd.random() < 0.04:         # a wrong choice: the same error both ways
            sel[rnd.choice(["Weave", "Finish", "Warp yarn", "Mill tier"])] = "Not on any list"
        if rnd.random() < 0.02:
            sel["EPI"] = 0
        out.append(sel)
    return out


def whatif_kept(m, verbose=True):
    """What-if's kept costings (rules/whatif.py kept_costed): What-if worked out twice with them, each time the same as with
    every row costed again (whatif.costed, nothing kept), and still so after the dated rates move (a new version, a new
    rate), after a mill's card moves (a new card version), and on a Standard that still holds a "PPI is" Greige row under the
    card (a row of the dropped setting: ignored, GP 16 Dec 2026, so no answer moves).
    Offline: the store's versions, the dated rates, today's scope prices and the cards are stood in for here."""
    import json
    import data_dated
    import masters
    from rules import calculator, mill_cards, mills, whatif, yarn_data
    keep = {"dv": data_dated.version, "dt": data_dated.table, "yd": yarn_data.today_digest, "cards": mill_cards.cards,
            "sure": calculator.sure, "kc": whatif.kept_costed}
    state = {"version": 1, "table": {}, "cards": {}}
    mill = "Made-up mill A"
    key = mills.mill_key(mill)

    def card(cid, factor):
        from rules import mill_cards as mc
        rows = {}
        for sheet in ("Weaving_Types", "Class_Defaults", "Finishing_Rates"):          # a card holds no setting (GP, 16 Dec 2026)
            df = mc._rows_of(sheet, m[sheet])
            cols = [c for c in mc.figure_columns(sheet, df) if mc._num_col(m[sheet], c)]
            got = {}
            for _, r in df.iterrows():
                vals = {}
                for c in cols:
                    try:
                        vals[c] = round(float(r[c]) * factor, 4)
                    except (TypeError, ValueError):
                        continue
                if vals:
                    got[mc.row_key(sheet, r)] = {"values": vals, "basis": "Made-up mill card"}
            rows[sheet] = got
        return {key: {"id": cid, "figures": rows, "mill_name": mill, "mill_key": key, "removed": False}}

    yarns = list(masters.lists(m)["Yarn"])
    today = {y: {"rate": float(r)} for y, r in zip(m["Yarn_Rates"]["Yarn key"], m["Yarn_Rates"]["Rate Rs/kg"]) if float(r or 0)}
    sels = [s for s in _made_up(m)][::4] + [dict(golden) for golden in __import__("golden_costing").CASES]
    rows = []
    for i, sel in enumerate(sels):
        try:
            should = masters.cost(dict(sel), m)["total_per_m"]
        except Exception:
            continue
        rows.append({"id": str(i), "code": sel.get("Fabric code"), "should": should, "price": round(should * 1.07, 2), "quote_written": None,
                     "freight": 0.0, "metres": 1000.0, "cost_choices": sel, "cost_month": "2026-09" if i % 2 else None,
                     "supplier": mill if i % 3 else "Made-up mill B", "added": "2026-12-01", "terms": {}})

    def both(mm, label):
        """(What-if with nothing kept, with the kept costings: twice) the same, as JSON."""
        asks = [{"yarn_pct": 5, "claim_pct": 8}, {"yarn_rs_kg": 20, "keep": False}]
        whatif.kept_costed = lambda r, m_, t, k: whatif.costed(r, m_, t)
        plain = [json.dumps(whatif.compute(p, rows, today, m=mm), sort_keys=True, default=str) for p in asks]
        whatif.kept_costed = keep["kc"]
        first = [json.dumps(whatif.compute(p, rows, today, m=mm), sort_keys=True, default=str) for p in asks]
        again = [json.dumps(whatif.compute(p, rows, today, m=mm), sort_keys=True, default=str) for p in asks]
        return plain == first == again, label, plain

    results = []
    try:
        data_dated.version = lambda: state["version"]
        data_dated.table = lambda: state["table"]
        yarn_data.today_digest = lambda: ""
        mill_cards.cards = lambda: state["cards"]
        calculator.sure = lambda r: True
        whatif._now_memo.update(key=None, m=None)
        state["cards"] = card(1, 1.1)
        results.append(both(m, "Standard and a mill's card"))
        base = results[-1][2]
        state["version"], state["table"] = 2, {y: {"2026-09": {"rate": 290.0 + i, "basis": "Made up"}} for i, y in enumerate(yarns)}
        results.append(both(m, "after the dated rates moved"))
        moved_dated = results[-1][2] != base
        state["cards"] = card(2, 1.25)
        results.append(both(m, "after the mill's card moved"))
        moved_card = results[-1][2] != results[-2][2]
        mg = dict(m)
        st = m["Settings"].copy()
        st["Value"] = st["Value"].astype(object)
        if (st["Setting"] == "PPI is").any():
            st.loc[st["Setting"] == "PPI is", "Value"] = "Greige"
        else:
            st = __import__("pandas").concat([st, __import__("pandas").DataFrame([{"Setting": "PPI is", "Value": "Greige"}])], ignore_index=True)
        mg["Settings"] = st
        results.append(both(mg, 'on Standard still holding "PPI is" Greige (dropped, ignored), under the card'))
        greige = results[-1][2] == results[-2][2]
    finally:
        data_dated.version, data_dated.table, yarn_data.today_digest = keep["dv"], keep["dt"], keep["yd"]
        mill_cards.cards, calculator.sure, whatif.kept_costed = keep["cards"], keep["sure"], keep["kc"]
        whatif._now_memo.update(key=None, m=None)
        mill_cards._memo.clear()
    ok = all(r[0] for r in results) and moved_dated and moved_card and greige and len(rows) > 20
    if verbose:
        for good, label, _ in results:
            print(f"  What-if's kept costings ({len(rows)} rows, a % move and a Rs a kilo move with the switch off), {label}: the same as "
                  f"every row costed again: {'OK' if good else 'MISMATCH'}")
        print(f"  ...and the answers did move with the dated rates ({moved_dated}), the card ({moved_card}), and not with a stored Greige PPI ({greige}): "
              f"{'OK' if moved_dated and moved_card and greige else 'MISMATCH'}")
    return ok


def run(verbose=True):
    import golden_costing
    import masters
    m = golden_costing._master()
    card, sim = _card(m), _whatif(m)
    dated = {y: {MONTH: {"rate": 300.0 + i, "basis": "Made up for the check" if i % 2 else "Placeholder: typed with no source"}}
             for i, y in enumerate(masters.lists(m)["Yarn"][::3])}
    cases = [dict(r) for r in golden_costing.CASES] + [dict(masters.EXAMPLE_ROW)] + _made_up(m) + _variations(m, VARIATIONS)
    rates = [("Standard", m), ("a mill's card", card), ("a what-if copy", sim)]
    jobs = []
    for i, sel in enumerate(cases):
        name, mm = rates[i % 3]
        jobs.append((name, mm, sel, None, None))
        if i % 5 == 0:
            jobs.append((name, mm, sel, MONTH, dated))
        if i % 7 == 0:          # every case on Standard too
            jobs.append(("Standard", m, sel, None, None))
    was = masters.FAST
    try:
        masters.FAST = False
        t = time.perf_counter()
        slow = [_answer(mm, sel, on, d) for _, mm, sel, on, d in jobs]
        t_slow = time.perf_counter() - t
        masters.FAST = True
        masters.forget()
        first = [_answer(mm, sel, on, d) for _, mm, sel, on, d in jobs]
        t = time.perf_counter()
        again = [_answer(mm, sel, on, d) for _, mm, sel, on, d in jobs]           # every lookup kept now
        t_fast = time.perf_counter() - t
        # a table put in place of another on the same masters dict is followed at once (the copy-and-put-in way every change takes)
        m2 = dict(m)
        before = masters.cost(dict(masters.EXAMPLE_ROW), m2)["total_per_m"]
        wr = m2["Weaving_Types"].copy()
        for c in ("Greige", "YD stripe", "YD checks"):
            wr[c] = [float(v) * 2 for v in wr[c]]
        m2["Weaving_Types"] = wr
        st = m2["Settings"].copy()
        st["Value"] = st["Value"].astype(object)
        st.loc[st["Setting"] == "Yarn weight constant K", "Value"] = 0.0006          # a Settings figure the costing reads
        m2["Settings"] = st
        after_fast = masters.cost(dict(masters.EXAMPLE_ROW), m2)
        masters.FAST = False
        after_slow = masters.cost(dict(masters.EXAMPLE_ROW), m2)
    finally:
        masters.FAST = was
    bad = [(jobs[i][0], jobs[i][2].get("Fabric code"), jobs[i][3], slow[i][:160], (first[i] if first[i] != slow[i] else again[i])[:160])
           for i in range(len(jobs)) if not (slow[i] == first[i] == again[i])]
    errors = sum(1 for a in slow if not a.startswith("{"))
    followed = repr(after_fast) == repr(after_slow) and after_fast["total_per_m"] > before and after_fast["inputs"]["k"] == 0.0006
    ok = not bad and followed
    ok &= whatif_kept(m, verbose)
    if verbose:
        print(f"  Fast lookups: {len(jobs)} costings ({len(cases)} fabrics; Standard, a mill's card, a what-if copy, {MONTH}'s dated rates; "
              f"{errors} refused with the same error both ways), each answer the same to the last digit: {'OK' if not bad else 'MISMATCH'}")
        for b in bad[:5]:
            print("    differs:", b)
        print(f"  A table put in place of another on the same masters is followed at once: {'OK' if followed else 'MISMATCH'}")
        print(f"  Time a costing: {t_slow / len(jobs) * 1000:.2f} ms looked up each time, {t_fast / len(jobs) * 1000:.3f} ms with the lookups kept")
        print("Fast lookups", "OK" if ok else "MISMATCH")
    return ok


if __name__ == "__main__":
    os.environ.pop("DATABASE_URL", None)
    raise SystemExit(0 if run() else 1)
