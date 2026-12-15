"""Blend yarn prices (3 Dec 2026, blends part): Market prices > Yarn prices, its Excel template, and the assistant's mirrors.

A blend is costed from its fibres' yarns (blends.py). Those yarns are rows of the rate master's Yarn_Rates with a fibre
family as their Blend (Polyester, Viscose, Linen, Elastane, Wool ...) or a blended yarn (Poly Cotton 65/35). Until GP enters
a price with its source, each is a Placeholder and every costing on it says "Tool unsure: rates not confirmed yet".

An admin or a rates editor (do:edit_rates) changes them here, with the guards of the rate tables:
  - the stamp: a change is made against the table as read (its `stamp`); if someone changed the blend yarns since, nothing is
    saved (409), so a template filled from an old download never overwrites a newer price;
  - a large change: a rate moved to more than twice, or under half, the rate in use needs large_change_confirmed;
  - a price needs its source (what it rests on: a quote, a price list, a circular); without one it stays a Placeholder (rule 4);
  - every save is a new rate master version (the old one kept), and each change is recorded with who, when, the file and every
    row taken or turned down by its number (db/040_blend_yarn_uploads.sql).
A new yarn (a family and a count the yarn master has not got) is added the same way. Cotton yarns are not changed here (Market prices >
Yarn prices and Rates and settings > Mill rate card).
"""
import datetime as dt
import hashlib
import io
import json
import re

import pandas as pd

import blends
import store
from rules import common
from rules import uploads as upload_log      # IA v3 part H: each file brought in gets its row on the Uploads page
from foundation import audit
from foundation import clock

TEMPLATE_COLUMNS = ["Yarn key", "Yarn family", "Count", "Count Ne", "Rate in use Rs/kg", "Confirmed", "Basis now",
                    "New rate Rs/kg", "Rate date (YYYY-MM-DD)", "Source"]
LARGE = 2.0
MAX_RATE = 20000.0
# what GP is asked for (the report of 3 Dec 2026): a price for each family over the counts bought, so every blend in the
# purchases sits within the count tolerance of a priced yarn
ASKED = [
    ("Polyester", "spun 20s to 60s (Ne 20, 30, 40, 50); filament 50D, 75D, 100D, 150D"),
    ("Viscose", "spun 20s to 50s (Ne 20, 30, 40, 2/40)"),
    ("Polyester Viscose 65/35 (PV)", "2/30, 2/40, 2/50, 30s, 40s"),
    ("Polyester Cotton 65/35 (PC) and CVC 60/40", "30s, 40s, 45s"),
    ("Linen", "25, 40, 60 lea (Nm 14 to 36); cotton-linen 55/45 at 40 lea if a blended yarn is bought"),
    ("Elastane (spandex)", "40D and 70D, Rs a kg of elastane; the core-spinning charge a kg of stretch yarn"),
    ("Modal, Lyocell (Tencel)", "30s, 40s, 50s"),
    ("Wool (worsted)", "2/48 Nm, 2/60 Nm"),
    ("Nylon", "filament 40D, 70D"),
]


def _now():
    return store._now()


def _is_cotton(blend):
    return str(blend).startswith("Cotton") or str(blend).startswith("Organic Cotton")


def families(m):
    """The yarn families a blend yarn may belong to: Fibre_Factors' families (but cotton) and the blended yarns' blends."""
    fam = [str(r["Yarn family"]) for r in blends.factors(m).values() if str(r["Yarn family"]) != "Cotton"]
    fam += [str(r["Blend"]) for r, _ in blends._blended_yarns(m)]
    return list(dict.fromkeys(fam))


def rows(m):
    """The blend yarns of the yarn master (Yarn_Rates rows whose Blend is not cotton), as the page shows them."""
    yr = m["Yarn_Rates"]
    out = []
    for i, r in enumerate(yr.to_dict("records")):
        if _is_cotton(r["Blend"]):
            continue
        out.append({"key": r["Yarn key"], "family": str(r["Blend"]), "count": str(r["Count"]), "ne": round(float(r["Count Ne (resultant)"]), 2),
                    "rate": common.clean(pd.to_numeric(r["Rate Rs/kg"], errors="coerce")), "date": common.clean(r["Rate date"]), "basis": str(r["Basis"]),
                    # a yarn with no price yet (D14) has nothing confirmed
                    "confirmed": not str(r["Basis"]).startswith(blends.PH) and pd.notna(pd.to_numeric(r["Rate Rs/kg"], errors="coerce")), "kind": "Filament" if blends._is_filament(r["Count"]) else "Spun"})
    return out


def stamp(m):
    """A short fingerprint of the blend yarns and the fibre factors as they are now."""
    val = json.dumps([rows(m), common.records(m[blends.FACTORS]) if blends.FACTORS in m else None], sort_keys=True, default=str)
    return hashlib.sha256(val.encode()).hexdigest()[:16]


def page():
    m = common.get_masters()
    rs = rows(m)
    with store.get().tx() as c:
        got = c.all("SELECT id, how, filename, rows_taken, rows_refused, rate_version, entered_by, entered_at FROM blend_yarn_entry "
                    "ORDER BY id DESC LIMIT 30")
    entries = [{"id": i, "how": how, "file": f, "taken": json.loads(t or "[]"), "refused": json.loads(r or "[]"), "rate_version": v, "by": by, "at": at}
               for i, how, f, t, r, v, by, at in got]
    return {"yarns": rs, "families": families(m), "factors": common.records(m[blends.FACTORS]) if blends.FACTORS in m else None,
            "stamp": stamp(m), "confirmed": sum(1 for r in rs if r["confirmed"]), "placeholders": sum(1 for r in rs if not r["confirmed"]),
            "tolerance": blends.tolerance(m), "asked": [{"family": a, "counts": b} for a, b in ASKED], "entries": entries,
            "rule": blends.__doc__.split("\n\n")[1], "who_may": "do:edit_rates",
            "note": ("A blend is costed on its fibres' yarns. Each yarn without a price from a source is a placeholder, and every blend "
                     "costed on it says 'Tool unsure: rates not confirmed yet' and stays out of every firm total.")}


def _check(row, m, by_key, fams, today):
    """One price typed or uploaded: (clean change, None) or (None, why)."""
    key = str(row.get("key") or "").strip()
    family, count = str(row.get("family") or "").strip(), str(row.get("count") or "").strip()
    if not key and family and count:
        c = blends.read_count(count, family)            # the family is the content: "60 L" on Linen is lea
        fam = next((f for f in fams if f.lower() == family.lower()), family)
        if c is not None:
            # the yarn of that family, count and kind if the master has it, however the count is spelt ('40s' is '40S'); else
            # a new yarn, its count written as the master writes it
            same = [r for r in by_key.values() if r["family"].lower() == fam.lower() and r["kind"] == c["kind"]
                    and blends._is_ply(r["count"]) == c["ply"] and abs(r["ne"] - c["ne"]) < 0.01]
            key = same[0]["key"] if same else f"{fam} {blends.norm_count(c)}"
            family, count = fam, blends.norm_count(c)
        else:
            key = f"{family} {count}"
    if not key:
        return None, "no yarn: give the yarn key, or its family and count"
    key = next((k for k in by_key if k.lower() == key.lower()), key)      # a key typed in another case is the same yarn
    old = by_key.get(key)
    if old is None and key.lower() in {str(k).lower() for k in m["Yarn_Rates"]["Yarn key"]}:
        return None, f"{key} is a cotton yarn: change it on Market prices > Yarn prices"
    try:
        rate = float(str(row.get("rate")).replace(",", ""))
    except (TypeError, ValueError):
        return None, "the rate is not a number"
    if not 0 < rate <= MAX_RATE:
        return None, f"the rate must be above 0 and at most Rs {MAX_RATE:,.0f} a kg"
    day = str(row.get("date") or "").strip()[:10] or today
    try:
        if dt.date.fromisoformat(day) > clock.today_india():
            return None, f"the date {day} is still to come"
    except ValueError:
        return None, f"the date {day!r} is not a date (YYYY-MM-DD)"
    source = str(row.get("source") or "").strip()[:200]
    if not source:
        return None, "no source: say what the price rests on (a quote, a price list, a circular); without one it stays a placeholder"
    if old is None:
        if family not in fams:
            return None, f"'{family or '(blank)'}' is not a yarn family ({', '.join(fams)})"
        c = blends.read_count(count, family)            # the family is the content: "60 L" on Linen is lea
        if c is None:
            return None, f"the count {count!r} does not read (write 40s, 2/40, 60 lea, 36 Nm or 75D)"
        ne = c["ne"]
    else:
        family, count, ne = old["family"], old["count"], old["ne"]
    return {"key": key, "family": family, "count": count, "ne": round(ne, 2), "old": None if old is None else old["rate"], "new": rate,
            "date": day, "source": source}, None


def _large(changes):
    return [f"{c['key']}: Rs {c['old']:g} to Rs {c['new']:g}" for c in changes
            if c["old"] and not (1 / LARGE <= c["new"] / c["old"] <= LARGE)]


AUDIT = "blend_yarn_rate"
audit.ENTITIES.setdefault(AUDIT, "Blend yarn prices")


def _apply(changes, how, who, based_on, filename="", refused=()):
    """Write the changes as one new rate master version and record the entry and the change record, all in one transaction
    under the rate master's own lock (the cold review of 3 Dec 2026): the stamp is checked again there, on the latest version,
    so two editors never overwrite each other, and the rate version named is the one this save made. Returns its id."""
    import masters
    st = store.get()
    version, existed = None, set()
    with st.tx(write="rates" if changes else "blend_yarn_entry") as c:
        if changes:
            row = c.one("SELECT id, workbook FROM rate_version ORDER BY id DESC LIMIT 1")
            m = pd.read_excel(io.BytesIO(bytes(row[1])), sheet_name=None)
            _guard_stamp(m, based_on)
            yr = m["Yarn_Rates"].copy()
            for ch in changes:
                basis = f"{ch['source']} (entered {how} by {who or 'unknown'}, {clock.today_iso()})"
                hit = yr["Yarn key"] == ch["key"]
                if hit.any():
                    existed.add(ch["key"])          # a yarn of the master (one with no price yet too: its price is set, not a yarn added)
                    yr.loc[hit, "Rate Rs/kg"] = ch["new"]
                    yr.loc[hit, "Rate date"] = ch["date"]
                    yr.loc[hit, "Basis"] = basis
                else:
                    yr = pd.concat([yr, pd.DataFrame([{"Yarn key": ch["key"], "Blend": ch["family"], "Count": ch["count"], "Count Ne (resultant)": ch["ne"],
                                                        "Rate Rs/kg": ch["new"], "Rate date": ch["date"], "Basis": basis}]).reindex(columns=yr.columns)], ignore_index=True)
            held = set(masters.name_clashes(m["Yarn_Rates"]))          # R5: a yarn added must not take another yarn's Similar name
            clash = [x for x in masters.name_clashes(yr) if x not in held]
            if clash:
                raise common.Refused(400, "A Similar name must find one yarn only: " + "; ".join(clash[:5]) + ". Nothing was saved.")
            m["Yarn_Rates"] = yr
            st._insert_rates(c, masters.workbook(m), f"Blend yarn prices ({how}): " + ", ".join(f"{x['key']} Rs {x['new']:g}" for x in changes)[:400], who)
            version = c.one("SELECT max(id) FROM rate_version")[0]          # ours: written under the lock, in this transaction
        c.run("INSERT INTO blend_yarn_entry (how, filename, rows_taken, rows_refused, rate_version, entered_by, entered_at) "
              "VALUES (%s, %s, %s, %s, %s, %s, %s)", (how, filename or "", json.dumps(changes, default=str), json.dumps(list(refused)), version,
                                                       who or "", _now()))
        for ch in changes:          # the change record (part F0): each price, with the rate version it made
            label = "rate set" if ch.get("old") is not None else "price set" if ch["key"] in existed else "yarn added"
            audit.record(AUDIT, ch["key"], label,
                         None if ch.get("old") is None else {"rate": ch["old"]},
                         {"rate": ch["new"], "date": ch["date"], "source": ch["source"], "rate_version": version}, who=who, c=c,
                         detail={"how": how, "file": filename or ""})
    if changes:
        common._cache.pop("#rates", None)
        from rules import brain
        brain.ensure("blend yarn prices")       # every blend bought is costed again on them
    return version


def _guard_stamp(m, based_on):
    if not based_on:
        raise common.Refused(400, "Give based_on: the stamp of the blend yarns as read (the page, the template or blend_yarn_rates). Nothing was saved.")
    if based_on != stamp(m):
        raise common.Refused(409, "The blend yarns have changed since they were read (the stamp is not the same). Read them again; nothing was saved.")


def set_rate(payload, who="", how="typed"):
    """One blend yarn's price: {key (or family and count, for a new yarn), rate, date, source, based_on, large_change_confirmed}."""
    p = payload or {}
    m = common.get_masters()
    _guard_stamp(m, p.get("based_on"))
    by_key = {r["key"]: r for r in rows(m)}
    ch, why = _check(p, m, by_key, families(m), clock.today_iso())
    if why:
        raise common.Refused(400, why[0].upper() + why[1:] + ". Nothing was saved.")
    large = _large([ch])
    if large and not p.get("large_change_confirmed"):
        raise common.Refused(409, "This moves the rate to more than twice, or under half, the rate in use (" + "; ".join(large) + "). "
                                  "Confirm it to save. Nothing was saved.")
    version = _apply([ch], how, who, p.get("based_on"))
    return dict(page(), saved=ch, rate_version=version)


def template():
    """The Excel template: every blend yarn of the yarn master with its rate in use and whether it is confirmed, the new rate,
    date and source to fill; blank rows to add a yarn (family and count); the stamp of what it was made from."""
    m = common.get_masters()
    rs = rows(m)
    data = [{"Yarn key": r["key"], "Yarn family": r["family"], "Count": r["count"], "Count Ne": r["ne"], "Rate in use Rs/kg": r["rate"],
             "Confirmed": "Yes" if r["confirmed"] else "No: placeholder", "Basis now": r["basis"], "New rate Rs/kg": None,
             "Rate date (YYYY-MM-DD)": None, "Source": None} for r in rs]
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        pd.DataFrame(data, columns=TEMPLATE_COLUMNS).to_excel(xw, sheet_name="Blend yarn prices", index=False)
        pd.DataFrame({"How to fill it": [
            "One row per yarn. Fill New rate Rs/kg (rupees a kilo, ex-spinner, without GST), the date the price is for (blank: today) and its Source "
            "(a quote, a price list, a circular). A row without a new rate is skipped.",
            "A price without a source is turned down: with no source a rate stays a placeholder (rule 4), and every blend costed on it stays 'Tool unsure'.",
            "To add a yarn the master has not got, add a row with Yarn family (one of: " + ", ".join(families(m)) + ") and Count (40s, 2/40, 60 lea, 36 Nm, "
            "75D), leaving Yarn key blank.",
            "Elastane is priced a kilo of elastane; the core-spinning charge a kilo of stretch yarn is on Rate tables > Fibre factors.",
            "A rate moved to more than twice, or under half, the rate in use is turned down unless the upload is confirmed (the screen asks).",
            "If the blend yarns change after this template was downloaded, the upload is refused: download a fresh one.",
            f"Stamp: {stamp(m)}"]}).to_excel(xw, sheet_name="Read me", index=False)
    return common.Download(buf.getvalue(), "Blend yarn prices template.xlsx")


@upload_log.logs("Blend yarn template", counts=upload_log.blend_counts, skip=upload_log.blend_waiting)
def upload(filename, data, who="", large_change_confirmed=False, how="template"):
    """The template filled in: each row with a new rate checked (a yarn of the master or a family and a count that reads, a rate
    above 0, a date not to come, a source); the good ones saved as one new rate version, the rest listed by row number with why."""
    try:
        book = pd.read_excel(io.BytesIO(data), sheet_name=None, dtype=str)
    except Exception as e:
        raise common.Refused(400, f"{filename or 'The file'} could not be read as the blend yarn prices template ({type(e).__name__}).")
    t = book.get("Blend yarn prices")
    if t is None:
        t = next(iter(book.values()))
    t = t.fillna("")
    missing = [x for x in ("Yarn key", "Yarn family", "Count", "New rate Rs/kg", "Source") if x not in t.columns]
    if missing:
        raise common.Refused(400, f"{filename or 'The file'} is not the blend yarn prices template: {', '.join(missing)} missing.")
    m = common.get_masters()
    readme = " ".join(" ".join(map(str, v.fillna("").values.ravel())) for k, v in book.items() if k == "Read me")
    hit = re.search(r"Stamp: ([0-9a-f]{16})", readme)
    stamp_now = hit.group(1) if hit else None
    _guard_stamp(m, stamp_now)
    by_key, fams, today = {r["key"]: r for r in rows(m)}, families(m), clock.today_iso()
    good, refused, seen = [], [], set()
    for i, r in enumerate(t.to_dict("records"), start=2):
        if not str(r.get("New rate Rs/kg", "")).strip():
            continue
        ch, why = _check({"key": r.get("Yarn key"), "family": r.get("Yarn family"), "count": r.get("Count"), "rate": r.get("New rate Rs/kg"),
                          "date": r.get("Rate date (YYYY-MM-DD)"), "source": r.get("Source")}, m, by_key, fams, today)
        if ch and ch["key"] in seen:
            ch, why = None, f"{ch['key']} is priced twice in this file"
        if why:
            refused.append({"row": i, "why": why})
            continue
        seen.add(ch["key"])
        if _large([ch]) and not large_change_confirmed:
            refused.append({"row": i, "why": "more than twice, or under half, the rate in use (" + _large([ch])[0] + "): confirm the upload to take it",
                            "large": True})
            continue
        good.append(ch)
    if any(x.get("large") for x in refused):
        # a large move not confirmed: nothing is saved, so the confirmed upload of the same file saves every good row at once
        # (saving the others first would change the stamp, and the confirmed pass would be refused: the cold review of 3 Dec)
        return {"taken": 0, "held": len(good), "refused": refused, "rate_version": None, "saved": False, "page": page()}
    version = _apply(good, how, who, stamp_now, filename, refused)
    return {"taken": len(good), "held": 0, "refused": refused, "rate_version": version, "saved": bool(good), "page": page()}
