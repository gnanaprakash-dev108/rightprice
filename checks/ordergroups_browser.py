"""Purchases › Order › Order group (GP's Dec 11 job, part J9-J13 and Check and safeguard item 11, 12 Dec 2026), called from
check_browser.py's section "ordergroups" with one line. The page (web/pages/purchases-order-groups.js) is RP.table in its
server-paged list mode on GET /api/purchases/orders. On a computer and an iPhone 13: the title "Purchases", the crumb
"Purchases › Order group" and the browser's tab "Order group · Purchases - RightPrice"; "Showing X of Y records" with Y the
number of distinct orders among the purchase lines (GET /api/purchases/lines, the same view); the order in full in its cell;
pages of 10 (window.RP_TABLE_PAGE_SIZE): only the first until the reader scrolls, then the next; a row's click opens Order ›
Order filtered by that order (the address carries it, the Filters panel's chip says "Order: <number>"), its lines only.
An app of its own, on the purchases the run's setup loaded (all made up). `cb` is check_browser itself."""
import re
import time
import urllib.parse

PAGE = 10           # rows a page in these checks (the app's own is 100): paging proved on the small made-up data
T = ".rpt[data-table='order-groups']"
TL = ".rpt[data-table='purchase-lines']"
API = "/api/purchases/orders"


def _distinct_orders(app, counts=True):
    pos, off = set(), 0
    while True:
        q = {"limit": 500, "offset": off}
        if counts:
            q["counts"] = "counts"
        d = app.api("/api/purchases/lines?" + urllib.parse.urlencode(q))
        pos |= {r["po"] for r in d["rows"]}
        off += 500
        if off >= d["total"] or not d["rows"]:
            return pos


def _drawn(page, sel, phone):
    page.wait_for_function("""([t, ph]) => { const e = document.querySelector(t);
        return e && !e.querySelector('.skel, .rp-skel') && (e.querySelector(ph ? '.crow, .card' : ':is(table, .rpag).grid :is(tbody tr, .ag-row)') || /No records/.test(e.textContent))
          && /records?/.test(e.textContent); }""", arg=[sel, phone], timeout=60000)
    page.wait_for_timeout(300)


def _rows(page, sel, phone):
    return page.evaluate("([t, ph]) => document.querySelectorAll(t + (ph ? ' .crows .crow, ' + t + ' .cards .card' : ' :is(table, .rpag).grid :is(tbody tr, .ag-row)')).length", [sel, phone])


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    app = cb.App(data)
    try:
        orders = _distinct_orders(app)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for look, size in (("1366 px", {"viewport": cb.DESK}), ("iPhone 13", p.devices["iPhone 13"])):
                phone = look == "iPhone 13"
                ctx = browser.new_context(**size, service_workers="block")
                ctx.add_init_script(cb.INIT + f"\nwindow.RP_TABLE_PAGE_SIZE = {PAGE};")
                page = ctx.new_page()
                page.set_default_timeout(60000)
                page.errors, page.asked = [], []
                page.on("pageerror", lambda e, pg=page: pg.errors.append(str(e)))
                page.on("console", lambda m, pg=page: pg.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in cb.IGNORE) else None)
                page.on("request", lambda r, pg=page: pg.asked.append(r.url))
                page.goto(f"{app.base}/?at={time.time()}#dashboard")
                page.evaluate("() => { for (const k of Object.keys(localStorage)) if (/order-groups|purchase-lines/.test(k)) localStorage.removeItem(k); }")
                page.goto(f"{app.base}/?at={time.time()}#order-groups")
                _drawn(page, T, phone)
                count = page.inner_text(f"{T} .count").replace(",", "") if page.locator(f"{T} .count").count() else ""
                m = re.search(r"Showing (\d+) of (\d+) records" if not phone else r"(\d+) of (\d+) records", count)          # a phone: under the toolbar, without "Showing"
                crumb = re.sub(r"\s+", " ", page.inner_text(".main .crumb")).strip()
                first = _rows(page, T, phone)
                asked1 = [u for u in page.asked if urllib.parse.urlsplit(u).path == API]
                cell = "" if phone else page.inner_text(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row):first-child td[data-col='order']").strip()
                check(f"Order group ({look}): the title Purchases, the crumb Purchases › Order group, the tab Order group · Purchases; "
                      f"\"Showing {PAGE} of N records\" (a phone: \"{PAGE} of N records\"), N the distinct orders of the purchase lines that count; only the first page of {PAGE} asked for; "
                      "the order number in full",
                      page.inner_text(".main .ptitle") == "Purchases" and crumb.endswith("Purchases › Order group")
                      and page.title() == "Order group · Purchases - RightPrice" and m and int(m.group(1)) == PAGE and int(m.group(2)) == len(orders)
                      and first == PAGE and len(asked1) == 1 and (phone or cell in orders) and not page.errors,
                      f"{page.title()!r} {crumb!r} {count!r} of {len(orders)}, {first} rows, {len(asked1)} asked, cell {cell!r} {page.errors[:3]}")
                if not phone:
                    # GP, 13 Dec 2026: one scroll (the page's): the table box grows with its rows, no scroll box of its own, and
                    # its last column inside the box (AG Grid's scroll bars counted)
                    got = page.evaluate("""t => { const h = document.querySelector(t + ' .rpag'), vp = h && h.querySelector('.ag-grid-viewport');
                        if (!vp) return null; const last = [...h.querySelectorAll('.ag-header-cell')].pop();
                        return { grow: h.classList.contains('rpag-grow'), inner: vp.scrollHeight - vp.clientHeight,
                                 boxH: h.offsetHeight, lastIn: last.getBoundingClientRect().right <= h.getBoundingClientRect().right + 1 }; }""", T)
                    check(f"Order group ({look}): the table box grows with its rows (no scroll box of its own inside the page) and its last column is inside it",
                          bool(got) and got["grow"] and got["inner"] <= 1 and got["boxH"] >= 40 * PAGE and got["lastIn"], str(got))
                # the reader's own scroll: the next page
                if phone:
                    page.mouse.move(195, 500)
                else:
                    page.hover(f"{T} :is(.gridscroll, .ag-grid-viewport)")
                page.mouse.wheel(0, 200000)
                try:
                    page.wait_for_function("([t, ph, n]) => document.querySelectorAll(t + (ph ? ' .crows .crow, ' + t + ' .cards .card' : ' :is(table, .rpag).grid :is(tbody tr, .ag-row)')).length >= n",
                                           arg=[T, phone, 2 * PAGE], timeout=30000)
                except Exception:  # noqa: BLE001 - said by the check
                    pass
                asked2 = [u for u in page.asked if urllib.parse.urlsplit(u).path == API]
                q2 = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(asked2[-1]).query)) if asked2 else {}
                check(f"Order group ({look}): the reader's scroll to the end asks for the next {PAGE} orders only (offset {PAGE})",
                      _rows(page, T, phone) == 2 * PAGE and len(asked2) == 2 and q2.get("offset") == str(PAGE) and q2.get("limit") == str(PAGE),
                      f"{_rows(page, T, phone)} rows, {len(asked2)} asked {q2}")
                # a row's click: Order › Order on that order's lines only
                page.evaluate("() => scrollTo(0, 0)")
                if phone:
                    pick = page.locator(f"{T} .crows .crow, {T} .cards .card").first
                    text = pick.inner_text()
                    po = next((x for x in sorted(orders, key=len, reverse=True) if x in text), "")
                    pick.click()
                else:
                    po = cell
                    page.click(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row):first-child td[data-col='date']")
                page.wait_for_function("() => location.hash.startsWith('#purchase-lines/')", timeout=30000)
                _drawn(page, TL, phone)
                page.wait_for_timeout(500)
                hash_ = urllib.parse.unquote(urllib.parse.unquote(page.evaluate("location.hash")))
                want = app.api("/api/purchases/lines?" + urllib.parse.urlencode({"po": po, "counts": "counts", "limit": 500}))
                shown = page.evaluate("t => [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(tbody, .ag-row) td[data-col=\"order\"]')].map(e => e.textContent.trim())", TL)
                chips = page.evaluate("t => [...document.querySelectorAll(t + ' .chips .chip')].map(e => e.textContent.replace('✕', '').trim())", TL)
                count2 = page.inner_text(f"{TL} .count") if page.locator(f"{TL} .count").count() else ""
                check(f"Order group ({look}): a row's click opens Order › Order filtered by that order (the address carries po=<order> and the "
                      "view's other filter; the Filters panel's chip \"Order: <order>\"), showing that order's lines only",
                      bool(po) and f"po={po}" in hash_ and "counts=counts" in hash_ and want["total"] >= 1
                      and (phone or (len(shown) == want["total"] and all(s.split("/")[0] == po for s in shown)))
                      and f"Order: {po}" in chips and ("1 record" in count2 if want["total"] == 1 else f"of {want['total']} records" in count2)
                      and page.title() == "Order · Purchases - RightPrice" and not page.errors,
                      f"{po!r} {hash_!r} {want['total']} {shown[:3]} {chips} {count2!r} {page.title()!r} {page.errors[:3]}")
                if not phone:
                    # the order lives in the address only: the tab row's Order opens the kept view, without the order
                    page.goto(f"{app.base}/?at={time.time()}#purchase-lines")
                    _drawn(page, TL, phone)
                    page.wait_for_timeout(500)
                    hash3 = urllib.parse.unquote(urllib.parse.unquote(page.evaluate("location.hash")))
                    chips3 = page.evaluate("t => [...document.querySelectorAll(t + ' .chips .chip')].map(e => e.textContent)", TL)
                    kept = page.evaluate("() => localStorage.getItem('rp-table:purchase-lines:v1') || ''")
                    check("Order › Order opened from the tab row after an order: the kept view without the order (no po in the address, "
                          "the Filters panel or the view kept in this browser)",
                          "po=" not in hash3 and not any(c.startswith("Order:") for c in chips3) and '"po"' not in kept and not page.errors,
                          f"{hash3!r} {chips3} {kept[:160]!r} {page.errors[:3]}")
                    # a search on Order › Order left from before never narrows an order; Order group's search is carried
                    page.fill(f"{TL} input.search", "zz-nothing")
                    page.press(f"{TL} input.search", "Enter")
                    page.wait_for_timeout(1500)
                    page.goto(f"{app.base}/?at={time.time()}#order-groups")
                    _drawn(page, T, phone)
                    page.fill(f"{T} input.search", po)
                    page.click(f"{T} .rctool button[aria-label^='Exact search']")
                    page.wait_for_function("([t, po]) => { const c = document.querySelectorAll(t + ' :is(table, .rpag).grid :is(tbody, .ag-row) td[data-col=order]'); "
                                           "return c.length === 1 && c[0].textContent.trim() === po; }", arg=[T, po], timeout=30000)
                    page.click(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row):first-child td[data-col='date']")
                    page.wait_for_function("() => location.hash.startsWith('#purchase-lines/')", timeout=30000)
                    _drawn(page, TL, phone)
                    page.wait_for_timeout(800)
                    hash4 = urllib.parse.unquote(urllib.parse.unquote(page.evaluate("location.hash")))
                    box = page.input_value(f"{TL} input.search")
                    shown4 = page.evaluate("t => [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(tbody, .ag-row) td[data-col=\"order\"]')].map(e => e.textContent.trim())", TL)
                    check("Order group's exact search on an order number finds that order; its row opens Order › Order with that search carried "
                          "(the address and the search box) in place of Order's own earlier search, on the same lines as the row",
                          f"q={po}" in hash4 and "match=exact" in hash4 and box == po and len(shown4) == want["total"]
                          and all(x.split("/")[0] == po for x in shown4) and not page.errors,
                          f"{hash4!r} box {box!r} {len(shown4)} of {want['total']} {page.errors[:3]}")
                if phone:
                    # GP, 17 Dec 2026 ("sub tab, sub of sub tab ... take table toolbar"; replaces 13 Dec's pill chips under the tab
                    # row): a page's sub-tabs are one switch, at the start of the table's toolbar (Purchases' Order · Order group: the
                    # toolbar one row that fits, the switch sliding sideways inside itself when it must, no extra row) or, on a page with no toolbar (Yarn
                    # forecast, its last tab picked), under the area's tabs sliding sideways; the tab picked in view
                    rows_ = {}
                    for addr, sel in (("order-groups", ".rctool > .subseg.purchchips"), ("forecast/settings", ".framehead .subseg.yf-subseg")):
                        page.goto(f"{app.base}/?at={time.time()}#{addr}")
                        page.wait_for_selector(f".main {sel} > *", timeout=60000)
                        page.wait_for_timeout(600)
                        rows_[addr] = page.evaluate("""s => { const r = document.querySelector('.main ' + s), kids = [...r.children], tool = r.closest('.rctool');
                            const slider = r, box = slider.getBoundingClientRect(), on = r.querySelector('.on[aria-current="page"]'), o = on && on.getBoundingClientRect();
                            return { tops: new Set(kids.map(k => Math.round(k.getBoundingClientRect().top))).size, first: !tool || tool.firstElementChild === r,
                              fits: !tool || tool.scrollWidth <= tool.clientWidth + 1,
                              toolRows: tool ? new Set([...tool.children].map(k => Math.round(k.getBoundingClientRect().top + k.getBoundingClientRect().height / 2))).size : 1,
                              inView: !!o && o.left >= box.left - 1 && o.right <= box.right + 1, slides: getComputedStyle(slider).overflowX === 'auto',
                              tall: Math.round(r.getBoundingClientRect().height),
                              shell: (document.querySelector('.main .framehead .tabs[role=tablist]') || {}).ariaLabel || null, own: r.getAttribute('aria-label'),
                              sideways: document.documentElement.scrollWidth - innerWidth }; }""", sel)
                    good = all(v["tops"] == 1 and v["first"] and v["fits"] and v["toolRows"] == 1 and v["inView"] and v["slides"] and v["tall"] >= 44 and v["sideways"] <= 1 for v in rows_.values())
                    # the shell's tab row is named by its menu (Market prices: its sections, GP 17 Dec 2026 stage 3), the page's switch by the page (Yarn forecast)
                    good = good and rows_["forecast/settings"]["shell"] == "Market prices" and rows_["forecast/settings"]["own"] == "Yarn forecast"
                    check("iPhone 13: a page's sub-tabs are one switch, 44 px to tap (GP, 17 Dec 2026): Purchases' Order · Order group at the "
                          "start of the table's toolbar, the toolbar one row that fits the screen, the switch sliding sideways; Yarn forecast's (no toolbar) under the tab row, "
                          "sliding sideways; the tab picked in view, nothing sideways on the page; on Yarn forecast the shell's tab row is named "
                          "Market prices (its menu's sections), the switch Yarn forecast",
                          good and not page.errors, f"{rows_} {page.errors[:3]}")
                else:
                    # GP, 13 Dec 2026: Mill rate card's browser tab says "Mill rate card" (as its menu and its title); a sortable
                    # heading in AG Grid's tables is a plain button (no grey box): Yarn forecast's list
                    page.goto(f"{app.base}/?at={time.time()}#ratecard")
                    page.wait_for_function("() => /^Mill rate card/.test(document.title)", timeout=60000)
                    tab_title = page.title()
                    page.goto(f"{app.base}/?at={time.time()}#forecast")
                    page.wait_for_selector(".main .rpag .rpg-sh", timeout=60000)
                    heads = page.evaluate("""() => [...document.querySelectorAll('.main .rpag .rpg-sh')].map(b => { const c = getComputedStyle(b);
                        return [c.backgroundColor, c.borderTopWidth]; })""")
                    plain = bool(heads) and all(bg in ("rgba(0, 0, 0, 0)", "transparent") and bw == "0px" for bg, bw in heads)
                    check("Mill rate card's browser tab reads \"Mill rate card · Rates and settings\"; AG Grid's sortable headings are plain words, "
                          "no grey box (GP, 13 Dec 2026)", tab_title == "Mill rate card · Rates and settings - RightPrice" and plain and not page.errors,
                          f"{tab_title!r} {heads[:3]} {page.errors[:3]}")
                ctx.close()
            browser.close()
    finally:
        app.stop()
