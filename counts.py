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
     None, "confidence": "read" | "assumed" | "held", "remark": what was assumed or why it is held, or None, "link": the
     pop-up that changes an assumption ("count_breakup" | "count_ratio") or None}
It never guesses silently: what it assumes is said in the line's remark and in "remarks". A count it is unsure of is costed on
its best reading, "assumed" (GP, 16 Dec 2026: "Cost on best reading + remark"); only a line with no count read (no count, not a
count, a count not fully read, a knit), a reading two parts disagree on (a dash that could be denier over filaments, FFT on a
content with no linen) and GP's pending answer (a lone M on a content with no linen, GP_PENDING) are "held" (the fabric is not
costed, and says why).

GP's rules (dec15-research.md "Settled"): x, X, * and × separate warp from weft; '+' separates yarns; a ratio in brackets
after a '+' group is the share of ends or picks; no '+' means one yarn (a bracket is then the fibre blend); spandex written
'+40D' or '40 D' is one core-spun yarn; '2/40' is two-ply, resultant Ne 20; no system written is Ne (D13).
The proposed rules of dec15-findings.md R4 and GP's answers:
  - 'L' after a number is lea only on a linen or flax content (else read as Ne, assumed: "'L' on a content with no linen");
    'LY' stays Lycra; '/NE' is Ne;
  - a core-spun denier in brackets or after '/' is never the count (D-9); a '+<denier>' part is the core of the yarn before
    it only on a stretch content and only at 70 D or finer or with a stretch word; otherwise it is a yarn of its own, said
    (Q16);
  - Q2 one count (no separator) = the same yarn both sides, "One count for both sides (assumed)";
  - Q4 '+' with no ratio: the ratio from the coverage note, else from the composition when only one answer fits (needs EPI
    and PPI), else an equal split of the ends or picks, assumed, "Ask ratio" (GP, 16 Dec 2026); a bracket ratio that does
    not fit: its figures scaled to 100 when there is one a yarn, else an equal split, "Ask ratio"; reverse_check compares
    the fibres' weight shares with the blend afterwards;
  - Q5 a count on a wool content with no system: Nm (GP, 16 Dec 2026: Ne = Nm x 0.5905);
  - Q10 a count ratio and a coverage ratio that differ: the count's ratio wins, the remark names both;
  - Q12 (GP, 16 Dec 2026, "Number is the count, letters the grade"): on a linen or flax content FFT (fine flax tow), M (medium)
    and ML (medium-long) are linen grades: the number is the count, lea when no system is written ('36 FFT' = 36 Lea, assumed,
    "FFT is a linen grade (fine flax tow): costed on 36 Lea"); the grade stays in the line's types (grade(line)), so the grade's
    own yarn on Yarn prices is priced, else the plain lea yarn of the count, said (masters.grade_yarn, blends.resolve_sides);
    off linen a lone M stays held, "GP pending" (GP_PENDING["M"]), 'ML' stays melange as written, FFT is held for review;
  - Q14 a count only partly read fails: "Count not fully read: '<text>'" (no count read: not costed);
  - Q15 a dash between two full counts: costed on the first count, assumed (GP, 16 Dec 2026);
  - ply in words ('Dbl', 'TFO', 'D/F', '2 ply'): the count with the plies the word names (2 unless a number says), assumed;
  - 's' and a later D or L in one count: Ne (the 's'), assumed;
  - Q17 knits: skipped (woven only);
  - D-16 a 1:1 stored as an Excel time (0.042361, 1:01) reads 1:1.
"""
import re

import engine

RULE = "one count reader, GP 15 Dec 2026; unsure counts costed, GP 16 Dec 2026"        # in pilot.inputs_context: a change works every purchase costing out again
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
# ply written in words (a ply word, 'Dbl', 'TFO', 'D/F'): never read as a single yarn (the cold review, 15 Dec 2026); read as
# the count with the plies the word names, assumed (GP, 16 Dec 2026): '2 ply' / '3 ply' its number, every other word two
PLY_WORDS = re.compile(r"(?<![a-z])(?:ply|plied|dbl|double|doubled|tfo)(?![a-z])|(?<![a-z])d\s*/\s*f(?![a-z])", re.I)
PLY_NUMBER = re.compile(r"(?<![\d./])([2-6])\s*-?\s*(?=(?:ply|plied)(?![a-z]))", re.I)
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
# GP, 16 Dec 2026 (Q12, "Number is the count, letters the grade"): on a linen or flax content FFT, M and ML are linen grades, not
# counts; the number beside one is the count, lea when no system is written ('36 FFT' = 36 Lea); the grade stays in the line's
# types, so a yarn of that grade on Yarn prices is priced (masters.grade_yarn), else the plain lea yarn of the count, said
LINEN_GRADES = {"fft": "fine flax tow", "m": "medium", "ml": "medium-long"}
PENDING = {"m": "GP pending: a lone 'M' on a content with no linen is melange, modal or mercerised"}
# GP's pending answers (CLAUDE.md "GP pending answers"): a lone M on a content with no linen stays held until GP answers (Q12's
# answer covers linen only; Q5 answered: wool is Nm); every other unsure count is costed on its best reading (GP, 16 Dec 2026).
# The one switch for each:
GP_PENDING = {"M": True}         # a lone M on a content with no linen (golden-set row Q17); 'ML' there stays melange, as written
LINK_BREAKUP, LINK_RATIO = "count_breakup", "count_ratio"     # the pop-up that changes an assumption (masters.resolve's remarks)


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
    """A yarn the reader will not settle (GP's pending answers only, GP_PENDING): (reason for the fabric, short remark for
    the line)."""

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


def _ply_words(raw):
    """(the text without its ply words, the plies they name or None, the word as written). '40s Dbl' -> ('40s', 2, 'Dbl');
    '40 (3 ply)' -> ('40', 3, '3 ply')."""
    raw = str(raw or "")
    m = PLY_WORDS.search(raw)
    if not m:
        return raw, None, None
    n = PLY_NUMBER.search(raw[:m.end()])
    start = n.start() if n and n.end() == m.start() else m.start()
    plies = int(n.group(1)) if n and n.end() == m.start() else 2
    word = raw[start:m.end()].strip()
    rest = (raw[:start] + " " + raw[m.end():])
    rest = PLY_WORDS.sub(" ", rest)                     # a second ply word ('2 ply doubled') says the same
    rest = re.sub(r"\(\s*\)", " ", rest)
    rest = re.sub(r"\s+", " ", rest).strip(" -,;")
    return rest, plies, word


def _ply_no_number(raw):
    """The reason for a count written as a ply word with no number ('D/F'): no count read, not costed."""
    m = PLY_WORDS.search(str(raw or ""))
    if m and not re.search(r"\d", str(raw)):
        return f"Ply written in words ('{m.group().strip()}') with no count: '{raw}'"
    return None


def assume(line, remark, link=LINK_BREAKUP):
    """A line costed on its best reading (GP, 16 Dec 2026): "assumed", its remark says what was assumed, with the pop-up
    that changes it."""
    if line.get("confidence") != "held":
        line["confidence"] = "assumed"
    old = line.get("remark")
    line["remark"] = remark if not old or old == remark else f"{old}; {remark}"
    if line.get("link") is None or link == LINK_RATIO:
        line["link"] = link
    return line


def _line(text, count, system, ply, types, fibre=None, core=None):
    value = count / ply if system in ("Ne", "Nm", "Lea") else count * ply      # 2/150D: two plies of 150 D = 300 D
    ne = engine.to_ne(value, SYSTEM_NAMES[system])
    return {"text": text, "yarn": None, "count": count, "system": system, "ply": ply, "ne": round(ne, 4), "types": types,
            "fibre": fibre, "share": None, "core_denier": core, "confidence": "read", "remark": None, "link": None}


def read_yarn(part, content=None):
    """One yarn as written ('2/40C', 'CM40', '60 L', '30s (70D)', '150D Poly') -> a line. Raises Held (GP pending) or NotRead.
    What it assumes (GP, 16 Dec 2026) is the line's remark, "assumed"."""
    raw = str(part or "").strip()
    said = []                       # what was assumed, said in the line's remark
    raw_t, word_plies, ply_word = _ply_words(raw)
    if ply_word and not re.search(r"\d", raw_t):
        raise NotRead(raw)
    raw_t = re.sub(rf"^\(\s*({NUM}\s*s?)\s*\)$", r"\1", raw_t, flags=re.I) or raw_t      # '(40)' is 40, as the PLM writes it
    if not ply_word:
        raw = raw_t
    t = raw_t.replace("’", "").replace("”", "").replace("\\", "/")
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
            if has_linen(content):
                system = "Lea"
            else:                       # GP, 16 Dec 2026: the likeliest system, Ne (D13), said
                said.append("l")
        else:
            system = {"lea": "Lea", "nml": "Nm", "nm": "Nm", "ne": "Ne", "denier": "Denier", "den": "Denier", "dn": "Denier",
                      "d": "Denier"}[tok]
    # a second denier after '/' (N40D/30D, 50/40D, 30s/40D): the stretch core (D-9, D11), never the count
    if system == "Denier" and sep == "/" and b is not None and a > 4 and float(b) <= STRETCH_FLAG_MAX and not re.search(r"d", rest[:cm.start("b")]):
        core, system, b, sep = float(b), None, None, None
    if (cm.group("s1") or cm.group("s2")) and system in ("Denier", "Lea") and sysm.group(1) != "lea":
        said.append(f"Two count systems ('s' and '{sysm.group(1).upper()}')")
        system = None                   # an explicit 's' is Ne: a later D or L never turns it (assumed, GP 16 Dec 2026)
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
    grade = None
    for w, w_kept in zip(words, kept):
        if w in LINEN_GRADES and has_linen(content):
            grade = grade or w_kept.upper()         # Q12 (GP, 16 Dec 2026): a linen grade, never a count
            continue
        if w == "m" and GP_PENDING["M"]:
            raise Held(f"{PENDING[w]}: '{raw}'", "GP pending")
        if w == "fft":                  # a linen grade on a content with no linen: the two disagree, held as before
            raise Held(f"'FFT' (a linen grade, fine flax tow) on a content with no linen, held for review: '{raw}'",
                       "FFT on a content with no linen: held for review")
        if w == "l" and not has_linen(content) and "l" not in said:
            said.append("l")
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
        elif system == "Denier" or (system is None and a >= 20 and b % 12 == 0 and a != b and not words):
            if sep == "-":                  # '150-72' or '40-60': denier over filaments or two counts, no best reading (cold review,
                raise Held(f"Dash between two counts, held for review: '{raw}'", "Dash between two counts: held for review")    # 16 Dec)
            ply, n, system = 1, a, "Denier"       # 150/72, 100/144: denier over filaments
        elif sep == "-":
            ply, n = 1, a               # GP, 16 Dec 2026: the first count, said (a range or a choice, the first written)
            said.append("dash")
        else:
            raise NotRead(raw)
    types = [w for w in kept if w.lower() not in SYSTEM_WORDS or w.lower() in ("f",) and False]
    types += words_in
    if system is None and grade:
        system = "Lea"                  # Q12 (GP, 16 Dec 2026): the number beside a linen grade is the count in lea, said below
        said.append("grade")
    if system is None:
        if has_wool(content) and not (set(words) & NON_WOOL):
            system = "Nm"               # GP, 16 Dec 2026 (Q5): a wool count is Nm (Ne = Nm x 0.5905), every one with no system written
        else:
            system = "Ne"               # D13: no system written is Ne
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
    if grade and "Linen" not in str(line["fibre"] or "").split("/"):
        line["fibre"] = "/".join(x for x in ("Linen", line["fibre"]) if x)      # a linen grade is a linen yarn
    if ply_word:
        if line["ply"] == 1:
            line = dict(_line(raw, n, system, word_plies, types, core=core), fibre=line["fibre"])
            said.append(f"Ply in words ('{ply_word}') read as {name(line)}")
        else:
            said.append(f"Ply in words ('{ply_word}') beside {name(line)} as written: not counted twice")
    for s in said:
        if s == "l":
            assume(line, f"'L' on a content with no linen: '{raw}' read as {name(line)} (Ne); ask if it is lea")
        elif s == "dash":
            assume(line, f"Dash between two counts ('{raw}'): costed on the first, {name(line)}")
        elif s == "grade":
            assume(line, f"{grade} is a linen grade ({LINEN_GRADES[grade.lower()]}): costed on {name(line)}")
        elif s.startswith("Two count systems"):
            assume(line, f"{s}: '{raw}' read as {name(line)}, the 's' (Ne)")
        else:
            assume(line, s)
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


def _ask_ratio(out, lines, shares, remark):
    """A side costed on shares it was not given (GP, 16 Dec 2026): each line its share, "assumed", "Ask ratio" with the count
    ratio pop-up; said for the fabric (out: a side's or read()'s answer, its "remarks")."""
    out["remarks"].append(remark)
    for ln, x in zip(lines, shares):
        ln["share"] = round(x / sum(shares), 4)
        assume(ln, remark, LINK_RATIO)


def equal_split(lines):
    """Ask ratio's best reading (GP, 16 Dec 2026): an equal share of the ends or picks for each yarn, in %."""
    return [100.0 / len(lines)] * len(lines)


def _side(text, content, cov, name):
    """One side's text -> {"lines", "held": reason or None, "remarks", "ask_ratio": bool}."""
    out = {"lines": [], "held": None, "remarks": [], "ask_ratio": False}
    text = "" if text is None or (isinstance(text, float) and text != text) else str(text).strip()
    t = text.strip("*").strip()
    if _ply_no_number(t):
        out["held"] = _ply_no_number(t)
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
            ln["remark"] = "; ".join(x for x in (out["remarks"][-1], ln["remark"]) if x)
        if ln["confidence"] == "assumed":
            out["remarks"].append(ln["remark"])         # what the reader assumed, said for the fabric too (GP, 16 Dec 2026)
        out["lines"].append(ln)
    lines = out["lines"]
    if len(lines) == 1:
        lines[0]["share"] = 1.0
        return out
    unit = "ends" if name == "warp" else "picks"
    from_cov = _ratio_of(cov, lines)
    if ratio is not None:
        if len(ratio) != len(lines) or not 98 <= sum(ratio) <= 102:
            # GP, 16 Dec 2026: costed on the best reading, "Ask ratio": one figure a yarn scaled to 100, else an equal split
            fits = len(ratio) == len(lines) and sum(ratio) > 0
            got = [x * 100.0 / sum(ratio) for x in ratio] if fits else [100.0 / len(lines)] * len(lines)
            how = (f"the ratio ({_fmt(ratio)}) read as {_fmt([round(x, 1) for x in got])} of the {unit}" if fits else
                   f"the ratio ({_fmt(ratio)}) does not fit the {len(lines)} yarns: an equal split, {_fmt([round(x, 1) for x in got])} of the {unit}")
            _ask_ratio(out, lines, got, f"{name.capitalize()} '{text}': Ask ratio ({how}, assumed)")
            return out
        if from_cov is not None and any(abs(x - y) > 1 for x, y in zip(ratio, from_cov)):
            r = (f"{name.capitalize()} ratio {_fmt(ratio)} from the count used; the coverage note '{cov}' gives "
                 f"{_fmt([round(x, 1) for x in from_cov])} (Q10: the count's ratio wins)")
            out["remarks"].append(r)
            for ln in lines:
                ln["remark"] = "; ".join(x for x in (ln["remark"], r) if x)
        for ln, s in zip(lines, ratio):
            ln["share"] = round(s / sum(ratio), 4)
        return out
    if from_cov is not None:
        r = f"{name.capitalize()} shares of {unit} {_fmt([round(x, 1) for x in from_cov])} from the coverage note '{cov}'"
        out["remarks"].append(r)
        for ln, s in zip(lines, from_cov):
            ln.update(share=round(s / sum(from_cov), 4), remark="; ".join(x for x in (ln["remark"], r) if x))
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
    if open_sides:
        got = None if res["held"] else _solve({k: v["lines"] for k, v in sides.items()}, open_sides, fibres, epi, ppi)
        for name in open_sides:
            lines = res[name]
            unit = "ends" if name == "warp" else "picks"
            if got:
                sh = [round(x, 4) for x in got[name]]
                r = (f"{name.capitalize()} shares of {unit} {_fmt([round(x * 100, 1) for x in sh])} worked out from the composition "
                     "(assumed; the only split that fits it)")
                res["remarks"].append(r)
                for ln, x in zip(lines, sh):
                    ln["share"] = x
                    assume(ln, r, LINK_RATIO)
            else:                       # GP, 16 Dec 2026: an equal split, costed, "Ask ratio"
                text = " + ".join(ln["text"] for ln in lines)
                sh = equal_split(lines)
                _ask_ratio(res, lines, sh, f"{name.capitalize()} '{text}': Ask ratio (no share of {unit} given: an equal split, "
                                           f"{_fmt([round(x, 1) for x in sh])}, assumed)")
    res["held"] = list(dict.fromkeys(res["held"]))
    res["remarks"] = list(dict.fromkeys(res["remarks"]))
    if one_count:
        r = "One count for both sides (assumed)"
        res["remarks"].insert(0, r)
        for ln in res["warp"] + res["weft"]:
            if ln["confidence"] == "read":
                ln["confidence"] = "assumed"
            ln["remark"] = f"{r}; {ln['remark']}" if ln["remark"] and ln["remark"] != r else r
            ln["link"] = ln.get("link") or LINK_BREAKUP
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
    if _ply_no_number(s):
        res["held"].append(_ply_no_number(s))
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
        except (Held, NotRead):
            ya = None
        if ya is not None and not (ya["ply"] == 1 and ya["count"] <= 4):
            # GP, 16 Dec 2026: costed on the first count, both sides, said ("Dash between two counts")
            one, twin = _side(a, content, coverage_warp, "warp"), _side(a, content, coverage_weft, "weft")
            if not one["held"] and not twin["held"]:
                got = _finish(res, {"warp": one, "weft": twin}, content, epi, ppi, one_count=True)
                r = f"Dash between two counts ('{s}'): costed on the first, {' + '.join(name(ln) for ln in got['warp'])}"
                got["remarks"].insert(0, r)
                for ln in got["warp"] + got["weft"]:
                    assume(ln, r)
                return got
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


def grade(line):
    """The linen grade a line carries (Q12, GP 16 Dec 2026: 'FFT', 'M' or 'ML', as the reader keeps it in the line's types), or
    None: only on a linen line ('ML' on cotton stays melange)."""
    if "Linen" not in str((line or {}).get("fibre") or "").split("/"):
        return None
    return next((str(w).upper() for w in line.get("types") or [] if str(w).lower() in LINEN_GRADES), None)


def grade_in(text):
    """The linen grade word in a yarn's name ('Linen 36 Lea FFT' -> 'FFT'), or None."""
    m = re.search(r"(?<![a-z])(fft|ml|m)(?![a-z])", str(text or "").lower())
    return m.group(1).upper() if m else None


def grade_names(line):
    """(the names a yarn of a linen line's grade is found by, the names of the plain yarn of its count): '36 FFT' ->
    (['36 FFT', '36 Lea FFT', 'Linen 36 Lea FFT'], ['36 Lea', 'Linen 36 Lea']). ([], []) for a line with no grade."""
    g = grade(line)
    if g is None or line.get("count") is None:
        return [], []
    n = name(line)
    graded = [str(line.get("text") or "").strip(), f"{line['count']:g} {g}", f"{n} {g}", f"Linen {n} {g}"]
    return [x for x in dict.fromkeys(graded) if x], [n, f"Linen {n}"]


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
