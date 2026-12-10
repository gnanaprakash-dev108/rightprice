"""IA v3 part E (Rates and settings, track 3; GP, 9 Dec 2026) in a browser, called from check_browser.py's section "rates"
with one line: Mill rate card's Rate card (the 14 tables of E2 each once, in costing order, several to a chip with a small
heading, one Edit a chip), Calculation settings (its 4 tables and the Create cost checks and Tool unsure chips; no Mill
picker), Freight charges, the Mill picker ("Standard rates" only until the mill cards), the old table addresses opening
the chip that holds the table (GP's answer 16), no New cost button, the roles (Admin and Rates editor see Edit, a Buyer
the pages without Edit, a Viewer no Rates and settings menu and 403 from an address only page:rates opens), the 22 sheets
of the rate master each shown once (4 on Market prices, 18 here), a chip's one Save keeping one version for the one table
changed, an iPhone 13, and the example fabric (Qlty-1 on the made-up master) 177.16 before and after. An app of its own
with user roles on, on the made-up data the run's setup loaded. `cb` is check_browser itself (App, DESK, INIT, IGNORE)."""
import time
import urllib.error
import urllib.request

ADMIN = "gp@example.com"
PEOPLE = (("r@example.com", "Rates editor"), ("b@example.com", "Buyer"), ("v@example.com", "Viewer"))
RATE_CARD = [("Yarn dyeing", ["Yarn_Dyeing"]), ("Sizing", ["Sizing_Rates"]),
             ("Weaving", ["Weaving_Rates", "Weaving_Uplifts", "Dobby_Charges", "Weft_Options"]),
             ("Dyeing and printing", ["Piece_Dyeing", "Print_Methods"]), ("Finishing", ["Finishing_Rates"]),
             ("Wastage, overhead and margin", ["Class_Defaults", "Mill_Tier"]), ("Order quantity", ["Quantity_Terms", "Order_Slab"]),
             ("Mill sheet terms", ["Mill_Sheet_Terms"])]
CALC = [("General", ["Settings"]), ("Supplier cost ratios", ["Supplier_Benchmarks"]), ("Weave list", ["Weaves"]),
        ("Content groups", ["Content_Groups"]), ("Create cost checks", []), ("Tool unsure", [])]
MARKET = ["Yarn_Rates", "Market_Yarn", "Cotton_Prices", "Fibre_Factors"]          # Market prices' (track 2): Fibre_Factors in the blend Edit
QLTY1 = 177.16


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    App, DESK, INIT, IGNORE = cb.App, cb.DESK, cb.INIT, cb.IGNORE
    app = App(data, {"RIGHTPRICE_ADMINS": ADMIN})
    try:
        api = lambda path, body=None, who=ADMIN, method=None: app.api(path, body, who=who, method=method)
        # the same store as the sections before (section 3 adds these people too): each added, or set to this role and on
        listed = {p["email"]: p for p in api("/api/users")["people"]}
        for email, role in PEOPLE:
            if email not in listed:
                api("/api/users/add", {"email": email, "role": role, "name": role})
            elif listed[email]["role"] != role or not listed[email]["active"]:
                api("/api/users/change", {"email": email, "role": role, "active": True})
        meta = api("/api/meta")
        t0 = api("/api/cost", meta["example"])["total_per_m"]
        with sync_playwright() as p:
            browser = p.chromium.launch()

            def person(who=ADMIN, size=None):
                ctx = browser.new_context(**(size or {"viewport": DESK}), extra_http_headers={"X-MS-CLIENT-PRINCIPAL-NAME": who})
                ctx.add_init_script(INIT)
                page = ctx.new_page()
                page.set_default_timeout(60000)
                page.errors, page.refused = [], []
                page.on("pageerror", lambda e: page.errors.append(str(e)))
                page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
                page.on("response", lambda r: page.refused.append(f"{r.status} {r.url.split(app.base)[-1]}") if r.status in (401, 403) else None)
                return page

            def at(page, address, wait=".pg .rs-chips .chip, .pg .rs-bar, .main .ua-nopage"):
                page.goto(f"{app.base}/?at={time.time()}#{address}")
                page.wait_for_selector(wait)
                page.wait_for_function("() => !document.querySelector('.pg .skel, .pg .skelpage')")
                page.wait_for_timeout(300)

            def chip_tables(page, label):
                """A chip clicked: its tables (headings' sheets), and the Edit buttons shown."""
                page.locator(".pg .rs-chips .chip", has_text=label).first.click()
                page.wait_for_function("l => { const c = [...document.querySelectorAll('.pg .rs-chips .chip')].find(b => b.textContent.trim() === l); "
                                       "return c && c.getAttribute('aria-selected') === 'true' && !document.querySelector('.pg .rs-chipbody .skel, .pg .rs-chipbody .skelpage') "
                                       "&& document.querySelector('.pg .rs-chipbody').children.length > 0 && !/Loading/.test(document.querySelector('.pg .rs-chipbody').textContent.slice(0, 20)); }", arg=label)
                page.wait_for_timeout(250)
                return (page.evaluate("() => [...document.querySelectorAll('.pg .rs-chipbody > .rs-table')].map(s => s.dataset.sheet)"),
                        page.locator(".pg .rs-chiphead button:has-text('Edit'):visible").count())

            # ------------------------------------------------------------ an admin, on a computer
            page = person()
            at(page, "ratecard")
            labels = [x.strip() for x in page.locator(".pg .rs-chips .chip").all_inner_texts()]
            seen_card, edits, heads = {}, {}, {}
            for label, _ in RATE_CARD:
                seen_card[label], edits[label] = chip_tables(page, label)
                heads[label] = page.locator(".pg .rs-chipbody > .rs-table > h3.rs-th").count()
            check("IA v3 E2: Rate card's chips in costing order, each of the 14 tables once, several to a chip one under the other with a "
                  "small heading each, and one Edit a chip for an admin",
                  labels == [x for x, _ in RATE_CARD] and seen_card == dict(RATE_CARD) and all(n == 1 for n in edits.values())
                  and all(heads[k] == len(v) for k, v in RATE_CARD) and not page.errors, f"{labels} {seen_card} {edits} {page.errors[:3]}")
            pick = (page.locator(".pg .rs-right .rs-pick").count(), page.inner_text(".pg .rs-pick"))
            page.click(".pg .rs-pick")
            items = [x.strip() for x in page.locator(".pg .rs-pmenu .rs-pitem").all_inner_texts()]
            page.keyboard.press("Escape")
            info = page.locator(".pg .rs-bar .rs-info").count()
            new_cost = page.locator(".main .fab:visible, .main button:has-text('New cost'):visible").count()
            at(page, "freight", ".pg .rs-bar")
            pick_fr = page.locator(".pg .rs-right .rs-pick").count()
            new_cost += page.locator(".main .fab:visible, .main button:has-text('New cost'):visible").count()
            at(page, "settings")
            calc_labels = [x.strip() for x in page.locator(".pg .rs-chips .chip").all_inner_texts()]
            seen_calc = {label: chip_tables(page, label)[0] for label, sheets in CALC if sheets}
            pick_set = page.locator(".pg .rs-pick").count()
            new_cost += page.locator(".main .fab:visible, .main button:has-text('New cost'):visible").count()
            at(page, "costsheets", ".pg .rs-bar")
            pick_cs = page.locator(".pg .rs-pick").count()
            check("IA v3 E5, E6, E8: Calculation settings' chips General · Supplier cost ratios · Weave list · Content groups · Create cost checks · "
                  "Tool unsure (its 4 tables; Mill tiers and Order size slabs not here); a Mill picker at the top right of Rate card and Freight "
                  "charges holding \"Standard rates\" only, none on Calculation settings or Mill cost sheets; the page's line with its ⓘ; no New cost button",
                  calc_labels == [x for x, _ in CALC] and seen_calc == {k: v for k, v in CALC if v} and pick == (1, "Mill: Standard rates ▾")
                  and len(items) == 1 and items[0].startswith("Standard rates") and pick_fr == 1 and pick_set == 0 and pick_cs == 0 and info == 1
                  and new_cost == 0 and not page.errors, f"{calc_labels} {seen_calc} {pick} {items} {pick_fr} {pick_set} {pick_cs} {info} {new_cost} {page.errors[:3]}")
            # E9: the rate master's 22 sheets each shown once: 18 here, 4 on Market prices
            here = [s for _, v in RATE_CARD for s in v] + [s for _, v in CALC for s in v]
            check("IA v3 E9: the rate master's 22 sheets each shown once: 14 on the Rate card, 4 on Calculation settings, the 4 others Market prices'",
                  len(here) == len(set(here)) == 18 and set(here) | set(MARKET) == set(meta["tables"]) and len(meta["tables"]) == 22 and not set(here) & set(MARKET),
                  f"{len(here)} {sorted(set(meta['tables']) - set(here) - set(MARKET))}")

            # the ⓘ: the explanation behind it, opened by a click, closed by Escape
            at(page, "ratecard")
            page.click(".pg .rs-bar .rs-info")
            shown = page.locator(".pg .rs-bar .rs-infop").is_visible() and "rate master" in page.inner_text(".pg .rs-bar .rs-infop")
            page.keyboard.press("Escape")
            page.wait_for_timeout(100)
            check("IA v3 (CLAUDE.md rule 5): no explanation on the page beyond one line; the rest opens from the ⓘ beside it and Escape closes it",
                  shown and not page.locator(".pg .rs-bar .rs-infop").is_visible() and not page.errors, page.errors[:3])

            # GP's answer 16: an old address of a table opens the chip that now holds it, at that table
            old = {}
            for addr in ("rates", "rates/Dobby_Charges", "ratecard/Print_Methods", "settings/Mill_Tier", "settings/Order_Slab", "rates/Weaves",
                         "rates/Content_Groups", "rates/Settings", "cost-checks"):
                page.goto(f"{app.base}/?at={time.time()}#{addr}")
                page.wait_for_selector(".pg .rs-chips .chip[aria-selected='true']")
                page.wait_for_timeout(600)
                old[addr] = (page.url.split("#", 1)[1], page.inner_text(".pg .rs-chips .chip[aria-selected='true']").strip(),
                             page.evaluate("() => (document.querySelector('.pg .rs-table.rs-asked') || {dataset: {}}).dataset.sheet || ''"))
            want = {"rates": ("ratecard", "Yarn dyeing", ""), "rates/Dobby_Charges": ("ratecard/weaving", "Weaving", "Dobby_Charges"),
                    "ratecard/Print_Methods": ("ratecard/dyeing-printing", "Dyeing and printing", "Print_Methods"),
                    "settings/Mill_Tier": ("ratecard/wastage", "Wastage, overhead and margin", "Mill_Tier"),
                    "settings/Order_Slab": ("ratecard/quantity", "Order quantity", "Order_Slab"), "rates/Weaves": ("settings/weaves", "Weave list", ""),
                    "rates/Content_Groups": ("settings/content-groups", "Content groups", ""), "rates/Settings": ("settings/general", "General", ""),
                    "cost-checks": ("settings/checks", "Create cost checks", "")}
            page.wait_for_selector(".pg .cc-limits")
            cc = page.locator(".pg .cc-limits tbody tr").count() > 0
            check("IA v3 (GP's answer 16): every old address of a table (#rates/<table>, #ratecard/<table>, #settings/Mill_Tier, "
                  "#settings/Order_Slab, #rates/Weaves, #rates/Content_Groups) and #cost-checks opens the chip that now holds it, at that table",
                  old == want and cc and not page.errors, f"{ {k: v for k, v in old.items() if want.get(k) != v} } {cc} {page.errors[:3]}")

            # one Edit a chip: its tables as inputs, one Save; a table not changed is not saved (one version for the one table changed)
            at(page, "ratecard/weaving")
            v0 = api("/api/rates/versions")["in_use"]["id"]
            page.click(".pg .rs-chiphead button:has-text('Edit')")
            page.wait_for_selector(".pg .rs-chipbody table.edit")
            tables = page.locator(".pg .rs-chipbody table.edit").count()
            dc = page.locator(".pg .rs-table[data-sheet='Dobby_Charges'] table.edit tbody tr").first.locator("input[type=number]").first
            was = dc.input_value()
            dc.fill(str(round(float(was) + 1, 2)))
            page.click(".pg .rs-chipbody button:has-text('Save')")
            page.wait_for_selector(".pg .rs-chiphead button:has-text('Edit')")
            v1 = api("/api/rates/versions")
            page.click(".pg .rs-chiphead button:has-text('Edit')")
            page.wait_for_selector(".pg .rs-chipbody table.edit")
            page.locator(".pg .rs-table[data-sheet='Dobby_Charges'] table.edit tbody tr").first.locator("input[type=number]").first.fill(was)
            page.click(".pg .rs-chipbody button:has-text('Save')")
            page.wait_for_selector(".pg .rs-chiphead button:has-text('Edit')")
            v2 = api("/api/rates/versions")["in_use"]["id"]
            t1 = api("/api/cost", meta["example"])["total_per_m"]
            check("IA v3 E2: the Weaving chip's one Edit shows its 4 tables as inputs with one Save; saving one changed figure keeps one version "
                  "(that table's), putting it back another, and the example fabric costs what it did",
                  tables == 4 and v1["in_use"]["id"] == v0 + 1 and "Dobby" in (v1["in_use"]["reason"] or "") + str(v1["in_use"].get("reason_words", ""))
                  and v2 == v0 + 2 and abs(t1 - t0) < 0.005 and not page.errors, f"{tables} {v0} {v1['in_use']} {v2} {t0} {t1} {page.errors[:3]}")
            __import__("checks.rate_conflict_browser").rate_conflict_browser.run(page, api, at, check)     # someone saved meanwhile: 409, typing kept
            page.context.close()

            # ------------------------------------------------------------ the roles
            def status(path, who):
                req = urllib.request.Request(app.base + path, headers={"X-MS-CLIENT-PRINCIPAL-NAME": who})
                try:
                    with urllib.request.urlopen(req, timeout=60) as r:
                        return r.status
                except urllib.error.HTTPError as e:
                    return e.code
            def role_view(who):
                page = person(who)
                page.goto(f"{app.base}/?at={time.time()}#dashboard")
                page.wait_for_function("() => typeof RPA !== 'undefined' && !!RPA.me")
                page.wait_for_timeout(500)
                menu = page.evaluate("() => { const b = document.querySelector('.rail .item[data-id=\"rates\"]'); return !!b && !b.hidden && getComputedStyle(b).display !== 'none'; }")
                got = {"menu": menu}
                for addr in ("ratecard", "freight", "settings", "costsheets"):
                    at(page, addr, ".pg .rs-bar, .main .ua-nopage")
                    if page.locator(".main .ua-nopage").count():
                        got[addr] = "not open"
                    elif addr in ("ratecard", "settings"):
                        got[addr] = "edit" if page.locator(".pg .rs-chiphead button:has-text('Edit'):visible").count() else "view"
                    else:
                        got[addr] = "open"
                codes = {a: status(a, who) for a in ("/api/freight-rates", "/api/app-settings", "/api/rates/versions", "/api/table/Yarn_Rates")}
                errs = page.errors
                page.context.close()
                return got, codes, errs
            roles = {role: role_view(email) for email, role in PEOPLE}
            want_roles = {"Rates editor": ({"menu": True, "ratecard": "edit", "freight": "open", "settings": "edit", "costsheets": "open"}, {"/api/freight-rates": 200, "/api/app-settings": 200, "/api/rates/versions": 200, "/api/table/Yarn_Rates": 200}),
                          "Buyer": ({"menu": True, "ratecard": "view", "freight": "open", "settings": "view", "costsheets": "open"}, {"/api/freight-rates": 200, "/api/app-settings": 200, "/api/rates/versions": 200, "/api/table/Yarn_Rates": 200}),
                          "Viewer": ({"menu": False, "ratecard": "not open", "freight": "not open", "settings": "not open", "costsheets": "not open"}, {"/api/freight-rates": 403, "/api/app-settings": 403, "/api/rates/versions": 403, "/api/table/Yarn_Rates": 200})}
            check("IA v3 E7, E9: Admin and Rates editor see Edit; a Buyer sees Rates and settings without Edit; a Viewer has no Rates and settings "
                  "menu (nor Mill cost sheets, GP's answer 34), each page says it is not open, an address only page:rates opens answers 403, "
                  "Market prices' tables still open",
                  {k: v[:2] for k, v in roles.items()} == want_roles and not any(v[2] for v in roles.values()),
                  str({k: v for k, v in roles.items() if v[:2] != want_roles[k] or v[2]})[:600])

            # ------------------------------------------------------------ an iPhone 13
            page = person(size=p.devices["iPhone 13"])
            wide = {}
            for addr in ("ratecard/weaving", "freight", "settings/general", "costsheets"):
                at(page, addr, ".pg .rs-bar")
                wide[addr] = page.evaluate("() => document.documentElement.scrollWidth - innerWidth")
            at(page, "ratecard")
            page.click(".pg .rs-pick")
            menu_box = page.locator(".pg .rs-pmenu").bounding_box()
            pick_box = page.locator(".pg .rs-pick").bounding_box()
            check("IA v3 on an iPhone 13: Rate card, Freight charges, Calculation settings and Mill cost sheets fit the width; the Mill picker a "
                  "finger high, its menu inside the screen",
                  max(wide.values()) <= 1 and pick_box["height"] >= 43 and menu_box["x"] >= 0 and menu_box["x"] + menu_box["width"] <= 391 and not page.errors,
                  f"{wide} {pick_box} {menu_box} {page.errors[:3]}")
            page.context.close()
            browser.close()
        t2 = api("/api/cost", meta["example"])["total_per_m"]
        # the same before and after this section (Rs 177.16 on the fresh made-up master; an earlier section in the same run
        # may have changed the made-up rates, so the figure itself is not fixed)
        check(f"IA v3 E9: the example fabric (Qlty-1; Rs {QLTY1} on the fresh made-up master) costs the same ± 0.01 before and after (screens only, no rate changes)",
              abs(t0 - t2) <= 0.01, f"{t0} {t2}")
    finally:
        app.stop()
