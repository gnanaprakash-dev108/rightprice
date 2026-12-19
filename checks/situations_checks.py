"""GP's path finder (R8, 15 Dec 2026): the one map of the 64 costing situations (situations.py) and which of them a costing
follows; GP's 24 elements (16 Dec 2026), E1 to E24 in page order, each covering its situations. Names only: no figure moves (Qlty-1 on the made-up master is checked in check_engine.py). Run by check_engine.py."""
import json

import masters
import situations


def run(m):
    cat = situations.catalogue()
    ids = [f"S{s['s']}" for s in cat["list"]]
    staged = [i for st in cat["stages"] for i in st["ids"]]
    q1 = masters.cost(masters.EXAMPLE_ROW, m)
    q1_on = situations.of_costing(masters.EXAMPLE_ROW, q1)
    q1_lines = situations.for_lines(q1, q1_on)
    els = cat["elements"]
    q1_el = situations.elements_of(q1_on)
    two = dict(masters.EXAMPLE_ROW, **{"Warp yarn lines": json.dumps([
        {"yarn": "Cotton 40S", "count": "40", "system": "English count (Ne)", "ply": 1, "ne": 40, "fibre": "Cotton", "share": 66.7},
        {"yarn": "Cotton 30S", "count": "30", "system": "English count (Ne)", "ply": 1, "ne": 30, "fibre": "Cotton", "share": 33.3}])})
    r2 = masters.cost(two, m)
    two_on = situations.of_costing(two, r2)
    # a mix of a 2-ply yarn written back as yarn lines (as New cost's Count and Dyed coverage breakups do) keeps its ply: the
    # sizing band and the cost stay (the cold review of 16 Dec 2026: a lost ply moved 2/80 to a single 40s band)
    mix = dict(masters.EXAMPLE_ROW, **{"Warp yarn mix": "40s 50% + 2/80 50%"})
    rm = masters.cost(mix, m)
    back = dict(masters.EXAMPLE_ROW, **{"Warp yarn lines": json.dumps([
        {"yarn": x["yarn"], "ne": x["ne"], "ply": x.get("plies") or 1, "share": round(x["share"] * 100, 2)} for x in rm["warp_lines"]])})
    rb = masters.cost(back, m)
    checks = [
        ("64 situations, S1 to S64 in the path finder's order (0.1 is S1, 1.1 is S4, 8.6 is S64), each in one of the six stages once",
         ids == [f"S{n}" for n in range(1, 65)] and sorted(staged) == list(range(1, 65)) and len(cat["stages"]) == 6
         and situations.situation_of("0.1") == "S1" and situations.situation_of("1.1") == "S4" and situations.situation_of("8.6") == "S64"),
        ("Each situation says whether it can be changed in New cost; most can", sum(1 for s in cat["list"] if s["can_change"]) >= 30),
        ("Qlty-1 follows one count a side (S4), the warp yarn's rate (S23), yarn dyeing (S28) and the overhead setting (S56); Weft yarn names S23",
         all(s in q1_on for s in ("S4", "S23", "S28", "S56")) and "S23" in q1_lines.get("Warp yarn", {}).get("s", [])
         and "S23" in q1_lines.get("Weft yarn", {}).get("s", [])),
        ("A cost line points at the rates it uses (indices into rates_used)",
         all(0 <= i < len(q1["rates_used"]) for v in q1_lines.values() for i in v["rates"]) and q1_lines["Warp yarn"]["rates"]),
        ("A warp of two yarns follows several yarns a side (S6), not one count (S4)", "S6" in two_on and "S4" not in two_on and len(r2["warp_lines"]) == 2),
        ("A warp mix with a 2-ply yarn, written back as yarn lines with each line's plies, costs the same (the ply is kept)",
         [x.get("plies") for x in rm["warp_lines"]] == [1, 2] and abs(rb["total_per_m"] - rm["total_per_m"]) < 0.005),
        ("24 elements, E1 to E24 in page order over the six stages; each of the 64 situations in exactly one (S1 in E1, S23 in E11, "
         "S64 in E23, S3 in E24)",
         [x["e"] for x in els["list"]] == list(range(1, 25)) and [i for st in els["stages"] for i in st["ids"]] == list(range(1, 25))
         and sorted(int(s[1:]) for x in els["list"] for s in x["situations"]) == list(range(1, 65))
         and [situations.element_of(s) for s in ("S1", "S23", "S64", "S3")] == ["E1", "E11", "E23", "E24"]),
        ("An element's status: built when all its situations are handled, not built when none, else partly; every element opens "
         "its panel (GP, 19 Dec 2026: its figures for this fabric and Add to this fabric, never Coming soon)",
         els["list"][4]["status"] == "built" and els["list"][2]["status"] == "not" and els["list"][10]["status"] == "partly"
         and all(x["can_change"] for x in els["list"]) and els["list"][10]["rates"] == ["Yarn_Rates"]
         and {f["e"] for f in els["own"]["figures"]} >= {2, 11, 12, 13, 14, 15, 16, 18, 20, 21, 22}),
        ("Qlty-1's elements: one count a side (E5), its yarn price (E11), yarn dyeing (E12) and the overhead (E21); its Warp yarn "
         "line names E11; a remark's S-number reads as its element",
         all(e in q1_el for e in ("E5", "E11", "E12", "E21")) and "E11" in situations.elements_list(q1_lines["Warp yarn"]["s"])
         and situations.element_of("S7") == "E7" and situations.element_of("E7") == "E7" and situations.element_of("S99") is None),
        ("Reading the situations moves no figure", abs(masters.cost(masters.EXAMPLE_ROW, m)["total_per_m"] - q1["total_per_m"]) < 1e-9),
    ]
    ok = True
    for name, good in checks:
        ok &= bool(good)
        print(f"Situations: {name}", "OK" if good else "MISMATCH")
    return ok
