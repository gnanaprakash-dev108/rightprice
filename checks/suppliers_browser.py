"""The Supplier list on Right cost's table (part F3-C, GP 7 Dec 2026, "One table: Right cost's"): check_browser.py's section
"suppliers", called with one line. On a computer (1280 px) and an iPhone 13, on the made-up purchases the run's setup loaded
(checks/fixtures/made_up.py), with pages of 5 rows (window.RP_TABLE_PAGE_SIZE) so the next page is proved on the small data:
the toolbar's pieces in the order of Right cost's own; the header's tick box and the Columns rail; nothing cut short at
1280 px (the band bar's words whole); the next page on the reader's own scroll only; the sort (a header, the sort menu and
its direction); like and exact search (exact: the whole name); the saved views, kept over a reload, and a search saved
under a name; the Filters panel with Against its band; ⋮ Export as shown (CSV, Excel) and the ticked rows (the file is what
is shown); Columns (tick, drag, Reset to default) kept over a reload; the card view; a damaged saved view; a phone's rows,
its Sort and filter sheet, its Detailed cards and its table. `cb` is check_browser itself (its App, INIT, IGNORE)."""
import csv
import io
import json
import re
import time
import urllib.parse
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

T = ".rpt[data-table='suppliers']"
KEY = "rp-table:suppliers:v1"
API = "/api/suppliers"
# a toolbar's pieces in order: each child's tag and classes (not "on"), and the names of the buttons both lists share
SIG = """sel => { const t = document.querySelector(sel); return t ? [...t.children].map(e => e.tagName.toLowerCase() + '.' + [...e.classList].filter(c => c !== 'on').join('.')
  + (['Cards', 'List', 'Filters', 'More', 'Search'].includes(e.getAttribute('aria-label')) ? '[' + e.getAttribute('aria-label') + ']' : '')
  + (e.tagName === 'SPAN' && e.querySelector('button') ? '(' + [...e.querySelectorAll('button')].map(b => b.getAttribute('aria-haspopup') || 'flip').join(',') + ')' : '')) : null; }"""
# what can be cut short in the table: a cell, a name, a header's two lines, a band's words (scrolled past or hidden)
CUT = """sel => [...document.querySelectorAll(`${sel} :is(table, .rpag).suptab :is(th, .ag-header-cell)[data-col], ${sel} :is(table, .rpag).suptab td, ${sel} .rpag.suptab .rpag-in, ${sel} :is(table, .rpag).suptab td .code, ${sel} :is(table, .rpag).suptab :is(th, .ag-header-cell) .hl, ${sel} :is(table, .rpag).suptab .bb-words > span`)]
  .filter(e => e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1
    || (e.closest('td') && e.getBoundingClientRect().right > (e.closest('.rpag-in') || e.closest('td')).getBoundingClientRect().right + 1))
  .map(e => (e.dataset.col || e.className || e.tagName) + ': ' + e.textContent.slice(0, 40))"""
HEADS = f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).suptab :is(thead th, .ag-header-cell)[data-col]")].map(t => t.textContent.replace(/[▲▼]/g, '').trim())"""
COLS = f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).suptab :is(thead th, .ag-header-cell)[data-col]")].map(t => t.dataset.col)"""
NAMES = f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).suptab :is(tbody, .ag-row) td[data-col=name] .code")].map(t => t.textContent.trim())"""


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
    ctx = browser.new_context(**size, accept_downloads=True, service_workers="block")      # the app's worker would answer from its cache
    ctx.add_init_script(cb.INIT + "\nwindow.RP_TABLE_PAGE_SIZE = 5;")      # pages of 5: the next page proved on the 6 made-up mills
    page = ctx.new_page()
    page.set_default_timeout(60000)
    page.errors, page.asked = [], []
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in cb.IGNORE) else None)
    page.on("request", lambda r: page.asked.append(r.url) if urllib.parse.urlsplit(r.url).path == API else None)
    return page


def drawn(page):
    page.wait_for_function("""T => typeof supList !== 'undefined' && supList.L && supList.L.loaded && !supList.L.loading && !!document.querySelector(T)
        && !document.querySelector(T + ' .skel') && !!document.querySelector(T + ' :is(tbody tr, .ag-row), ' + T + ' .card, ' + T + ' .crow, ' + T + ' .estate')""", arg=T)
    page.wait_for_timeout(300)


def open_list(page, app, fresh=False):
    if fresh:
        page.goto(f"{app.base}/?at={time.time()}#dashboard")
        page.wait_for_load_state("networkidle")          # Home's own requests for the mills done before counting (dec11 C15: AG Grid loads with Home's lists now)
        page.evaluate("k => localStorage.removeItem(k)", KEY)
    page.asked.clear()
    page.goto(f"{app.base}/?at={time.time()}#suppliers")
    drawn(page)


def changed(page, before):
    """After a change: the page has asked the server again and drawn the answer; the query it asked and the answer."""
    for _ in range(200):
        if len(page.asked) > before:
            break
        page.wait_for_timeout(100)
    drawn(page)
    return last(page)


def last(page):
    if not page.asked:
        return {}, None
    u = urllib.parse.urlsplit(page.asked[-1])
    return dict(urllib.parse.parse_qsl(u.query)), u


def server(app, **q):
    return app.api(API + "?" + urllib.parse.urlencode(dict(q, limit=500)))


def download(page, opener):
    """The file the page saves (CSV or Excel), read into its name, headings and rows."""
    with page.expect_download(timeout=120000) as dl:
        opener()
    raw = open(dl.value.path(), "rb").read()
    name = dl.value.suggested_filename
    if name.endswith(".csv"):
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    else:
        import openpyxl
        ws = openpyxl.load_workbook(io.BytesIO(raw), read_only=True).worksheets[0]
        rows = [["" if v is None else v for v in r] for r in ws.iter_rows(values_only=True)]
    return name, (rows[0] if rows else []), rows[1:]


def more_item(page, text, phone=False):
    page.click(f"{T} .rctool button[aria-label='More']")
    page.click((".bsheet .menu" if phone else ".menu") + f" :is(button, wa-dropdown-item):has-text('{text}')")


def saved_menu(page, name):
    page.click(f"{T} .rctool .selbtn[aria-haspopup='menu']:not([aria-label^='Sort by'])")
    page.click(f".menu :is(button, wa-dropdown-item):text-is('{name}')")


def saved_name(page):
    """The saved view's name on its button (without the ▾)."""
    return page.inner_text(f"{T} .rctool .selbtn[aria-haspopup='menu']:not([aria-label^='Sort by'])").replace("▾", "").strip()


def desk(browser, app, check, cb):
    page = tab(browser, cb, {"viewport": {"width": 1280, "height": 800}})
    every = server(app, sort="bought", dir="desc")
    total, mills = every["total"], every["suppliers"]

    # ---- the toolbar: Right cost's pieces in Right cost's order (each list in its list view)
    page.goto(f"{app.base}/?at={time.time()}#rightcost")
    page.wait_for_selector(".main .toolbar.rctool #search")
    page.wait_for_selector(".main .toolbar.rctool .count")          # the costings read (the count shows once they are)
    page.evaluate("() => { if (typeof setView === 'function') setView('list'); }")
    page.wait_for_timeout(300)
    # Right cost's own refresh button by its count (GP, 17 Dec 2026) is Right cost's alone: the shared toolbar is the rest
    rc = [x for x in (page.evaluate(SIG, ".main .toolbar.rctool:has(#search)") or []) if "rc-refresh" not in str(x)]
    open_list(page, app, fresh=True)
    errors0 = len(page.errors)
    sp = page.evaluate(SIG, f"{T} .toolbar.rctool")
    head = page.evaluate(f"""() => ({{ tick: !!document.querySelector("{T} :is(table, .rpag).grid.rc.suptab :is(thead th.pin, .ag-grid-pinned-left-cells .ag-header-cell) input.cb[aria-label='Select all loaded rows']"),
        first: (document.querySelector("{T} :is(table, .rpag).suptab :is(thead th, .ag-header-cell)") || {{}}).dataset ? !document.querySelector("{T} :is(table, .rpag).suptab :is(thead th, .ag-header-cell)").dataset.col : false,
        rail: !!document.querySelector("{T} .gridwrap > .colside button"), pinned: [...document.querySelectorAll("{T} :is(table, .rpag).suptab :is(thead th.pin, .ag-grid-pinned-left-cells .ag-header-cell)")].map(t => t.dataset.col || 'select'),
        boxes: document.querySelectorAll("{T} :is(table, .rpag).suptab :is(tbody, .ag-row) td.pin input.cb").length, rows: document.querySelectorAll("{T} :is(table, .rpag).suptab :is(tbody tr, .ag-row)").length,
        old: !!document.querySelector('.rpg, .rpg-bar, :is(table.rpg-t, .rpag.rpg-ag), .supscroll, .supcards') }})""")
    want_sig = ["button.ib", "button.ib", "span.vdiv", "input.search", "button.ib[Search]", "span.count", "span.spacer", "button.ib[Cards]", "button.ib[List]",
                "button.selbtn", "span.(flip,menu)", "button.ib[Filters]", "button.ib[More]"]
    check("Suppliers F3-C at 1280 px: the toolbar is Right cost's, its pieces in the same order (like search, exact search, the search box, Search, "
          "\"Showing X of Y records\", card view, list view, saved views, sort and its direction, Filters, ⋮ More); the header row has the tick box "
          "(select all) pinned with the supplier, the Columns rail at the right edge; the old table (RP.grid) gone",
          rc == sp == want_sig and head["tick"] and head["first"] and head["rail"] and head["pinned"] == ["select", "name"] and head["boxes"] == head["rows"] > 0
          and not head["old"] and len(page.errors) == errors0, f"Right cost {rc}\nSuppliers {sp}\n{head} {page.errors[errors0:][:3]}")

    # ---- the next page, on the reader's own scroll only (pages of 5)
    first = [len(page.asked), page.locator(f"{T} :is(table, .rpag).suptab :is(tbody tr, .ag-row)").count(), page.inner_text(f"{T} .rctool .count")]
    page.wait_for_timeout(1500)
    alone = len(page.asked)
    page.hover(f"{T} :is(.gridscroll, .ag-grid-viewport)")
    page.mouse.wheel(0, 5000)
    try:
        page.wait_for_function("([s, n]) => document.querySelectorAll(s).length >= n", arg=[f"{T} :is(table, .rpag).suptab :is(tbody tr, .ag-row)", min(total, 10)], timeout=20000)
    except Exception:  # noqa: BLE001 - said by the check
        pass
    page.wait_for_timeout(800)
    q, _ = last(page)
    second = [len(page.asked), page.locator(f"{T} :is(table, .rpag).suptab :is(tbody tr, .ag-row)").count(), page.inner_text(f"{T} .rctool .count"), q.get("offset")]
    check(f"Suppliers F3-C: pages of 5 (window.RP_TABLE_PAGE_SIZE): opened and left alone, only the first 5 of the {total} mills are asked for "
          "(\"Showing 5 of N records\"); the reader's own scroll to the end asks for the next page, added under them",
          total > 5 and first[:2] == [1, 5] and first[2] == f"Showing 5 of {total} records" and alone == 1 and second[0] == 2 and second[1] == min(total, 10)
          and second[3] == "5" and second[2] == f"Showing {min(total, 10)} of {total} records", f"{first} {alone} {second}")

    # ---- nothing cut short at 1280 px, the band bar whole; the name opens the supplier's page
    page.evaluate("() => scrollTo(0, 0)")
    cut = page.evaluate(CUT, T)
    heads = page.evaluate(HEADS)
    bands = page.evaluate(f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).suptab td[data-col=band] .bandbar")].map(b => [b.querySelector('.bb-words').textContent,
        b.getBoundingClientRect().right <= (b.closest('.rpag-in') || b.closest('td')).getBoundingClientRect().right + 1, b.getBoundingClientRect().bottom <= (b.closest('.rpag-in') || b.closest('td')).getBoundingClientRect().bottom + 1])""")
    banded = [m for m in mills if m.get("gap") is not None][: page.locator(f"{T} :is(table, .rpag).suptab :is(tbody tr, .ag-row)").count()]
    check("Suppliers F3-C at 1280 px: a header for every column, nothing cut short (names, headers on their two lines, figures, the band bar's "
          "words in \"Gap against its own band\"), the page not sideways, Purchases' tabs with Supplier lit",
          heads and all(heads) and not cut and bands and all(b[1] and b[2] for b in bands) and all(re.search(r"band", b[0]) for b in bands)
          and len(bands) == len(banded) and page.evaluate("document.documentElement.scrollWidth - innerWidth") == 0
          and page.locator(".purchtabs .tab.on", has_text="Supplier").count() == 1, f"{heads} cut {cut[:6]} bands {bands[:3]}")

    # ---- the sort: a header (largest first, then the other way), the sort menu and its direction
    before = len(page.asked)
    page.click(f"{T} :is(table, .rpag).suptab :is(thead th, .ag-header-cell)[data-col=metres]")
    q1, _ = changed(page, before)
    aria1 = page.get_attribute(f"{T} :is(th, .ag-header-cell)[data-col=metres]", "aria-sort")
    shown1 = page.evaluate(NAMES)
    want1 = [m["name"] for m in server(app, sort="metres", dir="desc")["suppliers"]][:len(shown1)]
    before = len(page.asked)
    page.click(f"{T} :is(table, .rpag).suptab :is(thead th, .ag-header-cell)[data-col=metres]")
    q2, _ = changed(page, before)
    aria2 = page.get_attribute(f"{T} :is(th, .ag-header-cell)[data-col=metres]", "aria-sort")
    before = len(page.asked)
    page.click(f"{T} .rctool button[aria-label^='Sort by']")
    page.click(".menu :is(button, wa-dropdown-item):text-is('Supplier')")
    q3, _ = changed(page, before)
    names3 = page.evaluate(NAMES)
    label3 = page.inner_text(f"{T} .rctool button[aria-label^='Sort by']")
    before = len(page.asked)
    page.click(f"{T} .rctool button[aria-label^='Sort by'] >> xpath=preceding-sibling::button")
    q4, _ = changed(page, before)
    check("Suppliers F3-C: a click on Metres sorts on the server, largest first (aria-sort says so), the rows in the server's order; a second click "
          "the other way; the sort menu's Supplier sorts A to Z, its arrow turns it round",
          (q1.get("sort"), q1.get("dir"), aria1) == ("metres", "desc", "descending") and [n.casefold() for n in shown1] == [n.casefold() for n in want1][:len(shown1)]
          and (q2.get("sort"), q2.get("dir"), aria2) == ("metres", "asc", "ascending") and (q3.get("sort"), q3.get("dir")) == ("name", "asc")
          and label3.startswith("Supplier") and names3 == sorted(names3, key=str.casefold) and (q4.get("sort"), q4.get("dir")) == ("name", "desc")
          and len(page.errors) == errors0, f"{q1} {aria1} {shown1} {want1} | {q2} {aria2} | {q3} {label3} {names3} | {q4} {page.errors[errors0:][:3]}")

    # ---- like and exact search: exact compares the whole name
    two = next(m["name"] for m in mills if len(m["name"].split()) >= 2)
    words = two.split()
    part = " ".join(words[:2]) if len(words) > 2 else words[0]
    like_want = server(app, q=part)["total"]
    before = len(page.asked)
    page.fill(f"{T} input.search", part)
    page.press(f"{T} input.search", "Enter")
    ql, _ = changed(page, before)
    like = [page.locator(f"{T} :is(table, .rpag).suptab :is(tbody tr, .ag-row)").count(), page.locator(f"{T} .chips .chip.bad").count()]
    before = len(page.asked)
    page.click(f"{T} .rctool .ib:nth-child(2)")          # exact search, on the words typed
    qe, _ = changed(page, before)
    exact_part = [page.locator(f"{T} :is(table, .rpag).suptab :is(tbody tr, .ag-row)").count(), page.inner_text(f"{T} .chips") if page.locator(f"{T} .chips .chip.bad").count() else ""]
    before = len(page.asked)
    page.fill(f"{T} input.search", two.upper())
    page.press(f"{T} input.search", "Enter")
    qw, _ = changed(page, before)
    exact_whole = [page.locator(f"{T} :is(table, .rpag).suptab :is(tbody tr, .ag-row)").count(), page.locator(f"{T} .chips .chip.bad").count(), page.inner_text(f"{T} .rctool .count")]
    key = next(m["key"] for m in mills if m["name"] == two)          # the server finds a mill by its key too: no "No Results For" for it
    before = len(page.asked)
    page.fill(f"{T} input.search", key)
    page.press(f"{T} input.search", "Enter")
    qk, _ = changed(page, before)
    exact_key = [page.locator(f"{T} :is(table, .rpag).suptab :is(tbody tr, .ag-row)").count(), page.locator(f"{T} .chips .chip.bad").count()]
    # the server's own word on which entries found nothing (exact_missing, when its answer gives it) wins over the browser's
    def told(route):
        r = route.fetch()
        body = r.json()
        body["exact_missing"] = ["MU-NOWHERE"]
        route.fulfill(response=r, json=body)
    page.route("**/api/suppliers?*", told)
    before = len(page.asked)
    page.fill(f"{T} input.search", f"{key}, mu-nowhere")
    page.press(f"{T} input.search", "Enter")
    changed(page, before)
    told_chips = [c.strip() for c in page.locator(f"{T} .chips .chip.bad").all_inner_texts()]
    page.unroute("**/api/suppliers?*", told)
    before = len(page.asked)
    page.click(f"{T} .rctool .chip button")          # the search's chip: cleared
    changed(page, before)
    page.click(f"{T} .rctool .ib:nth-child(1)")       # back to like
    drawn(page)
    check(f"Suppliers F3-C: like search ({part!r}) finds every name holding the words (as the server: {like_want}); exact search on the same words finds "
          "none and says \"No Results For\" them whole; exact on the whole name (in capitals) finds that one mill, and on its key too, "
          "with no \"No Results For\"; when the answer names the entries that found nothing (exact_missing), the chip names only those",
          ql.get("q") == part and ql.get("match") is None and like[0] == like_want >= 1 and like[1] == 0
          and qe.get("match") == "exact" and qe.get("q") == part and exact_part[0] == 0 and f"No Results For: {part}" in exact_part[1]
          and qw.get("match") == "exact" and exact_whole[:2] == [1, 0] and exact_whole[2] == "1 record"
          and qk.get("match") == "exact" and qk.get("q") == key and exact_key == [1, 0] and told_chips == ["No Results For: MU-NOWHERE"]
          and len(page.errors) == errors0,
          f"{ql} {like} {like_want} | {qe} {exact_part} | {qw} {exact_whole} | key {key!r} {qk} {exact_key} | {told_chips} {page.errors[errors0:][:3]}")

    # ---- the saved views (kept over a reload); Default puts them back
    before = len(page.asked)
    saved_menu(page, "Above its own band")
    qa, _ = changed(page, before)
    above_want = server(app, against="above")["total"]
    view_a = [saved_name(page), page.locator(f"{T} .rctool button[aria-label='Filters'] .dot").count()]
    open_list(page, app)
    qr, _ = last(page)
    kept_view = saved_name(page)
    before = len(page.asked)
    saved_menu(page, "Default")
    qd, _ = changed(page, before)
    check("Suppliers F3-C: the saved views (Default, Above / Inside / Below its own band): one chosen asks the server for its filter, the funnel shows "
          "a dot, a reload keeps it; Default takes it off",
          qa.get("against") == "above" and view_a == ["Above its own band", 1] and qr.get("against") == "above" and kept_view == "Above its own band"
          and "against" not in qd and page.inner_text(f"{T} .rctool .count").endswith(f"of {total} records") and above_want >= 0 and len(page.errors) == errors0,
          f"{qa} {view_a} {qr} {kept_view!r} {qd} {page.errors[errors0:][:3]}")

    # ---- the Filters panel: Against its band (several values), its chip; Save this search under a name
    page.click(f"{T} .rctool button[aria-label='Filters']")
    page.wait_for_selector("#drawer:not([hidden]) .attr[data-attr=against]")
    labels = page.evaluate("() => [...document.querySelectorAll('#drawer .attr')].map(a => a.querySelector('button span').textContent.trim())")
    page.click("#drawer .attr[data-attr=against] > button")
    for v in ("inside", "below"):
        page.check(f"#drawer .attr[data-attr=against] input[value={v}]")
    before = len(page.asked)
    page.click("#drawer .ft button:has-text('Apply')")
    qf, _ = changed(page, before)
    f_want = server(app, against="inside\nbelow")
    chip = page.inner_text(f"{T} .chips")
    shown_f = page.locator(f"{T} :is(table, .rpag).suptab :is(tbody tr, .ag-row)").count()
    count_f = page.inner_text(f"{T} .rctool .count")
    page.click(f"{T} .chips .chiplink:has-text('Save this search')")
    page.fill("[role=dialog] input[type=text], .dialog input[type=text]", "Not above")
    page.click("[role=dialog] button:has-text('Save'), .dialog button:has-text('Save')")
    page.wait_for_timeout(300)
    open_list(page, app)
    qs, _ = last(page)
    kept_s = saved_name(page)
    check("Suppliers F3-C: Filters (the drawer) offers Against its band; Inside and Below ticked and applied ask the server for both, a chip names them "
          "and the count is the server's; the search saved as \"Not above\" is the saved view after a reload",
          labels == ["Against its band"] and qf.get("against") == "inside\nbelow" and "Against its band: Inside its own band, Below its own band" in chip
          and shown_f == min(5, f_want["total"]) and count_f in (f"Showing {min(5, f_want['total'])} of {f_want['total']} records", "1 record")
          and qs.get("against") == "inside\nbelow" and kept_s == "Not above" and len(page.errors) == errors0,
          f"{labels} {qf} {chip!r} {shown_f} {count_f!r} {f_want['total']} {qs} {kept_s!r} {page.errors[errors0:][:3]}")
    before = len(page.asked)
    # the band view that keeps a mill on the made-up data (which band each mill falls in moves with the costing method,
    # e.g. the final process wastage of GP 15 Dec 2026): Above first, as before
    band, band_view = next(((b, v) for b, v in (("above", "Above its own band"), ("inside", "Inside its own band"), ("below", "Below its own band"))
                            if server(app, against=b)["total"] >= 1), ("above", "Above its own band"))
    saved_menu(page, band_view)
    qa, _ = changed(page, before)

    # ---- ⋮ Export as shown (CSV, Excel): the columns shown in their order, every row the filter keeps (not only the page loaded)
    a_rows = server(app, against=band, sort=qa.get("sort"), dir=qa.get("dir"))["suppliers"]
    heads = page.evaluate(HEADS)
    for fmt, words_ in (("csv", "Export CSV, as shown"), ("xlsx", "Export Excel, as shown")):
        name, fh, frows = download(page, lambda: more_item(page, words_))
        got = [str(r[0]) for r in frows]
        check(f"Suppliers F3-C: ⋮ {words_}: a .{fmt} file whose headings are the columns shown, in order, with every mill the view keeps "
              f"({band_view}), in the order shown",
              name.endswith("." + fmt) and [str(x).strip() for x in fh] == heads and got == [m["name"] for m in a_rows] and len(a_rows) >= 1,
              f"{name} {fh[:5]} vs {heads[:5]}; {got} vs {[m['name'] for m in a_rows]}")
    before = len(page.asked)
    saved_menu(page, "Default")
    changed(page, before)

    # ---- the ticked rows: ⋮ Export the N ticked (CSV), and the selection bar's Export (Excel): the rows ticked, as shown
    boxes = page.locator(f"{T} :is(table, .rpag).suptab :is(tbody, .ag-row) td.pin input.cb")
    boxes.nth(0).check()
    boxes.nth(2).check()
    ticked = page.evaluate(f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).suptab :is(tbody tr, .ag-row).picked")].map(tr => [...tr.querySelectorAll('td[data-col]')].map(td => td.dataset.col + '=' + td.textContent.trim()))""")
    keys = page.evaluate("() => [...supList.L.selection.keys()]")
    sel = [page.locator("#selbar").is_visible(), page.inner_text("#selbar .n")]
    by_key = {m["key"]: m for m in mills}
    name_c, fh_c, rows_c = download(page, lambda: more_item(page, "Export the 2 ticked, CSV"))
    name_x, fh_x, rows_x = download(page, lambda: page.click("#selbar button:has-text('Export')"))
    heads = page.evaluate(HEADS)
    col_ids = page.evaluate(COLS)
    want_rows = [[by_key[k]["name"], by_key[k]["bought"], by_key[k]["metres"], by_key[k]["paid"]] for k in keys]
    num = lambda v: v if isinstance(v, (int, float)) else (float(v) if re.fullmatch(r"-?\d+(\.\d+)?", str(v)) else v)  # noqa: E731

    def same(rows):
        at = {c: col_ids.index(c) for c in ("name", "bought", "metres", "paid")}
        return [[r[at["name"]], num(r[at["bought"]]), num(r[at["metres"]]), num(r[at["paid"]])] for r in rows] == want_rows
    check("Suppliers F3-C: two rows ticked: the selection bar says 2; ⋮ \"Export the 2 ticked, CSV\" and the bar's Export (Excel) give those two "
          "mills only, the columns shown as headings in order, the figures as on the server",
          sel == [True, "2"] and len(ticked) == 2 and name_c.endswith(".csv") and name_x.endswith(".xlsx") and [str(x) for x in fh_c] == heads == [str(x) for x in fh_x]
          and len(rows_c) == len(rows_x) == 2 and same(rows_c) and same(rows_x) and len(page.errors) == errors0,
          f"{sel} {name_c} {name_x} {fh_c[:4]} {heads[:4]} {rows_c} {rows_x} {want_rows} {page.errors[errors0:][:3]}")
    page.click("#selbar button.clear")

    # ---- Columns: untick, drag, kept over a reload; Reset to default, kept too
    default_cols = page.evaluate(COLS)
    page.click(f"{T} .colside button")
    page.wait_for_selector(f"{T} .colpanel")
    page.uncheck(f"{T} .colpanel label[data-col=should] input")
    page.wait_for_timeout(200)
    page.drag_and_drop(f"{T} .colpanel label[data-col=paid]", f"{T} .colpanel label[data-col=bought]")
    page.wait_for_timeout(300)
    moved = page.evaluate(COLS)
    kept = json.loads(page.evaluate("k => localStorage.getItem(k)", KEY) or "{}")
    open_list(page, app)
    after_reload = page.evaluate(COLS)
    page.click(f"{T} .colside button")
    page.wait_for_selector(f"{T} .colpanel")
    page.click(f"{T} .colpanel button:has-text('Reset to default')")
    page.wait_for_timeout(300)
    reset = page.evaluate(COLS)
    open_list(page, app)
    reset_kept = page.evaluate(COLS)
    check("Suppliers F3-C: Columns (the rail at the right edge): Should-cost unticked goes, Paid dragged above Fabrics bought moves there, both kept "
          f"in this browser ({KEY}) over a reload; Reset to default brings the default columns back, kept over a reload too",
          "should" not in moved and moved.index("paid") < moved.index("bought") and after_reload == moved and "should" in kept.get("hidden", [])
          and reset == default_cols == reset_kept and "should" in default_cols and default_cols.index("bought") < default_cols.index("paid") and len(page.errors) == errors0,
          f"{default_cols} {moved} {after_reload} {reset} {reset_kept} {kept} {page.errors[errors0:][:3]}")

    # ---- the card view; a card opens its supplier; the name in the table opens its page
    page.click(f"{T} .rctool button[aria-label='Cards']")
    page.wait_for_selector(f"{T} .cards .card")
    cards = page.evaluate(f"""() => [...document.querySelectorAll("{T} .cards .card")].map(c => [c.querySelector('.code').textContent, !!c.querySelector('.bandbar'),
        [...c.querySelectorAll('.mv small')].map(s => s.textContent).join('|'), c.getBoundingClientRect().right <= innerWidth])""")
    kept_card = json.loads(page.evaluate("k => localStorage.getItem(k)", KEY) or "{}").get("view")
    gapped = page.evaluate("() => supList.L.rows.map(r => r.gap !== null && r.gap !== undefined)")          # a mill not costed has no bar
    key1 = page.evaluate("() => supList.L.rows[0].key")
    page.click(f"{T} .cards .card:first-child .ctop .code")
    page.wait_for_function("() => location.hash.startsWith('#supplier/')")
    hash1 = page.evaluate("decodeURIComponent(location.hash)")
    open_list(page, app)
    page.click(f"{T} .rctool button[aria-label='List']")
    page.wait_for_selector(f"{T} :is(table, .rpag).suptab :is(tbody tr, .ag-row)")
    key2 = page.evaluate("() => supList.L.rows[0].key")
    page.click(f"{T} :is(table, .rpag).suptab :is(tbody tr, .ag-row):first-child td[data-col=name] .code")
    page.wait_for_function("() => location.hash.startsWith('#supplier/')")
    hash2 = page.evaluate("decodeURIComponent(location.hash)")
    check("Suppliers F3-C: the card view: a card per mill loaded with its name, Paid Rs/m, Should-cost, Push, firm and its band bar, kept as the "
          "view; a card opens the supplier's page; in the list the supplier's name opens its page",
          len(cards) == 5 == len(gapped) and all(c[0] and c[1] == g and c[2].startswith("Paid Rs/m|Should-cost|Push, firm") and c[3] for c, g in zip(cards, gapped))
          and any(gapped) and kept_card == "card"
          and hash1 == "#supplier/" + key1 and hash2 == "#supplier/" + key2 and len(page.errors) == errors0,
          f"{len(cards)} {cards[:2]} {kept_card} {hash1} {key1} {hash2} {key2} {page.errors[errors0:][:3]}")

    # ---- a damaged or older saved view: the default, without a word
    bad_ok = []
    for bad in ("{not json", json.dumps([1, 2]), json.dumps({"v": 0, "hidden": ["name"]}),
                json.dumps({"v": 1, "order": "x", "hidden": 5, "sort": {"field": "nope", "dir": "up"}, "filters": {"against": "<b>"}, "mode": 7, "saved": 3})):
        page.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, bad])
        open_list(page, app)
        q, _ = last(page)
        bad_ok.append(page.locator(f"{T} :is(table, .rpag).suptab :is(tbody tr, .ag-row)").count() == 5 and q.get("sort") == "bought" and "against" not in q and len(page.errors) == errors0)
    check("Suppliers F3-C: a damaged or older saved view in this browser gives the default view (sorted by Fabrics bought, no filter), without an error",
          all(bad_ok), f"{bad_ok} {page.errors[errors0:][:3]}")

    # ---- GP, 7 Dec 2026: a filter value kept in this browser that no longer exists is dropped before the server is asked
    page.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, json.dumps({"v": 1, "filters": {"against": ["gone", "above"]}})])
    open_list(page, app)
    q, _ = last(page)
    chips = page.inner_text(f"{T} .chips")
    stored = json.loads(page.evaluate("k => localStorage.getItem(k)", KEY) or "{}").get("filters")
    check("Suppliers F3-C: a filter value kept in this browser that its filter no longer has (\"gone\") is dropped without a word before the server is "
          "asked (no chip, no error); the value still there (above) kept",
          q.get("against") == "above" and all("against=gone" not in u for u in page.asked) and "gone" not in chips and stored == {"against": ["above"]}
          and len(page.errors) == errors0, f"{q} {chips!r} {stored} {page.errors[errors0:][:3]}")

    # ---- GP, 7 Dec 2026: a like search runs as it is typed (after a short pause), on the server; the box keeps the focus
    page.evaluate("k => localStorage.removeItem(k)", KEY)
    open_list(page, app)
    frag = mills[0]["name"][:4].lower()
    before = len(page.asked)
    page.click(f"{T} input.search")
    page.keyboard.type(frag, delay=40)
    for _ in range(100):
        if last(page)[0].get("q") == frag:
            break
        page.wait_for_timeout(100)
    drawn(page)
    q, _ = last(page)
    focus = page.evaluate("T => document.activeElement === document.querySelector(T + ' input.search')", T)
    names = page.evaluate(NAMES)
    want_n = server(app, q=frag, sort="bought", dir="desc")["total"]
    check("Suppliers F3-C: like search runs on the server as it is typed (no Enter), after a short pause; the answer drawn, the box keeping the focus",
          q.get("q") == frag and len(page.asked) > before and focus and len(names) == min(5, want_n) > 0 and page.input_value(f"{T} input.search") == frag
          and len(page.errors) == errors0, f"{q} {focus} {names} {want_n} {page.errors[errors0:][:3]}")

    # ---- the same on Right cost's own list (its toolbar is the one table's)
    page.goto(f"{app.base}/?at={time.time()}#rightcost")
    page.wait_for_selector(".main .toolbar.rctool #search")
    page.click("#search")
    page.keyboard.type(frag, delay=40)
    try:
        page.wait_for_function("f => /Search: /.test((document.querySelector('.main .toolbar.rctool') || {}).textContent || '')", arg=frag, timeout=10000)
    except Exception:  # noqa: BLE001 - said by the check
        pass
    page.wait_for_timeout(700)
    rc_typed = [page.evaluate("() => (document.querySelector('.main .toolbar.rctool .chip') || {}).textContent || ''"),
                page.evaluate("() => document.activeElement && document.activeElement.id === 'search'"), page.input_value("#search")]
    check("Right cost's list: like search runs as it is typed (no Enter), after a short pause; the search's chip says it, the box keeps the focus and the text",
          rc_typed[0].startswith(f"Search: {frag}") and rc_typed[1] and rc_typed[2] == frag and len(page.errors) == errors0, f"{rc_typed} {page.errors[errors0:][:3]}")
    page.evaluate("k => localStorage.removeItem(k)", KEY)
    page.context.close()


def phone(browser, device, app, check, cb):
    page = tab(browser, cb, device)
    every = server(app, sort="bought", dir="desc")
    total = every["total"]
    open_list(page, app, fresh=True)
    errors0 = len(page.errors)
    rows = page.evaluate(f"""() => [...document.querySelectorAll("{T} .crows .crow")].map(c => [c.querySelector('.ccode').textContent, (c.querySelector('.csup2') || {{}}).textContent || '',
        [...c.querySelectorAll('.cf small')].map(s => s.textContent).join('|'), /Push, firm \\d/.test(c.textContent), !!c.querySelector('.bandbar'), c.getBoundingClientRect().right <= innerWidth + 1])""")
    bar = page.evaluate(SIG, f"{T} .toolbar.rctool")
    check("Suppliers F3-C on an iPhone 13: a compact row per mill of the first page (5): its name, fabrics and metres, Paid Rs/m, Should-cost and "
          "Push, firm, its band bar, inside the screen; the toolbar one row (the search, Sort and filter, ⋮); the page not sideways",
          len(rows) == 5 and all(r[0] and re.search(r"\d m$", r[1]) and r[2] == "Paid Rs/m|Should-cost|Push, firm" and r[3] and r[5] for r in rows)
          and sum(1 for r in rows if r[4]) == sum(1 for m in every["suppliers"][:5] if m.get("gap") is not None) and bar == ["input.search", "button.selbtn.sfbtn", "button.ib[More]"]
          and page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0 and len(page.errors) == errors0, f"{rows[:2]} {bar} {page.errors[errors0:][:3]}")
    # the next page: the reader's own scroll to the end of the page
    page.mouse.wheel(0, 20000)
    try:
        page.wait_for_function("([s, n]) => document.querySelectorAll(s).length >= n", arg=[f"{T} .crows .crow", min(total, 10)], timeout=20000)
    except Exception:  # noqa: BLE001 - said by the check
        pass
    n_more = [page.locator(f"{T} .crows .crow").count(), len(page.asked)]
    # Sort and filter: sort by Supplier, Exact name, the Filters sheet's Against its band
    page.evaluate("() => scrollTo(0, 0)")
    page.click(f"{T} .rctool .sfbtn")
    page.wait_for_selector(".bsheet .sfsheet")
    before = len(page.asked)
    page.select_option(".bsheet .sfsheet select[aria-label='Sort by']", "name")
    q1, _ = changed(page, before)
    page.click(".bsheet .seg button:has-text('Exact name')")
    page.click(".bsheet button:has-text('Filter the rows')")
    page.wait_for_selector("#drawer:not([hidden]) .attr[data-attr=against]")
    page.click("#drawer .attr[data-attr=against] > button")
    # the band that keeps a mill on the made-up data (it moves with the costing method): Above first, as before
    band = next((b for b in ("above", "inside", "below") if server(app, against=b)["total"] >= 1), "above")
    page.check(f"#drawer .attr[data-attr=against] input[value={band}]")
    before = len(page.asked)
    page.click("#drawer button:has-text('Apply')")
    q2, _ = changed(page, before)
    mode = json.loads(page.evaluate("k => localStorage.getItem(k)", KEY) or "{}").get("mode")
    above = server(app, against=band)["total"]
    check("Suppliers F3-C on an iPhone 13: the reader's scroll to the end brings the next page; Sort and filter sorts by Supplier on the server, "
          "switches the search to Exact name, and its Filters sheet's Against its band asks the server for it",
          n_more == [min(total, 10), 2] and (q1.get("sort"), q1.get("dir")) == ("name", "asc") and q2.get("against") == band and mode == "exact"
          and page.locator(f"{T} .crows .crow").count() == min(5, above) and len(page.errors) == errors0, f"{n_more} {q1} {q2} {mode} {above} {page.errors[errors0:][:3]}")
    # ⋮ Rows > Detailed: the cards with the band bar; Table: only the name pinned; Export CSV as shown from ⋮
    more_item(page, "Detailed", phone=True)
    page.wait_for_selector(f"{T} .cards .card")
    det = page.evaluate(f"""() => [...document.querySelectorAll("{T} .cards .card")].map(c => [!!c.querySelector('.bandbar'), c.getBoundingClientRect().right <= innerWidth + 1])""")
    more_item(page, "Table", phone=True)
    page.wait_for_selector(f"{T} :is(table, .rpag).suptab :is(tbody tr, .ag-row)")
    pinned = page.evaluate(f"""() => [...document.querySelectorAll("{T} .gridhead :is(th.pin, .ag-grid-pinned-left-cells .ag-header-cell)")].map(t => t.dataset.col)""")
    name, fh, frows = download(page, lambda: more_item(page, "Export CSV, as shown", phone=True))
    check("Suppliers F3-C on an iPhone 13: ⋮ Rows > Detailed shows the cards (band bar inside the screen), Table the table with only the supplier "
          "pinned, and ⋮ Export CSV, as shown gives every mill the filter keeps",
          det and all(d[0] and d[1] for d in det) and pinned == ["name"] and name.endswith(".csv") and len(frows) == above
          and page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0 and len(page.errors) == errors0,
          f"{det} {pinned} {name} {len(frows)} {above} {page.errors[errors0:][:3]}")
    page.evaluate("k => localStorage.removeItem(k)", KEY)
    page.context.close()
