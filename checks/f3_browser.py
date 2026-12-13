"""Part F3's browser checks (the one table tool, web/pages/grid.js, 4 Dec 2026), called from check_browser.py's section "f3"
with one line. On a computer and an iPhone 13, for each of the five big lists (Right cost's list, the Supplier list, the
Fab groups, Purchase lines, the Fab library): a sort, a filter, a column hidden (and kept over a reload) and shown again,
Export as CSV and as Excel matching what is shown (the headings in their order, every row the filters keep, the first rows
the same), a phone's cards, and a damaged saved view in this browser falling back to the default without a word. An app
of its own, on the purchases, the Fab library and the fabric list the run's setup loaded (all made up). `cb` is
check_browser itself (its App, the desktop size, the start-up script, the console messages ignored)."""
import csv
import io
import json
import re
import time
import urllib.parse
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

# the lists on Right cost's table (RP.table, web/pages/rightcost-table.js; GP, 7 Dec 2026, "One table: Right cost's"): the same
# checks on its DOM (.rpt[data-table=...], .rctool, the Filters panel, ⋮ Export, the Columns panel, rp-table:<id>:v1): each
# list's address, its table's id, the address it asks, the rows' field, a column shown as its own value (the code: what the
# shown rows and the file are compared on), the column sorted, a column hidden, and its filter. The Supplier list's, Purchase
# lines' and the Fab groups' own checks are checks/suppliers_browser.py, plines_browser.py and fabgroups_browser.py (part F3-C)
TABLES = [
    {"name": "Fab groups", "addr": "groups", "gid": "groups", "api": "/api/groups", "rows": "groups", "idcol": "code",
     "sort": "code", "hide": "name", "filter": ("recent", "yes")},
    {"name": "Fab library", "addr": "fab-library", "gid": "fab-library", "api": "/api/fab-library/search", "rows": "results", "idcol": "code",
     "sort": "code", "hide": "product", "filter": ("bought", "yes")},
]


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    import openpyxl
    App, DESK, INIT, IGNORE = cb.App, cb.DESK, cb.INIT, cb.IGNORE
    app = App(data)
    try:
        with sync_playwright() as p:
            browser = rp_ui.launch(p)
            for look, size in (("1366 px", {"viewport": DESK}), ("iPhone 13", p.devices["iPhone 13"])):
                phone = look == "iPhone 13"
                ctx = browser.new_context(**size, accept_downloads=True, service_workers="block")  # the app's worker would fetch past page.route
                ctx.add_init_script(INIT)
                page = ctx.new_page()
                page.set_default_timeout(60000)
                page.errors, page.asked = [], []
                page.on("pageerror", lambda e: page.errors.append(str(e)))
                page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
                page.on("request", lambda r: page.asked.append(r.url))
                for lst in TABLES:
                    one_table(page, app, lst, look, phone, check)
                right_cost(page, app, look, phone, check, openpyxl)
                ctx.close()
            browser.close()
    finally:
        app.stop()


def asked_last(page, app, api):
    """The last address the page asked of this list's source (the query as the table made it), and the server's answer."""
    urls = [u for u in page.asked if urllib.parse.urlsplit(u).path == api]
    if not urls:
        return None, None
    u = urllib.parse.urlsplit(urls[-1])
    return u, app.api(u.path + "?" + u.query)


def n_asked(page, lst):
    return len([u for u in page.asked if urllib.parse.urlsplit(u).path == lst["api"]])


def shown_text(v):
    return re.sub(r"\s+", " ", str(v if v is not None else "")).strip()


def export(page, fmt, phone, opener):
    """Export as shown: the file the page saves, read (CSV or Excel) into its headings and rows."""
    with page.expect_download(timeout=120000) as dl:
        opener(fmt)
    path = dl.value.path()
    raw = open(path, "rb").read()
    if fmt == "csv":
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    else:
        import openpyxl
        ws = openpyxl.load_workbook(io.BytesIO(raw), read_only=True).worksheets[0]
        rows = [["" if v is None else v for v in r] for r in ws.iter_rows(values_only=True)]
    return dl.value.suggested_filename, rows[0] if rows else [], rows[1:]


def table_drawn(page, gid):
    page.wait_for_function("""g => { const e = document.querySelector(`.rpt[data-table="${g}"]`);
        return e && !e.querySelector('.skel, .rp-skel') && !!e.querySelector(':is(table, .rpag).grid :is(tbody tr, .ag-row), .cards .card, .crows .crow'); }""", arg=gid, timeout=60000)
    page.wait_for_timeout(300)


def one_table(page, app, lst, look, phone, check):
    """one_list's checks on a list on Right cost's table (RP.table): a phone's rows first, a sort, a filter (the Filters panel),
    Export as shown (⋮), a column hidden under Columns and kept over a reload, a damaged saved view."""
    gid, name, idcol, fid, fval = lst["gid"], lst["name"], lst["idcol"], *lst["filter"]
    t = f".rpt[data-table='{gid}']"
    key = f"rp-table:{gid}:v1"
    heads = """t => [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(thead th, .ag-header-cell)')].filter(x => x.dataset.col).map(x => x.textContent.replace(/[▲▼]/g, '').trim())"""
    cells = """([t, c]) => [...document.querySelectorAll(t + ` :is(table, .rpag).grid :is(tbody, .ag-row) td[data-col="${c}"]`)].map(x => x.textContent.trim())"""
    page.goto(f"{app.base}/?at={time.time()}#dashboard")
    page.evaluate("k => localStorage.removeItem(k)", key)
    open_at = lambda: (page.asked.clear(), page.goto(f"{app.base}/?at={time.time()}#{lst['addr']}"), table_drawn(page, gid))  # noqa: E731
    open_at()
    errors0 = len(page.errors)

    def more(label):
        page.click(f"{t} .rctool button[aria-label='More']")
        page.click((".bsheet .menu" if phone else ".menu") + f" :is(button, wa-dropdown-item):has-text('{label}')")

    def changed(fn):
        before = n_asked(page, lst)
        fn()
        for _ in range(200):
            if n_asked(page, lst) > before:
                break
            page.wait_for_timeout(100)
        table_drawn(page, gid)

    # ---- phone: compact rows first, inside the screen; Right cost's toolbar (the search, Sort and filter, ⋮); then the table (⋮ > Rows)
    if phone:
        rows = page.evaluate("t => [...document.querySelectorAll(t + ' .crows .crow')].map(c => c.getBoundingClientRect().right <= innerWidth + 1)", t)
        _, d = asked_last(page, app, lst["api"])
        check(f"F3 {name} on an iPhone 13: the rows as compact rows (as many as the first page the server gave), inside the screen, the page not "
              "scrolling sideways, and the toolbar's one row: the search, Sort and filter, ⋮",
              d is not None and len(rows) == len(d[lst["rows"]]) and len(rows) > 0 and all(rows)
              and page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1") and page.locator(f"{t} .rctool .sfbtn").count() == 1
              and len(page.errors) == errors0, f"{len(rows)} rows {page.errors[errors0:][:3]}")
        more("Table")
        page.wait_for_selector(f"{t} :is(table, .rpag).grid :is(tbody tr, .ag-row)")

    # ---- sort: a heading clicked (a computer) or Sort by in the sheet (a phone); the rows as the server sorted them
    if phone:
        page.click(f"{t} .rctool .sfbtn")
        changed(lambda: page.select_option(".bsheet .sfsheet select[aria-label='Sort by']", lst["sort"]))
        page.click(".bsheet button:has-text('Done')")
        page.wait_for_function("() => !document.querySelector('.bsheet')")
    else:
        changed(lambda: page.click(f"{t} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col='{lst['sort']}']"))
    u, d = asked_last(page, app, lst["api"])
    q = dict(urllib.parse.parse_qsl(u.query)) if u else {}
    aria = page.get_attribute(f"{t} :is(th, .ag-header-cell)[data-col='{lst['sort']}']", "aria-sort")
    shown = page.evaluate(cells, [t, idcol])
    want = [shown_text(r.get(idcol)) for r in d[lst["rows"]]] if d else []
    check(f"F3 {name} ({look}): a sort by {lst['sort']} is asked of the server (sort and dir in the address), its heading says so "
          "(aria-sort), and the rows shown are the server's, in its order",
          q.get("sort") == lst["sort"] and q.get("dir") in ("asc", "desc") and aria == {"asc": "ascending", "desc": "descending"}.get(q.get("dir"))
          and shown and shown[:20] == want[:20] and len(page.errors) == errors0, f"{q} {aria} {shown[:4]} {want[:4]} {page.errors[errors0:][:3]}")
    if not phone:
        changed(lambda: page.click(f"{t} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col='{lst['sort']}']"))
        u2, _ = asked_last(page, app, lst["api"])
        q2 = dict(urllib.parse.parse_qsl(u2.query))
        check(f"F3 {name} ({look}): a second click on the heading turns the order round", q2.get("sort") == lst["sort"] and q2.get("dir") != q.get("dir")
              and page.get_attribute(f"{t} :is(th, .ag-header-cell)[data-col='{lst['sort']}']", "aria-sort") == {"asc": "ascending", "desc": "descending"}[q2.get("dir")], f"{q} {q2}")

    # ---- a filter: the Filters panel (a phone: from Sort and filter), its value ticked, Apply
    if phone:
        page.click(f"{t} .rctool .sfbtn")
        page.click(".bsheet .sfsheet button:has-text('Filter the rows')")
    else:
        page.click(f"{t} .rctool button[aria-label='Filters']")
    page.wait_for_selector(f"#drawer:not([hidden]) .attr[data-attr='{fid}']")
    page.click(f"#drawer .attr[data-attr='{fid}'] > button")
    page.check(f"#drawer .attr[data-attr='{fid}'] input[value='{fval}']")
    changed(lambda: page.click("#drawer .ft button:has-text('Apply')"))
    u, d = asked_last(page, app, lst["api"])
    q = dict(urllib.parse.parse_qsl(u.query)) if u else {}
    count = page.inner_text(f"{t} .count")
    total = d.get("total") if d else None
    check(f"F3 {name} ({look}): the filter {fid} = {fval} is asked of the server and the count beside the toolbar is its total",
          q.get(fid) == fval and total is not None and total > 0 and re.search(rf"(^|\D){total}(\D|$)", count.replace(",", "")) is not None and len(page.errors) == errors0,
          f"{q} total {total} count {count!r}")

    # ---- Export as shown (⋮), CSV and Excel: the headings shown, in order; every row the filter keeps; the first rows the same
    hs = page.evaluate(heads, t)
    first = page.evaluate(cells, [t, idcol])[:10]
    for fmt in ("csv", "xlsx"):
        fname, fh, frows = export(page, fmt, phone, lambda f: more("Export CSV, as shown" if f == "csv" else "Export Excel, as shown"))
        idx = hs.index(page.evaluate("([t, c]) => document.querySelector(t + ` :is(th, .ag-header-cell)[data-col=\"${c}\"]`).textContent.replace(/[▲▼]/g, '').trim()", [t, idcol]))
        got = [shown_text(r[idx]) for r in frows[:10]] if frows and idx < len(frows[0]) else []
        check(f"F3 {name} ({look}): Export, {fmt.upper()} as shown: a .{fmt} file whose headings are the columns shown, in their order, with every row "
              "the filter keeps (not only the rows loaded), sorted as shown",
              fname.endswith("." + fmt) and [shown_text(x) for x in fh] == hs and len(frows) == total and got == first,
              f"{fname} {fh[:6]} vs {hs[:6]}; {len(frows)} rows vs {total}; {got[:4]} vs {first[:4]}")

    # ---- a column hidden under Columns (a computer: the rail at the right edge; a phone: ⋮ Columns…), kept over a reload; shown again
    def columns_panel():
        if phone:
            more("Columns")
        else:
            page.click(f"{t} .colside button")
        page.wait_for_selector(".colpanel")

    def tick(on):
        box = page.locator(f".colpanel label[data-col='{lst['hide']}'] input[type=checkbox]")
        if box.is_checked() != on:
            box.click()
        page.wait_for_timeout(200)
        page.click(".colpanel button[aria-label='Close']")
    th = f"{t} :is(table, .rpag).grid :is(th, .ag-header-cell)[data-col='{lst['hide']}']"
    was = page.locator(th).count()
    columns_panel()
    tick(False)
    gone = page.locator(th).count()
    kept = json.loads(page.evaluate("k => localStorage.getItem(k)", key) or "{}")
    page.reload()
    table_drawn(page, gid)
    if phone and not page.locator(f"{t} :is(table, .rpag).grid").count():
        page.errors.append("the phone's choice of the table was not kept over the reload")
    after_reload = page.locator(th).count()
    columns_panel()
    tick(True)
    back = page.locator(th).count()
    check(f"F3 {name} ({look}): Columns hides a column, the view is kept in this browser under {key} (a reload keeps it hidden), and "
          "ticking it shows it again", was == 1 and gone == 0 and after_reload == 0 and back == 1 and lst["hide"] in kept.get("hidden", []) and kept.get("v") == 1
          and len(page.errors) == errors0, f"{was} {gone} {after_reload} {back} {kept} {page.errors[errors0:][:3]}")

    # ---- a damaged or older saved view: the default, without a word
    for bad in ("{not json", json.dumps({"v": 0, "hidden": ["code", "name"], "sort": {"field": "nope", "dir": "up"}}), json.dumps([1, 2]),
                json.dumps({"v": 1, "order": "x", "hidden": 5, "sort": {"field": lst["sort"], "dir": "sideways"}, "filters": {fid: "<b>"}, "mode": 7})):
        page.evaluate("([k, v]) => localStorage.setItem(k, v)", [key, bad])
        page.asked.clear()
        page.reload()
        table_drawn(page, gid)
        u, _ = asked_last(page, app, lst["api"])
        q = dict(urllib.parse.parse_qsl(u.query)) if u else {}
        ok = len(page.errors) == errors0 and page.locator(f"{t} " + (".crows .crow" if phone else ":is(table, .rpag).grid :is(tbody tr, .ag-row)")).count() > 0 and q.get("dir") in ("asc", "desc") and not q.get(fid)
        check(f"F3 {name} ({look}): a damaged or older saved view in this browser ({bad[:30]}) gives the default view, without an error", ok,
              f"{q} {page.errors[errors0:][:3]}")
        if not ok:
            break
    page.evaluate("k => localStorage.removeItem(k)", key)


def right_cost(page, app, look, phone, check, openpyxl):
    """Right cost's own list (its rows held in the page): a sort, a filter (a saved search), a column hidden and kept, Export
    as shown, its phone cards and damaged stored columns."""
    base = f"{app.base}/?at={{}}#rightcost"
    page.goto(base.format(time.time()))
    page.evaluate("() => { for (const k of Object.keys(localStorage)) if (k.startsWith('rc-col')) localStorage.removeItem(k); }")
    page.goto(base.format(time.time()))
    page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code, .cards .card .code, .crows .crow .ccode", timeout=120000)
    errors0 = len(page.errors)
    if phone:
        n_cards = page.locator(".cards .card, .crows .crow").count()
        check(f"F3 Right cost ({look}): the rows as cards first on a phone", n_cards > 0 and page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), str(n_cards))
    page.evaluate("setView('list')")
    page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
    # sort: the Gap % heading (a phone: its sheet's Sort by)
    if phone:
        page.evaluate("setSort('gap_pct')")
    else:
        page.click(".grid :is(thead th, .ag-header-cell)[data-col='gap_pct']")
    page.wait_for_timeout(900)
    st = page.evaluate("() => ({ sort: state.sort, aria: (document.querySelector(\".grid :is(th, .ag-header-cell)[data-col='gap_pct']\") || {getAttribute: () => null}).getAttribute('aria-sort'), "
                       "gaps: filtered().slice(0, 30).map(r => r.gap_pct).filter(v => v !== null && v !== undefined) })")
    gaps = st["gaps"]
    check(f"F3 Right cost ({look}): a sort by Gap % orders the rows by it, largest first, and its heading says so (aria-sort)",
          st["sort"]["field"] == "gap_pct" and gaps == sorted(gaps, reverse=st["sort"]["dir"] == "desc") and st["aria"] == ("descending" if st["sort"]["dir"] == "desc" else "ascending"), str(st)[:300])
    # a filter: the saved search "Firm verdicts only"
    page.evaluate("applySaved(CONFIG.modules.costs.savedSearches.find(x => x.name === 'Firm verdicts only'))")
    page.wait_for_timeout(900)
    rows = app.costs()
    cls = page.evaluate("state.cls")
    want = sum(1 for r in rows if (cls == "*" or r["source"] == cls) and (r.get("trust") or {}).get("level") == "firm")
    got = page.evaluate("filtered().length")
    check(f"F3 Right cost ({look}): a filter (Firm verdicts only) keeps the rows with a firm verdict", got == want and got > 0, f"{got} vs {want}")
    # Export as shown, CSV and Excel (the More menu)
    t = page.evaluate("() => { const t = shownTable(filtered()); return { heads: t.heads, n: t.rows.length, codes: filtered().slice(0, 10).map(r => String(r.code)) }; }")
    shown_heads = page.evaluate("() => columns(filtered()).filter(c => !['select', 'status', 'thumb'].includes(c.type)).map(c => (c.head ? c.head() : c.header))")
    first_shown = page.evaluate("() => [...document.querySelectorAll('.grid :is(tbody tr, .ag-row)')].slice(0, 10).map(tr => (tr.querySelector('td .code') || {}).textContent || '')")

    def opener(fmt):
        page.click(".rctool button[aria-label='More']")
        page.click((".bsheet .menu" if phone else ".menu") + " :is(button, wa-dropdown-item):has-text('" + ("Export CSV, as shown" if fmt == "csv" else "Export Excel, as shown") + "')")
    for fmt in ("csv", "xlsx"):
        fname, fh, frows = export(page, fmt, phone, opener)
        code_col = "Fabric code" if "Fabric code" in fh else "Fabric"          # IA v3 (part G9): the Costing view's Fabric column carries the code
        codes = [shown_text(r[fh.index(code_col)]).split(" ")[0] for r in frows[:10]] if code_col in fh else []          # the code, then its name and construction
        check(f"F3 Right cost ({look}): Export, {fmt.upper()} as shown: the columns shown in their order, every row the filter keeps, sorted as shown",
              fname.endswith("." + fmt) and [shown_text(x) for x in fh] == shown_heads == t["heads"] and len(frows) == t["n"] == got and codes == t["codes"]
              and [shown_text(x) for x in first_shown[:len(codes)]] == codes, f"{fname} {fh[:5]} {shown_heads[:5]} {len(frows)}/{t['n']} {codes[:3]} {first_shown[:3]}")
    # a column hidden, kept over a reload; then the default again (IA v3 part G9: in the List view, where Description is a column one may hide)
    page.evaluate("rcPickView('list')")
    page.wait_for_selector(".grid :is(th, .ag-header-cell)[data-col='t:Description']")
    page.wait_for_function("() => !document.querySelector('.grid :is(tbody tr, .ag-row).skel')")          # the new view's rows drawn (its outline gone)
    if phone:          # a phone's Columns… is in the More menu: the same panel
        page.click(".rctool button[aria-label='More']")
        page.click(".bsheet .menu :is(button, wa-dropdown-item):has-text('Columns')")
    else:
        page.click(".colside button")
    page.wait_for_selector(".colpanel")
    page.locator(".colpanel label", has_text="Description").locator("input").uncheck()
    page.wait_for_timeout(300)
    hidden = page.locator(".grid :is(th, .ag-header-cell)[data-col='t:Description']").count()
    page.goto(base.format(time.time()))
    page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code, .cards .card .code, .crows .crow .ccode", timeout=120000)
    page.evaluate("setView('list')")
    page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
    kept = page.locator(".grid :is(th, .ag-header-cell)[data-col='t:Description']").count()
    page.evaluate("() => { resetColumns(); render(); }")
    page.wait_for_timeout(300)
    back = page.locator(".grid :is(th, .ag-header-cell)[data-col='t:Description']").count()
    page.evaluate("rcPickView('costing')")
    check(f"F3 Right cost ({look}): Columns hides a column and a reload keeps it hidden; Reset to default shows it again",
          hidden == 0 and kept == 0 and back == 1, f"{hidden} {kept} {back}")
    # damaged stored columns: the default, without an error (an old or broken value no longer stops the page)
    for k, v in (("rc-colHidden:costing", "5"), ("rc-colOrder:costing", '{"x": 1}'), ("rc-colShown:costing", '"code"'), ("rc-colWidth:costing", "[1,2]")):          # each view keeps its own (part G9)
        page.evaluate("([k, v]) => localStorage.setItem(k, v)", [k, v])
    page.goto(base.format(time.time()))
    page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code, .cards .card .code, .crows .crow .ccode", timeout=120000)
    page.wait_for_timeout(300)
    check(f"F3 Right cost ({look}): damaged stored columns in this browser give the default columns, without an error",
          len(page.errors) == errors0 and page.evaluate("Array.isArray([...state.colHidden]) && state.colOrder === null"), str(page.errors[errors0:][:3]))
    page.evaluate("() => { for (const k of Object.keys(localStorage)) if (k.startsWith('rc-col')) localStorage.removeItem(k); }")
