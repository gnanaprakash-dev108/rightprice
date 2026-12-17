"""Yarn prices' In-house mill sheets, From the web and Suggestions (GP, 17 Dec 2026, "Market prices like a trading app",
stage 4; Market prices > Yarn prices, FE-Market-Yarn; tables in db/212_yarn_sheets.sql).

M1. In-house has a sheet per mill beside Standard. Standard is the month's dated yarn rates (rules/yarn_prices.py) and stays the
    one every costing reads; a mill sheet's prices never feed a costing (nothing here is read by masters, the engine or a
    costing). A mill sheet has the yarn list's yarns (Yarn_Rates: Yarn, Similar names, Composition, Count, Ne, Dye charge, as
    Standard shows them, read only here) and its own Rs/kg per yarn and month.
M2. + Create new (do:edit_rates, an Admin's alone): a mill's name, picked or typed (one sheet a mill, case and spaces
    ignored). It starts with no prices: every yarn shows "no price" (blank) until a price is saved. When "Our mills' prices"
    (the forecast's typed mill prices, yarn_point source 'mills') holds prices of a mill of that name, they are copied into the
    new sheet (one a yarn and month: the latest typed, without GST only; how many with GST were skipped is said); the
    originals stay where they are.
M3. A mill sheet's Save (do:edit_rates): {based_on: stamp, changes: [{key, rate}]}; a blank or a 1 is Rs 1, a placeholder (no
    price yet, as on Standard, dec15 P3); a figure above 0 up to Rs 20,000. A change keeps the old row, marked removed. A save
    against an older stamp is refused (409). Its upload: the mill's own template (its prices of the month, blank where none),
    each row's Rs/kg for a yarn the list finds by Yarn or a Similar name; a blank Rs/kg is skipped (no change), a typed 1 is
    Rs 1; a yarn not on the list is not taken (it is added on Standard).
M4. Every sheet (Standard too) shows, per yarn, the change % vs last month (both priced, neither Rs 1) and the last 12 months'
    prices (a sparkline).
M5. From the web: the kept readings of price sites (yarn_point source 'site', series site.<site>.<yarn>), matched to the yarn
    list by the yarn they name (detail yarn_key, else read_name) through Yarn or any Similar name (masters.find_yarn); per yarn
    and month the latest reading, its site and date, and the change % vs the reading before it (an earlier month).
M6. Suggestions: per yarn, Standard's price, each mill sheet's, the web's, and the gap % of web vs Standard; read only. "Keep
    into a mill's sheet" (do:edit_rates) copies the month's web price into the chosen mill sheet, never into Standard."""
import json
import re

import masters
import store
from foundation import audit, clock
from rules import common

AUDIT = "yarn_mill_sheet"
audit.ENTITIES.setdefault(AUDIT, "Yarn prices: a mill's sheet")
MAX_RATE = 20000.0
LOCK = 7_212_001            # the mill sheets' writers wait for each other (pg_advisory_xact_lock)
WRITE = "yarn_sheets"       # a writer of these tables: no kind's lock and no version moved (nothing is worked out again from them)
store.LOCKS_WITH.setdefault(WRITE, None)


# ------------------------------------------------------------------ months
def _yp():
    from rules import yarn_prices
    return yarn_prices


def add_months(month, k):
    n = int(month[:4]) * 12 + int(month[5:7]) - 1 + k
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


def last_12(month):
    return [add_months(month, -i) for i in range(11, -1, -1)]


def _now():
    return store._now()


def _priced(v):
    return v is not None and not masters.is_rs1(v)


def change_pct(now, before):
    """M4: the change % of a price vs an earlier one; None unless both are priced (not Rs 1)."""
    if not _priced(now) or not _priced(before):
        return None
    return round((float(now) - float(before)) / float(before) * 100.0, 2)


def with_trend(rows, month, history):
    """M4: each row given its last month's price, change % and 12 months' prices (None where none, or Rs 1).
    history: {yarn key: {month: rate}}."""
    months = last_12(month)
    prev = add_months(month, -1)
    for r in rows:
        h = history.get(r["key"], {})
        r["prev"] = h.get(prev)
        r["change"] = change_pct(r.get("rate"), r["prev"])
        r["trend"] = [h.get(m) if _priced(h.get(m)) else None for m in months]
    return rows


def standard_history(c, month):
    """{yarn key: {month: rate}} of Standard (the dated yarn rates in force) over the 12 months up to `month` and the one before."""
    first = add_months(month, -12)
    out = {}
    for key, vf, rate in c.all("SELECT yarn_key, valid_from, rate FROM yarn_rate_dated WHERE removed_at IS NULL AND valid_from >= %s "
                               "AND valid_from <= %s ORDER BY id", (first + "-01", month + "-01")):
        out.setdefault(str(key), {})[str(vf)[:7]] = float(rate)
    return out


# ------------------------------------------------------------------ the sheets
def _name(v):
    return re.sub(r"\s+", " ", str(v or "")).strip()


def sheets():
    with store.get().tx() as c:
        return [{"id": int(i), "name": n} for i, n in c.all("SELECT id, name FROM yarn_mill_sheet ORDER BY lower(name)")]


def _sheet(c, sheet_id):
    try:
        sid = int(sheet_id)
    except (TypeError, ValueError):
        raise common.Refused(404, "There is no such mill sheet")
    r = c.one("SELECT id, name FROM yarn_mill_sheet WHERE id = %s", (sid,))
    if not r:
        raise common.Refused(404, "There is no such mill sheet")
    return {"id": int(r[0]), "name": r[1]}


def mill_names():
    """Names a new sheet may be picked from: the mills with a rate card and those of Our mills' prices (typed names too)."""
    names = set()
    try:
        from rules import mill_cards
        names |= {_name(c.get("mill_name")) for c in mill_cards.cards().values() if c.get("mill_name")}
    except Exception:
        pass
    try:
        import data_yarn
        names |= {_name(p["detail"].get("mill")) for p in data_yarn.points(sources=["mills"]) if p["detail"].get("mill")}
    except Exception:
        pass
    have = {masters.name_key(s["name"]) for s in sheets()}
    return sorted((n for n in names if n and masters.name_key(n) not in have), key=str.lower)


def listing(can_edit=False):
    """GET /api/yarn-sheets: the mill sheets (Standard is not one: it is the month's dated rates)."""
    return {"sheets": sheets(), "mill_names": mill_names() if can_edit else [], "can_edit": bool(can_edit)}


def _from_our_mills(c, sid, name, who):
    """M2: Our mills' prices of a mill of this name copied into its new sheet (the latest typed per yarn and month); the yarns of
    the list only, and only prices without GST (a price with GST is not copied: the sheet holds ex-GST prices). Returns
    (how many copied, how many with GST skipped)."""
    import data_yarn
    yarns = {str(k) for k in common.get_masters()["Yarn_Rates"]["Yarn key"]}
    best, gst = {}, 0
    for p in data_yarn.points(sources=["mills"]):
        d = p["detail"]
        key = str(d.get("yarn_key") or "")
        if masters.name_key(d.get("mill")) != masters.name_key(name) or key not in yarns:
            continue
        if d.get("gst"):
            gst += 1
            continue
        k = (key, p["month"])
        rank = (p["entered_at"] or "", p["id"])
        if k not in best or rank > best[k][0]:
            best[k] = (rank, p)
    for (key, month), (_, p) in best.items():
        c.run("INSERT INTO yarn_mill_price (sheet_id, yarn_key, month, rate, basis, source, entered_by, entered_at) "
              "VALUES (%s, %s, %s, %s, %s, 'our mills', %s, %s)",
              (sid, key, month, float(p["value"]), f"Our mills' prices, entered by {p['entered_by']}", who, _now()))
    return len(best), gst


def create(payload, who=""):
    """POST /api/yarn-sheets {name} (do:edit_rates, M2)."""
    name = _name((payload if isinstance(payload, dict) else {}).get("name"))
    if not name or len(name) > 80:
        raise common.Refused(400, "Give the mill's name (up to 80 characters).")
    if masters.name_key(name) == "standard":
        raise common.Refused(400, "Standard is the yarn price sheet costings use: give a mill's name.")
    with store.get().tx(write=WRITE) as c:
        c.run("SELECT pg_advisory_xact_lock(%s)", (LOCK,))
        if c.one("SELECT 1 FROM yarn_mill_sheet WHERE name_key = %s", (masters.name_key(name),)):
            raise common.Refused(409, f"{name} has a yarn sheet already.")
        c.run("INSERT INTO yarn_mill_sheet (name, name_key, created_by, created_at) VALUES (%s, %s, %s, %s)",
              (name, masters.name_key(name), who, _now()))
        sid = int(c.one("SELECT id FROM yarn_mill_sheet WHERE name_key = %s", (masters.name_key(name),))[0])
        copied, gst = _from_our_mills(c, sid, name, who)
        audit.record(AUDIT, str(sid), "sheet created", None, {"name": name, "copied": copied, "skipped_gst": gst}, who=who, c=c)
    return {"id": sid, "name": name, "copied": copied, "skipped_gst": gst, "sheets": sheets()}


# ------------------------------------------------------------------ a mill sheet's month
def _prices(c, sid, months):
    out = {}
    for key, month, rate, basis in c.all("SELECT yarn_key, month, rate, basis FROM yarn_mill_price WHERE sheet_id = %s AND removed_at IS NULL "
                                         "AND month = ANY(%s) ORDER BY id", (sid, list(months))):
        out.setdefault(str(key), {})[month] = (float(rate), basis)
    return out


def _stamp(cur):
    import hashlib
    return hashlib.sha256(json.dumps(sorted((k, v[0], v[1]) for k, v in cur.items()), default=str).encode()).hexdigest()[:16]


def page(sheet_id, month=None, can_edit=False):
    """GET /api/yarn-sheets/{id}?month=YYYY-MM (M1, M4): every yarn of the list with this mill's Rs/kg of the month."""
    yp = _yp()
    month = yp.month_ok(month or yp.this_month())
    std = yp.page(month)            # the yarn list's columns, as Standard shows them
    months = last_12(month) + [add_months(month, -12)]
    with store.get().tx() as c:
        sh = _sheet(c, sheet_id)
        got = _prices(c, sh["id"], months)
    cur = {k: v[month] for k, v in got.items() if month in v}
    rows = []
    for r in std["rows"]:
        d = cur.get(r["key"])
        rows.append(dict(r, rate=None if d is None else d[0], basis="" if d is None else d[1], dated=d is not None,
                         placeholder=bool(d) and masters.is_rs1(d[0])))
    with_trend(rows, month, {k: {m: v[0] for m, v in ms.items()} for k, ms in got.items()})
    return {"sheet": sh, "month": month, "label": yp.label(month), "this_month": std["this_month"], "first_month": std["first_month"],
            "has_prices": bool(cur), "can_edit": bool(can_edit), "stamp": _stamp(cur),
            "counts": {"yarns": len(rows), "priced": sum(1 for r in rows if _priced(r["rate"])),
                       "rs1": sum(1 for r in rows if r["rate"] is not None and masters.is_rs1(r["rate"]))},
            "rows": rows}


def _rate(v, what):
    """M3: a blank or 1 is Rs 1 (no price yet); else above 0 up to Rs 20,000."""
    r = _yp().rate_of(v, what)
    return masters.RS1 if r is None else r


def _write(c, sid, month, key, rate, basis, source, who):
    """One price of a sheet, the one held before kept and marked removed. False when it is the same as held."""
    held = c.one("SELECT id, rate, basis FROM yarn_mill_price WHERE sheet_id = %s AND yarn_key = %s AND month = %s AND removed_at IS NULL",
                 (sid, key, month))
    if held and abs(float(held[1]) - rate) < 1e-9 and masters.is_rs1(held[1]) == masters.is_rs1(rate):
        return False
    if held:
        c.run("UPDATE yarn_mill_price SET removed_at = %s, removed_by = %s WHERE id = %s", (_now(), who, held[0]))
    c.run("INSERT INTO yarn_mill_price (sheet_id, yarn_key, month, rate, basis, source, entered_by, entered_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
          (sid, key, month, rate, basis, source, who, _now()))
    return True


def _basis(rate, how, who):
    return masters.RS1_BASIS if masters.is_rs1(rate) else f"{how} by {who or 'unknown'}, {clock.today_iso()}"


def save(sheet_id, month, payload, who=""):
    """POST /api/yarn-sheets/{id}/{month} (do:edit_rates, M3)."""
    yp = _yp()
    month = yp.month_ok(month)
    p = payload if isinstance(payload, dict) else {}
    based_on = str(p.get("based_on") or "").strip()
    changes = p.get("changes")
    if not based_on:
        raise common.Refused(400, "Give based_on: the stamp of the sheet as read. Nothing was saved.")
    if not isinstance(changes, list) or not changes or not all(isinstance(x, dict) for x in changes):
        raise common.Refused(400, "No change to save.")
    keys = {str(k) for k in common.get_masters()["Yarn_Rates"]["Yarn key"]}
    saved = 0
    with store.get().tx(write=WRITE) as c:
        c.run("SELECT pg_advisory_xact_lock(%s)", (LOCK,))
        sh = _sheet(c, sheet_id)
        cur = {k: v[month] for k, v in _prices(c, sh["id"], [month]).items()}
        if _stamp(cur) != based_on:
            raise common.Refused(409, f"{sh['name']}'s yarn prices of {yp.label(month)} have changed since they were read. Reload them; nothing was saved.")
        seen = set()
        for ch in changes:
            key = str(ch.get("key") or "").strip()
            if key not in keys:
                raise common.Refused(400, f"{key or 'A row with no yarn'} is not a yarn of the list. Nothing was saved.")
            if key in seen:
                raise common.Refused(400, f"{key} is changed twice in one save. Nothing was saved.")
            seen.add(key)
            try:
                rate = _rate(ch.get("rate"), key)
            except ValueError as e:
                raise common.Refused(400, f"{e}. Nothing was saved.")
            if _write(c, sh["id"], month, key, rate, _basis(rate, "typed", who), "typed", who):
                saved += 1
                audit.record(AUDIT, str(sh["id"]), "price saved", {"rate": (cur.get(key) or (None,))[0]},
                             {"key": key, "month": month, "rate": rate}, who=who, c=c)
    return dict(page(sh["id"], month, True), saved=saved)


def template(sheet_id, month):
    """GET /api/yarn-sheets/{id}/{month}/template (M3): the mill's own sheet of the month as an Excel file, in the table's column
    order: every yarn of the list with this mill's Rs/kg (blank where it has none), never Standard's prices."""
    import io
    import pandas as pd
    pg = page(sheet_id, month)
    yp = _yp()
    rows = [[r["key"], r["similar"], r["composition"], r["count"], r["ne"], r["rate"], r["dye"]] for r in pg["rows"]]
    who = pg["sheet"]["name"]
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        pd.DataFrame(rows, columns=yp.COLUMNS).to_excel(xw, sheet_name="Yarn prices", index=False)
        pd.DataFrame({"How to fill it": [
            f"{who}'s yarn prices for {pg['label']}: one row per yarn of the list. Only Rs/kg is read.",
            "Rs/kg: rupees a kilo, above 0 and at most Rs 20,000. 1 is Rs 1 (no price yet). Left blank, that yarn is left as it is.",
            "A yarn is found by Yarn or any Similar name; a yarn not on the list is not taken (add it on Standard first).",
            f"These prices go into {who}'s sheet only; they never feed a costing.",
            "Rows that break a rule are not taken and are listed by row number; the other rows are taken, in one save."]}).to_excel(
            xw, sheet_name="How to fill", index=False)
    return common.Download(buf.getvalue(), re.sub(r"\s+", " ", f"Yarn prices {re.sub(r'[^A-Za-z0-9 ._-]', '', who)} {pg['label']}.xlsx"))     # a safe file name


def upload(sheet_id, month, filename, data, who=""):
    """POST /api/yarn-sheets/{id}/{month}/upload (do:edit_rates, M3): the mill template's Rs/kg into a mill's sheet; a row with a
    blank Rs/kg is skipped (the held price stays), a typed 1 is Rs 1 (no price yet)."""
    yp = _yp()
    month = yp.month_ok(month)
    rows = yp.read_rows(filename, data)
    if not rows:
        raise common.Refused(400, f"{filename or 'The file'} has the headings but no yarn under them.")
    m = common.get_masters()
    taken, skipped, rejected, seen = 0, 0, [], {}
    with store.get().tx(write=WRITE) as c:
        c.run("SELECT pg_advisory_xact_lock(%s)", (LOCK,))
        sh = _sheet(c, sheet_id)
        for r in rows:
            n = r["row"]
            names = [yp._text(r["Yarn"])] + masters.similar_names(r["Similar names"])
            hits = {k for k in (masters.find_yarn(m, x) for x in names) if k is not None}
            if not hits:
                rejected.append({"row": n, "why": f"{names[0] or 'the yarn'} is not on the yarn list (add it on Standard first)"})
                continue
            if len(hits) > 1:
                rejected.append({"row": n, "why": f"its names find two yarns of the list ({', '.join(sorted(hits))})"})
                continue
            key = hits.pop()
            if key in seen:
                rejected.append({"row": n, "why": f"{key} is already in row {seen[key]} of this file"})
                continue
            if yp._blank(r["Rs/kg"]):
                seen[key] = n
                skipped += 1                # a blank Rs/kg: no change (never Rs 1 over a mill's real price)
                continue
            try:
                rate = _rate(r["Rs/kg"], "Rs/kg")
            except ValueError as e:
                rejected.append({"row": n, "why": str(e).replace("Rs/kg: the Rs/kg", "Rs/kg")})
                continue
            seen[key] = n
            _write(c, sh["id"], month, key, rate, _basis(rate, f"from {filename or 'an upload'},", who), "upload", who)
            taken += 1
        if taken:
            audit.record(AUDIT, str(sh["id"]), "prices uploaded", None, {"month": month, "taken": taken, "file": filename or ""}, who=who, c=c)
    for x in rejected:
        x["text"] = f"Row {x['row']}: {x['why']}"
    return {"taken": taken, "added": 0, "skipped": skipped, "rejected": rejected, "month": month, "label": yp.label(month), "sheet": sh}


# ------------------------------------------------------------------ From the web (M5)
def _web_points(m=None):
    """[(yarn key, point)]: the kept price sites' readings the yarn list finds (by Yarn or a Similar name)."""
    import data_yarn
    m = m or common.get_masters()
    out = []
    for p in data_yarn.points(sources=["site"]):
        d = p["detail"]
        for name in (d.get("yarn_key"), d.get("read_name")):
            key = masters.find_yarn(m, name) if name else None
            if key:
                out.append((key, p))
                break
    return out


def _site(p):
    parts = p["series"].split(".")
    return p["detail"].get("site") or (parts[1] if len(parts) >= 3 else "")


def _day(p):
    d = p["detail"]
    return str(d.get("date") or (p["entered_at"] or "")[:10] or p["month"])


def web_by_yarn(month, m=None):
    """{yarn key: {rate, site, date, prev, change, trend}}: the month's latest reading per yarn (M5)."""
    by = {}
    for key, p in _web_points(m):
        by.setdefault(key, []).append(p)
    months = last_12(month)
    out = {}
    for key, pts in by.items():
        pts.sort(key=lambda p: (p["month"], _day(p), p["id"]))
        latest = {}
        for p in pts:
            latest[p["month"]] = p
        now = latest.get(month)
        if now is None:
            continue
        earlier = [p for p in pts if p["month"] < month]
        prev = earlier[-1] if earlier else None
        out[key] = {"rate": now["value"], "site": _site(now),
                    "date": _day(now), "prev": prev["value"] if prev else None, "prev_month": prev["month"] if prev else None,
                    "change": change_pct(now["value"], prev["value"] if prev else None),
                    "trend": [latest[x]["value"] if x in latest and _priced(latest[x]["value"]) else None for x in months]}
    return out


def web_page(month=None):
    """GET /api/yarn-web?month=YYYY-MM (M5): the yarns with a web reading in the month, as the yarn list shows them."""
    yp = _yp()
    month = yp.month_ok(month or yp.this_month())
    m = common.get_masters()
    std = yp.page(month)
    web = web_by_yarn(month, m)
    rows = []
    for r in std["rows"]:
        w = web.get(r["key"])
        if w:
            rows.append({k: r[k] for k in ("key", "similar", "composition", "count", "ne", "dye")} | w)
    return {"month": month, "label": yp.label(month), "this_month": std["this_month"], "first_month": std["first_month"],
            "has_prices": bool(rows), "counts": {"yarns": len(rows)}, "rows": rows}


# ------------------------------------------------------------------ Suggestions (M6)
def suggestions(month=None, can_edit=False):
    """GET /api/yarn-suggestions?month=YYYY-MM: per yarn, Standard's, each mill sheet's and the web's price, and web vs Standard."""
    yp = _yp()
    month = yp.month_ok(month or yp.this_month())
    std = yp.page(month)
    m = common.get_masters()
    web = web_by_yarn(month, m)
    sh = sheets()
    with store.get().tx() as c:
        mill = {s["id"]: {k: v[month][0] for k, v in _prices(c, s["id"], [month]).items() if month in v} for s in sh}
    rows = []
    for r in std["rows"]:
        w = web.get(r["key"])
        mills = {str(s["id"]): mill[s["id"]].get(r["key"]) for s in sh}
        if r["rate"] is None and w is None and not any(v is not None for v in mills.values()):
            continue
        rows.append({"key": r["key"], "similar": r["similar"], "composition": r["composition"], "count": r["count"],
                     "standard": r["rate"], "standard_placeholder": r["placeholder"], "mills": mills,
                     "web": None if w is None else w["rate"], "web_site": None if w is None else w["site"],
                     "web_date": None if w is None else w["date"],
                     "gap": None if w is None else change_pct(w["rate"], r["rate"])})
    return {"month": month, "label": yp.label(month), "this_month": std["this_month"], "first_month": std["first_month"],
            "sheets": sh, "can_edit": bool(can_edit), "has_prices": bool(rows), "rows": rows}


def keep_web(payload, who=""):
    """POST /api/yarn-suggestions/keep {month, key, sheet} (do:edit_rates, M6): the month's web price of a yarn into a mill's
    sheet (never Standard)."""
    yp = _yp()
    p = payload if isinstance(payload, dict) else {}
    month = yp.month_ok(p.get("month"))
    key = str(p.get("key") or "").strip()
    if str(p.get("sheet") or "").strip().lower() in ("", "standard"):
        raise common.Refused(400, "Web prices are kept into a mill's sheet only, never into Standard. Choose a mill's sheet.")
    w = web_by_yarn(month).get(key)
    if w is None:
        raise common.Refused(404, f"{key or 'That yarn'} has no web price in {yp.label(month)}.")
    with store.get().tx(write=WRITE) as c:
        c.run("SELECT pg_advisory_xact_lock(%s)", (LOCK,))
        sh = _sheet(c, p.get("sheet"))
        rate = float(w["rate"])
        wrote = _write(c, sh["id"], month, key, rate, f"Web price, {w['site']} {w['date']}, kept by {who or 'unknown'} {clock.today_iso()}", "web", who)
        if wrote:
            audit.record(AUDIT, str(sh["id"]), "web price kept", None, {"key": key, "month": month, "rate": rate, "site": w["site"]}, who=who, c=c)
    return {"kept": bool(wrote), "sheet": sh, "key": key, "month": month, "rate": rate}
