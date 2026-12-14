"""Fibres and blends: costing fabrics that are not 100% cotton (blends part, 3 Dec 2026).

A fabric's composition as the PLM writes it ("65%Polyester35%Viscose", "97% Cotton 3% Spandex", "100% Linen") is read into
a normalised blend, {fibre: per cent} adding to 100 (grouping.parse_blend's fibre names: Spandex and Lycra are Elastane,
Rayon and Bamboo are Viscose, Tencel is Lyocell, Flax is Linen). Each fibre is priced by its yarn family, and the costing
goes through the one engine (masters.resolve -> engine.compute); nothing here is a second costing path.

The yarn rate of a side (warp or weft) of a blend is the fibre-weighted rate at that side's count:
    rate = sum over fibres of (share x the fibre's yarn rate at the side's count)  [+ core-spun premium on a stretch side]
where a fibre's yarn rate at a count is, in this order:
  1. a blended yarn of the rate master (Yarn_Rates, e.g. 'Poly Cotton 65/35 30S') whose blend is the fabric's own (each
     fibre within BLENDED_WITHIN points, elastane aside): that yarn's rate for the whole yarn, elastane added on top;
  2. the yarn of the fibre's yarn family (Fibre_Factors 'Yarn family' = Yarn_Rates 'Blend', e.g. Linen, Polyester) nearest
     the side's count, spun or filament as the side's count is written (a count in denier is filament), when within the
     count tolerance (Settings 'Blend yarn count tolerance', a share of the count);
  3. that nearest yarn scaled to the count by the cotton yarns' own count curve (a Placeholder: the count is not priced);
  4. no yarn of the family at all: the fibre's reference ratio to cotton (Fibre_Factors) x the cotton yarn of the nearest
     count (a Placeholder, said with the ratio and the cotton yarn).
Cotton in a blend is the cotton yarn the PLM count names (or the cotton yarn of the nearest count). Elastane is priced per
kilo of elastane (the Elastane yarn) at its share; a side whose count shows the stretch yarn (+40D, spx, lycra), or the
weft when neither does, also carries the core-spun premium per kilo of yarn.
Fibre-specific process factors are rows of the rate master's Fibre_Factors (admin-editable, no constants in the code):
wastage added to the warp and weft wastage (linen), and a dyeing add per kilo (polyester's disperse dyeing, wool's and
nylon's acid dyeing), each weighted by the fibre's share.

A rate whose Basis starts "Placeholder" (rule 4) makes the yarn line a placeholder, so the costing says so, the brief
cannot name a firm target on it, and Right cost marks it "Tool unsure: rates not confirmed yet" (out of every firm total).
Until GP enters blend yarn prices, every blend costing is so.
"""
import math
import re

import pandas as pd

import engine
import grouping

FACTORS = "Fibre_Factors"
FACTOR_COLUMNS = ["Fibre", "Yarn family", "Spun ratio to cotton", "Filament ratio to cotton", "Wastage add", "Core-spun premium Rs/kg",
                  "Dye route", "Dyeing add Rs/kg", "Basis"]
FLAG = "Fibre yarn placeholders added"
TOLERANCE = "Blend yarn count tolerance"
PH = "Placeholder"
REF = ("reference ratio to combed cotton of the same count (Fibre_Factors), a starting guess from the Indian spun-yarn market "
       "of late 2026; no price given yet")
# Fibre, yarn family, spun ratio, filament ratio (0: no filament form), wastage add, core-spun premium Rs/kg, dye route,
# dyeing add Rs/kg, basis. Every figure but cotton's is a placeholder until GP or a mill confirms it.
FACTOR_ROWS = [
    ("Cotton", "Cotton", 1.0, 0.0, 0.0, 0.0, "Reactive", 0.0, "Cotton: the yarn master's cotton yarns"),
    ("Polyester", "Polyester", 0.65, 0.45, 0.0, 0.0, "Disperse", 30.0,
     f"{PH}: spun about 0.65 and filament about 0.45 of cotton of the count; disperse dyeing about Rs 30 a kg of polyester more"),
    ("Viscose", "Viscose", 0.9, 0.0, 0.01, 0.0, "Reactive", 0.0, f"{PH}: about 0.9 of cotton; 1 point more wastage"),
    ("Modal", "Modal", 1.3, 0.0, 0.01, 0.0, "Reactive", 0.0, f"{PH}: about 1.3 of cotton; 1 point more wastage"),
    ("Lyocell", "Lyocell", 1.4, 0.0, 0.01, 0.0, "Reactive", 5.0, f"{PH}: about 1.4 of cotton; 1 point more wastage"),
    ("Linen", "Linen", 2.9, 0.0, 0.04, 0.0, "Reactive", 10.0,
     f"{PH}: about 2.9 of cotton of the count (40 lea near Rs 900); 4 points more wastage (linen breaks more)"),
    ("Elastane", "Elastane", 1.5, 1.5, 0.01, 25.0, "", 0.0,
     f"{PH}: elastane about 1.5 of cotton 40s a kg of elastane; core-spinning about Rs 25 a kg of the stretch yarn"),
    ("Wool", "Wool", 6.0, 0.0, 0.02, 0.0, "Acid", 40.0, f"{PH}: worsted wool about 6 of cotton; acid dyeing about Rs 40 a kg more"),
    ("Nylon", "Nylon", 1.1, 0.9, 0.0, 0.0, "Acid", 25.0, f"{PH}: about 1.1 of cotton spun, 0.9 filament; acid dyeing about Rs 25 a kg more"),
    ("Silk", "Silk", 12.0, 10.0, 0.02, 0.0, "Acid", 40.0, f"{PH}: about 12 of cotton"),
    ("Acrylic", "Acrylic", 0.8, 0.0, 0.0, 0.0, "Cationic", 20.0, f"{PH}: about 0.8 of cotton"),
    ("Other", "Other", 1.0, 0.0, 0.0, 0.0, "", 0.0, f"{PH}: an unnamed fibre, priced as cotton"),
]
# Placeholder yarns added once to Yarn_Rates (with the six of yarn_seed.py, and the V1 workbook's Viscose 40/2 and Polyester
# 75D), so each family has a yarn near the counts bought: (key, family, count as written, count system for engine.to_ne).
SEED_YARNS = [
    ("Polyester 30S", "Polyester", "30S", 30, "Ne"), ("Polyester 40S", "Polyester", "40S", 40, "Ne"),
    ("Polyester 150D", "Polyester", "150D", 150, "Denier"),
    ("Viscose 30S", "Viscose", "30S", 30, "Ne"), ("Viscose 40S", "Viscose", "40S", 40, "Ne"),
    ("Modal 40S", "Modal", "40S", 40, "Ne"), ("Lyocell 40S", "Lyocell", "40S", 40, "Ne"),
    ("Elastane 40D", "Elastane", "40D", 40, "Denier"),
    ("Wool 2/48 Nm", "Wool", "2/48 Nm", 24, "Metric count (Nm)"),
    ("Nylon 70D", "Nylon", "70D", 70, "Denier"),
]
SEED_DATE = "2026-12-03"
BLENDED_WITHIN = 5.0         # points: a blended yarn of the rate master prices a fabric whose blend is this close to its own
DEFAULT_TOLERANCE = 0.15     # the Settings row's starting value: a yarn within 15% of the count prices it as it is
ELASTANE_NE = 5315.0 / 40    # elastane is priced as 40 denier (its count is seldom written)


# ------------------------------------------------------------------ the blend
def parse(text):
    """'65%Polyester35%Viscose' -> {'Polyester': 65.0, 'Viscose': 35.0}, normalised to add to 100; None when not readable
    (the shares do not add to 98..102)."""
    b = grouping.parse_blend(text)
    total = sum(b.values()) if b else 0
    if not b or not 98 <= total <= 102:
        return None
    return {f: p * 100.0 / total for f, p in b.items() if p > 0}


def label(blend):
    """{'Polyester': 65, 'Viscose': 35} -> '65% Polyester 35% Viscose' (largest first)."""
    return " ".join(f"{p:.4g}% {f}" for f, p in sorted(blend.items(), key=lambda x: (-x[1], x[0])))


def is_cotton(blend):
    return blend is not None and set(blend) == {"Cotton"}


def of_sel(sel):
    """The blend a costing's choices name ('Blend'), or None for a cotton costing (no Blend, or 100% cotton)."""
    v = (sel or {}).get("Blend")
    if v is None or (isinstance(v, float) and v != v) or not str(v).strip():
        return None
    b = parse(v)
    if b is None:
        raise ValueError(f"'Blend' {v!r} cannot be read as a composition (give it as '65% Polyester 35% Viscose', adding to 100)")
    return None if is_cotton(b) else b


# ------------------------------------------------------------------ a count as the PLM writes it
STRETCH_WORDS = re.compile(r"spx|spdx|spandex|lycra|elast|(?<![a-z])sp(?![a-z])|spd|(?<![a-z])ly(?![a-z])", re.I)      # "LY": Lycra (D11)
# a second denier after "/" (140 D or finer, as after "+"): a covered stretch yarn, "N40D/30D" (D11); "100D/144F" is a filament
_SECOND_DENIER = re.compile(r"\d\s*d(?:en(?:ier)?)?\s*/\s*[a-z]*\s*(\d{2,3})\s*d(?:en(?:ier)?)?(?![a-z])")
MIN_DENIER = 10              # a denier reads from 10 D (Ne 531.5) up, finer than Ne 200 (D11); every other system Ne 2 to 200


def read_count(text):
    """A count as written in the PLM, for a blend: {'value', 'system' (a name of engine.COUNT_SYSTEMS), 'ne', 'kind'
    ('Spun' | 'Filament'), 'ply', 'stretch' (a stretch yarn shows in it)}; None when no count reads.
    '60S LEA' lea; '33 NM', '2/48 Nm', '26NML' metric (a ply divides); '75D', 'T75D', '100D/144F', '150/72' denier (filament);
    '2/40', '40/2', '50S/2' two-ply (Ne 20); '30/1', 'TEL40S', 'CPT40', '42CVC' singles; '+40D', 'spx', 'lycra' a stretch yarn.
    Only the first yarn of a side ('20S+21S', '30/1+26NML') sets its count.
    As GP's yarn list writes counts (D11, 12 Dec 2026): '2/80/NM' two-ply Nm 80 (a '/' before NM); '1/48SNM' Nm 48 (an 'S'
    before NM); a denier finer than Ne 200, from 10 D ('20 D' Ne 265.75; '8D' does not read); 'LY' (Lycra) a stretch word;
    a second denier after '/' (140 D or finer) a stretch yarn ('N40D/30D' reads 40 D)."""
    t = str(text or "").strip().lower()
    if not t:
        return None
    parts = [p.strip() for p in t.split("+") if p.strip()]
    if not parts:
        return None
    base = parts[0]
    stretch = bool(STRETCH_WORDS.search(t)) or any(re.fullmatch(r"[a-z]*\s*\d{2,3}\s*d(en(ier)?)?[a-z]*", p) and
                                                   _num(re.search(r"\d+", p).group()) <= 140 for p in parts[1:])
    second = _SECOND_DENIER.search(base)
    stretch = stretch or bool(second and _num(second.group(1)) <= 140)
    ply = 1
    hit = re.search(r"(\d+(?:\.\d+)?)\s*s?\s*lea", base)
    if hit:
        value, system = _num(hit.group(1)), "Lea (linen)"
    else:
        # '2/48 Nm' and '48/2 Nm' (two-ply 48), '100/4 Nm', '36 Nm', '26NML': a ply divides
        # ('2/80/NM': a '/' before NM; '1/48SNM': an 'S' before NM, D11)
        hit = (re.search(r"(?<![\d.])([1-4])\s*/\s*(\d+(?:\.\d+)?)\s*s?\s*/?\s*nm", base)
               or re.search(r"(\d+(?:\.\d+)?)\s*/\s*([1-4])\s*s?\s*/?\s*nm", base))
        if hit:
            a_, b_ = _num(hit.group(1)), _num(hit.group(2))
            ply, n = (int(a_), b_) if a_ <= 4 and b_ > 4 else (int(b_), a_)
            hit = True
        else:
            hit = re.search(r"(\d+(?:\.\d+)?)\s*s?\s*/?\s*nm", base)
            if hit:
                n = _num(hit.group(1))
        if hit:
            value, system = n / ply, "Metric count (Nm)"
        else:
            hit = (re.search(r"(\d+(?:\.\d+)?)\s*d(?:en(?:ier)?)?(?![a-z]{2})", base)
                   or re.fullmatch(r"[a-z ]*(\d{2,3})\s*/\s*(\d{2,3})\s*f?[a-z ]*", base))
            if hit and (hit.lastindex == 1 or _num(hit.group(2)) >= 12):
                value, system = _num(hit.group(1)), "Denier"
            else:
                hit = re.search(r"(?<!\d)([1-4])\s*/\s*(\d+(?:\.\d+)?)", base) or re.search(r"(\d+(?:\.\d+)?)\s*s?\s*/\s*([1-4])(?!\d)", base)
                if hit:
                    a, b = _num(hit.group(1)), _num(hit.group(2))
                    ply, n = (int(a), b) if a <= 4 and b > 4 else (int(b), a)
                    value, system = n / ply, "English count (Ne)"
                else:
                    hit = re.search(r"(\d+(?:\.\d+)?)", base)
                    if not hit:
                        return None
                    value, system = _num(hit.group(1)), "English count (Ne)"
    if value is None or value <= 0:
        return None
    ne = engine.to_ne(value, system)
    if system == "Denier":
        if value < MIN_DENIER or ne < 2:
            return None
    elif not 2 <= ne <= 200 or (system == "English count (Ne)" and value < 4):
        return None
    return {"value": round(value, 4), "system": system, "ne": ne, "kind": "Filament" if system == "Denier" else "Spun",
            "ply": ply > 1, "plies": ply, "stretch": stretch}


def norm_count(c):
    """A count as the yarn master writes it (the seed's format), from read_count: '40S', '2/40', '60 Lea', '36 Nm',
    '2/48 Nm', '75D'. One spelling for one count, so '40s' and '40S' are one yarn."""
    v = c["value"] * c["plies"]
    if c["system"] == "Denier":
        return f"{v:g}D"
    if c["system"] == "Lea (linen)":
        return f"{v:g} Lea"
    if c["system"] == "Metric count (Nm)":
        return f"{c['plies']}/{v:g} Nm" if c["plies"] > 1 else f"{v:g} Nm"
    if c["system"] == "English count (Ne)":
        return f"{c['plies']}/{v:g}" if c["plies"] > 1 else f"{v:g}S"
    return f"{v:g} {c['system']}"


def _num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ the rate master's tables
def apply(m):
    """Bring a rate master up to date, once each: the sheet Fibre_Factors, the Settings row for the count tolerance, and the
    placeholder yarns of SEED_YARNS (each at its reference ratio x the cotton yarn of the nearest count, its Basis saying so).
    Returns the changes made (masters._add_missing_tables saves a new version, the old one kept)."""
    log = []
    if FACTORS not in m:
        m[FACTORS] = pd.DataFrame(FACTOR_ROWS, columns=FACTOR_COLUMNS)
        log.append(f"Added sheet {FACTORS} (fibre yarn families, reference ratios and process factors; placeholders)")
    st = m["Settings"]
    if not (st["Setting"] == TOLERANCE).any():
        st = pd.concat([st, pd.DataFrame([{"Setting": TOLERANCE, "Value": DEFAULT_TOLERANCE,
                                           "Note": "A blend's fibre yarn within this share of the count is priced at that yarn's rate; further "
                                                   "away it is scaled by the cotton count curve and marked a placeholder"}])], ignore_index=True)
        m["Settings"] = st
        log.append(f"Settings: '{TOLERANCE}' added")
    if not (st["Setting"] == FLAG).any():
        yr = m["Yarn_Rates"]
        have, new = set(yr["Yarn key"]), []
        fac = factors(m)
        for key, family, count, value, system in SEED_YARNS:
            if key in have:
                continue
            ne = engine.to_ne(value, system)
            f = fac.get(family) or {}
            filament = system == "Denier" and family != "Elastane"
            ratio = f.get("Filament ratio to cotton" if filament else "Spun ratio to cotton") or 1.0
            ref = cotton_ref(m, ELASTANE_NE if family == "Elastane" else ne)
            rate = round(ratio * ref["rate"])
            new.append({"Yarn key": key, "Blend": family, "Count": count, "Count Ne (resultant)": round(ne, 2), "Rate Rs/kg": rate,
                        "Rate date": SEED_DATE,
                        "Basis": f"{PH}: {ratio:g} x {ref['key']} (Fibre_Factors)"})     # short: the yarn master's table on paper
        if new:
            m["Yarn_Rates"] = pd.concat([yr, pd.DataFrame(new).reindex(columns=yr.columns)], ignore_index=True)
        m["Settings"] = pd.concat([m["Settings"], pd.DataFrame([{
            "Setting": FLAG, "Value": "Yes",
            "Note": "Fibre yarns for blends were added once as placeholders. If this row is deleted, the app adds the missing ones again."}])],
            ignore_index=True)
        log.append(f"Yarn_Rates: {len(new)} placeholder fibre yarns added for blends")
    return log


def factors(m):
    """{fibre: its Fibre_Factors row as a dict}; empty when the sheet is missing."""
    t = m.get(FACTORS)
    if t is None:
        return {}
    import masters          # worked out once per table (masters._once, track 3); read only by every caller
    return masters._once((t,), "blend factors", None, lambda: {str(r["Fibre"]).strip(): r for r in t.to_dict("records")})


def tolerance(m):
    s = m["Settings"]
    import masters
    hit = masters._once((s,), "blend tolerance", None, lambda: s[s["Setting"] == TOLERANCE])
    try:
        return float(hit["Value"].iloc[0]) if len(hit) else DEFAULT_TOLERANCE
    except (TypeError, ValueError):
        return DEFAULT_TOLERANCE


def _is_filament(count):
    return bool(re.fullmatch(r"\s*\d+(?:\.\d+)?\s*d\s*", str(count), re.I))


def _is_ply(count):
    return "/" in str(count)


def _dist(a, b):
    return abs(math.log(float(a) / float(b)))


def cotton_ref(m, ne):
    """The cotton singles yarn of the count nearest ne (Yarn_Rates, blend Cotton, counts like '40S'): {'key', 'ne', 'rate',
    'basis'}. The reference every placeholder ratio is taken against, and the count curve a yarn is scaled by."""
    yr = m["Yarn_Rates"]
    import masters
    # a cotton yarn with no price yet (D14) is never a reference
    rows = masters._once((yr,), "cotton singles", None, lambda: yr[(yr["Blend"].astype(str) == "Cotton")
                                                                   & yr["Count"].astype(str).str.fullmatch(r"\d+(?:\.\d+)?[sS]")
                                                                   & yr.apply(masters.priced, axis=1).astype(bool)].to_dict("records"))      # nor a Rs 1 placeholder (R3)
    if not rows:
        raise ValueError("The yarn master has no cotton singles yarn to price a blend against")
    best = min(rows, key=lambda r: (_dist(r["Count Ne (resultant)"], ne), str(r["Yarn key"])))
    return {"key": best["Yarn key"], "ne": float(best["Count Ne (resultant)"]), "rate": float(best["Rate Rs/kg"]), "basis": str(best["Basis"])}


def _blended_yarns(m):
    """Blended yarns of the yarn master: [(row, {fibre: per cent})], read from a Blend of two or more fibres and a key with
    their shares ('Poly Cotton 65/35 30S', blend 'Polyester Cotton')."""
    import masters
    yr = m["Yarn_Rates"]
    return masters._once((yr,), "blended yarns", None, lambda: _blended_yarns_now(yr))


def _blended_yarns_now(yr):
    import masters
    out = []
    for r in yr.to_dict("records"):
        if not masters.priced(r):          # a yarn with no price yet (D14), or at Rs 1 (R3), never prices a blend
            continue
        words = [grouping.FIBRE.get(re.sub(r"[^a-z]", "", w.lower())) for w in str(r["Blend"]).split()]
        shares = re.search(r"(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)", str(r["Yarn key"]))
        if len(words) == 2 and all(words) and words[0] != words[1] and shares:
            a, b = float(shares.group(1)), float(shares.group(2))
            if abs(a + b - 100) < 0.5:
                out.append((r, {words[0]: a, words[1]: b}))
    return out


def _matches(blend, comp):
    rest = {f: p for f, p in blend.items() if f != "Elastane"}
    tot = sum(rest.values())
    if not tot or set(rest) != set(comp):
        return False
    return all(abs(rest[f] * 100 / tot - comp[f]) <= BLENDED_WITHIN for f in comp)


def _nearest(rows, ne, ply=None):
    """The yarn nearest the count; a ply yarn only for a ply count (ply None: a singles count unless the family has only plies)."""
    same = [r for r in rows if _is_ply(r["Count"]) == bool(ply)]
    rows = same or rows
    # a tie (two rows of one count: '40s' typed beside the seeded '40S') goes to a confirmed rate over a placeholder
    return min(rows, key=lambda r: (round(_dist(r["Count Ne (resultant)"], ne), 9), str(r.get("Basis") or "").startswith(PH), str(r["Yarn key"])))


def _priced(m, rows, ne, ply, rate_of, what):
    """A yarn rate at count ne from these yarns (one family or one blended yarn): the nearest within the tolerance as it is,
    else scaled by the cotton count curve (a placeholder). {'rate', 'basis', 'key'}."""
    r = _nearest(rows, ne, ply)
    rate, basis = rate_of(r["Yarn key"])
    rne = float(r["Count Ne (resultant)"])
    if _dist(rne, ne) <= math.log(1 + tolerance(m)) + 1e-9:
        near = "" if abs(rne - ne) < 0.05 else f", the nearest count (Ne {rne:g}) for Ne {ne:.4g}"
        return {"rate": rate, "basis": f"{r['Yarn key']}{near}: {basis}", "key": r["Yarn key"], "placeholder": str(basis).startswith(PH)}
    a, b = cotton_ref(m, ne), cotton_ref(m, rne)
    scaled = rate * a["rate"] / b["rate"]
    return {"rate": scaled, "key": r["Yarn key"], "placeholder": True,
            "basis": f"{PH}: no {what} yarn near Ne {ne:.4g}; {r['Yarn key']} (Rs {rate:g}, Ne {rne:g}) scaled by cotton "
                     f"{b['key']} to {a['key']} (x {a['rate'] / b['rate']:.3f}); {r['Yarn key']}: {basis}"}


def fibre_rate(m, fibre, ne, kind, ply, rate_of, fac=None):
    """One fibre's yarn rate at a side's count: {'rate', 'basis', 'family', 'key'} (see the module's note, steps 2 to 4)."""
    fac = fac if fac is not None else factors(m)
    f = fac.get(fibre) or fac.get("Other") or {"Yarn family": fibre, "Spun ratio to cotton": 1.0, "Filament ratio to cotton": 0.0,
                                               "Basis": f"{PH}: no Fibre_Factors row"}
    family = str(f.get("Yarn family") or fibre)
    if fibre == "Elastane":
        ne, kind = ELASTANE_NE, "Filament"
    filament = kind == "Filament" and float(f.get("Filament ratio to cotton") or 0) > 0
    yr = m["Yarn_Rates"]
    import masters
    rows = list(masters._once((yr,), "family yarns", family, lambda: yr[(yr["Blend"].astype(str) == family)
                                                                       & yr.apply(masters.priced, axis=1).astype(bool)].to_dict("records")))      # nor Rs 1 (R3)
    if fibre != "Elastane":
        rows = [r for r in rows if _is_filament(r["Count"]) == filament] or ([] if filament else rows)
    if rows:
        return dict(_priced(m, rows, ne, ply, rate_of, family.lower() + (" filament" if filament else "")), family=family)
    ratio = float(f.get("Filament ratio to cotton" if filament else "Spun ratio to cotton") or 1.0)
    ref = cotton_ref(m, ne)
    rate, basis = rate_of(ref["key"])
    return {"rate": ratio * rate, "family": family, "key": None, "placeholder": True,
            "basis": f"{PH}: no {family.lower()}{' filament' if filament else ''} yarn in the yarn master; {ratio:g} x {ref['key']} "
                     f"(Rs {rate:g}), {REF}"}


def side_rate(m, blend, ne, kind, ply, stretch, cotton_key, rate_of):
    """A side's yarn rate for a blend at its count: (rate Rs/kg, basis, [{'fibre', 'pct', 'rate', 'basis', 'family'}]).
    The basis starts 'Placeholder' when any part of it rests on a placeholder (rule 4)."""
    fac = factors(m)
    parts, rate = [], 0.0
    blended = next(((r, comp) for r, comp in _blended_yarns(m) if _matches(blend, comp)), None)
    el = blend.get("Elastane", 0.0)
    if blended is not None:
        r, comp = blended
        rows = [x for x, c in _blended_yarns(m) if c == comp]
        got = _priced(m, rows, ne, ply, rate_of, str(r["Blend"]).lower())
        share = 100.0 - el
        rate += share / 100 * got["rate"]
        parts.append({"fibre": " ".join(f"{f}" for f in comp), "pct": share, "rate": got["rate"], "basis": got["basis"], "placeholder": got["placeholder"],
                      "family": f"{r['Blend']} {'/'.join(f'{p:g}' for p in comp.values())}"})
        fibres = {"Elastane": el} if el else {}
    else:
        fibres = blend
    for fibre, pct in sorted(fibres.items(), key=lambda x: (-x[1], x[0])):
        if fibre == "Cotton" and cotton_key:
            cr, cb = rate_of(cotton_key)
            got = {"rate": cr, "basis": f"{cotton_key}: {cb}", "family": "Cotton", "placeholder": str(cb).startswith(PH)}
        else:
            got = fibre_rate(m, fibre, ne, kind, ply, rate_of, fac)
        rate += pct / 100 * got["rate"]
        parts.append({"fibre": fibre, "pct": pct, "rate": got["rate"], "basis": got["basis"], "family": got["family"],
                      "placeholder": got["placeholder"]})
    premium, pbasis = 0.0, ""
    if el and stretch:
        e = fac.get("Elastane") or {}
        premium = float(e.get("Core-spun premium Rs/kg") or 0.0)
        pbasis = str(e.get("Basis") or "")
        rate += premium
    ph = any(p["placeholder"] for p in parts) or bool(premium and pbasis.startswith(PH))
    words = "; ".join(f"{p['pct']:.4g}% {p['fibre']} at Rs {p['rate']:,.0f} ({p['basis']})" for p in parts)
    if premium:
        words += f"; core-spun premium Rs {premium:g}/kg (Fibre_Factors Elastane: {pbasis})"
    basis = (f"{PH}: blend yarn, not all its rates confirmed: " if ph else "Blend yarn on confirmed rates: ") + words
    return rate, basis, parts


def process_adds(m, blend):
    """The fibre factors weighted by the blend: (wastage points added to warp and weft, its basis, Rs a kg added to dyeing,
    its basis). Each basis starts 'Placeholder' when a factor it rests on does."""
    fac = factors(m)
    w = d = 0.0
    wb, db = [], []
    for fibre, pct in sorted(blend.items(), key=lambda x: (-x[1], x[0])):
        f = fac.get(fibre) or fac.get("Other") or {}
        fw, fd = float(f.get("Wastage add") or 0.0), float(f.get("Dyeing add Rs/kg") or 0.0)
        if fw:
            w += pct / 100 * fw
            wb.append((fibre, pct, fw, str(f.get("Basis") or "")))
        if fd:
            d += pct / 100 * fd
            db.append((fibre, pct, fd, str(f.get("Basis") or ""), str(f.get("Dye route") or "")))

    def words(items, fmt):
        ph = any(x[3].startswith(PH) for x in items)
        return (f"{PH}: " if ph else "Fibre_Factors: ") + "; ".join(fmt(x) for x in items)
    return (w, words(wb, lambda x: f"{x[1]:.4g}% {x[0]} x {x[2]:.1%}") if wb else "",
            d, words(db, lambda x: f"{x[1]:.4g}% {x[0]} x Rs {x[2]:g} ({x[4] or 'dyeing'})") if db else "")


def add_process(m, blend, fibres, inp, note, piece_dyed, process=None):
    """masters.resolve's hook for a blend's process factors: the weighted wastage add on warp and weft wastage, and the
    weighted dyeing add on the yarn dyeing of a dyed yarn and on piece dyeing or printing by the kilo (piece_dyed: Piece Dyed,
    or Printed without a card print method; never bleaching or a print's preparation). process: the Dyeing process by fibre
    column the costing used (None for yarn dyed): on Heat set + dye or Double that column prices the extra dye class, so the
    dyeing add is not added (GP, 14 Dec 2026); it stays on Single."""
    w_add, w_basis, d_add, d_basis = process_adds(m, blend)
    if w_add:
        inp["warp_wastage"] += w_add
        inp["weft_wastage"] += w_add
        note("Fibre wastage add", fibres["blend"], f"+{w_add:.2%} on warp and weft wastage", "share", w_basis)
    dyed = [k for k in ("warp_dye", "weft_dye") if inp.get(k)] + (["piece_dye_rate"] if inp.get("piece_dye_rate") and piece_dyed else [])
    import cost_table
    if d_add and dyed and process is not None and process != cost_table.PROCESSES[0]:
        note("Fibre dyeing add", f"{fibres['blend']}: not added, the {process} dyeing column prices the extra dye class", 0.0, "Rs/kg",
             "Cost table: no fibre dyeing add on Heat set + dye or Double (GP, 14 Dec 2026)")
        return
    if d_add and dyed:
        for k in dyed:
            inp[k] += d_add
        note("Fibre dyeing add", fibres["blend"], d_add, "Rs/kg", d_basis)


def resolve_sides(sel, blend, L, yr, system, scoped, dated, month, dated_yarns, inp, note, m):
    """masters.resolve's hook for a blend's yarn: both sides costed here, each on its count and its fibre-weighted rate
    (side_rate), noted with what each fibre rests on. Returns the costing's 'fibres' ({'blend', 'sides'})."""
    import masters
    fibres = {"blend": label(blend), "sides": {}}

    def yarn_rate(key, side):
        # a yarn of the master as masters.resolve reads a cotton yarn: the master's rate, the scope's today (stage 6) where
        # the master is as it is, or its month's dated rate (rule 4: one with no data behind it stays a Placeholder)
        row = yr.loc[key]
        masters.no_price(row, key)
        rate, basis = float(row["Rate Rs/kg"]), f"{row['Basis']}, {row['Rate date']}"
        hit = scoped.get(key)
        if hit and abs(rate - float(hit["master_rate"])) < 1e-9:
            if hit.get("rate") is not None:
                rate, basis = float(hit["rate"]), hit["basis"]
            else:
                basis = f"{basis}; {hit['note']}"
        today_rate = rate
        if month is not None:
            hit = (dated.get(key) or {}).get(month)
            if hit is not None:
                rate = float(hit["rate"])
                basis = (f"Placeholder: dated rate for {masters.month_label(month)} with no source ({hit['basis']})"
                         if str(hit["basis"]).startswith("Placeholder") else f"Dated rate for {masters.month_label(month)}: {hit['basis']}")
            dated_yarns.append({"side": side, "yarn": key, "dated": hit is not None, "rate": rate, "today": today_rate,
                                "placeholder": basis.startswith("Placeholder")})
        return rate, basis

    blank, num = masters._blank, masters._num
    for side in ("Warp", "Weft"):
        key = sel.get(f"{side} yarn")
        key = None if blank(key) else str(key).strip()
        if key is not None and key not in L["Yarn"]:
            raise ValueError(f"'{side} yarn' value '{key}' is not on the list")
        sys_ = sel.get(f"{side} count system")
        sys_ = system if blank(sys_) else str(sys_).strip()
        if sys_ not in L["Count system"]:
            raise ValueError(f"'{side} count system' value '{sys_}' is not on the list")
        typed = num(sel.get(f"{side} count"))
        if typed is not None:
            if typed <= 0:
                raise ValueError(f"'{side} count' must be a number above zero")
            count = engine.to_ne(typed, sys_)
            where = f"count {typed:g} {sys_} = Ne {count:.2f}"
        elif key is not None:
            count = float(yr.loc[key]["Count Ne (resultant)"])
            where = f"{key} (Ne {count:g})"
        else:
            raise ValueError(f"'{side} count' is required for a blend (or a '{side} yarn' to take its count from)")
        kind = sel.get(f"{side} yarn kind")
        kind = ("Filament" if sys_ == "Denier" else "Spun") if blank(kind) else str(kind).strip().capitalize()
        if kind not in ("Spun", "Filament"):
            raise ValueError(f"'{side} yarn kind' must be Spun or Filament")
        st = str(sel.get("Stretch side") or "Weft").strip().capitalize()
        if st not in ("Warp", "Weft", "Both", "None"):
            raise ValueError("'Stretch side' must be Warp, Weft, Both or None")
        stretch = st in (side, "Both")
        cotton_key = key if key is not None and str(yr.loc[key]["Blend"]) == "Cotton" else None
        # a two-ply count (2/40) is priced on a ply yarn of the family where it has one ('Warp yarn ply': Yes, or a ply yarn chosen)
        ply = ("/" in str(yr.loc[key]["Count"])) if key is not None else str(sel.get(f"{side} yarn ply") or "").strip().lower() in ("yes", "true", "1")
        rate = num(sel.get(f"{side} yarn price override"))
        if rate is None and key is not None:
            masters.no_price(yr.loc[key], key)      # the yarn named has no price yet: Not costed, unless an override (D14)
        if rate is None:
            rate, basis, parts = side_rate(m, blend, count, kind, ply, stretch, cotton_key, lambda k, s=side: yarn_rate(k, s))
        else:
            basis, parts = "Typed override", []
            if month is not None:
                dated_yarns.append({"side": side, "yarn": f"{side} blend yarn", "dated": False, "typed": True, "rate": rate})
        fibres["sides"][side] = parts
        inp[f"{side.lower()}_rate"], inp[f"{side.lower()}_ne"] = rate, count
        note(f"{side} yarn", f"{fibres['blend']}, {kind.lower()}, {where}" + (", stretch" if stretch and blend.get("Elastane") else ""),
             rate, "Rs/kg", basis)
    return fibres


def fibres_summary(fibres):
    """What a buyer page says of a blend's costing: which fibres were costed on confirmed rates and which on rates not
    confirmed yet. fibres: the costing's 'fibres' ({'blend', 'sides': {side: parts}}). None for a cotton costing."""
    if not fibres:
        return None
    state = {}
    for parts in (fibres.get("sides") or {}).values():
        for p in parts:
            ok = not p.get("placeholder")
            state[p["fibre"]] = state.get(p["fibre"], True) and ok
    conf = [f for f, ok in state.items() if ok]
    not_yet = [f for f, ok in state.items() if not ok]
    text = f"{fibres.get('blend')}: " + "; ".join(
        x for x in ((("confirmed rates: " + ", ".join(conf)) if conf else ""),
                    (("rates not confirmed yet: " + ", ".join(not_yet)) if not_yet else "")) if x)
    return {"blend": fibres.get("blend"), "confirmed": conf, "not_confirmed": not_yet, "text": text}


# ------------------------------------------------------------------ the PLM side (pilot.fabric_inputs' hook)
# Blends (3 Dec 2026): a fabric that is not 100% cotton is costed from its composition (this module) when the composition reads
# (its shares add to 100, every fibre named) and both its counts read (read_count). Its choices then carry the blend,
# each side's count in its own count system (lea, Nm, denier or Ne), the yarn kind (a count in denier is filament), the
# stretch side (the side whose count shows the stretch yarn; the weft when neither does) and, for the cotton in it, the cotton
# yarn the PLM count names. Changing BLEND_RULE works every stored purchase's costing choices out again (pilot.inputs_context).
BLEND_RULE = "blends from composition and counts, 3 Dec 2026; unconfirmed blends set no bar"
BLEND_KEYS = ("Blend", "Warp count", "Warp count system", "Warp yarn kind", "Warp yarn ply", "Weft count", "Weft count system",
              "Weft yarn kind", "Weft yarn ply", "Stretch side")


def choices(s):
    """(the blend's own choices, None) for a blend whose composition and counts read, or (None, why not)."""
    b = parse(s["blend_name"])
    if b is None:
        return None, f"Not 100% cotton: {s['Content group']} (the composition does not read: {s['blend_name'] or 'blank'})"
    if "Other" in b:
        return None, f"Not 100% cotton: {s['Content group']} (a fibre the tool does not know: {s['blend_name']})"
    out = {"Blend": label(b)}
    stretch = []
    for side, text in (("Warp", s["warpcount"]), ("Weft", s["weftcount"])):
        c = read_count(text)
        if c is None:
            return None, f"Blend count not read: {s['warpcount'] or 'blank'} x {s['weftcount'] or 'blank'}"
        out.update({f"{side} count": c["value"], f"{side} count system": c["system"], f"{side} yarn kind": c["kind"]})
        if c["ply"]:
            out[f"{side} yarn ply"] = "Yes"
        if c["stretch"]:
            stretch.append(side)
    if b.get("Elastane"):
        out["Stretch side"] = "Both" if len(stretch) == 2 else (stretch[0] if stretch else "Weft")
    return out, None


# ------------------------------------------------------------------ reliability (the cold review of 3 Dec 2026)
def unconfirmed(choices, shown):
    """Whether a costing is a blend that still rests on a rate not confirmed: a fibre on a placeholder yarn, or any placeholder
    line (a fibre factor). Such a costing sets no bar: it stays out of the fit by fabric type (the usual range every cotton
    verdict uses), out of a group's or a mill's reliable should-cost, and out of the supplier page's sums. False for cotton,
    whatever its placeholders (cotton is unchanged)."""
    if not (choices or {}).get("Blend"):
        return False
    sh = shown or {}
    return bool((sh.get("fibres") or {}).get("not_confirmed")) or bool(sh.get("placeholders")) or not sh.get("fibres")
