"""The one count reader (counts.py; GP's answers of 15 Dec 2026, dec15-decisions.md D-8, D-9, D-16): every golden-set pattern
and every unsure count (costed on its best reading, said; GP 16 Dec 2026) or hold, on made-up look-alikes only (rule 4: never GP's own strings), and each path wired to it (the PLM / purchase-order
costing, the Calculator's mill sheet, the yarn list import, the Warp yarn mix). Run by check_engine.py, in no part."""
import counts


def _w(res):
    return counts.words(res)


def _ne(res, side, i=0):
    return round(res[side][i]["ne"], 2)


def _spec(warp, weft, blend, epi=100, ppi=80):
    """A made-up PLM specification as fab_groups.short_spec gives it."""
    import grouping
    return {"dyemethod_name": "Piece Dyed", "pattern_name": "Solid", "patterndetails_name": "", "weavetype_name": "Plain",
            "genericname_name": "", "warpcount": warp, "weftcount": weft, "epi": str(epi), "ppi": str(ppi), "finishedwidth": "57",
            "finishedwidth_uom": "inch", "finish_name": "Normal", "blend_name": blend, "Content group": grouping.blend_group(blend)}


def _grade_costs(m, ctx):
    """Q12 (GP, 16 Dec 2026): a made-up 100% linen '40 FFT' costed with and without a made-up FFT yarn on a copy of the yarn list,
    and a grade named in a costing run with no grade yarn on the list (R4 must not add it)."""
    import copy

    import masters
    import pandas as pd
    import pilot
    yr = m["Yarn_Rates"]
    with_fft = copy.copy(m)
    row = dict(yr[yr["Yarn key"] == "Linen 40 Lea"].iloc[0], **{"Yarn key": "Linen 40 Lea FFT", "Rate Rs/kg": 1500.0,
                                                                "Basis": "Made-up grade price", "Similar names": "40 FFT"})
    with_fft["Yarn_Rates"] = pd.concat([yr, pd.DataFrame([row])], ignore_index=True)

    def rates(res):
        got = {u["Item"]: u["Value"] for u in res["rates_used"] if u["Item"] in ("Warp yarn", "Weft yarn")}
        return got.get("Warp yarn"), got.get("Weft yarn")
    sel, _ = pilot.fabric_inputs("MUFFT", _spec("40 FFT", "40 FFT", "100% Linen"), ctx, 1500)
    out = {"with": rates(masters.cost(sel, with_fft))}
    plain = masters.cost(sel, m)
    out.update({"without": rates(plain), "without_remarks": [x["text"] for x in plain["remarks"]]})
    added, auto = [], masters.AUTO_YARN
    masters.AUTO_YARN = lambda n: added.append(n)       # R4 stood in for: records a yarn it would add, adds none
    try:
        named = dict(masters.EXAMPLE_ROW, **{"Blend": "100% Linen", "Route": "Piece Dyed", "Pattern": "Solid", "Warp yarn dyeing": None,
                                             "Weft yarn dyeing": None, "Warp yarn": "Linen 40 Lea M", "Weft yarn": "40 Lea M"})
        with masters.costing_run():
            res = masters.cost(named, m)
    finally:
        masters.AUTO_YARN = auto
    out.update({"named": rates(res), "named_remarks": [x["text"] for x in res["remarks"]], "added": added})
    return out


def run(m):
    import blends
    import cost_table
    import mill_sheet
    import pilot
    import json

    from rules import quote_job, yarn_list, yarn_prices
    r = counts.read
    lin, cot, cel, pcot, wool = "100% Linen", "100% Cotton", "97% Cotton 3% Elastane", "70% Cotton 30% Polyester", "100% Wool"
    g13 = r("36mel+30C (60/40)X24 Acrylic/Viscose (55/45)", "40% Cotton 35% Acrylic 25% Viscose")
    core_br = r("32s (40D) x 32s", cel)
    plus_core = r("40+40D x 40", "98% Cotton 2% Elastane")
    sep_yarn = r("40+150D Poly x 40", pcot)
    solved = r("40+150D Poly x 40", pcot, epi=120, ppi=80)
    cov_eoe, cov_xl = r("30s+20s x 40", cot, "End on End"), r("30s+20s x 40", cot, 0.042361)
    q10 = r("30s+20s (60/40) x 40", cot, "1x1")
    one = r("2/50", cot)
    ctx = pilot.inputs_context(m)
    tcf3, why_f3 = pilot.fabric_inputs("MUTCF3", _spec("60 L", "60 L", "100%Linen"), ctx, 1500)
    plus_po, why_po = pilot.fabric_inputs("MUPLUS", _spec("30s+20s", "40", "100% Cotton"), ctx, 1500)
    ratio_po, why_rp = pilot.fabric_inputs("MURAT", _spec("40+2/80 (98/2)", "40", "100% Cotton"), ctx, 1500)
    cot_po, _ = pilot.fabric_inputs("MUCOT", _spec("CM40", "2/80s", "100% Cotton"), ctx, 1500)
    sheet = {"Fab Code": "MUQ1", "YD/NYD": "YD", "Material Type": "100% Cotton", "Warp": "40+2/80 (98/2)", "Weft": "40", "EPI": 120,
             "PPI": 84, "F.W.": 58, "Weave": "Plain", "Variety": "MU1"}
    sel, problems, notes = mill_sheet.to_inputs(sheet, m)
    sel_h, problems_h, notes_h = mill_sheet.to_inputs(dict(sheet, Warp="30s+20s"), m)
    sel_p, problems_p, _ = mill_sheet.to_inputs(dict(sheet, Warp="40 xyz7"), m)
    two = counts.read_one("30s+20s")["lines"]
    long_u = quote_job.understood_json({"warp": "40s", "weft": "40s", "width_in": 58, "route": "Piece Dyed", "weave": "Plain",
                                        "finish": "Normal", "pattern": "Solid",
                                        "assumed": [f"Made-up remark {i} \"quoted\" " + "é" * 90 for i in range(60)]})
    # GP, 16 Dec 2026 ("Cost on best reading + remark"): every unsure count is costed, assumed, its remark said with its link
    asm = lambda res, side="warp": all(ln["confidence"] == "assumed" for ln in res[side])       # noqa: E731
    ratio_bad, ratio_scaled = r("30s+20s+10s (60/40) x 40", cot), r("30s+20s (2:1) x 40", cot)
    ply3, ply_twice = r("40 (3 ply) x 40"), r("2/40 TFO x 40")
    l_cot, dash_one = r("50 L x 50 L", cot), r("40-50 x 40", cot)
    try:
        import masters
        masters_cost = masters.cost(plus_po, m) if plus_po else None
    except ValueError as e:         # the check below fails, naming it
        masters_cost = e
    weigh = [(ln, kg) for ln, kg in zip(solved["warp"] + solved["weft"], (0.0135, 0.0156, 0.02))]
    grade_cost = _grade_costs(m, ctx)
    plain_rate = float(m["Yarn_Rates"].set_index("Yarn key").loc["Linen 40 Lea", "Rate Rs/kg"])
    checks = [
        # GP's settled rules and the golden patterns (G01-G13 look-alikes)
        ("x, X, * and × separate warp from weft; a bare count is Ne (D13); s, /1 and /NE are Ne",
         [_w(r(t)) for t in ("36x36", "50s X 50s", "36*36", "44/1 × 44/1", "40/NE x 40/NE")] ==
         [{"warp": "36s", "weft": "36s"}, {"warp": "50s", "weft": "50s"}, {"warp": "36s", "weft": "36s"}, {"warp": "44s", "weft": "44s"},
          {"warp": "40s", "weft": "40s"}]),
        ("2/40 is two-ply, resultant Ne 20; 60/2 and C80/2 the same way; the C, CM and CPT words kept as written",
         _ne(r("2/36Cx2/24C", cot), "warp") == 18 and _ne(r("60/2x60/2"), "weft") == 30 and _ne(r("C80/2*C80/2"), "warp") == 40
         and r("CM36XCPT36")["warp"][0]["types"] == ["CM"] and r("CM36XCPT36")["weft"][0]["types"] == ["CPT"]
         and _ne(r("cm60/2xcm44"), "warp") == 30),
        ("Lea: '50Lea' and, on a linen content, '50 L' are 50 lea = Ne 17.86 (TC-F3: never Ne 50)",
         _ne(r("50Lea x 50Lea", lin), "warp") == 17.86 and _ne(r("50 L x 50 L", lin), "weft") == 17.86
         and _ne(r("36C x 40Lea", "60% Linen 40% Cotton"), "weft") == 14.29),
        ("'L' after a count on a content with no linen is costed as Ne (assumed, 'ask if it is lea'), never Lycra; 'LY' stays a stretch word",
         not l_cot["held"] and _ne(l_cot, "warp") == 50 and asm(l_cot) and "'L' on a content with no linen" in l_cot["warp"][0]["remark"]
         and l_cot["warp"][0]["link"] == "count_breakup" and any("ask if it is lea" in x for x in l_cot["remarks"])
         and not r("30 LY x 30", cel)["held"] and counts.is_stretch(r("30 LY x 30", cel)["warp"][0])),
        ("'+' separates yarns and a ratio after the group is the share of ends; no '+' a bracket is the fibre blend (G13 look-alike)",
         [(ln["count"], ln["share"]) for ln in g13["warp"]] == [(36, 0.6), (30, 0.4)] and len(g13["weft"]) == 1
         and g13["weft"][0]["share"] == 1.0 and g13["weft"][0]["fibre"] == "Acrylic/Viscose" and not g13["held"]),
        ("A core-spun denier in brackets is the core, never the count (D-9): '32s (40D)' is Ne 32 with a 40 D core",
         _ne(core_br, "warp") == 32 and core_br["warp"][0]["core_denier"] == 40 and len(core_br["warp"]) == 1),
        ("'+40D' on a stretch content is one core-spun yarn (GP, D12); a second denier after '/' too ('N40D/30D', '50/40D')",
         len(plus_core["warp"]) == 1 and plus_core["warp"][0]["core_denier"] == 40
         and counts.read_one("N40D/30D")["lines"][0]["core_denier"] == 30 and counts.read_one("50/40D")["lines"][0]["ne"] == 50),
        ("Q16: '+150D Poly' on a content with no stretch fibre is a yarn of its own, said in a remark",
         len(sep_yarn["warp"]) == 2 and sep_yarn["warp"][1]["system"] == "Denier" and any("a yarn of its own" in x for x in sep_yarn["remarks"])),
        ("Q4: '+' with no ratio and no coverage or composition answer is costed on an equal split, 'Ask ratio' linked to the count ratio",
         not sep_yarn["held"] and [ln["share"] for ln in sep_yarn["warp"]] == [0.5, 0.5] and asm(sep_yarn)
         and all("Ask ratio" in ln["remark"] and ln["link"] == "count_ratio" for ln in sep_yarn["warp"])
         and any("Ask ratio" in x and "equal split" in x for x in sep_yarn["remarks"])),
        ("A bracket ratio that does not fit: one figure a yarn is scaled to 100 ((2:1) = 66.7/33.3), else an equal split; 'Ask ratio'",
         not ratio_bad["held"] and [ln["share"] for ln in ratio_bad["warp"]] == [0.3333] * 3 and asm(ratio_bad)
         and not ratio_scaled["held"] and [ln["share"] for ln in ratio_scaled["warp"]] == [0.6667, 0.3333]
         and all("Ask ratio" in ln["remark"] and ln["link"] == "count_ratio" for ln in ratio_bad["warp"] + ratio_scaled["warp"])),
        ("Q4: with EPI and PPI, the composition gives the only split that fits (assumed, said)",
         not solved["held"] and abs(solved["warp"][0]["share"] - 0.54) < 0.02 and solved["warp"][0]["confidence"] == "assumed"
         and any("worked out from the composition" in x for x in solved["remarks"])),
        ("Q4: the coverage note gives the ratio: End on End 50/50, and 1:1 stored as an Excel time (0.042361) reads 1:1 (D-16)",
         [ln["share"] for ln in cov_eoe["warp"]] == [0.5, 0.5] == [ln["share"] for ln in cov_xl["warp"]] and not cov_xl["held"]),
        ("Q10: a count ratio and a coverage ratio that differ: the count's wins, the remark names both",
         [ln["share"] for ln in q10["warp"]] == [0.6, 0.4] and any("60/40" in x and "50/50" in x for x in q10["remarks"])),
        ("GP's reverse check: the fibres' weight shares against the blend, a remark only past 3 points",
         counts.reverse_check(weigh, pcot)["remark"] is None
         and "differ from the blend" in (counts.reverse_check([(ln, 0.02) for ln in solved["warp"] + solved["weft"]], pcot)["remark"] or "")),
        ("Q2: one count with no separator is the same yarn both sides, 'One count for both sides (assumed)'",
         _ne(one, "warp") == _ne(one, "weft") == 25 and one["remarks"][0] == "One count for both sides (assumed)"
         and one["warp"][0]["confidence"] == "assumed"),
        ("Q5 (GP, 16 Dec 2026): a wool count with no system is Nm ('2/52' on wool = 2/52 Nm, Ne 26/1.6934); '2/52 Nm' the same; "
         "a PV yarn on a wool blend stays Ne; a lone M on a content with no linen alone is still pending",
         not r("2/52 x 2/52", wool)["held"] and abs(_ne(r("2/52 x 2/52", wool), "warp") - 26 / 1.6934) < 0.01
         and abs(_ne(r("2/52 Nm x 2/52 Nm", wool), "warp") - 26 / 1.6934) < 0.01 and abs(_ne(r("48 x 48", wool), "warp") - 48 * 0.5905) < 0.01
         and counts.GP_PENDING == {"M": True}),
        ("A ply word on wool ('40 Dbl') is costed as 2/40 Nm, said",
         not r("40 Dbl x 40 Dbl", wool)["held"] and abs(_ne(r("40 Dbl x 40 Dbl", wool), "warp") - 20 / 1.6934) < 0.01),
        ("The yarn list import refuses a count read only on an assumption ('40 Dbl'), and takes '2/40' as before",
         (blends.read_count("40 Dbl", cot) or {}).get("assumed") is True and not (blends.read_count("2/40", cot) or {}).get("assumed")),
        ("Q12 (GP, 16 Dec 2026): on linen FFT, M and ML are grades: '36 FFT x 36 FFT', '36 M', '36 ML' are costed on 36 Lea (Ne 12.86), "
         "the grade kept in the types, assumed, said with the Count breakup link",
         all(not r(t, lin)["held"] and [(_ne(r(t, lin), s_), r(t, lin)[s_][0]["system"], r(t, lin)[s_][0]["types"]) for s_ in ("warp", "weft")]
             == [(12.86, "Lea", [g])] * 2 and asm(r(t, lin)) and asm(r(t, lin), "weft")
             and r(t, lin)["warp"][0]["remark"] == f"{g} is a linen grade ({what}): costed on 36 Lea"
             and r(t, lin)["warp"][0]["link"] == "count_breakup" and counts.grade(r(t, lin)["warp"][0]) == g
             for t, g, what in (("36 FFT x 36 FFT", "FFT", "fine flax tow"), ("36 M x 36 M", "M", "medium"), ("36 ML x 36 ML", "ML", "medium-long")))
         and r("36 Lea FFT x 36 Lea", lin)["warp"][0]["confidence"] == "read" and counts.grade(r("36 Lea FFT x 36", lin)["warp"][0]) == "FFT"),
        ("Q12 off linen: a lone M stays held, 'GP pending' (its own switch); 'ML' on cotton stays melange as written; FFT with no linen is held "
         "for review",
         r("36 M x 36", cot)["held"] and r("36 M x 36", cot)["warp"][0]["remark"] == "GP pending"
         and not r("36 ML x 36 ML", cot)["held"] and r("36 ML x 36 ML", cot)["warp"][0]["types"] == ["ML"]
         and counts.grade(r("36 ML x 36 ML", cot)["warp"][0]) is None and _ne(r("36 ML x 36 ML", cot), "warp") == 36
         and r("36 FFT x 36", cot)["held"] and "held for review" in r("36 FFT x 36", cot)["warp"][0]["remark"]),
        ("Q12 prices: a grade's own yarn on Yarn prices (a made-up row, found by its Similar name) is used; with none, the plain lea "
         "yarn, said; a grade named in a costing finds its plain lea yarn and is never added at Rs 1",
         grade_cost["with"] == (1500.0, 1500.0) and grade_cost["without"] == (plain_rate, plain_rate)
         and any(x.startswith("Warp 40 Lea FFT: no FFT yarn with a price on Yarn prices, costed on the plain 40 Lea price (Linen 40 Lea)")
                 for x in grade_cost["without_remarks"])
         and grade_cost["named"] == (plain_rate, plain_rate) and not grade_cost["added"]
         and any("(M is a linen grade, medium): no M yarn" in x for x in grade_cost["named_remarks"])),
        ("Q15: a dash between two full counts is costed on the first (assumed, said); a dash as ply ('2-44 PV') reads two-ply; "
         "a dash that could be denier over filaments ('150-72', '40-60') stays held",
         bool(r("150-72 x 40", cot)["held"]) and bool(r("40-60 x 40", cot)["held"]) and
         not r("2/36 PV-2/36 PV", "65% Polyester 35% Viscose")["held"]
         and _w(r("2/36 PV-2/36 PV", "65% Polyester 35% Viscose"))["weft"].startswith("2/36s")
         and any("Dash between two counts" in x and "costed on the first" in x for x in r("2/36 PV-2/36 PV", "65% Polyester 35% Viscose")["remarks"])
         and not dash_one["held"] and _ne(dash_one, "warp") == 40 and asm(dash_one) and "costed on the first, 40s" in dash_one["warp"][0]["remark"]
         and _ne(r("2-44 PV x 2-44 PV", "65% Polyester 35% Viscose"), "warp") == 22),
        ("Q14: a count only partly read fails with its reason, never a guess",
         r("36 qq7 x 36")["held"] == ["Count not fully read: '36 qq7'"] and r("30s+ x 40")["held"] == ["Count not fully read: '30s+'"]),
        ("Q17: a knit is skipped (woven only)", r("40x40", cot, construction="Single jersey knit")["knit"] and r("40x40 knit")["knit"]),
        ("No count, or a weight in the count column, is not costed (nothing to read), with its reason",
         r("TBC")["held"] == ["No count given"] and r("120 grams")["held"] == ["Not a count: '120 grams'"]),
        # the paths
        ("PLM path (TC-F3 look-alike): '60 L' on linen costs as 60 lea = Ne 21.43, not Ne 60",
         why_f3 is None and tcf3["Warp count system"] == "Lea (linen)" and tcf3["Warp count"] == 60
         and round(tcf3["Warp yarn lines"][0]["ne"], 2) == 21.43),
        ("PLM path: '+' with no ratio is costed on an equal split, 'Ask ratio' in its remarks; with a ratio each yarn costs on its share, said",
         plus_po is not None and why_po is None and [ln["share"] for ln in plus_po["Warp yarn lines"]] == [0.5, 0.5]
         and any("Ask ratio" in x for x in plus_po["Count remarks"]) and why_rp is None and ratio_po["Warp yarn"] == cot_po["Warp yarn"]
         and any("Several yarns: 40s 98% + 2/80s 2%, each costed on its share" in x for x in ratio_po["Count remarks"])
         and [ln["share"] for ln in ratio_po["Warp yarn lines"]] == [0.98, 0.02]),
        ("PLM path to the costing: an 'Ask ratio' line costs, its remark in the costing's Remarks linked to the count ratio",
         isinstance(masters_cost, dict) and any("Ask ratio" in x["text"] and x["link"] == "count_ratio" for x in masters_cost.get("remarks") or [])),
        ("PLM cotton path: CM40 and 2/80s find the plain cotton yarns as before", cot_po is not None and cot_po["Warp yarn"] and cot_po["Weft yarn"]),
        ("Mill sheet path: one reader; '40+2/80 (98/2)' carries its two lines in the choices, with the remark",
         not problems and sel["Warp yarn"] and any("Several yarns" in x for x in notes) and len(sel["Warp yarn lines"]) == 2),
        ("Mill sheet path: '30s+20s' with no ratio is costed (equal split, 'Ask ratio' in its notes); a partly read count fails with its reason",
         not any("Ask ratio" in x for x in problems_h) and sel_h.get("Warp yarn") and any("Ask ratio" in x for x in notes_h)
         and [ln["share"] for ln in sel_h["Warp yarn lines"]] == [0.5, 0.5]
         and any("Count not fully read: '40 xyz7'" in x for x in problems_p) and "Warp yarn" not in sel_p),
        ("Mill sheet count_parts and the Warp yarn mix go through the reader",
         mill_sheet.count_parts("40+2/80 (98/2)") == ["40s", "2/80s"] and mill_sheet.count_parts("40x40") is None
         and [x["line"]["share"] for x in cost_table.read_warp_mix("40+2/80 (98/2)")] == [0.98, 0.02]),
        ("Yarn list import: '60 L' on a linen composition is the same yarn as '60 Lea'",
         yarn_list.match_key("Linen", "60 L") == yarn_list.match_key("Linen", "60 Lea")
         and yarn_list.match_key("Cotton", "60 L") != yarn_list.match_key("Linen", "60 L")),
        ("blends.read_count names a side's lead yarn; '60 L' with no linen reads Ne 60 (assumed); a wool count reads as Nm (Q5)",
         blends.read_count("60 L")["ne"] == 60 and abs(blends.read_count("2/52", wool)["ne"] - 26 / 1.6934) < 0.01
         and round(blends.read_count("60 L", lin)["ne"], 2) == 21.43 and blends.read_count("30/1+26NML")["value"] == 30),
        # the cold review of 15 Dec 2026
        ("An explicit 's' is Ne: a later D or L is costed as Ne, never denier or lea ('40s D', '40s L' on linen), 'Two count systems' said; "
         "'30s/40D' keeps its core",
         not r("40s D x 40s")["held"] and _ne(r("40s D x 40s"), "warp") == 40 and asm(r("40s D x 40s"))
         and r("40s D x 40s")["warp"][0]["remark"].startswith("Two count systems ('s' and 'D')")
         and not r("40s L x 40s", lin)["held"] and _ne(r("40s L x 40s", lin), "warp") == 40
         and counts.read_one("30s/40D")["lines"][0]["core_denier"] == 40 and _ne(r("60S LEA x 60S LEA"), "warp") == 21.43),
        ("'w/' (with) is not wool: 'Cotton w/ Lycra 2/40' reads 2/40; 'P/W' still wool",
         not counts.has_wool("Cotton w/ Spandex") and counts.has_wool("P/W 70/30")
         and yarn_prices.read_name("Cotton w/ Lycra 2/40")[1] == "2/40"),
        ("'2/150D' keeps its ply: Ne = 5315 / 150 / 2, the yarn named 2/150D",
         _ne(r("2/150D x 2/150D"), "warp") == round(5315 / 150 / 2, 2) and blends.norm_count(blends.read_count("2/150D")) == "2/150D"
         and _ne(r("2/70D x 70D"), "warp") == round(5315 / 140, 2)),
        ("A ply is a whole number: '1.5/40' does not read", r("1.5/40 x 40")["held"] == ["Count not fully read: '1.5/40'"]),
        ("Ply in words ('2 ply', 'Dbl', 'TFO', 'D/F') is costed as the count on two plies (2/40s = Ne 20), assumed and said",
         all(not r(t)["held"] and _ne(r(t), "warp") == 20 and asm(r(t)) and r(t)["warp"][0]["remark"].startswith("Ply in words")
             and r(t)["warp"][0]["link"] == "count_breakup" for t in ("40 (2 ply) x 40", "40s Dbl x 40s", "40s D/F x 40s"))
         and _ne(r("20s TFO x 20s"), "warp") == 10),
        ("Ply in words: '3 ply' is three plies; a ply word beside a ply written ('2/40 TFO') is not counted twice; a ply word alone "
         "('D/F') has no count: not costed, with its reason",
         _ne(ply3, "warp") == 13.33 and _ne(ply_twice, "warp") == 20 and "not counted twice" in ply_twice["warp"][0]["remark"]
         and any("Ply written in words" in h and "no count" in h for h in r("D/F")["held"])),
        ("A coverage '3/1' (a weave) is no ratio; '3/1 ends' and '- 2/1' are",
         counts._ratio_of("3/1", two) is None and counts._ratio_of("3/1 ends", two) == [75.0, 25.0]
         and [round(x) for x in counts._ratio_of("a - 2/1", two)] == [67, 33]),
        ("read_one(NaN) is blank, '(40)' reads 40",
         counts.read_one(float("nan"))["held"] == "No warp count given" and counts.read_one("(40)")["lines"][0]["ne"] == 40),
        ("The 'understood' JSON stays valid under 4000 characters: the assumed list is shortened first",
         len(long_u) <= 4000 and json.loads(long_u)["warp"] == "40s" and json.loads(long_u)["assumed"]),
        ("Warp yarn mix reads with the fabric's content: '60 L' on linen is lea",
         round(cost_table.read_warp_mix("60 L 50% + 40 Lea 50%", lin)[0]["single"], 2) == 21.43),
    ]
    checks += c_counts(m)
    ok = True
    for name_, good in checks:
        ok &= bool(good)
        print(f"  {name_}: {'OK' if good else 'MISMATCH'}")
    print("Count reader", "OK" if ok else "MISMATCH")
    return ok


def c_style(m):
    """The made-up master with its cotton counts written as GP's yarn list of 14 Dec 2026 writes them: '40C', '12c', '2/60C',
    '2/82C Siro' (the seed wrote '40S', '2/60', '82/2 Siro')."""
    import re
    y = m["Yarn_Rates"].copy()

    def c(row):
        t = str(row["Count"])
        if not str(row["Blend"]).startswith("Cotton"):
            return t
        t = re.sub(r"^(\d+)S$", lambda g: g.group(1) + ("c" if g.group(1) == "12" else "C"), t)
        t = re.sub(r"^(\d+)/2$", r"2/\1C", t)
        t = re.sub(r"^2/(\d+)$", r"2/\1C", t)
        return re.sub(r"^(\d+)/2 Siro$", r"2/\1C Siro", t)
    y["Count"] = y.apply(c, axis=1)
    return dict(m, Yarn_Rates=y)


def c_counts(m):
    """18 Dec 2026: the yarn list of 14 Dec writes cotton counts '40C', '2/60C'; every 'C' count stopped matching a purchase line's
    count ("Yarn count missing from the rate list" on plain cotton). Each count is read by the one count reader now
    (masters.count_of), so a 'C' master maps, prices and costs exactly as an 'S' one."""
    import blends
    import masters
    import mill_sheet
    import pilot
    mc = c_style(m)
    counts_c = dict(zip(mc["Yarn_Rates"]["Yarn key"], mc["Yarn_Rates"]["Count"]))
    ctx, ctx_c = pilot.inputs_context(m), pilot.inputs_context(mc)
    spec = _spec("40", "2/80", "100% Cotton")
    sel, why = pilot.fabric_inputs("MUC40", spec, ctx, 1500)
    sel_c, why_c = pilot.fabric_inputs("MUC40", spec, ctx_c, 1500)
    return [
        ("A 'C' yarn list ('40C', '12c', '2/60C', '2/82C Siro') is the made-up one rewritten",
         counts_c["Cotton 40S"] == "40C" and counts_c["Cotton 12S"] == "12c" and counts_c["Cotton 60/2"] == "2/60C"
         and counts_c["Cotton 82/2 Siro"] == "2/82C Siro" and counts_c["Cotton Melange Ecru 40S"] == "40C"),
        ("Counts read alike: '40S' '40s' '40C' '40' are singles 40; '2/60' '60/2' '2/60C' ply 60; '82/2 Siro' '2/82C Siro' a Siro 82; "
         "'30 KD CMPT', '40C Mel', '20c MC', '2/40 Grindle', '60C+30DSpx' are yarns of their own (no plain count)",
         all(masters.count_of(t) == ("single", 40) for t in ("40S", "40s", "40C", "40"))
         and all(masters.count_of(t) == ("ply", 60) for t in ("2/60", "60/2", "2/60C"))
         and all(masters.count_of(t) == ("siro", 82) for t in ("82/2 Siro", "2/82C Siro"))
         and all(masters.count_of(t) is None for t in ("30 KD CMPT", "40C Mel", "20c MC", "2/40 Grindle", "60C+30DSpx", "", None))),
        ("A purchase line's count finds the same yarn on a 'C' list as on an 'S' list (every count, plies and Siro too)",
         pilot.yarn_lookup(mc) == pilot.yarn_lookup(m) and len(pilot.yarn_lookup(m)) >= 15),
        ("A plain cotton 40 x 2/80 purchase is costed on a 'C' list (was 'Yarn count missing from the rate list')",
         why is None and why_c is None and sel_c["Warp yarn"] == sel["Warp yarn"] == "Cotton 40S"
         and sel_c["Weft yarn"] == sel["Weft yarn"] == "Cotton 2/80"),
        ("A blend's cotton reference, a mill sheet's count and the '40s quality' check read a 'C' list alike",
         blends.cotton_ref(mc, 40)["key"] == blends.cotton_ref(m, 40)["key"] == "Cotton 40S"
         and mill_sheet._yarn("40", mc["Yarn_Rates"])[0] == mill_sheet._yarn("40", m["Yarn_Rates"])[0] == "Cotton 40S"
         and mill_sheet._yarn("2/60", mc["Yarn_Rates"])[0] == "Cotton 60/2"
         and masters.is_40s("40C") and masters.is_40s("40s") and not masters.is_40s("2/40C") and not masters.is_40s("40C Mel")),
    ]
