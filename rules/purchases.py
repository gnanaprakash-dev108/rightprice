"""The purchase history: purchase-order files (the SAP export, as `inputs/Fabric _ 3Months_4746.xlsx`) read in the
background, one line per order line however often a file is uploaded, every mill once with every way it is written, one
fabric per material code with its PLM specification and the costing choices pilot.py works out from it, and each fabric's
Fab group (rules/fab_groups.py). Kept in the database only; on the files store these say they need one.

What is kept from a file, as the pilot keeps it: bulk orders (pilot.BULK_TYPES), priced, in rupees, per metre, not
deleted in SAP. Every other row is left out and the upload says which and why.

ZLOI order lines (GP, 27 Nov 2026) are kept, and left out of every calculation everywhere: price paid, metres, medians,
ranges, "above the range", the quantity band of a should-cost, Right cost's purchase-order rows (and so the supplier
pages, alerts, drafts and the dashboard's fit by fabric type). They are shown apart, as "Outliers (ZLOI)".

The newest file wins (GP's review, 27 Nov 2026). Which file is newer is read first from what it covers (the second
review, 27 Nov 2026): a file can have been taken no earlier than its latest document date (or a report date it carries
in a column of its own) and no later than when it was saved; one file is newer for certain when it can have been taken
no earlier than the other was at the latest, and that decides. Where that cannot tell (a correction of the same orders,
the same file saved again), the file saved later wins (GP's decision, 28 Nov 2026, "saved later wins"), exactly as a
file certainly newer does: its figures, its removals, its marks; both files need a saved date that can be used. The last
round of the reviews (28 Nov 2026) set the dates literally (dating()): a row dated after its file was saved is left out
(listed: check it in SAP), so the file keeps its saved date; a saved date after the upload is not used, and such a file,
like one with no saved date, is taken by its upload at the latest and never wins by a saved date; a report date counts
only between the latest order and the saved date. Document dates are days in India, saved and upload times UTC. Each
order line's state (state_from, state_to, state_saved), each mark and a settled line carry the covering file's dates, so
the comparison is made the same way whenever, and in whichever process, a file is read: an older or earlier-saved file
read after a newer one, or at the same moment in another server process, never brings back or changes what the newer
one decided.

Every order line keeps the evidence of the newest file that covered it: its figures, or that it was shown deleted,
blocked, no longer bulk, not in rupees, not per metre, with no price or quantity. That holds before any file gave the
line's figures (a mark). A newer file changes or removes a line; a line simply not in a newer file of the same order is
never taken as cancelled (GP, 28 Nov 2026): the history keeps it. The upload's page says how many lines were already in,
and which this file updated. Only where nothing can tell (the same saved moment, or either file without a saved date
that can be used) and a file disagrees on a line, the history's figures stand and the disagreement is listed on the
file's page, for an admin to keep them or to take the file's (settle; POST /api/purchases/disagreements, the
assistant's settle_purchase_disagreements).

The purchase history always starts from the purchase file that came with the code (GP, 28 Nov 2026): when the first
file is uploaded and that one is not in yet, it is loaded first, as its own upload (upload()). Every kept line is
loaded, whether or not its code has a PLM specification (GP, 28 Nov 2026): a code without one is counted in its prices
like any other, with its construction blank, and says "No PLM specification".

Each fabric's costing choices are kept with what they were worked out on (its metres, its specification, the rate
master's lists): at the end of every upload, at start, and when the lists change, those that are stale are worked out
again in the background, so neither a restart part-way through an upload nor a finish added to the rate master leaves
them behind."""
import contextlib
import datetime as dt
import hashlib
import io
import json
import os
import re
import socket
import sys
import threading
import time
import traceback
import warnings
import zipfile
from collections import namedtuple

import pandas as pd

from rules import common, fab_groups, mills, rightcost
import data_purchases as dp
import grouping
import masters
import store
import yarn_seed

with warnings.catch_warnings():         # pilot.py turns warnings off for its own run; not for the app
    import pilot

KIND, STATUS = dp.KIND, dp.STATUS
OUTLIER_TYPES = set(dp.OUTLIER_TYPES)
REQUIRED = ["Purchasing Document", "Item", "Document Date", "Material", "Order Quantity", "Order Unit", "Net Price",
            "Name of Supplier", "Purchasing Doc. Type", "Deletion Indicator", "Currency"]
SHIPPED_NAME = "Fabric _ 3Months_4746.xlsx (the purchase file that came with the code)"
BEAT = 15                   # seconds between a running job's signs of life
STALE = 90                  # seconds without one after which a job is taken to have stopped (a restart): it is read again
CHUNK = 1000                # order lines written per transaction, so pages are never held up for long
MAX_BYTES = 40 * 1024 * 1024    # a purchase-order file larger than this is refused (the 4-month export is about 4 MB)
MAX_LISTED = 50000          # rows left out listed one by one (the counts cover them all)
VENDOR_NO = re.compile(r"^\d+\s+")
# a newer file showing a line like this removes it from what was bought
REMOVING = {"Deleted or blocked in SAP", "Not a bulk order", "Not in rupees", "Not per metre", "No price", "No quantity"}
need_db = fab_groups.need_db
Line = namedtuple("Line", "row po item date type code supplier qty price unit qty_po price_po", defaults=("M", None, None))
# qty and price of a Line are in metres and rupees per metre (a yard or a centimetre converted exactly: GP, 28 Nov 2026);
# unit, qty_po and price_po are as the file gives them
# a row stored though it counts in no figure (GP, 28 Nov 2026: every row of a purchase file is stored): a sample or yardage
# order, a line deleted or blocked, another currency or unit, no price or quantity; kind: why, in a few words
Other = namedtuple("Other", "row po item date type code supplier qty price currency unit deletion kind")
# the order types (GP, 28 Nov 2026): SAP's purchasing document type and what it is, kept in the table order_type (seeded with
# these, read from the data; corrected on Purchase lines). Bulk counts; ZLOI, a letter of intent, is kept apart as before; a
# type not in the table is Other, and the upload lists it
CATEGORIES = ("Bulk", "Letter of intent", "Sampling", "Stock transfer", "Return", "Other")
SEED_TYPES = {"BO": "Bulk", "BF": "Bulk", "ZLOI": "Letter of intent", "BA": "Sampling", "YB": "Stock transfer", "ZB": "Stock transfer",
              "UB1": "Stock transfer", "UB": "Stock transfer", "UBRF": "Stock transfer", "RK": "Return"}
TO_METRES = {"M": 1.0, "YD": 0.9144, "CM": 0.01}     # exact: a yard is 0.9144 m by definition


def order_types(c=None):
    """{SAP type: order type} from the table (a database), else the seed."""
    st = store.get()
    if st.kind == "files":
        return dict(SEED_TYPES)

    def read(cur):
        return dict(cur.all("SELECT sap_type, category FROM order_type"))
    try:
        return read(c) if c is not None else st._read(read)
    except store.StoreUnavailable:
        return dict(SEED_TYPES)


def counted_types(types):
    """The SAP types whose lines are kept (they count, or as ZLOI are kept apart): the Bulk ones, and ZLOI where it is a letter of intent."""
    return {t for t, cat in types.items() if cat == "Bulk"} | {t for t in OUTLIER_TYPES if types.get(t) == "Letter of intent"}


def _now():
    return store._now()


def _text_id(v):
    """An order number or item as text: 3210021310.0 -> '3210021310', 10.0 -> '10'."""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def _blank(v):
    return v is None or (isinstance(v, float) and pd.isna(v)) or (isinstance(v, str) and not v.strip())


def _number(v):
    if isinstance(v, str):
        v = v.replace(",", "").strip()
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return None if pd.isna(x) else x


def _date(v):
    """A document date as (ISO date, None), or (None, why). Dates written as text are read as year-month-day
    (2026-04-03 is 3 April); SAP's own 03.04.2026 is day.month.year; 03/04/2026 is refused, as it could be either."""
    if _blank(v):
        return None, "No document date"
    if isinstance(v, (dt.datetime, dt.date)):
        return (v.date() if isinstance(v, dt.datetime) else v).isoformat(), None
    if isinstance(v, (int, float)):                 # an Excel day number not formatted as a date
        if 20000 <= v <= 80000:
            return (dt.date(1899, 12, 30) + dt.timedelta(days=int(v))).isoformat(), None
        return None, f"Document date {v:g} is not a date"
    t = str(v).strip()
    try:
        m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?:[ T].*)?", t)
        if m:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat(), None
        m = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", t)
        if m:
            return dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat(), None
        m = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", t)
        if m:
            a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if a > 12 or a == b:
                return dt.date(y, b, a).isoformat(), None
            if b > 12:
                return dt.date(y, a, b).isoformat(), None
            return None, (f"Document date {t} could be {a} {dt.date(2000, b, 1):%B} or {b} {dt.date(2000, a, 1):%B}: "
                          f"write it as {y}-{b:02d}-{a:02d} (year-month-day) or as an Excel date")
    except ValueError:
        pass
    return None, f"Document date {t} could not be read"


REPORT_COLUMNS = {"report date", "export date", "exported on", "extraction date", "extracted on", "run date", "data as of",
                  "as of", "as on", "as on date"}      # a column carrying the date the report was taken (SAP's own export has none)


def _saved_at(data):
    """When the workbook says it was last saved (else made), UTC: an upper bound of when its content was taken, never
    how files are put in order on its own (a file saved again later is no newer)."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            xml = z.read("docProps/core.xml").decode("utf8", "replace")
        for tag in ("modified", "created"):
            m = re.search(rf"<dcterms:{tag}[^>]*>\s*([^<\s]+)\s*</dcterms:{tag}>", xml)
            if m:
                d = dt.datetime.fromisoformat(m.group(1).replace("Z", "+00:00"))
                if d.tzinfo:
                    d = d.astimezone(dt.timezone.utc).replace(tzinfo=None)
                return d.isoformat(timespec="seconds")
    except (KeyError, ValueError, zipfile.BadZipFile, OSError):
        pass
    return None


def _stamp(v):
    """A report date cell as ISO text (with its time when it has one), or None."""
    if isinstance(v, dt.datetime):
        return v.isoformat(timespec="seconds") if v.time() != dt.time(0) else v.date().isoformat()     # a date alone: that whole day
    d, _ = _date(v)
    return d


IST = dt.timedelta(hours=5, minutes=30)     # SAP's document dates are days in India; saved and upload times are UTC


def _iso(t):
    return t.isoformat(timespec="seconds")


def _day_start(day):
    """When a day in India begins, in UTC: 2026-11-28 -> 2026-11-27T18:30:00."""
    return _iso(dt.datetime.fromisoformat(day[:10]) - IST)


def _day_end(day):
    return _iso(dt.datetime.fromisoformat(day[:10]) + dt.timedelta(days=1, seconds=-1) - IST)


def india_day(t):
    """The day in India of a UTC time: 2026-11-27T19:30:00 -> 2026-11-28."""
    return (dt.datetime.fromisoformat(t) + IST).date().isoformat()


def utc_now():
    return _iso(dt.datetime.now(dt.timezone.utc).replace(tzinfo=None))


def utc_of(local):
    """A time this server wrote in its own clock's zone (store._now), in UTC."""
    return _iso(dt.datetime.fromisoformat(local).astimezone(dt.timezone.utc).replace(tzinfo=None))


def dating(latest, report, saved, at=None, future=0):
    """What a file covers, as the history puts files in order (GP's rule, set literally on 28 Nov 2026 after the reviews):
    {file_date, file_date_from (in words), covers_from, covers_to, covers_saved, report_date, report_used, saved_at,
    notes}. Every time is UTC; a document date is a day in India. `at`: when it was uploaded.
    - Its saved date can be used when it is there and not after the upload (else a clock set wrong). Rows dated after it
      are left out when the file is read (read_po_file), so its latest order is never after it.
    - A report date it carries counts only when its latest order <= the report date <= its saved date (with no saved
      date that can be used, its upload); it only raises covers_from.
    - covers_from: the start of its latest order's day, or of its report date when that is later;
      covers_to: its saved date; with none that can be used, its upload.
    - covers_saved: its saved date that can be used, else None. One file is newer than another for certain when it can
      have been taken no earlier than the other at the latest; else the one saved later wins, when both have a saved
      date that can be used and they differ; else nothing can tell (newer()).
    Each date not used is said in `notes`, with why."""
    at = at or utc_now()
    notes, saved_ok, report_ok = [], saved, None
    shown = lambda t: t[:16].replace("T", " ") + " UTC"
    if saved and saved > at:
        notes.append(f"saved {shown(saved)}, after it was uploaded ({shown(at)}): the workbook's clock was wrong, so that date is not used")
        saved_ok = None
    orders_from = _day_start(latest) if latest else "0001-01-01T00:00:00"
    if saved_ok and latest and latest > india_day(saved_ok):      # (read_po_file leaves such rows out; a date given here)
        notes.append(f"saved {shown(saved)}, before its latest order ({latest}, a day in India): that date is not used")
        saved_ok = None
    if report:
        r_lo = _iso(dt.datetime.fromisoformat(report) - IST) if "T" in report else _day_start(report)
        why = ("before its latest order" if latest and report[:10] < latest else
               "after it was saved" if saved_ok and r_lo > saved_ok else "after it was uploaded" if not saved_ok and r_lo > at else None)
        if why:
            notes.append(f"its report date {report[:10]} is {why}: not used")
        else:
            report_ok = r_lo
    lo, hi = max(orders_from, report_ok or orders_from), saved_ok or at
    if report_ok:
        words = f"taken on {report[:10]}, the report date it carries"
    elif latest:
        words = f"orders up to {latest}"
    else:
        words = "no document date read"
    words += (f"; saved {shown(saved_ok)}" if saved_ok else
              f"; no saved date it can be dated by: taken by its upload ({shown(at)}) at the latest, and never put after a file by a saved date")
    if future:
        notes.append(f"{future:,} {'row' if future == 1 else 'rows'} dated after the file was {'saved' if saved_ok else 'uploaded'}: left out (check them in SAP)")
    if notes:
        words += " (" + "; ".join(notes) + ")"
    return {"report_date": report, "report_used": report if report_ok else None, "saved_at": saved, "file_date": (report if report_ok else latest),
            "covers_from": lo, "covers_to": hi, "covers_saved": saved_ok, "file_date_from": words, "notes": notes}


def order_of(a, b):
    """From what they cover alone: +1 when file a is certainly newer than file b, -1 when certainly older, 0 when it
    cannot be told. Each is (covers_from, covers_to, ...): a is newer only when it can have been taken no earlier than b
    was at the latest."""
    if b[1] is not None and a[0] > b[1]:
        return 1
    if a[1] is not None and b[0] > a[1]:
        return -1
    return 0


def newer(a, b):
    """Which of two files is newer, and how that was told: (+1 or -1, "covers") when what they cover says so for certain
    (order_of); else, GP's decision of 28 Nov 2026, the file saved later: (+1 or -1, "saved"), when both have a saved
    date that can be used and they differ; else (0, None): the same saved moment, or either without a saved date that
    can be used (such a file never wins by a saved date). Each is (covers_from, covers_to, covers_saved). Ordering by
    saved date never pulls against what files cover, since covers_from <= the saved date of every file that has one, so
    files never go round in a circle, whatever order they are read in."""
    o = order_of(a, b)
    if o:
        return o, "covers"
    if a[2] and b[2] and a[2] != b[2]:
        return (1 if a[2] > b[2] else -1), "saved"
    return 0, None


# ------------------------------------------------------------------ reading a purchase-order file
class Read:
    """What a purchase-order file holds: the lines kept (ZLOI included), the rows left out with why, the lines it shows
    as no longer bought, every order and item it has, the number of rows, the latest short text of each code, and its date."""

    def __init__(self):
        self.kept, self.skipped, self.removing, self.orders, self.total, self.texts = [], [], [], {}, 0, {}
        self.latest = self.report = None         # its latest document date, any row; a report date it carries
        self.future = 0                          # rows dated after the file was saved (or uploaded): left out
        self.dating = {}
        self.unknown_types = {}                  # SAP types not in the table of order types (Other): listed on the upload


def read_po_file(data, filename="", at=None, types=None):
    """Read a purchase-order file row by row (little memory, whatever its size). Refused when it is not a workbook in the
    SAP export's shape. `at`: when it was uploaded, UTC (else now). A row dated after the file was saved (as a day in
    India; with no saved date that can be used, after the upload's day) is a forward-dated order or a typo: it is left
    out, listed with why ("check it in SAP"), and does not date the file, so the file keeps its saved date (the
    orchestrator's rule of 28 Nov 2026, the last round of the reviews)."""
    from openpyxl import load_workbook
    out = Read()
    saved, at = _saved_at(data), at or utc_now()
    usable = saved if saved and saved <= at else None
    # the last day a document date can have: the day in India the file was saved (its saved date when that can be used),
    # and never after the upload's day
    bound = min(india_day(usable), india_day(at)) if usable else india_day(at)
    after = "after the file was saved" if usable else "after the file was uploaded"
    try:
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as e:
        raise common.Refused(400, f"{filename or 'The file'} could not be read as an Excel workbook ({type(e).__name__}). "
                                  "Upload the purchase-order export (.xlsx) as SAP gives it.")
    try:
        rows = wb.worksheets[0].iter_rows(values_only=True)
        header = next(rows, None) or ()
        col = {}
        for i, h in enumerate(header):
            col.setdefault("" if h is None else str(h).strip(), i)
        missing = [c for c in REQUIRED if c not in col]
        if missing:
            raise common.Refused(400, f"{filename or 'This file'} is not a purchase-order export in the shape RightPrice reads: the "
                                      f"column{'s' if len(missing) > 1 else ''} {', '.join(missing)} {'are' if len(missing) > 1 else 'is'} missing. "
                                      "It needs the SAP columns Purchasing Document, Item, Document Date, Material, Short Text, Order "
                                      "Quantity, Order Unit, Net Price, Name of Supplier, Currency, Purchasing Doc. Type and Deletion Indicator.")
        types = types if types is not None else dict(SEED_TYPES)
        bulk, first, names = counted_types(types), {}, {}
        text_col = col.get("Short Text")
        report_col = next((i for h, i in col.items() if h.lower() in REPORT_COLUMNS), None)
        for n, values in enumerate(rows):
            if values is None or all(_blank(v) for v in values):
                continue
            row = n + 2                                 # the row number Excel shows (the headings are row 1)
            out.total += 1
            get = lambda c: values[col[c]] if col[c] < len(values) else None
            po, item = _text_id(get("Purchasing Document")), _text_id(get("Item"))
            material = "" if _blank(get("Material")) else str(get("Material")).strip()

            def skip(kind, why, stored=False):
                if len(out.skipped) < MAX_LISTED:
                    out.skipped.append((row, po, item, material, kind, why, stored))
                else:
                    out.skipped.append((None, None, None, None, kind, None, stored))       # counted, not listed
            if not po or not item:
                skip("No order number", "No order number or item: a total line or an empty row")
                continue
            out.orders.setdefault(po, set()).add(item)
            if (po, item) in first:
                skip("Repeated in this file", f"The same order line as row {first[(po, item)]} of this file")
                continue
            first[(po, item)] = row
            text = lambda c: "" if _blank(get(c)) else str(get(c)).strip()
            dtype, flag, cur, unit = text("Purchasing Doc. Type"), text("Deletion Indicator"), text("Currency"), text("Order Unit")
            if dtype not in types:
                out.unknown_types[dtype] = out.unknown_types.get(dtype, 0) + 1
            price, qty = _number(get("Net Price")), _number(get("Order Quantity"))
            supplier = text("Name of Supplier")
            day, day_why = _date(get("Document Date"))
            if day and day > bound:             # a forward-dated order or a typo: left out, so the file keeps its dating
                out.future += 1
                skip("Dated after the file was saved", f"Document date {day} is {after} ({bound}, a day in India): check it in SAP")
                continue
            if day and (out.latest is None or day > out.latest):
                out.latest = day                        # what the file covers: every row with a date, kept or not
            if report_col is not None and report_col < len(values):
                rep = _stamp(values[report_col])
                if rep and (out.report is None or rep > out.report):
                    out.report = rep
            why = None
            if flag:
                why = ("Deleted or blocked in SAP", f"Deletion indicator {flag} in SAP ({'deleted' if flag == 'L' else 'blocked' if flag == 'S' else 'marked'})")
            elif dtype not in bulk:
                cat = types.get(dtype, "Other")
                why = ("Not a bulk order", f"Order type {dtype or '(blank)'}: {cat if cat != 'Other' else 'not in the table of order types (Other)'}, not a bulk order")
            elif cur != "INR":
                why = ("Not in rupees", f"Priced in {cur or '(no currency)'}: an import, kept apart from the rupee figures")
            elif unit not in TO_METRES:
                why = ("Not per metre", f"Ordered per {unit or '(no unit)'}" + (": per kg, its own per-kg figures" if unit == "KG" else ", not metres: kept apart"))
            elif price is None or price <= 0:
                why = ("No price", "No net price")
            elif qty is None or qty <= 0:
                why = ("No quantity", "No order quantity")
            elif not material:
                why = ("No material code", "No material (fabric) code")
            elif not supplier:
                why = ("No supplier", "No supplier name")
            elif day is None:
                why = ("Date not read", day_why)
            if why:
                # stored all the same (GP, 28 Nov 2026), shown in the price history by its type, in no figure: what a line needs
                # to be shown is its fabric, its mill and its date
                stored = why[0] in REMOVING and bool(material and supplier and day)
                skip(*why, stored=stored)
                if why[0] in REMOVING:
                    other = None
                    if stored:
                        other = Other(row, po, item, day, dtype, names.setdefault(material, material), names.setdefault(supplier, supplier),
                                      qty, price, cur or None, unit or None, flag or None, why[0])
                        st_ = "" if text_col is None or _blank(values[text_col] if text_col < len(values) else None) else str(values[text_col]).strip()
                        if st_ and material not in out.texts:
                            out.texts[material] = ((day, po, item), st_)
                    out.removing.append((po, item, why[1], other))
                continue
            supplier = names.setdefault(supplier, supplier)            # one string per spelling, not one per line
            f_ = TO_METRES[unit]                                       # a yard or a centimetre: converted to metres exactly
            out.kept.append(Line(row, po, item, day, dtype, names.setdefault(material, material), supplier, qty * f_, price / f_, unit, qty, price))
            st = "" if text_col is None or _blank(values[text_col] if text_col < len(values) else None) else str(values[text_col]).strip()
            if st:
                k = (day, po, item)
                if material not in out.texts or out.texts[material][0] <= k:
                    out.texts[material] = (k, st)
    finally:
        wb.close()
    out.dating = dating(out.latest, out.report, saved, at, future=out.future)
    return out


# ------------------------------------------------------------------ PLM specifications
_plm = {"key": None, "rows": None}


def deployed_specs():
    """{material code: its row of the PLM extract deployed with the code (pilot.PLM_SPECS: data/plm_specs_for_po.csv in the
    code's own folder, not the data folder; a corrected extract goes in with a code change), as received}, read again only
    when the file changes."""
    key = common._mtime(pilot.PLM_SPECS)
    if _plm["key"] != key or _plm["rows"] is None:
        rows = {}
        if key is not None:
            plm = pd.read_csv(pilot.PLM_SPECS, dtype=str).fillna("")
            code = next(c for c in plm.columns if c.replace("article_", "") == "code")
            for r in plm.drop_duplicates(code).to_dict("records"):
                rows[str(r[code]).strip()] = r
        _plm.update(key=key, rows=rows)
    return _plm["rows"]


def plm_specs(codes=None):
    """{material code: its PLM specification, as received} for these codes (None: the codes of the file deployed with the
    code). From the Fab library once it holds an upload read in full (rules/fab_library.py, GP's decision of 28 Nov 2026):
    every code it has, with the latest upload's specification; before any upload, from the PLM extract deployed with the
    code (deployed_specs), as before. A code the source does not have is simply not in the answer."""
    from rules import fab_library
    shipped = deployed_specs()
    want = set(shipped) if codes is None else {str(c) for c in codes}
    lib = fab_library.specs_for(want)
    if lib is not None:
        return lib
    return shipped if codes is None else {c: shipped[c] for c in want if c in shipped}


def plm_key():
    """What the specifications rest on now: the deployed extract's time, and the library's latest upload read in full."""
    from rules import fab_library
    return common._mtime(pilot.PLM_SPECS), fab_library.source()


def quantity_terms(route, metres, m):
    """The rate card quantity band and order size slab from the metres bought (ZLOI left out), as pilot.py sets them.
    With no metres the order size is not known: no slab is set, so the costing takes its own default, as Create cost does."""
    return pilot.quantity_band(route, metres or 0), (pilot.order_size(m, metres) if metres else None)


def costing_choices(code, spec, metres, m, ctx, patterns, supplier=None):
    """The costing choices for one fabric, worked out from its PLM specification exactly as pilot.py does (the rate card
    quantity band and the order size from its metres on record, ZLOI left out), in the form Right cost costs purchase
    orders in (rightcost._pilot_choices). (choices, []) or (None, why not costed)."""
    if not spec:
        return None, ["No PLM specification for this code"]
    s = fab_groups.short_spec(spec)
    if s.get("productgroup_name") != "Woven":
        return None, [f"Not a woven fabric ({s.get('productgroup_name') or 'blank'} in the PLM)"]
    s["Content group"] = grouping.blend_group(s.get("blend_name"))
    row, why = pilot.fabric_inputs(code, s, ctx, metres, supplier=supplier)
    if why:
        return None, [why]
    band, slab = quantity_terms(row["Route"], metres, m)
    row = dict(row, **{"PO price Rs/m": None, "PO metres": metres or None, "Rate card quantity": band, "Order size": slab})
    return rightcost._pilot_choices(row, patterns, list(yarn_seed.CONTENTS)), []


# ------------------------------------------------------------------ the background job
_jobs = {"thread": None}
_jobs_lock = threading.Lock()
_running = set()
RUNNER = f"{socket.gethostname()}:{os.getpid()}"


def _kick():
    """Make sure the worker of this process is reading the uploads that are waiting."""
    with _jobs_lock:
        t = _jobs["thread"]
        if t is None or not t.is_alive():
            t = threading.Thread(target=store.in_own("uploads", _worker), daemon=True, name="rightprice-purchase-uploads")
            _jobs["thread"] = t
            t.start()


def _queued(st):
    try:
        with st.tx() as c:
            return [i for i, status, _, _ in dp.waiting_uploads(c) if status == "queued"]
    except store.StoreUnavailable:
        return []


def _worker():
    st = store.get()
    while True:
        waiting = _queued(st)
        if not waiting:
            with _jobs_lock:
                if not _queued(st):
                    _jobs["thread"] = None
                    return
            continue
        run(waiting[0])


GIVE_WAY = 0.02             # seconds a job leaves the store free after each of its transactions


@contextlib.contextmanager
def _job_tx(st, write=None):
    """A transaction of the background job, after which it gives way for a moment: the store serves one request at a
    time in each process, and a job going straight from one transaction to the next could keep pages waiting."""
    try:
        with st.tx(write=write) as c:
            yield c
    finally:
        time.sleep(GIVE_WAY)


def _status(uid, **fields):
    """A job's progress, written without moving the purchase history's version (no page needs redoing for it)."""
    with _job_tx(store.get(), STATUS) as c:
        dp.set_upload(c, uid, **fields)


ALIVE = "purchase_alive"      # store.LOCKS_WITH: the sign of life takes no lock of a kind (the job holds the history's in its writes)
BUSY_TRIES = 3              # a job that waited too long for the store is read again from the start this many times, then failed
_busy_tries = {}


class _Beat(threading.Thread):
    """A running job's sign of life every BEAT seconds, whatever step it is in: on a connection of its own (so it never
    holds the pages' one), written with no lock of a kind (so it lands while the job itself holds that lock in a long write:
    on the pages' connection it waited up to half a minute on the job's lock, and every page got Busy meanwhile)."""

    def __init__(self, uid):
        super().__init__(daemon=True, name=f"rightprice-upload-{uid}-alive")
        self.uid, self.stop = uid, threading.Event()

    def run(self):
        with store.own_connection("upload-alive"):
            while not self.stop.wait(BEAT):
                try:
                    with store.get().tx(write=ALIVE) as c:
                        dp.set_upload(c, self.uid, alive_at=_now())
                except Exception:
                    pass


def run(uid):
    """Read one queued upload (claimed first, so two processes never read the same one)."""
    st = store.get()
    _running.add(uid)           # before the claim: resume() in this process never takes it for one a restart left
    try:
        with st.tx(write=STATUS) as c:
            claimed = c.run("UPDATE upload SET status = 'working', step = %s, started_at = %s, alive_at = %s, runner = %s WHERE id = %s AND status = 'queued'",
                            ("Reading the file", _now(), _now(), RUNNER, uid)).rowcount
    except Exception:
        _running.discard(uid)
        raise
    if claimed != 1:
        _running.discard(uid)
        return
    beat = _Beat(uid)
    beat.start()
    try:
        _load(st, uid)
        _busy_tries.pop(uid, None)
    except store.Busy as e:
        # waited too long for another writer (WAIT_OWN), not a fault of the file: read again from the start (safe, as after
        # a restart), a few times before it is called failed
        tries = _busy_tries[uid] = _busy_tries.get(uid, 0) + 1
        try:
            if tries > BUSY_TRIES:
                _busy_tries.pop(uid, None)
                _status(uid, status="failed", error=f"The database stayed busy with other work; upload the file again. ({e})"[:2000],
                        step="", finished_at=_now(), alive_at=_now())
            else:
                time.sleep(5)
                with st.tx(write=STATUS) as c:
                    c.run("UPDATE upload SET status = 'queued', runner = NULL, step = %s WHERE id = %s AND status = 'working'",
                          ("The database was busy with other work: it is read again from the start", uid))
        except store.StoreUnavailable:
            pass
    except Exception as e:
        text = e.detail if isinstance(e, common.Refused) else f"{type(e).__name__}: {e}"
        text = st.scrub(text) if hasattr(st, "scrub") else text
        try:
            _status(uid, status="failed", error=text[:2000], step="", finished_at=_now(), alive_at=_now())
        except store.StoreUnavailable:
            pass
    finally:
        beat.stop.set()
        _running.discard(uid)


def _figures(line):
    return {k: line[k] for k in FIGURES}


def _kept_view(old):
    """What the history holds of a line, for a disagreement: its figures, or why it is not counted; and which file said so."""
    return {"upload_id": old["state_upload_id"], "removed": old["removed_why"],
            "figures": None if old["fabric_id"] is None else {k: old[k] for k in FIGURES}}


PRICE_FACTOR = 10           # a price this many times its code's others (or under 1/this): held apart to check in SAP


def _median(xs):
    xs = sorted(xs)
    n = len(xs)
    return None if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2)


def check_prices(st, fabric_ids):
    """Bulk lines priced more than PRICE_FACTOR times, or under a tenth of, the median of their code's other counted
    lines (with fewer than two others, of those and its Fab group's other codes' lines; nothing to compare with: left
    alone) are held apart as "price to check in SAP": stored, counted nowhere (as ZLOI) until an admin counts them (the
    build lead's guard, 28 Nov 2026: GP's one-year file has one line at Rs 71,158.75 a metre where the same order was
    raised again at Rs 755). One at a time, the most extreme first, so a slip never makes the right price look wrong;
    two lines a tenfold apart with nothing else to tell: the higher is held. A line an admin counted is never held again.
    Returns what was held."""
    import math
    held = []
    with _job_tx(st, KIND) as c:
        # a few statements however many codes the file has: a statement per code held the store for 40 s on a slow machine,
        # and every page waited (the CI run of 4e1f6f0)
        lines = dp.counted_prices(c, fabric_ids)
        index = {f["id"]: (code, f["fab_group_id"]) for code, f in dp.fabric_index(c).items() if f["id"] in lines}
        in_group = dp.group_prices(c, {g for _, g in index.values()})
        rows = []
        for fid, live in lines.items():
            if len(live) < 2 and index.get(fid, (None, None))[1] is None:
                continue                            # one line and no group: nothing to compare it with
            gp = None
            while True:
                best = None
                whole = _median([p for _, p, _ in live]) if len(live) >= 6 else None     # many lines: one line hardly moves it
                for lid, p, ok in live:
                    if ok or p <= 0:
                        continue
                    others = [q for i, q, _ in live if i != lid]
                    if len(others) < 2:
                        if gp is None:
                            gp = [q for f, q in in_group.get(index.get(fid, (None, None))[1], []) if f != fid]
                        pool, whose = others + gp, "this code's other purchases and its Fab group's"
                    else:
                        pool, whose = others, "this code's other purchases"
                    ref = whole if whole is not None else _median(pool)
                    if not ref or ref <= 0:
                        continue
                    r = p / ref
                    if r > PRICE_FACTOR or r < 1 / PRICE_FACTOR:
                        key = (abs(math.log(r)), p)
                        if best is None or key > best[0]:
                            best = (key, lid, p, ref, r, whose)
                if best is None:
                    break
                _, lid, p, ref, r, whose = best
                why = (f"price to check in SAP: Rs {p:,.2f} a metre is {r:,.0f} times the median of {whose} (Rs {ref:,.2f})" if r > 1 else
                       f"price to check in SAP: Rs {p:,.2f} a metre is under a tenth of the median of {whose} (Rs {ref:,.2f})")
                rows.append((why, lid))
                held.append({"id": lid, "fabric_id": fid, "code": index.get(fid, (None,))[0], "price": p, "reference": round(ref, 2), "why": why})
                live = [x for x in live if x[0] != lid]
        dp.hold_prices(c, rows)
        if held:                                     # their order and item, for the upload's page
            got = {r["id"]: r for r in dp.held_lines(c, line_ids=[x["id"] for x in held])}
            for x in held:
                x.update(po=got.get(x["id"], {}).get("po_number"), item=got.get(x["id"], {}).get("item"))
    return held


def count_held_price(payload, who=""):
    """An admin counts a price held apart to check in SAP after all (count true), or holds it apart again (count false).
    An admin action (do:upload_purchases, rules/access.py). Recorded with who and when."""
    st = need_db()
    payload = payload or {}
    try:
        lid = int(payload.get("line_id"))
    except (TypeError, ValueError):
        raise common.Refused(400, "Say which line (line_id), as the upload or the price popup lists it.")
    count = payload.get("count", True)
    if count not in (True, False):
        raise common.Refused(400, 'Say "count": true to count it after all, or false to hold it apart again.')
    with st.tx(write=KIND) as c:
        got = dp.held_lines(c, line_ids=[lid])
        if not got:
            raise common.Refused(404, "No line held apart as a price to check has that number.")
        if bool(got[0]["price_ok_by"]) == count:
            raise common.Refused(409, "That line is counted already." if count else "That line is held apart already.")
        dp.count_price(c, lid, who, _now(), count)
    recost(st, [got[0]["fabric_id"]])
    kick_right_cost()
    return {"line_id": lid, "code": got[0]["fabric_code"], "po": got[0]["po_number"], "item": got[0]["item"], "price": got[0]["price"],
            "now": "counted" if count else "held apart to check in SAP"}


def _brief(line):
    """A line in a few words, for the upload's page: its date, type, metres and price, or why it is not counted."""
    if line.get("removed_upload_id") is not None or line.get("fabric_id") is None:
        return {"removed": line.get("removed_why") or "no figures"}
    return {"date": line["doc_date"], "type": line["doc_type"], "metres": line["qty_m"], "price": line["price"]}


def _same(old, line):
    return old["removed_upload_id"] is None and old["fabric_id"] is not None and all(
        old[k] == line[k] if not isinstance(line[k], float) else abs(float(old[k]) - line[k]) < 1e-9 for k in FIGURES)


FIGURES = ("doc_date", "doc_type", "fabric_id", "mill_id", "supplier", "qty_m", "price")


_fp_memo = {"m": None, "fp": None}


def _plain(v):
    """A value as plain, ordered data, for a fingerprint."""
    if isinstance(v, dict):
        return sorted((repr(k), _plain(x)) for k, x in v.items())
    if isinstance(v, (set, frozenset)):
        return sorted(repr(x) for x in v)
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    return repr(v)


def lists_fingerprint(m=None):
    """A fingerprint of what costing choices are worked out on besides a code's specification and metres: the rate
    master's lists and what pilot.py reads from them (yarns by count, the tool's weaves, the finishes). Stored with each
    fabric's choices, so they are worked out again when it changes (a finish, yarn or weave added)."""
    m = m if m is not None else common.get_masters()
    if _fp_memo["m"] is not m:
        # pilot.PRINT_RULE: a change of the rule that costs a print pattern with printing (GP, 30 Nov 2026) works every
        # stored fabric's choices out again too
        val = json.dumps([_plain(masters.lists(m)), _plain(pilot.inputs_context(m)), pilot.PRINT_RULE])
        _fp_memo.update(m=m, fp=hashlib.sha256(val.encode()).hexdigest()[:20])
    return _fp_memo["fp"]


def recost(st, fabric_ids):
    """The costing choices of these fabrics worked out again (their metres set the quantity band; their specification
    the rest), a few hundred to a transaction; each kept with what it was worked out on (the lists' fingerprint, the
    metres, the specification's SHA-256), so a stale one can be told (stale()). They are worked out with the store free and
    written in a short transaction, each only if its metres, specification and main supplier are still what it was worked
    out on (else it is worked out again): working out a few hundred inside the transaction held the store for half a
    minute on a slow machine, and every page waited (the CI run of 4e1f6f0)."""
    m = common.get_masters()
    ctx, patterns, fp = pilot.inputs_context(m), masters.lists(m)["Pattern"], lists_fingerprint(m)
    todo = sorted(set(fabric_ids) - {None})
    for _ in range(5):                  # a fabric whose lines or specification another file changed meanwhile: again
        again = []
        for i in range(0, len(todo), 500):
            part = todo[i:i + 500]
            with _job_tx(st) as c:
                fabs, met, top = dp.fabrics(c, ids=part, read=False), dp.metres(c, part, fab_groups.default_period()), dp.top_suppliers(c, part)
            fabs = {code: dp.fabric_of(f) for code, f in fabs.items()}
            rows, give_way = [], common.GiveWay()
            for code, f in fabs.items():
                give_way()
                metres = float(met.get(f["id"]) or 0)
                sel, problems = costing_choices(code, f["spec"], metres, m, ctx, patterns, supplier=top.get(f["id"]))
                rows.append({"id": f["id"], "choices": sel, "problems": problems, "lists": fp, "metres": metres, "spec": f["spec_sha"],
                             "supplier": top.get(f["id"])})
            with _job_tx(st, KIND) as c:
                basis, met, top = dp.choices_basis(c, part), dp.metres(c, part, fab_groups.default_period()), dp.top_suppliers(c, part)
                still = [r for r in rows if r["id"] in basis and basis[r["id"]][3] == r["spec"] and abs(float(met.get(r["id"]) or 0) - r["metres"]) <= 1e-6
                         and top.get(r["id"]) == r["supplier"]]
                dp.set_choices(c, still, _now())
            again += sorted({r["id"] for r in rows} - {r["id"] for r in still})
        if not again:
            return
        todo = again


def stale(st, fabric_ids=None):
    """The fabrics (these, or every one) whose costing choices are not worked out on what they rest on now: never
    worked out (a restart part-way through an upload, or an upload that failed after writing its lines), worked out on
    other metres or another specification, or on the rate master's lists as they were (the second review, 28 Nov 2026)."""
    fp = lists_fingerprint()
    with st.tx() as c:
        basis = dp.choices_basis(c, None if fabric_ids is None else sorted(set(fabric_ids) - {None}))
        met = dp.metres(c, list(basis), fab_groups.default_period())
    return sorted(i for i, (lists, metres, spec, sha) in basis.items()
                  if lists != fp or spec != sha or metres is None or abs(metres - float(met.get(i) or 0)) > 1e-6)


_refresh = {"fp": None}                # the lists' fingerprint the last refresh of this process worked on
_refresh_lock = threading.Lock()       # one refresh at a time in this process


def refresh_choices(wait=False):
    """In the background (never holding a page): work out again every fabric's costing choices that are stale (stale()).
    Run at start, and whenever Right cost finds the rate master's lists changed since the choices were worked out.
    wait=True: here and now, after a refresh already running."""
    st = store.get()
    if st.kind == "files":
        return

    def work():
        try:
            fp, st_ = lists_fingerprint(), store.get()      # (its own connection, in the background)
            ids = stale(st_)
            if ids:
                recost(st_, ids)
            _refresh["fp"] = fp
        except Exception:           # the database busy or not reachable: the next look tries again
            print("RightPrice: the costing choices could not be worked out again; the next look tries again:\n"
                  + traceback.format_exc(limit=8), file=sys.stderr, flush=True)
        finally:
            _refresh_lock.release()
    if wait:
        _refresh_lock.acquire()
        work()
    elif _refresh_lock.acquire(blocking=False):
        threading.Thread(target=store.in_own("choices", work), daemon=True, name="rightprice-costing-choices").start()


def _load(st, uid):
    with _job_tx(st, KIND) as c:            # a fresh start (also after a restart): this upload's own evidence is written again
        data, up = dp.upload_file(c, uid), dp.upload(c, uid)
        dp.forget_evidence(c, uid)
    rd = read_po_file(data or b"", up["filename"], utc_of(up["uploaded_at"]), types=order_types())
    data = None
    name, dating_ = up["filename"], rd.dating
    kinds = {}
    for s in rd.skipped:
        kinds[s[4]] = kinds.get(s[4], 0) + 1
    _status(uid, step="Matching the mills", rows_total=rd.total, rows_skipped=len(rd.skipped),
            rows_outliers=sum(1 for l in rd.kept if l.type in OUTLIER_TYPES), **{k: v for k, v in dating_.items() if k != "notes"},
            skipped=[{"row": s[0], "po": s[1], "item": s[2], "material": s[3], "kind": s[4], "why": s[5], "stored": s[6]} for s in rd.skipped if s[0] is not None])
    at = _now()

    # mills: one each, every spelling kept
    with _job_tx(st, KIND) as c:
        known, held = dp.aliases(c), dp.mills(c)
        spellings = sorted({l.supplier for l in rd.kept} | {o.supplier for *_, o in rd.removing if o})
        new_sp = [s for s in spellings if s not in known]
        plain = lambda s: VENDOR_NO.sub("", s).strip()
        learned = mills.mill_aliases({plain(s) for s in set(known) | set(spellings)})
        by_key = {m_["key"]: i for i, m_ in held.items()}
        # a mill first seen under a name cut short whose fuller name has now arrived: the fuller name is its key now
        for i, m_ in held.items():
            full = learned.get(m_["key"])
            if full and full not in by_key:
                dp.set_mill(c, i, full, m_["name"])
                by_key[full] = by_key.pop(m_["key"])
        mills_new, rows = 0, []
        for s in new_sp:
            k = mills.mill_key(plain(s), learned)
            if k not in by_key:
                by_key[k] = dp.add_mill(c, k, plain(s).title(), at)
                mills_new += 1
            rows.append((s, by_key[k]))
            known[s] = by_key[k]
        dp.add_aliases(c, rows, at)
        names = {}                                  # the name shown: the fullest spelling received
        for s, i in known.items():
            if len(plain(s)) > len(names.get(i, "")):
                names[i] = plain(s)
        for i, m_ in dp.mills(c).items():
            if i in names and len(names[i]) > len(m_["name"]):
                dp.set_mill(c, i, m_["key"], names[i].title())
    _status(uid, step="Matching the fabrics and their Fab groups", mills_new=mills_new)
    mill_of = known

    # fabrics: one per material code; then every fabric's Fab group worked out again (new codes placed, corrected ones
    # moved, a group whose codes' specification was corrected renamed), each change recorded
    first = {}
    others = [o for *_, o in rd.removing if o]           # rows stored though they count in no figure (GP, 28 Nov 2026)
    for l in list(rd.kept) + others:
        k = (l.date, l.po, l.item)
        if l.code not in first or k < first[l.code]:
            first[l.code] = k
    with _job_tx(st) as c:                                  # the signatures are worked out before the store is held for writing
        codes = set(dp.fabric_index(c)) | set(first)
    specs = plm_specs(codes)                                # from the Fab library once it holds an upload, else the deployed file
    ready = fab_groups.signatures(specs, codes)
    new_codes, order = [], sorted(first, key=lambda x: (first[x], x))
    for i in range(0, len(order), CHUNK):           # new codes added, and descriptions brought up to date, CHUNK at a time
        these = order[i:i + CHUNK]
        with _job_tx(st, KIND) as c:
            held = dp.ids_of(c, these)
            new = [code for code in these if code not in held]
            dp.add_fabrics(c, [{"code": code, "description": rd.texts.get(code, (None, ""))[1]} for code in new], at)
            old_text = {}
            for part in dp._chunks(sorted(held.values())):        # a few hundred to a statement
                old_text.update(dict(c.all(f"SELECT code, description FROM fabric WHERE id IN {store._in(len(part))}", part)))
            dp.set_fabrics(c, [{"id": held[code], "description": rd.texts[code][1]} for code in held
                               if code in rd.texts and rd.texts[code][1] != old_text.get(code)], at)
        new_codes += new
    rg = fab_groups.regroup(lambda write=None: _job_tx(st, write), specs, first, set(new_codes), at, uid, ready)
    with _job_tx(st) as c:
        fabric_id = dp.ids_of(c, list(first))
    _status(uid, step="Writing the order lines", fabrics_new=len(new_codes), groups_new=rg["groups_new"])

    # order lines: each keeps the evidence of the newest file that covered it (newer from what the files cover; where that
    # cannot tell, the file saved later: GP, 28 Nov 2026)
    me = (uid, dating_["covers_from"], dating_["covers_to"], dating_["covers_saved"])
    vs = lambda old: newer(me[1:], (old["state_from"], old["state_to"], old["state_saved"]))
    # (disagree: lines this file keeps that the history holds otherwise; listed: every disagreement, removals included)
    n = {"new": 0, "changed": 0, "same": 0, "older": 0, "disagree": 0, "listed": 0, "removed": 0, "own": 0, "filled": 0}
    # decided by the saved date alone, for the upload's page: {other upload: lines} where this file's word replaced that
    # one's (this file saved later), and where that one's word stood against this file's (that one saved later)
    won, lost = {}, {}
    count = lambda d, u: d.__setitem__(u, d.get(u, 0) + 1)
    touched = {f for f, _, _, _ in rg["moves"]} | set(rg["respecified"])
    changed_lines = []          # the lines this file's figures replaced, for its page (the first few hundred)
    for i in range(0, len(rd.kept), CHUNK):
        part = rd.kept[i:i + CHUNK]
        with _job_tx(st, KIND) as c:
            have = dp.lines_by_key(c, [(l.po, l.item) for l in part])
            add, change, touch, disagree, fill = [], [], [], [], []
            for l in part:
                line = {"po_number": l.po, "item": l.item, "doc_date": l.date, "doc_type": l.type, "fabric_id": fabric_id[l.code],
                        "mill_id": mill_of[l.supplier], "supplier": l.supplier, "qty_m": float(l.qty), "price": float(l.price), "unit": l.unit or "M",
                        "qty_po": float(l.qty_po if l.qty_po is not None else l.qty), "price_po": float(l.price_po if l.price_po is not None else l.price),
                        "upload_id": uid, "state_upload_id": uid, "state_from": me[1], "state_to": me[2], "state_saved": me[3]}
                old = have.get((l.po, l.item))
                if old is None:                 # never held: taken, whatever other files have of its order (GP, 28 Nov 2026)
                    add.append(line)
                    touched.add(line["fabric_id"])
                    continue
                if old["state_upload_id"] == uid:   # written by this file's own first reading, before a restart
                    n["own"] += 1
                # this file's own word (read again: after a restart, or "read again with every line") is taken as it reads now
                o, by = (1, "own") if old["state_upload_id"] == uid else vs(old)
                if old["fabric_id"] is None and o <= 0:
                    # a line held only as a mark (a file read before every line was stored: GP, 28 Nov 2026): its figures from
                    # this file, its word (removed, by whom) as it stands
                    fill.append(dict(line, id=old["id"], currency="INR", deletion=None, not_counted=None))
                if o > 0:
                    if _same(old, line):
                        touch.append((me, old["id"]))
                        n["same"] += 1
                    else:
                        change.append(dict(line, id=old["id"]))
                        touched |= {line["fabric_id"], old["fabric_id"]} - {None}
                        if by == "saved":
                            count(won, old["state_upload_id"])
                        if len(changed_lines) < 300:
                            changed_lines.append({"po": l.po, "item": l.item, "was": _brief(old), "now": _brief(line)})
                elif o < 0:
                    n["older"] += 1
                    if by == "saved" and not _same(old, line):
                        count(lost, old["state_upload_id"])
                elif _same(old, line):
                    n["same"] += 1
                else:
                    disagree.append((l.po, l.item, _kept_view(old), {"figures": _figures(line)}))
            dp.add_lines(c, add)
            dp.change_lines(c, change)
            dp.touch_lines(c, touch)
            dp.fill_marks(c, fill)
            dp.add_disagreements(c, uid, disagree)
            n["filled"] += len(fill)
            n["new"] += len(add)
            n["changed"] += len(change)
            n["disagree"] += len(disagree)
            n["listed"] += len(disagree)
        _status(uid, step=f"Writing the order lines ({min(i + CHUNK, len(rd.kept)):,} of {len(rd.kept):,})", rows_new=n["new"],
                rows_changed=n["changed"], rows_same=n["same"], rows_older=n["older"], rows_disagree=n["disagree"],
                rows_loaded=n["new"] + n["changed"] + n["same"] + n["older"] + n["disagree"], alive_at=_now())
    # lines this file shows as no longer bought (deleted, blocked, not bulk, not rupees ...): removed where it is newer,
    # and marked where no file has given them yet, so an older file does not bring them back. A line simply not in a file
    # is never taken as cancelled (GP, 28 Nov 2026): the history keeps it.
    # Each such row is stored with its figures (GP, 28 Nov 2026: every row of a purchase file is stored), and shown in the
    # price history by its type; it counts in no figure.
    def figures(o_, why):
        f_ = TO_METRES.get(o_.unit or "")              # metres and rupees per metre where the unit and currency allow it
        return {"po_number": o_.po, "item": o_.item, "doc_date": o_.date, "doc_type": o_.type or None, "fabric_id": fabric_id[o_.code],
                "mill_id": mill_of[o_.supplier], "supplier": o_.supplier, "qty_m": None if o_.qty is None or not f_ else float(o_.qty) * f_,
                "price": None if o_.price is None or not f_ or o_.currency != "INR" else float(o_.price) / f_,
                "qty_po": None if o_.qty is None else float(o_.qty), "price_po": None if o_.price is None else float(o_.price),
                "currency": o_.currency, "unit": o_.unit, "deletion": o_.deletion,
                "not_counted": o_.kind, "removed_why": f"{name}: {why}", "upload_id": uid, "state_upload_id": uid, "state_from": me[1],
                "state_to": me[2], "state_saved": me[3]}
    n["other_new"] = 0
    for i in range(0, len(rd.removing), CHUNK):
        part = rd.removing[i:i + CHUNK]
        with _job_tx(st, KIND) as c:
            have = dp.lines_by_key(c, [(po, item) for po, item, _, _ in part])
            gone, touch, marks, disagree, stored, refig, fill = [], [], [], [], [], [], []
            for po, item, why, o_ in part:
                fig = None if o_ is None else figures(o_, why)
                old = have.get((po, item))
                if old is None:
                    if fig:
                        stored.append(fig)              # stored with its figures, in no figure
                    else:
                        marks.append((po, item, f"{name}: {why}", me))
                    continue
                o, by = (1, "own") if old["state_upload_id"] == uid else vs(old)
                if fig and old["fabric_id"] is None and o <= 0:
                    fill.append(dict(fig, id=old["id"]))        # a mark of another file: its figures from this one, its word kept
                if o > 0:
                    if fig:
                        refig.append(dict(fig, id=old["id"]))       # this newer file's figures, still in no figure
                    if old["removed_upload_id"] is None:
                        gone.append((f"{name}: {why}", old["id"]))
                        touched.add(old["fabric_id"])
                        if by == "saved":
                            count(won, old["state_upload_id"])
                        if len(changed_lines) < 300:
                            changed_lines.append({"po": po, "item": item, "was": _brief(old), "now": {"removed": why}})
                    else:
                        touch.append((me, old["id"]))
                elif o == 0 and old["removed_upload_id"] is None:
                    disagree.append((po, item, _kept_view(old), {"removed": f"{name}: {why}"}))
                elif o < 0 and by == "saved" and old["removed_upload_id"] is None:
                    count(lost, old["state_upload_id"])
            dp.add_marks(c, marks)
            dp.add_other_lines(c, stored)
            dp.remove_lines(c, gone, me)
            dp.touch_lines(c, touch)
            dp.set_other_figures(c, refig)
            dp.fill_marks(c, fill)
            dp.add_disagreements(c, uid, disagree)
            n["filled"] += len(fill) + sum(1 for r in refig if have[(r["po_number"], r["item"])]["fabric_id"] is None)
            n["removed"] += len(gone)
            n["listed"] += len(disagree)
            n["other_new"] += len(stored)
    # a price ten times its code's other purchases (or a tenth): held apart to check in SAP (the build lead's guard, 28 Nov)
    price_checks = check_prices(st, set(fabric_id.values()))
    touched |= {x["fabric_id"] for x in price_checks}
    _status(uid, step="Working out the costing choices", rows_new=n["new"], rows_changed=n["changed"], rows_same=n["same"], rows_older=n["older"],
            rows_removed=n["removed"], rows_dropped=0, rows_disagree=n["disagree"],
            rows_loaded=n["new"] + n["changed"] + n["same"] + n["older"] + n["disagree"],
            # what was stored (every row of the file that has its order, fabric, mill and date: GP, 28 Nov 2026) and what counts
            rows_stored=n["new"] + n["changed"] + n["same"] + n["older"] + n["disagree"] + len(others), rows_other=len(others))

    # the costing choices of every fabric of this file, or whose lines or specification changed, that are not worked out
    # on what they rest on now (its metres, which set the quantity band; its specification; the rate master's lists). Not
    # only what this reading changed: a restart part-way through an upload, or an upload that failed after writing its
    # lines, leaves choices that the next reading finds "the same" and would never work out (the second review, 28 Nov)
    recost(st, stale(st, set(fabric_id.values()) | (touched - {None})))

    # done
    with _job_tx(st, KIND) as c:
        fabs = dp.fabric_index(c)
        not_grouped, grouped = {}, 0
        for code in first:
            f = fabs[code]
            if f["fab_group_id"] is None:
                k = re.sub(r":.*", "", f["not_grouped"] or "Not grouped")
                not_grouped[k] = not_grouped.get(k, 0) + 1
            else:
                grouped += 1
        costed = sum(c.one(f"SELECT count(*) FROM fabric WHERE choices IS NOT NULL AND code IN {store._in(len(part))}", part)[0]
                     for part in dp._chunks(sorted(first)))
        summary = {"skipped_by_kind": sorted(kinds.items(), key=lambda x: -x[1]), "first": min((l.date for l in rd.kept), default=None),
                   "last": max((l.date for l in rd.kept), default=None), "fabrics": len(first), "mills": len({l.supplier for l in rd.kept}),
                   "not_grouped": sorted(not_grouped.items(), key=lambda x: -x[1]), "grouped": grouped, "costed": costed,
                   "regrouped": sum(1 for m_ in rg["moves"] if m_[1] != m_[2]), "respecified": len(rg["respecified"]), "renamed": len(rg["renamed"]),
                   "disagreements": n["listed"], "listed": min(len(rd.skipped), MAX_LISTED),
                   # the rows stored though they count in no figure, by why, and how many of them were new to the history
                   "other_by_kind": sorted(((k_, sum(1 for o_ in others if o_.kind == k_)) for k_ in {o_.kind for o_ in others}), key=lambda x: -x[1]),
                   "other_new": n["other_new"],
                   # SAP types not in the table of order types: Other, listed for an admin to put in it (Purchase lines)
                   "unknown_types": sorted(rd.unknown_types.items(), key=lambda x: -x[1]),
                   # rows dated in the future: kept as they are, not used to date the file
                   "changed_lines": changed_lines, "dating_notes": dating_["notes"], "future_count": rd.future,
                   "price_checks": [{k: x[k] for k in ("id", "po", "item", "code", "price", "reference", "why")} for x in price_checks[:300]],
                   # read again after a restart: the lines its first reading had written count as already in
                   "read_again_own": n["own"],
                   # lines held only as a mark until now (read before every line was stored) whose figures this file gave
                   "marks_filled": n["filled"]}
        # which uploads the saved date decided against, with when each was saved, for the upload's page
        others = dp.upload_dates(c, set(won) | set(lost))
        said = lambda d: [dict(others.get(u, {"id": u}), lines=k) for u, k in sorted(d.items())]
        summary.update(saved_later_than=said(won), saved_earlier_than=said(lost))
        dp.set_upload(c, uid, status="done", step="", finished_at=_now(), alive_at=_now(), summary=summary)
    kick_right_cost()           # a fresh pass that covers this file's lines, whoever asks next


def _pid_alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except (PermissionError, OSError):
        return True
    return True


def resume():
    """Uploads left half-read by a restart are read again from the start (safe: the newest file's figures win whatever
    the order), and uploads waiting are picked up. Run at start, and whenever the uploads are listed."""
    st = store.get()
    if st.kind == "files":
        return
    try:
        with st.tx() as c:
            waiting = dp.waiting_uploads(c)
    except store.StoreUnavailable:
        return
    host, now = socket.gethostname(), dt.datetime.now()
    again = []
    for i, status, alive, runner in waiting:
        if status != "working" or i in _running:
            continue
        h, _, pid = (runner or "").rpartition(":")
        gone_here = h == host and pid.isdigit() and int(pid) != os.getpid() and not _pid_alive(int(pid))
        quiet = alive is None or (now - dt.datetime.fromisoformat(alive)).total_seconds() > STALE
        if gone_here or quiet or (h == host and pid == str(os.getpid())):
            again.append(i)
    if again:
        with st.tx(write=STATUS) as c:
            for i in again:
                c.run("UPDATE upload SET status = 'queued', runner = NULL, step = %s WHERE id = %s AND status = 'working'",
                      ("The server restarted while it was being read: it is read again from the start", i))
    if again or any(status == "queued" for _, status, _, _ in waiting):
        _kick()


def _resume_quietly():
    try:
        resume()
    except Exception:           # the database not reachable yet: the next listing of the uploads tries again
        pass


def resume_at_start():
    """At start: pick up what a restart left, and look again once a job elsewhere would have shown it is alive; work out
    any costing choices left stale (refresh_choices)."""
    _resume_quietly()
    refresh_choices()
    later = threading.Timer(STALE + 10, _resume_quietly)
    later.daemon = True
    later.start()


# ------------------------------------------------------------------ the web requests' rules
FIRST_NAME = SHIPPED_NAME[:-1] + ", loaded first: the history starts from it)"


def too_big(size, name):
    """What a file over the limit is told, on the screen at once (web/purchases.js tooBig says the same before sending it)."""
    mb = f"{size / 1048576:.1f}".removesuffix(".0")
    return (f"{name} is {mb} MB: larger than {MAX_BYTES // 1048576} MB, the most read at once. "
            "Split it in SAP by 6 months or by year, and upload each part.")


def upload(filename, data, who=""):
    """A purchase-order file uploaded: kept as it came, and read in the background. Answers at once with its number.
    The purchase history always starts from the purchase file that came with the code (GP, 28 Nov 2026: "load it for
    entire analysis"): when it is not in yet (not read, nor waiting), it goes in first, as its own upload by the same
    person, and this file after it; the usual rules put the two in order."""
    st = need_db()
    if not data:
        raise common.Refused(400, "The file is empty.")
    if len(data) > MAX_BYTES:
        raise common.Refused(413, too_big(len(data), os.path.basename(str(filename or "The file"))))
    if not str(filename or "").lower().endswith((".xlsx", ".xlsm")):
        raise common.Refused(400, "Upload the purchase-order export as an Excel workbook (.xlsx), as SAP gives it.")
    sha, ship, first = hashlib.sha256(data).hexdigest(), shipped_sha(), None
    with st.tx(write=KIND) as c:            # a new upload on the Purchase files page: the history's version moves
        if ship is not None and ship != sha and not dp.shipped_in(c, ship):
            with open(pilot.PO_FILE, "rb") as f:
                first = dp.add_upload(c, "purchase_orders", FIRST_NAME, who, f.read(), ship, _now())
        uid = dp.add_upload(c, "purchase_orders", os.path.basename(str(filename)), who, data, sha, _now())
    _kick()
    return {"id": uid, "status": "queued", "shipped_first": first}


def upload_shipped(who=""):
    """The purchase file that came with the code (inputs/Fabric _ 3Months_4746.xlsx, 1 Aug to 23 Nov 2026), read as
    any upload is: it covers its latest order (23 Nov 2026) up to when SAP saved it (05:48 UTC that day), so it never
    undoes a newer file, nor one covering the same orders saved later."""
    need_db()
    if not os.path.exists(pilot.PO_FILE):
        raise common.Refused(404, "The purchase file that came with the code is not on this server.")
    with open(pilot.PO_FILE, "rb") as f:
        data = f.read()
    st = store.get()
    with st.tx(write=KIND) as c:
        uid = dp.add_upload(c, "purchase_orders", SHIPPED_NAME, who, data, hashlib.sha256(data).hexdigest(), _now())
    _kick()
    return {"id": uid, "status": "queued"}


def read_again(payload=None, who=""):
    """An admin's "read again with every line": the uploads read before every row of a file was stored (GP, 28 Nov 2026;
    they hold only the lines that count, and a bare mark for each line a file left out) are read again from the files
    kept, oldest first, as any upload is read (each line ends with the newest file's word; a line held as a mark gets its
    figures). Never done by itself. payload {upload_id}: that upload only (any upload read in full); else every upload
    read before. An action of do:upload_purchases."""
    st = need_db()
    p = payload or {}
    with st.tx(write=KIND) as c:            # the history is to be read again: its version moves
        if p.get("upload_id") not in (None, ""):
            try:
                ids = [int(p["upload_id"])]
            except (TypeError, ValueError):
                raise common.Refused(400, "upload_id is the upload's number.")
            got = c.one("SELECT status, file IS NOT NULL FROM upload WHERE id = %s", (ids[0],))
            if got is None:
                raise common.Refused(404, "No such upload.")
            if got[0] != "done" or not got[1]:
                raise common.Refused(409, "Only an upload read in full, whose file is kept, can be read again.")
        else:
            ids = [i for (i,) in c.all("SELECT id FROM upload WHERE status = 'done' AND rows_stored IS NULL AND file IS NOT NULL ORDER BY id")]
        if not ids:
            raise common.Refused(409, "Every upload has been read with every line already.")
        for i in ids:
            c.run("UPDATE upload SET status = 'queued', runner = NULL, error = NULL, step = %s WHERE id = %s AND status = 'done'",
                  (f"Waiting to be read again with every line (asked by {who or 'an admin'})", i))
    _kick()
    return {"read_again": ids, "status": "queued", "asked_by": who or "",
            "note": "Read again in the background, oldest first, from the files kept: each line keeps the word of the newest file, and every row is stored."}


def uploads():
    """The uploads, newest first, with where each stands; and what the purchase history holds."""
    st = need_db()
    resume()
    sha = shipped_sha()
    with st.tx() as c:
        ups, counts = dp.uploads(c), dp.counts(c)
        history = c.one("SELECT count(*) FROM purchase_line")[0] > 0
        loaded = sha is not None and dp.shipped_loaded(c, sha)
    # Right cost's purchase-order rows: the file that came with the code until the history holds a file, then the history's
    # uploads read before every row of a file was stored (GP, 28 Nov 2026): they hold only the lines that count
    before = sorted(u["id"] for u in ups if u["status"] == "done" and u.get("rows_stored") is None)
    return {"uploads": ups, "counts": counts, "shipped": {"name": SHIPPED_NAME, "available": sha is not None, "loaded": loaded, "history": history},
            "read_before_every_line": before,
            "max_bytes": MAX_BYTES,
            "who_may": "Uploading and merging are admin actions (rules/access.py: do:upload_purchases, do:merge_groups)."}


def upload_detail(uid):
    st = need_db()
    with st.tx() as c:
        up = dp.upload(c, int(uid), skipped=True)
    if up is None:
        raise common.Refused(404, "No such upload.")
    up["skipped_count"] = up["rows_skipped"] if up["rows_skipped"] is not None else len(up["skipped"])
    up["skipped_listed"] = len(up["skipped"])
    up["skipped"] = up["skipped"][:300]
    with st.tx() as c:
        rows = dp.disagreements(c, int(uid))
        fab_ids = {x["figures"]["fabric_id"] for r in rows for x in (r["kept"], r["file"]) if x.get("figures")}
        mill_ids = {x["figures"]["mill_id"] for r in rows for x in (r["kept"], r["file"]) if x.get("figures")}
        codes = {f["id"]: code for code, f in dp.fabrics(c, ids=sorted(fab_ids)).items()} if fab_ids else {}
        names = {i: m_["name"] for i, m_ in dp.mills(c).items() if i in mill_ids}
        files_ = {u["id"]: u["filename"] for u in dp.uploads(c, limit=1000)}
    words = lambda x: (dict({"code": codes.get(x["figures"]["fabric_id"]), "date": x["figures"]["doc_date"], "type": x["figures"]["doc_type"],
                             "mill": names.get(x["figures"]["mill_id"]), "metres": x["figures"]["qty_m"], "price": x["figures"]["price"]}
                            if x.get("figures") else {}, removed=x.get("removed"), upload=x.get("upload_id"), file=files_.get(x.get("upload_id"))))
    up["disagreements"] = [{"id": r["id"], "po": r["po_number"], "item": r["item"], "kept": words(r["kept"]), "file": words(r["file"]),
                            "settled_at": r["settled_at"], "settled_by": r["settled_by"], "settled_as": r["settled_as"]} for r in rows[:300]]
    up["disagree_count"] = len(rows)
    up["disagree_open"] = sum(1 for r in rows if r["settled_at"] is None)
    return up


def settle(payload, who=""):
    """A person settles what an upload and the history disagree on (which is newer could not be told, from what the two
    cover nor from when they were saved): "file" takes this file's figures, or its word that a line is no longer bought,
    for every line the history still holds as it did then (the line then carries this file's state, its saved date
    included); "kept" keeps the history's. Recorded with who and when. An admin action (do:upload_purchases,
    rules/access.py)."""
    st = need_db()
    payload = payload or {}
    try:
        uid = int(payload.get("upload_id"))
    except (TypeError, ValueError):
        raise common.Refused(400, "Say which upload's disagreements to settle (upload_id).")
    take = payload.get("take")
    if take not in ("file", "kept"):
        raise common.Refused(400, 'Say what to do with them: "file" takes this file\'s figures, "kept" keeps the history\'s.')
    touched, changed_since = set(), 0
    with st.tx(write=KIND) as c:
        up = dp.upload(c, uid)
        if up is None:
            raise common.Refused(404, "No such upload.")
        if up["status"] != "done":
            raise common.Refused(409, "The file is still being read: settle its disagreements once it is read.")
        rows = [r for r in dp.disagreements(c, uid) if r["settled_at"] is None]
        if not rows:
            raise common.Refused(400, f"Upload {uid} has nothing left to settle.")
        if take == "file":
            state = (uid, up["covers_from"], up["covers_to"], up["covers_saved"])
            have = dp.lines_by_key(c, [(r["po_number"], r["item"]) for r in rows])
            change, gone = [], []
            for r in rows:
                old = have.get((r["po_number"], r["item"]))
                if old is None or old["state_upload_id"] != r["kept"]["upload_id"]:
                    changed_since += 1          # a newer file (or a person) has decided the line since: it is left as it is
                    continue
                f = r["file"]
                if f.get("figures"):
                    change.append(dict(f["figures"], id=old["id"], upload_id=uid, state_upload_id=state[0], state_from=state[1], state_to=state[2],
                                       state_saved=state[3]))
                    touched |= {f["figures"]["fabric_id"], old["fabric_id"]}
                elif old["removed_upload_id"] is None:
                    gone.append((f["removed"], old["id"]))
                    touched.add(old["fabric_id"])
            dp.change_lines(c, change)
            dp.remove_lines(c, gone, state)
        dp.settle_disagreements(c, [r["id"] for r in rows], _now(), who or "", take)
    recost(st, touched - {None})
    kick_right_cost()
    return {"upload_id": uid, "settled": len(rows), "took": "this file's figures" if take == "file" else "the history's figures",
            "left_as_they_are": changed_since}


def skipped_download(uid):
    st = need_db()
    with st.tx() as c:
        up = dp.upload(c, int(uid), skipped=True)
    if up is None:
        raise common.Refused(404, "No such upload.")
    df = pd.DataFrame([{"Row": s["row"], "Purchasing Document": s["po"], "Item": s["item"], "Material": s["material"],
                        "Not counted": s["kind"], "Why": s["why"], "Stored": "stored, shown in the price history" if s.get("stored") else "left out"}
                       for s in up["skipped"]],
                      columns=["Row", "Purchasing Document", "Item", "Material", "Not counted", "Why", "Stored"])
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    return common.Download(buf.getvalue(), f"Rows left out of upload {up['id']}.xlsx")


def _shown_spec(s):
    """A code's PLM specification as the popup shows it: blank where the Fab group and the costing take a value as
    missing (an EPI or PPI of 20 or less, a width outside 30 to 130 in), so the popup never shows a figure beside
    "EPI, PPI missing" (the re-review of d438c21)."""
    out = {k: s.get(k, "") for k in ("blend_name", "dyemethod_name", "weavetype_name", "warpcount", "weftcount", "epi", "ppi",
                                     "finishedwidth", "finishedwidth_uom", "finish_name", "pattern_name")}
    try:
        epi, ppi, width = pilot.plm_numbers(s)
    except KeyError:
        epi = ppi = width = 0
    if epi <= 20:
        out["epi"] = ""
    if ppi <= 20:
        out["ppi"] = ""
    if not 30 <= width <= 130:
        out["finishedwidth"], out["finishedwidth_uom"] = "", ""
    return out


def history(code, frm=None, to=None):
    """Price over time for one fabric code: each purchase (date, mill, metres, price) and its should-cost as Right cost
    has it (on the yarn rates of its order month, today's where none is dated); and, since most codes were ordered once,
    its Fab group's purchases (every code of the same construction). ZLOI lines are in none of it: they are listed
    apart, as outliers. What we usually pay (the group's median and usual range, and this code's own figures beside it)
    rests on the purchases of the period asked for, by default the last 12 months ending today (GP, 28 Nov 2026: the
    popup's time slider); every purchase stays on the chart and in the table."""
    st = need_db()
    code = str(code or "").strip()
    p = fab_groups.period(frm, to)
    with st.tx() as c:
        first_, last_ = dp.span(c)
        fab = dp.fabrics(c, codes=[code]).get(code)
        if fab is None:
            raise common.Refused(404, f"No purchase of {code} is in the purchase history yet." + (
                "" if dp.counts(c)["lines"] else " No purchase file has been loaded: see Purchase files, under your initials."))
        own = dp.lines(c, [fab["id"]])
        lines = [fab_groups._line(r) for r in own]
        outliers = [fab_groups._line(r) for r in dp.lines(c, [fab["id"]], outliers=True)]
        types_ = order_types(c)
        others_rows = dp.lines_other(c, [fab["id"]])
        to_check = [_held_view(r) for r in dp.held_lines(c, fabric_ids=[fab["id"]])]
        groups = dp.groups(c)
        gid = fab_groups.final(groups, fab["fab_group_id"]) if fab["fab_group_id"] is not None else None
        got = fab_groups.gather(c, gid, groups) if gid is not None else None
        moves = dp.regroups_of(c, fab["id"])
    grp = fab_groups.history(got, p) if got is not None else None
    should, why, on = fab_groups.shoulds({code: fab}, own)[code]          # on its order month's yarn rates, as in Right cost
    s = fab_groups.short_spec(fab["spec"]) if fab["spec"] else {}
    from rules import fx
    rates_ = fx.table()
    others = [fab_groups.other_line(r, types_, rates_) for r in others_rows]
    out = {"code": code, "description": fab["description"], "lines": lines, "outliers": outliers, "to_check": to_check, "others": others[-300:][::-1], "others_count": len(others),
           **fab_groups.apart(others, p),
           "should": should, "should_why": why, "should_on": on,
           "route_note": fab_groups.route_note(fab) if should is not None else None,      # GP, 30 Nov 2026: a print pattern costed with printing
           # metres and orders as Right cost has them: the last 12 months, ending today (GP's 12-month rule); the period
           # chosen on the slider has its own figures (in_period)
           **(lambda ls: {"metres": round(sum(x["metres"] for x in ls), 2), "orders": len({x["po"] for x in ls}), "lines_12_months": len(ls)})(
               [x for x in lines if fab_groups.in_period(x["date"], fab_groups.period())]),
           "period": p, "months": fab_groups.months_held(first_, last_),
           "in_period": (lambda ls: {"lines": len(ls), "metres": round(sum(x["metres"] for x in ls), 2), "orders": len({x["po"] for x in ls}),
                                     "low": min((x["price"] for x in ls), default=None), "high": max((x["price"] for x in ls), default=None)})(
               [x for x in lines if fab_groups.in_period(x["date"], p)]),
           "spec": _shown_spec(s) if s else None,
           "not_grouped": None if gid is not None else (fab["not_grouped"] or "Not grouped"), "group": None,
           "moved": [{"from": groups[m["from_group_id"]]["code"] if m["from_group_id"] else None,
                      "to": groups[m["to_group_id"]]["code"] if m["to_group_id"] else None, "why": m["why"], "at": m["at"]} for m in moves]}
    if grp is not None:
        g0 = groups[fab["fab_group_id"]]
        out["group"] = {k: grp[k] for k in ("code", "name", "purchases", "metres", "orders", "range", "mills", "should", "min_for_range",
                                            "first", "last", "period", "purchases_all", "outside_period", "benchmark")}
        out["group"]["lines"] = grp["lines"]
        out["group"]["codes"] = len(grp["fabrics"])
        out["group"]["via"] = None if g0["id"] == gid else g0["code"]          # its own group was merged into this one
    return out


def status():
    """Whether the purchase history is available here, and what it holds (for the pages to say so plainly)."""
    st = store.get()
    if st.kind == "files":
        return {"available": False, "why": fab_groups.NEEDS_DB}
    with st.tx() as c:
        return {"available": True, "counts": dp.counts(c)}


# ------------------------------------------------------------------ Right cost's purchase-order rows, ZLOI left out
# Right cost lists the 1,696 fabrics the pilot costed (pilot/Pilot_Results.xlsx, never changed or re-run). Their price
# paid, metres, quantity band, should-cost and verdict are worked out again from the order lines bought, ZLOI left out
# (GP, 27 Nov 2026): from the purchase history; until the purchase file that came with the code has been loaded into
# it, that file is read the same way as well (the history's lines win). A fabric whose lines are the pilot's own (no ZLOI,
# nothing bought since) keeps the pilot's lines and choices (its should-cost follows the rates in use: rightcost.costs).
_lines_memo = {"hit": None}          # (key, bought_lines(), lines_source()), replaced whole
_shipped_memo = {"key": None, "val": None}
_sha_memo = {"key": None, "val": None}


def shipped_sha():
    """The SHA-256 of the purchase file that came with the code (None when it is not on this server), kept until it changes."""
    key = common._mtime(pilot.PO_FILE)
    if _sha_memo["key"] != key:
        val = None
        if key is not None:
            with open(pilot.PO_FILE, "rb") as f:
                val = hashlib.sha256(f.read()).hexdigest()
        _sha_memo.update(key=key, val=val)
    return _sha_memo["val"]
_rows_memo = {"key": None, "val": None, "running": False, "asked": 0, "failing": False}
_rows_lock = threading.Lock()


def _shipped():
    """The purchase file that came with the code, read as an upload is: (its SHA-256, its kept lines)."""
    key = common._mtime(pilot.PO_FILE)
    if _shipped_memo["key"] != key:
        val = (None, [])
        if key is not None:
            with open(pilot.PO_FILE, "rb") as f:
                data = f.read()
            val = (hashlib.sha256(data).hexdigest(), read_po_file(data, os.path.basename(pilot.PO_FILE)).kept)
        _shipped_memo.update(key=key, val=val)
    return _shipped_memo["val"]


def pilot_records():
    """The pilot's purchase-order fabrics, as pilot/Pilot_Results.xlsx (sheet Fabrics) holds them."""
    def load():
        f = pd.read_excel(common.PILOT, sheet_name="Fabrics")
        f = f.astype(object).where(pd.notna(f), None)
        return f.to_dict("records")
    return common.cached(common.PILOT + "#fabrics", load) if os.path.exists(common.PILOT) else []


def bought_lines():
    """(key, {code: [(po, item, date, type, supplier, qty, price)]} for the pilot's codes, [ZLOI lines of every code as
    (code, po, item, date, type, supplier, qty, price)]): the order lines counted as bought, ZLOI included and flagged
    by their type. The key changes when they do. Before any file is in the purchase history (and on the files store),
    they are the lines of the purchase file that came with the code, as the pilot was run on them; from the first file
    on, the purchase history's alone, as the price popup and the Fab group pages read them, so Right cost and the popup
    always read the same lines (the second review, 28 Nov 2026). lines_source() says which."""
    return _bought()[0]


def _bought():
    """(bought_lines(), lines_source()) read together, from one reading."""
    st = store.get()
    dbv = st.version(KIND) if st.kind != "files" else None
    # Right cost's purchase-order rows rest on the purchases of the last 12 months, ending today, as the usual ranges and
    # the Dashboard do (GP's 12-month rule, 28 Nov 2026); older lines stay on the price popup's chart
    win = fab_groups.default_period()
    key = (dbv, common._mtime(pilot.PO_FILE), common._mtime(common.PILOT), win)
    hit = _lines_memo["hit"]
    if hit is not None and hit[0] == key:
        return hit[1], hit[2]
    codes = {str(r["Fabric code"]) for r in pilot_records()}
    held, zl, loaded, any_lines = [], [], False, False
    sha = shipped_sha()
    if st.kind != "files":
        with st.tx() as c:
            any_lines = c.one("SELECT count(*) FROM purchase_line")[0] > 0
            if any_lines:
                loaded = sha is not None and dp.shipped_loaded(c, sha)
                held = dp.lines_for_codes(c, codes)
                zl = dp.outlier_lines(c)
    lines, outl = {}, {}
    if not any_lines:                   # nothing in the purchase history yet: the file that came with the code
        for l in (_shipped()[1] if sha is not None else []):
            if l.code in codes:
                lines[(l.po, l.item)] = (l.code, l.po, l.item, l.date, l.type, l.supplier, float(l.qty), float(l.price))
            if l.type in OUTLIER_TYPES:
                outl[(l.po, l.item)] = (l.code, l.po, l.item, l.date, l.type, l.supplier, float(l.qty), float(l.price))
    for code, po, item, day, typ, sup, qty, price, removed in held:
        if not removed:
            lines[(po, item)] = (code, po, item, day, typ, sup, float(qty), float(price))
    for code, po, item, day, typ, sup, qty, price in zl:
        outl[(po, item)] = (code, po, item, day, typ, sup, float(qty), float(price))
    inside = lambda x: x[3] is not None and win[0] <= x[3] <= win[1]
    older = {}
    for x in lines.values():
        if not inside(x):
            older[x[0]] = older.get(x[0], 0) + 1
    lines = {k: x for k, x in lines.items() if inside(x)}
    # (the ZLOI lines of every code stay whole: a mill's page lists them all, apart)
    by_code = {}
    for code, po, item, day, typ, sup, qty, price in sorted(lines.values(), key=lambda x: (x[3], x[1], x[2])):
        by_code.setdefault(code, []).append((po, item, day, typ, sup, qty, price))
    val = (hashlib.sha256(repr((win, sorted(lines.values()))).encode()).hexdigest(), by_code, sorted(outl.values(), key=lambda x: (x[3], x[1], x[2])))
    hit = (key, val, {"history": any_lines, "shipped_loaded": loaded, "shipped_available": sha is not None, "period": fab_groups.period(),
                      "older": older})
    _lines_memo["hit"] = hit
    return hit[1], hit[2]


def lines_source():
    """Where Right cost's purchase-order rows come from: {"history": True once the purchase history holds a file (they
    come from it alone), "shipped_loaded": whether the purchase file that came with the code is among its files,
    "shipped_available": whether that file is on this server}."""
    return dict(_bought()[1])


def _outlier(code, po, item, day, sup, qty, price):
    return {"code": code, "date": day, "po": po, "item": item, "mill": VENDOR_NO.sub("", sup).strip().title(), "metres": round(qty, 2), "price": round(price, 2)}


def _held_fabrics(codes):
    """({code: (choices, problems, spec, the metres and the lists' fingerprint they were worked out on)}, their digest) of
    the codes the purchase history holds (its choices are what the price popup costs), kept until the history changes.
    The two are read together: a digest from another thread's newer read would let rows worked out on older choices pass
    for up to date."""
    st = store.get()
    if st.kind == "files":
        return {}, None
    key = st.version(KIND)
    hit = _held_memo["hit"]
    if hit is None or hit[0] != key:
        with st.tx() as c:
            fabs = dp.fabrics(c, codes=sorted(codes), read=False)
        fabs = {code: dp.fabric_of(f) for code, f in fabs.items()}          # read once the store is free
        val = {code: (f["choices"], f["problems"], f["spec"], f["choices_metres"], f["choices_lists"]) for code, f in fabs.items()}
        hit = (key, val, hashlib.sha256(json.dumps(val, sort_keys=True, default=str).encode()).hexdigest() if val else None)
        _held_memo["hit"] = hit
    return hit[1], hit[2]


_held_memo = {"hit": None}


def _costed_on(sel):
    """The choices a costing rests on (not the code, its description, the supplier or the price)."""
    return None if sel is None else {k: v for k, v in sel.items() if k not in ("Fabric code", "Description", "Supplier", "Quoted price (Rs/m)", "Order quantity (m)",
                                                                         "Rate card quantity", "Order size")}
def _differs(a, b):
    """What differs between two sets of costing choices, in words: 'Finish: Normal to F- ETI Easy to Iron; EPI: 96 to 100'."""
    # a choice not made reads "not set" (the cold review of the print costing: "Piece shade: Medium to blank")
    show = lambda v: f"{v:g}" if isinstance(v, float) else ("not set" if v in (None, "", "Not selected") else str(v))
    # a number written two ways (144 and 144.0) is the same value: never listed as "EPI: 144 to 144"
    same = lambda x, y: str(x) == str(y) or (isinstance(x, (int, float)) and isinstance(y, (int, float)) and abs(x - y) < 1e-9)
    out = [f"{k}: {show(a.get(k))} to {show(b.get(k))}" for k in sorted(set(a or {}) | set(b or {}), key=str)
           if not same((a or {}).get(k), (b or {}).get(k))]
    return "; ".join(out[:4]) + (f"; and {len(out) - 4} more" if len(out) > 4 else "") if out else "the same values written differently"


# the columns of a purchase-order row that follow its costing choices (when they differ from the pilot's)
FROM_CHOICES = {"Route": "Route", "Weave": "Weave", "Finish": "Finish", "Warp yarn": "Warp yarn", "Weft yarn": "Weft yarn", "EPI": "EPI",
                "PPI": "PPI", "Finished width (in)": "Finished width (in)", "PLM pattern": "Pattern", "Print method": "Print method",
                "Weft (yarn dyed)": "Weft (yarn dyed)"}


def _spec_columns(spec):
    """A row that is not costed now, as its PLM specification has it now (blank where the specification is): so it never
    shows the pilot's construction beside "not costed now" (the second review, 28 Nov 2026)."""
    if not spec:
        return {}
    s = fab_groups.short_spec(spec)
    try:
        epi, ppi, width = pilot.plm_numbers(s)
    except KeyError:
        epi = ppi = width = 0
    text = lambda k: (s.get(k) or "").strip() or None
    dye = text("dyemethod_name")
    return {"Route": pilot.PLM_ROUTE.get((dye or "").lower(), dye), "Weave": text("weavetype_name"),
            "Weave group": grouping.weave_group(text("weavetype_name") or "") if text("weavetype_name") else None,
            "Finish": text("finish_name"), "Warp yarn": text("warpcount"), "Weft yarn": text("weftcount"), "Weft (yarn dyed)": None,
            "EPI": epi if epi > 20 else None, "PPI": ppi if ppi > 20 else None, "Finished width (in)": round(width, 1) if 30 <= width <= 130 else None,
            "PLM pattern": text("pattern_name"), "Print method": None, "GSM": None}


NOT_IN_HISTORY = "not in the purchase history, so no price paid"
NOT_LOADED = (": the purchase file that came with the code (the first test's purchases, 1 Aug to 23 Nov 2026) is not loaded, and Right "
              "cost reads the purchase history alone once it holds a file (Purchase files loads it)")


def pilot_rows():
    """(key, rows): the pilot's purchase-order fabrics with their price paid, metres, quantity band, should-cost and gap
    worked out again from the lines bought, ZLOI left out, and costed on the choices the price popup costs: the purchase
    history's (worked out from each code's PLM specification by pilot.py's own functions), else the same worked out from
    the PLM list here. Each row keeps the pilot's columns, plus "Costing choices", "Outliers (ZLOI)" and "Worked out
    again" (why, or None when the pilot's own figures stand: the same lines and the same choices). Kept until the lines,
    the rates, the history or the PLM list change. Once worked out, a change is worked out in the background and the last
    complete answer served meanwhile: rows_up_to_date(key) says whether the rows a caller got rest on what is held now."""
    key, by_code, src, fp, held = _rows_key()
    if _rows_memo["key"] == key:
        return _rows_memo["val"]
    if _rows_memo["val"] is None:           # the first time: worked out here, once (a request at the same time waits for it)
        with _work_lock:
            if _rows_memo["val"] is None:
                _work_rows(*_rows_key())        # on what is held once it has the lock (a pass may have worked meanwhile)
        return _rows_memo["val"]
    # since then: worked out again in the background, and the last complete answer served meanwhile, so no page waits for
    # it (after a save to the rate master, every page waited half a minute: the stage 4 builder, 28 Nov)
    _bring_up_to_date()
    return _rows_memo["val"]


# one working-out of the rows at a time, each on what is held when it takes this lock, so an answer worked out on older
# lines never replaces a newer one (a pass started by an upload before the first page asked raced that page's own)
_work_lock = threading.Lock()
RETRY_ROWS = (2, 120)           # seconds before a failed pass is tried again: the first wait, doubled each time up to the second


def _bring_up_to_date():
    """Rows found stale: make sure a pass runs in this process. Every ask is counted, and the pass ends only when no ask
    came while it worked and the rows rest on what is held now: an ask that comes as a pass ends is never lost (stale rows
    with no pass running: the CI run of 4e1f6f0)."""
    with _rows_lock:
        _rows_memo["asked"] += 1
        if _rows_memo["running"]:
            return
        _rows_memo["running"] = True
    try:
        threading.Thread(target=store.in_own("rows", _passes), daemon=True, name="rightprice-purchase-order-rows").start()
    except Exception:
        with _rows_lock:
            _rows_memo["running"] = False
        raise


def _passes():
    """The background passes: each works on what is held when it starts (never on what an earlier caller saw), and they go
    on while the rows are stale or someone asked meanwhile. A pass that fails (the store busy or unreachable) is logged and
    tried again after a wait, so stale rows always end up worked out."""
    wait = RETRY_ROWS[0]
    while True:
        with _rows_lock:
            asked = _rows_memo["asked"]
        try:
            with _work_lock:
                key, by_code, src, fp, held = _rows_key()
                if _rows_memo["key"] != key:
                    _work_rows(key, by_code, src, fp, held)
            now = _rows_key()[0]            # what is held may have moved while it worked, with no one asking
            wait, _rows_memo["failing"] = RETRY_ROWS[0], False
        except Exception:
            _rows_memo["failing"] = True
            print(f"RightPrice: Right cost's purchase-order rows could not be worked out; tried again in {wait} s:\n"
                  + traceback.format_exc(limit=8), file=sys.stderr, flush=True)
            time.sleep(wait)
            wait = min(wait * 2, RETRY_ROWS[1])
            continue
        with _rows_lock:
            if _rows_memo["asked"] == asked and _rows_memo["key"] == now:
                _rows_memo["running"] = False
                return


def rows_failing():
    """Whether the last background pass of the purchase-order rows failed (it is being tried again)."""
    return _rows_memo["failing"]


def kick_right_cost():
    """An upload read (or its disagreements settled, or a held price counted): Right cost's purchase-order rows start on the
    new lines at once, in the background, without waiting for a page to ask (the verdicts follow when one does)."""
    _bring_up_to_date()


def _rows_key():
    """(key, lines by code, where they come from, the lists' fingerprint, the history's choices): what the purchase-order
    rows rest on now. Each part is kept until what it reads changes, so this is quick."""
    (digest, by_code, _), src = _bought()          # the lines and where they come from, of one reading
    fp = lists_fingerprint()
    st = store.get()
    codes = {str(r["Fabric code"]) for r in pilot_records()}
    held, held_digest = _held_fabrics(codes)
    key = (digest, common.rates_key(), common._mtime(common.PILOT), held_digest, plm_key(),
           src["history"], src["shipped_loaded"], fp)
    return key, by_code, src, fp, held


def rows_up_to_date(key):
    """Whether purchase-order rows with this key (pilot_rows()[0]) rest on what is held now: worked out afresh for the
    caller's own rows, never read from a flag another thread could have set meanwhile (the CI run of d438c21: a verdict
    thread asking for the rows at the moment new ones were ready let a page take the old ones for up to date). Rows found
    stale are being brought up to date when this returns: what is held may have moved since the caller got them."""
    now = _rows_key()[0]
    if key == now:
        return True
    if _rows_memo["key"] != now:
        _bring_up_to_date()
    return False


def _work_rows(key, by_code, src, fp, held):
    """pilot_rows' work: every pilot fabric's row worked out on these lines, this history and these lists. A row whose
    lines and choices are as at the last pass, on the same rates, pilot, PLM list and lists, is that pass's row: after an
    upload only the codes it touched are worked out again (all of them took minutes on a slow machine, the stage 4 run
    of 28 Nov; a rate edit still works out every row)."""
    m = common.get_masters()
    patterns, contents = masters.lists(m)["Pattern"], list(yarn_seed.CONTENTS)
    ctx, specs = pilot.inputs_context(m), plm_specs({str(r["Fabric code"]) for r in pilot_records()})
    group_of = m["Weaves"].set_index("Weave")["Weave group"]
    on = (common._mtime(common.PILOT), plm_key(), src["history"], src["shipped_loaded"], fp, src.get("period", {}).get("from"),
          common.rates_key())         # stage 6: today's yarn rates follow the Settings' scope too
    last_m, last_on, last = _row_memo["hit"]
    last = last if last_m is m and last_on == on else {}
    out, now, give_way = [], {}, common.GiveWay()
    for i, r in enumerate(pilot_records()):
        give_way()
        code = str(r["Fabric code"])
        ls, h = by_code.get(code, []), held.get(code)
        if h is not None and h[4] != fp and _refresh["fp"] != fp:
            refresh_choices()                   # the history's choices worked out again in the background
        elif h is not None and h[3] is not None and abs(h[3] - sum(x[5] for x in ls if x[3] not in OUTLIER_TYPES)) > 1e-6:
            refresh_choices()                   # the 12 months moved on (a line dropped out): worked out again on them
        inputs = (repr(ls), repr(h))
        row = last[i][1] if i in last and last[i][0] == inputs else _one_row(r, code, ls, h, m, patterns, contents, ctx, specs, group_of, src, fp)
        now[i] = (inputs, row)
        out.append(row)
    _row_memo["hit"] = (m, on, now)
    _rows_memo.update(key=key, val=(key, out))


_row_memo = {"hit": (None, None, {})}     # (the rate master, what every row rests on, {pilot row: (its inputs, its row)})


def _one_row(r, code, ls, h, m, patterns, contents, ctx, specs, group_of, src, fp):
    """One pilot fabric's purchase-order row (_work_rows)."""
    regular = [x for x in ls if x[3] not in OUTLIER_TYPES]
    zl = [_outlier(code, po, item, day, sup, qty, price) for po, item, day, typ, sup, qty, price in ls if typ in OUTLIER_TYPES]
    metres = sum(x[5] for x in regular)
    value = sum(x[5] * x[6] for x in regular)
    price = round(value / metres, 2) if metres else None
    if h is not None and h[3] is not None and abs(h[3] - metres) < 1e-6 and h[4] == fp:
        sel, problems = h[0], h[1]
    else:                   # not held, or held choices not worked out on these metres or these lists: worked out here
        sel, problems = costing_choices(code, h[2] if h is not None else specs.get(code), metres, m, ctx, patterns)
    # the choices Right cost opens in Cost a fabric: with the row's supplier as written (the pilot's, or the one most of
    # its metres were bought from) and the price paid
    quoted = lambda s, sup: None if s is None else dict(s, Supplier=sup, **({"Quoted price (Rs/m)": price} if price is not None else {}))
    pilots = rightcost._pilot_choices(dict(r, **{"PO price Rs/m": None}), patterns, contents)
    # why a print pattern on a Piece Dyed or Yarn Dyed fabric is costed as Printed (GP, 30 Nov 2026), on the row it changes
    spec = h[2] if h is not None else specs.get(code)
    note = {"Route note": pilot.route_note(fab_groups.short_spec(spec), sel) if spec and sel else None}
    # the pattern the PLM gives and the pattern the costing used (a PLM pattern not on the rate master's list is costed as
    # Solid): both shown, so a page never says "Solid" beside "the order's pattern is ... With Print" (the cold review)
    plm_pat = (fab_groups.short_spec(spec).get("pattern_name") or "").strip() if spec else None
    note.update({"PLM pattern as read": plm_pat or None, "Pattern costed": (sel or {}).get("Pattern")})
    same = (not zl and len(regular) == r["PO lines"] and abs(metres - float(r["PO metres"] or 0)) < 1e-6
            and price is not None and r["PO price Rs/m"] is not None and abs(price - round(float(r["PO price Rs/m"]), 2)) < 0.005
            and _costed_on(sel) == _costed_on(pilots))
    if same:
        return dict(r, **note, **{"Costing choices": quoted(sel, r["Supplier"]), "Outliers (ZLOI)": [], "Worked out again": None})
    nr = dict(r, **note)
    band, slab = quantity_terms(r["Route"], metres, m)
    top = {}
    for x in regular:
        top[x[4]] = top.get(x[4], 0) + x[5]
    why = [("letters of intent (ZLOI) left out (the first test's figures included them)" if zl else "purchases since the first test")] if (zl or len(regular) != r["PO lines"] or abs(metres - float(r["PO metres"] or 0)) >= 1e-6
                                                                              or price is None or abs(price - round(float(r["PO price Rs/m"] or 0), 2)) >= 0.005) else []
    if note["Route note"] and _costed_on(sel) != _costed_on(pilots):
        why.append(note["Route note"] + " (decided on 30 Nov 2026; the first test costed it without printing); differs from the first test: "
                   + _differs(_costed_on(pilots), _costed_on(sel)))
    elif _costed_on(sel) != _costed_on(pilots):     # what differs, never why (its specification or the rate master's lists)
        why.append(("costed on choices that differ from the first test's: " + _differs(_costed_on(pilots), _costed_on(sel))) if sel
                   else "not costed now: " + "; ".join(problems or ["no costing choices"]))
    old_n = (src.get("older") or {}).get(code, 0)
    if not ls and old_n:                    # bought, but not in the last 12 months
        why[:1] = [f"no purchase in {src['period']['label']}, so no price paid"]
    elif not ls and src["history"]:         # the purchase history holds files, and none has this code
        why[:1] = [NOT_IN_HISTORY + ("" if src["shipped_loaded"] else NOT_LOADED)]
    if old_n:                               # bought before the last 12 months: on the price popup, not in the price paid
        why.append(f"price paid and metres on the purchases of {src['period']['label']}; {old_n} older "
                   f"{'line' if old_n == 1 else 'lines'} on the price popup's chart")
    sup = max(top, key=lambda s: (top[s], s)) if top else r["Supplier"]
    nr.update({"PO metres": metres or None, "PO price Rs/m": price, "PO lines": len(regular), "Rate card quantity": band, "Order size": slab,
               "Supplier": sup, "Outliers (ZLOI)": zl, "Costing choices": quoted(sel, sup),
               "Worked out again": "; ".join(why) + ("; no other purchase, so no price paid" if not regular and ls else "")})
    if sel is None:                         # nothing to cost: the row says why, with no should-cost
        nr.update({"Should-cost Rs/m": None, "Should-cost Rs/kg": None, "PO minus should-cost Rs/m": None, "PO above should-cost %": None, "Excess Rs": None})
        nr.update(_spec_columns(h[2] if h is not None else specs.get(code)))      # its construction now, not the pilot's
        nr.update({k: None for k in nr if k.endswith(" Rs/m") and k != "PO price Rs/m"})
        nr["Placeholder rates used"] = None
        return nr
    if _costed_on(sel) != _costed_on(pilots):       # the row's construction follows its choices
        nr.update({col: sel.get(k) for col, k in FROM_CHOICES.items()})
        if note["PLM pattern as read"]:
            nr["PLM pattern"] = note["PLM pattern as read"]          # the PLM's pattern; the costed one is "Pattern costed"
        nr["Weave group"] = group_of.get(sel.get("Weave"), r["Weave group"])
        nr.update({"Rate card quantity": sel.get("Rate card quantity"), "Order size": sel.get("Order size")})
    try:
        res = masters.cost(quoted(sel, sup), m)
    except Exception as e:                  # a choice no longer on today's lists
        nr["Worked out again"] += f"; not costed on today's rates: {e}"
        return nr
    nr.update({"Should-cost Rs/m": round(res["total_per_m"], 2), "Should-cost Rs/kg": round(res["per_kg"], 1), "GSM": round(res["gsm"], 1),
               "Placeholder rates used": ", ".join(res["placeholders"]) or None})
    for b in res["buckets"]:
        nr[f"{b['name']} Rs/m"] = round(b["amount"], 2)
    gap = None if price is None else round(price - res["total_per_m"], 2)
    nr.update({"PO minus should-cost Rs/m": gap, "PO above should-cost %": None if gap is None else round((price / res["total_per_m"] - 1) * 100, 1),
               "Excess Rs": None if gap is None else gap * metres})
    return nr


def _held_view(r):
    return {"id": r["id"], "code": r["fabric_code"], "po": r["po_number"], "item": r["item"], "date": r["doc_date"], "type": r["doc_type"],
            "mill": r["mill"], "metres": r["qty_m"], "price": r["price"], "why": r["price_check"], "counted_by": r["price_ok_by"], "counted_at": r["price_ok_at"]}


def to_check_for_mill(key):
    """The lines of one mill held apart as prices to check in SAP (an admin's counted ones marked so)."""
    st = store.get()
    if st.kind == "files":
        return []
    with st.tx() as c:
        rows = dp.held_lines(c)
    return [_held_view(r) for r in rows if mills.mill_key(VENDOR_NO.sub("", r["supplier"] or "").strip()) == key or r["mill_key"] == key]


def outliers_for_mill(key):
    """The ZLOI lines of one mill (mills.mill_key, as Right cost learned the names), newest first."""
    _, _, zl = bought_lines()
    return [_outlier(code, po, item, day, sup, qty, price) for code, po, item, day, typ, sup, qty, price in reversed(zl)
            if mills.mill_key(VENDOR_NO.sub("", sup).strip()) == key]


# ------------------------------------------------------------------ the order types (GP, 28 Nov 2026)
def classify(dtype, flag, cur, unit, price, qty, types):
    """Why a line counts in no rupees-per-metre figure, as read_po_file says it: (kind, words), or None when it counts (a
    bulk order, or ZLOI kept apart, in rupees, per metre or converted to metres, priced, with a quantity)."""
    if flag:
        return "Deleted or blocked in SAP", f"Deletion indicator {flag} in SAP"
    if dtype not in counted_types(types):
        cat = types.get(dtype, "Other")
        return "Not a bulk order", f"Order type {dtype or '(blank)'}: {cat if cat != 'Other' else 'not in the table of order types (Other)'}, not a bulk order"
    if (cur or "") != "INR":
        return "Not in rupees", f"Priced in {cur or '(no currency)'}: an import, kept apart from the rupee figures"
    if (unit or "") not in TO_METRES:
        return "Not per metre", f"Ordered per {unit or '(no unit)'}"
    if price is None or price <= 0:
        return "No price", "No net price"
    if qty is None or qty <= 0:
        return "No quantity", "No order quantity"
    return None


def order_types_page():
    """The table of order types on Purchase lines: each SAP type, its order type, where the mapping is from, and how many
    lines of the purchase history have it; and the types the history has that the table does not (Other)."""
    st = need_db()
    with st.tx() as c:
        rows = c.all("SELECT sap_type, category, basis, changed_by, changed_at FROM order_type ORDER BY sap_type")
        n = dict(c.all("SELECT coalesce(doc_type, ''), count(*) FROM purchase_line WHERE fabric_id IS NOT NULL GROUP BY coalesce(doc_type, '')"))
    held = {r[0] for r in rows}
    return {"categories": list(CATEGORIES), "types": [{"sap_type": t, "category": cat, "basis": b, "changed_by": by, "changed_at": at, "lines": n.get(t, 0)}
                                                       for t, cat, b, by, at in rows],
            "not_in_table": [{"sap_type": t, "lines": k} for t, k in sorted(n.items(), key=lambda x: -x[1]) if t not in held],
            "rule": "Only Bulk counts in prices, ranges and verdicts (domestic, per metre); a letter of intent is kept apart; every "
                    "other order type is stored and shown by its type, in no figure. A type not in the table is Other."}


def set_order_type(payload, who=""):
    """An admin or rates editor puts a SAP type in an order type ({sap_type, category}). The lines of that type are counted
    again on it at once (a type moved into Bulk counts from now on; one moved out of it, in no figure), and their fabrics'
    costing choices worked out again. An action of do:edit_rates."""
    st = need_db()
    p = payload or {}
    t = str(p.get("sap_type") or "").strip().upper()
    cat = str(p.get("category") or "").strip()
    if not re.fullmatch(r"[A-Z0-9]{1,8}", t):
        raise common.Refused(400, "Give the SAP purchasing document type as it is written (BO, BA, YB ...).")
    hit = next((x for x in CATEGORIES if x.lower() == cat.lower()), None)
    if hit is None:
        raise common.Refused(400, "The order type is one of " + ", ".join(CATEGORIES) + ".")
    with st.tx(write=KIND) as c:
        old = c.one("SELECT category FROM order_type WHERE sap_type = %s", (t,))
        if old:
            c.run("UPDATE order_type SET category = %s, basis = %s, changed_by = %s, changed_at = %s WHERE sap_type = %s",
                  (hit, "Set by a person", who or "", _now(), t))
        else:
            c.run("INSERT INTO order_type (sap_type, category, basis, changed_by, changed_at) VALUES (%s, %s, %s, %s, %s)", (t, hit, "Set by a person", who or "", _now()))
    moved = recount(t)
    return {"sap_type": t, "category": hit, "was": old[0] if old else "Other (not in the table)", "lines_now_counted": moved["counted"],
            "lines_now_apart": moved["apart"], "recorded_as": who or ""}


def recount(sap_type):
    """The lines of one SAP type counted again on the table of order types, from what is stored of each (its type,
    deletion indicator, currency, unit, price and quantity as its newest file gave them). A line removed by a newer file
    without figures of its own (or settled so) is left as it is."""
    st = store.get()
    types = order_types()
    with st.tx() as c:
        rows = c.all("SELECT id, doc_date, doc_type, deletion, currency, unit, qty_po, price_po, removed_upload_id, not_counted, state_upload_id, fabric_id "
                     "FROM purchase_line WHERE fabric_id IS NOT NULL AND doc_type = %s", (sap_type,))
    to_count, to_apart, touched, moved_apart = [], [], set(), 0
    for i, day, dtype, flag, cur, unit, qty, price, removed, kind, state_uid, fid in rows:
        if removed is not None and kind is None:
            continue                            # removed by a newer file (or settled): stays as it is
        why = classify(dtype, flag, cur, unit, price, qty, types)
        if why is None and removed is not None:
            f_ = TO_METRES[unit]
            to_count.append((float(qty) * f_, float(price) / f_, i))
            touched.add(fid)
        elif why is not None and (removed is None or kind != why[0]):
            to_apart.append((state_uid, f"order types: {why[1]}", why[0], i))
            if removed is None:                 # counted until now: it moves out of the figures
                touched.add(fid)
                moved_apart += 1
    for k in range(0, len(to_count), CHUNK):
        with _job_tx(st, KIND) as c:
            dp._many(c, "UPDATE purchase_line SET qty_m = %s, price = %s, removed_upload_id = NULL, removed_why = NULL, not_counted = NULL WHERE id = %s",
                     to_count[k:k + CHUNK])
    for k in range(0, len(to_apart), CHUNK):
        with _job_tx(st, KIND) as c:
            dp._many(c, "UPDATE purchase_line SET removed_upload_id = %s, removed_why = %s, not_counted = %s WHERE id = %s", to_apart[k:k + CHUNK])
    if touched:
        touched |= {x["fabric_id"] for x in check_prices(st, touched)}     # a line counted now may be a price slip (held apart)
        recost(st, stale(st, touched))
        kick_right_cost()
    # the lines that moved: into the figures, and out of them (a line already apart whose reason is reworded did not move)
    return {"counted": len(to_count), "apart": moved_apart}


def mill_in_history(key):
    """The name of the purchase history's mill with this key (mills.mill_key), or None."""
    st = store.get()
    if st.kind == "files" or not key:
        return None
    with st.tx() as c:
        for m_ in dp.mills(c).values():
            if m_["key"] == key or mills.mill_key(m_["name"]) == key:
                return m_["name"]
    return None


def imports_for_mill(key, limit=300):
    """A mill's import lines (GP, 28 Nov 2026): bulk orders priced in another currency, kept apart from every rupee figure,
    shown converted on their order month's exchange rate (blank, with why, where none is entered); the newest first."""
    st = store.get()
    if st.kind == "files":
        return []
    from rules import fx
    with st.tx() as c:
        rows = dp._dicts(c, "SELECT l.id, l.po_number, l.item, l.doc_date, l.doc_type, l.qty_m, l.price, l.qty_po, l.price_po, l.currency, l.unit, l.deletion, "
                            "l.not_counted, l.removed_why, l.supplier, l.fabric_id, f.code AS fabric_code, l.mill_id, m.name AS mill, m.key AS mill_key "
                            "FROM purchase_line l JOIN fabric f ON f.id = l.fabric_id JOIN mill m ON m.id = l.mill_id "
                            f"WHERE m.key = %s AND l.not_counted = 'Not in rupees' AND l.price_po > 0 ORDER BY l.doc_date DESC, l.po_number DESC LIMIT {int(limit)}", (key,))
        types = order_types(c)
    rates = fx.table()
    return [fab_groups.other_line(r, types, rates) for r in rows]
