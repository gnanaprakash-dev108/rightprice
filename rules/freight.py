"""Freight rates by lane (GP's decisions of 1 Dec 2026). Prices paid (invoice prices) include freight and exclude GST, so a
price paid is set against should-cost plus freight. Freight is a rupees-a-kilo rate for a lane: from the mill's factory to
the receiving plant. The factory is the purchase line's SAP supplier code (the "Name of Supplier" column: "1999999 MADE UP
TEXTILES LTD.": most mills have one code per factory) and, where one code serves several factories, a location; the
receiving plant is the line's SAP Plant.

A line finds its rate in this order, the rate in force on its order date (the latest whose valid_from is on or before it;
a line dated before a lane's first rate takes that first rate: one number a lane covers the invoices before it too):
  1. its supplier code, its location (the supplier code's default location, supplier_location), its plant;
  2. its supplier code, any location, its plant;
  3. its mill group (the mill however written), its plant;
  4. Standard rates' default Rs per kg (IA v3 F4, GP 9 Dec 2026: dated, with its history; empty at first), whenever no lane
     rate is found for the line (no plant named too);
  5. none: "Freight not set: the difference includes freight".
A fabric's freight a metre is the rate times its kilos a metre (GSM x finished width in metres / 1000, from its costing).
A rate is never overwritten: a new one is added with the day it holds from (Rates and settings > Freight charges; or the template filled in
Excel and uploaded)."""
import datetime as dt
import io

import pandas as pd

import data_freight as df_
import store
from foundation import clock
from foundation import audit        # part F0: the record of admin changes
from rules import common, mills
from rules import uploads as upload_log      # IA v3 part H: each file brought in gets its row on the Uploads page

VENDOR = mills.VENDOR_NO        # SAP's vendor number in front (rules/mills.py, the one rule)
BASIS_WORDS = "Prices paid include freight and exclude GST"
FREIGHT_NOT_SET = "Freight not set: the difference includes freight"
DEFAULT_LANE = ("default",)         # Standard rates' default Rs per kg among the lanes held (F4)
DEFAULT_HOW = "Standard's default"
TEMPLATE_COLUMNS = ["Mill", "Mill group", "Supplier code", "Factory location", "Receiving plant", "Lines", "Metres", "Last ordered",
                    "Rs per kg", "Valid from (YYYY-MM-DD)", "Note"]


def _now():
    return store._now()


def split_supplier(supplier):
    """'1999999    MADE UP TEXTILES LTD.' -> ('1999999', 'Made Up Textiles Ltd.', its mill group)."""
    code, name = mills.split_vendor(supplier)          # one rule with mill_key (part P1): SAP's shape only, stripped once
    name = name.title()
    return code, name, mills.mill_key(name)


def version():
    try:
        return store.get().version(df_.KIND)
    except store.StoreUnavailable:
        return None


_memo = {"key": None, "val": None}


def held():
    """(rates by lane, the suppliers' locations), read again only when they change."""
    key = version()
    if _memo["key"] != key or _memo["val"] is None:
        with store.get().tx() as c:
            rates, locs, dflt = df_.rates(c), df_.locations(c), df_.defaults(c)
        by = {}
        for r in rates:
            for k in (("code", r["supplier_code"], r["location"], r["plant"]) if r["supplier_code"] else ("group", r["mill_group"], "", r["plant"]),):
                by.setdefault(k, []).append(r)
        if dflt:
            by[DEFAULT_LANE] = dflt         # Standard's default (F4): read only when no lane has a rate
        _memo.update(key=key, val=(by, {k: v["location"] for k, v in locs.items()}, len(rates) + len(dflt)))
    return _memo["val"]


def _in_force(rows, day):
    """The rate of these rows (one lane's) for a day: the latest from on or before it; before the first, the first, marked
    `older` (it covers the invoices before it too, GP 2 Dec 2026). A rate of 0 is a rate (that lane's freight is nothing)."""
    if not rows:
        return None
    day = str(day or clock.today_iso())[:10]
    hit = [r for r in rows if r["valid_from"] <= day]
    if hit:
        return max(hit, key=lambda r: (r["valid_from"], r["id"]))
    first = min(rows, key=lambda r: (r["valid_from"], -r["id"]))
    return dict(first, older=True)


def rate_for(supplier, plant, day, h=None):
    """The rate in force for a line (its supplier as written, its receiving plant, its order date): the rate's row with how it
    was found ("supplier code and location", "supplier code", "mill group", or Standard's default), or None."""
    code, _, group = split_supplier(supplier)
    return lane_rate(code, group, plant, day, h)


def lane_rate(code, group, plant, day, h=None):
    """rate_for by supplier code and mill group, in order: the code's factory location, the code with no location, the mill
    group, Standard's default; each the rate in force on the day. A location's lane counts only from its first rate's day
    (Dec 11 review, 12 Dec 2026): before it, the code's own rate stays, so a rate added for a location never changes the
    freight of purchases the code's own lane already priced. A day before the code's lanes' first rates takes the first
    rate of the one that starts earliest (it covers the invoices before it, GP 2 Dec 2026); a code with no rate at all, its
    mill group's lane."""
    by, locs, _ = h or held()
    plant = str(plant or "").strip()
    if not plant:
        return default_for(day, h)
    older = []
    lanes = ([(("code", code, locs[code], plant), "supplier code and location")] if code and locs.get(code) else []) \
        + ([(("code", code, "", plant), "supplier code")] if code else [])
    for n, (k, how) in enumerate(lanes):
        r = _in_force(by.get(k, []), day)
        if r is None:
            continue
        if not r.get("older"):
            return dict(r, how=how)
        older.append((r["valid_from"], n, dict(r, how=how)))
    if older:
        return min(older, key=lambda x: (x[0], x[1]))[2]
    r = _in_force(by.get(("group", group, "", plant), []), day)
    if r is not None:
        return dict(r, how="mill group")
    return default_for(day, h)


def default_for(day, h=None):
    """Standard rates' default freight in force on a day (F4), as a lane's rate row with how="Standard's default", or None
    while none is entered (freight then works exactly as before)."""
    by = (h or held())[0]
    r = _in_force(by.get(DEFAULT_LANE, []), day)
    return None if r is None else dict(r, how=DEFAULT_HOW, mill_group="", supplier_code="", location="", plant="")


def per_kg_of(lines, h=None):
    """A fabric code's freight a kilo over its lines [(qty, supplier, plant, day)]: the metre-weighted rate, or None when a
    line has none (then its comparison says freight is not set)."""
    return per_kg_detail(lines, h)[0]


def per_kg_detail(lines, h=None):
    """(the metre-weighted rate a kilo, or None when a line has none; the earliest valid_from of a first rate that covered
    lines dated before it, or None): what a code's break-up says."""
    h = h or held()
    total = qty_ = 0.0
    older = None
    for qty, sup, plant, day in lines:
        r = rate_for(sup, plant, day, h)
        if r is None:
            return None, None
        if r.get("older"):
            older = min(older or r["valid_from"], r["valid_from"])
        total += float(qty) * r["rs_per_kg"]
        qty_ += float(qty)
    return (round(total / qty_, 4) if qty_ else None), older


def words():
    """The basis of a comparison, said once on a page."""
    n = held()[2]
    return {"set": n > 0, "basis": BASIS_WORDS, "not_set": FREIGHT_NOT_SET,
            "words": (f"{BASIS_WORDS}: should-cost is compared with them plus the freight of each purchase's lane (mill factory to "
                      f"receiving plant, Rates and settings > Freight charges); where a lane has no rate: {FREIGHT_NOT_SET}." if n else
                      f"{BASIS_WORDS}. {FREIGHT_NOT_SET} (enter the lanes' rates on Rates and settings > Freight charges).")}


# ------------------------------------------------------------------ the page: Rates and settings > Freight charges
def page(mill=None):
    """Every lane seen in the bulk purchases (mill group, supplier code, factory location, receiving plant) with its rate in
    force today and its history; the suppliers' locations; who may change them. Standard rates' default Rs per kg (F4) with
    its history; every mill with a lane (the Mill picker, answer 30). mill: one mill's lanes and rates only (its key or name)."""
    from rules import fab_groups
    win = fab_groups.default_period()       # the lanes' lines and metres: the 12 months every page uses (as the supplier pages)
    with store.get().tx() as c:
        seen, rates, locs = df_.lanes_bought(c), df_.rates(c), df_.locations(c)
        inside = {(sup, plant): (n, metres) for sup, plant, n, metres, _ in df_.lanes_bought(c, win[0], win[1])}
    h = held()
    lanes = []
    for sup, plant, n, metres, last in seen:
        code, name, group = split_supplier(sup)
        r = rate_for(sup, plant, None, h)
        lanes.append({"mill": name, "mill_group": group, "supplier_code": code, "location": (locs.get(code) or {}).get("location", ""),
                      "plant": plant, "lines": inside.get((sup, plant), (0, 0))[0], "metres": round(float(inside.get((sup, plant), (0, 0))[1] or 0)),
                      "lines_all": n, "last": last, "rate": r and r["rs_per_kg"],
                      "valid_from": r and r["valid_from"], "how": r and r["how"]})
    lanes.sort(key=lambda x: (-x["metres"], -x["lines_all"], x["mill"], x["plant"]))
    with_lane = {}
    for x in lanes:
        with_lane.setdefault(x["mill_group"], x["mill"])
    picked = None
    if mill:
        picked = mill if mill in with_lane else mills.mill_key(mill)       # a mill group key as it is (mill_key is not idempotent)
        lanes = [x for x in lanes if x["mill_group"] == picked]
        rates = [r for r in rates if r["mill_group"] == picked]
    with store.get().tx() as c:
        dflt = df_.defaults(c)
    now = default_for(None, h)
    # who entered each rate: by name on screen (Users and roles), the address in its hover (GP, 13 Dec 2026)
    from rules import access
    names = access.names_of([r.get("updated_by") for r in rates] + [r.get("updated_by") for r in dflt])
    rates = [dict(r, updated_by_name=names.get((r.get("updated_by") or "").lower(), "")) for r in rates]
    dflt = [dict(r, updated_by_name=names.get((r.get("updated_by") or "").lower(), "")) for r in dflt]
    return {"lanes": lanes, "rates": list(reversed(rates)), "period": {"from": win[0], "to": win[1]}, "locations": sorted(locs.values(), key=lambda x: x["supplier_code"]),
            "rule": __doc__.split("\n\n")[1], "who_may": "do:edit_rates", "mill": picked,
            "mills": [{"key": k, "name": n} for k, n in sorted(with_lane.items(), key=lambda kv: kv[1].lower())],
            "default": {"rate": now and now["rs_per_kg"], "valid_from": now and now["valid_from"], "history": list(reversed(dflt)),
                        "words": DEFAULT_WORDS},
            **words()}


DEFAULT_WORDS = ("Standard rates' default Rs per kg: used for a purchase line or a quote whose lane has no rate of its own. "
                 "Empty, freight works as before.")


def add_default(payload, who=""):
    """Standard rates' default freight (F4, answers 31 and 32): a Rs per kg holding from valid_from (today if not given), kept
    beside the ones before, never over them."""
    p = payload or {}
    rate = rate_number(p.get("rs_per_kg"))
    if rate is None:
        raise common.Refused(400, "Rs per kg is not a number.")
    if rate < 0 or rate > 500:
        raise common.Refused(400, "Rs per kg must be 0 or more (and under 500).")
    vf = str(p.get("valid_from") or "").strip()[:10] or clock.today_iso()
    try:
        dt.date.fromisoformat(vf)
    except ValueError:
        raise common.Refused(400, f"Valid from {vf!r} is not a date (YYYY-MM-DD).")
    row = {"rs_per_kg": rate, "valid_from": vf, "note": str(p.get("note") or "").strip()[:200]}
    with store.get().tx(write=df_.KIND) as c:
        df_.add_default(c, row, who, _now())
        audit.record("freight_rate", "Standard rates' default", "default rate added", None, row, who=who, c=c)
    _kick()
    return dict(page(), added_default=row)


def rate_number(v):
    """A typed Rs per kg as a finite number, or None: rules/rates.py typed_number's rule (commas only as real grouping, a
    plain decimal; never NaN, infinity, "3,25", "0x10" or "1e2")."""
    from rules.rates import typed_number
    x = typed_number(v)
    return None if x is None else float(x)


def _check(row, known):
    """A rate typed or uploaded, checked: (clean row, None) or (None, why)."""
    rate = rate_number(row.get("rs_per_kg"))
    if rate is None:
        return None, "Rs per kg is not a number"
    if rate < 0 or rate > 500:
        return None, "Rs per kg must be 0 or more (and under 500)"
    vf = str(row.get("valid_from") or "").strip()[:10] or clock.today_iso()
    try:
        dt.date.fromisoformat(vf)
    except ValueError:
        return None, f"valid from {vf!r} is not a date (YYYY-MM-DD)"
    code, plant = str(row.get("supplier_code") or "").strip(), str(row.get("plant") or "").strip()
    group = str(row.get("mill_group") or "").strip()
    if code:
        lane = known["codes"].get((code, plant))
        if lane is None:
            return None, f"supplier code {code} and plant {plant or '(none)'} are not a lane of the purchases"
        group = lane
    elif (group, plant) not in known["groups"]:
        return None, f"mill group {group or '(none)'} and plant {plant or '(none)'} are not a lane of the purchases"
    return {"mill_group": group, "supplier_code": code, "location": str(row.get("location") or "").strip(), "plant": plant,
            "rs_per_kg": rate, "valid_from": vf, "note": str(row.get("note") or "").strip()[:200]}, None


def _known():
    with store.get().tx() as c:
        seen = df_.lanes_bought(c)
    codes, groups = {}, set()
    for sup, plant, *_ in seen:
        code, _, group = split_supplier(sup)
        if code:
            codes[(code, plant)] = group
        groups.add((group, plant))
    return {"codes": codes, "groups": groups}


def add(payload, who=""):
    """A rate for a lane (supplier code and plant, or mill group and plant; a location where one code serves several
    factories), holding from valid_from (today if not given). Kept beside the rates before it, never over them."""
    row, why = _check(payload or {}, _known())
    if why:
        raise common.Refused(400, why[0].upper() + why[1:] + ".")
    with store.get().tx(write=df_.KIND) as c:
        df_.add_rates(c, [row], who, _now())
        audit.record("freight_rate", f"{row['supplier_code'] or row['mill_group']} to {row['plant']}", "rate added", None, row, who=who, c=c)
    _kick()
    return dict(page(), added=row)


def set_location(payload, who=""):
    """A supplier code's factory location (empty: none), so its lines find the rate of that location."""
    code = str((payload or {}).get("supplier_code") or "").strip()
    if not code or not code.isdigit():
        raise common.Refused(400, "Give the supplier code (its number in SAP).")
    with store.get().tx(write=df_.KIND) as c:
        was = df_.locations(c).get(code)
        df_.set_location(c, code, str(payload.get("location") or "").strip()[:80], who, _now())
        audit.record("supplier_location", code, "location set", {"location": was["location"]} if was else None,
                     {"location": str(payload.get("location") or "").strip()[:80]}, who=who, c=c)
    _kick()
    return page()


def template():
    """The Excel template: one row per lane seen in the bulk purchases, Rs per kg blank, for GP to fill and upload."""
    p = page()
    rows = [{"Mill": x["mill"], "Mill group": x["mill_group"], "Supplier code": x["supplier_code"], "Factory location": x["location"],
             "Receiving plant": x["plant"], "Lines": x["lines"], "Metres": x["metres"], "Last ordered": x["last"], "Rs per kg": None,
             "Valid from (YYYY-MM-DD)": None, "Note": ""} for x in p["lanes"]]
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        pd.DataFrame(rows, columns=TEMPLATE_COLUMNS).to_excel(xw, sheet_name="Freight rates", index=False)
        pd.DataFrame({"How to fill it": [
            "One row per lane: the mill's factory (its SAP supplier code; a factory location where one code serves several) to the receiving plant.",
            "Fill Rs per kg (0 or more: 0 is a rate, no freight on that lane) and the day it holds from (blank: the day of the upload). Leave a row blank to skip it.",
            "A lane's first rate also covers the invoices dated before it; a later rate takes over from its own day.",
            "Add a row for another factory location of the same supplier code, or clear the supplier code to give a whole mill group's rate.",
            "A rate is never overwritten: an upload adds rates beside the ones before; each purchase takes the rate in force on its order date."]}).to_excel(
            xw, sheet_name="Read me", index=False)
    return common.Download(buf.getvalue(), "Freight rates template.xlsx")


@upload_log.logs("Freight charges", counts=upload_log.freight_counts)
def upload(filename, data, who=""):
    """The template filled in: every row with a rate is checked (a number of 0 or more, a lane of the purchases, a date);
    the good ones are added, the rest listed with why. A factory location given on a row also becomes its supplier code's."""
    try:
        t = pd.read_excel(io.BytesIO(data), sheet_name=0, dtype=str).fillna("")
    except Exception as e:
        raise common.Refused(400, f"{filename or 'The file'} could not be read as the freight rates template ({type(e).__name__}).")
    missing = [x for x in ("Supplier code", "Receiving plant", "Rs per kg") if x not in t.columns]
    if missing:
        raise common.Refused(400, f"{filename or 'The file'} is not the freight rates template: {', '.join(missing)} missing.")
    known, good, rejected, locs = _known(), [], [], {}
    for i, r in enumerate(t.to_dict("records"), start=2):
        if not str(r.get("Rs per kg", "")).strip():
            continue
        row = {"mill_group": r.get("Mill group", ""), "supplier_code": str(r.get("Supplier code", "")).strip().split(".")[0],
               "location": r.get("Factory location", ""), "plant": r.get("Receiving plant", ""), "rs_per_kg": r.get("Rs per kg"),
               "valid_from": r.get("Valid from (YYYY-MM-DD)", ""), "note": r.get("Note", "")}
        ok, why = _check(row, known)
        if why:
            rejected.append({"row": i, "why": why})
            continue
        good.append(ok)
        if ok["supplier_code"] and ok["location"]:
            locs[ok["supplier_code"]] = ok["location"]
    if good or locs:
        with store.get().tx(write=df_.KIND) as c:
            df_.add_rates(c, good, who, _now())
            for code, loc in locs.items():
                df_.set_location(c, code, loc, who, _now())
            audit.record("freight_rate", filename or "the template", "template uploaded", None,
                         {"rates_added": good, "locations": locs, "rows_rejected": len(rejected)}, who=who, c=c)
        _kick()
    return {"added": len(good), "rejected": rejected, "locations": len(locs), "page": page()}


def _day(v):
    vf = str(v or "").strip()[:10] or clock.today_iso()         # From blank: today's India date (D4)
    dt.date.fromisoformat(vf)
    return vf


def batch(payload, who=""):
    """Freight charges' one Save (D4, GP 11 Dec 2026; POST /api/freight-rates/batch): every change in one transaction, all
    or none. payload: {lanes: [{supplier_code, location, plant, rate, from}] (or mill_group for a lane with no code),
    default: {rate, from}, locations: [{supplier_code, location}], check}. Each rate is checked as one typed today
    (_check); From blank is today's India date. A rate is never written over: each is added beside the ones before. A rate
    equal to the one in force for that lane (the lane's own, not the Default) on its From date is not added again; the
    Default likewise. A factory location is kept per supplier code (GP's answer 3a): a location on a lane is its code's,
    two different locations for one code in one Save are refused, and a lane's rate is kept under its code's location. A
    code with rates kept under its location keeps that location: a change or a clear of it is refused, naming the code.
    check: true: everything checked, nothing written; the answer lists every refusal and what would be added."""
    p = payload or {}
    check = bool(p.get("check"))
    lanes, locs_in, dflt = p.get("lanes") or [], p.get("locations") or [], p.get("default")
    if isinstance(dflt, dict) and str(dflt.get("rate") if dflt.get("rate") is not None else "").strip() == "":
        dflt = None                 # the Default's box left blank: no new Default
    if not isinstance(lanes, list) or not isinstance(locs_in, list) or (dflt is not None and not isinstance(dflt, dict)):
        raise common.Refused(400, "Send lanes and locations as lists, and default as {rate, from}. Nothing was saved.")
    known, refusals = _known(), []
    with store.get().tx() as c:
        stored = {k: v["location"] for k, v in df_.locations(c).items()}
        kept_under = {(str(r["supplier_code"] or ""), str(r["location"] or "")) for r in df_.rates(c) if r["supplier_code"] and r["location"]}
    # every location this Save gives a supplier code: from its locations list, and from its lanes
    want = {}
    for n, x in enumerate(locs_in, start=1):
        code = str((x or {}).get("supplier_code") or "").strip()
        if not code or not code.isdigit():
            refusals.append({"lane": None, "detail": f"Location {n}: give the supplier code (its number in SAP)."})
            continue
        want.setdefault(code, set()).add(str(x.get("location") or "").strip()[:80])
    for x in lanes:
        code, loc = str((x or {}).get("supplier_code") or "").strip(), str((x or {}).get("location") or "").strip()[:80]
        if code and loc:
            want.setdefault(code, set()).add(loc)
    for code, got in sorted(want.items()):
        if len(got) > 1:
            refusals.append({"lane": code, "detail": f"Supplier code {code} is given {len(got)} factory locations in one Save "
                                                     f"({', '.join(sorted(repr(g) for g in got))}): a location is kept per supplier code. Give it one."})
    loc_now = dict(stored)
    for code, got in want.items():
        if len(got) == 1:
            loc_now[code] = next(iter(got))
    loc_changes = {code: loc for code, loc in loc_now.items() if code in want and loc != stored.get(code, "")}
    # a code with rates kept under its factory location keeps that location (review, 12 Dec 2026): changed or cleared, the
    # lookup would go past those rates without a word (docs/specs/dec11-decisions.md)
    for code in sorted(loc_changes):
        old = stored.get(code, "")
        if old and (code, old) in kept_under:
            refusals.append({"lane": code, "detail": f"Supplier code {code} has freight rates kept under its factory location "
                                                     f"'{old}': its location cannot be changed or cleared, or those rates would stop "
                                                     f"counting. Put '{old}' back on its lanes."})
    h = held()
    by = h[0]
    after = (by, {k: v for k, v in loc_now.items() if v}, h[2])     # the lookup as it will be once this Save's locations are in
    good, same, seen_lanes = [], [], {}
    for n, x in enumerate(lanes, start=1):
        x = x or {}
        code, plant = str(x.get("supplier_code") or "").strip(), str(x.get("plant") or "").strip()
        name = f"Lane {n} ({code or x.get('mill_group') or '?'} to {plant or '(no plant)'})"
        if x.get("rate") in (None, "") or str(x.get("rate")).strip() == "":
            refusals.append({"lane": n, "detail": f"{name}: Rs/kg is blank."})
            continue
        row = {"supplier_code": code, "mill_group": x.get("mill_group") or "", "plant": plant, "rs_per_kg": x.get("rate"),
               "valid_from": x.get("from"), "location": loc_now.get(code, "") if code else "", "note": x.get("note") or ""}
        ok, why = _check(row, known)
        if why:
            refusals.append({"lane": n, "detail": f"{name}: {why}."})
            continue
        which = (ok["supplier_code"] or "group:" + ok["mill_group"], ok["plant"])
        if which in seen_lanes:
            refusals.append({"lane": n, "detail": f"{name}: the same lane as lane {seen_lanes[which]}: give each lane once in a Save."})
            continue
        seen_lanes[which] = n
        # not added again only when equal to the rate in force on its From day (as rate_for finds it) AND that rate is of this
        # very lane (same supplier code and location, or same mill group): a rate equal to another lane's (the mill group's,
        # the code's own under a location, the Default) is added, so it holds when that other lane changes (review, 12 Dec 2026)
        now = lane_rate(ok["supplier_code"], ok["mill_group"], ok["plant"], ok["valid_from"], after)
        own = now is not None and now.get("how") != DEFAULT_HOW and str(now.get("plant") or "") == ok["plant"] and (
            (str(now.get("supplier_code") or "") == ok["supplier_code"] and str(now.get("location") or "") == ok["location"])
            if ok["supplier_code"] else (not now.get("supplier_code") and now.get("mill_group") == ok["mill_group"]))
        if own and abs(float(now["rs_per_kg"]) - float(ok["rs_per_kg"])) < 1e-9:
            same.append(dict(ok, lane=n))
            continue
        good.append(ok)
    dflt_row = None
    if dflt:
        rate = rate_number(dflt.get("rate"))
        if rate is None or rate < 0 or rate > 500:
            rate = None
            refusals.append({"lane": "default", "detail": "Default Rs/kg must be a number, 0 or more (and under 500)."})
        try:
            vf = _day(dflt.get("from"))
        except ValueError:
            vf = None
            refusals.append({"lane": "default", "detail": f"Default: From {dflt.get('from')!r} is not a date (YYYY-MM-DD)."})
        if rate is not None and vf is not None:
            now = _in_force(by.get(DEFAULT_LANE, []), vf)
            if now is not None and abs(float(now["rs_per_kg"]) - rate) < 1e-9:
                same.append({"lane": "default", "rs_per_kg": rate, "valid_from": vf})
            else:
                dflt_row = {"rs_per_kg": rate, "valid_from": vf, "note": str(dflt.get("note") or "").strip()[:200]}
    out = {"rates": good, "default": dflt_row, "locations": [{"supplier_code": k, "location": v} for k, v in sorted(loc_changes.items())],
           "not_added_same": same}
    if check:
        return dict(out, ok=not refusals, refusals=refusals)
    if refusals:
        raise common.Refused(400, "Not saved: " + " ".join(r["detail"] for r in refusals) + " Nothing was saved.")
    if not good and dflt_row is None and not loc_changes:
        return dict(page(), saved=False, **out, words="Nothing has changed: nothing was saved.")
    with store.get().tx(write=df_.KIND) as c:
        if {k: v["location"] for k, v in df_.locations(c).items()} != stored:
            raise common.Refused(409, "Someone changed the factory locations since this Save was checked: reload the page, then try again. "
                                      "Nothing was saved.")
        for code, loc in loc_changes.items():
            df_.set_location(c, code, loc, who, _now())
        df_.add_rates(c, good, who, _now())
        if dflt_row:
            df_.add_default(c, dflt_row, who, _now())
        audit.record("freight_rate", "Freight charges", "saved", None,
                     {"rates_added": good, "default_added": dflt_row, "locations": loc_changes}, who=who, c=c)
    _kick()                 # one costing again after the Save
    return dict(page(), saved=True, **out)


def _kick():
    from rules import brain
    brain.ensure("freight rates")       # every purchase's comparison follows its lane's rate (part F1)
