"""Past months of Yarn prices from the web indices (GP, 18 Dec 2026: "past yarn months come from the web readings, each kept on a
person's OK"). Market prices > Yarn prices (FE-Market-Yarn): a month with no prices offers an Admin "Fill from web indices".

B1. The anchor is the latest month with prices in Yarn prices by month (rules/yarn_prices.py) that no backfill and no costing's
    Rs 1 yarn made (today: December 2026). Only months before it are filled, back to January 2017 at most; never the anchor month
    or a later one, and never Yarn_Rates (today's rates, yarn_prices R2): a past month's prices are dated rates only.
B2. A yarn of the list with no dated rate in a month M gets: anchor price x index(M) / index(anchor), rounded to Rs 1 a kg.
    index(M) is the series' kept reading of M itself; index(anchor) is the series' latest kept reading at or before the anchor
    month (indices are published late, so it may be a month or two older than the anchor; the Basis names both months).
B3. The series of a yarn, from its Composition (else its Yarn name): cotton (Amsler, slub, melange and organic cotton too) -> the
    Textile Commissioner's Coimbatore cone combed cotton yarn of the nearest count (the single count: Ne x plies) when that source
    is on and holds a reading for M and one at or before the anchor, else the WPI's cotton yarn; polyester (spun or filament) ->
    WPI synthetic (polyester) yarn; viscose (rayon, modal) -> WPI viscose yarn; wool -> WPI woollen yarn; polyester with cotton
    (PC, CVC) -> WPI polyester cotton blended yarn; polyester with viscose (PV) -> WPI polyester viscose blended yarn. Linen, any
    other fibre, any other blend, or no kept reading -> no proposal, with the reason. A yarn whose anchor price is Rs 1 (no price
    yet) or that has no anchor price gets none either.
B4. Kept readings only: the series a person kept (Bring in prices > Web sites, Data sources) of the sources that are on
    (rules/yarn_data.py held()'s rule; the Textile Commissioner's note is off until GP has its permission).
B5. Never overwrite: a yarn with a dated rate in M (typed, uploaded, migrated, a costing's) is left as it is. A backfilled rate is
    replaced only by a newer backfill (when its figure changed) or by a person's own price (yarn_prices.save, an upload).
B6. preview() writes nothing. save() (do:edit_rates, an Admin's alone) works the proposals out again under the dated rates' lock
    and writes the chosen months in one transaction: Basis "⚠ From web: <series>, index <then> (<month>) / <anchor index>
    (<month>) x <anchor month> price Rs <p>" (the ⚠ marks a rate from research, for a person to look at again), source
    "web backfill", one change log line per month with who and how many."""
from foundation import audit
from rules import common
from rules.yarn_prices import WEB_BACKFILL as BACKFILL      # the dated rates' source (yarn_rate_dated.source), one place
MARK = "⚠ From web"                 # a backfilled rate's Basis begins so: a rate from research, to look at again (CLAUDE.md, 15 Dec 2026)
EARLIEST = "2017-01"                # B1: no month before it
MAX_MONTHS = 120                    # one ask: ten years of months at most
TXC = "txc.cone.coimbatore."        # the Textile Commissioner's Coimbatore cone combed series: txc.cone.coimbatore.<count>s
SERIES = {"cotton": "wpi.cotton_yarn", "polyester": "wpi.synthetic_yarn", "viscose": "wpi.viscose_yarn", "wool": "wpi.woollen_yarn",
          "pc": "wpi.pc_yarn", "pv": "wpi.pv_yarn"}
LABELS = {"wpi.cotton_yarn": "WPI cotton yarn", "wpi.synthetic_yarn": "WPI synthetic (polyester) yarn", "wpi.viscose_yarn": "WPI viscose yarn",
          "wpi.woollen_yarn": "WPI woollen yarn", "wpi.pc_yarn": "WPI polyester cotton blended yarn",
          "wpi.pv_yarn": "WPI polyester viscose blended yarn"}
SOURCES = ("wpi", "txc_note")       # B4: the readers whose kept series this rule reads

# B3: the words of a Composition (or a Yarn name) and the fibre each names
_WORDS = [
    ("cotton", ("cotton", "cot", "ctn", "bci", "supima", "giza")),
    ("cotton?", ("amsler", "slub")),     # cotton only when no other fibre is named ("Polyester slub" is polyester)
    ("polyester", ("polyester", "poly", "pes", "pet", "pfy", "psf", "dty", "fdy")),
    ("viscose", ("viscose", "rayon", "modal", "vsf")),
    ("wool", ("wool", "woollen", "woolen", "merino", "worsted")),
    ("linen", ("linen", "flax", "fft")),
    ("others", ("lyocell", "tencel", "nylon", "polyamide", "elastane", "spandex", "lycra", "silk", "hemp", "ramie", "acrylic",
                "bamboo", "jute", "cashmere", "mohair", "cupro", "acetate")),
]
_PAIRS = {"pc": {"polyester", "cotton"}, "cvc": {"polyester", "cotton"}, "pv": {"polyester", "viscose"}}


# ------------------------------------------------------------------ months
def _add(month, k):
    n = int(month[:4]) * 12 + int(month[5:7]) - 1 + k
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


def _label(month):
    from rules import yarn_prices
    return yarn_prices.label(month)


def _short(month):
    import masters
    return masters.month_label(month)


def anchor(c):
    """B1: the latest month, up to this month, with a dated rate that is neither a backfill nor a costing's Rs 1 yarn; None when none."""
    from rules import yarn_prices
    row = c.one("SELECT max(valid_from) FROM yarn_rate_dated WHERE removed_at IS NULL AND source <> ALL(%s) AND valid_from <= %s",
                ([BACKFILL, yarn_prices.COSTING], yarn_prices.this_month() + "-01"))
    return str(row[0])[:7] if row and row[0] else None


def _range(first, last, top):
    """The months asked, oldest first: first..last (last defaults to first), each from EARLIEST to the month before the anchor."""
    import masters
    try:
        first = masters.month_of(first)
        last = masters.month_of(last or first)
    except (ValueError, TypeError):
        raise common.Refused(400, "Give the months as YYYY-MM (for example 2019-03)")
    if last < first:
        first, last = last, first
    if first < EARLIEST:
        raise common.Refused(400, f"{_label(first)} is before {_label(EARLIEST)}: web indices fill months from {_label(EARLIEST)} on")
    if top is None:
        raise common.Refused(400, "No month has yarn prices yet to work back from: save or migrate this month's prices first")
    if last >= top:
        raise common.Refused(400, f"Only months before {_label(top)} (the latest month with prices) are filled from web indices; "
                                  f"{_label(last)} is not one of them")
    months, m = [], first
    while m <= last:
        months.append(m)
        m = _add(m, 1)
    if len(months) > MAX_MONTHS:
        raise common.Refused(400, f"At most {MAX_MONTHS} months at once: {len(months)} were asked")
    return months


# ------------------------------------------------------------------ the series of a yarn (B3)
def fibres(text):
    """The fibres a Composition or Yarn name names, as a set of cotton, polyester, viscose, wool, linen and others."""
    import re
    words = re.findall(r"[a-z]+", str(text or "").lower())
    out = set()
    for w in words:
        if w in _PAIRS:
            out |= _PAIRS[w]
            continue
        for fibre, names in _WORDS:
            if w in names:
                out.add(fibre)
                break
    if "cotton?" in out:            # slub / Amsler: cotton only when no other fibre is named
        out.discard("cotton?")
        if not out:
            out.add("cotton")
    return out


def kind_of(composition, name=""):
    """(kind, why): the kind of series a yarn follows (cotton, polyester, viscose, wool, pc, pv) or None with the reason (B3)."""
    f = fibres(composition) or fibres(name)
    if not f:
        return None, "Its composition names no fibre a web index follows"
    if f == {"linen"} or "linen" in f:
        return None, "Linen: no web index follows linen yarn"
    if "others" in f:
        return None, "No web index follows this fibre"
    if len(f) == 1:
        return next(iter(f)), ""
    if f == {"polyester", "cotton"}:
        return "pc", ""
    if f == {"polyester", "viscose"}:
        return "pv", ""
    return None, "No web index follows this blend"


def single_count(count, composition=""):
    """The single count in Ne of a yarn's Count ('2/80' -> 80, '40S' -> 40), for the nearest Textile Commissioner count; None."""
    import blends
    got = blends.read_count(count, composition or None)
    if not got or got.get("kind") != "Spun" or "Ne" not in str(got.get("system") or ""):
        return None
    return float(got["ne"]) * int(got.get("plies") or 1)


def _txc_counts(series):
    out = {}
    for s in series:
        if s.startswith(TXC) and s[len(TXC):-1].isdigit() and s.endswith("s"):
            out[int(s[len(TXC):-1])] = s
    return out


def _at_or_before(vals, month):
    got = [m for m in vals if m <= month]
    return max(got) if got else None


def choose(kind, single, month, top, series):
    """(series key, label) a yarn of this kind follows in month M, or (None, why): B3, the readings in `series` ({key: {month: value}})."""
    if kind == "cotton" and single:
        txc = _txc_counts(series)
        if txc:
            near = min(txc, key=lambda n: (abs(n - single), n))
            vals = series[txc[near]]
            if month in vals and _at_or_before(vals, top):
                return txc[near], f"Textile Commissioner, Coimbatore combed cotton {near}s"
    key = SERIES.get(kind)
    vals = series.get(key) or {}
    if not vals:
        return None, f"No kept reading of {LABELS[key]} (Bring in prices > Web sites: read it and keep it)"
    if month not in vals:
        first = min(vals)
        return None, (f"{LABELS[key]} has no kept reading for {_short(month)}" + (f" (its readings start {_short(first)})" if month < first else ""))
    if not _at_or_before(vals, top):
        return None, f"{LABELS[key]} has no kept reading at or before {_short(top)}"
    return key, LABELS[key]


# ------------------------------------------------------------------ the readings (B4)
def _held():
    """{series: {month: value}} kept from the sources this rule reads that are on (yarn_data.held()'s rule)."""
    import data_yarn
    from rules import yarn_data
    st = yarn_data._settings()
    on = [s for s in SOURCES if yarn_data.source_on(s, st)]
    return yarn_data.month_values(data_yarn.points(sources=on)) if on else {}


# ------------------------------------------------------------------ the proposals
def _basis(label, then, then_m, at, at_m, top, price):
    return (f"{MARK}: {label}, index {then:g} ({_short(then_m)}) / {at:g} ({_short(at_m)}) x {_short(top)} price Rs {price:g}")


def _work(c, months, series):
    """{anchor, months: [{month, label, rows: [...], counts}]}, read in c: every yarn of the list for each month (B2, B3, B5)."""
    import masters
    from rules import yarn_prices
    top = anchor(c)
    months = _range(months[0], months[-1], top) if months else []
    yr = common.get_masters()["Yarn_Rates"]
    base = {k: v for k, v in (yarn_prices._active(c, top) if top else {}).items() if v["source"] != BACKFILL}   # B1: never a backfill
    out = []
    for m in months:
        cur = yarn_prices._active(c, m)
        rows, n = [], {"proposed": 0, "kept": 0, "none": 0, "replaces": 0}
        for r in yr.to_dict("records"):
            key = str(r["Yarn key"])
            comp = yarn_prices._text(r.get("Blend"))
            count = yarn_prices._text(r.get("Count"))
            row = {"key": key, "composition": comp, "count": count, "rate": None, "series": None, "series_label": None,
                   "index_then": None, "index_then_month": None, "index_anchor": None, "index_anchor_month": None,
                   "anchor_rate": None, "why": "", "replaces": None}
            held = cur.get(key)
            a = base.get(key)
            kind, why = kind_of(comp, key)
            if held is not None and held["source"] != BACKFILL:
                row["why"] = f"Has a price in {_short(m)} already (Rs {held['rate']:g}): left as it is"
                row["held"] = held["rate"]
            elif a is None:
                row["why"] = f"No price in {_short(top)} to work back from"
            elif a["basis"].startswith("Placeholder") or masters.is_rs1(a["rate"], a["basis"]):
                row["why"] = f"Rs 1 in {_short(top)} (no price yet): nothing to work back from"
            elif kind is None:
                row["why"] = why
            else:
                skey, slabel = choose(kind, single_count(count, comp), m, top, series)
                if skey is None:
                    row["why"] = slabel
                else:
                    vals = series[skey]
                    at_m = _at_or_before(vals, top)
                    then, at = float(vals[m]), float(vals[at_m])
                    rate = float(round(a["rate"] * then / at))
                    if not 1 < rate <= yarn_prices.MAX_RATE:          # Rs 1 means no price yet: never proposed
                        row["why"] = f"The index gives Rs {rate:g}, outside Rs 2 to Rs {yarn_prices.MAX_RATE:,.0f} a kg"
                    else:
                        row.update(rate=rate, series=skey, series_label=slabel, index_then=round(then, 2), index_then_month=m,
                                   index_anchor=round(at, 2), index_anchor_month=at_m, anchor_rate=a["rate"],
                                   basis=_basis(slabel, round(then, 2), m, round(at, 2), at_m, top, a["rate"]))
                        if held is not None:
                            row["replaces"] = held["rate"]
            if row["rate"] is not None and row["replaces"] is not None and abs(row["replaces"] - row["rate"]) < 1e-9:
                row["unchanged"] = True         # a backfill already holds this figure: Save leaves it, so it is not counted
                n["kept"] += 1
            elif row["rate"] is not None:
                n["proposed"] += 1
                n["replaces"] += held is not None
            elif "held" in row:
                n["kept"] += 1
            else:
                n["none"] += 1
            rows.append(row)
        out.append({"month": m, "label": _label(m), "rows": rows, "counts": n})
    return {"anchor": top, "anchor_label": _label(top) if top else None, "months": out}


def preview(first, last=None, can_save=False):
    """GET /api/yarn-backfill?from=YYYY-MM&to=YYYY-MM (B6): what filling those months from web indices would write. Writes nothing."""
    import store
    series = _held()
    with store.get().tx() as c:
        top = anchor(c)
        months = _range(first, last, top)
        got = _work(c, months, series)
    return dict(got, earliest=EARLIEST, can_save=bool(can_save), sources_on=_sources_on(), stamp=_stamp_of(got["months"]))


def _stamp_of(months):
    """What a Save writes, as a short fingerprint: a Save sent with the dry run's stamp is refused when it would write other figures."""
    import hashlib
    import json
    todo = [(m["month"], r["key"], r["rate"]) for m in months for r in m["rows"] if r["rate"] is not None and not r.get("unchanged")]
    return hashlib.sha1(json.dumps(sorted(todo)).encode()).hexdigest()[:16]


def _sources_on():
    from rules import yarn_data
    st = yarn_data._settings()
    return [s for s in SOURCES if yarn_data.source_on(s, st)]


def save(payload, who=""):
    """POST /api/yarn-backfill (do:edit_rates, B6): {months: [YYYY-MM, ...]}: each month's proposals, worked out again under the
    dated rates' lock, written in one transaction (B5: only yarns with no dated rate, or a backfill whose figure changed)."""
    import data_dated
    import store
    from rules import yarn_prices
    p = payload if isinstance(payload, dict) else {}
    asked = p.get("months")
    if not isinstance(asked, list) or not asked:
        raise common.Refused(400, "Choose the months to fill. Nothing was saved.")
    if len(asked) > MAX_MONTHS:
        raise common.Refused(400, f"At most {MAX_MONTHS} months at once. Nothing was saved.")
    series = _held()
    st = store.get()
    written, per = 0, []
    with st.tx(write="dated") as c:
        top = anchor(c)
        months = sorted({_range(str(m), None, top)[0] for m in asked})
        entries, notes = [], []
        worked = [_work(c, [mo], series)["months"][0] for mo in months]
        if p.get("stamp") and p["stamp"] != _stamp_of(worked):
            raise common.Refused(409, "The web readings changed since the dry run: look at the figures again. Nothing was saved.")
        for got in worked:
            mo = got["month"]
            mine = [r for r in got["rows"] if r["rate"] is not None and (r["replaces"] is None or abs(r["replaces"] - r["rate"]) > 1e-9)]
            for r in mine:
                entries.append({"yarn_key": r["key"], "month": mo, "rate": r["rate"], "basis": r["basis"], "source": BACKFILL,
                                "detail": {"series": r["series"], "index_then": r["index_then"], "index_then_month": r["index_then_month"],
                                           "index_anchor": r["index_anchor"], "index_anchor_month": r["index_anchor_month"],
                                           "anchor": top, "anchor_rate": r["anchor_rate"]}})
            per.append({"month": mo, "label": got["label"], "written": len(mine), "kept": got["counts"]["kept"], "none": got["counts"]["none"]})
            if mine:
                notes.append((mo, {"anchor": top, "yarns": len(mine), "replaced": sum(1 for r in mine if r["replaces"] is not None),
                                   "series": sorted({r["series"] for r in mine})}))
        if entries:
            data_dated.add_within(c, entries, who)
            written = len(entries)
        for mo, after in notes:
            audit.record(yarn_prices.AUDIT, mo, "filled from web indices", None, dict(after, month=mo), who=who, c=c, detail={"month": mo})
    if written:
        common._cache.pop("#rates", None)
        try:
            from rules import brain
            brain.ensure("yarn prices")
        except Exception:
            pass
    return {"written": written, "anchor": top, "anchor_label": _label(top) if top else None, "months": per}
