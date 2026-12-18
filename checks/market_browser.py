"""IA v3 part D (Market prices, picture 02): check_browser.py's section "market", called with one line. On an app of its
own (users and roles on: an admin and a Viewer), on the run's made-up data:
- Yarn prices by month (GP, 14 Dec 2026, C1): the page opens on this month with its columns in order (Yarn pinned · Similar
  names · Composition · Count · Resultant count in Ne · Rs/kg · vs last month · 12 months (stage 4, GP 17 Dec 2026) · Dye charge); Year lists 2010 to this year; picking a month
  with no prices opens the Migrate popup and Migrate copies every yarn's price; an edit + Save changes that month only; a
  blank Rs/kg saves as 1 with a \u26a0; leaving with unsaved boxes asks first; Upload takes the good rows and lists the bad
  ones by row number; a Similar name finds its yarn in search; a Viewer sees figures and no boxes; a phone shows one card
  per yarn; \u22ee Export as shown writes the 7 headings; the old addresses (#blendyarns, #yarn/blends) open this month.
  The month's API (GET/POST /api/yarn-prices...) is the server track's (R1-R6): here it is answered in the browser by
  YarnMock (page.route) on the made-up yarn master, so the page is checked on its own; and once end to end with no mock
  (yarn_real): this month's first-filled rows in the 7 columns, one Rs/kg edited and saved (put back after), an empty past
  month migrated from this month, a small made-up file uploaded into it with one bad row listed as "Row N: ...";
- D7/D10: Yarn forecast > Fabric cost ahead shows the Budget's own figures (what POST /api/budget answers);
- D8/D10: a Viewer sees Our mills' prices on Bring in prices (Upload) and Data sources under its Web sites tab (stage 4), none of
  the ways in, and no Bring in tab
  under Cotton prices or Exchange rates (an admin sees them all);
- Q16: the old addresses open where their pieces now live;
- GP 17 Dec 2026 (stage 3, FE-Market-Dashboard): the Dashboard's four tiles, its watchlist and chart, a row picked changes the
  price shown; the Cotton prices page's price, chart and list; a phone's list opens a price's own view.
`cb` is check_browser itself (its App, INIT, IGNORE, DESK, PHONE)."""
import json
import os
import re
import time
import urllib.error
import urllib.parse
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

ADMIN, VIEWER = "gp@example.com", "market.viewer@example.com"
COUNT = """() => (document.querySelector(".rpt[data-table='yarn-prices'] .count") || {}).textContent || ''"""


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    app = cb.App(data, {"RIGHTPRICE_ADMINS": ADMIN})
    try:
        try:
            app.api("/api/users/add", {"email": VIEWER, "role": "Viewer", "name": "Market viewer"}, who=ADMIN)
        except Exception:  # noqa: BLE001 - kept from an earlier run on the same database: the role is checked below
            pass
        with sync_playwright() as p:
            browser = rp_ui.launch(p)
            dashboard(browser, app, check, cb)
            yarn_months(browser, app, check, cb)
            yarn_real(browser, app, check, cb)
            yarn_sheets(browser, app, check, cb)          # stage 4 (GP, 17 Dec 2026): the chips and a mill's tab
            cost_ahead(browser, app, check, cb)
            viewer(browser, app, check, cb)
            old_addresses(browser, app, check, cb)
            fx_names(browser, app, check, cb)
            fx_pages(browser, app, check, cb)
            browser.close()
    finally:
        app.stop()


def tab(browser, cb, who=ADMIN, size=None):
    # the service worker kept off: the month's API is answered in the page (YarnMock), which a worker's fetch would pass by
    ctx = browser.new_context(viewport=size or cb.DESK, device_scale_factor=1, extra_http_headers={"X-MS-CLIENT-PRINCIPAL-NAME": who}, service_workers="block")
    ctx.add_init_script(cb.INIT)
    page = ctx.new_page()
    page.set_default_timeout(60000)
    page.errors, page.posted = [], []
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in cb.IGNORE) else None)
    page.on("request", lambda r: page.posted.append((r.url.split("/api/", 1)[-1], json.loads(r.post_data or "{}"))) if r.method == "POST" and "/api/" in r.url
            and (r.headers.get("content-type") or "").startswith("application/json") else None)
    return page


def open_at(page, app, address, where=".pgbox > .pg"):
    page.goto(f"{app.base}/?at={time.time()}#{address}")
    page.wait_for_function("""sel => { const r = document.querySelector(sel); return !!r && r.textContent.trim() !== 'Loading...' && r.children.length > 0
        && !r.querySelector('.skelpage') }""", arg=where)
    page.wait_for_timeout(500)


def showing(page):
    page.wait_for_function(f"() => /[\\d,]+ of [\\d,]+ records/.test(({COUNT})())")
    got = re.search(r"([\d,]+) of ([\d,]+) records", page.evaluate(COUNT))
    return int(got.group(1).replace(",", "")), int(got.group(2).replace(",", ""))


def cost_ahead(browser, app, check, cb):
    code = next((r["code"] for r in app.costs(who=ADMIN) if r["source"] == "Purchase orders" and r.get("choices") and r.get("warp")), None)
    page = tab(browser, cb)
    open_at(page, app, "forecast/ahead")
    page.wait_for_selector(".pg #bg-codes")
    page.fill(".pg #bg-codes textarea", code or "")          # the new look (13 Dec 2026): Web Awesome's box (its textarea inside)
    with page.expect_response(lambda r: r.url.endswith("/api/budget") and r.request.method == "POST", timeout=120000) as got:
        page.click(".pg wa-button:has-text('Work out')")
    page.wait_for_selector(".pg .yf-rests .notice", timeout=120000)
    body = [b for u, b in page.posted if u == "budget"][-1]
    shown = got.value.json()
    own = app.api("/api/budget", body, who=ADMIN)          # the Budget's own answer to the same question
    cur = page.inner_text(".pg .stat:has-text('Current')").replace(",", "")
    chip = page.inner_text(".main .framehead .yf-subseg .subseg-b.on") if page.locator(".main .framehead .yf-subseg .subseg-b.on").count() == 1 else ""          # the sub-tab switch in the head (GP, 17 Dec 2026)
    check("Market prices (D10): Yarn forecast > Fabric cost ahead shows the Budget's own figures: the same request and answer, today's cost on the page",
          code and own["total"] == shown["total"] and own["rows"] == shown["rows"] and shown["total"]["current"] is not None
          and f"{shown['total']['current']:.2f}" in cur and "Fabric cost ahead" in chip and not page.errors,
          f"{code} {shown.get('total')} vs {own.get('total')} {cur!r} chip {chip!r} {page.errors[:3]}")
    page.context.close()


def dashboard(browser, app, check, cb):
    """GP 17 Dec 2026 (stage 3): Market prices > Dashboard and the Cotton prices page, on the run's made-up prices, with two
    made-up daily USD and EUR rates of made-up days (2019), written straight into the run's database and taken out again."""
    import psycopg
    with psycopg.connect(cb.DB["url"], autocommit=True, connect_timeout=10) as conn:
        for day, (u, e) in {"2019-04-01": (69.50, 78.90), "2019-04-02": (69.60, 79.00)}.items():
            for cur, r in (("USD", u), ("EUR", e)):
                conn.execute("INSERT INTO fx_daily (currency, day, rate, source, fetched_at) VALUES (%s, %s, %s, 'FBIL', '2019-04-02T08:15:00') "
                             "ON CONFLICT DO NOTHING", (cur, day, r))
        conn.execute("UPDATE store_state SET version = version + 1 WHERE kind = 'fx'")
    try:
        _dashboard(browser, app, check, cb)
    finally:
        with psycopg.connect(cb.DB["url"], autocommit=True, connect_timeout=10) as conn:
            conn.execute("DELETE FROM fx_daily WHERE day LIKE '2019-%%'")
            conn.execute("UPDATE store_state SET version = version + 1 WHERE kind = 'fx'")


# every row whose sparkline's colour (rp-up/down/flat, and the stroke drawn) differs from its % beside it (the pill, or the phone's coloured %)
SPARK_VS_PILL = """sel => [...document.querySelectorAll(sel)].map(r => {
    const dir = el => ((el && el.getAttribute('class') || '').match(/rp-(up|down|flat)(?:-t)?\\b/) || [])[1] || null;
    const sp = r.querySelector('.rp-spark'), path = sp && sp.querySelector('path'), pill = r.querySelector('.rp-pill') || r.querySelector('.mk-pfig [class*="-t"]');
    if (sp && !path) return null;                                  // too few points for a line
    return { id: r.dataset.id || '', line: dir(sp), pct: dir(pill), stroke: path ? getComputedStyle(path).stroke : '', colour: pill ? getComputedStyle(pill).color : '' };
  }).filter(x => x && (!x.line || x.line !== x.pct || x.stroke !== x.colour))"""


def _dashboard(browser, app, check, cb):
    d = app.api("/api/market", who=ADMIN)
    page = tab(browser, cb)
    open_at(page, app, "market")
    page.wait_for_selector(".pg .mk-row")
    page.wait_for_function("() => !!document.querySelector('.pg .mk-chart canvas')")
    first = page.inner_text(".pg .mk-dname")
    tiles = page.evaluate("() => [...document.querySelectorAll('.pg .mk-tile')].map(t => t.dataset.id)")
    rows = page.evaluate("() => [...document.querySelectorAll('.pg .mk-row')].map(t => t.dataset.id)")
    other = rows[1] if len(rows) > 1 else None
    if other:
        page.click(f".pg .mk-row[data-id='{other}']")
        page.wait_for_function("n => document.querySelector('.pg .mk-dname').textContent !== n", arg=first)
    picked = page.inner_text(".pg .mk-dname")
    canvas = page.locator(".pg .mk-chart canvas").count()
    tabs = page.evaluate("() => [...document.querySelectorAll('.main .framehead .tab')].map(t => t.textContent.trim())")
    yarns = [i["id"] for i in d["groups"]["yarn"]]
    check("Market prices (GP 17 Dec 2026): the Dashboard is Market prices' first tab and shows four tiles (USD, EUR, Shankar-6, a yarn), the yarn watchlist "
          "with a chart, and a row picked changes the price shown",
          tiles == d["today"] and tiles[:3] == ["fx:USD", "fx:EUR", "cotton:Shankar-6"] and len(tiles) == 4 and rows == yarns and other and picked != first and canvas >= 1
          and tabs[:1] == ["Dashboard"] and not page.errors, f"{tiles} {d['today']} {rows[:4]} {first!r}->{picked!r} canvas {canvas} tabs {tabs} {page.errors[:3]}")
    shots = os.environ.get("RIGHTPRICE_SHOTS")
    shots = os.path.join(shots, "market") if shots else None
    if shots:           # pictures: the Dashboard with the crosshair over its chart (uPlot, GP 18 Dec 2026), Cotton prices, a phone's view
        os.makedirs(shots, exist_ok=True)
        box = page.locator(".pg .mk-chart canvas").first.bounding_box()
        page.mouse.move(box["x"] + box["width"] * 0.6, box["y"] + box["height"] / 2)
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(shots, "dashboard-desktop.png"))
    odd = page.evaluate(SPARK_VS_PILL, ".pg .mk-tile, .pg .mk-row")
    open_at(page, app, "cotton")
    page.wait_for_selector(".pg .cot-row")
    odd += page.evaluate(SPARK_VS_PILL, ".pg .cot-row")
    page.wait_for_function("() => !!document.querySelector('.pg .cot-main canvas') || !!document.querySelector('.pg .cot-main .empty')")
    cot = {"rows": page.locator(".pg .cot-row").count(), "canvas": page.locator(".pg .cot-main canvas").count(),
           "big": page.inner_text(".pg .cot-big") if page.locator(".pg .cot-big").count() else ""}
    hover = None
    if cot["canvas"]:           # the chart (uPlot, GP 18 Dec 2026): a hover shows that day's price above it, leaving shows the latest again; a range button picks
        cbox = page.locator(".pg .cot-main canvas").first.bounding_box()
        before = page.inner_text(".pg .cot-ch") if page.locator(".pg .cot-ch").count() else ""
        page.mouse.move(cbox["x"] + cbox["width"] * 0.3, cbox["y"] + cbox["height"] / 2)
        page.wait_for_timeout(200)
        during = page.inner_text(".pg .cot-ch")
        page.mouse.move(cbox["x"] + cbox["width"] / 2, cbox["y"] + cbox["height"] + 120)
        page.wait_for_timeout(200)
        page.click(".pg .cot-main .rp-ranges button[data-range='1M']")
        hover = {"before": before, "during": during, "after": page.inner_text(".pg .cot-ch"),
                 "pressed": page.get_attribute(".pg .cot-main .rp-ranges button[data-range='1M']", "aria-pressed")}
        check("Cotton prices' chart (uPlot, GP 18 Dec 2026): a hover shows that day's date above it, leaving shows the latest change again; 1M is picked",
              hover["during"] != hover["before"] and re.search(r"\d", hover["during"]) and hover["pressed"] == "true" and not page.errors, f"{hover} {page.errors[:3]}")
    if shots:
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(shots, "cotton-desktop.png"))
    check("Cotton prices (GP 17 Dec 2026): the picked cotton's price and chart beside the list of cottons",
          cot["rows"] == len(d["groups"]["cotton"]) >= 1 and cot["canvas"] >= 1 and re.search(r"\d", cot["big"]) and not page.errors, f"{cot} {page.errors[:3]}")
    page.context.close()
    page = tab(browser, cb, size=cb.PHONE)
    open_at(page, app, "market")
    page.wait_for_selector(".pg .mk-pitem")
    odd += page.evaluate(SPARK_VS_PILL, ".pg .mk-pitem")
    check("Market prices (GP 17 Dec 2026): every sparkline (tiles, watchlist, Cotton prices, a phone's list) has its % pill's colour",
          not odd, f"{odd[:4]}")
    items = page.locator(".pg .mk-pitem").count()
    page.click(".pg .mk-pitem >> nth=0")
    page.wait_for_function("() => !!document.querySelector('.pg .mk-pdetail .mk-chart canvas')")
    ph = {"items": items, "hash": page.evaluate("location.hash"), "name": page.inner_text(".pg .mk-pdetail .mk-dname")}
    if shots:
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(shots, "dashboard-phone.png"))
    check("Market prices on a phone (GP 17 Dec 2026): a list of prices; a row opens its own view with the price's chart",
          items == len(yarns) and ph["hash"] == "#market/" + urllib.parse.quote(yarns[0], safe="") and ph["name"] == d["groups"]["yarn"][0]["name"] and not page.errors,
          f"{ph} {page.errors[:3]}")
    page.context.close()


def viewer(browser, app, check, cb):
    def tabs(page):
        return page.evaluate("() => [...document.querySelectorAll('.main .framehead :is(.tab, .subseg-b)')].map(t => t.textContent.trim())")
    seen = {}
    for who in (VIEWER, ADMIN):
        page = tab(browser, cb, who)
        open_at(page, app, "intake")
        page.wait_for_selector(".pg #ib-mills h2, .pg #ib-mills .ua-nopage, .pg #ib-mills .notice", timeout=60000)
        s = {"ways": page.locator(".pg .ib-way").count() + page.locator(".pg .ib-target").count(), "mills": page.locator(".pg #ib-mills:has-text(\"Our mills' prices\")").count(),
             "sites": page.locator(".pg #ib-mills .ib-sites").count()}
        open_at(page, app, "intake/web")          # stage 4 (GP, 17 Dec 2026): Data sources folded under Web sites
        page.wait_for_function("() => !!document.querySelector('.pg #ib-sources .yf-src, .pg #ib-sources .notice')")
        s.update({"sources": page.locator(".pg details.ib-allsrc #ib-sources").count(), "source rows": page.locator(".pg #ib-sources .yf-src").count()})
        open_at(page, app, "cotton")
        s["cotton tabs"] = tabs(page)
        open_at(page, app, "fx")
        s["fx tabs"] = tabs(page)
        page.goto(f"{app.base}/?at={time.time()}#cotton-in")
        page.wait_for_function("() => !!document.querySelector('.main .ua-nopage') || !!document.querySelector('.pg #cot-price')")
        s["cotton-in"] = page.locator(".pg #cot-price").count()
        s["errors"] = page.errors[:3]
        seen[who] = s
        page.context.close()
    v, a = seen[VIEWER], seen[ADMIN]
    check("Market prices (D10): a Viewer sees Data sources (under Web sites) and Our mills' prices (with the price sites' data) on Bring in prices, none of the ways in, "
          "and no Bring in tab under Cotton prices or Exchange rates; an admin sees the three ways (the yarn prices file, a file, a web page) and both tabs",
          v["ways"] == 0 and v["sources"] == 1 and v["source rows"] >= 1 and v["mills"] == 1 and v["sites"] == 1
          and "Bring in prices" not in v["cotton tabs"] and "Bring in exchange rates" not in v["fx tabs"] and v["cotton-in"] == 0
          and a["ways"] == 3 and a["sources"] == 1 and "Bring in prices" in a["cotton tabs"] and "Bring in exchange rates" in a["fx tabs"] and a["cotton-in"] == 1
          and not v["errors"] and not a["errors"], json.dumps(seen)[:600])


def fx_names(browser, app, check, cb):
    """GP, 13 Dec 2026 (names, not e-mails, everywhere): Exchange rates says who entered a rate by name (Users and roles), the
    e-mail in its hover; the server sends entered_by_name beside entered_by (kept). A made-up rate for a currency and month no
    purchase line has (nothing else on the page or any figure moves)."""
    # GP, 17 Dec 2026 ("Every rate edit is an Admin's alone"): the made-up person who enters the rate is an Admin; a made-up
    # Rates editor is refused (403) and nothing is written
    editor, rates_editor = "fx.editor@example.com", "fx.rates@example.com"
    for email, role, name in ((editor, "Admin", "Made-up FX editor"), (rates_editor, "Rates editor", "Made-up rates editor")):
        try:
            app.api("/api/users/add", {"email": email, "role": role, "name": name}, who=ADMIN)
        except Exception:  # noqa: BLE001 - kept from an earlier run on the same database
            pass
    seen, got, refused = {}, [], None
    try:
        try:
            app.api("/api/fx-rates", {"currency": "CHF", "month": "2020-01", "rate": 60.5, "source": "rate paid", "note": "made up"}, who=rates_editor)
        except urllib.error.HTTPError as e:
            refused = e.code
        app.api("/api/fx-rates", {"currency": "CHF", "month": "2020-01", "rate": 61.5, "source": "rate paid", "note": "made up"}, who=editor)
        got = [r for r in app.api("/api/fx-rates", who=VIEWER)["rates"] if r["currency"] == "CHF" and r["month"] == "2020-01"]
        for who in (VIEWER, ADMIN):
            page = tab(browser, cb, who)
            open_at(page, app, "fx")
            page.wait_for_selector(".fx-page .bywho", state="attached")      # folded under the month table (GP, 17 Dec 2026)
            seen[who] = {"hover": page.locator(".fx-page .bywho").evaluate_all("els => els.map(e => [e.textContent, e.title])"),
                         "text": page.inner_text(".fx-page"), "errors": page.errors[:3]}
            page.context.close()
    finally:
        # the check's made-up rate and person taken out of the run's database again (the app has no way to delete either:
        # a rate is only replaced, a person only switched off), and each kind's store_state moved on as the app's own
        # writes do, so every app on this database reads them afresh
        import psycopg
        with psycopg.connect(cb.DB["url"], autocommit=True, connect_timeout=10) as conn:
            conn.execute("DELETE FROM fx_rate WHERE currency = 'CHF' AND month = '2020-01-01' AND entered_by IN (%s, %s)", (editor, rates_editor))
            conn.execute("DELETE FROM app_user WHERE email IN (%s, %s)", (editor, rates_editor))
            conn.execute("UPDATE store_state SET version = version + 1 WHERE kind IN ('fx', 'users')")
    check("Exchange rates (GP, 13 Dec 2026): who entered a rate shows by name, the e-mail in its hover (for a Viewer and an admin); "
          "the server keeps the e-mail beside the name; a Rates editor may not enter one (403, GP 17 Dec 2026: every rate edit is an Admin's alone)",
          refused == 403 and got and all(r["entered_by"] == editor for r in got) and got[-1]["entered_by"] == editor and got[-1]["entered_by_name"] == "Made-up FX editor"
          and all(["Made-up FX editor", editor] in v["hover"] and editor not in v["text"] and not v["errors"] for v in seen.values()),
          f"refused {refused} " + json.dumps(seen)[:600])




def fx_pages(browser, app, check, cb):
    """GP, 17 Dec 2026 ("Market prices like a trading app", pictures 2 and 3): Exchange rates in two columns on a desktop (the
    USD and EUR tiles with their change, green or red, and the chart with 1M to All on the left, the month table on the right),
    one column on a phone; Bring in exchange rates' "Fetch every day" (two switches, the source, the fetch time, the last fetch)
    beside "Last 7 fetches"; Fetch now and Upload a file for an Admin (Upload a file opens the earlier forms); a Viewer reads
    the same tiles (Bring in exchange rates is an Admin's page). Made-up daily rates of made-up days (2019), written straight into the run's
    database and taken out again; no fetch reaches the web (Fetch now is not pressed)."""
    import psycopg
    days = {"2019-04-01": (69.50, 78.90), "2019-04-02": (69.60, 79.00), "2019-04-03": (69.65, 78.95)}
    with psycopg.connect(cb.DB["url"], autocommit=True, connect_timeout=10) as conn:
        for d, (u, e) in days.items():
            for cur, r in (("USD", u), ("EUR", e)):
                conn.execute("INSERT INTO fx_daily (currency, day, rate, source, fetched_at) VALUES (%s, %s, %s, 'FBIL', '2019-04-03T08:15:00') "
                             "ON CONFLICT DO NOTHING", (cur, d, r))
            conn.execute("INSERT INTO fx_fetch (at, trigger, status, ok, day, usd, eur, source) VALUES (%s, 'Every day, 1:45 PM', 'OK', TRUE, %s, %s, %s, 'FBIL')",
                         (d + "T08:15:00", d, u, e))
        # the month table's own rates (made up, 2019): it must not rest on the rates another section leaves (2-prices enters one, in
        # another shard of GitHub's run; with none the card says "No rate yet." and has no table)
        for m, u, e in (("2019-03-01", 69.20, 78.50), ("2019-04-01", 69.58, 78.95)):
            for cur, r in (("USD", u), ("EUR", e)):
                conn.execute("INSERT INTO fx_rate (currency, month, rate, source, note, entered_by, entered_at) VALUES (%s, %s, %s, %s, 'made up', %s, '2019-04-03T08:15:00')",
                             (cur, m, r, "RBI reference rate (average of 3 daily FBIL rates)", "market.check@example.com"))
        conn.execute("UPDATE store_state SET version = version + 1 WHERE kind = 'fx'")
    seen = {}
    try:
        for who, size in ((ADMIN, cb.DESK), (ADMIN, cb.PHONE), (VIEWER, cb.DESK)):
            page = tab(browser, cb, who, size)
            open_at(page, app, "fx")
            page.wait_for_selector(".fx-page .fx-tile")
            fx = page.evaluate("""() => { const r = s => { const b = document.querySelector(s).getBoundingClientRect(); return [b.left, b.top, b.width]; };
              return { tiles: [...document.querySelectorAll('.fx-tile')].map(t => [t.dataset.fx, t.querySelector('.fx-val').textContent, t.querySelector('.fx-ch').className, t.querySelector('.fx-ch').textContent]),
                       left: r('.fx-left'), right: r('.fx-right'), lines: document.querySelectorAll('.fx-chart path.fx-l').length,
                       ranges: [...document.querySelectorAll('.fx-range button')].map(b => b.textContent),
                       heads: [...document.querySelectorAll('.fx-months th')].map(t => t.textContent), page: document.querySelector('.pg').scrollWidth <= innerWidth + 1 } }""")
            if who == VIEWER:          # Bring in exchange rates is an Admin's page (page:prices and do:edit_rates, web/access.js)
                fx["errors"] = page.errors[:3]
                seen[f"{who} {size['width']}"] = {"fx": fx, "fxin": {}}
                page.context.close()
                continue
            open_at(page, app, "fx-in")
            page.wait_for_selector(".fxin-page .fxin-fetch")
            fin = page.evaluate("""() => { const r = s => { const b = document.querySelector(s).getBoundingClientRect(); return [b.left, b.top]; };
              return { cards: [r('.fxin-fetch'), r('.fxin-last')], switches: [...document.querySelectorAll('.fxin-switch')].map(x => [x.dataset.fxSwitch, !!x.checked, !!x.disabled]),
                       rows: [...document.querySelectorAll('.fxin-row > span:first-child')].map(x => x.textContent),
                       last: [...document.querySelectorAll('.fxin-last tbody tr')].map(tr => [...tr.children].map(td => td.textContent)),
                       fetchNow: !!document.querySelector("[data-fx='fetch-now']"), forms: document.querySelector('.fxin-forms') ? document.querySelector('.fxin-forms').hidden : null } }""")
            if who == ADMIN and size == cb.DESK:
                page.click("[data-fx='upload']")
                page.wait_for_timeout(300)
                fin["forms_open"] = page.evaluate("() => !document.querySelector('.fxin-forms').hidden && !!document.querySelector('#fx-file') && !!document.querySelector('#fx-cur')")
            fin["errors"] = fx["errors"] = page.errors[:3]
            seen[f"{who} {size['width']}"] = {"fx": fx, "fxin": fin}
            page.context.close()
    finally:
        with psycopg.connect(cb.DB["url"], autocommit=True, connect_timeout=10) as conn:
            conn.execute("DELETE FROM fx_daily WHERE day LIKE '2019-%%'")
            conn.execute("DELETE FROM fx_fetch WHERE day LIKE '2019-%%'")
            conn.execute("DELETE FROM fx_rate WHERE entered_by = 'market.check@example.com'")
            conn.execute("UPDATE store_state SET version = version + 1 WHERE kind = 'fx'")
    a, ph, v = seen.get(f"{ADMIN} {cb.DESK['width']}", {}), seen.get(f"{ADMIN} {cb.PHONE['width']}", {}), seen.get(f"{VIEWER} {cb.DESK['width']}", {})
    try:
        ok_fx = (a["fx"]["tiles"] == [["USD", "Rs 69.65", "fx-ch fx-up", "+0.05 (+0.07%) 1D"], ["EUR", "Rs 78.95", "fx-ch fx-down", "−0.05 (−0.06%) 1D"]]
                 and a["fx"]["right"][0] > a["fx"]["left"][0] + a["fx"]["left"][2] - 1 and abs(a["fx"]["right"][1] - a["fx"]["left"][1]) < 2
                 and a["fx"]["lines"] == 2 and a["fx"]["ranges"] == ["1M", "6M", "1Y", "5Y", "All"]
                 and a["fx"]["heads"] == ["Month", "USD (Rs)", "Change", "EUR (Rs)", "Change", "Import lines"]
                 and ph["fx"]["right"][1] > ph["fx"]["left"][1] and abs(ph["fx"]["right"][0] - ph["fx"]["left"][0]) < 2 and ph["fx"]["page"]
                 and v["fx"]["tiles"] == a["fx"]["tiles"] and not any(x["fx"]["errors"] for x in (a, ph, v)))
        ok_in = (a["fxin"]["cards"][1][0] > a["fxin"]["cards"][0][0] and abs(a["fxin"]["cards"][1][1] - a["fxin"]["cards"][0][1]) < 2
                 and a["fxin"]["switches"] == [["fetch", True, False], ["notify", True, False], ["fx_notify", True, False]]
                 and a["fxin"]["rows"] == ["Fetch USD and EUR every working day", "Source", "Fetch time", "7 AM notification: USD and EUR",
                                          "1:31 PM notification: USD and EUR", "Last fetch"]
                 and len(a["fxin"]["last"]) == 3 and a["fxin"]["last"][0][1:] == ["69.65", "78.95", "OK"] and a["fxin"]["fetchNow"] and a["fxin"]["forms"] is True
                 and a["fxin"].get("forms_open") is True and ph["fxin"]["cards"][1][1] > ph["fxin"]["cards"][0][1]
                 and not any(x["fxin"]["errors"] for x in (a, ph)))
    except (KeyError, IndexError, TypeError):
        ok_fx = ok_in = False
    check("Exchange rates (GP, 17 Dec 2026, picture 2): two columns on a desktop, the USD and EUR tiles (last FBIL rate, change and % 1D, "
          "green up, red down) and the chart of both with 1M to All on the left, the month table on the right; one column on a phone",
          ok_fx, json.dumps({k: x.get("fx") for k, x in seen.items()})[:900])
    check("Bring in exchange rates (GP, 17 Dec 2026, picture 3): \"Fetch every day\" (three switches (GP, 18 Dec 2026: the 1:31 PM's), source, fetch time, last fetch) beside "
          "\"Last 7 fetches\"; an Admin has Fetch now and Upload a file (it opens the earlier forms); one column on a phone "
          "(a Viewer reads the same tiles on Exchange rates; Bring in exchange rates stays an Admin's page)",
          ok_in, json.dumps({k: x.get("fxin") for k, x in seen.items()})[:900])


def old_addresses(browser, app, check, cb):
    """Q16 and D6 (GP, 14 Dec 2026): the old addresses open where their pieces now live; Blend yarns' (#blendyarns) and the old
    chips' (#yarn/blends, #yarn/cotton), and a month before 2010 or still to come, open Yarn prices on this month (#yarn)."""
    want = {"blendyarns": "#yarn", "yarn/blends": "#yarn", "yarn/cotton": "#yarn", "yarn/2009-12": "#yarn", "yarn/2027-01": "#yarn", "budget": "#forecast/ahead", "forecast/sources": "#intake/sources",
            "forecast/mills": "#intake/mills", "forecast/report": "#forecast/report", "forecast/settings": "#forecast/settings", "intake": "#intake"}
    got, page = {}, tab(browser, cb)
    YarnMock(app).attach(page)
    for old in want:
        open_at(page, app, old)
        got[old] = page.evaluate("location.hash")
    page.errors[:] = [e for e in page.errors if "status of 400" not in e]          # the browser's own line for the months refused (expected)
    month = page.inner_text(".pg .yp-month") if page.evaluate("location.hash") == "#yarn" else ""
    check("Market prices (Q16, D6): the old addresses open where their pieces now live (Blend yarns and the old chips on Yarn prices, this month; "
          "Budget on Fabric cost ahead; Data sources and Our mills' prices on Bring in prices)", got == want and not page.errors,
          f"{got} {month} {page.errors[:3]}")
    page.context.close()


# ====================================================================== Yarn prices by month (GP, 14 Dec 2026)
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PH = "Placeholder: no price yet (Rs 1)"


def label_of(m):
    y, mm = m.split("-")
    return ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][int(mm) - 1] + " " + y


class YarnMock:
    """The month's API (the server track's R1-R6, docs/blocks/FE-Market-Yarn.md) answered in the browser, so the page is
    checked on its own: one yarn list (the made-up master's yarns, a few given similar names, a few at Rs 1) and a price per
    yarn per month; this month December 2026 and November 2026 have prices, every other month none. Every request the page
    sends is kept in `sent` (method, path, body)."""
    THIS = "2026-12"

    def __init__(self, app, who=ADMIN):
        t = app.api("/api/table/Yarn_Rates", who=ADMIN)
        col = {n: i for i, n in enumerate(t["columns"])}
        self.yarns, self.sent, self.version, self.copied, self.files = [], [], 1, {}, {}          # files: a file's name -> its path (upload)
        for i, r in enumerate(x for x in t["rows"] if x[col["Yarn key"]] not in (None, "")):
            self.yarns.append({"key": str(r[col["Yarn key"]]), "similar": "", "composition": str(r[col["Blend"]] or ""), "count": str(r[col["Count"]] or ""),
                               "ne": r[col["Count Ne (resultant)"]], "dye": "Dyed yarn" if i % 7 == 3 else "To be added", "rate": r[col["Rate Rs/kg"]]})
        for y in self.yarns[1:4]:
            y["similar"] = y["composition"] + " " + y["count"].replace("S", "C") + " alt"
        self.prices = {}
        for m, add in ((self.THIS, 0), ("2026-11", -5)):
            p = {}
            for i, y in enumerate(self.yarns):
                if i % 9 == 4 or y["rate"] in (None, ""):
                    p[y["key"]] = {"rate": 1, "basis": PH}
                else:
                    p[y["key"]] = {"rate": round(float(y["rate"]) + add), "basis": "Market price, made up"}
            self.prices[m] = p
        self.can_edit = who == ADMIN

    def stamp(self, m):
        return f"{m}:{self.version}"

    def answer(self, m):
        months = sorted(self.prices)
        p = self.prices.get(m, {})
        rows = [{"key": y["key"], "similar": y["similar"], "composition": y["composition"], "count": y["count"], "ne": y["ne"],
                 "rate": p[y["key"]]["rate"] if y["key"] in p else None, "dye": y["dye"], "basis": p.get(y["key"], {}).get("basis", ""),
                 "placeholder": p.get(y["key"], {}).get("basis", "").startswith("Placeholder"), "dated": y["key"] in p} for y in self.yarns]
        return {"month": m, "label": label_of(m), "this_month": self.THIS, "first_month": "2010-01", "has_prices": bool(p), "copied_from": self.copied.get(m),
                "can_edit": self.can_edit, "stamp": self.stamp(m), "nearest": {"earlier": next((x for x in reversed(months) if x < m), None), "later": next((x for x in months if x > m), None)},
                "counts": {"yarns": len(rows) if p else 0, "rs1": sum(1 for r in rows if r["placeholder"]) if p else 0}, "rows": rows}

    def find(self, name):
        n = re.sub(r"\s+", "", name).lower()
        return next((y for y in self.yarns if re.sub(r"\s+", "", y["key"]).lower() == n
                     or n in [re.sub(r"\s+", "", s).lower() for s in y["similar"].split(";") if s.strip()]), None)

    def handle(self, route):
        import io
        from urllib.parse import urlsplit, parse_qs
        req = route.request
        u = urlsplit(req.url)
        parts = u.path.split("/")[3:]          # after /api/yarn-prices
        body = None
        if req.method == "POST" and (req.headers.get("content-type") or "").startswith("application/json"):
            body = json.loads(req.post_data or "{}")
        self.sent.append((req.method, u.path, body))

        def js(obj, status=200):
            route.fulfill(status=status, content_type="application/json", body=json.dumps(obj))
        # the server's month_ok: YYYY-MM from January 2010 to this month, else 400 (rules/yarn_prices.py)
        def month_ok(m, what="Month"):
            if not re.fullmatch(r"\d{4}-\d{2}", m or "") or not 1 <= int(m[5:]) <= 12:
                return None, js({"detail": f"{what}: give the month as YYYY-MM (for example 2026-12)"}, 400)
            if m > self.THIS:
                return None, js({"detail": f"{what}: {label_of(m)} is still to come; prices are for this month or an earlier one"}, 400)
            if m < "2010-01":
                return None, js({"detail": f"{what}: {label_of(m)} is before January 2010"}, 400)
            return m, None
        if req.method == "GET" and not parts:
            m, _ = month_ok((parse_qs(u.query).get("month") or [self.THIS])[0])
            return js(self.answer(m)) if m else None
        m, _ = month_ok(parts[0])
        if not m:
            return None
        if req.method == "GET" and parts[1:] == ["template"]:
            import openpyxl
            wb = openpyxl.Workbook()
            wb.active.append(["Yarn", "Similar names", "Composition", "Count", "Resultant count in Ne", "Rs/kg", "Dye charge"])
            buf = io.BytesIO()
            wb.save(buf)
            return route.fulfill(status=200, body=buf.getvalue(), headers={"content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                                                           "content-disposition": f'attachment; filename="Yarn prices {m}.xlsx"'})
        if req.method == "POST" and parts[1:] == []:
            if body.get("based_on") != self.stamp(m):
                return js({"detail": f"The yarn prices of {label_of(m)} have changed since they were read. Reload them; nothing was saved."}, 409)
            p = self.prices.setdefault(m, {})
            for c in body["changes"]:
                y = self.find(c["key"])
                if "similar" in c:
                    y["similar"] = c["similar"]
                if "dye" in c:
                    y["dye"] = c["dye"]
                if "rate" in c:
                    p[y["key"]] = {"rate": 1, "basis": PH} if c["rate"] == "" else {"rate": c["rate"], "basis": "Typed in the table"}
            self.version += 1
            return js(dict(self.answer(m), saved=len(body["changes"]), rate_version=self.version))
        if req.method == "POST" and parts[1:] == ["migrate"]:
            frm, _ = month_ok(body.get("from"), "Copy from")
            if not frm:
                return None
            if frm == m:
                return js({"detail": f"Choose another month to copy {label_of(m)}'s prices from."}, 400)
            if self.prices.get(m):
                return js({"detail": f"{label_of(m)} has yarn prices already: edit them in the table. Nothing was copied."}, 409)
            src = self.prices.get(frm)
            if not src:
                return js({"detail": f"{label_of(frm)} has no yarn prices to copy. Nothing was copied."}, 400)
            self.prices[m] = {k: {"rate": v["rate"], "basis": v["basis"] if v["basis"].startswith("Placeholder") else f"Copied from {label_of(body['from'])}: {v['basis']}"} for k, v in src.items()}
            self.copied[m] = label_of(body["from"])
            self.version += 1
            return js(dict(self.answer(m), copied=len(src), rate_version=self.version, **{"from": frm, "from_label": label_of(frm)}))
        if req.method == "POST" and parts[1:] == ["upload"]:
            import openpyxl
            raw = req.post_data_buffer or b""
            start = raw.find(b"PK\x03\x04")
            if start >= 0:
                end = raw.rfind(b"\r\n--")          # the multipart's closing boundary after the file
                book = io.BytesIO(raw[start:end if end > start else None])
            else:
                # Playwright hands the request's body without a file's bytes: the file the check chose, by the name the page sent
                name = re.search(rb'name="file"; filename="([^"]*)"', raw)
                if not name or name.group(1).decode() not in self.files:
                    return js({"detail": f"no file in the upload ({len(raw)} bytes)"}, 400)
                book = self.files[name.group(1).decode()]
            ws = openpyxl.load_workbook(book, read_only=True).active
            got = list(ws.iter_rows(values_only=True))
            taken, added, rejected = 0, 0, []
            p = self.prices.setdefault(m, {})
            for n, row in enumerate(got[1:], start=2):
                key, similar, comp, count, ne, rate, dye = (list(row) + [None] * 7)[:7]
                missing = [h for h, v in (("Yarn", key), ("Composition", comp), ("Count", count), ("Resultant count in Ne", ne), ("Dye charge", dye)) if v in (None, "")]
                if missing:
                    rejected.append({"row": n, "why": "; ".join(f"{c} missing" for c in missing)})
                    continue
                y = self.find(str(key))
                if y is None:
                    y = {"key": str(key), "similar": similar or "", "composition": comp, "count": str(count), "ne": ne, "dye": dye, "rate": None}
                    self.yarns.append(y)
                    added += 1
                else:
                    y["dye"] = dye
                    if similar:
                        y["similar"] = similar
                p[y["key"]] = {"rate": 1, "basis": PH} if rate in (None, "") else {"rate": rate, "basis": "Uploaded"}
                taken += 1
            for x in rejected:
                x["text"] = f"Row {x['row']}: {x['why']}"
            self.version += 1 if taken else 0
            words = f"{taken} taken" + (f" ({added} new)" if added else "") + (f" · {len(rejected)} not taken" if rejected else "")
            # the server's answer: the rows taken, the new yarns, the rows not taken in words (rules/yarn_prices.py upload)
            return js({"taken": taken, "added": added, "rejected": rejected, "words": words, "month": m, "label": label_of(m),
                       "rate_version": self.version if taken else None})
        return js({"detail": "not in the mock"}, 404)

    def safe(self, route):
        try:
            self.handle(route)
        except Exception as e:  # noqa: BLE001 - the mock's own fault, said as the server would (never passed on to the app)
            route.fulfill(status=500, content_type="application/json", body=json.dumps({"detail": f"YarnMock: {e!r}"}))

    def attach(self, page):
        page.route(re.compile(r"/api/yarn-prices(/|\?|$)"), self.safe)
        return self


# the table's rows as shown, one per yarn (AG Grid draws a row's pinned Yarn apart from its other cells: joined by row index):
# each column's words, a box's value in its place, whether the box is aqua, whether a ⚠ is before the Rs/kg
YROWS = """() => { const out = {}; for (const tr of document.querySelectorAll(".rpt[data-table='yarn-prices'] :is(table, .rpag).grid :is(tbody tr, .ag-row)")) {
  const i = tr.getAttribute('row-index') ?? String(out.__n = (out.__n || 0) + 1), r = out[i] = out[i] || {};
  for (const td of tr.querySelectorAll('td[data-col]')) { const inp = td.querySelector('input'); r[td.dataset.col] = inp ? inp.value : td.textContent.trim();
    if (inp) r[td.dataset.col + '_box'] = true; if (inp && inp.classList.contains('yp-changed')) r[td.dataset.col + '_aqua'] = true;
    if (td.dataset.col === 'rate') r.ph = !!td.querySelector('.yp-ph'); } }
  delete out.__n; return Object.values(out); }"""
YHEADS = """() => [...document.querySelectorAll(".rpt[data-table='yarn-prices'] :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col]")].filter(t => t.dataset.col !== 'select')
  .map(t => [t.dataset.col, t.textContent.replace(/[\\u25b2\\u25bc\\u25be\\u24d8]/g, '').trim(), t.classList.contains('pin') || !!t.closest('.ag-pinned-left-header, .ag-grid-pinned-left-cells')])"""


def yarn_open(page, app, address="yarn"):
    open_at(page, app, address)
    page.wait_for_selector(".pg .yp-bar .yp-month")
    page.wait_for_function("() => !document.querySelector('.pg .rpag') || document.querySelector('.pg .rpag').dataset.drawn === '1'")
    page.wait_for_timeout(600)


def yarn_sheets(browser, app, check, cb):
    """Stage 4 (GP, 17 Dec 2026, rules/yarn_sheets.py): Yarn prices' chips (In-house · From the web · Suggestions · Yarn forecast ·
    Bring in prices) and In-house's sheet tabs (Standard first, + Create new for an Admin); a made-up mill's sheet made from + Create
    new opens on its own tab with the same yarns, a Rs/kg typed there and saved stays on reload, Standard's month unchanged; the
    chips lead to From the web and Suggestions (the mill a column there); a Viewer sees the tabs and no + Create new."""
    d = app.api("/api/yarn-prices", who=ADMIN)
    this = d["this_month"]
    key = next(r["key"] for r in d["rows"] if r["rate"] is not None)
    std_rate = next(r["rate"] for r in d["rows"] if r["key"] == key)
    page = tab(browser, cb)
    yarn_open(page, app)
    chips = page.evaluate("() => [...document.querySelectorAll('.pg .yp-chips .subseg-b')].map(c => [c.textContent.trim(), c.classList.contains('on')])")
    tabs = page.evaluate("() => [...document.querySelectorAll('.pg .yp-sheettabs .yp-stab, .pg .yp-sheettabs .yp-create')].map(t => t.textContent.trim())")
    page.click(".pg .yp-create")
    page.fill(".yp-dialog .yp-name", "MU Mill Browser")
    page.click(".yp-dialog .yp-go")
    page.wait_for_function("() => /#yarn\\/mill\\/\\d+\\//.test(location.hash) && !!document.querySelector('.pg .yp-stab.on') && document.querySelector('.pg .yp-stab.on').textContent.trim() === 'MU Mill Browser'")
    page.wait_for_selector(f".pg input.yp-box.yp-rate[data-key='{key}']")
    hash_ = page.evaluate("() => location.hash")
    blank = page.input_value(f".pg input.yp-box.yp-rate[data-key='{key}']")
    page.fill(f".pg input.yp-box.yp-rate[data-key='{key}']", "321.5")
    page.click(".pg .yp-save")
    page.wait_for_function("() => !document.querySelector('.pg .yp-save')")
    page.reload()
    page.wait_for_selector(f".pg input.yp-box.yp-rate[data-key='{key}']")
    saved = page.input_value(f".pg input.yp-box.yp-rate[data-key='{key}']")
    tpl = page.get_attribute(".pg .yp-template", "href") or ""          # a mill's sheet: its own template, never Standard's
    std_now = next(r["rate"] for r in app.api("/api/yarn-prices", who=ADMIN)["rows"] if r["key"] == key)
    check("Yarn prices, stage 4: the chips In-house (on) · From the web · Suggestions · Yarn forecast · Bring in prices; In-house's tabs "
          "Standard first and + Create new (Admin); a mill's sheet made there opens on its own tab with no price yet, a Rs/kg typed and saved "
          f"stays ({key} Rs 321.5), Standard's {this} unchanged; its Template is the mill's own",
          chips == [["In-house", True], ["From the web", False], ["Suggestions", False], ["Yarn forecast", False], ["Bring in prices", False]]
          and tabs[0] == "Standard" and tabs[-1] == "+ Create new" and hash_.endswith("/" + this) and blank == "" and saved == "321.5"
          and std_now == std_rate and re.fullmatch(rf"/api/yarn-sheets/\d+/{this}/template", tpl) and not page.errors,
          f"{chips} {tabs} {hash_} {blank!r} {saved!r} {std_now} {std_rate} {tpl} {page.errors[:3]}")
    page.click(".pg .yp-chips .subseg-b[data-chip='web']")
    page.wait_for_selector(".pg .rpt[data-table='yarn-web']")
    on_web = page.evaluate("() => [location.hash, (document.querySelector('.pg .yp-chips .subseg-b.on') || {}).textContent]")
    page.click(".pg .yp-chips .subseg-b[data-chip='sug']")
    page.wait_for_selector(".pg .rpt[data-table='yarn-suggestions']")
    sug_heads = page.evaluate("() => [...document.querySelectorAll(\".rpt[data-table='yarn-suggestions'] :is(thead th, .ag-header-cell)[data-col]\")].map(t => t.textContent.trim())")
    check("Yarn prices, stage 4: From the web and Suggestions open from their chips (the month kept); Suggestions sets Standard, the mill's "
          "sheet and the web side by side",
          on_web == [f"#yarn/web/{this}", "From the web"] and "MU Mill Browser" in " ".join(sug_heads) and any("Standard" in x for x in sug_heads)
          and not page.errors, f"{on_web} {sug_heads} {page.errors[:3]}")
    page.context.close()
    v = tab(browser, cb, VIEWER)
    yarn_open(v, app)
    vt = v.evaluate("() => [...document.querySelectorAll('.pg .yp-sheettabs .yp-stab')].map(t => t.textContent.trim())")
    check("Yarn prices, stage 4: a Viewer sees the sheet tabs (Standard, the mill) and no + Create new, no boxes",
          vt[:1] == ["Standard"] and "MU Mill Browser" in vt and v.locator(".pg .yp-create").count() == 0 and v.locator(".pg input.yp-box").count() == 0,
          f"{vt} {v.errors[:3]}")
    v.context.close()


def yarn_real(browser, app, check, cb):
    """Yarn prices by month end to end, no mock (14 Dec 2026): the page on the real server (rules/yarn_prices.py) and the run's
    made-up yarn master. This month (the server's clock) holds the first fill (today's yarn master); one Rs/kg typed and saved
    there reaches the month and the yarn master (R2) and is put back after; an empty month long past (no purchase order in it) is
    migrated from this month; a small made-up file uploaded into it takes its good rows and lists the bad one by number. Nothing
    is added to the yarn list (every row of the file is a yarn of the list), so the sections after this one read the same rates."""
    import openpyxl
    import masters
    d = app.api("/api/yarn-prices", who=ADMIN)
    this, label = d["this_month"], d["label"]
    page = tab(browser, cb)
    yarn_open(page, app)
    heads = page.evaluate(YHEADS)
    picked = page.evaluate("() => [document.querySelector('.pg .yp-bar select[data-pick=year]').value, document.querySelector('.pg .yp-bar select[data-pick=month]').value]")
    rows = page.evaluate(YROWS)
    want = {r["key"]: r for r in d["rows"]}
    t = app.api("/api/table/Yarn_Rates", who=ADMIN)
    col = {n: i for i, n in enumerate(t["columns"])}
    master = {str(r[col["Yarn key"]]): r[col["Rate Rs/kg"]] for r in t["rows"] if r[col["Yarn key"]] not in (None, "")}
    off = [r for r in rows if r.get("key") not in want or float((r.get("rate") or "0").replace(",", "").replace("\u26a0", "")) != float(want[r["key"]]["rate"] or 0)]
    check(f"Yarn prices by month, no mock: the page opens on this month ({label}) with the 7 columns in order and every yarn of the list, "
          "each Rs/kg the month's on the server (the first fill's, from the yarn master)",
          [h for _, h, _ in heads] == ["Yarn", "Similar names", "Composition", "Count", "Resultant count in Ne", "Rs/kg", "vs last month", "12 months", "Dye charge"]
          and picked == [this[:4], str(int(this[5:]))] and d["has_prices"] and len(rows) == len(want) == len(master) and not off and not page.errors,
          f"heads {[h for _, h, _ in heads]} picked {picked} rows {len(rows)} want {len(want)} master {len(master)} off {off[:3]} {page.errors[:3]}")
    # a search narrows the rows; the table still spans the page's width (Y4: no unused room)
    first = rows[0]["key"]
    page.fill(".pg .rpt[data-table='yarn-prices'] input.search", first)
    page.wait_for_function(f"() => /^1 record/.test(({COUNT})().trim())")
    page.wait_for_timeout(1500)
    wide = page.evaluate("""() => { const w = document.querySelector('.pg .rpt[data-table=yarn-prices] .gridwrap'), g = w && w.querySelector('.rpag');
      return w && g ? [Math.round(g.getBoundingClientRect().width + (w.querySelector('.colside') || { offsetWidth: 0 }).offsetWidth), Math.round(w.clientWidth)] : null; }""")
    check("Yarn prices by month, no mock (Y4): a search that narrows the rows leaves the table spanning the page's width (within 12 px)",
          bool(wide) and wide[1] - wide[0] <= 12, f"{wide}")
    page.fill(".pg .rpt[data-table='yarn-prices'] input.search", "")
    page.wait_for_function(f"n => ({COUNT})().includes(n + ' of ' + n)", arg=str(len(want)))
    # one Rs/kg edited and saved (a priced yarn Qlty-1 does not use)
    used = {masters.EXAMPLE_ROW["Warp yarn"], masters.EXAMPLE_ROW["Weft yarn"]}
    y = next(r for r in d["rows"] if r["key"] not in used and not r["placeholder"] and r["rate"])
    old, new = y["rate"], round(float(y["rate"]) + 7)
    box = page.locator(f".pg .rpt[data-table='yarn-prices'] input.yp-box[data-f='rate'][data-key='{y['key']}']")
    box.fill(str(new))
    page.wait_for_timeout(200)
    said = page.inner_text(".pg .yp-bar .yp-acts")
    page.click(".pg .yp-bar button.yp-save")
    page.wait_for_function("() => !document.querySelector('.pg .yp-bar .yp-save')", timeout=30000)
    page.wait_for_timeout(500)
    shown = {r["key"]: r for r in page.evaluate(YROWS)}
    d2 = app.api("/api/yarn-prices", who=ADMIN)
    t2 = app.api("/api/table/Yarn_Rates", who=ADMIN)
    m2 = {str(r[t2["columns"].index("Yarn key")]): r[t2["columns"].index("Rate Rs/kg")] for r in t2["rows"]}
    check(f"Yarn prices by month, no mock (Y5, R2): {y['key']}'s Rs/kg typed ({old} -> {new}) says \"1 changed\"; Save writes it to {label} "
          "and, this being the current month, to the yarn master", said.startswith("1 changed") and shown[y["key"]]["rate"].replace(",", "") == str(new)
          and next(r["rate"] for r in d2["rows"] if r["key"] == y["key"]) == new and m2.get(y["key"]) == new and not page.errors,
          f"said {said!r} shown {shown.get(y['key'])} month {next(r['rate'] for r in d2['rows'] if r['key'] == y['key'])} master {m2.get(y['key'])} {page.errors[:3]}")
    # an empty month long past (no purchase order in it): picked, the Migrate popup opens by itself; Migrate from this month
    past = next(m for m in ("2012-06", "2012-07", "2013-02", "2014-09") if not app.api("/api/yarn-prices?month=" + m, who=ADMIN)["has_prices"])
    page.select_option(".pg .yp-bar select[data-pick=year]", past[:4])
    page.wait_for_function("y => location.hash.startsWith('#yarn/' + y + '-')", arg=past[:4])
    page.select_option(".pg .yp-bar select[data-pick=month]", str(int(past[5:])))
    page.wait_for_function("m => location.hash === '#yarn/' + m", arg=past)
    page.wait_for_selector(".scrim[data-yp=migrate]", timeout=20000)
    empty = page.inner_text(".pg .yarnp")
    page.select_option(".scrim[data-yp=migrate] select[aria-label='Copy from: year']", this[:4])
    page.select_option(".scrim[data-yp=migrate] select[aria-label='Copy from: month']", str(int(this[5:])))
    page.click(".scrim[data-yp=migrate] button.yp-go")
    page.wait_for_function("() => !document.querySelector('.scrim[data-yp=migrate]')", timeout=30000)
    page.wait_for_function(f"n => ({COUNT})().includes(n + ' of ' + n)", arg=str(len(want)))
    copied = {r["key"]: float(r["rate"].replace(",", "").replace("\u26a0", "").strip() or "nan") for r in page.evaluate(YROWS)}
    now_this = {r["key"]: r["rate"] for r in app.api("/api/yarn-prices", who=ADMIN)["rows"]}
    bar = page.inner_text(".pg .yp-bar")
    plabel = label_of(past)
    check(f"Yarn prices by month, no mock (Y6, R6): {plabel} has no prices (\"No yarn prices for {plabel} yet.\", the Migrate popup by itself); "
          f"Migrate from {label} copies every yarn's Rs/kg and the bar says \"copied from {label}\"",
          f"No yarn prices for {plabel} yet." in empty and copied == {k: float(v) for k, v in now_this.items()}
          and f"copied from {label}" in bar and not page.errors, f"empty {empty[:100]!r} bar {bar!r} copied {list(copied.items())[:3]} {list(now_this.items())[:3]} {page.errors[:3]}")
    # Upload into it: a good row (a yarn of the list, a new price), a blank Rs/kg (Rs 1 with a warning sign), a row with no Composition
    a, b = [r for r in d["rows"] if r["key"] not in used and r["key"] != y["key"]][:2]
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Yarn", "Similar names", "Composition", "Count", "Resultant count in Ne", "Rs/kg", "Dye charge"])
    ws.append([a["key"], None, a["composition"], a["count"], a["ne"], 444, a["dye"]])          # each yarn's other columns as on the list:
    ws.append([b["key"], None, b["composition"], b["count"], b["ne"], None, b["dye"]])          # the yarn list unchanged, only June's prices
    ws.append([y["key"], None, None, y["count"], y["ne"], 300, "To be added"])
    path = os.path.join(os.environ.get("TMPDIR", "/tmp"), "yarn prices, no mock (made up).xlsx")
    wb.save(path)
    page.click(".pg .yp-bar button.yp-upload")
    page.wait_for_selector(".scrim[data-yp=upload]")
    page.set_input_files(".scrim[data-yp=upload] input[type=file]", path)
    page.click(".scrim[data-yp=upload] button.yp-go")
    page.wait_for_selector(".scrim[data-yp=upload] .yp-rejected", timeout=30000)
    listed = page.inner_text(".scrim[data-yp=upload] .yp-rejected")
    page.click(".scrim[data-yp=upload] button.yp-cancel")
    page.wait_for_timeout(800)
    up = {r["key"]: r for r in page.evaluate(YROWS)}
    check(f"Yarn prices by month, no mock (Y7): Upload into {plabel} takes the 2 good rows ({a['key']} at 444; {b['key']} blank, so Rs 1 with a "
          "\u26a0) and lists the bad one by its number (\"Row 4: Composition missing\")",
          "Row 4: Composition missing" in listed and "2 rows taken" in listed and up[a["key"]]["rate"] == "444"
          and up[b["key"]]["rate"].replace("\u26a0", "").strip() == "1" and up[b["key"]]["ph"] and not page.errors,
          f"listed {listed!r} {up.get(a['key'])} {up.get(b['key'])} {page.errors[:3]}")
    page.context.close()
    # the price typed in this month put back (the sections after this one read the rates as they were)
    back = app.api(f"/api/yarn-prices/{this}", {"based_on": app.api("/api/yarn-prices", who=ADMIN)["stamp"], "changes": [{"key": y["key"], "rate": old}]}, who=ADMIN)
    check(f"Yarn prices by month, no mock: {y['key']}'s Rs/kg put back to {old} in {label}",
          next(r["rate"] for r in back["rows"] if r["key"] == y["key"]) == old, str(back.get("saved")))


def yarn_months(browser, app, check, cb):
    import io
    import openpyxl
    from openpyxl import load_workbook
    mock = YarnMock(app)
    page = tab(browser, cb)
    mock.attach(page)
    yarn_open(page, app)
    n_all = len(mock.yarns)
    n_rs1 = sum(1 for p in mock.prices[mock.THIS].values() if p["basis"] == PH)
    shown_ = showing(page)
    heads = page.evaluate(YHEADS)
    years = page.evaluate("() => [...document.querySelectorAll('.pg .yp-bar select[data-pick=year] option')].map(o => o.value)")
    picked = page.evaluate("() => [document.querySelector('.pg .yp-bar select[data-pick=year]').value, document.querySelector('.pg .yp-bar select[data-pick=month]').value]")
    bar = page.inner_text(".pg .yp-bar")
    rows = page.evaluate(YROWS)
    ph_ok = all(r.get("ph") == (mock.prices[mock.THIS][r.get("key")]["basis"] == PH) for r in rows)
    gone = page.locator(".pg .yp-fold, .pg button:has-text('Edit')").count()
    check("Yarn prices by month (C1): the page opens on this month (December 2026) with the 7 columns in order, Yarn pinned; Year lists 2010 "
          "to this year, newest first; the bar says how many yarns and how many at Rs 1; a ⚠ before each Rs 1 row's price only; "
          "no Edit, no folded cards (stage 4, GP 17 Dec 2026: vs last month and 12 months after Rs/kg)",
          [h for _, h, _ in heads] == ["Yarn", "Similar names", "Composition", "Count", "Resultant count in Ne", "Rs/kg", "vs last month", "12 months", "Dye charge"]
          and [c for c, _, p in heads if p] == ["key"] and years == [str(y) for y in range(2026, 2009, -1)] and picked == ["2026", "12"]
          and "December 2026" in bar and f"{n_all} yarns · {n_rs1} at Rs 1 (ask price)" in bar and shown_ == (n_all, n_all) and len(rows) == n_all
          and ph_ok and gone == 0 and not page.errors,
          f"heads {heads} years {years[:3]}..{years[-1:]} picked {picked} bar {bar!r} showing {shown_} rows {len(rows)} ph {ph_ok} gone {gone} {page.errors[:3]}")
    # the table across the page's width (GP: no unused room)
    wide = page.evaluate("""() => { const w = document.querySelector('.pg .rpt[data-table=yarn-prices] .gridwrap'), g = w && w.querySelector('.rpag');
      return w && g ? [Math.round(g.getBoundingClientRect().width + (w.querySelector('.colside') || { offsetWidth: 0 }).offsetWidth), Math.round(w.clientWidth)] : null; }""")
    check("Yarn prices by month (Y4): the table spans the page's width (its columns and the Columns rail fill the card, within 12 px)",
          bool(wide) and wide[1] - wide[0] <= 12, f"{wide}")
    # a Similar name finds its yarn
    sim = mock.yarns[2]
    page.fill(".pg .rpt[data-table='yarn-prices'] input.search", sim["similar"])
    page.wait_for_function(f"() => /^1 record/.test(({COUNT})().trim())")
    page.wait_for_timeout(800)
    found = page.evaluate(YROWS)
    check("Yarn prices by month (C1): a Similar name typed in the search finds its yarn (1 record)",
          len(found) == 1 and found[0].get("key") == sim["key"], f"{sim} {found}")
    page.fill(".pg .rpt[data-table='yarn-prices'] input.search", "")
    page.wait_for_function(f"n => ({COUNT})().includes(n + ' of ' + n)", arg=str(n_all))
    # an edit + Save: one yarn's price, another's blanked (Rs 1), a Dye charge
    a, b = next(y for y in mock.yarns if mock.prices[mock.THIS][y["key"]]["basis"] != PH), [y for y in mock.yarns if mock.prices[mock.THIS][y["key"]]["basis"] != PH][1]
    nov_before = {k: v["rate"] for k, v in mock.prices["2026-11"].items()}
    box = lambda k, f: page.locator(f".pg .rpt[data-table='yarn-prices'] input.yp-box[data-f='{f}'][data-key='{k}']")
    box(a["key"], "rate").fill("333")
    box(b["key"], "rate").fill("")
    box(a["key"], "dye").fill("45")
    page.wait_for_timeout(200)
    said = page.inner_text(".pg .yp-bar .yp-acts")
    aqua = page.evaluate("() => document.querySelectorAll('.pg .rpt input.yp-box.yp-changed').length")
    # leaving the month with unsaved boxes asks first; Stay keeps them
    page.select_option(".pg .yp-bar select[data-pick=month]", "10")
    page.wait_for_selector(".scrim.confirm.leave, .scrim.leave", timeout=10000)
    asked = page.inner_text(".scrim.leave")
    page.click(".scrim.leave button:has-text('Stay')")
    page.wait_for_timeout(500)
    stayed = page.evaluate("location.hash") in ("#yarn", "#yarn/2026-12") and box(a["key"], "rate").input_value() == "333"
    # picking the month on screen again asks nothing (from #yarn too)
    page.select_option(".pg .yp-bar select[data-pick=month]", "12")
    page.wait_for_timeout(400)
    again = page.locator(".scrim.leave").count()
    # someone saves this month meanwhile: the Save is refused (409), the month read again, the boxes typed kept
    mock.version += 1
    page.click(".pg .yp-bar button.yp-save")
    page.wait_for_function("() => /press Save again/.test(document.body.innerText)", timeout=20000)
    stale = rp_ui.toast_text(page)
    kept = box(a["key"], "rate").input_value() == "333" and page.locator(".pg .yp-bar button.yp-save").is_enabled()
    page.errors[:] = [e for e in page.errors if "status of 409" not in e]          # the browser's own line for the refused Save (expected)
    check("Yarn prices by month (Y5): a Save refused as stale (someone saved the month since) reads the month again and keeps what was typed; "
          "picking the month on screen again asks nothing",
          "your changes are kept" in stale and kept and again == 0, f"{stale!r} kept {kept} asked {again}")
    page.click(".pg .yp-bar button.yp-save")
    try:
        page.wait_for_function("() => !document.querySelector('.pg .yp-bar .yp-save')", timeout=20000)
    except Exception:  # noqa: BLE001 - not saved: the check below says what the page said
        said += " | not saved: " + rp_ui.toast_text(page)
    page.wait_for_timeout(500)
    posts = [x for x in mock.sent if x[0] == "POST"]
    after = {r["key"]: r for r in page.evaluate(YROWS)}
    check("Yarn prices by month (C1, Y5): boxes changed are aqua and the bar says \"3 changed\" with Undo and Save; leaving the month asks "
          "first (Stay keeps the boxes); one Save sends that month's changes alone (the stamp read with it); the price reads back, a blank Rs/kg "
          "as 1 with a ⚠; another month's prices are untouched",
          said.startswith("3 changed") and "Undo" in said and "Save" in said and aqua == 3 and "not saved" in asked and stayed
          and len(posts) == 2 and [x[1] for x in posts] == ["/api/yarn-prices/2026-12"] * 2 and [x[2]["based_on"] for x in posts] == ["2026-12:1", "2026-12:2"]
          and sorted(posts[1][2]["changes"], key=lambda c: c["key"]) == sorted([{"key": a["key"], "rate": 333, "dye": "45"}, {"key": b["key"], "rate": ""}], key=lambda c: c["key"])
          and after[a["key"]]["rate"] == "333" and after[a["key"]]["dye"] == "45" and after[b["key"]]["rate"] == "1" and after[b["key"]]["ph"]
          and {k: v["rate"] for k, v in mock.prices["2026-11"].items()} == nov_before and not page.errors,
          f"said {said!r} aqua {aqua} asked {asked!r} stayed {stayed} posts {posts} a {after.get(a['key'])} b {after.get(b['key'])} {page.errors[:3]}")
    # a month with no prices: the Migrate popup opens by itself (the nearest month with prices: November 2026, later), Migrate copies
    page.select_option(".pg .yp-bar select[data-pick=year]", "2025")
    page.wait_for_function("() => location.hash === '#yarn/2025-12'")
    page.wait_for_selector(".scrim[data-yp=migrate]", timeout=10000)
    pop = page.inner_text(".scrim[data-yp=migrate]")
    deflt = page.evaluate("() => [...document.querySelectorAll('.scrim[data-yp=migrate] select')].map(s => s.value)")
    empty = page.inner_text(".pg .yarnp")
    page.click(".scrim[data-yp=migrate] button:has-text('Migrate')")
    page.wait_for_function("() => !document.querySelector('.scrim[data-yp=migrate]')")
    page.wait_for_function(f"n => ({COUNT})().includes(n + ' of ' + n)", arg=str(n_all))
    copied = {r["key"]: r["rate"].replace(",", "") for r in page.evaluate(YROWS)}
    want_c = {k: str(v["rate"]) for k, v in mock.prices["2026-11"].items()}
    bar2 = page.inner_text(".pg .yp-bar")
    check("Yarn prices by month (C1, Y6): picking a month with no prices (December 2025) says so with \"Migrate yarn price data\" and opens the Migrate popup by "
          "itself (the nearest month with prices picked: November 2026); Migrate copies every yarn's price into the month and the bar says where from",
          "No yarn prices for December 2025 yet." in empty and "Migrate yarn price data" in empty and "December 2025 has no yarn prices yet. Copy them from:" in pop
          and deflt == ["2026", "11"] and copied == want_c and "copied from November 2026" in bar2 and ("POST", "/api/yarn-prices/2025-12/migrate", {"from": "2026-11"}) in mock.sent
          and not page.errors, f"pop {pop!r} default {deflt} empty {empty[:120]!r} bar {bar2!r} copied {len(copied)} of {len(want_c)} {page.errors[:3]}")
    # Upload: the good rows taken (one found by its similar name, one new yarn, one blank Rs/kg), the bad row listed by number
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Yarn", "Similar names", "Composition", "Count", "Resultant count in Ne", "Rs/kg", "Dye charge"])
    ws.append([mock.yarns[1]["similar"], None, mock.yarns[1]["composition"], mock.yarns[1]["count"], 20, 401, "To be added"])
    ws.append(["Made-up Lyocell 40s", "Lyo 40", "Lyocell", "40s", 40, None, "Dyed yarn"])
    ws.append([mock.yarns[5]["key"], None, None, mock.yarns[5]["count"], 30, 300, "To be added"])
    path = os.path.join(os.environ.get("TMPDIR", "/tmp"), "yarn prices (made up).xlsx")
    wb.save(path)
    mock.files[os.path.basename(path)] = path
    page.click(".pg .yp-bar button.yp-upload")
    page.wait_for_selector(".scrim[data-yp=upload]")
    title = page.inner_text(".scrim[data-yp=upload]")
    page.set_input_files(".scrim[data-yp=upload] input[type=file]", path)
    page.click(".scrim[data-yp=upload] button.yp-go")
    page.wait_for_selector(".scrim[data-yp=upload] .yp-rejected", timeout=20000)
    listed = page.inner_text(".scrim[data-yp=upload] .yp-rejected")
    page.click(".scrim[data-yp=upload] button.yp-cancel")
    page.wait_for_timeout(500)
    up = {r["key"]: r for r in page.evaluate(YROWS)}
    check("Yarn prices by month (C1, Y7): Upload yarn prices · December 2025 takes the good rows (a yarn found by its similar name gets "
          "the file's price, a new yarn is added, a blank Rs/kg is Rs 1 with a ⚠) and lists the bad row by its number (\"Row 4: Composition missing\")",
          "Upload yarn prices · December 2025" in title and "Row 4: Composition missing" in listed and "2 rows taken" in listed
          and up.get(mock.yarns[1]["key"], {}).get("rate") == "401" and up.get("Made-up Lyocell 40s", {}).get("rate") == "1" and up.get("Made-up Lyocell 40s", {}).get("ph")
          and not page.errors, f"{title[:80]!r} listed {listed!r} {up.get(mock.yarns[1]['key'])} {up.get('Made-up Lyocell 40s')} {page.errors[:3]}")
    # ⋮ Export as shown: the 7 headings, in order (the page's own address writes the file)
    yarn_open(page, app, "yarn/2026-12")
    page.click(".pg .rpt[data-table='yarn-prices'] .rctool button[aria-label='More']")
    items = page.evaluate("() => [...document.querySelectorAll('.menu :is(button, wa-dropdown-item)')].map(b => b.textContent.trim())")
    with page.expect_download(timeout=120000) as dl:
        page.click(".menu :is(button, wa-dropdown-item):has-text('Export Excel, as shown')")
    got = [list(x) for x in load_workbook(io.BytesIO(open(dl.value.path(), "rb").read()), read_only=True).active.iter_rows(values_only=True)]
    head_row = next((x for x in got if x and "Composition" in [str(v) for v in x]), [])
    check("Yarn prices by month (Y3, Y8): ⋮ holds Fibre factors and Change history; Export Excel, as shown writes the 7 headings in order and every row",
          any(i.startswith("Fibre factors") for i in items) and any(i.startswith("Change history") for i in items)
          and [str(v) for v in head_row if v is not None] == ["Yarn", "Similar names", "Composition", "Count", "Resultant count in Ne", "Rs/kg", "Dye charge"]
          and len(got) - got.index(head_row) - 1 == len(mock.yarns), f"{items} {head_row} {len(got)}")
    page.click(".pg .rpt[data-table='yarn-prices'] .rctool button[aria-label='More']")
    page.click(".menu :is(button, wa-dropdown-item):has-text('Fibre factors')")
    page.wait_for_selector(".scrim[data-yp=fibre] table", timeout=20000)
    fibre = page.locator(".scrim[data-yp=fibre] table tbody tr").count()
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    check("Yarn prices by month (Y8): ⋮ Fibre factors opens today's fibre factors table in a popup", fibre >= 3 and not page.errors, f"{fibre} {page.errors[:3]}")
    page.context.close()
    # a Viewer: the figures, no boxes, no Upload / Template; no Migrate popup on an empty month
    page = tab(browser, cb, VIEWER)
    vmock = YarnMock(app, who=VIEWER).attach(page)
    yarn_open(page, app)
    v = page.evaluate("() => [document.querySelectorAll('.pg .rpt input.yp-box').length, document.querySelectorAll('.pg .yp-bar .yp-upload, .pg .yp-bar .yp-template').length]")
    vrows = page.evaluate(YROWS)
    yarn_open(page, app, "yarn/2024-03")
    page.wait_for_timeout(600)
    vpop = page.locator(".scrim[data-yp=migrate]").count()
    check("Yarn prices by month (Y5): a Viewer sees the figures, no boxes, no Upload or Template, and no Migrate popup on a month with no prices",
          v == [0, 0] and len(vrows) == len(vmock.yarns) and all(r.get("rate") for r in vrows) and vpop == 0 and not page.errors, f"{v} {len(vrows)} {[r for r in vrows if not r.get('rate')][:3]} {vpop} {page.errors[:3]}")
    page.context.close()
    # a phone: one card per yarn, the Rs/kg box on the right, nothing sideways
    page = tab(browser, cb, size=cb.PHONE)
    YarnMock(app).attach(page)
    yarn_open(page, app)
    cards = page.locator(".pg .rpt[data-table='yarn-prices'] .yp-card").count()
    boxes = page.locator(".pg .rpt[data-table='yarn-prices'] .yp-card input.yp-box[data-f=rate]").count()
    wide = page.evaluate("() => document.documentElement.scrollWidth - innerWidth")
    check("Yarn prices by month (Y4) on a phone: one card per yarn with its Rs/kg box; nothing reaches sideways",
          cards == n_all and boxes == n_all and wide <= 1 and not page.errors, f"{cards} {boxes} {wide} px {page.errors[:3]}")
    page.context.close()
