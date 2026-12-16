"""Checks the engine on GP's Qlty-1 worked by hand (CLAUDE.md section 12), seven example fabrics, then the mill rate card items.

The seven fabrics keep the shape of the V1 workbook's 'Earlier Qualities' examples (a piece-dyed one, yarn-dyed 40s and
50s, a fine 50s, mixed counts, an extra charge a metre) but every input and target is MADE UP (GP, 4 Dec 2026, "Repo
clean-up": real costings are data, not code). The targets were worked by the engine on that day, after it had matched the
workbook's own seven to the paisa, so a change to the engine's arithmetic shows here. GP's method of 8 Dec 2026 (CLAUDE.md
section 12: EPI and PPI finished, wastage and overhead on the base) moved every target, and so did "GP, 12 Dec 2026: no finishing shrinkage on the warp" (the warp kg is
no longer divided by (1 - shrinkage)); the figures below are that method's. Run: python check_engine.py
"""
import os
import sys

import pandas as pd

import engine
import masters

F = ["warp_ne", "weft_ne", "warp_rate", "weft_rate", "warp_dye", "weft_dye", "epi", "ppi", "width_in", "reed_in",
     "warp_crimp", "warp_wastage", "weft_wastage", "weaving_rate", "sizing_rate", "finishing_rate",
     "piece_dye_rate", "extra_per_m", "process_wastage", "overhead", "margin"]
CASES = {  # made-up inputs (see above); target = the engine's figure on GP's method. GP, 15 Dec 2026 (wastage in three stages): the
    # process wastage % of each is now the weaving wastage, on the woven cloth only (not on finishing and piece dyeing), and these
    # inputs carry no final process wastage, so each falls by its wastage on finishing and dyeing with its margin (139.92, 163.34,
    # 170.77, 194.84, 315.37, 222.25 and 225.28 before)
    "Qlty-7PD": ([30, 40, 300, 330, 0, 0, 104, 88, 58, 66, .05, .05, .03, .18, 14, 0, 150, 0, .06, .04, .07], 137.81),
    "Qlty-1":   ([40, 40, 340, 340, 140, 140, 132, 84, 58, 67, .05, .03, .02, .40, 21, 35, 0, 0, .03, .04, .07], 163.11),
    "Qlty-5":   ([40, 40, 370, 370, 145, 145, 128, 92, 59, 68, .05, .03, .02, .30, 24, 38, 0, 0, .03, .04, .07], 170.51),
    "Qlty-6":   ([50, 50, 440, 440, 180, 180, 150, 94, 59, 67, .04, .03, .02, .42, 36, 55, 0, 0, .03, .04, .07], 194.51),
    "Qlty-2":   ([50, 50, 780, 780, 170, 170, 160, 112, 58, 67, .05, .05, .03, .42, 45, 55, 0, 0, .05, .05, .08], 314.74),
    "Qlty-3":   ([41, 60, 600, 450, 140, 140, 168, 84, 58, 67, .05, .05, .03, .30, 28, 45, 0, 0, .05, .05, .08], 221.74),
    "Qlty-4":   ([40, 40, 380, 380, 80, 80, 96, 150, 58, 66, .05, .05, .03, .38, 28, 45, 0, 10, .05, .05, .08], 224.70),
}
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "checks", "fixtures"))
from made_up import QLTY1 as QLTY1_MADE_UP  # noqa: E402     Qlty-1 through the drop-downs on the made-up rate master (the checks' one copy)

# GP's Qlty-1 worked by hand (CLAUDE.md section 12, 8 Dec 2026): 100% cotton 40x40 / 132x84 dobby YD shirting, 58" finished,
# 67" reed, the rates GP gave for the example (not a rate of the rate master)
GP_QLTY1 = dict(epi=132, ppi=84, width_in=58, reed_in=67, warp_ne=40, weft_ne=40, k=0.00059, warp_crimp=.05, warp_wastage=.03,
                weft_wastage=.02, warp_rate=345, weft_rate=345, warp_dye=150, weft_dye=150, sizing_rate=30, weaving_rate=.45,
                finishing_rate=40, piece_dye_rate=0, shrinkage=.04, process_wastage=.03, overhead=.04, margin=.07)


def gp_method_checks():
    """GP's method (CLAUDE.md section 12): Qlty-1 step by step, then each of the two settings."""
    r = engine.compute(GP_QLTY1)
    line = lambda res, n: next(l for b in res["buckets"] for l in b["lines"] if l["name"] == n)
    greige = engine.compute(dict(GP_QLTY1, ppi_is="Greige"))
    on_pw = engine.compute(dict(GP_QLTY1, overhead_on="Base + wastage"))
    s = 0.96
    checks = [
        # GP, 12 Dec 2026: no finishing shrinkage on the warp: step 2 is step 1 (was 0.1272 = 0.1221 / (1 - 4%)), and every figure after it moves (was 43.89, 19.08, 3.82,
        # 8.48, 154.98, 4.65, 6.20, 11.61, 177.43)
        ("1. warp kg/m finished 0.1221", r["warp_kg_finished"], 0.1221, 0.00005),
        ("2. warp kg 0.1221: step 1, not divided by (1 - shrinkage)", r["warp_kg"], 0.1221, 0.00005),
        ("3. weft kg/m 0.0847 (not divided by the shrinkage)", r["weft_kg"], 0.0847, 0.00005),
        ("4. warp yarn 42.13", line(r, "Warp yarn")["amount"], 42.13, 0.005),
        ("4. weft yarn 29.21", line(r, "Weft yarn")["amount"], 29.21, 0.005),
        ("5. warp dyeing 18.32", line(r, "Warp yarn dyeing")["amount"], 18.32, 0.005),
        ("5. weft dyeing 12.70", line(r, "Weft yarn dyeing")["amount"], 12.70, 0.005),
        ("6. sizing 3.66", line(r, "Sizing")["amount"], 3.66, 0.005),
        ("6. weaving 37.80 (84 x 0.45)", line(r, "Weaving")["amount"], 37.80, 0.005),
        ("7. finishing 8.27 ((0.1221 + 0.0847) x 40)", line(r, "Finishing")["amount"], 8.27, 0.005),
        ("8. base 152.10", r["base"], 152.10, 0.005),
        # GP, 15 Dec 2026 (wastage in three stages): the 3% is the weaving wastage, on the woven cloth (base less finishing
        # 8.27 = 143.83) only; GP's example is yarn dyed, so no final process wastage (was 4.56, 11.39 and 174.14)
        ("9. weaving wastage 4.31 (3% x woven cloth 143.83)", r["process_wastage"], 4.31, 0.005),
        ("9. no final process wastage on yarn dyed", r["final_wastage"], 0.0, 0),
        ("10. overhead 6.08 (4% x base)", r["overhead"], 6.08, 0.005),
        ("11. margin 11.38 (7% x base + wastage + overhead)", r["margin"], 11.38, 0.005),
        ("12. should-cost 173.88", r["total_per_m"], 173.88, 0.01),
        ("No Losses group; subtotal is the base", (not any(b["name"] == "Losses" for b in r["buckets"])) and r["subtotal"] == r["base"]
         and [b["name"] for b in r["buckets"]] == engine.BUCKETS, True, 0),
        ("Every line says its working, e.g. '0.1221 kg x Rs 345/kg', '3% x base 152.10' (GP, 12 Dec 2026: no finishing shrinkage on the warp)",
         line(r, "Warp yarn")["calc"] == "0.1221 kg x Rs 345/kg" and line(r, "Weaving")["calc"] == "84 picks x Rs 0.45/pick"
         and line(r, "Weaving wastage")["calc"] == "3% x 143.83"
         and line(r, "Mill overhead")["calc"] == "4% x base 152.10"
         and line(r, "Mill margin")["calc"] == "7% x 162.50 (base + wastage + overhead)", True, 0),
        ("The yarn's steps: warp a-e ending at the warp kg (no step f, GP, 12 Dec 2026: no finishing shrinkage on the warp), weft a-d ending at the weft kg",
         [x["step"] for x in r["yarn_steps"]["warp"]] == list("abcde") and r["yarn_steps"]["warp"][0]["calc"] == "132 x 58"
         and r["yarn_steps"]["warp"][-1]["result"] == r["warp_kg"] == r["warp_kg_finished"]
         and not any("shrinkage" in x["label"] for x in r["yarn_steps"]["warp"])
         and [x["step"] for x in r["yarn_steps"]["weft"]] == list("abcd") and r["yarn_steps"]["weft"][-1]["result"] == r["weft_kg"], True, 0),
        ("Finishing shrinkage is a constant only when PPI is Greige (GP, 12 Dec 2026: no finishing shrinkage on the warp)",
         "Finishing shrinkage" not in [c["name"] for c in r["constants"]]
         and "Finishing shrinkage" in [c["name"] for c in greige["constants"]], True, 0),
        ("GSM on the same rule: neither warp nor weft / (1 - s) (GP, 12 Dec 2026: no finishing shrinkage on the warp; the warp was)",
         r["gsm"], (132 * 58 * 0.00059 * 1.05 / 40 + 84 * 67 * 0.00059 / 40) * 1000 / (58 * 0.0254), 1e-9),
        ("PPI is Greige GSM: the weft / (1 - s), the warp not",
         greige["gsm"], (132 * 58 * 0.00059 * 1.05 / 40 + 84 * 67 * 0.00059 / 40 / s) * 1000 / (58 * 0.0254), 1e-9),
        ("PPI is Greige: weft kg and weaving / (1 - s) too", greige["weft_kg"] - r["weft_kg"] / s + line(greige, "Weaving")["amount"] - 37.8 / s,
         0, 1e-9),
        ("PPI is Greige: Qlty-1 177.84 (178.11 before GP's three wastage stages, 15 Dec 2026)", greige["total_per_m"], 177.84, 0.01),
        ("Overhead on Base + wastage: 4% x (base + wastage)", on_pw["overhead"], (152.103344085 + 4.31493704775) * 0.04, 1e-6),
        ("Overhead on Base + wastage: Qlty-1 174.06 (174.34 before GP's three wastage stages, 15 Dec 2026)", on_pw["total_per_m"], 174.06, 0.01),
        ("A setting not on its list is refused", _refused(lambda: engine.compute(dict(GP_QLTY1, ppi_is="Loom")))
         and _refused(lambda: engine.compute(dict(GP_QLTY1, overhead_on="Margin"))), True, 0),
    ]
    ok = True
    for name, got, want, tol in checks:
        good = got is want if isinstance(want, bool) else abs(got - want) <= tol
        ok &= good
        print(f"  {name}: {got if isinstance(got, bool) else round(got, 4)}  {'OK' if good else 'MISMATCH'}")
    print("GP's method, Qlty-1", "OK" if ok else "MISMATCH")
    return ok


def rate_card_checks(m):
    """The mill rate card items: each is a fixed amount on top of the price, and none is on by default. GP's cost table
    (14 Dec 2026): a printed fabric is its ground's dyeing (scouring / bleaching on a white ground) plus the print's Rs a metre;
    a dobby on 9 shafts or more is the "Dobby above 8 shafts" weave type."""
    import cost_table
    SCOUR_PER_KG = float(m["Piece_Dye_Shades"].set_index("Shade").loc[cost_table.SCOUR, "Single"])
    wt = m["Weaving_Types"].set_index("Weave type")
    ex = masters.EXAMPLE_ROW
    base = masters.cost(ex, m)["total_per_m"]
    undyed = masters.cost(dict(ex, **{"Weft (yarn dyed)": "Undyed"}), m)
    no_shade = masters.cost(dict(ex, **{"Weft yarn dyeing": "Undyed"}), m)["total_per_m"]
    ex50 = dict(ex, **{"Warp yarn": "Cotton 50S", "Weft yarn": "Cotton 50S"})
    base50 = masters.cost(ex50, m)["total_per_m"]
    small = dict(ex, **{"Order size": "Below 1,000 m"})
    pr = dict(ex, Route="Printed", Weave="Satin", **{"Warp yarn dyeing": None, "Weft yarn dyeing": None})

    def total(row, **more):
        return masters.cost(dict(row, **more), m)["total_per_m"]

    def yarn_in(row):
        """The yarn in the price, with its losses, overhead and margin: the small-lot terms never touch it (GP, 3 Dec 2026)."""
        r = masters.cost(row, m)
        i = r["inputs"]
        return ((r["warp_kg"] * i["warp_rate"] + r["weft_kg"] * i["weft_rate"])
                * (1 + i["process_wastage"] + i["overhead"]) * (1 + i["margin"]))

    y_ex = yarn_in(ex)

    def error(row, **more):
        out = masters.cost_many(pd.DataFrame([dict(row, **more)]), m)
        return out["Error"].iloc[0]

    checks = [
        ("Dobby 9 to 12 shafts weaves at Dobby above 8 shafts' rate", masters.cost(dict(ex, **{"Dobby shafts": "9 to 12"}), m)["inputs"]["weaving_rate"],
         float(wt.loc[cost_table.DOBBY9, cost_table.YD_CHECKS])),
        ("Dobby 13 shafts with top beam: Dobby above 8 shafts' rate, plus Rs 12",
         total(ex, **{"Dobby shafts": "13 and above", "Top beam": "Yes"}) - total(ex, **{"Dobby shafts": "13 and above"}), 12),
        ("Top beam alone adds Rs 12", total(ex, **{"Top beam": "Yes"}) - base, 12),
        ("Undyed weft equals weft shade Undyed", undyed["total_per_m"], no_shade),
        ("Chambray dyed weft is undyed weft plus Rs 8",
         total(ex, **{"Weft (yarn dyed)": "Chambray, dyed weft"}) - undyed["total_per_m"], 8),
        ("Finish ETI adds Rs 6", total(ex, Finish="F- ETI Easy to Iron") - base, 6),
        ("Finish Teflon adds Rs 25", total(ex, Finish="F- Teflon") - base, 25),
        ("600 to 699 m adds 6% of conversion, never on yarn (GP, 3 Dec 2026)", total(ex, **{"Rate card quantity": "600 to 699 m"}),
         y_ex + (base - y_ex) * 1.06),
        ("800 to 1,999 m changes nothing", total(ex, **{"Rate card quantity": "800 to 1,999 m"}), base),
        ("Above 6,000 m takes Rs 5 off (50s)", base50 - total(ex50, **{"Rate card quantity": "Above 6,000 m"}), 5),
        ("No volume discount for 40s quality", total(ex, **{"Rate card quantity": "Above 6,000 m"}), base),
        ("Quantity band replaces the order size slab, not both",
         total(small, **{"Rate card quantity": "700 to 799 m"}), y_ex + (base - y_ex) * 1.03),
        ("Order size slab alone still applies, on conversion only (GP, 3 Dec 2026)", total(small) > base * 1.02, True),
        ("The order size slab's points leave the yarn in the price as it was",
         sum(l["amount"] for b in masters.cost(small, m)["buckets"] if b["name"] == "Yarn" for l in b["lines"]),
         sum(l["amount"] for b in masters.cost(ex, m)["buckets"] if b["name"] == "Yarn" for l in b["lines"])),
        # GP, 15 Dec 2026: the print charge is inside the printing wastage's base: Rs 41 / (1 - 10%), its wastage with margin (7%)
        ("Digital print is Rs 41 above rotary (Digital 55, the brief's T11; Rotary 14 kept), plus its 10% printing wastage with margin",
         total(pr, **{"Print method": "Digital"}) - total(pr, **{"Print method": "Rotary"}), 41 + 41 * (0.1 / 0.9) * 1.07),
        ("Printed fabric, no method chosen: a white ground, scouring / bleaching",
         masters.cost(pr, m)["inputs"]["piece_dye_rate"], SCOUR_PER_KG),
        ("Printed fabric, no method chosen: the Normal print a metre", masters.cost(pr, m)["inputs"]["print_per_m"],
         float(m["Print_Methods"].set_index("Print method").loc["Normal", "Rs per metre"])),
        ("Rotary on a printed fabric is the white ground plus Rs 14", total(pr, **{"Print method": "Rotary"}),
         engine.compute(dict(masters.cost(pr, m)["inputs"], piece_dye_rate=SCOUR_PER_KG, print_per_m=14,
                             labels={}))["total_per_m"]),
        ("Print over yarn dyed adds Rs 14", total(ex, **{"Print method": "Rotary"}) - base, 14),
    ]
    ok = True
    for name, got, want in checks:
        good = got is want if isinstance(want, bool) else abs(got - want) < 0.005
        ok &= good
        print(f"  {name}: {got if isinstance(got, bool) else round(got, 3)}  {'OK' if good else 'MISMATCH'}")
    refusals = [
        ("Dobby shafts on a twill", error(ex, Weave="Twill-2/1", **{"Dobby shafts": "9 to 12"}), "dobby weaves only"),
        ("Small-lot band on piece dyed",
         error(pr, Route="Piece Dyed", **{"Rate card quantity": "500 to 599 m"}), "yarn dyed"),
        ("Value not on a list", error(ex, **{"Top beam": "Maybe"}), "not on the list"),
    ]
    for name, got, want in refusals:
        good = want in got
        ok &= good
        print(f"  {name} refused: {'OK' if good else 'MISMATCH'} - {got}")
    conv = [("Nm 68 is Ne 40.16", engine.to_ne(68, "Metric count (Nm)"), 68 / 1.6934), ("Tex 14.76 is Ne 40", engine.to_ne(14.7625, "Tex"), 40),
            ("Denier 75 is Ne 70.87", engine.to_ne(75, "Denier"), 5315 / 75), ("Lea 40 is Ne 14.29", engine.to_ne(40, "Lea (linen)"), 40 * 300 / 840),
            ("Worsted 60 is Ne 40", engine.to_ne(60, "Worsted count (Nw)"), 40), ("Ne 40 is Ne 40", engine.to_ne(40, "English count (Ne)"), 40),
            ("Count typed as Ne 40 changes nothing", total(ex, **{"Warp count": 40, "Weft count": 40}), base),
            ("Count typed as Tex 14.7625 changes nothing",
             total(ex, **{"Count system": "Tex", "Warp count": 14.7625, "Weft count": 14.7625}), base),
            ("A finer typed count lowers the cost", total(ex, **{"Warp count": 50}) < base, True),
            ("Tex 14.76 (Ne 40.007) stays in the Ne 40 sizing band (yarn dyed, above 30s, single ply)",
             masters.cost(dict(ex, **{"Count system": "Tex", "Warp count": 14.76}), m)["inputs"]["sizing_rate"], 125)]
    for name, got, want in conv:
        good = got is want if isinstance(want, bool) else abs(got - want) < 0.005
        ok &= good
        print(f"  {name}: {got if isinstance(got, bool) else round(got, 3)}  {'OK' if good else 'MISMATCH'}")
    lines = [l["name"] for b in undyed["buckets"] if b["name"] == engine.UPCHARGE_BUCKET for l in b["lines"]]
    good = len(lines) == 7
    ok &= good
    print(f"  Second-level lines for the rate card: {lines}  {'OK' if good else 'MISMATCH'}")
    print("Rate card items", "OK" if ok else "MISMATCH")
    return ok


def dated_checks(m):
    """Stage 5: a costing on a date. Without a date nothing changes; with one, each yarn is on the dated rate of that
    month, or on today's rate where there is none, said yarn by yarn. The dated rates here are made up for the check."""
    ex = masters.EXAMPLE_ROW
    base = masters.cost(ex, m)
    none = masters.cost(ex, m, on="2026-09-18", dated={})
    table = {"Cotton 40S": {"2026-09": {"rate": 360.0, "basis": "made up for the check"}}}
    sep = masters.cost(ex, m, on="2026-09-18", dated=table)
    octo = masters.cost(ex, m, on="2026-10", dated=table)
    typed = masters.cost(dict(ex, **{"Warp yarn price override": 360, "Weft yarn price override": 360}), m)
    over = masters.cost(dict(ex, **{"Warp yarn price override": 350}), m, on="2026-09", dated=table)
    same = lambda a, b: {k: v for k, v in a.items() if k != "rates_of"} == b
    checks = [
        ("No date: the result is as before, with nothing added", "rates_of" not in base and abs(base["total_per_m"] - QLTY1_MADE_UP) < 0.01),
        ("A date with no dated rate: every figure equal to today's (the whole costing)", same(none, base)),
        ("...and it says so for the yarn", none["rates_of"]["label"] == "Sep 2026" and not none["rates_of"]["dated"]
         and none["rates_of"]["notes"] == ["No dated rate for Cotton 40S in Sep 2026: today's rate used (Rs 340)"]),
        ("A dated rate is used for its month, as a typed price of the same figure would be",
         sep["inputs"]["warp_rate"] == 360 and sep["inputs"]["weft_rate"] == 360 and abs(sep["total_per_m"] - typed["total_per_m"]) < 1e-9
         and sep["rates_of"]["dated"] and "Dated rate for Sep 2026" in next(u["Basis"] for u in sep["rates_used"] if u["Item"] == "Warp yarn")),
        ("A dated rate is not carried into the next month", same(octo, base) and "No dated rate for Cotton 40S in Oct 2026" in octo["rates_of"]["notes"][0]),
        ("A typed price is kept over a dated rate", over["inputs"]["warp_rate"] == 350 and over["inputs"]["weft_rate"] == 360
         and any("typed price" in n for n in over["rates_of"]["notes"])),
        ("Without a date the dated rates are not looked at", masters.cost(ex, m, dated=table) == base),
        ("A dated rate on a placeholder yarn, entered with no source at today's figure, changes nothing: the same figure and placeholders",
         (lambda sl: (lambda a, b: a["placeholders"] == b["placeholders"] and a["total_per_m"] == b["total_per_m"] and "Warp yarn" in b["placeholders"])(
             masters.cost(sl, m), masters.cost(sl, m, on="2026-09", dated={"Cotton Slub 20S": {"2026-09": {
                 "rate": 290.0, "basis": "Placeholder: typed in the tool with no source"}}})))(
             dict(ex, **{"Warp yarn": "Cotton Slub 20S", "Weft yarn": "Cotton Slub 20S"}))),
        ("A dated rate entered with no source is a placeholder (rule 4) even on a yarn whose today's rate is not",
         (lambda ph, ph_res: ph_res["placeholders"] == ["Warp yarn", "Weft yarn"] + base["placeholders"]
          and next(u["Basis"] for u in ph_res["rates_used"] if u["Item"] == "Warp yarn").startswith("Placeholder")
          and abs(ph_res["total_per_m"] - base["total_per_m"]) < 1e-12)(None, masters.cost(ex, m, on="2026-09", dated={"Cotton 40S": {"2026-09": {
              "rate": 340.0, "basis": "Placeholder: typed in the tool with no source"}}}))),
        ("A placeholder yarn given a dated rate with a source is no longer a placeholder for that month",
         (lambda sl: "Warp yarn" in masters.cost(sl, m)["placeholders"] and "Warp yarn" not in masters.cost(sl, m, on="2026-09", dated={
             "Cotton Slub 20S": {"2026-09": {"rate": 338.0, "basis": "Typed in the tool: Market circular"}}})["placeholders"])(
             dict(ex, **{"Warp yarn": "Cotton Slub 20S", "Weft yarn": "Cotton Slub 20S"}))),
        ("A month is read from a date, a day or a month; anything else is refused",
         masters.month_of("2026-09-18") == masters.month_of("2026-09") == "2026-09" and masters.month_of(__import__("datetime").date(2026, 9, 1)) == "2026-09"
         and all(_refused(lambda v=v: masters.month_of(v)) for v in ("Sept 2026", "2026-13", ""))),
    ]
    ok = True
    for name, good in checks:
        ok &= bool(good)
        print(f"  {name}: {'OK' if good else 'MISMATCH'}")
    print("Dated rates", "OK" if ok else "MISMATCH")
    return ok


def blend_checks(m):
    """Blends (3 Dec 2026, blends.py): a composition read into a blend, each fibre priced by its yarn family, the fibre factors;
    every figure exact on the rate master in the code folder (placeholder blend yarns: every blend is a placeholder costing)."""
    import blends
    ex = masters.EXAMPLE_ROW

    def bl(blend, warp, weft, route="Piece Dyed", **more):
        sel = dict(ex, Blend=blend, Route=route, **{"Warp yarn": None, "Weft yarn": None, "Warp yarn dyeing": None, "Weft yarn dyeing": None})
        for side, t in (("Warp", warp), ("Weft", weft)):
            c = blends.read_count(t)
            sel.update({f"{side} count": c["value"], f"{side} count system": c["system"], f"{side} yarn kind": c["kind"]})
            if c["ply"]:
                sel[f"{side} yarn ply"] = "Yes"
        return dict(sel, **more)

    def cost(sel, mm=m):
        return masters.cost(sel, mm)
    pv, linen, cl = cost(bl("65% Polyester 35% Viscose", "2/40", "2/40")), cost(bl("100% Linen", "60 lea", "60 lea")), cost(bl("55% Linen 45% Cotton", "40 lea", "40 lea"))
    ce, pc = cost(bl("97% Cotton 3% Elastane", "40s", "40s", **{"Stretch side": "Weft"})), cost(bl("65% Polyester 35% Cotton", "30s", "30s"))
    poly = cost(bl("100% Polyester", "75D", "150D"))
    rc = lambda t: (lambda c: c and (round(c["ne"], 2), c["kind"], c["ply"], c["stretch"]))(blends.read_count(t))
    # a copy whose PV yarns are confirmed (a price with a source): the fibres say so, and the yarn lines are no placeholders
    m2 = dict(m)
    yr = m["Yarn_Rates"].copy()
    yr.loc[yr["Yarn key"].isin(["Polyester 30S", "Polyester 40S", "Viscose 30S", "Viscose 40S"]), "Basis"] = "Quote, made up for the check"
    m2["Yarn_Rates"] = yr
    pv2 = cost(bl("65% Polyester 35% Viscose", "40s", "30s"), m2)
    # GP's cost table, 14 Dec 2026: piece dyeing by shade x the fibres' process, wastage by dye type, finishing by GSM band
    checks = [
        ("Compositions read into a blend", blends.parse("65%Polyester35%Viscose") == {"Polyester": 65.0, "Viscose": 35.0}
         and blends.parse("97% Cotton 3% Spandex") == {"Cotton": 97.0, "Elastane": 3.0} and blends.parse("100%Linen") == {"Linen": 100.0}
         and blends.parse("55% Linen 45% Cotton") == {"Linen": 55.0, "Cotton": 45.0} and blends.parse("60% Cotton") is None),
        ("Counts read: lea, Nm, denier, ply, singles, a stretch yarn",
         [rc(t) for t in ("60S LEA", "2/48 Nm", "33 NM", "75D", "100D/144F", "150/72", "2/40", "80/2", "30/1+26NML", "TEL40S", "20SSPX", "40+40D", "1")] ==
         [(21.43, "Spun", False, False), (14.17, "Spun", True, False), (19.49, "Spun", False, False), (70.87, "Filament", False, False),
          (53.15, "Filament", False, False), (35.43, "Filament", False, False), (20.0, "Spun", True, False), (40.0, "Spun", True, False),
          (30.0, "Spun", False, False), (40.0, "Spun", False, False), (20.0, "Spun", False, True), (40.0, "Spun", False, True), None]),
        ("Counts as GP's yarn list writes them (part K8, 12 Dec 2026): 2/80/NM two-ply 80 Nm, 1/48SNM 48 Nm, 20 D a space before the D, "
         "15D LY a stretch yarn, N40D/30D a covered stretch yarn (its second denier under 140); 100D/144F and 150/72 as before; 8D, below 10 "
         "denier, not read",
         [rc(t) for t in ("2/80/NM", "1/48SNM", "20 D", "15D LY", "N40D/30D", "100D/144F", "150/72", "8D")] ==
         [(23.62, "Spun", True, False), (28.35, "Spun", False, False), (265.75, "Filament", False, False), (354.33, "Filament", False, True),
          (132.88, "Filament", False, True), (53.15, "Filament", False, False), (35.43, "Filament", False, False), None]),
        ("Ply metric counts either way round (the cold review of 3 Dec 2026): 48/2 Nm, 60/2 NM, 100/4 Nm are two-ply 48, two-ply 60, "
         "four-ply 100; written as the master writes them",
         [(rc(t), blends.norm_count(blends.read_count(t))) for t in ("48/2 Nm", "60/2 NM", "100/4 Nm", "2/48 Nm", "40s", "40/2", "60 lea", "75D")] ==
         [((14.17, "Spun", True, False), "2/48 Nm"), ((17.72, "Spun", True, False), "2/60 Nm"), ((14.76, "Spun", True, False), "4/100 Nm"),
          ((14.17, "Spun", True, False), "2/48 Nm"), ((40.0, "Spun", False, False), "40S"), ((20.0, "Spun", True, False), "2/40"),
          ((21.43, "Spun", False, False), "60 Lea"), ((70.87, "Filament", False, False), "75D")]),
        ("Polyurethane is elastane, never polyester through 'poly'", blends.parse("95% Cotton 5% Polyurethane") == {"Cotton": 95.0, "Elastane": 5.0}
         and blends.parse("65% Poly 35% Viscose") == {"Polyester": 65.0, "Viscose": 35.0}),
        ("Lea is 300 yards a pound against Ne's 840: 40 lea is Ne 14.2857", round(blends.read_count("40 lea")["ne"], 4) == 14.2857),
        ("A Blend of 100% cotton is the cotton costing, to the paisa", cost(dict(ex, Blend="100% Cotton"))["total_per_m"] == cost(ex)["total_per_m"]),
        ("PV 65/35 2/40 piece dyed: Rs 266.8753 (249.2065 before GP's three wastage stages, 15 Dec 2026: dyeing 8%)", round(pv["total_per_m"], 4) == 266.8753),
        ("...its yarn is 65% x polyester (scaled from 30S) + 35% x Viscose 40/2 (Rs 281)", round(pv["inputs"]["warp_rate"], 4) == 205.501),
        ("...1 point of viscose wastage x 35% on warp and weft (piece dyed: 0% by the cost table)", abs(pv["inputs"]["warp_wastage"] - 0.0035) < 1e-12),
        ("...no disperse dyeing add on piece dyeing: the Double process column prices it (Medium, Double: Rs 200; GP, 14 Dec 2026)", pv["inputs"]["piece_dye_rate"] == 200),
        ("...a placeholder costing that names its fibres", "Warp yarn" in pv["placeholders"] and pv["fibres"]["summary"]["not_confirmed"] == ["Polyester"]
         and pv["fibres"]["summary"]["confirmed"] == ["Viscose"]),
        ("100% linen 60 lea: Rs 706.2565 (653.7486 before the three wastage stages), on Linen 60 Lea (Rs 1,182, placeholder), 4 points more wastage",
         round(linen["total_per_m"], 4) == 706.2565 and linen["inputs"]["warp_rate"] == 1182 and abs(linen["inputs"]["warp_wastage"] - 0.04) < 1e-12
         and linen["fibres"]["summary"]["not_confirmed"] == ["Linen"]),
        ("Cotton linen 55/45 40 lea: Rs 607.2774 (563.5913 before the three wastage stages; 55% x Rs 886 + 45% x cotton of the count)", round(cl["total_per_m"], 4) == 607.2774
         and round(cl["inputs"]["warp_rate"], 4) == 595.75 and cl["fibres"]["summary"]["confirmed"] == ["Cotton"]),
        ("Cotton elastane 97/3 40s: Rs 190.0263 (176.7455 before the three wastage stages); the stretch weft carries the core-spun premium (Rs 25)", round(ce["total_per_m"], 4) == 190.0263
         and abs(ce["inputs"]["weft_rate"] - ce["inputs"]["warp_rate"] - 25) < 1e-9 and round(ce["inputs"]["warp_rate"], 4) == 349.6),
        ("PC 65/35 30s: the blended yarn Poly Cotton 65/35 30S (Rs 209) prices it: Rs 189.1529 (176.5774 before the three wastage stages)", round(pc["total_per_m"], 4) == 189.1529
         and pc["inputs"]["warp_rate"] == 209),
        ("100% polyester 75D x 150D: filament yarns (Polyester 75D Rs 126 confirmed): Rs 112.5669 (105.0886 before the three wastage stages)", round(poly["total_per_m"], 4) == 112.5669
         and poly["inputs"]["warp_rate"] == 126 and "Warp yarn" not in poly["placeholders"] and "Weft yarn" in poly["placeholders"]),
        ("Polyester confirmed: the fibres say so, the yarn lines are no placeholders; the fibre factors still are",
         pv2["fibres"]["summary"]["confirmed"] == ["Polyester", "Viscose"] and "Warp yarn" not in pv2["placeholders"]
         and "Fibre wastage add" in pv2["placeholders"]),
        ("A blend without its counts is refused", _refused(lambda: masters.cost(dict(ex, Blend="100% Linen", **{"Warp yarn": None}), m))),
        ("A composition that does not add to 100 is refused", _refused(lambda: masters.cost(dict(ex, Blend="60% Cotton 20% Linen"), m))),
    ]
    ok = True
    for name, good in checks:
        ok &= bool(good)
        print(f"  {name}: {'OK' if good else 'MISMATCH'}")
    print("Blends", "OK" if ok else "MISMATCH")
    return ok


def _refused(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def main():
    ok = gp_method_checks()
    for name, (vals, target) in CASES.items():
        inp = dict(zip(F, vals), shrinkage=0.04, k=0.00059)
        got = engine.compute(inp)["total_per_m"]
        good = abs(got - target) < 0.01
        ok &= good
        print(f"{name:10s} engine {got:8.2f}  expected {target:8.2f}  {'OK' if good else 'MISMATCH'}")

    # Same fabric through the drop-downs: every rate comes from the rate master.
    m = masters.load()
    r = masters.cost(masters.EXAMPLE_ROW, m)
    # the rate master is made up (GP, "Repo clean-up", 4 Dec 2026): its rates are not the V1 workbook's, so the figure is the
    # made-up master's; the fabric itself (counts, ends, picks, widths, crimp, margin) is still Qlty-1's
    q1 = dict(zip(F, CASES["Qlty-1"][0]))
    same_fabric = all(r["inputs"][k] == q1[k] for k in ("warp_ne", "weft_ne", "epi", "ppi", "width_in", "reed_in", "warp_crimp", "margin"))
    good = abs(r["total_per_m"] - QLTY1_MADE_UP) < 0.01 and same_fabric
    ok &= good
    print(f"Qlty-1 via drop-downs {r['total_per_m']:.2f}  made-up master {QLTY1_MADE_UP:.2f}, the same fabric: {same_fabric}  {'OK' if good else 'MISMATCH'}")
    print(f"  Rs/kg {r['per_kg']:.1f}, GSM {r['gsm']:.1f}, placeholders: {r['placeholders'] or 'none'}")
    for b in r["buckets"]:
        print(f"  {b['name']:22s} {b['amount']:7.2f}  {b['pct']:.1%}")

    # Template round trip
    import io
    import pandas as pd
    df = pd.read_excel(io.BytesIO(masters.make_template(m)), sheet_name="Fabrics")
    out = masters.cost_many(df, m)
    good = len(out) == 1 and abs(out["Should-cost Rs/m"].iloc[0] - QLTY1_MADE_UP) < 0.01 and out["Error"].iloc[0] == ""
    ok &= good
    print("Template round trip", "OK" if good else "MISMATCH", out[["Fabric code", "Should-cost Rs/m", "Error"]].to_dict("records"))
    bad = masters.cost_many(pd.DataFrame([dict(masters.EXAMPLE_ROW, Weave="Not a weave")]), m)
    good = "not on the list" in bad["Error"].iloc[0]
    ok &= good
    print("Bad value rejected", "OK" if good else "MISMATCH", "-", bad["Error"].iloc[0])
    ok &= rate_card_checks(m)
    ok &= dated_checks(m)
    ok &= blend_checks(m)
    # part F0: the golden costing set (checks/golden_costing.py): no figure moves more than 0.5% unless its file says why
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "checks"))
    import golden_costing
    ok &= golden_costing.run()
    import fast_resolve         # track 3: the lookups kept give every answer as worked out each time (checks/fast_resolve.py)
    ok &= fast_resolve.run()
    import cost_table_checks    # GP's cost table (14 Dec 2026): one check per rule, and the mill cards' move (checks/cost_table_checks.py)
    ok &= cost_table_checks.run()
    import count_reader_checks  # the one count reader (GP, 15 Dec 2026): every golden pattern and hold, and each path on it
    ok &= count_reader_checks.run(m)
    import situations_checks    # GP's path finder (15 Dec 2026): the map of S1 to S64 and which ones a costing follows (checks/situations_checks.py)
    ok &= situations_checks.run(m)
    print("ALL OK" if ok else "SOMETHING FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
