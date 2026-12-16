"""GP's cost table (Cost tabel.xlsx, 14 Dec 2026; FE-Rates-Ratecard brief parts T and M): the rate card's tables and the rules
masters.resolve reads them by. Where the app and the cost table differed, the table wins (CLAUDE.md, "Cost table").

apply(m) brings a rate master held in memory onto the cost table once (masters.up_to_date, so one rate version for the whole
change); a second call changes nothing. What it does:
  * new tables: Warp_Crimp, Dye_Wastage, Reed_Width, Weaving_Types (Rs a pick, shown in paise), Warp_Sizing,
    Piece_Dye_Shades, Dye_Process, Finishing_Base;
  * replaced and taken out: Weaving_Rates, Sizing_Rates, Piece_Dyeing (their figures stay in the earlier rate versions);
  * reworked, rows kept by their key: Yarn_Dyeing (Bleaching -> Scouring / bleaching, Heavy dark -> Extra dark, the two added
    where missing; figures unchanged), Print_Methods (Rs a metre, always on top of the ground: Normal, Pigment, Reactive,
    Discharge added, the rows a mill rate card priced kept with their figures; "Not selected" goes), Finishing_Rates (the
    finish top-ups: Rs a metre as before, and Rs a kg over Normal in place of the two per-kg columns), Dobby_Charges (the Dobby
    shafts rows go: the weaving line prices shafts now; Corduroy pile cutting added blank, a placeholder until GP gives it);
  * Weaves: each Weave group becomes one of the seven weave types (GP's answers Q1 and Q2, 14 Dec 2026) and a Crimp line column
    is added; a weave not on GP's list keeps its place by its old group.
  * Class_Defaults (process wastage, overhead, margin; GP, 14 Dec 2026, "Move today's rows to new types"): each row keyed by an
    old weave group moves to its weave type with the same figures and Basis (Dobby/Matt to both the satin / dobby up to 8 line
    and Dobby above 8 shafts; Default / Any stays); two rows landing on one key keep the first, the other listed as a clash.
Mill_Tier, Order_Slab, Quantity_Terms, Weft_Options, Mill_Sheet_Terms and Settings are not in the cost table and stay as they are. Weaving_Uplifts stays for the Pattern and Loom type lists only.

The cost table's figures are GP's (his brief of 14 Dec 2026 lists them for this build); every row of the new tables carries
BASIS as its source, and a figure GP has not given yet is a Placeholder.
"""
import json
import re

import pandas as pd

BASIS = "Cost table 14 Dec 2026"
FLAG_SHEET = "Warp_Crimp"           # its presence says the rate master is on the cost table

# ------------------------------------------------------------------ the weave types (Q1, Q2: GP, 14 Dec 2026)
PLAIN = "Plain"
OXFORD = "Oxford, twill up to 4, matt, rib"
SATIN = "Satin, sateen, dobby up to 8 shafts"
DOBBY9 = "Dobby above 8 shafts"
JACQUARD = "Jacquard"
DOUBLE = "Double cloth"
CORDUROY = "Corduroy"
TYPES = [PLAIN, OXFORD, SATIN, DOBBY9, JACQUARD, DOUBLE, CORDUROY]
WEAVING_TYPES = [PLAIN, OXFORD, SATIN, DOBBY9, JACQUARD, DOUBLE]       # Corduroy weaves on SATIN's line (T6)
DOBBY_TYPES = (SATIN, DOBBY9)        # Dobby shafts and Top beam apply to these
SHAFTS = ["Up to 8", "9 to 12", "13 and above"]       # the Dobby shafts choice: 9 or more moves a dobby to DOBBY9

_Q2 = {
    PLAIN: "Plain, Chambray, Gauze, Voile, Rib Seamless Tubular",
    OXFORD: "Twill, Twill-2/1, Twill-2/2, Twill-3/1, Broken Twill, Twill-Broken, French Twill, Twill-Cavalry, Drill, Gabardine, "
            "Herringbone, Herringbone 2/1, Herringbone 2/2, Herringbone 3/1, Twill-Herringbone, Twill Herringbone 2/1, "
            "Twill Herringbone 2/2, Twill Herringbone 3/1, Oxford, Oxford 3/2, Oxford 3/3, Pinpoint-Oxford, Plain and Oxford, Matt, "
            "Matt 2/2, Matt Weave 3/2, Basket, Weft Rib - 1/2, Weft Rib - 1/3, Ottoman",
    SATIN: "Satin, Satin 3/1, Satin 4/1, Sateen, Plain - 4ESatin, Plain - 5ESatin, Plain and 3/1 Satin, Plain and 4/1 Satin, Dobby, "
           "Plain and Dobby, Royal, Royal Weave 8/6, Crepe, Honeycomb, Ripstop, Ribstop, Twill More than 4 threads, "
           "Twill Herringbone More than 4 threads, Twill-3/3, Twill-4/4, Plain and 2/1 Twill, Plain and 2/2 Twill, "
           "Plain and 3/1 Twill, Plain and 3/2Matt and 3/1Twill, Matt 2/2 and Twill 3/1, Bedford, Bedford Cord, Mockleno, Waffle",
    JACQUARD: "Jacquard, Brocade",
    DOUBLE: "Double, Double Faced, Double Weave",
    CORDUROY: "Corduroy, Cut Pile, Velvet, Velvet - Cut, Velvet - Uncut, Velveteen, Velveteen - Cut, Velveteen - Uncut, Warp Pile Cut, "
              "Warp Pile Uncut, Weft Pile Cut, Weft Pile Uncut, Terry Long Pile, Terry Looped Pile",
}
WEAVE_TYPE = {w.strip(): t for t, names in _Q2.items() for w in names.split(",")}
# a weave not on GP's list: its type by its old weave group (one other Oxford is on the live list: it falls here, as an Oxford)
OLD_GROUP_TYPE = {"Plain": PLAIN, "Twill": OXFORD, "Oxford": OXFORD, "Satin": SATIN, "Dobby/Matt": SATIN, "Jacquard": JACQUARD,
                  "Corduroy": CORDUROY}

# ------------------------------------------------------------------ warp crimp (T1)
CRIMP_PLAIN, CRIMP_TWILL, CRIMP_DOBBY, CRIMP_JACQUARD, CRIMP_STRETCH = "Plain", "Twill and satin", "Dobby", "Jacquard", "Bi-stretch"
CRIMP_LINES = [CRIMP_PLAIN, CRIMP_TWILL, CRIMP_DOBBY, CRIMP_JACQUARD, CRIMP_STRETCH]
# in the satin / dobby up to 8 line, these take the twill and satin crimp; the rest the dobby crimp (GP, 14 Dec 2026)
SATIN_NAMES = {"Satin", "Satin 3/1", "Satin 4/1", "Sateen", "Plain - 4ESatin", "Plain - 5ESatin", "Plain and 3/1 Satin", "Plain and 4/1 Satin"}
TYPE_CRIMP = {PLAIN: CRIMP_PLAIN, OXFORD: CRIMP_TWILL, SATIN: CRIMP_DOBBY, DOBBY9: CRIMP_DOBBY, JACQUARD: CRIMP_JACQUARD,
              DOUBLE: CRIMP_DOBBY, CORDUROY: CRIMP_DOBBY}


def crimp_line(weave, wtype):
    """A weave's crimp line on Warp_Crimp (GP, 14 Dec 2026)."""
    if wtype == SATIN and str(weave).strip() in SATIN_NAMES:
        return CRIMP_TWILL
    return TYPE_CRIMP.get(wtype, CRIMP_DOBBY)


# Class_Defaults' rows (GP, 14 Dec 2026): an old weave group's row moves to these types, same figures; Dobby/Matt to both lines
CLASS_TYPES = {"Plain": [PLAIN], "Twill": [OXFORD], "Oxford": [OXFORD], "Satin": [SATIN], "Dobby/Matt": [SATIN, DOBBY9],
               "Jacquard": [JACQUARD], "Corduroy": [CORDUROY]}
CLASS_DEFAULT = "Default"


def class_types(group):
    """The weave types an old Class_Defaults group moves to ([] keeps it as it is: Default, a type already, or words no weave
    mapping knows)."""
    g = str(group if group is not None else "").strip()
    if g == CLASS_DEFAULT or g in TYPES:
        return []
    t = CLASS_TYPES.get(g) or ([WEAVE_TYPE[g]] if g in WEAVE_TYPE else [])
    return list(t)


def type_of(weave, group):
    """A weave's type: its Weave group when that is one of TYPES; else (a weave added later with an older group or other
    words) by the old group, else the satin / dobby up to 8 line. (type, words for the working or None)."""
    g = str(group if group is not None else "").strip()
    if g in TYPES:
        return g, None
    t = OLD_GROUP_TYPE.get(g) or WEAVE_TYPE.get(str(weave).strip()) or SATIN
    return t, f"{weave}'s weave group '{g}' is not a weave type of the cost table: costed on {t}"


# ------------------------------------------------------------------ the other tables' names and words
YD_FABRIC, GREIGE_FABRIC = "Yarn dyed", "Greige"
UP_TO_30, ABOVE_30 = "Up to 30s", "Above 30s"
SINGLE_PLY, TWO_PLY = "Single ply", "2 ply"
DYE_TYPES = {"Yarn Dyed": "Yarn dyed", "Piece Dyed": "Piece dyed", "RFD / Bleached": "Piece dyed", "Printed": "Printed"}
SCOUR = "Scouring / bleaching"
SHADE_RENAMES = {"Bleaching": SCOUR, "Heavy dark": "Extra dark"}
SHADE_FIELDS = ("Warp yarn dyeing", "Weft yarn dyeing", "Piece shade")


def shades_on_table(sel):
    """A costing's choices with an old shade word (a costing saved before the cost table: Heavy dark, Bleaching) read as its
    new name, so it costs exactly as the new word. The one place every reader of a saved or typed shade goes through
    (masters.resolve, the fabric list's saved rows, the assistant's checks of the choices). sel itself is never changed."""
    if not sel:
        return sel
    hits = {f: SHADE_RENAMES[str(sel[f]).strip()] for f in SHADE_FIELDS
            if isinstance(sel.get(f), str) and str(sel[f]).strip() in SHADE_RENAMES}
    return dict(sel, **hits) if hits else sel
PIECE_SHADES = ["Light", "Medium", "Dark", "Extra dark"]


# Several yarns on a side (GP, 15 Dec 2026; replaces the 14 Dec "Warp mix" rule): a warp or weft of two or more yarns, each
# with its share of the ends (warp) or picks (weft). Each yarn is costed as its own line: its own yarn row, count, price,
# dyeing and (warp) sizing band (masters.resolve). Blank or one yarn: the side's yarn, as before.
WARP_MIX = "Warp yarn mix"
WEFT_MIX = "Weft yarn mix"
MIX_FIELDS = {"Warp": WARP_MIX, "Weft": WEFT_MIX}
_MIX_EXAMPLE = "write it as 30s 50% + 2/70 50%, or 40+2/80 (98/2); a yarn's own shade after it: 30s 50% Dark + 2/70 50% Undyed"
# a yarn's own shade in a mix (GP, 15 Dec 2026: each yarn its own shade, in place of the side's dyed %): the Yarn_Dyeing shades
YARN_SHADES = ["Undyed", "Light", "Medium", "Dark", "Extra dark", SCOUR]


def _shade_of(part, shades):
    """A mix part's shade word, at its end or its start ('2/80 50% Dark', 'Dark 2/80 50%'): (the part without it, the shade as
    Yarn_Dyeing names it, or None). An old word (Heavy dark, Bleaching) reads as its new name; case does not matter."""
    names = {str(x).strip().lower(): str(x).strip() for x in (YARN_SHADES if shades is None else shades)}
    names.update({o.lower(): n for o, n in SHADE_RENAMES.items() if n.lower() in names})
    for w in sorted(names, key=len, reverse=True):
        m = re.fullmatch(rf"(?is)\s*{re.escape(w)}\s+(.+?)\s*|\s*(.+?)\s+{re.escape(w)}\s*", part)
        if m:
            return (m.group(1) or m.group(2)).strip(), names[w]
    return part, None


def read_yarn_mix(text, field=WARP_MIX, content=None, shades=None):
    """'30C 50% + 2/70C 50%', '2/60 40% + 30s 40% + 30s 20%', '40+2/80 (98/2)' (mill_sheet's form: the bracket gives the shares
    in order) -> [{'yarn', 'share', 'ne' (resultant), 'single' (the single count, Ne), 'plies', 'kind', 'line'}], in the order
    written; [] when blank. Each yarn reads by the one count reader (counts.py). Refused (ValueError, naming the field) when a
    yarn does not read, a share is missing, or the shares do not add to 100. content: the fabric's composition ('60 L' is lea
    on a linen content). A yarn may name its own shade before or after it ('shade': one of shades, the Yarn_Dyeing list;
    None when not named)."""
    import blends
    import counts
    t = "" if text is None or (isinstance(text, float) and text != text) else str(text).strip()
    if not t:
        return []
    bad = lambda why: ValueError(f"'{field}': {why}; {_MIX_EXAMPLE}")          # noqa: E731
    shares = None
    br = re.search(r"\(([^)]*)\)\s*$", t)
    if br:
        try:
            shares = [float(x) for x in re.split(r"\s*[/:,]\s*", br.group(1).strip().rstrip("%")) if x.strip()]
        except ValueError:
            raise bad(f"'({br.group(1)})' is not the yarns' shares") from None
        t = t[:br.start()].strip()
    parts = [p.strip() for p in t.split("+")]
    if any(not p for p in parts):
        raise bad("has a '+' with no yarn beside it")
    out = []
    for p in parts:
        p, shade = _shade_of(p, shades)
        m = re.search(r"(\d+(?:\.\d+)?)\s*%", p)
        yarn = (p[:m.start()] + p[m.end():]).strip() if m else p
        got = counts.read_one(yarn, content) if yarn else None              # the one count reader (counts.py, D-8)
        if got and got["held"] and "Count not fully read" not in got["held"]:
            raise bad(f"'{p}': {got['held']}")
        if not got or got["held"] or len(got["lines"]) != 1:
            raise bad(f"'{p}' does not read as a yarn count")
        line = got["lines"][0]
        c = blends.count_of(line)
        out.append({"yarn": yarn, "share": float(m.group(1)) if m else None, "ne": float(c["ne"]), "single": c["ne"] * c["plies"],
                    "plies": int(c["plies"]), "kind": c.get("kind") or "Spun", "line": line, "shade": shade})
    if shares is not None:
        if any(x["share"] is not None for x in out) or len(shares) != len(out):
            raise bad(f"gives {len(shares)} shares in brackets for {len(out)} yarns")
        for x, sh in zip(out, shares):
            x["share"] = sh
    elif len(out) == 1 and out[0]["share"] is None:
        out[0]["share"] = 100.0
    elif any(x["share"] is None for x in out):
        raise bad("needs each yarn's share")
    total = sum(x["share"] for x in out)
    if abs(total - 100) > 0.5:
        raise bad(f"shares add to {total:g}%, not 100%")
    for x in out:                       # the reader's line carries its share of ends (0-1), as every path's lines do
        x["line"] = dict(x["line"], share=round(x["share"] / total, 4))
    return out


def read_warp_mix(text, content=None):
    """The warp's mix (read_yarn_mix on 'Warp yarn mix'); kept for its readers (mill sheets, the checks)."""
    return read_yarn_mix(text, WARP_MIX, content, shades=[])      # a mill sheet's words are not read as shades


# Wastage in three stages (GP, 15 Dec 2026): yarn wastage (Dye_Wastage, x (1 + %)); weaving wastage (Class_Defaults'
# "Process wastage" figures, renamed, on the woven cloth only, x (1 + %)); final process wastage by route, cost / (1 - %) on
# everything before it, the print charge inside that base. GP's figures, kept in their own small table.
FINAL_SHEET = "Final_Wastage"
FINAL_BASIS = "Wastage method 15 Dec 2026"
FINAL_ROUTE = {"Piece Dyed": "Dyeing", "Printed": "Printing", "RFD / Bleached": "RFD and bleached", "Yarn Dyed": "Yarn dyed"}
FINAL_ROWS = [("Dyeing", 0.08, "Piece dyed"), ("Printing", 0.10, "Printed; the print charge is inside its base"),
              ("RFD and bleached", 0.06, "RFD / bleached"), ("Yarn dyed", 0.0, "None on yarn dyed")]


def final_wastage():
    return pd.DataFrame([(p, w, FINAL_BASIS, n) for p, w, n in FINAL_ROWS], columns=["Process", "Final process wastage", "Basis", "Note"])


def final_wastage_table(m):
    """GP's final process wastage table put in the rate master read where missing, at GP's figures (15 Dec 2026). Like the
    method settings (masters.method_settings): nothing written on a read and no new version; an admin's save of the rate
    master keeps it. [] (nothing to say) either way."""
    if FINAL_SHEET not in m:
        m[FINAL_SHEET] = final_wastage()
    return []


PROCESSES = ["Single", "Heat set + dye", "Double"]
GREIGE, YD_STRIPE, YD_CHECKS = "Greige", "YD stripe", "YD checks"
NON_STRETCH, STRETCH = "Non-stretch", "Stretch 2-3% spandex"
PRINT_DEFAULT = "Normal"
PRINT_GROUNDS = ["White", "Dyed"]
TOP_UP = "Top-up Rs per kg"
FIN_UP = "Upcharge Rs per metre"          # rate_card.FIN_UP
WITHOUT_MERC, WITH_MERC = "Without merc.", "With merc."
PILE = ("Corduroy", "Pile cutting")
PILE_BASIS = "Placeholder: no figure from GP yet (D5)"
STRIPE_PATTERNS = {"Stripe", "Vertical stripes", "Engineered Striper"}
_STRIPE_WORDS = re.compile(r"stripe", re.I)
_YDS = re.compile(r"\bYDS\b")             # upper case only: "yds" in a description is more often yards

# Dye_Process rows (T10, GP's answer Q6): the fabric's content picks the row, the row's Process the column of Piece_Dye_Shades
CELLULOSE = {"Cotton", "Linen", "Viscose", "Modal", "Lyocell"}
PROCESS_ROWS = [("Cotton, linen, viscose, modal, lyocell only", "Single"),
                ("Any of those + elastane", "Heat set + dye"),
                ("100% polyester or nylon", "Heat set + dye"),
                ("Cellulose + polyester, nylon, wool or acrylic", "Double")]


def process_row(blend):
    """The Dye_Process row a content takes (blend: {fibre: %}, None for 100% cotton), or None when no row fits."""
    f = {k for k, v in (blend or {"Cotton": 100}).items() if v > 0}
    if f <= CELLULOSE:
        return PROCESS_ROWS[0][0]
    if f <= CELLULOSE | {"Elastane"} and f & CELLULOSE:
        return PROCESS_ROWS[1][0]
    if f <= {"Polyester", "Nylon", "Elastane"} and f & {"Polyester", "Nylon"}:
        return PROCESS_ROWS[2][0]
    if f & CELLULOSE and f & {"Polyester", "Nylon", "Wool", "Acrylic"}:
        return PROCESS_ROWS[3][0]
    return None


def is_stripe(sel):
    """A yarn-dyed fabric woven as a stripe (T4, D3): its Pattern a stripe. Only the Pattern decides (GP, 15 Dec 2026, Q7); a
    description that says otherwise is a remark asking back (stripe_disagrees)."""
    return str(sel.get("Pattern") or "").strip() in STRIPE_PATTERNS


_CHECK_WORDS = re.compile(r"\bchecks?\b|\bYDC\b|\bplaid\b|\btartan\b", re.I)


def stripe_disagrees(sel):
    """Words for a remark when the description says stripe and the Pattern does not, or the Pattern is a stripe and the
    description says check (GP, 15 Dec 2026, Q7: only Pattern decides; the remark asks back). None when they agree."""
    d = str(sel.get("Description") or "")
    pattern = str(sel.get("Pattern") or "").strip() or "Solid"
    says_stripe = bool(_STRIPE_WORDS.search(d) or _YDS.search(d))
    if is_stripe(sel):
        if _CHECK_WORDS.search(d) and not says_stripe:
            return f"Description says check, Pattern says {pattern}: costed as a stripe (Pattern decides); ask back"
        return None
    if says_stripe:
        return f"Description says stripe, Pattern says {pattern}: costed as {pattern} (Pattern decides); ask back"
    return None


_BOTTOM = re.compile(r"bottom|chino|trouser", re.I)


def is_bottom(sel):
    """A bottom (chinos): the product or the description says bottom, chino or trouser (T3); else a shirting."""
    return bool(_BOTTOM.search(f"{sel.get('Product') or ''} {sel.get('Description') or ''}"))


_UPPER = re.compile(r"(\d+(?:\.\d+)?)")


def gsm_upper(words):
    """A Finishing_Base row's upper GSM from its GSM words ('up to 120', '121 to 170' -> 170; 'above 250' -> None: no top)."""
    t = str(words or "").strip().lower()
    if t.startswith("above") or t.startswith("over") or not _UPPER.search(t):
        return None
    return float(_UPPER.findall(t)[-1])


# ------------------------------------------------------------------ the tables
def warp_crimp():
    return pd.DataFrame([(CRIMP_PLAIN, 0.03, BASIS, ""), (CRIMP_TWILL, 0.04, BASIS, "Oxford, twill, matt, rib, satin and sateen"),
                         (CRIMP_DOBBY, 0.05, BASIS, "Dobby, double cloth and corduroy"), (CRIMP_JACQUARD, 0.07, BASIS, ""),
                         (CRIMP_STRETCH, 0.20, BASIS, "Only when the warp and the weft both carry elastane")],
                        columns=["Crimp line", "Warp crimp", "Basis", "Note"])


def dye_wastage():
    return pd.DataFrame([("Yarn dyed", 0.03, 0.03, BASIS, "The weft 3% is read from 'can be added if yarn dyed' (D2)"),
                         ("Piece dyed", 0.0, 0.0, BASIS, "RFD / bleached too"), ("Printed", 0.0, 0.0, BASIS, "")],
                        columns=["Dye type", "Warp wastage", "Weft wastage", "Basis", "Note"])


def reed_width():
    return pd.DataFrame([(STRETCH, 54, 67, 70, BASIS), (STRETCH, 56, 69, 72, BASIS), (NON_STRETCH, 57, 64, 65, BASIS)],
                        columns=["Fabric", "Finished (in)", "Shirting (in)", "Bottom (in)", "Basis"])


def weaving_types():
    rows = [(PLAIN, 18, 25, 30), (OXFORD, 22, 32, 38), (SATIN, 30, 38, 45), (DOBBY9, 38, 50, 55), (JACQUARD, 55, 80, 80), (DOUBLE, 1, 1, 1)]
    out = [(t, g / 100, s / 100, c / 100, "Placeholder: 1 paisa as typed in the cost table (D6)" if t == DOUBLE else BASIS)
           for t, g, s, c in rows]
    return pd.DataFrame(out, columns=["Weave type", GREIGE, YD_STRIPE, YD_CHECKS, "Basis"])


def warp_sizing():
    return pd.DataFrame([(GREIGE_FABRIC, UP_TO_30, 45, 40, BASIS), (GREIGE_FABRIC, ABOVE_30, 90, 60, BASIS),
                         (YD_FABRIC, UP_TO_30, 60, 50, BASIS), (YD_FABRIC, ABOVE_30, 125, 100, BASIS)],
                        columns=["Fabric", "Warp count", SINGLE_PLY, TWO_PLY, "Basis"])


def piece_dye_shades():
    return pd.DataFrame([(SCOUR, 75, 90, 120, BASIS), ("Light", 110, 125, 150, BASIS), ("Medium", 150, 175, 200, BASIS),
                         ("Dark", 180, 200, 240, BASIS), ("Extra dark", 220, 250, 280, BASIS)],
                        columns=["Shade"] + PROCESSES + ["Basis"])


def dye_process():
    return pd.DataFrame([(f, p, BASIS) for f, p in PROCESS_ROWS], columns=["Fibres", "Process", "Basis"])


def finishing_base():
    return pd.DataFrame([("Light shirting", "up to 120", 75, 125, BASIS), ("Medium shirting", "121 to 170", 60, 110, BASIS),
                         ("Suiting", "171 to 250", 50, 95, BASIS), ("Heavy suiting", "above 250", 40, 80, BASIS)],
                        columns=["Weight", "GSM", WITHOUT_MERC, WITH_MERC, "Basis"])


NEW_TABLES = {"Warp_Crimp": warp_crimp, "Dye_Wastage": dye_wastage, "Reed_Width": reed_width, "Weaving_Types": weaving_types,
              "Warp_Sizing": warp_sizing, "Piece_Dye_Shades": piece_dye_shades, "Dye_Process": dye_process,
              "Finishing_Base": finishing_base}
REPLACED = ("Weaving_Rates", "Sizing_Rates", "Piece_Dyeing")
_YD_COL, _OTHER_COL = "Rs per kg greige (yarn dyed)", "Rs per kg greige (piece dyed / RFD / printed)"
_MERC = re.compile(r"merc", re.I)


def is_merc(finish):
    return bool(_MERC.search(str(finish or "")))


def _yarn_dyeing(yd):
    yd = yd.copy()
    yd["Shade"] = yd["Shade"].map(lambda s: SHADE_RENAMES.get(str(s).strip(), s))
    have = set(yd["Shade"].astype(str))
    add = [r for r in ((SCOUR, 80.0, BASIS), ("Extra dark", 260.0, BASIS)) if r[0] not in have]
    if add:
        yd = pd.concat([yd, pd.DataFrame(add, columns=["Shade", "Rs per kg yarn", "Basis"]).reindex(columns=yd.columns)], ignore_index=True)
    return yd


def _print_methods(pm):
    kept = pm[~pm["Print method"].astype(str).isin(["Not selected", "Normal", "Pigment", "Reactive", "Discharge", "Digital"])]
    # Digital 55 (T11: not in GP's table, his brief gives today's figure as 55); Rotary and any other row kept with its figure
    new = pd.DataFrame([(PRINT_DEFAULT, 12.0, BASIS, "The default when no method is said; on top of the ground's dyeing"),
                        ("Pigment", 12.0, BASIS, ""), ("Reactive", 18.0, BASIS, ""), ("Discharge", 22.0, BASIS, ""),
                        ("Digital", 55.0, BASIS, "Not in the cost table: GP's brief (T11) gives today's figure, 55")],
                       columns=["Print method", "Rs per metre", "Basis", "Note"])
    kept = kept.assign(Note="Not in the cost table: today's figure kept") if "Note" in kept.columns else kept
    return pd.concat([new, kept.reindex(columns=new.columns)], ignore_index=True)


def _finishing_rates(fr):
    fr = fr.copy()
    if FIN_UP not in fr.columns:
        fr[FIN_UP] = 0.0
    if _YD_COL in fr.columns:
        normal = fr.loc[fr["Finish"] == "Normal", _YD_COL]
        base = float(normal.iloc[0]) if len(normal) else 0.0
        top = (pd.to_numeric(fr[_YD_COL], errors="coerce").fillna(base) - base).clip(lower=0)
        top[fr["Finish"].map(is_merc)] = 0.0          # mercerising is Finishing_Base's With merc. column
        fr[TOP_UP] = top.round(2)
    elif TOP_UP not in fr.columns:
        fr[TOP_UP] = 0.0
    cols = ["Finish", FIN_UP, TOP_UP] + [c for c in fr.columns if c not in ("Finish", FIN_UP, TOP_UP, _YD_COL, _OTHER_COL)]
    return fr[cols]


def _dobby_charges(dc):
    dc = dc[dc["Type"].astype(str) != "Dobby shafts"].copy()
    if not ((dc["Type"] == PILE[0]) & (dc["Value"] == PILE[1])).any():
        dc = pd.concat([dc, pd.DataFrame([{"Type": PILE[0], "Value": PILE[1], "Rs per metre": float("nan"), "Basis": PILE_BASIS}])],
                       ignore_index=True)
    dc["Rs per metre"] = dc["Rs per metre"].astype(float)
    return dc


def _weaves(wv):
    wv = wv.copy()
    old = wv["Weave group"].astype(str)
    wv["Weave group"] = [WEAVE_TYPE.get(str(w).strip()) or OLD_GROUP_TYPE.get(g.strip(), g) for w, g in zip(wv["Weave"], old)]
    wv["Crimp line"] = [crimp_line(w, t) for w, t in zip(wv["Weave"], wv["Weave group"])]
    return wv


def class_defaults(cd):
    """Class_Defaults' rows moved onto the weave types: (table, moves, clashes). Same figures and Basis; rows in their order,
    so where two rows land on one key (an old group and its type, or two old groups) the first is kept and the other listed.
    moves: [{"from": [group, route], "to": [type, route]}]; clashes: [{"from", "to", "kept"}]. A table on the types already
    comes back as it is, with no moves."""
    rows, moves, clashes, taken = [], [], [], {}
    for _, r in cd.iterrows():
        g, route = str(r["Weave group"]).strip(), r["Route"]
        targets = class_types(g)
        for t in (targets or [r["Weave group"]]):
            key = (str(t).strip(), str(route).strip())
            if targets:
                rec = {"from": [g, route], "to": [t, route]}
            if key in taken:
                if targets:
                    clashes.append(dict(rec, kept=taken[key]))
                else:
                    clashes.append({"from": [g, route], "to": [g, route], "kept": taken[key]})
                continue
            taken[key] = [g, route]
            rows.append(dict(r.to_dict(), **{"Weave group": t}))
            if targets:
                moves.append(rec)
    return pd.DataFrame(rows, columns=cd.columns).reset_index(drop=True), moves, clashes


CLASS_MOVED = "Class_Defaults rows moved to the weave types"


def class_words(moves, clashes):
    """Class_Defaults' moves as words for the version's reason (in brackets, so the listing can read them back out)."""
    if not moves and not clashes:
        return ""
    words = "; ".join(f"{a['from'][0]} / {a['from'][1]} -> {a['to'][0]}" for a in moves)
    if clashes:
        words += "; clashes, the first row kept: " + "; ".join(
            f"{c['from'][0]} / {c['from'][1]} -> {c['to'][0]} (kept {c['kept'][0]} / {c['kept'][1]})" for c in clashes)
    return f"{CLASS_MOVED}, same figures [{words}]"


def apply(m):
    """Bring a rate master held in memory onto the cost table, once. Returns the changes made ([] when already on it)."""
    if FLAG_SHEET in m:
        return []
    log = []
    for name, make in NEW_TABLES.items():
        m[name] = make()
    log.append("Cost table 14 Dec 2026: added " + ", ".join(NEW_TABLES))
    gone = [n for n in REPLACED if n in m]
    for n in gone:
        del m[n]
    if gone:
        log.append("replaced and taken out: " + ", ".join(gone))
    if "Yarn_Dyeing" in m:
        m["Yarn_Dyeing"] = _yarn_dyeing(m["Yarn_Dyeing"])
    if "Print_Methods" in m:
        m["Print_Methods"] = _print_methods(m["Print_Methods"])
    if "Finishing_Rates" in m:
        m["Finishing_Rates"] = _finishing_rates(m["Finishing_Rates"])
    if "Dobby_Charges" in m:
        m["Dobby_Charges"] = _dobby_charges(m["Dobby_Charges"])
    if "Weaves" in m:
        m["Weaves"] = _weaves(m["Weaves"])
    log.append("reworked: Yarn_Dyeing (shades renamed), Print_Methods (Rs a metre), Finishing_Rates (finish top-ups), "
               "Dobby_Charges (corduroy and top beam), Weaves (weave types and crimp lines)")
    if "Class_Defaults" in m:
        m["Class_Defaults"], moves, clashes = class_defaults(m["Class_Defaults"])
        if moves or clashes:
            log.append(class_words(moves, clashes))
    return log


# ------------------------------------------------------------------ a mill's card on the cost table (M9)
# figures on these tables' rows are dropped: the table is gone, or the figure is no longer read
DROP_TABLES = set(REPLACED) | {"Weaving_Uplifts"}
DROP_COLUMNS = {"Finishing_Rates": {_YD_COL, _OTHER_COL}, "Class_Defaults": {"Warp crimp", "Warp wastage", "Weft wastage"}}
DROP_ROWS = {"Dobby_Charges": lambda key: key and key[0] == "Dobby shafts", "Print_Methods": lambda key: key == ["Not selected"]}
WHY = {"Weaving_Rates": "the weaving table is now Weave type x Greige / YD stripe / YD checks",
       "Sizing_Rates": "the sizing table is now Warping and sizing (greige or yarn dyed, up to or above 30s, single or 2 ply)",
       "Piece_Dyeing": "piece dyeing is now Shade x Single / Heat set + dye / Double",
       "Weaving_Uplifts": "pattern and loom uplifts are no longer read",
       "Finishing_Rates": "finishing per kg is now by GSM band (Finishing) plus the finish's top-up",
       "Class_Defaults": "warp crimp and the wastages now come from Warp crimp and Yarn and process wastage",
       "Dobby_Charges": "Dobby shafts Rs a metre are gone: the weaving line prices shafts",
       "Print_Methods": "'Not selected' is gone: a print is always on the Rs a metre table"}


def _card_class_key(key):
    """A mill card's Class_Defaults row key on the weave types: [the new keys] (one for most, two for Dobby/Matt), or None
    when the key stays."""
    if not key or len(key) < 2:
        return None
    t = class_types(key[0])
    return [[x] + list(key[1:]) for x in t] or None


def card_figures(figures, moved=None):
    """A mill card's figures brought onto the cost table: (new figures, carried, dropped). carried / dropped: [{table, row,
    column, figure}] (row as its key words). Rows keep their key except Yarn_Dyeing's two renamed shades and Class_Defaults'
    old weave groups (to their types, as the rate master's rows; Dobby/Matt's to both lines: a carried figure then has "to"
    with the new rows). moved, a list, gets each re-keyed Class_Defaults row ({table, row, to: [rows], clash: [rows]}):
    where two rows land on one key, the first is kept and the other is listed under clash."""
    new, carried, dropped = {}, [], []
    for sheet, rows in (figures or {}).items():
        for k, ov in (rows or {}).items():
            key = json.loads(k)
            vals = dict((ov or {}).get("values") or {})
            row_words = " / ".join(str(x) for x in key)
            if sheet == "Yarn_Dyeing" and key and key[0] in SHADE_RENAMES:
                key = [SHADE_RENAMES[key[0]]]
            if sheet in DROP_TABLES or (sheet in DROP_ROWS and DROP_ROWS[sheet](key)):
                keep = {}
            else:
                keep = {c: v for c, v in vals.items() if c not in DROP_COLUMNS.get(sheet, set())}
            targets = (_card_class_key(key) if sheet == "Class_Defaults" else None) or [key]
            landed, clash = [], []
            for t in targets:
                tk = json.dumps(t)
                if keep and sheet == "Class_Defaults" and tk in new.get(sheet, {}):
                    clash.append(" / ".join(str(x) for x in t))
                    continue
                landed.append(" / ".join(str(x) for x in t))
                if keep:
                    new.setdefault(sheet, {})[tk] = dict(ov, values=keep)
            rekeyed = sheet == "Class_Defaults" and targets != [key]
            for c, v in vals.items():
                rec = {"table": sheet, "row": row_words, "column": c, "figure": v}
                if c in keep and landed:
                    carried.append(dict(rec, to=landed) if rekeyed else rec)
                elif c in keep:
                    dropped.append(dict(rec, why=f"its row moves to {', '.join(clash)}, where another row of the card is kept"))
                else:
                    dropped.append(dict(rec, why=WHY.get(sheet, "")))
            if (rekeyed or clash) and moved is not None and vals:
                moved.append({"table": sheet, "row": row_words, "to": landed, "clash": clash})
    return new, carried, dropped


def card_moves(figures):
    """The Class_Defaults rows a card's move re-keys: [{table, row, to, clash}]."""
    moved = []
    card_figures(figures, moved)
    return moved


def needs_card_move(figures):
    """A card holding something the move changes: a figure dropped, a figure on a renamed Yarn_Dyeing shade, or on a
    Class_Defaults row of an old weave group. Only those are compared, so a row with no figures, or a key written another
    way (54 against 54.0), is never a reason to move."""
    for sheet, rows in (figures or {}).items():
        for k, ov in (rows or {}).items():
            if not (ov or {}).get("values"):
                continue
            key = json.loads(k)
            if sheet == "Yarn_Dyeing" and key and key[0] in SHADE_RENAMES:
                return True
            if sheet == "Class_Defaults" and _card_class_key(key):
                return True
    return bool(card_figures(figures)[2])
