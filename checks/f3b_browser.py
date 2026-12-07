"""Part F3-B's browser checks (GP, 4 Dec 2026: the one table tool on the small lists too), called from check_browser.py's
section "f3b" with one line. The small lists are held in the browser (RP.grid's local mode, web/pages/grid.js): on a
computer and an iPhone 13, for the Negotiation desk, Right cost's Mills tab, Uploads, the meeting sheets' mills, a
fabric's quote history, Yarn forecast's every yarn and our mills' prices: the rows as cards on a phone (every one: no
paging), a sort and a filter (or the search) made in the browser (nothing asked of the server), a column hidden (and kept
over a reload) and shown again, Export as CSV and as Excel matching what is shown (the headings in their order, every row,
the rows in their order), and a damaged saved view falling back to the default without a word.

And the fourth review's findings on the big lists' table (Purchase lines): a further page answered from the offline copy is
refused, with Try again (and the service worker never keeps or serves such a page); keys, a wheel or a swipe aimed at a
control, or a swipe towards the start, ask for no page; a refusal's detail given as a list is said in words.

An app of its own, on the run's setup data, with quotes made up here (made-up mills and codes of their own, as
checks/negotiate_browser.py uploads its own). `cb` is check_browser itself (its App, the desktop size, the start-up
script, the console messages ignored)."""
import csv
import io
import json
import re
import time
import urllib.parse

MILL_A, MILL_B = "MU Grid Weaving Co", "MU Grid Looms"
G1, G2 = dict(EPI=132, PPI=76), dict(EPI=144, PPI=88)
PRICE_MILL = "MU Grid Yarn Mill"

HEADS = """g => [...document.querySelectorAll(`.rpg[data-grid="${g}"] table.rpg-t thead th`)].map(t => t.textContent.replace(/[▲▼]/g, '').trim())"""
CELLS = """([g, c]) => [...document.querySelectorAll(`.rpg[data-grid="${g}"] table.rpg-t tbody td[data-col="${c}"]`)].map(t => t.textContent.replace(/\\s+/g, ' ').trim())"""
ROWS = """([g, ph]) => document.querySelectorAll(`.rpg[data-grid="${g}"] ` + (ph ? '.rpg-card' : 'table.rpg-t tbody tr')).length"""


def setup(app):
    """The made-up sheets, uploaded through the Calculator as a buyer does, costed; a made-up mill's yarn price typed."""
    import masters
    import negotiate_browser as nb
    base = dict(masters.EXAMPLE_ROW)

    def row(code, mill, price, metres, size, g):
        return dict(base, **{"Fabric code": code, "Supplier": mill, "Quoted price (Rs/m)": price, "Order quantity (m)": metres, "Order size": size}, **g)
    up = [nb._upload(app, "mug_first.xlsx", [row("MUG1", MILL_A, 262, 600, "Below 1,000 m", G1), row("MUG2", MILL_A, 251, 500, "Below 1,000 m", G1),
                                             row("MUG3", MILL_A, 172, 1200, "1,000 to 3,000 m", G2)], MILL_A),
          nb._upload(app, "mug_rival.xlsx", [row("MUG1", MILL_B, 241, 1500, "1,000 to 3,000 m", G1)], MILL_B)]
    for _ in range(300):
        rows = [r for r in app.costs() if r["source"] == "Fabric list" and r.get("upload_id") in up]
        if len(rows) == 4 and not any(r.get("band") == "Working it out" for r in rows):
            break
        time.sleep(1)
    else:
        raise RuntimeError(f"the made-up quotes were not costed: {up}")
    yarn = app.api("/api/yarn-data/prices?scope=mills")["yarns"][0]["key"]
    app.api("/api/yarn-data/prices", {"scope": "mills", "rows": [{"yarn_key": yarn, "month": "2026-10", "rate": 160, "mill": PRICE_MILL, "gst": False, "note": "made up"},
                                                                {"yarn_key": yarn, "month": "2026-09", "rate": 155, "mill": PRICE_MILL, "gst": False, "note": "made up"}]})
    for _ in range(600):            # a price kept works the forecast out again: the pages read once it has ended
        if not app.api("/api/forecast/status")["training"]:
            break
        time.sleep(1)
    return sorted(rows, key=lambda r: int(r["id"]))


def lists(app, key):
    """Each small list: where it is, its table's id, the column shown as its own value (compared with the file), the column
    sorted, a column hidden, its filter (a drop-down, or the search) and how many rows the filter keeps (from the server's
    answer the page reads), and every row."""
    desk = app.api("/api/desk")["rows"]
    calc = app.api("/api/calculator")
    mills = app.api("/api/meeting/mills")["mills"]
    hist = app.api("/api/quotes/history?code=MUG1")["rows"]
    yarns = app.api("/api/forecast")["yarns"]
    prices = app.api("/api/yarn-data/prices?scope=mills")["rows"]
    tab = lambda name: lambda page: (page.click(f".main .tabs .tab:has-text('{name}')"))
    return [
        {"name": "Negotiation desk", "addr": "rightcost", "then": tab("Negotiation desk"), "gid": "desk", "idcol": "mill", "sort": "quote", "hide": "metres",
         "filter": ("mill", MILL_A), "keeps": sum(r["mill"] == MILL_A for r in desk), "all": len(desk)},
        {"name": "Mills", "addr": "rightcost", "then": tab("Mills"), "gid": "calc-mills", "idcol": "mill", "sort": "rows", "hide": "quoted",
         "search": MILL_A, "keeps": sum(m["mill"] == MILL_A for m in calc["mills"]), "all": len(calc["mills"])},
        {"name": "Uploads", "addr": "uploads", "gid": "uploads", "idcol": "file", "sort": "rows_now", "hide": "terms_words",
         "filter": ("mill", MILL_A), "keeps": sum(u.get("mill") == MILL_A for u in calc["uploads"]), "all": len(calc["uploads"])},
        {"name": "Meeting sheets", "addr": "meeting", "gid": "meeting-mills", "idcol": "mill", "sort": "mill", "hide": "fabrics",
         "search": MILL_A, "keeps": sum(m["mill"] == MILL_A for m in mills), "all": len(mills)},
        {"name": "Quote history", "addr": "item/" + urllib.parse.quote(key, safe=""), "then": lambda page: page.click(".dtabs .tab:has-text('Negotiation')"),
         "gid": "quote-history", "idcol": "mill", "sort": "price", "hide": "upload", "filter": ("mill", MILL_A), "keeps": sum(x["mill"] == MILL_A for x in hist), "all": len(hist)},
        {"name": "Yarn forecast, every yarn", "addr": "forecast", "gid": "forecast-yarns",
         "idcol": "c0", "sort": "c0", "hide": "c2", "search": "cotton", "keeps": None, "all": len(yarns)},
        {"name": "Our mills' prices", "addr": "forecast/mills", "gid": "forecast-mill-prices", "idcol": "c0", "sort": "c2", "hide": "c5", "keeps": None, "all": len(prices)},
    ]


def drawn(page, gid, phone):
    page.wait_for_function("""([g, ph]) => { const e = document.querySelector(`.rpg[data-grid="${g}"]`);
        return e && !e.querySelector('.skel, .rp-skel') && e.querySelector(ph ? '.rpg-card, .rpg-empty, table.rpg-t' : 'table.rpg-t tbody tr, .rpg-empty'); }""",
                           arg=[gid, phone], timeout=60000)
    page.wait_for_timeout(300)


def sheet(page, gid):
    page.click(f".rpg[data-grid='{gid}'] .rpg-sf")
    page.wait_for_selector(".bsheet .rpg-sheet")


def close_sheet(page):
    page.click(".bsheet .bsfoot button:has-text('Done'), .bsheet button:has-text('Done')")
    page.wait_for_function("() => !document.querySelector('.bsheet')")


def export(page, fmt, opener):
    with page.expect_download(timeout=120000) as dl:
        opener(fmt)
    raw = open(dl.value.path(), "rb").read()
    if fmt == "csv":
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    else:
        import openpyxl
        ws = openpyxl.load_workbook(io.BytesIO(raw), read_only=True).worksheets[0]
        rows = [["" if v is None else v for v in r] for r in ws.iter_rows(values_only=True)]
    return dl.value.suggested_filename, rows[0] if rows else [], rows[1:]


def text(v):
    return re.sub(r"\s+", " ", str(v if v is not None else "")).strip()


def num(v):
    try:
        return float(str(v).replace(",", "").replace("−", "-"))
    except ValueError:
        return None


def api_asked(page):
    return [u for u in page.asked if "/api/" in u and "/download" not in u]


def one_small(page, app, lst, look, phone, check):
    gid, name, idcol = lst["gid"], lst["name"], lst["idcol"]
    page.goto(f"{app.base}/?at={time.time()}#dashboard")
    page.evaluate("() => { for (const k of Object.keys(localStorage)) if (k.startsWith('rp-grid:')) localStorage.removeItem(k); }")

    def open_():
        page.goto(f"{app.base}/?at={time.time()}#{lst['addr']}")
        if lst.get("then"):
            page.wait_for_selector(".main .tabs, .dtabs", timeout=60000)
            lst["then"](page)
        drawn(page, gid, phone)
    open_()
    errors0 = len(page.errors)
    rows_at = f".rpg[data-grid='{gid}'] " + (".rpg-card" if phone else "table.rpg-t tbody tr")

    # ---- every row at once (no paging); a phone: as cards inside the screen, then the table chosen in the sheet
    n_all = page.evaluate(ROWS, [gid, phone])
    more = page.locator(f".rpg[data-grid='{gid}'] .rpg-more").count()
    if phone:
        inside = page.evaluate("""g => [...document.querySelectorAll(`.rpg[data-grid="${g}"] .rpg-card`)].every(c => c.getBoundingClientRect().right <= innerWidth + 1)""", gid)
        check(f"F3-B {name} on an iPhone 13: every row as a card (all {lst['all']}, no paging), inside the screen, nothing sideways, Sort and filter in the toolbar",
              n_all == lst["all"] > 0 and not more and inside and page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
              and page.locator(f".rpg[data-grid='{gid}'] .rpg-sf").count() == 1 and len(page.errors) == errors0, f"{n_all} of {lst['all']} {more} {inside} {page.errors[errors0:][:3]}")
        sheet(page, gid)
        page.click(".bsheet .rpg-sheet button:has-text('Table')")
        close_sheet(page)
        drawn(page, gid, phone)
        rows_at = f".rpg[data-grid='{gid}'] table.rpg-t tbody tr"
    else:
        check(f"F3-B {name} ({look}): every row in the table at once (all {lst['all']}, no paging)", n_all == lst["all"] > 0 and not more and len(page.errors) == errors0,
              f"{n_all} of {lst['all']} {page.errors[errors0:][:3]}")

    # ---- a sort: in the browser (nothing asked); the heading says so; the rows in that order (read back from the export)
    asked0 = len(api_asked(page))
    if phone:
        sheet(page, gid)
        page.select_option(".bsheet .rpg-sheet select[aria-label='Sort by']", lst["sort"])
        page.wait_for_timeout(200)
        close_sheet(page)
    else:
        page.click(f".rpg[data-grid='{gid}'] table.rpg-t thead th[data-col='{lst['sort']}'] .rpg-sh")
    page.wait_for_timeout(300)
    aria = page.get_attribute(f".rpg[data-grid='{gid}'] th[data-col='{lst['sort']}']", "aria-sort")

    def opener(fmt):
        if phone:
            sheet(page, gid)
            page.click(f".bsheet .rpg-sheet button[data-fmt='{fmt}']")
        else:
            page.click(f".rpg[data-grid='{gid}'] .rpg-exp")
            page.click(".menu button:has-text('" + ("CSV, as shown" if fmt == "csv" else "Excel, as shown") + "')")

    def matches_shown(fmt):
        heads = [x for x in page.evaluate(HEADS, gid) if x != "Actions"]
        ids = page.evaluate(CELLS, [gid, idcol])
        fname, fh, frows = export(page, fmt, opener)
        at = heads.index(page.evaluate("([g, c]) => document.querySelector(`.rpg[data-grid=\"${g}\"] th[data-col=\"${c}\"]`).textContent.replace(/[▲▼]/g, '').trim()", [gid, idcol]))
        got = [text(r[at]) for r in frows] if frows and at < len(frows[0]) else []
        return fname, [text(x) for x in fh], frows, heads, ids, got
    fname, fh, frows, heads, ids, got = matches_shown("csv")
    sort_head = page.evaluate("([g, c]) => document.querySelector(`.rpg[data-grid=\"${g}\"] th[data-col=\"${c}\"]`).textContent.replace(/[▲▼]/g, '').trim()", [gid, lst["sort"]])
    vals = [r[fh.index(sort_head)] for r in frows] if sort_head in fh else []
    have = [v for v in vals if text(v) != ""]
    # a figure's order checked strictly; a text's as the browser orders it (its own rules for numbers inside a word)
    figures = bool(have) and all(num(v) is not None for v in have)
    keyed = [num(v) for v in have] if figures else [text(v) for v in have]
    order_ok = not figures or keyed == sorted(keyed, reverse=aria == "descending")
    check(f"F3-B {name} ({look}): a sort by {lst['sort']} made in the browser (nothing asked of the server), its heading says so (aria-sort), the rows "
          "in that order, blanks last",
          aria in ("ascending", "descending") and len(api_asked(page)) == asked0 and order_ok and vals[:len(have)] == have and len(page.errors) == errors0,
          f"{aria} asked {len(api_asked(page)) - asked0} {keyed[:6]} {page.errors[errors0:][:3]}")
    check(f"F3-B {name} ({look}): Export, CSV as shown: the headings shown in their order (the buttons' column left out), every row, in the order shown",
          fname.endswith(".csv") and fh == heads and len(frows) == len(ids) == lst["all"] and got == ids, f"{fname} {fh[:6]} vs {heads[:6]}; {len(frows)} rows; {got[:4]} vs {ids[:4]}")

    # ---- a filter (its drop-down) or the search: in the browser; the count "n of all"; then the Excel as shown
    asked0 = len(api_asked(page))
    if lst.get("filter") or lst.get("search"):
        if lst.get("filter"):
            fid, fval = lst["filter"]
            if phone:
                sheet(page, gid)
                page.select_option(f".bsheet .rpg-sheet select[data-filter='{fid}']", fval)
                page.wait_for_timeout(200)
                close_sheet(page)
            else:
                page.select_option(f".rpg[data-grid='{gid}'] .rpg-bar select[data-filter='{fid}']", fval)
            how = f"the filter {fid} = {fval}"
        else:
            page.fill(f".rpg[data-grid='{gid}'] input.search", lst["search"])
            how = f"the search {lst['search']!r}"
        page.wait_for_timeout(600)
        n = page.locator(rows_at).count()
        count = page.inner_text(f".rpg[data-grid='{gid}'] .count")
        row_text = page.evaluate("s => [...document.querySelectorAll(s)].map(r => r.textContent.toLowerCase())", rows_at)
        word = (lst["filter"][1] if lst.get("filter") else lst["search"]).lower()
        keeps = lst["keeps"] if lst["keeps"] is not None else n
        check(f"F3-B {name} ({look}): {how} made in the browser (nothing asked of the server): the rows it keeps, the count says how many of all",
              n == keeps and 0 < n <= lst["all"] and all(word in t for t in row_text) and len(api_asked(page)) == asked0
              and (n == lst["all"] or f"of {lst['all']}" in count.replace(",", "")) and len(page.errors) == errors0,
              f"{n} vs {keeps} of {lst['all']} {count!r} asked {len(api_asked(page)) - asked0} {page.errors[errors0:][:3]}")
    fname, fh, frows, heads, ids, got = matches_shown("xlsx")
    check(f"F3-B {name} ({look}): Export, Excel as shown: the headings shown in their order, the rows the filter keeps, in the order shown",
          fname.endswith(".xlsx") and fh == heads and len(frows) == len(ids) == page.locator(rows_at).count() and got == ids,
          f"{fname} {fh[:6]} vs {heads[:6]}; {len(frows)} rows vs {len(ids)}; {got[:4]} vs {ids[:4]}")

    # ---- a column hidden under Columns…, kept over a reload; shown again
    def columns_panel():
        if phone:
            sheet(page, gid)
            page.click(".bsheet .rpg-sheet .rpg-cols")
            page.wait_for_selector(".bsheet .colpanel")
        else:
            page.click(f".rpg[data-grid='{gid}'] .rpg-bar .rpg-cols")
            page.wait_for_selector(f".rpg[data-grid='{gid}'] .colpanel")

    def tick(on):
        box = page.locator(f".colpanel label[data-col='{lst['hide']}'] input[type=checkbox]")
        if box.is_checked() != on:
            box.click()
        page.wait_for_timeout(200)
        if phone:
            close_sheet(page)
        else:
            page.click(f".rpg[data-grid='{gid}'] .colpanel button[aria-label='Close']")
    th = f".rpg[data-grid='{gid}'] table.rpg-t th[data-col='{lst['hide']}']"
    was = page.locator(th).count()
    columns_panel()
    tick(False)
    gone = page.locator(th).count()
    kept = json.loads(page.evaluate("k => localStorage.getItem(k)", f"rp-grid:{gid}:v1") or "{}")
    open_()
    after_reload = page.locator(th).count()
    columns_panel()
    tick(True)
    back = page.locator(th).count()
    check(f"F3-B {name} ({look}): Columns… hides a column, kept in this browser under rp-grid:{gid}:v1 (a reload keeps it hidden), and ticking it shows it again",
          was == 1 and gone == 0 and after_reload == 0 and back == 1 and lst["hide"] in kept.get("hidden", []) and kept.get("v") == 1 and len(page.errors) == errors0,
          f"{was} {gone} {after_reload} {back} {kept} {page.errors[errors0:][:3]}")

    # ---- a damaged or older saved view: the default, without a word
    bads = ("{not json", json.dumps({"v": 0, "hidden": [idcol], "sort": {"id": "nope", "dir": "up"}}), json.dumps([1, 2]),
            json.dumps({"v": 1, "order": "x", "hidden": 5, "sort": {"id": lst["sort"], "dir": "sideways"}, "filters": {"mill": "x" * 300, "nope": "y"}, "mode": 7}))
    for bad in bads:
        page.evaluate("([k, v]) => localStorage.setItem(k, v)", [f"rp-grid:{gid}:v1", bad])
        open_()
        n = page.evaluate(ROWS, [gid, phone])
        ok = len(page.errors) == errors0 and n == lst["all"]
        check(f"F3-B {name} ({look}): a damaged or older saved view in this browser ({bad[:30]}) gives the default view (every row), without an error", ok,
              f"{n} of {lst['all']} {page.errors[errors0:][:3]}")
        if not ok:
            break
    page.evaluate("k => localStorage.removeItem(k)", f"rp-grid:{gid}:v1")


# ---------------------------------------------------------------- the first review of F3-B
def review_b1(page, app, look, phone, check):
    """A filter's value against the row's own field (Status: Agreed keeps a row agreed at a price, shown as "Agreed at
    Rs …"); a saved filter value its drop-down no longer offers dropped (not filtering unseen behind "all"); a month column
    in time order and a figure said in words by its number; a phone's card without the columns hidden."""
    errors0 = len(page.errors)
    # ---- 1. Status: Agreed. The desk's answer as the page reads it, one made-up mill's row agreed at a price (nothing saved)
    real = app.api("/api/desk")
    mine = [r for r in real["rows"] if r["mill"] == MILL_A]
    agreed_id = mine[0]["id"]

    def desk_answer(route):
        d = json.loads(json.dumps(real))
        for r in d["rows"]:
            if r["id"] == agreed_id:
                r.update(status="Agreed", agreed_price=250.5)
        route.fulfill(status=200, content_type="application/json", body=json.dumps(d))
    page.route(re.compile(r".*/api/desk(\?.*)?$"), desk_answer)
    page.goto(f"{app.base}/?at={time.time()}#dashboard")
    page.evaluate("() => { for (const k of Object.keys(localStorage)) if (k.startsWith('rp-grid:')) localStorage.removeItem(k); }")

    def desk():
        page.goto(f"{app.base}/?at={time.time()}#rightcost")
        page.wait_for_selector(".main .tabs", timeout=60000)
        page.click(".main .tabs .tab:has-text('Negotiation desk')")
        drawn(page, "desk", phone)

    def pick(fid, v):
        if phone:
            sheet(page, "desk")
            page.select_option(f".bsheet .rpg-sheet select[data-filter='{fid}']", v)
            page.wait_for_timeout(200)
            close_sheet(page)
        else:
            page.select_option(f".rpg[data-grid='desk'] .rpg-bar select[data-filter='{fid}']", v)
        page.wait_for_timeout(400)
    desk()
    pick("status", "Agreed")
    rows_at = ".rpg[data-grid='desk'] " + (".rpg-card" if phone else "table.rpg-t tbody tr")
    n = page.locator(rows_at).count()
    shown = " ".join(page.evaluate("s => [...document.querySelectorAll(s)].map(r => r.textContent)", rows_at))
    want = sum(r["status"] == "Agreed" for r in real["rows"]) + (mine[0]["status"] != "Agreed")
    check(f"F3-B review ({look}): the desk's Status: Agreed keeps a row agreed at a price (shown as \"Agreed at Rs …\"), filtered by its status itself",
          n == want >= 1 and MILL_A in shown and "250.50" in shown and len(page.errors) == errors0, f"{n} vs {want} {shown[:160]!r} {page.errors[errors0:][:3]}")
    page.unroute(re.compile(r".*/api/desk(\?.*)?$"))

    # ---- 3. a saved filter value no longer offered: dropped (every row, the drop-down at all, the view kept without it)
    page.evaluate("k => localStorage.setItem(k, JSON.stringify({ v: 1, filters: { mill: 'MU Gone Mill', status: 'Open' } }))", "rp-grid:desk:v1")
    desk()
    opens = sum(r["status"] == "Open" for r in real["rows"])
    n = page.evaluate(ROWS, ["desk", phone])
    if phone:
        sheet(page, "desk")
    at = ".bsheet .rpg-sheet" if phone else ".rpg[data-grid='desk'] .rpg-bar"
    sel = page.evaluate("s => [...document.querySelectorAll(s + ' select[data-filter]')].map(x => [x.dataset.filter, x.value])", at)
    if phone:
        close_sheet(page)
    kept = json.loads(page.evaluate("k => localStorage.getItem(k)", "rp-grid:desk:v1") or "{}")
    check(f"F3-B review ({look}): a saved filter value its drop-down no longer offers (a mill gone) is dropped, not filtering unseen behind \"Mill: all\"; "
          "one still offered (Status: Open) kept",
          n == opens and dict(sel).get("mill") == "" and dict(sel).get("status") == "Open" and kept.get("filters") == {"status": "Open"} and len(page.errors) == errors0,
          f"{n} vs {opens} {sel} {kept} {page.errors[errors0:][:3]}")
    page.evaluate("k => localStorage.removeItem(k)", "rp-grid:desk:v1")

    # ---- 2. a month column in time order (Our mills' prices, Month: "Sep 2026" before "Oct 2026", not as text)
    page.goto(f"{app.base}/?at={time.time()}#forecast/mills")
    drawn(page, "forecast-mill-prices", phone)
    if phone:
        sheet(page, "forecast-mill-prices")
        page.select_option(".bsheet .rpg-sheet select[aria-label='Sort by']", "c1")
        page.wait_for_timeout(200)
        page.click(".bsheet .rpg-sheet button:has-text('Ascending')")
        page.wait_for_timeout(200)
        page.click(".bsheet .rpg-sheet button:has-text('Table')")
        close_sheet(page)
    else:
        head = ".rpg[data-grid='forecast-mill-prices'] table.rpg-t thead th[data-col='c1']"
        page.click(head + " .rpg-sh")
        page.wait_for_timeout(200)
        if page.get_attribute(head, "aria-sort") != "ascending":
            page.click(head + " .rpg-sh")
    page.wait_for_timeout(300)
    months = page.evaluate(CELLS, ["forecast-mill-prices", "c1"])
    mon = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    at_ = [int(m.split()[1]) * 100 + mon.index(m.split()[0]) + 1 for m in months if re.fullmatch(r"[A-Z][a-z]{2} \d{4}", m)]
    check(f"F3-B review ({look}): Our mills' prices sorted by Month ascending is in time order (Sep 2026 before Oct 2026), not as text",
          len(at_) == len(months) >= 2 and at_ == sorted(at_) and "Sep 2026" in months and "Oct 2026" in months and len(page.errors) == errors0,
          f"{months[:12]} {page.errors[errors0:][:3]}")

    # ---- 4. a phone's cards: the columns hidden at first (Number) and those hidden under Columns… left off
    if phone:
        page.evaluate("k => localStorage.setItem(k, JSON.stringify({ v: 1, hidden: ['c2'], mode: 'cards' }))", "rp-grid:forecast-mill-prices:v1")
        page.goto(f"{app.base}/?at={time.time()}#forecast/mills")
        drawn(page, "forecast-mill-prices", phone)
        smalls = page.evaluate("""() => [...document.querySelectorAll('.rpg[data-grid="forecast-mill-prices"] .rpg-card')].map(c => [...c.querySelectorAll('small')].map(s => s.textContent).join('|') + '#' + c.textContent)""")
        page.evaluate("k => localStorage.removeItem(k)", "rp-grid:forecast-mill-prices:v1")
        page.goto(f"{app.base}/?at={time.time()}#forecast/mills")
        drawn(page, "forecast-mill-prices", phone)
        dflt = page.evaluate("""() => [...document.querySelectorAll('.rpg[data-grid="forecast-mill-prices"] .rpg-card')].map(c => [...c.querySelectorAll('small')].map(s => s.textContent).join('|'))""")
        check("F3-B review (iPhone 13): a list's cards leave off the columns hidden: Number (hidden at first) on none, and Rs/kg once hidden under Columns…",
              bool(smalls) and bool(dflt) and all("Number" not in x.split("#")[0] and "Rs/kg" not in x.split("#")[0] for x in smalls) and all("Number" not in x and "Rs/kg" in x for x in dflt)
              and len(page.errors) == errors0, f"{smalls[:2]} {dflt[:2]} {page.errors[errors0:][:3]}")
    else:
        # a figure said in words sorts by its number (U+2212, Indian grouping), a month or a day in time order, a dash and words last
        got = page.evaluate("""() => {
            const box = document.createElement('div'); document.querySelector('.main').append(box);
            box.append(RP.kit.dataGrid({ columns: ['Name', 'When', 'Change'], rows: [['a', 'Mar 2026', '1'], ['b', '4 Dec 2025', '−3.2'], ['c', 'Jan 2026', '1,23,456.5'],
                ['d', '—', 'not clear'], ['e', '2026-02-01', '+0.5 [−1.0, 2.0]'], ['f', 'Jan 2025', '']] }, { id: 'f3b-probe', label: 'Probe' }));
            const g = box.querySelector('.rpg'), col = c => [...g.querySelectorAll(`tbody td[data-col="${c}"]`)].map(t => t.textContent.trim());
            const click = c => g.querySelector(`thead th[data-col="${c}"] .rpg-sh`).click();
            const out = {};
            click('c2'); if (g.querySelector('th[data-col="c2"]').getAttribute('aria-sort') !== 'ascending') click('c2'); out.up = col('c2');
            click('c2'); out.down = col('c2');
            click('c1'); if (g.querySelector('th[data-col="c1"]').getAttribute('aria-sort') !== 'ascending') click('c1'); out.when = col('c1');
            box.remove(); localStorage.removeItem('rp-grid:f3b-probe:v1'); return out; }""")
        check("F3-B review (1366 px): a list's figures said in words sort by their number (−3.2 below 1, 1,23,456.5 highest, a sign and a range read), words "
              "and blanks last either way; months and days said in words in time order",
              got["up"] == ["−3.2", "+0.5 [−1.0, 2.0]", "1", "1,23,456.5", "not clear", ""] and got["down"] == ["1,23,456.5", "1", "+0.5 [−1.0, 2.0]", "−3.2", "not clear", ""]
              and got["when"] == ["Jan 2025", "4 Dec 2025", "Jan 2026", "1 Feb 2026", "Mar 2026", "—"] and len(page.errors) == errors0, f"{got} {page.errors[errors0:][:3]}")
    page.goto(f"{app.base}/?at={time.time()}#dashboard")


# ---------------------------------------------------------------- the fourth review's findings, on Purchase lines (a server list)
def lines_page(page, app, phone):
    page.goto(f"{app.base}/?at={time.time()}#purchase-lines/all")
    page.wait_for_function("""ph => { const e = document.querySelector('.rpt[data-table="purchase-lines"]');          // part F3-C: Right cost's table (RP.table)
        return e && e.querySelectorAll(ph ? '.crows .crow' : 'table.grid tbody tr').length >= 100; }""", arg=phone, timeout=60000)
    page.wait_for_timeout(800)


def lines_asked(page):
    return [u for u in page.asked if urllib.parse.urlsplit(u).path == "/api/purchases/lines"]


def review4(page, app, look, phone, check):
    rows_at = ".rpt[data-table='purchase-lines'] " + (".crows .crow" if phone else "table.grid tbody tr")
    errors0 = len(page.errors)
    # 1. a further page answered from the offline copy (X-RP-Saved): refused, the rows kept, Try again asks the network
    page.asked.clear()
    lines_page(page, app, phone)
    at_lines = lambda url: "/api/purchases/lines?" in url and "offset=100" in url  # noqa: E731
    saved = {"n": 0}

    def from_saved(route):
        saved["n"] += 1
        resp = route.fetch()
        route.fulfill(response=resp, headers=dict(resp.headers, **{"x-rp-saved": "2026-11-27T10:00:00Z"}))
    page.route(at_lines, from_saved)
    if phone:
        page.mouse.move(195, 600)           # over the cards (not a control the last step left the pointer on)
    else:
        page.hover(".rpt[data-table='purchase-lines'] .gridscroll")
    page.mouse.wheel(0, 200000)
    try:
        page.wait_for_selector(".rpt[data-table='purchase-lines'] .rpt-moreerr button", timeout=30000)
    except Exception:  # noqa: BLE001 - said by the check
        pass
    after = [page.locator(rows_at).count(), page.locator(".rpt[data-table='purchase-lines'] .rpt-moreerr").count(), saved["n"]]
    words = page.inner_text(".rpt[data-table='purchase-lines'] .rpt-moreerr") if after[1] else ""
    page.unroute(at_lines)
    if after[1]:
        page.click(".rpt[data-table='purchase-lines'] .rpt-moreerr button")
        try:
            page.wait_for_function("s => document.querySelectorAll(s).length >= 200", arg=rows_at, timeout=30000)
        except Exception:  # noqa: BLE001 - said by the check
            pass
    retried = page.locator(rows_at).count()
    check(f"F3-B Purchase lines ({look}): a further page answered from the copy kept offline is not added under fresh rows: the rows shown "
          "stay, it says so with Try again, and Try again adds the network's page",
          after == [100, 1, 1] and "connection" in words.lower() and retried == 200 and len(page.errors) == errors0, f"{after} {words!r} {retried} {page.errors[errors0:][:3]}")

    # 2. keys, a wheel or a swipe aimed at a control, or a swipe towards the start, ask for no page; the reader's own towards the end, one
    lines_page(page, app, phone)
    if phone:
        page.evaluate("() => scrollTo(0, 1e9)")
    else:
        page.evaluate("() => { const s = document.querySelector('.rpt[data-table=\"purchase-lines\"] .gridscroll'); s.scrollTop = 1e9; }")
    page.wait_for_timeout(1600)
    n0 = len(lines_asked(page))
    # a text box of the list's own (its search box: part F3-C moved its filters' text boxes into the Filters panel), focused where
    # it is (the end kept in view): keys typed in it, a wheel on it
    box = ".rpt[data-table='purchase-lines'] .rctool input.search"
    page.evaluate("s => document.querySelector(s).focus({ preventScroll: true })", box)
    for key in ("End", "ArrowDown", "PageDown"):          # (a letter or a space typed would bring the box into view: the page's own scroll)
        page.keyboard.press(key)
    page.evaluate("s => document.querySelector(s).dispatchEvent(new WheelEvent('wheel', { deltaY: 400, bubbles: true }))", box)
    touch = """([sel, y0, y1]) => { const t = document.querySelector(sel); const at = y => new Touch({ identifier: 7, target: t, clientX: 100, clientY: y });
        t.dispatchEvent(new TouchEvent('touchstart', { bubbles: true, touches: [at(y0)], changedTouches: [at(y0)] }));
        t.dispatchEvent(new TouchEvent('touchmove', { bubbles: true, touches: [at(y1)], changedTouches: [at(y1)] })); }"""
    area = ".rpt[data-table='purchase-lines'] " + (".crows" if phone else ".gridscroll")
    if phone:
        page.evaluate("() => scrollTo(0, 1e9)")
        page.wait_for_timeout(1600)
        page.evaluate(touch, [area, 300, 420])              # the finger going down: towards the start
    page.wait_for_timeout(2000)
    n_aimed = len(lines_asked(page)) - n0
    if phone:
        page.evaluate(touch, [area, 420, 300])              # the finger going up: towards the end
    else:
        page.hover(area)
        page.mouse.wheel(0, 400)
    page.wait_for_timeout(2500)
    n_own = len(lines_asked(page)) - n0 - n_aimed
    page.keyboard.press("Escape")
    check(f"F3-B Purchase lines ({look}): with the end in view, keys and a wheel aimed at the list's search box" + (", or a swipe towards the start," if phone else "")
          + " ask for no page; the reader's own " + ("swipe" if phone else "wheel") + " towards the end asks for one",
          n_aimed == 0 and n_own == 1 and len(page.errors) == errors0, f"aimed {n_aimed} own {n_own} {page.errors[errors0:][:3]}")

    # 6. a refusal whose detail is a list (the server's 422): said in words, never [object Object]
    detail = [{"type": "int_parsing", "loc": ["query", "limit"], "msg": "Input should be a valid integer", "input": "x"}]
    the_list = lambda url: "/api/purchases/lines?" in url and "offset=0" in url and "limit=" in url  # noqa: E731 - the table's own first page
    page.route(the_list, lambda route: route.fulfill(status=422, content_type="application/json", body=json.dumps({"detail": detail})))
    page.goto(f"{app.base}/?at={time.time()}#purchase-lines/all")
    try:
        page.wait_for_function("() => /could not be loaded/.test((document.querySelector('.main') || {}).textContent || '')", timeout=30000)
        page.wait_for_timeout(500)
    except Exception:  # noqa: BLE001 - said by the check
        pass
    page.evaluate("() => document.querySelectorAll('.main details').forEach(d => { d.open = true; })")          # part F3-C: the table's error state folds the detail under Details
    said = page.inner_text(".main")
    page.unroute(the_list)
    check(f"F3-B Purchase lines ({look}): a refusal whose detail is a list (a 422) is said in words (\"Input should be a valid integer: limit\"), never [object Object]",
          "Input should be a valid integer: limit" in said and "[object Object]" not in said, said[:300])
    page.errors[errors0:] = [e for e in page.errors[errors0:] if "422" not in e]


def worker(browser, app, INIT, check):
    """The service worker (web/sw.js): a list's further page (offset above 0) is never kept, and never answered from a kept
    copy when the network fails; a first page is kept and answered offline, marked with the time it was kept."""
    ctx = browser.new_context(viewport={"width": 1366, "height": 900})
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    page.set_default_timeout(60000)
    page.goto(f"{app.base}/?at={time.time()}#dashboard")
    page.wait_for_function("() => navigator.serviceWorker && navigator.serviceWorker.controller", timeout=60000) if page.evaluate(
        "() => navigator.serviceWorker.ready.then(() => !!navigator.serviceWorker.controller)") else None
    if not page.evaluate("() => !!(navigator.serviceWorker && navigator.serviceWorker.controller)"):
        page.reload()
        page.wait_for_function("() => navigator.serviceWorker && navigator.serviceWorker.controller", timeout=60000)
    got = page.evaluate("""async () => {
        const a = await fetch('/api/purchases/lines?all=1&sort=date&dir=desc&offset=0&limit=100'), b = await fetch('/api/purchases/lines?all=1&sort=date&dir=desc&offset=100&limit=100');
        await new Promise(r => setTimeout(r, 800));
        const keys = []; for (const k of await caches.keys()) if (k.startsWith('rp-api-')) for (const r of await (await caches.open(k)).keys()) keys.push(r.url);
        return { a: a.status, b: b.status, first: keys.some(u => u.includes('offset=0')), further: keys.some(u => /offset=[1-9]/.test(u)) }; }""")
    ctx.set_offline(True)
    off = page.evaluate("""async () => {
        const out = {};
        try { const r = await fetch('/api/purchases/lines?all=1&sort=date&dir=desc&offset=100&limit=100'); out.further = r.status + ' ' + (r.headers.get('X-RP-Saved') ? 'saved' : 'network'); }
        catch (e) { out.further = 'failed'; }
        try { const r = await fetch('/api/purchases/lines?all=1&sort=date&dir=desc&offset=0&limit=100'); out.first = r.status + ' ' + (r.headers.get('X-RP-Saved') ? 'saved' : 'network'); }
        catch (e) { out.first = 'failed'; }
        return out; }""")
    ctx.set_offline(False)
    check("F3-B the service worker: a list's further page (offset above 0) is never kept, and offline it fails (the table offers Try again) rather "
          "than an older copy; a first page is kept and answered offline, marked with the time it was kept",
          got["a"] == 200 and got["b"] == 200 and got["first"] and not got["further"] and off["further"] == "failed" and off["first"] == "200 saved", f"{got} {off}")
    ctx.close()


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    App, DESK, INIT, IGNORE = cb.App, cb.DESK, cb.INIT, cb.IGNORE
    app = App(data)
    try:
        rows = setup(app)
        key = f"Fabric list|{next(r['id'] for r in rows if r['code'] == 'MUG1')}"          # MILL_A's quote of MUG1 (uploaded first)
        small = lists(app, key)
        with sync_playwright() as p:
            browser = p.chromium.launch()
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
                for lst in small:
                    one_small(page, app, lst, look, phone, check)
                review_b1(page, app, look, phone, check)
                review4(page, app, look, phone, check)
                ctx.close()
            worker(browser, app, INIT, check)
            browser.close()
    finally:
        app.stop()
