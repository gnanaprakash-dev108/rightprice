"""Dec 11 parts E and G (Rates and settings as editable sheets, track 3; GP, 11 Dec 2026) in a browser, called from
check_browser.py's section "rates" with one line. Mill rate card's Standard sheet: the 14 tables in the order of E2 (Class_Defaults
as its three cards), packed in 3 CSS columns at 1366 x 900 (part L, GP 14 Dec 2026), every figure a box for whoever may edit rates, no chips, no Edit button, no Mill
picker, the sheet tabs (Standard first); Calculation settings in its 3 columns and Supplier cost ratios below; the rate
master's 22 sheets each shown once (4 on Market prices); the ⓘ; the old addresses (E8); check and safeguard items 2
(two tables, one Save, one version, the source as Basis; Undo; 409 keeping the boxes; a blank new row refused), 5 (one
General figure, one weave's group and one Tool unsure figure in one Save; K's every digit; Tool unsure refused after the
rates were saved) and 6 (a Buyer sees text only, a Viewer no Rates and settings); check 17's column fit for the three
sheets at 1366 x 900; an iPhone 13; and the example fabric (Qlty-1 on the made-up master) the same before and after. An app
of its own with user roles on, on the made-up data the run's setup loaded; every figure changed here is put back. `cb` is
check_browser itself (App, DESK, INIT, IGNORE)."""
import json
import time
import urllib.error
import urllib.request
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

ADMIN = "gp@example.com"
PEOPLE = (("r@example.com", "Rates editor"), ("b@example.com", "Buyer"), ("v@example.com", "Viewer"))
# the cards in GP's order of 14 Dec 2026 (the cost table; [table, view]; the Rate card packs them in CSS columns, part L)
COLUMNS = [[(t, t) for t in ("Warp_Crimp", "Dye_Wastage", "Reed_Width", "Weaving_Types", "Warp_Sizing", "Yarn_Dyeing", "Piece_Dye_Shades",
                             "Dye_Process", "Print_Methods", "Finishing_Base", "Finishing_Rates", "Dobby_Charges", "Class_Defaults", "Final_Wastage",
                             "Weft_Options", "Mill_Tier", "Quantity_Terms", "Order_Slab", "Mill_Sheet_Terms")]]
OFF_SCREEN = ["Weaving_Uplifts"]          # the Pattern and Loom type lists only: GP, 14 Dec 2026, its uplifts off the screen
CALC = [[("Settings", "general"), ("Tool_unsure", "unsure")], [("Weaves", "Weaves")], [("Content_Groups", "Content_Groups")]]
MARKET = ["Yarn_Rates", "Market_Yarn", "Cotton_Prices", "Fibre_Factors"]          # Market prices' tables

# check 17 at 1366 x 900: what on the page is cut, scrolls sideways or is wider than it needs. fill (the Rate card, part L, GP 14 Dec
# 2026): each table fills its card instead (C8: at most 24 px between the table's right edge and the card's inner right edge)
FIT = """(fill) => {
  const out = [], px = v => parseFloat(v) || 0;
  if (document.documentElement.scrollWidth - innerWidth > 1) out.push('the page scrolls sideways');
  for (const w of document.querySelectorAll('.pg .rs-wrap')) {
    const t = w.querySelector('table'), name = (w.closest('section') || {}).id || (w.closest('section') || {dataset: {}}).dataset.table;
    if (w.scrollWidth > w.clientWidth + 1) out.push(name + ': scrolls sideways inside its card');
    const card = w.closest('section');
    if (card && card.scrollWidth > card.clientWidth + 1) out.push(name + ': wider than its card');
    if (t && w.getBoundingClientRect().width > t.getBoundingClientRect().width + 2) out.push(name + ': the box wider than its table');
    if (!t) continue;
    if (fill && card) { const cs = getComputedStyle(card), gap = card.getBoundingClientRect().right - px(cs.paddingRight) - px(cs.borderRightWidth) - t.getBoundingClientRect().right;
      if (gap > 24) out.push(name + ': ' + Math.round(gap) + ' px between the table and the inner right edge of its card'); }
    const cols = [];
    for (const tr of t.rows) [...tr.cells].forEach((c, i) => {
      const hid = c.querySelector('.visually-hidden');
      if (c.colSpan > 1 || (hid && hid.textContent.trim() === c.textContent.trim())) return;          // a heading for screen readers only
      const r = document.createRange(); r.selectNodeContents(c);
      let need = r.getBoundingClientRect().width;
      for (const el of c.querySelectorAll('input, select')) need = Math.max(need, el.getBoundingClientRect().width);
      const pad = px(getComputedStyle(c).paddingLeft) + px(getComputedStyle(c).paddingRight);
      cols[i] = cols[i] || {w: 0, need: 0}; cols[i].w = Math.max(cols[i].w, c.getBoundingClientRect().width); cols[i].need = Math.max(cols[i].need, need + pad);
      if (c.scrollWidth > c.clientWidth + 1) out.push(name + ': a cell cut: ' + c.textContent.trim().slice(0, 30));
      for (const cut of c.querySelectorAll('.rs-cut')) if (cut.scrollWidth > cut.clientWidth + 1 && cut.title !== cut.textContent) out.push(name + ': capped words without their hover: ' + cut.textContent.slice(0, 30));
      for (const b of c.querySelectorAll('input.rs-in')) if (b.scrollWidth > b.clientWidth + 1) out.push(name + ': a box cuts its figure: ' + b.value);
      if (c.tagName === 'TH') { const tops = new Set([...r.getClientRects()].map(x => Math.round(x.top))); if (tops.size > 2) out.push(name + ': a heading on ' + tops.size + ' lines: ' + c.textContent.trim()); }
    });
    if (!fill) cols.forEach((c, i) => { if (c && c.w > c.need + 8 + 2) out.push(name + ': column ' + (i + 1) + ' ' + Math.round(c.w) + ' px for ' + Math.round(c.need) + ' px'); });
  }
  return out;
}"""


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    App, DESK, INIT, IGNORE = cb.App, cb.DESK, cb.INIT, cb.IGNORE
    app = App(data, {"RIGHTPRICE_ADMINS": ADMIN})
    k = "Dec 11 E, G:"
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

            def at(page, address, wait=".pg .rs-sheet, .pg .rs-bar, .main .ua-nopage"):
                page.goto(f"{app.base}/?at={time.time()}#{address}")
                page.wait_for_selector(wait)
                page.wait_for_function("() => !document.querySelector('.pg .skel, .pg .skelpage')")
                page.wait_for_timeout(300)

            def rc_cards(page):
                """The Rate card's cards in order ([table, view]) and how many columns they stand in."""
                return page.evaluate("() => { const cs = [...document.querySelectorAll('.pg .rs-sheet .rc-cols > section.rs-table')]; "
                                     "return [cs.map(s => [s.dataset.table, s.dataset.view]), new Set(cs.map(s => Math.round(s.getBoundingClientRect().left))).size]; }")

            def cards(page):
                return page.evaluate("() => [...document.querySelectorAll('.pg .rs-sheet .rs-cols > .rs-col')].map(c => "
                                     "[...c.querySelectorAll(':scope > section.rs-table')].map(s => [s.dataset.table, s.dataset.view]))")

            def saved(page):
                """Save clicked; a placeholder warning answered "Save anyway"; the page drawn again."""
                page.evaluate("() => document.querySelectorAll('.pg .rs-msg .notice').forEach(n => n.remove())")     # an earlier notice is not the answer
                page.click(".pg [data-act=save]")
                done = ("() => document.querySelector('.scrim.confirm') || (!document.querySelector('.pg [data-act=save][aria-busy]') && "
                        "(!document.querySelector('.pg [data-act=save]') || document.querySelector('.pg [data-act=save]').disabled "
                        "|| document.querySelector('.pg .rs-msg .notice')))")
                page.wait_for_function(done)
                if page.locator(".scrim.confirm").count():
                    page.click(".scrim.confirm button.fill")
                    page.wait_for_function(done)
                page.wait_for_timeout(400)

            def box(page, sheet, row_words, col=None, kind="input"):
                tr = page.locator(f".pg .rs-table[data-table='{sheet}'] :is(tbody tr, .ag-row)").filter(has_text=row_words).first
                return tr.locator(f"{kind}.rs-in" + (f"[data-col='{col}']" if col else "")).first

            # ------------------------------------------------------------ an admin, on a computer: the three sheets' layout
            page = person()
            at(page, "ratecard")
            std, n_cols = rc_cards(page)
            tabs = [x.strip() for x in page.locator(".pg .rs-sheettabs .rs-stab").all_inner_texts()]
            on = page.inner_text(".pg .rs-stab.on").strip()
            n_boxes = page.locator(".pg .rs-sheet input.rs-in, .pg .rs-sheet select.rs-in").count()
            old = (page.locator(".pg .rs-chips, .pg .rs-pick").count(), page.locator(".pg .rs-sheet button:has-text('Edit')").count())
            create = page.locator(".pg .rs-create").count()
            new_cost = page.locator(".main .fab:visible, .main button:has-text('New cost'):visible").count()
            fit = {"ratecard": page.evaluate(FIT, True)}
            check(f"{k} Mill rate card's Standard sheet: the 19 tables in GP's order of 14 Dec 2026 (the cost table) packed in 3 columns (part L), "
                  "Class_Defaults as one card (Overhead, margin, weaving wastage); every figure a box, no chips, no Edit button, no Mill picker; "
                  "the sheet tabs with Standard first and on, + Create new; no New cost button",
                  std == [list(x) for c in COLUMNS for x in c] and n_cols == 3 and tabs and tabs[0] == "Standard" and on == "Standard" and n_boxes > 100
                  and old == (0, 0) and create == 1 and new_cost == 0 and not page.errors, f"{std} {n_cols} {tabs} {on} {n_boxes} {old} {create} {new_cost} {page.errors[:3]}")
            at(page, "settings")
            calc = cards(page)
            full = page.evaluate("() => [...document.querySelectorAll('.pg .st-full section.rs-table')].map(s => s.dataset.table)")
            unsure = page.locator("#trust-settings input[data-name]").count()
            cc_line = page.inner_text("#st-checks") if page.locator("#st-checks").count() else ""
            k_shown = box(page, "Settings", "Yarn weight constant K").input_value()
            k_held = next(r for r in api("/api/table/Settings")["rows"] if r[0] == "Yarn weight constant K")[1]
            picks = page.locator(".pg .rs-pick").count() + page.locator(".pg .rs-sheettabs").count()
            new_cost += page.locator(".main .fab:visible, .main button:has-text('New cost'):visible").count()
            fit["settings"] = page.evaluate(FIT, True)          # GP, 17 Dec 2026 ("use the whole page"): its tables fill their cards
            at(page, "freight")
            fr = page.evaluate("() => [...document.querySelectorAll('.pg .rs-cols > .rs-col')].map(c => [...c.querySelectorAll(':scope > section')].map(s => s.dataset.table || s.className))")
            fr_boxes = page.locator(".pg table.freight-lanes input.rs-in").count()
            picks += page.locator(".pg .rs-pick").count() + page.locator(".pg .rs-sheettabs").count()
            new_cost += page.locator(".main .fab:visible, .main button:has-text('New cost'):visible").count()
            fit["freight"] = page.evaluate(FIT, True)
            check(f"{k} Calculation settings in 3 columns (General and Tool unsure with its 7 boxes, then the Create cost checks line; Weave list; "
                  "Content groups) and Supplier cost ratios below; K shows every digit as held; Freight charges' lanes (boxes) on the left, "
                  "the Default, Excel template and History on the right; neither has a Mill picker or sheet tabs; no New cost button",
                  [[list(x) for x in c] for c in calc] == [[["Settings", "general"], ["Tool_unsure", "unsure"], [None, None]], [["Weaves", "Weaves"]], [["Content_Groups", "Content_Groups"]]]
                  and full == ["Supplier_Benchmarks"] and unsure == 7 and cc_line.startswith("Create cost checks") and "Weave merge suggestions:" in cc_line
                  and float(k_shown) == float(k_held) and k_shown == f"{k_held}" and fr[0] == ["Lanes"] and fr[1][0] == "Default" and len(fr[1]) == 3
                  and fr_boxes > 0 and picks == 0 and new_cost == 0 and not page.errors,
                  f"{calc} {full} {unsure} {cc_line!r} {k_shown} {k_held} {fr} {fr_boxes} {picks} {new_cost} {page.errors[:3]}")
            check(f"{k} check 17 at 1366 x 900: on the three sheets no cell or box is cut (a capped words column ends in … with the whole "
                  "text in the hover), no card scrolls sideways, no column wider than its widest cell or heading line plus padding and 8 px, "
                  "headings on two lines at most, each table's box no wider than the table; each table fills its card (C8: 24 px at most; on Calculation settings and Freight charges too since GP's 17 Dec 2026 'use the whole page')", not any(fit.values()), str(fit)[:900])
            # E9: the rate master's 28 sheets each shown once: 23 here, 4 on Market prices; Weaving_Uplifts off the screen (GP, 14 Dec 2026)
            here = sorted({t for c in COLUMNS for t, _ in c} | {"Settings", "Weaves", "Content_Groups", "Supplier_Benchmarks"})
            check(f"{k} E9: the rate master's 28 sheets each shown once: 19 on the Rate card (Final process wastage, GP 15 Dec 2026), 4 on Calculation settings, 4 Market prices'; "
                  "the pattern and loom uplifts off the screen",
                  len(here) == 23 and set(here) | set(MARKET) | set(OFF_SCREEN) == set(meta["tables"]) and len(meta["tables"]) == 28,
                  f"{here} {sorted(set(meta['tables']) - set(here) - set(MARKET))}")

            # the ⓘ: the explanation behind it, opened by a click, closed by Escape
            at(page, "ratecard")
            page.click(".pg .rs-bar .rs-info")
            shown = page.locator(".pg .rs-bar .rs-infop").is_visible() and "rate master" in page.inner_text(".pg .rs-bar .rs-infop")
            page.keyboard.press("Escape")
            page.wait_for_timeout(100)
            check(f"{k} no explanation on the page beyond one line; the rest opens from the ⓘ beside it and Escape closes it",
                  shown and not page.locator(".pg .rs-bar .rs-infop").is_visible() and not page.errors, page.errors[:3])

            # E8: the old addresses, through shell-base.js "moved": the sheet scrolled to that table
            moved = {}
            want = {"rates": ("ratecard", ""), "rates/Dobby_Charges": ("ratecard/Dobby_Charges", "Dobby_Charges"),
                    "ratecard/Print_Methods": ("ratecard/Print_Methods", "Print_Methods"), "ratecard/weaving": ("ratecard/weaving", "Weaving_Types"),
                    "ratecard/wastage": ("ratecard/wastage", "Class_Defaults"), "settings/Mill_Tier": ("ratecard/Mill_Tier", "Mill_Tier"),
                    "settings/Order_Slab": ("ratecard/Order_Slab", "Order_Slab"), "rates/Weaves": ("settings/Weaves", "Weaves"),
                    "rates/Content_Groups": ("settings/Content_Groups", "Content_Groups"), "rates/Settings": ("settings/Settings", "Settings"),
                    "settings/general": ("settings/general", "Settings"), "settings/supplier-ratios": ("settings/supplier-ratios", "Supplier_Benchmarks"),
                    "settings/unsure": ("settings/unsure", "trust-settings")}
            for addr in want:
                page.goto(f"{app.base}/?at={time.time()}#{addr}")
                page.wait_for_selector(".pg .rs-sheet")
                page.wait_for_timeout(500)
                moved[addr] = (page.url.split("#", 1)[1], page.evaluate("() => { const s = document.querySelector('.pg .rs-asked'); return s ? (s.id === 'trust-settings' ? s.id : s.dataset.table) : ''; }"))
            for addr in ("cost-checks", "settings/checks"):
                page.goto(f"{app.base}/?at={time.time()}#{addr}")
                page.wait_for_selector(".pg .cc-limits")
                moved[addr] = (page.url.split("#", 1)[1], page.locator(".pg .cc-limits :is(tbody tr, .ag-row)").count() > 0)
            want.update({"cost-checks": ("settings/checks", True), "settings/checks": ("settings/checks", True)})
            check(f"{k} E8: every old address (#rates/<table>, #settings/<rate card table>, an old chip) opens the sheet scrolled to that "
                  "table; #cost-checks and #settings/checks open the Create cost checks page",
                  moved == want and not page.errors, f"{ {a: v for a, v in moved.items() if want.get(a) != v} } {page.errors[:3]}")

            # ------------------------------------------------------------ item 2: two tables, one Save, one version
            at(page, "ratecard")
            v0 = api("/api/rates/versions")["in_use"]["id"]
            yd0 = api("/api/table/Yarn_Dyeing")
            y_box, c_box = box(page, "Yarn_Dyeing", "Medium"), page.locator(".pg #rc-Class_Defaults :is(tbody tr, .ag-row)").first.locator("input.rs-in").first
            y_was, c_was = y_box.input_value(), c_box.input_value()
            yv = float(y_was.replace(",", "")) + 1000
            y_new, c_new, c_col = f"{yv:g}", f"{float(c_was) + 0.5:g}", c_box.get_attribute("data-col")
            y_typed = f"{yv:,.0f}" if yv.is_integer() else y_new          # 1,142: Indian commas (the same as Western below a lakh)
            y_box.fill(y_new)
            c_box.fill(c_new)
            page.keyboard.press("Tab")
            yellow = page.evaluate("() => document.querySelectorAll('.pg .rs-box.rs-edited').length")
            label = page.inner_text(".pg [data-act=save]").strip()
            # Undo changes: every box back, nothing saved
            page.click(".pg [data-act=undo]")
            undone = (y_box.input_value(), c_box.input_value(), page.inner_text(".pg [data-act=save]").strip(), page.locator(".pg .rs-box.rs-edited").count())
            # typed again, with Indian commas; Save without a source asks for it
            y_box.fill(y_typed)
            c_box.fill(c_new)
            page.click(".pg [data-act=save]")
            page.wait_for_selector(".pg .rs-msg .notice")
            ask_source = page.inner_text(".pg .rs-msg").strip()
            page.fill(".pg .rs-source", "Made-up rate letter")
            saved(page)
            after_msg = page.inner_text(".pg .rs-msg").strip() if page.locator(".pg .rs-msg").count() else ""
            v1 = api("/api/rates/versions")["in_use"]
            yd1, cd1 = api("/api/table/Yarn_Dyeing"), api("/api/table/Class_Defaults")
            b_y, b_c = yd1["columns"].index("Basis"), cd1["columns"].index("Basis")
            med = next(r for r in yd1["rows"] if r[0] == "Medium")
            first_pct = cd1["rows"][0][cd1["columns"].index(c_col)]
            others_kept = [r[b_y] for r in yd1["rows"] if r[0] != "Medium"] == [r[b_y] for r in yd0["rows"] if r[0] != "Medium"]
            check(f"{k} item 2: two figures in two Standard tables turn yellow and read \"Save · 2 changes\"; Undo changes puts both back "
                  "(nothing saved); typed again (Indian commas) Save asks for the source first, then keeps one rate version holding both "
                  "(Class_Defaults' % stored as a fraction), the source as the changed rows' Basis only",
                  yellow == 2 and label == "Save · 2 changes" and undone == (y_was, c_was, "Save", 0) and "source" in ask_source.lower()
                  and v1["id"] == v0 + 1 and "Yarn_Dyeing" in (v1["reason"] or "") and "Class_Defaults" in (v1["reason"] or "")
                  and abs(float(med[1]) - float(y_new)) < 1e-9 and med[b_y] == "Made-up rate letter" and cd1["rows"][0][b_c] == "Made-up rate letter"
                  and abs(float(first_pct) - round(float(c_new) / 100, 6)) < 1e-9 and others_kept and not page.errors,
                  f"{yellow} {label!r} {undone} {ask_source!r} {after_msg!r} {v0} {v1} {med} {cd1['rows'][0]} {first_pct} {others_kept} {page.errors[:3]}")
            # a save from an older version: 409, the boxes kept; nothing of theirs saved (checks/rate_conflict_browser.py)
            __import__("checks.rate_conflict_browser").rate_conflict_browser.run(page, api, at, check)
            # + Row on Class_Defaults with a blank figure: refused, naming the card and the row
            at(page, "ratecard")
            page.click(".pg #rc-Class_Defaults .rs-add")
            new_row = page.locator(".pg #rc-Class_Defaults :is(tbody tr, .ag-row)").last
            if new_row.locator("select.rs-in").count():
                new_row.locator("select.rs-in").first.select_option(index=1)
            ins = new_row.locator("input.rs-in")
            for i in range(ins.count() - 1):
                ins.nth(i).fill("Made-up route" if ins.nth(i).get_attribute("data-col") == "Route" else "5")
            vb = api("/api/rates/versions")["in_use"]["id"]
            page.click(".pg [data-act=save]")
            page.wait_for_selector(".pg .rs-msg .notice")
            blank = page.inner_text(".pg .rs-msg").strip()
            page.click(".pg [data-act=undo]")
            check(f"{k} item 2: + Row on Class_Defaults with a blank figure is refused before saving, naming the card and the row",
                  "Overhead, margin, weaving wastage: the new row" in blank and " has no " in blank and "Nothing was saved" in blank
                  and api("/api/rates/versions")["in_use"]["id"] == vb and not page.errors, f"{blank!r} {page.errors[:3]}")
            # a figure that is not a number by the one rule (review, serious 2): "1,45" (not real grouping), "0x10", "1e2" marked, Save
            # refused naming the card and the row, nothing saved
            vb = api("/api/rates/versions")["in_use"]["id"]
            bad_boxes = [box(page, "Yarn_Dyeing", "Medium"), page.locator(".pg #rc-Class_Defaults :is(tbody tr, .ag-row)").first.locator("input.rs-in").first]
            bad_boxes[0].fill("1,45")
            bad_boxes[1].fill("0x10")
            page.keyboard.press("Tab")
            marked = [b.get_attribute("aria-invalid") for b in bad_boxes] + [page.locator(".pg .rs-box.rs-bad").count()]
            page.click(".pg [data-act=save]")
            page.wait_for_selector(".pg .rs-msg .notice")
            refused = page.inner_text(".pg .rs-msg").strip()
            bad_boxes[1].fill("1e2")
            page.click(".pg [data-act=save]")
            page.wait_for_function("() => (document.querySelector('.pg .rs-msg') || {}).innerText.includes('1e2')")
            refused2 = page.inner_text(".pg .rs-msg").strip()
            page.click(".pg [data-act=undo]")
            check(f"{k} review: \"1,45\" and \"0x10\" / \"1e2\" typed as figures are marked (aria-invalid) and Save refuses them, naming the card "
                  "and the row; nothing is saved",
                  marked == ["true", "true", 2] and refused.count("is not a number") == 2 and "(Medium)" in refused and '"1,45"' in refused
                  and '"0x10"' in refused and '"1e2"' in refused2 and "Nothing was saved" in refused
                  and api("/api/rates/versions")["in_use"]["id"] == vb and not page.errors, f"{marked} {refused!r} {refused2!r} {page.errors[:3]}")
            # put the rates back as found (a new version holding v0's figures)
            back = api("/api/rates/restore", {"version_id": v0, "in_use_id": api("/api/rates/versions")["in_use"]["id"]})
            page.context.close()

            # ------------------------------------------------------------ item 5: Calculation settings' one Save
            page = person()
            at(page, "settings")
            v0 = api("/api/rates/versions")["in_use"]["id"]
            kb = box(page, "Settings", "Yarn weight constant K")
            k_was = kb.input_value()
            kb.fill("0.000597")
            weave = page.locator(".pg .rs-table[data-table='Weaves'] :is(tbody tr, .ag-row)").nth(1)
            w_name, w_sel = weave.locator("td").first.inner_text().strip(), weave.locator("select.rs-in")
            w_was = w_sel.input_value()
            w_to = next(o for o in w_sel.locator("option").all_inner_texts() if o and o != w_was)
            w_sel.select_option(w_to)
            tu = page.locator("#trust-settings input[data-name]").first
            tu_name, tu_was = tu.get_attribute("data-name"), tu.input_value()
            tu_new = float(tu_was) + 1
            tu.fill(f"{tu_new:g}")
            count = page.inner_text(".pg [data-act=save]").strip()
            source_line = page.locator(".pg .rs-source").is_visible()
            saved(page)
            v1 = api("/api/rates/versions")["in_use"]
            st = api("/api/app-settings")
            held_k = next(r for r in api("/api/table/Settings")["rows"] if r[0] == "Yarn weight constant K")[1]
            held_w = next(r for r in api("/api/table/Weaves")["rows"] if r[0] == w_name)[1]
            k_after = box(page, "Settings", "Yarn weight constant K").input_value()
            check(f"{k} item 5: one General figure (K), one weave's group ({w_name}: {w_was} to {w_to}) and one Tool unsure figure read "
                  "\"Save · 3 changes\" with no source line (Settings and Weaves have none); one Save keeps one rate version and the Tool unsure "
                  "change; K shows every digit after the Save",
                  count == "Save · 3 changes" and not source_line and v1["id"] == v0 + 1 and abs(float(held_k) - 0.000597) < 1e-12
                  and held_w == w_to and next(x["value"] for x in st["settings"] if x["name"] == tu_name) == tu_new
                  and any(x["name"] == tu_name and x["new"] == tu_new for x in st["log"]) and k_after == "0.000597" and not page.errors,
                  f"{count!r} {source_line} {v0} {v1} {held_k} {held_w} {st['log'][:3]} {k_after} {page.errors[:3]}")
            # Tool unsure refused after the rates were saved: "Rates saved. Tool unsure not saved: ...", its boxes kept
            at(page, "settings")
            box(page, "Settings", "Yarn weight constant K").fill(k_was)
            page.locator(".pg .rs-table[data-table='Weaves'] :is(tbody tr, .ag-row)").nth(1).locator("select.rs-in").select_option(w_was)
            page.locator(f"#trust-settings input[data-name='{tu_name}']").fill("99999")
            page.route("**/api/app-settings", lambda r: r.fulfill(status=400, content_type="application/json",
                                                                 body=json.dumps({"detail": "Made-up refusal: out of range."}))
                       if r.request.method == "POST" else r.continue_())
            page.click(".pg [data-act=save]")
            page.wait_for_selector(".pg .rs-msg .notice")
            page.unroute("**/api/app-settings")
            page.errors[:] = [e for e in page.errors if "status of 400" not in e]
            words = page.inner_text(".pg .rs-msg").strip()
            kept = page.locator(f"#trust-settings input[data-name='{tu_name}']").input_value()
            v2 = api("/api/rates/versions")["in_use"]["id"]
            held_k = next(r for r in api("/api/table/Settings")["rows"] if r[0] == "Yarn weight constant K")[1]
            check(f"{k} item 5: Tool unsure refused after the rates were saved says \"Rates saved. Tool unsure not saved: ...\"; the rates "
                  "are saved (K and the weave's group back), the Tool unsure box keeps what was typed",
                  words.startswith("Rates saved. Tool unsure not saved: Made-up refusal") and kept == "99999" and v2 == v0 + 2
                  and abs(float(held_k) - float(k_was)) < 1e-12 and not page.errors, f"{words!r} {kept} {v2} {held_k} {page.errors[:3]}")
            # ... and the next Save (review, serious 1): the page was read again, so only Tool unsure is sent: no 409, K stays as saved
            k_box = box(page, "Settings", "Yarn weight constant K").input_value()
            count1 = page.inner_text(".pg [data-act=save]").strip()
            page.locator(f"#trust-settings input[data-name='{tu_name}']").fill(f"{tu_new + 1:g}")
            sent = []
            page.on("request", lambda q: sent.append(f"{q.method} {q.url.split('/api/')[-1]}") if "/api/" in q.url and q.method != "GET" else None)
            saved(page)
            words2 = page.locator(".pg .rs-msg").inner_text().strip() if page.locator(".pg .rs-msg .notice").count() else ""
            v3 = api("/api/rates/versions")["in_use"]["id"]
            held_k2 = next(r for r in api("/api/table/Settings")["rows"] if r[0] == "Yarn weight constant K")[1]
            tu_held = next(x["value"] for x in api("/api/app-settings")["settings"] if x["name"] == tu_name)
            check(f"{k} item 5: after \"Rates saved. Tool unsure not saved\" the rate boxes show the saved figures (K {k_was}) and only Tool "
                  "unsure counts (\"Save · 1 change\"); the next Save sends Tool unsure alone: no conflict, K and the rate version as saved",
                  k_box == k_was and count1 == "Save · 1 change" and not words2 and sent == ["POST app-settings"] and v3 == v2
                  and abs(float(held_k2) - float(k_was)) < 1e-12 and tu_held == tu_new + 1 and not page.errors,
                  f"{k_box!r} {count1!r} {words2!r} {sent} {v2} {v3} {held_k2} {tu_held} {page.errors[:3]}")
            api("/api/app-settings", {"values": {s["name"]: s["value"] for s in st["settings"]} | {tu_name: float(tu_was)}})          # as found
            page.context.close()

            # ------------------------------------------------------------ leaving by the side menu or Back with a box changed (review, 12 Dec 2026)
            page = person()
            at(page, "settings")                  # an earlier address in the same page, for Back
            for back_to in ("#dashboard", "#settings"):          # two steps back, for a second Back while the box asks
                page.evaluate(f"() => {{ location.hash = '{back_to}'; }}")
                page.wait_for_function(f"() => location.hash === '{back_to}'")
                page.wait_for_timeout(300)
            page.evaluate("() => { location.hash = '#ratecard'; }")
            page.wait_for_selector(".pg .rs-table[data-table='Weaving_Types'] tbody input.rs-in")
            page.wait_for_timeout(300)
            fig = page.locator(".pg .rs-table[data-table='Weaving_Types'] tbody input.rs-in").first
            was = fig.input_value()
            typed = "0.777" if was.strip() != "0.777" else "0.778"
            fig.fill(typed)
            leave_q = ":is(.scrim .dialog.rs-leave, .scrim.leave)"          # the page's question, or the router's (RP.beforeLeave, its scrim)
            # with the router's RP.beforeLeave (FE-Shell, dec11 E15) the address asked for shows while it asks, and the sheet's
            # address is put back on Stay; with RP.holdRoute (FE-Rates-Shared) the sheet's address stays while it asks
            asked_at = "#dashboard" if page.evaluate("() => !!RP.beforeLeave") else "#ratecard"

            def menu_home():
                page.evaluate("() => document.querySelector('.rail .item[data-id=\"home\"]').click()")
                page.wait_for_selector(leave_q)
                page.wait_for_timeout(200)
            menu_home()
            held = (page.evaluate("() => location.hash"), page.locator(".pg .rs-sheet").count() > 0)
            page.click(f"{leave_q} button:has-text('Stay')")
            page.wait_for_timeout(300)
            stay = (page.evaluate("() => location.hash"), fig.input_value(), page.inner_text(".pg [data-act=save]").strip(), page.locator(leave_q).count())
            page.go_back()                     # Back: asked too; Stay keeps the figure
            page.wait_for_selector(leave_q)
            page.click(f"{leave_q} button:has-text('Stay')")
            page.wait_for_timeout(300)
            back_stay = (page.evaluate("() => location.hash"), fig.input_value())
            # a second Back while the box asks (dec11 table step review): Stay returns to the page's own step however far Back went,
            # and the next Back asks again; a step the page pushed itself (a popup's) is kept by Stay
            where = lambda: (page.evaluate("() => location.hash"), page.evaluate("() => window.navigation ? navigation.currentEntry.index : -1"))
            own = where()
            page.go_back()
            page.wait_for_selector(leave_q)
            page.go_back()
            page.wait_for_timeout(400)
            twice_asked = page.locator(leave_q).count()
            page.click(f"{leave_q} button:has-text('Stay')")
            page.wait_for_function(f"() => location.hash === '#ratecard' && !document.querySelector('{leave_q}')")
            page.wait_for_timeout(300)
            twice = (where(), fig.input_value())
            page.go_back()
            page.wait_for_selector(leave_q, timeout=5000)
            page.click(f"{leave_q} button:has-text('Stay')")
            page.wait_for_timeout(400)
            again_stay = where()
            page.evaluate("() => history.pushState({ madeUpStep: 1 }, '', location.href)")
            pushed = where()
            menu_home()
            page.click(f"{leave_q} button:has-text('Stay')")
            page.wait_for_timeout(400)
            kept_step = where()
            check(f"{k} Back twice while \"Unsaved changes\" asks, then Stay: back on the page's own step (not one step short); the next Back asks "
                  "again; a step the page pushed itself (a popup's) is kept by Stay",
                  own[0] == "#ratecard" and twice_asked == 1 and twice == (own, typed) and again_stay == own and pushed[1] == own[1] + 1
                  and kept_step == pushed and not page.errors, f"{own} {twice_asked} {twice} {again_stay} {pushed} {kept_step} {page.errors[:3]}")
            menu_home()
            page.click(f"{leave_q} button:has-text('Discard')")
            page.wait_for_function("() => location.hash === '#dashboard' && !document.querySelector('.pg .rs-sheet')")
            gone = page.evaluate("() => location.hash")
            check(f"{k} leaving with a box changed: the side menu asks (the sheet stays until answered); Stay keeps the figure "
                  "and its count; Back asks too; Discard goes to the page picked; nothing saved",
                  held == (asked_at, True) and stay == ("#ratecard", typed, "Save · 1 change", 0) and back_stay == ("#ratecard", typed)
                  and gone == "#dashboard" and not page.errors, f"{held} {stay} {back_stay} {gone} {page.errors[:3]}")
            page.context.close()

            # the page already open picked again in the side menu (confirm review, 12 Dec 2026): the shell keeps that page as it is,
            # so nothing is asked (asking there looped) and nothing is lost: the figure typed, its count, the same page box
            page = person()
            at(page, "ratecard")
            fig = page.locator(".pg .rs-table[data-table='Weaving_Types'] tbody input.rs-in").first
            was = fig.input_value()
            typed = "0.777" if was.strip() != "0.777" else "0.778"
            fig.fill(typed)
            page.evaluate("() => { document.querySelector('.pg .rs-sheet').dataset.old = '1'; }")
            page.click('.rail .item[data-id="rates"]')
            page.wait_for_selector("#flyout:not([hidden]) .lnk")
            page.click("#flyout .lnk >> text=Mill rate card")
            page.wait_for_timeout(1500)
            same = (page.locator(leave_q).count(), page.evaluate("() => location.hash"), page.locator(".pg .rs-sheet[data-old]").count(),
                    fig.input_value(), page.inner_text(".pg [data-act=save]").strip())
            check(f"{k} the page already open picked again in the side menu with a box changed: no question (none comes back), the page "
                  "kept as it was with the figure typed and its count",
                  same == (0, "#ratecard", 1, typed, "Save · 1 change") and not page.errors, f"{same} {page.errors[:3]}")
            page.context.close()

            # ------------------------------------------------------------ item 6 and the roles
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
                    at(page, addr)
                    if page.locator(".main .ua-nopage").count():
                        got[addr] = "not open"
                    elif addr == "costsheets":
                        got[addr] = "open"
                    else:
                        boxes = page.locator(".pg input.rs-in, .pg select.rs-in, .pg [data-act=save], .pg .rs-add, .pg .rs-del, .pg .rs-create").count()
                        got[addr] = "edit" if boxes else "text"
                        if addr == "settings":
                            got["weave merge line"] = page.locator("#st-checks").count() > 0
                codes = {a: status(a, who) for a in ("/api/freight-rates", "/api/app-settings", "/api/rates/versions", "/api/table/Yarn_Rates")}
                errs = page.errors
                page.context.close()
                return got, codes, errs
            # GP, 17 Dec 2026 ("Every rate edit is an Admin's alone"): the Admin gets the boxes; a Rates editor sees the sheets
            # as text like a Buyer, and the server refuses a rate Save from it (403)
            roles = {role: role_view(email) for email, role in PEOPLE + ((ADMIN, "Admin"),)}
            ok200 = {"/api/freight-rates": 200, "/api/app-settings": 200, "/api/rates/versions": 200, "/api/table/Yarn_Rates": 200}
            want_roles = {"Admin": ({"menu": True, "ratecard": "edit", "freight": "edit", "settings": "edit", "weave merge line": True, "costsheets": "open"}, ok200),
                          "Rates editor": ({"menu": True, "ratecard": "text", "freight": "text", "settings": "text", "weave merge line": False, "costsheets": "open"}, ok200),
                          "Buyer": ({"menu": True, "ratecard": "text", "freight": "text", "settings": "text", "weave merge line": False, "costsheets": "open"}, ok200),
                          "Viewer": ({"menu": False, "ratecard": "not open", "freight": "not open", "settings": "not open", "costsheets": "not open"},
                                     {"/api/freight-rates": 403, "/api/app-settings": 403, "/api/rates/versions": 403, "/api/table/Yarn_Rates": 200})}
            def put_status(path, body, who):
                req = urllib.request.Request(app.base + path, data=json.dumps(body).encode(), method="PUT",
                                             headers={"X-MS-CLIENT-PRINCIPAL-NAME": who, "Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(req, timeout=60) as r:
                        return r.status
                except urllib.error.HTTPError as e:
                    return e.code
            saves = {role: put_status("/api/tables", {}, email) for email, role in PEOPLE}
            check(f"{k} item 6: the Admin gets the boxes; a Rates editor and a Buyer see the three sheets as text (no box, Save, + Row, ×, Create new or "
                  "Weave merge line; every rate edit is an Admin's alone, GP 17 Dec 2026), and a rate Save from either is refused 403; a Viewer has "
                  "no Rates and settings menu, each page says it is not open, an address only page:rates opens answers 403, Market prices' tables still open",
                  {k_: v[:2] for k_, v in roles.items()} == want_roles and not any(v[2] for v in roles.values())
                  and saves == {"Rates editor": 403, "Buyer": 403, "Viewer": 403},
                  str({k_: v for k_, v in roles.items() if v[:2] != want_roles[k_] or v[2]})[:600] + str(saves))

            # ------------------------------------------------------------ an iPhone 13 (picture 07)
            page = person(size=p.devices["iPhone 13"])
            wide, tab_h = {}, None
            for addr in ("ratecard", "freight", "settings", "costsheets"):
                at(page, addr)
                wide[addr] = page.evaluate("() => document.documentElement.scrollWidth - innerWidth")
                if addr == "ratecard":
                    tab_h = page.locator(".pg .rs-stab").first.bounding_box()["height"]
                    one_col = rc_cards(page)[1]
                    under = page.evaluate("() => document.querySelector('.pg .rs-acts').getBoundingClientRect().top >= document.querySelector('.pg .rs-bar').getBoundingClientRect().bottom - 1")
            check(f"{k} on an iPhone 13 (picture 07): Mill rate card, Freight charges, Calculation settings and Mill cost sheets fit the "
                  "width; the sheet in one column, the sheet tabs a finger high, the buttons under the \"Last saved\" line",
                  max(wide.values()) <= 1 and tab_h >= 43 and one_col == 1 and under and not page.errors, f"{wide} {tab_h} {one_col} {under} {page.errors[:3]}")
            page.context.close()
            browser.close()
        t2 = api("/api/cost", meta["example"])["total_per_m"]
        # the same before and after this section, as /api/cost gives it (the shard's database: never a fixed figure)
        check(f"{k} the example fabric (Qlty-1, Rs {t0:.2f}) costs the same ± 0.01 before and after (every figure changed here put back: {back.get('words', '')[:60]})",
              abs(t0 - t2) <= 0.01, f"{t0} {t2}")
    finally:
        app.stop()
