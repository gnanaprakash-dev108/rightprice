"""Part F0's browser checks (3 Dec 2026), called from check_browser.py's section "admin" with one line: the admin's pages
under Settings and account (web/pages/admin-*.js). `cb` is check_browser itself (its App, the desktop size, the start-up
script, the console messages ignored, the "page ready" test), so this file needs nothing else from it."""
import time
import urllib.error
import urllib.request
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables


def run(data, check, cb):
    """Part F0 (3 Dec 2026): the admin's pages under Settings and account, with users and roles on. An admin finds Change
    record, Error log, Feature switches and Database health in the account menu; each draws on a computer and an iPhone 13
    with no error and nothing sideways; a switch flipped on the page shows at once, is in the change record with who did
    it, and goes back to its default. A Buyer is not offered them, and the server refuses the Buyer's request for them."""
    from playwright.sync_api import sync_playwright
    App, DESK, INIT, IGNORE, READY = cb.App, cb.DESK, cb.INIT, cb.IGNORE, cb.READY
    admin, buyer = "gp@example.com", "f0.buyer@example.com"
    app = App(data, {"RIGHTPRICE_ADMINS": admin})
    try:
        try:
            app.api("/api/users/add", {"email": buyer, "role": "Buyer", "name": "Buyer"}, who=admin)
        except Exception:  # noqa: BLE001 - already added by an earlier run on this data
            pass
        with sync_playwright() as p:
            browser = rp_ui.launch(p)

            def person(who, size=None):
                ctx = browser.new_context(**(size or {"viewport": DESK}), extra_http_headers={"X-MS-CLIENT-PRINCIPAL-NAME": who})
                ctx.add_init_script(INIT)
                page = ctx.new_page()
                page.set_default_timeout(60000)
                page.errors = []
                page.on("pageerror", lambda e: page.errors.append(str(e)))
                page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
                return page

            page = person(admin)
            page.goto(f"{app.base}/?at={time.time()}#dashboard")
            page.wait_for_function("() => typeof RPA !== 'undefined' && !!RPA.me")
            page.click("#avatar")
            page.wait_for_selector(".flyout:not([hidden])")
            menu = page.inner_text(".flyout:not([hidden])")
            check("F0 pages: an admin's account menu offers Change record, Error log, Feature switches and Database health",
                  all(w in menu for w in ("Change record", "Error log", "Feature switches", "Database health")), menu[:300])
            page.get_by_role("button", name="Feature switches").click()
            page.wait_for_function("() => /rate_limits/.test(document.querySelector('.main').textContent)")
            page.get_by_role("button", name="Switch rate_limits off").click()
            page.wait_for_function("() => /Back to default/.test(document.querySelector('.main').textContent)")
            row = page.locator(f".main {rp_ui.ROW}", has_text="rate_limits").inner_text()          # the one table (13 Dec 2026): AG Grid's row, or a phone's
            flipped = app.api("/api/flags", who=admin)["rate_limits"]
            check("F0 pages: a switch flipped on the page shows Off with who set it, and the server has it off at once",
                  "Off" in row and admin in row and flipped is False and not page.errors, f"{row!r} {flipped} {page.errors[:3]}")
            page.locator(f".main {rp_ui.ROW}", has_text="rate_limits").get_by_role("button", name="Back to default").click()
            page.wait_for_function("() => !/Back to default/.test(document.querySelector('.main').textContent)")
            page.goto(f"{app.base}/?at={time.time()}#audit")
            page.wait_for_function("() => /switched off/.test(document.querySelector('.main').textContent)")
            txt = page.inner_text(".main")
            check("F0 pages: the change record lists both flips, newest first, with who and what it was and became",
                  txt.index("back to its default") < txt.index("switched off") and admin in txt and app.api("/api/flags", who=admin)["rate_limits"] is True, txt[:300])
            page.context.close()
            for label, size in (("a computer", {"viewport": DESK}), ("an iPhone 13", p.devices["iPhone 13"])):
                page = person(admin, size)
                for addr, heading in (("audit", "Change record"), ("errors", "Error log"), ("switches", "Feature switches"), ("health", "Database health")):
                    page.goto(f"{app.base}/?at={time.time()}#{addr}")
                    page.wait_for_function(READY, arg=".main")
                    page.wait_for_timeout(300)
                    wide = page.evaluate("() => document.documentElement.scrollWidth - innerWidth")
                    txt = page.inner_text(".main")
                    good = heading in txt and wide <= 1 and not page.errors and "could not be loaded" not in txt
                    check(f"F0 pages: {heading} draws on {label}, no error, nothing sideways", good, f"{wide} px {page.errors[:3]} {txt[:120]!r}")
                page.context.close()
            page = person(admin)
            page.goto(f"{app.base}/?at={time.time()}#health")
            page.wait_for_function("() => /All well|needs a look/.test(document.querySelector('.main').textContent)")
            txt = page.inner_text(".main")
            check("F0 pages: Database health says the database, the tables and the rules, in plain words",
                  "Database" in txt and "Tables" in txt and "Database rules" in txt and "The brain" in txt, txt[:300])
            page.context.close()
            page = person(buyer)
            page.goto(f"{app.base}/?at={time.time()}#dashboard")
            page.wait_for_function("() => typeof RPA !== 'undefined' && !!RPA.me")
            page.click("#avatar")
            page.wait_for_selector(".flyout:not([hidden])")
            menu = page.inner_text(".flyout:not([hidden])")
            st = [_status(app.base + a, buyer) for a in ("/api/admin/audit", "/api/admin/errors", "/api/admin/flags")]
            check("F0 pages: a Buyer is not offered them, and the server refuses the Buyer's requests for them (403)",
                  not any(w in menu for w in ("Change record", "Error log", "Feature switches", "Database health")) and st == [403, 403, 403], f"{st} {menu[:200]!r}")
            page.context.close()
            browser.close()
    finally:
        app.stop()


def _status(url, who):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"X-MS-CLIENT-PRINCIPAL-NAME": who}), timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
