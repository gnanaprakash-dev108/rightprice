"""Group thousands of fabric content (blend) spellings into a short list.

'65%Cotton30%Polyester5%Spandex' -> {'Cotton': 65, 'Polyester': 30, 'Elastane': 5}
                                 -> 'Cotton-rich polyester blend, stretch'
The rules are deliberately few, so a buyer can read the whole list.
"""
import re

# spelling -> standard fibre name
FIBRE = {
    "cotton": "Cotton", "bcicotton": "Cotton", "organiccotton": "Cotton", "supimacotton": "Cotton",
    "gizacotton": "Cotton", "pimacotton": "Cotton", "recycledcotton": "Cotton", "cottonbci": "Cotton",
    "polyester": "Polyester", "polyster": "Polyester", "poly": "Polyester", "recycledpolyester": "Polyester",
    "pet": "Polyester", "viscose": "Viscose", "rayon": "Viscose", "viscoserayon": "Viscose",
    "bamboo": "Viscose", "bambooviscose": "Viscose", "ecovero": "Viscose", "livaeco": "Viscose",
    "modal": "Modal", "micromodal": "Modal", "lyocell": "Lyocell", "tencel": "Lyocell",
    "excel": "Lyocell", "linen": "Linen", "flax": "Linen", "hemp": "Linen", "ramie": "Linen",
    "spandex": "Elastane", "elastane": "Elastane", "lycra": "Elastane", "elasthane": "Elastane",
    "elastomultiester": "Elastane", "t400": "Elastane", "nylon": "Nylon", "polyamide": "Nylon",
    "wool": "Wool", "merinowool": "Wool", "cashmere": "Wool", "silk": "Silk", "acrylic": "Acrylic",
    "acetate": "Other", "cupro": "Other", "metallic": "Other", "lurex": "Other",
    "terelene": "Polyester", "terylene": "Polyester", "coolmax": "Polyester", "thermolite": "Polyester",
    "cationicdyed": "Polyester", "elastine": "Elastane", "elastin": "Elastane", "spendex": "Elastane",
    "xla": "Elastane", "tfourhundred": "Elastane", "sorona": "Elastane", "biosorona": "Elastane",
    "triexta": "Elastane", "freefit": "Elastane", "merino": "Wool", "angora": "Wool", "viscos": "Viscose",
    "tactel": "Nylon",
    "polyurethane": "Elastane", "pu": "Elastane",       # elastane is a polyurethane fibre: never "poly" (polyester)
}
CELLULOSIC = {"Viscose", "Modal", "Lyocell"}
PART = re.compile(r"(\d+(?:\.\d+)?)\s*%\s*([A-Za-z][A-Za-z0-9 \-/]*?)(?=\d|$)")


def parse_blend(text):
    """Return {fibre: percent}. Unknown fibres are kept under 'Other'."""
    if text is None:
        return {}
    out = {}
    text = re.sub(r"T-?\s?400", "Tfourhundred", str(text).replace("\n", " "), flags=re.I)
    text = re.sub(r"(?<=[A-Za-z])%(?=\d)", "", text)   # 'Rayon%29%Polyester' typo
    for pct, name in PART.findall(text):
        key = re.sub(r"[^a-z0-9]", "", name.lower())
        fibre = FIBRE.get(key)
        if fibre is None:
            fibre = next((v for k, v in FIBRE.items() if len(k) > 3 and k in key), "Other")
        out[fibre] = out.get(fibre, 0) + float(pct)
    return out


def blend_group(text):
    """Short content group for a blend string (stretch is reported separately)."""
    b = parse_blend(text)
    if not b or not 98 <= sum(b.values()) <= 102:
        return "Not readable"
    el = b.get("Elastane", 0)
    rest = {k: v for k, v in b.items() if k != "Elastane"}
    if not rest:
        return "Other blends"
    main = max(rest, key=rest.get)
    cot, pes, lin = rest.get("Cotton", 0), rest.get("Polyester", 0), rest.get("Linen", 0)
    cel = sum(rest.get(f, 0) for f in CELLULOSIC)
    wool, nyl = rest.get("Wool", 0), rest.get("Nylon", 0)

    if wool >= 10:
        return "Wool and wool blends"
    if len(rest) == 1:
        if main in CELLULOSIC:
            return "Viscose, modal or lyocell"
        return {"Cotton": "Cotton with stretch" if el else "100% cotton", "Polyester": "100% polyester",
                "Linen": "100% linen", "Nylon": "Nylon and nylon blends"}.get(main, "Other blends")
    if lin >= 15:
        return "Cotton linen" if cot >= 15 and cot + lin >= 85 else "Linen blends"
    if pes and cel and pes + cel >= 85:
        return "Polyester viscose (PV)"
    if cot and pes and cot + pes >= 85:
        return "Cotton-rich polyester blend (CVC)" if cot >= pes else "Polyester-rich cotton blend (PC)"
    if cot and cel and cot + cel >= 85:
        return "Cotton with viscose, modal or lyocell"
    if nyl >= 15:
        return "Nylon and nylon blends"
    if cot >= 50:
        return "Other cotton-rich blends"
    if pes >= 50:
        return "Other polyester-rich blends"
    return "Other blends"


def has_stretch(text):
    return parse_blend(text).get("Elastane", 0) > 0


# the weave types of GP's cost table (14 Dec 2026, cost_table.py: answers Q1 and Q2); first match wins, text lower-cased.
# Each rule: (words, the weave type, the weave of the rate master a text with only these words is costed as)
_O, _S = "Oxford, twill up to 4, matt, rib", "Satin, sateen, dobby up to 8 shafts"
WEAVE_RULES = [
    ("jacquard", "Jacquard", "Jacquard"), ("brocade", "Jacquard", "Jacquard"),
    ("velvet", "Corduroy", "Corduroy"), ("pile", "Corduroy", "Corduroy"), ("terry", "Corduroy", "Corduroy"),
    ("corduroy", "Corduroy", "Corduroy"),
    ("double", "Double cloth", "Double"),
    ("plain and oxford", _O, "Oxford"), ("more than 4", _S, "Dobby"), ("plain and", _S, "Dobby"),
    ("twill-3/3", _S, "Dobby"), ("twill 3/3", _S, "Dobby"), ("twill-4/4", _S, "Dobby"), ("twill 4/4", _S, "Dobby"),
    ("matt 2/2 and", _S, "Dobby"),
    ("satin", _S, "Satin"), ("sateen", _S, "Satin"),
    ("oxford", _O, "Oxford"),
    ("dobby", _S, "Dobby"), ("royal", _S, "Dobby"), ("crepe", _S, "Dobby"), ("honeycomb", _S, "Dobby"), ("waffle", _S, "Dobby"),
    ("mockleno", _S, "Dobby"), ("bedford", _S, "Dobby"), ("ribstop", _S, "Dobby"), ("ripstop", _S, "Dobby"),
    ("birds eye", _S, "Dobby"), ("fancy", _S, "Dobby"),
    ("matt", _O, "Matt"), ("basket", _O, "Matt"), ("ottoman", _O, "Matt"), ("weft rib", _O, "Matt"),
    ("twill", _O, "Twill-2/1"), ("herringbone", _O, "Twill-2/1"), ("hbt", _O, "Twill-2/1"), ("drill", _O, "Twill-2/1"),
    ("gabardine", _O, "Twill-2/1"), ("denim", _O, "Twill-2/1"), ("chino", _O, "Twill-2/1"), ("cavalry", _O, "Twill-2/1"),
    ("plain", "Plain", "Plain"), ("poplin", "Plain", "Plain"), ("gauze", "Plain", "Plain"), ("rib", "Plain", "Plain"),
    ("canvas", "Plain", "Plain"), ("voile", "Plain", "Plain"), ("cambric", "Plain", "Plain"), ("chambray", "Plain", "Plain"),
]
WEAVE_GROUP_RULES = [(k, g) for k, g, _ in WEAVE_RULES]        # older readers


def _rule(text):
    t = "" if text is None else str(text).strip().lower()
    return next((r for r in WEAVE_RULES if r[0] in t), None) if t else None


def weave_group(text, weaves=None):
    """Any weave spelling's weave type (one of the cost table's seven, the Weaves table's Weave group). weaves: the Weaves
    table as {weave: group}; a text that is one of its weaves (case and spaces ignored) takes its group from there, as the
    rate master holds it; any other text by WEAVE_RULES. None when nothing reads."""
    if weaves:
        k = re.sub(r"\s+", "", str(text or "")).lower()
        hit = next((g for w, g in weaves.items() if re.sub(r"\s+", "", str(w)).lower() == k), None)
        if hit is not None:
            return hit
    r = _rule(text)
    return r[1] if r else None


def weave_of(text):
    """The weave of the rate master a weave spelling not on the Weaves table is costed as (its type's usual weave), or None."""
    r = _rule(text)
    return r[2] if r else None


if __name__ == "__main__":
    for t in ["100%Cotton", "98%Cotton2%Spandex", "65%Cotton30%Polyester5%Spandex", "60%Polyester40%Cotton",
              "50%Linen50%Polyester", "47%Rayon32%Nylon16%Polyester5%Spandex", "65%Polyester35%Viscose",
              "55%Linen45%Cotton", "100% Cotton BCI", "PVL 62/33/5"]:
        print(f"{t:45s} {parse_blend(t)}  ->  {blend_group(t)}")
