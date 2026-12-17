"""Purchase lines on the one table, Right cost's (part F3-C, GP's decision of 7 Dec 2026, "One table: Right cost's"), called
from check_browser.py's section "plines" with one line. The page (web/pages/purchases-lines.js) is RP.table (web/pages/rightcost-table.js)
in its server-paged list mode. On a computer: the toolbar's elements in Right cost's own order; the Columns panel (a column
ticked off, one dragged, both kept over a reload; Reset to default, kept too); a like and an exact search; the saved views
(Default, Lines that count, All lines; the lines that count the same number as Purchase files' "Purchase lines that count";
the old address #purchase-lines/all opening All lines); a sort by a heading, again the other way, and from the sort menu; the
Filters panel with each of the page's former filters (each asked of the server, its total the count shown); ⋮ Export as
shown (CSV and Excel: the columns shown, every row the filters keep, in the order shown) and the ticked rows (only those);
the card view. On an iPhone 13: the phone's toolbar, compact rows inside the screen, the Sort and filter sheet. Paging on
small pages (window.RP_TABLE_PAGE_SIZE = 20, on the made-up check data: 377 lines): only the first page until the reader
scrolls, one page per scroll of the reader's own, none for a scroll made by the page. An app of its own, on the purchases
the run's setup loaded (all made up). `cb` is check_browser itself (its App, the desktop size, the start-up script, the
console messages ignored)."""
import csv
import io
import json
import re
import time
import urllib.parse
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

PAGE = 20           # rows a page in these checks (the app's own is 100): paging proved on the small made-up data
T = ".rpt[data-table='purchase-lines']"
API = "/api/purchases/lines"
KEY = "rp-table:purchase-lines:v1"
FORMER = ["order_type", "sourcing", "unit", "currency", "month", "mill", "counts", "group", "code"]       # the page's filters before (its chips)
# a toolbar's children, each as its tag, class (without "on") and icon: the same list on Right cost and on Purchase lines
# the page's own filter chips in the toolbar (.plshown: Bulk / Sample / Return / All lines; GP, 17 Dec 2026) and its sub-tab switch
# at the toolbar's left (.subseg: Order · Order group; GP, 17 Dec 2026) are the page's, not the shared toolbar's: left out of its shape
SHAPE = """sel => [...document.querySelector(sel).children].filter(e => !e.classList.contains('plshown') && !e.classList.contains('subseg')).map(e => [e.tagName, [...e.classList].filter(c => c !== 'on').join('.'),
    (e.querySelector('svg') || {innerHTML: ''}).innerHTML.slice(0, 60),
    e.tagName === 'SPAN' && e.querySelector('button.selbtn') ? 'sort' : ''].join('|'))"""
HEADS = f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell)")].map(t => t.textContent.replace(/[▲▼]/g, '').trim())"""
COLS = f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col]")].map(t => t.dataset.col)"""
CELLS = f"""c => [...document.querySelectorAll(`{T} :is(table, .rpag).grid :is(tbody, .ag-row) td[data-col="${{c}}"]`)].map(t => t.textContent.replace(/\\s+/g, ' ').trim())"""
ROWS = f"""ph => document.querySelectorAll("{T} " + (ph ? '.crows .crow, .cards .card' : ':is(table, .rpag).grid :is(tbody tr, .ag-row)')).length"""


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    app = cb.App(data)
    try:
        with sync_playwright() as p:
            browser = rp_ui.launch(p)
            for look, size in (("1366 px", {"viewport": cb.DESK}), ("iPhone 13", p.devices["iPhone 13"])):
                phone = look == "iPhone 13"
                ctx = browser.new_context(**size, accept_downloads=True, service_workers="block")   # the app's worker would fetch past page.route
                ctx.add_init_script(cb.INIT + f"\nwindow.RP_TABLE_PAGE_SIZE = {PAGE};")
                page = ctx.new_page()
                page.set_default_timeout(60000)
                page.errors, page.asked = [], []
                page.on("pageerror", lambda e: page.errors.append(str(e)))
                page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in cb.IGNORE) else None)
                page.on("request", lambda r: page.asked.append(r.url))
                page.settle = lambda quiet=0.1, pg=cb.track_requests(page): cb.settle(pg, quiet)          # waits until its requests are in (10 Dec 2026)
                if phone:
                    on_phone(page, app, check)
                else:
                    toolbar(page, app, check)
                    compact_head(page, app, check, cb.DESK)
                    columns(page, app, check)
                    search(page, app, check)
                    views(page, app, check)
                    sort(page, app, check)
                    filters(page, app, check)
                    export(page, app, check)
                    cards(page, app, check)
                    migration(page, app, check)
                paging(page, app, look, phone, check)
                ctx.close()
            browser.close()
    finally:
        app.stop()


# ---------------------------------------------------------------- helpers
def asked(page):
    return [u for u in page.asked if urllib.parse.urlsplit(u).path == API]


def last_query(page):
    u = asked(page)
    return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(u[-1]).query, keep_blank_values=True)) if u else {}


def drawn(page, phone=False):
    """The table drawn with the server's answer: no grey outline, rows or the empty state, the count said."""
    page.wait_for_function("""([t, ph]) => { const e = document.querySelector(t);
        return e && !e.querySelector('.skel, .rp-skel') && (e.querySelector(ph ? '.crow, .card' : '.crow, .card, :is(table, .rpag).grid :is(tbody tr, .ag-row)') || /No records/.test(e.textContent))
          && (/records?/.test(e.textContent) || /No records/.test(e.textContent)); }""", arg=[T, phone], timeout=60000)
    page.wait_for_timeout(300)


def fresh(page, app, addr="purchase-lines", phone=False, clear=True):
    page.goto(f"{app.base}/?at={time.time()}#dashboard")
    if clear:
        page.evaluate("() => { for (const k of Object.keys(localStorage)) if (/purchase-lines/.test(k)) localStorage.removeItem(k); }")
    page.asked.clear()
    page.goto(f"{app.base}/?at={time.time()}#{addr}")
    drawn(page, phone)


def settle(page, before, phone=False):
    """After a change: the page has asked the server again and drawn its answer."""
    for _ in range(300):
        if len(asked(page)) > before:
            break
        page.wait_for_timeout(100)
    drawn(page, phone)


def total_said(page):
    """The total in "Showing X of Y records" (or "1 record")."""
    if not page.locator(f"{T} .count").count():
        return 0 if "No records" in page.inner_text(T) else None
    t = page.inner_text(f"{T} .count").replace(",", "")
    m = re.search(r"of (\d+) records", t)
    return int(m.group(1)) if m else 1 if t.strip() == "1 record" else None


def name_of(page, sel):
    return page.inner_text(sel).replace("▾", "").strip()


def server(app, **q):
    return app.api(API + "?" + urllib.parse.urlencode(dict(q, limit=1)))


def more_menu(page):
    page.click(f"{T} .rctool button[aria-label='More']")
    page.wait_for_selector(".menu, .bsheet .msheet")


def read_file(dl, fmt):
    raw = open(dl.path(), "rb").read()
    if fmt == "csv":
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    else:
        import openpyxl
        ws = openpyxl.load_workbook(io.BytesIO(raw), read_only=True).worksheets[0]
        rows = [["" if v is None else str(v) for v in r] for r in ws.iter_rows(values_only=True)]
    return dl.suggested_filename, rows[0] if rows else [], rows[1:]


# ---------------------------------------------------------------- the toolbar: Right cost's, in its order
def toolbar(page, app, check):
    page.goto(f"{app.base}/?at={time.time()}#rightcost")
    page.wait_for_selector(".main .rctool input.search")
    page.wait_for_timeout(800)
    # Right cost's own refresh button by its count (GP, 17 Dec 2026) is Right cost's alone: the shared toolbar is the rest
    rc = [x for x in (page.evaluate(SHAPE, ".main .rctool") or []) if "rc-refresh" not in x]
    fresh(page, app)
    errors0 = len(page.errors)
    pl = page.evaluate(SHAPE, f"{T} .rctool")
    named = page.evaluate(f"""() => [...document.querySelector("{T} .rctool").children].filter(e => !e.classList.contains('plshown') && !e.classList.contains('subseg')).map(e => e.getAttribute('aria-label') || e.className)""")
    old = page.locator(".main .rpg, .main .plfilters, .main .rpg-bar").count()
    check("Purchase lines (part F3-C): the toolbar is Right cost's, element for element in its order (like search, exact search, the divider, the "
          "search box, Search, \"Showing X of Y records\", the space, card view, list view, the saved views, the sort and its direction, the filter, "
          "⋮ More); the column header has the select-all box; the Columns rail at the right edge; the old table tool and its filters are gone",
          pl == rc and len(pl) == 13 and named[4] == "Search" and named[7:9] == ["Cards", "List"] and named[-2:] == ["Filters", "More"]
          and re.fullmatch(r"Showing \d+ of [\d,]+ records", page.inner_text(f"{T} .rctool .count")) is not None
          and page.locator(f"{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell) input.cb[aria-label='Select all loaded rows']").count() == 1
          and page.locator(f"{T} .gridwrap > .colside button:has-text('Columns')").count() == 1 and old == 0 and len(page.errors) == errors0,
          f"Right cost {rc}\nPurchase lines {pl}\n{named}; old {old} {page.errors[errors0:][:3]}")


# ---------------------------------------------------------------- the compact page head (GP, 17 Dec 2026)
def compact_head(page, app, check, desk):
    """GP, 17 Dec 2026 ("still lots of empty space, use page efficiently"): at 1366 x 800 the title, the tabs and the page's
    button share one row, the sub-tabs (Order · Order group) are one switch at the toolbar's left, the filter chips are in the
    toolbar, no line of text sits above it, and the table starts high and fills the page down to the screen's foot (its own
    scroll). Right cost is the model for space (GP, 17 Dec 2026): Purchases › Order's and Fabric › Fabric group's toolbars
    start where Right cost's does (within 8 px)."""
    page.set_viewport_size({"width": 1366, "height": 800})
    try:
        fresh(page, app)
        errors0 = len(page.errors)
        page.wait_for_timeout(400)
        got = page.evaluate(f"""() => {{ const r = s => {{ const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.top), Math.round(b.bottom)]; }};
            const head = document.querySelector('.main .pghead'), mid = e => {{ const b = e.getBoundingClientRect(); return b.top + b.height / 2; }};
            const parts = head ? ['.ptitle', '.tabs', '.fab'].map(s => head.querySelector(s)) : [];
            const ys = parts.filter(Boolean).map(mid);
            const tool = document.querySelector("{T} .rctool"), above = tool ? [...document.querySelectorAll('.main .rp-purch > :is(p, .plshown)')].filter(e => e.getBoundingClientRect().bottom <= tool.getBoundingClientRect().top).length : -1;
            const sw = tool && tool.firstElementChild, b = sw && [...sw.querySelectorAll('.subseg-b')];
            return {{ table: r("{T} .gridwrap"), one: parts.length === 3 && parts.every(Boolean) && Math.max(...ys) - Math.min(...ys) < 16,
              chips: !!(tool && tool.querySelector('.plshown .chip[data-type=Bulk]')), above, h: innerHeight,
              switch: sw && sw.classList.contains('subseg') ? b.map(x => x.textContent + (x.classList.contains('on') ? '*' : '')) : null,
              same: !!(sw && tool.querySelector('.ib')) && Math.abs(sw.getBoundingClientRect().height - tool.querySelector('.ib').getBoundingClientRect().height) <= 1,
              inHead: head ? head.querySelectorAll('.subseg, .purchchips').length : -1, oneRow: tool ? tool.getBoundingClientRect().height < 60 : false }}; }}""")
        t = got["table"]
        check("Purchases › Order at 1366 x 800 (GP, 17 Dec 2026, compact page head): the title, the tabs and Upload purchase file in one row; "
              "Order · Order group one switch at the toolbar's left (the height of its buttons, Order picked), none in the head; Bulk / Sample / "
              "Return in the same one-row toolbar, no line of text above it; the table starts at 200 px or higher and its bottom reaches the "
              "screen's foot (within 16 px)",
              got["one"] and got["chips"] and got["above"] == 0 and got["switch"] == ["Order*", "Order group"] and got["same"] and got["inHead"] == 0
              and got["oneRow"] and t is not None and t[0] <= 200 and abs(t[1] - got["h"]) <= 16
              and len(page.errors) == errors0, f"{got} {page.errors[errors0:][:3]}")
        # Right cost is the model for space (GP, 17 Dec 2026): the same head, so the toolbar starts at the same height
        tops = {}
        for addr, sel in (("rightcost", ".main .toolbar.rctool"), ("purchase-lines", f"{T} .rctool"), ("groups", ".rpt[data-table='groups'] .rctool")):
            page.goto(f"{app.base}/?at={time.time()}#{addr}")
            page.wait_for_selector(sel, timeout=60000)
            page.wait_for_timeout(600)
            tops[addr] = page.evaluate("s => Math.round(document.querySelector(s).getBoundingClientRect().top)", sel)
        check("Right cost is the model for space (GP, 17 Dec 2026): at 1366 x 800 the toolbars of Purchases › Order and Fabric › Fabric group "
              "start within 8 px of Right cost's",
              all(v is not None for v in tops.values()) and abs(tops["purchase-lines"] - tops["rightcost"]) <= 8
              and abs(tops["groups"] - tops["rightcost"]) <= 8 and len(page.errors) == errors0, f"{tops} {page.errors[errors0:][:3]}")
    finally:
        page.set_viewport_size(desk)


# ---------------------------------------------------------------- the Columns panel: tick, drag, Reset to default, each kept
def columns(page, app, check):
    fresh(page, app)
    errors0 = len(page.errors)
    default = page.evaluate(COLS)

    def panel():
        if not page.locator(f"{T} .colpanel").count():
            page.click(f"{T} .colside button")
        page.wait_for_selector(f"{T} .colpanel label[data-col='mill']")
    panel()
    note = page.inner_text(f"{T} .colpanel")
    page.locator(f"{T} .colpanel label[data-col='mill'] input").click()          # ticked off
    page.wait_for_timeout(300)
    panel()
    page.locator(f"{T} .colpanel label[data-col='unit'] input").click()          # a hidden one ticked on
    page.wait_for_timeout(300)
    panel()
    page.drag_and_drop(f"{T} .colpanel label[data-col='order_type']", f"{T} .colpanel label[data-col='order']")       # dragged before Order
    page.wait_for_timeout(400)
    changed = page.evaluate(COLS)
    kept = json.loads(page.evaluate("k => localStorage.getItem(k)", KEY) or "{}")
    page.reload()
    drawn(page)
    after = page.evaluate(COLS)
    panel()
    page.click(f"{T} .colpanel button:has-text('Reset to default')")
    page.wait_for_timeout(400)
    reset = page.evaluate(COLS)
    page.reload()
    drawn(page)
    reset_kept = page.evaluate(COLS)
    check("Purchase lines: the Columns panel at the right edge says \"Tick to show. Drag to reorder.\"; a column ticked off goes, a hidden one ticked "
          "on comes, a column dragged moves there; all kept in this browser (rp-table:purchase-lines:v1) over a reload; Reset to default puts the "
          "columns back, kept over a reload too",
          "Tick to show. Drag to reorder." in note and "Reset to default" in note and "mill" in default and "unit" not in default
          and "mill" not in changed and "unit" in changed and changed.index("order_type") < changed.index("order") and after == changed
          and "mill" in kept.get("hidden", []) and kept.get("order") and reset == default and reset_kept == default and len(page.errors) == errors0,
          f"default {default}\nchanged {changed}\nafter reload {after}\nreset {reset} / {reset_kept}; kept {kept.get('hidden')} {page.errors[errors0:][:3]}")


# ---------------------------------------------------------------- like and exact search
def search(page, app, check):
    fresh(page, app, "purchase-lines/all")
    errors0 = len(page.errors)
    rows = app.api(API + "?limit=500")["rows"]
    codes = sorted({r["code"] for r in rows if r.get("code")})
    code = next(c for c in codes if sum(1 for x in codes if x.startswith(c[:-1])) > 1)          # a code that others share all but its last letter with
    part = code[:-1].lower()

    def go(text, mode):
        page.fill(f"{T} input.search", text)
        before = len(asked(page))
        page.click(f"{T} .rctool button[aria-label^='{'Exact search' if mode == 'exact' else 'Search:'}']")
        settle(page, before)
        q = last_query(page)
        return q, total_said(page), page.evaluate(CELLS, "code")
    q1, n1, c1 = go(part, "like")
    w1 = server(app, q=part)["total"]
    q2, n2, c2 = go(code.lower(), "exact")
    w2 = server(app, q=code, match="exact")["total"]
    q3, _, _ = go(part, "exact")
    none = page.locator(f"{T} .chip.bad").all_inner_texts() + page.locator(f"{T}").all_inner_texts()
    check("Purchase lines: a like search (the code's first letters, in small letters) finds every line whose code, mill or order holds it; an exact "
          "search finds the lines of that code only (small letters too); an exact search for the first letters alone finds none and says so",
          q1.get("q") == part and q1.get("match") is None and n1 == w1 and n1 > 1 and all(part in c.lower() for c in c1 if c)
          and q2.get("match") == "exact" and n2 == w2 and n2 >= 1 and n2 < n1 and set(c2) == {code}
          and q3.get("match") == "exact" and any("No records" in t or f"No Results For: {part}" in t for t in none) and len(page.errors) == errors0,
          f"like {q1} {n1}/{w1}; exact {q2} {n2}/{w2} {set(c2)}; exact part {q3} {page.errors[errors0:][:3]}")


ON = lambda page: page.evaluate("() => [...document.querySelectorAll('.rctool .plshown .chip.on')].map(e => e.textContent.trim())")


# ---------------------------------------------------------------- saved views
def views(page, app, check):
    page.goto(f"{app.base}/?at={time.time()}#purchase-files")
    page.wait_for_selector(".stile")
    counted = int(page.evaluate("[...document.querySelectorAll('.stile')].find(t => /Purchase lines that count/.test(t.textContent)).querySelector('.sb').textContent").replace(",", ""))
    fresh(page, app)
    errors0 = len(page.errors)
    bulk = app.api(API + "?order_type=Bulk&limit=1")["total"]
    # GP, 17 Dec 2026: it opens on Bulk (the Default view), its chip Bulk picked among Bulk / Sample / Return / All lines in the
    # table's toolbar (the compact page head: no sentence above the table, no tag for the default filter)
    first = [name_of(page, f"{T} .rctool .selbtn >> nth=0"), total_said(page), last_query(page).get("order_type"), page.url.split("#")[1], ON(page),
             last_query(page).get("counts"), page.locator(f"{T} .chips .chip").count()]
    page.click(f"{T} .rctool .selbtn >> nth=0")
    offered = page.locator(rp_ui.MENU_ITEM).all_inner_texts()
    before = len(asked(page))
    page.click(".menu :is(button, wa-dropdown-item):has-text('All lines')")
    settle(page, before)
    page.wait_for_function("() => !!document.querySelector('.rctool .plshown .chip.on[data-type=all]')")
    every = [name_of(page, f"{T} .rctool .selbtn >> nth=0"), total_said(page), last_query(page).get("counts"), page.url.split("#")[1]]
    facets = app.api(API + "?limit=1")["facets"]["total"]
    # the old address of All lines, opened afresh (a browser that has never chosen a view)
    fresh(page, app, "purchase-lines/all")
    old = [name_of(page, f"{T} .rctool .selbtn >> nth=0"), total_said(page), ON(page) == ["All lines"]]
    page.click(f"{T} .rctool .selbtn >> nth=0")
    before = len(asked(page))
    page.click(".menu :is(button, wa-dropdown-item):has-text('Lines that count')")
    settle(page, before)
    drawn(page)
    back = [name_of(page, f"{T} .rctool .selbtn >> nth=0"), total_said(page), urllib.parse.unquote(page.url.split("#")[1])]
    page.click(f"{T} .rctool .selbtn >> nth=0")
    before = len(asked(page))
    page.click(".menu :is(button, wa-dropdown-item):has-text('Default')")
    settle(page, before)
    dflt = [name_of(page, f"{T} .rctool .selbtn >> nth=0"), total_said(page), last_query(page).get("order_type"), last_query(page).get("counts")]
    check("Purchase lines: the saved views are Default, Lines that count and All lines; the page opens on Bulk (the Default: GP, 17 Dec 2026), "
          "its Bulk chip picked in the toolbar (no tag under it), and All lines shows every line (#purchase-lines/all); the old address "
          "#purchase-lines/all opens All lines (its chip picked), the view Lines that count shows the same number as Purchase files' \"Purchase lines that count\"; Default is Bulk again",
          offered[:3] == ["Default", "Lines that count", "All lines"] and first[0] == "Default" and first[1] == bulk and first[2] == "Bulk" and first[5] is None
          and first[3] == "purchase-lines" and first[4] == ["Bulk"] and first[6] == 0
          and every[0] == "All lines" and every[1] == facets and every[2] is None and every[3] == "purchase-lines/all" and every[1] > first[1]
          and old == ["All lines", facets, True] and back == ["Lines that count", counted, "purchase-lines/counts=counts"] and dflt == ["Default", bulk, "Bulk", None]
          and len(page.errors) == errors0,
          f"Purchase files {counted}, bulk {bulk}; views {offered}; first {first}; all {every} of {facets}; old address {old}; back {back}; default {dflt} {page.errors[errors0:][:3]}")
    # the chips (GP, 17 Dec 2026): Return, one click, shows the returns to the supplier only, each with a red Return tag and
    # its quantity and value in brackets (never a minus sign); Bulk, one click, back to the bulk orders
    returns = app.api(API + "?order_type=Return&limit=5")
    before = len(asked(page))
    page.click(".plshown .plchips .chip[data-type='Return']")
    settle(page, before)
    drawn(page)
    ret = page.evaluate(f"""() => {{ const t = document.querySelector("{T}"), cells = c => [...t.querySelectorAll(`:is(td, .ag-cell)[col-id="${{c}}"], td[data-col="${{c}}"]`)].map(e => e.textContent.trim());
        return [t.querySelectorAll('.chips .chip').length, [...document.querySelectorAll('.plshown .plchips .chip.on')].map(e => e.textContent),
          t.querySelectorAll('.rettag').length, cells('qty'), cells('value_rs'), [...t.querySelectorAll('.negfig')].map(e => getComputedStyle(e).color)]; }}""")
    q_ret = last_query(page).get("order_type")
    # GP, 17 Dec 2026 ("Use the whole page"): the table fills its card's width, the room left over in one words column
    fills = page.evaluate("""() => { const w = document.querySelector('.gridwrap.rpag-wrap'); if (!w) return null; const p = w.parentElement, ps = getComputedStyle(p);
        return Math.round(p.clientWidth - parseFloat(ps.paddingLeft) - parseFloat(ps.paddingRight) - w.getBoundingClientRect().width); }""")
    before = len(asked(page))
    page.click(".plshown .plchips .chip[data-type='Bulk']")
    settle(page, before)
    bulk_again = [total_said(page), last_query(page).get("order_type")]
    neg = [r for r in returns["rows"] if (r["qty"] or 0) < 0]
    check("Purchase lines: the chips Bulk / Sample / Return set the order type in one click; a return line shows a red Return tag and its "
          "negative quantity and value in brackets, in red, with no minus sign",
          q_ret == "Return" and ret[0] == 0 and ret[1] == ["Return"] and ret[2] >= min(returns["total"], 1)
          and (not neg or (all(x.startswith("(") and x.endswith(")") for x in ret[3] if x) and not any("\u2212" in x or "-" in x for x in ret[3] + ret[4])
                           and len(set(ret[5])) == 1))
          and bulk_again == [bulk, "Bulk"] and len(page.errors) == errors0,
          f"{q_ret} {ret} {bulk_again} {page.errors[errors0:][:3]}")
    check("Purchase lines: the table fills the card's width (GP, 17 Dec 2026: the whole page), no room left to its right",
          fills is not None and 0 <= fills <= 12, f"{fills} px left over")


# ---------------------------------------------------------------- sort
def sort(page, app, check):
    fresh(page, app, "purchase-lines/all")
    errors0 = len(page.errors)
    got = []
    for _ in range(2):
        before = len(asked(page))
        page.click(f"{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col='qty']")
        settle(page, before)
        q = last_query(page)
        want = [r["code"] or "" for r in app.api(API + "?" + urllib.parse.urlencode({"sort": "qty", "dir": q.get("dir"), "limit": PAGE}))["rows"]]
        got.append([q.get("sort"), q.get("dir"), page.get_attribute(f"{T} :is(th, .ag-header-cell)[data-col='qty']", "aria-sort"), page.evaluate(CELLS, "code") == want])
    page.click(f"{T} .rctool button[aria-label^='Sort by']")
    before = len(asked(page))
    page.click(".menu :is(button, wa-dropdown-item):has-text('Fabric code')")
    settle(page, before)
    q = last_query(page)
    want = [r["code"] or "" for r in app.api(API + "?" + urllib.parse.urlencode({"sort": "code", "dir": q.get("dir"), "limit": PAGE}))["rows"]]
    menu_sort = [q.get("sort"), q.get("dir"), name_of(page, f"{T} .rctool button[aria-label^='Sort by']"), page.evaluate(CELLS, "code") == want]
    before = len(asked(page))
    page.click(f"{T} .rctool span > button.selbtn >> nth=0")           # the direction
    settle(page, before)
    flipped = last_query(page).get("dir")
    check("Purchase lines: a click on Quantity's heading sorts on the server, largest first (aria-sort says so, the rows the server's), a second click "
          "the other way; the sort menu sorts by Fabric code, and the direction button turns it round",
          got[0] == ["qty", "desc", "descending", True] and got[1] == ["qty", "asc", "ascending", True] and menu_sort == ["code", "asc", "Fabric code", True]
          and flipped == "desc" and len(page.errors) == errors0, f"{got} {menu_sort} {flipped} {page.errors[errors0:][:3]}")


# ---------------------------------------------------------------- the Filters panel: each of the page's former filters
def filters(page, app, check):
    fresh(page, app, "purchase-lines/all")
    errors0 = len(page.errors)
    page.click(f"{T} .rctool button[aria-label='Filters']")
    page.wait_for_selector("#drawer .attr")
    attrs = page.evaluate("() => [...document.querySelectorAll('#drawer .attr')].map(a => a.dataset.attr)")
    labels = page.evaluate("() => [...document.querySelectorAll('#drawer .attr > button > span:first-child')].map(a => a.textContent)")
    page.click("#drawer .hd button[aria-label='Close']")
    sample = app.api(API + "?limit=500")["rows"]
    facets = app.api(API + "?limit=1")["facets"]
    # Bulk alone is the page's own address (its default, GP 17 Dec 2026): another order type is picked
    pick = {"order_type": next(v for v, n in facets["order_types"] if v != "Bulk" and n), "sourcing": "Domestic", "unit": next(u for u, _ in facets["units"] if u),
            "currency": next(c for c, _ in facets["currencies"] if c), "month": facets["months"][1][0], "mill": facets["mills"][0][0], "counts": "apart",
            "group": next(r["group"] for r in sample if r.get("group")), "code": sample[3]["code"]}
    bad = []
    for fid in FORMER:
        val = pick[fid]
        page.click(f"{T} .rctool button[aria-label='Filters']")
        page.wait_for_selector(f"#drawer .attr[data-attr='{fid}']")
        page.click("#drawer .ft button:has-text('Clear')")
        page.click(f"#drawer .attr[data-attr='{fid}'] > button")
        if fid in ("group", "code"):
            page.fill(f"#drawer .attr[data-attr='{fid}'] input[type=text]", val)
        else:
            page.check(f"#drawer .attr[data-attr='{fid}'] input[type=checkbox][value={json.dumps(val)}]")
        before = len(asked(page))
        page.click("#drawer .ft button:has-text('Apply')")
        settle(page, before)
        q = last_query(page)
        want = server(app, **{fid: val})["total"]
        # an order type the toolbar's own chips name (Bulk / Sample / Return) is said by that chip, picked, not by a tag under the
        # toolbar (the compact page head, GP 17 Dec 2026); any other filter has its tag
        chip = page.locator(f"{T} .chips .chip").all_inner_texts() + [labels[0] + ": " + t for t in page.locator(f"{T} .rctool .plshown .chip.on:not([data-type=all])").all_inner_texts()]
        url = urllib.parse.unquote(urllib.parse.unquote(page.url.split("#")[1]))
        dot = page.locator(f"{T} .rctool button[aria-label='Filters'] .dot").count()
        ok = q.get(fid) == val and total_said(page) == want and want > 0 and any(chip_text.startswith(labels[FORMER.index(fid)]) for chip_text in chip) and url == f"purchase-lines/{fid}={val}" and dot == 1
        if not ok:
            bad.append(f"{fid}={val}: asked {q.get(fid)!r}, shown {total_said(page)} vs {want}, chips {chip}, address {url}, dot {dot}")
    # the address of a filter, opened afresh, keeps it
    page.goto(f"{app.base}/?at={time.time()}#purchase-lines/" + urllib.parse.quote(f"counts=apart&sourcing=Domestic", safe=""))
    drawn(page)
    kept = [last_query(page).get("counts"), last_query(page).get("sourcing"), total_said(page) == server(app, counts="apart", sourcing="Domestic")["total"]]
    check("Purchase lines: the Filters panel holds the page's former filters (Order type, Mode of sourcing, Unit, Currency, Month, Mill, Counts in the "
          "figures, Fab group, Fabric code); each, ticked or typed and applied, is asked of the server, the count is its total, its chip shows, the funnel "
          "has its dot and the address keeps it; an address with filters opened afresh keeps them; and the order's exact filter, Order (Dec 11 J11: "
          "checks/ordergroups_browser.py opens it from Order group)",
          attrs == FORMER + ["po"] and labels == ["Order type", "Mode of sourcing", "Unit", "Currency", "Month", "Mill", "Counts in the figures", "Fab group", "Fabric code", "Order"]
          and not bad and kept == ["apart", "Domestic", True] and len(page.errors) == errors0, f"{attrs} {labels} {bad} {kept} {page.errors[errors0:][:3]}")


# ---------------------------------------------------------------- ⋮: export as shown, and the ticked rows
def export(page, app, check):
    fresh(page, app)
    errors0 = len(page.errors)
    heads = page.evaluate(HEADS)[1:]          # the select column has no heading
    first = page.evaluate(CELLS, "order")
    n = total_said(page)
    more_menu(page)
    offered = page.locator(rp_ui.MENU_ITEM).all_inner_texts()
    page.mouse.click(700, 5)
    files = {}
    for fmt, words in (("csv", "Export CSV, as shown"), ("xlsx", "Export Excel, as shown")):
        more_menu(page)
        with page.expect_download(timeout=120000) as dl:
            page.click(f".menu :is(button, wa-dropdown-item):has-text('{words}')")
        files[fmt] = read_file(dl.value, fmt)
    bad = [f"{fmt}: {name} {fh[:5]} vs {heads[:5]}; {len(rows)} rows vs {n}; {[r[heads.index('Order')] for r in rows[:3]]} vs {first[:3]}"
           for fmt, (name, fh, rows) in files.items()
           if not (name.endswith("." + fmt) and fh == heads and len(rows) == n and [r[heads.index("Order")] for r in rows[:PAGE]] == first)]
    # three rows ticked: the ticked export holds them, and only them
    boxes = page.locator(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row) input.cb")
    # dec11 table step review: AG Grid keeps the grid and updates its rows in place; a row ticked then unticked loses "picked"
    picked_n = f"""() => document.querySelectorAll("{T} .rpag .ag-row.picked").length"""
    ag = page.locator(f"{T} .rpag").count() > 0          # AG Grid's table, else today's (AG Grid could not load): nothing to wait for then
    on = off = 0
    if ag:
        boxes.nth(1).check()
        page.wait_for_function(f"() => ({picked_n})() > 0")
        on = page.evaluate(picked_n)
        boxes.nth(1).uncheck()
        page.wait_for_function(f"""() => !document.querySelector("{T} .rpag:not([data-drawn])")""")
        page.wait_for_timeout(300)
        off = page.evaluate(picked_n)
    check("Purchase lines (Order): a row ticked then unticked loses \"picked\" (the table drawn again in place)",
          not ag or (on >= 1 and off == 0), f"{ag} {on} {off}")
    for i in (0, 2, 5):
        boxes.nth(i).check()
    picked = [first[i] for i in (0, 2, 5)]
    more_menu(page)
    offered2 = page.locator(rp_ui.MENU_ITEM).all_inner_texts()
    with page.expect_download(timeout=120000) as dl:
        page.click(".menu :is(button, wa-dropdown-item):has-text('Export the 3 ticked, CSV')")
    name, th, trows = read_file(dl.value, "csv")
    bar = page.locator("#selbar:not([hidden]) .n").all_inner_texts()
    check("Purchase lines: ⋮ offers Columns…, Export CSV and Excel as shown, and with rows ticked their export; as shown is a file of the columns shown in "
          "their order, every line the view keeps (not only the page loaded), in the order shown; the ticked rows' file holds those rows only",
          "Columns…" in offered and "Export CSV, as shown" in offered and "Export Excel, as shown" in offered and not bad
          and "Export the 3 ticked, CSV" in offered2 and "Export the 3 ticked, Excel" in offered2 and bar == ["3"]
          and th == heads and sorted(r[heads.index("Order")] for r in trows) == sorted(picked) and len(trows) == 3 and len(page.errors) == errors0,
          f"{offered} {bad} {offered2} bar {bar}; ticked {name} {th[:4]} {[r[heads.index('Order')] for r in trows]} vs {picked} {page.errors[errors0:][:3]}")
    page.click("#selbar .clear")


# ---------------------------------------------------------------- card view
def cards(page, app, check):
    fresh(page, app)
    errors0 = len(page.errors)
    page.click(f"{T} .rctool button[aria-label='Cards']")
    page.wait_for_selector(f"{T} .cards .card")
    n = page.locator(f"{T} .cards .card").count()
    first = page.inner_text(f"{T} .cards .card >> nth=0")
    slider = page.locator(f"{T} .rctool input.slider").count()
    page.reload()
    drawn(page)
    kept = page.locator(f"{T} .cards .card").count()
    page.click(f"{T} .rctool button[aria-label='List']")
    page.wait_for_selector(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)")
    check("Purchase lines: the card view shows the rows loaded as cards (the fabric code, the date, the figures), with the card size slider, kept over a "
          "reload; the list view comes back",
          n == PAGE and kept == PAGE and slider == 1 and "Quantity" in first and "Price" in first and len(page.errors) == errors0,
          f"{n} cards, kept {kept}, slider {slider}, {first[:80]!r} {page.errors[errors0:][:3]}")


# ---------------------------------------------------------------- the table tool's earlier view (rp-grid), read once
def migration(page, app, check):
    """The view the earlier table tool kept ("rp-grid:purchase-lines:v1", part F3): every line chosen ("all") opens All lines,
    a filter of its kept; its hidden column and its sort kept; the old key removed once read (the cold review of F3-C)."""
    got, errors0 = {}, len(page.errors)
    for name, filters in (("all", {"all": "1"}), ("apart", {"counts": "apart"})):
        old = {"v": 1, "order": [], "hidden": ["mill"], "shown": [], "widths": {}, "sort": {"id": "qty", "dir": "asc"}, "filters": filters, "mode": None}
        page.goto(f"{app.base}/?at={time.time()}#dashboard")
        page.evaluate("""o => { for (const k of Object.keys(localStorage)) if (/purchase-lines/.test(k)) localStorage.removeItem(k);
            localStorage.setItem('rp-grid:purchase-lines:v1', JSON.stringify(o)); }""", old)
        page.asked.clear()
        page.goto(f"{app.base}/?at={time.time()}#purchase-lines")
        page.wait_for_function("() => /purchase-lines\\/./.test(location.hash)", timeout=30000)
        drawn(page)
        page.wait_for_timeout(500)
        q = last_query(page)
        got[name] = [name_of(page, f"{T} .rctool .selbtn >> nth=0"), urllib.parse.unquote(urllib.parse.unquote(page.url.split("#")[1])), q.get("counts"), q.get("sort"), q.get("dir"),
                     "mill" in page.evaluate(COLS), page.evaluate("() => [localStorage.getItem('rp-grid:purchase-lines:v1'), !!localStorage.getItem('rp-table:purchase-lines:v1')]")]
    page.evaluate("() => { for (const k of Object.keys(localStorage)) if (/purchase-lines/.test(k)) localStorage.removeItem(k); }")
    check("Purchase lines: the earlier table tool's view kept in this browser (rp-grid:purchase-lines:v1) is read once: every line chosen opens All "
          "lines (#purchase-lines/all), a filter of its stays; its hidden column and its sort are kept; the old key is removed",
          got["all"] == ["All lines", "purchase-lines/all", None, "qty", "asc", False, [None, True]]
          and got["apart"] == ["Default", "purchase-lines/counts=apart", "apart", "qty", "asc", False, [None, True]] and len(page.errors) == errors0,
          f"{got} {page.errors[errors0:][:3]}")


# ---------------------------------------------------------------- a phone
def on_phone(page, app, check):
    fresh(page, app, phone=True)
    errors0 = len(page.errors)
    kids = page.evaluate(f"""() => [...document.querySelector("{T} .rctool").children].map(e => e.tagName === 'INPUT' ? 'search' : e.getAttribute('aria-label'))""")
    rows = page.evaluate(f"""() => [...document.querySelectorAll("{T} .crows .crow")].map(c => c.getBoundingClientRect().right <= innerWidth + 1)""")
    sideways = page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    count = page.inner_text(f"{T} .chips .count")
    page.click(f"{T} .rctool .sfbtn")
    page.wait_for_selector(".bsheet .sfsheet")
    sheet = page.inner_text(".bsheet .sfsheet")
    page.click(".bsheet button:has-text('Done')")
    page.wait_for_function("() => !document.querySelector('.bsheet')")
    check("Purchase lines on an iPhone 13: the phone's toolbar (the sub-tab switch Order · Order group first, GP 17 Dec 2026; the search, Sort and filter, ⋮), the rows as compact rows inside the screen, the count under "
          "the toolbar, nothing sideways; Sort and filter offers the search's kind, the saved views, the sort and the filters",
          kids == ["Order", "search", "Sort and filter", "More"] and len(rows) == PAGE and all(rows) and sideways and re.fullmatch(r"\d+ of [\d,]+ records", count) is not None
          and all(w in sheet for w in ("Contains", "Exact", "Saved search", "Sort by", "Filters")) and len(page.errors) == errors0,
          f"{kids} {len(rows)} rows inside {all(rows)} sideways ok {sideways} {count!r} {sheet[:120]!r} {page.errors[errors0:][:3]}")


# ---------------------------------------------------------------- paging: only on the reader's own scroll
def paging(page, app, look, phone, check):
    fresh(page, app, "purchase-lines/all", phone)
    errors0 = len(page.errors)
    total = server(app)["total"]
    page.settle(0.6)          # its requests in, then 0.6 s with none (was a fixed 2.5 s)
    first = [len(asked(page)), page.evaluate(ROWS, phone)]
    rows_at = f"{T} " + (".crows .crow" if phone else ":is(table, .rpag).grid :is(tbody tr, .ag-row)")
    page.evaluate("s => { document.querySelector(s).dataset.mark = 'kept'; }", rows_at)          # the next page is added, nothing drawn again
    if phone:
        page.mouse.move(195, 500)
        page.mouse.wheel(0, 200000)
    else:
        page.hover(f"{T} :is(.gridscroll, .ag-grid-viewport)")
        page.mouse.wheel(0, 200000)
    try:
        page.wait_for_function("([s, n]) => document.querySelectorAll(s).length >= n", arg=[rows_at, 2 * PAGE], timeout=30000)
    except Exception:  # noqa: BLE001 - said by the check
        pass
    page.settle(0.6)          # its requests in, then 0.6 s with none (was a fixed 2.5 s)
    second = [len(asked(page)), page.evaluate(ROWS, phone)]
    kept = page.evaluate("s => (document.querySelector(s) || {dataset: {}}).dataset.mark === 'kept'", rows_at)
    q = last_query(page)
    # a scroll made by the page itself (as a redraw putting the scroll back does), not the reader: no page asked for
    page.evaluate(f"""ph => {{ const sc = document.querySelector("{T} :is(.gridscroll, .ag-grid-viewport)"); if (ph || !sc) scrollTo(0, 1e9); else sc.scrollTop = 1e9; }}""", phone)
    page.settle(0.6)          # its requests in, then 0.6 s with none (was a fixed 2.5 s)
    third = len(asked(page))
    check(f"Purchase lines ({look}), pages of {PAGE}: opened and left alone, only the first page is asked for ({PAGE} of {total} lines); the reader's "
          f"own scroll to the end asks for the next page only (offset {PAGE}), added under the rows shown (the first row's element kept); a scroll "
          "made by the page asks for none",
          total > 300 and first == [1, PAGE] and second == [2, 2 * PAGE] and kept and q.get("offset") == str(PAGE) and q.get("limit") == str(PAGE)
          and third == 2 and len(page.errors) == errors0,
          f"first {first}, after the scroll {second} {q}, kept {kept}, after the page's own scroll {third} {page.errors[errors0:][:3]}")
    # the next page failing (once): the rows shown stay, the error and Try again where the next page goes; Try again asks
    # for that page only (moved here from checks/f3_browser.py's next_page, part F3-C)
    failed = {"n": 0}

    def fail_once(route):
        if failed["n"] == 0 and f"offset={2 * PAGE}" in route.request.url:
            failed["n"] += 1
            return route.fulfill(status=500, content_type="application/json", body=json.dumps({"detail": "Made-up failure (plines check)"}))
        return route.continue_()
    at_lines = lambda url: API + "?" in url  # noqa: E731 - a glob's "?" is not a plain question mark
    page.route(at_lines, fail_once)
    if phone:
        page.mouse.move(195, 500)
    else:
        page.hover(f"{T} :is(.gridscroll, .ag-grid-viewport)")
    page.mouse.wheel(0, 200000)
    try:
        page.wait_for_selector(f"{T} .rpt-moreerr button", timeout=30000)
    except Exception:  # noqa: BLE001 - said by the check
        pass
    after_fail = [page.locator(rows_at).count(), page.locator(f"{T} .rpt-moreerr").count(), failed["n"]]
    words = page.inner_text(f"{T} .rpt-moreerr") if after_fail[1] else ""
    before_retry = len(asked(page))
    if after_fail[1]:
        page.click(f"{T} .rpt-moreerr button")
        try:
            page.wait_for_function("([s, n]) => document.querySelectorAll(s).length >= n", arg=[rows_at, 3 * PAGE], timeout=30000)
        except Exception:  # noqa: BLE001 - said by the check
            pass
    page.settle(0.3)
    retried = [page.locator(rows_at).count(), len(asked(page)) - before_retry, last_query(page).get("offset")]
    page.unroute(at_lines)
    page.errors[errors0:] = [e for e in page.errors[errors0:] if "status of 500" not in e]          # the made-up failure's own console line
    check(f"Purchase lines ({look}): the next page failing keeps the {2 * PAGE} rows shown, says so with Try again where the next page goes, and "
          f"Try again asks for that page only (offset {2 * PAGE})",
          after_fail == [2 * PAGE, 1, 1] and "Made-up failure" in words and retried == [3 * PAGE, 1, str(2 * PAGE)] and len(page.errors) == errors0,
          f"after the failure {after_fail} {words!r}, retried {retried} {page.errors[errors0:][:3]}")

    # a damaged or older view kept in this browser: the default (Bulk), without a word
    bad = []
    for v in ("{not json", json.dumps({"v": 0, "hidden": ["code"], "sort": {"field": "nope", "dir": "up"}}), json.dumps([1, 2]),
              json.dumps({"v": 1, "order": "x", "hidden": 5, "sort": {"field": "qty", "dir": "sideways"}, "filters": {"counts": "<b>", "nope": ["x"]}, "saved": 7, "view": "?"})):
        page.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, v])
        page.asked.clear()
        page.goto(f"{app.base}/?at={time.time()}#purchase-lines")
        drawn(page, phone)
        q = last_query(page)
        if not (q.get("order_type") == "Bulk" and q.get("sort") == "date" and q.get("dir") == "desc" and page.evaluate(ROWS, phone) == PAGE
                and page.url.endswith("#purchase-lines") and len(page.errors) == errors0):
            bad.append(f"{v[:30]}: {q} {page.url} {page.errors[errors0:][:2]}")
    page.evaluate("k => localStorage.removeItem(k)", KEY)
    check(f"Purchase lines ({look}): a damaged or older view kept in this browser gives the default view (Bulk, newest first), without an error",
          not bad, "; ".join(bad))
