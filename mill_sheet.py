"""The mill's own price sheet (the 41-column layout a mill sent): read it, cost each row, check its sums.

A mill prices a fabric as a base price for a standard construction plus upcharges:
    Price = Base Price + EPI Upch + PPI Upch + Finish Upch + Dobby Upch
            + Upcharge/Print/Mcount + Double beam
    EPI Upch = (Actual EPI - Std EPI) x rate per end,  PPI Upch likewise per pick
    Total = Price + upcharge for a small quantity - discount above 2,000 m
This module turns such a row into the choices RightPrice costs from, so the mill's price can sit
beside the should-cost, and it checks that the mill's own arithmetic adds up.

Nothing here is a costing rate, and no mill is named here (GP, 4 Dec 2026, "Repo clean-up": a mill's layout and figures
are data). Each mill whose sheets are checked is a row of the rate master's sheet "Mill_Sheet_Terms": its name, the
reference column that marks a row as that mill's (its sheet's column 19, such as "<mill> Ref"), and the per-end and
per-pick figures it prices its sheet with, used only to check the sheet. A row whose reference column no row of the table
names is checked on its additions only, and says so.
"""
import math
import re

import pandas as pd

import cost_table
import yarn_seed

# The 41 headings, in the mill's order. The list page shows these, then RightPrice's own columns. Heading 19 is the mill's
# own reference column: its name is data (Mill_Sheet_Terms, "Reference column"); REF_SLOT stands in for it where no table
# names one (columns(m)).
REF_SLOT = "Mill Ref"
COLUMNS = ["Brand", "Fab Code", "YD/NYD", "Material Type", "Warp", "Weft", "EPI", "PPI", "Variety", "Weave", "F.W.",
           "Finish", "Sort", "Shaft", "Quality comment", "Sales order No", "Order Issue Date", "Status", REF_SLOT,
           "Total order qnty", "Del Date", "Rahul's comment", "Base Price", "Std EPI", "Std PPI", "Actual EPI",
           "Actual PPI", "Diff EPI", "Diff PPI", "EPI Upch", "PPI Upch", "Finish Upch", "Dobby Upch",
           "Upcharge/Print/Mcount", "Double beam", "Price", "Upcharge for less qnty", "Discoun>2000 mts",
           "Total price with qnty disc/upcharge", "Ex mill price", "C2FO @2.84%"]
_SLOT = COLUMNS.index(REF_SLOT)
GROUPS = {"Fabric": COLUMNS[:15], "Order": COLUMNS[15:22], "Mill's price build-up": COLUMNS[22:]}
TERMS_SHEET = "Mill_Sheet_Terms"
TERMS_COLUMNS = ["Mill", "Reference column", "Per end Rs", "Per pick up to 90 Rs", "Per pick above 90 Rs", "C2FO factor", "Basis", "Note"]


def apply(m, carried=None):
    """Give a rate master that has none the table of per-mill sheet terms, once. Returns the changes made. A table already
    there, with its rows, is left as it is. carried: (table, where it comes from), the newest one a newer rate version holds
    (going back to a version older than the table: rules/rate_versions.py), carried forward so no mill loses its terms;
    without one the table starts empty, for the owner to fill in a row a mill."""
    if TERMS_SHEET in m:
        return []
    if carried is not None and carried[0] is not None and not carried[0].empty:
        m[TERMS_SHEET] = carried[0].copy()
        return [f"Carried sheet {TERMS_SHEET} forward from {carried[1]} ({len(carried[0])} "
                f"{'row' if len(carried[0]) == 1 else 'rows'}: the per-mill sheet terms are kept)"]
    m[TERMS_SHEET] = pd.DataFrame(columns=TERMS_COLUMNS)
    return [f"Added sheet {TERMS_SHEET} (empty: a row a mill, its reference column and per-end and per-pick figures)"]


def _terms_rows(m):
    table = None if m is None else m.get(TERMS_SHEET)
    if table is None or table.empty:
        return []
    return [t for _, t in table.iterrows() if not _blank(t.get("Reference column"))]


def ref_columns(m=None):
    """The mills' reference columns the rate master names (Mill_Sheet_Terms), in its order, each once."""
    out = []
    for t in _terms_rows(m):
        col = str(t["Reference column"]).strip()
        if col not in out:
            out.append(col)
    return out


def columns(m=None):
    """The 41 headings with heading 19 the reference column(s) the rate master names (REF_SLOT where it names none)."""
    return COLUMNS[:_SLOT] + (ref_columns(m) or [REF_SLOT]) + COLUMNS[_SLOT + 1:]


def groups(m=None):
    """GROUPS, with the reference column(s) the rate master names in the Order group."""
    cols, k = columns(m), len(ref_columns(m) or [REF_SLOT])
    return {"Fabric": cols[:15], "Order": cols[15:21 + k], "Mill's price build-up": cols[21 + k:]}


def terms_for(row, m=None):
    """The per-end and per-pick figures for the mill a sheet row comes from: the mill whose reference
    column is filled in. None when the row names no mill the table knows (or there is no table)."""
    for t in _terms_rows(m):
        col = str(t["Reference column"]).strip()
        if not _blank(row.get(col)):
            return {"mill": str(t["Mill"]), "end": float(t["Per end Rs"]), "pick": float(t["Per pick up to 90 Rs"]),
                    "pick90": float(t["Per pick above 90 Rs"]), "c2fo": float(t["C2FO factor"])}
    return None


QUANTITY_BANDS = [(500, 600, "500 to 599 m"), (600, 700, "600 to 699 m"), (700, 800, "700 to 799 m"),
                  (800, 2000, "800 to 1,999 m"), (2000, 4000, "2,000 to 3,999 m"),
                  (4000, 6000.5, "4,000 to 6,000 m"), (6000.5, 1e12, "Above 6,000 m")]


def is_mill_sheet(df):
    return {"Fab Code", "Base Price", "EPI", "PPI"} <= {str(c).strip() for c in df.columns}


def _blank(v):
    return v is None or (isinstance(v, float) and math.isnan(v)) or str(v).strip() == "" or v is pd.NaT


def _num(v):
    try:
        return None if _blank(v) else float(v)
    except (TypeError, ValueError):
        return None


def clean_row(row, m=None):
    """A sheet row as plain values JSON can hold, keyed by the 41 headings (heading 19: the reference columns the rate
    master names, columns(m))."""
    out = {}
    for c in columns(m):
        v = row.get(c)
        if _blank(v):
            continue
        if hasattr(v, "isoformat"):
            v = v.isoformat()[:10]
        elif hasattr(v, "item"):
            v = v.item()
        if isinstance(v, float) and v == int(v):
            v = int(v)
        out[c] = v if isinstance(v, (int, float)) else str(v).strip()
    return out


def content_of_material(text):
    """'100% Cotton' -> '100% cotton'; 'PC 65/35', 'Poly Cotton', 'Polyester Cotton' -> 'Poly cotton';
    '100% Linen' -> 'Linen'. None for anything else (a blend the tool has no yarns for)."""
    t = re.sub(r"\s+", "", str(text or "").lower())
    if t in ("100%cotton", "cotton", "100%cottonfabric"):
        return "100% cotton"
    if re.search(r"poly(ester)?cotton|^pc|cotton/?poly|65/35|polycot", t) and "visc" not in t and "lin" not in t:
        return "Poly cotton"
    if re.search(r"^(100%)?linen$", t):
        return "Linen"
    return None


def _yarn(text, yarns, content="100% cotton", line=None):
    """'40', '40s', '2/80', '60 L' (on linen) or a line of the count reader (counts.py, one reader for every path, D-8) ->
    (yarn key, note). A side of several yarns comes here as its lead line. For poly cotton and linen the count is looked up
    among that content's yarns; a linen count is lea only when written so ('60 Lea', '60 L'): a bare count is Ne (D13; D-8
    ended the mill sheet's own "a bare count on linen is lea")."""
    import counts
    if line is None:
        got = counts.read_one(text, content)
        line = None if got["held"] or not got["lines"] else counts.lead(got["lines"])
    want = None
    if line is not None and line.get("count") is not None and float(line["count"]) == int(line["count"]):
        n = int(line["count"])
        if line["system"] == "Ne":
            want = f"2/{n}" if line["ply"] == 2 else (f"{n}s" if line["ply"] == 1 else None)
        elif line["system"] == "Lea" and line["ply"] == 1:
            want = f"{n} lea"
    if want:
        blends = yarn_seed.CONTENTS.get(content, ("Cotton",))
        # the priced yarns first: a yarn with no price yet (D14, GP 12 Dec 2026) is matched only when no priced one is
        from masters import priced as _priced          # nor a Rs 1 placeholder (R3, 14 Dec 2026)
        import masters as _masters
        priced = yarns.apply(_priced, axis=1).astype(bool) if "Rate Rs/kg" in yarns.columns else pd.Series(True, index=yarns.index)
        for _, y in pd.concat([yarns[priced], yarns[~priced]]).iterrows():
            count = str(y["Count"]).strip().lower()
            if content == "100% cotton":        # the Count as the one count reader reads it: '40s' and '40C' alike (18 Dec 2026)
                hit = str(y["Blend"]) == "Cotton" and _masters.count_of(count) == _masters.count_of(want) is not None
            else:
                hit = str(y["Blend"]) in blends and count == want
            if hit:
                more = f"count '{text}' costed on the {content.lower()} yarn {y['Yarn key']}, a placeholder rate" if content != "100% cotton" else ""
                return y["Yarn key"], more
    return None, f"yarn count '{text}' is not in the yarn master" + ("" if content == "100% cotton" else f" for {content.lower()}")


def _weave(text, weaves):
    t = str(text).strip().lower()
    for pat, name in ((r"2\s*/\s*1", "Twill-2/1"), (r"2\s*/\s*2", "Twill-2/2"), (r"3\s*/\s*1", "Twill-3/1"),
                      (r"plain|poplin|1\s*/\s*1", "Plain"), (r"oxford", "Oxford"), (r"dobby", "Dobby"),
                      (r"satin|sateen", "Satin"), (r"herring|hbt", "Herringbone"), (r"twill", "Twill-2/1"),
                      (r"matt", "Matt 2/2")):
        if re.search(pat, t) and name in weaves:
            return name
    exact = {w.lower(): w for w in weaves}
    return exact.get(t)


def _finish(text, finishes):
    norm = lambda s: re.sub(r"[^a-z0-9+]", "", str(s).lower()).lstrip("f")
    by = {norm(f): f for f in finishes}
    by.update({"regular": "Normal", "normal": "Normal", "eti": "F- ETI Easy to Iron", "la": "F- LA Liquid Ammonia",
               "easycare": "F- Easy Care", "peach": "F- PEACH", "la+eti": "F- LA + ETI"})
    hit = by.get(norm(text))
    return hit if hit in finishes else None


def to_inputs(row, m):
    """(choices for masters.cost, problems that stop it being costed, notes). row: one sheet row as a dict."""
    L_weaves = m["Weaves"]["Weave"].tolist()
    finishes = m["Finishing_Rates"]["Finish"].tolist()
    group = m["Weaves"].set_index("Weave")["Weave group"]
    sel, problems, notes = {}, [], []
    sel["Fabric code"] = "" if _blank(row.get("Fab Code")) else str(row.get("Fab Code")).strip()
    sel["Description"] = " ".join(str(row.get(c)).strip() for c in ("Brand", "Material Type", "Variety", "Weave")
                                  if not _blank(row.get(c)))
    t = terms_for(row, m)               # the mill the sheet's reference column names (Mill_Sheet_Terms)
    if t:
        sel["Supplier"] = t["mill"]

    kind = "" if _blank(row.get("YD/NYD")) else str(row.get("YD/NYD")).strip().upper()
    if kind == "YD":
        sel["Route"] = "Yarn Dyed"
    elif kind == "NYD":
        problems.append("not yarn dyed (NYD on the sheet), and the sheet does not say how it is coloured: open it in Create cost and choose piece dyed, printed or bleached")
    else:
        problems.append("YD/NYD is blank")

    content = content_of_material(row.get("Material Type"))
    if content:
        sel["Content"] = content
    else:
        problems.append(f"material '{row.get('Material Type')}' is not covered yet (100% cotton, poly cotton and linen only)")

    import counts
    import pilot
    # the one count reader (GP, 15 Dec 2026): each side's yarn lines; a held side is not costed and says why (Q14)
    text = lambda c: None if _blank(row.get(c)) else str(row.get(c)).strip()        # noqa: E731
    read = counts.read_sides(text("Warp"), text("Weft"), text("Material Type") or content,
                             epi=_num(row.get("EPI")) or None, ppi=_num(row.get("PPI")) or None)
    sel.update(pilot.yarn_lines(read))
    notes.extend(sel["Count remarks"])
    for side in ("Warp", "Weft"):
        if _blank(row.get(side)):
            problems.append(f"{side} count is blank")
            continue
        if not read[side.lower()] or any(ln["confidence"] == "held" for ln in read[side.lower()]):
            mine = [h for h in read["held"] if f"'{text(side)}" in h or f"the {side.lower()} " in h]
            why = (mine or read["held"] or [f"Count not fully read: '{text(side)}'"])[0]
            problems.append(f"{UNCLEAR}: {why}" if why.startswith("Count not") else why)
            continue
        key, note = _yarn(row.get(side), m["Yarn_Rates"], content or "100% cotton", line=counts.lead(read[side.lower()]))
        if key:
            sel[f"{side} yarn"] = key
            if note:
                notes.append(note)
        else:
            problems.append(note)

    for name in ("EPI", "PPI"):
        v = _num(row.get(name))
        if v and v > 0:
            sel[name] = v
        else:
            problems.append(f"{name} is blank")
    w = _num(row.get("F.W."))
    if w and w > 0:
        sel["Finished width (in)"] = round(w / 2.54, 1) if w > 100 else w      # the mill writes width in cm
    else:
        problems.append("F.W. (finished width) is blank")

    weave = None if _blank(row.get("Weave")) else _weave(row.get("Weave"), L_weaves)
    if weave:
        sel["Weave"] = weave
    else:
        problems.append(f"weave '{row.get('Weave')}' is not recognised")
    variety = "" if _blank(row.get("Variety")) else str(row.get("Variety")).upper()
    sel["Pattern"] = "Check" if variety.endswith("C") else ("Stripe" if variety.endswith("S") else "Solid")

    if _blank(row.get("Finish")):
        sel["Finish"] = "Normal"
    else:
        f = _finish(row.get("Finish"), finishes)
        sel["Finish"] = f or "Normal"
        if not f:
            notes.append(f"finish '{row.get('Finish')}' is not recognised; costed as Normal")

    if weave and group.get(weave) in cost_table.DOBBY_TYPES:
        shafts = _num(row.get("Shaft"))
        if shafts:
            sel["Dobby shafts"] = "Up to 8" if shafts <= 8 else ("9 to 12" if shafts <= 12 else "13 and above")
        if (_num(row.get("Double beam")) or 0) > 0:
            sel["Top beam"] = "Yes"

    qty = _num(row.get("Total order qnty"))
    if qty:
        floor = 500 if sel.get("Route") == "Yarn Dyed" else 1000
        if qty >= floor:
            sel["Rate card quantity"] = next(name for lo, hi, name in QUANTITY_BANDS if lo <= qty < hi)
            if qty < 800 and not (_num(row.get("Upcharge for less qnty")) or 0):
                # the mill's sheet charges nothing for the small lot: the should-cost must not add it either
                sel["Rate card quantity"] = "800 to 1,999 m"
                notes.append(f"the mill charges no small-lot upcharge on {qty:g} m, so the should-cost leaves it out too")
        sel["Order size"] = "Below 1,000 m" if qty < 1000 else ("1,000 to 3,000 m" if qty < 3000 else "3,000 m and above")

    price = _num(row.get("Ex mill price")) or _num(row.get("Total price with qnty disc/upcharge")) or _num(row.get("Price"))
    if price:
        sel["Quoted price (Rs/m)"] = price
    return sel, problems, notes


def pick_rate(row, t):
    """The card's rate a pick for this row: Rs pick up to 90 picks (Actual PPI), Rs pick90 above (the calculation review of
    3 Dec 2026: only that rate is tested, never whichever is nearer)."""
    ppi = _num(row.get("Actual PPI"))
    ppi = ppi if ppi is not None else _num(row.get("PPI"))
    return t["pick90"] if ppi is not None and ppi > 90 else t["pick"]


def check_sums(row, m=None):
    """Does the mill's own arithmetic add up? Returns a list of what does not (empty = it does).
    The per-end and per-pick checks need the mill's figures; a row from a mill the table does not
    know is checked on its additions only, and says so."""
    t = terms_for(row, m)
    n = lambda c: _num(row.get(c))
    z = lambda c: n(c) or 0.0
    off = []
    if n("Base Price") is None or n("Price") is None:
        return ["no base price or price to check"]
    for name in ("EPI", "PPI"):
        if n(f"Actual {name}") is not None and n(f"Std {name}") is not None and n(f"Diff {name}") is not None \
                and abs(n(f"Actual {name}") - n(f"Std {name}") - n(f"Diff {name}")) > 0.01:
            off.append(f"Diff {name} is {n(f'Diff {name}'):g}, but Actual - Std is {n(f'Actual {name}') - n(f'Std {name}'):g}")
        if n(name) is not None and n(f"Actual {name}") is not None and abs(n(name) - n(f"Actual {name}")) > 0.01:
            off.append(f"{name} {n(name):g} differs from Actual {name} {n(f'Actual {name}'):g}")
    if t and n("Diff EPI") is not None and n("EPI Upch") is not None and abs(n("Diff EPI") * t["end"] - n("EPI Upch")) > 0.011:
        off.append(f"EPI Upch {n('EPI Upch'):g} is not {n('Diff EPI'):g} ends x Rs {t['end']:.2f} = {n('Diff EPI') * t['end']:.2f}")
    if t and n("Diff PPI") is not None and n("PPI Upch") is not None:
        rate = pick_rate(row, t)
        if abs(n("Diff PPI") * rate - n("PPI Upch")) > 0.011:
            off.append(f"PPI Upch {n('PPI Upch'):g} is not {n('Diff PPI'):g} picks x Rs {rate:.2f} = {n('Diff PPI') * rate:.2f}")
    build = z("Base Price") + z("EPI Upch") + z("PPI Upch") + z("Finish Upch") + z("Dobby Upch") \
        + z("Upcharge/Print/Mcount") + z("Double beam")
    if abs(build - n("Price")) > 0.011:
        off.append(f"Price {n('Price'):g} is not base plus upcharges = {build:.2f}")
    if n("Total price with qnty disc/upcharge") is not None:
        total = n("Price") + z("Upcharge for less qnty") - z("Discoun>2000 mts")
        if abs(total - n("Total price with qnty disc/upcharge")) > 0.011:
            off.append(f"Total {n('Total price with qnty disc/upcharge'):g} is not price plus quantity terms = {total:.2f}")
    if t and n("Ex mill price") is not None and n("C2FO @2.84%") is not None and abs(n("Ex mill price") * t["c2fo"] - n("C2FO @2.84%")) > 0.011:
        off.append(f"C2FO {n('C2FO @2.84%'):g} is not ex-mill x {t['c2fo']} = {n('Ex mill price') * t['c2fo']:.2f}")
    return off


def own_sums(row, m=None):
    """The ex-mill price the mill's own sheet gives when its sums are done again: base price, plus the
    differences in ends and picks at the card's rates, plus the other upcharges, plus or minus the
    quantity terms. (price by the sums, rupees per metre the stated ex-mill price is above it), or
    (None, None) when the row has no base price or ex-mill price."""
    n = lambda c: _num(row.get(c))
    z = lambda c: n(c) or 0.0
    stated = n("Ex mill price") if n("Ex mill price") is not None else n("Total price with qnty disc/upcharge")
    if n("Base Price") is None or stated is None:
        return None, None
    d_epi = n("Diff EPI") if n("Diff EPI") is not None else (z("Actual EPI") - z("Std EPI") if n("Std EPI") is not None else None)
    d_ppi = n("Diff PPI") if n("Diff PPI") is not None else (z("Actual PPI") - z("Std PPI") if n("Std PPI") is not None else None)
    t = terms_for(row, m)
    epi_u = z("EPI Upch") if d_epi is None or t is None else d_epi * t["end"]
    if d_ppi is None or t is None:
        ppi_u = z("PPI Upch")
    else:       # the card's rate for this row's picks: up to 90, or above (pick_rate)
        ppi_u = d_ppi * pick_rate(row, t)
    price = z("Base Price") + epi_u + ppi_u + z("Finish Upch") + z("Dobby Upch") + z("Upcharge/Print/Mcount") + z("Double beam")
    price += z("Upcharge for less qnty") - z("Discoun>2000 mts")
    price = round(price, 2)
    return price, round(stated - price, 2)


def from_choices(sel):
    """A fabric costed on screen, shown under the mill's headings as far as the choices go."""
    route = sel.get("Route")
    w = _num(sel.get("Finished width (in)"))
    out = {"Fab Code": sel.get("Fabric code"), "YD/NYD": "YD" if route == "Yarn Dyed" else ("NYD" if route else None),
           "Material Type": sel.get("Content"), "Warp": sel.get("Warp yarn"), "Weft": sel.get("Weft yarn"),
           "EPI": sel.get("EPI"), "PPI": sel.get("PPI"), "Variety": route, "Weave": sel.get("Weave"),
           "F.W.": round(w * 2.54) if w else None, "Finish": sel.get("Finish"),
           "Ex mill price": sel.get("Quoted price (Rs/m)")}
    return {k: v for k, v in out.items() if not _blank(v)}


# ------------------------------------------------------------------ part F2 (GP, 3 Dec 2026): counts, the mill's own rate card, its notes
UNCLEAR = "construction unclear"
INFO_COLUMNS = ["Status", "Quality comment", "Rahul's comment", "Del Date", "Sales order No"]    # shown as information, never costed
C2FO_COLUMN = "C2FO @2.84%"


def count_parts(text, content=None):
    """A warp or weft as a mill writes it, read by the one count reader (counts.py): '40' -> ['40s']; '2/80' -> ['2/80s'];
    '40+2/80 (98/2)' -> ['40s', '2/80s'] (the bracket is the share of each, not a count). None when it does not read or is
    held ('40x40', 'N/A', 'see sheet'): the construction is unclear."""
    import counts
    got = counts.read_one(text, content)
    if got["held"] or not got["lines"]:
        return None
    return [counts.name(ln) for ln in got["lines"]]


def implied_card(row):
    """The rate card a mill's sheet row was priced on, worked back from its own figures: the base price at the standard
    construction (Std EPI x Std PPI), and Rs for one end and one pick over it (EPI Upch / Diff EPI, PPI Upch / Diff PPI).
    None for a row that gives no base price; a rate is None where its difference is nought."""
    n = lambda c: _num(row.get(c))
    if n("Base Price") is None:
        return None
    d_e = n("Diff EPI") if n("Diff EPI") is not None else (n("Actual EPI") - n("Std EPI") if n("Actual EPI") is not None and n("Std EPI") is not None else None)
    d_p = n("Diff PPI") if n("Diff PPI") is not None else (n("Actual PPI") - n("Std PPI") if n("Actual PPI") is not None and n("Std PPI") is not None else None)
    rate = lambda d, u: round(u / d, 2) if d and u is not None and abs(d) > 0.01 else None
    ppi = n("Actual PPI") if n("Actual PPI") is not None else n("PPI")
    above = ppi is not None and ppi > 90          # a row above 90 picks is priced at the card's other rate a pick (pick_rate)
    return {"base": n("Base Price"), "std_epi": n("Std EPI"), "std_ppi": n("Std PPI"), "per_end": rate(d_e, n("EPI Upch")),
            "per_pick": None if above else rate(d_p, n("PPI Upch")), "per_pick90": rate(d_p, n("PPI Upch")) if above else None}


def sheet_card(cards):
    """One sheet's rate card: for each of per end and per pick, the rate most of its rows use (the commonest; the lower on a
    tie), with how many rows give it; the base price and standard construction of its commonest standard."""
    cards = [c for c in cards if c]
    if not cards:
        return None
    out = {"rows": len(cards)}
    for k in ("per_end", "per_pick", "per_pick90"):
        vals = [c[k] for c in cards if c.get(k) is not None]
        if vals:
            best = sorted({v: vals.count(v) for v in vals}.items(), key=lambda kv: (-kv[1], kv[0]))[0]
            out[k], out[k + "_rows"] = best[0], best[1]
        else:
            out[k], out[k + "_rows"] = None, 0
    stds = [(c["std_epi"], c["std_ppi"], c["base"]) for c in cards if c.get("std_epi") is not None and c.get("std_ppi") is not None]
    if stds:
        top = sorted({s_: stds.count(s_) for s_ in stds}.items(), key=lambda kv: -kv[1])[0][0]
        out["std_epi"], out["std_ppi"], out["base"] = top
    else:
        out["std_epi"] = out["std_ppi"] = None
        out["base"] = cards[0]["base"]
    return out


def card_words(card):
    """A rate card in a buyer's words."""
    if not card:
        return ""
    bits = []
    if card.get("base") is not None and card.get("std_epi") is not None:
        bits.append(f"base Rs {card['base']:g} at {card['std_epi']:g} x {card['std_ppi']:g}")
    if card.get("per_end") is not None:
        bits.append(f"Rs {card['per_end']:.2f} an extra end")
    if card.get("per_pick") is not None:
        bits.append(f"Rs {card['per_pick']:.2f} an extra pick")
    if card.get("per_pick90") is not None:
        bits.append(f"Rs {card['per_pick90']:.2f} an extra pick above 90 picks")
    return ", ".join(bits)


NOTHING_TO_COMPARE = "to compare it with"           # a note, not a row off its card


def card_differs(row_card, against, whose):
    """What a row's own card does differently from a card (this sheet's, or the mill's earlier sheets'): a list of sentences,
    such as "this row's EPI upcharge uses Rs 0.70 an end vs Rs 0.60 on earlier sheets"."""
    out = []
    if not row_card or not against:
        return out
    for k, up, unit in (("per_end", "EPI", "an end"), ("per_pick", "PPI", "a pick"), ("per_pick90", "PPI", "a pick above 90 picks")):
        a, b = row_card.get(k), against.get(k)
        if a is not None and b is not None and abs(a - b) > 0.011:
            out.append(f"this row's {up} upcharge uses Rs {a:.2f} {unit} vs Rs {b:.2f} {whose}")
        elif k == "per_pick90" and a is not None and b is None:
            # a row above 90 picks is never skipped in silence: no rate above 90 picks to compare it with is said
            out.append(f"this row is above 90 picks at Rs {a:.2f} a pick; there is no rate above 90 picks {whose} {NOTHING_TO_COMPARE}")
    return out


def info_of(row):
    """The mill sheet's notes on a row (its status, the comments, the dates), as {heading: text}: shown, never costed."""
    out = {}
    for c in INFO_COLUMNS:
        v = row.get(c)
        if not _blank(v):
            out[c] = v.isoformat()[:10] if hasattr(v, "isoformat") else (str(int(v)) if isinstance(v, float) and v == int(v) else str(v).strip())
    return out


def info_words(info):
    """{heading: text} as one line: "Status: Approved · Quality comment: hairiness ..."."""
    skip = {"extra"}

    def day(v):             # a date as the buyer reads it (15 Jan 2027), never 2027-01-15
        m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})(?:[ T][\d:.]+)?", str(v).strip())
        if not m:
            return v
        try:
            import datetime as _dt
            return _dt.date(int(m[1]), int(m[2]), int(m[3])).strftime("%d %b %Y").lstrip("0")
        except ValueError:
            return v
    bits = [f"{k}: {day(v)}" for k, v in (info or {}).items() if k not in skip and not _blank(v)]
    bits += [f"{k}: {day(v)}" for k, v in ((info or {}).get("extra") or {}).items() if not _blank(v)]
    return " · ".join(bits)
