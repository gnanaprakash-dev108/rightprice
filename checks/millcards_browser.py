"""A rate card per mill on Mill rate card's one sheet (Dec 11 part E17-E21, track 3; GP, 11 Dec 2026; pictures 03-06) and
Freight charges' one Save (part F; check and safeguard items 3 and 4), in a browser, called from check_browser.py's section
"millcards" with one line: + Create new (the supplier list searched, a mill with a card not pickable, Copy from), a made-up
mill's sheet from Standard at "0 differ", one figure changed there (aqua, "Std <figure>" under it, "1 differ", one card
version holding that figure only with the source as Basis, Qlty-1 for that mill 201.51), the leaving question on another
sheet tab, no Finishing shrinkage on its Finishing card (dropped, GP 16 Dec 2026), a second made-up mill copied from the first
("Copied from Mill A"), a Buyer seeing the sheets as text, Remove card; then Freight charges: two lanes, a factory location
and the Default changed in one Save. That Save is sent to the server as a check (everything checked, nothing written: a
freight rate, even a later-dated one, changes the comparisons of the purchases the sections after this one read, and none
can be taken back); the server's answer must add the two lanes' rates and the Default, none written over (the server checks
save them for real). The example fabric (Qlty-1 on the made-up master) 198.48 with no card before and after. An app of its
own with user roles on, on the made-up data the run's setup loaded; the made-up mills "Mill A" and "Mill B" quoted here.
Nothing changes a rate of Standard's, nor the freight. `cb` is check_browser itself (App, DESK, INIT, IGNORE)."""
import json
import time
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

ADMIN = "gp@example.com"
BUYER = "mcb@example.com"          # a Buyer of its own (section "rates" adds b@example.com to the same database)
QLTY1 = __import__("made_up").QLTY1          # Qlty-1 on the fresh made-up master (checks/fixtures, on check_browser's path): every
# section before this one leaves it so (check_browser's isolation), and GP's F8 figure 201.51 rests on it


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    App, DESK, INIT, IGNORE = cb.App, cb.DESK, cb.INIT, cb.IGNORE
    app = App(data, {"RIGHTPRICE_ADMINS": ADMIN})
    k = "Dec 11 E17-E21, F:"
    try:
        api = lambda path, body=None, who=ADMIN, method=None: app.api(path, body, who=who, method=method)
        api("/api/users/add", {"email": BUYER, "role": "Buyer", "name": "Buyer"})
        meta = api("/api/meta")
        ex = meta["example"]
        cost = lambda **kw: api("/api/cost", dict(ex, **kw))["total_per_m"]
        for code, mill in (("MCB-A", "Mill A"), ("MCB-B", "Mill B")):          # made-up mills on the supplier list, by their quotes
            api("/api/list/add", dict(ex, Supplier=mill, **{"Fabric code": code, "Quoted price (Rs/m)": 200}))
        t0, cards0 = cost(), api("/api/mill-cards")
        key = next(s for s in cards0["suppliers"] if s["name"] == "Mill A")["key"]
        key_b = next(s for s in cards0["suppliers"] if s["name"] == "Mill B")["key"]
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

            def at(page, address, wait=".pg .rs-sheet"):
                page.goto(f"{app.base}/?at={time.time()}#{address}")
                page.wait_for_selector(wait)
                page.wait_for_function("() => !document.querySelector('.pg .skel, .pg .skelpage')")
                page.wait_for_timeout(400)

            def drawn(page, mill_key):
                page.wait_for_selector(f".pg .rc-mill[data-mill='{mill_key}']")
                page.wait_for_function("() => !document.querySelector('.pg .skel, .pg .skelpage')")
                page.wait_for_timeout(400)

            def tabs(page):
                return page.evaluate("() => [...document.querySelectorAll('.pg .rs-sheettabs .rs-stab')].map(b => [b.dataset.mill, [...b.childNodes].map(n => n.textContent.trim()).filter(Boolean).join(' '), b.classList.contains('on')])")

            def create(page, q, pick, copy_from):
                """+ Create new: the pop-up's mills for a search, then one picked, Copy from chosen, Create."""
                page.click(".pg .rs-create")
                page.wait_for_selector(".rc-adddlg .rc-additem")
                offered = page.locator(".rc-adddlg .rc-additem").count()
                page.fill(".rc-adddlg .rc-addq", q)
                page.wait_for_timeout(200)
                found = [x.strip() for x in page.locator(".rc-adddlg .rc-additem").all_inner_texts()]
                page.click(f".rc-adddlg .rc-additem[data-key='{pick}']")
                page.select_option(".rc-adddlg .rc-from", label=copy_from)
                page.click(".rc-adddlg .rc-create")
                drawn(page, pick)
                return offered, found

            def mill_box(page):
                # Qlty-1's weaving: "Satin, sateen, dobby up to 8 shafts", YD checks, shown in paise (GP's cost table, 14 Dec 2026)
                return (page.locator(".pg .rs-table[data-table='Weaving_Types'] :is(tbody tr, .ag-row)").filter(has_text="dobby up to 8 shafts")
                        .first.locator("input.rs-in[data-col='YD checks']"))

            # ------------------------------------------------------------ an admin: + Create new, Mill A from Standard
            page = person()
            at(page, "ratecard")
            tabs0 = tabs(page)
            offered, found = create(page, "Mill A", key, "Standard rates")
            tabs1, line0 = tabs(page), page.inner_text(".pg .rc-line").strip()
            differ0 = page.locator(".pg td.rs-differ").count()
            t_a0 = cost(Supplier="Mill A")
            check(f"{k} item 3: + Create new offers the supplier list in a pop-up (searched: Mill A); Mill A from Standard rates opens its "
                  "sheet at once, its tab after Standard reading \"0 differ\", nothing shaded, Qlty-1 for Mill A as Standard",
                  [t[0] for t in tabs0] == [""] and offered == len(cards0["suppliers"]) and found == ["Mill A"]
                  and tabs1 == [["", "Standard", False], [key, "Mill A 0 differ", True]] and line0.startswith("Mill A · 0 rates differ from Standard")
                  and differ0 == 0 and abs(t_a0 - t0) < 0.005 and not page.errors, f"{tabs0} {offered} {found} {tabs1} {line0!r} {differ0} {t0} {t_a0} {page.errors[:3]}")

            # ------------------------------------------------------------ one figure changed on Mill A's sheet
            v1 = api(f"/api/mill-cards/{key}/versions")["count"]
            b = mill_box(page)
            std_ = float(b.input_value())
            new = 48 if abs(std_ - 45) < 1e-9 else round(std_ + 3, 4)          # paise
            b.fill(f"{new:g}")
            page.keyboard.press("Tab")
            shaded = page.evaluate("() => [...document.querySelectorAll('.pg td.rs-differ')].map(td => td.querySelector('.rs-std').textContent.trim())")
            # another sheet tab with a figure typed asks first; Stay keeps the sheet and what was typed
            page.click(".pg .rs-stab[data-mill='']")
            leave = ".rs-leave, .scrim.leave"          # the router's question when there is one (track 1's RP.confirmLeave, dec11 E15), else the page's
            page.wait_for_selector(leave)
            asked = page.inner_text(f":is({leave}) .dialog") if page.locator(f":is({leave}) .dialog").count() else page.inner_text(leave)
            page.click(f":is({leave}) button:has-text('Stay')")
            page.wait_for_timeout(200)
            kept = page.locator(f".pg .rc-mill[data-mill='{key}']").count() == 1 and mill_box(page).input_value() == f"{new:g}"
            page.fill(".pg .rs-source", "Mill A's letter (made up)")
            posted = []           # what the page sends (review, 12 Dec 2026): only the changed row, and the rate version it read
            page.on("request", lambda q: posted.append(json.loads(q.post_data or "{}")) if q.method == "POST" and q.url.endswith("/save") else None)
            page.click(".pg [data-act=save]")
            page.wait_for_function("() => document.querySelector('.scrim.confirm') || /1 differ/.test((document.querySelector('.pg .rs-stab.on') || {}).textContent || '')")
            if page.locator(".scrim.confirm").count():
                page.click(".scrim.confirm button.fill")
            page.wait_for_function("() => /1 differ/.test((document.querySelector('.pg .rs-stab.on') || {}).textContent || '')")
            drawn(page, key)
            vs = api(f"/api/mill-cards/{key}/versions")
            view = api(f"/api/mill-cards/{key}")
            changed = [(t["table"], r["key"], r["basis"]) for c in view["chips"] for t in c["tables"] for r in t["rows"] if r["changed"]]
            after = page.evaluate("() => [...document.querySelectorAll('.pg td.rs-differ')].map(td => [td.querySelector('input').value, td.querySelector('.rs-std').textContent.trim()])")
            line = page.inner_text(".pg .rc-line").strip()
            t_a, t_b, t_n = cost(Supplier="Mill A"), cost(Supplier="Mill B"), cost()
            f8 = abs(t0 - QLTY1) <= 0.01 and abs(t_a - 201.51) <= 0.01          # GP's cost table, 14 Dec 2026
            sent_rows = [{t: len(rows) for t, rows in (b_.get("tables") or {}).items()} for b_ in posted]
            check(f"{k} the mill's sheet sends only the row with a changed figure (Weaving_Types: 1 row) and the rate version it read",
                  bool(posted) and all(x == {"Weaving_Types": 1} for x in sent_rows) and all(b_.get("base_version") is not None for b_ in posted),
                  f"{sent_rows} {[b_.get('base_version') for b_ in posted]}")
            check(f"{k} item 3: on Mill A's sheet one figure typed (the dobby-up-to-8 weaving, YD checks {std_:g} to {new:g} paise) is shaded aqua with \"Std {std_:g}\" "
                  "under it; another sheet tab asks first (Stay keeps it); Save keeps one card version holding that figure only, its source as "
                  "Basis; the tab reads \"1 differ\", the line \"Mill A · 1 rate differs from Standard\"; Qlty-1 for Mill A 201.51, no mill and "
                  "Mill B on Standard",
                  shaded == [f"Std {std_:g}"] and "Save" in asked and "Discard" in asked and kept and vs["count"] == v1 + 1
                  and changed == [("Weaving_Types", ["Satin, sateen, dobby up to 8 shafts"], "Mill A's letter (made up)")] and after == [[f"{new:g}", f"Std {std_:g}"]]
                  and line.startswith("Mill A · 1 rate differs from Standard") and f8 and abs(t_b - t0) < 0.005 and abs(t_n - t0) < 0.005 and not page.errors,
                  f"{shaded} {asked!r} {kept} {v1} {vs['count']} {changed} {after} {line!r} {t0} {t_a} {t_b} {t_n} {page.errors[:3]}")
            # a mill's card holds no setting (GP, 16 Dec 2026: the Finishing shrinkage of answer 35 went with "PPI is"); no + Row or × on a mill's sheet
            fin = page.inner_text(".pg .rs-table[data-table='Finishing_Base']")
            no_rows = page.locator(".pg .rc-mill .rs-add, .pg .rc-mill .rs-del").count()
            check(f"{k} Mill A's Finishing card holds no Finishing shrinkage (dropped, GP 16 Dec 2026); a mill's sheet has no + Row and no ×",
                  "Finishing shrinkage" not in page.inner_text(".pg .rc-mill") and no_rows == 0 and not page.errors,
                  f"{fin[-200:]!r} {no_rows} {page.errors[:3]}")

            # ------------------------------------------------------------ Mill B copied from Mill A
            create(page, "Mill", key_b, "Mill A")
            tabs_b = tabs(page)
            view_b = api(f"/api/mill-cards/{key_b}")
            changed_b = [(t["table"], r["key"], r["basis"], r["card"]) for c in view_b["chips"] for t in c["tables"] for r in t["rows"] if r["changed"]]
            shaded_b = page.evaluate("() => [...document.querySelectorAll('.pg td.rs-differ')].map(td => [td.querySelector('input').value, td.querySelector('.rs-std').textContent.trim()])")
            t_b = cost(Supplier="Mill B")
            check(f"{k} item 3: Mill B copied from Mill A holds the same differing figure, its source \"Copied from Mill A\"; the tabs Standard, "
                  "Mill A, Mill B (A to Z) each with its count; Qlty-1 for Mill B as for Mill A",
                  [t[1] for t in tabs_b] == ["Standard", "Mill A 1 differ", "Mill B 1 differ"] and tabs_b[2][2]
                  and len(changed_b) == 1 and changed_b[0][:3] == ("Weaving_Types", ["Satin, sateen, dobby up to 8 shafts"], "Copied from Mill A")
                  and shaded_b == [[f"{new:g}", f"Std {std_:g}"]] and abs(t_b - t_a) < 0.005 and not page.errors,
                  f"{tabs_b} {changed_b} {shaded_b} {t_a} {t_b} {page.errors[:3]}")
            # typing Standard's figure back removes the difference
            mill_box(page).fill(f"{std_:g}")
            page.fill(".pg .rs-source", "Made-up letter")
            page.click(".pg [data-act=save]")
            page.wait_for_function("() => document.querySelector('.scrim.confirm') || /0 differ/.test((document.querySelector('.pg .rs-stab.on') || {}).textContent || '')")
            if page.locator(".scrim.confirm").count():
                page.click(".scrim.confirm button.fill")
            page.wait_for_function("() => /0 differ/.test((document.querySelector('.pg .rs-stab.on') || {}).textContent || '')")
            drawn(page, key_b)
            check(f"{k} E18: typing Standard's figure back on Mill B's sheet removes the difference (\"0 differ\", nothing shaded, Mill B on Standard)",
                  page.locator(".pg td.rs-differ").count() == 0 and api(f"/api/mill-cards/{key_b}")["differ"] == 0
                  and abs(cost(Supplier="Mill B") - t0) < 0.005 and not page.errors, page.errors[:3])

            # ------------------------------------------------------------ a Buyer: the sheets as text
            buyer = person(BUYER)
            at(buyer, f"ratecard/mill/{key}")
            drawn(buyer, key)
            bv = (buyer.locator(".pg input.rs-in, .pg select.rs-in").count(), buyer.locator(".pg .rc-remove, .pg .rs-create, .pg [data-act=save]").count(),
                  buyer.locator(".pg td.rs-differ").count(), [t[1] for t in tabs(buyer)])
            at(buyer, "freight", ".pg .fr-default")
            b_def = (buyer.locator(".pg .fr-default").count(), buyer.locator(".pg input").count() - buyer.locator(".pg input.fr-search").count())
            check(f"{k} a Buyer sees Mill A's sheet as text (its figure still shaded, the tabs with their counts) with no box, Save, Remove card or "
                  "Create new, and Freight charges without boxes",
                  bv[:3] == (0, 0, 1) and bv[3] == ["Standard", "Mill A 1 differ", "Mill B 0 differ"] and b_def == (1, 0) and not buyer.errors,
                  f"{bv} {b_def} {buyer.errors[:3]}")
            buyer.context.close()

            # ------------------------------------------------------------ Remove card: back to Standard rates
            removed = []
            for mk in (key_b, key):
                at(page, f"ratecard/mill/{mk}", f".pg .rc-mill[data-mill='{mk}']")
                vb = api(f"/api/mill-cards/{mk}/versions")["count"]
                page.click(".pg .rc-remove")
                page.wait_for_selector(".scrim.confirm button.fill")
                page.click(".scrim.confirm button.fill")
                page.wait_for_function("mk => !document.querySelector(`.pg .rs-stab[data-mill='${mk}']`) && document.querySelector('.pg .rs-stab.on[data-mill=\"\"]')", arg=mk)
                kept = api(f"/api/mill-cards/{mk}/versions")
                removed.append(kept["removed"] and kept["count"] == vb + 1)
            page.wait_for_timeout(300)
            check(f"{k} Remove card (Mill B, then Mill A): each goes back to Standard rates (the tab gone, its costing Standard's), the card kept "
                  "in its versions", all(removed) and [t[0] for t in tabs(page)] == [""] and api("/api/mill-cards")["cards"] == []
                  and abs(cost(Supplier="Mill A") - t0) < 0.005 and not page.errors, f"{removed} {tabs(page)} {page.errors[:3]}")

            # ------------------------------------------------------------ item 4: Freight charges, one Save (sent as a check)
            fr = api("/api/freight-rates")
            at(page, "freight", "table.freight-lanes")
            lanes_all = page.locator(".pg table.freight-lanes :is(tbody tr, .ag-row)").count()
            default0 = [page.locator(".pg .fr-default input.rs-in").nth(i).input_value() for i in range(page.locator(".pg .fr-default input.rs-in").count())]
            rows = page.locator(".pg table.freight-lanes :is(tbody tr, .ag-row)")
            # review: "3,25" is not a number (the one rule): marked, Save refused naming the lane, nothing sent; a location typed counts
            # as one change, fills its code's other lanes and Esc puts them all back; a lane with no supplier code has no location box
            stray = []
            page.route("**/api/freight-rates/batch", lambda r: (stray.append(r.request.post_data), r.abort()))
            rows.nth(0).locator("input.rs-in[data-col='Rs/kg']").fill("3,25")
            page.keyboard.press("Tab")
            bad_mark = rows.nth(0).locator("input.rs-in[data-col='Rs/kg']").get_attribute("aria-invalid")
            page.click(".pg [data-act=save]")
            page.wait_for_selector(".pg .rs-msg .notice")
            bad_words = page.inner_text(".pg .rs-msg").strip()
            page.click(".pg [data-act=undo]")
            page.unroute("**/api/freight-rates/batch")
            code0 = rows.nth(0).locator("td").nth(1).inner_text().strip()
            same_code = [i for i in range(lanes_all) if rows.nth(i).locator("td").nth(1).inner_text().strip() == code0]
            loc0 = rows.nth(0).locator("input.rs-in[data-col='Factory location']")
            loc_was = loc0.input_value()
            loc0.fill("Made-up Village")
            filled = [rows.nth(i).locator("input.rs-in[data-col='Factory location']").input_value() for i in same_code]
            one = page.inner_text(".pg [data-act=save]").strip()
            loc0.press("Escape")
            page.wait_for_timeout(100)
            put_back = [rows.nth(i).locator("input.rs-in[data-col='Factory location']").input_value() for i in same_code]
            no_code = page.evaluate("() => [...document.querySelectorAll('.pg table.freight-lanes :is(tbody tr, .ag-row)')].filter(tr => !tr.cells[1].innerText.trim())"
                                    ".map(tr => !!tr.querySelector(\"input.rs-in[data-col='Factory location']\"))")
            check(f"{k} review: freight \"3,25\" is marked and refused naming the lane (nothing sent); a typed location fills its code's "
                  f"{len(same_code)} lanes as one change and Esc puts them all back; the {len(no_code)} lanes with no supplier code have no location box",
                  bad_mark == "true" and "is not a number" in bad_words and '"3,25"' in bad_words and "Nothing was saved" in bad_words and not stray
                  and code0 and filled == ["Made-up Village"] * len(same_code) and one == "Save · 1 change"
                  and put_back == [loc_was] * len(same_code) and not any(no_code) and not page.errors,
                  f"{bad_mark} {bad_words!r} {stray} {code0!r} {filled} {one!r} {put_back} {no_code} {page.errors[:3]}")
            rows.nth(0).locator("input.rs-in[data-col='Rs/kg']").fill("4.25")
            rows.nth(1).locator("input.rs-in[data-col='Rs/kg']").fill("3.5")
            rows.nth(0).locator("input.rs-in[data-col='Factory location']").fill("Made-up Town")
            page.locator(".pg .fr-default input.rs-in").first.fill("6.5")
            count = page.inner_text(".pg [data-act=save]").strip()
            source_line = page.locator(".pg .rs-source").is_visible()
            sent, answers = [], []

            def as_check(route):
                body = json.loads(route.request.post_data or "{}")
                sent.append(body)
                got = route.fetch(post_data=json.dumps(dict(body, check=True)), headers=dict(route.request.headers, **{"content-type": "application/json"}))
                ans = got.json()
                answers.append(ans)
                if body.get("check"):
                    route.fulfill(response=got)
                else:          # the page's real Save: answered as saved, with the server's check of it (nothing written)
                    route.fulfill(status=200, content_type="application/json", body=json.dumps(dict(fr, saved=True, rates=ans.get("rates", []),
                                  default=ans.get("default"), locations=ans.get("locations", []), not_added_same=ans.get("not_added_same", []))))
            page.route("**/api/freight-rates/batch", as_check)
            page.click(".pg [data-act=save]")
            page.wait_for_function("() => { const b = document.querySelector('.pg [data-act=save]'); return !document.querySelector('.pg [data-act=save][aria-busy]') && ((b && b.disabled) || document.querySelector('.pg .rs-msg .notice')); }")
            page.wait_for_timeout(400)
            page.unroute("**/api/freight-rates/batch")
            real = sent[-1] if sent else {}
            ans = answers[-1] if answers else {}
            lane_codes = [x.get("supplier_code") for x in real.get("lanes", [])]
            fr2 = api("/api/freight-rates")
            check(f"{k} item 4: Freight charges for every mill on one sheet (every lane, the Default's boxes blank at first); two lanes' Rs/kg, a "
                  "factory location and the Default read \"Save · 4 changes\" with no source line; the one Save sends the two lanes (From blank: "
                  "today), the location and the Default, and the server adds 3 dated rates for it, none the same as one in force, nothing refused "
                  "(sent as a check: nothing written, the freight as found)",
                  lanes_all == len(fr["lanes"]) and default0 == ["", ""] and count == "Save · 4 changes" and not source_line
                  and len(sent) == 2 and sent[0].get("check") is True and not real.get("check") and lane_codes == [fr["lanes"][0]["supplier_code"], fr["lanes"][1]["supplier_code"]]
                  and all(x.get("from") == "" for x in real["lanes"]) and real.get("default", {}).get("rate") in ("6.5", 6.5)
                  and real.get("locations") == [{"supplier_code": fr["lanes"][0]["supplier_code"], "location": "Made-up Town"}]
                  and ans.get("ok") is True and len(ans.get("rates", [])) == 2 and ans.get("default") and not ans.get("not_added_same")
                  and fr2["default"]["rate"] is None and fr2["rates"] == fr["rates"] and not page.errors,
                  f"{lanes_all} {len(fr['lanes'])} {default0} {count!r} {source_line} {sent} {ans} {page.errors[:3]}")
            page.context.close()
            browser.close()
        t2 = cost()
        check(f"{k} the example fabric (Qlty-1 on the made-up master) is Rs {QLTY1} ± 0.01 with no card, before and after; Standard's "
              "default freight still not set", abs(t0 - QLTY1) <= 0.01 and abs(t2 - QLTY1) <= 0.01 and not api("/api/mill-cards")["cards"]
              and api("/api/freight-rates")["default"]["rate"] is None, f"{t0} {t2}")
    finally:
        app.stop()
