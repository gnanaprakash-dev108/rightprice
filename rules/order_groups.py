"""Purchases › Order › Order group (GP's Dec 11 job, part J9-J12, 12 Dec 2026): one row per purchase order number, its lines
added up, over the lines Order › Order's view and filters keep (rules/purchase_lines.py _where: the same filters, the same
search). Each order: its number in full, its earliest line's date, the mill of most metres ("+N" when other mills have lines
on it), how many lines, its fabric codes, its metres (the lines in metres; a line in kg or pieces is left out and counted),
its value in rupees (each line's Value Rs as Order › Order shows it: purchase_lines.rupees, one rule; a line with no rupee
value, no price or no exchange rate for its month, is left out and counted) and the average Rs/m (value over the metres of
its metre lines that have a value). Sorted on the server by Order, Date, Mill, Lines and Metres (Value Rs and Avg Rs/m are
worked out after the query, as Purchase lines' rupee columns); 100 orders at a time; downloaded as shown. Read only."""
from rules import common, fab_groups, fx, purchase_lines, purchases
import store

PAGE, MAX_PAGE = 100, 500
EXCEL_MAX = purchase_lines.EXCEL_MAX
# a line in metres: its quantity was read in metres (a yard or a centimetre converted, rules/purchases.py TO_METRES); a line
# per kg keeps its kilograms in qty_m (its own per-kg figures), a line in pieces none
METRE_UNITS = tuple(purchases.TO_METRES)
_METRE = "(l.qty_m IS NOT NULL AND upper(coalesce(nullif(l.unit, ''), 'M')) IN " + store._in(len(METRE_UNITS)) + ")"

# an order's number as the rows are grouped and counted (one rule for _groups, the count and _details): the lines with no
# order number are one row of their own, its number blank (review fix: the count and the rows disagreed on them)
_PO = "coalesce(l.po_number, '')"
_COUNT = f"SELECT count(DISTINCT {_PO}) FROM purchase_line l WHERE "

# the columns sorted on the server (a blank last either way), then the newest order first
SORTS = {"order": "g.po", "date": "g.d", "mill": "mm.name", "lines": "g.n", "metres": "g.metres"}


def _order(sort="", desc=True):
    if not sort:
        return "g.d DESC NULLS LAST, g.po DESC"
    if sort not in SORTS:
        raise common.Refused(400, f"Order groups cannot be sorted by {sort!r}.")
    return f"{SORTS[sort]} {'DESC' if desc else 'ASC'} NULLS LAST, g.d DESC NULLS LAST, g.po DESC"


def _sort(p):
    from rules import table_tool
    q = table_tool.query({k: p.get(k) for k in ("sort", "dir")}, sort="", dir="desc")
    return _order(q["sort"], q["dir"] == "desc")


def _groups(c, where, args, order, limit=None, offset=0):
    """The orders the filters keep, one row each, sorted: [{po, date, lines, metres, mills, mill}]."""
    q = (f"WITH k AS (SELECT {_PO} AS po, l.mill_id, l.doc_date, CASE WHEN {_METRE} THEN l.qty_m END AS m "
         f"FROM purchase_line l WHERE {where}), "
         "pm AS (SELECT po, mill_id, sum(m) AS m, count(*) AS n FROM k GROUP BY po, mill_id), "
         "top AS (SELECT DISTINCT ON (po) po, mill_id FROM pm ORDER BY po, m DESC NULLS LAST, n DESC, mill_id), "
         "g AS (SELECT po, min(doc_date) AS d, count(*) AS n, sum(m) AS metres, count(DISTINCT mill_id) AS mills FROM k GROUP BY po) "
         "SELECT g.po, g.d, g.n, g.metres, g.mills, mm.name FROM g JOIN top t ON t.po = g.po LEFT JOIN mill mm ON mm.id = t.mill_id "
         f"ORDER BY {order}")
    if limit:
        q += f" LIMIT {int(limit)} OFFSET {int(offset)}"
    return [{"po": po, "date": d, "lines": int(n), "metres": None if m is None else float(m), "mills": int(k), "mill": name}
            for po, d, n, m, k, name in c.all(q, list(METRE_UNITS) + list(args))]


def _details(c, where, args, groups):
    """Inside a transaction: each order's lines (those the filters keep), as the figures need them: {po: [line]}."""
    pos = [g["po"] for g in groups]
    if not pos:
        return {}
    out = {}
    for i in range(0, len(pos), 2000):
        part = pos[i:i + 2000]
        named = [x for x in part if x]          # the blank order's lines by their blank number, never IN (NULL)
        which = " OR ".join(([f"l.po_number IN {store._in(len(named))}"] if named else []) + ([f"{_PO} = ''"] if len(named) < len(part) else []))
        rows = c.all(f"SELECT {_PO}, l.item, l.doc_date, l.qty_po, l.qty_m, l.price_po, l.price, l.currency, l.unit, "
                     f"(SELECT f.code FROM fabric f WHERE f.id = l.fabric_id), CASE WHEN {_METRE} THEN 1 ELSE 0 END "
                     f"FROM purchase_line l WHERE {where} AND ({which}) ORDER BY l.po_number, l.item, l.id",
                     list(METRE_UNITS) + list(args) + named)
        for po, item, d, qty_po, qty_m, price_po, price, cur, unit, code, metre in rows:
            out.setdefault(po, []).append({"item": item, "doc_date": d, "qty_po": qty_po, "qty_m": qty_m, "price_po": price_po,
                                           "price": price, "currency": cur, "unit": unit, "code": code, "metre": bool(metre)})
    return out


def _shape(g, lines, rates):
    """One order as the page shows it."""
    codes = list(dict.fromkeys(x["code"] for x in lines if x["code"]))
    value = vm = mm = 0.0
    no_rate = no_price = no_metres = no_qty = no_value = 0
    for x in lines:
        if not x["metre"]:
            no_metres += 1
            if x["qty_m"] is None and (x["unit"] or "M").upper() in METRE_UNITS:
                no_qty += 1          # in metres, but no quantity on the line
        _, price_po, _, rate, _, _, v = purchase_lines.rupees(x, rates)
        if v is None:
            no_value += 1
            if not price_po:
                no_price += 1
            elif rate is None:
                no_rate += 1
            continue
        value += v
        if x["metre"]:
            vm += v
            mm += float(x["qty_m"])
    more = max(0, g["mills"] - 1)
    return {"po": g["po"], "date": g["date"], "mill": g["mill"], "mills_more": more,
            # the Mill cell, on the page and in the download (one rule)
            "mill_words": (g["mill"] or "") + (f" +{more}" if more else ""), "lines": g["lines"], "codes": codes,
            "metres": None if g["metres"] is None else round(g["metres"], 3), "no_metres": no_metres, "no_qty": no_qty,
            "value_rs": round(value, 2) if no_value < len(lines) else None, "no_value": no_value, "no_rate": no_rate, "no_price": no_price,
            "avg_rs_m": round(vm / mm, 2) if mm else None}


def _page_args(p):
    try:
        size = max(1, min(MAX_PAGE, int(p.get("limit") or PAGE)))
        offset = max(0, int(p.get("offset") or 0))
    except (TypeError, ValueError):
        raise common.Refused(400, "offset and limit are whole numbers.")
    return size, offset


def listing(params):
    """One page of the order groups (offset and limit, as the table tool asks), with the count of every order the filters
    keep and what each filter can be (Order › Order's facets: the same Filters panel)."""
    from rules import table_tool
    st = fab_groups.need_db()
    p = dict(params or {})
    size, offset = _page_args(p)
    order = _sort(p)
    rates = fx.table()
    with st.tx() as c:
        where, args = purchase_lines._where(p, purchases.order_types(c))
        total = c.one(_COUNT + where, args)[0]          # the rows _groups makes, the blank order's included
        exact = table_tool.match_of(p) == "exact"
        found = purchase_lines.exact_found(c, where, args) if exact and str(p.get("q") or "").strip() else []
        groups = _groups(c, where, args, order, limit=size, offset=offset)
        lines = _details(c, where, args, groups)
    return {"orders": [_shape(g, lines.get(g["po"], []), rates) for g in groups], "total": total, "offset": offset, "size": size,
            "filters": {k: p.get(k) for k in purchase_lines.FILTERS if p.get(k)}, "facets": purchase_lines.facets(),
            "excel_max": EXCEL_MAX, "search_note": purchase_lines._search_note(p),
            **({"exact_missing": purchase_lines._exact_missing(p, found)} if exact else {})}


def _cols():
    from rules import table_tool as tt
    Col = tt.Col
    return {c.id: c for c in [
        Col("order", "Order", lambda r: r["po"]), Col("date", "Date", lambda r: r["date"]),
        Col("mill", "Mill", lambda r: r["mill_words"]),
        Col("lines", "Lines", lambda r: r["lines"]), Col("codes", "Fabric codes", lambda r: ", ".join(r["codes"])),
        Col("metres", "Metres", lambda r: r["metres"]), Col("value_rs", "Value Rs", lambda r: r["value_rs"]),
        Col("avg_rs_m", "Avg Rs/m", lambda r: r["avg_rs_m"])]}


def download(params):
    """Every order the filters keep, as the table shows them (cols: the columns shown, in their order; fmt: csv or xlsx;
    sort and dir), written as CSV or Excel."""
    from rules import table_tool as tt
    st = fab_groups.need_db()
    p = dict(params or {})
    cols = tt.chosen(p, _cols())
    fmt, order = tt.fmt_of(p), _sort(p)
    with st.tx() as c:
        where, args = purchase_lines._where(p, purchases.order_types(c))
        total = c.one(_COUNT + where, args)[0]          # the rows _groups makes, the blank order's included
        if total > EXCEL_MAX:
            raise common.Refused(413, f"{total:,} orders are more than one download holds ({EXCEL_MAX:,}, what an Excel sheet holds): filter by month or by order type first.")
        groups = _groups(c, where, args, order)
    rates = fx.table()

    def every():
        for i in range(0, len(groups), 2000):
            part = groups[i:i + 2000]
            with st.tx() as c:
                lines = _details(c, where, args, part)
            for g in part:
                yield _shape(g, lines.get(g["po"], []), rates)
    return tt.file(every(), cols, fmt, "Order groups", most=EXCEL_MAX)
