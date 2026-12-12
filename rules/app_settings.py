"""The app's own settings that are not rates (GP's decision of 30 Nov 2026): the thresholds of Right cost's trust flag
("Tool unsure: ..."). GP was not sure of the build session's 1.5 times and asked to "keep all as in setting": each is a
setting an admin or a rates editor changes on Rates and settings > Calculation settings, kept through store.py (the app_setting
table), with who changed it and when. A setting never changed holds its default.

No costing number or rate rests on these: the trust thresholds decide only whether a verdict is shown as Firm or as Tool
unsure, and so which rupees are counted in the firm totals. (Freight, GP 1 Dec 2026, is a table of rates by lane: rules/freight.py.)"""
from rules import common
import store

# name: (default, kind, lowest, highest, what it is, the unit said after it)
DEFS = {
    "trust_group_far": (1.5, float, 1.05, 10.0,
                        "A Fab group's cheapest purchase in the last 12 months at least this many times the should-cost "
                        "marks the row \"Tool unsure: its Fab group always paid far more\"", "times the should-cost"),
    "trust_group_orders": (3, int, 1, 100,
                           "... counted only when the group's purchases are on at least this many separate orders", "orders"),
    "trust_gap_pct": (30.0, float, 1.0, 1000.0,
                      "A price more than this far above should-cost, on a fabric whose Fab group has few purchases (below), marks "
                      "the row \"Tool unsure: few purchases behind a large gap\"", "% above should-cost"),
    "trust_gap_purchases": (3, int, 1, 100,
                            "... where the Fab group has fewer than this many purchases in the last 12 months", "purchases"),
    # the cold review of 2 Dec 2026: "priced well above the group" ignores trivial overages; a bulk price far off its group's
    # (a typing slip: 88 m at Rs 3,448 a metre) is held apart from the medians and ranges
    "above_min_pct": (1.0, float, 0.0, 50.0,
                      "A purchase counts as priced well above its Fab group only when it is at least this far above the top of the "
                      "group's price range ...", "% above the top of the range"),
    "above_min_rs": (1.0, float, 0.0, 100.0, "... and at least this many rupees a metre above it", "Rs a metre"),
    "outlier_far": (3.0, float, 1.5, 20.0,
                    "A bulk price this many times its Fab group's median, or under its median divided by this, is held apart as "
                    "implausible (a typing slip): listed, never in a median, a range or a verdict", "times the group's median"),
}
BASIS_WORDS = "Prices paid include freight and exclude GST"
FREIGHT_NOT_SET = "Freight not set: the difference includes freight"
# (freight is a table of rates by lane since 1 Dec 2026, rules/freight.py: Rates and settings > Freight charges; no setting of its own here)


def freight():
    """{set, words}: whether freight rates are entered (by lane: rules/freight.py, GP 1 Dec 2026), and how a page says the
    basis of a comparison of a price paid with should-cost."""
    from rules import freight as fr
    return fr.words()


def kg_per_m(gsm, width_in):
    """A fabric's weight a metre in kg (GP, 1 Dec 2026): GSM x its finished width in metres / 1000."""
    try:
        return float(gsm) * float(width_in) * 0.0254 / 1000 if gsm and width_in else None
    except (TypeError, ValueError):
        return None


def freight_line(kg_m, per_kg, older_from=None):
    """The freight in a price paid, a metre, as the cost break-up shows it: {kg_per_m, rate, amount, text, older_from}, or
    None while no rate is set (a rate of 0 is a rate: Rs 0.00). older_from: the day of a lane's first rate that also covers
    invoices before it (GP, 2 Dec 2026), said in the line."""
    if per_kg is None or kg_m is None:
        return None
    amount = round(kg_m * per_kg, 2)
    old = f" (rate from {_day(older_from)}, used for older invoices)" if older_from else ""
    return {"kg_per_m": round(kg_m, 3), "rate": per_kg, "amount": amount, "older_from": older_from,
            "text": f"Freight: {kg_m:.3f} kg/m \u00d7 Rs {per_kg:,.2f}/kg = Rs {amount:,.2f}/m{old}"}


def _day(iso):
    """'2026-04-01' -> '01 Apr 26', as the pages write a day (rules/common.py)."""
    return common._day(iso)
DEFAULTS = {k: d[0] for k, d in DEFS.items()}
WHO_MAY = "do:edit_rates"       # an admin or a rates editor (rules/access.py)

_memo = {"key": None, "val": None}


def _held():
    try:
        return store.get().read_settings()
    except store.StoreUnavailable:
        return {}


def version():
    try:
        return store.get().version("settings")
    except store.StoreUnavailable:
        return None


def values():
    """Each setting's value in use: what was set, else the default. Read again only when the settings change."""
    v = version()
    if _memo["key"] == v and _memo["val"] is not None:
        return dict(_memo["val"])
    held = _held()
    out = {k: DEFS[k][1](held[k]["value"]) if k in held else DEFAULTS[k] for k in DEFS}
    _memo.update(key=v, val=out)
    return dict(out)


def view():
    """For the settings page: each setting with its value, default, limits, words, and who set it when; the last changes."""
    held = _held()
    try:
        log = store.get().read_setting_log(limit=30)
    except store.StoreUnavailable:
        log = []
    now = values()
    return {"settings": [{"name": k, "value": now[k], "default": d[0], "integer": d[1] is int, "min": d[2], "max": d[3],
                          "what": d[4], "unit": d[5], "at": (held.get(k) or {}).get("at"), "by": (held.get(k) or {}).get("by")}
                         for k, d in DEFS.items()],
            "log": [e for e in log if e["name"] in DEFS], "who_may": WHO_MAY}


def change(payload: dict, who: str = ""):
    """{"values": {name: value}}: each checked against its limits; all or none are kept. Answers view() after it."""
    vals = payload.get("values") if isinstance(payload, dict) else None
    if not isinstance(vals, dict) or not vals:
        raise common.Refused(400, "Nothing to change: give the settings and their values")
    clean = {}
    for k, v in vals.items():
        if k not in DEFS:
            raise common.Refused(400, f"There is no setting '{str(k)[:40]}'")
        default, kind, lo, hi, _, unit = DEFS[k]
        from rules.rates import typed_number          # one rule for a typed figure (commas only as real grouping, a plain decimal)
        x = typed_number(v)
        if x is None:
            raise common.Refused(400, f"{k}: a number, please")
        x = float(x)
        if kind is int and x != int(x):
            raise common.Refused(400, f"{k}: a whole number, please")
        if not lo <= x <= hi:
            raise common.Refused(400, f"{k}: from {lo:g} to {hi:g} {unit}")
        clean[k] = int(x) if kind is int else round(x, 4)
    store.get().change_settings(clean, who=who)
    _memo.update(key=None, val=None)
    return view()
