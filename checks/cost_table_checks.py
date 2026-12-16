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
        # GP, 15 Dec 2026 (Q7): only the Pattern decides a stripe; "YDS" in a description is a remark asking back
        ("Weaving: yarn dyed, YDS in the description but a Solid pattern, on YD checks", inp(Weave="Plain", Pattern="Solid", Description="Made-up YDS shirt")["weaving_rate"],
         float(wt.loc[ct.PLAIN, ct.YD_CHECKS])),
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
    checks += _yarn_lines(ct, m, cost, size)
    checks += _remarks_and_stages(ct, m, cost)
    checks += _shade_per_yarn(ct, m, cost)
    checks += _fibre_dye_add(ct, m, stretch, pds, yd)
    checks += _card_move(ct)
    checks += _class_moves(ct, m, cost)
    checks += _review_fixes(ct, m, cost)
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
        return len(a) == len(b) and all(abs(x - y) < 1e-9 if isinstance(x, (int, float)) and isinstance(y, (int, float)) else x == y
                                        for x, y in zip(a, b))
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


def true_split(m, sel, side, picks, ends=None):
    """A true per-line split (D-10, 15 Dec 2026), worked out apart from masters.resolve's lines: each yarn of the side costed as a
    single-yarn costing of its own (the side's yarn swapped for it), its yarn, yarn dyeing and (warp) sizing lines taken at its
    share of the ends or picks; the other side and the weaving common; finishing banded on the combined GSM; then GP's three
    wastage stages, overhead and margin (no upcharges in these cases). picks: [(yarn key, share)]."""
    import cost_table as ct
    import masters
    singles = [(masters.cost(dict(sel, **{f"{side} yarn": key}), m), sh) for key, sh in picks]
    r0, _ = singles[0]
    i0 = r0["inputs"]
    other = "weft" if side == "Warp" else "warp"
    s_ = side.lower()
    own = sum(sh * r[f"{s_}_kg"] * (r["inputs"][f"{s_}_rate"] + r["inputs"][f"{s_}_dye"] + (r["inputs"]["sizing_rate"] if s_ == "warp" else 0))
              for r, sh in singles)
    kg_side = sum(sh * r[f"{s_}_kg"] for r, sh in singles)
    rest = r0[f"{other}_kg"] * (i0[f"{other}_rate"] + i0[f"{other}_dye"] + (i0["sizing_rate"] if other == "warp" else 0))
    woven = own + rest + i0["ppi"] * i0["weaving_rate"]
    gsm = sum(sh * r["gsm"] for r, sh in singles)
    fb = m["Finishing_Base"]
    bands = sorted(((ct.gsm_upper(g), i) for i, g in enumerate(fb["GSM"])), key=lambda x: (x[0] is None, x[0] or 0))
    pos = next((i for up, i in bands if up is None or gsm <= up), bands[-1][1])
    fin = float(fb.iloc[pos][ct.WITHOUT_MERC])
    dnf = (kg_side + r0[f"{other}_kg"]) * (fin + i0["piece_dye_rate"])
    base = woven + dnf
    ww = woven * i0["process_wastage"]
    fp = i0["final_wastage"]
    final = (woven + ww + dnf) * fp / (1 - fp)
    oh = i0["overhead"] * ((base + ww + final) if i0["overhead_on"] == "Base + wastage" else base)
    return (base + ww + final + oh) * (1 + i0["margin"]), gsm, [r["total_per_m"] for r, _ in singles]


def _yarn_lines(ct, m, cost, size):
    """GP, 15 Dec 2026 ("Several yarns on a side"; replaces the 14 Dec "largest share sets the sizing" rule): each yarn its share of
    the ends (warp) or picks (weft), its own row, price, dyeing and sizing band; the costing is a true per-line split (D-10);
    blank or one yarn is today's."""
    import masters
    mix = lambda text, **more: cost(**{ct.WARP_MIX: text}, **more)          # noqa: E731
    base, two = cost(), mix("30C 50% + 70/2 50%")
    words = [str(u["Choice"]) for u in two["rates_used"] if u["Item"] == "Sizing"]
    lines = {ln["name"]: ln["amount"] for b in two["buckets"] for ln in b["lines"]}
    # the D-10 cases: the made-up master, Qlty-1 (yarn dyed dobby) and a piece dyed plain whose two warp yarns straddle a GSM band
    q = dict(masters.EXAMPLE_ROW)
    q.pop("Warp yarn dyeing")
    q.pop("Weft yarn dyeing")
    pd_plain = {"Route": "Piece Dyed", "Weave": "Plain", "Pattern": "Solid", "Finish": "Normal", "Warp yarn": "Cotton 12S", "Weft yarn": "Cotton 30S",
                "EPI": 72, "PPI": 60, "Finished width (in)": 58, "Piece shade": "Medium"}
    got = lambda sel, field, text: masters.cost(dict(sel, **{field: text}), m)["total_per_m"]      # noqa: E731
    t5050, _, s5050 = true_split(m, q, "Warp", [("Cotton 40S", .5), ("Cotton 2/80", .5)])
    t6535, _, _ = true_split(m, q, "Warp", [("Cotton 40S", .65), ("Cotton 30S", .35)])
    tband, gband, sband = true_split(m, pd_plain, "Warp", [("Cotton 12S", .5), ("Cotton 60S", .5)])
    tweft, _, _ = true_split(m, q, "Weft", [("Cotton 40S", .7), ("Cotton 30S", .3)])
    return [("Yarn lines: 30C 50% + 70/2 50% on a 40s warp: each yarn its own sizing band (30s up to 30s single ply, 70/2 above 30s "
             "2 ply), kg-weighted", two["inputs"]["sizing_rate"],
             (0.5 / 30 * size(ct.YD_FABRIC, ct.UP_TO_30, ct.SINGLE_PLY) + 0.5 / 35 * size(ct.YD_FABRIC, ct.ABOVE_30, ct.TWO_PLY)) / (0.5 / 30 + 0.5 / 35)),
            ("Yarn lines: the working names each yarn's sizing band", any(w.startswith("Cotton 30S: ") for w in words)
             and any("2 ply" in w and "single Ne 70" in w for w in words), True),
            ("Yarn lines: each yarn its own cost lines (Warp yarn: Cotton 30S, Warp yarn dyeing: ..., Sizing: ...), and they add to the side",
             all(n in lines for n in ("Warp yarn: Cotton 30S", "Warp yarn dyeing: Cotton 30S", "Sizing: Cotton 30S"))
             and abs(sum(v for n, v in lines.items() if n.startswith("Warp yarn: ")) - two["warp_kg"] * two["inputs"]["warp_rate"]) < 1e-9, True),
            ("Yarn lines: the flat warp rate is the lines' kg-weighted rate, the flat count their equivalent count (1 / sum of share / Ne)",
             (round(two["inputs"]["warp_ne"], 9), round(two["inputs"]["warp_rate"], 9)),
             (round(1 / (0.5 / 30 + 0.5 / 35), 9), round(sum(x["kg"] * x["rate"] for x in two["warp_lines"]) / two["warp_kg"], 9))),
            ("Yarn lines: blank and one yarn cost exactly as before the lines", (mix(None)["total_per_m"], mix("")["total_per_m"], mix("40s")["total_per_m"]),
             (base["total_per_m"],) * 3),
            ("D-10: a 50/50 warp of 40s and 2/80 is the true per-line split (and here, one GSM band, the mean of the two singles)",
             (round(got(q, ct.WARP_MIX, "40s 50% + 2/80 50%"), 6), round(t5050, 6)), (round(t5050, 6), round(sum(s5050) / 2, 6))),
            ("D-10: a 65/35 warp of 40s and 30s is the true per-line split", round(got(q, ct.WARP_MIX, "40s 65% + 30s 35%"), 6), round(t6535, 6)),
            (f"D-10: 12s and 60s 50/50 straddle a finishing band (combined GSM {gband:.0f}): the true split, not the mean of the singles",
             (round(got(pd_plain, ct.WARP_MIX, "12s 50% + 60s 50%"), 6), abs(tband - sum(sband) / 2) > 0.1), (round(tband, 6), True)),
            ("A weft mix: 40s 70% + 30s 30% of the picks is the true per-line split", round(got(q, ct.WEFT_MIX, "40s 70% + 30s 30%"), 6), round(tweft, 6)),
            ("Yarn lines: a bad mix is refused with the field named (no share, shares not 100, a yarn that does not read)",
             all(_refused_naming(lambda t=t: mix(t), ct.WARP_MIX) for t in ("30s + 2/70", "30s 60% + 40s 60%", "abc 50% + 30s 50%", "40+2/80 (98/2/1)"))
             and _refused_naming(lambda: cost(**{ct.WEFT_MIX: "30s + 40s"}), ct.WEFT_MIX), True)]


def _shade_per_yarn(ct, m, cost):
    """GP, 15 Dec 2026: each yarn its own shade, in place of the side's dyed %: a yarn that names a shade is dyed in it on its own
    kg; one that names none takes the side's shade and dyed %; nothing named costs as before."""
    import json
    ydt = m["Yarn_Dyeing"].set_index("Shade")["Rs per kg yarn"]
    mix = lambda text, **more: cost(**{ct.WARP_MIX: text}, **more)          # noqa: E731
    plain = mix("40s 50% + 2/80 50%")
    both = mix("40s 50% Dark + 2/80 50% Undyed")
    one = mix("40s 50% Dark + 2/80 50%")
    lines = mix(None, **{"Warp yarn lines": json.dumps([{"text": "40s", "ne": 40, "share": .5, "shade": "Dark"},
                                                        {"text": "2/80", "ne": 40, "ply": 2, "share": .5, "shade": "Undyed"}])})
    dye = lambda r: tuple(round(x["dye"], 6) for x in r["inputs"]["warp_lines"])          # noqa: E731
    typed = mix("40s 50% Dark + 2/80 50% Light", **{"Warp dyed %": 30})
    stripe = mix("40s 50% Dark + 2/80 50% Undyed", Pattern="Stripe")
    single = mix("40s Dark")
    lower = mix(None, **{"Warp yarn lines": json.dumps([{"ne": 40, "share": .5, "shade": "heavy dark"}, {"ne": 40, "share": .5, "shade": "undyed"}])})
    return [("Shade per yarn: '40s 50% Dark + 2/80 50% Undyed' dyes the 40s Dark and the 2/80 not, each on its own kg",
             dye(both), (float(ydt["Dark"]), 0.0)),
            ("Shade per yarn: a yarn that names none takes the side's shade (Medium); nothing named costs as before",
             (dye(one), dye(plain)), ((float(ydt["Dark"]), float(ydt["Medium"])), (float(ydt["Medium"]),) * 2)),
            ("Shade per yarn: the yarn lines' 'shade' costs exactly as the mix text's", round(lines["total_per_m"], 6), round(both["total_per_m"], 6)),
            ("Shade per yarn: an old word reads as its new name; a shade not on the list is refused",
             (dye(mix("40s 50% Heavy dark + 2/80 50%"))[0], _refused_naming(lambda: mix(None, **{"Warp yarn lines": json.dumps(
                 [{"ne": 40, "share": .5, "shade": "Purple"}, {"ne": 40, "share": .5}])}), "Warp yarn lines")),
             (float(ydt["Extra dark"]), True)),
            ("Shade per yarn: a typed dyed % is not used when every yarn names its shade, and the remark says so",
             (dye(typed), any("dyed % 30 is not used" in x["text"] for x in typed["remarks"])),
             ((float(ydt["Dark"]), float(ydt["Light"])), True)),
            ("Shade per yarn: one yarn that names its shade is dyed in it; a yarn line's shade reads in any case, old words as new",
             (round(single["inputs"]["warp_dye"], 6), dye(lower)), (float(ydt["Dark"]), (float(ydt["Extra dark"]), 0.0))),
            ("Shade per yarn: a mill sheet's mix reads no shade words", (ct.read_warp_mix("30s 50% Dark + 2/80 50%")[0]["shade"], ct.read_warp_mix("30s 50% Dark + 2/80 50%")[0]["yarn"]), (None, "30s  Dark")),
            ("Shade per yarn: a stripe whose warp yarns name their shades assumes only the weft undyed",
             tuple(x["text"] for x in stripe["remarks"] if "stripe" in x["text"]), ("Assumed the weft not dyed: a stripe",))]


def _remarks_and_stages(ct, m, cost):
    """GP, 15 Dec 2026: the Remarks (Q1, Q6, Q7, Q8, Q9, the reverse check), the stripe's weft toggle, and the three wastage stages."""
    import masters
    rk = lambda r: [x["text"] for x in r["remarks"]]          # noqa: E731
    stripe = cost(Pattern="Stripe")
    stripe_dyed = cost(Pattern="Stripe", **{"Weft (yarn dyed)": "Dyed"})
    check = cost()
    yds = cost(Pattern="Solid", Description="Made-up YDS shirt")
    pd_ = dict(masters.EXAMPLE_ROW, Route="Piece Dyed", Weave="Plain", Pattern="Solid", **{"Warp yarn dyeing": None, "Weft yarn dyeing": None})
    pdr = masters.cost(pd_, m)
    fw = m[ct.FINAL_SHEET].set_index("Process")["Final process wastage"]
    i = pdr["inputs"]
    woven = sum(ln["amount"] for b in pdr["buckets"] if b["name"] in ("Yarn", "Yarn dyeing", "Sizing and weaving") for ln in b["lines"])
    dnf = pdr["base"] - woven
    want_w = woven * i["process_wastage"] + (woven * (1 + i["process_wastage"]) + dnf) * (1 / (1 - i["final_wastage"]) - 1)
    weight = dict(pd_, **{"GSM on the spec sheet": round(pdr["gsm"], 3), "Cost on weight": "Yes"})      # as Create cost marks it
    weight.pop("EPI")
    weight.pop("PPI")
    wr = masters.cost(weight, m)
    linen = masters.cost(dict(pd_, **{"Warp yarn": "Linen 60 Lea", "Weft yarn": "Linen 60 Lea"}), m)
    rev = masters.cost(dict(pd_, Blend="50% Cotton 50% Linen", **{"Weft yarn mix": "60 lea 50% + 40s 50%", "Weft yarn": "Linen 60 Lea"}), m)
    return [("Q1: a yarn dyed check with no dyed % is costed 100% dyed and says so", "Assumed 100% dyed" in rk(check)
             and next(x for x in check["remarks"] if x["text"] == "Assumed 100% dyed")["link"] == "dyed_breakup", True),
            ("Q6: a stripe dyes the warp only by default, on the stripe weaving rate, and says so", (stripe["inputs"]["weft_dye"],
             stripe["inputs"]["weaving_rate"], any(t.startswith("Assumed warp yarn dyed (Medium)") for t in rk(stripe))),
             (0.0, stripe["inputs"]["weaving_rate"], True)),
            ("Q6: an explicit Dyed weft on a stripe dyes the weft, the weaving stays the stripe's", (stripe_dyed["inputs"]["weft_dye"] > 0,
             stripe_dyed["inputs"]["weaving_rate"]), (True, stripe["inputs"]["weaving_rate"])),
            ("Q7: only the Pattern decides a stripe; a description saying YDS is a remark that asks back",
             (yds["inputs"]["weaving_rate"] == check["inputs"]["weaving_rate"] or yds["inputs"]["weaving_rate"] != stripe["inputs"]["weaving_rate"],
              any("Pattern decides" in t and "ask back" in t for t in rk(yds))), (True, True)),
            ("Wastage stages: the final process wastage by route (Dyeing 8%, Printing 10%, RFD and bleached 6%, yarn dyed none), GP's figures",
             (fw["Dyeing"], fw["Printing"], fw["RFD and bleached"], fw["Yarn dyed"], check["inputs"]["final_wastage"], i["final_wastage"]),
             (0.08, 0.10, 0.06, 0.0, 0.0, 0.08)),
            ("Wastage stages: weaving wastage on the woven cloth, then cost / (1 - 8%) on everything before it (piece dyed plain)",
             round(pdr["process_wastage"], 9), round(want_w, 9)),
            ("Q9: GSM and width with no EPI or PPI: costed on weight, marked, the same GSM",
             (wr["costed_on_weight"], round(wr["gsm"], 3), any(t.startswith("Costed on weight") for t in rk(wr))), (True, round(pdr["gsm"], 3), True)),
            ("Q8: a linen yarn sets linen content: its fibre factors (4 points more wastage) and a remark",
             (round(linen["inputs"]["warp_wastage"] - pdr["inputs"]["warp_wastage"], 9), any("Linen" in t for t in rk(linen))), (0.04, True)),
            ("Reverse check: the yarns' weights against the stated blend, said in a remark linked to the count ratio",
             any(("check the ratio" in x["text"] or "agrees" in x["text"]) and x["link"] == "count_ratio" for x in rev["remarks"]), True)]


def _fibre_dye_add(ct, m, stretch, pds, yd):
    """GP, 14 Dec 2026 ("Drop the fibre dyeing add where Double or Heat set applies"): a blend's Fibre dyeing add only where the
    dyeing process is Single (and on yarn dyeing, which uses no process column); the working says why it is not added."""
    import blends
    fac = blends.factors(m)
    blend = lambda b: dict(stretch, Blend=b, **{"Stretch side": None})          # noqa: E731
    pv = masters_cost(m, blend("65% Polyester 35% Viscose"))
    poly = masters_cost(m, blend("100% Polyester"))
    cl = masters_cost(m, blend("55% Cotton 45% Linen"))
    ydpv = masters_cost(m, dict(blend("65% Polyester 35% Viscose"), Route="Yarn Dyed", **{"Warp yarn dyeing": "Medium", "Weft yarn dyeing": "Medium", "Piece shade": None}))
    add = lambda r: next((u for u in r["rates_used"] if u["Item"] == "Fibre dyeing add"), None)          # noqa: E731
    linen = 0.45 * float(fac["Linen"]["Dyeing add Rs/kg"])
    return [("Fibre dyeing add: polyester viscose on Double takes none (the Double column only)", pv["inputs"]["piece_dye_rate"], float(pds.loc["Dark", "Double"])),
            ("Fibre dyeing add: 100% polyester on Heat set + dye takes none", poly["inputs"]["piece_dye_rate"], float(pds.loc["Dark", "Heat set + dye"])),
            ("Fibre dyeing add: the working says it is not added, and why", "not added, the Double dyeing column" in str(add(pv)["Choice"])
             and add(pv)["Value"] == 0 and not str(add(pv)["Basis"]).startswith("Placeholder"), True),
            ("Fibre dyeing add: cotton linen on Single keeps it", cl["inputs"]["piece_dye_rate"], float(pds.loc["Dark", "Single"]) + linen),
            ("Fibre dyeing add: yarn dyed polyester viscose keeps it on the yarn dyeing (no process column)",
             ydpv["inputs"]["warp_dye"], float(yd["Medium"]) + 0.65 * float(fac["Polyester"]["Dyeing add Rs/kg"]))]


def masters_cost(m, sel):
    import masters
    return masters.cost(sel, m)


def _refused_naming(fn, field):
    try:
        fn()
    except ValueError as e:
        return field in str(e)
    return False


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


def _class_moves(ct, m, cost):
    """GP, 14 Dec 2026 ("Move today's rows to new types"): Class_Defaults' rows on the weave types, same figures; a made-up old
    table moved (Dobby/Matt to both lines, a clash keeps the first), once; a costing reads its type's row; a card's rows too."""
    import pandas as pd
    cols = ["Weave group", "Route", "Process wastage", "Overhead", "Margin", "Basis"]
    old = pd.DataFrame([("Plain", "Yarn Dyed", .07, .05, .07, "A"), ("Twill", "Yarn Dyed", .03, .06, .07, "B"),
                        ("Dobby/Matt", "Yarn Dyed", .065, .06, .07, "C"), ("Oxford", "Yarn Dyed", .01, .01, .01, "D"),
                        ("Corduroy", "Yarn Dyed", .03, .05, .07, "E"), ("Default", "Any", .03, .03, .07, "Placeholder")], columns=cols)
    new, moves, clashes = ct.class_defaults(old)
    rows = {(r["Weave group"], r["Route"]): (r["Process wastage"], r["Overhead"], r["Margin"], r["Basis"]) for _, r in new.iterrows()}
    want = {(ct.PLAIN, "Yarn Dyed"): (.07, .05, .07, "A"), (ct.OXFORD, "Yarn Dyed"): (.03, .06, .07, "B"),
            (ct.SATIN, "Yarn Dyed"): (.065, .06, .07, "C"), (ct.DOBBY9, "Yarn Dyed"): (.065, .06, .07, "C"),
            (ct.CORDUROY, "Yarn Dyed"): (.03, .05, .07, "E"), ("Default", "Any"): (.03, .03, .07, "Placeholder")}
    again = ct.class_defaults(new)
    cd = m["Class_Defaults"]
    at = lambda g, r="Yarn Dyed": cd[(cd["Weave group"] == g) & (cd["Route"] == r)].iloc[0]          # noqa: E731
    q1 = cost()["inputs"]
    d9 = cost(**{"Dobby shafts": ct.SHAFTS[1]})["inputs"]
    tw = cost(Weave="Twill-2/1")["inputs"]
    k = lambda *v: json.dumps(list(v))          # noqa: E731
    fig = lambda **v: {"values": v, "basis": "Made-up mill card"}          # noqa: E731
    card = {"Class_Defaults": {k("Dobby/Matt", "Yarn Dyed"): fig(Overhead=0.08), k("Twill", "Yarn Dyed"): fig(Margin=0.09),
                               k(ct.OXFORD, "Yarn Dyed"): fig(Margin=0.1)}}
    moved = []
    cnew, carried, dropped = ct.card_figures(card, moved)
    want_card = {"Class_Defaults": {k(ct.SATIN, "Yarn Dyed"): fig(Overhead=0.08), k(ct.DOBBY9, "Yarn Dyed"): fig(Overhead=0.08),
                                    k(ct.OXFORD, "Yarn Dyed"): fig(Margin=0.09)}}
    return [("Class_Defaults move: each old group's row on its weave type with the same figures and Basis (Dobby/Matt on both dobby "
             "lines, Default / Any kept); two rows on one key keep the first and list the clash",
             rows == want and len(new) == 6 and [c["from"][0] for c in clashes] == ["Oxford"] and len(moves) == 3, True),
            ("Class_Defaults move: done once (a table on the types moves nothing)", not again[1] and not again[2] and len(again[0]) == len(new), True),
            ("Class_Defaults move: the made-up master's rows are on the weave types (no old group left)",
             not set(cd["Weave group"]) & (set(ct.CLASS_TYPES) - set(ct.TYPES)) and len(cd[cd["Weave group"] == ct.DOBBY9]) == 1, True),
            ("Class_Defaults move: Qlty-1 (a dobby) reads its own row, not Default; 9 to 12 shafts reads Dobby above 8; a twill its line",
             (q1["overhead"], q1["margin"], q1["process_wastage"]) == (float(at(ct.SATIN)["Overhead"]), float(at(ct.SATIN)["Margin"]),
                                                                    float(at(ct.SATIN)["Process wastage"]))
             and d9["overhead"] == float(at(ct.DOBBY9)["Overhead"]) and tw["process_wastage"] == float(at(ct.OXFORD)["Process wastage"]), True),
            ("Class_Defaults move on a mill card: the rows re-keyed (Dobby/Matt's to both lines), a clash keeps the first and drops the "
             "other with why; listed for cost_table_moves; done once",
             _plain(cnew) == _plain(want_card) and len(dropped) == 1 and "another row" in dropped[0]["why"]
             and [mv["row"] for mv in moved] == ["Dobby/Matt / Yarn Dyed", "Twill / Yarn Dyed", f"{ct.OXFORD} / Yarn Dyed"]
             and moved[0]["to"] == [f"{ct.SATIN} / Yarn Dyed", f"{ct.DOBBY9} / Yarn Dyed"] and moved[2]["to"] == []
             and moved[2]["clash"] == [f"{ct.OXFORD} / Yarn Dyed"]
             and ct.needs_card_move(card) and not ct.needs_card_move(cnew), True)]


def _review_fixes(ct, m, cost):
    """Track 3's cold review (15 Dec 2026), made-up figures only: a mill's process wastage is its final process wastage; yarn lines
    found by their prefix; dyeing and finishing carry no weaving wastage; every warp line's sizing band; a moved flat count and a
    large fall in a flat rate keep the lines whole and never negative; cost on weight only from Create cost."""
    import costsheet
    import engine
    import masters
    from rules import costing, fabric_detail
    # 1. a mill cost sheet's "Process wastage %": the final process wastage, drafted to Final_Wastage, never to Class_Defaults
    row = {"Mill": "Made Up Mill Aster", "Fabric code": "MU-1", "Route": "Piece Dyed", "Weave": "Plain", "Warp yarn": "Cotton 40S",
           "Weft yarn": "Cotton 40S", "EPI": 132, "PPI": 84, "Finished width (in)": 58, "Shade": "Medium", "Process wastage %": 5}
    a = costsheet.analyse([row], m)
    it = a["rows"][0]
    fig = next(f for f in it["figures"] if f["column"] == "Process wastage %")
    inp, _ = masters.resolve(costsheet._choices(row), m)
    inp.pop("lookups", None)
    own_want = engine.compute(dict(inp, final_wastage=0.05))["total_per_m"]
    dr = [d for d in a["drafts"] if "wastage" in d["label"].lower() or d["table"] == "Final_Wastage"]
    m2 = {k: v.copy() for k, v in m.items()}
    costsheet.apply(m2, dr, {d["id"] for d in dr})
    fw2 = m2[ct.FINAL_SHEET].set_index("Process")["Final process wastage"]
    # 4. a placeholder on finishing: its share is what the finishing line adds to the price (no weaving wastage on it)
    pdr = masters.cost(dict(masters.EXAMPLE_ROW, Route="Piece Dyed", Weave="Plain", Pattern="Solid",
                            **{"Warp yarn dyeing": None, "Weft yarn dyeing": None}), m)
    ph = dict(pdr, placeholders=["Finishing"])
    no_fin = engine.compute(dict(pdr["inputs"], finishing_rate=0.0))["total_per_m"]
    # 2, 3, 5: a warp of two yarns in two sizing bands
    two = cost(**{ct.WARP_MIX: "30C 50% + 70/2 50%"})
    same_band = cost(**{ct.WARP_MIX: "40s 50% + 50s 50%"})
    look2 = masters.resolve(dict(masters.EXAMPLE_ROW, **{ct.WARP_MIX: "30C 50% + 70/2 50%"}), m)[0]["lookups"]
    look1 = masters.resolve(dict(masters.EXAMPLE_ROW, **{ct.WARP_MIX: "40s 50% + 50s 50%"}), m)[0]["lookups"]
    shown = fabric_detail.lines_of(dict(two, placeholders=["Fibre wastage add"]))
    flagged = {ln["name"] for b in shown for ln in b["lines"] if ln["placeholder"]}
    # 6. a reader moves the flat count up 20% and the flat warp rate below the cheaper line's share of it
    i2 = dict(two["inputs"])
    lines0 = i2["warp_lines"]
    agg = sum(x["kg"] * x["rate"] for x in two["warp_lines"]) / two["warp_kg"]
    low = 0.5 * (agg - min(x["rate"] for x in lines0))
    moved = engine.compute(dict(i2, warp_ne=i2["warp_ne"] * 1.2, warp_rate=low))
    # 7. cost on weight: only a costing Create cost marked
    w = dict(masters.EXAMPLE_ROW, Route="Piece Dyed", Weave="Plain", Pattern="Solid", **{"Warp yarn dyeing": None, "Weft yarn dyeing": None,
                                                                                          "GSM on the spec sheet": 135})
    w.pop("EPI")
    w.pop("PPI")
    marked = masters.mark_on_weight(w)
    wr = masters.cost(marked, m)
    return [("Mill cost sheet: its Process wastage % is the final process wastage (route's 8% shown beside it, the mill's 5% costed "
             "in its place, the weaving wastage the rate master's)", (fig["now"], fig["mill"], round(it["own"], 9)), (0.08, 0.05, round(own_want, 9))),
            ("Mill cost sheet: the process wastage drafts to Final_Wastage (Dyeing), never to Class_Defaults' weaving wastage",
             [(d["table"], d["match"], d["col"], d["proposed"], d["pct"]) for d in dr] == [(ct.FINAL_SHEET, {"Process": "Dyeing"}, "Final process wastage", 0.05, True)]
             and not any(d["table"] == "Class_Defaults" and d["col"] == "Process wastage" for d in a["drafts"]), True),
            ("Mill cost sheet: the draft applied writes Final_Wastage's Dyeing row only, Class_Defaults as it was",
             (float(fw2["Dyeing"]), float(fw2["Printing"]), m2["Class_Defaults"].equals(m["Class_Defaults"])), (0.05, 0.10, True)),
            ("Placeholder share: a finishing placeholder counts what finishing adds to the price (final process wastage, no weaving wastage)",
             round(costing._placeholder_share(ph), 9), round((pdr["total_per_m"] - no_fin) / pdr["total_per_m"], 9)),
            ("Yarn lines found by their prefix: a placeholder on the warp yarn flags each 'Warp yarn: <yarn>' line",
             {"Warp yarn: Cotton 30S", "Weft yarn"} <= flagged and any(n.startswith("Warp yarn: ") and "70" in n for n in flagged), True),
            ("Sizing bands: every warp line's band and ply kept; a mill's sizing figure drafts to a row only when all lines share it",
             (sorted(x["sizing_band"] for x in two["inputs"]["warp_lines"]) == sorted([ct.UP_TO_30, ct.ABOVE_30]),
              "sizing_rate" in look2, len(look2["sizing_rate_lines"]), "sizing_rate" in look1, len(same_band["inputs"]["warp_lines"])),
             (True, False, 2, True, 2)),
            ("Yarn lines: a moved flat count shows each line's new Ne; a fall below a line's rate takes it to 0, the side still adds up",
             (all(abs(x["ne"] - y["ne"] * 1.2) < 1e-9 for x, y in zip(moved["warp_lines"], lines0)),
              min(x["rate"] for x in moved["warp_lines"]) >= 0, min(x["rate"] for x in moved["warp_lines"]) == 0,
              round(sum(x["kg"] * x["rate"] for x in moved["warp_lines"]), 9), round(sum(x["kg"] for x in moved["warp_lines"]), 9)),
             (True, True, True, round(moved["warp_kg"] * low, 9), round(moved["warp_kg"], 9))),
            ("Cost on weight: only Create cost's mark costs it (unmarked, as a bulk upload or calculator line: refused naming EPI); the "
             "50 / 50 split is a remark; a row with EPI and PPI is never marked",
             (marked.get("Cost on weight"), wr["costed_on_weight"], _refused_naming(lambda: masters.cost(w, m), "EPI"),
              _refused_naming(lambda: masters.cost(dict(w, GSM=135, **{"GSM on the spec sheet": None, "Cost on weight": "Yes"}), m), "EPI"),
              any("50 / 50" in x["text"] for x in wr["remarks"]), "Cost on weight" in masters.mark_on_weight(dict(masters.EXAMPLE_ROW))),
             ("Yes", True, True, True, True, False))]


def _plain(d):
    return json.loads(json.dumps(d, sort_keys=True))


if __name__ == "__main__":
    raise SystemExit(0 if run() else 1)
