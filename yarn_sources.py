"""Stage 6: the public sources of yarn and cotton prices GP approved (29 Nov 2026), and their readers.

Each source is read into monthly points (one figure per series per month, with its unit and where it is from), which a
person reviews before they are kept (rules/yarn_data.py). Nothing here keeps anything, changes a rate or a verdict.

A source is read from the web (on the server: public addresses only, through price_import's fetch, which refuses this
machine, a private network and the cloud's own addresses) or from the copy saved with the code (inputs/public_sources/,
the date of each copy in SAVED below), for a server that cannot reach the host.

The readers are plain functions of the bytes of a file, so the checks read the saved copies exactly as a fetch reads the
web: read_worldbank, read_wpi, read_txc_note, read_txc_lint, read_cai, read_market_file, read_rate_master_cotton.
"""
import datetime as dt
import gzip
import io
import json
import math
import os
import re

import pandas as pd

from foundation import clock

HERE = os.path.dirname(os.path.abspath(__file__))
SAVED_DIR = os.path.join(HERE, "inputs", "public_sources")
FIRST_MONTH = "2010-01"          # GP: monthly from 2010 onwards where it exists
CANDY_KG, QUINTAL_KG = 355.6, 100.0

# The sources, in the order the screens show them. on: the default of the on/off switch in Settings; why_off: what the
# setting says while it is off. GP's decision (29 Nov 2026): CAI and the Textile Commissioner are off until he turns
# them on.
SOURCES = {
    "worldbank": {
        "name": "World Bank Pink Sheet, monthly prices",
        "what": "Cotton A Index (US dollars a kilo) and Brent crude oil (US dollars a barrel), monthly since 1960; used from 2010",
        "url": "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx",
        "terms": "Creative Commons CC BY 4.0: free to reuse with a credit (World Bank Commodity Price Data, the Pink Sheet).",
        "on": True, "why_off": ""},
    "wpi": {
        "name": "Wholesale price index, item indices (Office of the Economic Adviser)",
        "what": "Monthly index numbers since April 2012: cotton yarn, raw cotton, synthetic (polyester) yarn, texturised yarn, "
                "viscose yarn, woollen yarn, viscose and polyester staple fibre, blended yarns. The 2011-12 base is linked "
                "into the 2022-23 base on the months both cover",
        "url": "https://eaindustry.nic.in/download_data_2223.asp",
        "terms": "Government of India statistics, published month by month for public use.",
        "on": True, "why_off": ""},
    "txc_note": {
        "name": "Office of the Textile Commissioner: Statistical Note on Textile and Apparel",
        "what": "Cone combed and hosiery combed cotton yarn, rupees a kilo, monthly from January 2021: Coimbatore (20s to "
                "80s), Amritsar and Ahmedabad",
        "url": "https://txcindia.gov.in/html/Economic%20and%20Statistic/Note%20on%20Textiles.pdf",
        "terms": "The Office's copyright policy: its material may be reproduced free of charge after taking permission, with "
                 "a credit to the Office.",
        "on": False, "why_off": "Off: not yet approved for use. The Textile Commissioner asks for permission before its material is "
                                "reproduced, and a credit. Turn it on once the Office has been asked, or its use has been approved."},
    "txc_lint": {
        "name": "Office of the Textile Commissioner: Lint cotton prices",
        "what": "Monthly average prices of lint cotton (Shankar-6, J-34, H-4, Bunny/Brahma, DCH-32), rupees a quintal, "
                "season by season since 2018-19 (from CAI's rates)",
        "url": "https://txcindia.gov.in/html/cottonstatistics.htm",
        "terms": "The Office's copyright policy: its material may be reproduced free of charge after taking permission, with "
                 "a credit to the Office.",
        "on": False, "why_off": "Off: not yet approved for use. The Textile Commissioner asks for permission before its material is "
                                "reproduced, and a credit."},
    "cai": {
        "name": "Cotton Association of India: daily spot rates",
        "what": "Shankar-6 (Gujarat ICS-105, 29 mm), rupees a candy, three days a month averaged, since October 2021",
        "url": "https://caionline.in/details/cai/spot-rates",
        "terms": "CAI's terms: content for personal and non-commercial use only; storing it for a commercial purpose needs "
                 "CAI's written consent.",
        "on": False, "why_off": "Off: not yet approved for use. CAI's terms allow personal, non-commercial use only. Turn it on once "
                                "CAI has given its consent for business budgeting."},
    "market_file": {
        "name": "The market file in hand",
        "what": "The 5,275 prices of 2019 to June 2026 that the dated yarn rates read: polyester filament, cotton (semi-combed), "
                "viscose and blended yarns and raw cotton, rupees a kilo, each series by its count, kind and spinner",
        "url": "", "terms": "The company's own file.", "on": True, "why_off": ""},
    "rate_master_cotton": {
        "name": "The rate master's cotton price history (Shankar-6)",
        "what": "Market prices > Cotton prices: Shankar-6, rupees a candy, as entered",
        "url": "", "terms": "The company's own data.", "on": True, "why_off": ""},
}
LOCAL = {"market_file", "rate_master_cotton"}       # read on the server from what it holds: no fetch, no saved copy
# the copies saved with the code: file, the day it was taken, where from
SAVED = {
    "worldbank": [("worldbank_CMO-Historical-Data-Monthly.xlsx", "2026-11-29", SOURCES["worldbank"]["url"])],
    "wpi": [("wpi_monthly_index_2011-12_base_202606.xls", "2026-11-29", "https://eaindustry.nic.in/indx_download_1112/monthly_index_202606.xls"),
            ("wpi_monthly_index_2022-23_base_202611.xlsx", "2026-11-29", "https://eaindustry.nic.in/indx_download_2223/wpi_monthly_index_202611.xlsx")],
    "txc_note": [("txc_Note_on_Textiles.pdf", "2026-11-29", SOURCES["txc_note"]["url"])],
    "txc_lint": [("txc_Lint_Cotton_Prices.xlsx", "2026-11-29", "https://txcindia.gov.in/html/Lint%20Cotton%20Prices%20for%20E%20%20S%2006052024.xlsx")],
    "cai": [("cai_spot_rates.json.gz", "2026-11-29", "https://caionline.in/details/cai/spot-rates/by/date")],
}

# fibre of a series: what the Settings' per-fibre choice and the yarn master's yarns are matched on
FIBRES = ["cotton", "polyester", "linen", "viscose", "wool", "others"]


def _month(y, m):
    return f"{int(y):04d}-{int(m):02d}"


def _num(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return None if (isinstance(v, float) and math.isnan(v)) else float(v)
    t = str(v).replace(",", "").strip()
    try:
        return float(t)
    except ValueError:
        return None


def _monthly(raw):
    """[(series, month, value, detail)] -> points: one per series and month, the average of the month's values."""
    by = {}
    for s, mo, v, d in raw:
        if v is None or not (v > 0) or mo < FIRST_MONTH:
            continue
        by.setdefault((s, mo), []).append((v, d))
    out = []
    for (s, mo), vals in sorted(by.items()):
        avg = sum(v for v, _ in vals) / len(vals)
        det = dict(vals[0][1] or {})
        if len(vals) > 1:
            det["values"] = [round(v, 4) for v, _ in vals][:40]
        out.append({"series": s, "month": mo, "value": round(avg, 4), "n": len(vals), "detail": det})
    return out


# ------------------------------------------------------------------ World Bank
def read_worldbank(data):
    """The Pink Sheet's monthly workbook: Cotton A Index ($/kg) and Brent crude ($/bbl), from 2010."""
    df = pd.read_excel(io.BytesIO(data), sheet_name="Monthly Prices", header=None)
    head = [str(x) for x in df.iloc[4]]
    want = {"wb.cotton_a": "Cotton, A Index", "wb.brent": "Crude oil, Brent"}
    raw, meta = [], {}
    for key, name in want.items():
        col = next((j for j, s in enumerate(head) if s.strip() == name), None)
        if col is None:
            raise ValueError(f"The World Bank workbook has no column '{name}' any more")
        unit = str(df.iloc[5, col]).strip("() ")
        meta[key] = {"label": f"World Bank: {name}", "unit": unit.replace("$", "US$ "), "fibre": "cotton" if "otton" in name else "polyester",
                     "kind": "driver"}
        for i in range(6, len(df)):
            hit = re.fullmatch(r"(\d{4})M(\d{2})", str(df.iloc[i, 0]).strip())
            if hit:
                raw.append((key, _month(hit.group(1), hit.group(2)), _num(df.iloc[i, col]), {}))
    return _monthly(raw), meta


# ------------------------------------------------------------------ Wholesale price index
# (series key, label, fibre, the 2011-12 base item code, the 2022-23 base item code); a code of None: not in that base
WPI_ITEMS = [
    ("wpi.cotton_yarn", "WPI: cotton yarn", "cotton", "1304010001", "1304010001"),
    ("wpi.raw_cotton", "WPI: raw cotton", "cotton", "1102010001", "1102010001"),
    ("wpi.synthetic_yarn", "WPI: synthetic (polyester) yarn", "polyester", "1304010002", "1310080001"),
    ("wpi.texturised_yarn", "WPI: texturised and twisted yarn", "polyester", "1304010005", "1310080004"),
    ("wpi.psf", "WPI: polyester staple fibre", "polyester", None, "1310080003"),
    ("wpi.polyester_spun", "WPI: polyester spun yarn", "polyester", None, "1304010002"),
    ("wpi.pc_yarn", "WPI: polyester cotton blended yarn", "others", None, "1304010004"),
    ("wpi.pv_yarn", "WPI: polyester viscose blended yarn", "others", None, "1304010005"),
    ("wpi.viscose_yarn", "WPI: viscose yarn (2022-23 base: viscose rayon and dacron yarn)", "viscose", "1304010003", "1304010007"),
    ("wpi.vsf", "WPI: viscose staple fibre", "viscose", "1310080003", "1310080006"),
    ("wpi.woollen_yarn", "WPI: woollen yarn", "wool", "1304010004", "1304010014"),
]
_MON3 = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def _wpi_table(data):
    """One WPI workbook -> (base, {item code: {month: index}}). The 2011-12 base's columns read INDX042012; the 2022-23
    base's Apr-23."""
    df = pd.read_excel(io.BytesIO(data), header=None)
    head = [str(x).strip() for x in df.iloc[0]]
    months, base = {}, None
    for j, s in enumerate(head):
        a = re.fullmatch(r"INDX(\d{2})(\d{4})", s)
        b = re.fullmatch(r"([A-Za-z]{3})-(\d{2})", s)
        if a:
            months[j], base = _month(a.group(2), a.group(1)), "2011-12"
        elif b and b.group(1).lower() in _MON3:
            months[j], base = _month(2000 + int(b.group(2)), _MON3[b.group(1).lower()]), "2022-23"
    if not months:
        raise ValueError("No month columns found in this WPI workbook")
    code_col = next(j for j, s in enumerate(head) if "CODE" in s.upper())
    out = {}
    for i in range(1, len(df)):
        code = str(df.iloc[i, code_col]).split(".")[0].strip()
        if code.isdigit():
            out[code] = {mo: _num(df.iloc[i, j]) for j, mo in months.items() if _num(df.iloc[i, j])}
    return base, out


def read_wpi(files):
    """The WPI item indices from the two bases' monthly workbooks (bytes, in any order). The 2011-12 base's figures are
    put on the 2022-23 base with the item's own linking factor: the average ratio of the two on the months both cover."""
    tables = dict(_wpi_table(d) for d in files)
    old, new = tables.get("2011-12", {}), tables.get("2022-23", {})
    if not new:
        raise ValueError("The 2022-23 base workbook of the WPI is needed (wpi_monthly_index_<month>.xlsx)")
    raw, meta = [], {}
    for key, label, fibre, oc, nc in WPI_ITEMS:
        n = new.get(nc) or {}
        o = old.get(oc) or {} if oc else {}
        if not n:
            continue
        both = sorted(set(n) & set(o))
        factor = sum(n[m] / o[m] for m in both) / len(both) if both else None
        det_l = {"base": "2022-23 = 100"}
        meta[key] = {"label": label, "unit": "index, 2022-23 = 100", "fibre": fibre, "kind": "index",
                     "note": (f"months before April 2023 are the 2011-12 base's figures times {factor:.4f} (the average ratio of "
                              f"the two bases over the {len(both)} months both cover)") if factor else "the 2022-23 base only (from April 2023)"}
        for mo, v in o.items():
            if factor and mo not in n:
                raw.append((key, mo, v * factor, {"base": "2011-12, linked", "as_published": v, "factor": round(factor, 6)}))
        for mo, v in n.items():
            raw.append((key, mo, v, det_l))
    return _monthly(raw), meta


def wpi_links(page_html, base_url="https://eaindustry.nic.in/"):
    """The newest monthly workbooks of both bases named on the download pages (their names change every month)."""
    from urllib.parse import urljoin
    found = re.findall(r'href="([^"]*(?:monthly_index_\d{6}\.xls|wpi_monthly_index_\d{6}\.xlsx))"', page_html, re.I)
    newest = {}
    for f in found:
        kind = "2022-23" if "wpi_monthly" in f.lower() else "2011-12"
        if kind not in newest or f > newest[kind]:
            newest[kind] = f
    return {k: urljoin(base_url, v) for k, v in newest.items()}


# ------------------------------------------------------------------ the Textile Commissioner's note (PDF)
_MLAB = re.compile(r"([A-Z][a-z]{2})-(\d\d)")


def read_txc_note(data):
    """Table 1.2 of the Statistical Note: cone combed (and hosiery combed) cotton yarn, Rs/kg, by centre and count. The
    PDF's text is read in order: a centre's heading, its counts, then each month's figure and growth, count by count."""
    import pymupdf
    doc = pymupdf.open(stream=data, filetype="pdf")
    lines = []
    for page in doc:
        lines += [l.strip() for l in page.get_text().splitlines() if l.strip()]
    raw, meta = [], {}
    kind, centre, counts, header = None, None, [], []
    i = 0
    while i < len(lines):
        ln = lines[i]
        if "Market Price movement of" in ln:
            kind = "hosiery" if "Hosiery" in ln else "cone" if "Cone" in ln else None
            nxt = " ".join(lines[i:i + 2])
            hit = re.search(r"Centre-\s*wise details:\s*([A-Za-z]+)", nxt)
            centre, counts, header = (hit.group(1) if hit else centre), [], []
        elif "Centre- wise details:" in ln or "Centre-wise details:" in ln:
            centre, counts, header = re.search(r"details:\s*([A-Za-z]+)", ln).group(1), [], []
        elif re.fullmatch(r"\d{2}s", ln):
            header.append(int(ln[:-1]))
        elif kind and centre and _MLAB.fullmatch(ln) and _MON3.get(ln[:3].lower()):
            if header:
                counts, header = sorted(set(header)), []
            n = len(counts)
            vals = []
            for v in lines[i + 1:i + 1 + 2 * n]:      # the figures and growths; the last row of a table can stop short
                if not re.fullmatch(r"-?\d+(?:\.\d+)?|-", v):
                    break
                vals.append(v)
            vals = vals[:len(vals) - len(vals) % 2]
            if n and vals:
                mo = _month(2000 + int(ln[4:6]), _MON3[ln[:3].lower()])
                for k, c in enumerate(counts[:len(vals) // 2]):
                    v = _num(vals[2 * k]) if vals[2 * k] != "-" else None
                    key = f"txc.{kind}.{centre.lower()}.{c}s"
                    meta.setdefault(key, {"label": f"Textile Commissioner: {'cone' if kind == 'cone' else 'hosiery'} combed cotton yarn {c}s, {centre}",
                                          "unit": "Rs/kg", "fibre": "cotton", "kind": "price", "count": c, "centre": centre})
                    raw.append((key, mo, v, {}))
                i += 1 + len(vals)
                continue
        elif ln.startswith("1.3") or "Note on Man-made" in ln:
            kind = None
        i += 1
    if not raw:
        raise ValueError("No cotton yarn price table was found in this PDF")
    return _monthly(raw), meta


def txc_lint_link(page_html, base_url="https://txcindia.gov.in/html/"):
    from urllib.parse import urljoin
    hit = re.search(r'href="([^"]*Lint[^"]*\.xlsx?)"', page_html, re.I)
    return urljoin(base_url, hit.group(1)) if hit else None


_SEASON_MONTHS = {"october": 10, "november": 11, "december": 12, "january": 1, "february": 2, "march": 3, "april": 4,
                  "may": 5, "june": 6, "july": 7, "august": 8, "september": 9}


def read_txc_lint(data):
    """The lint cotton workbook: blocks of varieties (a 'Month' row naming them, a row of seasons), monthly Rs/quintal."""
    df = pd.read_excel(io.BytesIO(data), header=None)
    raw, meta = [], {}
    for i in range(len(df)):
        if str(df.iloc[i, 0]).strip() != "Month":
            continue
        names, seasons = {}, {}
        cur = None
        for j in range(1, df.shape[1]):
            v = df.iloc[i, j]
            if isinstance(v, str) and v.strip():
                cur = v.strip()
            s = str(df.iloc[i + 1, j]).strip()
            if cur and re.fullmatch(r"\d{4}-\d{2}", s):
                names[j], seasons[j] = cur, int(s[:4])
        for r in range(i + 2, min(i + 15, len(df))):
            mname = str(df.iloc[r, 0]).strip().lower()
            if mname not in _SEASON_MONTHS:
                continue
            mo = _SEASON_MONTHS[mname]
            for j, variety in names.items():
                y = seasons[j] + (0 if mo >= 10 else 1)
                slug = re.sub(r"[^a-z0-9]+", "_", variety.lower()).strip("_")
                key = f"txc.lint.{slug}"
                meta.setdefault(key, {"label": f"Textile Commissioner: lint cotton {variety}" + (" (Shankar-6)" if variety == "S-6" else ""),
                                      "unit": "Rs/quintal", "fibre": "cotton", "kind": "price", "raw_cotton": True})
                raw.append((key, _month(y, mo), _num(df.iloc[r, j]), {"season": f"{seasons[j]}-{str(seasons[j] + 1)[2:]}"}))
    if not raw:
        raise ValueError("No lint cotton price table was found in this workbook")
    return _monthly(raw), meta


# ------------------------------------------------------------------ CAI spot rates
CAI_POST = "https://caionline.in/details/cai/spot-rates/by/date"
CAI_FIRST = dt.date(2021, 10, 1)


def cai_days(first=CAI_FIRST, last=None):
    """The days asked for: the 5th, 15th and 25th of each month (the next day when that is a Sunday)."""
    last = last or clock.today_india()
    y, m = first.year, first.month
    while (y, m) <= (last.year, last.month):
        for d0 in (5, 15, 25):
            d = dt.date(y, m, d0)
            if d.weekday() == 6:
                d += dt.timedelta(days=1)
            if first <= d <= last:
                yield d
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def cai_shankar6(reply):
    """Shankar-6 from one day's reply: Gujarat ICS-105, 29 mm, rupees a candy (None when that day has none)."""
    for r in (reply or {}).get("list") or []:
        if str(r.get("grade_standard", "")).startswith("ICS-105") and str(r.get("growth", "")).strip().upper() == "GUJ" \
                and re.sub(r"\s", "", str(r.get("staple", ""))) == "29mm":
            v = _num(r.get("per_candy"))
            return v if v and v > 0 else None
    return None


def read_cai(replies):
    """{'dd-mm-yyyy': reply} -> the month's Shankar-6, the average of the days that have it."""
    raw = []
    for day, rep in replies.items():
        d = dt.datetime.strptime(day, "%d-%m-%Y").date()
        v = cai_shankar6(rep)
        if v:
            raw.append(("cai.s6", _month(d.year, d.month), v, {"days": [day]}))
    pts = _monthly(raw)
    by = {}
    for s, mo, v, d in raw:
        by.setdefault(mo, []).append(d["days"][0])
    for p in pts:
        p["detail"] = {"days": sorted(by[p["month"]])}
    meta = {"cai.s6": {"label": "CAI: Shankar-6 (Gujarat ICS-105, 29 mm) spot rate", "unit": "Rs/candy", "fibre": "cotton", "kind": "price",
                       "raw_cotton": True}}
    if not pts:
        raise ValueError("No Shankar-6 rate in CAI's replies")
    return pts, meta


# ------------------------------------------------------------------ what the server holds
def _slug(*parts):
    return re.sub(r"[^a-z0-9/]+", "_", " ".join(str(p) for p in parts if p).lower()).strip("_")


_CAT_FIBRE = {"cotton yarn": "cotton", "polyester yarn": "polyester", "viscose yarn": "viscose", "linen yarn": "linen",
              "raw cotton": "cotton", "blended yarn": "others"}


def read_market_file(path, month_of):
    """The market file in hand (sheet Yarn_Master): one series per category, material, count, kind and spinner, in
    rupees a kilo (the standard price), its month read as stage 5 reads it (month_of: rules/dated._market_month). A month
    with prices with and without GST uses those without (stage 5's rule)."""
    df = pd.read_excel(path, sheet_name="Yarn_Master")
    raw, meta, gst = [], {}, {}
    for r in df.iloc[:, :20].astype(object).where(pd.notna(df.iloc[:, :20]), None).to_dict("records"):
        unit = str(r.get("Standard Unit") or "").replace(" ", "").lower()
        v = _num(r.get("Standard Price"))
        if unit not in ("₹/kg", "rs/kg") or not v:
            continue
        mo = month_of(r.get("Date"), r.get("Year"), r.get("Month"))
        if not mo:
            continue
        cat = str(r.get("Yarn Category") or "").strip()
        parts = (cat, r.get("Material"), r.get("Count"), r.get("Variant"), r.get("Supplier / Mill"))
        key = "mkt." + _slug(*parts)
        has_gst = str(r.get("GST Included") or "").lower().startswith("yes")
        meta.setdefault(key, {"label": "Market file: " + ", ".join(str(p).strip() for p in parts if p), "unit": "Rs/kg",
                              "fibre": _CAT_FIBRE.get(cat.lower(), "others"), "kind": "price", "category": cat,
                              "count": str(r.get("Count") or ""), "variant": str(r.get("Variant") or ""),
                              "raw_cotton": cat.lower() == "raw cotton"})
        gst.setdefault((key, mo), set()).add(has_gst)
        raw.append((key, mo, v, {"gst": has_gst}))
    keep = [x for x in raw if not (x[3]["gst"] and False in gst[(x[0], x[1])])]
    return _monthly(keep), meta


def read_rate_master_cotton(table):
    """Market prices > Cotton prices (the rate master's Cotton_Prices): Shankar-6, rupees a candy."""
    raw = []
    for r in table.to_dict("records"):
        d = pd.to_datetime(r.get("Date"), errors="coerce")
        v = r.get("Variety")
        v = "" if v is None or (isinstance(v, float) and math.isnan(v)) else str(v)
        if pd.isna(d) or re.sub(r"[^a-z0-9]", "", v.lower()) not in ("", "shankar6"):     # Shankar-6 alone (blank is Shankar-6), as rules/common.cotton_variety
            continue
        raw.append(("rm.s6", _month(d.year, d.month), _num(r.get("Price")), {}))
    return _monthly(raw), {"rm.s6": {"label": "Rate master: Shankar-6 cotton price history", "unit": "Rs/candy", "fibre": "cotton",
                                     "kind": "price", "raw_cotton": True}}


# ------------------------------------------------------------------ reading a source
def saved_copy(source):
    """The copies saved with the code for this source: [(path, day taken, where from)]."""
    return [(os.path.join(SAVED_DIR, f), day, url) for f, day, url in SAVED.get(source, [])]


def read_saved(source):
    """Read a source from the copy saved with the code. Returns (points, meta, about)."""
    files = saved_copy(source)
    if not files or not all(os.path.exists(p) for p, _, _ in files):
        raise ValueError("No copy of this source was saved with the code")
    blobs = [open(p, "rb").read() for p, _, _ in files]
    about = {"how": "saved copy", "files": [{"file": os.path.basename(p), "taken": day, "from": url} for p, day, url in files]}
    if source == "worldbank":
        return (*read_worldbank(blobs[0]), about)
    if source == "wpi":
        return (*read_wpi(blobs), about)
    if source == "txc_note":
        return (*read_txc_note(blobs[0]), about)
    if source == "txc_lint":
        return (*read_txc_lint(blobs[0]), about)
    if source == "cai":
        return (*read_cai(json.loads(gzip.decompress(blobs[0]).decode("utf8"))), about)
    raise ValueError(f"No saved copy for {source}")


def read_web(source, get, progress=lambda done, total: None):
    """Read a source from the web. get(url, method='GET', form=None) -> bytes: the fetch (price_import's, public
    addresses only). Returns (points, meta, about)."""
    s = SOURCES[source]
    took = []

    def fetch(url, **kw):
        took.append(url)
        return get(url, **kw)
    if source == "worldbank":
        pts, meta = read_worldbank(fetch(s["url"]))
    elif source == "wpi":
        links = {}
        for page in ("download_data_2223.asp", "download_data_1112.asp"):
            links.update({k: v for k, v in wpi_links(fetch("https://eaindustry.nic.in/" + page).decode("utf8", "replace")).items() if k not in links})
        if "2022-23" not in links:
            raise ValueError("The WPI download page names no 2022-23 base monthly workbook")
        pts, meta = read_wpi([fetch(u) for u in links.values()])
    elif source == "txc_note":
        pts, meta = read_txc_note(fetch(s["url"]))
    elif source == "txc_lint":
        link = txc_lint_link(fetch(s["url"]).decode("utf8", "replace"))
        if not link:
            raise ValueError("The cotton statistics page names no lint cotton prices workbook")
        pts, meta = read_txc_lint(fetch(link))
    elif source == "cai":
        days = list(cai_days())
        replies = {}
        for n, d in enumerate(days):
            key = d.strftime("%d-%m-%Y")
            for extra in range(3):          # a holiday: the next day, twice at most
                dd = d + dt.timedelta(days=extra)
                if dd.weekday() == 6 or dd > clock.today_india():
                    continue
                k = dd.strftime("%d-%m-%Y")
                try:
                    rep = json.loads(get(CAI_POST, method="POST", form={"date": k}).decode("utf8"))
                except (ValueError, OSError):
                    continue
                replies[k] = rep
                if cai_shankar6(rep):
                    break
            progress(n + 1, len(days))
        took.append(f"{CAI_POST} ({len(replies)} days asked)")
        pts, meta = read_cai(replies)
    else:
        raise ValueError(f"{source} is not read from the web")
    return pts, meta, {"how": "web", "files": [{"from": u, "taken": clock.today_iso()} for u in took]}
