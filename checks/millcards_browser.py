"""IA v3 part F's screens (a rate card per mill, track 4; GP, 9 Dec 2026; picture 03) in a browser, called from check_browser.py's
section "millcards" with one line: the Rate card's Mill picker (Standard rates, each mill with a card, "+ Add a mill's card"
from the supplier list), a made-up mill's card beside Standard (the difference column, "same" in grey: GP's answer 2), the
Edit of a mill's chip saving one version holding only the figure changed (answers 24, 25, 38), its Finishing chip with the
mill's Finishing shrinkage (answer 35), Remove card (answer 39), a Buyer seeing no Edit, Remove or Add, Freight charges'
picker (every mill with a lane, answer 30) and Standard's default Rs per kg line (F4), and the example fabric (Qlty-1 on the
made-up master) 177.16 with no card before and after. An app of its own with user roles on, on the made-up data the run's
setup loaded; the made-up mills "Mill A" and "Mill B" quoted here. Nothing changes a rate of Standard's, nor the default
freight. `cb` is check_browser itself (App, DESK, INIT, IGNORE)."""
import time
import urllib.parse
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

ADMIN = "gp@example.com"
BUYER = "mcb@example.com"          # a Buyer of its own (section "rates" adds b@example.com to the same database)
QLTY1 = __import__("made_up").QLTY1          # Qlty-1 on the fresh made-up master (checks/fixtures, on check_browser's path): every
# section before this one leaves it so (check_browser's isolation), and GP's F8 figure 180.19 rests on it


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    App, DESK, INIT, IGNORE = cb.App, cb.DESK, cb.INIT, cb.IGNORE
    app = App(data, {"RIGHTPRICE_ADMINS": ADMIN})
    k = "IA v3 F screens:"
    try:
        api = lambda path, body=None, who=ADMIN, method=None: app.api(path, body, who=who, method=method)
        api("/api/users/add", {"email": BUYER, "role": "Buyer", "name": "Buyer"})
        meta = api("/api/meta")
        ex = meta["example"]
        cost = lambda **kw: api("/api/cost", dict(ex, **kw))["total_per_m"]
        for code, mill in (("MCB-A", "Mill A"), ("MCB-B", "Mill B")):          # made-up mills on the supplier list, by their quotes
            api("/api/list/add", dict(ex, Supplier=mill, **{"Fabric code": code, "Quoted price (Rs/m)": 200}))
        t0, cards0 = cost(), api("/api/mill-cards")
        mill_a = next(s for s in cards0["suppliers"] if s["name"] == "Mill A")
        key = mill_a["key"]
        with sync_playwright() as p:
            browser = rp_ui.launch(p)

            def person(who=ADMIN, size=None):
                ctx = browser.new_context(**(size or {"viewport": DESK}), extra_http_headers={"X-MS-CLIENT-PRINCIPAL-NAME": who})
                ctx.add_init_script(INIT)
                page = ctx.new_page()
                page.set_default_timeout(60000)
                page.errors = []
                page.on("pageerror", lambda e: page.errors.append(str(e)))
                page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
                return page

            def at(page, address, wait=".pg .rs-pick"):
                page.goto(f"{app.base}/?at={time.time()}#{address}")
                page.wait_for_selector(wait)
                page.wait_for_function("() => !document.querySelector('.pg .skel, .pg .skelpage')")
                page.wait_for_timeout(400)

            def menu(page):
                """The picker opened: its mills (data-mill, words) and whether it offers "+ Add a mill's card"; closed again."""
                page.click(".pg .rs-pick")
                page.wait_for_selector(".pg .rs-pmenu:not([hidden])")
                got = page.evaluate("() => [[...document.querySelectorAll('.pg .rs-pmenu .rs-pitem')].map(b => [b.dataset.mill, b.innerText.replace(/\\s+/g, ' ').trim()]),"
                                    " !!document.querySelector('.pg .rs-pmenu .rs-padd')]")
                page.keyboard.press("Escape")
                return got

            def pick(page, mill_key, wait):
                page.click(".pg .rs-pick")
                page.click(f".pg .rs-pmenu .rs-pitem[data-mill='{mill_key}']")
                page.wait_for_selector(wait)
                page.wait_for_function("() => !document.querySelector('.pg .skel, .pg .skelpage')")
                page.wait_for_timeout(400)

            def weaving_cells(page):
                """Weaving_Rates on the mill's chip: each row's names, Standard's figure, the mill's cell (its words and class), the difference."""
                return page.evaluate("""() => [...document.querySelectorAll('.pg .rs-table[data-sheet="Weaving_Rates"] table.rc-compare tbody tr')].map(tr => {
                    const td = [...tr.children]; return { row: td[0].innerText + ' / ' + td[1].innerText, std: td[2].innerText, mine: td[3].innerText,
                    cls: td[3].className, color: getComputedStyle(td[3]).color, diff: td[4].innerText }; })""")

            # ------------------------------------------------------------ an admin: "+ Add a mill's card" from the supplier list
            page = person()
            at(page, "ratecard/weaving")
            items0, add0 = menu(page)
            page.click(".pg .rs-pick")
            page.click(".pg .rs-pmenu .rs-padd")
            page.wait_for_selector(".rc-adddlg .rc-additem")
            offered = page.locator(".rc-adddlg .rc-additem").count()
            page.fill(".rc-adddlg .rc-addq", "Mill A")
            page.wait_for_timeout(200)
            found = [x.strip() for x in page.locator(".rc-adddlg .rc-additem").all_inner_texts()]
            page.click(f".rc-adddlg .rc-additem[data-key='{key}']")
            page.click(".rc-adddlg button.fill")
            page.wait_for_selector(".pg .rc-compare")
            page.wait_for_timeout(400)
            label = page.inner_text(".pg .rs-pick")
            line = page.inner_text(".pg .rc-line")
            cells = weaving_cells(page)
            items1, _ = menu(page)
            t_a = cost(Supplier="Mill A")
            check(f"{k} the picker lists Standard rates first and offers \"+ Add a mill's card\" to an admin; Mill A, chosen from the supplier "
                  "list, gets a card copied from Standard: picked at once, every figure \"same\", Qlty-1 for Mill A costs as Standard",
                  [x[0] for x in items0] == [""] and items0[0][1].startswith("Standard rates") and add0 and offered == len(cards0["suppliers"])
                  and found == ["Mill A"] and label == "Mill: Mill A ▾" and "every rate on this chip is the same" in line
                  and cells and all(c["mine"] == "same" and c["diff"] == "" for c in cells) and [x[0] for x in items1] == ["", key]
                  and abs(t_a - t0) < 0.005 and not page.errors,
                  f"{items0} {add0} {offered} {found} {label!r} {line!r} {cells[:2]} {items1} {t0} {t_a} {page.errors[:3]}")

            # ------------------------------------------------------------ Edit on Mill A's Weaving chip: one figure changed, one version
            v1 = api(f"/api/mill-cards/{key}/versions")["count"]
            page.click(".pg .rs-chiphead button:has-text('Edit')")
            page.wait_for_selector(".pg .rc-edit")
            n_tables = page.locator(".pg .rs-chipbody table.rc-edit").count()
            row = page.locator(".pg .rs-table[data-sheet='Weaving_Rates'] table.rc-edit tbody tr").filter(has_text="Dobby/Matt").filter(has_text="Yarn Dyed").first
            std_ = float(row.locator("td.rc-std").first.inner_text())
            new = 0.40 if abs(std_ - 0.37) < 1e-9 else round(std_ + 0.03, 4)
            row.locator("input[data-col='Rs per pick']").fill(f"{new:g}")
            page.fill(".pg .rc-source", "Mill A's letter (made up)")
            # another chip clicked with figures typed asks first; Cancel keeps the Edit and what was typed
            page.click(".pg .rs-chips .chip[data-chip='finishing']")
            page.wait_for_selector(".scrim.confirm")
            asked = page.inner_text(".scrim.confirm .dialog")
            page.click(".scrim.confirm button:not(.fill)")
            page.wait_for_timeout(200)
            kept_edit = page.locator(".pg .rc-edit").count() == 4 and row.locator("input[data-col='Rs per pick']").input_value() == f"{new:g}"
            page.click(".pg .rs-chipbody button:has-text('Save')")
            page.wait_for_selector(".pg .rc-compare")
            page.wait_for_timeout(400)
            vs = api(f"/api/mill-cards/{key}/versions")
            view = api(f"/api/mill-cards/{key}?chip=weaving")
            changed = [(t["table"], r["key"], r["basis"]) for t in view["chips"][0]["tables"] for r in t["rows"] if r["changed"]]
            cells = weaving_cells(page)
            mine = [c for c in cells if "rc-mine" in c["cls"]]
            grey = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--rp-text2').trim()")
            same_color = {c["color"] for c in cells if "rc-same" in c["cls"]}
            line = page.inner_text(".pg .rc-line")
            t_a, t_b, t_n = cost(Supplier="Mill A"), cost(Supplier="Mill B"), cost()
            f8 = abs(t0 - QLTY1) <= 0.01 and abs(t_a - 180.19) <= 0.01
            check(f"{k} Edit on Mill A's Weaving chip shows its {n_tables} tables as inputs beside Standard's; one figure changed and saved "
                  f"(Dobby/Matt, Yarn Dyed {std_:g} to {new:g}) keeps one version holding that figure only, with its source as Basis; the chip "
                  "then shows it beside Standard's with the difference, every other figure a grey \"same\"; the line counts it; Qlty-1 for "
                  "Mill A moves (180.19 on the made-up rates), no mill and Mill B stay on Standard; another chip clicked with figures typed asks first",
                  n_tables == 4 and kept_edit and "Drop the figures typed?" in asked and vs["count"] == v1 + 1 and vs["in_use"]["chip"] == "weaving"
                  and changed == [("Weaving_Rates", ["Dobby/Matt", "Yarn Dyed"], "Mill A's letter (made up)")]
                  and len(mine) == 1 and mine[0]["row"] == "Dobby/Matt / Yarn Dyed" and mine[0]["diff"] == f"+{new - std_:.2f}".rstrip("0").rstrip(".")
                  and len(same_color) == 1 and grey and line == "Mill A's card: 1 rate differs from Standard."
                  and f8 and abs(t_a - t0) > 0.5 and abs(t_b - t0) < 0.005 and abs(t_n - t0) < 0.005 and not page.errors,
                  f"{n_tables} {v1} {vs['count']} {vs['in_use'].get('chip')} {changed} {mine} {same_color} {line!r} {t0} {t_a} {t_b} {t_n} {page.errors[:3]}")
            # a second Save with nothing changed keeps no version
            page.click(".pg .rs-chiphead button:has-text('Edit')")
            page.wait_for_selector(".pg .rc-edit")
            page.click(".pg .rs-chipbody button:has-text('Save')")
            page.wait_for_selector(".pg .rc-compare")
            v3 = api(f"/api/mill-cards/{key}/versions")["count"]
            # the Finishing chip holds the mill's Finishing shrinkage (GP's answer 35)
            page.click(".pg .rs-chips .chip[data-chip='finishing']")
            page.wait_for_timeout(300)
            fin = page.evaluate("() => [...document.querySelectorAll('.pg .rs-chipbody > .rs-table')].map(s => s.dataset.sheet)")
            shrink = page.inner_text(".pg .rs-table[data-sheet='Settings']")
            items2, _ = menu(page)
            check(f"{k} a Save with nothing changed keeps no version; the Finishing chip of Mill A's card holds Finishing_Rates and the mill's "
                  "Finishing shrinkage; the picker says how many of Mill A's rates differ",
                  v3 == vs["count"] and fin == ["Finishing_Rates", "Settings"] and "Finishing shrinkage" in shrink
                  and items2[1][0] == key and "1 differ" in items2[1][1] and not page.errors, f"{v3} {fin} {shrink[:80]!r} {items2} {page.errors[:3]}")

            # ------------------------------------------------------------ a Buyer: Mill A's card without Edit, Remove or Add
            buyer = person(BUYER)
            at(buyer, "ratecard/weaving")
            b_items, b_add = menu(buyer)
            pick(buyer, key, ".pg .rc-compare")
            b = (buyer.locator(".pg .rs-chiphead button:has-text('Edit')").count(), buyer.locator(".pg .rc-remove").count(),
                 len([c for c in weaving_cells(buyer) if "rc-mine" in c["cls"]]))
            at(buyer, "freight", ".pg .rs-pick")
            b_def = (buyer.locator(".pg .fr-default").count(), buyer.locator(".pg .fr-default input").count())
            check(f"{k} a Buyer sees Mill A's card (its figure beside Standard's) with no Edit and no Remove card, the picker without "
                  "\"+ Add a mill's card\", and Freight charges' default line without its boxes",
                  [x[0] for x in b_items] == ["", key] and not b_add and b == (0, 0, 1) and b_def == (1, 0) and not buyer.errors,
                  f"{b_items} {b_add} {b} {b_def} {buyer.errors[:3]}")
            buyer.context.close()

            # ------------------------------------------------------------ Remove card: back to Standard rates
            page.click(".pg .rc-remove")
            page.wait_for_selector(".scrim.confirm button.fill")
            page.click(".scrim.confirm button.fill")
            page.wait_for_function("() => { const p = document.querySelector('.pg .rs-pick'); return !!p && !!document.querySelector('.pg .rs-chips .chip') "
                                   "&& !document.querySelector('.pg .rc-compare') && /Standard rates/.test(p.innerText); }")
            page.wait_for_timeout(300)
            items3, _ = menu(page)
            gone = api("/api/mill-cards")["cards"]
            kept = api(f"/api/mill-cards/{key}/versions")
            t_a2 = cost(Supplier="Mill A")
            check(f"{k} Remove card: Mill A goes back to Standard rates (the page, the picker, its costing), the card kept in its versions",
                  [x[0] for x in items3] == [""] and gone == [] and kept["removed"] and kept["count"] == v3 + 1 and abs(t_a2 - t0) < 0.005
                  and not page.errors, f"{items3} {gone} {kept.get('removed')} {kept.get('count')} {t_a2} {page.errors[:3]}")

            # ------------------------------------------------------------ Freight charges: every mill with a lane, the Default line
            fr = api("/api/freight-rates")
            at(page, "freight", ".pg .rs-pick")
            f_items, f_add = menu(page)
            default = (page.locator(".pg .fr-default").count(), page.inner_text(".pg .fr-default") if page.locator(".pg .fr-default").count() else "",
                       page.locator(".pg .fr-default input").count())
            lanes_all = page.locator(".pg table.freight-lanes tbody tr").count()
            one = fr["mills"][0]
            pick(page, one["key"], ".pg .rs-pick")
            page.wait_for_function("k => document.querySelector('.pg .rs-pick').innerText.includes(k)", arg=one["name"])
            mine_ = api("/api/freight-rates?mill=" + urllib.parse.quote(one["key"]))
            shown = page.evaluate("() => [...document.querySelectorAll('.pg table.freight-lanes tbody tr')].map(tr => tr.children[0].innerText)")
            picked_default = page.locator(".pg .fr-default").count()
            check(f"{k} Freight charges' picker lists Standard rates and every mill with a lane, no \"+ Add a mill's card\"; Standard shows every "
                  "lane and the Default Rs per kg line (not set at first, with its boxes for an admin); a mill picked shows its lanes only",
                  [x[0] for x in f_items] == [""] + [m["key"] for m in fr["mills"]] and not f_add and default[0] == 1 and "Not set" in default[1]
                  and default[2] == 2 and lanes_all == len(fr["lanes"]) and len(shown) == len(mine_["lanes"]) > 0
                  and len(shown) < lanes_all and picked_default == 0 and fr["default"]["rate"] is None and not page.errors,
                  f"{f_items} {f_add} {default} {lanes_all} {len(fr['lanes'])} {shown} {len(mine_['lanes'])} {picked_default} {page.errors[:3]}")
            pick(page, "", ".pg .fr-default")           # back to Standard rates for the next visit
            page.context.close()
            browser.close()
        t2 = cost()
        check(f"{k} the example fabric (Qlty-1 on the made-up master) is Rs {QLTY1} ± 0.01 with no card, before and after; Standard's "
              "default freight still not set", abs(t0 - QLTY1) <= 0.01 and abs(t2 - QLTY1) <= 0.01 and not api("/api/mill-cards")["cards"]
              and api("/api/freight-rates")["default"]["rate"] is None, f"{t0} {t2}")
    finally:
        app.stop()
