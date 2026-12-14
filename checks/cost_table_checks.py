"""GP's cost table (14 Dec 2026, FE-Rates-Ratecard brief parts T and M): one check per rule masters.resolve reads the cost
table by, and the mill cards' move onto it (cost_table.card_figures), on the made-up rate master (data/Rate_Master.xlsx).
Each figure is read from the made-up tables, never typed here. Offline, as check_engine.py (which runs it). Run alone:
python checks/cost_table_checks.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, os.path.join(HERE, "fixtures")):
    if p not in sys.path:
        sys.path.insert(0, p)


def run(verbose=True):
    os.environ.pop("DATABASE_URL", None)
    import cost_table as ct
    import masters
    m = masters.load()
    ex = dict(masters.EXAMPLE_ROW)
    cost = lambda **more: masters.cost(dict(ex, **more), m)          # noqa: E731
    inp = lambda **more: cost(**more)["inputs"]                       # noqa: E731
    t = lambda name, key: m[name].set_index(key)                      # noqa: E731
    crimp, dw, wt = t("Warp_Crimp", "Crimp line")["Warp crimp"], t("Dye_Wastage", "Dye type"), t("Weaving_Types", "Weave type")
    ws, pds, fb = m["Warp_Sizing"], t("Piece_Dye_Shades", "Shade"), m["Finishing_Base"]
    yd = t("Yarn_Dyeing", "Shade")["Rs per kg yarn"]
    pd_ = dict(ex, Route="Piece Dyed", **{"Warp yarn dyeing": None, "Weft yarn dyeing": None, "Piece shade": "Dark"})
    pr = dict(ex, Route="Printed", Pattern="Print", **{"Warp yarn dyeing": None, "Weft yarn dyeing": None})
    stretch = dict(pd_, Blend="97% Cotton 3% Elastane", **{"Warp yarn": None, "Weft yarn": None, "Warp count": 40, "Weft count": 40,
                                                          "Warp count system": "English count (Ne)", "Weft count system": "English count (Ne)",
                                                          "Warp yarn kind": "Spun", "Weft yarn kind": "Spun"})
    on = lambda sel: masters.cost(sel, m)["inputs"]                   # noqa: E731
    size = lambda fabric, band, col: float(ws[(ws["Fabric"] == fabric) & (ws["Warp count"] == band)][col].iloc[0])     # noqa: E731
    scour = float(yd[ct.SCOUR])
    gsm = cost()["gsm"]
    band = next(r for _, r in fb.iterrows() if ct.gsm_upper(r["GSM"]) is None or gsm <= ct.gsm_upper(r["GSM"]))
    fin = t("Finishing_Rates", "Finish")
    merc = next((f for f in fin.index if ct.is_merc(f)), None)
    checks = [
        # T1 warp crimp: by the weave's crimp line; Bi-stretch only when warp and weft both carry elastane
        ("Crimp line: Plain is Plain", inp(Weave="Plain")["warp_crimp"], float(crimp[ct.CRIMP_PLAIN])),
        ("Crimp line: a twill is Twill and satin", inp(Weave="Twill-2/1")["warp_crimp"], float(crimp[ct.CRIMP_TWILL])),
        ("Crimp line: Satin (the satin names of the dobby-up-to-8 line) is Twill and satin", inp(Weave="Satin")["warp_crimp"], float(crimp[ct.CRIMP_TWILL])),
        ("Crimp line: Dobby is Dobby", inp()["warp_crimp"], float(crimp[ct.CRIMP_DOBBY])),
        ("Crimp line: Jacquard is Jacquard", inp(Weave="Jacquard")["warp_crimp"], float(crimp[ct.CRIMP_JACQUARD])),
        ("Crimp line: elastane on both sides is Bi-stretch", on(dict(stretch, **{"Stretch side": "Both"}))["warp_crimp"], float(crimp[ct.CRIMP_STRETCH])),
        ("Crimp line: elastane in the weft only keeps the weave's line", on(dict(stretch, **{"Stretch side": "Weft"}))["warp_crimp"], float(crimp[ct.CRIMP_DOBBY])),
        # T2 wastage by route (the dye type)
        ("Wastage: yarn dyed", (inp()["warp_wastage"], inp()["weft_wastage"]),
         (float(dw.loc["Yarn dyed", "Warp wastage"]), float(dw.loc["Yarn dyed", "Weft wastage"]))),
        ("Wastage: piece dyed", on(pd_)["warp_wastage"], float(dw.loc["Piece dyed", "Warp wastage"])),
        ("Wastage: printed", on(pr)["weft_wastage"], float(dw.loc["Printed", "Weft wastage"])),
        # T3 reed width: a blank reed space from Reed_Width (the nearest finished width), a shirting or a bottom
        ("Reed width: a shirting", inp(**{"Reed space (in)": None, "Finished width (in)": 57})["reed_in"],
         float(t("Reed_Width", "Fabric").loc[[ct.NON_STRETCH]].set_index("Finished (in)").loc[57, "Shirting (in)"])),
        ("Reed width: a bottom (the description says chino)", inp(**{"Reed space (in)": None, "Finished width (in)": 57, "Description": "Made-up chino"})["reed_in"],
         float(t("Reed_Width", "Fabric").loc[[ct.NON_STRETCH]].set_index("Finished (in)").loc[57, "Bottom (in)"])),
        ("Reed width: a typed reed space wins", inp(**{"Reed space (in)": 70})["reed_in"], 70.0),
        # T4 weaving by weave type x Greige / YD stripe / YD checks
        ("Weaving: piece dyed Plain on Greige", on(dict(pd_, Weave="Plain"))["weaving_rate"], float(wt.loc[ct.PLAIN, ct.GREIGE])),
        ("Weaving: yarn dyed Plain, a stripe pattern, on YD stripe", inp(Weave="Plain", Pattern="Stripe")["weaving_rate"], float(wt.loc[ct.PLAIN, ct.YD_STRIPE])),
        ("Weaving: yarn dyed, YDS in the description, on YD stripe", inp(Weave="Plain", Pattern="Solid", Description="Made-up YDS shirt")["weaving_rate"],
         float(wt.loc[ct.PLAIN, ct.YD_STRIPE])),
        ("Weaving: yarn dyed Dobby checks on YD checks", inp()["weaving_rate"], float(wt.loc[ct.SATIN, ct.YD_CHECKS])),
        ("Weaving: a typed override still wins", inp(**{"Weaving rate override (Rs/pick)": 0.5})["weaving_rate"], 0.5),
        # T5 warping and sizing: the band by the single count, the column by the ply
        ("Sizing: yarn dyed 40s, above 30s, single ply", inp()["sizing_rate"], size(ct.YD_FABRIC, ct.ABOVE_30, ct.SINGLE_PLY)),
        ("Sizing: yarn dyed 30s, up to 30s", inp(**{"Warp yarn": "Cotton 30S", "Weft yarn": "Cotton 30S"})["sizing_rate"], size(ct.YD_FABRIC, ct.UP_TO_30, ct.SINGLE_PLY)),
        ("Sizing: 2/100 is single 100s, above 30s, on 2 ply", inp(**{"Warp yarn": "Cotton 2/100", "Weft yarn": "Cotton 2/100"})["sizing_rate"],
         size(ct.YD_FABRIC, ct.ABOVE_30, ct.TWO_PLY)),
        ("Sizing: piece dyed on Greige", on(pd_)["sizing_rate"], size(ct.GREIGE_FABRIC, ct.ABOVE_30, ct.SINGLE_PLY)),
        # T7 yarn dyeing with the dyed share (Q4): the dyed part the shade's rate, the rest scouring / bleaching
        ("Yarn dyeing: 100% dyed by default", inp()["warp_dye"], float(yd["Medium"])),
        ("Yarn dyeing: Warp dyed 50% is half the shade, half scouring", inp(**{"Warp dyed %": 50})["warp_dye"], 0.5 * float(yd["Medium"]) + 0.5 * scour),
        ("Yarn dyeing: Weft dyed 0% takes no dyeing", inp(**{"Weft dyed %": 0})["weft_dye"], 0.0),
        ("Yarn dyeing: a stripe's weft is 0% by default", inp(Pattern="Stripe")["weft_dye"], 0.0),
        ("Yarn dyeing: a share above 100 is refused", _refused(lambda: cost(**{"Warp dyed %": 120})), True),
        # T9, T10 piece dyeing by shade x the fibres' process
        ("Piece dyeing: cotton Dark on Single", on(pd_)["piece_dye_rate"], float(pds.loc["Dark", "Single"])),
        ("Piece dyeing: cotton elastane on Heat set + dye", on(stretch)["piece_dye_rate"], float(pds.loc["Dark", "Heat set + dye"])),
        ("Bleached: Scouring / bleaching on Single", on(dict(pd_, Route="RFD / Bleached", **{"Piece shade": None}))["piece_dye_rate"],
         float(pds.loc[ct.SCOUR, "Single"])),
        # T8 printing: the ground's dyeing plus the print a metre
        ("Printing: a white ground is scouring / bleaching", on(pr)["piece_dye_rate"], float(pds.loc[ct.SCOUR, "Single"])),
        ("Printing: a dyed ground takes the piece shade", on(dict(pr, **{"Print ground": "Dyed", "Piece shade": "Light"}))["piece_dye_rate"], float(pds.loc["Light", "Single"])),
        ("Printing: Discharge a metre", on(dict(pr, **{"Print method": "Discharge"}))["print_per_m"],
         float(t("Print_Methods", "Print method").loc["Discharge", "Rs per metre"])),
        ("Printing: no print over yarn dyed unless chosen", inp()["print_per_m"], 0.0),
        # T11 finishing: the GSM band, mercerised or not, plus the finish's top-up
        ("Finishing: the GSM band without merc.", inp()["finishing_rate"], float(band[ct.WITHOUT_MERC]) + float(fin.loc["Normal", ct.TOP_UP])),
        ("Finishing: a mercerised finish takes With merc. plus its top-up", inp(Finish=merc)["finishing_rate"] if merc else 0.0,
         float(band[ct.WITH_MERC]) + float(fin.loc[merc, ct.TOP_UP]) if merc else 0.0),
        ("Finishing: the Rs a metre upcharge stays", inp(Finish="F- ETI Easy to Iron")["finish_upcharge_per_m"], float(fin.loc["F- ETI Easy to Iron", ct.FIN_UP])),
        # T6 corduroy: weaves on the satin line; pile cutting blank is 0 and a placeholder (D5)
        ("Corduroy: weaves on the satin / dobby up to 8 line", on(dict(pd_, Weave="Corduroy"))["weaving_rate"], float(wt.loc[ct.SATIN, ct.GREIGE])),
        ("Corduroy: pile cutting blank is 0", on(dict(pd_, Weave="Corduroy"))["dobby_shaft_per_m"], 0.0),
        ("Corduroy: pile cutting blank is a placeholder", "Corduroy pile cutting" in masters.cost(dict(pd_, Weave="Corduroy"), m)["placeholders"], True),
        # Q2 dobby above 8 shafts by the shafts chosen; shafts refused on another type
        ("Dobby 9 to 12 shafts weaves at Dobby above 8 shafts", inp(**{"Dobby shafts": "9 to 12"})["weaving_rate"], float(wt.loc[ct.DOBBY9, ct.YD_CHECKS])),
        ("Dobby up to 8 shafts stays on its line", inp(**{"Dobby shafts": "Up to 8"})["weaving_rate"], float(wt.loc[ct.SATIN, ct.YD_CHECKS])),
        ("A satin with 9 to 12 shafts keeps the satin / dobby up to 8 line (only a dobby moves up), and the working says so",
         (inp(Weave="Satin", **{"Dobby shafts": "9 to 12"})["weaving_rate"],
          float("keeps this line" in _weaving_words(cost(Weave="Satin", **{"Dobby shafts": "9 to 12"})))),
         (float(wt.loc[ct.SATIN, ct.YD_CHECKS]), 1.0)),
        ("Dobby shafts on a twill is refused", _refused(lambda: cost(Weave="Twill-2/1", **{"Dobby shafts": "9 to 12"})), True),
        # an old shade word (a costing saved before the cost table) costs exactly as its new name (cold review, 14 Dec 2026)
        ("Old shade words: Heavy dark costs as Extra dark, Bleaching as Scouring / bleaching",
         (cost(**{"Warp yarn dyeing": "Heavy dark", "Weft yarn dyeing": "Bleaching"})["total_per_m"],),
         (cost(**{"Warp yarn dyeing": "Extra dark", "Weft yarn dyeing": ct.SCOUR})["total_per_m"],)),
        # T11 print methods: Normal 12, Pigment 12, Reactive 18, Discharge 22, Digital 55 (the brief's figures), Rotary kept
        ("Print methods: the brief's figures, Digital 55, Rotary kept", _prints(ct, m), True),
        # Q3 Double cloth weaving is a placeholder (amber)
        ("Double cloth weaving is a placeholder", "Weaving" in masters.cost(dict(pd_, Weave="Double Weave"), m)["placeholders"], True),
        # the weave types: grouping.weave_group gives the seven types, the Weaves table first
        ("Weave types: a spelling by the rules, and by the Weaves table", _types(), True),
    ]
    checks += _card_move(ct)
    ok = True
    for name, got, want in checks:
        good = got is want if isinstance(want, bool) else _same(got, want)
        ok &= good
        if verbose:
            print(f"  {name}: {got if isinstance(got, (bool, tuple)) else round(got, 4)}  {'OK' if good else 'MISMATCH'}")
    if verbose:
        print("Cost table rules", "OK" if ok else "MISMATCH")
    return ok


def _same(a, b):
    if isinstance(a, tuple):
        return len(a) == len(b) and all(abs(x - y) < 1e-9 for x, y in zip(a, b))
    return abs(float(a) - float(b)) < 1e-9


def _refused(fn):
    try:
        fn()
    except (ValueError, KeyError):
        return True
    return False


def _weaving_words(res):
    return next(str(u["Choice"]) for u in res["rates_used"] if u["Item"] == "Weaving")


def _prints(ct, m):
    import rate_card
    want = {"Normal": 12.0, "Pigment": 12.0, "Reactive": 18.0, "Discharge": 22.0, "Digital": 55.0}
    ok = True
    for pm in (m["Print_Methods"], ct._print_methods(rate_card.print_methods())):        # the shipped table, and the move itself
        got = dict(zip(pm["Print method"].astype(str), pm["Rs per metre"].astype(float)))
        ok &= all(got.get(k) == v for k, v in want.items()) and "Rotary" in got and "Not selected" not in got
    return bool(ok)


def _types():
    import cost_table as ct
    import grouping
    return (grouping.weave_group("Plain") == ct.PLAIN and grouping.weave_group("2/1 twill") == ct.OXFORD
            and grouping.weave_group("Made-up weave", {"made-up weave": ct.JACQUARD}) == ct.JACQUARD
            and grouping.weave_group("Corduroy") == ct.CORDUROY)


def _card_move(ct):
    """M9: a made-up mill card holding figures on the old tables: the rows that keep their key carried (the renamed shades under
    their new names), the rest dropped and listed with the reason."""
    k = lambda *v: json.dumps(list(v))          # noqa: E731
    fig = lambda **v: {"values": v, "basis": "Made-up mill card"}          # noqa: E731
    card = {"Weaving_Rates": {k("Plain", "Any"): fig(**{"Rs per pick": 0.2})},
            "Yarn_Dyeing": {k("Bleaching"): fig(**{"Rs per kg yarn": 70}), k("Medium"): fig(**{"Rs per kg yarn": 150})},
            "Class_Defaults": {k("Default", "Any"): fig(**{"Warp crimp": 0.06, "Overhead": 0.05})},
            "Finishing_Rates": {k("Normal"): fig(**{"Rs per kg greige (yarn dyed)": 40, ct.FIN_UP: 2})},
            "Dobby_Charges": {k("Dobby shafts", "9 to 12"): fig(**{"Rs per metre": 7}), k("Top beam", "Yes"): fig(**{"Rs per metre": 11})},
            "Print_Methods": {k("Not selected"): fig(**{"Rs per metre": 1}), k("Rotary"): fig(**{"Rs per metre": 15})}}
    new, carried, dropped = ct.card_figures(card)
    want_new = {"Yarn_Dyeing": {k(ct.SCOUR): fig(**{"Rs per kg yarn": 70}), k("Medium"): fig(**{"Rs per kg yarn": 150})},
                "Class_Defaults": {k("Default", "Any"): fig(Overhead=0.05)},
                "Finishing_Rates": {k("Normal"): fig(**{ct.FIN_UP: 2})},
                "Dobby_Charges": {k("Top beam", "Yes"): fig(**{"Rs per metre": 11})},
                "Print_Methods": {k("Rotary"): fig(**{"Rs per metre": 15})}}
    gone = sorted((d["table"], d["row"], d["column"]) for d in dropped)
    want_gone = sorted([("Weaving_Rates", "Plain / Any", "Rs per pick"), ("Class_Defaults", "Default / Any", "Warp crimp"),
                        ("Finishing_Rates", "Normal", "Rs per kg greige (yarn dyed)"), ("Dobby_Charges", "Dobby shafts / 9 to 12", "Rs per metre"),
                        ("Print_Methods", "Not selected", "Rs per metre")])
    again = ct.card_figures(new)
    return [("Mill card move: the figures whose rows keep their key carried, the renamed shade under its new name", _plain(new) == _plain(want_new), True),
            ("Mill card move: each figure on a replaced table or column dropped and listed with its reason",
             gone == want_gone and all(d["why"] for d in dropped) and len(carried) == 6, True),
            ("Mill card move: done once (a moved card has nothing to move)", not ct.needs_card_move(new) and not again[2] and ct.needs_card_move(card), True),
            ("Mill card move: only what is moved counts (a row with no figures, a key 54.0 for 54, nothing to move)",
             not ct.needs_card_move({"Yarn_Dyeing": {k("Heavy dark"): {"values": {}, "basis": "x"}},
                                     "Reed_Width": {k("Non-stretch", 54.0): fig(**{"Shirting (in)": 64})},
                                     "Weaving_Rates": {k("Plain", "Any"): {"values": {}}}})
             and ct.needs_card_move({"Yarn_Dyeing": {k("Heavy dark"): fig(**{"Rs per kg yarn": 240})}}), True)]


def _plain(d):
    return json.loads(json.dumps(d, sort_keys=True))


if __name__ == "__main__":
    raise SystemExit(0 if run() else 1)
