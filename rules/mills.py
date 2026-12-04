"""Mill identity: one mill written several ways is one mill."""
import re


MILL_WORDS = {"ltd", "limited", "mills", "mill", "pvt", "private", "co", "company", "the", "p"}
# a supplier written SAP's way, "1291088    MU KELLEY LOOMS": a vendor number of five digits or more, then any whitespace (one
# space or more, a tab, a no-break space), then the name (part P1, 4 Dec 2026; the cold reviews of PR 68). The one rule for
# the purchase side (purchases, brain), freight.split_supplier and mill_key: left out of the mill's key and of the name
# shown, exactly once. A name that merely starts with a shorter number ("786 Textiles", "555 Mills Ltd") keeps it, and so
# does one with punctuation after its digits ("1291088-MU KELLEY").
VENDOR_NO = re.compile(r"^\s*(\d{5,})\s+(?=\S)")


_mill_alias = {}        # a name cut short in the purchase-order data -> the full name it is the start of (set in costs())


def split_vendor(name):
    """A supplier as written -> (SAP's vendor number or "", the name without it): "1291088    MU KELLEY LOOMS" ->
    ("1291088", "MU KELLEY LOOMS"); "786 Textiles" -> ("", "786 Textiles"). Strips once: the name it gives back is
    never stripped again by plain_name (it is not in SAP's shape unless the mill's own name is)."""
    s = str(name or "")
    m = VENDOR_NO.match(s)
    return (m.group(1), s[m.end():].strip()) if m else ("", s.strip())


def plain_name(name):
    """A supplier as written, without SAP's vendor number in front: "1291088    MU KELLEY LOOMS" -> "MU KELLEY LOOMS"."""
    return split_vendor(name)[1]


def display_name(name):
    """The name a mill is shown by (screens and exports): no vendor number, no runs of spaces; a name written in capitals,
    as SAP writes it, in title case as the purchase side shows it ("Mu Kelley Looms")."""
    n = re.sub(r"\s+", " ", plain_name(name))
    return n.title() if n and n.upper() == n and any(ch.isalpha() for ch in n) else n


def _mill_base(name, strip=True):
    """The key's words. strip=False: as before part P1 (the vendor number kept in): rules/mill_rekey.py finds the keys
    stored that way."""
    words = re.sub(r"[^\w\u0900-\u0DFF ]+|_", " ", (plain_name(name) if strip else str(name or "")).lower()).split()      # Indian scripts keep their vowel signs
    cut_ = lambda w: len(w) >= 3 and ("limited".startswith(w) or "private".startswith(w))
    keep = [w for w in words if w not in MILL_WORDS and not cut_(w)]
    if len(keep) > 1 and keep[-1] in ("l", "li", "lt"):          # "MU Linen Co Luxury Cottons L": the name was cut off inside Ltd or Limited
        keep = keep[:-1]
    # Fashion and Fashions, Industrie (cut short) and Industries are one word
    return " ".join((w[:-1] if len(w) > 4 and w.endswith("s") else w) for w in (keep or words))


def mill_key(name, aliases=None):
    """One key for a mill however its name is written: "MU Arc", "MU Arc Ltd" and "MU ARC LIMITED" are one mill.
    Purchase-order names are cut at 24 characters ("MU Ridgeway Mills Limite", "MU Oak Industrial Enterpr"), so a cut-off
    Limited goes, and a cut-off name that is the start of exactly one fuller name is that mill. `aliases` (from
    mill_aliases) in place of the names Right cost last learned. A vendor number in front ("1291088    MU KELLEY LOOMS", as SAP
    writes a supplier) is no part of the key: the quote side's spelling and the purchase side's are one mill (part P1)."""
    k = _mill_base(name)
    return (_mill_alias if aliases is None else aliases).get(k, k)


def mill_aliases(names):
    """Names cut short at 23 or 24 characters that are the start of exactly one other mill's name: {cut key: full key}."""
    bases, out = {}, {}
    for n in names:
        if n:
            bases.setdefault(_mill_base(n), set()).add(str(n).strip())
    for k, raw in bases.items():
        if len(k) >= 10 and any(len(r) >= 23 for r in raw):
            longer = [k2 for k2 in bases if k2 != k and k2.startswith(k)]
            if len(longer) == 1:
                out[k] = longer[0]
    return out


def order_keys(mill, code, metres, sheet=None):
    """The keys that make two fabric-list quotes the same order typed twice (Right cost's duplicate_of and the negotiation
    pack's, one rule): the same mill's same code and metres (a revised sheet sent again), or the same mill's sheet row with
    every column the same but the fabric code. Never another mill's quote: an RFQ to two mills is two quotes (the cold review
    of PR 63, 4 Dec 2026). `mill`: the mill's key (mill_key); `sheet`: the mill sheet's columns, when it came from one."""
    import json
    keys = []
    if metres and code and code != "(no code)":
        keys.append(("code", mill, code, metres))
    if sheet is not None:
        keys.append(("sheet", mill, json.dumps({k: v for k, v in sheet.items() if k != "Fab Code"}, sort_keys=True, default=str)))
    return keys


def _learn_mill_names(names):
    """Names cut short at 23 or 24 characters that are the start of exactly one other mill's name."""
    learned = mill_aliases(names)
    _mill_alias.clear()
    _mill_alias.update(learned)
