"""GP's path finder (docs/specs/dec15-findings.md R8): the 64 costing situations, S1 to S64 in its order, and which of them one
costing follows (GP, 15 Dec 2026: "New cost is where a person meets the system": every situation can be changed there and
saved back; each cost line names the situation it follows).

One map, one place (CLAUDE.md "Logic stays shared"): masters.situation_of reads its S-number here, /api/meta hands the map to
New cost (web/pages/cost.js), and /api/cost says which situations a costing follows (`of_costing`) and which a cost line
follows (`for_lines`). Nothing here changes a figure: it only names what the costing already did.

Each situation:
    s       its S-number (1 to 64)
    path    its id in GP's path finder ('1.3')
    name    its name as the path finder says it
    stage   the New cost stage it is set in (1 Construction, 2 Yarns per side, 3 Colour, 4 Weave, 5 Finish, 6 Price terms;
            the approved mock-up's grouping, 15 Dec 2026)
    status  'handled', 'partly' or 'not' (R8's "After tracks 1-4")
    fields  New cost's fields that set it (a person changes it there, and it is saved with the costing line)
    popup   'count' (Count breakup) or 'dyed' (Dyed coverage breakup) when a pop-up changes it
    rate    the rate master table its figure comes from (opened read-only from New cost)
    setting a Calculation setting that is the rule for every fabric (Admin may change it there)
Every element opens its panel in New cost (GP, 19 Dec 2026): its figures for this fabric (own_figures.py) and "Add to this
fabric", whether or not its situations have fields, a pop-up, a rate or a setting."""
import re

import own_figures

STAGES = [(1, "Construction"), (2, "Yarns per side"), (3, "Colour"), (4, "Weave"), (5, "Finish"), (6, "Price terms")]

YARNS = ["Warp yarn", "Weft yarn"]
MIX = ["Warp yarn mix", "Weft yarn mix"]
DYE = ["Warp yarn dyeing", "Weft yarn dyeing", "Warp dyed %", "Weft dyed %"]

# (path id, name, stage, status, {fields, popup, rate, setting})
_ROWS = [
    ("0.1", "Grey or finished construction", 1, "partly", {"fields": ["EPI", "PPI"]}),      # always finished: "PPI is" dropped (GP, 16 Dec 2026)
    ("0.2", "Full width vs cuttable width", 1, "partly", {"fields": ["Finished width (in)"]}),
    ("0.3", "Price terms: ex-mill, freight, GST, credit", 6, "handled", {"fields": ["Quoted price (Rs/m)"]}),
    ("1.1", "One yarn in warp and weft", 2, "handled", {"fields": YARNS}),
    ("1.2", "Different counts in warp and weft", 2, "handled", {"fields": YARNS, "popup": "count"}),
    ("1.3", "Several yarns on one side ('+' with a ratio)", 2, "handled", {"fields": MIX, "popup": "count"}),
    ("1.4", "Ratio by ends or by weight", 2, "not", {"popup": "count"}),
    ("1.5", "'+' that is one yarn: +40D, T400, 2/60+40D, 150D+40D", 2, "handled", {"fields": YARNS}),
    ("1.6", "'+ 20 Lycra' with no denier", 2, "partly", {}),
    ("1.7", "Fibre blend in one yarn (no '+')", 2, "partly", {"fields": ["Content"]}),
    ("1.8", "Pick multiplier (e.g. 175×56×2)", 1, "not", {}),
    ("1.9", "Density stripes, empty dents, mock leno", 1, "not", {}),
    ("1.10", "Oxford, matt, basket (paired ends)", 2, "partly", {"fields": ["Weave"]}),
    ("1.11", "Pick-and-pick or several weft colours", 2, "partly", {"fields": ["Weft yarn mix"], "popup": "dyed"}),
    ("2.1", "Other count systems (Nm, lea, denier, tex, worsted)", 2, "handled", {"fields": ["Count system", "Warp count", "Weft count"], "popup": "count"}),
    ("2.2", "Ply yarn resultant count (2/80 → 40)", 2, "handled", {"fields": YARNS, "popup": "count"}),
    ("2.3", "Ply twist shortening", 2, "not", {}),
    ("2.4", "Siro / Elli-twist written 2/xx", 2, "handled", {"fields": YARNS}),
    ("2.5", "Slub yarn", 2, "not", {}),
    ("2.6", "Core-spun count convention and spandex draft", 2, "partly", {"fields": YARNS}),
    ("2.7", "Dyed-yarn weight loss", 2, "not", {}),
    ("2.8", "High-twist, crepe, voile", 2, "not", {}),
    ("3.1", "Yarn price table", 2, "partly", {"fields": YARNS, "rate": "Yarn_Rates"}),
    ("3.2", "Fine counts (60s, 80s, 2/80, 2/100)", 2, "partly", {"fields": YARNS, "rate": "Yarn_Rates"}),
    ("3.3", "Ply yarn price", 2, "handled", {"fields": YARNS, "rate": "Yarn_Rates"}),
    ("3.4", "Stretch yarn price", 2, "partly", {"fields": YARNS, "rate": "Yarn_Rates"}),
    ("3.5", "Certified fibre (organic, BCI, Supima, GRS)", 2, "partly", {"fields": YARNS, "rate": "Yarn_Rates"}),
    ("3.6", "Yarn dyeing by shade", 3, "handled", {"fields": DYE, "popup": "dyed", "rate": "Yarn_Dyeing"}),
    ("3.7", "Already-coloured yarn: melange, grindle, indigo", 3, "handled", {"fields": YARNS}),
    ("3.8", "Stripe vs check: is the weft dyed?", 3, "handled", {"fields": ["Pattern", "Weft (yarn dyed)"], "popup": "dyed"}),
    ("3.9", "Chambray (dyed warp, white weft)", 3, "handled", {"fields": ["Weft (yarn dyed)"], "rate": "Weft_Options"}),
    ("3.10", "Dyeing add-ons for other fibres", 3, "partly", {"fields": ["Content"]}),
    ("4.1", "Selvedge and catch-cord ends", 1, "not", {}),
    ("4.2", "Warp crimp", 1, "partly", {"rate": "Warp_Crimp"}),
    ("4.3", "Weft length per pick (reed space + fringe)", 1, "partly", {"fields": ["Reed space (in)"], "rate": "Reed_Width"}),
    ("4.4", "Stretch fabrics", 4, "partly", {"fields": ["Content"], "rate": "Reed_Width"}),
    ("4.5", "Second warp beam (seersucker, piqué, bedford)", 4, "partly", {"fields": ["Top beam"], "rate": "Dobby_Charges"}),
    ("4.6", "Extra weft or warp figures (clip spot, fil coupé)", 4, "not", {}),
    ("4.7", "Pile: corduroy, velveteen", 4, "partly", {"fields": ["Weave"], "rate": "Dobby_Charges"}),
    ("4.8", "Double cloth", 4, "partly", {"fields": ["Weave"], "rate": "Weaving_Types"}),
    ("4.9", "Leno / gauze", 4, "not", {}),
    ("4.10", "Jacquard / mixed weaves", 4, "partly", {"fields": ["Weave"], "rate": "Weaving_Types"}),
    ("4.11", "Weight check against the spec (GSM)", 1, "handled", {"fields": ["GSM on the spec sheet"]}),
    ("5.1", "Weaving rate by weave and pattern", 4, "handled", {"fields": ["Weave", "Pattern", "Weaving rate override (Rs/pick)"], "rate": "Weaving_Types"}),
    ("5.2", "Loom type and pattern surcharges", 4, "not", {}),
    ("5.3", "Fine counts and high picks", 4, "not", {}),
    ("5.4", "Sizing and warping", 4, "handled", {"rate": "Warp_Sizing"}),
    ("5.5", "Mill tier", 4, "partly", {"fields": ["Mill tier"], "rate": "Mill_Tier"}),
    ("5.6", "Set-ups per warp, beam and design", 4, "partly", {}),
    ("5.7", "What a mill's per-pick rate includes", 4, "partly", {}),
    ("6.1", "Piece dyeing by shade and fibre", 3, "handled", {"fields": ["Route", "Piece shade"], "rate": "Piece_Dye_Shades"}),
    ("6.2", "Finishing by weight band", 5, "handled", {"fields": ["Finish"], "rate": "Finishing_Base"}),
    ("6.3", "Finish upcharges", 5, "partly", {"fields": ["Finish"], "rate": "Finishing_Rates"}),
    ("6.4", "Printing", 3, "partly", {"fields": ["Print method", "Print ground"], "rate": "Print_Methods"}),
    ("6.5", "Grey-to-finished weight loss", 5, "not", {}),
    ("7.1", "Process wastage, overhead and margin by class", 6, "partly", {"rate": "Class_Defaults", "setting": "Overhead on"}),
    ("7.2", "Seconds and value loss", 6, "not", {}),
    ("7.3", "Reprocessing and tighter acceptance", 6, "not", {}),
    ("8.1", "Order size", 6, "handled", {"fields": ["Order size", "Rate card quantity", "Order quantity (m)"], "rate": "Quantity_Terms"}),
    ("8.2", "Colourways", 6, "not", {}),
    ("8.3", "Development: lab dips, handlooms, strike-offs", 6, "not", {}),
    ("8.4", "Yarn price date", 6, "handled", {}),
    ("8.5", "Fair range per fabric family", 6, "handled", {}),
    ("8.6", "Packing, testing, commission", 6, "not", {}),
]
SITUATIONS = [dict(s=i + 1, path=p, name=n, stage=st, status=stat, fields=list(o.get("fields") or []), popup=o.get("popup"),
                   rate=o.get("rate"), setting=o.get("setting")) for i, (p, n, st, stat, o) in enumerate(_ROWS)]
BY_PATH = {x["path"]: x for x in SITUATIONS}
assert len(SITUATIONS) == 64 and len(BY_PATH) == 64

# GP, 16 Dec 2026: the 24 elements a person reads (E1 to E24, in New cost's page order), each the situations it covers. The 64
# stay the inner detail above; this is the one map from them to the elements (a remark or line saved with an S-number is
# shown as its element by element_of).
_ELEMENTS = [  # (name, stage, S-numbers)
    ("Ends, picks and width", 1, [1, 2]),
    ("Weft length and warp take-up: reed width, crimp, selvedge", 1, [33, 34, 35]),
    ("Unusual density: density stripes, empty dents", 1, [11, 12]),
    ("Weight check against the spec GSM", 1, [43]),
    ("Warp and weft yarn and count", 2, [4, 5, 15]),
    ("Ply and twisted yarns: 2/80, siro", 2, [16, 17, 18]),
    ("Several yarns on a side: mix, ratio", 2, [6, 7, 14]),
    ("Stretch: core-spun, Lycra", 2, [8, 9, 20, 36]),
    ("Fibre content and blends", 2, [10]),
    ("Special yarns: slub, crepe, high twist", 2, [19, 22]),
    ("Yarn price", 2, [23, 24, 25, 26, 27]),
    ("Yarn dyeing by shade and dyed share", 3, [21, 28, 29, 32]),
    ("Stripe, check or chambray: is the weft dyed?", 3, [30, 31]),
    ("Piece dyeing", 3, [51]),
    ("Printing", 3, [54]),
    ("Weave, weaving and sizing", 4, [13, 42, 44, 47]),
    ("Loom and pattern extras: loom type, high picks", 4, [45, 46]),
    ("Special weaves: top beam, corduroy, double cloth, leno", 4, [37, 38, 39, 40, 41]),
    ("Mill tier and set-ups", 4, [48, 49, 50]),
    ("Finishing, finish extras, weight lost in finishing", 5, [52, 53, 55]),
    ("Wastage, overhead and margin", 6, [56, 57, 58]),
    ("Order size and colourways", 6, [59, 60]),
    ("Development and extras: lab dips, packing, testing", 6, [61, 64]),
    ("Quote basis: ex-mill, yarn price month, fair range", 6, [3, 62, 63]),
]
E_OF_S = {s: i + 1 for i, (_, _, ss) in enumerate(_ELEMENTS) for s in ss}
assert len(_ELEMENTS) == 24 and sorted(E_OF_S) == list(range(1, 65))
assert [st for _, st, _ in _ELEMENTS] == sorted(st for _, st, _ in _ELEMENTS)        # page order: the stages in turn


def _union(xs):
    return list(dict.fromkeys(v for x in xs for v in x))


def _status(ss):
    st = {SITUATIONS[s - 1]["status"] for s in ss}
    return "built" if st == {"handled"} else "not" if st == {"not"} else "partly"


ELEMENTS = []
for _i, (_name, _stage, _ss) in enumerate(_ELEMENTS):
    _sits = [SITUATIONS[s - 1] for s in _ss]
    ELEMENTS.append(dict(e=_i + 1, name=_name, stage=_stage, situations=[f"S{s}" for s in _ss], status=_status(_ss),
                         fields=_union(x["fields"] for x in _sits), popups=_union([x["popup"]] for x in _sits if x["popup"]),
                         rates=_union([x["rate"]] for x in _sits if x["rate"]),
                         settings=_union([x["setting"]] for x in _sits if x["setting"])))


def element_of(s):
    """'S6' (or 6) -> 'E7'; an 'E7' stays as it is; None when neither."""
    t = str(s or "").strip().upper()
    if t.startswith("E") and t[1:].isdigit() and 1 <= int(t[1:]) <= 24:
        return t
    n = int(t[1:]) if t.startswith("S") and t[1:].isdigit() else int(t) if t.isdigit() else None
    e = E_OF_S.get(n)
    return f"E{e}" if e else None


def elements_of(applies):
    """of_costing's answer by element: {'E7': {'text': the readings joined, 'assumed': any assumed, 'situations': [...]}}."""
    out = {}
    for s, v in (applies or {}).items():
        e = element_of(s)
        if not e:
            continue
        x = out.setdefault(e, {"text": "", "assumed": False, "situations": []})
        if v.get("text") and v["text"] not in x["text"].split("; "):
            x["text"] = f"{x['text']}; {v['text']}" if x["text"] else v["text"]
        x["assumed"] = x["assumed"] or bool(v.get("assumed"))
        x["situations"].append(s)
    return dict(sorted(out.items(), key=lambda kv: int(kv[0][1:])))


def elements_list(ss):
    """A line's S-numbers as its elements, in order, each once."""
    return sorted(dict.fromkeys(e for e in (element_of(s) for s in ss or []) if e), key=lambda e: int(e[1:]))


def situation_of(path_id):
    """'1.3' -> 'S6' (the path finder's order); None when not one of the 64."""
    x = BY_PATH.get(str(path_id))
    return f"S{x['s']}" if x else None


def catalogue():
    """The map New cost draws (/api/meta): the stages and the 64, each with what changes it; and the 24 elements a person
    reads (GP, 16 Dec 2026), each the union of its situations' fields, pop-ups, rates and settings."""
    return {"stages": [{"n": n, "name": name, "ids": [x["s"] for x in SITUATIONS if x["stage"] == n]} for n, name in STAGES],
            "list": [dict(x, can_change=bool(x["fields"] or x["popup"] or x["rate"] or x["setting"]), element=element_of(x["s"]))
                     for x in SITUATIONS],
            "elements": {"stages": [{"n": n, "name": name, "ids": [x["e"] for x in ELEMENTS if x["stage"] == n]} for n, name in STAGES],
                         # GP, 19 Dec 2026: every element opens its panel (its figures for this fabric, and Add to this fabric)
                         "list": [dict(x, can_change=True) for x in ELEMENTS],
                         "own": own_figures.catalogue()}}


# ------------------------------------------------------------------ which situations one costing follows
def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _blank(v):
    return v is None or (isinstance(v, str) and not v.strip())


def _g(v, d=2):
    """A figure as said: commas, at most d places, no trailing zeros after the point."""
    if not isinstance(v, (int, float)):
        return str(v)
    t = f"{v:,.{d}f}"
    return t.rstrip("0").rstrip(".") if "." in t else t


def _const(res, name):
    return next((c for c in res.get("constants") or [] if c.get("name") == name), None)


def _rate(res, item):
    return next((u for u in res.get("rates_used") or [] if u.get("Item") == item), None)


def _lines(res, bucket=None):
    return [ln for b in res.get("buckets") or [] if bucket is None or b["name"] == bucket for ln in b["lines"]]


def of_costing(sel, res):
    """{'S6': {'text': this fabric's reading, 'assumed': True when the costing assumed it (a remark names it)}} for every
    situation this costing follows. res: masters.cost's result (or /api/cost's answer, which carries the same keys)."""
    sel = sel or {}
    out = {}

    def on(path, text, assumed=False):
        s = situation_of(path)
        if s:
            out[s] = {"text": str(text), "assumed": bool(assumed)}
    inp = res.get("inputs") or {}
    wl, fl = res.get("warp_lines") or [], res.get("weft_lines") or []
    nw, nf = max(1, len(wl)), max(1, len(fl))
    on("0.1", "Finished: EPI and PPI are the finished fabric's")
    width = _f(sel.get("Finished width (in)")) or _f(inp.get("width_in"))
    if width:
        on("0.2", f"Full width {_g(width)} in")
    on("0.3", "Ex-mill")
    warp_ne, weft_ne = _f(inp.get("warp_ne")), _f(inp.get("weft_ne"))
    same_yarn = nw == 1 and nf == 1 and sel.get("Warp yarn") == sel.get("Weft yarn") and _blank(sel.get("Warp count")) and _blank(sel.get("Weft count"))
    if same_yarn:
        on("1.1", f"{sel.get('Warp yarn')} both ways")
    elif warp_ne and weft_ne:
        on("1.2", f"Warp {_g(warp_ne)} Ne, weft {_g(weft_ne)} Ne")
    if nw > 1 or nf > 1:
        on("1.3", f"Warp: {nw} yarn{'s' if nw > 1 else ''}; weft: {nf} yarn{'s' if nf > 1 else ''}")
        on("1.4", "Shares of the ends (warp) and picks (weft)")
    keys = " ".join(str(x.get("yarn") or x.get("label") or "") for x in wl + fl) + " " + " ".join(str(sel.get(k) or "") for k in YARNS + MIX)
    if re.search(r"\+\s*\d+\s*d\b|core|lycra|spandex", keys, re.I):
        on("1.5", "A core-spun yarn, costed as one yarn")
    fib = res.get("fibres") or {}
    content = str(sel.get("Content") or "")
    if fib or (content and not content.lower().startswith("100% cotton")):
        on("1.7", content or "A blend")
    weave = str(sel.get("Weave") or "")
    if re.search(r"oxford|matt|basket", weave, re.I):
        on("1.10", weave)
    if nf > 1:
        on("1.11", f"{nf} weft yarns")
    system = str(sel.get("Count system") or "")
    if (system and "(Ne)" not in system and not (_blank(sel.get("Warp count")) and _blank(sel.get("Weft count")))):
        on("2.1", f"Counts typed in {system}")
    plies = re.search(r"(?<![\d.])[2-4]\s*/\s*\d", keys)
    if plies:
        on("2.2", "A ply yarn, weighed at its resultant count")
        on("3.3", "A ply yarn's own price")
    if re.search(r"siro|elli", keys, re.I):
        on("2.4", "Siro, weighed at its resultant count")
    yr = [u for u in res.get("rates_used") or [] if u.get("Item") in YARNS]
    if yr:
        ph = [u for u in yr if u.get("placeholder") or str(u.get("Basis") or "").startswith("Placeholder")]
        on("3.1", "Yarn prices: " + ", ".join(f"Rs {_g(u['Value'], 0)}/kg" for u in yr if isinstance(u.get("Value"), (int, float)))
           + (": a placeholder" if ph else ""), assumed=bool(ph))
    nes = [x for x in (_f(x.get("ne")) for x in wl + fl) if x] or [x for x in (warp_ne, weft_ne) if x]
    if any(n >= 60 for n in nes) or plies and any(n >= 40 for n in nes):
        on("3.2", "A fine count")
    if re.search(r"elastane|lycra|spandex|stretch", keys + " " + content, re.I):
        on("3.4", "A stretch yarn")
        on("4.4", "A stretch fabric")
    route = str(sel.get("Route") or "")
    yd = route == "Yarn Dyed"
    dye_lines = [ln for ln in _lines(res, "Yarn dyeing") if abs(ln["amount"]) >= 0.005]
    if dye_lines:
        on("3.6", "; ".join(f"{ln['name'].split(': ', 1)[-1] if ': ' in ln['name'] else ln['name'].replace(' yarn dyeing', '')} "
                             f"{_shade_of(res, ln['name'], sel)}" for ln in dye_lines))
    if any("a dyed yarn" in str(u.get("Choice") or "") for u in res.get("rates_used") or []):
        on("3.7", "A dyed yarn (melange, grindle): no yarn dyeing")
    pattern = str(sel.get("Pattern") or "")
    if yd and re.search(r"stripe|check", pattern, re.I):
        weft_dyed = any(ln["name"].startswith("Weft") for ln in dye_lines)
        on("3.8", f"{pattern}: weft {'dyed' if weft_dyed else 'not dyed'}")
    weft_opt = str(sel.get("Weft (yarn dyed)") or "")
    if yd and re.search(r"chambray", weft_opt + " " + pattern, re.I):
        on("3.9", weft_opt or pattern)
    if fib and any(abs(ln["amount"]) >= 0.005 for ln in dye_lines):
        on("3.10", "A blend's dyeing")
    crimp = _const(res, "Warp crimp")
    if crimp:
        on("4.2", f"Warp crimp {_g(crimp['value'] * 100, 1)}% ({crimp.get('source')})")
    reed = _f(inp.get("reed_in"))
    if reed:
        on("4.3", f"Reed space {_g(reed)} in" + ("" if not _blank(sel.get("Reed space (in)")) else " (from the width)"))
    beam = str(sel.get("Top beam") or "")
    if beam and beam.lower() not in ("no", "none"):
        on("4.5", f"Top beam: {beam}")
    if re.search(r"cord|velvet", weave, re.I):
        on("4.7", weave)
    if re.search(r"double", weave, re.I):
        on("4.8", weave)
    if re.search(r"jacquard", weave, re.I):
        on("4.10", weave)
    gsm = _f(res.get("gsm"))
    spec = _f(sel.get("GSM on the spec sheet"))
    if spec and gsm:
        on("4.11", f"{_g(gsm, 1)} g/m² against spec {_g(spec, 0)}: {_g((gsm - spec) / spec * 100, 1)}%")
    wv = _rate(res, "Weaving")
    if wv:
        on("5.1", str(wv.get("Choice") or weave))
    sz = [u for u in res.get("rates_used") or [] if u.get("Item") == "Sizing"]
    if sz:
        on("5.4", "; ".join(str(u.get("Choice")) for u in sz))
    tier = _rate(res, "Mill tier")
    if tier:
        on("5.5", str(tier.get("Choice")))
    if route == "Piece Dyed" or (route == "Printed" and str(sel.get("Print ground") or "") == "Dyed"):
        on("6.1", f"Piece dyeing, {sel.get('Piece shade') or 'Medium'}")
    fin = _rate(res, "Finishing")
    if fin:
        on("6.2", str(fin.get("Choice")))
    up = next((ln for ln in _lines(res) if ln["name"] == "Finish upcharge"), None)
    if up and abs(up["amount"]) >= 0.005:
        on("6.3", f"{sel.get('Finish')}: Rs {_g(up['amount'])}/m")
    pr = next((ln for ln in _lines(res) if ln["name"] == "Print method"), None)
    if route == "Printed" or (pr and abs(pr["amount"]) >= 0.005):
        on("6.4", f"{sel.get('Print method') or 'Normal'} print")
    cls = _rate(res, "Overhead, margin, weaving wastage")
    oh_on = (_const(res, "Overhead on") or {}).get("value")
    if cls:
        on("7.1", f"{cls.get('Value')}" + (f"; overhead on {str(oh_on).lower()}" if oh_on else ""),
           assumed=bool(cls.get("placeholder")))
    q = str(sel.get("Rate card quantity") or "")
    osz = _rate(res, "Order size")
    if q and not q.lower().startswith("not"):
        on("8.1", f"Quantity band {q}")
    elif osz:
        on("8.1", str(osz.get("Choice")))
    ro = res.get("rates_of") or {}
    on("8.4", ro.get("text") or "Today's rates")
    if res.get("quote") is not None:
        on("8.5", "The range against should-cost for this fabric type")
    # a cost added to an element for this fabric (own_figures.py, GP 19 Dec 2026): that element is in this fabric
    for ln in _lines(res, "Upcharges and quantity terms"):
        m = re.match(r"E(\d+) [^:]*: (.*)", ln["name"])
        if m and 1 <= int(m.group(1)) <= 24:
            s = ELEMENTS[int(m.group(1)) - 1]["situations"][0]
            if s not in out:
                out[s] = {"text": f"Added for this fabric: {m.group(2)}", "assumed": False}
    # what the costing assumed: the remark names the situation (masters.resolve's remarks)
    for r in res.get("remarks") or []:
        s = r.get("situation")
        if s and r.get("link") == "own":         # a figure typed for this fabric (GP, 19 Dec 2026): the person's own, no assumption
            if s not in out:
                out[s] = {"text": r.get("text") or "", "assumed": False}
            continue
        if s:
            if s in out:
                out[s]["assumed"] = True
            else:
                out[s] = {"text": r.get("text") or "", "assumed": True}
    return out


def _shade_of(res, line_name, sel):
    """A yarn dyeing line's shade, from the rate it used ('Cotton 40S: Medium' or 'Medium')."""
    item = line_name.split(":", 1)[0]
    label = line_name.split(": ", 1)[1] if ": " in line_name else None
    for u in res.get("rates_used") or []:
        if u.get("Item") != item:
            continue
        ch = str(u.get("Choice") or "")
        if label is None or ch.startswith(label + ":"):
            return ch.split(": ", 1)[-1]
    return ""


# ------------------------------------------------------------------ the situations each cost line follows
_LINE_S = [  # (line name or prefix, path ids)
    ("Warp yarn dyeing", ["3.6"]), ("Weft yarn dyeing", ["3.6", "3.8"]),
    ("Warp yarn", ["3.1"]), ("Weft yarn", ["3.1", "4.3"]),
    ("Sizing", ["5.4"]), ("Weaving wastage", ["7.1"]), ("Weaving", ["5.1"]),
    ("Piece dyeing", ["6.1"]), ("Finishing", ["6.2"]), ("Extra charge", []),
    ("Final process wastage", ["7.1"]), ("Mill overhead", ["7.1"]), ("Order size overhead", ["8.1"]), ("Mill margin", ["7.1"]),
    ("Print method", ["6.4"]), ("Corduroy pile cutting", ["4.7"]), ("Top beam", ["4.5"]), ("Weft dyeing, flat charge", ["3.9"]),
    ("Finish upcharge", ["6.3"]), ("Small-lot upcharge", ["8.1"]), ("Volume discount", ["8.1"]),
]
# a line's rates: the rates_used items behind it
_LINE_RATES = {"Warp yarn": "Warp yarn", "Weft yarn": "Weft yarn", "Warp yarn dyeing": "Warp yarn dyeing", "Weft yarn dyeing": "Weft yarn dyeing",
               "Sizing": "Sizing", "Weaving": "Weaving", "Finishing": "Finishing", "Weaving wastage": "Overhead, margin, weaving wastage",
               "Mill overhead": "Overhead, margin, weaving wastage", "Mill margin": "Overhead, margin, weaving wastage",
               "Order size overhead": "Order size", "Piece dyeing": "Piece dyeing", "Final process wastage": "Final process wastage"}


def for_lines(res, applies=None):
    """{line name: {'s': ['S23', ...], 'rates': [index into rates_used, ...]}} for every cost line of the costing; only the
    situations this costing follows (applies, of_costing's answer) are named, plus each line's own."""
    applies = applies if applies is not None else of_costing({}, res)
    used = res.get("rates_used") or []
    many = {"Warp": len(res.get("warp_lines") or []) > 1, "Weft": len(res.get("weft_lines") or []) > 1}
    out = {}
    for ln in _lines(res):
        name = ln["name"]
        base, label = (name.split(": ", 1) + [None])[:2]
        ids = next((p for k, p in _LINE_S if base == k), None)
        if ids is None:
            ids = next((p for k, p in _LINE_S if base.startswith(k)), [])
        ss = [situation_of(p) for p in ids]
        added = re.match(r"E(\d+) ", base) if not ids else None
        if added and 1 <= int(added.group(1)) <= 24:        # a cost added to an element for this fabric (own_figures.py, GP 19 Dec 2026)
            ss = [ELEMENTS[int(added.group(1)) - 1]["situations"][0]]
            out[name] = {"s": ss, "rates": []}
            continue
        side = base.split(" ", 1)[0]
        if base in ("Warp yarn", "Weft yarn"):
            if many.get(side):
                ss.insert(0, situation_of("1.3"))
            for p in ("2.2", "3.2", "1.5", "1.7", "2.1"):
                if situation_of(p) in applies and situation_of(p) not in ss:
                    ss.append(situation_of(p))
        if base == "Weft yarn dyeing" and situation_of("3.8") not in applies:
            ss = [s for s in ss if s != situation_of("3.8")]
        if base in ("Sizing", "Warp yarn dyeing") and many.get("Warp"):
            ss.insert(0, situation_of("1.3"))
        if base == "Finishing" and situation_of("4.11") in applies:
            ss.append(situation_of("4.11"))
        if base == "Mill overhead" and situation_of("8.1") in applies:
            ss.append(situation_of("8.1"))
        item = _LINE_RATES.get(base)
        rates = [i for i, u in enumerate(used) if item and u.get("Item") == item
                 and (label is None or str(u.get("Choice") or "").startswith(label))]
        out[name] = {"s": list(dict.fromkeys(s for s in ss if s)), "rates": rates}
    return out
