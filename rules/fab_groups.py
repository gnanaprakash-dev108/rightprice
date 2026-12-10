"""Fab groups: the same construction in any colour, across mills (the mill is a breakdown inside a group).

A fabric code's group is decided by nine fields of its PLM specification, tidied and then matched exactly: content,
route, weave, warp count, weft count, EPI, PPI, finished width and finish. Widths are matched with a tolerance (GP, 27
Nov 2026: widths within half an inch are one group): codes alike in the other eight fields whose widths are within half
an inch of each other, directly or through other codes, are one group (57 in and 145 cm; 57.4 and 57.5 in); the group's
name gives the widths it runs from and to. It depends only on the widths held, never on the order the files came in.
A code whose specification is missing or incomplete is "not grouped":
nothing is guessed. Codes run F0001 onward in order of first appearance (stored as Fab-0001 ...: shown F0001 since 1 Dec
2026, data_purchases.shown_code; the old form is still read); a code is never changed and never handed out
again, even after an admin merges its group into another (the merged group keeps its code and its page says where it
went). When a code's specification is corrected or completed, or the way the fields are tidied changes, the code moves
at the next upload and both group pages say so; a group whose codes all changed together keeps its code under its new
name, and its page says it was renamed and why. Every code whose specification changed is costed again.

The group page: purchases, metres, mills, median price, usual range, should-cost, price over time by mill, and the
purchases priced well above the group. "Priced well above its group" is GP's decision of 27 Nov 2026: above the group's
usual range by the brief's own rule (costing.usual_range): the middle half of the group's past prices, kept between 5%
and 10% either side of the group's median. A range needs purchases on at least MIN_FOR_RANGE separate orders.
ZLOI order lines are left out of every figure and shown apart as outliers (GP, 27 Nov 2026)."""
import contextlib
import datetime as dt
import hashlib
import json
import os
import re
import statistics
import warnings

from rules import common, costing, dated
import data_dated
import data_purchases as dp
import grouping
import masters
import store

with warnings.catch_warnings():         # pilot.py turns warnings off for its own run; not for the app
    import pilot

# a usual range needs purchases on at least this many separate orders (order numbers, ZLOI left out); with fewer, the
# page says so (GP, 27 Nov 2026)
MIN_FOR_RANGE = 5
FIELDS = ("content", "route", "weave", "warp", "weft", "epi", "ppi", "width_in", "finish")
FIELD_WORDS = {"content": "content", "route": "dye method", "weave": "weave", "warp": "warp count", "weft": "weft count",
               "epi": "EPI", "ppi": "PPI", "width_in": "finished width", "finish": "finish"}
# fields that may differ between two groups an admin merges without a second warning
MERGE_FREELY = ("width_in", "finish")
WIDTH_TOLERANCE = 0.5               # inches: widths this close (directly or through other codes) are one group


# ------------------------------------------------------------------ the nine fields, tidied
def short_spec(spec):
    """A PLM row (as the Fab library holds it) with the short field names pilot.py uses, every value text."""
    return {k.replace("article_", "").replace("cust_", ""): ("" if v is None else str(v)) for k, v in spec.items()}


def spec_sha(spec):
    return None if not spec else hashlib.sha256(json.dumps(spec, sort_keys=True, default=str).encode("utf8")).hexdigest()


def tidy_content(text):
    """'98%Cotton2%Spandex' -> '98% Cotton 2% Elastane' (fibre spellings as grouping.py folds them); None if unreadable."""
    b = grouping.parse_blend(text)
    if not b or not 98 <= sum(b.values()) <= 102:
        return None
    return " ".join(f"{p:g}% {f}" for f, p in sorted(b.items(), key=lambda x: (-x[1], x[0])))


# words written before or after a count, each spelling made one; anything else is kept as written (in small letters)
COUNT_WORDS = {"ams": "Amsler", "amsler": "Amsler", "slub": "Slub", "slu": "Slub", "sl": "Slub",
               "spandex": "Spandex", "spx": "Spandex", "spdx": "Spandex", "lycra": "Spandex", "sp": "Spandex",
               "c": "combed", "cm": "combed", "cmd": "combed", "comb": "combed", "combed": "combed",
               "cc": "combed compact", "cpt": "compact", "cmpt": "compact", "compact": "compact"}
_WORDS = "|".join(sorted(COUNT_WORDS, key=len, reverse=True))
_ONE = re.compile(rf"(?:(?P<pre>{_WORDS}))?(?:ne)?(?P<num>1/\d+(?:\.\d+)?|\d+(?:\.\d+)?/[12]|2/\d+(?:\.\d+)?|\d+(?:\.\d+)?)"
                  rf"(?:s(?=$|{_WORDS}|nm$|lea$)|(?:/?s?/?ne)(?=$))?(?P<suf>{_WORDS}|nm|lea)?")


def _count_part(t):
    """One count (no '+'), tidied; None when it does not read as a count."""
    m = _ONE.fullmatch(t)
    if not m:
        return None
    num, pre, suf = m.group("num"), m.group("pre"), m.group("suf")
    if suf in ("nm", "lea"):                                          # a metric or a lea count stays as it is
        return None if pre else f"{num} {'Nm' if suf == 'nm' else 'lea'}"
    if num.startswith("1/"):
        base = f"{float(num[2:]):g}s"
    elif num.endswith("/1"):
        base = f"{float(num[:-2]):g}s"
    elif num.endswith("/2"):
        base = f"2/{float(num[:-2]):g}s"
    elif num.startswith("2/"):
        base = f"2/{float(num[2:]):g}s"
    else:
        base = f"{float(num):g}s"
    words = [COUNT_WORDS[w] for w in (pre, suf) if w]
    return " ".join([base] + words)


def tidy_count(text):
    """A count as the PLM writes it, tidied, so that spellings of one count are one:
    - spaces, case and stray punctuation go; a slash between two letters goes (2/50 P/V = 2/50 PV);
    - a single count: 40, 40s, 40S, 40/1, 1/40, Ne 40, 40NE -> '40s'; a two-ply count: 2/80, 80/2, 2/80s, 2/80 NE -> '2/80s';
    - words before or after it, each spelling made one: Ams/Amsler; Slub/Slu/Sl; Spandex/Spx/Spdx/Sp/Lycra; combed C/CM/CMD;
      combed compact CC; compact CPT/CMPT ('40sSpx' = '40 Spandex' = '40s Spandex'; '50/1C' = '50/1 CMD' = '50s combed');
    - a metric or lea count stays as it is: '36NM' = '36s NM' = '36 Nm'; '2/90/NM' = '2/90 Nm'; '60 LEA' = '60 lea';
    - counts joined by '+' are tidied one by one ('25/1+40D' = '25s/1 + 40D').
    Anything else is kept as written, in small letters without spaces. None when missing (blank, or a single figure under
    4, which the PLM uses as a filler)."""
    t = re.sub(r"\s+", "", str(text or "")).lower().replace("'s", "s").strip(",.;:")
    if t.startswith("(") and t.endswith(")"):
        t = t[1:-1]
    if not t:
        return None
    t = re.sub(r"(?<=[a-z])/(?=[a-z])", "", t)                      # P/V = PV
    t = re.sub(r"(?<=\d)s(?=/\d)", "", t)                            # 25s/1 = 25/1
    t = re.sub(r"(?<=\d)/(?=[a-z])", "", t)                           # 2/90/NM = 2/90 NM
    parts = t.split("+")
    if len(parts) == 1:
        one = _count_part(t)
        if one and re.fullmatch(r"[\d.]+s", one) and float(one[:-1]) < 4:
            return None
        return one or t
    tidied = [_count_part(p) or p for p in parts]
    return " + ".join(tidied)


def tidy_finish(text):
    """'F - Normal Soft' -> 'Normal Soft'; 'F - Peach + F - RFD' -> 'Peach + RFD'. None when blank. Finishes written
    differently ('Regular', 'Normal Soft', 'Soft Finish') stay apart unless an admin merges them."""
    t = re.sub(r"(^|\+)\s*F\s*[-–]\s*", r"\1", str(text or "").strip(), flags=re.I)
    t = re.sub(r"\s*\+\s*", " + ", re.sub(r"\s+", " ", t)).strip(" +")
    return t or None


def tidy_route(text):
    t = str(text or "").strip()
    if not t:
        return None
    return pilot.PLM_ROUTE.get(t.lower(), " ".join(w.capitalize() for w in t.split()))


def tidy_weave(text):
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    return None if not t or t.lower() in ("not applicable", "na", "n/a", "-") else t


def width_spans(widths):
    """{width: (from, to)}: the widths (in inches) of codes alike in the other eight fields, joined where two are within
    half an inch of each other (directly or through others). Depends only on the widths given, never on their order."""
    out, run = {}, []
    for w in sorted(set(widths)) + [None]:
        if run and (w is None or w - run[-1] > WIDTH_TOLERANCE + 1e-9):
            for x in run:
                out[x] = (run[0], run[-1])
            run = []
        if w is not None:
            run.append(w)
    return out


def _sig(f):
    return "|".join(str(f[k]).lower() if isinstance(f[k], str) else f"{f[k]:g}" for k in FIELDS)


def signature_of(spec):
    """(fields, signature, None) for a complete specification, or (None, None, why it is not grouped)."""
    if not spec:
        return None, None, "No PLM specification for this code"
    s = short_spec(spec)
    if s.get("productgroup_name", "") != "Woven":
        return None, None, f"Not a woven fabric ({s.get('productgroup_name') or 'blank'} in the PLM)"
    epi, ppi, width = pilot.plm_numbers(s)
    f = {"content": tidy_content(s.get("blend_name")), "route": tidy_route(s.get("dyemethod_name")),
         "weave": tidy_weave(s.get("weavetype_name")), "warp": tidy_count(s.get("warpcount")), "weft": tidy_count(s.get("weftcount")),
         "epi": round(epi, 1) if epi > 20 else None, "ppi": round(ppi, 1) if ppi > 20 else None,      # pilot.py: 20 or less is missing
         "width_in": round(width, 2) if 30 <= width <= 130 else None, "finish": tidy_finish(s.get("finish_name"))}
    missing = [FIELD_WORDS[k] for k in FIELDS if f[k] is None]
    if missing:
        return None, None, "PLM specification incomplete: " + ", ".join(missing) + " missing"
    return f, _sig(f), None             # the signature of a group of this one width; regroup() joins the widths within half an inch


def _rest(sig):
    """A signature without its width: codes alike in the other eight fields."""
    parts = sig.split("|")
    return "|".join(parts[:FIELDS.index("width_in")] + parts[FIELDS.index("width_in") + 1:])


def name_of(f):
    """The readable Fab group name: '100% Cotton · Yarn Dyed · Twill-2/1 · 40s x 40s · 136 x 90 · 57 in · Normal Soft'
    (a group of several widths: '57 to 57.48 in')."""
    to = f.get("width_to")
    width = f"{f['width_in']:g} to {to:g} in" if to is not None and to != f["width_in"] else f"{f['width_in']:g} in"
    return (f"{f['content']} · {f['route']} · {f['weave']} · {f['warp']} x {f['weft']} · {f['epi']:g} x {f['ppi']:g} · "
            f"{width} · {f['finish']}")


def _changed(a, b):
    """What changed between two sets of fields, in words: 'EPI 132 to 142; finished width 57.09 to 57.48 in'."""
    if not a or not b:
        return ""
    out = []
    for k in FIELDS:
        if str(a.get(k)).lower() != str(b.get(k)).lower():
            unit = " in" if k == "width_in" else ""
            show = lambda v: f"{v:g}" if isinstance(v, float) else str(v)
            out.append(f"{FIELD_WORDS[k]} {show(a.get(k))}{unit} to {show(b.get(k))}{unit}")
    if not out and (a.get("width_to") or a.get("width_in")) != (b.get("width_to") or b.get("width_in")):
        out.append(f"codes of other widths joined: it runs from {b['width_in']:g} to {(b.get('width_to') or b['width_in']):g} in")
    return "; ".join(out)


def _own(v):
    """A code's own fields (its own width, not the span of its group), or None when it is not grouped."""
    return {k: (v.get("own_width") if k == "width_in" else v["fields"][k]) for k in FIELDS} if v.get("fields") else None


def _widths_moved(f, v, now, new_codes):
    """Why a code whose specification did not change moved, when only the widths it is grouped with changed: a new code
    joined them (its widths now meet another group's), or codes of other widths joined or left. None otherwise."""
    if not f["signature"] or not v["sig"] or _rest(f["signature"]) != _rest(v["sig"]):
        return None
    lo, hi = v["fields"]["width_in"], v["fields"].get("width_to") or v["fields"]["width_in"]
    joined = sorted((x["own_width"], code) for code, x in now.items() if code in new_codes and x["sig"] == v["sig"])
    if joined:
        return (f"a new code joined the widths ({', '.join(f'{code} at {w:g} in' for w, code in joined[:3])}"
                f"{f' and {len(joined) - 3} more' if len(joined) > 3 else ''}): its group now runs {lo:g} to {hi:g} in")
    return f"codes of other widths joined or left: its group now runs {lo:g} to {hi:g} in"


def signatures(specs, codes):
    """What regroup() needs of each code the PLM list has, worked out before its transaction (so the store is held only
    for the writing): {code: {spec, sha, fields, sig, why}}."""
    out = {}
    for code in codes:
        if code in specs:
            spec = specs[code]
            fields, sig, why = signature_of(spec)
            out[code] = {"spec": spec, "sha": spec_sha(spec), "fields": fields, "sig": sig, "why": why}
    return out


REGROUP_CHUNK = 1000     # fabrics written per transaction
REGROUP_TRIES = 3        # tries at working it out with the store free before it is done in one transaction


def regroup(tx, specs, first_seen, new_codes, at, upload_id, ready=None):
    """Every fabric's Fab group worked out again from its specification (the PLM list's, else the one kept): new codes
    are placed, and a code whose specification was corrected or completed, or whose fields are tidied another way now,
    moves; each move is recorded. Widths within half an inch (directly or through others) are one group (width_spans).
    A group whose signature is no longer anyone's keeps its code under the new signature of most of its codes, and a
    group whose name changes says so (fab_group_change). New groups get the next codes in order of first appearance
    (first_seen: code -> sort key). `ready`: signatures() worked out beforehand. tx(write=None): a transaction of the
    caller's (the upload job's).
    It is worked out with the store free and written in short transactions, the groups first and then the fabrics
    REGROUP_CHUNK at a time, each checking that what it was worked out on is still so (in one transaction over every
    fabric it held the store, and every page, for seconds; on a slow machine for longer than a page waits: the CI run of
    4e1f6f0). What another writer changed meanwhile (an upload read in another server process) is worked out again from
    what is held then; after REGROUP_TRIES such tries, in one transaction. Alone, the outcome is the one transaction's:
    the same groups, codes, fabrics and records, in the same order.
    Returns {groups_new, moves, respecified (fabric ids whose specification changed: costed again), renamed}."""
    ready = ready or {}
    out = {"groups_new": 0, "moves": [], "respecified": [], "renamed": []}
    for _ in range(REGROUP_TRIES):
        with tx() as c:
            held = _regroup_reads(c, specs)
        if _regroup_from(tx, held, specs, first_seen, new_codes, at, upload_id, ready, out):
            return out
    with tx(dp.KIND) as c:              # another writer kept changing it: once more, in one transaction
        _regroup_from(lambda write=None: contextlib.nullcontext(c), _regroup_reads(c, specs), specs, first_seen, new_codes, at, upload_id,
                      ready, out)
    return out


def _regroup_reads(c, specs):
    """What regroup() works out from: (every fabric (fabric_index), the specifications kept of those the PLM list has not,
    every group, the highest group number)."""
    index = dp.fabric_index(c)
    stored = dp.specs_of(c, [f["id"] for code, f in index.items() if code not in specs and f["spec_sha"]])
    return index, stored, dp.groups(c), dp.last_group_number(c)


def _regroup_from(tx, held, specs, first_seen, new_codes, at, upload_id, ready, out):
    """regroup() worked out from what was held (_regroup_reads) and written; False (the rest not written) where what it was
    worked out on changed before it was written."""
    index, stored, groups, n = held
    now = {}
    for code, f in index.items():
        if code in specs and code in ready:
            now[code] = dict(ready[code])
            continue
        spec = specs.get(code) if code in specs else stored.get(f["id"])
        fields, sig, why = signature_of(spec)
        now[code] = {"spec": spec, "sha": spec_sha(spec), "fields": fields, "sig": sig, "why": why}
    # the width tolerance: each code's signature is its group's (the widths it is joined with, from the lowest)
    widths = {}
    for v in now.values():
        if v["sig"]:
            widths.setdefault(_rest(v["sig"]), []).append(v["fields"]["width_in"])
    spans = {rest: width_spans(ws) for rest, ws in widths.items()}
    for v in now.values():
        if v["sig"]:
            lo, hi = spans[_rest(v["sig"])][v["fields"]["width_in"]]
            v["own_width"] = v["fields"]["width_in"]
            v["fields"] = dict(v["fields"], width_in=lo, width_to=hi)
            v["sig"] = _sig(v["fields"])
    # what changed in the specification of a code held before (its old fields, for the record)
    changed_ids = [f["id"] for code, f in index.items() if f["spec_sha"] and now[code]["sha"] != f["spec_sha"]]
    before = {}
    if changed_ids:
        with tx() as c:
            before = dp.specs_of(c, changed_ids)
    by_sig = {g["signature"]: i for i, g in groups.items()}
    used = {v["sig"] for v in now.values() if v["sig"]}
    target, fields_of, resign = {}, {}, {}
    holders, first_of = {}, {}
    for code, v in now.items():
        if v["sig"]:
            fields_of.setdefault(v["sig"], v["fields"])
            holders.setdefault(v["sig"], []).append(index[code]["fab_group_id"])
            first_of[v["sig"]] = min(first_of.get(v["sig"], ("9999",)), first_seen.get(code, ("9999",)))
    for sig in sorted(holders):
        if sig in by_sig:
            target[sig] = by_sig[sig]
            continue
        # a group whose own signature nobody has now, holding most of these codes, keeps its code under this signature
        counts = {}
        for g in holders[sig]:
            if g is not None and groups[g]["signature"] not in used and g not in resign:
                counts[g] = counts.get(g, 0) + 1
        if counts:
            g = sorted(counts, key=lambda x: (-counts[x], x))[0]
            resign[g] = sig
            target[sig] = g
    renamed, resigned = [], []
    for g, sig in resign.items():
        renamed.append((g, groups[g]["name"], name_of(fields_of[sig]), "its codes' PLM specification changed: " + (_changed(
            {k: groups[g][k] for k in FIELDS} | {"width_to": groups[g].get("width_to")}, fields_of[sig]) or "how its fields are tidied")))
        resigned.append((g, name_of(fields_of[sig]), fields_of[sig], sig))
    for sig, g in target.items():        # a group kept under its signature whose name changes (codes of other widths joined)
        if g not in resign and groups[g]["name"] != name_of(fields_of[sig]):
            renamed.append((g, groups[g]["name"], name_of(fields_of[sig]), _changed({k: groups[g][k] for k in FIELDS} | {"width_to": groups[g].get("width_to")},
                                                                                     fields_of[sig]) or "its name is written another way now"))
            resigned.append((g, name_of(fields_of[sig]), fields_of[sig], sig))
    fresh = sorted((sig for sig in holders if sig not in target), key=lambda s: (first_of[s], s))
    rows = []
    for sig in fresh:
        n += 1
        rows.append((f"Fab-{n:04d}", name_of(fields_of[sig]), fields_of[sig], sig))
    # the groups: written once nothing they were worked out from has changed
    with tx(dp.KIND) as c:
        if dp.fabric_index(c) != index or dp.groups(c) != groups or dp.last_group_number(c) != held[3]:
            return False
        for g, name, fields, sig in resigned:
            dp.resign_group(c, g, name, fields, sig)
        dp.add_group_changes(c, renamed, at, upload_id)
        target.update(dp.add_groups(c, rows, at, upload_id))
    out["groups_new"] += len(rows)
    out["renamed"] += renamed
    changes, moves, respecified = [], [], []
    for code, v in now.items():
        f = index[code]
        to = target.get(v["sig"]) if v["sig"] else None
        change = {}
        if to != f["fab_group_id"]:
            change.update(fab_group_id=to)
            if code not in new_codes:
                spec_changed = v["sha"] != f["spec_sha"]
                if to is None:
                    why = f"its PLM specification changed: {v['why']}"
                elif spec_changed and f["fab_group_id"] is None:
                    why = "its PLM specification is now complete"
                elif spec_changed:                   # what changed, as for a code that stays in its group
                    what = _changed(signature_of(before.get(f["id"]))[0], _own(v))
                    widths = None if what else _widths_moved(f, v, now, new_codes)
                    why = ("its PLM specification changed" + (f": {what}" if what else " (not in its Fab group's fields)") + "; costed again"
                           + (f"; {widths}" if widths else ""))
                else:
                    why = _widths_moved(f, v, now, new_codes) or "the way its fields are tidied changed"
                moves.append((f["id"], f["fab_group_id"], to, why))
        if v["sig"] != f["signature"]:
            change["signature"] = v["sig"]
        if (v["why"] or None) != f["not_grouped"]:
            change["not_grouped"] = v["why"]
        if v["sha"] != f["spec_sha"]:
            change.update(spec=v["spec"], spec_sha=v["sha"])
            if f["spec_sha"]:
                respecified.append(f["id"])
                if to == f["fab_group_id"]:          # it stays in its group: the change is recorded beside it all the same
                    what = _changed(signature_of(before.get(f["id"]))[0], _own(v))
                    moves.append((f["id"], f["fab_group_id"], to, "its PLM specification changed" + (f": {what}" if what else
                                                                                                    " (not in its Fab group's fields)") + "; costed again"))
        if change:
            changes.append(dict(change, id=f["id"]))
    # the fabrics, a chunk at a time (each fabric's move, if any, with it), each where it is still as it was read
    code_of = {f["id"]: code for code, f in index.items()}
    for i in range(0, len(changes), REGROUP_CHUNK):
        part = changes[i:i + REGROUP_CHUNK]
        ids = {x["id"] for x in part}
        with tx(dp.KIND) as c:
            if dp.fabric_index(c, ids=ids) != {code_of[x]: index[code_of[x]] for x in ids}:
                return False
            dp.set_fabrics(c, part, at)
            dp.add_regroups(c, [m for m in moves if m[0] in ids], at, upload_id)
        out["moves"] += [m for m in moves if m[0] in ids]
        out["respecified"] += [x for x in respecified if x in ids]
    return True


# ------------------------------------------------------------------ reading the groups
def need_db():
    """The store (the database: the only one since 1 Dec 2026)."""
    return store.get()


def norm(code):
    """A group code as typed or linked (F0001, Fab-0001, f1) in the form shown (F0001); other text as it is."""
    stored = dp.stored_code(code)
    return dp.shown_code(stored) if stored else str(code or "").strip()


def final(groups, gid):
    """The group a group now counts as: itself, or the one it was merged into (and so on)."""
    seen = set()
    while gid is not None and groups[gid]["merged_into"] is not None and gid not in seen:
        seen.add(gid)
        gid = groups[gid]["merged_into"]
    return gid


_memo = {}


def _kept(name, key, make):
    hit = _memo.get(name)
    if hit is None or hit[0] != key:
        _memo[name] = (key, make())
    return _memo[name][1]


def version():
    """Where the purchase history is at (it moves with every change)."""
    return store.get().version(dp.KIND)


def by_code():
    """For Right cost's Fab group column: {fabric code: {"code", "name"}} (the group it counts in now), or
    {"code": None, "why": ...} for a fabric not grouped."""
    st = store.get()
    key = st.version(dp.KIND)

    def make():
        with st.tx() as c:
            groups, fabs = dp.groups(c), dp.fabric_groups(c)
        out = {}
        for code, (gid, why) in fabs.items():
            g = groups.get(final(groups, gid)) if gid is not None else None
            out[code] = {"code": g["code"], "name": g["name"]} if g else {"code": None, "why": why or "Not grouped"}
        return out
    return _kept("by_code", key, make)


def prices_in_period():
    """For Right cost's trust flag: {Fab group code: {"purchases", "orders", "low", "median", "high"}} over the purchases of
    "what we usually pay" (period(): the last 12 months, ending today), ZLOI left out, merged groups counted in the group
    they went into."""
    st = store.get()
    usual = period()

    def make():
        with st.tx() as c:
            groups, recent = dp.groups(c), dp.prices_by_group_dated(c, usual["from"], usual["to"])
        per = {}
        for gid, lines in recent.items():
            per.setdefault(final(groups, gid), []).extend(lines)
        out = {}
        for gid, lines in per.items():
            ps = sorted(float(p) for p, _ in lines)
            out[groups[gid]["code"]] = {"purchases": len(ps), "orders": len({po for _, po in lines}), "low": round(ps[0], 2),
                                        "median": round(statistics.median(ps), 2), "high": round(ps[-1], 2)}
        return out
    return _kept("prices_in_period", (st.version(dp.KIND), usual["from"], usual["to"]), make)


def price_range(lines):
    """The group's median price and usual range, by the brief's own rule (costing.usual_range) set round the median.
    lines: (price, order number), ZLOI left out. No range with purchases on fewer than MIN_FOR_RANGE separate orders."""
    prices = sorted(float(p) for p, _ in lines)
    orders = len({po for _, po in lines})
    if not prices:
        return {"median": None, "enough": False, "n": 0, "orders": 0}
    med = statistics.median(prices)
    out = {"median": round(med, 2), "n": len(prices), "orders": orders, "low": round(prices[0], 2), "high": round(prices[-1], 2),
           "enough": orders >= MIN_FOR_RANGE}
    if out["enough"]:
        q = statistics.quantiles(prices, n=4, method="inclusive")         # pandas' own quantile (linear), as panel 1 uses
        p25, p75 = (q[0] / med - 1) * 100, (q[2] / med - 1) * 100
        lo, hi = costing.usual_range(p25, p75)
        out.update(p25=p25, p75=p75, lo=lo, hi=hi, lower=round(med * (1 + lo / 100), 2), upper=round(med * (1 + hi / 100), 2),
                   q25=round(q[0], 2), q75=round(q[2], 2))
    return out


# ------------------------------------------------------------------ the cheapest regular mill (UI review, 30 Nov 2026)
# The usual range (GP's rule) is set round the group's median, so a mill selling most of the metres at the dearest price
# reads as "normal". Beside it, an extra view: the cheapest mill that sells the cloth regularly (purchases on at least
# BENCH_ORDERS separate orders in the period) as a benchmark, each mill's median against it, and what buying the other
# mills' metres at its median would have saved: an upper bound, as it ignores capacity, colour, timing and order size.
BENCH_ORDERS = 3
BENCH_CAVEAT = ("An upper bound: it takes every other mill's metres at the cheapest regular mill's median, and ignores whether "
                "that mill had the capacity, the colours, the delivery dates and the order sizes. It is a question to ask, not money lost.")


def benchmark(mills_, by_mill):
    """The cheapest regular mill of a group in the period and what the others' purchases cost above its median. Sets each
    mill's "vs_cheapest" (its median against the benchmark's, %) and "saving" (Rs, its lines above the benchmark's median,
    times their metres). None when no mill has purchases on BENCH_ORDERS separate orders; then it says why."""
    for x in mills_:
        x["vs_cheapest"], x["saving"], x["regular"] = None, None, bool(x["lines"]) and x["orders"] >= BENCH_ORDERS
    regular = [x for x in mills_ if x["regular"] and x["median"] is not None]
    bought = [x for x in mills_ if x["lines"]]
    if not regular:
        return {"mill": None, "min_orders": BENCH_ORDERS, "caveat": BENCH_CAVEAT,
                "why": f"no mill has purchases on {BENCH_ORDERS} or more separate orders in the period, so none is a regular benchmark"}
    b = min(regular, key=lambda x: (x["median"], -x["metres"], x["name"]))
    total = 0.0
    for x in bought:
        x["vs_cheapest"] = (x["median"] / b["median"] - 1) * 100
        if x is b:
            x["saving"] = 0.0
            continue
        x["saving"] = round(sum(max(0.0, round(float(r["price"]), 2) - b["median"]) * float(r["qty_m"]) for r in by_mill.get(x["key"], [])), 0)
        total += x["saving"]
    return {"mill": b["name"], "key": b["key"], "median": b["median"], "should": b.get("should"), "orders": b["orders"], "metres": b["metres"],
            "min_orders": BENCH_ORDERS, "saving": round(total, 0), "others": len(bought) - 1, "caveat": BENCH_CAVEAT,
            "why": None if len(bought) > 1 else "only one mill was bought from in the period: there is no other mill to set against it"}


# ------------------------------------------------------------------ the usual range over time (GP's decision, 28 Nov 2026)
# "What we usually pay" (a Fab group's or a fabric type's usual range, its median, "priced above its group / its range")
# rests by default on the purchases of the last 12 months, ending today. The Fab group page and the price popup have a time
# slider to choose another period (a view only: every verdict elsewhere stays on the default); older purchases always stay
# on the price-over-time chart.
TODAY_ENV = "RIGHTPRICE_TODAY"      # a fixed "today" (YYYY-MM-DD), for the checks only, so their figures do not move with the date
IST = dt.timedelta(hours=5, minutes=30)


def today():
    """Today, as a day in India (document dates are days in India)."""
    fixed = os.environ.get(TODAY_ENV, "").strip()
    if fixed:
        return dt.date.fromisoformat(fixed)
    return (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) + IST).date()


def _year_before(d):
    try:
        return d.replace(year=d.year - 1)
    except ValueError:              # 29 February: 28 February of the year before
        return d.replace(year=d.year - 1, day=28)


def default_period(day=None):
    """The last 12 months, ending today: (from, to), ISO days, both included (29 Nov 2025 to 28 Nov 2026)."""
    d = day or today()
    return (_year_before(d) + dt.timedelta(days=1)).isoformat(), d.isoformat()


def _words(day):
    d = dt.date.fromisoformat(day)
    return f"{d.day} {d:%b %Y}"


def period(frm=None, to=None):
    """The period "what we usually pay" rests on: {from, to, default, label}. None for both: the default (the last 12
    months, ending today). A month (2026-03) is read as its first day (from) or its last (to)."""
    dfrom, dto = default_period()

    def read(v, end):
        v = str(v or "").strip()
        if not v:
            return None
        try:
            if re.fullmatch(r"\d{4}-\d{2}", v):
                d = dt.date.fromisoformat(v + "-01")
                if end:
                    d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
                return d.isoformat()
            return dt.date.fromisoformat(v[:10]).isoformat()
        except ValueError:
            raise common.Refused(400, f"{v} is not a date: give the period as YYYY-MM-DD or YYYY-MM.")
    f, t = read(frm, False) or (dfrom if not to else "0001-01-01"), read(to, True) or dto
    if f > t:
        raise common.Refused(400, f"The period runs from {f} to {t}: its start is after its end.")
    default = (f, t) == (dfrom, dto)
    label = ("the last 12 months" if default else "the period chosen") + f" ({_words(f) if f > '0001-01-01' else 'the first purchase'} to {_words(t)})"
    return {"from": f, "to": t, "default": default, "label": label}


def months_held(first, last):
    """The months the slider runs over: from the history's first month to its last, or to this month if later."""
    if not first:
        return []
    end = max(last or first, today().isoformat())[:7]
    out, y, m = [], int(first[:4]), int(first[5:7])
    while f"{y:04d}-{m:02d}" <= end:
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def in_period(day, p):
    return day is not None and p["from"] <= day <= p["to"]


def _should(fabric, m, om=None, table=None):
    """A fabric's should-cost (Rs/m) as Right cost costs a purchase order: on the yarn rates of its order month (om, from
    dated.month_of; today's where none is dated) and today's other rates. (should-cost or None, why, which rates)."""
    total, why, on, _ = _should_by_card(fabric, m, om, table, {None: 1.0})
    return (None if total is None else round(total, 2)), why, on


def _should_by_card(fabric, m, om, table, groups):
    """IA v3 F5 (GP's answer 26): a fabric's should-cost with each mill's lines on that mill's card (Standard rates for a mill
    without one), weighed by their metres as the brain weighs them (rules/brain.py by_card, by_mill). groups: {card key or
    None: metres}. (should-cost unrounded or None, why, which rates, [each card's {card, metres, should}])."""
    from rules import mill_cards
    if not fabric.get("choices"):
        return None, "; ".join(fabric.get("problems") or ["not costed"]), None, []
    parts, on = [], None
    for ck, met in sorted(groups.items(), key=lambda kv: (-kv[1], kv[0] or "")):
        mm = mill_cards.masters_for_key(ck, m)
        try:
            res = masters.cost(dict(fabric["choices"]), mm, on=om["month"] if om else None, dated=table)
        except Exception as e:          # a choice no longer on today's lists
            return None, f"not costed on today's rates: {e}", None, []
        ro = res.get("rates_of") or {}
        on = on or (f"on the dated yarn rates of {ro['label']}" if ro.get("dated") else "on today's rates")
        parts.append((mill_cards.label_of_masters(mm), met, res["total_per_m"]))
    tot = sum(p[1] for p in parts)
    total = parts[0][2] if len(parts) == 1 or not tot else sum(p[1] * p[2] for p in parts) / tot
    return total, None, on, [{"card": c, "metres": round(met, 2), "should": round(s, 2)} for c, met, s in parts]


def should_by_mill(fabric, m, om, table, lines, have=None):
    """(should-cost, why, which rates, each card's line) of one fabric from its lines of the period ({"mill"|"supplier",
    "qty_m"}): its mills' lines each on their card (GP's answer 26). `have`: the cards, read once by a caller of many."""
    from rules import mill_cards
    have = mill_cards.cards() if have is None else have
    groups = {}
    if have:                # no card: one group on Standard, no mill looked up
        for r in lines:
            k = mill_cards.card_key(r.get("supplier") or r.get("mill"), have)
            groups[k] = groups.get(k, 0.0) + float(r["qty_m"])
    total, why, on, parts = _should_by_card(fabric, m, om, table, groups or {None: 1.0})
    return (None if total is None else round(total, 2)), why, on, parts


def route_note(fabric):
    """Why this fabric is costed with printing although its PLM route is Piece Dyed or Yarn Dyed (GP, 30 Nov 2026: a print
    pattern is costed as Printed, or as Yarn Dyed with a print), or None."""
    import pilot
    if not fabric.get("choices") or not fabric.get("spec"):
        return None
    return pilot.route_note(short_spec(fabric["spec"]), fabric["choices"])


def blend_unsure(code, fabric):
    """A blend costed on rates not confirmed yet (blends.unconfirmed, on the code's costing as the brain keeps it): it sets no
    bar and counts in no reliable should-cost (the cold review of 3 Dec 2026). False for cotton."""
    import blends
    ch = (fabric or {}).get("choices") or {}
    if not ch.get("Blend"):
        return False
    from rules import brain
    try:
        _, held_codes, costs_ = brain.held()
        cs = costs_.get((held_codes.get(code) or {}).get("basis"))
        if cs and cs.get("shown"):
            return blends.unconfirmed(cs["choices"], cs["shown"])
        return blends.unconfirmed(ch, brain.shown(masters.cost(dict(ch), common.get_masters())))
    except Exception:           # not costed now: nothing to rely on
        return True


def not_reliable(code, fabric):
    """A code whose should-cost is not to be relied on: costed on another route than its dye method (route_note), or a blend
    on rates not confirmed yet."""
    return bool(fabric and route_note(fabric)) or blend_unsure(code, fabric)


def shoulds(fabrics, lines=()):
    """{fabric code: (should-cost or None, why, which rates)}, each on the yarn rates of its order month, worked out from
    its own lines (rows of the history with fabric_code, doc_date and qty_m; ZLOI left out) as Right cost works it out.
    Kept while the rates, the dated rates and the history are unchanged."""
    st = store.get()
    win = default_period()              # as Right cost: on the last 12 months' lines (their order month), whatever the slider
    key = (common.rates_key(), st.version(dp.KIND), data_dated.version(), win)
    if _memo.get("should", (None,))[0] != key:
        _memo["should"] = (key, {})
    kept, m, table, have, by, mine, every = _memo["should"][1], None, None, None, {}, {}, {}
    for r in lines:
        every.setdefault(r["fabric_code"], []).append(r)
        if r["doc_date"] is not None and win[0] <= r["doc_date"] <= win[1]:
            by.setdefault(r["fabric_code"], []).append((r["doc_date"], float(r["qty_m"])))
            mine.setdefault(r["fabric_code"], []).append(r)
    for code, f in fabrics.items():
        if code not in kept:
            if m is None:
                from rules import mill_cards
                m, table, have = common.get_masters(), data_dated.table(), mill_cards.cards()
            # IA v3 F5: each mill's lines on its card, as the brain costs them (its lines of the period, else all of them)
            kept[code] = should_by_mill(f, m, dated.month_of(by.get(code, [])), table, mine.get(code) or every.get(code) or [], have)
    return {code: kept[code][:3] for code in fabrics}


def shoulds_by_mill(fabrics, lines=()):
    """shoulds() with each card's line: {code: [{card, metres, should}]} (GP's answer 26: the fabric's page shows each mill's)."""
    shoulds(fabrics, lines)
    return {code: _memo["should"][1][code][3] for code in fabrics if code in _memo["should"][1]}


def _members(groups, gid):
    """The group and every group merged into it (directly or through another)."""
    return [g for g in groups if final(groups, g) == gid]


def _line(r):
    return {"date": r["doc_date"], "po": r["po_number"], "item": r["item"], "code": r["fabric_code"], "mill": r["mill"],
            "mill_key": r["mill_key"], "metres": round(float(r["qty_m"]), 2), "price": round(float(r["price"]), 2), "type": r["doc_type"]}


def other_line(r, types=None, rates=None):
    """A stored line that counts in no rupees-per-metre figure (GP, 28 Nov 2026), as the price history shows it: its SAP type and
    order type, mode of sourcing, quantity in its unit, price in its currency per its unit, the exchange rate of its month and
    its price in rupees (blank, with why, where no rate is entered), and why it is not counted."""
    from rules import fx, purchases
    types = types if types is not None else purchases.order_types()
    why = r["not_counted"] or "Removed by a newer file"
    detail = (r["removed_why"] or "").split(": ", 1)[-1]
    cur, unit = (r["currency"] or "").upper(), (r["unit"] or "").upper()
    price_po, qty_po = r.get("price_po"), r.get("qty_po")
    if price_po is None and r.get("price") is not None and cur in ("", "INR"):
        price_po = r["price"]                    # a line stored before the units were kept: rupees per metre
    if qty_po is None and r.get("qty_m") is not None:
        qty_po = r["qty_m"]
    rate, rate_why = fx.rate_for(cur or "INR", r["doc_date"], rates) if price_po else (None, "no price on the line")
    rs = None if rate is None or price_po is None else round(float(price_po) * rate, 2)
    per_m = purchases.TO_METRES.get(unit or "M")
    per_kg = (why == "Not per metre" and unit == "KG" and cur == "INR" and bool(price_po) and float(price_po) > 0 and bool(qty_po) and float(qty_po) > 0)
    imported = why == "Not in rupees" and bool(price_po) and float(price_po) > 0
    return {"date": r["doc_date"], "po": r["po_number"], "item": r["item"], "code": r["fabric_code"], "mill": r["mill"], "mill_key": r["mill_key"],
            "type": r["doc_type"] or "", "order_type": types.get(r["doc_type"] or "", "Other"), "sourcing": "Domestic" if cur in ("", "INR") else "Import",
            "qty": None if qty_po is None else round(float(qty_po), 2), "unit": unit, "price": None if price_po is None else round(float(price_po), 4),
            "currency": cur, "rate": rate if cur not in ("", "INR") else None, "rate_why": rate_why if cur not in ("", "INR") else None,
            "price_rs": rs, "value_rs": None if rs is None or qty_po is None else round(rs * float(qty_po), 0),
            "price_rs_m": None if rs is None or not per_m else round(rs / per_m, 2), "deletion": r["deletion"] or "", "why": why, "detail": detail,
            "per_kg": per_kg, "import": imported,
            # on the chart beside the purchases (by its type) where it reads as rupees per metre
            "plotted": rs is not None and bool(per_m) and rs > 0}


def apart(others, p):
    """What is kept apart from the rupee-per-metre figures, worked out in the period p: the domestic bulk lines per kg (their
    own per-kg figures: GP, 28 Nov 2026; no should-cost per kg yet) and the import lines (converted on their month's rate)."""
    kg = [o for o in others if o["per_kg"] and in_period(o["date"], p)]
    rng = price_range([(o["price"], o["po"]) for o in kg])
    if rng.get("enough"):
        rng["above"] = sum(1 for o in kg if o["price"] > rng["upper"])
    imp = [o for o in others if o["import"]]
    ip = [o for o in imp if in_period(o["date"], p)]
    from rules import purchases
    to_m = lambda o: purchases.TO_METRES.get(o["unit"] or "M")
    rs_m = [o["price_rs_m"] for o in ip if o["price_rs_m"] is not None]
    by_cur = {}
    for o in ip:
        if o["price"] is not None:
            by_cur.setdefault((o["currency"], o["unit"]), []).append(o["price"])
    return {"per_kg": {"lines": len(kg), "kg": round(sum(o["qty"] or 0 for o in kg), 2), "orders": len({o["po"] for o in kg}), "range": rng,
                       "should": "no should-cost per kg yet"},
            "imports": {"lines": len(imp), "in_period": len(ip), "orders": len({o["po"] for o in ip}),
                        # in the period: metres (lines in metres, yards or centimetres), the median in rupees per metre (converted
                        # on each line's month) and in each currency as ordered
                        "metres": round(sum(float(o["qty"]) * to_m(o) for o in ip if o["qty"] is not None and to_m(o)), 2),
                        "median_rs_m": round(statistics.median(rs_m), 2) if rs_m else None, "with_rs": len(rs_m),
                        "median_by_currency": [{"currency": c_, "unit": u_, "median": round(statistics.median(v), 4), "lines": len(v)}
                                               for (c_, u_), v in sorted(by_cur.items())],
                        "currencies": sorted({o["currency"] for o in imp}), "no_rate": sum(1 for o in ip if o["price_rs"] is None),
                        "note": "Imports are shown converted to rupees on their order month's exchange rate, apart: never in the rupee Fab group price ranges or verdicts."}}


def gather(c, gid, groups):
    """Inside a transaction: what history() needs of one group (gid: the group it counts as now)."""
    member_ids = _members(groups, gid)
    fabs = dp.fabrics(c, group_ids=member_ids)
    ids = [f["id"] for f in fabs.values()]
    return {"gid": gid, "groups": groups, "member_ids": member_ids, "fabs": fabs, "lines": dp.lines(c, ids),
            "outliers": dp.lines(c, ids, outliers=True), "moves": dp.regroups(c, member_ids), "renames": dp.group_changes(c, member_ids),
            "others": dp.lines_other(c, ids)}


def judged(got, p=None):
    """How a group's purchases of the period p are judged, from gather(): the one place the group page, Home's money row
    (rules/home_money.py) and any other figure of "priced well above the group" take it from. {lines (the period's,
    the implausible ones held apart), odd (those), far, range, shoulds (each code's, on its order month), reliable (the
    codes whose should-cost can be relied on), bucket_of and bars (classify), top_only (the lines judged against the
    range's top alone)}."""
    every, fabs = got["lines"], got["fabs"]
    p = p or period()
    lines = [r for r in every if in_period(r["doc_date"], p)]
    # a price far off the group's (outlier_far times its median, or under it divided by that: a typing slip, 88 m at Rs 3,448)
    # is held apart: listed, never in a median, a range or "priced well above" (the cold review of 2 Dec 2026)
    from rules import app_settings
    far = app_settings.values()["outlier_far"]
    med0 = statistics.median([float(r["price"]) for r in lines]) if lines else None
    odd = [r for r in lines if med0 and not (med0 / far <= float(r["price"]) <= med0 * far)]
    lines = [r for r in lines if r not in odd]
    rng = price_range([(r["price"], r["po_number"]) for r in lines])
    sh = shoulds(fabs, every)
    # round 7: every figure set against a mill or the group rests on the reliable codes only (a code costed on another route than its own
    # dye method, or a blend whose fibres are not confirmed, sends no should-cost anywhere); the conflict rule still counts every costed code
    ok = {code: v for code, v in sh.items() if v[0] is not None and not not_reliable(code, fabs.get(code))}
    bucket_of, bars = classify(lines, rng, sh, fabs)          # one classifier for every sentence and table (recheck 3)
    top_only = {id(r) for r in lines if r["fabric_code"] not in ok}       # judged against the range's top alone (round 7)
    return {"lines": lines, "odd": odd, "far": far, "range": rng, "shoulds": sh, "reliable": ok, "bucket_of": bucket_of, "bars": bars,
            "top_only": top_only}


def well_above(j):
    """The purchases priced well above the group (judged(): classify's "well"), as the group page lists them: each with the
    rupees a metre above its bar (the higher of the range's top and its code's own reliable should-cost plus freight), those
    times its metres, the bar, whether it was judged against the range's top alone, and its % over the group's median.
    The most rupees first."""
    out = []
    for r in j["lines"]:
        if j["bucket_of"].get(id(r)) == "well":
            bar = j["bars"][id(r)]
            gap = round(float(r["price"]) - bar, 2)
            out.append(dict(_line(r), above=gap, above_rs=round(gap * float(r["qty_m"]), 0), against=round(bar, 2), top_only=id(r) in j["top_only"],
                            pct=(float(r["price"]) / j["range"]["median"] - 1) * 100))
    out.sort(key=lambda x: -x["above_rs"])
    return out


def history(got, p=None):
    """What the group page and the price popup show of one group, from gather() (outside the transaction: the
    should-costs read the rate master). ZLOI lines are in no figure; they are listed apart. The figures of "what we
    usually pay" (purchases, orders, metres, the median, the usual range, by mill, priced well above) rest on the
    purchases of the period `p` (period(): by default the last 12 months, ending today); every purchase stays on the
    chart (each line says whether it is in the period) and in the codes' table; the should-costs are each code's own,
    on its order month as Right cost costs it, whatever the period."""
    gid, groups, member_ids, fabs, every = got["gid"], got["groups"], got["member_ids"], got["fabs"], got["lines"]
    p = p or period()
    from rules import fx, purchases
    types_, rates_ = purchases.order_types(), fx.table()
    others_ = [other_line(r, types_, rates_) for r in got.get("others", [])]
    j = judged(got, p)
    lines, odd, far, rng, sh, ok = j["lines"], j["odd"], j["far"], j["range"], j["shoulds"], j["reliable"]
    g = groups[gid]
    costed = sorted(v for v, _, _ in sh.values() if v is not None)
    costed_ok = sorted(v for v, _, _ in ok.values())
    weighted = weighted_should(ok, lines or every)
    # the group's dye route and how most of its codes were costed disagree (a pattern that says print on a Piece Dyed or Yarn
    # Dyed group): its should-cost is not to be relied on, anywhere (the recheck of 2 Dec 2026, one rule for every route)
    clash = sum(1 for code, f in fabs.items() if sh[code][0] is not None and route_note(f))
    unreliable = clash > 0 and clash * 2 >= len(costed)
    bucket_of, bars, top_only = j["bucket_of"], j["bars"], j["top_only"]
    by_mill, out_by_mill = {}, {}
    for r in lines:
        by_mill.setdefault(r["mill_key"], []).append(r)
    for r in got["outliers"]:
        out_by_mill.setdefault(r["mill_key"], []).append(r)
    mills_, everyone = [], {}
    for r in every:                 # every mill bought from, by metres: the chart's colours stay the same whatever the period
        e = everyone.setdefault(r["mill_key"], {"key": r["mill_key"], "name": r["mill"], "metres": 0.0})
        e["metres"] += float(r["qty_m"])
    total_m = sum(float(r["qty_m"]) for r in lines)
    for key in list(by_mill) + [k for k in out_by_mill if k not in by_mill]:
        rs, zs = by_mill.get(key, []), out_by_mill.get(key, [])
        ps = [float(r["price"]) for r in rs]
        med = statistics.median(ps) if ps else None
        mills_.append({"key": key, "name": (rs or zs)[0]["mill"], "lines": len(rs), "buckets": bucket_counts(rs, bucket_of), "metres": round(sum(float(r["qty_m"]) for r in rs), 2),
                       "orders": len({r["po_number"] for r in rs}), "median": None if med is None else round(med, 2),
                       "low": round(min(ps), 2) if ps else None, "high": round(max(ps), 2) if ps else None,
                       "last": max(r["doc_date"] for r in rs) if rs else None,
                       "share": sum(float(r["qty_m"]) for r in rs) / total_m if total_m and rs else None,
                       "vs_group": None if not rng["median"] or med is None else (med / rng["median"] - 1) * 100,
                       # the mill's own should-cost: its reliable codes' should-costs weighted by its metres (round 7); None when
                       # none of the codes it was bought on has a reliable should-cost
                       "should": (lambda own: weighted_should(own, rs) if own else None)({c: ok[c] for c in {r["fabric_code"] for r in rs} if c in ok}),
                       "outliers": [_line(r) for r in zs]})
    mills_.sort(key=lambda x: (-x["metres"], x["name"]))
    bench = benchmark(mills_, by_mill)
    above = well_above(j)
    from rules import app_settings
    cfg = app_settings.values()
    range_only, slight = [], []
    for r in lines:
        b, bar = bucket_of.get(id(r)), bars.get(id(r))
        if b == "slight":
            slight.append(dict(_line(r), against=round(bar, 2), over=round(float(r["price"]) - bar, 2), top_only=id(r) in top_only))
        elif b == "under_own":
            range_only.append(dict(_line(r), own=round(bar, 2), over_top=round(float(r["price"]) - rng["upper"], 2)))
    codes = {}
    for r in every:
        codes.setdefault(r["fabric_code"], []).append(r)
    zcodes = {}
    for r in got["outliers"]:
        zcodes[r["fabric_code"]] = zcodes.get(r["fabric_code"], 0) + 1
    fab_rows = []
    for code, f in fabs.items():
        rs = codes.get(code, [])
        s, why, _ = sh[code]
        fab_rows.append({"code": code, "description": f["description"], "lines": len(rs), "metres": round(sum(float(r["qty_m"]) for r in rs), 2),
                         "mills": sorted({r["mill"] for r in rs}), "last_price": round(float(rs[-1]["price"]), 2) if rs else None,
                         "last_date": rs[-1]["doc_date"] if rs else None, "should": None if s is not None and route_note(f) else s,
                         "should_reliable": s is not None and not not_reliable(code, f), "should_why": "not reliable: its dye route and its pattern disagree" if s is not None and route_note(f) else why,
                         "route_note": route_note(f) if s is not None else None,
                         "outliers": zcodes.get(code, 0),
                         "in_group": groups[f["fab_group_id"]]["code"]})
    fab_rows.sort(key=lambda x: (-x["lines"], x["code"]))
    whys = sorted({why for v, why, _ in sh.values() if v is None and why})
    dated_ = sorted({on for v, _, on in sh.values() if v is not None and on != "on today's rates"})
    name = lambda i: None if i is None else groups[i]["code"]
    members = set(member_ids)
    return {"code": g["code"], "name": g["name"], "fields": {k: g[k] for k in FIELDS} | {"width_to": g.get("width_to")}, "created": g["created_at"],
            "merged_in": [{"code": groups[i]["code"], "name": groups[i]["name"], "merged_at": groups[i]["merged_at"], "merged_by": groups[i]["merged_by"]}
                          for i in member_ids if i != gid],
            "purchases": len(lines), "metres": round(total_m, 2), "orders": len({r["po_number"] for r in lines}),
            "first": every[0]["doc_date"] if every else None, "last": every[-1]["doc_date"] if every else None,
            "period": p, "purchases_all": len(every), "outside_period": len(every) - len(lines) - len(odd),
            "mills_all": sorted(({"key": e["key"], "name": e["name"], "metres": round(e["metres"], 2)} for e in everyone.values()), key=lambda x: (-x["metres"], x["name"])),
            "range": rng, "min_for_range": MIN_FOR_RANGE, "mills": mills_, "benchmark": bench, "lines": [dict(_line(r), inside=in_period(r["doc_date"], p), implausible=any(r is o for o in odd)) for r in every], "above": above,
            "above_rs": round(sum(a["above_rs"] for a in above), 0), "fabrics": fab_rows,
            "above_rule": {"pct": cfg["above_min_pct"], "rs": cfg["above_min_rs"]}, "above_range_only": range_only, "above_slight": slight,
            "basis": _basis(),
            "buckets": bucket_counts(lines, bucket_of), "above_words": above_words(bucket_counts(lines, bucket_of), rng, cfg, sum(1 for r in lines if bucket_of.get(id(r)) == "well" and id(r) in top_only)),
            "implausible": [dict(_line(r), far=far) for r in odd],
            "outliers": [_line(r) for r in got["outliers"]],
            # every other row of the purchase files stored for these codes (GP, 28 Nov 2026), in no figure: by why, and the
            # newest few hundred
            "others": others_[-300:][::-1],
            "others_count": len(others_),
            **apart(others_, p),
            "others_by_kind": sorted(((k, sum(1 for r in got.get("others", []) if (r["not_counted"] or "Removed by a newer file") == k))
                                      for k in {r["not_counted"] or "Removed by a newer file" for r in got.get("others", [])}), key=lambda x: -x[1]),
            "moved_in": [{"code": m["code"], "from": name(m["from_group_id"]), "why": m["why"], "at": m["at"]} for m in got["moves"]
                         if m["to_group_id"] in members and m["from_group_id"] not in members],
            "moved_out": [{"code": m["code"], "to": name(m["to_group_id"]), "why": m["why"], "at": m["at"]} for m in got["moves"]
                          if m["from_group_id"] in members and m["to_group_id"] not in members],
            # a code whose specification changed and stayed; the group renamed when its codes' specification changed
            "respecified": [{"code": m["code"], "why": m["why"], "at": m["at"]} for m in got["moves"]
                            if m["from_group_id"] in members and m["to_group_id"] == m["from_group_id"]],
            "renamed": [{"code": name(r["group_id"]), "from": r["old_name"], "to": r["new_name"], "why": r["why"], "at": r["at"]}
                        for r in got.get("renames", []) if r["kind"] == "renamed"],
            "merges": [{"code": name(r["group_id"]), "kind": r["kind"], "why": r["why"], "at": r["at"], "by": r["by_whom"]}
                       for r in got.get("renames", []) if r["kind"] != "renamed"],
            "mills_bought": sum(1 for x in mills_ if x["lines"]),          # mills with purchases beside ZLOI (a mill of ZLOI lines only is listed, not counted)
            # the group's should-cost: its codes' should-costs weighted by the metres bought (one definition: group_should)
            "unreliable": {"codes": clash, "of": len(costed)} if unreliable else None,
            "should": {"median": None if unreliable else weighted, "unreliable_figure": weighted_should(sh, lines or every) if unreliable else None, "weighted": True, "simple_median": round(statistics.median(costed_ok), 2) if costed_ok else None, "low": costed_ok[0] if costed_ok else None,
                       "high": costed_ok[-1] if costed_ok else None, "costed": len(costed), "costed_reliable": len(costed_ok), "fabrics": len(fabs), "why_not": whys[:3],
                       "dated": dated_}}          # which codes' order months have a dated yarn rate (stage 5), as Right cost costs them


def group_should(code):
    """The group's should-cost as its page shows it (the median of its codes' should-costs, each on its order month): the one
    source for every page that names a group's should-cost (the cold review of 2 Dec 2026). None when none is costed."""
    st = need_db()
    with st.tx() as c:
        groups = dp.groups(c)
        hit = next((i for i, g in groups.items() if g["code"].lower() == norm(code).lower()), None)
        if hit is None:
            return None
        got = gather(c, final(groups, hit), groups)
    return group_should_detail(code, got)["median"]


def group_should_detail(code, got=None):
    """{median, unreliable}: the group page's own should-cost figure, and whether its data conflict (then median is None)."""
    if got is None:
        st = need_db()
        with st.tx() as c:
            groups = dp.groups(c)
            hit = next((i for i, g in groups.items() if g["code"].lower() == norm(code).lower()), None)
            if hit is None:
                return {"median": None, "unreliable": None}
            got = gather(c, final(groups, hit), groups)
    h_ = history(got)
    return {"median": h_["should"]["median"], "unreliable": h_["unreliable"]}


BUCKETS = ("well", "slight", "under_own", "within")


def _basis():
    from rules import dated
    return dated.costing_basis()


def classify(lines, rng, sh, fabs):
    """Each bulk purchase of the period in exactly one bucket (the recheck of 2 Dec 2026, one classifier for every sentence,
    tile, table and total): "well" (above the bar by the settings' minimum % and rupees), "slight" (above the bar, under that
    minimum), "under_own" (above the range's top, at or under its own should-cost), "within" (at or below the range's top).
    The bar is the higher of the range's top and the code's own should-cost (plus its freight) when that should-cost is
    reliable; else the range's top alone (an unreliable should-cost never clears a purchase). No range: no bucket.
    Returns ({id(line): bucket}, {id(line): bar})."""
    from rules import app_settings, brain
    if not rng.get("enough"):
        return {}, {}
    cfg = app_settings.values()
    try:
        _, held_codes, costs_ = brain.held()
    except Exception:
        held_codes, costs_ = {}, {}
    out, bars = {}, {}
    for r in lines:
        code = r["fabric_code"]
        own = sh.get(code, (None,))[0]
        reliable = own is not None and not not_reliable(code, fabs.get(code))
        if reliable:
            own = own + (brain.freight_m(held_codes[code], costs_) if code in held_codes else 0.0)
        top = rng["upper"]
        bar = max(top, own) if reliable else top
        price = round(float(r["price"]), 2)
        gap = round(price - bar, 2)
        if gap > 0 and gap >= cfg["above_min_rs"] and gap >= bar * cfg["above_min_pct"] / 100:
            b = "well"
        elif gap > 0:
            b = "slight"
        elif price > top:
            b = "under_own"
        else:
            b = "within"
        out[id(r)], bars[id(r)] = b, bar
    return out, bars


def bucket_counts(rows, bucket_of):
    c = {b: 0 for b in BUCKETS}
    for r in rows:
        b = bucket_of.get(id(r))
        if b:
            c[b] += 1
    return c


def above_words(c, rng, cfg, top_only=0):
    """The panel's sentences, from the bucket counts alone (so they can never contradict its table); `top_only` of the
    "well" ones have no reliable should-cost of their own, so are judged against the range's top alone (round 7)."""
    if not rng.get("enough"):
        return []
    n = lambda k, one, many: f"{c[k]:,} {one if c[k] == 1 else many}"
    out = []
    if c["well"]:
        out.append(f"{n('well', 'purchase is', 'purchases are')} well above: over the higher of the range's top (Rs {rng['upper']:,.2f}) and "
                   f"{'its' if c['well'] == 1 else 'their'} own should-cost, by at least {cfg['above_min_pct']:g}% and Rs {cfg['above_min_rs']:,.2f} a metre"
                   + ("." if not top_only else f" ({'it has' if c['well'] == 1 else 'all have'} no reliable should-cost: against the range's top alone)."
                      if top_only == c["well"] else f"; {top_only:,} of them, with no reliable should-cost, against the range's top alone."))
    else:
        out.append("None well above the range and their own should-cost.")
    if c["slight"]:
        out.append(f"{n('slight', 'purchase is', 'purchases are')} slightly above (within Rs {cfg['above_min_rs']:,.2f} or {cfg['above_min_pct']:g}%): not counted as high.")
    if c["under_own"]:
        out.append(f"{n('under_own', 'purchase is', 'purchases are')} above the range's top but at or under {'its' if c['under_own'] == 1 else 'their'} own should-cost.")
    if c["within"]:
        out.append(f"{n('within', 'purchase is', 'purchases are')} at or below the range's top.")
    return out


def weighted_should(sh, lines):
    """A group's should-cost (the recheck of 2 Dec 2026, one definition for every page): its codes' should-costs weighted by
    the metres bought of each (the lines given: the period's); a code with no metres there weighs nothing; with no metres
    at all, the plain median of the codes costed. None when none is costed."""
    met = {}
    for r in lines:
        met[r["fabric_code"]] = met.get(r["fabric_code"], 0.0) + float(r["qty_m"] or 0)
    pairs = [(v, met.get(code, 0.0)) for code, (v, _, _) in sh.items() if v is not None]
    tot = sum(w for _, w in pairs)
    if tot > 0:
        return round(sum(v * w for v, w in pairs) / tot, 2)
    vals = sorted(v for v, _ in pairs)
    return round(statistics.median(vals), 2) if vals else None


def page(code, frm=None, to=None):
    """The Fab group page (#group/<code>), its figures on the period asked for (by default the last 12 months, ending
    today); with the months the history holds, for the page's time slider."""
    st = need_db()
    code = norm(code)               # F0001 (an old address with Fab-0001 still opens it)
    p = period(frm, to)
    with st.tx() as c:
        first, last = dp.span(c)
        groups = dp.groups(c)
        hit = next((i for i, g in groups.items() if g["code"].lower() == code.lower()), None)
        if hit is None:
            raise common.Refused(404, f"There is no Fab group {code}.")
        now = final(groups, hit)
        got = gather(c, now, groups)
        rts = returns_for_group(now, groups, c)
    out = history(got, p)
    out["returned"] = rts           # returned to the supplier: learning, never in prices (GP, 1 Dec 2026)
    from rules import app_settings, brain
    # prices paid include freight, exclude GST: compared with should-cost + freight (its codes' freight a metre, the median)
    out["freight"] = dict(app_settings.freight(), per_m=brain.freight_for([f["code"] for f in out.get("fabrics") or []]))     # by lane: rules/freight.py
    out["months"] = months_held(first, last)
    if now != hit:
        out["asked"] = {"code": groups[hit]["code"], "name": groups[hit]["name"], "merged_at": groups[hit]["merged_at"],
                        "merged_by": groups[hit]["merged_by"]}
    return out


def listing():
    """Every Fab group with codes in it now, with its purchases, orders, metres and median price (ZLOI left out);
    merged ones say where they went."""
    st = need_db()
    usual = period()                # the median: what we usually pay, the last 12 months (GP, 28 Nov 2026)
    with st.tx() as c:
        groups, stats, prices, counts = dp.groups(c), dp.group_stats(c), dp.prices_by_group(c), dp.counts(c)
        recent = dp.prices_by_group_dated(c, usual["from"], usual["to"])
        fabs = dp.fabric_groups(c)
    per = {}
    blank = lambda: {"lines": 0, "metres": 0.0, "last": None, "prices": [], "recent": [], "codes": 0}
    for gid in groups:
        f = final(groups, gid)
        n, metres, _, last = stats.get(gid, (0, 0, 0, None))
        p = per.setdefault(f, blank())
        p["lines"] += n
        p["metres"] += float(metres or 0)
        p["last"] = max(filter(None, [p["last"], last]), default=None)
        p["prices"] += prices.get(gid, [])
        p["recent"] += recent.get(gid, [])
    for _, (gid, _) in fabs.items():
        if gid is not None:
            per.setdefault(final(groups, gid), blank())["codes"] += 1
    rows = []
    for gid, g in groups.items():
        p = per.get(gid, blank())
        if g["merged_into"] is not None or not p["codes"]:
            continue
        rows.append({"code": g["code"], "name": g["name"], "codes": p["codes"], "purchases": p["lines"], "metres": round(p["metres"], 2),
                     "orders": len({po for _, po in p["prices"]}),
                     "median": round(statistics.median([x for x, _ in p["recent"]]), 2) if p["recent"] else None, "last": p["last"]})
    merged = [{"code": g["code"], "name": g["name"], "into": groups[final(groups, gid)]["code"], "merged_at": g["merged_at"],
               "merged_by": g["merged_by"]} for gid, g in groups.items() if g["merged_into"] is not None]
    why = {}
    for _, (gid, w) in fabs.items():
        if gid is None:
            k = re.sub(r":.*", "", w or "Not grouped")
            why[k] = why.get(k, 0) + 1
    counts["groups"] = len(rows)
    return {"groups": rows, "merged": merged, "counts": counts, "not_grouped": sorted(why.items(), key=lambda x: -x[1]),
            "min_for_range": MIN_FOR_RANGE, "period": usual}


# ------------------------------------------------------------------ paid for similar cloth (Create cost, package D)
SIMILAR_WIDTH = 1.0                 # inches either side of a group's widths: a costing's width is typed, a PLM width is measured


def _yarn_count(key, typed=None, system=None):
    """The count of a yarn of the yarn master as a Fab group writes it ('Cotton Amsler 24S' -> '24s Amsler'); a count
    typed in Create cost (English count) in its place. None when it cannot be told."""
    words = ""
    yr = common.get_masters()["Yarn_Rates"]
    y = next((r for _, r in yr.iterrows() if str(r.get("Yarn key")) == str(key)), None) if key else None
    if y is not None:
        blend = str(y.get("Blend") or "")
        words = " Amsler" if "amsler" in blend.lower() else " Slub" if "slub" in blend.lower() else ""
    if typed not in (None, ""):
        if system not in (None, "", "English count (Ne)"):
            return None
        try:
            return f"{float(typed):g}s{words}"
        except (TypeError, ValueError):
            return None
    if y is None:
        return None
    t = tidy_count(y.get("Count"))
    return f"{t}{words}" if t else None


def similar(q):
    """The Fab groups whose construction is the one being costed (Create cost's "Paid for similar cloth", read only):
    the same content, route, weave, warp and weft counts, EPI and PPI, and a finished width within SIMILAR_WIDTH inches
    of the group's; any finish. Each with its purchases of the last 12 months: median, lowest and highest, and the Fab
    group price range where there are enough orders."""
    st = need_db()
    num = lambda k: (lambda v: round(float(v), 1) if v not in (None, "") else None)(q.get(k))
    try:
        epi, ppi, width = num("epi"), num("ppi"), num("width")
    except (TypeError, ValueError):
        raise common.Refused(400, "EPI, PPI and width are numbers")
    want = {"content": tidy_content(q.get("content")) if q.get("content") else None,
            "route": tidy_route(q.get("route")), "weave": tidy_weave(q.get("weave")),
            "warp": _yarn_count(q.get("warp"), q.get("warp_count"), q.get("count_system")),
            "weft": _yarn_count(q.get("weft"), q.get("weft_count"), q.get("count_system"))}
    usual = period()
    out = {"matches": [], "period": usual, "min_for_range": MIN_FOR_RANGE, "looked_for": dict(want, epi=epi, ppi=ppi, width=width)}
    if None in (want["route"], want["weave"], want["warp"], want["weft"], epi, ppi, width):
        return out
    low = lambda v: str(v or "").strip().lower()
    with st.tx() as c:
        groups = dp.groups(c)
        same_cloth = [gid for gid, g in groups.items() if g["merged_into"] is None
                and low(g["weave"]) == low(want["weave"])
                and low(g["warp"]) == low(want["warp"]) and low(g["weft"]) == low(want["weft"])
                and (want["content"] is None or low(g["content"]) == low(want["content"]))
                and g["epi"] is not None and abs(float(g["epi"]) - epi) < 0.05 and g["ppi"] is not None and abs(float(g["ppi"]) - ppi) < 0.05
                and g["width_in"] is not None and float(g["width_in"]) - SIMILAR_WIDTH <= width <= float(g["width_to"] or g["width_in"]) + SIMILAR_WIDTH]
        hits = [gid for gid in same_cloth if low(groups[gid]["route"]) == low(want["route"])]
        # the same construction filed on another dye method (a print bought as Piece Dyed, decided on 30 Nov 2026 to be costed
        # as Printed): named, so the card never says no group has this construction (the cold review of 9aa559a)
        out["other_routes"] = [{"code": groups[gid]["code"], "name": groups[gid]["name"], "route": groups[gid]["route"]}
                               for gid in same_cloth if gid not in hits][:6]
        members = {gid: [x for x in groups if final(groups, x) == gid] for gid in hits}
        prices = dp.prices_of_groups_dated(c, [x for m in members.values() for x in m], usual["from"], usual["to"])
    for gid in hits:
        lines = [p for x in members[gid] for p in prices.get(x, [])]
        r = price_range(lines)
        g = groups[gid]
        out["matches"].append({"code": g["code"], "name": g["name"], "finish": g["finish"], **{k: r.get(k) for k in
                               ("median", "n", "orders", "low", "high", "enough", "lower", "upper", "lo", "hi")}})
    out["matches"].sort(key=lambda m: (-(m["n"] or 0), m["code"]))
    return out


def differences(a, b):
    """The fields two groups differ in, beyond width and finish (which an admin may merge freely)."""
    return [{"field": FIELD_WORDS[k], "a": a[k], "b": b[k]} for k in FIELDS if k not in MERGE_FREELY and str(a[k]).lower() != str(b[k]).lower()]


def merge(payload, who=""):
    """An admin merges one group into another: its fabrics count in the other from now on; its code is kept (its page
    says where it went) and is never handed out again. When the two differ in more than width or finish, nothing is
    merged until the person confirms (payload "confirm": true). An admin action: do:merge_groups (rules/access.py)."""
    st = need_db()
    a, b = norm(payload.get("code")), norm(payload.get("into"))
    if not a or not b:
        raise common.Refused(400, "Give the Fab group to merge and the one to merge it into.")
    with st.tx(write=dp.KIND) as c:
        groups = dp.groups(c)
        by = {g["code"].lower(): i for i, g in groups.items()}
        if a.lower() not in by or b.lower() not in by:
            raise common.Refused(404, f"There is no Fab group {a if a.lower() not in by else b}.")
        ga, gb = by[a.lower()], final(groups, by[b.lower()])
        if groups[ga]["merged_into"] is not None:
            raise common.Refused(409, f"{groups[ga]['code']} is already merged into {groups[final(groups, ga)]['code']}.")
        if ga == gb:
            raise common.Refused(400, f"{groups[ga]['code']} and {b} are the same group.")
        diff = differences(groups[ga], groups[gb])
        if diff and payload.get("confirm") is not True:
            return {"needs_confirm": True, "differences": diff, "code": groups[ga]["code"], "into": groups[gb]["code"],
                    "detail": f"{groups[ga]['code']} and {groups[gb]['code']} differ in more than width or finish: "
                              + "; ".join(f"{d['field']} {d['a']} against {d['b']}" for d in diff)
                              + ". Merge them only if they are really one cloth."}
        dp.set_merged(c, ga, gb, store._now(), who or "")
        dp.add_group_changes(c, [(ga, groups[ga]["name"], groups[ga]["name"], f"merged into {groups[gb]['code']}")], store._now(), kind="merged", who=who)
    return {"merged": groups[ga]["code"], "into": groups[gb]["code"], "differences": diff, "page": page(groups[gb]["code"])}


def unmerge(payload, who=""):
    """Undo a merge: the group counts on its own again."""
    st = need_db()
    a = norm(payload.get("code"))
    with st.tx(write=dp.KIND) as c:
        groups = dp.groups(c)
        hit = next((i for i, g in groups.items() if g["code"].lower() == a.lower()), None)
        if hit is None:
            raise common.Refused(404, f"There is no Fab group {a}.")
        if groups[hit]["merged_into"] is None:
            raise common.Refused(409, f"{groups[hit]['code']} is not merged into another group.")
        into = groups[groups[hit]["merged_into"]]["code"]
        dp.set_merged(c, hit, None, None, None)
        dp.add_group_changes(c, [(hit, groups[hit]["name"], groups[hit]["name"], f"its merge into {into} undone")], store._now(), kind="unmerged", who=who)
    return {"unmerged": groups[hit]["code"], "was_in": into, "by": who or ""}


# ------------------------------------------------------------------ returned to the supplier (GP, 1 Dec 2026): learning, never prices
def returns_summary(rows, groups):
    """Lines returned to the supplier (series 930: the mill could not make the construction to standard), told as GP asked:
    "Returned to supplier: n lines, these constructions", each construction (its Fab group, or the code where none) with
    the mills that failed on it. Never in prices, ranges or verdicts."""
    by = {}
    for r in rows:
        gid = final(groups, r["fab_group_id"]) if r["fab_group_id"] is not None else None
        g = groups.get(gid) if gid is not None else None
        k = g["code"] if g else r["fabric_code"]
        x = by.setdefault(k, {"group": g["code"] if g else None, "name": g["name"] if g else None, "codes": set(), "mills": set(), "lines": 0, "last": None})
        x["codes"].add(r["fabric_code"])
        if r["mill"]:
            x["mills"].add(r["mill"])
        x["lines"] += 1
        x["last"] = max(x["last"] or "", r["doc_date"] or "") or None
    cons = [dict(v, codes=sorted(v["codes"]), mills=sorted(v["mills"])) for v in by.values()]
    cons.sort(key=lambda v: (-v["lines"], v["group"] or "", v["codes"][0]))
    n = len(rows)
    return {"lines": n, "constructions": cons,
            "text": (f"Returned to supplier: {common.inr(n)} {'line' if n == 1 else 'lines'}, {common.inr(len(cons))} "
                     f"{'construction' if len(cons) == 1 else 'constructions'}: the mill could not make "
                     f"{'it' if len(cons) == 1 else 'them'} to standard (a quality flag; never in prices)") if n else None}


def returns_for_mill(key):
    """The lines a mill (mills.mill_key) took back, as returns_summary tells them."""
    st = need_db()
    with st.tx() as c:
        groups = dp.groups(c)
        rows = [r for r in dp.returns(c) if r["mill_key"] == key]
    return returns_summary(rows, groups)


def returns_for_group(gid, groups, c):
    """The lines of a Fab group's fabrics (and of the groups merged into it) returned to the supplier."""
    return returns_summary(dp.returns(c, group_ids=[g for g in groups if final(groups, g) == gid]), groups)
