"""The purchase history: purchase-order files (the SAP export "Fabric Inward" with its Purchasing Document, Item,
Material, Plant ... columns) read in the
background, one line per order line however often a file is uploaded, every mill once with every way it is written, one
fabric per material code with its PLM specification and the costing choices pilot.py works out from it, and each fabric's
Fab group (rules/fab_groups.py). Kept in the database.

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

from rules import access, common, fab_groups, mills, rightcost
from rules import uploads as upload_log      # IA v3 part H: each file brought in gets its row on the Uploads page
import data_purchases as dp
import grouping
import masters
import store
from foundation import clock
import yarn_seed

with warnings.catch_warnings():         # pilot.py turns warnings off for its own run; not for the app
    import pilot

KIND, STATUS = dp.KIND, dp.STATUS
OUTLIER_TYPES = set(dp.OUTLIER_TYPES)
REQUIRED = ["Purchasing Document", "Item", "Document Date", "Material", "Order Quantity", "Order Unit", "Net Price",
            "Name of Supplier", "Purchasing Doc. Type", "Deletion Indicator", "Currency"]
BEAT = 15                   # seconds between a running job's signs of life
STALE = 90                  # seconds without one after which a job is taken to have stopped (a restart): it is read again
CHUNK = 1000                # order lines written per transaction, so pages are never held up for long
MAX_BYTES = 40 * 1024 * 1024    # a purchase-order file larger than this is refused (the 4-month export is about 4 MB)
MAX_LISTED = 50000          # rows left out listed one by one (the counts cover them all)
VENDOR_NO = mills.VENDOR_NO      # SAP's vendor number in front: the one rule (rules/mills.py, part P1)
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
# GP, 1 Dec 2026 (evening): only these purchase-order series are kept, by the start of the order number (Purchasing
# Document): 331 and M33 are BULK fabric, 321 and M70 SAMPLE fabric. The order type comes from the series, not SAP's
# document type. Every other series (530 UB/UBRF/YB, 570 ZB, 590 UB1: stock and internal transfers between plants; 371
# ZLOI letters of intent; 930 RK; 441 BF; 311 NB; 501, 511, 604, 800, 486 ...) is not wanted: its lines in an upload are
# skipped and counted on the upload's report, and the ones already held are deleted by an admin (purge_other_series).
# GP's correction (1 Dec 2026): 930 (SAP type RK) is kept too, as "Return to supplier": the mill could not make that
# construction to standard and the goods went back. Never in prices; shown on the supplier and Fab group pages as a
# quality flag (learning).
SERIES = (("331", "Bulk"), ("M33", "Bulk"), ("321", "Sample"), ("M70", "Sample"), ("930", "Return to supplier"))
SERIES_WORDS = "bulk 331 and M33, sample 321 and M70, return to supplier 930"
SAMPLE_WHY = "Sample order (series 321 or M70): kept and shown apart, never in prices"
RETURN_WHY = "Return to supplier (series 930): the mill could not make it to standard; kept as a quality flag, never in prices"


def series_of(po):
    """The series a purchase-order number belongs to: "Bulk" (331..., M33...), "Sample" (321..., M70...), or None (not kept)."""
    t = str(po or "").strip().upper()
    return next((kind for start, kind in SERIES if t.startswith(start)), None)


def series_key(po):
    """The start of an order number the reports count by: its first three characters (331, 530, M33 ...)."""
    return str(po or "").strip().upper()[:3] or "(blank)"


def order_types(c=None):
    """{SAP type: order type} from the table (a database), else the seed."""
    st = store.get()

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


IST = clock.IST.utcoffset(None)     # SAP's document dates are days in India; saved and upload times are UTC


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
    return clock.stamp()


def utc_of(local):
    """A time this server wrote (store._now: UTC, no zone) or one with its zone, as naive UTC text."""
    return _iso(clock.instant(local).astimezone(dt.timezone.utc).replace(tzinfo=None))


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
    shown = clock.when           # India time, as every time is shown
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
        self.series_skipped = {}                 # rows of a series not kept (GP, 1 Dec 2026), by the order number's start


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
            series = series_of(po)
            if series is None:              # GP, 1 Dec 2026: only bulk (331, M33) and sample (321, M70) orders are kept
                k_ = series_key(po)
                out.series_skipped[k_] = out.series_skipped.get(k_, 0) + 1
                skip("Not a kept series", f"Order {po}: series {k_}, not one kept ({SERIES_WORDS}); not stored")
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
            elif series == "Sample":
                why = ("Not a bulk order", SAMPLE_WHY)
            elif series == "Return to supplier":
                why = ("Not a bulk order", RETURN_WHY)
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
def plm_specs(codes=None):
    """{material code: its PLM specification, as received} for these codes, from the Fab library (rules/fab_library.py, GP's
    decision of 28 Nov 2026): every code it has, with the latest upload's specification. Before any list is uploaded there
    is none (part F1, 1 Dec 2026: the PLM extract that came with the code, data/plm_specs_for_po.csv, is retired), and a
    code not in the library is simply not in the answer. codes=None: every code the library holds."""
    from rules import fab_library
    if codes is None:
        return dict(CHECK_SPECS)
    want = {str(c) for c in codes}
    lib = fab_library.specs_for(want) or {}
    lib.update({c: CHECK_SPECS[c] for c in want if c in CHECK_SPECS})
    return lib


# the checks only (check_server.py): specifications laid over the Fab library's, so a check can give a made-up code one
# without uploading a list. Always empty in the app.
CHECK_SPECS = {}


def plm_key():
    """What the specifications rest on now: the library's latest upload read in full."""
    from rules import fab_library
    return fab_library.source()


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
    sel = rightcost._pilot_choices(row, patterns, list(yarn_seed.CONTENTS))
    if row.get("Blend"):            # a blend (blends.py, 3 Dec 2026): its composition and counts; Content is for cotton yarns
        sel.pop("Content", None)
        sel.update({k: row[k] for k in __import__("blends").BLEND_KEYS if row.get(k) not in (None, "")})
    sel.update({k: row[k] for k in pilot.LINE_KEYS if row.get(k)})       # the count reader's yarn lines (GP, 15 Dec 2026)
    return sel, []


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
    build lead's guard, 28 Nov 2026: GP's one-year file has one line at Rs 6,500.00 a metre where the same order was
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
        plain = mills.plain_name                      # SAP's vendor number off, once (the one rule, part P1)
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
                   # rows of a series not kept (GP, 1 Dec 2026: only 331/M33 bulk and 321/M70 sample), by the order number's start
                   "series_skipped": sorted(rd.series_skipped.items(), key=lambda x: (-x[1], x[0])),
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
    fill_plants(st, [uid])      # each line's receiving plant, for its freight lane (GP, 1 Dec 2026)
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
    try:
        with st.tx() as c:
            waiting = dp.waiting_uploads(c)
    except store.StoreUnavailable:
        return
    host, now = socket.gethostname(), clock.utc_naive()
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
    any costing choices left stale (refresh_choices); give the lines read before plants were kept their receiving plant."""
    _resume_quietly()
    refresh_choices()
    try:
        st = store.get()
        with st.tx() as c:
            ids = [i for (i,) in c.all("SELECT u.id FROM upload u WHERE u.plants_read IS NULL AND u.file IS NOT NULL AND u.status = 'done' ORDER BY 1")]
        if ids and fill_plants(st, ids):
            kick_right_cost()
    except Exception:           # the database not reachable yet: the next start tries again
        print("RightPrice: the purchase lines' plants could not be read from the files kept:\n" + traceback.format_exc(limit=6), file=sys.stderr, flush=True)
    later = threading.Timer(STALE + 10, _resume_quietly)
    later.daemon = True
    later.start()


# ------------------------------------------------------------------ the web requests' rules


def too_big(size, name):
    """What a file over the limit is told, on the screen at once (web/purchases.js tooBig says the same before sending it)."""
    mb = f"{size / 1048576:.1f}".removesuffix(".0")
    return (f"{name} is {mb} MB: larger than {MAX_BYTES // 1048576} MB, the most read at once. "
            "Split it in SAP by 6 months or by year, and upload each part.")


@upload_log.logs("Purchase file", linked=lambda out: ("purchase", out["id"]))      # read by its own job: the row follows it
def upload(filename, data, who=""):
    """A purchase-order file uploaded: kept as it came, and read in the background. Answers at once with its number.
    (Until 1 Dec 2026 the purchase file that came with the code went in first; part F1 retired it: the history holds
    GP's own uploads.)"""
    st = need_db()
    if not data:
        raise common.Refused(400, "The file is empty.")
    if len(data) > MAX_BYTES:
        raise common.Refused(413, too_big(len(data), os.path.basename(str(filename or "The file"))))
    if not str(filename or "").lower().endswith((".xlsx", ".xlsm")):
        raise common.Refused(400, "Upload the purchase-order export as an Excel workbook (.xlsx), as SAP gives it.")
    sha = hashlib.sha256(data).hexdigest()
    with st.tx(write=KIND) as c:            # a new upload on the Purchase files page: the history's version moves
        uid = dp.add_upload(c, "purchase_orders", os.path.basename(str(filename)), who, data, sha, _now())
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
    with st.tx() as c:
        ups, counts = dp.uploads(c), dp.counts(c)
    # uploads read before every row of a file was stored (GP, 28 Nov 2026): they hold only the lines that count
    before = sorted(u["id"] for u in ups if u["status"] == "done" and u.get("rows_stored") is None)
    from rules import brain
    p_ = fab_groups.default_period()        # the one 12-month window every page uses, ending today (the cold review of 2 Dec 2026)
    access.add_names(ups, "uploaded_by")          # who uploaded each file: by name, the address in its hover (GP, 13 Dec 2026)
    return {"uploads": ups, "counts": counts, "costing": brain.status(), "period": {"from": p_[0], "to": p_[1]},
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
    access.add_names(up["disagreements"], "settled_by")          # who settled each: by name (GP, 13 Dec 2026)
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
    by_mill = fab_groups.shoulds_by_mill({code: fab}, own).get(code) or []    # IA v3 F (answer 26): each mill's line on its card
    if should is not None and fab_groups.route_note(fab):                 # not reliable: no figure leaves the server (recheck 4)
        should, why = None, "Not reliable (data conflict): " + fab_groups.route_note(fab)
    s = fab_groups.short_spec(fab["spec"]) if fab["spec"] else {}
    from rules import fx
    rates_ = fx.table()
    others = [fab_groups.other_line(r, types_, rates_) for r in others_rows]
    out = {"code": code, "description": fab["description"], "lines": lines, "outliers": outliers, "to_check": to_check, "others": others[-300:][::-1], "others_count": len(others),
           **fab_groups.apart(others, p),
           "should": should, "should_why": why, "should_on": on, "should_by_mill": by_mill if should is not None else [],
           "route_note": fab_groups.route_note(fab) if fab.get("choices") else None,      # GP, 30 Nov 2026: a print pattern costed with printing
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
                                            "first", "last", "period", "purchases_all", "outside_period", "benchmark", "unreliable", "basis")}
        out["group"]["lines"] = grp["lines"]
        out["group"]["codes"] = len(grp["fabrics"])
        out["group"]["via"] = None if g0["id"] == gid else g0["code"]          # its own group was merged into this one
    from rules import app_settings, brain
    out["freight"] = dict(app_settings.freight(), per_m=brain.freight_for([code]))     # prices paid include freight, exclude GST (GP, 1 Dec 2026)
    # lines bought per kg are compared per kg (GP, 1 Dec 2026): the code's should-cost a kg plus the freight a kg
    pk = out.get("per_kg")
    if isinstance(pk, dict) and pk.get("lines"):
        try:
            _, held_codes, costs_ = brain.held()
            sh = (costs_.get((held_codes.get(code) or {}).get("basis")) or {}).get("shown") or {}
        except Exception:
            sh = {}
        if sh.get("per_kg"):
            fk = ((held_codes.get(code) or {}).get("extra") or {}).get("freight_kg")        # 0 is a rate; None: not set
            pk.update(should_kg=sh["per_kg"], should_kg_delivered=round(sh["per_kg"] + (fk or 0.0), 2),
                      should=(f"should-cost Rs {sh['per_kg']:,.2f} a kg" + (f", Rs {sh['per_kg'] + fk:,.2f} delivered with freight of Rs {fk:,.2f} a kg"
                                                                          if fk is not None else "; freight not set: the difference includes freight")))
    return out


def status():
    """Whether the purchase history is available here, and what it holds (for the pages to say so plainly)."""
    st = store.get()
    with st.tx() as c:
        return {"available": True, "counts": dp.counts(c)}


# ------------------------------------------------------------------ the brain (part F1): every purchase costed, rules/brain.py
def kick_right_cost():
    """An upload read (or its disagreements settled, a held price counted, a Fab library read): the brain costs what moved,
    in the background, without waiting for a page to ask (rules/brain.py)."""
    from rules import brain
    brain.ensure("purchases")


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


def _held_view(r):
    return {"id": r["id"], "code": r["fabric_code"], "po": r["po_number"], "item": r["item"], "date": r["doc_date"], "type": r["doc_type"],
            "mill": r["mill"], "metres": r["qty_m"], "price": r["price"], "why": r["price_check"], "counted_by": r["price_ok_by"], "counted_at": r["price_ok_at"]}


def to_check_for_mill(key):
    """The lines of one mill held apart as prices to check in SAP (an admin's counted ones marked so)."""
    st = store.get()
    with st.tx() as c:
        rows = dp.held_lines(c)
    return [_held_view(r) for r in rows if mills.mill_key(r["supplier"]) == key or r["mill_key"] == key]


def outliers_for_mill(key):
    """The ZLOI lines of one mill (mills.mill_key, as Right cost learned the names), newest first."""
    st = store.get()
    with st.tx() as c:
        zl = dp.outlier_lines(c)
    return [_outlier(code, po, item, day, sup, qty, price) for code, po, item, day, typ, sup, qty, price in reversed(zl)
            if mills.mill_key(sup) == key]


def _outlier(code, po, item, day, sup, qty, price):
    return {"code": code, "date": day, "po": po, "item": item, "mill": mills.plain_name(sup).title(), "metres": round(qty, 2), "price": round(price, 2)}


# ------------------------------------------------------------------ the order types (GP, 28 Nov 2026)
def classify(dtype, flag, cur, unit, price, qty, types, po=None):
    """Why a line counts in no rupees-per-metre figure, as read_po_file says it: (kind, words), or None when it counts (a
    bulk order in rupees, per metre or converted to metres, priced, with a quantity). po: its order number, whose series
    decides bulk or sample (GP, 1 Dec 2026); a line of another series (held from before) goes by its SAP type as before."""
    if flag:
        return "Deleted or blocked in SAP", f"Deletion indicator {flag} in SAP"
    series = series_of(po) if po is not None else None
    if series == "Sample":
        return "Not a bulk order", SAMPLE_WHY
    if series == "Return to supplier":
        return "Not a bulk order", RETURN_WHY
    if series is None and dtype not in counted_types(types):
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
        from foundation import audit        # part F0: the record of admin changes, kept with the change
        audit.record("order_type", t, "order type set", {"category": old[0]} if old else None, {"category": hit}, who=who, c=c)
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
        rows = c.all("SELECT id, doc_date, doc_type, deletion, currency, unit, qty_po, price_po, removed_upload_id, not_counted, state_upload_id, fabric_id, po_number "
                     "FROM purchase_line WHERE fabric_id IS NOT NULL AND doc_type = %s", (sap_type,))
    to_count, to_apart, touched, moved_apart = [], [], set(), 0
    for i, day, dtype, flag, cur, unit, qty, price, removed, kind, state_uid, fid, po in rows:
        if removed is not None and kind is None:
            continue                            # removed by a newer file (or settled): stays as it is
        why = classify(dtype, flag, cur, unit, price, qty, types, po)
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
    if not key:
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
    from rules import fx
    with st.tx() as c:
        rows = dp._dicts(c, "SELECT l.id, l.po_number, l.item, l.doc_date, l.doc_type, l.qty_m, l.price, l.qty_po, l.price_po, l.currency, l.unit, l.deletion, "
                            "l.not_counted, l.removed_why, l.supplier, l.fabric_id, f.code AS fabric_code, l.mill_id, m.name AS mill, m.key AS mill_key "
                            "FROM purchase_line l JOIN fabric f ON f.id = l.fabric_id JOIN mill m ON m.id = l.mill_id "
                            f"WHERE m.key = %s AND l.not_counted = 'Not in rupees' AND l.price_po > 0 ORDER BY l.doc_date DESC, l.po_number DESC LIMIT {int(limit)}", (key,))
        types = order_types(c)
    rates = fx.table()
    return [fab_groups.other_line(r, types, rates) for r in rows]


# ------------------------------------------------------------------ the series not kept, deleted for good (GP, 1 Dec 2026, evening)
PURGE_CONFIRM = "DELETE"


def _plan_hash(plan):
    """The dry run's fingerprint: the delete must name it, so what is deleted is what the person saw (two steps)."""
    import hashlib
    return hashlib.sha256(json.dumps([plan["by_series"], plan["lines"], plan["last_line_id"], [m_["id"] for m_ in plan["mills"]]],
                                     default=str).encode()).hexdigest()[:16]


def purge_plan():
    """The dry run of purge_other_series: what it would delete, per series (the order number's start) and per table, the
    backups already taken, and the plan's fingerprint that the delete must name. Changes nothing."""
    st = need_db()
    with st.tx() as c:
        plan, kept = dp.other_series_counts(c), dp.backups(c)
    h = _plan_hash(plan)
    plan["mills"] = [m_["name"] for m_ in plan["mills"]]
    plan.pop("last_line_id", None)
    return dict(plan, dry_run=True, plan=h, kept_series=SERIES_WORDS, backups=kept,
                note=(f"Only the bulk (331, M33), sample (321, M70) and return-to-supplier (930) series are kept (GP, 1 Dec 2026). Deleting writes these "
                      f"{common.inr(plan['lines'])} lines, every column, and the {len(plan['mills'])} mills left with no line (with their spellings) into a "
                      f"backup first (a .zip of CSV files kept in the database, to download), then deletes them for good. Fabric codes, Fab groups and "
                      f"their history stay. To delete, send plan: \"{h}\" and confirm: \"{PURGE_CONFIRM}\"."))


def purge_other_series(payload=None, who=""):
    """Delete for good every purchase line of a series not kept (GP's explicit instruction, 1 Dec 2026), and the mills left
    with no line, after writing every deleted row (all its columns) into a backup kept in the database, in the same
    transaction (purge_backup_file downloads it). Two steps: without {"confirm": "DELETE", "plan": <the dry run's plan>}
    it is the dry run; a plan that no longer matches (the lines changed since) is refused. An admin action
    (do:purge_purchases, with user roles on; the assistant's admin token); never run at start."""
    import csv
    import zipfile
    p = payload or {}
    if str(p.get("confirm") or "").strip() != PURGE_CONFIRM:
        return purge_plan()
    st = need_db()
    name = f"RightPrice purchase lines deleted {clock.now_india():%Y-%m-%d %H%M}.zip"
    with st.tx() as c:
        plan = dp.other_series_counts(c)
    if str(p.get("plan") or "").strip() != _plan_hash(plan):
        raise common.Refused(409, "Run the dry run first and send its plan with the word DELETE: the lines to delete are not the ones "
                                  "the dry run showed (or no plan was given). Nothing was deleted.")
    if not plan["lines"]:
        return dict(purge_plan(), dry_run=False, deleted={}, backup=None, note="No line of another series is held: nothing to delete.")
    with st.tx(write=KIND) as c:            # one transaction: the plan checked again, the backup kept and the rows deleted, or none of it
        plan = dp.other_series_counts(c)
        if str(p.get("plan") or "").strip() != _plan_hash(plan):
            raise common.Refused(409, "The lines to delete changed since the dry run: run it again. Nothing was deleted.")
        buf, counts, open_ = io.BytesIO(), {}, {}
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            def write_rows(table, cols, rows):
                """A batch of rows into its table's CSV (one table's file finished before the next is opened)."""
                if open_.get("table") != table:
                    if open_:
                        open_["text"].close()
                    text = io.TextIOWrapper(zf.open(f"{table}.csv", "w", force_zip64=True), encoding="utf-8", newline="")
                    open_.update(table=table, text=text, csv=csv.writer(text))
                    open_["csv"].writerow(cols)
                open_["csv"].writerows(["" if v is None else v for v in r] for r in rows)
                counts[table] = counts.get(table, 0) + len(rows)
            gone = dp.other_series_rows(c, write_rows)
            if open_:
                open_["text"].close()
            zf.writestr("README.txt", "Every row RightPrice deleted for good (GP's decision of 1 Dec 2026: only the bulk, sample and "
                                      "return-to-supplier series are kept), each with every column as it was stored.\n" +
                        "".join(f"{t}.csv: {n} rows\n" for t, n in counts.items()))
        summary = {"by_series": plan["by_series"], "lines": plan["lines"], "mills": [m_["name"] for m_ in plan["mills"]], "rows": counts}
        bid = dp.add_backup(c, _now(), who, name, counts.get("purchase_line", 0), summary, buf.getvalue())
        del buf
        deleted = dp.delete_other_series(c, gone)
        c.run("UPDATE purge_backup SET summary = %s WHERE id = %s", (json.dumps(dict(summary, deleted=deleted), default=str), bid))
        from foundation import audit        # part F0: the record of admin changes, kept with the deletion
        audit.record("purchase_purge", bid, "purchase lines deleted for good", {"by_series": plan["by_series"], "lines": plan["lines"]},
                     {"deleted": deleted, "backup": name}, who=who, c=c)
    kick_right_cost()
    return {"dry_run": False, "deleted": deleted, "by_series": plan["by_series"], "backup": {"id": bid, "filename": name, "rows": counts.get("purchase_line", 0),
            "tables": counts, "download": f"/api/purchases/purge/backup/{bid}"}, "recorded_as": who or ""}


def purge_backup_file(backup_id):
    """The backup of a deletion, as it was written (a .zip of CSV files; the first ones, before 2 Dec 2026, Excel)."""
    st = need_db()
    with st.tx() as c:
        got = dp.backup_file(c, int(backup_id))
    if got is None:
        raise common.Refused(404, "No such backup.")
    return common.Download(got[1], got[0], "application/zip" if got[0].endswith(".zip") else common.XLSX)


# ------------------------------------------------------------------ purchase codes the Fab library lacks (GP, 1 Dec 2026)
def plm_missing():
    """Every fabric code bought (bulk) or sampled (the series kept) that cannot be costed for want of its construction: not
    in the Fab library, or there without a field the costing needs (which ones), or not a woven fabric; with the other
    codes that are not costed and why. GP updates the Fab library from it."""
    from rules import fab_library
    st = need_db()
    with st.tx() as c:
        rows = dp._dicts(c, "SELECT f.code, f.description, f.not_grouped, f.choices IS NOT NULL AS costed, f.problems, "
                            "sum(CASE WHEN " + " OR ".join(f"upper(l.po_number) LIKE '{p}%%'" for p in dp.BULK_SERIES) + " THEN 1 ELSE 0 END) AS bulk_lines, "
                            "sum(CASE WHEN " + " OR ".join(f"upper(l.po_number) LIKE '{p}%%'" for p in dp.SAMPLE_SERIES) + " THEN 1 ELSE 0 END) AS sample_lines, "
                            "max(l.doc_date) AS last, max(m.name) AS mill FROM fabric f JOIN purchase_line l ON l.fabric_id = f.id "
                            "LEFT JOIN mill m ON m.id = l.mill_id WHERE l.deletion IS NULL AND " + dp._KEPT_SERIES + " GROUP BY f.code, f.description, f.not_grouped, f.choices, f.problems")
    held = fab_library.specs_for({r["code"] for r in rows}) or {}
    out = []
    for r in rows:
        why = r["not_grouped"] or ""
        problems = json.loads(r["problems"] or "[]")
        if r["code"] not in held:
            what, fields = "Not in the Fab library", ""
        elif why.startswith("PLM specification incomplete"):
            what, fields = "In the Fab library, construction incomplete", why.split(": ", 1)[-1].replace(" missing", "")
        elif why:
            what, fields = "In the Fab library: " + why, ""
        elif not r["costed"]:
            what, fields = "In the Fab library, complete, but not costed", ""
        else:
            continue
        out.append({"Fabric code": r["code"], "Bought as": "Bulk" if r["bulk_lines"] else "Sample", "Bulk lines": r["bulk_lines"],
                    "Sample lines": r["sample_lines"], "Last ordered": r["last"], "Mill": r["mill"], "Description": r["description"],
                    "Fab library": what, "Missing construction fields": fields, "Why not costed": "; ".join(problems) or why})
    out.sort(key=lambda x: (x["Fab library"] != "Not in the Fab library", -x["Bulk lines"], x["Fabric code"]))
    return out


def plm_missing_download():
    rows = plm_missing()
    cols = ["Fabric code", "Bought as", "Bulk lines", "Sample lines", "Last ordered", "Mill", "Description", "Fab library",
            "Missing construction fields", "Why not costed"]
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        pd.DataFrame(rows, columns=cols).to_excel(xw, sheet_name="Codes to complete", index=False)
        pd.DataFrame([{"What": k, "Codes": sum(1 for r in rows if r["Fab library"] == k)} for k in sorted({r["Fab library"] for r in rows})],
                     columns=["What", "Codes"]).to_excel(xw, sheet_name="Summary", index=False)
    return common.Download(buf.getvalue(), "Purchase codes to complete in the Fab library.xlsx")



# ------------------------------------------------------------------ the receiving plant of each line (GP, 1 Dec 2026: freight lanes)
def plants_of(data):
    """{(order number, item): its receiving plant (SAP's Plant)} of a purchase-order file."""
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    out = {}
    try:
        rows = wb.worksheets[0].iter_rows(values_only=True)
        header = [("" if h is None else str(h).strip()) for h in (next(rows, None) or ())]
        if "Plant" not in header:
            return out
        ip, ipo, iit = header.index("Plant"), header.index("Purchasing Document"), header.index("Item")
        for v in rows:
            if v is None or max(ip, ipo, iit) >= len(v):
                continue
            po, item, plant = _text_id(v[ipo]), _text_id(v[iit]), v[ip]
            if po and item and not _blank(plant):
                out[(po, item)] = str(plant).strip()
    finally:
        wb.close()
    return out


def fill_plants(st, upload_ids):
    """Each line's receiving plant from the files of these uploads (oldest first: a newer file's word last). Changes no figure
    but the freight lanes: the lines are written without moving the history's version, which moves once at the end (the
    brain costs the lanes found once). Each upload is marked read (plants_read), blanks or not, and never read again at start."""
    wrote = False
    for uid in sorted(set(upload_ids)):
        with st.tx() as c:
            got = c.one("SELECT file FROM upload WHERE id = %s", (uid,))
        found = sorted(plants_of(bytes(got[0])).items()) if got and got[0] is not None else []
        for i in range(0, len(found), CHUNK):
            with _job_tx(st, STATUS) as c:
                dp._many(c, "UPDATE purchase_line SET plant = %s WHERE po_number = %s AND item = %s", [(p_, po, it) for (po, it), p_ in found[i:i + CHUNK]])
        with _job_tx(st, STATUS) as c:
            c.run("UPDATE upload SET plants_read = %s WHERE id = %s", (_now(), uid))
        wrote = wrote or bool(found)
    if wrote:
        with st.tx(write=KIND):         # the history's version moves once: the brain costs the freight of the lanes found
            pass
    return wrote


# ------------------------------------------------------------------ samples against bulk (GP, 1 Dec 2026): learning, never prices
SAMPLE_TOKEN = 5.0      # Rs a metre: a sample priced under this is a free sample (a token price), no price
SAMPLE_FAR = 3.0        # a sample over three times, or under a third of, the group's bulk median is an outlier, shown apart
SAMPLE_NOTE = ("Samples are never in a price, a range or a verdict: shown beside the bulk purchases to learn from. They are charged "
               "at sampling rates (most at Rs 400, 450 or 500 a metre on 1 to 50 metres), so they are compared in rupees a metre only; "
               "a free sample and one far off the bulk are left out of the medians.")


def samples_vs_bulk(group="", mill=""):
    """Sample orders (321, M70) against the bulk purchases (331, M33) and should-cost, over time, for one Fab group (and,
    with mill, one mill): every line's date, mill, price and kind, each mill's medians, and the group's should-cost (the
    median of its codes' costings). With no group: the groups that have both samples and bulk purchases, the most sampled
    first. Samples are never in a price, a range or a verdict."""
    import statistics
    st = need_db()
    s_like = " OR ".join(f"upper(l.po_number) LIKE '{p}%%'" for p in dp.SAMPLE_SERIES)
    b_like = " OR ".join(f"upper(l.po_number) LIKE '{p}%%'" for p in dp.BULK_SERIES)
    with st.tx() as c:
        groups = dp.groups(c)
        rows = dp._dicts(c, "SELECT f.code, f.fab_group_id, l.po_number, l.doc_date, l.qty_m, l.price, l.price_po, l.unit, l.currency, m.name AS mill, m.key AS mill_key, "
                            f"CASE WHEN {s_like} THEN 'sample' ELSE 'bulk' END AS kind FROM purchase_line l JOIN fabric f ON f.id = l.fabric_id "
                            f"LEFT JOIN mill m ON m.id = l.mill_id WHERE f.fab_group_id IS NOT NULL AND l.doc_date IS NOT NULL AND "
                            f"((({s_like}) AND l.deletion IS NULL) OR (({b_like}) AND l.removed_upload_id IS NULL AND {dp._NOT_OUTLIER}))")      # a line deleted in SAP never counts
    for r in rows:
        r["group"] = groups[fab_groups.final(groups, r["fab_group_id"])]["code"]
        if r["kind"] == "sample" and r["price"] is None and r["price_po"] is not None and (r["currency"] or "INR") == "INR" and r["unit"] in TO_METRES:
            r["price"] = float(r["price_po"]) / TO_METRES[r["unit"]]           # a sample line's rupees a metre
    # like for like (the cold review of 2 Dec 2026): rupees a metre only (a sample in dollars or by the kilo is left out); a
    # token price (under Rs 5 a metre: a free sample) is no price; a sample far off the bulk (under a third, or over three
    # times, the group's bulk median, or the samples' own where no bulk) is shown apart as an outlier, never in a median
    all_samples = {}
    for r in rows:              # every sample line, before the like-for-like cut (the dropdown says both: recheck 2)
        if r["kind"] == "sample":
            all_samples[r["group"]] = all_samples.get(r["group"], 0) + 1
    rows = [r for r in rows if r["price"] and (r["kind"] == "bulk" or float(r["price"]) >= SAMPLE_TOKEN)]
    med = lambda xs: round(statistics.median(xs), 2) if xs else None
    bulk_med = {}
    for r in rows:
        bulk_med.setdefault((r["group"], r["kind"]), []).append(float(r["price"]))
    def ref(g):
        return med(bulk_med.get((g, "bulk"))) or med(bulk_med.get((g, "sample")))
    for r in rows:
        rf = ref(r["group"]) if r["kind"] == "sample" else None
        r["outlier"] = bool(rf) and not (rf / SAMPLE_FAR <= float(r["price"]) <= rf * SAMPLE_FAR)
    key_ = mills.mill_key(mill) if str(mill or "").strip() else ""
    is_mill = lambda r: not key_ or r["mill_key"] in (key_, mill)

    def stats(rs):
        s_ = [float(r["price"]) for r in rs if r["kind"] == "sample" and not r["outlier"]]
        b_ = [float(r["price"]) for r in rs if r["kind"] == "bulk"]
        return {"samples": len(s_), "bulk": len(b_), "outliers": sum(1 for r in rs if r["outlier"]), "sample_median": med(s_), "bulk_median": med(b_),
                "sample_vs_bulk": round((med(s_) / med(b_) - 1) * 100, 1) if s_ and b_ else None}
    if not str(group or "").strip():
        by = {}
        for r in rows:
            if is_mill(r):
                by.setdefault(r["group"], []).append(r)
        names = {g["code"]: g["name"] for g in groups.values()}
        out = [dict(stats(rs), code=k, name=names.get(k), sample_lines=all_samples.get(k, 0)) for k, rs in by.items()]
        out = [x for x in out if x["samples"] and x["bulk"]]
        if key_:            # a mill across its groups (the cold review of 2 Dec 2026), with its headline over them all
            name_ = next((r["mill"] for r in rows if is_mill(r)), mill)
            al_ = stats([r for rs in by.values() for r in rs])
            return dict(al_, mill=name_, mill_key=key_, unit="Rs/m", groups=sorted(out, key=lambda x: (-x["samples"], x["code"])), note=SAMPLE_NOTE)
        met_ = {}
        for r in rows:              # the mills that sampled, the biggest by bulk metres first (the By mill view opens on it)
            if r["kind"] == "bulk":
                met_[r["mill_key"]] = met_.get(r["mill_key"], 0.0) + float(r["qty_m"] or 0)
        sampled = {(r["mill_key"], r["mill"]) for r in rows if r["kind"] == "sample"}
        return {"groups": sorted(out, key=lambda x: (-x["samples"], -x["bulk"], x["code"])), "unit": "Rs/m", "note": SAMPLE_NOTE,
                "mills": sorted(sampled, key=lambda x: (-met_.get(x[0], 0.0), x[1] or ""))}
    code = fab_groups.norm(group)
    mine = [r for r in rows if r["group"] == code and is_mill(r)]
    if not mine and code not in {g["code"] for g in groups.values()}:
        raise common.Refused(404, f"There is no Fab group {group}.")
    gs_ = fab_groups.group_should_detail(code)          # the group page's own figure: one source (the cold review of 2 Dec 2026)
    group_should = gs_["median"]
    by_mill = {}
    for r in mine:
        by_mill.setdefault(r["mill_key"], {"key": r["mill_key"], "name": r["mill"], "rows": []})["rows"].append(r)
    mills_ = [dict(stats(x["rows"]), key=x["key"], name=x["name"]) for x in by_mill.values()]
    al = stats(mine)
    return {"group": code, "name": next((g["name"] for g in groups.values() if g["code"] == code), None), "mill": mill or None, "unit": "Rs/m",
            "points": [{"date": r["doc_date"], "price": round(r["price"], 2), "kind": r["kind"], "mill": r["mill"], "code": r["code"], "outlier": r["outlier"],
                        "metres": round(float(r["qty_m"] or 0), 2), "po": r["po_number"]} for r in sorted(mine, key=lambda r: (r["doc_date"], r["po_number"]))],
            "should": group_should, "unreliable": gs_["unreliable"], "sample_median": al["sample_median"], "bulk_median": al["bulk_median"], "sample_vs_bulk": al["sample_vs_bulk"],
            "outliers": al["outliers"], "sample_lines": all_samples.get(code, 0) if not mill else None,
            "not_compared": (all_samples.get(code, 0) - al["samples"] - al["outliers"]) if not mill else None, "mills": sorted(mills_, key=lambda x: (-x["samples"], x["name"] or "")), "note": SAMPLE_NOTE}
