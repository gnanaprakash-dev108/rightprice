"""Yarn prices by month (GP, 14 Dec 2026; Market prices > Yarn prices, FE-Market-Yarn): one yarn list, a price per month.

R1. The yarns (Yarn key, Similar names, Blend = Composition, Count, Count Ne (resultant), Dye charge) are the rate master's
    Yarn_Rates, one list for every month; Dye charge is per yarn (D1), used in no costing yet. Each month's Rs/kg is the dated
    rate of that yarn and month (yarn_rate_dated, data_dated.py). A month "has prices" when any yarn has a dated rate in it;
    a yarn with none that month comes back with its rate null (a costing of that month uses today's rate and says so). A
    yarn a costing added (R4, source "costing") does not make a month one "with prices" (has_prices, the Migrate offer, the
    first fill and today's month all leave those rows out).
R2. Today's rates (Yarn_Rates' Rate Rs/kg) are the latest month with prices, up to this month. A save, upload or migrate into a
    month that is, after it, that latest month also writes Yarn_Rates for the yarns it writes, in one rate version, so quotes,
    Create cost and Right cost read the yarn master as before (follows_today: one rule for the three). A month older than that
    writes only its dated rates (and the list's own columns when they changed). Both in one transaction, under the rate
    master's lock. A save that changes nothing writes nothing.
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
R6. Migrate fills every yarn with no dated rate in the target month from a month with prices, in one transaction (and Yarn_Rates
    when the target is then the latest month with prices, R2), Basis "Copied from <Month YYYY>: <its basis>" (a placeholder
    stays one: "Placeholder: copied from ..."); a yarn with no price in that month is Rs 1 (R3). A yarn that has a dated rate
    in the target month is never overwritten, so an editor who typed one price in an empty month can still migrate the rest.
    Recorded in the change log with who, from which month and how many yarns.
First fill (GP, 14 Dec 2026): when no month has prices from this page (a costing's yarn left out), the current month is filled
once from today's Yarn_Rates (the same figures; a yarn with Rs/kg blank becomes Rs 1, R3), recorded in the change log (first_fill, at every start)."""
import calendar
import contextvars
import hashlib
import io
import json
import os
import re
import threading
import time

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
WEB_BACKFILL = "web backfill"   # a past month's price from web indices (rules/yarn_backfill.py BACKFILL), its Basis "⚠ From web"
COSTING = "costing"         # R4: a yarn a costing added at Rs 1; never makes a month one "with prices" (the cold review, 14 Dec 2026)
PRICED_SOURCES = tuple(x for x in SOURCES if x != COSTING)
# Typed and uploaded prices are firm (not placeholders) until GP says otherwise (asked 14 Dec 2026): False makes their Basis start
# "Placeholder:", so every costing on them says Ask break-up as on Rs 1.
TYPED_FIRM = True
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
    """A cell as text; a whole number read from Excel as 40.0 is "40" (the cold review, 14 Dec 2026)."""
    if _blank(v):
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return re.sub(r"\s+", " ", str(v)).strip()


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
                    "basis": "" if d is None else d["basis"], "placeholder": bool(d) and (d["basis"].startswith("Placeholder") or masters.is_rs1(d["rate"])),
                    "dated": d is not None, "from_web": bool(d) and d["source"] == WEB_BACKFILL})
    return out


def _has_prices(cur):
    """A month "with prices": a yarn has a dated rate in it that no costing added (R4's Rs 1 rows left out)."""
    return any(v["source"] != COSTING for v in cur.values())


def page(month=None, can_edit=False):
    """GET /api/yarn-prices?month=YYYY-MM: the month's table (Y2, Y3): every yarn of the list with that month's Rs/kg."""
    month = month_ok(month or this_month())
    m = common.get_masters()
    yr = m["Yarn_Rates"]
    with store.get().tx() as c:
        cur = _active(c, month)
        months = data_dated.months_with_rates(c, leave_out=(COSTING,))
        from rules import yarn_sheets          # stage 4 (GP, 17 Dec 2026): change % vs last month and 12 months, M4
        history = yarn_sheets.standard_history(c, month)
        from rules import yarn_backfill        # GP, 18 Dec 2026: a past month may be filled from web indices (an Admin's)
        top = yarn_backfill.anchor(c)
    rows = yarn_sheets.with_trend(_rows(yr, cur), month, history)
    copied = [v["detail"].get("copied_from") for v in cur.values() if v["source"] == "migrated" and v["detail"].get("copied_from")]
    copied_from = max(set(copied), key=copied.count) if copied else None
    return {"month": month, "label": label(month), "this_month": this_month(), "first_month": FIRST_MONTH,
            "has_prices": _has_prices(cur), "web_fill": bool(can_edit) and top is not None and yarn_backfill.EARLIEST <= month < top,
            "copied_from": label(copied_from) if copied_from else None, "can_edit": bool(can_edit),
            "stamp": _stamp(yr, cur),
            "nearest": {"earlier": max((x for x in months if x < month), default=None), "later": min((x for x in months if month < x <= this_month()), default=None)},
            "counts": {"yarns": len(rows), "rs1": sum(1 for r in rows if r["rate"] is not None and masters.is_rs1(r["rate"], r["basis"])),
                       "no_price": sum(1 for r in rows if not r["dated"])},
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


def follows_today(c, month):
    """R2: whether a month written now is, after the write, the latest month with prices up to this month, so that Yarn_Rates
    (today's rates) takes the prices written: no later month, up to this one, has a dated rate other than a costing's (R4).
    Read in c, under the dated rates' lock. The one rule for Save, Upload and Migrate."""
    if month > this_month():
        return False
    return not c.one("SELECT 1 FROM yarn_rate_dated WHERE removed_at IS NULL AND source <> %s AND valid_from > %s AND valid_from <= %s "
                     "LIMIT 1", (COSTING, month + "-01", this_month() + "-01"))


def _commit(month, build, who, reason, guard=None, done=None, push=False):
    """build(yarn list, the month's dated rates in force, stamp, today) -> (the new yarn list or None, dated entries, audit lines,
    out), today: follows_today (R2),
    run on the latest rate version inside one transaction that holds the rate master's lock and the dated rates' lock: the yarn
    list (one new rate version) and the month's prices are written together or not at all. guard(c) runs first and done(c, out,
    version) last, in that same transaction and under those locks (a message's Apply: refused when already applied to the month,
    and its record written with the save). push: a Save, an upload or a message's Apply (not Migrate, the first fill or a costing's
    yarn): a yarn of the month in use (today, R2) moved 3% or more pushes "Yarn prices changed" once, after the commit (_push)."""
    st = store.get()
    version, moved = None, []
    with st.tx(write="rates") as c:
        c.run("SELECT pg_advisory_xact_lock(%s)", (st.LOCK_KEY + 1 + store.KINDS.index("dated"),))
        row = c.one("SELECT id, workbook FROM rate_version ORDER BY id DESC LIMIT 1")
        m = pd.read_excel(io.BytesIO(bytes(row[1])), sheet_name=None)
        yarn_seed.yarn_columns(m)
        if guard is not None:
            guard(c)
        cur = _active(c, month)
        yr = _object(m["Yarn_Rates"])
        today = follows_today(c, month)
        held = dict(zip(yr["Yarn key"].astype(str), yr["Rate Rs/kg"])) if push and today else {}      # the prices in use before the save
        new, entries, notes, out = build(yr, cur, _stamp(yr, cur), today)
        if new is not None:
            m["Yarn_Rates"] = new
            st._insert_rates(c, masters.workbook(m), reason[:400], who)
            version = c.one("SELECT max(id) FROM rate_version")[0]          # ours: written under the lock, in this transaction
        if entries:
            data_dated.add_within(c, entries, who)
        for key, action, before, after, detail in notes:
            audit.record(AUDIT, key, action, before, dict(after, rate_version=version), who=who, c=c, detail=detail)
        if done is not None:
            done(c, out, version)
        if held and entries and version is not None:
            moved = _moves(held, entries)
    if moved:
        _push(moved, version)
    if version is not None or entries:
        common._cache.pop("#rates", None)
        try:
            from rules import brain
            brain.ensure("yarn prices")
        except Exception:
            pass
    return dict(out, rate_version=version)


def _moves(held, entries):
    """The big moves of a save (rules/notify.yarn_moves): each yarn's new price against its price in use before it."""
    try:
        from rules import notify
        return notify.yarn_moves(held, {e["yarn_key"]: e["rate"] for e in entries})
    except Exception:
        return []


_pushing = {"last": None}       # the last push's thread (the checks wait for it)


def _push(moved, version):
    """"Yarn prices changed" sent in the background after the save committed (GP, 18 Dec 2026, plan Q4): a failure is logged,
    never the save's."""
    def work():
        try:
            from rules import notify
            notify.yarn_moved(moved, version)
        except Exception as e:
            try:
                from foundation import errors
                errors.note(e, source="yarn move alert")
            except Exception:
                pass
    try:
        t = threading.Thread(target=store.in_own("notify-moves", work), daemon=True, name="rightprice-yarn-move")
        t.start()
        _pushing["last"] = t
    except Exception:
        pass


def _set_today(yr, key, rate, basis):
    """R2: a price of the latest month with prices (follows_today) is also today's rate in the yarn master."""
    hit = yr["Yarn key"].astype(str) == key
    yr.loc[hit, "Rate Rs/kg"] = rate
    yr.loc[hit, "Rate date"] = clock.today_iso()
    yr.loc[hit, "Basis"] = basis


def _entry(key, month, rate, basis, source, detail=None):
    return {"yarn_key": key, "month": month, "rate": rate, "basis": basis, "source": source, "detail": detail or {}}


def _typed_basis(month, who, how):
    """A typed or uploaded price's Basis: firm while TYPED_FIRM, else a placeholder (Ask break-up)."""
    return ("" if TYPED_FIRM else "Placeholder: ") + f"Yarn prices {label(month)}: {how} by {who or 'unknown'}, {clock.today_iso()}"


def _new_clashes(before, after):
    """R5: the clashes a change makes (masters.name_clashes of the list after it, less those the list had before it)."""
    old = set(masters.name_clashes(before))
    return [x for x in masters.name_clashes(after) if x not in old]


def save(month, payload, who=""):
    """POST /api/yarn-prices/{month} (do:edit_rates, Y5): {based_on: stamp, changes: [{key, rate (a number; null or "" is Rs 1),
    dye, similar}]}: the month's changes in one save. A field left out is not changed; a price, Dye charge or Similar names the
    same as held is not written again (a save that changes nothing writes no dated rate and no rate version)."""
    month = month_ok(month)
    p = payload if isinstance(payload, dict) else {}
    based_on = str(p.get("based_on") or "").strip()
    if not based_on:
        raise common.Refused(400, "Give based_on: the stamp of the month as read. Nothing was saved.")
    changes = p.get("changes")
    if not isinstance(changes, list) or not changes:
        raise common.Refused(400, "No change to save.")
    if not all(isinstance(ch, dict) for ch in changes):
        raise common.Refused(400, "Each change is {key, rate, dye, similar}. Nothing was saved.")

    def build(yr, cur, stamp, today):
        if based_on != stamp:
            raise common.Refused(409, f"The yarn prices of {label(month)} have changed since they were read. Reload them; nothing was saved.")
        yr0 = yr.copy()
        keys = {str(k) for k in yr["Yarn key"]}
        entries, notes, list_changed, seen = [], [], False, set()
        for ch in changes:
            key = str(ch.get("key") or "").strip()
            if key not in keys:
                raise common.Refused(400, f"{key or 'A row with no yarn'} is not a yarn of the list. Nothing was saved.")
            if key in seen:
                raise common.Refused(400, f"{key} is changed twice in one save. Nothing was saved.")
            seen.add(key)
            hit = yr["Yarn key"].astype(str) == key
            held = cur.get(key)
            before, after = {}, {"month": month}
            try:
                if "rate" in ch:
                    rate = rate_of(ch.get("rate"), key)
                    basis = masters.RS1_BASIS if rate is None or masters.is_rs1(rate) else _typed_basis(month, who, "typed")     # Rs 1 = no price yet (dec15 P3)
                    rate = masters.RS1 if rate is None else rate
                    same = (held is not None and abs(held["rate"] - rate) < 1e-9
                            and held["basis"].startswith("Placeholder") == basis.startswith("Placeholder"))
                    if not same:
                        entries.append(_entry(key, month, rate, basis, "yarn prices", {"typed": True}))
                        if today:
                            _set_today(yr, key, rate, basis)
                            list_changed = True
                        before["rate"] = None if held is None else held["rate"]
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
            if len(after) > 1:
                notes.append((key, "price saved" if "rate" in after else "yarn changed", before, after, {"month": month}))
        clash = _new_clashes(yr0, yr)
        if clash:
            raise common.Refused(400, "A Similar name must find one yarn only: " + "; ".join(clash[:5]) + ". Nothing was saved.")
        return (yr if list_changed else None), entries, notes, {"saved": len(notes)}

    out = _commit(month, build, who, f"Yarn prices {label(month)}: {len(changes)} changed", push=True)
    return dict(page(month, True), **out)


def _copied_basis(src, b):
    return (f"Placeholder: copied from {label(src)}: {b[len('Placeholder:'):].strip()}" if b.startswith("Placeholder")
            else f"Copied from {label(src)}: {b}")


def migrate(month, payload, who=""):
    """POST /api/yarn-prices/{month}/migrate {from: YYYY-MM} (do:edit_rates, Y6, R6): every yarn with no dated rate in this month
    takes its Rs/kg of a month with prices (Rs 1 where that month has none for it, R3); a yarn priced in this month already is
    never overwritten."""
    month = month_ok(month)
    src = month_ok((payload if isinstance(payload, dict) else {}).get("from"), "Copy from")
    if src == month:
        raise common.Refused(400, f"Choose another month to copy {label(month)}'s prices from.")

    def build(yr, cur, stamp, today):
        with store.get().tx() as c2:
            got = _active(c2, src)
        if not _has_prices(got):
            raise common.Refused(400, f"{label(src)} has no yarn prices to copy. Nothing was copied.")
        keys = [str(k) for k in yr["Yarn key"]]
        todo = [k for k in keys if k not in cur]
        if not todo:
            raise common.Refused(409, f"Every yarn has a price in {label(month)} already: edit them in the table. Nothing was copied.")
        entries, blank = [], 0
        for key in todo:
            d = got.get(key)
            if d is None:               # no price for it in that month: Rs 1, no price yet (R3)
                rate, basis, blank = masters.RS1, masters.RS1_BASIS, blank + 1
            elif d["source"] == WEB_BACKFILL and today:     # a web backfill never becomes today's firm price: Rs 1 (R3)
                rate, basis, blank = masters.RS1, masters.RS1_BASIS, blank + 1
            else:
                rate, basis = d["rate"], _copied_basis(src, d["basis"])
            web = d is not None and d["source"] == WEB_BACKFILL and not today     # a copied backfill stays marked From web
            entries.append(_entry(key, month, rate, basis, WEB_BACKFILL if web else "migrated", {"copied_from": src, "no_price_there": d is None}))
            if today:
                _set_today(yr, key, rate, basis)
        notes = [(month, "prices copied", None, {"from": src, "from_label": label(src), "yarns": len(entries), "rs1": blank,
                                                 "kept": len(keys) - len(todo)}, {"month": month})]
        return (yr if today else None), entries, notes, {"copied": len(entries), "rs1": blank, "kept": len(keys) - len(todo),
                                                         "from": src, "from_label": label(src)}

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


def _taking(rows, month, who, how, detail, all_or_nothing=False):
    """The build (for _commit) of rows in the template's columns ({"row", "Yarn", "Similar names", "Composition", "Count",
    "Resultant count in Ne", "Rs/kg", "Dye charge"}), the one rule for an upload and for prices applied from a message: each
    good row, a yarn of the list (by Yarn or a Similar name) gets its price for the month, its Dye charge, Similar names,
    Composition, Count and Ne; a new yarn is added. A row with "price_only" (a message's) names a yarn of the list and changes
    its price alone. how: the Basis's words ("from <file>,"); detail: the change log's. all_or_nothing: a row breaking a rule
    refuses the whole save (nothing written)."""
    def build(yr, cur, stamp, today):
        yr0 = yr
        mm = {"Yarn_Rates": yr}
        entries, notes, rejected, taken, added, seen = [], [], [], 0, 0, {}
        for r in rows:
            n = r["row"]
            price_only = bool(r.get("price_only"))
            missing = [] if price_only else [c for c in REQUIRED if _blank(r.get(c))]
            if missing:
                rejected.append({"row": n, "why": "; ".join(f"{c} missing" for c in missing)})
                continue
            try:
                if not price_only:
                    ne = _number(r["Resultant count in Ne"])
                    if ne == "bad" or not ne > 0:
                        raise ValueError("Resultant count in Ne must be a number above 0")
                rate = rate_of(r.get("Rs/kg"), "Rs/kg")
                if not price_only:
                    dye = dye_of(r["Dye charge"], "Dye charge")
            except ValueError as e:
                rejected.append({"row": n, "why": str(e).replace("Rs/kg: the Rs/kg", "Rs/kg").replace("Dye charge: the Dye charge", "Dye charge")})
                continue
            yarn, sim = _text(r.get("Yarn")), ([] if price_only else masters.similar_names(r.get("Similar names")))
            hits = {k for k in (masters.find_yarn(mm, x) for x in [yarn] + sim) if k is not None}
            if len(hits) > 1:
                rejected.append({"row": n, "why": f"its names find two yarns of the list ({', '.join(sorted(hits))})"})
                continue
            if price_only and not hits:
                rejected.append({"row": n, "why": f"{yarn or 'a row with no yarn'} is not a yarn of the list"})
                continue
            key = hits.pop() if hits else yarn
            if key in seen:
                rejected.append({"row": n, "why": f"{key} is already in row {seen[key]} of this file"})
                continue
            trial = yr.copy()
            new = not (trial["Yarn key"].astype(str) == key).any()
            if not price_only:
                fields = {"Blend": _text(r["Composition"]), "Count": _text(r["Count"]), "Count Ne (resultant)": round(float(ne), 2),
                          yarn_seed.DYE: dye}
                if sim:
                    fields[yarn_seed.SIMILAR] = "; ".join(x for x in sim if masters.name_key(x) != masters.name_key(key)) or None
                if new:
                    trial = pd.concat([trial, pd.DataFrame([dict(fields, **{"Yarn key": key, "Rate Rs/kg": None, "Rate date": None, "Basis": masters.RS1_BASIS})])
                                       .reindex(columns=trial.columns)], ignore_index=True)
                else:
                    hit = trial["Yarn key"].astype(str) == key
                    for col, v in fields.items():
                        trial.loc[hit, col] = v
            clash = _new_clashes(yr, trial)
            if clash:
                rejected.append({"row": n, "why": "a Similar name must find one yarn only: " + "; ".join(clash[:3])})
                continue
            basis = masters.RS1_BASIS if rate is None or masters.is_rs1(rate) else _typed_basis(month, who, how)
            rate = masters.RS1 if rate is None else rate
            if today:
                _set_today(trial, key, rate, basis)
            elif new:           # a past month's new yarn: no price of today's yet (R3)
                _set_today(trial, key, masters.RS1, masters.RS1_BASIS)
            yr = trial
            mm = {"Yarn_Rates": yr}
            seen[key] = n
            entries.append(_entry(key, month, rate, basis, "yarn prices", dict(detail)))
            notes.append((key, "yarn added" if new else "price uploaded", {"rate": (cur.get(key) or {}).get("rate")},
                          {"month": month, "rate": rate, "basis": basis}, dict(detail, row=n)))
            taken += 1
            added += new
        for x in rejected:
            x["text"] = f"Row {x['row']}: {x['why']}"
        if rejected and all_or_nothing:
            raise common.Refused(400, "; ".join(x["text"] for x in rejected[:5]) + ". Nothing was saved.")
        words = f"{taken} taken" + (f" ({added} new)" if added else "") + (f" · {len(rejected)} not taken" if rejected else "")
        out = {"taken": taken, "added": added, "rejected": rejected, "words": words, "month": month, "label": label(month),
               "keys": list(seen)}
        # a new rate version only when the yarn list changes: a yarn added, a Similar name, Composition, Count, Ne or Dye charge
        # changed, or the month is today's (R2); a past month's prices alone are its dated rates only (R2)
        list_changed = bool(added) or (today and taken > 0) or _stamp(yr0, {}) != _stamp(yr, {})
        return (yr if list_changed else None), entries, notes, out
    return build


@upload_log.logs("Yarn prices", counts=_counts)
def upload(month, filename, data, who=""):
    """POST /api/yarn-prices/{month}/upload (do:edit_rates, Y7): the template filled in. Each good row: a yarn of the list (by Yarn
    or a Similar name) gets the file's price for the month, its Dye charge, Similar names, Composition, Count and Ne; a new yarn is
    added. Rows breaking a rule are not taken, listed by row number. One file is one save."""
    month = month_ok(month)
    rows = read_rows(filename, data)
    if not rows:
        raise common.Refused(400, f"{filename or 'The file'} has the headings but no yarn under them.")
    out = _commit(month, _taking(rows, month, who, f"from {filename or 'an upload'},", {"file": filename or ""}), who,
                  f"Yarn prices {label(month)}: uploaded from {filename or 'a file'}", push=True)
    out.pop("keys", None)
    return out


def save_rows(month, rows, who, reason, how, detail, guard=None, done=None):
    """Rows in the template's columns saved in one go, all or nothing, by the upload's own rule (_taking): prices applied from a
    message (rules/messages.py, GP 18 Dec 2026). One transaction; one rate version when the yarn list changes (R2). Returns
    {taken, added, keys, rate_version, ...}. guard, done: _commit's, in the save's own transaction."""
    month = month_ok(month)
    if not rows:
        raise common.Refused(400, "No yarn price to save.")
    return _commit(month, _taking(rows, month, who, how, detail, all_or_nothing=True), who, reason[:400], guard=guard, done=done, push=True)


# ------------------------------------------------------------------ the first fill (GP, 14 Dec 2026)
def first_fill(who="first fill"):
    """When no month has prices from this page, the current month is filled once from today's Yarn_Rates (the same figures; a
    yarn with Rs/kg blank becomes Rs 1, R3), recorded in the change log. Safe at every start: once any price of this page is held
    it does nothing. RIGHTPRICE_YARN_FIRST_FILL=off: not at start (the checks call it themselves). Returns how many were filled."""
    if store.missing():
        return 0
    with store.get().tx() as c:
        if c.one("SELECT 1 FROM yarn_rate_dated WHERE source = ANY(%s) LIMIT 1", (list(PRICED_SOURCES),)):
            return 0
    month = this_month()

    def build(yr, cur, stamp, today):
        with store.get().tx() as c2:
            if c2.one("SELECT 1 FROM yarn_rate_dated WHERE source = ANY(%s) LIMIT 1", (list(PRICED_SOURCES),)):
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
        c = blends.read_count(" ".join(words[i:]), " ".join(words[:i]))     # "Linen 60 L": 60 lea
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


# a flush that fails is tried again later, not on every answer: after the n-th failure in a row it waits 5 s x 2^n (at most
# 5 minutes); after FLUSH_TRIES failures the yarns waiting are let go, with an error logged naming them (the cold review, 14 Dec
# 2026). Their lines were costed on Rs 1 already; a costing that names them again adds them then.
FLUSH_TRIES = 5
FLUSH_WAIT_MAX = 300.0
_fails = {"n": 0, "until": 0.0}


def pending():
    """Yarns waiting to be added, and no wait after a failed flush (flush_quietly)."""
    return bool(_pending) and time.monotonic() >= _fails["until"]


def flush():
    """The yarns costings named since the last flush, added to the list in one rate version (R4), each at Rs 1 in the current
    month (dated rate and Yarn_Rates), under the rate master's lock. A yarn added meanwhile (by its name) is not added twice.
    Returns the keys added."""
    with _plock:
        items = dict(_pending)
    if not items or store.missing():
        return []
    month = this_month()

    def build(yr, cur, stamp, today):
        mm, rows, entries, notes = {"Yarn_Rates": yr}, [], [], []
        for nk, (row, who) in items.items():
            if masters.find_yarn(mm, row["Yarn key"]) is not None or any(masters.name_key(r["Yarn key"]) == nk for r in rows):
                continue
            rows.append(row)
            entries.append(_entry(row["Yarn key"], month, masters.RS1, row["Basis"], COSTING, {"who": who}))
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
    """flush(), its error logged; after a failure the next try waits (pending), and after FLUSH_TRIES the yarns are let go."""
    if not pending():
        return
    try:
        flush()
        _fails.update(n=0, until=0.0)
        return
    except Exception as e:
        err = e
    n = _fails["n"] = _fails["n"] + 1
    dropped = []
    if n >= FLUSH_TRIES:
        with _plock:
            dropped = [r["Yarn key"] for r, _ in _pending.values()]
            _pending.clear()
        _fails.update(n=0, until=0.0)
    else:
        _fails["until"] = time.monotonic() + min(FLUSH_WAIT_MAX, 5.0 * 2 ** n)
    try:
        from foundation import errors
        errors.note(err, source="background: yarns added by costings" + (
            f" (tried {FLUSH_TRIES} times: not added, {', '.join(dropped)[:300]})" if dropped else f" (try {n} of {FLUSH_TRIES})"),
            request_id="", who="")
    except Exception:
        pass
