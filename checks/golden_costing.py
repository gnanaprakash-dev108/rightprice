"""The golden costing set (part F0, 3 Dec 2026): about thirty made-up woven constructions covering every route (RFD /
bleached "grey", piece dyed, yarn dyed, printed, yarn-dyed print), the main weaves (plain, dobby, twills, satin), counts
from 20s to 100s and the usual widths, each with the should-cost and its break-up as the engine gave them when the set
was made (checks/fixtures/golden_costing.json). The check fails when any figure moves more than 0.5% from the file, so
a change to the engine, the rules or the rate master that moves a cost is never silent.

A change that is meant to move the costs updates the file in the same change, with a reason line:
    python checks/golden_costing.py --update --reason "GP raised Cotton 40S to Rs 360 (3 Dec 2026)"
and check_engine.py (which runs this) also fails when the file differs from origin/main's without a new reason line.
The constructions are made up (no GP data); they are costed on data/Rate_Master.xlsx, offline, as check_engine.py is.

Run: python checks/golden_costing.py           (ALL OK, or the figures that moved)"""
import datetime as dt
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FILE = os.path.join(HERE, "fixtures", "golden_costing.json")
REL = "checks/fixtures/golden_costing.json"
TOLERANCE = 0.005           # 0.5%
FLOOR = 0.05                # rupees: a line below 5 paise is compared in rupees, not in percent

if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def _c(code, route, weave, warp, weft, epi, ppi, width, **more):
    row = {"Fabric code": code, "Route": route, "Weave": weave, "Warp yarn": warp, "Weft yarn": weft,
           "EPI": epi, "PPI": ppi, "Finished width (in)": width, "Finish": "Normal"}
    if route == "Yarn Dyed":
        row.update({"Warp yarn dyeing": "Medium", "Weft yarn dyeing": "Medium"})
    if route == "Piece Dyed":
        row["Piece shade"] = "Medium"
    row.update(more)
    return row


# every route, the main weaves, counts 20s to 100s, widths 44 to 120 in: all made up, none a real fabric
CASES = [
    _c("G01-RFD-plain-20s", "RFD / Bleached", "Plain", "Cotton 20S", "Cotton 20S", 60, 56, 58),
    _c("G02-RFD-plain-40s", "RFD / Bleached", "Plain", "Cotton 40S", "Cotton 40S", 132, 72, 58),
    _c("G03-RFD-twill-30s", "RFD / Bleached", "Twill-2/1", "Cotton 30S", "Cotton 30S", 108, 64, 63),
    _c("G04-RFD-satin-60s", "RFD / Bleached", "Satin", "Cotton 60S", "Cotton 60S", 180, 100, 58),
    _c("G05-RFD-plain-100s", "RFD / Bleached", "Plain", "Cotton 2/100", "Cotton 2/100", 144, 80, 58),
    _c("G06-RFD-sheeting-120in", "RFD / Bleached", "Plain", "Cotton 40S", "Cotton 40S", 120, 96, 120),
    _c("G07-PD-plain-40s", "Piece Dyed", "Plain", "Cotton 40S", "Cotton 40S", 132, 72, 58),
    _c("G08-PD-twill-20s", "Piece Dyed", "Twill-3/1", "Cotton 20S", "Cotton 16S", 108, 56, 58),
    _c("G09-PD-twill22-30s", "Piece Dyed", "Twill-2/2", "Cotton 30S", "Cotton 30S", 120, 70, 60),
    _c("G10-PD-satin-50s", "Piece Dyed", "Satin", "Cotton 50S", "Cotton 50S", 170, 96, 58),
    _c("G11-PD-dobby-60s", "Piece Dyed", "Dobby", "Cotton 60S", "Cotton 60S", 160, 92, 58, **{"Dobby shafts": "9 to 12"}),
    _c("G12-PD-dark-twill-12s", "Piece Dyed", "Twill-3/1", "Cotton 12S", "Cotton 12S", 72, 44, 58, **{"Piece shade": "Dark"}),
    _c("G13-PD-light-plain-44in", "Piece Dyed", "Plain", "Cotton 40S", "Cotton 40S", 124, 64, 44, **{"Piece shade": "Light"}),
    _c("G14-YD-plain-40s", "Yarn Dyed", "Plain", "Cotton 40S", "Cotton 40S", 132, 84, 58),
    _c("G15-YD-dobby-40s", "Yarn Dyed", "Dobby", "Cotton 40S", "Cotton 40S", 132, 84, 58, Pattern="Check"),
    _c("G16-YD-oxford-30s", "Yarn Dyed", "Oxford", "Cotton 30S", "Cotton 20S", 112, 52, 58, Pattern="Solid"),
    _c("G17-YD-twill-50s", "Yarn Dyed", "Twill-2/1", "Cotton 50S", "Cotton 50S", 148, 92, 58, Pattern="Stripe"),
    _c("G18-YD-plain-60s", "Yarn Dyed", "Plain", "Cotton 60S", "Cotton 60S", 150, 96, 58, Pattern="Check"),
    _c("G19-YD-plain-100s", "Yarn Dyed", "Plain", "Cotton 2/100", "Cotton 2/100", 144, 86, 58, Pattern="Check"),
    _c("G20-YD-chambray-24s", "Yarn Dyed", "Plain", "Cotton 24S", "Cotton 24S", 92, 64, 58,
       **{"Weft (yarn dyed)": "Undyed", "Weft yarn dyeing": "Undyed"}),
    _c("G21-YD-dark-dobby-top-beam", "Yarn Dyed", "Dobby", "Cotton 50S", "Cotton 50S", 160, 96, 58,
       **{"Warp yarn dyeing": "Dark", "Weft yarn dyeing": "Dark", "Dobby shafts": "13 and above", "Top beam": "Yes"}),
    _c("G22-YD-light-satin-60x60", "Yarn Dyed", "Satin", "Cotton 60S", "Cotton 60S", 176, 100, 60,
       **{"Warp yarn dyeing": "Light", "Weft yarn dyeing": "Light"}),
    _c("G23-YD-small-order", "Yarn Dyed", "Plain", "Cotton 40S", "Cotton 40S", 132, 84, 58, **{"Order size": "Below 1,000 m"}),
    _c("G24-PR-plain-40s-rotary", "Printed", "Plain", "Cotton 40S", "Cotton 40S", 132, 72, 58, Pattern="Print", **{"Print method": "Rotary"}),
    _c("G25-PR-twill-30s-rotary", "Printed", "Twill-2/1", "Cotton 30S", "Cotton 30S", 108, 64, 58, Pattern="Floral", **{"Print method": "Rotary"}),
    _c("G26-PR-satin-60s-digital", "Printed", "Satin", "Cotton 60S", "Cotton 60S", 180, 100, 58, Pattern="Print", **{"Print method": "Digital"}),
    _c("G27-PR-voile-100s-digital", "Printed", "Plain", "Cotton 2/100", "Cotton 2/100", 100, 90, 44, Pattern="Geometric", **{"Print method": "Digital"}),
    _c("G28-YDP-plain-40s-rotary", "Yarn Dyed", "Plain", "Cotton 40S", "Cotton 40S", 132, 84, 58, Pattern="Print", **{"Print method": "Rotary"}),
    _c("G29-YDP-dobby-50s-digital", "Yarn Dyed", "Dobby", "Cotton 50S", "Cotton 50S", 148, 92, 58, Pattern="Print", **{"Print method": "Digital"}),
    _c("G30-YD-finish-LA-ETI", "Yarn Dyed", "Twill-2/1", "Cotton 40S", "Cotton 40S", 136, 90, 57, Finish="F- LA + ETI"),
    _c("G31-PD-rapier-tier2", "Piece Dyed", "Twill-2/1", "Cotton 30S", "Cotton 30S", 108, 64, 58, **{"Loom type": "Rapier", "Mill tier": "Tier 2"}),
    _c("G32-RFD-ratecard-qty", "RFD / Bleached", "Plain", "Cotton 50S", "Cotton 50S", 144, 80, 58, **{"Rate card quantity": "Above 6,000 m"}),
    # GP's cost table (14 Dec 2026): a stripe with an undyed weft, part-dyed sides, a dyed print ground, the other weave types
    _c("G33-YD-stripe-half-warp", "Yarn Dyed", "Plain", "Cotton 40S", "Cotton 40S", 132, 84, 58, Pattern="Stripe", **{"Warp dyed %": 50}),
    _c("G34-PR-dyed-ground", "Printed", "Plain", "Cotton 40S", "Cotton 40S", 132, 72, 58, Pattern="Print",
       **{"Print ground": "Dyed", "Piece shade": "Dark", "Print method": "Discharge"}),
    _c("G35-PD-jacquard-40s", "Piece Dyed", "Jacquard", "Cotton 40S", "Cotton 40S", 140, 90, 58),
    _c("G36-RFD-double-cloth", "RFD / Bleached", "Double Weave", "Cotton 40S", "Cotton 40S", 120, 100, 58),
    _c("G37-PD-corduroy-16s", "Piece Dyed", "Corduroy", "Cotton 16S", "Cotton 16S", 64, 160, 58),
    # GP, 15 Dec 2026: several yarns on a side (each its share of the ends or picks, D-10), the stripe's weft toggle (Q6), cost on
    # weight (Q9)
    _c("G38-YD-warp-mix-50-50", "Yarn Dyed", "Dobby", "Cotton 40S", "Cotton 40S", 132, 84, 58, Pattern="Check",
       **{"Warp yarn mix": "40s 50% + 2/80 50%"}),
    _c("G39-YD-warp-mix-65-35", "Yarn Dyed", "Dobby", "Cotton 40S", "Cotton 40S", 132, 84, 58, Pattern="Check",
       **{"Warp yarn mix": "40s 65% + 30s 35%"}),
    _c("G40-PD-warp-mix-two-bands", "Piece Dyed", "Plain", "Cotton 12S", "Cotton 30S", 72, 60, 58, **{"Warp yarn mix": "12s 50% + 60s 50%"}),
    _c("G41-YD-weft-mix", "Yarn Dyed", "Plain", "Cotton 40S", "Cotton 40S", 132, 84, 58, Pattern="Check", **{"Weft yarn mix": "40s 70% + 30s 30%"}),
    _c("G42-YD-stripe-weft-dyed", "Yarn Dyed", "Twill-2/1", "Cotton 50S", "Cotton 50S", 148, 92, 58, Pattern="Stripe", **{"Weft (yarn dyed)": "Dyed"}),
    _c("G43-PD-cost-on-weight", "Piece Dyed", "Plain", "Cotton 40S", "Cotton 40S", None, None, 58, **{"GSM on the spec sheet": 135, "Cost on weight": "Yes"}),    # as Create cost marks it
]


def figures(row, m):
    """What the file keeps of one costing: the total, per kg, GSM, each cost group and each line, in rupees a metre."""
    import masters
    r = masters.cost(row, m)
    out = {"total_per_m": r["total_per_m"], "per_kg": r["per_kg"], "gsm": r["gsm"]}
    for b in r["buckets"]:
        out[f"group: {b['name']}"] = b["amount"]
        for line in b["lines"]:
            out[f"line: {b['name']} / {line['name']}"] = line["amount"]
    return {k: round(float(v), 4) for k, v in out.items()}


def _master():
    os.environ.pop("DATABASE_URL", None)        # offline: data/Rate_Master.xlsx, as check_engine.py
    import masters
    return masters.load()


def compute():
    m = _master()
    return {row["Fabric code"]: figures(row, m) for row in CASES}


def moved(want, got):
    """[(case, figure, expected, now)] for each figure that moved more than the tolerance, or appeared or went."""
    out = []
    for case in sorted(set(want) | set(got)):
        a, b = want.get(case), got.get(case)
        if a is None or b is None:
            out.append((case, "(the case)", a is not None, b is not None))
            continue
        for k in sorted(set(a) | set(b)):
            x, y = a.get(k), b.get(k)
            if x is None or y is None:
                out.append((case, k, x, y))
            elif abs(y - x) > max(FLOOR if abs(x) < 10 else 0, abs(x) * TOLERANCE):
                out.append((case, k, x, y))
    return out


def load():
    with open(FILE, encoding="utf8") as f:
        return json.load(f)


def save(got, reason, old=None):
    reasons = list((old or {}).get("reasons", []))
    reasons.append({"date": dt.date.today().isoformat(), "why": reason})
    doc = {"note": "Expected should-cost (Rs a metre) and break-up of the golden costing set; made-up constructions. Change only with "
                   "python checks/golden_costing.py --update --reason \"...\" (a reason line each time).",
           "tolerance": TOLERANCE, "reasons": reasons,
           "cases": [{"row": row, "expected": got[row["Fabric code"]]} for row in CASES]}
    with open(FILE, "w", encoding="utf8") as f:
        json.dump(doc, f, indent=1, sort_keys=False)
        f.write("\n")


def _main_version():
    """The file as origin/main has it (None: no git, no origin/main, or not there yet)."""
    try:
        out = subprocess.run(["git", "show", f"origin/main:{REL}"], cwd=ROOT, capture_output=True, text=True, timeout=20)
        return json.loads(out.stdout) if out.returncode == 0 else None
    except Exception:
        return None


def run(verbose=True):
    """The check: True when every figure is within 0.5% of the file, and a file changed since origin/main says why."""
    ok = True
    doc = load()
    want = {c["row"]["Fabric code"]: c["expected"] for c in doc["cases"]}
    rows = {c["row"]["Fabric code"]: c["row"] for c in doc["cases"]}
    if rows != {r["Fabric code"]: r for r in CASES}:
        print("  Golden set: the constructions in the file are not this script's CASES: run --update with a reason")
        ok = False
    got = compute()
    bad = moved(want, got)
    for case, k, x, y in bad[:40]:
        print(f"  Golden set MOVED: {case} {k}: {x} -> {y}")
    ok &= not bad
    main = _main_version()
    if main is not None and main != doc and len(doc.get("reasons", [])) <= len(main.get("reasons", [])):
        print("  Golden set: the file differs from origin/main's without a new reason line (use --update --reason)")
        ok = False
    groups = {k for c in want.values() for k in c if k.startswith("group: ")}
    routes = {r["Route"] for r in CASES}
    if verbose:
        print(f"  Golden costing set: {len(want)} constructions, routes {sorted(routes)}, {len(groups)} cost groups each, "
              f"tolerance {TOLERANCE:.1%}: {'OK' if ok else 'MISMATCH'}")
    return ok


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--update" in args:
        if "--reason" not in args or args.index("--reason") + 1 >= len(args) or not args[args.index("--reason") + 1].strip():
            raise SystemExit("--update needs --reason \"why the costs move\"")
        old = load() if os.path.exists(FILE) else None
        save(compute(), args[args.index("--reason") + 1].strip(), old)
        print(f"Written {REL}")
        sys.exit(0)
    good = run()
    print("ALL OK" if good else "SOMETHING FAILED")
    sys.exit(0 if good else 1)
