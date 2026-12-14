"""Writes the two made-up data files the repository carries (GP's decision, 4 Dec 2026, "Repo clean-up"):

  data/Rate_Master.xlsx                  the rate master a fresh install and the checks begin from
  inputs/Yarn_Inteliigence_Master.xlsx   the market history in hand (dated yarn rates, the yarn data for forecasts)

EVERY FIGURE AND EVERY COMPANY NAME IN THEM IS MADE UP. They have the shape of the real files (the same sheets, the same
columns and types, rates in plausible ranges) so every part of the app and every check still works on them, but no rate,
price, count or supplier is GP's. The live server never takes its rates from here: its rate master lives in its database
(masters.load(): the file is read only into a database that has no rate master at all), and a market file marked made up
is refused by the actions that would write it into a database (paths.made_up, rules/dated.market_load, the yarn data's
market_file source) unless RIGHTPRICE_MADE_UP_DATA=allow (the checks set it).

Deterministic: a fixed seed, fixed file properties, so running it twice writes the same workbooks. The workbooks carry the
mark paths.MADE_UP_MARK in their properties (keywords).

Run: python tools/make_up_masters.py            (writes both files, replacing them)
     python tools/make_up_masters.py --check    (says whether the files in the repository are what this script writes)
"""
import datetime as dt
import io
import os
import random
import sys

import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # the project folder (this script is in tools/)
sys.path.insert(0, HERE)
import blends  # noqa: E402
import cost_table  # noqa: E402
import mill_sheet  # noqa: E402
import paths  # noqa: E402
import rate_card  # noqa: E402
import yarn_seed  # noqa: E402

RATE_MASTER = os.path.join(HERE, "data", "Rate_Master.xlsx")
MARKET_FILE = os.path.join(HERE, "inputs", "Yarn_Inteliigence_Master.xlsx")
SEED = 20261204
FIXED_TIME = dt.datetime(2026, 12, 4, 0, 0, 0)
V1, PH, NS = "V1 workbook", "Placeholder", "Not set"
CAL = "Pilot calibration 23 Nov 2026"
V1_DATE = "2026-11-23"

# the made-up mill whose price-sheet layout and terms are data (Mill_Sheet_Terms), and made-up companies for the benchmarks
MILL_SHEET_MILL, MILL_SHEET_REF = "MU Arc", "MU Arc Ref"
BENCHMARK_COMPANIES = ["MU Spinning Co", "MU Weaving Ltd", "MU Composite Mills", "MU Denim Works", "MU Lifestyle Fabrics",
                       "MU Yarn Industries", "MU Cotton Mills"]


def _r(rng, lo, hi, step=1):
    """A made-up figure between lo and hi, on a grid of step."""
    n = int(round((hi - lo) / step))
    v = lo + step * rng.randint(0, n)
    return round(v, 6) if isinstance(step, float) else int(v)


# ------------------------------------------------------------------ the rate master
YARNS = [  # key, blend, count label, resultant Ne, how the rate is made up
    ("Cotton 12S", "Cotton", "12S", 12, "s"), ("Cotton 16S", "Cotton", "16S", 16, "s"),
    ("Cotton 24S", "Cotton", "24S", 24, "s"), ("Cotton 30S", "Cotton", "30S", 30, "s"),
    ("Cotton 30/2", "Cotton", "30/2", 15, "ply"), ("Cotton 32S", "Cotton", "32S", 32, "s"),
    ("Cotton 40S", "Cotton", "40S", 40, "s"), ("Cotton 50S", "Cotton", "50S", 50, "s"),
    ("Cotton 60S", "Cotton", "60S", 60, "s"), ("Cotton 60/2", "Cotton", "60/2", 30, "ply"),
    ("Cotton 2/100", "Cotton", "2/100", 50, "fine"), ("Cotton 82/2 Siro", "Cotton", "82/2 Siro", 41, "siro"),
    ("Cotton Amsler 20S", "Cotton Amsler", "20S", 20, "fancy"), ("Cotton Amsler 24S", "Cotton Amsler", "24S", 24, "fancy"),
    ("Cotton Melange Ecru 30S", "Cotton Melange Ecru", "30S", 30, "ecru"),
    ("Cotton Melange Lt Grey 30S", "Cotton Melange Lt Grey", "30S", 30, "grey"),
    ("Cotton Melange Charcoal 30S", "Cotton Melange Charcoal", "30S", 30, "charcoal"),
    ("Cotton Melange Ecru 40S", "Cotton Melange Ecru", "40S", 40, "ecru"),
    ("Cotton Melange Lt Grey 40S", "Cotton Melange Lt Grey", "40S", 40, "grey"),
    ("Cotton Melange Charcoal 40S", "Cotton Melange Charcoal", "40S", 40, "charcoal"),
    ("Organic Cotton 40S", "Organic Cotton", "40S", 40, "organic"), ("Organic Cotton 50S", "Organic Cotton", "50S", 50, "organic"),
    ("Viscose 40/2", "Viscose", "40/2", 20, "viscose"), ("Polyester 75D", "Polyester", "75D", round(5315 / 75, 2), "poly"),
]


def yarn_rates(rng):
    curve = lambda ne: 230 + 2.6 * ne + 0.03 * ne * ne          # a made-up count curve, Rs a kilo
    mult = {"s": (0.97, 1.03), "ply": (1.08, 1.16), "fine": (1.9, 2.1), "siro": (1.45, 1.6), "fancy": (1.05, 1.12),
            "ecru": (1.0, 1.05), "grey": (1.01, 1.06), "charcoal": (1.15, 1.25), "organic": (1.15, 1.25)}
    rows, last = [], 0
    for key, blend, count, ne, how in YARNS:
        if how == "viscose":
            rate = _r(rng, 260, 320)
        elif how == "poly":
            rate = _r(rng, 125, 170)
        else:
            lo, hi = mult[how]
            rate = int(round(curve(ne if how != "ply" else ne * 2) * rng.uniform(lo, hi)))
            if how == "s":                              # plain cotton counts: the finer, the dearer
                rate = last = max(rate, last + 2)
        rows.append((key, blend, count, ne, rate))
    df = pd.DataFrame(rows, columns=["Yarn key", "Blend", "Count", "Count Ne (resultant)", "Rate Rs/kg"])
    df["Rate date"] = V1_DATE
    df["Basis"] = V1
    by = dict(zip(df["Yarn key"], df["Rate Rs/kg"]))
    extra = [  # their Basis says how each is set from the others, as in the real master's shape
        ("Cotton 2/80", "Cotton", "2/80", 40, int(round(curve(80) * rng.uniform(1.3, 1.4))), "Market circular (made up, 21 Nov 2026)"),
        ("Cotton 20S", "Cotton", "20S", 20, int(round((by["Cotton 16S"] + by["Cotton 24S"]) / 2)), "Placeholder: midway between 16S and 24S"),
        ("Cotton Slub 20S", "Cotton Slub", "20S", 20, by["Cotton Amsler 20S"], "Placeholder: set equal to Amsler 20S"),
        ("Cotton Slub 24S", "Cotton Slub", "24S", 24, by["Cotton Amsler 24S"], "Placeholder: set equal to Amsler 24S"),
        ("Cotton Slub 30S", "Cotton Slub", "30S", 30, by["Cotton 30S"] + 40, "Placeholder: 30S plus Rs 40, no data"),
    ]
    ex = pd.DataFrame(extra, columns=list(df.columns[:5]) + ["Basis"])
    ex["Rate date"] = V1_DATE
    return pd.concat([df, ex[df.columns]], ignore_index=True)


def market_yarn(rng, yarns):
    by = dict(zip(yarns["Yarn key"], yarns["Rate Rs/kg"]))
    rows = []
    for name, count, near in [("Cotton combed compact", "30s", "Cotton 30S"), ("Cotton karded / karded compact", "32s", "Cotton 32S"),
                              ("Cotton combed compact", "40s", "Cotton 40S"), ("Cotton karded compact", "40s", "Cotton 40S"),
                              ("Cotton combed compact", "50s", "Cotton 50S"), ("Cotton combed compact", "60s", "Cotton 60S"),
                              ("Cotton combed compact", "100s", "Cotton 2/100"), ("Cotton combed compact", "2/80", "Cotton 2/80"),
                              ("Polyester cotton (PC)", "40s-45s", None), ("Polyester viscose (PV)", "42s-45s", None),
                              ("Viscose vortex", "30s", None), ("Viscose vortex", "40s", None)]:
        mid = by[near] * rng.uniform(0.95, 1.05) if near else _r(rng, 230, 290)
        low = int(round(mid * rng.uniform(0.95, 1.0)))
        rows.append((name, count, low, low + _r(rng, 0, 40)))
    df = pd.DataFrame(rows, columns=["Yarn", "Count", "Low Rs/kg", "High Rs/kg"])
    df.insert(0, "Date", "2026-11-21")
    df["Source"] = "Made-up yarn circular, 21 Nov 2026 (ex-GST)"
    return df


def _weekdays(first, last, n, rng):
    days = [first + dt.timedelta(days=i) for i in range((last - first).days + 1)]
    days = [d for d in days if d.weekday() < 6]
    keep = sorted(rng.sample(range(len(days)), n)) if n < len(days) else range(len(days))
    return [days[i] for i in keep]


def _walk(rng, start, lo, hi, n, step):
    out, v = [], start
    for _ in range(n):
        v = min(hi, max(lo, v + rng.gauss(0, step)))
        out.append(v)
    return out


def cotton_prices(rng):
    days = _weekdays(dt.date(2022, 1, 10), dt.date(2026, 6, 24), 1167, rng)
    prices = [int(round(p / 50.0)) * 50 for p in _walk(rng, 66000, 52000, 82000, len(days), 450)]
    return pd.DataFrame({"Date": [d.isoformat() for d in days], "Variety": "Shankar 6", "Price": prices, "Unit": "Rs/candy",
                         "Source": "Made-up cotton price history (Shankar-6 spot)"})


WEAVES = [("Plain", "Plain"), ("Twill-2/1", "Twill"), ("Twill-2/2", "Twill"), ("Twill-3/1", "Twill"), ("Broken Twill", "Twill"),
          ("Herringbone", "Twill"), ("Herringbone 2/2", "Twill"), ("Dobby", "Dobby/Matt"), ("Matt 2/2", "Dobby/Matt"),
          ("Royal", "Dobby/Matt"), ("Crepe", "Dobby/Matt"), ("Oxford", "Oxford"), ("Satin", "Satin"), ("Satin 4/1", "Satin"),
          ("Jacquard", "Jacquard"), ("Corduroy", "Corduroy"), ("Royal Oxford", "Oxford"), ("Basket", "Dobby/Matt"),
          ("Bedford", "Dobby/Matt"), ("Bedford Cord", "Dobby/Matt"), ("Brocade", "Jacquard"), ("Chambray", "Plain"),
          ("Cut Pile", "Corduroy"), ("Double", "Dobby/Matt"), ("Double Faced", "Dobby/Matt"), ("Double Weave", "Dobby/Matt"),
          ("Drill", "Twill"), ("French Twill", "Twill"), ("Gabardine", "Twill"), ("Gauze", "Plain"), ("Herringbone 2/1", "Twill"),
          ("Herringbone 3/1", "Twill"), ("Honeycomb", "Dobby/Matt"), ("Matt", "Dobby/Matt"), ("Matt 2/2 and Twill 3/1", "Dobby/Matt"),
          ("Matt Weave 3/2", "Dobby/Matt"), ("Mockleno", "Dobby/Matt"), ("Ottoman", "Dobby/Matt"), ("Oxford 3/2", "Oxford"),
          ("Oxford 3/3", "Oxford"), ("Pinpoint-Oxford", "Oxford"), ("Plain - 4ESatin", "Satin"), ("Plain - 5ESatin", "Satin"),
          ("Plain and 2/1 Twill", "Dobby/Matt"), ("Plain and 2/2 Twill", "Dobby/Matt"), ("Plain and 3/1 Satin", "Satin"),
          ("Plain and 3/1 Twill", "Dobby/Matt"), ("Plain and 3/2Matt and 3/1Twill", "Dobby/Matt"), ("Plain and 4/1 Satin", "Satin"),
          ("Plain and Dobby", "Dobby/Matt"), ("Plain and Oxford", "Oxford"), ("Rib Seamless Tubular", "Plain"),
          ("Ribstop", "Dobby/Matt"), ("Ripstop", "Dobby/Matt"), ("Royal Weave 8/6", "Dobby/Matt"), ("Sateen", "Satin"),
          ("Satin 3/1", "Satin"), ("Terry Long Pile", "Corduroy"), ("Terry Looped Pile", "Corduroy"), ("Twill", "Twill"),
          ("Twill Herringbone 2/1", "Twill"), ("Twill Herringbone 2/2", "Twill"), ("Twill Herringbone 3/1", "Twill"),
          ("Twill Herringbone More than 4 threads", "Twill"), ("Twill More than 4 threads", "Twill"), ("Twill-3/3", "Twill"),
          ("Twill-4/4", "Twill"), ("Twill-Broken", "Twill"), ("Twill-Cavalry", "Twill"), ("Twill-Herringbone", "Twill"),
          ("Velvet", "Corduroy"), ("Velvet - Cut", "Corduroy"), ("Velvet - Uncut", "Corduroy"), ("Velveteen", "Corduroy"),
          ("Velveteen - Cut", "Corduroy"), ("Velveteen - Uncut", "Corduroy"), ("Voile", "Plain"), ("Waffle", "Dobby/Matt"),
          ("Warp Pile Cut", "Corduroy"), ("Warp Pile Uncut", "Corduroy"), ("Weft Pile Cut", "Corduroy"),
          ("Weft Pile Uncut", "Corduroy"), ("Weft Rib - 1/2", "Plain"), ("Weft Rib - 1/3", "Plain")]


def weaves(rng):
    return pd.DataFrame(WEAVES, columns=["Weave", "Weave group"])


def weaving_rates(rng):
    groups = {"Plain": (0.26, 0.36), "Twill": (0.26, 0.36), "Dobby/Matt": (0.38, 0.5), "Oxford": (0.26, 0.36),
              "Satin": (0.34, 0.44), "Corduroy": (0.34, 0.46), "Jacquard": (0.5, 0.66)}
    basis = {("Plain", "Yarn Dyed"): V1, ("Plain", "Piece Dyed"): CAL, ("Plain", "Printed"): CAL + ", same as piece dyed",
             ("Twill", "Yarn Dyed"): V1, ("Twill", "Piece Dyed"): "Pilot-checked 23 Nov 2026 (unchanged)",
             ("Dobby/Matt", "Yarn Dyed"): V1, ("Corduroy", "Yarn Dyed"): V1}
    rows = []
    for g, (lo, hi) in groups.items():
        yd = _r(rng, lo, hi, 0.01)
        other = _r(rng, round(yd * 0.45, 2), round(yd * 0.8, 2), 0.01)
        for route in ("Yarn Dyed", "Piece Dyed", "RFD / Bleached", "Printed"):
            rate = yd if route == "Yarn Dyed" else other
            rows.append((g, route, round(rate, 2), basis.get((g, route), PH)))
    df = pd.DataFrame(rows, columns=["Weave group", "Route", "Rs per pick", "Basis"])
    pd_plain = df[(df["Weave group"] == "Plain") & (df["Route"] == "Piece Dyed")].index[0]
    df.loc[pd_plain, "Rs per pick"] = _r(rng, 0.3, 0.42, 0.01)       # a made-up "calibrated" piece-dyed plain
    df.loc[(df["Weave group"] == "Plain") & (df["Route"] == "Printed"), "Rs per pick"] = df.loc[pd_plain, "Rs per pick"]
    return df


def weaving_uplifts(rng):
    patterns = ["Solid", "Check", "Pin Checks", "Graph checks", "Tartan Checks", "Engineered Check", "Stripe",
                "Vertical stripes", "Engineered Striper", "Textured", "Dual tone", "Jacquard", "Print", "Floral", "Geometric"]
    rows = [("Pattern", p, 0, NS) for p in patterns] + [("Loom type", "Airjet", 0, NS), ("Loom type", "Rapier", 0, NS)]
    return pd.DataFrame(rows, columns=["Type", "Value", "Uplift % on weaving rate", "Basis"])


def sizing_rates(rng):
    yd = sorted(_r(rng, 24, 56, 2) for _ in range(3))
    ot = sorted(_r(rng, 10, 30, 1) for _ in range(3))
    rows = [("Yarn Dyed", 40, yd[0], V1), ("Yarn Dyed", 60, yd[1], V1), ("Yarn Dyed", 999, yd[2], V1),
            ("Other", 40, ot[0], V1), ("Other", 60, ot[1], PH), ("Other", 999, ot[2], PH)]
    return pd.DataFrame(rows, columns=["Route type", "Warp count up to (Ne)", "Rs per kg warp", "Basis"])


def yarn_dyeing(rng):
    light, medium, dark = sorted(_r(rng, 110, 210, 5) for _ in range(3))
    rows = [("Undyed", 0, V1), ("Light", light, PH), ("Medium", medium, V1), ("Dark", dark, V1), ("Melange top-up", _r(rng, 55, 95, 5), V1)]
    return pd.DataFrame(rows, columns=["Shade", "Rs per kg yarn", "Basis"])


def piece_dyeing(rng):
    light, medium, dark = sorted(_r(rng, 120, 210, 5) for _ in range(3))
    rows = [("Piece Dyed", "Light", light, PH), ("Piece Dyed", "Medium", medium, V1), ("Piece Dyed", "Dark", dark, PH),
            ("RFD / Bleached", "Any", _r(rng, 45, 80, 5), PH), ("Printed", "Any", _r(rng, 300, 420, 10), CAL)]
    return pd.DataFrame(rows, columns=["Route", "Shade", "Rs per kg greige", "Basis"])


OTHER_FINISHES = ["F- Normal Soft", "F- Soft Finish", "LAMC+HWRA", "F- Mercerized", "F- Brushed-1 side", "F- Wicking",
                  "F- Baby Skin Finish", "Antibacterial finish + Quik Dry Finish"]
FIN_ORDER = ["Normal", "F- Normal Soft", "F- Soft Finish", "F- Easy Care", "F- ETI Easy to Iron", "F- LA Liquid Ammonia", "F- LA + ETI",
             "F- LA+Easy Care", "F- LAMC Liquid Ammonia Moist Cure", "LAMC+HWRA", "F- Mercerized", "F- PEACH", "F- Brushed-1 side",
             "F- Aero", "F- Wicking", "F- Baby Skin Finish", "F- Apricot Touch", "Antibacterial finish + Quik Dry Finish",
             "F- LA+MOIST CURE+Silk Protein", "F- LA + MXL", "F- LA + MU Silk", "F- LA + Silk Protein", "F- LA + Peach",
             "F- Immaculate", "F- Carbonium", "F- Diamond Peach", "F- Diamer", "F- Emerised", "F- Cool Touch", "F- MU Silk",
             "F- Silk Protein / Silk Touch", "F- Evershine", "F- Prepress", "F- Liquid Cotton", "F- Teflon"]


def finishing_rates(rng):
    """Finishes Rs a kilo (made up), then the card's finishes Rs a metre (rate_card.CARD_FINISHES, made up)."""
    yd, other = _r(rng, 32, 48), 0
    rows = {"Normal": (yd, other, 0, V1)}
    for f in OTHER_FINISHES:
        add = _r(rng, 4, 95)
        rows[f] = (yd + add, other + add, 0, PH)
    for f, rs, basis in rate_card.CARD_FINISHES:
        rows[f] = (yd, other, rs, basis)
    return pd.DataFrame([(f, *rows[f]) for f in FIN_ORDER],
                        columns=["Finish", "Rs per kg greige (yarn dyed)", "Rs per kg greige (piece dyed / RFD / printed)",
                                 rate_card.FIN_UP, "Basis"])


def class_defaults(rng):
    cols = ["Weave group", "Route", "Warp crimp", "Warp wastage", "Weft crimp (old method only)", "Weft wastage",
            "Process wastage", "Overhead", "Margin", "Basis"]
    rows = []
    for g, route in (("Plain", "Piece Dyed"), ("Plain", "Yarn Dyed"), ("Twill", "Yarn Dyed"), ("Dobby/Matt", "Yarn Dyed"),
                     ("Corduroy", "Yarn Dyed"), ("Default", "Any")):
        rows.append((g, route, _r(rng, 0.03, 0.07, 0.01), _r(rng, 0.02, 0.06, 0.01), _r(rng, 0.06, 0.12, 0.01),
                     _r(rng, 0.01, 0.04, 0.01), _r(rng, 0.02, 0.07, 0.005), _r(rng, 0.03, 0.06, 0.01), _r(rng, 0.05, 0.09, 0.01),
                     PH if g == "Default" else V1))
    return pd.DataFrame(rows, columns=cols)


def mill_tier(rng):
    rows = [("Tier 1 composite", 0, 0, NS), ("Tier 2", 0, 0, NS), ("Job-work", 0, 0, NS)]
    return pd.DataFrame(rows, columns=["Mill tier", "Overhead add (points)", "Margin add (points)", "Basis"])


def order_slab(rng):
    rows = [("3,000 m and above", 0, CAL), ("1,000 to 3,000 m", _r(rng, 1, 4), CAL), ("Below 1,000 m", _r(rng, 6, 11), CAL)]
    return pd.DataFrame(rows, columns=["Order size", "Overhead add (points)", "Basis"])


def supplier_benchmarks(rng):
    cols = ["Supplier", "Year", "Sales Rs cr", "Material %", "Employee %", "Power and fuel %", "Operating profit %",
            "Depreciation %", "Interest %", "Left after both %", "Source"]
    rows = []
    for name in BENCHMARK_COMPANIES:
        op, dep, intr = _r(rng, 4.0, 15.0, 0.1), _r(rng, 2.5, 8.5, 0.1), _r(rng, 0.5, 9.5, 0.1)
        rows.append((name, "2025-26", _r(rng, 800, 10000), _r(rng, 38.0, 64.0, 0.1), _r(rng, 6.0, 24.0, 0.1),
                     _r(rng, 3.0, 11.0, 0.1), op, dep, intr, round(op - dep - intr, 1), "Made up (not a real company)"))
    return pd.DataFrame(rows, columns=cols)


def settings(rng):
    rows = [("Yarn weight constant K", 0.00059, "kg per end-metre for Ne 1 (1 / 1,693 m a kilo)"),
            ("Finishing shrinkage", _r(rng, 0.03, 0.05, 0.005), "Share of length lost in finishing"),
            ("Reed space factor", _r(rng, 1.12, 1.18, 0.005), "Reed space = finished width x this, when reed space is left blank"),
            ("Weft method", "Corrected", "Corrected = wastage on reed space. Old = crimp on reed space")]
    return pd.DataFrame(rows, columns=["Setting", "Value", "Note"])


CONTENT_GROUPS = ["100% cotton", "Polyester viscose (PV)", "100% polyester", "Cotton with stretch", "Cotton-rich polyester blend (CVC)",
                  "Nylon and nylon blends", "Wool and wool blends", "Cotton linen", "Cotton with viscose, modal or lyocell", "100% linen",
                  "Polyester-rich cotton blend (PC)", "Viscose, modal or lyocell", "Linen blends", "Other blends",
                  "Other cotton-rich blends", "Other polyester-rich blends", "Not readable"]


def content_groups(rng):
    rows = []
    for i, g in enumerate(CONTENT_GROUPS):
        spell = _r(rng, 1, 2000)
        rows.append((g, spell, _r(rng, 0, spell), _r(rng, 20, 200000 // (i + 1)), _r(rng, 0, 9000 // (i + 1)),
                     "Yes" if g == "100% cotton" else "Not yet"))
    return pd.DataFrame(rows, columns=["Content group", "Blend spellings in master data", "...of which with stretch", "PLM fabric codes",
                                       "Fabric codes in purchase orders", "Costed in this version"])


def card_tables(rng, m):
    """The rate card tables, as rate_card.py makes them (its figures are made up too)."""
    rate_card.apply(m)


def mill_sheet_terms(rng):
    """The made-up mill whose price sheets the checks read: its reference column and its per-end and per-pick figures
    (made up: Rs 0.70 an end, Rs 1.05 a pick up to 90 picks, Rs 1.15 above), the C2FO factor its sheet's heading names."""
    return pd.DataFrame([[MILL_SHEET_MILL, MILL_SHEET_REF, 0.70, 1.05, 1.15, 1.0284, "Made-up rate card",
                          "A made-up mill's price change for one end or pick over the standard construction; the C2FO factor its "
                          "sheet's heading names (C2FO @2.84%). Used only to check a mill's sheet."]],
                        columns=mill_sheet.TERMS_COLUMNS)


# One made-up level for every rupee rate above (yarn, weaving, sizing, dyeing, finishing): set so that the example fabric
# (masters.EXAMPLE_ROW, Qlty-1) costs Rs 181.47 a metre, the level the checks' made-up quotes were set against, so they
# keep their places against should-cost. Only the level is set; every rate is still made up.
LEVEL = 0.8878
LEVELLED = {"Yarn_Rates": [("Rate Rs/kg", 1)], "Market_Yarn": [("Low Rs/kg", 1), ("High Rs/kg", 1)], "Weaving_Rates": [("Rs per pick", 0.01)],
            "Sizing_Rates": [("Rs per kg warp", 1)], "Yarn_Dyeing": [("Rs per kg yarn", 1)], "Piece_Dyeing": [("Rs per kg greige", 1)],
            "Finishing_Rates": [("Rs per kg greige (yarn dyed)", 1), ("Rs per kg greige (piece dyed / RFD / printed)", 1)]}


def _level(m, level=None):
    level = LEVEL if level is None else level
    for table, cols in LEVELLED.items():
        for col, step in cols:
            v = m[table][col].astype(float) * level
            m[table][col] = (v.round(2) if step == 0.01 else v.round().astype(int))


ORDER = ["Yarn_Rates", "Market_Yarn", "Cotton_Prices", "Weaves", "Weaving_Rates", "Weaving_Uplifts", "Sizing_Rates", "Yarn_Dyeing",
         "Piece_Dyeing", "Finishing_Rates", "Class_Defaults", "Mill_Tier", "Order_Slab", "Supplier_Benchmarks", "Settings",
         "Content_Groups", "Print_Methods", "Dobby_Charges", "Weft_Options", "Quantity_Terms", "Mill_Sheet_Terms", "Fibre_Factors"]


def rate_master():
    """The made-up rate master, as its tables."""
    rng = random.Random(SEED)
    m = {}
    m["Yarn_Rates"] = yarn_rates(rng)
    m["Market_Yarn"] = market_yarn(rng, m["Yarn_Rates"])
    m["Cotton_Prices"] = cotton_prices(rng)
    for name, fn in (("Weaves", weaves), ("Weaving_Rates", weaving_rates), ("Weaving_Uplifts", weaving_uplifts),
                     ("Sizing_Rates", sizing_rates), ("Yarn_Dyeing", yarn_dyeing), ("Piece_Dyeing", piece_dyeing),
                     ("Finishing_Rates", finishing_rates), ("Class_Defaults", class_defaults), ("Mill_Tier", mill_tier),
                     ("Order_Slab", order_slab), ("Supplier_Benchmarks", supplier_benchmarks), ("Settings", settings),
                     ("Content_Groups", content_groups)):
        m[name] = fn(rng)
    card_tables(rng, m)
    _level(m)
    # the placeholder yarns for poly cotton and linen (yarn_seed) and the fibre yarns for blends (blends: each at its
    # placeholder ratio x the made-up cotton rate), as the app adds them
    yarn_seed.apply(m)
    yr = m["Yarn_Rates"]
    factor = {blend: rng.uniform(0.9, 1.1) for blend in sorted({r[1] for r in yarn_seed.ROWS})}     # one a family: counts keep their order
    for key, blend, *_ in yarn_seed.ROWS:             # their starting guesses made up too
        hit = yr["Yarn key"] == key
        yr.loc[hit, "Rate Rs/kg"] = int(round(float(yr.loc[hit, "Rate Rs/kg"].iloc[0]) * factor[blend]))
    m["Mill_Sheet_Terms"] = mill_sheet_terms(rng)
    blends.apply(m)
    yarn_seed.yarn_columns(m)           # Yarn prices by month (R1, 14 Dec 2026): Similar names and Dye charge, as the app adds them
    out = {k: m[k] for k in ORDER}
    cost_table.apply(out)               # GP's cost table (14 Dec 2026): its tables, as the app brings a rate master onto it
    return out


# ------------------------------------------------------------------ the market history in hand
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MARKET_COLUMNS = ["Date", "Yarn Category", "Material", "Origin", "Supplier / Mill", "Count", "Variant", "Blend / Composition",
                  "Original Price", "Original Unit", "Currency", "Exchange Rate", "Standard Price", "Standard Unit", "Price Basis",
                  "GST Included", "Source", "Remarks", "Year", "Month", "", "Currency_Code", "Exchange_Rate"]
EXCEL_DAY0 = dt.date(1899, 12, 30)


def _serial(d):
    return (d - EXCEL_DAY0).days


def _months_back(last, n, per):
    """n dates ending in month `last` (year, month), `per` a month (on the 1st and the 15th)."""
    y, mo = last
    out = []
    while len(out) < n:
        for day in ((15, 1) if per == 2 else (1,)):
            if len(out) < n:
                out.append(dt.date(y, mo, day))
        y, mo = (y - 1, 12) if mo == 1 else (y, mo - 1)
    return sorted(out)


def _row(d, cat, material, supplier, count, variant, blend, price, unit="₹/kg", std=None, std_unit="₹/kg", basis="Ex-Mill + Freight",
         gst="Yes", source="", remarks="Historical Price", date_as="serial"):
    date = {"serial": _serial(d), "text": f"_ {MONTHS[d.month - 1]}", "datetime": dt.datetime(d.year, d.month, d.day),
            "words": f"{d.day}{'th' if 10 <= d.day % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(d.day % 10, 'th')} {d.strftime('%b')} {d.year}"}[date_as]
    return {"Date": date, "Yarn Category": cat, "Material": material, "Origin": "India", "Supplier / Mill": supplier, "Count": count,
            "Variant": variant, "Blend / Composition": blend, "Original Price": price, "Original Unit": unit, "Currency": "INR",
            "Exchange Rate": 1, "Standard Price": std if std is not None else (price if isinstance(price, (int, float)) else None),
            "Standard Unit": std_unit, "Price Basis": basis, "GST Included": gst, "Source": source, "Remarks": remarks,
            "Year": d.year, "Month": MONTHS[d.month - 1], "": None, "Currency_Code": None, "Exchange_Rate": None}


def _series(rng, rows, n, last, per, base, step, make):
    dates = _months_back(last, n, per)
    for d, p in zip(dates, _walk(rng, base, base * 0.7, base * 1.35, len(dates), step)):
        rows.append(make(d, int(round(p))))


def market_rows(rng):
    rows = []
    # cotton yarn, semi-combed, two made-up spinners: six counts a month; GST from July 2023 (as the dated rates' note says)
    for spinner, n, last, remarks in (("MU Spin A", 337, (2026, 6), "Historical Price"), ("MU Spin B", 276, (2025, 12), "Historical Price (B)")):
        y, mo, done = last[0], last[1], 0
        months = []
        while done < n:
            months.append(dt.date(y, mo, 1))
            done += 6
            y, mo = (y - 1, 12) if mo == 1 else (y, mo - 1)
        months.sort()
        lead = n - 6 * (len(months) - 1)          # the oldest month holds what is left over
        level = {c: 230 + 3.2 * c for c in (16, 20, 24, 30, 34, 40)}
        for i, d in enumerate(months):
            for j, c in enumerate((16, 20, 24, 30, 34, 40)):
                if i == 0 and j >= lead:
                    continue
                level[c] = min(level[c] * 1.4, max(level[c] * 0.7, level[c] + rng.gauss(0, 6)))
                rows.append(_row(d, "Cotton Yarn", "Cotton", spinner, f"{c}'s", "Semi-Combed", "100% Cotton", int(round(level[c])),
                                 gst="Yes" if d >= dt.date(2023, 7, 1) else "No", source="Cotton Yarn Price Trend", remarks=remarks,
                                 date_as="text"))
    # linen: one made-up spinner, three counts, June 2026, a range each (the only rows the dated rates take, rules/dated.SURE)
    for count, lo in (("40 lea", _r(rng, 1300, 1700, 50)), ("44 lea", _r(rng, 1500, 1900, 50)), ("60 lea", _r(rng, 1800, 2400, 50))):
        rows.append(_row(dt.date(2026, 6, 23), "Linen Yarn", "Linen", "MU Linen Co", count, "Standard", "100% Linen",
                         f"{lo}-{lo + 50}", std=None, source="Linen yarn price", remarks="Price Range"))
        rows[-1]["Standard Price"] = None
    # polyester filament: eight series, twice a month
    for count, variant, n in (("50/24", "SD", 104), ("70/72", "SD", 104), ("70/72", "Super Bright", 104), ("80/48", "BSY", 104),
                              ("100/96", "SD", 91), ("135/108", "BSY", 91), ("150/48", "SD", 104), ("300/96", "SD", 104)):
        _series(rng, rows, n, (2026, 6), 2, _r(rng, 95, 160), 2.5,
                lambda d, p, c=count, v=variant: _row(d, "Polyester Yarn", "Polyester", "MU Filament Suppliers", c, v, "100% Polyester", p,
                                                      basis="Ex-Mill", gst="Yes (5%)", source="Polyester Yarn Price"))
    # viscose and modal: made-up groups of mills, as dates
    for material, count, variant, supplier, n in (
            ("Modal", "40's Modal slub", "Slub", "MU Viscose Mills A", 30), ("Viscose", "2/15's", "Standard", "MU Viscose Mills B", 5),
            ("Viscose", "2/30's TFO Doubled", "TFO Doubled", "MU Viscose Mills C", 30),
            ("Viscose", "2/40's Ring Doubled", "Ring Doubled", "MU Viscose Mills B", 34),
            ("Viscose", "2/40's TFO Doubled", "TFO Doubled", "MU Viscose Mills C", 40), ("Viscose", "20's", "Standard", "MU Viscose Mills A", 40),
            ("Viscose", "30's", "Standard", "MU Viscose Mills A", 40), ("Viscose", "30's HT (Z Twist)", "HT", "MU Viscose Mills D", 10),
            ("Viscose", "30's Eco", "Eco", "MU Viscose Mills D", 40), ("Viscose", "30's Eco HT (Z Twist)", "Eco", "MU Viscose Mills D", 10),
            ("Viscose", "30's Recycled", "Recycled", "MU Viscose Mills E", 16), ("Viscose", "30s Vis comp", "Compact", "MU Viscose Mills", 14),
            ("Viscose", "30s eco spandex", "Spandex", "MU Viscose Mills", 16), ("Viscose", "30s vis slub", "Slub", "MU Viscose Mills", 14),
            ("Viscose", "30s vis spandex", "Spandex", "MU Viscose Mills", 3), ("Viscose", "34's", "Standard", "MU Viscose Mills B", 30),
            ("Viscose", "40's", "Standard", "MU Viscose Mills C", 40), ("Viscose", "40's ANTIMICROBIAL", "Antimicrobial", "MU Viscose Mills E", 4),
            ("Viscose", "40s eco", "Standard", "MU Viscose Mills", 10), ("Viscose", "40s vis spandex", "Spandex", "MU Viscose Mills", 3),
            ("Viscose", "60's Viscose", "Standard", "MU Viscose Mills A", 25), ("Viscose", "60s eco viscose compact", "Compact", "MU Viscose Mills", 9)):
        blend = "100% Modal" if material == "Modal" else "100% Viscose"
        _series(rng, rows, n, (2026, 6), 1, _r(rng, 200, 330), 4,
                lambda d, p, m_=material, c=count, v=variant, s=supplier, b=blend: _row(d, "Viscose Yarn", m_, s, c, v, b, p,
                                                                                         source="Viscose Yarn Price Trend", date_as="datetime"))
    # cotton / viscose blend: two counts
    for count, n in (("30's Cot / Vis 52/48", 39), ("40's Cot / Vis 52/48", 39)):
        _series(rng, rows, n, (2026, 6), 1, _r(rng, 280, 360), 4,
                lambda d, p, c=count: _row(d, "Blended Yarn", "Cotton/Viscose", "MU Blend Spinners", c, "Standard",
                                           "52% Cotton / 48% Viscose", p, source="Viscose Yarn Price Trend"))
    # raw cotton: three daily spot series (the varieties and the exchange are trade names, the prices made up)
    days = _weekdays(dt.date(2022, 10, 3), dt.date(2026, 6, 24), 1104, rng)
    for supplier, count, unit, kg, base in (("Shankar 6 (29mm/3.8mic)", "29-3.8-76", "₹/Candy", 355.6, 64000),
                                            ("V-797", "13% Trash", "₹/Candy", 355.6, 44000), ("MCX Cotton", "Spot Rate", "₹/Bale", 170.0, 30000)):
        for d, p in zip(days, _walk(rng, base, base * 0.75, base * 1.3, len(days), base * 0.006)):
            price = int(round(p / 10.0)) * 10
            rows.append(_row(d, "Raw Cotton", "Cotton", supplier, count, "Spot", "Raw Cotton", price, unit=unit, std=price / kg,
                             basis="Spot Rate", gst=None, source="Shankar 6 Price Trend", remarks="Daily Rate"))
    df = pd.DataFrame(rows, columns=MARKET_COLUMNS)
    for i, (code, rate) in enumerate((("INR", 1.0), ("USD", _r(rng, 80.0, 90.0, 0.25)), ("EUR", _r(rng, 88.0, 98.0, 0.25)),
                                      ("GBP", _r(rng, 100.0, 112.0, 0.5)), ("CNY", _r(rng, 11.0, 12.5, 0.25)))):
        df.loc[i, "Currency_Code"], df.loc[i, "Exchange_Rate"] = code, rate
    return df


def market_file():
    """The made-up market history, as its sheets (the shape of the real file: the same sheets and columns)."""
    rng = random.Random(SEED + 1)
    ym = market_rows(rng)
    old = pd.DataFrame({"Date": ym["Date"], "Yarn Category": ym["Yarn Category"], "Material": ym["Material"],
                        "Supplier/Mill": ym["Supplier / Mill"], "Count": ym["Count"], "Variant": ym["Variant"],
                        "Blend/Content": ym["Blend / Composition"], "Unit": ym["Original Unit"], "Price": ym["Original Price"],
                        "Currency": ym["Currency"], "Price Basis": ym["Price Basis"], "GST Included": ym["GST Included"],
                        "Source": ym["Source"], "Remarks": ym["Remarks"]})
    fut_rows = []
    for d in _weekdays(dt.date(2022, 8, 30), dt.date(2026, 6, 23), 216, rng):
        for k in range(3):
            y, mo = d.year + (d.month + 2 + 3 * k) // 12, (d.month + 2 + 3 * k) % 12 + 1
            fut_rows.append((dt.datetime(d.year, d.month, d.day), f"{dt.date(y, mo, 1):%b}'{y % 100:02d}", round(rng.uniform(65, 120), 2),
                             "US Cents/lb", "ICE"))
    futures = pd.DataFrame(fut_rows[:647], columns=["Date", "Contract", "Price", "Currency", "Exchange"])
    raw = ym[ym["Yarn Category"] == "Raw Cotton"]
    spot_rows = []
    for _, r in raw[raw["Supplier / Mill"] != "MCX Cotton"].iterrows():
        d = EXCEL_DAY0 + dt.timedelta(days=int(r["Date"]))
        s6 = r["Supplier / Mill"].startswith("Shankar")
        spot_rows.append((d.strftime("%d/%m/%Y"), "Shankar 6" if s6 else "V-797", 29 if s6 else "-", 3.8 if s6 else "-",
                          int(r["Original Price"]), "₹/Candy"))
    spot = pd.DataFrame(spot_rows[::-1][:2354], columns=["Date", "Variety", "Staple Length", "Micron", "Price", "Unit"])
    summ = []
    for d in _weekdays(dt.date(2023, 12, 1), dt.date(2026, 6, 24), 65, rng):
        fx = round(rng.uniform(82, 95), 2)
        for variety, stl, mic, base in (("Shankar 6", 29, 3.8, 64000), ("V-797", "13% Trash", "-", 44000)):
            avg = _r(rng, int(base * 0.85), int(base * 1.15), 50)
            ch = _r(rng, -1500, 1500, 50)
            summ.append((f"{d.day} {d:%b} {d.year}", variety, stl, mic, f"{avg - 150}-{avg + 150}", avg,
                         round(avg / 355.6 / fx * 100 / 2.2046, 2), ch, round(ch / 355.6 / fx * 100 / 2.2046, 2), fx, fx))
    summary = pd.DataFrame(summ, columns=["Report Date", "Variety", "Staple Length", "Micron", "Price Range", "Average Price (₹/Candy)",
                                          "Average Price (¢/lb)", "Change (₹/Candy)", "Change (¢/lb)", "USD-INR", "Exchange Rate"])
    fx_rows, spot_fx = [], round(rng.uniform(85, 95), 2)
    close = spot_fx
    for i in range(50):
        y, mo = 2026 + (5 + i) // 12, (5 + i) % 12 + 1
        o = close
        close = round(o * rng.uniform(0.99, 1.02), 2)
        fx_rows.append((dt.datetime(2026, 6, 24), y, f"{dt.date(y, mo, 1):%b}", spot_fx, o, round(min(o, close) * 0.985, 2),
                        round(max(o, close) * 1.015, 2), close, round((close / spot_fx - 1) * 100, 1), "USD/INR", "Made-up forecast"))
    usd = pd.DataFrame(fx_rows, columns=["Forecast Date", "Year", "Month", "Spot Rate", "Open", "Low", "High", "Close",
                                         "Forecast Change %", "Currency Pair", "Source"])
    return {"yarn master ": old, "Sheet1": old.copy(), "cotton futures": futures, "shankar 6 spot price ": spot,
            "shankar 6 market summary ": summary, "usd inr forecast ": usd, "Yarn_Master": ym}


# ------------------------------------------------------------------ writing
def workbook_bytes(sheets):
    """The sheets as an .xlsx, marked made up (paths.MADE_UP_MARK), with fixed properties so the bytes repeat."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        for name, df in sheets.items():
            df.to_excel(xw, sheet_name=name, index=False)
            xw.sheets[name].freeze_panes = "A2"
        props = xw.book.properties
        props.creator, props.lastModifiedBy = "tools/make_up_masters.py", "tools/make_up_masters.py"
        props.title = "RightPrice: made-up data"
        props.keywords = paths.MADE_UP_MARK
        props.created = props.modified = FIXED_TIME
    return _fixed_times(buf.getvalue())


def _fixed_times(data):
    """openpyxl stamps the time of writing into docProps/core.xml and each zip entry: set both to FIXED_TIME."""
    import re
    import zipfile
    src = zipfile.ZipFile(io.BytesIO(data))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for info in src.infolist():
            body = src.read(info.filename)
            if info.filename == "docProps/core.xml":
                stamp = FIXED_TIME.strftime("%Y-%m-%dT%H:%M:%SZ").encode()
                body = re.sub(rb"(<dcterms:(?:created|modified)[^>]*>)[^<]*(</dcterms:)", rb"\g<1>" + stamp + rb"\g<2>", body)
            zi = zipfile.ZipInfo(info.filename, date_time=FIXED_TIME.timetuple()[:6])
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, body)
    return out.getvalue()


def files():
    return {RATE_MASTER: workbook_bytes(rate_master()), MARKET_FILE: workbook_bytes(market_file())}


def main(argv):
    if {"-h", "--help"} & set(argv):
        return print(__doc__)
    made = files()
    if "--check" in argv:
        same = {p: os.path.exists(p) and open(p, "rb").read() == b for p, b in made.items()}
        for p, ok in same.items():
            print(("the same as this script writes: " if ok else "DIFFERENT from what this script writes: ") + os.path.relpath(p, HERE))
        return 0 if all(same.values()) else 1
    for p, b in made.items():
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(b)
        print("Wrote", os.path.relpath(p, HERE), f"({len(b):,} bytes, made up)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
