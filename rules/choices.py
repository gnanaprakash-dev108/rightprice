"""Choices made on the screens about how Create cost asks (UI package D, GP's decisions of 30 Nov 2026). Never a rate:
the rate master is not changed here, and no costing number moves unless a merged weave name is opened in Create cost
(it is then costed as the name kept, and the screen says so).

- Weave merge suggestions ("like contact merge suggestions"): near-duplicate names in the rate master's weave list, each
  pair with whether the two cost the same on every route. An admin or a rates editor keeps them separate or merges them
  (choosing the name that stays). Until a pair is decided Create cost's drop-down shows both names.
- Weaves that are not woven ("Rib Seamless Tubular", a knit) are left out of Create cost's drop-down; the rate master
  keeps the row.
- Create cost's limits: the range each typed figure may take (EPI, PPI, width, reed space, yarn count, quote, quantity,
  extra charge, weaving override), editable, the defaults below until changed.

Every decision is kept through store.py as one of the app's own settings (package B's app_setting and its record of
changes: no table of its own), with who and when, and can be undone: an undo sets it back
to "not decided" (a weave pair) or the default (a limit), and the record keeps both."""
import re

from rules import common
import masters
import own_figures
import store

# ------------------------------------------------------------------ Create cost's limits
# field: (label, unit, default low, default high, what the default rests on). The costing's own limits where it has them
# (rules/costing.py sanity), else a range a woven fabric's figures sit in.
LIMITS = {
    "EPI": ("Ends per inch (EPI)", "", 20, 400, "as the costing checks a fabric"),
    "PPI": ("Picks per inch (PPI)", "", 20, 400, "as the costing checks a fabric"),
    "Finished width (in)": ("Finished width", "inches", 30, 130, "as the costing checks a fabric"),
    "Reed space (in)": ("Reed space", "inches", 30, 176, "a sensible span for woven fabric (and never narrower than the finished width, at most 35% wider, as the costing checks it)"),
    "Yarn count (Ne)": ("A typed warp or weft count", "Ne", 4, 200, "as the costing checks a fabric"),
    "Quoted price (Rs/m)": ("Supplier's quote", "Rs a metre", 1, 5000, "a sensible span for woven fabric"),
    "Order quantity (m)": ("Order quantity", "metres", 1, 1000000, "a sensible span for an order"),
    "Extra charge (Rs/m)": ("Extra charge", "Rs a metre", -500, 500, "a sensible span for woven fabric"),
    "Weaving rate override (Rs/pick)": ("Weaving rate override", "Rs a pick", 0.05, 2, "a sensible span for weaving rates"),
}
# GP, 19 Dec 2026: each figure typed for one fabric in an element's panel, and an added cost (own_figures.py, the one list)
_UNIT_WORDS = {"%": "percent", "Rs/kg": "Rs a kg", "Rs/m": "Rs a metre", "Rs/pick": "Rs a pick"}
LIMITS.update({f["key"]: (f"{f['label']} for one fabric", _UNIT_WORDS[f["unit"]], f["lo"], f["hi"], "a sensible span for this figure")
               for f in own_figures.CHECKED})
LIMITS[own_figures.ADDED_LIMIT[0]] = ("A cost added to an element for one fabric", "Rs a metre", *own_figures.ADDED_LIMIT[1:],
                                      "as the extra charge")
FROM_ZERO = {f["key"] for f in own_figures.OWN}         # their lowest may be 0
ANY_SIGN = ("Extra charge (Rs/m)", own_figures.ADDED_LIMIT[0])

# ------------------------------------------------------------------ weaves
NOT_WOVEN = ["Rib Seamless Tubular"]        # a knit (GP, 30 Nov 2026): not offered in Create cost; the rate master keeps it
# pairs GP named to look at, besides the ones the matching below finds
NAMED_PAIRS = [("Matt", "Matt 2/2"), ("Satin", "Sateen"), ("Twill", "Twill-2/1"), ("Velvet", "Velveteen"),
               ("Velvet - Cut", "Velveteen - Cut"), ("Velvet - Uncut", "Velveteen - Uncut"), ("Velvet - Cut", "Cut Pile"),
               ("Velvet - Cut", "Warp Pile Cut"), ("Velvet - Uncut", "Warp Pile Uncut"), ("Velveteen - Cut", "Weft Pile Cut"),
               ("Velveteen - Uncut", "Weft Pile Uncut")]


def _norm(name):
    """A weave name with its spelling evened out: 'Twill-Broken' and 'Broken Twill' are one, so are 'Ribstop' and
    'Ripstop', and 'Twill Herringbone 2/1' and 'Herringbone 2/1' (a herringbone or a broken twill is a twill)."""
    t = str(name).lower().replace("ribstop", "ripstop")
    words = set(re.findall(r"[a-z]+|\d+/\d+|\d+", t))
    if words & {"herringbone", "broken"}:
        words.discard("twill")
    return " ".join(sorted(words))


def pair_key(a, b):
    return "|".join(sorted([a, b]))


def suggested_pairs(weaves):
    """Every pair to look at: names alike once their spelling is evened out, and the pairs GP named."""
    out, seen = [], set()
    by = {}
    for w in weaves:
        by.setdefault(_norm(w), []).append(w)
    found = [(g[i], g[j]) for g in by.values() for i in range(len(g)) for j in range(i + 1, len(g))]
    for a, b in found + [p for p in NAMED_PAIRS if p[0] in weaves and p[1] in weaves]:
        k = pair_key(a, b)
        if k not in seen and a != b:
            seen.add(k)
            out.append(tuple(sorted([a, b])))
    return out


_compared = {"key": None, "val": {}}


def _compare(m, a, b):
    """_compare_now, kept until a rate changes (each pair is costed eight times: the page asks for many)."""
    k = common.rates_key()
    if _compared["key"] != k:
        _compared.update(key=k, val={})
    if (a, b) not in _compared["val"]:
        _compared["val"][(a, b)] = _compare_now(m, a, b)
    return _compared["val"][(a, b)]


def _compare_now(m, a, b):
    """Whether two weaves cost the same on every route (the example fabric with only the weave changed), and where not,
    by how much."""
    rows = []
    for route in masters.lists(m)["Route"]:
        got = []
        for w in (a, b):
            try:
                got.append(round(masters.cost(dict(masters.EXAMPLE_ROW, Weave=w, Route=route), m)["total_per_m"], 2))
            except Exception:
                got.append(None)
        rows.append({"route": route, "a": got[0], "b": got[1], "diff": None if None in got else round(got[1] - got[0], 2)})
    return all(r["diff"] == 0 for r in rows), rows


# ------------------------------------------------------------------ what is in force
# kept as app settings (store.read_settings / change_settings): "weave_pair:<a>|<b>" -> {"decision", "keep"} or None (not
# decided), "cost_limit:<field>" -> [lowest, highest] or None (the default)
WEAVE, LIMIT = "weave_pair:", "cost_limit:"


def _held():
    try:
        return store.get().read_settings()
    except store.StoreUnavailable:
        return {}


def in_force(prefix, held=None):
    """{key: {value, at, by}} of the decisions in force under a prefix (a value of None is no decision)."""
    held = _held() if held is None else held
    return {k[len(prefix):]: v for k, v in held.items() if k.startswith(prefix) and v.get("value") is not None}


def for_meta():
    """What Create cost needs: merged weave names (name -> the name kept), the weaves not offered, and the limits."""
    held = _held()
    merged = {}
    for k, r in in_force(WEAVE, held).items():
        v = r["value"]
        if v.get("decision") == "merge":
            for name in k.split("|"):
                if name != v.get("keep"):
                    merged[name] = v["keep"]
    lim = in_force(LIMIT, held)
    return {"weave_merged": merged, "weave_hidden": list(NOT_WOVEN),
            "cost_limits": {f: list(lim[f]["value"]) if f in lim else [d[2], d[3]] for f, d in LIMITS.items()}}


def view():
    """The page (Rates and settings > Calculation settings > Create cost checks): every suggested pair with how the two cost and the
    decision in force; every limit with its default and who changed it; the record of decisions, newest first."""
    m = common.get_masters()
    weaves = [str(w) for w in m["Weaves"]["Weave"]]
    held = _held()
    dec = in_force(WEAVE, held)
    pairs = []
    for a, b in suggested_pairs(weaves):
        same, routes = _compare(m, a, b)
        d = dec.get(pair_key(a, b))
        pairs.append({"a": a, "b": b, "key": pair_key(a, b), "same": same, "routes": routes,
                      "decision": d and {"name": WEAVE + pair_key(a, b), "decision": d["value"]["decision"], "keep": d["value"].get("keep"),
                                         "by": d["by"], "at": d["at"]}})
    lim = in_force(LIMIT, held)
    limits = [{"field": f, "label": d[0], "unit": d[1], "default": [d[2], d[3]], "why": d[4],
               "lo": lim[f]["value"][0] if f in lim else d[2], "hi": lim[f]["value"][1] if f in lim else d[3],
               "changed": {"name": LIMIT + f, "by": lim[f]["by"], "at": lim[f]["at"]} if f in lim else None}
              for f, d in LIMITS.items()]
    try:
        log = store.get().read_setting_log(limit=400)
    except store.StoreUnavailable:
        log = []
    record = [{"area": "weave" if e["name"].startswith(WEAVE) else "limit", "key": e["name"].split(":", 1)[1], "value": e["new"], "old": e["old"],
               "decided_by": e["by"], "decided_at": e["at"]} for e in log if e["name"].startswith((WEAVE, LIMIT))]
    return {"pairs": pairs, "limits": limits, "hidden": [w for w in NOT_WOVEN if w in weaves], "log": record[:100]}


# ------------------------------------------------------------------ decisions
def decide_weave(payload, who=""):
    a, b = str(payload.get("a") or "").strip(), str(payload.get("b") or "").strip()
    decision = str(payload.get("decision") or "").strip()
    m = common.get_masters()
    weaves = [str(w) for w in m["Weaves"]["Weave"]]
    if pair_key(a, b) not in {pair_key(x, y) for x, y in suggested_pairs(weaves)}:
        raise common.Refused(400, f"{a} and {b} are not a suggested pair of the weave list")
    if decision not in ("merge", "separate"):
        raise common.Refused(400, "Choose to merge the two names or keep them separate")
    value = {"decision": decision}
    if decision == "merge":
        keep = str(payload.get("keep") or "").strip()
        if keep not in (a, b):
            raise common.Refused(400, f"Choose which name stays: {a} or {b}")
        value["keep"] = keep
        same, _ = _compare(m, a, b)
        value["costs_the_same"] = same
    store.get().change_settings({WEAVE + pair_key(a, b): value}, who=who)
    return {"done": decision, "name": WEAVE + pair_key(a, b), "pair": [a, b], "keep": value.get("keep")}


def _number(v, what):
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise common.Refused(400, f"{what}: type a number")
    if x != x or x in (float("inf"), float("-inf")):
        raise common.Refused(400, f"{what}: type a number")
    return int(x) if x == int(x) else round(x, 4)


def set_limit(payload, who=""):
    f = str(payload.get("field") or "")
    if f not in LIMITS:
        raise common.Refused(400, f"There is no limit called {f!r}")
    label = LIMITS[f][0]
    lo, hi = _number(payload.get("lo"), label + ", lowest"), _number(payload.get("hi"), label + ", highest")
    if lo >= hi:
        raise common.Refused(400, f"{label}: the lowest must be below the highest")
    if f in FROM_ZERO and lo < 0:
        raise common.Refused(400, f"{label}: the lowest cannot be below zero")
    if f not in ANY_SIGN and f not in FROM_ZERO and lo <= 0:
        raise common.Refused(400, f"{label}: the lowest must be above zero")
    store.get().change_settings({LIMIT + f: [lo, hi]}, who=who)
    return {"done": "limit", "name": LIMIT + f, "field": f, "lo": lo, "hi": hi}


def undo(payload, who=""):
    """Undo a decision in force, by its name ("weave_pair:Ribstop|Ripstop", "cost_limit:EPI"): the pair is not decided again,
    the limit back to its default. The record keeps the decision and its undo."""
    name = str(payload.get("name") or "")
    if not name.startswith((WEAVE, LIMIT)):
        raise common.Refused(400, "Say which decision to undo")
    held = _held().get(name)
    if not held or held.get("value") is None:
        raise common.Refused(404, "There is no such decision in force (it may have been undone already)")
    store.get().change_settings({name: None}, who=who)
    return {"undone": name}
