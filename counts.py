"""The one count reader (BE-Engine; GP's answers of 15 Dec 2026, dec15-decisions.md D-8, D-9, D-16 and the table of answers).

Every path that reads a count as text uses this module: the PLM / purchase-order costing (pilot.fabric_inputs, through
blends.choices and pilot.plm_count), the Calculator's mill sheets (mill_sheet._yarn, count_parts), the yarn list import
(rules/yarn_list.py, through blends.read_count), Create cost's Warp yarn mix (cost_table.read_warp_mix) and the yarns a
costing names (rules/yarn_prices.read_name). Create cost itself still picks yarns from the list.

read(text, content, coverage_warp, coverage_weft) -> {"warp": [line ...], "weft": [line ...], "held": [reason ...],
"remarks": [str ...], "knit": bool}. A line (shared with the several-yarn costing, keep it exactly):
    {"text": the yarn as written, "yarn": None (the yarn key, filled by the path that prices it), "count": the count as
     written (one ply), "system": "Ne" | "Nm" | "Lea" | "Denier", "ply": plies, "ne": the resultant Ne, "types": the words
     beside the count, kept as written (CM, CPT, mel, PV, LY ...), "fibre": "Cotton", "Linen" ... or None when nothing says,
     "share": the share of ends (warp) or picks (weft), 0-1, or None, "core_denier": a core-spun stretch core in denier or
     None, "confidence": "read" | "assumed" | "held", "remark": what was assumed or why it is held, or None}
It never guesses silently: what it assumes is said in the line's remark and in "remarks"; what it cannot settle is "held"
(the fabric is not costed, and says why).

GP's rules (dec15-research.md "Settled"): x, X, * and × separate warp from weft; '+' separates yarns; a ratio in brackets
after a '+' group is the share of ends or picks; no '+' means one yarn (a bracket is then the fibre blend); spandex written
'+40D' or '40 D' is one core-spun yarn; '2/40' is two-ply, resultant Ne 20; no system written is Ne (D13).
The proposed rules of dec15-findings.md R4 and GP's answers:
  - 'L' after a number is lea only on a linen or flax content (else held); 'LY' stays Lycra; '/NE' is Ne;
  - a core-spun denier in brackets or after '/' is never the count (D-9); a '+<denier>' part is the core of the yarn before
    it only on a stretch content and only at 70 D or finer or with a stretch word; otherwise it is a yarn of its own, said
    (Q16);
  - Q2 one count (no separator) = the same yarn both sides, "One count for both sides (assumed)";
  - Q4 '+' with no ratio: the ratio from the coverage note, else from the composition when only one answer fits (needs EPI
    and PPI), else held, "Ask ratio"; reverse_check compares the fibres' weight shares with the blend afterwards;
  - Q5 a bare 2/xx on a wool content with no system: held, "GP pending: Ne or Nm";
  - Q10 a count ratio and a coverage ratio that differ: the count's ratio wins, the remark names both;
  - Q12 FFT, a lone M, ML on linen: held, "GP pending";
  - Q14 a count only partly read fails: "Count not fully read: '<text>'";
  - Q15 a dash between two full counts: held for review;
  - Q17 knits: skipped (woven only);
  - D-16 a 1:1 stored as an Excel time (0.042361, 1:01) reads 1:1.
"""
import re

import engine

RULE = "one count reader, GP 15 Dec 2026"        # in pilot.inputs_context: a change works every purchase costing out again
SYSTEM_NAMES = {"Ne": "English count (Ne)", "Nm": "Metric count (Nm)", "Lea": "Lea (linen)", "Denier": "Denier"}
UNIT = {"Ne": "s", "Nm": " Nm", "Lea": " Lea", "Denier": "D"}
MIN_DENIER = 10              # D11: a denier reads from 10 D up; every other system Ne 2 to 200
CORE_MAX = 70                # D-9: a '+<denier>' core is 70 D or finer, or carries a stretch word
STRETCH_FLAG_MAX = 140       # D11: a second denier after '/' up to 140 D is a covered stretch yarn
MISMATCH_POINTS = 3          # GP's reverse check: a fibre's weight share this far from the blend's % is said

NUM = r"\d+(?:\.\d+)?"
KNIT = re.compile(r"knit|interlock|circular|jersey|rib\s*knit", re.I)
NO_COUNT = re.compile(r"^\s*(pending|#n/a|n/a|na|nil|drop|tbc|tba|-|0|none)?\s*$", re.I)
NOT_COUNT = re.compile(r"grams|\bgsm\b|\d\s*mm\b|->|change to|chagne", re.I)
# ply written in words (a ply word, 'Dbl', 'TFO', 'D/F'): held for review, never read as a single yarn (the cold review, 15 Dec 2026)
PLY_WORDS = re.compile(r"(?<![a-z])(?:ply|plied|dbl|double|doubled|tfo)(?![a-z])|(?<![a-z])d\s*/\s*f(?![a-z])", re.I)
STRETCH_WORDS = {"sp", "spx", "spdx", "spndx", "spandex", "sdx", "spn", "ly", "lycra", "elastane", "elast", "stretch", "dsp"}

# the words a count is written with, and the fibre each one names (None: a yarn type, not a fibre)
FIBRE_WORDS = {
    "c": "Cotton", "co": "Cotton", "cot": "Cotton", "ctn": "Cotton", "cotton": "Cotton", "cm": "Cotton", "cmd": "Cotton",
    "combed": "Cotton", "cc": "Cotton", "cpt": "Cotton", "cmpt": "Cotton", "cmp": "Cotton", "compact": "Cotton", "cw": "Cotton",
    "pv": "Polyester/Viscose", "pvl": "Polyester/Viscose", "pvly": "Polyester/Viscose", "pw": "Polyester/Wool",
    "pwl": "Polyester/Wool", "tnc": "Lyocell", "ten": "Lyocell", "tencel": "Lyocell", "lyocell": "Lyocell",
    "n": "Nylon", "nylon": "Nylon", "v": "Viscose", "vis": "Viscose", "viscose": "Viscose", "rayon": "Viscose",
    "poly": "Polyester", "polyester": "Polyester", "pes": "Polyester", "lin": "Linen", "linen": "Linen", "flax": "Linen",
    "wool": "Wool", "modal": "Modal", "acrylic": "Acrylic", "silk": "Silk",
}
SYSTEM_WORDS = {"s", "ne", "nm", "nml", "lea", "d", "dn", "den", "denier", "f"}
NON_WOOL = {"pv", "pvl", "pvly", "poly", "polyester", "tencel", "ten", "tnc", "vis", "viscose", "v", "n", "nylon"}
PENDING = {"fft": "GP pending: what FFT means", "m": "GP pending: 'M' is melange, modal or mercerised"}


# ------------------------------------------------------------------ the content
def _fibres(content):
    """{fibre: %} of a composition ('65% Polyester 35% Viscose'), or {} when it does not read."""
    if not content:
        return {}
    import grouping
    try:
        b = grouping.parse_blend(str(content)) or {}
    except Exception:
        return {}
    total = sum(b.values())
    return {f: p * 100.0 / total for f, p in b.items() if p > 0} if total else {}


def _has(content, pat):
    return bool(content) and bool(re.search(pat, str(content), re.I))


def has_linen(content):
    return _has(content, r"linen|flax")


def has_wool(content):
    return _has(content, r"wool|cashmere|(?<![a-z])pwl?(?![a-z])|(?<![a-z])w(?![a-z/])")         # 'P/W', never the 'w/' of 'Cotton w/ Spandex"


def has_stretch(content):
    return _has(content, r"spandex|elast|lycra|spdx|spx|stretch|polyurethane|(?<![a-z])(?:sp|ly|ea|pvl|pvly)(?![a-z])")


# ------------------------------------------------------------------ one yarn
class Held(Exception):
    """A yarn the reader will not settle: (reason for the fabric, short remark for the line)."""

    def __init__(self, reason, remark=None):
        super().__init__(reason)
        self.reason, self.remark = reason, remark or reason


class NotRead(Exception):
    pass


def _bracket(b):
    t = b.strip().lower()
    if re.fullmatch(rf"(?:spandex|spdx|spx|sp|ly|lycra)?\s*{NUM}\s*(?:d|dn|den|denier)\s*(?:sp\w*|ly|lycra|spandex)?", t):
        return "core", float(re.search(NUM, t).group())
    if re.fullmatch(rf"{NUM}(?:\s*[/:]\s*{NUM})+\s*%?", t):
        return "blend", t
    if re.fullmatch(rf"{NUM}\s*lea", t):
        return "lea", float(re.search(NUM, t).group())
    if t in ("nm", "ne"):
        return "system", t
    if re.fullmatch(r"\d+", t):
        return "bad", t
    return "words", t


def _ply_held(raw):
    m = PLY_WORDS.search(str(raw or ""))
    if m:
        raise Held(f"Ply written in words ('{m.group().strip()}'), held for review: '{raw}'", "Ply in words: held for review")


def _line(text, count, system, ply, types, fibre=None, core=None):
    value = count / ply if system in ("Ne", "Nm", "Lea") else count * ply      # 2/150D: two plies of 150 D = 300 D
    ne = engine.to_ne(value, SYSTEM_NAMES[system])
    return {"text": text, "yarn": None, "count": count, "system": system, "ply": ply, "ne": round(ne, 4), "types": types,
            "fibre": fibre, "share": None, "core_denier": core, "confidence": "read", "remark": None}


def read_yarn(part, content=None):
    """One yarn as written ('2/40C', 'CM40', '60 L', '30s (70D)', '150D Poly') -> a line. Raises Held or NotRead."""
    raw = str(part or "").strip()
    _ply_held(raw)
    raw = re.sub(rf"^\(\s*({NUM}\s*s?)\s*\)$", r"\1", raw, flags=re.I) or raw      # '(40)' is 40, as the PLM writes it
    t = raw.replace("’", "").replace("”", "").replace("\\", "/")
    t = re.sub(r"'\s*s\b", "s", t, flags=re.I)
    t = re.sub(r"[^\x00-\x7f]", " ", t).strip(" ,;:'\"*")
    if not t:
        raise NotRead(raw)
    low = t.lower()
    core, alias, hint, words_in = None, None, None, []
    for b in re.findall(r"\(([^)]*)\)", low):
        kind, v = _bracket(b)
        if kind == "core":
            core = v                    # D-9: a denier in brackets is the core, never the count
        elif kind == "lea":
            alias = v
        elif kind == "system":
            hint = v
        elif kind == "bad":
            raise NotRead(raw)
        elif kind == "words":
            words_in.append(v)
    keep = re.sub(r"\([^)]*\)", " ", t).strip()
    low = keep.lower()
    first = re.search(r"\d", low)
    if not first:
        raise NotRead(raw)
    pre, rest, rest_kept = low[:first.start()].strip(" /"), low[first.start():], keep[first.start():]
    pre_kept = keep[:first.start()].strip(" /")
    cm = re.match(rf"(?P<a>{NUM})\s*(?P<s1>s(?!l|p|d|n)\s*)?(?:(?P<sep>[/-])\s*(?P<b>{NUM})(?P<s2>\s*s(?!l|p|d|n))?)?"
                  rf"(?:\s*/\s*(?P<c>{NUM})(?!\s*(?:d|dn|den|f)\b))?", rest)
    a, sep, b, c = float(cm.group("a")), cm.group("sep"), cm.group("b"), cm.group("c")
    after, after_kept = rest[cm.end():], rest_kept[cm.end():]
    if c is not None:
        raise NotRead(raw)
    system = None
    sysm = (re.match(r"\s*/?\s*s?\s*/?\s*(nml|nm)(?=$|[^a-z]|sp|ly|lin|poly|pv|pw|nylon|lycra)", after)
            or re.match(r"\s*/?\s*(lea|ne|denier|den|dn|d|l)(?=$|[^a-z]|sp|ly|lin|poly|pv|pw|nylon|lycra)", after))
    if sysm:
        tok, after, after_kept = sysm.group(1), after[sysm.end():], after_kept[sysm.end():]
        if tok == "l":
            if not has_linen(content):
                raise Held(f"'L' after a count on a content with no linen: '{raw}'", "GP pending: 'L' on a content with no linen")
            system = "Lea"
        else:
            system = {"lea": "Lea", "nml": "Nm", "nm": "Nm", "ne": "Ne", "denier": "Denier", "den": "Denier", "dn": "Denier",
                      "d": "Denier"}[tok]
    # a second denier after '/' (N40D/30D, 50/40D, 30s/40D): the stretch core (D-9, D11), never the count
    if system == "Denier" and sep == "/" and b is not None and a > 4 and float(b) <= STRETCH_FLAG_MAX and not re.search(r"d", rest[:cm.start("b")]):
        core, system, b, sep = float(b), None, None, None
    if (cm.group("s1") or cm.group("s2")) and system in ("Denier", "Lea") and sysm.group(1) != "lea":
        raise Held(f"'s' (Ne) and '{sysm.group(1).upper()}' in one count, held for review: '{raw}'",
                   "Two count systems: held for review")         # an explicit 's' is Ne: a later D or L never turns it
    mm = re.search(rf"/\s*[a-z]*\s*({NUM})\s*(?:d|dn|den)(?=$|[^a-z]|sp|ly)", after)
    if mm and float(mm.group(1)) <= STRETCH_FLAG_MAX:          # '30s/40D', '40STB/40DSP': the core after '/'
        core = float(mm.group(1))
        after, after_kept = after[:mm.start()] + " " + after[mm.end():], after_kept[:mm.start()] + " " + after_kept[mm.end():]
    sw = re.search(rf"(?<![a-z])(?:spandex|spdx|spx|sp|lycra|ly)\s*({NUM})\s*(?:d|dn|den)(?![a-z])", after)
    if sw and core is None and float(sw.group(1)) <= STRETCH_FLAG_MAX:      # 'Nylon70DSpandex 40D': the spandex core
        core = float(sw.group(1))
        after, after_kept = after[:sw.start()] + " spandex " + after[sw.end():], after_kept[:sw.start()] + " Spandex " + after_kept[sw.end():]
    bl = re.search(rf"(?<![\d/.])({NUM}(?:\s*/\s*{NUM})+)(?![\d/.])", after)
    if bl and 98 <= sum(float(x) for x in re.findall(NUM, bl.group(1))) <= 102 and re.search(r"[a-z]", after[:bl.start()]):
        after, after_kept = after[:bl.start()] + " " + after[bl.end():], after_kept[:bl.start()] + " " + after_kept[bl.end():]  # 'P/V/LY 63/34/03': the blend
    fil = re.match(rf"\s*/\s*{NUM}\s*f(?![a-z])", after)        # 100D/144F: the filaments, not a count
    if fil:
        after, after_kept = after[fil.end():], after_kept[fil.end():]
    if hint and system is None:
        system = {"nm": "Nm", "ne": "Ne"}[hint]
    if system is None and (cm.group("s1") or cm.group("s2")):
        system = "Ne"
    if system is None and re.search(r"(?<![a-z])ne$", pre):
        system = "Ne"
    kept = re.findall(r"[A-Za-z]+", pre_kept + " " + after_kept)
    words = [w.lower() for w in kept]
    for w in words:
        if w in PENDING:
            raise Held(f"{PENDING[w]}: '{raw}'", "GP pending")
        if w == "ml" and has_linen(content):
            raise Held(f"GP pending: 'ML' on linen: '{raw}'", "GP pending")
        if w == "l" and not has_linen(content):
            raise Held(f"'L' in a count on a content with no linen: '{raw}'", "GP pending: 'L' on a content with no linen")
    if re.search(r"\d", after.split("+")[0]):
        raise NotRead(raw)              # a number left over that no rule reads
    ply, n = 1, a
    if b is not None:
        b = float(b)
        if (a <= 4 < b and a != int(a)) or (b <= 4 < a and b != int(b)):
            raise NotRead(raw)              # '1.5/40': a ply is a whole number
        if a <= 4 and b > 4:
            ply, n = int(a), b
        elif b <= 4 and a > 4:
            ply, n = int(b), a
        elif sep == "-":
            raise Held(f"Dash between two counts, held for review: '{raw}'", "Dash between two counts: held for review")
        elif system == "Denier" or (system is None and a >= 20 and b % 12 == 0 and a != b and not words):
            ply, n, system = 1, a, "Denier"       # 150/72, 100/144: denier over filaments
        else:
            raise NotRead(raw)
    types = [w for w in kept if w.lower() not in SYSTEM_WORDS or w.lower() in ("f",) and False]
    types += words_in
    if system is None:
        if has_wool(content) and ply > 1 and not (set(words) & NON_WOOL):
            raise Held(f"GP pending: Ne or Nm for '{raw}' on wool", "GP pending: Ne or Nm")
        system = "Ne"                   # D13: no system written is Ne
    if system == "Denier" and n < MIN_DENIER:
        raise NotRead(raw)
    elif system == "Ne" and n < 4 and ply == 1:
        raise NotRead(raw)
    line = _line(raw, n, system, ply, types, core=core)
    if system != "Denier" and not 2 <= line["ne"] <= 200:
        raise NotRead(raw)
    if alias is not None and abs(engine.to_ne(alias, "Lea") - line["ne"]) / line["ne"] > 0.05:
        raise NotRead(raw)
    line["fibre"] = _fibre_of(line, kept, words_in)
    return line


def _fibre_of(line, kept, words_in):
    if line["system"] == "Lea":
        return "Linen"
    named = [FIBRE_WORDS[w.lower()] for w in kept if w.lower() in FIBRE_WORDS]
    for w in words_in:                  # 'Acrylic/Viscose (60/40)': the words name the fibres
        named += [FIBRE_WORDS[x] for x in re.findall(r"[a-z]+", w) if x in FIBRE_WORDS]
    out = []
    for f in named:
        for x in f.split("/"):
            if x not in out:
                out.append(x)
    return "/".join(out) or None


def is_stretch(line):
    return line.get("core_denier") is not None or any(str(w).lower() in STRETCH_WORDS for w in line.get("types") or [])


def _core_part(part, content):
    """A '+<denier>' part: (denier, words) when it is written as a denier alone, else None."""
    t = part.strip().lower()
    m = re.fullmatch(rf"\(?\s*([a-z]*)\s*({NUM})\s*(?:d|dn|den|denier)(?![a-z])\s*([a-z ]*)\)?", t) or \
        re.fullmatch(rf"\(?\s*({NUM})\s*d([a-z]+)\)?", t)
    if not m:
        return None
    g = m.groups()
    if len(g) == 2:
        d, words = float(g[0]), ["d" + g[1]]
    else:
        d, words = float(g[1]), (g[0] + " " + g[2]).split()
    return d, words


# ------------------------------------------------------------------ one side
def _ratio_of(cov, lines):
    """Shares (adding to 100) for a side of len(lines) yarns from a coverage note, or None. R5's classes: an arrangement
    (End on End, Pick on Pick, 1x1, 1:1, an Excel time 0.042361 = 1:01 read 1:1 (D-16), 'a - 1 & b - 2', '- 2/1',
    '1 x 1 x 1'), a ratio ('(40/40/20)', '70/30'), or 'N% mel / grindle / <count>' naming one of two yarns."""
    if cov is None or (isinstance(cov, float) and cov != cov):
        return None
    k = len(lines)
    if isinstance(cov, (int, float)) and not isinstance(cov, bool):
        if 0 < float(cov) < 1:          # a ratio Excel stored as a time of day (D-16): 1:01 is 1:1
            mins = round(float(cov) * 1440)
            h, mn = divmod(mins, 60)
            cov = f"{h}:{mn % 60 or 1}" if mn else f"{h}:0"
            if (h, mn) == (1, 1):
                cov = "1:1"
        else:
            return None
    t = str(cov).strip()
    if not t:
        return None
    try:
        f = float(t)
        if 0 < f < 1:
            return _ratio_of(f, lines)
    except ValueError:
        pass
    low = t.lower()
    low = re.sub(r"^0?1:01(:00)?$", "1:1", low)
    yarn_words = {w.lower() for ln in lines for w in ln["types"]} | {str(ln["fibre"] or "").lower() for ln in lines}
    fibre_words = set(re.findall(r"cotton|linen|wool|viscose|polyester|tencel|nylon|modal|lyocell", low))
    if fibre_words and not fibre_words <= yarn_words:
        return None                     # 'Cotton linen 1:1' describes the fibres, not the ends
    m = re.search(rf"\(?({NUM}(?:\s*/\s*{NUM})+)\)?", low)
    if m and not re.search(r"mel|dyed|grindle|%|white", low):
        nums = [float(x) for x in re.findall(NUM, m.group(1))]
        if len(nums) == k and 98 <= sum(nums) <= 102:
            return nums
    m = re.search(r"(\d)\s*x\s*(\d)\s*x\s*(\d)", low)
    if m and k == 3:
        v = [float(x) for x in m.groups()]
        return [x * 100 / sum(v) for x in v]
    if k == 2 and re.search(r"end\s*on\s*end|pick\s*on\s*pick|\beoe\b|\bpop\b|(?<![\d.])0?1\s*[x:/]\s*0?1(?![\d.])", low):
        return [50.0, 50.0]
    m = re.search(r"-\s*(\d)\s*&.*-\s*(\d)", low)
    if m and k == 2:
        v = [float(x) for x in m.groups()]
        return [x * 100 / sum(v) for x in v]
    m = re.search(r"-\s*(\d)\s*/\s*(\d)\s*$", low) or \
        (re.search(r"(?<![\d/.])(\d)\s*/\s*(\d)(?![\d/.])", low) if re.search(r"\b(?:ends?|picks?)\b", low) else None)  # a bare '3/1' is a weave
    if m and k == 2 and "%" not in low:
        v = [float(x) for x in m.groups()]
        return [x * 100 / sum(v) for x in v]
    if k == 2:
        m = re.search(r"(\d+)\s*%\s*(?:[\d/]+\s*s?\s*)?(mel|melange|grindle|grd)", low) or re.search(r"(mel|melange|grindle|grd)\s*(\d+)\s*%", low)
        if m:
            g = m.groups()
            pct, what = (float(g[0]), g[1]) if g[0][0].isdigit() else (float(g[1]), g[0])
            want = ("mel", "melange", "mlg") if what.startswith("mel") else ("grindle", "grd", "gr")
            hit = [i for i, ln in enumerate(lines) if any(w.lower() in want for w in ln["types"])]
            if len(hit) == 1 and 0 < pct < 100:
                sh = [100 - pct, 100 - pct]
                sh[hit[0]] = pct
                return sh
        m = re.search(r"(\d+)\s*%\s*((?:\d\s*/\s*)?\d+)\s*s?\b", low)       # '20% 2/120s dark / 80% 60s white'
        if m and 0 < float(m.group(1)) < 100:
            want = re.sub(r"\s", "", m.group(2))
            hit = [i for i, ln in enumerate(lines) if re.sub(r"[^\d/]", "", ln["text"].lower().split("(")[0]).strip("/") == want]
            if len(hit) == 1:
                sh = [100 - float(m.group(1))] * 2
                sh[hit[0]] = float(m.group(1))
                return sh
    return None


def _fmt(shares):
    return "/".join(f"{x:g}" for x in shares)


def _side(text, content, cov, name):
    """One side's text -> {"lines", "held": reason or None, "remarks", "ask_ratio": bool}."""
    out = {"lines": [], "held": None, "remarks": [], "ask_ratio": False}
    text = "" if text is None or (isinstance(text, float) and text != text) else str(text).strip()
    t = text.strip("*").strip()
    try:
        _ply_held(t)
    except Held as e:
        out["held"] = e.reason
        return out
    if NO_COUNT.match(t) or not re.search(r"\d", t):
        out["held"] = f"No {name} count given" if not t or NO_COUNT.match(t) else f"Count not fully read: '{text}'"
        return out
    if NOT_COUNT.search(t):
        out["held"] = f"Not a count: '{text}'"
        return out
    ratio = None
    m = re.search(rf"\(\s*({NUM}(?:\s*[/:]\s*{NUM})+)\s*%?\s*\)\s*$", t)
    if m and "+" in t:
        ratio = [float(x) for x in re.findall(NUM, m.group(1))]
        t = t[:m.start()].strip()
    parts = t.split("+")
    if any(not p.strip() for p in parts):
        out["held"] = f"Count not fully read: '{text}'"
        return out
    stretch_content = has_stretch(content)
    for p in parts:
        core = _core_part(p, content) if out["lines"] else None
        if core is not None:
            d, words = core
            stretch_word = any(w in STRETCH_WORDS or w.startswith(("sp", "ly")) for w in words)
            if (stretch_content or content is None) and (d <= CORE_MAX or stretch_word):
                out["lines"][-1]["core_denier"] = d       # GP: '+40D' is one core-spun yarn (D12, D-9)
                continue
            why = "the content has no stretch fibre" if content is not None and not stretch_content else \
                f"over {CORE_MAX} D with no stretch word"
            out["remarks"].append(f"'+{p.strip()}' read as a yarn of its own ({why})")
        try:
            ln = read_yarn(p, content)
        except Held as e:
            out["held"] = e.reason
            for ln in out["lines"]:
                ln.update(confidence="held", remark=e.remark)
            out["lines"].append({**_line(p.strip(), 1, "Ne", 1, []), "ne": None, "count": None, "confidence": "held",
                                 "remark": e.remark})
            return out
        except NotRead:
            out["held"] = f"Count not fully read: '{text}'"
            for ln in out["lines"]:             # what read is kept for "Understood as", never costed
                ln.update(confidence="held", remark="Count not fully read")
            return out
        if core is not None:
            ln["remark"] = out["remarks"][-1]
        out["lines"].append(ln)
    lines = out["lines"]
    if len(lines) == 1:
        lines[0]["share"] = 1.0
        return out
    unit = "ends" if name == "warp" else "picks"
    from_cov = _ratio_of(cov, lines)
    if ratio is not None:
        if len(ratio) != len(lines) or not 98 <= sum(ratio) <= 102:
            out["held"] = f"The ratio ({_fmt(ratio)}) does not fit the {len(lines)} yarns of '{text}'"
            for ln in lines:
                ln.update(confidence="held", remark="Ask ratio")
            return out
        if from_cov is not None and any(abs(x - y) > 1 for x, y in zip(ratio, from_cov)):
            r = (f"{name.capitalize()} ratio {_fmt(ratio)} from the count used; the coverage note '{cov}' gives "
                 f"{_fmt([round(x, 1) for x in from_cov])} (Q10: the count's ratio wins)")
            out["remarks"].append(r)
            for ln in lines:
                ln["remark"] = r
        for ln, s in zip(lines, ratio):
            ln["share"] = round(s / sum(ratio), 4)
        return out
    if from_cov is not None:
        r = f"{name.capitalize()} shares of {unit} {_fmt([round(x, 1) for x in from_cov])} from the coverage note '{cov}'"
        out["remarks"].append(r)
        for ln, s in zip(lines, from_cov):
            ln.update(share=round(s / sum(from_cov), 4), remark=r)
        return out
    out["ask_ratio"] = True
    return out


# ------------------------------------------------------------------ the composition (GP's Q4) and the reverse check
def _frac(line, fibres):
    """{fibre: fraction} of one line's yarn, or None when the line does not say which fibres it holds."""
    f = line.get("fibre")
    if not f:
        return None
    names = f.split("/")
    if len(names) == 1:
        return {names[0]: 1.0}
    have = [x for x in names if x in fibres]
    if len(have) == len(names):         # a blended yarn: its fibres in the fabric's proportions between them
        tot = sum(fibres[x] for x in names)
        return {x: fibres[x] / tot for x in names}
    return None


def _fill_fibres(sides, fibres):
    """A line that names no fibre takes the content's only fibre, or the one fibre no other line names (said)."""
    if not fibres:
        return []
    said = []
    lines = [ln for s in sides.values() for ln in s]
    main = [f for f in fibres if f != "Elastane"]
    named = {x for ln in lines if ln.get("fibre") for x in ln["fibre"].split("/")}
    left = [f for f in main if f not in named]
    for ln in lines:
        if ln.get("fibre") or ln.get("confidence") == "held":
            continue
        if len(main) == 1:
            ln["fibre"] = main[0]
        elif len(left) == 1 and ln["system"] != "Denier":
            ln["fibre"] = left[0]
            said.append(f"'{ln['text']}' taken as {left[0]} (the one fibre of the content no other yarn names)")
    return said


def fibre_shares(weighed, fibres=None):
    """{fibre: % of the fabric's weight} from [(line, kg)], or None when a line does not say its fibres."""
    tot, out = 0.0, {}
    for ln, kg in weighed:
        fr = _frac(ln, fibres or {})
        if fr is None or kg is None:
            return None
        for f, x in fr.items():
            out[f] = out.get(f, 0.0) + kg * x
        tot += kg
    return {f: v * 100.0 / tot for f, v in out.items()} if tot else None


def reverse_check(weighed, content, points=MISMATCH_POINTS):
    """GP's reverse check (Q4): the fibres' weight shares the costing gives against the blend's stated %. weighed: [(line,
    kg a metre)] of both sides, once the weights are known (the several-yarn costing calls it). Returns {"shares", "blend",
    "remark"}: the remark (None when every fibre is within `points`) names both; None when the content or a line's fibre
    does not read."""
    fibres = {f: p for f, p in _fibres(content).items() if f != "Elastane"}
    if not fibres:
        return None
    shares = fibre_shares(weighed, fibres)
    if shares is None:
        return None
    tot = sum(fibres.values())
    blend = {f: p * 100.0 / tot for f, p in fibres.items()}
    worst = max(abs(shares.get(f, 0.0) - blend.get(f, 0.0)) for f in set(shares) | set(blend))
    words = lambda d: ", ".join(f"{f} {v:.0f}%" for f, v in sorted(d.items(), key=lambda x: -x[1]))       # noqa: E731
    remark = None if worst <= points else (f"The yarns' fibres by weight ({words(shares)}) differ from the blend ({words(blend)}) "
                                           f"by more than {points:g} points")
    return {"shares": shares, "blend": blend, "remark": remark}


def _solve(sides, open_sides, fibres, epi, ppi):
    """Q4: each open side's shares (two yarns each) from the composition, when exactly one answer fits (every fibre within
    MISMATCH_POINTS); {side: [s, 1 - s]} or None."""
    if not fibres or not epi or not ppi or any(len(sides[s]) != 2 for s in open_sides):
        return None
    main = {f: p for f, p in fibres.items() if f != "Elastane"}
    tot = sum(main.values())
    main = {f: p * 100.0 / tot for f, p in main.items()}
    for s in sides.values():
        if any(_frac(ln, main) is None for ln in s):
            return None
    dens = {"warp": float(epi), "weft": float(ppi)}
    grid = [x / 200 for x in range(1, 200)]
    combos = [[g] for g in grid] if len(open_sides) == 1 else [[g, h] for g in grid for h in grid]
    fits = []
    for combo in combos:
        share = dict(zip(open_sides, combo))
        weighed = []
        for side, s in sides.items():
            for i, ln in enumerate(s):
                sh = ln["share"] if side not in share else (share[side] if i == 0 else 1 - share[side])
                weighed.append((ln, dens[side] * sh / ln["ne"]))
        got = fibre_shares(weighed, main)
        if got is None:
            return None
        err = max(abs(got.get(f, 0.0) - main.get(f, 0.0)) for f in set(got) | set(main))
        if err <= MISMATCH_POINTS:
            fits.append((err, combo))
    if not fits:
        return None
    best = min(fits)[1]
    for k in range(len(open_sides)):         # one answer only: every fit within 5 points of the best
        if max(abs(c[k] - best[k]) for _, c in fits) > 0.05:
            return None
    return {s: [best[k], 1 - best[k]] for k, s in enumerate(open_sides)}


# ------------------------------------------------------------------ both sides
def _split_points(s):
    out = []
    for m in re.finditer(r"[xX*×]", s):
        i = m.start()
        a, b = s[:i], s[i + 1:]
        if not re.search(r"\d", a) or not re.search(r"\d", b):
            continue
        if s[i] in "xX":
            pw = (re.search(r"([a-zA-Z]+)$", a) or [None, ""])[1].lower() if re.search(r"([a-zA-Z]+)$", a) else ""
            nw = (re.match(r"([a-zA-Z]+)", b).group(1).lower() if re.match(r"([a-zA-Z]+)", b) else "")
            if (pw + "x").endswith(("spandex", "spdx", "spx", "spndx", "sdx", "fx")) and not b[:1].isdigit():
                continue
            if nw.startswith(("sdk", "ereez", "cel")):
                continue
        prio = 0 if s[i] in "*×" else (1 if s[i - 1:i] == " " or s[i + 1:i + 2] == " " else 2)
        out.append((prio, a, b))
    return out


def read_sides(warp, weft, content=None, coverage_warp=None, coverage_weft=None, *, epi=None, ppi=None, construction=None,
               one_count=False):
    """The warp and the weft, each as written (the PLM and mill sheets give them apart) -> read()'s answer."""
    res = {"warp": [], "weft": [], "held": [], "remarks": [], "knit": False}
    if KNIT.search(str(construction or "")):
        res["knit"] = True
        res["held"].append("Knit: woven only, not costed (a knit module comes later)")
        return res
    sides = {"warp": _side(warp, content, coverage_warp, "warp"), "weft": _side(weft, content, coverage_weft, "weft")}
    return _finish(res, sides, content, epi, ppi, one_count)


def _finish(res, sides, content, epi, ppi, one_count=False):
    for name, s in sides.items():
        res[name] = s["lines"]
        res["remarks"] += s["remarks"]
        if s["held"]:
            res["held"].append(s["held"] if s["held"].startswith(("Count not", "No ")) or name in s["held"] else s["held"])
    fibres = _fibres(content)
    if not res["held"]:
        res["remarks"] += _fill_fibres({k: v["lines"] for k, v in sides.items()}, fibres)
    open_sides = [k for k, v in sides.items() if v["ask_ratio"]]
    if open_sides and not res["held"]:
        got = _solve({k: v["lines"] for k, v in sides.items()}, open_sides, fibres, epi, ppi)
        for name in open_sides:
            lines = res[name]
            unit = "ends" if name == "warp" else "picks"
            if got:
                sh = [round(x, 4) for x in got[name]]
                r = (f"{name.capitalize()} shares of {unit} {_fmt([round(x * 100, 1) for x in sh])} worked out from the composition "
                     "(assumed; the only split that fits it)")
                res["remarks"].append(r)
                for ln, x in zip(lines, sh):
                    ln.update(share=x, confidence="assumed", remark=r)
            else:
                for ln in lines:
                    ln.update(confidence="held", remark="Ask ratio")
                text = " + ".join(ln["text"] for ln in lines)
                res["held"].append(f"Ask ratio: the {name} '{text}' gives no share of {unit} for each yarn")
    res["held"] = list(dict.fromkeys(res["held"]))
    res["remarks"] = list(dict.fromkeys(res["remarks"]))
    if one_count:
        r = "One count for both sides (assumed)"
        res["remarks"].insert(0, r)
        for ln in res["warp"] + res["weft"]:
            if ln["confidence"] == "read":
                ln["confidence"] = "assumed"
            ln["remark"] = "; ".join(x for x in (r, ln["remark"]) if x and x != r) if ln["remark"] else r
    return res


def read(text, content=None, coverage_warp=None, coverage_weft=None, *, epi=None, ppi=None, construction=None):
    """A whole count as written ('2/40C x 2/30C', '38mel+32C (65/35)X20 Acrylic/Viscose (60/40)', '60 L x 60 L') ->
    {"warp", "weft", "held", "remarks", "knit"} (the module's note)."""
    res = {"warp": [], "weft": [], "held": [], "remarks": [], "knit": False}
    if KNIT.search(str(construction or "")):
        res["knit"] = True
        res["held"].append("Knit: woven only, not costed (a knit module comes later)")
        return res
    s = "" if text is None or (isinstance(text, float) and text != text) else str(text).strip().rstrip("*").strip()
    if KNIT.search(s):
        res["knit"] = True
        res["held"].append("Knit: woven only, not costed (a knit module comes later)")
        return res
    if PLY_WORDS.search(s) and not re.search(r"\d", s):
        res["held"].append(f"Ply written in words ('{PLY_WORDS.search(s).group().strip()}'), held for review: '{s}'")
        return res
    if NO_COUNT.match(s) or not re.search(r"\d", s):
        res["held"].append("No count given")
        return res
    if NOT_COUNT.search(s):
        res["held"].append(f"Not a count: '{s}'")
        return res
    best = None
    for prio, a, b in _split_points(s):
        w, f = _side(a, content, coverage_warp, "warp"), _side(b, content, coverage_weft, "weft")
        bad = [x for x in (w, f) if x["held"]]
        failed = any(x["held"].startswith(("Count not", "No ")) for x in bad)
        score = (2 if failed else (1 if bad else 0), prio)
        if best is None or score < best[0]:
            best = (score, w, f)
    if best is not None and best[0][0] < 2:
        return _finish(res, {"warp": best[1], "weft": best[2]}, content, epi, ppi)
    dash = re.search(rf"(?<=[a-z\d])\s*-\s*(?=\d)", s, re.I)
    if best is None and dash:
        a, b = s[:dash.start()], s[dash.end():]
        try:
            ya = read_yarn(a, content)
            read_yarn(b, content)
            if not (ya["ply"] == 1 and ya["count"] <= 4):
                res["held"].append(f"Dash between two counts, held for review: '{s}'")
                return res
        except (Held, NotRead):
            pass
    if best is None:
        one = _side(s, content, coverage_warp, "warp")
        if not one["held"]:
            twin = _side(s, content, coverage_weft, "weft")
            if not twin["held"] or twin["ask_ratio"] == one["ask_ratio"]:
                return _finish(res, {"warp": one, "weft": twin}, content, epi, ppi, one_count=True)
        if one["held"] and not one["held"].startswith("Count not"):
            res["held"].append(one["held"])
            res["warp"] = one["lines"]
            return res
    if best is not None:
        return _finish(res, {"warp": best[1], "weft": best[2]}, content, epi, ppi)
    res["held"].append(f"Count not fully read: '{s}'")
    return res


def read_one(text, content=None, coverage=None, side="warp"):
    """One side alone (a yarn list's count, a warp mix's yarn): {"lines", "held": reason or None, "remarks", "ask_ratio"}."""
    return _side(text, content, coverage, side)


# ------------------------------------------------------------------ what a path does with the lines
def lead(lines):
    """A side's lead yarn: the largest share, the first on a tie (or the first when no share is known). It names the side's
    yarn (the 'Warp yarn' choice); each yarn is costed on its own share (masters.resolve, GP 15 Dec 2026)."""
    if not lines:
        return None
    return max(lines, key=lambda ln: (ln["share"] or 0, -lines.index(ln)))


def name(line):
    """'40s', '2/80s', '60 Lea', '2/48 Nm', '150D' (+ ' (40D core)'): a line as a buyer reads it."""
    if line.get("count") is None:
        return line.get("text") or ""
    c = f"{line['count']:g}"
    base = (f"{line['ply']}/{c}" if line["ply"] > 1 else c) + UNIT[line["system"]]
    if line["system"] == "Ne" and line["ply"] > 1:
        base = f"{line['ply']}/{c}s"
    return base + (f" ({line['core_denier']:g}D core)" if line.get("core_denier") else "")


def several_remark(side, lines):
    """The remark of a side read as several yarns: each costed on its own share (GP, 15 Dec 2026)."""
    if len(lines) < 2:
        return None
    parts = " + ".join(name(ln) + (f" {ln['share'] * 100:g}%" if ln.get("share") is not None else "") for ln in lines)
    return f"Several yarns: {parts}, each costed on its share"


def words(res):
    """{"warp": "40s (65%) + 2/80s (35%)", "weft": ...}: each side's lines as words (the "Understood as" of a line)."""
    out = {}
    for side in ("warp", "weft"):
        parts = []
        for ln in res.get(side) or []:
            w = name(ln)
            if ln.get("ne") is not None and ln["system"] != "Ne" or (ln.get("ply") or 1) > 1:
                w += f" = Ne {ln['ne']:.2f}" if ln.get("ne") is not None else ""
            extra = [x for x in (ln.get("types") or []) if str(x).lower() not in STRETCH_WORDS]
            if extra:
                w += " " + " ".join(extra)
            if ln.get("share") is not None and len(res.get(side) or []) > 1:
                w += f" ({ln['share'] * 100:.0f}%)"
            if ln.get("confidence") == "held":
                w += " (held)"
            parts.append(w)
        out[side] = " + ".join(parts) or None
    return out
