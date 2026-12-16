"""IA v3 part G's browser checks (GP, 9 Dec 2026: Right cost, pictures 04, 05 and 08), called from check_browser.py's section
"g-rc" with one line. An app of its own, on the run's setup data, with Qlty-1 added as Create cost's Add to list adds it
(the made-up rate master: should-cost Rs 198.48 a metre).

What GP asked to be checked (part G14): Qlty-1's row in the Costing view reads 70.60, 29.48, 53.07, 12.46, 9.95, 9.94, 12.98,
0.00 and should-cost 198.48; every row's 8 cost groups add up to its should-cost (± 0.05, GP's answer 14); the Excel download
holds the same figures; Group items says "Coming soon" on hover and on click and opens nothing; ?new=compare and ?new=pack
open their new places; the ⋮ menus (Items: Quote uploads and Download Excel; the Negotiation desk: the Negotiation pack and
Download Excel; What-if: Download Excel); the ticked rows' bar; no tiles over the list; at 390 x 844 one card per fabric
with no sideways scroll, the colour key of the 8 groups once above the cards, "Tool unsure: why" on an unsure card, a tap
opening the fabric. The 1366 x 900 fit and the List view are section 1b's (check_browser.py). `cb` is check_browser itself."""
import io
import time
import urllib.parse
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

# Qlty-1's 8 cost groups and should-cost as /api/cost gives them when the section starts (setup() sets them: the database is the
# shard's, so never fixed figures; on a fresh made-up master 70.60, 29.48, 53.07, 12.46, 9.95, 9.94, 12.98, 0.00 and 198.48)
QLTY1 = []
SHOULD = None
FRESH = None        # whether the rates in use are the made-up master the database began with (then the golden figures hold too)


def setup(app):
    """Qlty-1 added to the list as Create cost's Add to list adds it (POST /api/list/add, the example's choices), with a made-up
    mill and price; its row once costed."""
    import masters
    import made_up
    global QLTY1, SHOULD, FRESH
    live = app.api("/api/cost", masters.EXAMPLE_ROW)
    amount = {b["name"]: b["amount"] for b in live["buckets"]}
    QLTY1 = [round(amount.get(n, 0.0) + 0.0, 2) for n in app.api("/api/costs/groups")["groups"]]
    SHOULD = round(live["total_per_m"], 2)
    row = dict(masters.EXAMPLE_ROW, Supplier=made_up.MILLS[0], **{"Quoted price (Rs/m)": 191.23, "Order quantity (m)": 4500})
    app.api("/api/list/add", row)
    for _ in range(300):
        rows = [r for r in app.costs() if r["source"] == "Fabric list" and r["code"] == "Qlty-1"]
        if rows and rows[0].get("band") != "Working it out" and rows[0].get("should") is not None:
            return rows[0]
        time.sleep(1)
    raise RuntimeError("Qlty-1 was not costed")


def server_side(app, q1, check):
    import made_up
    rows =[r for r in app.costs() if r.get("should") is not None]
    g = app.api("/api/costs/groups")
    key = f"Fabric list|{q1['id']}"
    mine = g["rows"].get(key)
    off = [(r["code"], round(sum(g["rows"][k]), 2), r["should"]) for r in rows for k in [f"{r['source']}|{r.get('id') or r['code']}"] if k in g["rows"] and abs(sum(g["rows"][k]) - r["should"]) > 0.05]
    check(f"Right cost (IA v3 part G14): Qlty-1's 8 cost groups are {', '.join(f'{x:.2f}' for x in QLTY1)} as Create cost gives them, its should-cost {SHOULD:.2f}; "
          "every row's 8 groups add up to its should-cost (± 0.05)",
          mine is not None and all(abs(a - b) <= 0.005 for a, b in zip(mine, QLTY1)) and abs(q1["should"] - SHOULD) <= 0.01 and not off
          and (not FRESH or (QLTY1 == list(made_up.QLTY1_GROUPS) and SHOULD == made_up.QLTY1)),
          f"{mine} {q1['should']} off {off[:5]}; the made-up master as begun in use {FRESH} (then {made_up.QLTY1_GROUPS} and {made_up.QLTY1})")
    t = app.api("/api/costs/template")
    import masters
    want = {c: masters.EXAMPLE_ROW[c] for c in t["columns"] if c in masters.EXAMPLE_ROW and masters.EXAMPLE_ROW[c] not in (None, "")}
    got = t["rows"].get(key) or {}
    diff = {c: (v, got.get(c)) for c, v in want.items() if str(got.get(c)) != str(v)}
    check("GET /api/costs/template (List view, part G9): Qlty-1's quote template values as kept with it; the price column left out (shown once, as Quoted)",
          bool(want) and not diff and "Quoted price (Rs/m)" not in t["columns"] and t["columns"][:2] == ["Description", "Supplier"], f"{diff} {t['columns'][:4]}")
    import openpyxl
    raw = app.api("/api/calculator/download", {"kind": "range", "keys": [key]})
    wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    found = []
    for ws in wb.worksheets:
        for r in ws.iter_rows(values_only=True):
            if r and any(str(v).strip() == "Qlty-1" for v in r if v is not None):
                found.append([v for v in r if isinstance(v, (int, float))])
    hit = any(all(any(abs(v - x) <= 0.005 for v in nums) for x in QLTY1 + [SHOULD]) for nums in found)
    check(f"Download Excel, the range table: Qlty-1's row holds the same figures (its 8 cost groups and should-cost {SHOULD:.2f})", hit, str(found[:2])[:300])


def desktop(page, app, theme, check, cb):
    page.goto(f"{app.base}/?at={time.time()}#rightcost")
    page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code", timeout=60000)
    page.wait_for_function("() => !!document.querySelector('.grid :is(tbody tr, .ag-row) td.rc-should b') && !!cgMemo")
    page.wait_for_timeout(500)
    page.evaluate("() => { state.shown = 100000; render(); }")
    row = page.evaluate("""() => { const tr = [...document.querySelectorAll('.grid :is(tbody tr, .ag-row)')].find(t => (t.querySelector('td .code') || {}).textContent === 'Qlty-1');
        const at = id => [...document.querySelectorAll('.grid :is(thead th, .ag-header-cell)')].findIndex(t => t.dataset.col === id);          // a cell has no data-col: its header's place
        if (!tr) return null; return [...[0, 1, 2, 3, 4, 5, 6, 7].map(i => ((tr.cells || tr.querySelectorAll('.ag-cell'))[at('cg' + i)] || {}).textContent.trim()), tr.querySelector('td.rc-should b').textContent.trim()]; }""")
    # GP, 13 Dec 2026: the one page frame: the crumb "› Right cost" over the title, an ⓘ beside it; still no tiles over the list
    head = page.evaluate("""() => [(document.querySelector('.main h1') || {}).textContent, document.querySelectorAll('.main .stile, .main .calc-head').length,
        ((document.querySelector('.main > .crumb') || {}).textContent || '').replace(/\\s+/g, ' ').trim(), !!document.querySelector('.main .headrow > h1.rc-title + .pginfo')]""")
    want = [f"{x:.2f}" for x in QLTY1 + [SHOULD]]
    check(f"Right cost's Costing view ({theme}): Qlty-1's row reads {', '.join(want[:8])} and should-cost {want[8]} (Create cost's figures); "
          "the heading \"Right cost\" with its crumb and ⓘ (the one page frame, GP 13 Dec 2026), no tiles or buttons over the list (part G3)",
          row == want and head == ["Right cost", 0, "› Right cost", True] and not page.errors,
          f"{row} {head} {page.errors[:3]}")
    if theme != "light":
        return
    # Right cost's ⓘ (made once, kept while the list is drawn again) opened, then the page left by its address: it is closed as
    # the page is left (its listeners on the document gone with it) and comes back closed
    page.click(".main .headrow > h1.rc-title + .pginfo .pginfo-btn")
    page.wait_for_timeout(300)
    was = page.evaluate("() => rcInfo.querySelector('.pginfo-btn').getAttribute('aria-expanded')")
    page.evaluate("() => { location.hash = '#dashboard'; }")
    page.wait_for_selector(".main .pgbox > .pg", timeout=60000)
    left = page.evaluate("() => rcInfo.querySelector('.pginfo-btn').getAttribute('aria-expanded')")
    page.evaluate("() => { location.hash = '#rightcost'; }")
    page.wait_for_selector(".main .headrow > h1.rc-title + .pginfo", timeout=60000)
    page.wait_for_timeout(300)
    back = page.evaluate("""() => { const w = document.querySelector('.main .headrow > h1.rc-title + .pginfo'), p = w.querySelector('.pginfo-pop');
        return [w.querySelector('.pginfo-btn').getAttribute('aria-expanded'), !p || p.hidden]; }""")
    check("Right cost's ⓘ opened and the page left by its address: closed as it is left, and closed when Right cost is opened again",
          was == "true" and left == "false" and back == ["false", True] and not page.errors, f"{was} {left} {back} {page.errors[:3]}")
    page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code", timeout=60000)
    page.evaluate("() => { state.shown = 100000; render(); }")
    # Group items: Coming soon on hover and on click, nothing opened
    grp = page.locator(".main .tabs .tab", has_text="Group items")
    grp.hover()
    page.wait_for_timeout(200)
    hover = page.evaluate("() => !document.getElementById('tip').hidden && document.getElementById('tip').textContent")
    page.mouse.move(5, 450)
    grp.click(force=True)          # aria-disabled: a real click all the same
    page.wait_for_timeout(200)
    click = page.evaluate("() => [!document.getElementById('tip').hidden && document.getElementById('tip').textContent, state.tab, location.hash]")
    check("Right cost's Group items tab says \"Coming soon\" on hover and on click, and opens nothing (part G1)",
          hover == "Coming soon" and click == ["Coming soon", "items", "#rightcost"], f"{hover!r} {click}")
    # the Columns panel open stays open when the list is drawn again (the cost groups or the quote alerts coming in, a look every
    # 30 s): a drawing landing just after the click closed it, so GitHub's browser 5/6 waited for it in vain (13 Dec 2026)
    page.click(".gridwrap > .colside button")
    page.wait_for_selector(".colpanel")
    offered = page.evaluate("() => [...document.querySelectorAll('.colpanel label[data-col]')].map(l => l.dataset.col)")
    page.evaluate("() => render()")
    kept = page.evaluate("""() => [document.querySelectorAll('.colpanel').length, !!document.querySelector('.main .gridwrap > .colpanel'),
        [...document.querySelectorAll('.colpanel label[data-col]')].map(l => l.dataset.col)]""")
    page.evaluate("() => document.querySelectorAll('.colpanel').forEach(e => e.remove())")
    check("Right cost's Columns panel, open, stays open when the list is drawn again (the cost groups or the quote alerts coming in, a look "
          "every 30 s): one panel, in the new table's box, the same columns", bool(offered) and kept == [1, True, offered], f"{offered} {kept}")
    # the ⋮ of Items: Quote uploads (n) and Download Excel (today's menu); nothing else moved into it
    page.click(".rctool button[aria-label='More']")
    items_more = page.locator(rp_ui.MENU_ITEM).all_inner_texts()
    page.click(".menu :is(button, wa-dropdown-item):has-text('Download Excel')")
    page.wait_for_selector(".menu :is(button, wa-dropdown-item):has-text('The range table')")
    dl = page.locator(rp_ui.MENU_ITEM).all_inner_texts()
    page.keyboard.press("Escape")
    gone = [w for w in ("Upload quotes", "Create cost", "Compare", "Negotiation pack") if any(t.startswith(w) for t in items_more)]
    check("Right cost's ⋮ (part G3, GP's answer 2): Quote uploads (n) and Download Excel, which opens today's menu of files; Upload quotes, Create cost, "
          "Compare and Negotiation pack not in it", any(t.startswith("Quote uploads (") for t in items_more) and "Download Excel" in items_more and not gone
          and any(t.startswith("The range table") for t in dl), f"{items_more} {dl[:3]}")
    # the ticked rows' bar: two ticked, Compare the two ticked (GP's answer 6)
    boxes = page.locator(".grid :is(tbody tr, .ag-row) td input.cb")
    boxes.nth(0).check()
    boxes.nth(1).check()
    page.wait_for_timeout(300)
    page.click("#selbar button[aria-label^='Actions']")          # the bar's ⋮ holds its actions
    page.wait_for_selector(rp_ui.MENU_ITEM)
    bar = page.locator(rp_ui.MENU_ITEM).all_inner_texts()
    page.keyboard.press("Escape")
    check("Right cost's ticked rows' bar (GP's answer 6): with two rows ticked, Compare the two ticked and the Negotiation pack for the ticked rows",
          any("Compare the two ticked" in t for t in bar) and any("Negotiation pack" in t for t in bar), str(bar))
    page.evaluate("() => { state.selection.clear(); render(); }")
    # the Negotiation desk's ⋮: the Negotiation pack and Download Excel; What-if's ⋮: Download Excel (GP's answers 2 and 3)
    page.click(".main .tabs .tab:has-text('Negotiation desk')")
    page.wait_for_selector(".rpt[data-table=desk] .rctool button[aria-label='More'], .rpt .rctool button[aria-label='More']", timeout=60000)
    page.click(".main .rctool button[aria-label='More']")
    desk_more = page.locator(rp_ui.MENU_ITEM).all_inner_texts()
    page.keyboard.press("Escape")
    page.click(".main .tabs .tab:has-text('What-if')")
    page.wait_for_selector(".calc-more button[aria-label='More']", timeout=60000)
    page.click(".calc-more button[aria-label='More']")
    whatif_more = page.locator(rp_ui.MENU_ITEM).all_inner_texts()
    page.click(".menu :is(button, wa-dropdown-item):has-text('Download Excel')")
    page.wait_for_selector(".menu :is(button, wa-dropdown-item):has-text('The range table')")
    page.keyboard.press("Escape")
    check("The Negotiation desk's ⋮ holds the Negotiation pack and Download Excel; What-if's own ⋮ Download Excel (today's menu)",
          "Negotiation pack" in desk_more and "Download Excel" in desk_more and whatif_more == ["Download Excel"] and not page.errors,
          f"{desk_more} {whatif_more} {page.errors[:3]}")
    # ?new=compare and ?new=pack open their new places (part G1-G2)
    page.goto(f"{app.base}/?at={time.time()}#rightcost?new=compare")
    page.wait_for_selector(".main .rc-compare > .pg", timeout=60000)
    on = page.inner_text(".main .tabs .tab.on")
    page.goto(f"{app.base}/?at={time.time()}#rightcost?new=pack")
    page.wait_for_selector(".popup .pgbox > .pg", timeout=60000)
    try:
        page.wait_for_function("() => state.tab === 'desk'", timeout=30000)          # the tab asked for is taken once the switch is known
    except Exception:
        pass
    pack = page.evaluate("() => [(document.querySelector('.popup') || {}).textContent || '', state.tab]")
    check("?new=compare opens Right cost's Compare tab; ?new=pack the Negotiation pack in its own pop-up over the Negotiation desk",
          on.strip() == "Compare" and "Negotiation pack" in pack[0] and pack[1] == "desk" and not page.errors, f"{on!r} {pack[1]} {page.errors[:3]}")


def phone(page, app, check):
    page.goto(f"{app.base}/?at={time.time()}#rightcost")
    page.wait_for_selector(".rc-card", timeout=60000)
    page.wait_for_timeout(500)
    got = page.evaluate("""() => { const cards = [...document.querySelectorAll('.rc-card')];
        const q = cards.find(c => /^Qlty-1/.test(c.querySelector('.rc-c1').textContent));
        return { n: cards.length, side: document.documentElement.scrollWidth - innerWidth, out: cards.filter(c => c.getBoundingClientRect().right > innerWidth + 0.5).length,
          key: document.querySelectorAll('.rc-key .rc-keyi').length, keys: document.querySelectorAll('.rc-key').length,
          q: q ? [q.querySelector('.rc-sh').textContent, q.querySelectorAll('.rc-bar i').length, !!q.querySelector('.pill')] : null,
          unsure: cards.filter(c => /Ask break-up/.test(c.textContent)).every(c => /Not sure: /.test(c.textContent))          /* Stage 4's words for Tool unsure */ }; }""")
    n = sum(1 for r in app.costs() if r["source"] == "Fabric list")
    check("Right cost at 390 x 844 (part G12, GP's answer 11): one card per fabric with no sideways scroll; the colour key of the 8 groups once above "
          f"the cards; Qlty-1's card with should-cost {SHOULD:.2f}, its verdict and the bar of its cost groups; \"Not sure: why\" (Stage 4's words) on every unsure card",
          got["n"] == n and got["side"] <= 0 and not got["out"] and got["key"] == 8 and got["keys"] == 1 and got["q"] and got["q"][0] == f"{SHOULD:.2f}"
          and got["q"][1] >= 5 and got["q"][2] and got["unsure"] and not page.errors, f"{got} of {n} {page.errors[:3]}")
    page.locator(".rc-card").first.tap()
    page.wait_for_function("() => !/^#rightcost$/.test(location.hash)", timeout=30000)
    check("Right cost at 390 x 844: a tap on a card opens the fabric", page.evaluate("location.hash") != "#rightcost", page.evaluate("location.hash"))


# the Compare tab is seen, not only drawn (13 Dec 2026, track 3): on the live site it was blank, as FE-Kit's .pgbox is a size
# container that had no height in the tab's body. A box drawn but 0 px tall passed every check that only waited for it, so
# this one asks the browser what is on screen at the middle of the empty words (no list row) and of the first fabric's card
# (one or two rows: the list answered with Qlty-1 once or twice), on a computer and a phone, and that the table at the foot
# of the comparison can be scrolled to and seen
SEEN = """sel => { const el = document.querySelector(sel), box = document.querySelector('.main .rc-compare'); if (!el || !box) return null;
  el.scrollIntoView({ block: 'center' }); const r = el.getBoundingClientRect(), x = r.left + Math.min(r.width / 2, 40), y = r.top + Math.min(r.height / 2, 12);
  const at = document.elementFromPoint(x, y);
  return { h: Math.round(box.getBoundingClientRect().height), seen: !!at && (at === el || el.contains(at)), y: Math.round(y), at: at ? at.tagName + '.' + at.className : null }; }"""


def compare_tab(browser, app, check, cb):
    q1 = [r for r in app.api("/api/list", {})["rows"] if (r.get("inputs") or {}).get("Fabric code") == "Qlty-1" and not r.get("problems")][:1]
    for size, kw in (("1366 x 900", {"viewport": cb.DESK, "device_scale_factor": 1}), ("an iPhone 13", {"viewport": cb.PHONE, "device_scale_factor": 2, "is_mobile": True, "has_touch": True})):
        for n in (0, 1, 2):
            ctx = browser.new_context(service_workers="block", **kw)
            ctx.add_init_script(cb.INIT)
            page = ctx.new_page()
            page.set_default_timeout(60000)
            page.errors = []
            page.on("pageerror", lambda e: page.errors.append(str(e)))
            page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in cb.IGNORE) else None)
            rows = [] if n == 0 else [dict(q1[0], id=q1[0]["id"] + str(i)) for i in range(n)] if q1 else []
            def answer(route, _request=None, rows=rows):
                got = route.fetch()
                route.fulfill(response=got, json=dict(got.json(), rows=rows))
            page.route("**/api/list", answer)
            page.goto(f"{app.base}/?at={time.time()}#rightcost?new=compare")
            page.wait_for_selector(".main .rc-compare > .pg " + ("p.empty" if n < 2 else ".card.hero .big"), timeout=60000)
            first = page.evaluate(SEEN, ".main .rc-compare " + ("p.empty" if n < 2 else ".card.hero .big"))
            last = page.evaluate(SEEN, ".main .rc-compare table.cmp tbody tr:last-child td") if n >= 2 else {"seen": True}
            words = page.inner_text(".main .rc-compare").strip()
            check(f"Right cost's Compare tab on {size} with {n} costed {'line' if n == 1 else 'lines'} is seen, not only drawn (live 13 Dec 2026: a blank "
                  "page): " + ("its empty words, \"Comparing needs two costed fabrics ...\"" if n < 2 else "A's card, and the table at its foot once scrolled to"),
                  bool(q1) and first and first["h"] > 60 and first["seen"] and last and last["seen"] and not page.errors
                  and (("Comparing needs two costed fabrics" in words) if n < 2 else words.count("Rs ") >= 2),
                  f"{first} {last} {words[:80]!r} {page.errors[:3]}")
            ctx.close()


def whatif_seen(browser, app, check, cb):
    """What-if in the new look (13 Dec 2026, track 3; GP's live review: long help under each step, and on a phone two screens
    before any result): one line under each step's title, the rest behind its ⓘ; on a computer the result (step 3) can be
    scrolled to and is seen (the tab's body was cut at the window's foot); on a phone a link under the page's line takes
    one tap to it."""
    for size, kw in (("1366 x 900", {"viewport": cb.DESK, "device_scale_factor": 1}), ("an iPhone 13", {"viewport": cb.PHONE, "device_scale_factor": 2, "is_mobile": True, "has_touch": True})):
        ctx = browser.new_context(service_workers="block", **kw)
        ctx.add_init_script(cb.INIT)
        page = ctx.new_page()
        page.set_default_timeout(60000)
        page.errors = []
        page.on("pageerror", lambda e: page.errors.append(str(e)))
        page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in cb.IGNORE) else None)
        page.goto(f"{app.base}/?at={time.time()}#rightcost")
        page.click(".main .tabs .tab:has-text('What-if')")
        page.wait_for_selector(".calc-whatif #wi-step-3 :is(.calc-grid, .crows)", timeout=60000)
        page.wait_for_function("() => !CALC.whatif.busy")
        phone = size != "1366 x 900"
        if phone:
            page.click(".calc-whatif .calc-toresult")
            page.wait_for_function("() => { const r = document.getElementById('wi-step-3').getBoundingClientRect(); return r.top >= -2 && r.top < innerHeight / 2; }", timeout=10000)
        else:
            page.mouse.move(700, 600)
            for _ in range(20):          # the wheel, as a person scrolls, until step 3's title is in the top half
                if page.evaluate("() => document.querySelector('#wi-step-3 h3').getBoundingClientRect().top") < 450:
                    break
                page.mouse.wheel(0, 200)
                page.wait_for_timeout(150)
        got = page.evaluate("""() => { const s3 = document.getElementById('wi-step-3'), h = s3.querySelector('h3'); const r = h.getBoundingClientRect();
          const at = document.elementFromPoint(r.left + 30, r.top + r.height / 2);
          const steps = [...document.querySelectorAll('.calc-whatif .calc-step')];
          return { seen: !!at && h.contains(at), top: Math.round(r.top), steps: steps.length,
            info: steps.filter(x => x.querySelector(':scope > h3 .pginfo')).map(x => x.id),
            paras: steps.flatMap(x => [...x.querySelectorAll(':scope > p.muted, :scope small.muted')].filter(p => p.offsetParent && p.textContent.length > 120).map(p => p.textContent.slice(0, 40))) }; }""")
        check(f"What-if on {size} (new look, GP's review of 13 Dec 2026): one line per step, the rest behind each step's ⓘ (steps 1, 2, 4, 5); "
              + ("a link under the page's line takes one tap to the result" if phone else "the result (step 3) is scrolled to and seen"),
              got["seen"] and got["steps"] >= 5 and {"wi-step-1", "wi-step-2", "wi-step-4", "wi-step-5"} <= set(got["info"]) and not got["paras"] and not page.errors,
              f"{got} {page.errors[:3]}")
        ctx.close()


def names(browser, app, q1, check, cb):
    """The cold review of 13 Dec 2026: a Web Awesome control is named by its own label (a name on the host alone, or a <label for>
    outside it, never reaches the box inside it), read as a screen reader reads it: What-if's pickers and its switch, a fabric's
    Status and Remarks, the Negotiation pack's rows; and the tab drawn again once Web Awesome is in leaves alone a box the reader
    is typing in (its words and its focus kept)."""
    ctx = browser.new_context(viewport=cb.DESK, device_scale_factor=1, service_workers="block")
    ctx.add_init_script(cb.INIT)
    page = ctx.new_page()
    page.set_default_timeout(60000)
    page.errors = []
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in cb.IGNORE) else None)
    # Web Awesome held back until a figure is typed in What-if's plain box, then let in
    held = []
    page.route("**/vendor/webawesome-3.15.0/webawesome.js", lambda r: held.append(r))
    page.goto(f"{app.base}/?at={time.time()}#rightcost")
    page.click(".main .tabs .tab:has-text('What-if')")
    page.wait_for_selector(".calc-whatif input[aria-label='The mill asks, per cent']", timeout=60000)
    page.wait_for_function("() => !CALC.whatif.busy")
    page.click(".calc-whatif input[aria-label='The mill asks, per cent']")
    page.keyboard.type("12")
    for _ in range(100):
        if held:
            break
        page.wait_for_timeout(100)
    for r in held:
        r.continue_()
    page.unroute("**/vendor/webawesome-3.15.0/webawesome.js")
    page.wait_for_function("() => window.RP_WA && RP_WA.on()", timeout=60000)
    page.wait_for_timeout(800)
    typing = [bool(held)] + page.evaluate("""() => { const el = document.querySelector(".calc-whatif input[aria-label='The mill asks, per cent']");
      return [el ? el.value : null, document.activeElement === el]; }""")
    # drawn again (another tab and back): Web Awesome's controls, each named
    page.click(".main .tabs .tab:has-text('Items')")
    page.click(".main .tabs .tab:has-text('What-if')")
    page.wait_for_selector(".calc-whatif wa-select", timeout=60000)
    wi = [page.get_by_role("combobox", name="Move yarn by").count(), page.get_by_role("switch", name="Overhead and margin stay the same in rupees").count()]
    page.goto(f"{app.base}/?at={time.time()}#item/" + urllib.parse.quote(f"Fabric list|{q1['id']}", safe=""))
    page.wait_for_function("() => window.RP_WA && RP_WA.on()", timeout=60000)
    page.wait_for_selector("wa-select#f-status", timeout=60000)
    item = [page.get_by_role("combobox", name="Status").count(), page.get_by_role("textbox", name="Remarks").count()]
    page.goto(f"{app.base}/?at={time.time()}#rightcost?new=pack")
    page.wait_for_selector(".popup #pack-scope", timeout=60000)
    page.wait_for_function("() => window.RP_WA && RP_WA.on()", timeout=60000)
    pack = page.get_by_role("combobox", name="Rows in the pack").count()
    check("Web Awesome's controls named for a screen reader (the cold review of 13 Dec 2026): What-if's \"Move yarn by\" and its switch, a fabric's "
          "Status and Remarks, the pack's \"Rows in the pack\"; What-if drawn again once Web Awesome is in leaves a box being typed in alone (\"12\", focused)",
          typing == [True, "12", True] and wi == [1, 1] and item == [1, 1] and pack == 1 and not page.errors,
          f"typing {typing} what-if {wi} item {item} pack {pack} {page.errors[:3]}")
    ctx.close()


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    app = cb.App(data)
    try:
        global FRESH
        FRESH = cb.made_up_master_in_use()
        q1 = setup(app)
        server_side(app, q1, check)
        with sync_playwright() as p:
            browser = rp_ui.launch(p)
            for theme in ("light", "dark"):
                ctx = browser.new_context(viewport=cb.DESK, device_scale_factor=1, service_workers="block")
                ctx.add_init_script(f"try {{ localStorage.setItem('rp-theme', '{theme}'); }} catch (e) {{}}\n" + cb.INIT)
                page = ctx.new_page()
                page.set_default_timeout(60000)
                page.errors = []
                page.on("pageerror", lambda e: page.errors.append(str(e)))
                page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in cb.IGNORE) else None)
                desktop(page, app, theme, check, cb)
                ctx.close()
            ctx = browser.new_context(viewport=cb.PHONE, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block")
            ctx.add_init_script(cb.INIT)
            page = ctx.new_page()
            page.set_default_timeout(60000)
            page.errors = []
            page.on("pageerror", lambda e: page.errors.append(str(e)))
            page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in cb.IGNORE) else None)
            phone(page, app, check)
            ctx.close()
            compare_tab(browser, app, check, cb)
            whatif_seen(browser, app, check, cb)
            names(browser, app, q1, check, cb)
            browser.close()
    finally:
        app.stop()
