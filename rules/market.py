"""Market prices like a trading app (GP, 17 Dec 2026, stage 3): one set of figures for the Dashboard (Market prices ›
Dashboard), the bell's "Market today" strip and the 7 AM message (rules/notify.py reads figures() from here), so the three
always agree.

- Yarn: a yarn's price is the Standard sheet's month price, the yarn's dated rate of the month (Yarn prices by month,
  rules/yarn_prices.py, read through data_dated.table()), the latest month with a price up to this month; a yarn with no
  dated rate yet carries the yarn master's rate (Yarn_Rates' Rate Rs/kg, which R2 keeps equal to that latest month). Its
  change ("Today %") is against the month with a price before it, labelled by the months between them (1M for last month).
  A Rs 1 placeholder is no price: never a point of a line, and a yarn with nothing else is marked placeholder.
- Cotton: each variety of the rate master's Cotton_Prices (Shankar-6 first), its change against its previous reading.
- Exchange rates: the daily FBIL rates (rules/fx_daily.py, ECB's backup where FBIL's is missing), their change against the
  working day before (1D); a currency with no daily rate carries its latest month's rate (rules/fx.py), with no change.
- Market changes (GP, 18 Dec 2026): the bell's list of every change of these same series in the last month (changes()):
  each new USD/EUR daily rate, each kept cotton reading and each yarn month price that differs from the one before it.
- The strip ("Market today"): USD, EUR, Shankar-6 and one yarn, the person's first yarn picked for the 7 AM message, else
  the first yarn with a price.

Reads prices only: nothing here writes, changes a rate or a verdict."""
import datetime as dt

import pandas as pd

from foundation import clock
from rules import common

OLD_DAYS = 7            # a cotton or currency figure older than this shows its date (the 7 AM message's rule)
STRIP_FX = ("USD", "EUR")
SHANKAR = "cotton:Shankar-6"


def _iso(v):
    v = common.clean(v)
    try:
        return dt.date.fromisoformat(str(v)[:10]).isoformat() if v else None
    except ValueError:
        return None


def _old(day, today):
    """The date shown beside a figure older than OLD_DAYS ("24 Jun", "24 Jun 2025"), else None."""
    if (today - day).days <= OLD_DAYS:
        return None
    return f"{day.day} {day:%b}" + (f" {day.year}" if day.year != today.year else "")


def _months_between(a, b):
    return (int(b[:4]) * 12 + int(b[5:7])) - (int(a[:4]) * 12 + int(a[5:7]))


def span_label(a, b, monthly=False):
    """The range a change is over, as a trading app writes it: 1D, 1W, 1M, 3M ... (b after a, both ISO dates)."""
    if not a or not b:
        return None
    if monthly:
        return f"{max(1, _months_between(a[:7], b[:7]))}M"
    days = (dt.date.fromisoformat(b[:10]) - dt.date.fromisoformat(a[:10])).days
    if days <= 4:
        return "1D"
    if days <= 10:
        return "1W"
    return f"{max(1, round(days / 30.44))}M"


def _item(kind, key, name, unit, points, monthly=False, **extra):
    """One series: its points [[ISO date, value]] oldest first, the last value, its change and % against the one before."""
    last = points[-1] if points else None
    prev = points[-2] if len(points) > 1 else None
    change = round(last[1] - prev[1], 4) if last and prev else None
    out = {"id": f"{kind}:{key}", "kind": kind, "name": name, "unit": unit, "points": points,
           "value": last[1] if last else None, "date": last[0] if last else None,
           "prev": prev[1] if prev else None, "prev_date": prev[0] if prev else None, "change": change,
           "pct": round(change / prev[1] * 100, 2) if prev and prev[1] else None,
           "span": span_label(prev[0], last[0], monthly) if prev else None}
    out.update(extra)
    return out


# ------------------------------------------------------------------ the three groups
def yarns():
    """Every yarn of the yarn master, in its order: its month prices (Standard sheet), the latest, its change vs the month before."""
    import data_dated
    import masters
    from rules import yarn_prices
    this = yarn_prices.this_month()
    dated = data_dated.table()
    out = []
    for _, y in common.get_masters()["Yarn_Rates"].iterrows():
        key = str(y.get("Yarn key") or "").strip()
        if not key:
            continue
        rate = common.clean(pd.to_numeric(y.get("Rate Rs/kg"), errors="coerce"))
        pts = [[m + "-01", float(r["rate"])] for m, r in sorted((dated.get(key) or {}).items())
               if m <= this and r.get("rate") is not None and not masters.is_rs1(r["rate"])]
        placeholder = not pts and (rate is None or masters.is_rs1(rate))
        if not pts and rate is not None:            # no month price yet: the yarn master's rate, as Yarn prices shows it
            pts = [[_iso(y.get("Rate date")) or this + "-01", float(rate)]]
        if not pts:
            continue
        blend, count = str(y.get("Blend") or "").strip(), str(y.get("Count") or "").strip()
        out.append(_item("yarn", key, key, "Rs/kg", pts, monthly=True, blend=blend, count=count, placeholder=bool(placeholder),
                         sub=" · ".join(x for x in (blend, count) if x)))
    return out


def cottons():
    """Each cotton variety of the rate master's cotton prices (Shankar-6 first): its readings and its change vs the one before."""
    cot = common.get_masters()["Cotton_Prices"].copy()
    if not len(cot):
        return []
    if "Variety" not in cot.columns:
        cot["Variety"] = "Shankar-6"
    cot = cot.assign(Date=pd.to_datetime(cot["Date"], errors="coerce"), Price=pd.to_numeric(cot["Price"], errors="coerce"))
    cot = cot.dropna(subset=["Date", "Price"]).sort_values("Date", kind="stable")
    groups = {}
    for _, r in cot.iterrows():
        g = groups.setdefault(common.cotton_variety(r.get("Variety")), {"pts": {}, "unit": "", "source": ""})
        g["pts"][r["Date"].date().isoformat()] = float(r["Price"])        # a day read twice: the later row
        g["unit"], g["source"] = str(r.get("Unit") or ""), str(r.get("Source") or "")
    order = sorted(groups, key=lambda k: (k != "Shankar-6", k.lower()))
    out = []
    for k in order:
        g = groups[k]
        unit = "Rs/candy" if "candy" in g["unit"].lower() or not g["unit"] else g["unit"]
        out.append(_item("cotton", k, k, unit, [[d, v] for d, v in sorted(g["pts"].items())], sub=unit))
    return out


def currencies():
    """USD and EUR from the daily rates (FBIL; ECB's backup where FBIL's is missing), every other currency its latest month's rate."""
    from rules import fx, fx_daily
    daily = fx_daily.daily()
    out = []
    for cur in fx_daily.CURRENCIES:
        mine = [r for r in daily if r["currency"] == cur]
        if mine:
            out.append(_item("fx", cur, cur, "Rs", [[r["day"], r["rate"]] for r in mine], sub="FBIL" if mine[-1]["source"] == fx_daily.FBIL else "ECB backup",
                             source=mine[-1]["source"], daily=True))
    have = {i["name"] for i in out}
    months = {}
    for (cur, month), r in fx.table().items():
        if cur and cur not in have:
            months.setdefault(cur, []).append([month[:7] + "-01", float(r["rate"])])
    for cur in sorted(months):
        pts = sorted(months[cur])
        item = _item("fx", cur, cur, "Rs", pts, monthly=True, sub="month's rate", daily=False)
        item.update(change=None, pct=None, span=None)          # a month's rate: no change shown
        out.append(item)
    return out


def mill_prices():
    """Our mills' prices (Yarn forecast's table, rules/yarn_data.prices), the latest month's per mill: {yarn key: [{mill, rate, month, pct}]}."""
    try:
        from rules import yarn_data
        rows = yarn_data.prices("mills")["rows"]
    except Exception:
        return {}
    by = {}
    for r in sorted(rows, key=lambda r: r["month"]):
        if r.get("yarn_key") and r.get("mill") and r.get("rate") is not None:
            by.setdefault(r["yarn_key"], {}).setdefault(r["mill"], []).append((r["month"], float(r["rate"])))
    out = {}
    for key, mills in by.items():
        last = max(v[-1][0] for v in mills.values())
        rows_ = []
        for mill, vals in mills.items():
            if vals[-1][0] != last:
                continue
            prev = vals[-2][1] if len(vals) > 1 else None
            rows_.append({"mill": mill, "rate": vals[-1][1], "month": last, "pct": round((vals[-1][1] / prev - 1) * 100, 2) if prev else None})
        out[key] = sorted(rows_, key=lambda r: r["rate"])
    return out


# ------------------------------------------------------------------ the strip and the 7 AM figures
def strip_ids(groups, picks=None):
    """Market today's four: USD, EUR, Shankar-6, and the person's first yarn picked (else the first yarn with a price)."""
    have = {i["id"] for g in groups.values() for i in g}
    ids = [f"fx:{c}" for c in STRIP_FX if f"fx:{c}" in have] + ([SHANKAR] if SHANKAR in have else [])
    yarn = next((p for p in (picks or []) if p.startswith("yarn:") and p in have), None)
    yarn = yarn or next((i["id"] for i in groups.get("yarn", []) if not i.get("placeholder")), None)
    return ids + ([yarn] if yarn else [])


def _picks(email):
    if not email:
        return None
    try:
        import store
        from rules import notify
        with store.get().tx() as c:
            return notify.picks_of(c, email)
    except Exception:
        return None


def dashboard(email=None, view=None, spark=40):
    """GET /api/market: {as_of, today (the strip's ids), groups: {yarn, cotton, fx}: [series]}, and our mills' prices by yarn.
    view="today": the strip only, each with its last `spark` points (the bell). view="cotton": the cotton series alone (Cotton prices)."""
    if view == "cotton":
        return {"as_of": clock.now_india().isoformat(timespec="minutes"), "groups": {"cotton": cottons()}}
    groups = {"yarn": yarns(), "cotton": cottons(), "fx": currencies()}
    ids = strip_ids(groups, _picks(email))
    by = {i["id"]: i for g in groups.values() for i in g}
    out = {"as_of": clock.now_india().isoformat(timespec="minutes"), "today": ids}
    if view == "today":
        out["items"] = [dict(by[i], points=by[i]["points"][-spark:]) for i in ids]
        return out
    out["groups"] = groups
    out["mills"] = mill_prices()
    return out


CHANGE_DAYS = 31        # Market changes: the last month's
CHANGE_MAX = 400        # every yarn of the master can change on the 1st: the cap only guards the sheet's length


_changes_memo = {}         # (today, days) -> (when, what it rests on, the answer): the bell asks at every page start
CHANGES_FRESH = 60        # seconds: the daily exchange rates are read at most every half hour


def changes(today=None, days=CHANGE_DAYS):
    """changes_now(), kept a minute for the same rates and dated yarn rates (each page's start asks it for the bell's dot)."""
    import time
    import data_dated
    key = (today, days)
    rests = (common.rates_key(), data_dated.version())
    hit = _changes_memo.get(key)
    if hit and hit[1] == rests and time.monotonic() - hit[0] < CHANGES_FRESH:
        return hit[2]
    got = changes_now(today, days)
    if len(_changes_memo) > 8:
        _changes_memo.clear()
    _changes_memo[key] = (time.monotonic(), rests, got)
    return got


def changes_now(today=None, days=CHANGE_DAYS):
    """Market changes (GP, 18 Dec 2026): {changes: [{id, kind, name, unit, date, old, new, change, pct}] newest first, newest,
    sig (a fingerprint of every change: the bell's dot shows when it differs from the one last seen, so an older-dated change
    or a price corrected in place lights it too)}.
    Every consecutive pair of a series' points whose value differs, the newer point inside the window: a daily rate or a
    cotton reading within `days` days, a yarn month price of this month or the month before. A month-rate currency (no
    daily rate) is left out, as the Dashboard shows it no change; a Rs 1 placeholder is never a point (yarns())."""
    import masters
    today = today or clock.today_india()
    since = (today - dt.timedelta(days=days)).isoformat()
    first = today.replace(day=1)
    since_month = (first - dt.timedelta(days=1)).replace(day=1).isoformat()
    series = yarns() + cottons() + [i for i in currencies() if i.get("daily")]
    out = []
    for i in series:
        start = since_month if i["kind"] == "yarn" else since
        pts = i["points"]
        for (d0, v0), (d1, v1) in zip(pts, pts[1:]):
            if d1 < start or d1 > today.isoformat() or v0 is None or v1 is None or abs(v1 - v0) < 1e-9 or (i["kind"] == "yarn" and (masters.is_rs1(v0) or masters.is_rs1(v1))):
                continue
            change = round(v1 - v0, 4)
            out.append({"id": f"{i['id']}:{d1}", "kind": i["kind"], "name": i["name"], "unit": i["unit"], "date": d1,
                        "old": v0, "new": v1, "change": change, "pct": round(change / v0 * 100, 2) if v0 else None})
    order = {"fx": 0, "cotton": 1, "yarn": 2}
    out.sort(key=lambda c: (c["date"], -order[c["kind"]]), reverse=True)
    import hashlib
    sig = hashlib.sha1("|".join(f"{c['id']}={c['new']}" for c in out).encode()).hexdigest()[:16] if out else None
    return {"changes": out[:CHANGE_MAX], "newest": out[0]["date"] if out else None, "sig": sig}


def figures(today=None):
    """Every figure the 7 AM message may carry, from the Dashboard's series (one rule for both): {pick: {name, kind, value,
    date, pct, span, label (the date shown when old), blend, count, daily}}, in the yarn master's order, then the cotton
    varieties, then the currencies."""
    today = today or clock.today_india()
    out = {}
    for i in yarns():
        if i.get("placeholder"):        # Rs 1: no price yet, never a figure of the 7 AM message
            continue
        out[i["id"]] = {"name": i["name"], "kind": "yarn", "value": i["value"], "date": i["date"], "pct": i["pct"], "span": i["span"],
                        "blend": i["blend"], "count": i["count"]}
    for i in cottons():
        d = dt.date.fromisoformat(i["date"])
        out[i["id"]] = {"name": i["name"], "kind": "cotton", "value": i["value"], "date": i["date"], "pct": i["pct"], "span": i["span"],
                        "label": _old(d, today), "unit": i["unit"]}
    for i in currencies():
        d = dt.date.fromisoformat(i["date"])
        if i.get("daily"):
            label = _old(d, today)
        else:          # a month's rate: its month when that month ended more than a week ago
            y, mo = d.year, d.month
            end = dt.date(y + (mo == 12), mo % 12 + 1, 1) - dt.timedelta(days=1)
            label = (f"{d:%b}" + (f" {y}" if y != today.year else "")) if (today - min(end, today)).days > OLD_DAYS else None
        out[i["id"]] = {"name": i["name"], "kind": "fx", "value": i["value"], "date": i["date"], "pct": i["pct"], "span": i["span"],
                        "daily": bool(i.get("daily")), "label": label}
    return out
