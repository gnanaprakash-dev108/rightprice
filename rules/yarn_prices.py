"""Yarn prices by month (GP, 14 Dec 2026; Market prices > Yarn prices, FE-Market-Yarn): one yarn list, a price per month.

R1. The yarns (Yarn key, Similar names, Blend = Composition, Count, Count Ne (resultant), Dye charge) are the rate master's
    Yarn_Rates, one list for every month; Dye charge is per yarn (D1), used in no costing yet. Each month's Rs/kg is the dated
    rate of that yarn and month (yarn_rate_dated, data_dated.py). A month "has prices" when any yarn has a dated rate in it;
    a yarn with none that month comes back with its rate null (a costing of that month uses today's rate and says so).
R2. Saving the current month also writes Yarn_Rates' Rate Rs/kg, in one rate version, so quotes, Create cost and Right cost
    read the yarn master as before. Saving a past month writes only its dated rates (and the list's own columns when they
    changed). Both in one transaction, under the rate master's lock.
R3. A blank Rs/kg (typed, uploaded, migrated) is saved as Rs 1 with Basis "Placeholder: no price yet (Rs 1)" (masters.RS1_BASIS):
    every costing on it says Ask break-up. A month's price is above 0 and at most Rs 20,000 a kg (the market file's Rs 50 to
    Rs 5,000 limit, rules/dated.py RATE_LIMITS, is for loading that file only).
R4. A warp or weft yarn a costing names that no Yarn key or Similar name finds is added to the list (masters.AUTO_YARN, set
    here): Yarn key = the name as written, Composition and Count read as rules/yarn_list.py reads them (blends.read_count,
    D11-D13), Ne from the count, Rs 1 in the current month, Basis "Placeholder: added by a costing (<who>, <date>), Rs 1". The
    costing runs on it at once; the yarns one run adds are written together (flush: one rate version), after the request (or
    the background run) that named them. A name whose count does not read is not added: the costing says "not on the list".
R5. Similar names: ";" between them, matched ignoring case and spaces, wherever a yarn is looked up by name
    (masters.find_yarn). A save or upload that would give one name to two yarns, or make another yarn's key a Similar name,
    is refused naming the names (masters.name_clashes).
R6. Migrate copies every yarn's Rs/kg of a month with prices into a month with none, in one transaction (and Yarn_Rates when the
    target is the current month), Basis "Copied from <Month YYYY>: <its basis>" (a placeholder stays one: "Placeholder: copied
    from ..."), recorded in the change log with who, from which month and how many yarns.
First fill (GP, 14 Dec 2026): when no month has prices from this page, the current month is filled once from today's Yarn_Rates
(the same figures; a yarn with Rs/kg blank becomes Rs 1, R3), recorded in the change log (first_fill, at every start)."""
import calendar
import contextvars
import hashlib
import io
import json
import os
import re
import threading

import pandas as pd

import blends
import data_dated
import masters
import store
import yarn_seed
from foundation import audit, clock, context
from rules import common
from rules import uploads as upload_log

FIRST_MONTH = "2010-01"
MAX_RATE = 20000.0
DYED, TBA = "Dyed yarn", yarn_seed.DYE_TBA
COLUMNS = ["Yarn", "Similar names", "Composition", "Count", "Resultant count in Ne", "Rs/kg", "Dye charge"]
REQUIRED = ["Yarn", "Composition", "Count", "Resultant count in Ne", "Dye charge"]      # Y7: all but Similar names and Rs/kg
# the ways this page writes a dated rate (data_dated source): first_fill runs only while none is held
SOURCES = ("yarn prices", "migrated", "first fill", "costing")
AUDIT = "yarn_prices_month"
audit.ENTITIES.setdefault(AUDIT, "Yarn prices by month")
LIMIT = 5 * 1024 * 1024


# ------------------------------------------------------------------ months
def this_month():
    return masters.month_of(clock.today_india())


def label(month):
    """'2026-12' -> 'December 2026'."""
    return f"{calendar.month_name[int(month[5:7])]} {month[:4]}"


def month_ok(month, what="Month"):
    """A month a price may be for: YYYY-MM, from January 2010 to this month (D2: no month still to come)."""
    try:
        month = masters.month_of(month)
    except ValueError:
        raise common.Refused(400, f"{what}: give the month as YYYY-MM (for example 2026-12)")
    if month > this_month():
        raise common.Refused(400, f"{what}: {label(month)} is still to come; prices are for this month or an earlier one")
    if month < FIRST_MONTH:
        raise common.Refused(400, f"{what}: {label(month)} is before {label(FIRST_MONTH)}")
    return month


# ------------------------------------------------------------------ cells
def _blank(v):
    return v is None or (isinstance(v, float) and v != v) or str(v).strip() in ("", "nan", "None")


def _text(v):
    return "" if _blank(v) else re.sub(r"\s+", " ", str(v)).strip()


def _number(v):
    """A number typed or read (Indian commas allowed), None when blank, 'bad' when not a number."""
    if _blank(v):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").strip())
    except ValueError:
        return "bad"


def rate_of(v, what):
    """R3: a month's Rs/kg: a number above 0 and at most Rs 20,000; blank is Rs 1 (None back: the caller writes the placeholder)."""
    n = _number(v)
    if n is None:
        return None
    if n == "bad" or not 0 < n <= MAX_RATE:
        raise ValueError(f"{what}: the Rs/kg must be a number above 0 and at most Rs {MAX_RATE:,.0f} a kg (blank is Rs 1, no price yet)")
    return round(n, 2)


def dye_of(v, what):
    """D1 / Y7: a Dye charge is a Rs/kg figure, "Dyed yarn" or "To be added" (blank: To be added)."""
    t = _text(v)
    if not t or t.lower() == TBA.lower():
        return TBA
    if t.lower() == DYED.lower():
        return DYED
    n = _number(t)
    if n == "bad" or n is None or not 0 <= n <= MAX_RATE:
        raise ValueError(f"{what}: the Dye charge must be a Rs/kg figure, \"{DYED}\" or \"{TBA}\"")
    return f"{n:g}"


def _dye_shown(v):
    return TBA if _blank(v) else (f"{v:g}" if isinstance(v, float) else str(v))


def _similar_text(v):
    return "; ".join(masters.similar_names(v))


# ------------------------------------------------------------------ reading a month
def _active(c, month):
    """{yarn key: row} of the month's dated rates in force, read in c."""
    got = c.all("SELECT yarn_key, rate, basis, source, detail FROM yarn_rate_dated WHERE valid_from = %s AND removed_at IS NULL "
                "ORDER BY id", (month + "-01",))
    out = {}
    for key, rate, basis, source, detail in got:
        try:
            d = json.loads(detail or "{}")
        except ValueError:
            d = {}
        out[str(key)] = {"rate": float(rate), "basis": str(basis), "source": str(source), "detail": d}
    return out


def _stamp(yr, cur):
    """A short fingerprint of the yarn list and the month's prices: a save made against an older one is refused (409)."""
    val = [[str(r["Yarn key"]), _similar_text(r.get("Similar names")), _text(r.get("Blend")), _text(r.get("Count")),
            common.clean(pd.to_numeric(r.get("Count Ne (resultant)"), errors="coerce")), _dye_shown(r.get("Dye charge"))]
           for r in yr.to_dict("records")]
    val += [[k, v["rate"], v["basis"]] for k, v in sorted(cur.items())]
    return hashlib.sha256(json.dumps(val, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _rows(yr, cur):
    out = []
    for r in yr.to_dict("records"):
        key = str(r["Yarn key"])
        d = cur.get(key)
        ne = pd.to_numeric(r.get("Count Ne (resultant)"), errors="coerce")
        out.append({"key": key, "similar": _similar_text(r.get("Similar names")), "composition": _text(r.get("Blend")),
                    "count": _text(r.get("Count")), "ne": None if pd.isna(ne) else round(float(ne), 2),
                    "rate": None if d is None else d["rate"], "dye": _dye_shown(r.get("Dye charge")),
                    "basis": "" if d is None else d["basis"], "placeholder": bool(d) and d["basis"].startswith("Placeholder"),
                    "dated": d is not None})
    return out


def page(month=None, can_edit=False):
    """GET /api/yarn-prices?month=YYYY-MM: the month's table (Y2, Y3): every yarn of the list with that month's Rs/kg."""
    month = month_ok(month or this_month())
    m = common.get_masters()
    yr = m["Yarn_Rates"]
    with store.get().tx() as c:
        cur = _active(c, month)
        months = data_dated.months_with_rates(c)
    rows = _rows(yr, cur)
    copied = [v["detail"].get("copied_from") for v in cur.values() if v["source"] == "migrated" and v["detail"].get("copied_from")]
    copied_from = max(set(copied), key=copied.count) if copied else None
    return {"month": month, "label": label(month), "this_month": this_month(), "first_month": FIRST_MONTH,
            "has_prices": bool(cur), "copied_from": label(copied_from) if copied_from else None, "can_edit": bool(can_edit),
            "stamp": _stamp(yr, cur),
            "nearest": {"earlier": max((x for x in months if x < month), default=None), "later": min((x for x in months if month < x <= this_month()), default=None)},
            "counts": {"yarns": len(rows), "rs1": sum(1 for r in rows if r["rate"] is not None and masters.is_rs1(r["rate"], r["basis"]))},
            "rows": rows}


# ------------------------------------------------------------------ writing: one transaction, under the rate master's lock
def _object(yr):
    yr = yr.copy()
    for col in ("Blend", "Count", "Rate date", "Basis", yarn_seed.SIMILAR, yarn_seed.DYE):
        if col in yr.columns:
            yr[col] = yr[col].astype(object).where(yr[col].notna(), None)
    for col in ("Rate Rs/kg", "Count Ne (resultant)"):
        yr[col] = pd.to_numeric(yr[col], errors="coerce").astype(float)
    return yr


def _commit(month, build, who, reason):
    """build(yarn list, the month's dated rates in force, stamp) -> (the new yarn list or None, dated entries, audit lines, out),
    run on the latest rate version inside one transaction that holds the rate master's lock and the dated rates' lock: the yarn
    list (one new rate version) and the month's prices are written together or not at all."""
    st = store.get()
    version = None
    with st.tx(write="rates") as c:
        c.run("SELECT pg_advisory_xact_lock(%s)", (st.LOCK_KEY + 1 + store.KINDS.index("dated"),))
        row = c.one("SELECT id, workbook FROM rate_version ORDER BY id DESC LIMIT 1")
        m = pd.read_excel(io.BytesIO(bytes(row[1])), sheet_name=None)
        yarn_seed.yarn_columns(m)
        cur = _active(c, month)
        yr = _object(m["Yarn_Rates"])
        new, entries, notes, out = build(yr, cur, _stamp(yr, cur))
        if new is not None:
            m["Yarn_Rates"] = new
            st._insert_rates(c, masters.workbook(m), reason[:400], who)
            version = c.one("SELECT max(id) FROM rate_version")[0]          # ours: written under the lock, in this transaction
        if entries:
            data_dated.add_within(c, entries, who)
        for key, action, before, after, detail in notes:
            audit.record(AUDIT, key, action, before, dict(after, rate_version=version), who=who, c=c, detail=detail)
    if version is not None or entries:
        common._cache.pop("#rates", None)
        try:
            from rules import brain
            brain.ensure("yarn prices")
        except Exception:
            pass
    return dict(out, rate_version=version)


def _set_today(yr, key, rate, basis):
    """R2: the current month's price is also today's rate in the yarn master."""
    hit = yr["Yarn key"].astype(str) == key
    yr.loc[hit, "Rate Rs/kg"] = rate
    yr.loc[hit, "Rate date"] = clock.today_iso()
    yr.loc[hit, "Basis"] = basis


def _entry(key, month, rate, basis, source, detail=None):
    return {"yarn_key": key, "month": month, "rate": rate, "basis": basis, "source": source, "detail": detail or {}}


def _typed_basis(month, who, how):
    return f"Yarn prices {label(month)}: {how} by {who or 'unknown'}, {clock.today_iso()}"


def save(month, payload, who=""):
    """POST /api/yarn-prices/{month} (do:edit_rates, Y5): {based_on: stamp, changes: [{key, rate (a number; null or "" is Rs 1),
    dye, similar}]}: the month's changes in one save. A field left out is not changed."""
    month = month_ok(month)
    p = payload or {}
    based_on = str(p.get("based_on") or "").strip()
    if not based_on:
        raise common.Refused(400, "Give based_on: the stamp of the month as read. Nothing was saved.")
    changes = p.get("changes")
    if not isinstance(changes, list) or not changes:
        raise common.Refused(400, "No change to save.")
    current = month == this_month()

    def build(yr, cur, stamp):
        if based_on != stamp:
            raise common.Refused(409, f"The yarn prices of {label(month)} have changed since they were read. Reload them; nothing was saved.")
        keys = {str(k) for k in yr["Yarn key"]}
        entries, notes, list_changed, seen = [], [], False, set()
        for ch in changes:
            key = str((ch or {}).get("key") or "").strip()
            if key not in keys:
                raise common.Refused(400, f"{key or 'A row with no yarn'} is not a yarn of the list. Nothing was saved.")
            if key in seen:
                raise common.Refused(400, f"{key} is changed twice in one save. Nothing was saved.")
            seen.add(key)
            hit = yr["Yarn key"].astype(str) == key
            before = {"rate": (cur.get(key) or {}).get("rate")}
            after = {"month": month}
            try:
                if "rate" in ch:
                    rate = rate_of(ch.get("rate"), key)
                    basis = masters.RS1_BASIS if rate is None else _typed_basis(month, who, "typed")
                    rate = masters.RS1 if rate is None else rate
                    entries.append(_entry(key, month, rate, basis, "yarn prices", {"typed": True}))
                    if current:
                        _set_today(yr, key, rate, basis)
                        list_changed = True
                    after.update(rate=rate, basis=basis)
                if "dye" in ch:
                    dye = dye_of(ch.get("dye"), key)
                    if _dye_shown(yr.loc[hit, yarn_seed.DYE].iloc[0]) != dye:
                        before["dye"], after["dye"] = _dye_shown(yr.loc[hit, yarn_seed.DYE].iloc[0]), dye
                        yr.loc[hit, yarn_seed.DYE] = dye
                        list_changed = True
                if "similar" in ch:
                    sim = _similar_text(ch.get("similar")) or None
                    if _similar_text(yr.loc[hit, yarn_seed.SIMILAR].iloc[0]) != (sim or ""):
                        before["similar"], after["similar"] = _similar_text(yr.loc[hit, yarn_seed.SIMILAR].iloc[0]), sim or ""
                        yr.loc[hit, yarn_seed.SIMILAR] = sim
                        list_changed = True
            except ValueError as e:
                raise common.Refused(400, f"{e}. Nothing was saved.")
            notes.append((key, "price saved" if "rate" in after else "yarn changed", before, after, {"month": month}))
        clash = masters.name_clashes(yr)
        if clash:
            raise common.Refused(400, "A Similar name must find one yarn only: " + "; ".join(clash[:5]) + ". Nothing was saved.")
        return (yr if list_changed else None), entries, notes, {"saved": len(seen)}

    out = _commit(month, build, who, f"Yarn prices {label(month)}: {len(changes)} changed")
    return dict(page(month, True), **out)


def migrate(month, payload, who=""):
    """POST /api/yarn-prices/{month}/migrate {from: YYYY-MM} (do:edit_rates, Y6, R6): every yarn's Rs/kg of a month with prices
    copied into this month, which has none."""
    month = month_ok(month)
    src = month_ok((payload or {}).get("from"), "Copy from")
    if src == month:
        raise common.Refused(400, f"Choose another month to copy {label(month)}'s prices from.")
    current = month == this_month()

    def build(yr, cur, stamp):
        if cur:
            raise common.Refused(409, f"{label(month)} has yarn prices already: edit them in the table. Nothing was copied.")
        with store.get().tx() as c2:
            got = _active(c2, src)
        keys = [str(k) for k in yr["Yarn key"]]
        entries = []
        for key in keys:
            d = got.get(key)
            if d is None:
                continue
            b = d["basis"]
            basis = (f"Placeholder: copied from {label(src)}: {b[len('Placeholder:'):].strip()}" if b.startswith("Placeholder")
                     else f"Copied from {label(src)}: {b}")
            entries.append(_entry(key, month, d["rate"], basis, "migrated", {"copied_from": src}))
            if current:
                _set_today(yr, key, d["rate"], basis)
        if not entries:
            raise common.Refused(400, f"{label(src)} has no yarn prices to copy. Nothing was copied.")
        notes = [(month, "prices copied", None, {"from": src, "from_label": label(src), "yarns": len(entries)}, {"month": month})]
        return (yr if current else None), entries, notes, {"copied": len(entries), "from": src, "from_label": label(src)}

    out = _commit(month, build, who, f"Yarn prices {label(month)}: copied from {label(src)}")
    return dict(page(month, True), **out)


# ------------------------------------------------------------------ the template and its upload (Y7)
def template(month):
    """GET /api/yarn-prices/{month}/template: the month's table as an Excel file, in the table's column order (D3: filled with
    its rows; a month with no prices gives the headings only)."""
    pg = page(month)
    rows = [[r["key"], r["similar"], r["composition"], r["count"], r["ne"], r["rate"], r["dye"]] for r in pg["rows"]] if pg["has_prices"] else []
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        pd.DataFrame(rows, columns=COLUMNS).to_excel(xw, sheet_name="Yarn prices", index=False)
        pd.DataFrame({"How to fill it": [
            f"Yarn prices for {pg['label']}: one row per yarn. Every column is needed except Similar names and Rs/kg.",
            "Rs/kg: rupees a kilo, above 0 and at most Rs 20,000. Left blank it is Rs 1 (no price yet): every costing on it says Ask break-up.",
            "Similar names: the yarn's other names, with ; between them. Each finds this yarn wherever a yarn is looked up.",
            f"Resultant count in Ne: a number above 0. Dye charge: a Rs/kg figure, \"{DYED}\" or \"{TBA}\".",
            "A yarn already in the list (by Yarn, or by any Similar name) gets this file's price for the month; a new yarn is added.",
            "Rows that break a rule are not taken and are listed by row number; the other rows are taken, in one save."]}).to_excel(
            xw, sheet_name="How to fill", index=False)
    return common.Download(buf.getvalue(), f"Yarn prices {pg['label']}.xlsx")


def _head(v):
    return re.sub(r"\s+", " ", _text(v).lower())


def read_rows(filename, data):
    """The file's rows: [{row (the Excel row number), yarn, similar, composition, count, ne, rate, dye}] from the first sheet with a
    heading row holding Yarn and Composition (headings in any case, spaces trimmed)."""
    try:
        book = pd.read_excel(io.BytesIO(data), sheet_name=None, header=None, dtype=object)
    except Exception as e:
        raise common.Refused(400, f"{filename or 'The file'} could not be read as an Excel file ({type(e).__name__}).")
    want = {_head(c): c for c in COLUMNS}
    for sheet in book.values():
        for i in range(min(len(sheet), 30)):
            heads = [_head(v) for v in sheet.iloc[i].tolist()]
            if "yarn" not in heads or "composition" not in heads:
                continue
            at = {want[h]: j for j, h in enumerate(heads) if h in want}
            missing = [c for c in REQUIRED if c not in at]
            if missing:
                raise common.Refused(400, f"{filename or 'The file'} is not the yarn prices template: {', '.join(missing)} missing.")
            out = []
            for j in range(i + 1, len(sheet)):
                r = sheet.iloc[j].tolist()
                cell = {c: (r[k] if k < len(r) else None) for c, k in at.items()}
                if all(_blank(v) for v in cell.values()):
                    continue
                out.append(dict(row=j + 1, **{c: cell.get(c) for c in COLUMNS}))
            return out
    raise common.Refused(400, f"{filename or 'The file'} is not the yarn prices template: no heading row with Yarn and Composition was found.")


def _counts(out, args=None):
    """Its row on the Uploads page (the "Yarn prices" kind): the file's rows / not taken / taken."""
    rej = out.get("rejected") or []
    lines = [{"line": x["row"], "status": "left_out", "why": x["why"]} for x in rej]
    return {"total": out.get("taken", 0) + len(rej), "failed": len(rej), "passed": out.get("taken", 0),
            "saved": bool(out.get("taken")), "lines": lines, "summary": {"words": out.get("words")}}


@upload_log.logs("Yarn prices", counts=_counts)
def upload(month, filename, data, who=""):
    """POST /api/yarn-prices/{month}/upload (do:edit_rates, Y7): the template filled in. Each good row: a yarn of the list (by Yarn
    or a Similar name) gets the file's price for the month, its Dye charge, Similar names, Composition, Count and Ne; a new yarn is
    added. Rows breaking a rule are not taken, listed by row number. One file is one save."""
    month = month_ok(month)
    rows = read_rows(filename, data)
    if not rows:
        raise common.Refused(400, f"{filename or 'The file'} has the headings but no yarn under them.")
    current = month == this_month()

    def build(yr, cur, stamp):
        mm = {"Yarn_Rates": yr}
        entries, notes, rejected, taken, added, seen = [], [], [], 0, 0, {}
        for r in rows:
            n = r["row"]
            missing = [c for c in REQUIRED if _blank(r[c])]
            if missing:
                rejected.append({"row": n, "why": "; ".join(f"{c} missing" for c in missing)})
                continue
            ne = _number(r["Resultant count in Ne"])
            try:
                if ne == "bad" or not ne > 0:
                    raise ValueError("Resultant count in Ne must be a number above 0")
                rate = rate_of(r["Rs/kg"], "Rs/kg")
                dye = dye_of(r["Dye charge"], "Dye charge")
            except ValueError as e:
                rejected.append({"row": n, "why": str(e).replace("Rs/kg: the Rs/kg", "Rs/kg").replace("Dye charge: the Dye charge", "Dye charge")})
                continue
            yarn, sim = _text(r["Yarn"]), masters.similar_names(r["Similar names"])
            hits = {k for k in (masters.find_yarn(mm, x) for x in [yarn] + sim) if k is not None}
            if len(hits) > 1:
                rejected.append({"row": n, "why": f"its names find two yarns of the list ({', '.join(sorted(hits))})"})
                continue
            key = hits.pop() if hits else yarn
            if key in seen:
                rejected.append({"row": n, "why": f"{key} is already in row {seen[key]} of this file"})
                continue
            trial = yr.copy()
            fields = {"Blend": _text(r["Composition"]), "Count": _text(r["Count"]), "Count Ne (resultant)": round(float(ne), 2),
                      yarn_seed.DYE: dye}
            if sim:
                fields[yarn_seed.SIMILAR] = "; ".join(x for x in sim if masters.name_key(x) != masters.name_key(key)) or None
            new = not (trial["Yarn key"].astype(str) == key).any()
            if new:
                trial = pd.concat([trial, pd.DataFrame([dict(fields, **{"Yarn key": key, "Rate Rs/kg": None, "Rate date": None, "Basis": masters.RS1_BASIS})])
                                   .reindex(columns=trial.columns)], ignore_index=True)
            else:
                hit = trial["Yarn key"].astype(str) == key
                for col, v in fields.items():
                    trial.loc[hit, col] = v
            clash = masters.name_clashes(trial)
            if clash:
                rejected.append({"row": n, "why": "a Similar name must find one yarn only: " + "; ".join(clash[:3])})
                continue
            basis = masters.RS1_BASIS if rate is None else f"Yarn prices {label(month)}: from {filename or 'an upload'}, by {who or 'unknown'}, {clock.today_iso()}"
            rate = masters.RS1 if rate is None else rate
            if current:
                _set_today(trial, key, rate, basis)
            elif new:           # a past month's new yarn: no price of today's yet (R3)
                _set_today(trial, key, masters.RS1, masters.RS1_BASIS)
            yr = trial
            mm = {"Yarn_Rates": yr}
            seen[key] = n
            entries.append(_entry(key, month, rate, basis, "yarn prices", {"file": filename or ""}))
            notes.append((key, "yarn added" if new else "price uploaded", {"rate": (cur.get(key) or {}).get("rate")},
                          {"month": month, "rate": rate, "basis": basis}, {"file": filename or "", "row": n}))
            taken += 1
            added += new
        for x in rejected:
            x["text"] = f"Row {x['row']}: {x['why']}"
        words = f"{taken} taken" + (f" ({added} new)" if added else "") + (f" · {len(rejected)} not taken" if rejected else "")
        out = {"taken": taken, "added": added, "rejected": rejected, "words": words, "month": month, "label": label(month)}
        return (yr if taken else None), entries, notes, out

    return _commit(month, build, who, f"Yarn prices {label(month)}: uploaded from {filename or 'a file'}")


# ------------------------------------------------------------------ the first fill (GP, 14 Dec 2026)
def first_fill(who="first fill"):
    """When no month has prices from this page, the current month is filled once from today's Yarn_Rates (the same figures; a
    yarn with Rs/kg blank becomes Rs 1, R3), recorded in the change log. Safe at every start: once any price of this page is held
    it does nothing. RIGHTPRICE_YARN_FIRST_FILL=off: not at start (the checks call it themselves). Returns how many were filled."""
    if store.missing():
        return 0
    with store.get().tx() as c:
        if c.one("SELECT 1 FROM yarn_rate_dated WHERE source = ANY(%s) LIMIT 1", (list(SOURCES),)):
            return 0
    month = this_month()

    def build(yr, cur, stamp):
        with store.get().tx() as c2:
            if c2.one("SELECT 1 FROM yarn_rate_dated WHERE source = ANY(%s) LIMIT 1", (list(SOURCES),)):
                return None, [], [], {"filled": 0}          # another process filled it meanwhile
        entries, blank = [], False
        for r in yr.to_dict("records"):
            key = str(r["Yarn key"])
            if key in cur:
                continue                    # a dated rate held already for this month (Bring in prices) stays
            if masters.has_price(r.get("Rate Rs/kg")):
                rate, basis = float(r["Rate Rs/kg"]), _text(r.get("Basis")) or "Yarn master"
            else:
                rate, basis, blank = masters.RS1, masters.RS1_BASIS, True
                _set_today(yr, key, rate, basis)
            entries.append(_entry(key, month, rate, basis, "first fill", {"from": "Yarn_Rates"}))
        notes = [(month, "first fill", None, {"yarns": len(entries), "rs1": sum(1 for e in entries if e["basis"] == masters.RS1_BASIS)},
                  {"month": month})] if entries else []
        return (yr if blank else None), entries, notes, {"filled": len(entries)}

    return _commit(month, build, who, f"Yarn prices {label(month)}: first fill, a blank Rs/kg made Rs 1").get("filled", 0)


def first_fill_at_start():
    if os.environ.get("RIGHTPRICE_YARN_FIRST_FILL", "").strip().lower() in ("off", "0", "no"):
        return
    try:
        first_fill()
    except Exception as e:
        try:
            from foundation import errors
            errors.note(e, source="background: yarn prices first fill", request_id="", who="")
        except Exception:
            pass


# ------------------------------------------------------------------ R4: a yarn a costing names that is not on the list
_pending = {}               # name_key -> (row, who): yarns costings named, to be added (flush)
costing_by = contextvars.ContextVar("rightprice_yarn_costing_by", default="")      # a background run's person (a bulk upload's)
_plock = threading.Lock()


def read_name(name):
    """(composition, count, read count) of a yarn name as written ('Tencel 50S', 'Poly wool 2/80 Nm', 'Cotton 40S Melange'): the
    count is the shortest tail of words that blends.read_count reads (D11-D13), the composition the words before it; None
    when no count reads."""
    words = str(name or "").split()
    for i in range(len(words) - 1, 0, -1):
        c = blends.read_count(" ".join(words[i:]))
        if c is not None:
            return " ".join(words[:i]), " ".join(words[i:]), c
    return None


def auto_yarn(name):
    """masters.AUTO_YARN: the row a costing is costed on for a yarn no name finds (Rs 1, a placeholder), kept to be added
    (flush); None when its count does not read, or with no database (the engine on its own)."""
    if store.missing():
        return None
    got = read_name(name)
    if got is None:
        return None
    # a yarn the list in use has is never added again: a costing on an edited copy without it (a rate table's own check that the
    # example fabric still costs) is refused, as before
    if masters.find_yarn(common.get_masters(), name) is not None:
        return None
    comp, count, c = got
    nk = masters.name_key(name)
    with _plock:
        hit = _pending.get(nk)
        if hit is not None:
            return hit[0]
        who = context.who.get() or costing_by.get() or "a background costing"
        row = {"Yarn key": str(name).strip(), "Blend": comp, "Count": count, "Count Ne (resultant)": round(float(c["ne"]), 2),
               "Rate Rs/kg": masters.RS1, "Rate date": None, "Basis": f"Placeholder: added by a costing ({who}, {clock.today_iso()}), Rs 1",
               yarn_seed.SIMILAR: None, yarn_seed.DYE: TBA}
        _pending[nk] = (row, who)
        return row


masters.AUTO_YARN = auto_yarn


def pending():
    return bool(_pending)


def flush():
    """The yarns costings named since the last flush, added to the list in one rate version (R4), each at Rs 1 in the current
    month (dated rate and Yarn_Rates), under the rate master's lock. A yarn added meanwhile (by its name) is not added twice.
    Returns the keys added."""
    with _plock:
        items = dict(_pending)
    if not items or store.missing():
        return []
    month = this_month()

    def build(yr, cur, stamp):
        mm, rows, entries, notes = {"Yarn_Rates": yr}, [], [], []
        for nk, (row, who) in items.items():
            if masters.find_yarn(mm, row["Yarn key"]) is not None or any(masters.name_key(r["Yarn key"]) == nk for r in rows):
                continue
            rows.append(row)
            entries.append(_entry(row["Yarn key"], month, masters.RS1, row["Basis"], "costing", {"who": who}))
            notes.append((row["Yarn key"], "yarn added by a costing", None, {"month": month, "rate": masters.RS1, "basis": row["Basis"],
                                                                             "ne": row["Count Ne (resultant)"]}, {"who": who}))
        if not rows:
            return None, [], [], {"added": []}
        new = pd.concat([yr, pd.DataFrame(rows).reindex(columns=yr.columns)], ignore_index=True)
        return new, entries, notes, {"added": [r["Yarn key"] for r in rows]}

    out = _commit(month, build, items[next(iter(items))][1],
                  "Yarns added by costings at Rs 1: " + ", ".join(r["Yarn key"] for r, _ in items.values()))
    with _plock:
        for nk in items:
            _pending.pop(nk, None)
    return out.get("added") or []


def flush_quietly():
    if not _pending:
        return
    try:
        flush()
    except Exception as e:
        try:
            from foundation import errors
            errors.note(e, source="background: yarns added by costings", request_id="", who="")
        except Exception:
            pass
