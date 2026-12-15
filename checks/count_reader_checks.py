"""The one count reader (counts.py; GP's answers of 15 Dec 2026, dec15-decisions.md D-8, D-9, D-16): every golden-set pattern
and every hold, on made-up look-alikes only (rule 4: never GP's own strings), and each path wired to it (the PLM / purchase-order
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
    sel_h, problems_h, _ = mill_sheet.to_inputs(dict(sheet, Warp="30s+20s"), m)
    sel_p, problems_p, _ = mill_sheet.to_inputs(dict(sheet, Warp="40 xyz7"), m)
    two = counts.read_one("30s+20s")["lines"]
    long_u = quote_job.understood_json({"warp": "40s", "weft": "40s", "width_in": 58, "route": "Piece Dyed", "weave": "Plain",
                                        "finish": "Normal", "pattern": "Solid",
                                        "assumed": [f"Made-up remark {i} \"quoted\" " + "é" * 90 for i in range(60)]})
    weigh = [(ln, kg) for ln, kg in zip(solved["warp"] + solved["weft"], (0.0135, 0.0156, 0.02))]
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
        ("'L' after a count on a content with no linen is held, never Ne and never Lycra; 'LY' stays a stretch word",
         r("50 L x 50 L", cot)["held"] and not r("30 LY x 30", cel)["held"] and counts.is_stretch(r("30 LY x 30", cel)["warp"][0])),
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
        ("Q4: '+' with no ratio and no coverage or composition answer is held, 'Ask ratio'",
         any(h.startswith("Ask ratio") for h in sep_yarn["held"]) and all(ln["remark"] == "Ask ratio" for ln in sep_yarn["warp"])),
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
        ("Q5: a bare 2/xx on wool with no system is held, 'GP pending: Ne or Nm'; '2/48 Nm' reads",
         any("GP pending: Ne or Nm" in h for h in r("2/52 x 2/52", wool)["held"]) and not r("2/52 Nm x 2/52 Nm", wool)["held"]),
        ("Q12: FFT, a lone M and ML on linen are held, 'GP pending'",
         all(r(t, c)["held"] and r(t, c)["warp"][0]["remark"] == "GP pending" for t, c in (("36 FFT x 36", cot), ("36 M x 36", cot), ("36 ML x 36 ML", lin)))),
        ("Q15: a dash between two full counts is held for review; a dash as ply ('2-44 PV') reads two-ply",
         any("Dash between two counts" in h for h in r("2/36 PV-2/36 PV", "65% Polyester 35% Viscose")["held"])
         and _ne(r("2-44 PV x 2-44 PV", "65% Polyester 35% Viscose"), "warp") == 22),
        ("Q14: a count only partly read fails with its reason, never a guess",
         r("36 qq7 x 36")["held"] == ["Count not fully read: '36 qq7'"] and r("30s+ x 40")["held"] == ["Count not fully read: '30s+'"]),
        ("Q17: a knit is skipped (woven only)", r("40x40", cot, construction="Single jersey knit")["knit"] and r("40x40 knit")["knit"]),
        ("No count, or a weight in the count column, is held", r("TBC")["held"] == ["No count given"] and r("120 grams")["held"]),
        # the paths
        ("PLM path (TC-F3 look-alike): '60 L' on linen costs as 60 lea = Ne 21.43, not Ne 60",
         why_f3 is None and tcf3["Warp count system"] == "Lea (linen)" and tcf3["Warp count"] == 60
         and round(tcf3["Warp yarn lines"][0]["ne"], 2) == 21.43),
        ("PLM path: '+' with no ratio is not costed, 'Ask ratio'; with a ratio it costs on its lead yarn, said",
         plus_po is None and why_po.startswith("Ask ratio") and why_rp is None and ratio_po["Warp yarn"] == cot_po["Warp yarn"]
         and any("Several yarns: costed on 40s until several-yarn costing is live" in x for x in ratio_po["Count remarks"])
         and [ln["share"] for ln in ratio_po["Warp yarn lines"]] == [0.98, 0.02]),
        ("PLM cotton path: CM40 and 2/80s find the plain cotton yarns as before", cot_po is not None and cot_po["Warp yarn"] and cot_po["Weft yarn"]),
        ("Mill sheet path: one reader; '40+2/80 (98/2)' costs on 40s with the remark, its lines in the choices",
         not problems and sel["Warp yarn"] and any("Several yarns" in x for x in notes) and len(sel["Warp yarn lines"]) == 2),
        ("Mill sheet path: a held side is not costed and says why; a partly read count fails with its reason",
         any("Ask ratio" in x for x in problems_h) and "Warp yarn" not in sel_h
         and any("Count not fully read: '40 xyz7'" in x for x in problems_p) and "Warp yarn" not in sel_p),
        ("Mill sheet count_parts and the Warp yarn mix go through the reader",
         mill_sheet.count_parts("40+2/80 (98/2)") == ["40s", "2/80s"] and mill_sheet.count_parts("40x40") is None
         and [x["line"]["share"] for x in cost_table.read_warp_mix("40+2/80 (98/2)")] == [0.98, 0.02]),
        ("Yarn list import: '60 L' on a linen composition is the same yarn as '60 Lea'",
         yarn_list.match_key("Linen", "60 L") == yarn_list.match_key("Linen", "60 Lea") and yarn_list.match_key("Cotton", "60 L") is None),
        ("blends.read_count names a side's lead yarn; a held count reads as None", blends.read_count("60 L") is None
         and round(blends.read_count("60 L", lin)["ne"], 2) == 21.43 and blends.read_count("30/1+26NML")["value"] == 30),
        # the cold review of 15 Dec 2026
        ("An explicit 's' is Ne: a later D or L is held, never denier ('40s D', '40s L' on linen); '30s/40D' keeps its core",
         r("40s D x 40s")["held"][0].startswith("'s' (Ne) and 'D'") and r("40s L x 40s", lin)["held"]
         and counts.read_one("30s/40D")["lines"][0]["core_denier"] == 40 and _ne(r("60S LEA x 60S LEA"), "warp") == 21.43),
        ("'w/' (with) is not wool: 'Cotton w/ Lycra 2/40' reads 2/40; 'P/W' still wool",
         not counts.has_wool("Cotton w/ Spandex") and counts.has_wool("P/W 70/30")
         and yarn_prices.read_name("Cotton w/ Lycra 2/40")[1] == "2/40"),
        ("'2/150D' keeps its ply: Ne = 5315 / 150 / 2, the yarn named 2/150D",
         _ne(r("2/150D x 2/150D"), "warp") == round(5315 / 150 / 2, 2) and blends.norm_count(blends.read_count("2/150D")) == "2/150D"
         and _ne(r("2/70D x 70D"), "warp") == round(5315 / 140, 2)),
        ("A ply is a whole number: '1.5/40' does not read", r("1.5/40 x 40")["held"] == ["Count not fully read: '1.5/40'"]),
        ("Ply in words ('2 ply', 'Dbl', 'TFO', 'D/F') is held with its reason",
         all(any("Ply written in words" in h for h in r(t)["held"]) for t in ("40 (2 ply) x 40", "40s Dbl x 40s", "20s TFO x 20s", "D/F", "40s D/F x 40s"))),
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
    ok = True
    for name_, good in checks:
        ok &= bool(good)
        print(f"  {name_}: {'OK' if good else 'MISMATCH'}")
    print("Count reader", "OK" if ok else "MISMATCH")
    return ok
