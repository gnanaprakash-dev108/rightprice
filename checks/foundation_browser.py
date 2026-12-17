"""Part F0's browser checks (3 Dec 2026), called from check_browser.py's section "admin" with one line: the admin's pages
under Settings and account (web/pages/admin-*.js). `cb` is check_browser itself (its App, the desktop size, the start-up
script, the console messages ignored, the "page ready" test), so this file needs nothing else from it."""
import re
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
            # the space rule (GP, 17 Dec 2026, "Right cost is the model for space"; cb.SPACE_RULE): at 1366 x 800 each admin page's
            # list starts at 160 px or higher, with no paragraph of more than one line between the title and it
            page, space = person(admin, {"viewport": {"width": 1366, "height": 800}}), {}
            for addr in ("audit", "switches", "health", "errors"):
                page.goto(f"{app.base}/?at={time.time()}#{addr}")
                try:          # a page that asks the server first (Health's own checks) draws its list a moment later
                    page.wait_for_function("() => [...document.querySelectorAll('.main :is(.ag-root-wrapper, table, .rpt)')].some(e => e.getClientRects().length && e.getBoundingClientRect().height > 0)", timeout=30000)
                except Exception:  # noqa: BLE001 - said by the check
                    pass
                page.wait_for_timeout(1200)
                got = page.evaluate(cb.SPACE_RULE)
                space[addr] = [got["top"] is not None and got["top"] <= 160 and not got["tall"], got]
            check("F0 pages, the space rule (GP, 17 Dec 2026): at 1366 x 800 Change record, Feature switches, Database health and Error log "
                  "each start their list at 160 px or higher, with no paragraph of more than one line between the title and it",
                  all(v[0] for v in space.values()) and not page.errors, f"{ {k: v for k, v in space.items() if not v[0]} } {page.errors[:3]}")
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

            # Users and roles (the review of 13 Dec 2026): each Web Awesome box, drop-down, tick box and button has its own
            # name for a screen reader (Web Awesome's inner box takes it from its label attribute); a rename keeps the focus on
            # its box; and the change record, opened again straight after, shows the new name (the names are read again)
            try:
                app.api("/api/users/add", {"email": admin, "role": "Admin", "name": "Gee One"}, who=admin)
            except Exception:  # noqa: BLE001 - already added by an earlier run on this data
                pass
            page = person(admin)
            page.goto(f"{app.base}/?at={time.time()}#audit")
            page.wait_for_function("e => [...document.querySelectorAll('.main [title]')].some(x => x.title === e && x.textContent === 'Gee One')", arg=admin)
            page.evaluate("location.hash = '#users'")
            page.wait_for_selector(".main .ua-page wa-input")
            named = {"name box": page.get_by_role("textbox", name=f"Name of {buyer}"), "role": page.get_by_role("combobox", name=f"Role of {buyer}"),
                     "e-mail to add": page.get_by_role("textbox", name="E-mail address"), "role to add": page.get_by_role("combobox", name="Role", exact=True),
                     "switch": page.get_by_role("button", name=f"Switch {buyer} off"), "tick box": page.get_by_role("checkbox", name=re.compile(r"^Buyer: "))}
            missing = [k for k, loc in named.items() if not loc.count()]
            box = page.get_by_role("textbox", name=f"Name of {admin}")
            box.fill("Gee Two")
            box.press("Enter")
            page.wait_for_function("e => (RPA.view && RPA.view.people || []).some(p => p.email === e && p.name === 'Gee Two')", arg=admin)
            try:
                page.wait_for_function("k => (document.activeElement && document.activeElement.dataset || {}).uaKey === k", arg=f"name|{admin}", timeout=5000)
                kept = True
            except Exception:  # noqa: BLE001 - reported below
                kept = False
            focus = page.evaluate("() => (document.activeElement || {}).tagName + ' ' + ((document.activeElement || {}).dataset || {}).uaKey")
            page.evaluate("location.hash = '#audit'")
            try:
                # who did each change: the name, the e-mail in its hover (the record's "what" also says the new name, so not that)
                page.wait_for_function("e => (w => w.length && w.every(x => x.textContent === 'Gee Two'))([...document.querySelectorAll('.main [title]')].filter(x => x.title === e))",
                                       arg=admin, timeout=10000)
                renamed = True
            except Exception:  # noqa: BLE001 - reported below
                renamed = False
            check("Users and roles: every Web Awesome control has its own name for a screen reader; a rename keeps the focus on its box; "
                  "the change record shows the new name straight after",
                  not missing and kept and renamed and not page.errors, f"missing {missing} focus {focus!r} renamed {renamed} {page.errors[:3]}")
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
