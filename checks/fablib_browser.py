"""The Fab library on the one table (GP, 7 Dec 2026, "One table: Right cost's"; block FE-Purchases-FabLibrary,
web/pages/purchases-fab-library.js), called from check_browser.py's section "fablib" with one line. Purchases > Fabric > Fab library's codes on RP.table (web/pages/
rightcost-table.js), Right cost's own table, a page at a time from the server. On a computer (1366 px) and an iPhone 13:
- the toolbar: Right cost's elements in Right cost's order (like search, exact search, the box, Search, "Showing X of Y
  records", cards, list, the saved views, the sort and its direction, the Filters funnel, ⋮); the header's tick box and the
  Columns rail at the right edge;
- Columns: a column unticked, one dragged to another place, both kept over a reload (localStorage rp-table:fab-library:v1);
  Reset to default puts the default back, also kept over a reload;
- like and exact search (the server asked with match=exact; a code not found said as "No Results For");
- the saved views (Default, Bought, Not bought) and a search saved under a name, kept over a reload;
- the sort: a header clicked (and again: the other way), the sort menu and its direction;
- the Filters panel with "Bought or not": the server asked, the chip, the count;
- ⋮ Export as shown (CSV and Excel: the columns shown in their order, every row the filter keeps, not only the rows loaded)
  and the ticked rows (the rows ticked, as the shown file has them);
- the card view; a phone's compact rows, the table chosen under ⋮ > Rows;
- the next page only on the reader's own scroll (a page of 20, window.RP_TABLE_PAGE_SIZE, on the 187 made-up codes).
An app of its own on the run's setup data (checks/fixtures/made_up.py, all made up). `cb` is check_browser itself."""
import collections
import csv
import io
import json
import re
import time
import urllib.parse
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

API = "/api/fab-library/search"
T = ".rpt[data-table='fab-library']"
KEY = "rp-table:fab-library:v1"
PAGE = 20
# the toolbar's children, each named by its tag, its classes (not "on") and its icon: what Right cost's and this one's share
TOOLBAR = """sel => { const t = document.querySelector(sel); if (!t) return null;
  return [...t.children].map(e => { const svg = e.querySelector(':scope > svg');
    return [e.tagName.toLowerCase() + [...e.classList].filter(c => c !== 'on').sort().map(c => '.' + c).join(''),
            svg ? svg.innerHTML.replace(/\\s+/g, ' ').trim() : '', e.getAttribute('aria-label') || '', e.querySelectorAll('button').length]; }); }"""
HEADS = """t => [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(thead th, .ag-header-cell)')].filter(x => x.dataset.col).map(x => x.textContent.replace(/[▲▼▾]/g, '').trim())"""
COLS = """t => [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(thead th, .ag-header-cell)')].map(x => x.dataset.col || (x.querySelector('input.cb') ? 'select' : ''))"""
CODES = """t => [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(tbody tr, .ag-row) td[data-col=code]')].map(x => x.textContent.trim())"""
ROWS = """t => document.querySelectorAll(t + ' :is(table, .rpag).grid :is(tbody tr, .ag-row)').length"""


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    app = cb.App(data)
    try:
        rich = cb.rich_row(app)
        with sync_playwright() as p:
            browser = rp_ui.launch(p)
            for look, size in (("1366 px", {"viewport": cb.DESK}), ("iPhone 13", p.devices["iPhone 13"])):
                phone = look == "iPhone 13"
                ctx = browser.new_context(**size, accept_downloads=True, service_workers="block")
                ctx.add_init_script(cb.INIT + f"\nwindow.RP_TABLE_PAGE_SIZE = {PAGE};")       # small pages: paging proved on the made-up codes
                page = ctx.new_page()
                page.set_default_timeout(60000)
                page.errors, page.asked = [], []
                page.on("pageerror", lambda e: page.errors.append(str(e)))
                page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in cb.IGNORE) else None)
                page.on("request", lambda r: page.asked.append(r.url))
                page.settle = lambda quiet=0.1, pg=cb.track_requests(page): cb.settle(pg, quiet)          # waits until its requests are in (10 Dec 2026)
                total = app.api(API + "?limit=1")["total"]
                if phone:
                    on_phone(page, app, look, check, total)
                else:
                    toolbar(page, app, look, check)
                    columns(page, app, look, check)
                    search(page, app, look, check, rich)
                    views(page, app, look, check, total)
                    sort(page, app, look, check)
                    filters_and_export(page, app, look, check, total)
                    cards(page, app, look, check)
                paging(page, app, look, phone, check, total)
                ctx.close()
            browser.close()
    finally:
        app.stop()


# ---------------------------------------------------------------- helpers
def asked(page):
    return [u for u in page.asked if urllib.parse.urlsplit(u).path == API]


def last_query(page):
    u = asked(page)
    return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(u[-1]).query)) if u else {}


def drawn(page):
    """The table has its answer drawn: rows (or cards, or the empty state), no grey outline, nothing loading."""
    page.wait_for_function("""t => { const e = document.querySelector(t); if (!e || e.querySelector('.skel, .rp-skel')) return false;
        if (e.querySelector('.rpt-more button[disabled]')) return false;
        return !!e.querySelector(':is(table, .rpag).grid :is(tbody tr, .ag-row), .cards .card, .crows .crow, .empty, .rp-empty, [class*=empty]'); }""", arg=T, timeout=60000)
    page.wait_for_timeout(300)


def fresh(page, app, clear=True):
    """The Fab library opened afresh (its kept view cleared unless clear=False)."""
    if clear:
        page.goto(f"{app.base}/?at={time.time()}#dashboard")
        page.evaluate("k => localStorage.removeItem(k)", KEY)
    page.asked.clear()
    page.goto(f"{app.base}/?at={time.time()}#fab-library")
    drawn(page)


def settle(page, before):
    """After a change: the page has asked the server again and drawn the answer."""
    for _ in range(200):
        if len(asked(page)) > before:
            break
        page.wait_for_timeout(100)
    drawn(page)


def act(page, fn):
    """Do something that asks the server again, and wait for its answer drawn."""
    before = len(asked(page))
    fn()
    settle(page, before)


def more_menu(page, label, phone=False):
    page.click(f"{T} .rctool button[aria-label='More']")
    page.click((".bsheet .menu" if phone else ".menu") + f" :is(button, wa-dropdown-item):has-text('{label}')")


def read_file(dl):
    raw = open(dl.path(), "rb").read()
    if dl.suggested_filename.endswith(".csv"):
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    else:
        import openpyxl
        ws = openpyxl.load_workbook(io.BytesIO(raw), read_only=True).worksheets[0]
        rows = [["" if v is None else v for v in r] for r in ws.iter_rows(values_only=True)]
    return dl.suggested_filename, rows[0] if rows else [], rows[1:]


def download(page, opener):
    with page.expect_download(timeout=120000) as dl:
        opener()
    return read_file(dl.value)


def text(v):
    return re.sub(r"\s+", " ", str(v if v is not None else "")).strip()


# ---------------------------------------------------------------- the toolbar, the header's tick box, the Columns rail
def toolbar(page, app, look, check):
    page.goto(f"{app.base}/?at={time.time()}#rightcost")
    page.wait_for_selector(".rctool .count", timeout=120000)
    page.evaluate("setView('list')")
    page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
    # Right cost's own refresh button by its count (GP, 17 Dec 2026) is Right cost's alone: the shared toolbar is the rest
    rc = [x for x in (page.evaluate(TOOLBAR, ".rctool") or []) if "rc-refresh" not in str(x)]
    fresh(page, app)
    errors0 = len(page.errors)
    fl = page.evaluate(TOOLBAR, f"{T} .rctool")
    # the page's sub-tab switch (Fabric list · Fabric group; GP, 17 Dec 2026) first, at the toolbar's left: the page's own, not the
    # shared toolbar's; the rest element for element Right cost's
    sw, fl = fl[:1], fl[1:]
    names = [x[0] for x in fl]
    labels = [x[2] for x in fl]
    want = ["button.ib", "button.ib", "span.vdiv", "input.search", "button.ib", "span.count", "span.spacer", "button.ib", "button.ib",
            "button.selbtn", "span", "button.ib", "button.ib"]
    check(f"Fab library ({look}): the toolbar is Right cost's, element for element in Right cost's order (like search, exact search, the "
          "box, Search, \"Showing X of Y records\", cards, list, the saved views, the sort and its direction, the Filters funnel, ⋮)",
          sw and "subseg" in sw[0][0].split(".") and sw[0][2] == "Fabric" and names == want and labels[4] == "Search" and labels[7:9] == ["Cards", "List"] and labels[11:] == ["Filters", "More"]
          and [x[:2] + [x[3]] for x in fl] == [x[:2] + [x[3]] for x in rc] and len(page.errors) == errors0,
          f"\n   switch {sw}\n   Fab library {[(x[0], x[2]) for x in fl]}\n   Right cost  {[(x[0], x[2]) for x in rc]} {page.errors[errors0:][:3]}")
    count = page.inner_text(f"{T} .rctool .count")
    total = app.api(API + "?limit=1")["total"]
    bar = page.evaluate("""t => ({ saved: document.querySelector(t + ' .rctool .selbtn').textContent, sort: document.querySelector(t + ' .rctool [aria-label^="Sort by"]').textContent })""", T)
    check(f"Fab library ({look}): \"Showing {PAGE} of {total} records\" (a page of {PAGE}), the saved view Default, sorted by Purchases",
          count == f"Showing {PAGE} of {total} records" and bar["saved"].startswith("Default") and bar["sort"].startswith("Purchases"), f"{count!r} {bar}")
    cols = page.evaluate(COLS, T)
    head = page.evaluate("t => { const th = document.querySelector(t + ' :is(table, .rpag).grid :is(thead th, .ag-header-cell)'); return !!th && (th.classList.contains('pin') || !!th.closest('.ag-grid-pinned-left-cells')) && !!th.querySelector('input.cb[aria-label=\"Select all loaded rows\"]'); }", T)
    rail = page.locator(f"{T} .gridwrap > .colside button:has-text('Columns')").count()
    check(f"Fab library ({look}): the column header starts with the select tick box (pinned), then the Fabric code (pinned); the default "
          "columns; the Columns rail at the table's right edge",
          head and cols == ["select", "code", "construction", "product", "group", "bought"] and rail == 1
          and page.evaluate("t => [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(thead th.pin, .ag-grid-pinned-left-cells .ag-header-cell)')].length", T) == 2, f"{cols} {head} {rail}")
    # the old table is gone
    check(f"Fab library ({look}): the old table tool's toolbar and table are gone (no .rpg)", page.locator(".main .libfound .rpg, .main .rpg-bar").count() == 0)


# ---------------------------------------------------------------- Columns: tick, drag, Reset to default; kept over a reload
def columns(page, app, look, check):
    fresh(page, app)
    errors0 = len(page.errors)
    page.click(f"{T} .colside button")
    page.wait_for_selector(f"{T} .colpanel")
    items = page.evaluate("() => [...document.querySelectorAll('.colpanel label[data-col]')].map(l => [l.dataset.col, l.querySelector('input').checked])")
    page.locator(".colpanel label[data-col='product'] input").uncheck()
    page.wait_for_timeout(200)
    page.locator(".colpanel label[data-col='lines'] input").check()
    page.wait_for_timeout(200)
    page.drag_and_drop(".colpanel label[data-col='bought']", ".colpanel label[data-col='construction']")
    page.wait_for_timeout(400)
    now = page.evaluate(COLS, T)
    kept = json.loads(page.evaluate("k => localStorage.getItem(k)", KEY) or "{}")
    page.reload()
    drawn(page)
    after = page.evaluate(COLS, T)
    want = ["select", "code", "bought", "construction", "group", "lines"]
    check(f"Fab library ({look}): the Columns panel lists every column but the pinned (ticked as shown; the hidden-at-first unticked); "
          "unticking Product hides it, ticking Lines bought shows it, dragging Purchases onto Construction moves it there; kept in this "
          f"browser ({KEY}) and over a reload",
          [i[0] for i in items] == ["construction", "product", "group", "bought", "lines", "bought_metres", "last_price", "last"]
          and [i[1] for i in items] == [True, True, True, True, False, False, False, False]
          and now == want and after == want and "product" in kept.get("hidden", []) and "lines" in kept.get("shown", []) and kept.get("v") == 1
          and len(page.errors) == errors0, f"{items} {now} {after} {kept} {page.errors[errors0:][:3]}")
    page.click(f"{T} .colside button")
    page.wait_for_selector(f"{T} .colpanel")
    page.click(".colpanel button:has-text('Reset to default')")
    page.wait_for_timeout(400)
    reset = page.evaluate(COLS, T)
    undo = page.locator("#toast button:has-text('Undo')").count()
    page.reload()
    drawn(page)
    check(f"Fab library ({look}): Reset to default puts back the default columns in their order (with Undo offered), and a reload keeps them",
          reset == page.evaluate(COLS, T) == ["select", "code", "construction", "product", "group", "bought"] and undo == 1 and len(page.errors) == errors0,
          f"{reset} {page.evaluate(COLS, T)} undo {undo}")


# ---------------------------------------------------------------- like and exact search
def search(page, app, look, check, rich):
    fresh(page, app)
    errors0 = len(page.errors)
    code = rich["code"]
    # the longest start of the code that more than one code has (MUPD02 on the made-up list): like finds them all, exact none
    # the start of a code (six characters) the most codes share, short of all (MUPD02 on the made-up list): like finds them all,
    # exact none
    every = [r["code"] for r in app.api(API + "?limit=500")["results"]]
    starts = collections.Counter(c[:6] for c in every)
    part = max((k for k in starts if 1 < starts[k] < len(every)), key=lambda k: (starts[k], k))
    box = f"{T} .rctool input.search"

    def run(words, mode):
        page.fill(box, words)
        act(page, lambda: page.click(f"{T} .rctool button[aria-label='{'Search: the code or its construction contains the words' if mode == 'like' else 'Exact search: the fabric code is one of those typed'}']"))
    run(part, "like")
    q1, n1 = last_query(page), app.api(API + "?" + urllib.parse.urlencode({"q": part, "limit": 1}))["total"]
    codes1 = page.evaluate(CODES, T)
    count1 = page.inner_text(f"{T} .rctool .count")
    run(part, "exact")
    q2 = last_query(page)
    empty2 = page.locator(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").count() == 0 and "No records to view" in page.inner_text(T)
    chip2 = page.locator(f"{T} .chips .chip.bad", has_text=f"No Results For: {part}").count()
    run(f"{code.lower()}, NOSUCHCODE1", "exact")
    codes3 = page.evaluate(CODES, T)
    chip3 = [x.strip() for x in page.locator(f"{T} .chips .chip").all_inner_texts()]
    check(f"Fab library ({look}): like search ({part}) asks the server with match like and shows every code containing it "
          f"({n1}); exact search of the same words finds nothing (no code is exactly that) and says \"No Results For\"; an exact search "
          "of a code in small letters and a made-up one finds the one and says the other",
          q1.get("q") == part and q1.get("match", "like") == "like" and n1 > 1 and len(codes1) == min(n1, PAGE) and all(part in c for c in codes1)
          and re.search(rf"\b{min(n1, PAGE)} of {n1} records|^{n1} records|^1 record", count1.replace(",", "")) is not None
          and q2.get("match") == "exact" and empty2 and chip2 == 1 and codes3 == [code] and any("No Results For: NOSUCHCODE1" in c for c in chip3)
          and page.locator(f"{T} .rctool .chip", has_text="Exact:").count() == 1 and len(page.errors) == errors0,
          f"{q1} {n1} {codes1[:4]} {count1!r}; {q2} empty {empty2} chip {chip2}; {codes3} {chip3} {page.errors[errors0:][:3]}")
    # the search's chip clears it
    act(page, lambda: page.click(f"{T} .rctool .chip button"))
    check(f"Fab library ({look}): the search's ✕ clears it (every code again)", last_query(page).get("q", "") == "" and page.input_value(box) == "",
          str(last_query(page)))


# ---------------------------------------------------------------- the saved views; a search saved under a name
def views(page, app, look, check, total):
    fresh(page, app)
    errors0 = len(page.errors)
    saved = f"{T} .rctool .selbtn[aria-haspopup=menu]:not([aria-label])"
    page.click(saved)
    offered = [x.strip() for x in page.locator(rp_ui.MENU_ITEM).all_inner_texts()]
    act(page, lambda: page.click(".menu :is(button, wa-dropdown-item):has-text('Not bought')"))
    q = last_query(page)
    nb = app.api(API + "?bought=no&limit=1")["total"]
    # the codes not bought (a code with only orders in no figure counts as not bought: said in its cell), the server's
    rows_ok = page.evaluate(CODES, T) == [r["code"] for r in app.api(API + f"?bought=no&limit={PAGE}")["results"]] and all(
        not (r["bought"] or {}).get("lines") for r in app.api(API + f"?bought=no&limit={PAGE}")["results"])
    name = page.inner_text(saved)
    count = page.inner_text(f"{T} .rctool .count")
    page.click(saved)
    act(page, lambda: page.click(".menu :is(button, wa-dropdown-item):has-text('Default')"))
    q0 = last_query(page)
    check(f"Fab library ({look}): the saved views (Default, Bought, Not bought): Not bought asks the server for bought=no, shows only "
          f"codes not bought ({nb}) and is named on its button; Default asks for every code again",
          offered[:3] == ["Default", "Bought", "Not bought"] and q.get("bought") == "no" and rows_ok and name.startswith("Not bought")
          and str(min(nb, PAGE)) + " of " + f"{nb:,}" in count and "bought" not in q0 and page.inner_text(saved).startswith("Default") and len(page.errors) == errors0,
          f"{offered} {q} {rows_ok} {name!r} {count!r} {q0} {page.errors[errors0:][:3]}")
    # a filter and a search saved under a name: in the list of saved views, kept over a reload
    page.fill(f"{T} .rctool input.search", "Twill")
    act(page, lambda: page.press(f"{T} .rctool input.search", "Enter"))
    page.click(f"{T} .chips .chiplink:has-text('Save this search')")
    page.fill(".dialog input, [role=dialog] input", "Twills")
    page.click("[role=dialog] .btn.fill, .dialog .btn.fill")
    page.wait_for_timeout(300)
    page.goto(f"{app.base}/?at={time.time()}#fab-library")
    drawn(page)
    page.click(saved)
    after = [x.strip() for x in page.locator(rp_ui.MENU_ITEM).all_inner_texts()]
    page.keyboard.press("Escape")
    act(page, lambda: (page.click(saved), page.click(".menu :is(button, wa-dropdown-item):has-text('Default')")))
    page.click(saved)
    act(page, lambda: page.click(".menu :is(button, wa-dropdown-item):has-text('Twills')"))
    q2 = last_query(page)
    check(f"Fab library ({look}): a search saved under a name (Save this search) is offered among the saved views after a reload, and "
          "choosing it asks for that search again", "Twills" in after and q2.get("q") == "Twill" and page.input_value(f"{T} .rctool input.search") == "Twill"
          and len(page.errors) == errors0, f"{after} {q2} {page.errors[errors0:][:3]}")


# ---------------------------------------------------------------- the sort
def sort(page, app, look, check):
    fresh(page, app)
    errors0 = len(page.errors)
    act(page, lambda: page.click(f"{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col='code']"))
    q1, aria1, codes1 = last_query(page), page.get_attribute(f"{T} :is(th, .ag-header-cell)[data-col='code']", "aria-sort"), page.evaluate(CODES, T)
    want1 = [r["code"] for r in app.api(API + f"?sort=code&dir=asc&limit={PAGE}")["results"]]
    act(page, lambda: page.click(f"{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col='code']"))
    q2, aria2, codes2 = last_query(page), page.get_attribute(f"{T} :is(th, .ag-header-cell)[data-col='code']", "aria-sort"), page.evaluate(CODES, T)
    want2 = [r["code"] for r in app.api(API + f"?sort=code&dir=desc&limit={PAGE}")["results"]]
    unsortable = page.evaluate("t => (document.querySelector(t + \" :is(th, .ag-header-cell)[data-col='construction']\") || {}).getAttribute('aria-sort')", T)
    n = len(asked(page))
    page.click(f"{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col='construction']")
    page.wait_for_timeout(600)
    still = len(asked(page)) == n
    check(f"Fab library ({look}): a click on the Fabric code header sorts by it on the server, A to Z (aria-sort ascending, the rows the server's), "
          "a second click Z to A; a column the server cannot sort by does nothing",
          q1.get("sort") == "code" and q1.get("dir") == "asc" and aria1 == "ascending" and codes1 == want1 and q2.get("dir") == "desc" and aria2 == "descending"
          and codes2 == want2 and unsortable is None and still and len(page.errors) == errors0, f"{q1} {aria1} {q2} {aria2} {codes1[:3]} {want1[:3]} {page.errors[errors0:][:3]}")
    # the toolbar's sort menu and its direction
    page.click(f"{T} .rctool button[aria-label^='Sort by']")
    offered = [x.strip() for x in page.locator(rp_ui.MENU_ITEM).all_inner_texts()]
    act(page, lambda: page.click(".menu :is(button, wa-dropdown-item):has-text('Purchases')"))
    q3 = last_query(page)
    act(page, lambda: page.click(f"{T} .rctool button[aria-label^='Sort by'] >> xpath=preceding-sibling::button"))
    q4 = last_query(page)
    page.reload()
    drawn(page)
    q5 = last_query(page)
    check(f"Fab library ({look}): the sort menu offers the columns the server sorts by (Fabric code, Purchases); Purchases sorts bought first, "
          "the direction button turns it round, and the sort is kept over a reload",
          offered == ["Fabric code", "Purchases"] and q3.get("sort") == "bought" and q3.get("dir") == "desc" and q4.get("sort") == "bought" and q4.get("dir") == "asc"
          and q5.get("sort") == "bought" and q5.get("dir") == "asc" and len(page.errors) == errors0, f"{offered} {q3} {q4} {q5}")


# ---------------------------------------------------------------- the Filters panel (Bought or not); ⋮ export as shown and the ticked rows
def filters_and_export(page, app, look, check, total):
    fresh(page, app)
    errors0 = len(page.errors)
    page.click(f"{T} .rctool button[aria-label='Filters']")
    page.wait_for_selector("#drawer:not([hidden]) .attr[data-attr='bought']")
    attrs = page.evaluate("() => [...document.querySelectorAll('#drawer .attr')].map(a => a.querySelector('button').textContent.replace(/[›⌄]/g, '').trim())")
    page.click("#drawer .attr[data-attr='bought'] > button")
    vals = page.evaluate("() => [...document.querySelectorAll('#drawer .attr[data-attr=bought] label')].map(l => l.textContent.trim())")
    page.check("#drawer .attr[data-attr='bought'] input[value='yes']")
    act(page, lambda: page.click("#drawer .ft button:has-text('Apply')"))
    q = last_query(page)
    yes = app.api(API + "?bought=yes&limit=1")["total"]
    chip = [x.strip() for x in page.locator(f"{T} .chips .chip").all_inner_texts()]
    dot = page.locator(f"{T} .rctool button[aria-label='Filters'] .dot").count()
    count = page.inner_text(f"{T} .rctool .count")
    rows_ok = page.evaluate("t => [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(tbody tr, .ag-row) td[data-col=bought]')].every(x => x.textContent.trim() !== 'Not bought')", T)
    check(f"Fab library ({look}): the Filters panel holds \"Bought or not\" (Bought, Not bought); Bought applied asks the server for bought=yes, "
          f"says so in a chip and a dot on the funnel, and counts the server's total ({yes} of {total})",
          attrs == ["Bought or not"] and vals == ["Bought", "Not bought"] and q.get("bought") == "yes" and any(c.startswith("Bought or not: Bought") for c in chip)
          and dot == 1 and count == f"Showing {min(PAGE, yes)} of {yes} records" and rows_ok and 0 < yes < total and len(page.errors) == errors0,
          f"{attrs} {vals} {q} {chip} dot {dot} {count!r} {page.errors[errors0:][:3]}")
    # Lines bought shown too, then the file as shown: the columns shown in order, every code the filter keeps (not only the
    # PAGE loaded), in the order shown
    page.click(f"{T} .colside button")
    page.locator(".colpanel label[data-col='lines'] input").check()
    page.click(".colpanel button[aria-label='Close']")
    heads = page.evaluate(HEADS, T)
    first = page.evaluate(CODES, T)
    files = {}
    for fmt, label in (("csv", "Export CSV, as shown"), ("xlsx", "Export Excel, as shown")):
        name, fh, frows = download(page, lambda: more_menu(page, label))
        files[fmt] = (fh, frows)
        got = [text(r[0]) for r in frows[:len(first)]]
        check(f"Fab library ({look}): ⋮ {label}: a .{fmt} file whose headings are the columns shown, in their order, with every code the filter "
              f"keeps ({yes}, not only the {PAGE} loaded), in the order shown",
              name.endswith("." + fmt) and [text(x) for x in fh] == heads and len(frows) == yes and got == first,
              f"{name} {fh} vs {heads}; {len(frows)} rows vs {yes}; {got[:3]} vs {first[:3]}")
    # three rows ticked: ⋮ and the selection bar; the file of the ticked rows has those rows as the shown file has them
    boxes = page.locator(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row) td input.cb")
    for i in (0, 2, 4):
        boxes.nth(i).check()
    picked = [first[i] for i in (0, 2, 4)]
    bar = page.inner_text("#selbar .n") if page.locator("#selbar:not([hidden])").count() else ""
    page.click(f"{T} .rctool button[aria-label='More']")
    menu = [x.strip() for x in page.locator(rp_ui.MENU_ITEM).all_inner_texts()]
    page.keyboard.press("Escape")
    page.click("body", position={"x": 5, "y": 5})
    shown = {text(r[0]): [text(v) for v in r] for r in files["csv"][1]}
    for fmt in ("csv", "xlsx"):
        name, fh, frows = download(page, lambda: more_menu(page, f"Export the 3 ticked, {'CSV' if fmt == 'csv' else 'Excel'}"))
        rows = [[text(v) for v in r] for r in frows]
        same = all(shown.get(r[0]) == r for r in rows) if fmt == "csv" else all(shown.get(r[0], [None])[0] == r[0] for r in rows)
        check(f"Fab library ({look}): three rows ticked, the selection bar says 3 and ⋮ offers them; ⋮ Export the 3 ticked, {fmt.upper()}: "
              "the columns shown and the three codes, each row as the file as shown has it",
              bar == "3" and f"Export the 3 ticked, {'CSV' if fmt == 'csv' else 'Excel'}" in menu and name.endswith("." + fmt)
              and [text(x) for x in fh] == heads and [r[0] for r in rows] == picked and same and len(page.errors) == errors0,
              f"{bar!r} {menu} {name} {fh} {rows} {page.errors[errors0:][:3]}")
    page.click("#selbar .clear")


# ---------------------------------------------------------------- the card view
def cards(page, app, look, check):
    fresh(page, app)
    errors0 = len(page.errors)
    codes = page.evaluate(CODES, T)
    page.click(f"{T} .rctool button[aria-label='Cards']")
    page.wait_for_selector(f"{T} .cards .card")
    got = page.evaluate("t => [...document.querySelectorAll(t + ' .cards .card .ctop .code')].map(b => b.textContent.trim())", T)
    slider = page.locator(f"{T} .rctool input.slider").count()
    figs = page.evaluate("t => [...document.querySelectorAll(t + ' .cards .card:first-child .mv small')].map(s => s.textContent)", T)
    page.reload()
    drawn(page)
    kept = page.locator(f"{T} .cards .card").count()
    page.click(f"{T} .cards .card:first-child .ctop .code")
    page.wait_for_function("c => (document.querySelector('.main .dhead h1') || {}).textContent === c", arg=codes[0])
    page.goto(f"{app.base}/?at={time.time()}#fab-library")
    drawn(page)
    page.click(f"{T} .rctool button[aria-label='List']")
    page.wait_for_selector(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)")
    check(f"Fab library ({look}): the card view shows the same codes as cards (with the size slider and the figures Fab group, Lines bought, "
          "Metres, Last Rs/m), is kept over a reload, a card's code opens the code's page; the list view again",
          got == codes and slider == 1 and figs == ["Fab group", "Lines bought", "Metres", "Last Rs/m"] and kept == len(codes) and len(page.errors) == errors0,
          f"{got[:3]} {codes[:3]} slider {slider} {figs} kept {kept} {page.errors[errors0:][:3]}")


# ---------------------------------------------------------------- a phone
def on_phone(page, app, look, check, total):
    fresh(page, app)
    errors0 = len(page.errors)
    bar = page.evaluate(TOOLBAR, f"{T} .rctool")
    crows = page.locator(f"{T} .crows .crow").count()
    inside = page.evaluate("t => [...document.querySelectorAll(t + ' .crows .crow')].every(c => c.getBoundingClientRect().right <= innerWidth + 1)", T)
    sideways = page.evaluate("document.documentElement.scrollWidth - innerWidth")
    count = page.inner_text(f"{T} .chips .count")
    check(f"Fab library ({look}): Right cost's phone toolbar after the page's sub-tab switch (the switch, the search, Sort and filter, ⋮; GP, 17 Dec 2026), the count under it, the codes as compact rows "
          "inside the screen, the page not scrolling sideways",
          len(bar) == 4 and "subseg" in bar[0][0].split(".") and [x[0] for x in bar[1:]] == ["input.search", "button.selbtn.sfbtn", "button.ib"] and crows == PAGE and inside and sideways <= 1
          and count == f"{PAGE} of {total} records" and len(page.errors) == errors0, f"{bar} {crows} {inside} {sideways} {count!r} {page.errors[errors0:][:3]}")
    # Sort and filter: the sort, then the filter (the bottom sheet)
    page.click(f"{T} .rctool .sfbtn")
    page.wait_for_selector(".bsheet .sfsheet")
    act(page, lambda: page.select_option(".bsheet .sfsheet select[aria-label='Sort by']", "code"))
    q1 = last_query(page)
    page.click(".bsheet .sfsheet button:has-text('Filter the rows')")
    page.wait_for_selector("#drawer:not([hidden]) .attr[data-attr='bought']")
    page.click("#drawer .attr[data-attr='bought'] > button")
    page.check("#drawer .attr[data-attr='bought'] input[value='no']")
    act(page, lambda: page.click("#drawer .ft button:has-text('Apply')"))
    q2 = last_query(page)
    nb = app.api(API + "?bought=no&limit=1")["total"]
    count2 = page.inner_text(f"{T} .chips .count")
    check(f"Fab library ({look}): Sort and filter sorts by the code on the server, and the Filters sheet's Not bought asks for bought=no and counts it",
          q1.get("sort") == "code" and q1.get("dir") == "asc" and q2.get("bought") == "no" and q2.get("sort") == "code" and count2 == f"{min(PAGE, nb)} of {nb} records"
          and len(page.errors) == errors0, f"{q1} {q2} {count2!r} {page.errors[errors0:][:3]}")
    # ⋮ > Rows > Table: the table, only the code pinned
    more_menu(page, "Table", phone=True)
    page.wait_for_selector(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)")
    pins = page.evaluate("t => [...document.querySelectorAll(t + ' .gridhead :is(th.pin, .ag-grid-pinned-left-cells .ag-header-cell), ' + t + ' :is(table, .rpag).grid :is(thead th.pin, .ag-grid-pinned-left-cells .ag-header-cell)')].map(x => x.dataset.col || 'select')", T)
    page.reload()
    drawn(page)
    kept = page.locator(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").count()
    check(f"Fab library ({look}): ⋮ > Rows > Table shows the table with only the Fabric code pinned, kept over a reload",
          pins == ["code"] and kept == min(PAGE, nb) and len(page.errors) == errors0, f"{pins} {kept} {page.errors[errors0:][:3]}")
    page.evaluate("k => localStorage.removeItem(k)", KEY)


# ---------------------------------------------------------------- the next page: the reader's own scroll only
def paging(page, app, look, phone, check, total):
    fresh(page, app)
    errors0 = len(page.errors)
    rows_at = f"{T} " + (".crows .crow" if phone else ":is(table, .rpag).grid :is(tbody tr, .ag-row)")
    page.settle(0.6)          # its requests in, then 0.6 s with none (was a fixed 2.5 s)
    first = [len(asked(page)), page.locator(rows_at).count()]
    page.evaluate("s => { document.querySelector(s).dataset.mark = 'kept'; }", rows_at)
    # a scroll made by the page itself (not the reader): nothing asked
    page.evaluate("t => { const sc = document.querySelector(t + ' :is(.gridscroll, .ag-grid-viewport)'); if (sc && getComputedStyle(sc).overflowY !== 'hidden') sc.scrollTop = 1e9; else document.querySelector(t + ' .rpt-more').scrollIntoView(); }", T)
    page.settle(0.6)          # its requests in, then 0.6 s with none (was a fixed 2.5 s)
    by_page = len(asked(page))
    # the reader's own wheel, a little at a time (as a reader scrolls), until the next page came
    if not phone:
        page.evaluate("t => { document.querySelector(t + ' :is(.gridscroll, .ag-grid-viewport)').scrollTop = 0; }", T)
        page.hover(f"{T} :is(.gridscroll, .ag-grid-viewport)")
    else:
        page.evaluate("() => scrollTo(0, 0)")
        page.mouse.move(200, 400)
    for _ in range(80):
        page.mouse.wheel(0, 250)
        page.wait_for_timeout(120)
        if page.locator(rows_at).count() > PAGE:
            break
    page.settle(0.6)          # its requests in, then 0.6 s with none (was a fixed 2.5 s)
    second = [len(asked(page)), page.locator(rows_at).count()]
    kept = page.evaluate("s => (document.querySelector(s) || {dataset: {}}).dataset.mark === 'kept'", rows_at)
    offsets = [dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(u).query)).get("offset") for u in asked(page)]
    count = page.inner_text(f"{T} " + (".chips .count" if phone else ".rctool .count"))
    check(f"Fab library ({look}): opened and left alone, only the first page is asked for ({PAGE} of {total}); a scroll made by the page asks for "
          f"nothing; the reader's own scroll to the end asks for the next {PAGE} once, added under the rows shown (nothing drawn again), the count "
          "follows",
          first == [1, PAGE] and by_page == 1 and second == [2, 2 * PAGE] and kept and offsets == ["0", str(PAGE)]
          and count.endswith(f"{2 * PAGE} of {total} records") and len(page.errors) == errors0,
          f"first {first}, by the page {by_page}, after the reader's scroll {second}, kept {kept}, offsets {offsets}, {count!r} {page.errors[errors0:][:3]}")
