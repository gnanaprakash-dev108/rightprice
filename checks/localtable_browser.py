"""Right cost's table with its rows held in the browser (RP.table with cfg.local, GP 7 Dec 2026: every list page on Right
cost's table, the Negotiation desk and Uploads next): check_browser.py's section "localtable", called with one line. A
list of 12 made-up rows (no real data, nothing from the database) drawn on a page of the check's own in the shell, with
pages of 5 rows (window.RP_TABLE_PAGE_SIZE), on a computer (1280 px) and an iPhone 13: the toolbar's pieces in the order
of Right cost's own; the header's tick box and the Columns rail; "Showing X of Y records"; the next page on the reader's
own scroll only; the sort (a header, both ways, a blank last); like and exact search (a pasted list, "No Results For");
the Filters panel (values and counts worked out from the rows, a filter with its own test); a search saved under a name,
kept over a reload; ⋮ Export as shown and the ticked rows (the POST body: every row kept, in the order shown, the columns
shown); Columns (untick, a hidden one ticked); the card view (the page's own card, its controls kept); the rows changed
by the page and read again in place (the rows drawn and the ticks kept); a live control in a cell; a phone's compact
rows and its Sort and filter sheet. `cb` is check_browser itself (its App, INIT, IGNORE)."""
import csv
import io
import json
import time
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

T = ".rpt[data-table='ltcheck']"
KEY = "rp-table:ltcheck:v1"
URL = "/api/lists/rightcost/download"
MILLS = ["Mill Alpha", "Mill Beta", "Mill Gamma"]
# the made-up rows (the same in the page below)
ROWS = [{"id": f"r{i + 1}", "code": f"LT-{i + 1:03d}", "mill": MILLS[i % 3], "status": "Done" if i % 4 == 0 else "Open",
         "price": None if i == 5 else 30 + (i * 7) % 40, "note": "north lot" if i % 2 else "south lot"} for i in range(12)]
# the page of the check: RP.table with the rows in the browser, as the Negotiation desk will have it (a cell that is a live
# control, a column of buttons not exported, a filter with its own test, the page's own card, a row's own class)
SETUP = """() => {
  const h = RP.kit.h, mills = %s;
  window.LT_ROWS = window.LT_ROWS || Array.from({ length: 12 }, (_, i) => ({ id: "r" + (i + 1), code: "LT-" + String(i + 1).padStart(3, "0"), mill: mills[i %% 3],
    status: i %% 4 === 0 ? "Done" : "Open", price: i === 5 ? null : 30 + (i * 7) %% 40, note: i %% 2 ? "north lot" : "south lot" }));
  window.LT = window.LT || RP.table({ id: "ltcheck", label: "Local check", code: "code", key: r => r.id,
    local: { rows: () => window.LT_ROWS },
    exportShown: { url: "%s", name: "Local check" },
    search: { placeholder: "Search code, mill or note", label: "Search the check's list", like: "Search: contains", exact: "Exact search: the code", exactWord: "Exact code" },
    sort: { field: "code", dir: "asc" },
    columns: [
      { id: "code", header: "Code", pin: true, width: 110, cell: r => h("b", {}, r.code) },
      { id: "mill", header: "Mill", width: 130 },
      { id: "status", header: "Status", width: 130, cell: r => h("select", { class: "lt-st", "aria-label": "Status " + r.code }, ["Open", "Done"].map(x => h("option", { value: x, selected: x === r.status || null }, x))) },
      { id: "price", header: "Price Rs/m", num: true, width: 110, cell: r => r.price === null ? "" : r.price.toFixed(2) },
      { id: "note", header: "Note", hidden: true, width: 120 },
      { id: "acts", header: "Actions", sort: false, export: false, width: 100, cell: r => h("button", { type: "button", class: "btn small" }, "Agree") }],
    filters: [{ id: "status", label: "Status", options: [["Open", "Open"], ["Done", "Done"]], test: (r, v) => r.status === v },
      { id: "mill", label: "Mill" },
      { id: "band", label: "Against 50", options: [["hi", "Above 50"], ["lo", "50 or less"]], test: (r, v) => r.price !== null && (r.price > 50) === (v === "hi") }],
    card: r => h("div", { class: "ltcard" }, h("b", {}, r.code), " · ", r.mill, h("select", { "aria-label": "Card status " + r.code }, h("option", {}, r.status))),
    rowClass: r => r.status === "Done" ? "lt-done" : null });
  RP.page("ltcheck", { title: "Local table check", look: "shell" }, async () => [window.LT.node()]);
  CONFIG.frames.ltcheck = [null, "Local table check"];          // a page of the shell's (as rightcost.js lists those registered at its start)
  location.hash = "#ltcheck";
}""" % (json.dumps(MILLS), URL)
WANT_SIG = ["button.ib", "button.ib", "span.vdiv", "input.search", "button.ib[Search]", "span.count", "span.spacer", "button.ib[Cards]", "button.ib[List]",
            "button.selbtn", "span.(flip,menu)", "button.ib[Filters]", "button.ib[More]"]          # Right cost's toolbar's pieces, in its order
SIG = """sel => { const t = document.querySelector(sel); return t ? [...t.children].map(e => e.tagName.toLowerCase() + '.' + [...e.classList].filter(c => c !== 'on').join('.')
  + (['Cards', 'List', 'Filters', 'More', 'Search'].includes(e.getAttribute('aria-label')) ? '[' + e.getAttribute('aria-label') + ']' : '')
  + (e.tagName === 'SPAN' && e.querySelector('button') ? '(' + [...e.querySelectorAll('button')].map(b => b.getAttribute('aria-haspopup') || 'flip').join(',') + ')' : '')) : null; }"""
CODES = f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).grid :is(tbody, .ag-row) td[data-col=code]")].map(t => t.textContent.trim())"""
HEADS = f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col]")].map(t => t.dataset.col)"""


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    app = cb.App(data)
    try:
        with sync_playwright() as p:
            browser = rp_ui.launch(p)
            desk(browser, app, check, cb)
            phone(browser, p.devices["iPhone 13"], app, check, cb)
            browser.close()
    finally:
        app.stop()


def tab(browser, cb, size):
    ctx = browser.new_context(**size, accept_downloads=True, service_workers="block")
    ctx.add_init_script(cb.INIT + "\nwindow.RP_TABLE_PAGE_SIZE = 5;")      # pages of 5: the next page proved on 12 rows
    page = ctx.new_page()
    page.set_default_timeout(60000)
    page.errors, page.posted = [], []
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in cb.IGNORE) else None)
    page.on("request", lambda r: page.posted.append(json.loads(r.post_data or "{}")) if r.method == "POST" and r.url.endswith(URL) else None)
    return page


def open_list(page, app, fresh=False):
    page.goto(f"{app.base}/?at={time.time()}#dashboard")
    page.wait_for_function("() => window.RP && RP.table && RP.kit && document.querySelector('#main') && !document.querySelector('#main .boot')")
    if fresh:
        page.evaluate("k => localStorage.removeItem(k)", KEY)
    page.evaluate(SETUP)
    drawn(page)


def drawn(page):
    page.wait_for_function("""T => window.LT && LT.loaded && !LT.loading && !!document.querySelector(T) && !document.querySelector(T + ' .skel')
        && !!document.querySelector(T + ' :is(tbody tr, .ag-row), ' + T + ' .card, ' + T + ' .crow, ' + T + ' .estate')""", arg=T)
    page.wait_for_timeout(200)


def search(page, text, mode):
    page.fill(f"{T} input.search", text)
    page.click(f"{T} .rctool button[aria-label='{'Exact search: the code' if mode == 'exact' else 'Search: contains'}']")
    drawn(page)


def more_item(page, text, phone=False):
    page.click(f"{T} .rctool button[aria-label='More']")
    page.click((".bsheet .menu" if phone else ".menu") + f" :is(button, wa-dropdown-item):has-text('{text}')")


def download(page, opener):
    with page.expect_download(timeout=60000) as dl:
        opener()
    raw = open(dl.value.path(), "rb").read()
    return dl.value.suggested_filename, list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))


def order(rows, field, desc):
    """The order the table sorts by: a blank last whichever way, ties as they came."""
    have = [r for r in rows if r[field] is not None]
    blank = [r for r in rows if r[field] is None]
    return sorted(have, key=lambda r: r[field], reverse=desc) + blank


def fig(v):
    return "" if v is None else f"{v:.2f}"


def desk(browser, app, check, cb):
    page = tab(browser, cb, {"viewport": {"width": 1280, "height": 800}})
    page.goto(f"{app.base}/?at={time.time()}#rightcost")
    page.wait_for_selector(".main .toolbar.rctool #search")
    page.evaluate("() => { if (typeof setView === 'function') setView('list'); }")
    page.wait_for_selector(".main .toolbar.rctool:has(#search) .count")          # Right cost's rows come (its count shows once they have)
    page.wait_for_timeout(300)
    rc = page.evaluate(SIG, ".main .toolbar.rctool:has(#search)")
    open_list(page, app, fresh=True)
    errors0 = len(page.errors)

    # ---- the structure: Right cost's toolbar, the tick box column, the Columns rail, the count, a live control, a row's class
    sig = page.evaluate(SIG, f"{T} .toolbar.rctool")
    head = page.evaluate(f"""() => ({{ tick: !!document.querySelector("{T} :is(table, .rpag).grid.rc :is(thead th.pin, .ag-grid-pinned-left-cells .ag-header-cell) input.cb[aria-label='Select all loaded rows']"),
        rail: !!document.querySelector("{T} .gridwrap > .colside button"), pinned: [...document.querySelectorAll("{T} :is(table, .rpag).grid :is(thead th.pin, .ag-grid-pinned-left-cells .ag-header-cell)")].map(t => t.dataset.col || 'select'),
        boxes: document.querySelectorAll("{T} :is(table, .rpag).grid :is(tbody, .ag-row) td.pin input.cb").length, rows: document.querySelectorAll("{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").length,
        selects: document.querySelectorAll("{T} :is(table, .rpag).grid :is(tbody, .ag-row) td[data-col=status] select.lt-st").length, done: document.querySelectorAll("{T} :is(table, .rpag).grid :is(tbody tr, .ag-row).lt-done").length,
        count: (document.querySelector("{T} .rctool .count") || {{}}).textContent, heads: [...document.querySelectorAll("{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col]")].map(t => t.dataset.col) }})""")
    first5 = [r["code"] for r in ROWS[:5]]
    check("Local table at 1280 px: a list held in the browser gets Right cost's toolbar, its pieces in the same order; the tick box column pinned "
          "with the code; the Columns rail; \"Showing 5 of 12 records\" (pages of 5); a cell's live control and a row's own class kept; the hidden "
          "column not shown",
          sig == WANT_SIG and head["tick"] and head["rail"] and head["pinned"] == ["select", "code"] and head["boxes"] == head["rows"] == 5
          and head["selects"] == 5 and head["done"] == sum(1 for r in ROWS[:5] if r["status"] == "Done") and head["count"] == "Showing 5 of 12 records"
          and head["heads"] == ["code", "mill", "status", "price", "acts"] and page.evaluate(CODES) == first5 and len(page.errors) == errors0,
          f"Right cost {rc}\nlocal {sig}\n{head} {page.errors[errors0:][:3]}")

    # ---- the next page: never by itself; the reader's own scroll to the end, one page each time
    page.wait_for_timeout(1500)
    alone = page.locator(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").count()
    tail = page.inner_text(f"{T} .rpt-more")
    got = []
    for n in (10, 12):
        page.hover(f"{T} :is(.gridscroll, .ag-grid-viewport)", position={"x": 60, "y": 10})          # on the header's code, not a cell's live control (the wheel over a select is the select's)
        page.mouse.wheel(0, 5000)
        try:
            page.wait_for_function("([s, n]) => document.querySelectorAll(s).length >= n", arg=[f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)", n], timeout=15000)
        except Exception:  # noqa: BLE001 - said by the check
            pass
        page.wait_for_timeout(500)
        got.append([page.locator(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").count(), page.inner_text(f"{T} .rctool .count")])
    check("Local table: pages of 5 (window.RP_TABLE_PAGE_SIZE): left alone only the first 5 are drawn, \"Scroll for the next 5…\" under them; "
          "the reader's own scroll to the end adds the next page (10, then 12 of 12, the line gone)",
          alone == 5 and tail.strip() == "Scroll for the next 5…" and got == [[10, "Showing 10 of 12 records"], [12, "Showing 12 of 12 records"]]
          and page.locator(f"{T} .rpt-more").count() == 0 and len(page.errors) == errors0, f"{alone} {tail!r} {got} {page.errors[errors0:][:3]}")

    # ---- the sort: a header (a figure: largest first), again the other way, a blank last both ways; the sort menu's name
    page.click(f"{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col=price]")
    drawn(page)
    down = [page.evaluate(CODES), page.get_attribute(f"{T} :is(th, .ag-header-cell)[data-col=price]", "aria-sort")]
    page.click(f"{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col=price]")
    drawn(page)
    up = [page.evaluate(CODES), page.get_attribute(f"{T} :is(th, .ag-header-cell)[data-col=price]", "aria-sort"), page.inner_text(f"{T} .rctool .selbtn[aria-label^='Sort by']")]
    want_d, want_u = [r["code"] for r in order(ROWS, "price", True)][:5], [r["code"] for r in order(ROWS, "price", False)]
    page.hover(f"{T} :is(.gridscroll, .ag-grid-viewport)")
    page.mouse.wheel(0, 5000)
    page.wait_for_function("([s, n]) => document.querySelectorAll(s).length >= n", arg=[f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)", 10], timeout=15000)
    page.mouse.wheel(0, 5000)
    page.wait_for_function("([s, n]) => document.querySelectorAll(s).length >= n", arg=[f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)", 12], timeout=15000)
    up_all = page.evaluate(CODES)
    check("Local table: a click on Price sorts largest first, again smallest first, the row with no price last both ways (in the browser, by the "
          "column's value); the sort menu names Price",
          down == [want_d, "descending"] and up[:2] == [want_u[:5], "ascending"] and "Price Rs/m" in up[2] and up_all == want_u and up_all[-1] == "LT-006",
          f"{down} {want_d} {up} {up_all}")

    # ---- the search: like (every word; a pasted list: any entry; a column of buttons not searched), exact (codes; one not there said)
    search(page, "beta north", "like")
    like = [page.evaluate(CODES), page.inner_text(f"{T} .rctool .count")]
    want_like = [r["code"] for r in order([r for r in ROWS if r["mill"] == "Mill Beta" and r["note"] == "north lot"], "price", False)]
    search(page, "LT-003, lt-007", "like")
    pasted = page.evaluate(CODES)
    search(page, "agree", "like")
    agree = page.locator(f"{T} .estate, {T} .empty").count() > 0 and page.locator(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").count() == 0
    search(page, "lt-003 LT-011 LT-099", "exact")
    exact = [sorted(page.evaluate(CODES)), page.inner_text(f"{T} .chips")]
    search(page, "LT-00", "exact")
    exact_none = page.locator(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").count()
    page.fill(f"{T} input.search", "")
    page.click(f"{T} .rctool button[aria-label='Search']")
    drawn(page)
    check("Local table: like search finds the rows with every word (\"beta north\"), a pasted list any entry, never the words of a column of "
          "buttons (\"agree\"); exact search finds the codes typed, case aside, and says the one no row has (\"No Results For: LT-099\"), "
          "a part of a code finds nothing",
          like[0] == want_like and like[1] in (f"Showing {len(want_like)} of {len(want_like)} records", "1 record") and sorted(pasted) == ["LT-003", "LT-007"]
          and agree and exact[0] == ["LT-003", "LT-011"] and "No Results For: LT-099" in exact[1] and exact_none == 0 and len(page.errors) == errors0,
          f"{like} {want_like} {pasted} {agree} {exact} {exact_none} {page.errors[errors0:][:3]}")

    # ---- GP, 7 Dec 2026: a like search runs as it is typed (after a short pause), an exact one only on Enter or Search
    page.click(f"{T} .rctool button[aria-label='Search: contains']")
    drawn(page)
    page.click(f"{T} input.search")
    page.keyboard.type("gamma", delay=40)
    page.wait_for_function("T => document.querySelectorAll(T + ' :is(table, .rpag).grid :is(tbody tr, .ag-row)').length === 4", arg=T, timeout=10000)
    typed = [sorted(page.evaluate(CODES)), page.evaluate("T => document.activeElement === document.querySelector(T + ' input.search')", T),
             page.input_value(f"{T} input.search")]
    page.fill(f"{T} input.search", "")
    page.wait_for_function("T => document.querySelectorAll(T + ' :is(table, .rpag).grid :is(tbody tr, .ag-row)').length === 5", arg=T, timeout=10000)
    page.click(f"{T} .rctool button[aria-label='Exact search: the code']")
    drawn(page)
    page.click(f"{T} input.search")
    page.keyboard.type("LT-002", delay=40)
    page.wait_for_timeout(1000)
    before_enter = page.locator(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").count()
    page.keyboard.press("Enter")
    page.wait_for_function("T => document.querySelectorAll(T + ' :is(table, .rpag).grid :is(tbody tr, .ag-row)').length === 1", arg=T, timeout=10000)
    page.fill(f"{T} input.search", "")
    page.click(f"{T} .rctool button[aria-label='Search: contains']")
    drawn(page)
    gamma = sorted(r["code"] for r in ROWS if r["mill"] == "Mill Gamma")
    check("Local table: like search runs as it is typed, after a short pause (\"gamma\": the 4 rows of Mill Gamma), the box keeping the focus and the "
          "text; emptied, every row again; exact search waits for Enter (\"LT-002\": nothing until Enter, then that row)",
          typed == [gamma, True, "gamma"] and before_enter == 5 and len(page.errors) == errors0, f"{typed} {gamma} {before_enter} {page.errors[errors0:][:3]}")

    # ---- the Filters panel: values and counts from the rows; a filter with its own test; a chip; saved under a name, kept over a reload
    page.click(f"{T} .rctool button[aria-label='Filters']")
    page.wait_for_selector("#drawer:not([hidden]) .attr[data-attr=status]")
    page.click("#drawer .attr[data-attr=mill] > button")
    mills = page.evaluate("() => [...document.querySelectorAll('#drawer .attr[data-attr=mill] .vals label')].map(l => l.textContent.trim())")
    page.click("#drawer .attr[data-attr=band] > button")
    page.check("#drawer .attr[data-attr=band] input[value=lo]")
    page.click("#drawer .attr[data-attr=status] > button")
    statuses = page.evaluate("() => [...document.querySelectorAll('#drawer .attr[data-attr=status] .vals label')].map(l => l.textContent.trim())")
    page.click("#drawer .ft button:has-text('Apply')")
    drawn(page)
    lo = [r for r in ROWS if r["price"] is not None and r["price"] <= 50]
    filt = [sorted(page.evaluate(CODES)), page.inner_text(f"{T} .chips")]
    page.click(f"{T} .chips .chiplink:has-text('Save this search')")
    page.fill("[role=dialog] input[type=text], .dialog input[type=text]", "Fifty or less")
    page.click("[role=dialog] button:has-text('Save'), .dialog button:has-text('Save')")
    page.wait_for_timeout(300)
    page.evaluate("() => { delete window.LT; }")
    open_list(page, app)
    kept = [sorted(page.evaluate(CODES)), page.inner_text(f"{T} .rctool .selbtn[aria-haspopup='menu']:not([aria-label^='Sort by'])").replace("▾", "").strip()]
    want_m = sorted(f"{m} ({sum(1 for r in ROWS if r['mill'] == m)})" for m in MILLS)
    want_s = [f"Open ({sum(1 for r in lo if r['status'] == 'Open')})", f"Done ({sum(1 for r in lo if r['status'] == 'Done')})"]
    check("Local table: the Filters panel's values and their counts are worked out from the rows (Mill: each mill, 4 rows), a filter's count "
          "follows the others picked (Status, with 50 or less ticked); 50 or less (a filter with its own test) keeps those rows, a chip names "
          "it; the search saved as \"Fifty or less\" is the saved view after a reload, its filter applied",
          sorted(mills) == want_m and statuses == want_s and filt[0] == sorted(r["code"] for r in order(lo, "price", False)[:5]) and "Against 50: 50 or less" in filt[1]
          and kept == [filt[0], "Fifty or less"] and len(page.errors) == errors0, f"{mills} {want_m} {statuses} {want_s} {filt} {kept} {page.errors[errors0:][:3]}")

    # ---- GP, 7 Dec 2026: a filter value kept from an earlier visit that no row has any more is dropped without a word
    page.evaluate("""k => { const v = JSON.parse(localStorage.getItem(k)); v.filters = { mill: ['Mill Omega', 'Mill Beta'], status: ['Done'] }; v.saved = 'Default';
        localStorage.setItem(k, JSON.stringify(v)); delete window.LT; }""", KEY)
    open_list(page, app)
    stale = [sorted(page.evaluate(CODES)), page.inner_text(f"{T} .chips"), json.loads(page.evaluate("k => localStorage.getItem(k)", KEY))["filters"]]
    want_st = sorted(r["code"] for r in ROWS if r["mill"] == "Mill Beta" and r["status"] == "Done")
    check("Local table: a filter value kept in this browser that no row has any more (Mill Omega) is dropped without a word: no chip, no error; the "
          "values still found (Mill Beta, Status Done) kept",
          stale[0] == want_st[:5] and "Omega" not in stale[1] and "Mill: Mill Beta" in stale[1] and stale[2] == {"mill": ["Mill Beta"], "status": ["Done"]}
          and len(page.errors) == errors0, f"{stale} {want_st} {page.errors[errors0:][:3]}")
    page.evaluate("k => { const v = JSON.parse(localStorage.getItem(k)); v.filters = { band: ['lo'] }; v.saved = 'Fifty or less'; localStorage.setItem(k, JSON.stringify(v)); delete window.LT; }", KEY)
    open_list(page, app)

    # ---- ⋮ Export as shown: every row kept (not only the page drawn), in the order shown, the columns shown; the ticked rows
    page.click(f"{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col=price]")          # largest first
    drawn(page)
    page.posted.clear()
    name, frows = download(page, lambda: more_item(page, "Export CSV, as shown"))
    body = page.posted[-1] if page.posted else {}
    want_rows = [[r["code"], r["mill"], r["status"], r["price"]] for r in order(lo, "price", True)]
    page.check(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row):nth-child(1) td.pin input.cb")
    page.check(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row):nth-child(3) td.pin input.cb")
    page.posted.clear()
    tname, trows = download(page, lambda: more_item(page, "Export the 2 ticked, CSV"))
    tbody = page.posted[-1] if page.posted else {}
    shown = body.get("shown") or {}
    check("Local table: ⋮ Export CSV, as shown POSTs {shown: {fmt, name, heads, rows}} to the page's own address: every row the filter keeps in "
          "the order shown (not only the 5 drawn), the columns shown (Actions left out); the file is those rows; the 2 ticked rows export alone",
          list(body) == ["shown"] and list(shown) == ["fmt", "name", "heads", "rows"] and shown["fmt"] == "csv" and shown["name"] == "Local check"
          and shown["heads"] == ["Code", "Mill", "Status", "Price Rs/m"] and shown["rows"] == want_rows and len(want_rows) > 5
          and name.endswith(".csv") and frows[0] == shown["heads"] and len(frows) == len(want_rows) + 1
          and (tbody.get("shown") or {}).get("rows") == [want_rows[0], want_rows[2]] and (tbody.get("shown") or {}).get("name") == "Local check ticked"
          and len(trows) == 3 and len(page.errors) == errors0,
          f"{list(body)} {shown.get('heads')} {shown.get('rows')} {want_rows} {name} {frows[:2]} {tbody} {page.errors[errors0:][:3]}")

    # ---- the rows changed by the page and read again in place: the rows drawn and the ticks kept
    page.hover(f"{T} :is(.gridscroll, .ag-grid-viewport)")
    page.mouse.wheel(0, 5000)
    page.wait_for_function("([s, n]) => document.querySelectorAll(s).length >= n", arg=[f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)", min(len(lo), 10)], timeout=15000)
    n_before = page.locator(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").count()
    top = want_rows[0][0]
    page.evaluate("c => { LT_ROWS.find(r => r.code === c).mill = 'Mill Delta'; LT.refresh(); }", top)
    page.wait_for_function("([T, c]) => [...document.querySelectorAll(T + ' :is(tbody, .ag-row) td[data-col=mill]')].some(t => t.textContent === 'Mill Delta')", arg=[T, top])
    drawn(page)
    after = [page.locator(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").count(), page.locator(f"{T} :is(table, .rpag).grid :is(tbody, .ag-row) td.pin input.cb:checked").count(), page.inner_text("#selbar .n")]
    page.evaluate("c => { LT_ROWS.find(r => r.code === c).mill = 'Mill Alpha'; }", top)
    check("Local table: the page's rows changed and L.refresh(): the change is drawn in place, the rows drawn (more than one page) and the 2 ticks kept",
          n_before > 5 and after == [n_before, 2, "2"] and len(page.errors) == errors0, f"{n_before} {after} {page.errors[errors0:][:3]}")
    page.click("#selbar .clear")

    # ---- Columns: untick Mill, tick Note (hidden at first)
    page.click(f"{T} .gridwrap > .colside button")
    page.wait_for_selector(f"{T} .colpanel")
    items = page.evaluate(f"""() => [...document.querySelectorAll("{T} .colpanel label[data-col]")].map(l => [l.dataset.col, l.querySelector('input').checked])""")
    page.uncheck(f"{T} .colpanel label[data-col=mill] input")
    page.check(f"{T} .colpanel label[data-col=note] input")
    page.wait_for_timeout(300)
    cols = page.evaluate(HEADS)
    stored = json.loads(page.evaluate("k => localStorage.getItem(k)", KEY) or "{}")
    page.click(f"{T} .colpanel button:has-text('Reset to default')")
    page.wait_for_timeout(300)
    reset = page.evaluate(HEADS)
    page.keyboard.press("Escape")
    page.evaluate("() => document.querySelectorAll('.colpanel').forEach(p => p.remove())")
    check("Local table: the Columns panel lists the columns (Note unticked, hidden at first); Mill unticked goes, Note ticked comes, kept in this "
          "browser; Reset to default puts them back",
          items == [["mill", True], ["status", True], ["price", True], ["note", False], ["acts", True]] and cols == ["code", "status", "price", "note", "acts"]
          and stored.get("hidden") == ["mill"] and stored.get("shown") == ["note"] and reset == ["code", "mill", "status", "price", "acts"]
          and len(page.errors) == errors0, f"{items} {cols} {stored} {reset} {page.errors[errors0:][:3]}")

    # ---- the card view: the page's own card (its control kept), a tick box beside it, a row's own class
    page.click(f"{T} .rctool button[aria-label='Cards']")
    page.wait_for_selector(f"{T} .cards .card")
    cards = page.evaluate(f"""() => [...document.querySelectorAll("{T} .cards .card")].map(c => [c.classList.contains('rpt-own'), !!c.querySelector('.ltcard select'),
        !!c.querySelector('label.ck input.cb'), c.classList.contains('lt-done'), (c.querySelector('.ltcard b') || {{}}).textContent])""")
    page.click(f"{T} .rctool button[aria-label='List']")
    page.wait_for_selector(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)")
    want_c = order(lo, "price", True)          # all 6: the second page was drawn above
    check("Local table: the card view shows the page's own card for each row (its drop-down kept), the tick box beside it and a row's own class",
          [c[4] for c in cards] == [r["code"] for r in want_c] and all(c[0] and c[1] and c[2] for c in cards)
          and [c[3] for c in cards] == [r["status"] == "Done" for r in want_c] and len(page.errors) == errors0, f"{cards} {page.errors[errors0:][:3]}")
    page.evaluate("k => localStorage.removeItem(k)", KEY)
    page.context.close()


def phone(browser, device, app, check, cb):
    page = tab(browser, cb, device)
    open_list(page, app, fresh=True)
    errors0 = len(page.errors)
    rows = page.evaluate(f"""() => [...document.querySelectorAll("{T} .crows .crow")].map(c => [c.classList.contains('rpt-own'), (c.querySelector('.ltcard b') || {{}}).textContent,
        !!c.querySelector('label.ck input.cb'), c.getBoundingClientRect().right <= innerWidth + 1])""")
    bar = page.evaluate(SIG, f"{T} .toolbar.rctool")
    count = page.inner_text(f"{T} .chips .count")
    page.mouse.wheel(0, 20000)
    try:
        page.wait_for_function("([s, n]) => document.querySelectorAll(s).length >= n", arg=[f"{T} .crows .crow", 10], timeout=15000)
    except Exception:  # noqa: BLE001 - said by the check
        pass
    n_more = page.locator(f"{T} .crows .crow").count()
    page.evaluate("() => scrollTo(0, 0)")
    page.click(f"{T} .rctool .sfbtn")
    page.wait_for_selector(".bsheet .sfsheet")
    page.select_option(".bsheet .sfsheet select[aria-label='Sort by']", "mill")
    page.click(".bsheet button:has-text('Done')")
    page.wait_for_timeout(500)
    drawn(page)
    sorted_ = page.evaluate(f"""() => [...document.querySelectorAll("{T} .crows .crow .ltcard b")].map(b => b.textContent)""")
    want = [r["code"] for r in sorted(ROWS, key=lambda r: r["mill"])][:5]
    check("Local table on an iPhone 13: the page's own card as a compact row (the tick box beside it) inside the screen; the toolbar one row (the "
          "search, Sort and filter, ⋮); \"5 of 12 records\" under it; the reader's scroll to the end brings the next page; Sort and filter sorts by Mill",
          len(rows) == 5 and all(r[0] and r[2] and r[3] for r in rows) and [r[1] for r in rows] == [r["code"] for r in ROWS[:5]]
          and bar == ["input.search", "button.selbtn.sfbtn", "button.ib[More]"] and count == "5 of 12 records" and n_more == 10 and sorted_ == want
          and page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0 and len(page.errors) == errors0,
          f"{rows} {bar} {count!r} {n_more} {sorted_} {want} {page.errors[errors0:][:3]}")
    page.evaluate("k => localStorage.removeItem(k)", KEY)
    page.context.close()
