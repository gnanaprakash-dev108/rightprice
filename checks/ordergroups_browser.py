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
        return e && !e.querySelector('.skel, .rp-skel') && (e.querySelector(ph ? '.crow, .card' : 'table.grid tbody tr') || /No records/.test(e.textContent))
          && /records?/.test(e.textContent); }""", arg=[sel, phone], timeout=60000)
    page.wait_for_timeout(300)


def _rows(page, sel, phone):
    return page.evaluate("([t, ph]) => document.querySelectorAll(t + (ph ? ' .crows .crow, ' + t + ' .cards .card' : ' table.grid tbody tr')).length", [sel, phone])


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
                cell = "" if phone else page.inner_text(f"{T} table.grid tbody tr:first-child td[data-col='order']").strip()
                check(f"Order group ({look}): the title Purchases, the crumb Purchases › Order group, the tab Order group · Purchases; "
                      f"\"Showing {PAGE} of N records\" (a phone: \"{PAGE} of N records\"), N the distinct orders of the purchase lines that count; only the first page of {PAGE} asked for; "
                      "the order number in full",
                      page.inner_text(".main .ptitle") == "Purchases" and crumb.endswith("Purchases › Order group")
                      and page.title() == "Order group · Purchases - RightPrice" and m and int(m.group(1)) == PAGE and int(m.group(2)) == len(orders)
                      and first == PAGE and len(asked1) == 1 and (phone or cell in orders) and not page.errors,
                      f"{page.title()!r} {crumb!r} {count!r} of {len(orders)}, {first} rows, {len(asked1)} asked, cell {cell!r} {page.errors[:3]}")
                # the reader's own scroll: the next page
                if phone:
                    page.mouse.move(195, 500)
                else:
                    page.hover(f"{T} .gridscroll")
                page.mouse.wheel(0, 200000)
                try:
                    page.wait_for_function("([t, ph, n]) => document.querySelectorAll(t + (ph ? ' .crows .crow, ' + t + ' .cards .card' : ' table.grid tbody tr')).length >= n",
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
                    page.click(f"{T} table.grid tbody tr:first-child td[data-col='date']")
                page.wait_for_function("() => location.hash.startsWith('#purchase-lines/')", timeout=30000)
                _drawn(page, TL, phone)
                page.wait_for_timeout(500)
                hash_ = urllib.parse.unquote(urllib.parse.unquote(page.evaluate("location.hash")))
                want = app.api("/api/purchases/lines?" + urllib.parse.urlencode({"po": po, "counts": "counts", "limit": 500}))
                shown = page.evaluate("t => [...document.querySelectorAll(t + ' table.grid tbody td[data-col=\"order\"]')].map(e => e.textContent.trim())", TL)
                chips = page.evaluate("t => [...document.querySelectorAll(t + ' .chips .chip')].map(e => e.textContent.replace('✕', '').trim())", TL)
                count2 = page.inner_text(f"{TL} .count") if page.locator(f"{TL} .count").count() else ""
                check(f"Order group ({look}): a row's click opens Order › Order filtered by that order (the address carries po=<order> and the "
                      "view's other filter; the Filters panel's chip \"Order: <order>\"), showing that order's lines only",
                      bool(po) and f"po={po}" in hash_ and "counts=counts" in hash_ and want["total"] >= 1
                      and (phone or (len(shown) == want["total"] and all(s.split("/")[0] == po for s in shown)))
                      and f"Order: {po}" in chips and ("1 record" in count2 if want["total"] == 1 else f"of {want['total']} records" in count2)
                      and page.title() == "Order · Purchases - RightPrice" and not page.errors,
                      f"{po!r} {hash_!r} {want['total']} {shown[:3]} {chips} {count2!r} {page.title()!r} {page.errors[:3]}")
                ctx.close()
            browser.close()
    finally:
        app.stop()
