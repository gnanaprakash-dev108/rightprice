"""Every element's figures for one fabric (GP, 19 Dec 2026; own_figures.py): a figure typed moves only that costing and is said
in the Remarks; blank is the rate card's; an added cost is its own line on the price; out of range is refused in words; the rate
master is never changed. On the made-up master (Qlty-1 = Rs 198.48). Run by check_engine.py."""
import json

import masters
import own_figures
import situations


def run(m):
    ex = masters.EXAMPLE_ROW
    base = masters.cost(ex, m)
    blank = masters.cost(dict(ex, **{f["key"]: "" for f in own_figures.OWN}, **{own_figures.ADDED: ""}), m)
    crimp = masters.cost(dict(ex, **{"Own warp crimp (%)": 8}), m)
    after = masters.cost(ex, m)
    over = masters.cost(dict(ex, **{"Own overhead (%)": 10, "Own sizing (Rs/kg)": 100}), m)
    adds = json.dumps([{"e": "E3", "rs": 2.5, "note": "density stripes"}, {"e": "E10", "rs": 1, "note": "slub"}])
    add = masters.cost(dict(ex, **{own_figures.ADDED: adds}), m)
    lines = {ln["name"]: ln for b in add["buckets"] for ln in b["lines"]}
    applies = situations.of_costing(ex, add)
    by_line = situations.for_lines(add, applies)
    shared = masters.cost(dict(ex, **{"Own overhead (%)": 10, "Own warp yarn wastage (%)": 9}), m)
    const = {c["name"]: c for c in crimp["constants"]}
    q = round(base["total_per_m"], 2)

    def refused(sel):
        try:
            own_figures.check(sel, {})
            masters.cost(dict(ex, **sel), m)
        except ValueError as e:
            return str(e)
        return ""

    ok = True
    for name, good in [
        ("Qlty-1 with nothing typed stays Rs 198.48; blank boxes are the rate card's", q == 198.48 and abs(blank["total_per_m"] - base["total_per_m"]) < 1e-9),
        ("A warp crimp typed (8%) moves this costing only: its constant says so, the Remarks say 'Typed for this fabric: warp crimp "
         "8% (rate card 5%)', the next costing is the rate card's again",
         crimp["total_per_m"] > base["total_per_m"] and abs(const["Warp crimp"]["value"] - 0.08) < 1e-12
         and const["Warp crimp"]["source"].startswith(own_figures.TYPED)
         and any(r["text"] == "Typed for this fabric: warp crimp 8% (rate card 5%)" and r["link"] == "own" for r in crimp["remarks"])
         and abs(after["total_per_m"] - base["total_per_m"]) < 1e-9),
        ("The panel's figures: used and rate card for each (warp crimp 8 against 5, typed; overhead 6, not typed)",
         crimp["own"]["Own warp crimp (%)"] == {"e": 2, "used": 8.0, "card": 5.0, "typed": True, "source": own_figures.TYPED}
         and crimp["own"]["Own overhead (%)"]["used"] == 6.0 and not crimp["own"]["Own overhead (%)"]["typed"]),
        ("Overhead 10% and sizing Rs 100/kg typed: the overhead line is 10% of base, the sizing line at Rs 100/kg",
         abs(next(ln for b in over["buckets"] for ln in b["lines"] if ln["name"] == "Mill overhead")["amount"] - over["base"] * 0.10) < 1e-9
         and "Rs 100/kg" in next(ln for b in over["buckets"] for ln in b["lines"] if ln["name"] == "Sizing")["calc"]),
        ("Two costs added (E3, E10): each its own line, not marked up, the price up by the two less nothing else; E3 is in the fabric",
         abs(lines["E3 Unusual density: density stripes"]["amount"] - 2.5) < 1e-12 and abs(lines["E10 Special yarns: slub"]["amount"] - 1) < 1e-12
         and abs(add["total_per_m"] - base["total_per_m"] - 3.5) < 1e-9
         and situations.elements_list(by_line["E3 Unusual density: density stripes"]["s"]) == ["E3"]
         and "E3" in situations.elements_of(applies)),
        ("Out of range is refused in words: a crimp of 45%, an added cost with no note, an element E30",
         "Warp crimp for this fabric is from 0 to 30%" in refused({"Own warp crimp (%)": 45})
         and "say in a few words" in refused({own_figures.ADDED: json.dumps([{"e": "E3", "rs": 1, "note": ""}])})
         and "not an element" in refused({own_figures.ADDED: json.dumps([{"e": "E30", "rs": 1, "note": "x"}])})),
        ("A note with < > & or \" is refused in words (it becomes a cost line's name); 21 added costs are refused, 20 are not",
         'cannot hold < > & or "' in refused({own_figures.ADDED: json.dumps([{"e": "E3", "rs": 1, "note": "<img src=x onerror=alert(1)>"}])})
         and "cannot hold" in refused({own_figures.ADDED: json.dumps([{"e": "E3", "rs": 1, "note": "dyeing & finishing"}])})
         and "At most 20 costs" in refused({own_figures.ADDED: json.dumps([{"e": "E3", "rs": 1, "note": f"n{i}"} for i in range(21)])})
         and refused({own_figures.ADDED: json.dumps([{"e": "E3", "rs": 1, "note": f"n{i}"} for i in range(20)])}) == ""),
        ("A warp yarn price override is checked here too (1 to 5,000 Rs/kg): 6,000 and 0.5 refused in words, 410 not",
         "Warp yarn price for this fabric is from 1 to 5,000 Rs/kg" in refused({"Warp yarn price override": 6000})
         and "Weft yarn price for this fabric is from 1 to 5,000" in refused({"Weft yarn price override": 0.5})
         and refused({"Warp yarn price override": 410}) == ""),
        ("Overhead 10% and warp yarn wastage 9% typed: Rates used's shared entries show the typed figures, never the rate card's beside them",
         next(u for u in shared["rates_used"] if u["Item"] == "Overhead, margin, weaving wastage")["Value"]
         == "wastage 6.5%, overhead 10% (typed for this fabric), margin 7.0%"
         and next(u for u in shared["rates_used"] if u["Item"] == "Yarn and process wastage")["Value"].startswith("warp 9% (typed for this fabric), weft ")
         and next(u for u in shared["rates_used"] if u["Item"] == "Mill tier")["Value"].startswith("overhead 10% (typed for this fabric)")),
        ("The Log's words for added costs", own_figures.say_added(adds) == "E3 density stripes Rs 2.5/m; E10 slub Rs 1/m"),
        ("The rate master is not changed by any of it", round(masters.cost(ex, m)["total_per_m"], 2) == 198.48),
    ]:
        ok &= bool(good)
        print(f"Own figures: {name}", "OK" if good else "MISMATCH")
    return ok
