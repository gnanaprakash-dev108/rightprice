"""Part P2's browser checks (the gap study's rows 7 to 16, 4 Dec 2026), called from check_browser.py's section "p2" with one
line: a fabric's cost lines and the spec GSM, every mill's quote side by side, the one confirm box, the skip link, the cost-group
columns, each mill against its own band (the Supplier list and Home), the rates' "Last saved" and going back to a version, and
the allowance hints, on a computer and an iPhone 13. An app of its own with user roles on (an admin), on the purchases the run's
setup loaded and two made-up quotes added here. `cb` is check_browser itself (its App, the desktop size, the start-up script,
the console messages ignored), so this file needs nothing else from it."""
import json
import os
import re
import time
import urllib.parse
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

ADMIN = "gp@example.com"
CODE = "P2-BROWSER-01"


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    App, DESK, INIT, IGNORE = cb.App, cb.DESK, cb.INIT, cb.IGNORE
    app = App(data, {"RIGHTPRICE_ADMINS": ADMIN})
    try:
        api = lambda path, body=None, method=None: app.api(path, body, who=ADMIN, method=method)
        meta = api("/api/meta")
        ex = dict(meta["example"], **{"Fabric code": CODE})
        ka = "Fabric list|" + api("/api/list/add", dict(ex, Supplier="Made Up Mill Larkspur", **{"Quoted price (Rs/m)": 215, "GSM on the spec sheet": 130}))["id"]
        kb = "Fabric list|" + api("/api/list/add", dict(ex, Supplier="Made Up Mill Quillon", **{"Quoted price (Rs/m)": 199}))["id"]
        q = lambda k: urllib.parse.quote(k, safe="")
        for _ in range(240):            # the quotes costed in the background first
            rows = [api("/api/costs?key=" + q(k))["rows"] for k in (ka, kb)]
            if all(r and r[0].get("should") is not None and r[0].get("band") != "Working it out" for r in rows):
                break
            time.sleep(1)
        lines = api("/api/costs/lines?key=" + q(ka))
        quotes = api("/api/costs/quotes?key=" + q(ka))
        api("/api/negotiations/event", {"key": ka, "kind": "Our counter", "price": 190, "date": "2026-11-23"})
        with sync_playwright() as p:
            browser = rp_ui.launch(p)

            def person(size=None):
                ctx = browser.new_context(**(size or {"viewport": DESK}), extra_http_headers={"X-MS-CLIENT-PRINCIPAL-NAME": ADMIN})
                ctx.add_init_script(INIT)
                page = ctx.new_page()
                page.set_default_timeout(60000)
                page.errors = []
                page.on("pageerror", lambda e: page.errors.append(str(e)))
                page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
                return page

            wide = lambda page: page.evaluate("() => document.documentElement.scrollWidth - innerWidth")

            def fabric(page, tab, wait):
                page.goto(f"{app.base}/?at={time.time()}#item/{q(ka)}")
                page.wait_for_selector(".dtabs")
                page.locator(".dtabs .tab", has_text=tab).click()
                page.wait_for_selector(wait)
                page.wait_for_timeout(200)

            # ------------------------------------------------------------ a computer
            page = person()
            page.goto(f"{app.base}/?at={time.time()}#rightcost")
            page.wait_for_selector("#rail .item")
            page.keyboard.press("Tab")
            skip = page.evaluate("() => { const a = document.activeElement; return a && a.id === 'skip' ? a.getBoundingClientRect().top : null; }")
            page.keyboard.press("Enter")
            page.wait_for_timeout(100)
            on_main = page.evaluate("() => document.activeElement && document.activeElement.id === 'main'")
            check("P2 skip link: the first Tab reaches \"Skip to the page\", shown over the rail; Enter puts the keyboard on the page and "
                  "leaves the address alone", skip is not None and skip >= 0 and on_main and page.url.endswith("#rightcost") and not page.errors,
                  f"{skip} {on_main} {page.url} {page.errors[:3]}")

            fabric(page, "Costing", ".clines .cl")
            shown = page.locator(".clines .cl").count()
            want = sum(len(b["lines"]) for b in lines["lines"])
            txt = page.inner_text(".clines")
            check("P2 cost lines: under the cost groups (still drawn as before) every line with how it is worked out, Rs a metre and its share, "
                  "the should-cost they add to, the price a kilo, the GSM beside the spec typed (130: a warning) and the yarn a metre",
                  shown == want and page.locator(".buckets .bk").count() >= 5 and f"{lines['total']:,.2f}" in txt and "Should-cost a kilo" in txt
                  and "Yarn a metre" in txt and page.locator(".clines .gsmnote").is_visible() and "Check the EPI, PPI" in txt
                  and all(page.locator(".clines .cl .how").nth(i).inner_text().strip() for i in range(shown)) and not page.errors,
                  f"{shown} of {want} {page.errors[:3]}")

            fabric(page, "Negotiation", ".qside .qcard")
            cards = page.locator(".qside .qcard")
            low = page.locator(".qside .qcard.low")
            check("P2 quotes side by side: a card for each mill's latest quote of the code and its Items group, the lowest marked once (the lowest "
                  "the tool is sure of), this quote marked",
                  cards.count() == len(quotes["quotes"]) and low.count() == (1 if quotes["lowest"] else 0)
                  and (not quotes["lowest"] or quotes["lowest"]["mill"] in low.inner_text()) and page.locator(".qside .qcard.this").count() == 1 and not page.errors,
                  f"{cards.count()} {json.dumps(quotes['lowest'])} {page.errors[:3]}")
            # the review of 3394deb: the quote as the mill wrote it with its unit and terms; the label of the basis used; never a
            # minus "above the lowest"
            texts = [cards.nth(i).inner_text() for i in range(cards.count())]
            written = [x["written_words"] for x in quotes["quotes"] if x.get("written_words")]
            check("P2 quotes side by side: the quote as the mill wrote it with its unit and terms (\"Rs 215 a metre, ...\"), the quote's label as the "
                  "price basis used, and no quote \"above the lowest\" by a minus figure",
                  written and all(any(w in t for t in texts) for w in written) and all(" a metre" in w or " a kg" in w for w in written)
                  and all(x["price_label"] in " ".join(texts) for x in quotes["quotes"])
                  and not any(re.search(r"Above the lowest\s*Rs\s*[−-]", t) for t in texts) and not page.errors,
                  f"{written[:3]} {texts[:1]}")

            # the one confirm box: Escape and Cancel keep the step, the action's own button removes it
            page.wait_for_selector(".steps .btn.rm")
            page.locator(".steps .btn.rm").first.click()
            page.wait_for_selector(".scrim.confirm")
            focus = page.evaluate("() => document.activeElement && document.activeElement.textContent")
            role = rp_ui.role(page, rp_ui.CONFIRM + " .dialog")
            page.keyboard.press("Escape")
            page.wait_for_timeout(150)
            gone = page.locator(".scrim.confirm").count() == 0
            kept = len((api("/api/negotiations")["items"].get(ka) or {}).get("events") or [])
            page.locator(".steps .btn.rm").first.click()
            page.locator(".scrim.confirm").get_by_role("button", name="Remove").click()
            page.wait_for_function("() => !document.querySelector('.steps .btn.rm')")
            left = len((api("/api/negotiations")["items"].get(ka) or {}).get("events") or [])
            check("P2 one confirm box: removing a tracker step asks first (Cancel has the focus, so Enter does not confirm by accident); "
                  "Escape keeps the step; the box's Remove removes it",
                  focus == "Cancel" and role == "alertdialog" and gone and kept == 1 and left == 0 and not page.errors, f"{focus} {role} {gone} {kept} {left} {page.errors[:3]}")

            # the cost-group columns: IA v3 part G9, the Costing view shows the eight from the start, filled from the server
            page.goto(f"{app.base}/?at={time.time()}#rightcost")
            page.wait_for_selector(".grid.rc :is(tbody tr, .ag-row)")
            first_head = page.locator(".grid.rc :is(thead th, .ag-header-cell)[data-col=cg0]").count()
            groups = api("/api/costs/groups")["rows"]
            want_yarn = f"{groups[ka][0]:,.2f}"
            page.wait_for_function("t => [...document.querySelectorAll('.grid.rc :is(tbody, .ag-grid-viewport)')].some(b => b.textContent.includes(t))", arg=want_yarn)
            check("P2 cost-group columns: Right cost's Costing view shows the cost groups (Yarn first), filled from the server for every quote (IA v3 part G9)",
                  first_head == 1 and not page.errors, f"{first_head} {want_yarn} {page.errors[:3]}")

            # each mill against its own band: the Supplier list and Home
            sup = api("/api/suppliers")["suppliers"]
            banded = [s for s in sup if s.get("band_hi") is not None and s.get("gap") is not None and (s.get("bought") or s.get("quoted"))]
            page.goto(f"{app.base}/?at={time.time()}#suppliers")
            page.wait_for_selector(".suptab :is(tbody, .ag-row) td[data-col=name] .code")          # part F3-C: Right cost's table (a skeleton row is no mill)
            bars = page.locator(".suptab .bandbar")
            above = page.locator(".suptab .bandbar.above").count()
            check("P2 Supplier list: a bar for each mill's gap against its own band, red above it, with the same in words",
                  bars.count() == len(banded) and above == sum(1 for s in banded if s["against"] == "above")
                  and all("band" in bars.nth(i).inner_text() for i in range(min(3, bars.count()))) and wide(page) <= 1 and not page.errors,
                  f"{bars.count()} {len(banded)} {above} {page.errors[:3]}")
            page.goto(f"{app.base}/?at={time.time()}#dashboard")
            page.wait_for_selector(".bandcard .bm-row")
            rail = page.locator("#rail").bounding_box()
            check("P2 Home: the five mills furthest above their own band, as bars, with All mills; the side panel as it was",
                  page.locator(".bandcard .bm-row").count() == min(5, len([s for s in sup if s.get("band_hi") is not None and s.get("gap") is not None]))
                  and page.locator(".bandcard a[href='#suppliers']").count() == 1 and rail and rail["width"] > 40 and wide(page) <= 1 and not page.errors,
                  f"{page.locator('.bandcard .bm-row').count()} {rail} {page.errors[:3]}")
            # the review of 3394deb: while the verdicts are being worked out Home asks again every 3 s, and stops once another page
            # is opened (the suppliers' answer made "not ready" here, so it would ask for ever)
            asked = []
            not_ready = lambda route: route.fulfill(status=200, content_type="application/json",
                                                    body=json.dumps({"ready": False, "updating": True, "suppliers": [], "zloi_only": [], "freight": None}))
            page.route("**/api/suppliers*", not_ready)
            page.on("request", lambda r: asked.append(time.monotonic()) if "/api/suppliers" in r.url else None)
            page.clock.install()            # Home's 3 s asking again on a clock the check moves on, not waited for (10 Dec 2026)
            page.goto(f"{app.base}/?at={time.time()}#dashboard")
            page.wait_for_selector(".bandcard")
            for _ in range(2):              # two rounds of 3.5 s: each asks again (the request seen within 5 s)
                n_ = len(asked)
                page.clock.fast_forward(3500)
                end_ = time.time() + 5
                while len(asked) == n_ and time.time() < end_:
                    page.wait_for_timeout(25)
            on_home = len(asked)
            page.evaluate("location.hash = '#rates'")
            page.wait_for_selector(".ratesaved .savedby")
            page.wait_for_timeout(500)          # an ask already on its way when Home was left is not counted
            left_at = time.monotonic()
            page.clock.fast_forward(8000)
            page.wait_for_timeout(500)          # an ask the 8 s moved on would start now
            after = [t for t in asked if t > left_at]
            page.unroute("**/api/suppliers*")
            check("P2 Home: while the verdicts are worked out the mills' card asks again every 3 s, and stops asking once another page is opened",
                  on_home >= 2 and not after and not page.errors, f"{on_home} on Home, {len(after)} after leaving {page.errors[:3]}")

            # the rates: who saved them and when; going back, confirmed, as a new version; the allowance hints. A yarn rate raised
            # first (by the admin, as on Rate tables), so the version before it differs; going back puts the rates as they were
            t0 = api("/api/cost", meta["example"])["total_per_m"]
            yr = api("/api/table/Yarn_Rates")
            i_rate, warp = yr["columns"].index("Rate Rs/kg"), meta["example"]["Warp yarn"]
            api("/api/table/Yarn_Rates", {"columns": yr["columns"], "rows": [[*r[:i_rate], float(r[i_rate]) + 10, *r[i_rate + 1:]] if r[0] == warp else r
                                                                             for r in yr["rows"]], "base_version": yr["rate_version"]}, method="PUT")
            v0 = api("/api/rates/versions")
            page.goto(f"{app.base}/?at={time.time()}#rates")
            page.wait_for_selector(".ratesaved .savedby")
            said = page.inner_text(".ratesaved .savedby")
            plain = page.evaluate("document.querySelector('.ratesaved').textContent")      # the earlier versions' fold too, closed
            check("P2 rates: the saved line and the earlier versions are in plain words (no tool name such as rate_versions)",
                  "rate_versions" not in plain and "Saved " in plain, plain[:300])
            # Dec 11 E: Class_Defaults is on the Rate card's one sheet (its card Overhead, margin, weaving wastage); its hints behind the ⓘ by its heading
            page.locator(".pg .rs-table[data-sheet='Class_Defaults'] .rs-cardhead .rs-info").click()
            page.wait_for_selector(".pg .rs-table[data-sheet='Class_Defaults'] .rs-cardhead .hints")
            hints = page.inner_text(".pg .rs-table[data-sheet='Class_Defaults'] .rs-cardhead .hints")
            # GP, 17 Dec 2026: the line says "Saved 15 Dec 2026, 12:39 AM by <who>" only; the change note is in Versions
            note = page.evaluate("(e => e ? e.textContent : '')(document.querySelector('.ratesaved .verlist li.inuse'))")
            check("P2 rates: \"Saved <day, year>, <time> by <who>\" under the title, nothing more (the change note in Versions, beside the "
                  "version in use), and under Crimp, wastage, overhead and margin what each allowance is worked on",
                  re.fullmatch(r"Saved \d{1,2} [A-Z][a-z]{2} \d{4}, \d{1,2}:\d{2} [AP]M by " + re.escape(ADMIN), said.strip()) is not None
                  and v0["in_use"]["reason"] and v0["in_use"]["reason"].split(":")[0] in note and v0["in_use"]["reason"].split(":")[0] not in said and "On the base, the wastages and overhead" in hints
                  and "Process wastage" in hints and not page.errors, f"{said!r} {hints[:200]!r} {page.errors[:3]}")
            target = next((v for v in v0["earlier"] if not v["same_as_in_use"]), None)
            if target:
                page.locator(".pg [data-act='versions']").first.click()          # Versions opens the list (GP, 17 Dec 2026: the note lives there)
                row = page.locator(f".verlist li[data-version='{target['id']}']")
                row.get_by_role("button", name="Go back to this version").click()
                page.wait_for_selector(".scrim.confirm")
                page.locator(".scrim.confirm").get_by_role("button", name="Cancel").click()
                page.wait_for_timeout(150)
                same = api("/api/rates/versions")["in_use"]["id"] == v0["in_use"]["id"]
                row = page.locator(f".verlist li[data-version='{target['id']}']")
                row.get_by_role("button", name="Go back to this version").click()
                page.locator(".scrim.confirm").get_by_role("button", name="Go back to this version").click()
                page.wait_for_function("() => /Gone back to version/.test((document.querySelector('.ratesaved .verlist li.inuse') || {}).textContent || '')")
                v1 = api("/api/rates/versions")
                audit = api("/api/admin/audit?entity=rate_version&limit=1")["rows"][0]
                t2 = api("/api/cost", meta["example"])["total_per_m"]
                check("P2 rates: an admin's Go back to this version asks first (Cancel changes nothing), then makes that version the rates in use "
                      "as a new version, the one before kept, in the change record with who; the example fabric costs what it did before the yarn was raised",
                      same and v1["in_use"]["id"] == v0["in_use"]["id"] + 1 and f"Gone back to version {target['id']}" in v1["in_use"]["reason"]
                      and audit["who"] == ADMIN and audit["after"]["copy_of"] == target["id"] and abs(t2 - t0) < 1e-9 and not page.errors,
                      f"{same} {v1['in_use']} {page.errors[:3]}")
            else:
                check("P2 rates: going back (no earlier version that differs on this data)", True)
            page.goto(f"{app.base}/?at={time.time()}#settings")
            page.locator(".pg .rs-table[data-sheet='Settings'] .rs-cardhead .rs-info").click()
            page.wait_for_selector(".pg .rs-table[data-sheet='Settings'] .rs-cardhead .hints")
            general_ = page.inner_text(".pg .rs-table[data-sheet='Settings']")
            check("P2 Calculation settings: by Settings (its ⓘ) the method setting Overhead on; \"PPI is\" and Finishing shrinkage are no longer "
                  "settings (GP, 16 Dec 2026: dropped): neither in the sheet nor in its ⓘ",
                  (lambda t: "Overhead on" in t and "PPI is" not in t and "Greige" not in t and "shrinkage" not in t)(page.inner_text(".pg .rs-table[data-sheet='Settings'] .rs-cardhead .hints"))
                  and "PPI is" not in general_ and "Finishing shrinkage" not in general_ and not page.errors, page.errors[:3])
            # rate card by month (GP, 18 Dec 2026): the switch Rates for older costings, a drop-down of its two choices at Today's standard
            month_row = page.evaluate("""() => { const t = document.querySelector(".pg .rs-table[data-sheet='Settings']");
              const tr = [...t.querySelectorAll('tr')].find(r => r.textContent.includes('Rates for older costings'));
              const sel = tr && tr.querySelector('select');
              return tr ? { value: sel ? sel.value : tr.textContent, options: sel ? [...sel.options].map(o => o.textContent.trim()) : [] } : null; }""")
            check("P2 Calculation settings: Rates for older costings (GP, 18 Dec 2026, rate card by month) on the sheet at Today's standard, "
                  "a drop-down of Today's standard and By month",
                  bool(month_row) and "Today's standard" in str(month_row["value"]) and {"Today's standard", "By month"} <= set(month_row["options"]),
                  str(month_row))
            shots_ = os.environ.get("RIGHTPRICE_SHOTS")
            if shots_:
                os.makedirs(os.path.join(shots_, "rate-month"), exist_ok=True)
                page.locator(".pg .rs-table[data-sheet='Settings']").scroll_into_view_if_needed()
                page.mouse.move(1300, 880)          # no ⓘ open over the sheet
                page.keyboard.press("Escape")
                page.wait_for_timeout(300)
                page.screenshot(path=os.path.join(shots_, "rate-month", "calculation-settings-desktop.png"))
            page.context.close()

            # ------------------------------------------------------------ an iPhone 13
            page = person(p.devices["iPhone 13"])
            fabric(page, "Costing", ".clines .cl")
            w1 = wide(page)
            fabric(page, "Negotiation", ".qside .qcard")
            boxes = [page.locator(".qside .qcard").nth(i).bounding_box() for i in range(min(2, page.locator(".qside .qcard").count()))]
            w2 = wide(page)
            page.goto(f"{app.base}/?at={time.time()}#suppliers")
            page.wait_for_selector(".rpt[data-table=suppliers] .crow")          # part F3-C: Right cost's compact rows, the bar in each
            w3 = wide(page)
            sbars = page.locator(".rpt[data-table=suppliers] .crow .bandbar").count()
            page.goto(f"{app.base}/?at={time.time()}#dashboard")
            page.wait_for_selector(".bandcard .bm-row")
            w4 = wide(page)
            page.goto(f"{app.base}/?at={time.time()}#rates")
            page.wait_for_selector(".ratesaved .savedby")
            w5 = wide(page)
            stacked = len(boxes) < 2 or boxes[1]["y"] > boxes[0]["y"] + 20
            check("P2 on an iPhone 13: the cost lines, the quotes (one card under another), the Supplier list's bars, Home's mills and the rates' "
                  "Saved line fit the width, nothing sideways, no error",
                  max(w1, w2, w3, w4, w5) <= 1 and stacked and sbars > 0 and not page.errors,
                  f"{[w1, w2, w3, w4, w5]} {boxes} {sbars} bars {page.errors[:3]}")
            page.goto(f"{app.base}/?at={time.time()}#item/{q(kb)}")
            page.wait_for_selector(".dtabs")
            page.evaluate("() => { confirmBox('Remove this step?', 'A made-up question, to measure the buttons.', 'Remove', { danger: true }); }")
            page.wait_for_selector(".scrim.confirm")
            btn = page.locator(".scrim.confirm .acts .btn").first.bounding_box()
            check("P2 the confirm box on an iPhone 13: its buttons a finger high, inside the screen",
                  btn["height"] >= 43 and btn["x"] >= 0 and btn["x"] + btn["width"] <= 391 and wide(page) <= 1, str(btn))
            page.keyboard.press("Escape")
            page.context.close()
            browser.close()
    finally:
        app.stop()
