"""Part F2 stage two's server checks (iFactory v2, GP's order of 3 Dec 2026; the gap study of the same day): What-if as
iFactory's steps 1-5, the index-linked clause (both band rules), the reference indexes and their readings, a fabric's mill
break-up, Mills' conversion by construction, one yarn-move rule everywhere, a quote's own terms, the import check before
saving, and the small-lot upcharge on conversion only. Kept in a module of their own (the merge-safety rule): the F2 checks
(checks/calculator_checks.py run) call run() with one line.

iFactory's test/verify.js is ported where the inputs are the same: its sample rate card and five fabrics (S-01 ... S-05) are
costed here by RightPrice's own engine (engine.compute, k = 0.59 / 1000). Every figure of verify.js's new block was matched to
the paisa on 3 Dec 2026; since GP's costing method of 8 Dec 2026 (CLAUDE.md section 12: finishing shrinkage divides the warp kg
only, wastage and overhead are % of base) RightPrice no longer costs as iFactory does (shrinkage on the whole cost), so the
figures below are RightPrice's own on that method (S-01 Rs 142.68 since GP, 12 Dec 2026, no finishing shrinkage on the warp; Rs 146.08 before; line carry 1.02, where iFactory has 148.63 and 1.0625); the
rules (the switch, the claim, the clause, conversion) are iFactory's still. Where RightPrice's cost lines differ (live rows:
the construction's own wastage, its own lines), the formula is matched instead (property checks over every row)."""
import io
import os

# iFactory's sample (data/seed.json: rates, fabrics, quotes), as engine inputs
IF_YARN = {20: 290.0, 40: 340.0, 50: 395.0, 60: 450.0}
IF_WEAVE = {"plain": 0.2, "twill": 0.25, "oxford": 0.25, "dobby": 0.38, "satin": 0.28}
# code: warp Ne, weft Ne, EPI, PPI, weave, route, finish, order quantity, the latest quote Rs/m (freight in, GST out)
IF_FABRICS = {"S-01": (40, 40, 132, 72, "plain", "piece_dyed", "normal", 5000, 157.5), "S-02": (40, 40, 124, 80, "twill", "yarn_dyed", "normal", 3000, 143.0),
              "S-03": (40, 20, 100, 52, "oxford", "yarn_dyed", "normal", 2500, 145.0), "S-04": (50, 50, 144, 84, "dobby", "yarn_dyed", "easy_care", 1200, 169.5),
              "S-05": (60, 60, 144, 100, "satin", "printed", "normal", 4000, 217.0)}


def if_inputs(code, rs_kg=0.0, pct=0.0, conv=0.0, small_lot=0.0, small_oh=0.0):
    wa, we, epi, ppi, weave, route, fin, _, _ = IF_FABRICS[code]
    rate = lambda ne: (IF_YARN[ne] + rs_kg) * (1 + pct / 100)
    c = 1 + conv / 100
    yd = 110.0 if route == "yarn_dyed" else 0.0
    pd_ = 150.0 if route == "piece_dyed" else 300.0 if route == "printed" else 0.0
    return dict(epi=epi, ppi=ppi, width_in=58, reed_in=62, warp_ne=wa, weft_ne=we, warp_rate=rate(wa), weft_rate=rate(we), warp_dye=yd * c, weft_dye=yd * c,
                warp_crimp=0.08, warp_wastage=0.03, weft_wastage=0.05, weaving_rate=IF_WEAVE[weave] * c, sizing_rate=12 * c,
                finishing_rate=(60.0 if fin == "easy_care" else 45.0) * c, piece_dye_rate=pd_ * c, shrinkage=0.04, process_wastage=0.02,
                overhead=0.08, margin=0.08, k=0.59 / 1000, small_lot_pct=small_lot, small_lot_oh=small_oh)


def run(cs, c, check):
    parity(check)
    production(check)
    small_lot(check)
    mill_card(check)
    blends_and_order(check)
    server(cs, c, check)
    security(cs, c, check)


IF_KEY = {20: "IF 20s", 40: "IF 40s", 50: "IF 50s", 60: "IF 60s"}


def if_row(code, rid=None, firm=True, **kw):
    """A Right cost row for iFactory's fabric, as rules/whatif.py reads one (its costing given by if_costed below)."""
    import engine
    wa, we, *_ = IF_FABRICS[code]
    ch = {"Warp yarn": IF_KEY[wa], "Weft yarn": IF_KEY[we], "if": code, "kw": kw}
    res = engine.compute(if_inputs(code, **kw))
    q, metres = IF_FABRICS[code][8], IF_FABRICS[code][7]
    return {"id": rid or code, "code": code, "should": res["total_per_m"], "price": q, "quote_written": q, "ex_mill": q, "freight": 0.0,
            "freight_set": False, "metres": metres, "choices": ch, "cost_choices": ch, "items_group": "IF-" + code, "supplier": "Mill " + code,
            "mill": "mill " + code.lower(), "terms": {"freight_included": True}, "trust": {"level": "firm" if firm else "unsure"}, "added": "2026-01-01"}


def if_costed(r, m=None, table=None):
    """whatif.costed for if_row's rows: iFactory's inputs through RightPrice's engine (with the inputs kept, as masters.cost)."""
    import engine
    ch = r["cost_choices"]
    kw = dict(ch["kw"])
    rate0 = kw.pop("rate0", False)
    inp = if_inputs(ch["if"], **kw)
    if rate0:
        inp["warp_rate"] = 0.0
    return ch, dict(engine.compute(inp), inputs=inp)


def production(check):
    """The calculation review of 3 Dec 2026: the production path itself (rules/whatif.py compute, moves_of, clause,
    conversion_rows, moved_costing) on iFactory's S-01 ... S-05, its figures matched; the switch off with order-size points
    against a real re-cost; the red line counting each code once; the Rs a kilo move never taking a rate to zero."""
    import engine
    from rules import common, whatif as wi, yarn_claim as yc
    k = "Part F2 (the calculation review), What-if's production path on iFactory's sample:"
    today = {v: {"rate": IF_YARN[ne]} for ne, v in IF_KEY.items()}
    keep_costed = wi.costed
    wi.costed = if_costed
    try:
        rows = [if_row(code) for code in IF_FABRICS]
        mv = wi.moves_of({"yarn_rs_kg": 20}, today)
        p5 = wi.compute({"yarn_pct": 5, "claim_pct": 8}, rows, today, m={"_": 1})
        p20 = wi.compute({"yarn_rs_kg": 20, "claim_pct": 8}, rows, today, m={"_": 1})
        r5, r20 = {r["code"]: r for r in p5["rows"]}, {r["code"]: r for r in p20["rows"]}
        # GP, 12 Dec 2026: no finishing shrinkage on the warp: the figures of this part moved (were 3.47; 4.08, 4.07, 4.06, 3.65, 3.25; 42,601 ... 56,451; the clause 2.15;
        # conversion 69.36, 88.14, 76.73, +14.9%)
        wb1 = {"S-01": (3.97, 43135), "S-02": (3.97, 22397), "S-03": (3.98, 19054), "S-04": (3.55, 12009), "S-05": (3.17, 56761)}
        bad = [(cd, r20[cd]["change"], r20[cd]["extra_on_order"]) for cd, (j, ex) in wb1.items() if abs(r20[cd]["change"] - j) > 0.006 or abs(r20[cd]["extra_on_order"] - ex) > 1]
        check(f"{k} compute: +5% justifies Rs 3.38 on S-01; + Rs 20 a kilo 3.97, 3.97, 3.98, 3.55, 3.17 with the 8% claim's excess 43,135 ... 56,761; "
              "the S-01 claim field Rs 12.60 from claim_check; moves_of puts + Rs 20 a kilo on every count",
              abs(r5["S-01"]["change"] - 3.38) < 0.006 and not bad and r20["S-01"]["claim"] == 12.60
              and all(abs(today[key]["rate"] * mv[key] / 100 - 20) < 1e-4 for key in today), str(bad))
        # the index clause through clause() on S-01's What-if row: whole 2.09 at +3.1% (iFactory's), beyond 0.07
        wrow = [x for x in p5["rows"] if x["code"] == "S-01"]
        cw = wi.clause({"index": {"base_index": 100, "index_now": 103.1, "band_pct": 3, "mode": "whole"}}, wrow)["rows"][0]
        cb = wi.clause({"index": {"base_index": 100, "index_now": 103.1, "band_pct": 3, "mode": "beyond"}}, wrow)["rows"][0]
        s01 = engine.compute(if_inputs("S-01"))
        check(f"{k} clause: +3.1% at ±3% moves S-01 by Rs 2.09 (the whole move) or yarn x 0.1% x carry (beyond the band, GP's default: Rs 0.07)",
              abs(cw["change"] - 2.09) < 0.006 and abs(cb["change"] - round(yc.bucket(s01, "Yarn") * 0.001 * 1.02, 2)) < 0.006 and abs(cb["change"] - 0.07) < 0.006,
              f"{cw} {cb}")
        cv = {x["code"]: x for x in wi.conversion_rows(rows, m={"_": 1})}
        check(f"{k} conversion_rows: S-01 yarn in it Rs 67.54, the mill's conversion Rs 89.96 against the should-cost's 74.32 (+21.0%; 75.14 until 15 Dec 2026); a quote with "
              "freight in and no lane set is marked (incl. freight)", abs(cv["S-01"]["yarn_in"] - 67.54) < 0.006 and abs(cv["S-01"]["conversion"] - 89.96) < 0.006
              and abs(cv["S-01"]["should_conversion"] - 74.32) < 0.006 and cv["S-01"]["incl_freight"] is True, str(cv.get("S-01")))
        # conversion: the latest quote of a mill per construction by id; the unsure never marked lowest
        two = [dict(if_row("S-02"), id="2", items_group="G", mill="mill a", price=150.0, ex_mill=150.0),
               dict(if_row("S-02"), id="1", items_group="G", mill="mill a", price=120.0, ex_mill=120.0, added="2027-01-01"),
               dict(if_row("S-02", firm=False), id="3", items_group="G", mill="mill b", price=100.0, ex_mill=100.0),
               dict(if_row("S-02"), id="4", items_group="G", mill="mill c", price=160.0, ex_mill=160.0)]
        cr = wi.conversion_rows(two, m={"_": 1})
        a = [x for x in cr if x["mill"] == two[0]["supplier"] and x["quote"] in (150.0, 120.0)]
        low = [x for x in cr if x["lowest"]]
        check(f"{k} conversion_rows takes each mill's latest quote by id (not by the date added), keyed by the mill as normalised; an unsure row "
              "is shown but never marked lowest", len(cr) == 3 and len(a) == 1 and a[0]["quote"] == 150.0 and len(low) == 1 and low[0]["quote"] == 150.0,
              str([(x["quote"], x["lowest"], x["firm"]) for x in cr]))
        # the switch off with the order size slab's points: the engine's real re-cost of the moved case
        oh = [if_row("S-02", small_oh=0.09)]
        off = wi.compute({"yarn_pct": 5, "conv_pct": 10, "keep": False}, oh, today, m={"_": 1})["rows"][0]
        real = engine.compute(if_inputs("S-02", small_oh=0.09, pct=5, conv=10))["total_per_m"] - engine.compute(if_inputs("S-02", small_oh=0.09))["total_per_m"]
        y_only = engine.compute(if_inputs("S-02", small_oh=0.09, pct=5))
        o0 = if_costed(oh[0])[1]
        check(f"{k} switch off with order-size points (9 on conversion): yarn +5% and conversion +10% justify exactly the engine's re-cost "
              "of the moved case; a yarn move's full factor is (1 + wastage + overhead) x (1 + margin), the points not on it (no shrinkage on the warp)",
              abs(off["justified"] - real) < 1e-3 and abs(yc.justified_delta(yc.bucket(y_only, "Yarn") - yc.bucket(o0, "Yarn"), o0, keep=False)
                                                           - (y_only["total_per_m"] - o0["total_per_m"])) < 1e-9
              and abs(yc.full_factor(o0) - 1.10 * 1.08) < 1e-12, f"{off['justified']} {real}")
        # the red line: each code once (its latest quote), the sure and the unsure apart
        dup = [if_row("S-01", rid="1"), if_row("S-01", rid="2"), dict(if_row("S-02", firm=False)), dict(if_row("S-03"), id="9", duplicate_of="x")]
        cl = wi.compute({"yarn_pct": 5, "claim_pct": 8}, dup, today, m={"_": 1})["claim"]
        from rules import desk as _desk
        check(f"{k} the red line counts each fabric code once (its latest quote; a row repeating another left out); its headline is the "
              "rupees the tool is sure of, the unsure beside it, never the two added in one figure", cl["fabrics"] == 2 and cl["fabrics_over_firm"] == 1
              and cl["fabrics_over_unsure"] == 1 and "total" not in cl and cl["line"].startswith(f"The mill's 8% asks {_desk.lakh(cl['total_firm'])} ")
              and f"beside it, {_desk.lakh(cl['total_unsure'])}" in cl["line"] and "not added in" in cl["line"] and "latest quote" in cl["line"]
              and _desk.lakh(cl["total_firm"] + cl["total_unsure"]) not in cl["line"], str(cl))
        # PR 61's third review: every typed What-if number is a real number (NaN, infinity refused, in plain words); a price above zero
        typed = [({"yarn_prices": {IF_KEY[40]: "nan"}}, "above zero"), ({"yarn_prices": {IF_KEY[40]: "inf"}}, "above zero"),
                 ({"yarn_prices": {IF_KEY[40]: "-5"}}, "above zero"), ({"yarn_pct": "nan"}, "not a number"), ({"yarn_rs_kg": "inf"}, "not a number"),
                 ({"conv_pct": "-inf"}, "not a number"), ({"claim_pct": "nan"}, "not a number")]
        said = []
        for body, words in typed:
            try:
                wi.compute(body, rows[:1], today, m={"_": 1})
                said.append((body, None))
            except common.Refused as e:
                said.append((body, str(e)) if words not in str(e) else None)
        said = [x for x in said if x]
        check(f"{k} a yarn price, a Rs a kilo move or a % typed as NaN or infinity (or a price of zero or below) is refused in plain words, "
              "never costed as a rate of nothing", not said, str(said))
        cl_bad = []
        for b_, n_ in (("nan", 103), (100, "inf"), (1e308, 103), (-100, 103), (100, 0)):
            try:
                cl_bad.append(((b_, n_), wi.clause({"index": {"base_index": b_, "index_now": n_, "band_pct": 3}}, wrow)))
            except common.Refused as e:
                if "above zero" not in str(e) and "100 times" not in str(e):
                    cl_bad.append(((b_, n_), str(e)))
        check(f"{k} the clause's typed base index and index now are real numbers above zero (NaN, infinity, a negative or zero refused, in "
              "plain words); a base 100 times off the index now is refused as a slip", not cl_bad, str(cl_bad)[:300])
        # a yarn with no rate today: + Rs 20 a kilo moves it by Rs 20 all the same; one with no rate at all is listed "not moved: no rate"
        lone = {"if": "S-01", "kw": {}, "Warp yarn": "IF 40s no rate", "Weft yarn": IF_KEY[40]}
        nr = [dict(if_row("S-01"), cost_choices=lone, choices=lone)]
        g20 = wi.compute({"yarn_rs_kg": 20}, nr, today, m={"_": 1})
        zero = {"if": "S-01", "kw": {"rate0": True}, "Warp yarn": "IF 40s no rate", "Weft yarn": IF_KEY[40]}
        nz = [dict(if_row("S-01"), cost_choices=zero, choices=zero)]
        g5 = wi.compute({"yarn_pct": 5}, nz, today, m={"_": 1})
        check(f"{k} a yarn with no rate today still moves by + Rs 20 a kilo (the same rupees on every count); one with no rate anywhere is "
              "named in the answer, \"not moved: no rate\", never moved by nothing in silence",
              # 3.97 (4.08 until GP, 12 Dec 2026: no finishing shrinkage on the warp, a lighter warp)
              abs(g20["rows"][0]["change"] - 3.97) < 0.006 and not g20["not_moved"]
              and g5["not_moved"] == [{"yarn": "IF 40s no rate", "codes": ["S-01"], "why": "not moved: no rate"}], str((g20["rows"][0]["change"], g20["not_moved"], g5["not_moved"])))
        neg = [dict(if_row("S-01"), cost_choices=dict(if_row("S-01")["cost_choices"]))]
        cheap = {"if": "S-01", "kw": {"rs_kg": -280}, "Warp yarn": IF_KEY[40], "Weft yarn": IF_KEY[40]}
        neg[0]["cost_choices"] = cheap
        try:
            wi.compute({"yarn_rs_kg": -100}, neg, today, m={"_": 1})
            refused = None
        except common.Refused as e:
            refused = str(e)
        check(f"{k} a Rs a kilo move that would take a yarn's rate to zero or below is refused, saying so", refused is not None and "zero or below" in refused, str(refused))
    finally:
        wi.costed = keep_costed
    check(f"{k} the index clause's default band rule is GP's (only the part beyond the band)",
          yc.index_linked(10, 1, 100, 100, 108, 3)["applied"] == yc.index_linked(10, 1, 100, 100, 108, 3, "beyond")["applied"])


def blends_and_order(check):
    """Main's Blends (3 Dec 2026): a blend costed on rates not confirmed yet is in no sum of should-costs; F2's tiles, Mills'
    stakes and average gaps, the red line's sure total and the desk's figures leave it out (as Suppliers and Home money).
    And "the row added last" is by the id as a number (id 10 after id 9)."""
    from rules import calculator, desk, rightcost
    k = "Part F2 (main's Blends):"
    base = {"code": "MUBL1", "should": 100.0, "price": 120.0, "gap": 20.0, "gap_pct": 20.0, "excess": 20000.0, "metres": 1000,
            "band": "Push", "trust": {"level": "firm"}, "freight": 0.0, "freight_set": True, "supplier": "Made-up Mills", "mill": "made-up mills"}
    cot = dict(base, id=1, code="MUCOT1")
    bl = dict(base, id=2, code="MUBL1", blend="Polyester/Cotton 65/35", placeholders="Polyester 2/40s", fibres_not_confirmed=["Polyester"])
    kp = calculator.kpis([cot, bl])
    bm = calculator.by_mill([cot, bl])[0]
    f_bl, f_cot = desk._code_fact(bl), desk._code_fact(cot)
    s = desk._sum_facts([f_cot, f_bl], "Made-up Mills")
    conflict = dict(base, id=3, code="MUNR1", band=desk.NOT_RELIABLE)
    s3 = desk._sum_facts([f_cot, f_bl, desk._code_fact(conflict)], "Made-up Mills")
    view_js = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "pages", "rightcost-desk.js"), encoding="utf8").read()
    check(f"{k} a blend on rates not confirmed yet is named on the desk and in the draft's note in its own words (\"{desk.BLEND_WORDS}\"), "
          "never as a data conflict; a data conflict keeps its words", s3["blend_unsure"] == ["MUBL1"] and s3["not_reliable"] == ["MUNR1"]
          and s3["stake"] == 20000 and "Blend: fibre rates not confirmed yet, no should-cost shown" in view_js, str(s3))
    # part P1 (the cold review of PR 68): in no sum at all, sure or unsure (it was counted with the unsure rupees before)
    check(f"{k} a blend on rates not confirmed yet (rightcost.blend_unsure) counts in no rupees, sure or unsure, no average gap and no desk figure "
          "(named in its own words), while a cotton row of the same figures does", rightcost.blend_unsure(bl)
          and not rightcost.blend_unsure(cot) and not calculator.sure(bl) and calculator.sure(cot) and kp["stake_firm"] == 20000
          and kp["stake_unsure"] == 0 and kp["blend_unsure"] == 1 and kp["above_firm"] == 1 and kp["avg_gap_pct"] == 20.0 and bm["stake_firm"] == 20000
          and bm["stake_unsure"] == 0 and f_bl["blend_unsure"] and not f_bl["not_reliable"] and f_bl["excess"] is None and s["stake"] == 20000
          and s["blend_unsure"] == ["MUBL1"] and s["not_reliable"] == [], str((kp, bm["stake_firm"], bm["stake_unsure"], s)))
    a, b = dict(base, id=9, price=130.0), dict(base, id=10, price=125.0)
    got = calculator._latest([b, a], lambda r: (r.get("code"),))
    check(f"{k} each code's latest quote is the row added last by its id as a number (id 10 after id 9, not as text)",
          len(got) == 1 and got[0]["id"] == 10, str(got))


def mill_card(check):
    """The calculation review of 3 Dec 2026: a mill sheet's pick upcharge is tested at the card's one rate for its picks."""
    import masters
    import mill_sheet
    k = "Part F2 (the calculation review), the mill's rate card:"
    m = masters.load()          # the made-up rate master: the mill MU Arc at Rs 0.70 an end, Rs 1.05 a pick, Rs 1.15 above 90 picks
    row = {"MU Arc Ref": "AR-1", "Base Price": 150, "Std EPI": 120, "Actual EPI": 130, "Diff EPI": 10, "EPI Upch": 7.0, "EPI": 130,
           "Std PPI": 76, "Actual PPI": 80, "Diff PPI": 4, "PPI Upch": 4.4, "PPI": 80, "Price": 161.4, "Ex mill price": 161.4}
    off = mill_sheet.check_sums(row, m)
    _, gap = mill_sheet.own_sums(row, m)
    ok = dict(row, **{"PPI Upch": 4.2, "Price": 161.2, "Ex mill price": 161.2})
    hi = dict(row, **{"Std PPI": 88, "Actual PPI": 92, "PPI": 92, "PPI Upch": 4.6})
    check(f"{k} 130 x 80 written with a Rs 4.40 PPI upcharge (4 picks) is flagged (the card's Rs 1.05 a pick up to 90 picks), its own gap Rs 0.20; "
          "at Rs 4.20 nothing is flagged; above 90 picks Rs 1.15 a pick is the one rate; with no rate master the mill is not known and only "
          "the additions are checked", any("PPI Upch" in x and "1.05" in x for x in off) and gap == 0.20
          and not mill_sheet.check_sums(ok, m) and not [x for x in mill_sheet.check_sums(hi, m) if "PPI Upch" in x]
          and not [x for x in mill_sheet.check_sums(row) if "Upch" in x], f"{off} {gap}")
    # PR 61's third review: a row above 90 picks is compared with the card's rate above 90 picks, never skipped in silence
    from checks.fixtures import made_up as mu
    from rules import calculator
    sheet = lambda rows: [{"n": i, "mill": x, "sel": {}} for i, x in enumerate(rows)]
    low = [mu._ms_row("MUPK001", "40", 124, 86, 120, 84, 150.0), mu._ms_row("MUPK002", "40", 128, 88, 120, 84, 150.0)]
    big = mu._ms_row("MUPK009", "40", 124, 100, 120, 84, 150.0, per_pick=9.0)          # + Rs 9 a pick on 16 picks above the standard
    alone = sheet(low + [big])
    calculator.rate_card_check(alone, None, mill="")
    peer = sheet(low + [big, mu._ms_row("MUPK010", "40", 124, 96, 120, 84, 150.0)])     # another row above 90 picks, at the card's Rs 1.15
    pc = calculator.rate_card_check(peer, None, mill="")
    m_alone, m_peer = alone[2]["card_msgs"], peer[2]["card_msgs"]
    check(f"{k} a 100-pick row priced at Rs 9.00 a pick is compared with the card's rate above 90 picks (Rs 1.15 on the sheet's other row "
          "above 90 picks: flagged); with no other row above 90 picks the row says there is no rate to compare it with; the card's words "
          "give the rate above 90 picks", any("Rs 9.00 a pick above 90 picks vs Rs 1.15" in x for x in m_peer)
          and any("no rate above 90 picks" in x for x in m_alone)
          and "above 90 picks" in pc["words"] and not alone[0]["card_msgs"], str((m_alone, m_peer, pc["words"])))


def parity(check):
    """verify.js's new block (live app 3 Dec 2026 and iFactory's workbook), on RightPrice's engine with iFactory's inputs."""
    import engine
    from rules import yarn_claim as yc
    k = "Part F2 stage two (iFactory v2), verify.js on RightPrice's engine:"
    cost = lambda code, **kw: (lambda i: dict(engine.compute(i), inputs=i))(if_inputs(code, **kw))      # (with its inputs, as masters.cost)
    s01 = cost("S-01")
    # GP, 12 Dec 2026: no finishing shrinkage on the warp: every figure of this block moved down with the lighter warp (the old one in brackets in each title, or beside it).
    # GP, 15 Dec 2026 (wastage in three stages): the 2% is the weaving wastage, on the woven cloth only, so S-01's piece dyeing and
    # finishing no longer carry it (these inputs carry no final process wastage): S-01 142.68 -> 141.86; a yarn line's carry stays 1.02
    check(f"{k} S-01 should-cost Rs 141.86 (142.68 until 15 Dec 2026) and the line carry 1.02 (1 + 2% weaving wastage; no finishing shrinkage on the warp)",
          round(s01["total_per_m"], 2) == 141.86 and abs(yc.carry(s01) - 1.02) < 1e-9, f"{s01['total_per_m']:.4f} {yc.carry(s01):.6f}")
    j = lambda code, keep=True, **kw: yc.justified(cost(code), cost(code, **kw), keep)
    live = [("What-if +5% S-01, switch on", j("S-01", pct=5), 3.38), ("What-if +5% S-01, switch off", j("S-01", False, pct=5), 3.93),
            ("What-if conversion +10% S-01, on", j("S-01", conv=10), 5.42), ("What-if conversion +10% S-01, off", j("S-01", False, conv=10), 6.32)]
    bad = [(n, round(g, 4), w) for n, g, w in live if abs(g - w) > 0.006]
    check(f"{k} the switch: +5% yarn justifies +Rs 3.38 on S-01 (on), +Rs 3.93 (off, a full re-cost); conversion +10%: 5.42 and 6.32 (were 5.50 and 6.40 until 15 Dec 2026; 3.47, 4.04, 5.61, 6.53 before 12 Dec)", not bad, str(bad))
    # the full re-cost through the engine is the same as the cost lines' change x the full factor (the costing is linear)
    s = cost("S-01", pct=5)
    check(f"{k} (formula) switch off = the change of the cost lines x the full factor (a re-cost)",
          abs(yc.justified_delta(s["base"] - s01["base"], s01, keep=False) - j("S-01", False, pct=5)) < 1e-9)
    j5 = {code: j(code, pct=5) for code in IF_FABRICS}
    claims = [dict(yc.claim_check(IF_FABRICS[code][8], 8, j5[code], IF_FABRICS[code][7])) for code in IF_FABRICS]
    sm = yc.claim_summary(claims)
    check(f"{k} the claim: 8% on S-01 at +5% asks Rs 9.22 a metre more than justified, Rs 46,115 on 5,000 m (were 9.13 and 45,661); the red line Rs 1.6 lakh on 5 of 5",
          abs(claims[0]["extra"] - 9.22) < 0.006 and abs(claims[0]["extra_on_order"] - 46115) < 1 and abs(sm["total"] / 1e5 - 1.6) < 0.05
          and sm["fabrics_over"] == 5 and sm["fabrics"] == 5, f"{claims[0]} {sm}")
    wb1 = {"S-01": (3.97, 43135), "S-02": (3.97, 22397), "S-03": (3.98, 19054), "S-04": (3.55, 12009), "S-05": (3.17, 56761)}
    bad = []
    for code, (just, excess) in wb1.items():
        jj = j(code, rs_kg=20)
        ex = yc.claim_check(IF_FABRICS[code][8], 8, jj, IF_FABRICS[code][7])["extra_on_order"]
        if abs(jj - just) > 0.006 or abs(ex - excess) > 1:
            bad.append((code, round(jj, 4), round(ex)))
    check(f"{k} iFactory's workbook, sheet 1, on RightPrice's method: +Rs 20 a kilo on every count justifies 3.97, 3.97, 3.98, 3.55, 3.17; "
          "the 8% claim's excess 43,135, 22,397, 19,054, 12,009, 56,761 on the order (were 4.08, 4.07, 4.06, 3.65, 3.25 and 42,601, 22,096, 18,851, 11,897, 56,451) (S-01: 8% claim Rs 12.60)", not bad and abs(IF_FABRICS["S-01"][8] * 0.08 - 12.60) < 1e-9, str(bad))
    # step 5, the whole move (iFactory's): the workbook's sheet 2 and the live checks
    yarn, cry, sh = yc.bucket(s01, "Yarn"), yc.carry(s01), s01["total_per_m"]
    il = lambda base, now, band, mode="whole", f=s01: yc.index_linked(yc.bucket(f, "Yarn"), yc.carry(f), f["total_per_m"], base, now, band, mode)
    wb2 = {-8: 136.46, -5: 138.48, -3: 141.86, 3: 141.86, 3.1: 143.95, 5: 145.24, 8: 147.26, -3.1: 139.77}     # 15 Dec 2026: S-01 at 141.86
    bad = [(m, round(il(100, 100 + m, 3)["new_price"], 4), w) for m, w in wb2.items() if abs(il(100, 100 + m, 3)["new_price"] - w) > 0.006]
    s05 = cost("S-05")
    check(f"{k} the index clause, whole move (iFactory's, a setting): the workbook's sheet 2 on S-01 (−8% 136.46 ... +3.1% 143.95 ... +8% 147.26), "
          "band 0 at +1% +0.68, base 200 to 210 = +5% 145.24, S-05 at −8% 174.45 (137.28, 144.77, 148.08, 146.06, 175.61 until 15 Dec 2026)",
          not bad and abs(il(100, 101, 0)["change"] - 0.6754) < 0.006 and abs(il(200, 210, 3)["new_price"] - 145.24) < 0.006
          and abs(il(100, 92, 3, f=s05)["new_price"] - 174.45) < 0.006, str(bad))
    # GP's default (3 Dec 2026): only the part beyond the band
    want = {3.1: sh + yarn * 0.001 * cry, -5: sh - yarn * 0.02 * cry, 3: sh, -3: sh, 8: sh + yarn * 0.05 * cry, -8: sh - yarn * 0.05 * cry}
    bad = [(m, round(il(100, 100 + m, 3, "beyond")["new_price"], 4), round(w, 4)) for m, w in want.items() if abs(il(100, 100 + m, 3, "beyond")["new_price"] - w) > 1e-9]
    fixed = {3.1: 141.93, -5: 140.51, 8: 145.24, -8: 138.48}     # 15 Dec 2026 (142.75, 141.33, 146.06, 139.30 before)
    bad += [(m, round(il(100, 100 + m, 3, "beyond")["new_price"], 4), w) for m, w in fixed.items() if abs(il(100, 100 + m, 3, "beyond")["new_price"] - w) > 0.006]
    check(f"{k} the index clause, only the part beyond the band (GP's default): at ±3% a +3.1% move is yarn Rs/m x 0.1% x carry (S-01 141.93, no jump "
          "at the edge), −5% is −2% (140.51), ±3% no change, +8% 145.24, −8% 138.48", not bad, str(bad))
    grid = [x / 10 for x in range(-150, 151)]
    prop = [m for m in grid for band in (0, 2, 3, 5) if abs(m) > band + 1e-9
            and abs(il(100, 100 + m, band, "beyond")["change"] - il(100, 100 + (m - band if m > 0 else m + band), 0)["change"]) > 1e-9]
    inside = [m for m in grid for band in (3,) if abs(m) <= band and (il(100, 100 + m, band, "beyond")["change"] or il(100, 100 + m, band)["change"])]
    check(f"{k} (property) beyond the band, the change is the whole rule's at the move less the band; inside it (inclusive) nothing moves; "
          "never more than the whole move", not prop and not inside and all(abs(il(100, 100 + m, 3, "beyond")["change"]) <= abs(il(100, 100 + m, 3)["change"]) + 1e-12 for m in grid),
          f"{prop[:4]} {inside[:4]}")
    # were S-01 (69.356, 88.144, 76.726, 14.9), S-02 (69.27, 73.73, 73.702, 0.0), S-03 (63.918, 81.082, 64.028, 26.6),
    # S-04 (72.009, 97.491, 87.505, 11.4), S-05 (73.064, 143.936, 111.897, 28.6)
    # GP, 15 Dec 2026 (the weaving wastage on the woven cloth only): the should-cost's conversion falls (were S-01 75.139, 19.7; S-02
    # 72.445, 4.1; S-03 63.015, 30.9; S-04 86.214, 15.2; S-05 109.994, 32.4)
    wantc = {"S-01": (67.541, 89.959, 74.319, 21.0), "S-02": (67.565, 75.435, 72.256, 4.4), "S-03": (62.543, 82.457, 62.825, 31.2),
             "S-04": (70.168, 99.332, 85.988, 15.5), "S-05": (71.317, 145.683, 108.837, 33.9)}
    bad = []
    for code, (yi, cv, sc, ag) in wantc.items():
        f = cost(code)
        x = yc.conversion(IF_FABRICS[code][8], yc.bucket(f, "Yarn"), yc.carry(f), f["total_per_m"])
        if abs(x["yarn_in"] - yi) > 0.006 or abs(x["conversion"] - cv) > 0.006 or abs(x["should_conversion"] - sc) > 0.006 or abs(x["against"] * 100 - ag) > 0.05:
            bad.append((code, {kk: round(v, 3) for kk, v in x.items()}))
    check(f"{k} Mills' conversion by construction: yarn in it, the mill's conversion, the should-cost's, against %, on all five", not bad, str(bad))
    g = yc.breakup_gap(yc.breakup_lines(s01), {"Warp yarn": 45, "Weaving": 13, "Sizing": ""})
    given = [x for x in g["lines"] if x["mill"] is not None]
    check(f"{k} the break-up gap: mill less should-cost on each line given, the totals over those lines only (a blank line is not given)",
          g["given"] == 2 and len(given) == 2 and abs(g["gap_total"] - sum(x["gap"] for x in given)) < 1e-9
          and abs(g["should_total"] - sum(x["should"] for x in given)) < 1e-9 and abs(g["mill_total"] - 58) < 1e-9, str(g)[:300])


def small_lot(check):
    """GP, 3 Dec 2026: the small-lot upcharge is on conversion only (weaving, processing, finishing), never on yarn."""
    import engine
    k = "Part F2 stage two, the small-lot upcharge:"
    a, a10 = engine.compute(if_inputs("S-02", small_lot=0.10)), engine.compute(if_inputs("S-02", small_lot=0.10, rs_kg=20))
    b, b10 = engine.compute(if_inputs("S-02")), engine.compute(if_inputs("S-02", rs_kg=20))
    line = next(l for bk in a["buckets"] for l in bk["lines"] if l["name"] == "Small-lot upcharge")
    yarn_in = (a["buckets"][0]["amount"]) * (1 + 0.02 + 0.08) * (1 + 0.08)      # the yarn lines (no shrinkage on the warp since 12 Dec 2026)
    check(f"{k} it is 10% of the conversion part of the price (the price less the yarn in it, with its wastage, overhead and margin), "
          "and a yarn move does not change it", abs(line["amount"] - 0.10 * (b["total_per_m"] - yarn_in)) < 1e-9
          and abs((a10["total_per_m"] - a["total_per_m"]) - (b10["total_per_m"] - b["total_per_m"])) < 1e-9 and "of conversion" in line["basis"],
          f"{line} {b['total_per_m']:.4f} {yarn_in:.4f}")
    # the order size slab's overhead points (the overhead-points form): on the conversion lines only too
    o, o10 = engine.compute(if_inputs("S-02", small_oh=0.09)), engine.compute(if_inputs("S-02", small_oh=0.09, rs_kg=20))
    oh_line = next(l for bk in o["buckets"] for l in bk["lines"] if l["name"] == "Order size overhead")
    conv_sub = b["base"] - b["buckets"][0]["amount"]
    check(f"{k} the order size slab's overhead points are on the conversion lines only: 9 points of the conversion lines (base less yarn), marked up by "
          "the margin; a yarn move does not change them", abs(oh_line["amount"] - 0.09 * conv_sub) < 1e-9
          and abs(o["total_per_m"] - b["total_per_m"] - 0.09 * conv_sub * 1.08) < 1e-9
          and abs((o10["total_per_m"] - o["total_per_m"]) - (b10["total_per_m"] - b["total_per_m"])) < 1e-9, f"{oh_line} {conv_sub:.4f}")


def server(cs, c, check):
    """The routes, on the made-up rows the F2 checks kept."""
    import pandas as pd
    import masters
    from rules import calculator, costing, yarn_claim as yc
    k = "Part F2 stage two, the server:"
    m = cs.rules_common.get_masters()
    # a quote of a code the brain holds (costed on its order month, as its purchase), so What-if's rows include one
    from checks import calculator_checks as cc
    d0 = cs._ready_costs(c)
    held = sorted(r["code"] for r in d0["rows"] if r["source"] == "Purchase orders" and r["should"] is not None and not r.get("route_note"))
    if held:
        hb = cc._calc_book([dict(masters.EXAMPLE_ROW, **{"Fabric code": held[0], "Supplier": cs.made_up.MILLS[1], "Quoted price (Rs/m)": 210,
                                                         "Order quantity (m)": 2000})])
        hk = c.post("/api/calculator/check", files={"file": ("held.xlsx", hb)}, data={"mill": cs.made_up.MILLS[1]}).json()
        hu = c.post("/api/calculator/upload", files={"file": ("held.xlsx", hb)}, data={"mill": cs.made_up.MILLS[1], "sha256": hk.get("sha256") or ""}).json()
        cs._ready_costs(c, until=lambda d_: any(r.get("upload_id") == hu.get("upload_id") for r in d_["rows"]))
    # track 3: the fabric list with a yarn move is kept while what it rests on stays (the same answer as worked out again),
    # and worked out again when that moves
    import json as _json
    from rules import fabric_list as fl_
    ask = {"yarn_pct": {"*": 5}}
    l1, l2 = fl_.list_view(ask), fl_.list_view(ask)
    fl_._moved_memo.clear()
    fresh = fl_.list_view(ask)
    was_key = fl_._memo_key
    fl_._memo_key = lambda: (was_key(), "the list's inputs moved")
    try:
        after = fl_.list_view(ask)
    finally:
        fl_._memo_key = was_key
    same = lambda a, b: _json.dumps(a, sort_keys=True, default=str) == _json.dumps(b, sort_keys=True, default=str)     # noqa: E731
    check(f"{k} the fabric list with a yarn move is kept while what it rests on stays (the same answer as worked out again), worked "
          "out again when that moves", l1 is l2 and fresh is not l1 and same(l1, fresh) and after is not fresh and same(after, fresh)
          and any(r.get("simulated") is not None for r in fresh["rows"]), str([r.get("simulated") for r in fresh["rows"]][:5]))
    w = c.post("/api/calculator/whatif", json={"yarn_pct": 5}).json()
    off = c.post("/api/calculator/whatif", json={"yarn_pct": 5, "keep": False}).json()
    rows, roff = w.get("rows") or [], {r["key"]: r for r in off.get("rows") or []}
    check(f"{k} What-if step 1 opens with the switch on (overhead and margin the same in rupees): every row's Yarn kg/m and justified rise; "
          "(property) the switch on justifies less than a full re-cost for a yarn rise, on every row", w.get("keep") is True and off.get("keep") is False and rows
          and all(r["yarn_kg"] > 0 and r["change"] > 0 and r["change"] <= roff[r["key"]]["change"] + 1e-9 for r in rows), str(rows[:1])[:400])
    # the formula on every live row: the change of the cost lines x the row's own carry (its construction's process wastage)
    fl = {f"Fabric list|{r['id']}": r for r in calculator._rows()}
    from rules import whatif as wi
    today = calculator._yarn_today()
    bad, held = [], 0
    for r in rows:
        ch, now = wi.costed(fl[r["key"]], m)
        held += bool(fl[r["key"]].get("cost_month"))
        mv = wi.moved_costing(now, ch, {"*": 5.0}, today)
        if abs(r["justified"] - (mv["base"] - now["base"]) * yc.carry(now)) > 1e-3 or abs(r["carry"] - yc.carry(now)) > 1e-4 \
                or abs(now["total_per_m"] - fl[r["key"]]["should"]) > 0.011:
            bad.append((r["code"], r["justified"], (mv["base"] - now["base"]) * yc.carry(now), now["total_per_m"], fl[r["key"]]["should"]))
    check(f"{k} (property) on every live row What-if costs exactly what the should-cost was costed on (a code the brain holds: its choices and "
          "order month), and the justified rise is the change of its cost lines x its own carry, 1 + process wastage",
          not bad and held >= 1, f"held {held} " + str(bad[:3]))
    # one yarn-move rule: the list's yarn move (Home's "If yarn prices move", /api/list) gives What-if's justified rise
    lst = c.post("/api/list", json={"yarn_pct": {"*": 5}}).json()
    by_id = {f"Fabric list|{i['id']}": i for i in lst.get("rows") or []}
    bad = [(r["code"], r["justified"], by_id[r["key"]]["simulated"] - by_id[r["key"]]["should_cost"]) for r in rows
           if r["key"] in by_id and by_id[r["key"]].get("simulated") is not None and abs((by_id[r["key"]]["simulated"] - by_id[r["key"]]["should_cost"]) - r["justified"]) > 0.011]
    ref = costing.yarn_sensitivity(masters.cost(dict(masters.EXAMPLE_ROW), m))
    held_keys = {kk for kk, x in fl.items() if x.get("cost_month")}
    check(f"{k} one yarn-move rule everywhere: Home's list move and the Ask card's figures (yarn_sensitivity) give What-if's justified rise, "
          "with the same switch; a code the brain holds (costed on its order month) included", not bad and ref["keep"] is True
          and any(r["key"] in by_id for r in rows) and any(r["key"] in by_id and r["key"] in held_keys for r in rows), str(bad[:3]))
    if not rows:
        return
    rs = c.post("/api/calculator/whatif", json={"yarn_rs_kg": 20}).json()
    # + Rs 20 a kilo: each row's justified rise is Rs 20 x its yarn kilos a metre (warp and weft) x its carry, to the paisa
    bad20 = []
    for r in rs["rows"]:
        _, now = wi.costed(fl[r["key"]], m)
        want = 20 * (now["warp_kg"] + now["weft_kg"]) * yc.carry(now)
        if abs(r["change"] - round(want, 2)) > 0.011:
            bad20.append((r["code"], r["change"], round(want, 2)))
    check(f"{k} + Rs 20 a kilo on every count: each row's justified rise is Rs 20 x its warp and weft kilos a metre x its carry",
          rs["rows"] and not bad20, str(bad20[:3]))
    claim = c.post("/api/calculator/whatif", json={"yarn_pct": 5, "claim_pct": 8}).json()
    cr = [r for r in claim["rows"] if r.get("extra") is not None]
    tot = round(sum(r["extra_on_order"] or 0 for r in cr if r["extra"] > 0))
    line_ok = claim["claim"]["fabrics_over"] == 0 or "more than the yarn change justifies" in claim["claim"]["line"]
    check(f"{k} + Rs 20 a kilo on every count moves every row; step 2: the claim, its extra a metre and on the order, the red line adding the "
          "positive extras only", all(r["change"] > 0 for r in rs["rows"]) and bool(cr) and all(abs(r["claim"] - round(r["quote"] * 0.08, 2)) < 0.011
          and abs(r["extra"] - round(r["claim"] - r["justified"], 2)) < 0.011 for r in cr) and abs(claim["claim"]["total_firm"] + claim["claim"]["total_unsure"] - tot) <= len(cr) and "total" not in claim["claim"] and line_ok,
          str(claim.get("claim")))
    csv = c.post("/api/calculator/download", json={"kind": "whatif", "yarn_pct": 5, "claim_pct": 8, "format": "csv"})
    xl = pd.read_excel(io.BytesIO(c.post("/api/calculator/download", json={"kind": "whatif", "yarn_pct": 5, "claim_pct": 8}).content))
    check(f"{k} step 3 downloads as CSV and Excel, with Yarn kg/m, the justified rise and the claim's columns",
          csv.status_code == 200 and b"Yarn kg/m" in csv.content and b"Justified rise" in csv.content and "Extra on the order Rs" in xl.columns
          and "Yarn kg/m" in xl.columns, str(list(xl.columns))[:300])
    # step 5: both band rules on typed readings; the setting's default
    one = lambda mode, now: c.post("/api/calculator/whatif", json={"yarn_pct": 0, "index": {"base_index": 100, "index_now": now, "band_pct": 3, **({"mode": mode} if mode else {})}}).json()
    dflt, beyond, whole = one("", 103.1), one("beyond", 103.1), one("whole", 103.1)
    r0b, r0w = beyond["index"]["rows"][0], whole["index"]["rows"][0]
    check(f"{k} step 5 on typed readings: +3.1% at ±3% moves only the part beyond the band (yarn x 0.1% x carry; the setting's default), the whole "
          "3.1% with the setting 'whole'", dflt["index"]["mode"] == "beyond" and dflt["band_rule"] == "beyond"
          and abs(r0b["change"] - round(r0b["yarn"] * 0.001 * r0b["carry"], 2)) < 0.011 and abs(r0w["change"] - round(r0w["yarn"] * 0.031 * r0w["carry"], 2)) < 0.011
          and "only the part beyond the band" in dflt["index"]["verdict"], f"{r0b} {r0w}")
    # the reference indexes: a published one with readings typed (who and when), RightPrice's own dated yarn rates
    nm = "Made-up 40s yarn index"
    ix = c.post("/api/calculator/indexes", json={"name": nm, "kind": "published", "source": "a made-up price list", "unit": "points"})
    dup = c.post("/api/calculator/indexes", json={"name": nm})
    iid = next((x["id"] for x in (ix.json().get("indexes") or []) if x["name"] == nm), None) if ix.status_code == 200 else None
    r1 = c.post("/api/calculator/indexes/reading", json={"index_id": iid, "on_date": "2026-01-01", "value": 200, "source_note": "Jan list"},
                headers={"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"})
    r2 = c.post("/api/calculator/indexes/reading", json={"index_id": iid, "on_date": "2026-11-30", "value": 212, "source_note": "Nov list"})
    badr = c.post("/api/calculator/indexes/reading", json={"index_id": iid, "on_date": "30/11/2026", "value": 212})
    v = c.get("/api/calculator/indexes").json()
    got = next((x for x in v["indexes"] if x["id"] == iid), {})
    rd = got.get("readings") or []
    check(f"{k} a reference index is added (a name held is refused) and its readings kept with the date, the source note, who and when; a date "
          "not written YYYY-MM-DD is refused", ix.status_code == 200 and dup.status_code == 400 and r1.status_code == 200 and r2.status_code == 200
          and badr.status_code == 400 and len(rd) == 2 and rd[0]["source_note"] == "Jan list" and rd[0]["by_whom"] and rd[0]["at"], str(got)[:300])
    cl = c.post("/api/calculator/whatif", json={"yarn_pct": 0, "index": {"index_id": iid, "base_date": "2026-06-30", "index_date": "2026-12-01", "band_pct": 3}}).json()["index"]
    x0 = cl["rows"][0] if cl and cl["rows"] else {}
    check(f"{k} the clause on a published index takes the base reading on or before the base date and the latest reading: +6%, beyond ±3% "
          "only the 3% beyond applies", x0.get("base_index") == 200 and x0.get("index_now") == 212 and abs(x0.get("move_pct", 0) - 6.0) < 0.01
          and abs(x0.get("applied_pct", 0) - 3.0) < 0.01 and abs(x0["change"] - round(x0["yarn"] * 0.03 * x0["carry"], 2)) < 0.011, str(x0))
    early = c.post("/api/calculator/whatif", json={"yarn_pct": 0, "index": {"index_id": iid, "base_date": "2025-01-01", "band_pct": 3}}).json()["index"]
    own = c.post("/api/calculator/indexes", json={"name": "Made-up own yarn basket", "kind": "own", "basket": []}).json()
    oid = next(x["id"] for x in own["indexes"] if x["name"] == "Made-up own yarn basket")
    typed_own = c.post("/api/calculator/indexes/reading", json={"index_id": oid, "on_date": "2026-11-30", "value": 1})
    ocl = c.post("/api/calculator/whatif", json={"yarn_pct": 0, "index": {"index_id": oid, "band_pct": 3}}).json()["index"]
    check(f"{k} a base date before any reading says so (no figure); RightPrice's own yarn-rate index reads the dated yarn rates (no reading typed: "
          "refused) and gives each row a figure or says why", all(x.get("why") for x in early["rows"]) and typed_own.status_code == 400
          and ocl and all(("change" in x) or x.get("why") for x in ocl["rows"]), str(ocl["rows"][:1] if ocl else ocl)[:300])
    # a fabric's mill break-up, saved with who and when
    key = rows[0]["key"]
    bu = c.get("/api/calculator/breakup", params={"key": key}).json()
    first_line = bu["lines"][0]
    sv = c.post("/api/calculator/breakup", json={"key": key, "lines": {first_line["name"]: round(first_line["should"] + 1, 2), bu["lines"][1]["name"]: ""}},
                headers={"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}).json()
    wrong = c.post("/api/calculator/breakup", json={"key": key, "lines": {"Not a line": 5}})
    empty = c.post("/api/calculator/breakup", json={"key": key, "lines": {}})
    gl = sv["gap"]["lines"][0]
    check(f"{k} the mill's own break-up of a fabric: saved with who and when, the gap per line given (mill less should-cost), the totals over the "
          "lines given only; a line not of this fabric, or none given, refused", sv["saved"] and sv["saved"][0]["by_whom"] and sv["saved"][0]["at"]
          and sv["gap"]["given"] == 1 and abs(gl["gap"] - (round(first_line["should"] + 1, 2) - first_line["should"])) < 1e-9
          and abs(sv["gap"]["should_total"] - first_line["should"]) < 1e-9 and wrong.status_code == 400 and empty.status_code == 400, str(sv["gap"])[:300])
    # part F0's change record: the break-up and the indexes and readings kept above are in it too, with who
    from foundation import audit as f0_audit
    rec = f0_audit.rows(limit=50, entity="mill_breakup", entity_id=key)
    rec_ix = f0_audit.rows(limit=50, entity="yarn_index")["rows"]
    check(f"{k} each break-up, reference index and reading kept is in the change record (part F0's audit_log), with who and what it became",
          rec["rows"] and rec["rows"][0]["action"] == "save break-up" and rec["rows"][0]["who"] == "gp@example.com" and rec_ix
          and any(e["entity"] == "mill_breakup" and "break-up" in e["label"] for e in rec["entities"]), str(rec["rows"][:1])[:300])
    # Mills: the conversion price by construction
    cv = c.get("/api/calculator/conversion").json()
    groups = {}
    for x in cv["rows"]:
        groups.setdefault(x["items_group"], []).append(x)
    check(f"{k} Mills' conversion by construction: the mill's conversion is its quote ex-mill less the yarn in it; against = mill / should - 1; "
          "the lowest marked only where two mills or more quote it; (incl. freight) where no lane is set", cv["rows"]
          and all(abs(x["conversion"] - round(x["ex_mill"] - x["yarn_in"], 2)) < 0.011 and (x["against_pct"] is None or abs(x["against_pct"] - round((x["conversion"] / x["should_conversion"] - 1) * 100, 1)) < 0.11) for x in cv["rows"])
          and all(sum(1 for x in xs if x["lowest"]) == (1 if len(xs) > 1 else 0) or len({x["conversion"] for x in xs}) < len(xs) for xs in groups.values())
          and all(isinstance(x["incl_freight"], bool) for x in cv["rows"]), str(cv["rows"][:2])[:400])
    quote_terms(cs, c, check)


def security(cs, c, check):
    """The security review of 3 Dec 2026: downloads written as text, a quote sheet that opens up too far refused, readings and
    break-ups only real numbers (a reading removable, audited), file names that never break a download, GETs that write nothing."""
    import zipfile
    from checks import calculator_checks as cc
    from rules import calculator, common
    k = "Part F2 (the security review):"
    gp_h = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}
    evil = '=HYPERLINK("http://example.com/x","click")'
    import masters
    base = dict(masters.EXAMPLE_ROW, **{"Supplier": cs.made_up.MILLS[0]})
    import pandas as pd
    bb = io.BytesIO()           # (written as text: a mill's sheet whose description cell holds the text "=HYPERLINK(...)")
    with pd.ExcelWriter(bb, engine="xlsxwriter", engine_kwargs={"options": {"strings_to_formulas": False}}) as xw:
        pd.DataFrame([dict(base, **{"Fabric code": "MUF2INJ1", "Description": evil, "Quoted price (Rs/m)": 170, "Order quantity (m)": 1000})]).to_excel(xw, index=False)
    book = bb.getvalue()
    name = "Mill \"quotes\"\r\n ரூ.xlsx"
    ck = c.post("/api/calculator/check", files={"file": ("inj.xlsx", book)}, data={"mill": cs.made_up.MILLS[0]}).json()
    up = c.post("/api/calculator/upload", files={"file": (name, book)}, data={"mill": cs.made_up.MILLS[0], "sha256": ck["sha256"]}).json()
    cs._ready_costs(c, until=lambda d_: any(r.get("upload_id") == up.get("upload_id") for r in d_["rows"]))
    got = {}
    for kind in ("range", "workbook"):
        got[kind] = cc._download_cells(c.post("/api/calculator/download", json={"kind": kind}).content)
    wcsv = calculator.csv_bytes(__import__("pandas").DataFrame([{"Fabric code": evil, "Mill": "+SUM(1)", "n": -5}])).decode("utf-8-sig")
    import csv
    wrow = list(csv.reader(io.StringIO(wcsv)))[1]          # the CSV doubles the quotes inside a cell: read it back as a CSV
    plan_x = cc._download_cells(calculator.excel_bytes({"Sheet1": __import__("pandas").DataFrame([{"Mill": "@cmd", "Rs": 1.0}])}))
    check(f"{k} a text written like a formula (=HYPERLINK(...), +, -, @) comes out of every F2 download as text: the range, the workbook and "
          "Plan purchases as a text cell, as typed (no ' shown); the what-if CSV with a ' in front (no cell Excel would run; numbers as numbers)",
          all(evil in got[x]["values"] and ("'" + evil) not in got[x]["values"] and not got[x]["formulas"] for x in got)
          and wrow[:2] == ["'" + evil, "'+SUM(1)"] and ",-5" in wcsv and "@cmd" in plan_x["values"] and not plan_x["formulas"], str({x: (got[x]["formulas"][:2], [v for v in got[x]["values"] if "HYPERLINK" in v][:2]) for x in got})[:400] + str((wrow, plan_x))[:300])
    # a file name with quotes, a return and Tamil letters: kept clean, and given back with a header that never breaks
    with __import__("store").get().tx() as cur:
        fn = cur.one("SELECT filename FROM calc_upload WHERE id = %s", (up.get("upload_id"),))[0]
    dl = c.get(f"/api/calculator/uploads/{up.get('upload_id')}/file")
    cd = dl.headers.get("content-disposition", "")
    check(f"{k} a file name with quotes, a line break or Tamil letters is kept clean and given back (Content-Disposition with an ASCII name "
          "and the UTF-8 name, RFC 5987), never a server error", dl.status_code == 200 and '"' not in fn and "\n" not in fn and "ரூ" in fn
          and "filename*=UTF-8''" in cd and cd.encode("latin-1", "strict") is not None, f"{fn!r} {cd!r} {dl.status_code}")
    # a quote sheet that opens up to far more than it is (a zip bomb): refused before it is read, plainly; the assistant's path too
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "<Types/>")
        zf.writestr("xl/worksheets/sheet1.xml", b"\0" * (80 * 1024 * 1024))
    bomb = buf.getvalue()
    r1 = c.post("/api/calculator/check", files={"file": ("bomb.xlsx", bomb)})
    try:
        calculator.read_book("bomb.xlsx", bomb, cs.rules_common.get_masters())
        mcp_way = None
    except common.Refused as e:
        mcp_way = e
    check(f"{k} a quote sheet of {len(bomb) // 1024} KB that opens up to 80 MB (a zip bomb) is refused before it is read, in plain words; the "
          "assistant's upload (the same reader) too", r1.status_code == 413 and "opens up to far more" in r1.text and mcp_way is not None
          and "Check the file" not in r1.text, f"{r1.status_code} {r1.text[:200]}")
    # readings and break-ups: only real numbers; a reading typed wrong removed (who edits rates), in the change record
    nm = "Made-up index for the review"
    ix = c.post("/api/calculator/indexes", json={"name": nm, "kind": "published"}).json()
    iid = next(x["id"] for x in ix["indexes"] if x["name"] == nm)
    bad_vals = [c.post("/api/calculator/indexes/reading", json={"index_id": iid, "on_date": "2026-11-01", "value": v}).status_code
                for v in ("NaN", "inf", "-Infinity", 0, -3)]
    ok_r = c.post("/api/calculator/indexes/reading", json={"index_id": iid, "on_date": "2026-11-01", "value": 101.5}, headers=gp_h).json()
    rid = next(x["readings"][0]["id"] for x in ok_r["indexes"] if x["id"] == iid)
    key = next(r["key"] for r in c.post("/api/calculator/whatif", json={}).json()["rows"])
    line = c.get("/api/calculator/breakup", params={"key": key}).json()["lines"][0]["name"]
    bad_bu = [c.post("/api/calculator/breakup", json={"key": key, "lines": {line: v}}).status_code for v in ("nan", "Infinity", -1)]
    rm = c.post("/api/calculator/indexes/reading/remove", json={"id": rid}, headers=gp_h)
    rm2 = c.post("/api/calculator/indexes/reading/remove", json={"id": rid}, headers=gp_h)
    after = next(x for x in c.get("/api/calculator/indexes").json()["indexes"] if x["id"] == iid)
    from foundation import audit as f0_audit
    rrec = [r for r in f0_audit.rows(limit=50, entity="yarn_index_reading")["rows"] if r["action"] == "remove reading"]
    import mcp_calculator
    src = open(mcp_calculator.__file__, encoding="utf8").read()
    check(f"{k} an index reading is a real number above zero and a break-up line a real number, zero or more (NaN, infinity refused: one kept "
          "would break every later page); a reading typed wrong is removed (who edits rates; the assistant's tool too), in the change record "
          "with what it was; the pages still answer", bad_vals == [400] * 5 and bad_bu == [400] * 3 and rm.status_code == 200 and rm2.status_code == 404
          and not after["readings"] and rrec and (rrec[0].get("before") or {}).get("value") == 101.5 and rrec[0]["who"] == "gp@example.com"
          and 'mirrors="POST /api/calculator/indexes/reading/remove"' in src and c.get("/api/calculator/indexes").status_code == 200
          and c.post("/api/calculator/whatif", json={}).status_code == 200, str((bad_vals, bad_bu, rm.status_code, rm2.status_code, rrec[:1]))[:400])
    # GETs write nothing: the desk and the Calculator's pages leave every table's version as it was
    st = __import__("store").get()
    before = {kind: st.version(kind) for kind in ("list", "desk")}
    with st.tx() as cur:
        n0 = cur.one("SELECT COUNT(*) FROM nego_desk_change")[0]
    for path in ("/api/desk", "/api/calculator", "/api/plan", "/api/calculator/conversion", "/api/costs"):
        c.get(path)
    with st.tx() as cur:
        n1 = cur.one("SELECT COUNT(*) FROM nego_desk_change")[0]
    check(f"{k} the pages' GETs (the desk, the Calculator, Plan purchases, Mills, Right cost) write nothing", n0 == n1
          and before == {kind: st.version(kind) for kind in ("list", "desk")}, f"{n0} {n1} {before}")
    # the book read: let go after an upload is kept; kept a minute at most, under a lock, and only a small one
    calculator.open_book(book)
    held_once = calculator._book_memo["sha"] is not None
    calculator.forget_book()
    old = calculator._book_memo.copy()
    calculator.open_book(book)
    calculator._book_memo["at"] -= calculator.BOOK_MEMO_SECONDS + 1
    stale_sha = calculator._book_memo["sha"]
    calculator.open_book(book)            # past a minute: read again (the memo was let go first)
    check(f"{k} a quote sheet is read once and kept a minute at most (under a lock; a book over {calculator.BOOK_MEMO_MB} MB is never kept); "
          "an upload kept lets it go", held_once and old["book"] is None and stale_sha is not None and calculator._book_memo["at"] > 0
          and isinstance(calculator._book_lock, type(__import__("threading").Lock())), str(old)[:200])
    calculator.forget_book()
    # a start-up placing that fails is in the error log and tried again on the next upload or brain run
    from foundation import errors as f0_errors
    keep_m = calculator.migrate
    calculator._placing["pending"] = True
    calculator.migrate = lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("made up for the check: the placing failed"))
    try:
        first = calculator.start_placing("check")
    finally:
        calculator.migrate = keep_m
    logged = [r for r in f0_errors.recent(limit=20)["rows"] if "placing failed" in (r.get("message") or "")]
    again = calculator.start_placing("upload")
    import inspect
    from rules import brain, calculator_routes
    check(f"{k} a start-up placing that fails never stops anything: it is in the error log, and tried again (the next upload, the brain's next run) "
          "until it works", first is False and bool(logged) and again is True and calculator._placing["pending"] is False
          and "start_placing" in inspect.getsource(brain._run) and "start_placing" in inspect.getsource(calculator_routes.at_start)
          and "start_placing" in inspect.getsource(calculator.accept), str(logged[:1])[:300])
    # a Clear's backup keeps the raw values (no ' in front: it is a backup, not a download to open)
    cl = calculator.clear({"upload_id": up.get("upload_id")}, who="gp@example.com")
    bk = calculator.clear_backup_file(cl["backup"]["id"])
    with zipfile.ZipFile(io.BytesIO(bk.data)) as zf:
        raw = "".join(zf.read(n).decode("utf-8-sig") for n in zf.namelist() if n.endswith(".csv"))
    check(f"{k} a Clear's backup keeps every value as it was (a text starting with = has no ' put in front)",
          "=HYPERLINK(" in raw and "'=HYPERLINK(" not in raw, raw[:300])


def quote_terms(cs, c, check):
    """A quote's own terms (Price unit, GST included, Freight included) over the upload's, and the import check before saving."""
    import masters
    from checks import calculator_checks as cc
    k = "Part F2 stage two, a quote's terms and the import check:"
    base = dict(masters.EXAMPLE_ROW, **{"Supplier": cs.made_up.MILLS[0]})
    sheet = [dict(base, **{"Fabric code": "MUF2KG01", "Quoted price (Rs/m)": 700, "Order quantity (m)": 1000, "Price unit": "Rs/kg", "GST included": "Yes"}),
             dict(base, **{"Fabric code": "MUF2M001", "Quoted price (Rs/m)": 150, "Order quantity (m)": 1000, "GST included": "No", "Freight included": "No"}),
             dict(base, **{"Fabric code": "MUF2BAD2", "Quoted price (Rs/m)": "abc"})]
    data = cc._calc_book(sheet)
    ck = c.post("/api/calculator/check", files={"file": ("terms.xlsx", data)}, data={"mill": cs.made_up.MILLS[0]}).json()
    by = {r["code"]: r for r in ck.get("rows", [])}
    check(f"{k} the check before saving says what the file holds (each sheet), marks each row new, update, repeat or error with its should-cost, "
          "and the number to import; nothing is saved", ck.get("holds") and ck["holds"][0]["read"] and by["MUF2KG01"]["mark"] == "new"
          and by["MUF2BAD2"]["mark"] == "error" and by["MUF2KG01"]["should"] is not None and ck["importable"] == 2
          and ck["marks"]["new"] == 2 and ck["marks"]["error"] == 1, str({x: ck.get(x) for x in ("holds", "marks", "importable")}))
    up = c.post("/api/calculator/upload", files={"file": ("terms.xlsx", data)}, data={"mill": cs.made_up.MILLS[0], "sha256": ck["sha256"]}).json()
    d = cs._ready_costs(c, until=lambda d_: any(r.get("upload_id") == up.get("upload_id") for r in d_["rows"]))
    mine = {r["code"]: r for r in d["rows"] if r.get("upload_id") == up.get("upload_id")}
    kg, mm = mine.get("MUF2KG01") or {}, mine.get("MUF2M001") or {}
    kgm = None
    for n in kg.get("calc_notes") or []:
        if "kg/m" in n and "x" in n:
            try:
                kgm = float(n.split(" x ")[1].split(" kg/m")[0])
            except (IndexError, ValueError):
                pass
    check(f"{k} each quote on its own terms over the upload's: Rs/kg put a metre (x the fabric's kg a metre) and GST taken out (/ 1.05); "
          "freight excluded gets the lane's freight added; each said in the row's notes", kgm is not None and abs(kg["price"] - round(700 * kgm / 1.05, 2)) < 0.05
          and any("own terms" in n for n in kg.get("calc_notes") or []) and any("own terms" in n for n in mm.get("calc_notes") or [])
          and abs(mm["price"] - round(150 + (mm.get("freight") or 0), 2)) < 0.011, str({x: kg.get(x) for x in ("price", "calc_notes")})[:500])
    again = c.post("/api/calculator/check", files={"file": ("terms2.xlsx", cc._calc_book([dict(sheet[1], **{"Quoted price (Rs/m)": 151})]))},
                   data={"mill": cs.made_up.MILLS[0]}).json()
    check(f"{k} a code Right cost holds from this mill, quoted again, is marked an update (its latest quote)",
          again["rows"][0]["mark"] == "update", str(again["rows"][0]))
