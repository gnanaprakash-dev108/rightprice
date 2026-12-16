"""How a purchase-order fabric's PLM specification becomes costing choices (the first test's rules, kept: rules/purchases.py
costing_choices and the brain, rules/brain.py, cost every purchase with them).

The first test itself (python pilot.py, which read the 3-month purchase file and data/plm_specs_for_po.csv and wrote
pilot/Pilot_Results.xlsx) was retired on 1 Dec 2026 (part F1) with its files; they are in git history.

Mill rate card inputs, and what the PLM list and the purchase orders can tell us about each:
  Finish              read from the PLM finish name (FINISH_ALIASES below)
  Rate card quantity  read from the purchase-order metres of the fabric code (quantity_band)
  Weft (yarn dyed)    partly: a check or a horizontal stripe has a dyed weft. PLM does not say
                      for vertical stripes, solids and textures; those are left as dyed.
  Print method        not in PLM, so none is set: every print stays on the calibrated printing
                      rate per kg. The sheet 'Rate card steps' shows the result if every print
                      were rotary, or digital.
  Dobby shafts, top beam   not in PLM. Left at up to 8 shafts, no top beam.
"""
import re
import warnings
import zlib

import pandas as pd


warnings.filterwarnings("ignore")

WEAVE_MAP = {"plain": "Plain", "plain-solid": "Plain", "2/1 twill": "Twill-2/1", "2/2 twill": "Twill-2/2",
             "3/1 twill": "Twill-3/1", "twill": "Twill-2/1", "dobby": "Dobby", "birds eye": "Dobby",
             "fancy": "Dobby", "dobby double face": "Dobby", "honeycomb": "Dobby", "oxford": "Oxford",
             "2/2 matt": "Matt 2/2", "matt": "Matt 2/2", "satin 5/1": "Satin", "satin": "Satin",
             "satin 4/1": "Satin 4/1", "hbt": "Herringbone", "3/3 hbt": "Herringbone",
             "herringbone": "Herringbone", "jacquard": "Jacquard"}
ROUTE_MAP = {"pd": "Piece Dyed", "yd": "Yarn Dyed", "print": "Printed", "rfd": "RFD / Bleached",
             "white": "RFD / Bleached"}
FINISH_MAP = {"normal soft": "F- Normal Soft", "normal": "Normal", "noraml": "Normal", "rfd": "Normal",
              "eti": "F- ETI Easy to Iron", "la": "F- LA Liquid Ammonia", "la la": "F- LA Liquid Ammonia",
              "la+eti": "F- LA + ETI", "la-eti": "F- LA + ETI", "la + eti + soft": "F- LA + ETI",
              "la+eti+soft": "F- LA + ETI", "la+eti soft": "F- LA + ETI", "la+soft": "F- LA Liquid Ammonia",
              "easy care": "F- Easy Care", "peach": "F- PEACH", "soft": "F- Soft Finish",
              "mercerized": "F- Mercerized", "mercerised": "F- Mercerized"}


def clean(v):
    return "" if pd.isna(v) else str(v).strip()


def parse_count_side(txt, yarn_by_count):
    """'40' -> Cotton 40S, '2/80' -> ply key if the yarn master has it. Else None."""
    t = txt.strip().lower().replace("'s", "").replace("s", "")
    if re.fullmatch(r"\d+", t):
        return yarn_by_count.get(("single", int(t)))
    m = re.fullmatch(r"2/(\d+)", t) or re.fullmatch(r"(\d+)/2", t)
    if m:
        return yarn_by_count.get(("ply", int(m.group(1))))
    return None


def parse_width_in(txt):
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", txt)]
    if not nums:
        return None
    w = max(n for n in nums[:2])
    if w > 100:          # centimetres
        return round(w / 2.54, 1)
    return w if 30 <= w <= 75 else None


def yarn_lookup(m):
    """Map (single|ply, count) to a plain-cotton yarn key in the yarn master. A yarn with no price yet (D14, GP 12 Dec 2026:
    a yarn list brought in adds them at the end, e.g. "Cotton 60/2 Siro") is never the one a count maps to: the priced
    yarns choose exactly as before. A plain two-ply row ("Cotton 60/2") is chosen over a Siro row of the same count ("Cotton
    60/2 Siro", priced or not); a Siro row only where the count has no plain priced row (today's Cotton 82/2 Siro)."""
    from masters import priced
    out, plain = {}, set()
    for _, y in m["Yarn_Rates"].iterrows():
        if not priced(y):           # nor a Rs 1 placeholder (R3, 14 Dec 2026): picked by its name only
            continue
        blend, c = str(y["Blend"]), str(y["Count"]).lower()
        special = {"Cotton Amsler": "ams", "Cotton Slub": "slub"}.get(blend)
        if special and re.fullmatch(r"\d+s", c):
            out[(special, int(c[:-1]))] = y["Yarn key"]
        if blend != "Cotton":
            continue
        if re.fullmatch(r"\d+s", c):
            out[("single", int(c[:-1]))] = y["Yarn key"]
        mm = re.fullmatch(r"2/(\d+)", c) or re.fullmatch(r"(\d+)/2", c)
        if mm:          # a plain two-ply row: the count's yarn, ahead of any Siro row of the same count
            out[("ply", int(mm.group(1)))] = y["Yarn key"]
            plain.add(int(mm.group(1)))
            continue
        mm = re.fullmatch(r"(\d+)/2 siro", c)
        if mm and int(mm.group(1)) not in plain:        # a Siro row only where no plain priced row of that count is (GP's rule, 12 Dec 2026)
            out[("ply", int(mm.group(1)))] = y["Yarn key"]
    return out


GROUP_WEAVE = {"Plain": "Plain", "Oxford, twill up to 4, matt, rib": "Twill-2/1", "Satin, sateen, dobby up to 8 shafts": "Dobby",
               "Dobby above 8 shafts": "Dobby", "Jacquard": "Jacquard", "Double cloth": "Double", "Corduroy": "Corduroy"}
PLM_ROUTE = {"yarn dyed": "Yarn Dyed", "piece dyed": "Piece Dyed", "print": "Printed",
             "bleached": "RFD / Bleached"}

# GP's decisions of 30 Nov 2026 on a purchase-order fabric whose PLM pattern says print but whose PLM dye method does not:
# Piece Dyed: "Cost them as Printed": the Printed route, with the Normal print (Print_Methods, Rs a metre on a white ground;
# GP's cost table, 14 Dec 2026), as for every other Printed fabric (the PLM names no print method). Yarn Dyed: costed as Yarn Dyed PLUS printing, the
# yarn dyeing kept and the printing added on top as a print method of the mill rate card (Print_Methods: a charge per metre,
# "it can also be set for a print over yarn dyed cloth"); the PLM names no method, so YD_PRINT_METHOD (Rotary, the rate card's
# lower charge) is used and the row says so. The signal is the PLM pattern alone ("Print", "Engineered Print", "Yarn Dyed
# Checks With Print", "Yarn Dyed Stripes With Print"); the pattern details ("Statement Print" on a jacquard) and the
# description are not read. A dye method the tool does not map (Solid, Fibre Dyed) stays as it was. Create cost is not
# touched: its route is the person's own choice. Changing PRINT_RULE works every stored purchase-order costing out again
# (purchases.lists_fingerprint).
PRINT_PATTERN = re.compile(r"\bprint", re.I)
PRINT_ROUTES = ("Piece Dyed", "Yarn Dyed")
YD_PRINT_METHOD = "Rotary"
PRINT_RULE = "print pattern: Piece Dyed as Printed, Yarn Dyed with a Rotary print, GP 30 Nov 2026"


def print_costing(plm_route, pattern):
    """(route, print method or None, why) for a fabric with this PLM route and PLM pattern under GP's rule of 30 Nov 2026,
    or None when the rule does not apply."""
    pattern = str(pattern or "").strip()
    if plm_route not in PRINT_ROUTES or not PRINT_PATTERN.search(pattern):
        return None
    if plm_route == "Yarn Dyed":
        return ("Yarn Dyed", YD_PRINT_METHOD,
                f"Costed as Yarn Dyed with printing: the order's pattern is {pattern} (the yarn dyeing kept, the printing added at "
                f"the mill rate card's {YD_PRINT_METHOD} charge per metre, as the PLM names no print method)")
    return "Printed", None, f"Costed as Printed: the order's pattern is {pattern} (PLM route {plm_route})"


def print_route(plm_route, pattern):
    """Why a fabric with this PLM route and PLM pattern is costed with printing (GP, 30 Nov 2026), or None."""
    hit = print_costing(plm_route, pattern)
    return hit[2] if hit else None


def route_note(s, choices=None):
    """print_route for a PLM specification (short field names), or None; with choices, only where they are costed so."""
    s = s or {}
    hit = print_costing(PLM_ROUTE.get(str(s.get("dyemethod_name") or "").lower()), s.get("pattern_name"))
    if hit is None:
        return None
    if choices is not None and ((choices or {}).get("Route") != hit[0] or (hit[1] and (choices or {}).get("Print method") != hit[1])):
        return None
    return hit[2]


# PLM finish spellings that are not the tool's own. A soft finish has no price on the rate card,
# so 'soft + ETI' is costed as ETI.
FINISH_ALIASES = {"regular": "Normal", "normal": "Normal", "etieasytoiron": "F- ETI Easy to Iron",
                  "eti+easytoiron": "F- ETI Easy to Iron", "soft+etifinish": "F- ETI Easy to Iron",
                  "liquidammoniamoistcure": "F- LAMC Liquid Ammonia Moist Cure",
                  "liquidammonia+mc": "F- LAMC Liquid Ammonia Moist Cure",
                  "liquidammonia+easycare": "F- LA+Easy Care", "la+eti+soft": "F- LA + ETI",
                  "la+soft": "F- LA Liquid Ammonia", "brushed1side": "F- Brushed-1 side", "peach": "F- PEACH",
                  "onesidepeach": "F- PEACH", "peach+frfd": "F- PEACH", "carbonpeach": "F- Carbonium",
                  "emerise": "F- Emerised", "silkprotein": "F- Silk Protein / Silk Touch",
                  # ETI with an add-on the rate card does not price: costed as ETI alone
                  "eticlat": "F- ETI Easy to Iron", "eti+babyskin": "F- ETI Easy to Iron",
                  "eti+silvernano": "F- ETI Easy to Iron"}
QUANTITY_BANDS = [(500, 600, "500 to 599 m"), (600, 700, "600 to 699 m"), (700, 800, "700 to 799 m"),
                  (800, 2000, "800 to 1,999 m"), (2000, 4000, "2,000 to 3,999 m"),
                  (4000, 6000.5, "4,000 to 6,000 m"), (6000.5, 1e12, "Above 6,000 m")]
NO_BAND = "Not applied"
BULK_TYPES = ["BO", "ZLOI", "BF"]       # purchase-order types that are bulk orders (the others are samples, yardage ...)


def held_back(code):
    """The third of the fabrics kept out of calibration, chosen by a fixed rule on the fabric code."""
    return zlib.crc32(str(code).encode()) % 3 == 0


def quantity_band(route, metres):
    """Rate card quantity band for a fabric, or NO_BAND where the card has no figure.

    The card prices small lots for yarn dyed only, from 500 m; it takes no print or piece-dyed
    order below 1,000 m. Fabrics outside the card keep the order size slab.
    """
    floor = 500 if route == "Yarn Dyed" else 1000
    if metres < floor:
        return NO_BAND
    return next(name for lo, hi, name in QUANTITY_BANDS if lo <= metres < hi)


def weft_from_plm(s):
    """(Weft option, what it rests on) for a yarn dyed fabric, from the PLM pattern fields."""
    text = " ".join([s["pattern_name"], s["patterndetails_name"]]).lower()
    if "chambray" in " ".join([text, s["weavetype_name"], s["genericname_name"]]).lower():
        return "Undyed", "Assumed: a chambray has an undyed weft unless the mill says otherwise"
    if "check" in text or "horizontal" in text:
        return "Dyed", "PLM pattern: a check or a horizontal stripe has a dyed weft"
    return "Dyed", "PLM does not say; left as dyed"


def norm(t):
    return re.sub(r"[^a-z0-9+]", "", str(t).lower())


def plm_count(txt, yarn_by_count, content=None, line=None):
    """A PLM count's plain-cotton yarn key: 40, 40s, 40/1, CM40, 2/80s, 80/2, 24 Ams, 20s Slub, read by the one count reader
    (counts.py, D-8); line: a line the reader gave already (the lead yarn of its side). None when it does not read as one
    cotton yarn of the rate list."""
    import counts
    if line is None:
        got = counts.read_one(txt, content)
        if got["held"] or not got["lines"]:
            return None
        line = counts.lead(got["lines"])
    if line.get("count") is None or line["system"] != "Ne" or line.get("core_denier") or float(line["count"]) != int(line["count"]):
        return None
    n, words = int(line["count"]), {str(w).lower() for w in line.get("types") or []}
    if words & {"ams", "amsler"}:
        return yarn_by_count.get(("ams", n))
    if words & {"slub", "slu", "sl"}:
        return yarn_by_count.get(("slub", n))
    if line["ply"] == 1:
        return yarn_by_count.get(("single", n))
    if line["ply"] == 2:
        return yarn_by_count.get(("ply", n))
    return None


def inputs_context(m):
    """What turning a PLM specification into the tool's choices needs from the rate master."""
    fin_by_norm = {norm(f).lstrip("f"): f for f in m["Finishing_Rates"]["Finish"]}
    fin_by_norm.update(FINISH_ALIASES)
    return {"ybc": yarn_lookup(m), "tool_weaves": set(m["Weaves"]["Weave"]), "fin_by_norm": fin_by_norm, "blend_rule": __import__("blends").BLEND_RULE,
            "count_rule": __import__("counts").RULE}


def plm_numbers(s):
    """EPI, PPI and the finished width in inches, as the PLM specification gives them (0 where unreadable)."""
    try:
        epi, ppi, w = float(s["epi"] or 0), float(s["ppi"] or 0), float(s["finishedwidth"] or 0)
    except ValueError:
        epi = ppi = w = 0
    uom = s["finishedwidth_uom"].lower()
    width = w / 2.54 if uom == "cm" else (w * 39.37 if uom == "m" else w)
    return epi, ppi, width


def fabric_inputs(code, s, ctx, metres, supplier=None, price=None, lines=None):
    """One woven fabric's PLM specification turned into the tool's costing choices, as the pilot costs it:
    (row, None), or (None, why it is not costed). `s` is its PLM row (as the Fab library holds it) with "Content group"
    added; `metres` are its purchase-order metres (they set the rate card quantity band). The purchase history
    (rules/purchases.py) works its fabrics' choices out with this too."""
    import grouping
    why = None
    route = PLM_ROUTE.get(s["dyemethod_name"].lower())
    route_from = "PLM dye method"
    if route is None and s["dyemethod_name"].lower() == "solid" and s["pattern_name"].lower() in ("solid", "textured"):
        # 'Solid' with a solid pattern is read as piece dyed, as on the mill rate card ("piece dyed (solid)").
        # 'Solid' with a print pattern is left out: it could be either.
        route, route_from = "Piece Dyed", "Assumed: dye method 'Solid' with a solid pattern is piece dyed"
    printing = print_costing(route, s["pattern_name"])          # GP, 30 Nov 2026: a print pattern is costed with printing
    if printing:
        route, route_from = printing[0], printing[2]
    weave = s["weavetype_name"] if s["weavetype_name"] in ctx["tool_weaves"] else grouping.weave_of(s["weavetype_name"])
    if weave is not None and weave not in ctx["tool_weaves"]:          # a rate master without that weave: its type's usual one
        weave = GROUP_WEAVE.get(grouping.weave_group(s["weavetype_name"]))
    import counts
    epi, ppi, width = plm_numbers(s)
    # the one count reader (GP, 15 Dec 2026): each side's yarn lines; a held side is not costed and says why
    read = counts.read_sides(s["warpcount"], s["weftcount"], s.get("blend_name") or None, epi=epi or None, ppi=ppi or None)
    warp = weft_yarn = blend = None
    if read["held"]:
        why = "; ".join(read["held"])
    else:       # the cotton yarn each side's lead count names (a blend's cotton is priced on it too, blends.py)
        warp = plm_count(None, ctx["ybc"], line=counts.lead(read["warp"]))
        weft_yarn = plm_count(None, ctx["ybc"], line=counts.lead(read["weft"]))
        if s["Content group"] != "100% cotton":
            blend, why = __import__("blends").choices(s, read)    # a blend: its composition and counts (blends.py)
    if why:
        pass
    elif route is None:
        why = f"Dye method not mapped: {s['dyemethod_name'] or 'blank'}"
    elif weave is None:
        why = f"Weave not mapped: {s['weavetype_name'] or 'blank'}"
    elif epi <= 20 or ppi <= 20:
        why = "EPI or PPI missing"
    elif not 30 <= width <= 75:
        why = "Width missing or not plausible"
    elif blend is None and (warp is None or weft_yarn is None):
        why = f"Yarn count missing from the rate list: {s['warpcount'] or 'blank'} x {s['weftcount'] or 'blank'}"
    if why:
        return None, why
    fin_by_norm = ctx["fin_by_norm"]
    fkey = norm(s["finish_name"]).lstrip("f")
    yd = route == "Yarn Dyed"
    weft, weft_basis = weft_from_plm(s) if yd else (None, "")
    return {"Fabric code": code,
            "Description": f"{s['blend_name']} {s['warpcount']}x{s['weftcount']} / {epi:g}x{ppi:g} {s['weavetype_name']}",
            "Supplier": supplier, "Route": route, "Weave": weave,
            "Finish": fin_by_norm.get(fkey, "Normal"), "Warp yarn": warp, "Weft yarn": weft_yarn,
            "Weft (yarn dyed)": weft, "Weft read from": weft_basis,
            "Print method": printing[1] if printing else None,
            "Print method read from": ("Not in PLM; the Normal print (Rs a metre on a white ground)" if route == "Printed" else
                                       f"Not in PLM; {printing[1]} for a print over yarn dyed cloth (GP, 30 Nov 2026)" if printing and printing[1] else ""),
            "Route read from": route_from,
            "Rate card quantity": quantity_band(route, metres), "PLM pattern": s["pattern_name"],
            "PLM pattern details": s["patterndetails_name"],
            "EPI": epi, "PPI": ppi, "Finished width (in)": round(width, 1),
            "Quoted price (Rs/m)": None if price is None else round(price, 2),
            "Finish as written": s["finish_name"], "Finish mapped": fkey in fin_by_norm,
            "PO metres": metres, "PO lines": lines, **(blend or {}), **yarn_lines(read)}, None


LINE_KEYS = ("Warp yarn lines", "Weft yarn lines", "Count remarks")


def yarn_lines(read):
    """The reader's lines per side and what it assumed, as a costing's choices carry them (the several-yarn costing reads
    'Warp yarn lines' / 'Weft yarn lines'; until it is live a side of several yarns costs on its lead yarn, said)."""
    import counts
    remarks = list(read.get("remarks") or [])
    for side in ("warp", "weft"):
        r = counts.several_remark(side, read.get(side) or [])
        if r:
            remarks.append(f"{side.capitalize()}: {r}")
    return {"Warp yarn lines": read.get("warp") or [], "Weft yarn lines": read.get("weft") or [], "Count remarks": remarks}


# the order size slabs the pilot sets from the purchase-order metres, where the rate master's slabs are these
ORDER_SLABS = {"Below 1,000 m": (0, 1000), "1,000 to 3,000 m": (1000, 3000), "3,000 m and above": (3000, 1e12)}


def order_size(m, metres):
    """The order size slab for these purchase-order metres, as the pilot sets it; None when the rate master's slabs
    are not the three above."""
    if not set(ORDER_SLABS) <= set(m["Order_Slab"]["Order size"].tolist()):
        return None
    return next(k for k, (lo, hi) in ORDER_SLABS.items() if lo <= metres < hi)
