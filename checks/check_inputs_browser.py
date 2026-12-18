"""Check the inputs (GP, 16 Dec 2026, Stage 2; rules/check_inputs.py, web/pages/rightcost-item.js checkPanel), called from
check_browser.py's section "check-inputs" with one line. An app of its own with users and roles on: a made-up Buyer owns two
made-up lines (Qlty-1's choices), one quoted 15% above should-cost, one 5% above; a made-up Viewer given "See everyone's Right
cost" sees them. What GP asked to be checked: the line 15% off is marked Check first in the list (the one 5% off is not) and
the built-in view To check shows it alone; its page has the button; PPI changed in the panel shows the new should-cost at
once; Save keeps the same line and its Log names the change; Close with a reason takes it out of To check; the Viewer sees
the panel read only. With RIGHTPRICE_CHECK_SHOTS set to a folder, the pictures for GP are taken there too."""
import os
import time
import urllib.parse
import rp_ui  # noqa: E402

GP, BUYER, VIEWER = "gp@example.com", "cy.buyer@example.com", "cy.viewer@example.com"
MILL = "MU Check Inputs Mill"          # made up


def _person(browser, cb, who, dev=None, p=None):
    opts = dict(p.devices[dev]) if dev else {"viewport": {"width": 1440, "height": 900}, "device_scale_factor": 2}
    ctx = browser.new_context(**opts, extra_http_headers={"X-MS-CLIENT-PRINCIPAL-NAME": who}, service_workers="block")
    ctx.add_init_script(cb.INIT)
    page = ctx.new_page()
    page.set_default_timeout(60000)
    page.errors = []
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in cb.IGNORE) else None)
    return page


def _shot(page, name):
    d = os.environ.get("RIGHTPRICE_CHECK_SHOTS")
    if d:
        os.makedirs(d, exist_ok=True)
        page.screenshot(path=os.path.join(d, name), full_page=False)


def _view(page, name):
    page.evaluate("n => applySaved(CONFIG.modules.costs.savedSearches.find(x => x.name === n))", name)


_CB = None          # check_browser (its LOG_ROW), set by run()


def run(data, check, cb):
    global _CB
    _CB = cb
    import masters
    from playwright.sync_api import sync_playwright
    app = cb.App(data, {"RIGHTPRICE_ADMINS": GP})
    try:
        for email, role, name in ((BUYER, "Buyer", "Cy Buyer"), (VIEWER, "Viewer", "Cy Viewer")):
            try:
                app.api("/api/users/add", {"email": email, "role": role, "name": name}, who=GP)
            except Exception:  # noqa: BLE001 - already added by an earlier run on this data
                pass
        app.api("/api/users/permissions", {"changes": [{"role": "Viewer", "permission": "do:see_everyone", "allowed": True}]}, who=GP)
        should = app.api("/api/cost", masters.EXAMPLE_ROW, who=GP)["total_per_m"]
        ids = {}
        for name, f in (("hi", 1.15), ("near", 1.05)):
            row = dict(masters.EXAMPLE_ROW, Supplier=MILL, **{"Fabric code": f"MU-CHK-{name.upper()}", "Description": f"Made-up shirting {name}",
                                                               "Quoted price (Rs/m)": round(should * f, 2)})
            ids[name] = app.api("/api/list/add", row, who=BUYER)["id"]
        for _ in range(240):
            mine = {r["id"]: r for r in app.costs(who=BUYER) if r["source"] == "Fabric list" and r.get("id") in ids.values()}
            if len(mine) == 2 and all(r.get("band") != "Working it out" and r.get("should") is not None for r in mine.values()):
                break
            time.sleep(1)
        key = f"Fabric list|{ids['hi']}"
        with sync_playwright() as p:
            browser = rp_ui.launch(p)
            page = _person(browser, cb, BUYER)
            buyer(page, app, check, ids, key)
            page.context.close()
            page = _person(browser, cb, VIEWER)
            viewer(page, app, check, key)
            page.context.close()
            app.api("/api/check-inputs/close", {"key": key, "reason": None}, who=BUYER)          # to check again, for the phone's pictures
            page = _person(browser, cb, BUYER, "iPhone 13", p)
            phone(page, app, check, key)
            page.context.close()
            browser.close()
    finally:
        try:
            app.api("/api/users/permissions", {"changes": [{"role": "Viewer", "permission": "do:see_everyone", "allowed": False}]}, who=GP)
        except Exception:  # noqa: BLE001
            pass
        app.stop()


def _list(page, app):
    page.goto(f"{app.base}/?at={time.time()}#rightcost")
    page.wait_for_selector(":is(.grid :is(tbody tr, .ag-row) td .code, .rc-card .ccode)", timeout=60000)
    page.wait_for_function("() => !!CHK.data")


def buyer(page, app, check, ids, key):
    _list(page, app)
    try:
        page.wait_for_selector(".grid .chk-tag", timeout=20000)
        page.wait_for_function("() => !!document.querySelector('.grid td.rc-should b') && !!cgMemo.data")
        page.wait_for_timeout(500)
    except Exception:  # noqa: BLE001 - said by the check below
        pass
    tags = page.evaluate("""() => [...document.querySelectorAll('.grid :is(tbody tr, .ag-row)')].map(t => [(t.querySelector('td .code') || {}).textContent,
        !!t.querySelector('.chk-tag')]).filter(x => x[0])""")
    _shot(page, "list-desktop.png")
    refresh(page, check, "desktop")
    _view(page, "To check")
    page.wait_for_timeout(500)
    shown = page.evaluate("() => [filtered().map(r => r.code), (document.querySelector('.rctool .count, .main .count') || {}).textContent || '']")
    check("Check the inputs: the line 15% above should-cost is marked Check first in the list, the one 5% above is not; the built-in view "
          "To check shows it alone",
          ["MU-CHK-HI", True] in tags and ["MU-CHK-NEAR", False] in tags and shown[0] == ["MU-CHK-HI"] and not page.errors,
          f"{tags} {shown} {page.errors[:3]}")
    _shot(page, "list-to-check-desktop.png")
    page.goto(f"{app.base}/?at={time.time()}#item/{urllib.parse.quote(key)}")
    page.wait_for_selector(".dhead h1")
    page.wait_for_selector(".d-acts .chk-open")
    head = page.locator(".dicons button[aria-label='Check the inputs']").count()
    _shot(page, "fabric-page-button-desktop.png")
    page.click(".d-acts .chk-open")
    page.wait_for_selector(".chk-panel .chk-res .chk-fig b")
    page.wait_for_function("() => !!(state.check && state.check.line)")
    ppi = float(page.input_value("#chk-ppi"))
    want = app.api("/api/cost", dict(app.api("/api/costs?key=" + urllib.parse.quote(key), who=BUYER)["rows"][0]["choices"], PPI=ppi - 4), who=BUYER)["total_per_m"]
    page.fill("#chk-ppi", f"{ppi - 4:g}")
    page.wait_for_selector(".chk-panel .chk-new b")
    page.wait_for_function("w => document.querySelector('.chk-panel .chk-new b').textContent.includes(w)", arg=f"{want:,.2f}")
    new_fig = page.inner_text(".chk-panel .chk-new b")
    ne = page.inner_text(".chk-panel .chk-ne >> nth=0")
    check("Check the inputs: the fabric page has the button (Item tab and the head's actions); PPI changed in the panel shows the new "
          "should-cost at once (as New cost gives it) and the count the costing reads",
          head == 1 and f"{want:,.2f}" in new_fig and "Ne" in ne and not page.errors, f"{head} {new_fig!r} {want} {ne!r} {page.errors[:3]}")
    _shot(page, "panel-change-desktop.png")
    page.click(".chk-panel .chk-save")
    page.wait_for_function("() => /Saved: should-cost/.test((document.querySelector('#toast') || {}).textContent || '')")
    toast = page.inner_text("#toast")
    fig = f"{want:,.2f}"
    page.wait_for_function("f => [...document.querySelectorAll('.form2 .f')].some(e => /Should-cost Rs\\/m/.test(e.textContent) && e.textContent.includes(f))", arg=fig)
    same = [r for r in app.costs(who=BUYER) if r["source"] == "Fabric list"]
    page.click(".main .tabs .tab:has-text('Log')")
    page.wait_for_function(_CB.LOG_ROW, arg=["PPI", f"{ppi:g}", f"{ppi - 4:g}"])          # GP, 18 Dec 2026: the WFX-style Log table
    rows = page.evaluate("() => [...document.querySelectorAll('.main table.lg tbody tr')].map(t => [...t.cells].map(c => c.textContent))")
    log = " | ".join(" · ".join(x) for x in rows)
    ppi_row = next((x for x in rows if x[3] == "PPI"), [])
    cost_row = next((x for x in rows if x[3] == "Should-cost Rs/m"), [])
    check("Check the inputs: the Log tab is a table as GP's WFX log (When · Action · Changed by · Field · From · To · Where): PPI's row and the "
          "should-cost's row (was → now) say Check the inputs, and the line's Created row is the oldest",
          ppi_row[1:3] == ["Changed", "Cy Buyer"] and ppi_row[6] == "Check the inputs" and cost_row and cost_row[6] == "Check the inputs"
          and abs(float(cost_row[5].replace(",", "")) - want) < 0.006 and rows[-1][1] == "Created" and not page.errors,
          f"{rows[:6]} {page.errors[:3]}")
    _shot(page, "log-desktop.png")
    page.click(".lg-seg button:has-text('Status')")
    only = page.evaluate("() => [...document.querySelectorAll('.main table.lg tbody tr')].map(t => t.querySelector('.lg-field').textContent)")
    check("Check the inputs: the Log's Status switch shows only status and remarks rows (or says none yet)",
          all("Status" in f or "Remarks" in f for f in only) and not page.errors, str(only))
    page.click(".lg-seg button:has-text('All')")
    check("Check the inputs: Save keeps the same line (no new one), the page shows the new figure without a reload, and its Log names the "
          "change as made in Check the inputs",
          "→" in toast and fig in toast and len(same) == 2 and any(r["id"] == ids["hi"] for r in same) and "Check the inputs" in log
          and urllib.parse.unquote(page.url).endswith(key) and not page.errors, f"{toast!r} {len(same)} {log[:200]!r} {page.errors[:3]}")
    page.click(".main .tabs .tab:has-text('Item')")          # the panel stays open on the Item tab
    page.wait_for_selector(".chk-panel .chk-reason")
    page.select_option(".chk-panel .chk-reason", "Mill is high")
    page.click(".chk-panel .chk-close")
    page.wait_for_function("() => /Closed: Mill is high/.test((document.querySelector('.chk-panel .chk-line') || {}).textContent || '')")
    _list(page, app)
    _view(page, "To check")
    page.wait_for_timeout(500)
    left = page.evaluate("() => filtered().map(r => r.code)")
    marks = app.api("/api/check-inputs", who=BUYER)
    check("Check the inputs: Close with a reason (Mill is high) takes the line out of To check (0 records) and marks it closed",
          left == [] and key not in marks["to_check"] and (marks["closed"].get(key) or {}).get("reason") == "Mill is high" and not page.errors,
          f"{left} {marks} {page.errors[:3]}")


def viewer(page, app, check, key):
    page.goto(f"{app.base}/?at={time.time()}#item/{urllib.parse.quote(key)}")
    page.wait_for_selector(".dhead h1")
    page.click(".d-acts .chk-open")
    page.wait_for_function("() => !!(state.check && state.check.line)")
    page.wait_for_selector(".chk-panel #chk-ppi")
    ro = page.evaluate("""() => [document.querySelector('#chk-ppi').disabled, !!document.querySelector('.chk-panel .chk-save'),
        !!document.querySelector('.chk-panel .chk-close'), document.querySelector('.chk-panel .chk-line').textContent]""")
    check("Check the inputs: a Viewer who sees everyone's lines but does not own this one sees the panel read only (no Save, no Close)",
          ro[0] is True and ro[1] is False and ro[2] is False and not page.errors, f"{ro} {page.errors[:3]}")


def phone(page, app, check, key):
    _list(page, app)
    page.wait_for_selector(".rc-card .chk-tag")
    _shot(page, "list-phone.png")
    refresh(page, check, "phone")
    page.goto(f"{app.base}/?at={time.time()}#item/{urllib.parse.quote(key)}")
    page.wait_for_selector(".dhead h1")
    page.click(".d-acts .chk-open")
    page.wait_for_selector(".chk-panel .chk-res .chk-fig b")
    ppi = float(page.input_value("#chk-ppi"))
    page.fill("#chk-ppi", f"{ppi - 4:g}")
    page.wait_for_function("() => { const b = document.querySelectorAll('.chk-panel .chk-fig b'); return b.length === 2 && b[0].textContent !== b[1].textContent; }")
    w = page.evaluate("() => [document.querySelector('.chk-panel').getBoundingClientRect().width, innerWidth, document.documentElement.scrollWidth]")
    page.evaluate("() => document.querySelector('.chk-panel').scrollIntoView()")
    _shot(page, "panel-change-phone.png")
    check("Check the inputs on a phone (iPhone 13): the marker on the card; the panel full width with no sideways scroll",
          w[0] >= w[1] - 40 and w[2] <= w[1] and not page.errors, f"{w} {page.errors[:3]}")
    page.click(".main .tabs .tab:has-text('Log')")          # GP, 18 Dec 2026: the Log as one short card a change on a phone
    page.wait_for_selector(".main table.lg tbody tr")
    page.evaluate("() => window.scrollTo(0, 0)")
    lw = page.evaluate("""() => [[...document.querySelectorAll('.main table.lg tbody tr')].every(t => t.getBoundingClientRect().width <= innerWidth),
        document.documentElement.scrollWidth, innerWidth, getComputedStyle(document.querySelector('.main table.lg thead')).display]""")
    _shot(page, "log-phone.png")
    check("Check the inputs on a phone: the Log is one card a change (no table head), with no sideways scroll",
          lw[0] and lw[1] <= lw[2] and lw[3] == "none" and not page.errors, f"{lw} {page.errors[:3]}")


def refresh(page, check, where):
    """GP, 17 Dec 2026: the refresh button by the count says the figures are up to date and, clicked, recalculates them now
    (POST /api/costs/recalculate) and says so; nothing moves when nothing changed."""
    b = page.locator("button.rc-refresh").first
    tip = b.get_attribute("aria-label")
    before = page.evaluate("() => state.rows.filter(r => r.source === 'Fabric list').map(r => [r.id, r.should])")
    b.click()
    page.wait_for_function("() => /Recalculat/.test((document.querySelector('#toast') || {}).textContent || '') && !state.recalcing")
    toast = page.inner_text("#toast")
    after = page.evaluate("() => state.rows.filter(r => r.source === 'Fabric list').map(r => [r.id, r.should])")
    _shot(page, f"refresh-{where}.png")
    check(f"Refresh button ({where}): beside the count it says the figures are up to date; a click recalculates, says so, and moves "
          "nothing when nothing changed",
          tip == "Figures are up to date. Click to recalculate now" and "Recalculated" in toast and sorted(before) == sorted(after)
          and not page.errors, f"{tip!r} {toast!r} {page.errors[:3]}")
