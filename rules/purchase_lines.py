"""Purchase lines (GP's decision, 28 Nov 2026): every stored line of the purchase files in one list (under Purchase
history), with its SAP type and order type, mode of sourcing (Domestic: rupees; Import: any other currency), quantity and
unit, price in the PO's currency per its unit, the exchange rate of its month, its price and value in rupees, its Fab group
and its construction (from the Fab library); filtered on each, paged and filtered on the server (it stays quick with a
million lines), and downloaded to Excel as filtered. Read only; the table of order types is changed on the same page
(rules/purchases.py set_order_type, a rates editor's or an admin's action)."""
import datetime as dt
import io
import json
import os
import re
import tempfile

from rules import common, fab_groups, fx, purchases
import data_purchases as dp
import store

PAGE, MAX_PAGE = 100, 500
EXCEL_MAX = 1048575                 # rows an Excel sheet holds, below its headings
RETURN_SERIES = next(start for start, kind in purchases.SERIES if kind == "Return to supplier")          # "930"
FILTERS = ("order_type", "sourcing", "unit", "currency", "mill", "month", "group", "code", "po", "counts", "q", "match")


def _where(f, types):
    """The SQL of the filters asked for: (where, params). Every filter is on purchase_line's own columns, so the count and
    the page are read straight from the table."""
    from rules import table_tool
    sql, args = ["l.fabric_id IS NOT NULL", "l.doc_date IS NOT NULL"], []
    many = table_tool.values          # part F3-C: a filter may hold several values (the Filters panel's ticks): any of them
    ots = many(f.get("order_type"))
    if ots:
        if any(ot not in purchases.CATEGORIES for ot in ots):
            raise common.Refused(400, "The order type is one of " + ", ".join(purchases.CATEGORIES) + ".")
        held = sorted(types)
        mine = sorted(t for t, c in types.items() if c in ots)
        parts = []
        if "Other" in ots:
            parts.append("l.doc_type IS NULL OR l.doc_type NOT IN " + store._in(len(held)))
            args += held
        if mine:
            parts.append("l.doc_type IN " + store._in(len(mine)))
            args += mine
        if "Return" in ots:          # a return to the supplier is its series, 930 (GP, 1 Dec 2026), whatever SAP's type
            parts.append("l.po_number LIKE %s")
            args.append(RETURN_SERIES + "%")
        sql.append("(" + " OR ".join(parts) + ")" if parts else "1 = 0")
    src = many(f.get("sourcing"))
    if src:
        if any(v not in ("Domestic", "Import") for v in src):
            raise common.Refused(400, "Mode of sourcing is Domestic or Import.")
        if len(src) == 1:
            sql.append("l.currency = 'INR'" if src[0] == "Domestic" else "(l.currency IS NULL OR l.currency <> 'INR')")
    for k, col in (("unit", "l.unit"), ("currency", "l.currency")):
        vs = many(f.get(k))
        if vs:
            sql.append(f"{col} IN " + store._in(len(vs)))
            args += vs
    mills = many(f.get("mill"))
    if mills:
        sql.append("l.mill_id IN (SELECT id FROM mill WHERE key IN " + store._in(len(mills)) + " OR name IN " + store._in(len(mills)) + ")")
        args += mills + mills
    months = many(f.get("month"))
    if months:
        ranges = []
        for m in months:
            if not re.fullmatch(r"\d{4}-\d{2}", m):
                raise common.Refused(400, "Give the month as YYYY-MM.")
            d = dt.date.fromisoformat(m + "-01")
            nxt = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
            ranges.append("(l.doc_date >= %s AND l.doc_date < %s)")
            args += [d.isoformat(), nxt.isoformat()]
        sql.append("(" + " OR ".join(ranges) + ")")
    g = str(f.get("group") or "").strip()
    if g:
        sql.append("l.fabric_id IN (SELECT f.id FROM fabric f JOIN fab_group fg ON fg.id = f.fab_group_id WHERE lower(fg.code) = %s OR fg.merged_into IN "
                   "(SELECT id FROM fab_group WHERE lower(code) = %s))")
        g = (dp.stored_code(g) or g).lower()           # F0001 as shown, or the old Fab-0001: the stored code
        args += [g, g]
    code = str(f.get("code") or "").strip()
    if code:
        sql.append("l.fabric_id IN (SELECT id FROM fabric WHERE code = %s OR code = %s)")
        args += [code, code.upper()]
    # Dec 11 J11 (GP, 12 Dec 2026): one order's lines, exactly (Order group's row opens Order › Order on it); not the search,
    # which finds every order holding the words typed
    pos = [v.strip() for v in many(f.get("po")) if v.strip()]
    if pos:
        sql.append("l.po_number IN " + store._in(len(pos)))
        args += pos
    # part F3-C (GP, 7 Dec 2026): the search, as Right cost's: "like" finds the lines whose fabric code, mill or order
    # holds every word typed (a pasted list: any entry); "exact" the lines of the fabric codes typed, exactly, or (Dec 11,
    # 12 Dec 2026: Order group's search carried to Order) of the order numbers typed, exactly
    q = str(f.get("q") or "").strip()[:table_tool.Q_MAX]
    if q:
        ts = search_terms(q, f)[0]
        if table_tool.match_of(f) == "exact":
            sql.append("(l.fabric_id IN (SELECT id FROM fabric WHERE lower(code) IN " + store._in(len(ts)) + ") OR lower(l.po_number) IN " + store._in(len(ts)) + ")")
            args += ts + ts
        else:
            one = ("(lower(l.po_number) LIKE %s ESCAPE '\\' OR l.fabric_id IN (SELECT id FROM fabric WHERE lower(code) LIKE %s ESCAPE '\\') "
                   "OR l.mill_id IN (SELECT id FROM mill WHERE lower(name) LIKE %s ESCAPE '\\'))")
            pats = ["%" + t.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%" for t in ts]
            sql.append("(" + (" OR " if table_tool.is_list(q) else " AND ").join([one] * len(pats)) + ")")
            for pt in pats:
                args += [pt, pt, pt]
    # what counts is what Purchase files counts (data_purchases.counts "lines"): not removed, not a letter of intent (ZLOI),
    # not a price held to check in SAP (package D: the two pages said 23,778 and 15,677 for the same words)
    cnt = many(f.get("counts"))
    cnt = cnt[0] if len(cnt) == 1 else None          # both ticked: every line
    if cnt == "counts":
        sql.append(f"(l.removed_upload_id IS NULL AND {dp._NOT_OUTLIER})")
    elif cnt == "apart":
        sql.append(f"NOT (l.removed_upload_id IS NULL AND {dp._NOT_OUTLIER})")
    return " AND ".join(sql), args


# a search read at most this far (the cold review of F3-C, 7 Dec 2026): words typed (as the Fab library's search) and the
# entries of a pasted list; what is left out is said (search_terms' second value, the listing's "search_note")
MOST_WORDS, MOST_ENTRIES = 8, 200


def search_terms(q, f):
    """The search's terms, lower case, cut to MOST_WORDS words typed (a like search) or MOST_ENTRIES entries (a pasted list,
    or an exact search), and the words saying what was left out (None when nothing was)."""
    from rules import table_tool
    ts = [t.lower() for t in table_tool.terms(q)]
    listed = table_tool.is_list(q) or table_tool.match_of(f) == "exact"
    most = MOST_ENTRIES if listed else MOST_WORDS
    if len(ts) <= most:
        return ts, None
    return ts[:most], (f"Searched for the first {most} of the {len(ts)} entries pasted; the other {len(ts) - most} were left out." if listed
                       else f"Searched for the first {most} of the {len(ts)} words typed; the other {len(ts) - most} were left out.")


def _search_note(p):
    from rules import table_tool
    q = str(p.get("q") or "").strip()[:table_tool.Q_MAX]
    return search_terms(q, p)[1] if q else None


def exact_found(c, where, args):
    """Inside a transaction: what an exact search found lines by, the filters applied: their fabric codes and order numbers."""
    return [r[0] for r in c.all(f"SELECT DISTINCT f.code FROM purchase_line l JOIN fabric f ON f.id = l.fabric_id WHERE {where} "
                                f"UNION SELECT DISTINCT l.po_number FROM purchase_line l WHERE {where}", list(args) + list(args))]


def _exact_missing(p, found):
    """An exact search's entries that found no line, over the same entries the search read (search_terms: the first
    MOST_ENTRIES), so an entry past them is not named as found nothing (the cold review, 7 Dec 2026)."""
    from rules import table_tool
    cut = table_tool.terms(str(p.get("q") or "").strip()[:table_tool.Q_MAX])[:MOST_ENTRIES]
    return table_tool.exact_missing("\n".join(cut) + "\n", found)          # a list, one entry a line, so each entry stays whole


COLS = ("l.id, l.po_number, l.item, l.doc_date, l.doc_type, l.qty_po, l.unit, l.price_po, l.currency, l.qty_m, l.price, l.not_counted, "
        "l.removed_upload_id, l.removed_why, l.deletion, l.fabric_id, l.mill_id, "
        f"CASE WHEN {dp._OUTLIER} THEN 1 ELSE 0 END AS zloi, CASE WHEN {dp._HELD} THEN 1 ELSE 0 END AS held")


# part F3 (GP, 4 Dec 2026): the columns the table sorts on, on the server (a blank last either way); the columns worked out
# after the query (the order type, the rupees, whether it counts, the group) are not sortable
SORTS = {"date": "l.doc_date", "order": "l.po_number {d}, l.item", "code": "(SELECT f.code FROM fabric f WHERE f.id = l.fabric_id)",
         "mill": "(SELECT m.name FROM mill m WHERE m.id = l.mill_id)", "sap_type": "l.doc_type",
         "sourcing": "CASE WHEN l.currency IS NULL OR upper(l.currency) IN ('', 'INR') THEN 0 ELSE 1 END",
         "qty": "coalesce(l.qty_po, l.qty_m)", "unit": "l.unit", "price": "coalesce(l.price_po, l.price)", "currency": "l.currency"}


def _order(sort="", desc=True):
    """ORDER BY for a sort asked for: the column, then (as before) the newest order first."""
    if not sort:
        return "l.doc_date DESC, l.po_number DESC, l.item, l.id"
    if sort not in SORTS:
        raise common.Refused(400, f"Purchase lines cannot be sorted by {sort!r}.")
    d = "DESC" if desc else "ASC"
    expr = SORTS[sort]
    first = expr.format(d=d) + " NULLS LAST" if "{d}" in expr else f"{expr} {d} NULLS LAST"
    return first + ", l.doc_date DESC, l.po_number DESC, l.item, l.id"


def _rows(c, where, args, limit=None, offset=0, after=None, order=None):
    q = f"SELECT {COLS} FROM purchase_line l WHERE {where}"
    if after is not None:
        q += " AND l.id > %s ORDER BY l.id"
        args = list(args) + [after]
    else:
        q += " ORDER BY " + (order or _order())
    if limit:
        q += f" LIMIT {int(limit)} OFFSET {int(offset)}"
    cur = c.run(q, args).cur
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def _gather(c, rows):
    """Inside a transaction: the fabrics and mills these lines name."""
    fids = sorted({r["fabric_id"] for r in rows})
    fabs = {f["id"]: f for f in dp.fabrics(c, ids=fids).values()} if fids else {}
    return fabs, {i: m["name"] for i, m in dp.mills(c).items()}


def _shape(rows, fabs, mills, types, rates, groups):
    """Each line as the page shows it (outside a transaction: the Fab library is read for the construction)."""
    from rules import fab_library
    lib = fab_library.specs_for([f["code"] for f in fabs.values()]) or {}
    out = []
    for r in rows:
        f = fabs.get(r["fabric_id"]) or {}
        cur, price_po, qty_po, rate, why, rs, value = rupees(r, rates)
        g = groups.get(fab_groups.final(groups, f.get("fab_group_id"))) if f.get("fab_group_id") is not None else None
        spec = lib.get(f.get("code")) or f.get("spec")
        out.append({"po": r["po_number"], "item": r["item"], "date": r["doc_date"], "code": f.get("code"), "mill": mills.get(r["mill_id"]),
                    "sap_type": r["doc_type"] or "", "order_type": types.get(r["doc_type"] or "", "Other"),
                    "series": purchases.series_of(r["po_number"]), "sourcing": "Domestic" if cur in ("", "INR") else "Import",
                    "qty": None if qty_po is None else round(float(qty_po), 3), "unit": r["unit"] or "", "price": None if price_po is None else round(float(price_po), 4),
                    "currency": cur or "", "rate": None if cur in ("", "INR") else rate, "rate_why": None if rate is not None or cur in ("", "INR") else why,
                    "price_rs": rs, "value_rs": value,
                    "counts": r["removed_upload_id"] is None and not r["zloi"] and not r["held"],
                    "why": (r["not_counted"] or (r["removed_why"] or "").split(": ", 1)[-1]) if r["removed_upload_id"] is not None
                    else "letter of intent (ZLOI): kept apart" if r["zloi"] else "price held apart to check (far from the code's other prices)" if r["held"] else None,
                    "deletion": r["deletion"] or "", "group": g["code"] if g else None,
                    "construction": purchases_construction(spec)})
    return out


def rupees(r, rates):
    """A stored line's price and value in rupees, as Order › Order shows them (one rule: Order group adds these up):
    (currency, price in the PO's currency, quantity in its unit, exchange rate, why no rate, price Rs, value Rs). A line
    with no price, or no exchange rate for its month, has no rupees (None, with why)."""
    cur = (r["currency"] or "").upper()
    price_po = r["price_po"] if r["price_po"] is not None else (r["price"] if cur in ("", "INR") else None)
    qty_po = r["qty_po"] if r["qty_po"] is not None else r["qty_m"]
    rate, why = fx.rate_for(cur or "INR", r["doc_date"], rates) if price_po else (None, "no price on the line")
    rs = None if rate is None or price_po is None else round(float(price_po) * rate, 4)
    return cur, price_po, qty_po, rate, why, rs, None if rs is None or qty_po is None else round(rs * float(qty_po), 2)


def purchases_construction(spec):
    if not spec:
        return ""
    from rules import fab_library
    return fab_library._construction(fab_groups.short_spec(spec))


_facets = {"key": None, "val": None}


def facets():
    """What each filter can be set to, with how many lines (over the whole history; kept until it changes)."""
    st = store.get()
    key = (st.version(dp.KIND), st.version(fx.KIND))
    if _facets["key"] != key:
        with st.tx() as c:
            one = lambda col: [(v, n) for v, n in c.all(f"SELECT {col}, count(*) FROM purchase_line l WHERE l.fabric_id IS NOT NULL AND l.doc_date IS NOT NULL "
                                                         f"GROUP BY {col} ORDER BY 2 DESC")]
            types = purchases.order_types(c)
            by_type = one("coalesce(l.doc_type, '')")
            val = {"units": one("coalesce(l.unit, '')"), "currencies": one("coalesce(l.currency, '')"),
                   "months": sorted(one("substr(l.doc_date, 1, 7)"), reverse=True),
                   "mills": [(name, n) for name, n in c.all("SELECT m.name, count(*) FROM purchase_line l JOIN mill m ON m.id = l.mill_id "
                                                             "WHERE l.fabric_id IS NOT NULL GROUP BY m.name ORDER BY 2 DESC")],
                   "sap_types": by_type}
            cats = {}
            for t, n in by_type:
                cats[types.get(t, "Other")] = cats.get(types.get(t, "Other"), 0) + n
            val["order_types"] = [(k, cats.get(k, 0)) for k in purchases.CATEGORIES]
            val["total"] = sum(n for _, n in by_type)
        _facets.update(key=key, val=val)
    return _facets["val"]


def _sort(p):
    from rules import table_tool
    q = table_tool.query({k: p.get(k) for k in ("sort", "dir")}, sort="", dir="desc")
    if q["sort"] and q["sort"] not in SORTS:
        raise common.Refused(400, f"Purchase lines cannot be sorted by {q['sort']!r}.")
    return _order(q["sort"], q["dir"] == "desc")


def listing(params):
    """One page of the purchase lines, filtered; with the count of every line the filters keep and what each filter can be.
    A page is page and size (as before), or offset and limit (the table tool, part F3); sort and dir sort on the server."""
    from rules import table_tool
    st = fab_groups.need_db()
    p = dict(params or {})
    try:
        page = max(1, int(p.get("page") or 1))
        size = max(10, min(MAX_PAGE, int(p.get("size") or PAGE)))
        if p.get("offset") not in (None, "") or p.get("limit") not in (None, ""):
            size = max(1, min(MAX_PAGE, int(p.get("limit") or PAGE)))
            offset = max(0, int(p.get("offset") or 0))
            page = offset // size + 1
        else:
            offset = (page - 1) * size
    except (TypeError, ValueError):
        raise common.Refused(400, "page, size, offset and limit are whole numbers.")
    order = _sort(p)
    rates = fx.table()
    with st.tx() as c:
        types = purchases.order_types(c)
        where, args = _where(p, types)
        total = c.one(f"SELECT count(*) FROM purchase_line l WHERE {where}", args)[0]
        exact = table_tool.match_of(p) == "exact"
        # an exact search's codes that found lines (the filters applied), for its exact_missing
        found = exact_found(c, where, args) if exact and str(p.get("q") or "").strip() else []
        rows = _rows(c, where, args, limit=size, offset=offset, order=order)
        groups = dp.groups(c)
        fabs, mills = _gather(c, rows)
    shaped = _shape(rows, fabs, mills, types, rates, groups)
    return {"rows": shaped, "total": total, "page": page, "size": size, "offset": offset, "pages": max(1, -(-total // size)), "filters": {k: p.get(k) for k in FILTERS if p.get(k)},
            "facets": facets(), "excel_max": EXCEL_MAX, "search_note": _search_note(p),
            **({"exact_missing": _exact_missing(p, found)} if exact else {}),
            "note": "Only domestic bulk orders per metre count in prices, ranges and verdicts; letters of intent (ZLOI) are kept apart; imports are shown in rupees on "
                    "their month's exchange rate (blank, with why, where none is entered); lines per kg have their own per-kg figures."}


HEADS = [("po", "Purchasing Document"), ("item", "Item"), ("date", "Document Date"), ("code", "Fabric code"), ("mill", "Mill"), ("sap_type", "SAP type"),
         ("order_type", "Order type"), ("sourcing", "Mode of sourcing"), ("qty", "Quantity"), ("unit", "Unit"), ("price", "Price (PO currency, per unit)"),
         ("currency", "Currency"), ("rate", "Exchange rate (Rs per unit of currency)"), ("price_rs", "Price Rs (per unit)"), ("value_rs", "Value Rs"),
         ("counts", "Counts in the figures"), ("why", "Why not"), ("group", "Fab group"), ("construction", "Construction (Fab library)"), ("rate_why", "Rupees blank because")]


# the table's columns (part F3): their ids, as web/purchases.js names them; a download is these columns, chosen and ordered
def _line_cols():
    from rules import table_tool as tt
    Col = tt.Col
    return {c.id: c for c in [
        Col("date", "Date", lambda r: r["date"]), Col("order", "Order", lambda r: f"{r['po']}/{r['item']}"),
        Col("code", "Fabric code", lambda r: r["code"]), Col("mill", "Mill", lambda r: r["mill"]), Col("sap_type", "SAP type", lambda r: r["sap_type"]),
        Col("order_type", "Order type", lambda r: r["order_type"]), Col("sourcing", "Sourcing", lambda r: r["sourcing"]),
        Col("qty", "Quantity", lambda r: r["qty"]), Col("unit", "Unit", lambda r: r["unit"]), Col("price", "Price", lambda r: r["price"]),
        Col("currency", "Currency", lambda r: r["currency"]), Col("rate", "Rate", lambda r: r["rate"]), Col("price_rs", "Price Rs", lambda r: r["price_rs"]),
        Col("value_rs", "Value Rs", lambda r: r["value_rs"]), Col("counts", "Counts", lambda r: "yes" if r["counts"] else "no"),
        Col("why", "Why not", lambda r: r["why"]), Col("group", "Fab group", lambda r: r["group"]), Col("construction", "Construction", lambda r: r["construction"])]}


def download(params):
    """The lines the filters keep, as an Excel workbook (written as it is read, a few thousand lines at a time). Part F3:
    with `cols` (the columns shown, in their order), `fmt` (csv or xlsx) and `sort`/`dir`, the lines as the table shows
    them; without, the workbook as before (every column, oldest line first)."""
    from rules import table_tool as tt
    st = fab_groups.need_db()
    p = dict(params or {})
    shown = any(p.get(k) for k in ("cols", "fmt", "sort"))
    if shown:
        cols = tt.chosen(p, _line_cols())
        fmt, order = tt.fmt_of(p), _sort(p)
    with st.tx() as c:
        types = purchases.order_types(c)
        where, args = _where(p, types)
        total = c.one(f"SELECT count(*) FROM purchase_line l WHERE {where}", args)[0]
        groups = dp.groups(c)
        ids = [r[0] for r in c.all(f"SELECT l.id FROM purchase_line l WHERE {where} ORDER BY {order}", args)] if shown and total <= EXCEL_MAX else None
    if total > EXCEL_MAX:          # a CSV too: one download holds what one Excel sheet does (both written to a file row by row)
        raise common.Refused(413, f"{total:,} lines are more than one download holds ({EXCEL_MAX:,}, what an Excel sheet holds): filter by month or by order type first.")
    rates = fx.table()
    if shown:
        def every():
            for i in range(0, len(ids), 5000):
                part = ids[i:i + 5000]
                with st.tx() as c:
                    got = {r["id"]: r for r in _rows(c, "l.id IN " + store._in(len(part)), part)}
                    rows = [got[x] for x in part if x in got]
                    fabs, mills = _gather(c, rows) if rows else ({}, {})
                yield from _shape(rows, fabs, mills, types, rates, groups)
        return tt.file(every(), cols, fmt, "Purchase lines", most=EXCEL_MAX)
    import xlsxwriter
    fd, path = tempfile.mkstemp(suffix=".xlsx")
    os.close(fd)
    try:
        # a text is never taken for a formula or a link (part F3: a code or a mill's name starting with = stays text)
        wb = xlsxwriter.Workbook(path, {"constant_memory": True, "strings_to_formulas": False, "strings_to_urls": False})
        ws = wb.add_worksheet("Purchase lines")
        for j, (_, h) in enumerate(HEADS):
            ws.write(0, j, h)
        i, after = 1, 0
        while True:
            with st.tx() as c:
                rows = _rows(c, where, args, limit=5000, after=after)
                fabs, mills = _gather(c, rows) if rows else ({}, {})
            if not rows:
                break
            after = rows[-1]["id"]
            shaped = _shape(rows, fabs, mills, types, rates, groups)
            for r in shaped:
                for j, (k, _) in enumerate(HEADS):
                    v = r[k]
                    ws.write(i, j, ("yes" if v else "no") if k == "counts" else v)
                i += 1
        wb.close()
        with open(path, "rb") as f:
            data = f.read()
    finally:
        os.remove(path)
    return common.Download(data, "Purchase lines.xlsx")
