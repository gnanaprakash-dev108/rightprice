"""Every element's figures for this fabric (GP, 19 Dec 2026: "i or team cant assure only mapped path is correct, so all elements
need to be editable at FE-create cost, if path not mapped, path can be added, if mapped path having error can edit value").

One list, one place (CLAUDE.md "Logic stays shared"): the figures a person may type for one fabric, each in the element (E1 to
E24, situations.py) whose panel shows it, and the costs a person may add to an element. masters.resolve reads them after the
rate lookup (apply), /api/meta hands the list to New cost (web/pages/cost.js, catalogue), /api/cost says what each figure
was on the rate card and what was used (report), and Create cost checks keeps their ranges (rules/choices.py LIMITS).

A figure typed is used for that line only: the rate card is never changed. Blank = the rate card's. Each one typed is said in
the Remarks ("Typed for this fabric: warp crimp 8% (rate card 6%)") and, once saved, in the line's Log as an input change.
An added cost (Rs a metre and a short note, several to an element) is its own cost line, "E3 Unusual density: <note>", on
the price like the Extra charge (not marked up)."""
import json
import re

# (key in the choices, element, engine input key (engine.compute), label in words, unit, lowest, highest, rates_used items it
# stands for). Unit "%": typed as a percent (8), the engine's share (0.08). The first three keys of E11 and E16 are the
# template's own override columns (masters.TEMPLATE_COLUMNS), read where the yarn and weaving rates are looked up; the rest
# are read by apply below. lowest / highest: the defaults of Create cost checks (rules/choices.py), editable there.
_FIGURES = [
    ("Own warp crimp (%)", 2, "warp_crimp", "Warp crimp", "%", 0, 30, ("Warp crimp",)),
    ("Warp yarn price override", 11, "warp_rate", "Warp yarn price", "Rs/kg", 1, 5000, ("Warp yarn",)),
    ("Weft yarn price override", 11, "weft_rate", "Weft yarn price", "Rs/kg", 1, 5000, ("Weft yarn",)),
    ("Own warp yarn dyeing (Rs/kg)", 12, "warp_dye", "Warp yarn dyeing", "Rs/kg", 0, 1000, ("Warp yarn dyeing",)),
    ("Own weft yarn dyeing (Rs/kg)", 12, "weft_dye", "Weft yarn dyeing", "Rs/kg", 0, 1000, ("Weft yarn dyeing",)),
    ("Own weft dyeing flat charge (Rs/m)", 13, "weft_dye_per_m", "Weft dyeing, flat charge", "Rs/m", 0, 200, ("Weft dyeing, flat charge",)),
    ("Own piece dyeing (Rs/kg)", 14, "piece_dye_rate", "Piece dyeing", "Rs/kg", 0, 1000, ("Piece dyeing", "Printing ground", "Bleaching")),
    ("Own print charge (Rs/m)", 15, "print_per_m", "Print charge", "Rs/m", 0, 500, ("Print method",)),
    ("Weaving rate override (Rs/pick)", 16, "weaving_rate", "Weaving rate", "Rs/pick", 0.05, 2, ("Weaving",)),
    ("Own sizing (Rs/kg)", 16, "sizing_rate", "Sizing", "Rs/kg", 0, 200, ("Sizing",)),
    ("Own top beam (Rs/m)", 18, "top_beam_per_m", "Top beam", "Rs/m", 0, 200, ("Top beam",)),
    ("Own corduroy pile cutting (Rs/m)", 18, "dobby_shaft_per_m", "Corduroy pile cutting", "Rs/m", 0, 200, ("Corduroy pile cutting",)),
    ("Own finishing (Rs/kg)", 20, "finishing_rate", "Finishing", "Rs/kg", 0, 500, ("Finishing", "Finish top-up")),
    ("Own finish upcharge (Rs/m)", 20, "finish_upcharge_per_m", "Finish upcharge", "Rs/m", 0, 200, ("Finish upcharge",)),
    ("Own warp yarn wastage (%)", 21, "warp_wastage", "Warp yarn wastage", "%", 0, 30, ()),
    ("Own weft yarn wastage (%)", 21, "weft_wastage", "Weft yarn wastage", "%", 0, 30, ()),
    ("Own weaving wastage (%)", 21, "process_wastage", "Weaving wastage", "%", 0, 30, ()),
    ("Own final process wastage (%)", 21, "final_wastage", "Final process wastage", "%", 0, 30, ("Final process wastage",)),
    ("Own overhead (%)", 21, "overhead", "Overhead", "%", 0, 50, ()),
    ("Own margin (%)", 21, "margin", "Margin", "%", 0, 50, ()),
    ("Own order size overhead (%)", 22, "small_lot_oh", "Order size overhead", "%", 0, 50, ()),
    ("Own small-lot upcharge (%)", 22, "small_lot_pct", "Small-lot upcharge", "%", 0, 50, ("Small-lot upcharge",)),
    ("Own volume discount (Rs/m)", 22, "volume_discount_per_m", "Volume discount", "Rs/m", 0, 100, ("Volume discount",)),
]
FIGURES = [dict(key=k, e=e, input=i, label=lb, unit=u, lo=lo, hi=hi, items=list(it)) for k, e, i, lb, u, lo, hi, it in _FIGURES]
BY_KEY = {f["key"]: f for f in FIGURES}
BY_INPUT = {f["input"]: f for f in FIGURES}
# the template's override columns: masters.resolve reads them where it looks the rate up (their ranges stay New cost's own)
READ_IN_PLACE = ("Warp yarn price override", "Weft yarn price override", "Weaving rate override (Rs/pick)")
OWN = [f for f in FIGURES if f["key"] not in READ_IN_PLACE]          # the ones apply reads, refused here out of range
# refused here out of range too: the yarn price overrides (their range in Create cost checks; an upload's row out of range is
# left out in these words). The weaving rate override keeps New cost's own check.
CHECKED = OWN + [f for f in FIGURES if f["input"] in ("warp_rate", "weft_rate")]
ADDED = "Added costs"           # the choice that holds a line's added costs: JSON [{"e": "E3", "rs": 2.5, "note": "..."}]
ADDED_LIMIT = ("Added cost (Rs/m)", -500, 500)
NOTE_MAX = 60
TYPED = "Typed for this fabric"
NOTE_BANNED = '<>&"'         # never in a note: it becomes part of a cost line's name, shown on every page (and in a tooltip)
ADDED_MAX = 20               # added costs on one line, at most
# a figure with no rates_used entry of its own sits in a shared one (masters.resolve's note): (its Item, the word its part
# of the Value starts with); a figure typed rewrites that part, so Rates used never shows the rate card's beside the typed one
_IN_SHARED = {"warp_wastage": (("Yarn and process wastage", "warp"),), "weft_wastage": (("Yarn and process wastage", "weft"),),
              "process_wastage": (("Overhead, margin, weaving wastage", "wastage"),),
              "overhead": (("Overhead, margin, weaving wastage", "overhead"), ("Mill tier", "overhead")),
              "margin": (("Overhead, margin, weaving wastage", "margin"), ("Mill tier", "margin")),
              "small_lot_oh": (("Order size", "overhead"),)}
assert len(BY_KEY) == len(FIGURES) and len(BY_INPUT) == len(FIGURES)


def _num(v):
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return float("nan")
    return None if x != x else x         # a blank cell of a sheet (NaN) is blank


def _g(v, d=2):
    t = f"{v:,.{d}f}"
    return t.rstrip("0").rstrip(".") if "." in t else t


def say(f, engine_value):
    """A figure as a person reads it: 8%, Rs 2.5/m, Rs 0.21/pick."""
    if engine_value is None:
        return "none"
    if f["unit"] == "%":
        return f"{_g(engine_value * 100)}%"
    return f"Rs {_g(engine_value, 4 if f['unit'] == 'Rs/pick' else 2)}/{f['unit'].split('/')[1]}"


def shown(f, engine_value):
    """The engine's figure in the unit typed (a share as its percent)."""
    if engine_value is None:
        return None
    return round(engine_value * 100, 6) if f["unit"] == "%" else round(engine_value, 6)


def typed(sel, f):
    """The figure typed for this fabric in the engine's unit, None when blank. Raises ValueError for what is not a number or is
    below zero (the ranges a person may type are Create cost checks', refused in rules/costing.py check)."""
    x = _num((sel or {}).get(f["key"]))
    if x is None:
        return None
    if x != x or x in (float("inf"), float("-inf")):        # what is not a number
        raise ValueError(f"'{f['key']}' must be a number")
    if x < 0:
        raise ValueError(f"'{f['key']}' cannot be below zero")
    if f["unit"] == "%":
        if x >= 100:
            raise ValueError(f"'{f['key']}' is a percent below 100")
        return x / 100
    return x


def _element_name(e):
    import situations
    return situations.ELEMENTS[e - 1]["name"].split(":", 1)[0]


def _first_situation(e):
    import situations
    return situations.ELEMENTS[e - 1]["situations"][0]


def apply(sel, inp, used, sources, labels, remark, note, card=None, only=None, skip=()):
    """The figures typed for this fabric, put in place of the rate card's in inp (masters.resolve, after its lookups). card: the
    rate card's figure of a template override column (yarn price, weaving rate) read in place, {input key: value or None}.
    only: the input keys to apply now (the warp crimp before the weight is worked out); None: every one but skip. Each typed figure
    is said in the Remarks and its rates_used entry, and its line's words, say "Typed for this fabric". Returns
    {input key: rate card figure} of the ones applied."""
    card = card or {}
    done = {}
    for f in FIGURES:
        k = f["input"]
        if only is not None and k not in only:
            continue
        if k in skip:
            continue
        v = typed(sel, f)
        if v is None:
            continue
        if f["key"] in READ_IN_PLACE:
            was = card.get(k)
        else:
            was = inp.get(k)
            inp[k] = v
            gone = [u for u in used if u.get("Item") in f["items"]]
            item = gone[0]["Item"] if gone else f["label"]
            used[:] = [u for u in used if u.get("Item") not in f["items"]]
            note(item, f"{TYPED} (rate card: " + (say(f, was) if was is not None else "none") + ")", v, f["unit"] if f["unit"] != "%" else "share",
                 f"Typed override: for this fabric only; rate card {say(f, was) if was is not None else 'none'}")
            for item, word in _IN_SHARED.get(k, ()):
                for u in used:
                    if u.get("Item") == item and isinstance(u.get("Value"), str):
                        u["Value"] = ", ".join(re.sub(rf"^{word} \S+", f"{word} {say(f, v)} ({TYPED.lower()})", p)
                                               for p in u["Value"].split(", "))
            sources[k] = f"{TYPED} (rate card {say(f, was)})" if was is not None else TYPED
            labels[k] = TYPED
        done[k] = was
        where = "yarn prices" if k in ("warp_rate", "weft_rate") else "rate card"
        remark(f"{TYPED}: {f['label'][0].lower() + f['label'][1:]} {say(f, v)}" + (f" ({where} {say(f, was)})" if was is not None else ""),
               _first_situation(f["e"]), "own")
    return done


def added(sel):
    """The costs added to this fabric, each its own line: [{"e": 3, "name": "E3 Unusual density: stripes", "amount": 2.5,
    "note": "stripes"}]. Raises ValueError for what cannot be read."""
    raw = (sel or {}).get(ADDED)
    if raw is None or (isinstance(raw, str) and not raw.strip()) or (isinstance(raw, float) and raw != raw):
        return []
    try:
        items = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        raise ValueError(f"'{ADDED}' cannot be read") from None
    if not isinstance(items, list):
        raise ValueError(f"'{ADDED}' cannot be read")
    if len(items) > ADDED_MAX:
        raise ValueError(f"At most {ADDED_MAX} costs can be added to one fabric; this one has {len(items)}")
    out, names = [], set()
    for x in items:
        if not isinstance(x, dict):
            raise ValueError(f"'{ADDED}' cannot be read")
        t = str(x.get("e") or "").strip().upper().lstrip("E")
        if not t.isdigit() or not 1 <= int(t) <= 24:
            raise ValueError(f"'{ADDED}': '{x.get('e')}' is not an element E1 to E24")
        e = int(t)
        rs = _num(x.get("rs"))
        if rs is None or rs != rs or rs in (float("inf"), float("-inf")):
            raise ValueError(f"'{ADDED}': type Rs a metre for each added cost")
        text = " ".join(str(x.get("note") or "").split())[:NOTE_MAX]
        if not text:
            raise ValueError(f"'{ADDED}': say in a few words what each added cost is for")
        if any(c in text for c in NOTE_BANNED):
            raise ValueError(f"'{ADDED}': a note cannot hold < > & or \"")
        name = f"E{e} {_element_name(e)}: {text}"
        n = 2
        while name in names:
            name = f"E{e} {_element_name(e)}: {text} ({n})"
            n += 1
        names.add(name)
        out.append({"e": e, "name": name, "amount": rs, "note": text})
    return out


def say_added(v):
    """An "Added costs" choice in words, for the Log: "E3 stripes Rs 2.5/m; E10 slub Rs 1/m", or (blank)."""
    try:
        items = added({ADDED: v})
    except ValueError:
        return str(v)
    return "; ".join(f"E{x['e']} {x['note']} Rs {_g(x['amount'])}/m" for x in items) or "(blank)"


def check(sel, limits):
    """Create cost's ranges (rules/choices.py LIMITS, as Create cost checks keeps them) for every figure typed for this fabric
    and every added cost; raises ValueError naming the first out of range, in words. The weaving rate override keeps its own
    check (New cost's)."""
    for f in CHECKED:
        x = _num((sel or {}).get(f["key"]))
        if x is None:
            continue
        lo, hi = (limits or {}).get(f["key"]) or (f["lo"], f["hi"])
        if x != x or not lo <= x <= hi:
            u = "%" if f["unit"] == "%" else " " + f["unit"]
            card = "the yarn list's" if f["input"] in ("warp_rate", "weft_rate") else "the rate card's"
            raise ValueError(f"{f['label']} for this fabric is from {_g(lo)} to {_g(hi)}{u}; leave it blank for {card}")
    if ADDED in (sel or {}):
        lo, hi = (limits or {}).get(ADDED_LIMIT[0]) or ADDED_LIMIT[1:]
        for x in added(sel):
            if not lo <= x["amount"] <= hi or x["amount"] == 0:
                raise ValueError(f"An added cost is from Rs {_g(lo)} to Rs {_g(hi)} a metre, not zero ({x['name']})")


def report(inp, done, sources=None, used=None):
    """{key: {"e", "used", "card", "typed"}} for every figure: what the costing used and what the rate card gave, in the unit
    typed (for New cost's element panels; /api/cost "own")."""
    out, used_list = {}, used or []
    for f in FIGURES:
        k = f["input"]
        used = inp.get(k) if inp.get(k) is not None else 0.0          # a rate card item not in this fabric: 0 (engine.compute's)
        was = done[k] if k in done else used
        src = TYPED if k in done else (sources or {}).get(k)
        if not src:
            u = next((u for u in used_list if u.get("Item") in f["items"]), None)
            src = f"{u.get('table') or u['Item']}: {u.get('Choice')}" if u else None
        out[f["key"]] = {"e": f["e"], "used": shown(f, used), "card": shown(f, was), "typed": k in done, "source": src}
    return out


def catalogue():
    """The list New cost draws its element panels from (/api/meta)."""
    return {"figures": [{k: f[k] for k in ("key", "e", "label", "unit", "lo", "hi")} for f in FIGURES],
            "added": {"key": ADDED, "limit": ADDED_LIMIT[0], "note_max": NOTE_MAX, "max": ADDED_MAX}}
