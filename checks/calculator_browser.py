"""Part F2's browser checks (GP, 3 Dec 2026): Right cost as the Calculator, the Negotiation desk, Mills, What-if, Uploads and
Plan purchases, on a computer and an iPhone 13. Kept in a module of their own (the merge-safety rule of 3 Dec 2026):
check_browser.py's section "2-calc" calls section() with one line, passing its names (its tabs, pages, data and check)."""
# ruff: noqa: F821     (the names come from check_browser.py: section() puts them in this module's globals)


def section(ns):
    """The section "2-calc", run with check_browser.py's names (ns: its globals and main()'s locals)."""
    globals().update(ns)
    # part F2: Right cost as the Calculator. Upload quotes: a mill sheet checked (each row with what becomes of it), then
    # kept; its rows in the list with their Items group; the rail's alert count; Compare and the pack on rows handed over
    # from Right cost; the Negotiation desk, Mills and What-if tabs; a sheet in its own layout mapped; on a phone too
    page = tab("dark")
    open_at(page, "rightcost?new=bulk", None)          # IA v3 (part G3): Upload quotes is New cost > Bulk upload's (the buttons and tiles over the list are gone)
    page.wait_for_selector(".popup .pgbox button:has-text('Upload quotes')", timeout=60000)
    page.click(".popup .pgbox button:has-text('Upload quotes')")
    page.wait_for_selector(".calc-dlg .dialog")
    page.set_input_files(".calc-dlg input[type=file]", files["sheet"])
    page.fill(".calc-dlg input[aria-label='Mill']", "Made Up Weaves")
    page.click(".calc-dlg button:has-text('Check the file')")
    page.wait_for_selector(".calc-dlg .calc-table tbody tr, .calc-dlg .calc-crow", timeout=60000)
    checked_rows = page.locator(".calc-dlg .calc-table tbody tr").all_inner_texts()
    holds = page.inner_text(".calc-dlg .calc-holds") if page.locator(".calc-dlg .calc-holds").count() else ""
    marks = page.locator(".calc-dlg .calc-table tbody .calc-mark").all_inner_texts()
    check("Upload quotes (gap study, 3 Dec 2026): Check the file says what the file holds and marks each row New, Updates yours, Repeat or Error "
          "before anything is kept; the button says Import and the rows", "What this file holds" in holds and len(marks) == 3
          and all(m_ in ("New", "Updates yours", "Repeat", "Error") for m_ in marks), f"{holds[:200]!r} {marks}")
    keep_label = page.inner_text(".calc-dlg .acts .btn.fill")
    nothing_yet = not any((r.get("mill") or {}).get("Fab Code") == "B-1" for r in app.api("/api/list", {})["rows"])
    check("Upload quotes: Check the file lists each row with what becomes of it (B-3, NYD, kept but not costed, and why) and keeps nothing yet",
          len(checked_rows) == 3 and any("B-3" in r and "not costed" in r for r in checked_rows) and nothing_yet
          and keep_label.startswith("Import") and page.is_enabled(".calc-dlg .acts .btn.fill"), f"{checked_rows} {keep_label!r}")
    page.click(".calc-dlg .acts .btn.fill")
    page.wait_for_function("() => !document.querySelector('.calc-dlg')", timeout=60000)
    kept_toast = page.inner_text("#toast")
    page.wait_for_function("() => state.rows && ['B-1', 'B-2', 'B-3'].every(c => state.rows.some(r => r.code === c))", timeout=120000)
    listed = {(r["mill"] or {}).get("Fab Code"): r for r in app.api("/api/list", {})["rows"]}
    costs_b = {r["code"]: r for r in app.costs() if r["source"] == "Fabric list" and r["code"] in ("B-1", "B-2", "B-3")}
    shown_g = page.evaluate("() => Object.fromEntries(state.rows.filter(r => /^B-/.test(r.code)).map(r => [r.code, r.items_group || null]))")
    head_g = page.evaluate("() => rcColumns('costing').filter(c => c.id === 'items_group').length")          # IA v3 (part G9): a column the Columns panel offers
    check("Upload quotes: Keep adds the three rows to Right cost, each with its Items group (the column beside the code)",
          "3 rows kept" in kept_toast and set(shown_g) == {"B-1", "B-2", "B-3"} and all(shown_g[c_] == costs_b[c_]["items_group"] for c_ in shown_g)
          and costs_b["B-1"]["items_group"] and head_g >= 1, f"{kept_toast!r} {shown_g} {head_g}")
    alerts = app.api("/api/alerts")["count"]
    page.wait_for_function(f"() => {{ const b = document.querySelector('.rail .badge'); return b && b.textContent === '{alerts}'; }}", timeout=40000)
    check("The rail counts the quote alerts, the number the server gives", alerts >= 1 and page.inner_text(".rail .badge") == str(alerts), f"{alerts}")
    # the Negotiation desk, Mills, What-if
    desk_api = app.api("/api/desk")
    page.click(".main .tabs .tab:has-text('Negotiation desk')")
    page.wait_for_selector(".desk-table tbody tr", timeout=60000)
    n_desk = page.locator(".desk-table tbody tr").count()
    first = desk_api["rows"][0]
    sel_ = f".desk-table select[aria-label='Step, {first['items_group']} {first['mill']}']"
    page.select_option(sel_, "Negotiate")
    page.wait_for_function("id => fetch('/api/desk/log?id=' + id).then(r => r.json()).then(d => d.changes.some(c => c.what === 'step'))", arg=first["id"], timeout=30000)
    page.locator(".desk-table tbody tr").first.locator("button:has-text('Draft')").click()
    page.wait_for_function("() => (document.querySelector('.dialog textarea[aria-label=\"E-mail\"]') || {}).value", timeout=30000)
    mail = page.input_value(".dialog textarea[aria-label='E-mail']")
    wa = page.input_value(".dialog textarea[aria-label='WhatsApp']")
    page.click(".dialog .acts .btn:has-text('Close')")
    check("Negotiation desk: one row per Items group and mill, as the server gives; a step changed is kept (with who and when); Draft gives a mail "
          "in GP's voice (Dear team, ... Regards, Gnanaprakash M) and a one-line WhatsApp",
          n_desk == len(desk_api["rows"]) and mail.startswith("Dear team,") and mail.rstrip().endswith("Gnanaprakash M") and "Regards" not in wa
          and wa.count("\n") <= 1, f"{n_desk} rows against {len(desk_api['rows'])} {mail[:80]!r} {wa[:80]!r}")
    # IA v3 (part G1): the Mills tab is gone; a kept Mills tab opens Items
    page.click(".main .tabs .tab:has-text('What-if')")
    page.wait_for_selector(".calc-whatif input[type=range]")
    page.wait_for_selector(".calc-whatif .calc-counts", timeout=60000)
    yarn_default = page.evaluate("() => document.querySelector(\".calc-whatif input[aria-label='Yarn rates']\").value")
    page.click(".calc-whatif .calc-counts summary")
    n_counts = page.locator(".calc-whatif .calc-counts input[type=number]").count()
    check("What-if opens with yarn +5% (the blueprint's default) and a new price for each count in use, its placeholder today's price x the move",
          yarn_default == "5" and n_counts >= 1 and not page.errors, f"{yarn_default!r} {n_counts} {page.errors[:3]}")
    page.evaluate("""() => { const s = document.querySelector(".calc-whatif input[aria-label='Yarn rates']"); s.value = '10'; s.dispatchEvent(new Event('input', { bubbles: true })); s.dispatchEvent(new Event('change', { bubbles: true })); }""")
    page.wait_for_selector(".calc-whatif .calc-grid tbody tr", timeout=60000)
    moved = page.locator(".calc-whatif .calc-grid tbody tr").count()
    check("What-if with yarn +10% works every costed row out again; Right cost has no Mills tab (IA v3)",
          moved >= 3 and page.locator(".main .tabs .tab:has-text('Mills')").count() == 0 and not page.errors, f"{moved} rows {page.errors[:3]}")
    v2_desktop(page)
    page.context.close()

    # Compare and the pack, on two rows handed over from Right cost
    ids = [listed["B-1"]["id"], listed["B-2"]["id"]]
    page = tab("dark")
    page.add_init_script(f"try {{ sessionStorage.setItem('rp-compare-ids', '{json.dumps(ids)}'); }} catch (e) {{}}")
    open_at(page, "dashboard?new=compare", ".main .rc-compare > .pg")          # IA v3: Compare is a tab of Right cost
    page.wait_for_selector(".main .rc-compare .card.hero .big")
    sides = {}
    for side in ("a", "b"):
        label = page.locator(f"#cmp-{side} option:checked").inner_text()
        sides[label.split(" · ")[0]] = page.locator(".main .rc-compare .card.hero .big").nth(0 if side == "a" else 1).inner_text()
    want = {c_: f"Rs {app.api('/api/cost', listed[c_]['inputs'])['total_per_m']:,.2f} / m" for c_ in ("B-1", "B-2")}
    check("Compare: the two rows handed over from Right cost are A and B, each costed on today's rates", sides == want, f"{sides} against {want}")
    page.context.close()
    page = tab("dark")
    page.add_init_script(f"try {{ sessionStorage.setItem('rp-pack-ids', '{json.dumps(ids)}'); }} catch (e) {{}}")
    open_at(page, "dashboard?new=pack", ".popup .pgbox > .pg")
    page.wait_for_selector(".popup .pack-title")
    pack_codes = sorted(page.locator(".popup .pack-table tbody td.pack-fab b").all_inner_texts())
    check("Negotiation pack: made of the two rows handed over", page.locator("#pack-scope option:checked").inner_text() == "Rows ticked on the list (2)"
          and pack_codes == ["B-1", "B-2"] and "negotiation pack" in page.inner_text(".popup .pack-title"), str(pack_codes))
    page.click(".popup .pack-tools .btn.primary")
    page.wait_for_function("() => window.__printed === 1")
    during = page.evaluate("""() => [document.body.classList.contains('printing-pack'), [...document.querySelectorAll('style')].some(s => /A4 landscape/.test(s.textContent))]""") + page.evaluate(look)
    count, landscape, text = pdf_text(page.pdf(prefer_css_page_size=True))
    edges = paper_edges(page.pdf(prefer_css_page_size=True, print_background=True))
    page.evaluate("dispatchEvent(new Event('afterprint'))")
    after = [page.evaluate("document.body.classList.contains('printing-pack')")] + page.evaluate(look)
    check("Negotiation pack: Print gives the pack alone on A4 landscape, in light colours on white paper (no dark edge with background graphics "
          "ticked) while the screen stays dark, then puts the page back",
          during == [True, True, "dark", THEME["dark"][0], THEME["light"][1]] and landscape and "negotiation pack" in text
          and "Back to Right cost" not in text and "Settings and account" not in text and white(edges) and after == [False, "dark", THEME["dark"][0], THEME["dark"][1]],
          f"{during} {count} pages, paper's corners {edges}, {after}")
    page.click(".popup a:has-text('Back to Right cost')")
    page.wait_for_function("() => !document.querySelector('.scrim[data-popup]') && location.hash.startsWith('#rightcost')", timeout=30000)
    check("Negotiation pack: Back to Right cost closes the popup on Right cost", "new=" not in page.url)
    open_at(page, "dashboard?new=bulk", None)          # IA v3: New cost > Bulk upload, today's Upload quotes until part H
    page.wait_for_selector(".popup .pgbox button:has-text('Upload quotes')", timeout=60000)
    on_bulk = page.inner_text(".popup .ptab.on")
    page.click(".popup .pgbox button:has-text('Upload quotes')")
    page.wait_for_selector(".calc-dlg .dialog", timeout=60000)
    check("New cost > Bulk upload (until part H) offers Upload quotes, which opens it", on_bulk == "Bulk upload" and page.locator(".scrim[data-popup]").count() == 0, on_bulk)
    page.keyboard.press("Escape")
    check("No error in the console in Upload quotes, Compare and the pack", not page.errors, str(page.errors[:3]))
    page.context.close()

    # a sheet in the mill's own layout: which column is which, then read through them
    import pandas as pd
    own = io.BytesIO()
    pd.DataFrame([["Quote of 3 Dec", None, None, None, None, None, None, None, None],
                  ["Article", "Rate Rs/m", "Warp Count", "Weft Count", "Ends", "Picks", "Width cm", "Weave", "Mtrs"],
                  ["OWN-1", 182, 40, 40, 136, 90, 145, "2/1 RHT", 3000]]).to_excel(own, index=False, header=False)
    own_path = os.path.join(data, "own layout.xlsx")
    with open(own_path, "wb") as f:
        f.write(own.getvalue())
    for dev in (None, "iPhone 13"):
        page = tab("light") if dev is None else device(dev)
        if dev:             # a phone: New cost > Bulk upload (IA v3: Upload quotes left ⋮ for the New cost popup's tab)
            open_at(page, "rightcost?new=bulk", None)
            page.wait_for_selector(".popup .pgbox button:has-text('Upload quotes')", timeout=60000)
            page.tap(".popup .pgbox button:has-text('Upload quotes')")
        else:
            open_at(page, "rightcost?new=bulk", None)
            page.wait_for_selector(".popup .pgbox button:has-text('Upload quotes')", timeout=60000)
            page.click(".popup .pgbox button:has-text('Upload quotes')")
        page.set_input_files(".calc-dlg input[type=file]", own_path)
        page.fill(".calc-dlg input[aria-label='Mill']", "Own Layout Mills")
        page.click(".calc-dlg button:has-text('Check the file')")
        page.wait_for_selector(".calc-dlg .calc-map select", timeout=60000)
        picks = page.locator(".calc-dlg .calc-map select").count()
        guessed = page.input_value(".calc-dlg .calc-map select[aria-label='Fabric code']")
        page.select_option(".calc-dlg .calc-map select[aria-label='Yarn dyed or not (YD / NYD)']", "=YD")
        wide = page.evaluate(SIDEWAYS, ".calc-dlg .dialog") if dev else [0, ""]
        small = page.evaluate("""() => [...document.querySelectorAll('.calc-dlg button, .calc-dlg select, .calc-dlg input')].filter(e => e.offsetParent && e.type !== 'checkbox')
            .filter(e => e.getBoundingClientRect().height < 44).map(e => e.textContent || e.getAttribute('aria-label'))""") if dev else []
        page.click(".calc-dlg button:has-text('Check with these columns')")
        page.wait_for_selector(".calc-dlg .calc-why:has-text('Read through these columns')", timeout=60000)
        read_ok = page.locator(".calc-dlg .calc-table tbody tr, .calc-dlg .calc-crow").count() == 1
        check(f"Upload quotes on {dev or 'a computer'}: a sheet in the mill's own layout asks which column is which (the tool's guess chosen), then "
              "is read through them" + (": nothing sideways, every control at least 44 px tall" if dev else ""),
              picks >= 9 and guessed == "Article" and read_ok and wide[0] <= 1 and not small and not page.errors,
              f"{picks} {guessed!r} {read_ok} {wide} small {small[:4]} {page.errors[:3]}")
        page.context.close()

    # a phone: the desk as cards, the tiles and actions inside the screen, tap targets of 44 px, text of 12 px or more
    page = device("iPhone 13")
    open_at(page, "rightcost", None)
    page.wait_for_selector(".main .tabs .tab:has-text('Negotiation desk')", timeout=60000)
    hidden_items = page.locator(".calc-head, .calc-tiles").count() == 0          # IA v3 (part G3): no tiles or buttons over the list, on any tab
    # the title and the tabs share one row: the tabs end clear of the avatar at the top right (they scroll inside their box)
    clear = page.evaluate("""() => { const t = document.querySelector('.main .tabs').getBoundingClientRect(), a = document.getElementById('avatar');
        const r = a && a.offsetParent ? a.getBoundingClientRect() : null; return !r || t.right <= r.left || t.top >= r.bottom; }""")
    check("Right cost on an iPhone 13: the tabs beside the title end clear of the avatar", clear)
    page.click(".main .tabs .tab:has-text('Negotiation desk')")
    page.wait_for_selector(".desk-crow", timeout=60000)
    wide = page.evaluate(SIDEWAYS, ".main")
    small = page.evaluate("""() => [...document.querySelectorAll('.desk-crow button, .desk-crow select, .desk-crow input, .main .tabs .tab')]
        .filter(e => e.offsetParent).filter(e => e.getBoundingClientRect().height < 44).map(e => e.textContent || e.getAttribute('aria-label'))""")
    tiny = page.evaluate("""() => [...document.querySelectorAll('.desk-crow *')].filter(e => e.offsetParent && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()))
        .filter(e => parseFloat(getComputedStyle(e).fontSize) < 12).map(e => e.textContent.slice(0, 20))""")
    cards = page.locator(".desk-crow").count()
    bottom = page.locator(".botnav a, .tabbar a, nav.bottom a").all_inner_texts()
    check("Negotiation desk on an iPhone 13: one card a row, nothing sideways, every control at least 44 px tall, no text under 12 px; "
          "no tiles or buttons over the list (IA v3: the actions in ⋮)",
          cards == len(app.api("/api/desk")["rows"]) and wide[0] <= 1 and not small and not tiny and hidden_items and not page.errors,
          f"{cards} cards {wide} small {small[:4]} tiny {tiny[:4]} items' head hidden {hidden_items} bottom {bottom} {page.errors[:3]}")
    for tab_name, sel_ in (("What-if", ".calc-whatif input[type=range]"),):          # IA v3: no Mills tab
        page.click(f".main .tabs .tab:has-text('{tab_name}')")
        page.wait_for_selector(sel_, timeout=60000)
        wide = page.evaluate(SIDEWAYS, ".main")
        check(f"{tab_name} on an iPhone 13: drawn, nothing sideways", wide[0] <= 1 and not page.errors, f"{wide} {page.errors[:3]}")
    page.context.close()

    # Uploads and Plan purchases, a computer and an iPhone 13
    for dev in (None, "iPhone 13"):
        page = tab("light") if dev is None else device(dev)
        # part F3-B: the uploads in the shared table (a computer: a row each; a phone: a card each, as before)
        open_at(page, "uploads", ".main .upl-kept, .main .upl-list, .main .empty, .main .estate")
        page.wait_for_selector(".main .upl-kept tbody tr, .main .upl-kept .upl", timeout=60000)
        n_up = page.locator(".main .upl-kept tbody tr, .main .upl-kept .upl").count()
        terms = page.locator(".main .upl-terms").first.inner_text()
        wide = page.evaluate(SIDEWAYS, ".main") if dev else [0, ""]
        check(f"Uploads on {dev or 'a computer'}: every upload kept with its terms and its file to download; nothing sideways",
              n_up == len(app.api("/api/calculator")["uploads"]) and "freight" in terms.lower() and page.locator(".main .upl-kept button:has-text('Download the file')").count() >= 1
              and wide[0] <= 1 and not page.errors, f"{n_up} {terms!r} {wide} {page.errors[:3]}")
        open_at(page, "plan", ".main")
        page.wait_for_selector(".main .empty, .main .plan-list", timeout=60000)
        wide = page.evaluate(SIDEWAYS, ".main") if dev else [0, ""]
        check(f"Plan purchases on {dev or 'a computer'}: under Purchases, says what comes there; nothing sideways",
              page.locator(".main .tabs .tab.on, .main .title").count() >= 1 and wide[0] <= 1 and not page.errors, f"{wide} {page.errors[:3]}")
        page.context.close()

    # GP's additions (3 Dec 2026): a mill's own price sheet in its 41 columns (made up): its rate card and the freight said on the
    # check, the sheet's notes and the C2FO price as their own columns, the basis stated; Uploads shows the rate cards, the
    # templates and (an admin's) the settings; on a computer and an iPhone 13
    import made_up
    ms_path = os.path.join(data, "mu mill sheet.xlsx")
    with open(ms_path, "wb") as f:
        f.write(made_up.mill_sheet_xlsx())
    page = tab("light")
    open_at(page, "rightcost?new=bulk", None)
    page.wait_for_selector(".popup .pgbox button:has-text('Upload quotes')", timeout=60000)
    page.click(".popup .pgbox button:has-text('Upload quotes')")
    page.set_input_files(".calc-dlg input[type=file]", ms_path)
    page.click(".calc-dlg button:has-text('Check the file')")
    page.wait_for_selector(".calc-dlg .calc-card", timeout=60000)
    card_txt = page.inner_text(".calc-dlg .calc-card")
    why_txt = " ".join(page.locator(".calc-dlg .calc-why").all_inner_texts())
    rows_txt = " ".join(page.locator(".calc-dlg .calc-table tbody tr").all_inner_texts())
    check("Upload quotes, a mill's own price sheet: the mill's rate card worked back (Rs 0.70 an end, Rs 1.05 a pick), the row off the card named, "
          "the freight added to its ex-mill prices said, the price basis stated, a construction no count reads flagged, the sheet's status shown",
          "Rs 0.70 an extra end" in card_txt and "Rs 1.05 an extra pick" in card_txt and "1 row does not add up" in card_txt
          and "ex-mill" in why_txt and "Price basis" in why_txt and "construction unclear" in rows_txt and "Status: Approved" in rows_txt,
          f"{card_txt!r} {why_txt[:200]!r}")
    page.click(".calc-dlg .acts .btn.fill")
    page.wait_for_function("() => !document.querySelector('.calc-dlg')", timeout=60000)
    page.wait_for_function("() => state.rows && state.rows.some(r => r.code === 'MUAR001')", timeout=120000)
    page.wait_for_function("() => CALC.data && CALC.data.basis && !!document.querySelector('.grid th[data-col=should]')", timeout=60000)
    basis_txt = page.get_attribute(".grid th[data-col=should]", "aria-label") or ""          # IA v3 (part G3): behind the Should-cost header's ⓘ
    cols = page.evaluate("() => rcColumns('list').map(c => c.id)")          # IA v3 (part G9): List view's columns
    check("Right cost: the price basis behind the Should-cost header's ⓘ; the C2FO price and the mill sheet's notes are columns of their own",
          "Price basis: Ex-mill + freight" in basis_txt and "c2fo" in cols and "sheet_info" in cols and not page.errors, f"{basis_txt!r} {cols} {page.errors[:3]}")
    page.context.close()
    for dev in (None, "iPhone 13"):
        page = tab("light") if dev is None else device(dev)
        open_at(page, "uploads", ".main .upl-kept, .main .upl-list, .main .empty, .main .estate")
        page.wait_for_selector(".main .card h2:has-text('Settings')", timeout=60000)
        heads = page.locator(".main .card h2").all_inner_texts()
        wide = page.evaluate(SIDEWAYS, ".main") if dev else [0, ""]
        small = page.evaluate("""() => [...document.querySelectorAll('.main .upl-set select, .main .upl-set input, .main .upl-set .btn')].filter(e => e.offsetParent)
            .filter(e => e.getBoundingClientRect().height < 44).map(e => e.textContent || e.getAttribute('aria-label'))""") if dev else []
        check(f"Quote uploads on {dev or 'a computer'}: the mills' sheet terms read, the layouts kept and the settings (the price basis, C2FO %, who sees the new pages)"
              + (": nothing sideways, the settings' controls 44 px tall" if dev else ""),
              "Mills' sheet terms read" in heads and "Settings (an admin's)" in heads and page.locator(".main select[aria-label='Price basis']").count() == 1
              and wide[0] <= 1 and not small and not page.errors, f"{heads} {wide} {small[:4]} {page.errors[:3]}")
        page.context.close()


def v2_desktop(page):
    """Part F2 stage two (iFactory v2, GP 3 Dec 2026), on a computer: What-if's steps (the switch on by default, the claim's red line,
    the CSV download, the index clause's verdict), Mills' conversion by construction, a fabric's mill break-up saved."""
    on = page.is_checked(".calc-whatif input[aria-label='Overhead and margin stay the same in rupees']")
    steps = page.locator(".calc-whatif .calc-step").count()
    page.fill(".calc-whatif input[aria-label='The mill asks, per cent']", "30")
    page.dispatch_event(".calc-whatif input[aria-label='The mill asks, per cent']", "change")
    page.wait_for_selector(".calc-whatif .calc-claimline", timeout=60000)
    line = page.inner_text(".calc-whatif .calc-claimline")
    red = page.locator(".calc-whatif .calc-claimline.red").count()
    with page.expect_download(timeout=60000) as dl:
        page.click(".calc-whatif button:has-text('Download (CSV)')")
    csv_head = open(dl.value.path(), encoding="utf-8-sig").readline()
    check("What-if (iFactory v2): five steps; the switch \"Overhead and margin stay the same in rupees\" on by default; a 30% claim gives the red "
          "line in rupees; Download (CSV) gives the table with Yarn kg/m", on and steps >= 5 and red == 1 and "Rs" in line and "more than" in line
          and "Yarn kg/m" in csv_head, f"{on} {steps} {line!r} {csv_head[:200]!r}")
    page.fill(".calc-whatif input[aria-label='Index now']", "110")
    page.dispatch_event(".calc-whatif input[aria-label='Index now']", "change")
    page.wait_for_selector("[data-testid=index-verdict]", timeout=60000)
    verdict = page.inner_text("[data-testid=index-verdict]")
    ix_rows = page.locator(".calc-ixgrid tbody tr").count()
    check("What-if step 5: the index clause typed by hand (100 to 110, band 3%) gives its verdict and a row per fabric",
          bool(verdict) and ix_rows >= 1 and not page.errors, f"{verdict!r} {ix_rows} {page.errors[:3]}")
    # a fabric's Negotiation tab: the mill's own cost break-up, typed and saved
    page.click(".main .tabs .tab:has-text('Items')")
    page.wait_for_selector(".grid tbody tr td .code", timeout=60000)
    page.locator(".grid tbody tr td .code", has_text="B-1").first.click()
    page.wait_for_selector(".dhead h1")
    page.click(".tabs.dtabs .tab:has-text('Negotiation')")
    page.wait_for_selector(".calc-bu input[type=number]", timeout=60000)
    first_in = page.locator(".calc-bu input[type=number]").first
    first_in.fill("999")
    first_in.dispatch_event("change")
    page.wait_for_selector(".calc-bu .calc-butot.red")
    page.click(".calc-bu .btn.fill")
    page.wait_for_selector(".calc-bu p.muted:has-text('Saved 1 time')", timeout=30000)
    check("A fabric's Negotiation tab: the mill's own cost break-up, a line typed above should-cost shows red, and is saved with the mill's quote",
          not page.errors, str(page.errors[:3]))
    # the list leaves a quote's cost lines out (6,000 quotes draw quickly); its Costing tab asks for the one row, the brain's lines
    page.click(".tabs.dtabs .tab:has-text('Costing')")
    page.wait_for_selector(".buckets .bk", timeout=30000)
    listed = [r for r in page.evaluate("() => state.rows.map(r => [r.code, 'buckets' in r, 'terms' in r])") if r[0] == "B-1"]
    check("Right cost's list carries no quote detail the page never reads (cost lines, terms, the notes behind the sheet column); a quote's Costing tab still shows its "
          "cost lines", page.locator(".buckets .bk").count() >= 5 and listed and not listed[0][2] and not page.errors, f"{listed} {page.errors[:3]}")
