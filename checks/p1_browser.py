"""Part P1's browser checks (GP's decision of 4 Dec 2026: "figures a buyer can trust in a meeting"), called from
check_browser.py's section "p1" with one line, on a computer and an iPhone 13: a supplier written SAP's way shown by its one
name; the one cost basis (should-cost + freight) labelled on the list and the fabric's page; a tile that opens exactly the rows
behind its figure; an older quote said as one; the quotes compared with no false Lowest, the rival not counted named with
why; and Meeting sheet and Club orders lighting Right cost in the side panel and the phone's bar. `cb` is check_browser itself
(its App, the desktop size, the start-up script, the console messages ignored), so this file needs nothing else from it.

The quotes are made up here (made-up mills and codes, under names of their own so no other part meets them), uploaded through
the Calculator as a buyer does; the SAP spelling is one of the made-up purchases' mills (checks/fixtures/made_up.py)."""
import re
import time
import urllib.request

from checks import negotiate_browser as nb
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

MILL_X, MILL_Y = "MU P1 Browser Looms", "MU P1 Browser Slip"
G4 = dict(EPI=152, PPI=102)


def setup(app, cb):
    import masters
    base = dict(masters.EXAMPLE_ROW)
    sap = cb.made_up.MILLS[1]                   # "1290002    TUNGA COTTON MILLS", as SAP writes it

    def row(code, mill, price, metres, g):
        return dict(base, **{"Fabric code": code, "Supplier": mill, "Quoted price (Rs/m)": price, "Order quantity (m)": metres}, **g)
    up = [nb._upload(app, "p1b_sap.xlsx", [row("P1BSAP1", sap, 231, 800, dict(EPI=126, PPI=74))], sap),
          nb._upload(app, "p1b_x.xlsx", [row("P1BX1", MILL_X, 262, 700, G4)], MILL_X),
          nb._upload(app, "p1b_y.xlsx", [row("P1BY1", MILL_Y, 20, 700, G4)], MILL_Y),
          nb._upload(app, "p1b_x2.xlsx", [row("P1BX1", MILL_X, 258, 650, G4)], MILL_X)]           # MILL_X's latest: the first is older
    for _ in range(300):
        rows = [r for r in app.costs() if r["source"] == "Fabric list" and r.get("upload_id") in up]
        if len(rows) == 4 and not any(r.get("band") == "Working it out" for r in rows):
            return sap, sorted(rows, key=lambda r: int(r["id"]))
        time.sleep(1)
    raise RuntimeError(f"the made-up quotes were not costed: {up}")


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    App, DESK, INIT, IGNORE = cb.App, cb.DESK, cb.INIT, cb.IGNORE
    app = App(data)
    try:
        sap, rows = setup(app, cb)
        by = {(r["code"], r["price"]): r for r in rows}
        rs, x_old, x_new = by[("P1BSAP1", 231.0)], by[("P1BX1", 262.0)], by[("P1BX1", 258.0)]
        q = lambda k: urllib.request.quote(k, safe="")
        key = lambda r: f"Fabric list|{r['id']}"
        kpis = app.api("/api/calculator")["kpis"]
        lad = app.api("/api/walkaway?key=" + q(key(x_new)))["rows"][0]
        qx = app.api("/api/costs/quotes?key=" + q(key(x_new)))
        with sync_playwright() as p:
            browser = rp_ui.launch(p)

            def person(size=None):
                ctx = browser.new_context(**(size or {"viewport": DESK}))
                ctx.add_init_script(INIT)
                page = ctx.new_page()
                page.set_default_timeout(60000)
                page.errors = []
                page.on("pageerror", lambda e: page.errors.append(str(e)))
                page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
                return page

            def go(page, hash_, ready):
                page.goto(f"{app.base}/?at={time.time()}#{hash_}")
                page.wait_for_selector(ready)
                page.wait_for_timeout(300)

            wide = "() => document.documentElement.scrollWidth - innerWidth"
            lit = "() => [...document.querySelectorAll('.rail .item.active')].map(b => b.dataset.id)"
            for dev in ("desktop", "iPhone 13"):
                page = person(None if dev == "desktop" else p.devices["iPhone 13"])
                # ------------------------------------------------------------ one mill, one record; the one basis
                go(page, "item/" + q(key(rs)), ".dtabs")
                txt = page.inner_text(".main")
                fr = rs["basis_label"] == "should-cost + freight"         # the lane's freight set, or not (then should-cost alone, said so)
                got = {"name": rs["supplier"] in txt, "no vendor no.": "1290002" not in txt, "basis row": ("Should-cost + freight Rs/m" in txt) == fr,
                       "against": f"Against {rs['basis_label']}" in txt, "wide": page.evaluate(wide)}
                check(f"P1 on {dev}: a quote whose supplier is written SAP's way shows the mill's one name (no vendor number, no run of spaces), "
                      "and its basis (Should-cost + freight Rs/m where freight is set) labelled beside the gap against it",
                      all(v is True for k_, v in got.items() if k_ != "wide") and got["wide"] <= 1 and not page.errors,
                      f"{rs['supplier']!r} {rs['basis_label']!r} {got} {page.errors[:3]}")
                go(page, "item/" + q(key(x_old)), ".dtabs")
                check(f"P1 on {dev}: an older quote says so: \"Older quote, replaced by Rs 258.00 on ...\"",
                      re.search(r"Older quote, replaced by Rs 258\.00 on ", page.inner_text(".main")) is not None and not page.errors, str(page.errors[:3]))
                # ------------------------------------------------------------ the quotes compared, the rival not counted
                go(page, "item/" + q(key(x_new)), ".dtabs")
                page.click(".dtabs .tab:has-text('Negotiation')")
                page.wait_for_selector(".ng-card .ng-ladder")
                page.wait_for_selector(".ng-rival")
                ng = page.inner_text(".main")
                check(f"P1 on {dev}: the Negotiation tab names the cheaper rival not counted, with why (\"Rival offers Rs 20.00 (not counted: ...)\"), "
                      "once (the cold review of PR 68), and the walk-away says no other quote the tool is sure of",
                      "Rival offers Rs 20.00" in page.inner_text(".ng-rival") and "(not counted: " in page.inner_text(".ng-rival") and MILL_Y in page.inner_text(".ng-rival")
                      and page.inner_text(".ng-card").count("Rival offers") == 1
                      and lad["walk_from"]["kind"] == "usual range" and "No other mill quotes this construction" not in ng and page.evaluate(wide) <= 1 and not page.errors,
                      f"{page.inner_text('.ng-rival')!r} {page.errors[:3]}")
                page.wait_for_selector(".qside .qsummary")            # every mill's quote, on the same tab (part P2)
                qtxt = page.inner_text(".qsummary").replace("\n", " ")
                check(f"P1 on {dev}: the quotes compared: no Lowest badge on the one quote that counts; the summary says no other quote the tool is "
                      "sure of, and how many unsure quotes from how many mills are set aside below",
                      qx["lowest"] is None and page.locator(".p2tag.ok", has_text="Lowest").count() == 0 and qx["summary"] in qtxt
                      and page.locator(".qgrid-apart").count() == 1 and not page.errors, f"{qtxt[:300]!r} {page.errors[:3]}")
                # ------------------------------------------------------------ the list's "In the totals" filter: the rows behind a figure
                # (IA v3 part G3: the tiles over the list are gone; the filter that each tile opened stays in the Filters drawer)
                go(page, "rightcost", ".main .tabs .tab")
                page.wait_for_function("() => CALC.data && CALC.data.kpis && CALC.data.kpis.tile && CALC.data.kpis.tile.quoted && state.rows.length")
                page.evaluate("() => { state.filters = { tally: CALC.data.kpis.tile.quoted.slice() }; state.saved = 'Default'; render(); }")
                page.wait_for_function("() => state.filters && state.filters.tally && document.querySelector('.count')")
                page.wait_for_timeout(400)
                cnt = page.locator(".count").first.inner_text()
                n = int(re.sub(r"[^0-9]", "", cnt.split("of")[-1]) or 0) if "of" in cnt else (1 if cnt.startswith("1 record") else -1)
                check(f"P1 on {dev}: the list's \"In the totals\" filter on the current quotes' words gives exactly the rows behind that figure ({kpis['quoted']})",
                      n == kpis["quoted"] and page.evaluate(wide) <= 1 and not page.errors, f"{cnt!r} vs {kpis['quoted']} {page.errors[:3]}")
                # ------------------------------------------------------------ the side panel lights Right cost
                go(page, "meeting/" + q(rs["mill"]), ".ng-fab")
                on_meeting, sheet = page.evaluate(lit), page.inner_text(".main")
                go(page, "club", ".main h1, .main h2")
                on_club = page.evaluate(lit)
                check(f"P1 on {dev}: Meeting sheet and Club orders light Right cost in the side panel ({'the phone bar' if dev != 'desktop' else 'the panel'}); "
                      "the SAP-written mill's sheet opens under its one name",
                      on_meeting == ["costs"] and on_club == ["costs"] and rs["supplier"] in sheet and "1290002" not in sheet and not page.errors,
                      f"{on_meeting} {on_club} {page.errors[:3]}")
                page.context.close()
            browser.close()
    finally:
        app.stop()
