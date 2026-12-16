"""Bring in a yarn list (GP, 12 Dec 2026; part K16-K18): Market prices > Yarn prices > Edit, on All, "Bring in a yarn list".

GP's yarn list is an Excel file in GP's own format: Composition · Count · Resultant count in Ne · Rs/kg, its heading row found
by "Composition" and "Count" (row 2 in GP's; headings read in any case, spaces trimmed: "count", "Resultant Count in NE ",
"Rs/KG"). Resultant count and Rs/kg may be blank.

Each row of the file:
  - a yarn already in the yarn master (Yarn_Rates) is left exactly as it is, even when the file gives it a price: the same
    Composition (case and spaces ignored), the same count by blends.norm_count ("80/2" is "2/80", "Cotton 40" is "Cotton 40S")
    and the same words after the count ("Cotton 40s Melange" is another yarn than "Cotton 40S");
  - a yarn written twice in the file is taken once;
  - not added, with its reason: no Composition or no Count; a count that cannot be read (blends.read_count, D11-D13) with no
    resultant count given; a new key that is already another yarn's; a Rs/kg that is not a number above 0, or above
    Rs 20,000 a kg (as the blend template);
  - every other row is added: Yarn key = Composition + " " + Count as written (spaces trimmed), Blend = Composition, Count as
    written, the resultant count (given, else read from the count; two decimals). Rs/kg blank is Rs 1, "Placeholder: no price
    yet (Rs 1)", no Rate date (GP, 14 Dec 2026, R3; replaced D14's blank) unless the file gives one (GP's answer Q13a): with the source typed beside the file it is saved with that
    source as its Basis and the day of the upload as its Rate date; with no source it is kept as
    "Placeholder: from <file name>" (rule 4).

The whole file is one new rate master version, written under the rate master's own lock (as rules/blend_rates.py writes):
nothing is written when nothing is added. Its row on the Uploads page is the "Yarn prices" kind's (rules/uploads.py). No rate
already in the master is changed by a yarn list (today's file only adds yarns)."""
import io
import re

import pandas as pd

import blends
import masters
import store
from foundation import audit, clock
from rules import common
from rules import uploads as upload_log

NO_PRICE = "No price yet"          # the Basis of a yarn row with Rs/kg blank (D14; rules/rates.py's Yarn_Rates rule)
MAX_RATE = 20000.0                 # Rs a kg, as the blend template (rules/blend_rates.py MAX_RATE)
LIMIT = 5 * 1024 * 1024
AUDIT = "yarn_list"
audit.ENTITIES.setdefault(AUDIT, "Yarn list brought in")
# words of a count that say its system, not the yarn: "40S", "20 D", "2/80 Nm", "60 Lea", "1/48SNM"
_UNIT_WORDS = {"lea", "slea", "nm", "snm", "nml", "den", "denier", "tex", "ply", "ne", "nec", "fil", "filament", "spun"}
_BLANK = {"", "-", "–", "—", "nan", "none", "na", "n/a"}


def _text(v):
    """A cell as text, spaces trimmed and run together; a blank cell (or nan) is ''."""
    if v is None or (isinstance(v, float) and v != v):
        return ""
    return re.sub(r"\s+", " ", str(v)).strip()


def _head(v):
    return re.sub(r"\s+", " ", _text(v).lower())


def _col(heads, *want):
    """The column whose heading (lower case, spaces trimmed) is one of want, or starts with the first of them."""
    for i, h in enumerate(heads):
        if h in want or h.replace(" ", "") in [w.replace(" ", "") for w in want]:
            return i
    for i, h in enumerate(heads):
        if h.startswith(want[0]):
            return i
    return None


def words_after(count):
    """The words of a count cell that name the yarn, not its count system: "40S Melange" -> ("melange",); "2/80 Nm" -> ()."""
    return tuple(w for w in re.findall(r"[a-z]{3,}", str(count or "").lower()) if w not in _UNIT_WORDS)


def match_key(composition, count, ne=None):
    """What makes two yarns the same (K16): the composition (case and spaces ignored), the count as the yarn master writes it,
    and the words after the count. None when the count cannot be read and no resultant count is given."""
    comp = re.sub(r"\s+", "", str(composition or "").lower())
    c = blends.read_count(count, composition)      # the one count reader: '60 L' on a linen composition is 60 lea
    if c is not None:
        cnt = blends.norm_count(c).lower()
    elif ne is not None:
        cnt = f"ne{round(float(ne), 2):g}"
    else:
        return None
    return comp, cnt, words_after(count)


def _num(v):
    t = _text(v).replace(",", "")
    if t.lower() in _BLANK:
        return None
    try:
        return float(t)
    except ValueError:
        return "bad"


def read_rows(filename, data):
    """The file's rows: [{row (the Excel row number), composition, count, ne (a number or None), rate (a number, None, or
    'bad')}], from the first sheet that has a heading row with Composition and Count."""
    try:
        book = pd.read_excel(io.BytesIO(data), sheet_name=None, header=None, dtype=object)
    except Exception as e:
        raise common.Refused(400, f"{filename or 'The file'} could not be read as an Excel yarn list ({type(e).__name__}).")
    for sheet in book.values():
        for i in range(min(len(sheet), 30)):
            heads = [_head(v) for v in sheet.iloc[i].tolist()]
            ci, ki = _col(heads, "composition"), _col(heads, "count")
            if ci is None or ki is None or heads[ki] != "count":
                continue
            ni = _col(heads, "resultant count in ne", "resultant count", "resultant")
            ri = _col(heads, "rs/kg", "rs per kg", "rate rs/kg", "rs / kg")
            out = []
            for j in range(i + 1, len(sheet)):
                r = sheet.iloc[j].tolist()
                cell = lambda k: r[k] if k is not None and k < len(r) else None
                comp, count = _text(cell(ci)), _text(cell(ki))
                ne, rate = _num(cell(ni)), _num(cell(ri))
                if not comp and not count and ne is None and rate is None:
                    continue
                out.append({"row": j + 1, "composition": comp, "count": count, "ne": ne, "rate": rate})
            return out
    raise common.Refused(400, f"{filename or 'The file'} is not a yarn list: no heading row with Composition and Count was found.")


def plan(rows, yr, filename, source):
    """What the file does to the yarn master yr (Yarn_Rates), saving nothing: {added: [new rows], already: [...],
    repeated: [...], refused: [{row, why}]}."""
    have, keys = set(), {str(k).strip().lower() for k in yr["Yarn key"]}
    for r in yr.to_dict("records"):
        ne = pd.to_numeric(r.get("Count Ne (resultant)"), errors="coerce")
        k = match_key(r.get("Blend"), r.get("Count"), None if pd.isna(ne) else ne)
        if k is not None:
            have.add(k)
    today = clock.today_iso()
    added, already, repeated, refused, seen = [], [], [], [], set()
    for r in rows:
        name = f"{r['composition']} {r['count']}".strip()
        if not r["composition"] or not r["count"]:
            refused.append({"row": r["row"], "yarn": name, "why": "no Composition" if not r["composition"] else "no Count"})
            continue
        ne = r["ne"]
        if ne == "bad" or (ne is not None and ne <= 0):
            refused.append({"row": r["row"], "yarn": name, "why": "the resultant count in Ne is not a number above 0"})
            continue
        c = blends.read_count(r["count"], r["composition"])
        if c is not None and c.get("assumed"):          # the yarn list is master data: no count read on an assumption (16 Dec 2026)
            refused.append({"row": r["row"], "yarn": name, "why": f"the count {r['count']!r} reads only on an assumption ({c['remark']}): "
                                                                 "write it plainly (40s, 2/40, 60 lea, 2/48 Nm or 75D)"})
            continue
        if c is None and ne is None:
            refused.append({"row": r["row"], "yarn": name, "why": f"the count {r['count']!r} cannot be read (write 40s, 2/40, 60 lea, 2/48 Nm or 75D), "
                                                                 "and no resultant count in Ne is given"})
            continue
        if ne is None:
            ne = c["ne"]
        k = match_key(r["composition"], r["count"], ne)
        if k in have:
            already.append({"row": r["row"], "yarn": name})
            continue
        if k in seen:
            repeated.append({"row": r["row"], "yarn": name})
            continue
        key = name
        if key.lower() in keys:
            refused.append({"row": r["row"], "yarn": name, "why": f"{key} is already another yarn's key in the yarn master"})
            continue
        rate = r["rate"]
        if rate is None or masters.is_rs1(rate):     # Rs 1 means no price yet (GP, 14 Dec 2026, R3; a typed 1 too, dec15 P3): no date
            rate, basis, date = masters.RS1, masters.RS1_BASIS, None
        elif rate == "bad" or not 0 < rate <= MAX_RATE:
            refused.append({"row": r["row"], "yarn": name, "why": f"the Rs/kg must be a number above 0 and at most Rs {MAX_RATE:,.0f} a kg"})
            continue
        else:
            basis, date = (source if source else f"Placeholder: from {filename or 'a yarn list'}"), today
        seen.add(k)
        keys.add(key.lower())
        added.append({"row": r["row"], "Yarn key": key, "Blend": r["composition"], "Count": r["count"], "Count Ne (resultant)": round(float(ne), 2),
                      "Rate Rs/kg": rate, "Rate date": date, "Basis": basis})
    return {"added": added, "already": already, "repeated": repeated, "refused": refused}


def words(p):
    """The one line the screen says (K17): "7 added with no price yet · 1 already there · 1 repeated in the file · 1 not added"."""
    n = lambda k: len(p[k])
    blank = sum(1 for a in p["added"] if masters.is_rs1(a["Rate Rs/kg"], a["Basis"]))
    priced = n("added") - blank
    parts = []
    if blank:
        parts.append(f"{blank} added with no price yet")
    if priced:
        parts.append(f"{priced} added with a price")
    if not n("added"):
        parts.append("0 added")
    if n("already"):
        parts.append(f"{n('already')} already there")
    if n("repeated"):
        parts.append(f"{n('repeated')} repeated in the file")
    if n("refused"):
        parts.append(f"{n('refused')} not added")
    return " · ".join(parts)


def _counts(out, args=None):
    """Its row on the Uploads page: the file's rows / not added / added."""
    ref = out.get("refused") or []
    taken = len(out.get("added") or [])
    lines = [{"line": x.get("row"), "status": "left_out", "why": x.get("why")} for x in ref]
    lines += [{"line": x.get("row"), "status": "already", "why": f"{x['yarn']}: already in the yarn master"} for x in out.get("already") or []]
    lines += [{"line": x.get("row"), "status": "already", "why": f"{x['yarn']}: repeated in the file"} for x in out.get("repeated") or []]
    return {"total": taken + len(ref) + len(out.get("already") or []) + len(out.get("repeated") or []), "failed": len(ref), "passed": taken,
            "saved": bool(out.get("rate_version")), "lines": lines, "summary": {"words": out.get("words")}}


@upload_log.logs("Yarn prices", counts=_counts)
def upload(filename, data, who="", source=""):
    """POST /api/yarn-list/upload (do:edit_rates): the yarn list brought in. The yarns it adds are one new rate master version,
    written under the rate master's lock on the latest version (so two saves never overwrite each other); nothing is
    written when nothing is added."""
    import masters
    source = _text(source)[:200]
    rows = read_rows(filename, data)
    if not rows:
        raise common.Refused(400, f"{filename or 'The file'} has a heading row but no yarn under it.")
    st = store.get()
    version = None
    with st.tx(write="rates") as c:
        row = c.one("SELECT id, workbook FROM rate_version ORDER BY id DESC LIMIT 1")
        m = pd.read_excel(io.BytesIO(bytes(row[1])), sheet_name=None)
        yr = m["Yarn_Rates"]
        p = plan(rows, yr, filename, source)
        if p["added"]:
            new = pd.DataFrame([{k: v for k, v in a.items() if k != "row"} for a in p["added"]])
            for col in yr.columns:
                if col not in new.columns:
                    new[col] = "To be added" if col == "Dye charge" else None
            m["Yarn_Rates"] = pd.concat([yr, new[yr.columns]], ignore_index=True)
            reason = f"Yarn list {filename or ''} brought in: {len(p['added'])} yarns added".strip()
            st._insert_rates(c, masters.workbook(m), reason[:400], who)
            version = c.one("SELECT max(id) FROM rate_version")[0]          # ours: written under the lock, in this transaction
            for a in p["added"]:
                audit.record(AUDIT, a["Yarn key"], "yarn added", None,
                             {"rate": a["Rate Rs/kg"], "basis": a["Basis"], "ne": a["Count Ne (resultant)"], "rate_version": version},
                             who=who, c=c, detail={"file": filename or ""})
    if version is not None:
        common._cache.pop("#rates", None)
        from rules import brain
        brain.ensure("yarn list brought in")
    out = dict(p, rate_version=version, words=words(p), saved=version is not None)
    out["added"] = [{"row": a["row"], "key": a["Yarn key"], "ne": a["Count Ne (resultant)"], "rate": a["Rate Rs/kg"], "basis": a["Basis"]}
                    for a in p["added"]]
    return out
