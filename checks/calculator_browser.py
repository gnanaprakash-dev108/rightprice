"""Part F2's browser checks (GP, 3 Dec 2026): Right cost as the Calculator, the Negotiation desk, Mills, What-if, Uploads and
Plan purchases, on a computer and an iPhone 13. Kept in a module of their own (the merge-safety rule of 3 Dec 2026):
check_browser.py's section "2-calc" calls section() with one line, passing its names (its tabs, pages, data and check)."""
# ruff: noqa: F821     (the names come from check_browser.py: section() puts them in this module's globals)


# a heading's help: its description (AG Grid's table, C16) or, on today's table, its aria-label
HEAD_HELP = "(g.getAttribute('aria-describedby') ? (document.getElementById(g.getAttribute('aria-describedby')) || {}).textContent || '' : g.getAttribute('aria-label') || '')"

# the words of the choice picked in a select, a plain one or Web Awesome's (the new look, 13 Dec 2026)
PICKED = """sel => { const el = document.querySelector(sel); if (!el) return null;
  const o = el.localName === 'select' ? el.selectedOptions[0] : [...el.querySelectorAll('wa-option')].find(x => x.value === el.value);
  return o ? o.textContent.trim() : null; }"""


def section(ns):
    """The section "2-calc", run with check_browser.py's names (ns: its globals and main()'s locals)."""
    globals().update(ns)
    # part F2: Right cost as the Calculator. Upload quotes (IA v3 part H: it opens New cost > Bulk upload): a mill sheet checked
    # line by line in the background, then imported; its rows in the list with their Items group; the rail's alert count; Compare
    # and the pack on rows handed over from Right cost; the Negotiation desk, Mills and What-if tabs; a sheet in its own layout
    # mapped; on a phone too
    page = tab("dark")
    open_at(page, "rightcost?new=bulk", None)          # IA v3 (part G3): Upload quotes is New cost > Bulk upload's (the buttons and tiles over the list are gone)
    page.wait_for_selector(".scrim[data-popup] .popup .bulk-zone", timeout=60000)
    on_bulk = page.inner_text(".popup .ptab.on")
    unticked = page.evaluate("() => [...document.querySelectorAll('.popup .bulk-tick > input')].map(x => x.checked)")
    page.set_input_files(".popup .bulk input[type=file]", files["sheet"])
    page.wait_for_selector(".popup .bulk-read:has-text('lines')", timeout=60000)
    mill_hidden = not page.is_visible(".popup .bulk-mill input[aria-label='Mill']")         # the sheet names its mill (its "MU Arc Ref" column)
    page.click(".popup .bulk-check")
    # dec11 part I (GP, 12 Dec 2026): no Import; when the check ends the lines that pass are added at once (picture 10)
    page.wait_for_selector(".popup .bulk-done .bulk-rc", timeout=120000)
    batch_txt = page.inner_text(".popup .bulk-batch")
    not_added = page.evaluate("() => [...document.querySelectorAll('.popup .bulk-ftable :is(tbody tr, .ag-row)')].map(tr => tr.cells[1].textContent.trim())")
    check("Upload quotes opens New cost > Bulk upload (IA v3 part H): the ticks start unticked; a mill's sheet that names its mill keeps Mill "
          "hidden when dropped; Check the file costs it in the background and, when the check ends, adds the lines that pass at once "
          "(dec11 part I, picture 10): \"Done · 3 lines · 1 not added · 2 added to Right cost\", B-3 (NYD, not costed) not added, no Import",
          on_bulk == "Bulk upload" and unticked == [False, False, False] and mill_hidden
          and "Done · 3 lines · 1 not added · 2 added to Right cost" in batch_txt and not_added == ["B-3"]
          and page.locator(".popup .bulk-import").count() == 0, f"{on_bulk!r} {unticked} {mill_hidden} {batch_txt!r} {not_added}")
    page.keyboard.press("Escape")
    page.wait_for_function("() => !document.querySelector('.scrim[data-popup]')", timeout=30000)
    page.wait_for_function("() => state.rows && ['B-1', 'B-2'].every(c => state.rows.some(r => r.code === c))", timeout=120000)
    listed = {(r["mill"] or {}).get("Fab Code"): r for r in app.api("/api/list", {})["rows"]}
    costs_b = {r["code"]: r for r in app.costs() if r["source"] == "Fabric list" and r["code"] in ("B-1", "B-2", "B-3")}
    shown_g = page.evaluate("() => Object.fromEntries(state.rows.filter(r => /^B-/.test(r.code)).map(r => [r.code, r.items_group || null]))")
    head_g = page.evaluate("() => rcColumns('costing').filter(c => c.id === 'items_group').length")          # IA v3 (part G9): a column the Columns panel offers
    check("Bulk upload: the two rows that passed are added to Right cost (not B-3, not costed), each with its Items group (the column beside the code)",
          "2 added to Right cost" in batch_txt and set(shown_g) == {"B-1", "B-2"} and all(shown_g[c_] == costs_b[c_]["items_group"] for c_ in shown_g)
          and costs_b["B-1"]["items_group"] and head_g >= 1, f"{batch_txt!r} {shown_g} {head_g}")
    alerts = app.api("/api/alerts")["count"]
    page.wait_for_function(f"() => {{ const b = document.querySelector('.rail .badge'); return b && b.textContent === '{alerts}'; }}", timeout=40000)
    check("The rail counts the quote alerts, the number the server gives", alerts >= 1 and page.inner_text(".rail .badge") == str(alerts), f"{alerts}")
    # the Negotiation desk, Mills, What-if
    desk_api = app.api("/api/desk")
    page.click(".main .tabs .tab:has-text('Negotiation desk')")
    page.wait_for_selector(".desk-table :is(tbody tr, .ag-row)", timeout=60000)
    n_desk = page.locator(".desk-table :is(tbody tr, .ag-row)").count()
    first = desk_api["rows"][0]
    sel_ = f".desk-table select[aria-label='Step, {first['items_group']} {first['mill']}']"
    page.select_option(sel_, "Negotiate")
    page.wait_for_function("id => fetch('/api/desk/log?id=' + id).then(r => r.json()).then(d => d.changes.some(c => c.what === 'step'))", arg=first["id"], timeout=30000)
    page.locator(".desk-table :is(tbody tr, .ag-row)").first.locator("button:has-text('Draft')").click()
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
    page.wait_for_selector(".calc-whatif .calc-grid :is(tbody tr, .ag-row)", timeout=60000)
    # the +10% run answered (the rows above may be +5%'s): a render after it would put back the claim box typed in below
    page.wait_for_function("() => !CALC.whatif.busy && CALC.whatif.res && CALC.whatif.res.yarn_pct === 10", timeout=60000)
    moved = page.locator(".calc-whatif .calc-grid :is(tbody tr, .ag-row)").count()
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
        label = page.evaluate(PICKED, f"#cmp-{side}")
        sides[label.split(" · ")[0]] = page.locator(".main .rc-compare .card.hero .big").nth(0 if side == "a" else 1).inner_text()
    want = {c_: f"Rs {app.api('/api/cost', listed[c_]['inputs'])['total_per_m']:,.2f} / m" for c_ in ("B-1", "B-2")}
    check("Compare: the two rows handed over from Right cost are A and B, each costed on today's rates", sides == want, f"{sides} against {want}")
    page.context.close()
    page = tab("dark")
    page.add_init_script(f"try {{ sessionStorage.setItem('rp-pack-ids', '{json.dumps(ids)}'); }} catch (e) {{}}")
    open_at(page, "dashboard?new=pack", ".popup .pgbox > .pg")
    page.wait_for_selector(".popup .pack-title")
    pack_codes = sorted(page.locator(".popup .pack-table :is(tbody, .ag-row) td.pack-fab b").all_inner_texts())
    check("Negotiation pack: made of the two rows handed over", page.evaluate(PICKED, "#pack-scope") == "Rows ticked on the list (2)"
          and pack_codes == ["B-1", "B-2"] and "negotiation pack" in page.inner_text(".popup .pack-title"), str(pack_codes))
    page.click(".popup .pack-tools .pack-print")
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
    page.click(".popup :is(a, wa-button):has-text('Back to Right cost')")
    page.wait_for_function("() => !document.querySelector('.scrim[data-popup]') && location.hash.startsWith('#rightcost')", timeout=30000)
    check("Negotiation pack: Back to Right cost closes the popup on Right cost", "new=" not in page.url)
    open_at(page, "dashboard?new=bulk", None)          # IA v3: New cost > Bulk upload (part H)
    page.wait_for_selector(".popup .pgbox .bulk-zone", timeout=60000)
    on_bulk = page.inner_text(".popup .ptab.on")
    check("New cost > Bulk upload opens from its address, with its drop zone and Check the file", on_bulk == "Bulk upload"
          and page.locator(".popup .bulk-check").count() == 1, on_bulk)
    page.keyboard.press("Escape")
    check("No error in the console in Bulk upload, Compare and the pack", not page.errors, str(page.errors[:3]))
    page.context.close()

    # a sheet in the mill's own layout: which column is which, then read through them
    import pandas as pd
    def own_sheet(price_heading, name):
        own = io.BytesIO()
        pd.DataFrame([["Quote of 3 Dec", None, None, None, None, None, None, None, None],
                      ["Article", price_heading, "Warp Count", "Weft Count", "Ends", "Picks", "Width cm", "Weave", "Mtrs"],
                      ["OWN-1", 182, 40, 40, 136, 90, 145, "2/1 RHT", 3000]]).to_excel(own, index=False, header=False)
        path = os.path.join(data, name)
        with open(path, "wb") as f:
            f.write(own.getvalue())
        return path
    # dec11 part I: the computer's lines are added when its check ends, which keeps its layout as a template; the phone's sheet
    # has a heading of its own ("Price Rs/m") so no template fits it and the column form is asked again
    own_paths = {None: own_sheet("Rate Rs/m", "own layout.xlsx"), "iPhone 13": own_sheet("Price Rs/m", "own layout 2.xlsx")}
    for dev in (None, "iPhone 13"):
        own_path = own_paths[dev]
        page = tab("light") if dev is None else device(dev)
        if dev:             # a phone: New cost > Bulk upload (IA v3: Upload quotes left ⋮ for the New cost popup's tab)
            open_at(page, "rightcost?new=bulk", None)
        else:
            open_at(page, "rightcost?new=bulk", None)          # IA v3 (part G3): no buttons over the list
        page.wait_for_selector(".popup .bulk-zone", timeout=60000)
        page.set_input_files(".popup .bulk input[type=file]", own_path)
        page.wait_for_selector(".popup .bulk-cols .calc-map select", timeout=60000)          # GP's answer 42: the column form when dropped
        page.fill(".popup .bulk-mill input[aria-label='Mill']", "Own Layout Mills")
        picks = page.locator(".popup .bulk-cols .calc-map select").count()
        guessed = page.input_value(".popup .bulk-cols .calc-map select[aria-label='Fabric code']")
        page.select_option(".popup .bulk-cols .calc-map select[aria-label='Yarn dyed or not (YD / NYD)']", "=YD")
        wide = page.evaluate(SIDEWAYS, ".popup .pgbox") if dev else [0, ""]
        small = page.evaluate("""() => [...document.querySelectorAll('.popup .bulk button, .popup .bulk select, .popup .bulk input')].filter(e => e.offsetParent && !['checkbox', 'file'].includes(e.type))
            .filter(e => e.getBoundingClientRect().height < 44).map(e => e.textContent || e.getAttribute('aria-label'))""") if dev else []
        page.click(".popup .bulk-cols button:has-text('Check with these columns')")
        page.wait_for_selector(".popup .bulk-done", timeout=120000)          # dec11 part I: the result once the check ends
        own_txt = page.inner_text(".popup .bulk-batch")
        # the computer's line is added; the phone's sheet holds the same fabric, so its line is added again or already in Right cost
        added_ok = "1 added to Right cost" in own_txt or (dev is not None and "1 already in your Right cost" in own_txt)
        in_list = any((r.get("mill") or {}).get("Fab Code") == "OWN-1" for r in app.api("/api/list", {})["rows"])
        read_ok = "Done · 1 line" in own_txt and added_ok and in_list and page.locator(".popup .bulk-cols .calc-map").count() == 0
        check(f"Bulk upload on {dev or 'a computer'}: a sheet in the mill's own layout asks which column is which when dropped (the tool's guess "
              "chosen), then is checked through them and its line added to Right cost" + (": nothing sideways, every control at least 44 px tall" if dev else ""),
              picks >= 9 and guessed == "Article" and read_ok and wide[0] <= 1 and not small and not page.errors,
              f"{picks} {guessed!r} {read_ok} {own_txt!r} {in_list} {wide} small {small[:4]} {page.errors[:3]}")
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
        page.wait_for_selector(".main .upl-kept :is(tbody tr, .ag-row), .main .upl-kept .upl", timeout=60000)
        n_up = page.locator(".main .upl-kept :is(tbody tr, .ag-row), .main .upl-kept .upl").count()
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

    # Plan purchases on Right cost's table (the look of 13 Dec 2026; the cold review): a few made-up rows as /api/plan gives them
    # (answered in the browser, nothing saved): the server's order kept as the default; a like search; the Mill filter; a sort
    # by a heading; each row's history reached by keyboard (its ⓘ opened with Enter), not by hover alone (json, re, time: check_browser's)
    pt = ".rpt[data-table='plan']"
    plan_rows = [{"id": i + 1, "fabric_code": c, "mill": m, "items_group": g, "price": pr, "metres": mt, "value": round(pr * mt, 2), "added_by": "Asha",
                  "added_at": a, "updated_by": "Ravi" if h else "Asha", "updated_at": u, "history": h}
                 for i, (c, m, g, pr, mt, a, u, h) in enumerate([
                     ("MUP-03", "MU Alpha Mills", "IG-1", 150.0, 1000, "2026-11-02T10:00:00", "2026-11-02T10:00:00", []),
                     ("MUP-01", "MU Beta Mills", "IG-2", 180.5, 2500, "2026-11-20T10:00:00", "2026-11-25T09:00:00",
                      [{"what": "Agreed price", "old": "175.00", "new": "180.50", "by_whom": "Ravi", "at": "2026-11-25T09:00:00"}]),
                     ("MUP-04", "MU Alpha Mills", "IG-1", 120.25, 800, "2026-11-10T10:00:00", "2026-11-10T10:00:00", []),
                     ("MUP-02", "MU Beta Mills", "IG-3", 200.0, 400, "2026-10-01T10:00:00", "2026-10-01T10:00:00", [])])]
    plan_answer = json.dumps({"rows": plan_rows, "count": 4, "total": sum(r["value"] for r in plan_rows), "total_words": ""})
    codes = f"""() => [...document.querySelectorAll("{pt} :is(table, .rpag).grid :is(tbody tr, .ag-row)")].sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top)
        .map(r => ((r.querySelector('[data-col=fabric_code], [col-id=fabric_code]') || {{}}).textContent || '').trim())"""
    shown_ = lambda n: page.wait_for_function("([s, n]) => document.querySelectorAll(s).length === n", arg=[f"{pt} :is(table, .rpag).grid :is(tbody tr, .ag-row)", n], timeout=15000)
    page = tab("light")          # a fresh tab: nothing kept from another visit, no service worker yet (the answer below is the page's)
    page.route(re.compile(r".*/api/plan$"), lambda r: r.fulfill(status=200, content_type="application/json", body=plan_answer))
    page.goto(f"{app.base}/?at={time.time()}#plan")
    page.wait_for_selector(f"{pt} :is(tbody tr, .ag-row)", timeout=60000)
    page.wait_for_function("() => !window.RP_WA || RP_WA.on()")
    page.wait_for_timeout(500)
    first = [page.evaluate(codes), page.inner_text(f"{pt} .rctool .count")]
    hist_btn = page.locator(f"{pt} .plan-hcount button.pginfo-btn")
    hist_name = hist_btn.first.get_attribute("aria-label") if hist_btn.count() == 1 else None
    hist_btn.first.focus()
    page.keyboard.press("Enter")
    page.wait_for_timeout(500)
    hist = page.evaluate("() => [...document.querySelectorAll('.plan-hcount .pginfo-pop')].filter(e => !e.hidden && e.getBoundingClientRect().height > 0).map(e => e.textContent.trim())")
    page.keyboard.press("Escape")
    page.fill(f"{pt} input.search", "beta")
    shown_(2)
    like = sorted(page.evaluate(codes))
    page.fill(f"{pt} input.search", "")
    shown_(4)
    page.click(f"{pt} .rctool button[aria-label='Filters']")
    page.wait_for_selector("#drawer:not([hidden]) .attr[data-attr=mill]")
    if not page.locator("#drawer .attr[data-attr=mill] .vals").count():
        page.click("#drawer .attr[data-attr=mill] > button")
    mills = page.evaluate("() => [...document.querySelectorAll('#drawer .attr[data-attr=mill] .vals label')].map(l => l.textContent.trim())")
    page.check("#drawer .attr[data-attr=mill] input[value='MU Alpha Mills']")
    page.click("#drawer .ft button:has-text('Apply')")
    shown_(2)
    alpha = page.evaluate(codes)
    page.click(f"{pt} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col=price]")
    page.wait_for_timeout(500)
    by_price = [page.evaluate(codes), page.get_attribute(f"{pt} :is(th, .ag-header-cell)[data-col=price]", "aria-sort")]
    check("Plan purchases on Right cost's table (a few made-up rows): the server's order by default; a like search (\"beta\": its 2 rows); the Mill "
          "filter (MU Alpha Mills: its 2); a click on Agreed Rs/m sorts them; a row's history opens from its ⓘ by keyboard (Enter), with its change",
          first == [["MUP-03", "MUP-01", "MUP-04", "MUP-02"], "Showing 4 of 4 records"] and hist_name == "History of MUP-01, MU Beta Mills"
          and hist == ["Agreed price: 175.00 → 180.50 · Ravi, 25 Nov 26"] and like == ["MUP-01", "MUP-02"]
          and mills == ["MU Alpha Mills (2)", "MU Beta Mills (2)"] and alpha == ["MUP-03", "MUP-04"] and by_price[0] in (["MUP-03", "MUP-04"], ["MUP-04", "MUP-03"])
          and by_price[1] in ("ascending", "descending") and by_price[0] == (["MUP-03", "MUP-04"] if by_price[1] == "descending" else ["MUP-04", "MUP-03"])
          and not page.errors, f"{first} {hist_name!r} {hist} {like} {mills} {alpha} {by_price} {page.errors[:3]}")
    page.context.close()

    # GP's additions (3 Dec 2026): a mill's own price sheet in its 41 columns (made up): its rate card and the freight said on the
    # check, the sheet's notes and the C2FO price as their own columns, the basis stated; Uploads shows the rate cards, the
    # templates and (an admin's) the settings; on a computer and an iPhone 13
    import made_up
    ms_path = os.path.join(data, "mu mill sheet.xlsx")
    with open(ms_path, "wb") as f:
        f.write(made_up.mill_sheet_xlsx())
    # (its rate card worked back, the freight and the basis said: on the server's check, checks/calculator_checks.py; GP's answer
    # 48: Bulk upload's side panel shows Line, Fabric, Should-cost and Status only)
    page = tab("light")
    open_at(page, "rightcost?new=bulk", None)          # IA v3 (part G3): no buttons over the list
    page.wait_for_selector(".popup .bulk-zone", timeout=60000)
    page.set_input_files(".popup .bulk input[type=file]", ms_path)
    page.wait_for_selector(".popup .bulk-read:has-text('lines')", timeout=60000)
    page.click(".popup .bulk-check")
    page.wait_for_selector(".popup .bulk-done .bulk-rc", timeout=120000)          # dec11 part I: added when the check ends, no Import
    page.keyboard.press("Escape")
    page.wait_for_function("() => state.rows && state.rows.some(r => r.code === 'MUAR001')", timeout=120000)
    # AG Grid's heading is drawn again a moment after the list (dec11 C15): waited for until it carries the basis, or 60 s
    page.wait_for_function("() => { const g = document.querySelector('.grid :is(th, .ag-header-cell)[data-col=should]'); "
                           "return CALC.data && CALC.data.basis && !!g && /Price basis/.test(HELP(g)); }".replace("HELP(g)", HEAD_HELP), timeout=60000)
    # IA v3 (part G3): behind the Should-cost header's ⓘ; AG Grid's heading keeps its own name, the help its description (C16)
    basis_txt = page.evaluate("() => { const g = document.querySelector('.grid :is(th, .ag-header-cell)[data-col=should]'); return " + HEAD_HELP + "; }") or ""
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
    on = page.evaluate("() => document.querySelector(\".calc-whatif .calc-keep :is(wa-switch, input[type=checkbox])\").checked")          # a wa-switch (named by the words in it), or a tick box before Web Awesome is in
    steps = page.locator(".calc-whatif .calc-step").count()
    page.fill(".calc-whatif input[aria-label='The mill asks, per cent']", "30")
    page.dispatch_event(".calc-whatif input[aria-label='The mill asks, per cent']", "change")
    page.wait_for_selector(".calc-whatif .calc-claimline", timeout=60000)
    line = page.inner_text(".calc-whatif .calc-claimline")
    red = page.locator(".calc-whatif .calc-claimline.red").count()
    with page.expect_download(timeout=60000) as dl:
        page.click(".calc-whatif :is(button, wa-button):has-text('Download (CSV)')")
    csv_head = open(dl.value.path(), encoding="utf-8-sig").readline()
    check("What-if (iFactory v2): five steps; the switch \"Overhead and margin stay the same in rupees\" on by default; a 30% claim gives the red "
          "line in rupees; Download (CSV) gives the table with Yarn kg/m", on and steps >= 5 and red == 1 and "Rs" in line and "more than" in line
          and "Yarn kg/m" in csv_head, f"{on} {steps} {line!r} {csv_head[:200]!r}")
    page.fill(".calc-whatif input[aria-label='Index now']", "110")
    page.dispatch_event(".calc-whatif input[aria-label='Index now']", "change")
    page.wait_for_selector("[data-testid=index-verdict]", timeout=60000)
    verdict = page.inner_text("[data-testid=index-verdict]")
    ix_rows = page.locator(".calc-ixgrid :is(tbody tr, .ag-row)").count()
    check("What-if step 5: the index clause typed by hand (100 to 110, band 3%) gives its verdict and a row per fabric",
          bool(verdict) and ix_rows >= 1 and not page.errors, f"{verdict!r} {ix_rows} {page.errors[:3]}")
    # a fabric's Negotiation tab: the mill's own cost break-up, typed and saved
    page.click(".main .tabs .tab:has-text('Items')")
    page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code", timeout=60000)
    page.locator(".grid :is(tbody tr, .ag-row) td .code", has_text="B-1").first.click()
    page.wait_for_selector(".dhead h1")
    page.click(".tabs.dtabs .tab:has-text('Negotiation')")
    page.wait_for_selector(".calc-bu input[type=number]", timeout=60000)
    first_in = page.locator(".calc-bu input[type=number]").first
    first_in.fill("999")
    first_in.dispatch_event("change")
    page.wait_for_selector(".calc-bu .calc-butot.red")
    page.click(".calc-bu :is(.btn.fill, wa-button.bu-save)")
    page.wait_for_selector(".calc-bu p.muted:has-text('Saved 1 time')", timeout=30000)
    check("A fabric's Negotiation tab: the mill's own cost break-up, a line typed above should-cost shows red, and is saved with the mill's quote",
          not page.errors, str(page.errors[:3]))
    # the list leaves a quote's cost lines out (6,000 quotes draw quickly); its Costing tab asks for the one row, the brain's lines
    page.click(".tabs.dtabs .tab:has-text('Costing')")
    page.wait_for_selector(".buckets .bk", timeout=30000)
    listed = [r for r in page.evaluate("() => state.rows.map(r => [r.code, 'buckets' in r, 'terms' in r])") if r[0] == "B-1"]
    check("Right cost's list carries no quote detail the page never reads (cost lines, terms, the notes behind the sheet column); a quote's Costing tab still shows its "
          "cost lines", page.locator(".buckets .bk").count() >= 5 and listed and not listed[0][2] and not page.errors, f"{listed} {page.errors[:3]}")
