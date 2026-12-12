"""IA v3 part D (Market prices, picture 02): check_browser.py's section "market", called with one line. On an app of its
own (users and roles on: an admin and a Viewer), on the run's made-up data:
- D10: Yarn prices is one table of the yarn master on Right cost's table, its chips All · Cotton · Blends and other fibres
  counting the rows (the made-up master: 45 = 27 cotton + 18 blends and other fibres);
- D3/D10: a blend yarn's rate confirmed in Yarn prices > Blends and other fibres > Edit is sent and saved exactly as the
  Blend yarns page sent it (POST /api/blend-yarns with the page's stamp), and reads back confirmed;
- D7/D10: Yarn forecast > Fabric cost ahead shows the Budget's own figures (what POST /api/budget answers);
- D8/D10: a Viewer sees Data sources and Our mills' prices on Bring in prices, none of the three ways in, and no Bring in tab
  under Cotton prices or Exchange rates (an admin sees them all);
- Q16: the old addresses open where their pieces now live.
`cb` is check_browser itself (its App, INIT, IGNORE, DESK, PHONE)."""
import json
import os
import re
import time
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
            yarn_table(browser, app, check, cb)
            blend_edit(browser, app, check, cb)
            cost_ahead(browser, app, check, cb)
            viewer(browser, app, check, cb)
            old_addresses(browser, app, check, cb)
            browser.close()
    finally:
        app.stop()


def tab(browser, cb, who=ADMIN, size=None):
    ctx = browser.new_context(viewport=size or cb.DESK, device_scale_factor=1, extra_http_headers={"X-MS-CLIENT-PRINCIPAL-NAME": who})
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


def master_counts():
    """The made-up master file's yarns (data/Rate_Master.xlsx, Yarn_Rates): all, and cotton by its Blend."""
    from openpyxl import load_workbook
    ws = load_workbook(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "Rate_Master.xlsx"), read_only=True)["Yarn_Rates"]
    rows = list(ws.iter_rows(values_only=True))
    head = [str(x or "") for x in rows[0]]
    blends = [r[head.index("Blend")] for r in rows[1:] if r[head.index("Yarn key")] not in (None, "")]
    return len(blends), sum(1 for b in blends if re.match(r"(Cotton|Organic Cotton)", str(b or "")))


def yarn_table(browser, app, check, cb):
    t = app.api("/api/table/Yarn_Rates", who=ADMIN)
    key, blend = t["columns"].index("Yarn key"), t["columns"].index("Blend")
    rows = [r for r in t["rows"] if r[key] not in (None, "")]
    n_all, n_cot = len(rows), sum(1 for r in rows if re.match(r"(Cotton|Organic Cotton)", str(r[blend] or "")))
    page = tab(browser, cb)
    open_at(page, app, "yarn")
    got = {"all": showing(page)}
    chips = page.evaluate("() => [...document.querySelectorAll('.pg .yp-chips .chip')].map(c => c.textContent.trim())")
    for chip in ("cotton", "blends"):
        page.click(f".pg .yp-chips .chip[data-chip='{chip}']")
        page.wait_for_function("c => location.hash === '#yarn/' + c", arg=chip)
        page.wait_for_timeout(300)
        got[chip] = showing(page)
    page.evaluate("location.hash = '#yarn'")          # #yarn alone after #yarn/blends: All again
    page.wait_for_function("() => (document.querySelector(\".pg .yp-chips .chip[aria-pressed='true']\") || {}).dataset?.chip === 'all'")
    page.wait_for_timeout(300)
    got["back"] = showing(page)
    tool = page.locator(".pg .rpt[data-table='yarn-prices'] .rctool").count() == 1 and page.locator(".pg .rpt[data-table='yarn-prices'] .colside button:has-text('Columns')").count() == 1
    no_new = page.locator(".pg button:has-text('New cost'), .main .framehead button:has-text('New cost')").count() == 0
    page.context.close()
    file_all, file_cot = master_counts()
    want = {"all": (n_all, n_all), "cotton": (n_cot, n_cot), "blends": (n_all - n_cot, n_all - n_cot), "back": (n_all, n_all)}
    check(f"Market prices (D10): Yarn prices lists every yarn of the master on Right cost's table, All {n_all} = Cotton {n_cot} + Blends and other fibres "
          f"{n_all - n_cot}; the made-up master file holds 45 = 27 + 18; the chips count the same; no New cost",
          got == want and (file_all, file_cot) == (45, 27) and chips == [f"All {n_all}", f"Cotton {n_cot}", f"Blends and other fibres {n_all - n_cot}"]
          and tool and no_new and not page.errors, f"{got} want {want} file {(file_all, file_cot)} chips {chips} toolbar {tool} no New cost {no_new} {page.errors[:3]}")
    # a phone: the same table as one card per yarn, nothing sideways
    page = tab(browser, cb, size=cb.PHONE)
    open_at(page, app, "yarn")
    n_phone = showing(page)
    wide = page.evaluate("() => document.documentElement.scrollWidth - innerWidth")
    check("Market prices: Yarn prices on a phone counts the same rows and nothing reaches sideways", n_phone == (n_all, n_all) and wide <= 1 and not page.errors,
          f"{n_phone} {wide} px {page.errors[:3]}")
    page.context.close()


def blend_edit(browser, app, check, cb):
    before = app.api("/api/blend-yarns", who=ADMIN)
    y = next((x for x in before["yarns"] if not x["confirmed"] and x.get("rate")), None)
    if y is None:
        check("Market prices (D10): a blend yarn not confirmed yet to confirm", False, str(before["yarns"][:3]))
        return
    page = tab(browser, cb)
    open_at(page, app, "yarn/blends")
    page.click(".pg .yp-bar button:has-text('Edit')")
    page.wait_for_selector(".pg .yp-edit[data-edit='blends']")
    page.fill(f".pg input[aria-label='New rate, Rs a kg, {y['key']}']", str(int(y["rate"])))
    page.fill(f".pg input[aria-label='Source of the price, {y['key']}']", "market check quote")
    page.locator(f".pg input[aria-label='New rate, Rs a kg, {y['key']}']").locator("xpath=..").locator("button:has-text('Save')").click()
    page.wait_for_function("k => /saved/.test((document.querySelector('#toast') || {}).textContent || '') && (document.querySelector('#toast').textContent || '').includes(k)", arg=y["key"])
    sent = [b for u, b in page.posted if u == "blend-yarns"]
    after = app.api("/api/blend-yarns", who=ADMIN)
    now = next((x for x in after["yarns"] if x["key"] == y["key"]), {})
    check("Market prices (D10): a blend yarn's rate confirmed in Yarn prices > Blends and other fibres > Edit is sent as the Blend yarns page sent it "
          "(key, rate, source, the page's stamp) and saved: the yarn reads back confirmed at that rate, one change more",
          len(sent) == 1 and set(sent[0]) == {"key", "rate", "source", "based_on", "large_change_confirmed"} and sent[0]["based_on"] == before["stamp"]
          and sent[0]["key"] == y["key"] and float(sent[0]["rate"]) == int(y["rate"]) and sent[0]["large_change_confirmed"] is False
          and now.get("confirmed") and float(now.get("rate") or 0) == int(y["rate"]) and len(after["entries"]) == len(before["entries"]) + 1 and after["stamp"] != before["stamp"]
          and not page.errors, f"sent {sent} now {now} entries {len(before['entries'])}->{len(after['entries'])} {page.errors[:3]}")
    page.context.close()


def cost_ahead(browser, app, check, cb):
    code = next((r["code"] for r in app.costs(who=ADMIN) if r["source"] == "Purchase orders" and r.get("choices") and r.get("warp")), None)
    page = tab(browser, cb)
    open_at(page, app, "forecast/ahead")
    page.wait_for_selector(".pg #bg-codes")
    page.fill(".pg #bg-codes", code or "")
    with page.expect_response(lambda r: r.url.endswith("/api/budget") and r.request.method == "POST", timeout=120000) as got:
        page.click(".pg button:has-text('Work out')")
    page.wait_for_selector(".pg .yf-rests .notice", timeout=120000)
    body = [b for u, b in page.posted if u == "budget"][-1]
    shown = got.value.json()
    own = app.api("/api/budget", body, who=ADMIN)          # the Budget's own answer to the same question
    cur = page.inner_text(".pg .stat:has-text('Current')").replace(",", "")
    chip = page.inner_text(".pg .yf-chips .chip[aria-selected='true']") if page.locator(".pg .yf-chips .chip[aria-selected='true']").count() == 1 else ""
    check("Market prices (D10): Yarn forecast > Fabric cost ahead shows the Budget's own figures: the same request and answer, today's cost on the page",
          code and own["total"] == shown["total"] and own["rows"] == shown["rows"] and shown["total"]["current"] is not None
          and f"{shown['total']['current']:.2f}" in cur and "Fabric cost ahead" in chip and not page.errors,
          f"{code} {shown.get('total')} vs {own.get('total')} {cur!r} chip {chip!r} {page.errors[:3]}")
    page.context.close()


def viewer(browser, app, check, cb):
    def tabs(page):
        return page.evaluate("() => [...document.querySelectorAll('.main .framehead .tab')].map(t => t.textContent.trim())")
    seen = {}
    for who in (VIEWER, ADMIN):
        page = tab(browser, cb, who)
        open_at(page, app, "intake")
        page.wait_for_selector(".pg #ib-mills h2, .pg #ib-mills .ua-nopage, .pg #ib-mills .notice", timeout=60000)
        page.wait_for_function("() => !/Loading/.test((document.querySelector('.pg #ib-sources') || {}).textContent || '')")
        s = {"ways": page.locator(".pg .ib-way").count(), "sources": page.locator(".pg #ib-sources h2:has-text('Data sources')").count(),
             "source rows": page.locator(".pg #ib-sources .yf-src").count(), "mills": page.locator(".pg #ib-mills:has-text(\"Our mills' prices\")").count(),
             "sites": page.locator(".pg #ib-mills .ib-sites").count()}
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
    check("Market prices (D10): a Viewer sees Data sources and Our mills' prices (with the price sites' data) on Bring in prices, none of the three ways in, "
          "and no Bring in tab under Cotton prices or Exchange rates; an admin sees the three ways and both tabs",
          v["ways"] == 0 and v["sources"] == 1 and v["source rows"] >= 1 and v["mills"] == 1 and v["sites"] == 1
          and "Bring in prices" not in v["cotton tabs"] and "Bring in exchange rates" not in v["fx tabs"] and v["cotton-in"] == 0
          and a["ways"] == 3 and a["sources"] == 1 and "Bring in prices" in a["cotton tabs"] and "Bring in exchange rates" in a["fx tabs"] and a["cotton-in"] == 1
          and not v["errors"] and not a["errors"], json.dumps(seen)[:600])


def old_addresses(browser, app, check, cb):
    want = {"blendyarns": "#yarn/blends", "budget": "#forecast/ahead", "forecast/sources": "#intake/sources", "forecast/mills": "#intake/mills",
            "forecast/report": "#forecast/report", "forecast/settings": "#forecast/settings", "intake": "#intake"}
    got, page = {}, tab(browser, cb)
    for old, new in want.items():
        open_at(page, app, old)
        got[old] = page.evaluate("location.hash")
    open_at(page, app, "blendyarns")
    blends_on = page.evaluate("() => (document.querySelector(\".pg .yp-chips .chip[aria-pressed='true']\") || {}).dataset?.chip")
    check("Market prices (Q16): the old addresses open where their pieces now live (Blend yarns on Yarn prices' Blends chip, Budget on Fabric cost ahead, "
          "Data sources and Our mills' prices on Bring in prices)", got == want and blends_on == "blends" and not page.errors,
          f"{got} chip {blends_on} {page.errors[:3]}")
    page.context.close()
