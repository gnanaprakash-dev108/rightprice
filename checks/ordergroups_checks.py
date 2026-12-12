"""check_server.py's part "ordergroups" (GP's Dec 11 job, part J9-J12 and Check and safeguard item 11, 12 Dec 2026): Purchases ›
Order › Order group (GET /api/purchases/orders and its download, rules/order_groups.py) against the purchase lines
(GET /api/purchases/lines) for the same filters, and Order › Order's new exact order filter (po). On the made-up purchases
stage 2 loads, which are all in metres and rupees: this part adds, for its own checks only, a line in kg on one order (by
another mill) and an import line with no exchange rate for its month on another, and takes both out again at the end.
Every order, mill and fabric here is made up (checks/fixtures/made_up.py). Run inside check_server.py's suite
(TAGS.unit("ordergroups")) through its TestClient `c`."""
import csv
import io

LINES, ORDERS = "/api/purchases/lines", "/api/purchases/orders"
TO_M = {"M": 1.0, "": 1.0, "YD": 0.9144, "CM": 0.01}      # rules/purchases.py TO_METRES (a line's unit as Order › Order shows it)
ITEM = "99990"          # the made-up items this part adds (no made-up order has an item this high)


def _every(c, path, key, params, step):
    """Every row of a list for these filters, asked a page of `step` at a time (offset and limit, as the table asks)."""
    rows, off, total = [], 0, None
    while True:
        d = c.get(path, params=dict(params, offset=off, limit=step)).json()
        total = d["total"]
        rows += d[key]
        off += step
        if off >= total or not d[key]:
            return rows, total


def _add_lines(c_db, a, b, other_mill):
    """The kg line (on order a, by another mill) and the no-rate import line (on order b): their ids."""
    ins = ("INSERT INTO purchase_line (upload_id, po_number, item, doc_date, doc_type, fabric_id, mill_id, supplier, qty_m, price, qty_po, price_po, "
           "currency, unit, state_upload_id, state_from, state_to, state_saved) SELECT upload_id, po_number, %s, doc_date, doc_type, fabric_id, "
           "coalesce(%s, mill_id), supplier, %s, %s, %s, %s, %s, %s, state_upload_id, state_from, state_to, state_saved FROM purchase_line "
           "WHERE po_number = %s ORDER BY id LIMIT 1 RETURNING id")
    kg = c_db.one(ins, [ITEM, other_mill, 120.0, 400.0, 120.0, 400.0, "INR", "KG", a])[0]
    imp = c_db.one(ins, [ITEM, None, 500.0, None, 500.0, 3.0, "CHF", "M", b])[0]
    return [kg, imp]


def run(c, check, server):
    import data_purchases as dp
    import store
    from rules import access
    k = "Order group (Dec 11 J9-J12):"
    st = store.get()
    counted = c.get(LINES, params={"counts": "counts", "limit": 500}).json()["rows"]
    pos = list(dict.fromkeys(r["po"] for r in counted))
    with st.tx() as db:
        mills = [r[0] for r in db.all("SELECT id FROM mill ORDER BY id")]
        mill_of_a = db.one("SELECT mill_id FROM purchase_line WHERE po_number = %s ORDER BY id LIMIT 1", [pos[0]])[0] if pos else None
    other = next((m for m in mills if m != mill_of_a), None)
    check(f"{k} the made-up purchases have orders to add up, and a second mill", len(pos) >= 10 and other is not None, f"{len(pos)} orders")
    if len(pos) < 10 or other is None:
        return
    a, b = pos[0], pos[1]
    with st.tx(write=dp.KIND) as db:
        added = _add_lines(db, a, b, other)
    try:
        _checks(c, check, k, a, b)
    finally:
        with st.tx(write=dp.KIND) as db:
            db.run("DELETE FROM purchase_line WHERE id IN (%s, %s) AND item = %s", added + [ITEM])
    _blank_order(c, check, k, a)
    check(f"{k} the routes are page:purchase_lines's, and that page reads them (access.ROUTES, PAGE_USES)",
          all(access.ROUTES.get(x) == "page:purchase_lines" and x in access.PAGE_USES["page:purchase_lines"] for x in (f"GET {ORDERS}", f"GET {ORDERS}/download")))


def _sums(lines):
    """Per order, from Order › Order's rows: lines, metres (metre lines), value (lines with a value), the lines without
    metres and without a value."""
    out = {}
    for r in lines:
        o = out.setdefault(r["po"], {"lines": 0, "metres": 0.0, "value": 0.0, "no_m": 0, "no_v": 0, "has_m": False})
        o["lines"] += 1
        unit = (r["unit"] or "").upper()
        if unit in TO_M and r["qty"] is not None:
            o["metres"] += r["qty"] * TO_M[unit]
            o["has_m"] = True
        else:
            o["no_m"] += 1
        if r["value_rs"] is None:
            o["no_v"] += 1
        else:
            o["value"] += r["value_rs"]
    return out


def _checks(c, check, k, a, b):
    near = lambda x, y, tol=0.02: (x is None and y is None) or (x is not None and y is not None and abs(x - y) <= tol)
    some_mill = c.get(LINES, params={"limit": 1}).json()["rows"][0]["mill"]
    for name, f in (("Lines that count", {"counts": "counts"}), ("All lines", {}), ("one mill", {"mill": some_mill}),
                    ("a search for 331", {"q": "331"}), ("not counted", {"counts": "apart"})):
        lines, nl = _every(c, LINES, "rows", f, 500)
        orders, no = _every(c, ORDERS, "orders", f, 7)          # 7 orders a page: the paging proved on the small made-up data
        sums = _sums(lines)
        by = {o["po"]: o for o in orders}
        bad = [o["po"] for o in orders if not (o["po"] in sums and o["lines"] == sums[o["po"]]["lines"]
                                               and near(o["metres"], round(sums[o["po"]]["metres"], 3) if sums[o["po"]]["has_m"] else None)
                                               and near(o["value_rs"], round(sums[o["po"]]["value"], 2) if sums[o["po"]]["no_v"] < sums[o["po"]]["lines"] else None)
                                               and o["no_metres"] == sums[o["po"]]["no_m"] and o["no_value"] == sums[o["po"]]["no_v"])]
        check(f"{k} {name}: one row per order number, as many as the purchase lines' distinct orders; each order's Lines, Metres and "
              "Value Rs are its purchase lines' (GET /api/purchases/lines, the same filters), and so are the totals; read 7 orders a page",
              no == len(orders) == len(sums) == len(by) and set(by) == set(sums) and nl == len(lines) and not bad
              and sum(o["lines"] for o in orders) == nl
              and near(sum(o["metres"] or 0 for o in orders), sum(s["metres"] for s in sums.values()), 0.05)
              and near(sum(o["value_rs"] or 0 for o in orders), sum(s["value"] for s in sums.values()), 0.05 * max(1, len(orders))),
              f"{no} orders, {len(sums)} in the lines ({nl}); differ {bad[:5]}")

    # the two lines added: a kg line by another mill on a, an import with no exchange rate on b
    every = {o["po"]: o for o in _every(c, ORDERS, "orders", {}, 500)[0]}
    oa, ob = every.get(a) or {}, every.get(b) or {}
    lines_b = c.get(LINES, params={"po": b, "limit": 500}).json()["rows"]
    check(f"{k} an order with a line in kg: Lines counts it, Metres leaves it out and says so (no_metres), its mill is the "
          "mill of most metres with +1 for the other; an order with an import line of no exchange rate: Value Rs and Avg Rs/m "
          "leave it out and say so (no_value, no_rate)",
          oa.get("lines") == 2 and oa.get("no_metres") == 1 and oa.get("mills_more") == 1 and oa.get("no_value") == 0
          and ob.get("lines") == 2 and ob.get("no_value") == 1 and ob.get("no_rate") == 1 and ob.get("no_metres") == 0
          and [r["value_rs"] for r in lines_b if r["item"] == ITEM] == [None]
          and ob.get("avg_rs_m") is not None and near(ob["avg_rs_m"], round(ob["value_rs"] / sum(r["qty"] for r in lines_b if r["value_rs"] is not None), 2)),
          f"{oa} {ob}")

    # a's Avg Rs/m: the value of its metre lines over their metres (the kg line left out of both); its Mill words, the page's
    # and the download's, are the top mill with +1; an exact search on its order number finds that order alone
    lines_a = c.get(LINES, params={"po": a, "limit": 500}).json()["rows"]
    m_a = [r for r in lines_a if (r["unit"] or "").upper() in TO_M and r["qty"] is not None and r["value_rs"] is not None]
    want = round(sum(r["value_rs"] for r in m_a) / sum(r["qty"] * TO_M[(r["unit"] or "").upper()] for r in m_a), 2) if m_a else None
    exact = c.get(ORDERS, params={"q": a, "match": "exact", "limit": 50}).json()
    check(f"{k} the order with the kg line: Avg Rs/m is its metre lines' value over their metres ({want}), the kg line in neither; "
          "no line without a quantity; the Mill words are the top mill and +1; an exact search on the order number finds that order alone",
          len(m_a) == 1 and want is not None and near(oa.get("avg_rs_m"), want) and oa.get("no_qty") == 0
          and (oa.get("mill_words") or "").endswith(" +1") and [o["po"] for o in exact["orders"]] == [a] and not exact.get("exact_missing"),
          f"{oa.get('avg_rs_m')} want {want} ({len(m_a)} metre lines) {oa.get('mill_words')!r} {[o['po'] for o in exact['orders']]} {exact.get('exact_missing')}")

    # Order › Order's exact order filter: that order's lines only (not the search: "331" finds every order holding it)
    only = c.get(LINES, params={"po": a, "limit": 500}).json()
    many = c.get(LINES, params={"q": a[:3], "limit": 1}).json()["total"]
    check(f"{k} Order › Order filtered by one order (po, an exact filter in the address): exactly that order's lines, as many "
          "as its Order group row says; a search for its first digits finds more",
          only["total"] == oa.get("lines") == len(only["rows"]) and {r["po"] for r in only["rows"]} == {a} and only["filters"].get("po") == a and many > only["total"],
          f"{only['total']} {oa.get('lines')} {many}")

    # paging: the pages of 7 are the one page of 500, in the same order
    one = c.get(ORDERS, params={"limit": 500}).json()["orders"]
    paged = _every(c, ORDERS, "orders", {}, 7)[0]
    check(f"{k} 7 orders a page, page after page, give the same orders in the same order as one page of 500 (the newest first)",
          [o["po"] for o in one] == [o["po"] for o in paged] and len(one) == len(every)
          and all((x["date"] or "") >= (y["date"] or "") for x, y in zip(one, one[1:])), f"{len(one)} {len(paged)}")

    # the server's sort: Order, Date, Mill, Lines, Metres both ways; Value Rs and Avg Rs/m worked out after the query
    # a blank (no metres: every line in kg or pieces; no mill) last either way, as the server's NULLS LAST
    keys = {"order": lambda o: o["po"], "date": lambda o: o["date"], "mill": lambda o: (o["mill"] or "").lower() or None,
            "lines": lambda o: o["lines"], "metres": lambda o: o["metres"]}
    wrong = []
    for s_, key in keys.items():
        for d_ in ("asc", "desc"):
            got = c.get(ORDERS, params={"sort": s_, "dir": d_, "limit": 500}).json()["orders"]
            vals = [key(o) for o in got]
            filled = [v for v in vals if v is not None]
            if len(got) != len(every) or filled != sorted(filled, reverse=d_ == "desc") or vals[:len(filled)] != filled:
                wrong.append(f"{s_} {d_}")
    refused = [c.get(ORDERS, params={"sort": s_}).status_code for s_ in ("value_rs", "avg_rs_m", "nonsense")]
    check(f"{k} sorted on the server by Order, Date, Mill, Lines and Metres, either way; Value Rs and Avg Rs/m (worked out after the "
          "query) and anything else refused (400)", not wrong and refused == [400, 400, 400], f"{wrong} {refused}")

    # the download as shown: the same rows, in the order shown, the columns chosen
    cols = "order,date,mill,lines,codes,metres,value_rs,avg_rs_m"
    r = c.get(f"{ORDERS}/download", params={"counts": "counts", "cols": cols, "fmt": "csv", "sort": "metres", "dir": "desc"})
    shown = _every(c, ORDERS, "orders", {"counts": "counts", "sort": "metres", "dir": "desc"}, 500)[0]
    rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig")))) if r.status_code == 200 else []
    num = lambda v: None if v in ("", None) else float(v)
    check(f"{k} the download (CSV, as shown) holds the same orders as the list for the same filters and sort, each with its "
          "Lines, Metres and Value Rs, every fabric code named",
          r.status_code == 200 and rows and rows[0] == ["Order", "Date", "Mill", "Lines", "Fabric codes", "Metres", "Value Rs", "Avg Rs/m"]
          and [x[0] for x in rows[1:]] == [o["po"] for o in shown]
          and all(int(x[3]) == o["lines"] and near(num(x[5]), o["metres"]) and near(num(x[6]), o["value_rs"]) and x[4] == ", ".join(o["codes"])
                  for x, o in zip(rows[1:], shown)),
          f"{r.status_code} {rows[:2]} {len(rows) - 1} of {len(shown)}")
    x = c.get(f"{ORDERS}/download", params={"cols": cols, "fmt": "xlsx"})
    check(f"{k} the download as Excel too", x.status_code == 200 and x.content[:2] == b"PK", str(x.status_code))


def _blank_order(c, check, k, a):
    """Review fix (12 Dec 2026): a line with no order number is one row of its own, counted in "Showing X of Y" as _groups
    makes it, and its details (codes, value) read by its blank number, never IN (NULL). A made-up copy of one of order a's
    lines with its number blank, taken out again at the end."""
    import data_purchases as dp
    import store
    st = store.get()
    with st.tx(write=dp.KIND) as db:
        blank = db.one("INSERT INTO purchase_line (upload_id, po_number, item, doc_date, doc_type, fabric_id, mill_id, supplier, qty_m, price, qty_po, "
                       "price_po, currency, unit, state_upload_id, state_from, state_to, state_saved) SELECT upload_id, '', %s, doc_date, doc_type, "
                       "fabric_id, mill_id, supplier, qty_m, price, qty_po, price_po, currency, unit, state_upload_id, state_from, state_to, state_saved "
                       "FROM purchase_line WHERE po_number = %s ORDER BY id LIMIT 1 RETURNING id", [ITEM, a])[0]
    try:
        orders, total = _every(c, ORDERS, "orders", {}, 7)
        row = next((o for o in orders if o["po"] == ""), {})
        n_po = len({r["po"] for r in _every(c, LINES, "rows", {}, 500)[0]})
        dl = c.get(f"{ORDERS}/download", params={"cols": "order,lines,codes", "fmt": "csv"})
        rows = list(csv.reader(io.StringIO(dl.content.decode("utf-8-sig")))) if dl.status_code == 200 else []
    finally:
        with st.tx(write=dp.KIND) as db:
            db.run("DELETE FROM purchase_line WHERE id = %s AND po_number = '' AND item = %s", [blank, ITEM])
    check(f"{k} (review fix) a line with no order number: one row of its own, counted in the total as the rows are (Showing X of Y), "
          "its Lines 1 with its fabric code and Value Rs read (no IN (NULL)); the download holds it too",
          total == len(orders) == n_po and row.get("lines") == 1 and row.get("codes") and row.get("value_rs") is not None
          and sum(1 for x in rows[1:] if x[0] == "") == 1,
          f"total {total}, rows {len(orders)}, orders in the lines {n_po}; blank row {row}")

