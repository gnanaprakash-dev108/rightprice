"""Part Home money's browser checks (3 Dec 2026), called from check_browser.py's section "home_money" with one line: Home's
money row and "Negotiate first" (web/pages/home-money.js) on a computer and an iPhone 13, on the purchases the run's setup
loaded. `cb` is check_browser itself (its App, the desktop size, the start-up script, the console messages ignored), so
this file needs nothing else from it."""
import time
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables


def _money(v):
    """As the page writes a sum (home-money.js money()): Rs 8.31 lakh, Rs 5.34 crore; under a lakh in full."""
    a = abs(v or 0)
    if a >= 1e7:
        return f"Rs {v / 1e7:.2f} crore"
    if a >= 1e5:
        return f"Rs {v / 1e5:.2f} lakh"
    return f"Rs {round(v):,}"           # under a lakh the Indian grouping is the Western one


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    App, DESK, INIT, IGNORE = cb.App, cb.DESK, cb.INIT, cb.IGNORE
    app = App(data)
    try:
        d = None
        for _ in range(180):            # the purchases costed in the background first
            d = app.api("/api/home/money?limit=0")
            if d["ready"] and not d["updating"]:
                break
            time.sleep(1)
        t = d["tiles"]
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

            def home(page):
                page.goto(f"{app.base}/?at={time.time()}#dashboard")
                page.wait_for_selector(".hm .hm-tiles")
                page.wait_for_timeout(300)

            # ------------------------------------------------------------ a computer
            page = person()
            home(page)
            tiles = page.locator(".hm-tile")
            texts = [tiles.nth(i).inner_text() for i in range(tiles.count())]
            # look v2 (10 Dec 2026): the tiles sit on the page (the list behind a tile is its own card); each tile's formula is its tooltip
            first = page.evaluate("() => { const m = document.querySelector('.main'); const c = m.querySelector('.card, .hm'); return c && c.classList.contains('hm') && !c.classList.contains('card'); }")
            titles = [tiles.nth(i).get_attribute("title") or "" for i in range(tiles.count())]
            # 13 Dec 2026 (the live review): Money at stake's line and how it is worked out are behind the ⓘ beside its heading
            folded = page.evaluate("() => (document.querySelector('.hm .hm-h2 .pginfo-pop') || {}).textContent || ''")
            check("Home money: on a computer the money row is first on Home, four tiles side by side, each with its figure as the server "
                  "works it out; how it is worked out (the formula and the full words) is the tile's tooltip and behind the ⓘ beside the heading, never on the tile",
                  first and len(texts) == 4 and _money(t["above"]["rs"]) in texts[0] and f"{t['codes']['n']} of {t['codes']['m']}" in texts[1]
                  and _money(t["lever"]["one_pct"]) in texts[3] and page.locator(".hm-tile .hm-line").count() == 0
                  and all(t[k]["line"] in titles[i] and t[k]["how"] in titles[i] and t[k]["line"] not in texts[i] for i, k in enumerate(("above", "codes", "paid", "lever")))
                  and t["above"]["line"] in folded and t["above"]["how"] in folded
                  and len({round(tiles.nth(i).bounding_box()["y"]) for i in range(4)}) == 1 and not page.errors, f"{texts} {page.errors[:3]}")
            rail = page.locator("#rail").bounding_box()
            main = page.locator(".hm").bounding_box()
            check("Home money: the desktop side panel stays as it is (the rail on the left, the card beside it, nothing sideways)",
                  rail and rail["width"] > 40 and main["x"] >= rail["x"] + rail["width"] and page.evaluate("() => document.documentElement.scrollWidth - innerWidth") <= 1,
                  f"{rail} {main}")
            # 13 Dec 2026 (the live review): nothing scrolls Home sideways at 1366 px (panel 1's table pushed the page's own box);
            # each tile is its figure and one short line, the rest behind its ⓘ; Negotiate first a list in columns
            page.wait_for_selector(".pg table.cmp")
            side = page.evaluate("() => { const b = document.querySelector('.pgbox'); return b.scrollWidth - b.clientWidth; }")
            tip0 = page.evaluate("() => (document.querySelector('.hm-tbox .pginfo-pop') || {}).textContent || ''")
            first_li = page.locator(".hm-body ol.hm-list > li").first
            cols = [first_li.locator(x).bounding_box() for x in (".hm-head", ".hm-cmill", ".hm-cpaid", ".hm-crc", ".hm-fig")]
            heads_ = page.locator(".hm-body .hm-thead").first.inner_text()
            check("Home money: at 1366 px nothing scrolls Home sideways; a tile's ⓘ holds its detail and how it is worked out; Negotiate first's "
                  "row is one line in columns (fabric, mill, paid and against, Right cost, above the range) under their names",
                  side <= 1 and t["above"]["how"] in tip0 and all(cols) and len({round(c["y"]) for c in cols}) == 1
                  and [round(c["x"]) for c in cols] == sorted(round(c["x"]) for c in cols) and "Above the range" in heads_,
                  f"{side} {tip0[:60]!r} {cols} {heads_!r}")
            # the cold review (13 Dec 2026): the column names are drawn once over the rows (hidden from a screen reader), so each
            # row keeps its own labels for one (Mill:, Right cost:), visually hidden, not display:none; and Home gains no second scroll
            sr = page.evaluate("""() => { const li = document.querySelector('.hm-body ol.hm-list > li');
                return [...li.querySelectorAll('.hm-cmill .hm-k, .hm-crc .hm-k')].map(e => [e.textContent, getComputedStyle(e).display, Math.round(e.getBoundingClientRect().width)]); }""")
            doc = page.evaluate("() => document.documentElement.scrollHeight - innerHeight")
            check("Home money: on a computer each Negotiate first row keeps its labels for a screen reader (visually hidden), and the page gains no second scroll",
                  [x[0] for x in sr] == ["Mill: ", "Right cost: "] and all(x[1] != "none" and x[2] <= 1 for x in sr) and doc <= 0, f"{sr} {doc}")
            shown = page.locator(".hm-body ol.hm-list > li").count()
            check("Home money: Negotiate first shows the ten with the most rupees above the range, each with Open the brief, and See all for the rest",
                  shown == min(10, d["negotiate_total"]) and page.locator(".hm-body ol.hm-list > li").first.inner_text().find(d["negotiate"][0]["code"]) >= 0
                  and page.locator(".hm-body ol.hm-list > li >> text=Open the brief").count() == shown
                  and (d["negotiate_total"] <= 10 or page.locator(".hm-all").inner_text() == f"See all {d['negotiate_total']}"), f"{shown} of {d['negotiate_total']}")
            if d["negotiate_total"] > 10:
                page.click(".hm-all")
                page.wait_for_function(f"() => document.querySelectorAll('.hm-body ol.hm-list > li').length === {d['negotiate_total']}")
                check("Home money: See all lists every row", page.locator(".hm-all").count() == 0 and not page.errors, str(page.errors[:3]))
            heads = {}
            for i, name in enumerate(("above", "codes", "paid", "lever")):
                tiles.nth(i).click()
                page.wait_for_timeout(150)
                heads[name] = (page.locator(".hm-body h2").first.inner_text(), tiles.nth(i).get_attribute("aria-pressed"))
            check("Home money: each tile, pressed, shows the list behind it (Negotiate first, the codes, paid against should-cost by mill, what "
                  "was bought by mill) and says it is pressed",
                  [h_ for h_, _ in heads.values()] == ["Negotiate first", "Codes above the range", "Paid against should-cost, by mill", "What was bought, by mill"]
                  and all(pr == "true" for _, pr in heads.values()) and page.locator(".hm-body :is(tbody tr, .ag-row)").count() == len(d["bought_by_mill"]), str(heads))
            tiles.nth(0).click()
            row = d["negotiate"][0]
            page.locator(".hm-body ol.hm-list > li").first.get_by_role("button", name="Open the brief").click()
            page.wait_for_function("() => /^#item\\//.test(location.hash)")
            page.wait_for_selector(".dtabs .tab[aria-selected='true']")
            tab = page.locator(".dtabs .tab[aria-selected='true']").inner_text()
            check("Home money: Open the brief opens the fabric's page on its Negotiation tab (the brief)",
                  tab == "Negotiation" and row["code"] in page.inner_text(".main") and not page.errors, f"{tab} {page.url} {page.errors[:3]}")
            home(page)
            one = next((i for i, x in enumerate(d["negotiate"][:10]) if x["draft"]), None)
            if one is not None:
                page.locator(".hm-body ol.hm-list > li").nth(one).get_by_role("button", name="Draft a message").click()
                page.wait_for_selector(".draftbox")
                page.locator(".draftbox").get_by_role("button", name="Write the draft").click()
                page.wait_for_function("() => /To .*, about/.test((document.querySelector('.draftout') || {}).textContent || '')")
                out = page.inner_text(".draftout")
                check("Home money: Draft a message opens the existing draft to the mill (e-mail and WhatsApp, edited and copied, never sent) on that fabric",
                      d["negotiate"][one]["code"] in out and page.locator(".draftout textarea").count() == 2 and not page.errors, out[:200])
            else:
                check("Home money: Draft a message (no row of the mill most of it was bought from in the top ten on this data)", True)
            page.context.close()

            # ------------------------------------------------------------ an iPhone 13
            page = person(p.devices["iPhone 13"])
            home(page)
            tiles = page.locator(".hm-tile")
            boxes = [tiles.nth(i).bounding_box() for i in range(4)]
            wide = page.evaluate("() => document.documentElement.scrollWidth - innerWidth")
            btn = page.locator(".hm-body .hm-acts :is(.btn, wa-button)").first.bounding_box()
            check("Home money: on an iPhone 13 the four tiles sit two by two, the rows one under another, buttons a finger high, nothing "
                  "sideways, no error",
                  round(boxes[0]["y"]) == round(boxes[1]["y"]) and boxes[2]["y"] > boxes[0]["y"] + 20 and wide <= 1 and btn["height"] >= 43
                  and _money(t["above"]["rs"]) in tiles.nth(0).inner_text() and not page.errors, f"{boxes} {wide} {btn} {page.errors[:3]}")
            # Negotiate first's key figure sits top-right of its row, above the "label: value" lines and the buttons (look v2)
            li = page.locator(".hm-body ol.hm-list > li").first
            fig, head, acts = li.locator(".hm-fig").bounding_box(), li.locator(".hm-head b").bounding_box(), li.locator(".hm-acts").bounding_box()
            kv = li.locator(".hm-kv").all_inner_texts()
            check("Home money: on an iPhone 13 a Negotiate first row has its figure top-right, beside the code, and its facts as short \"label: value\" lines",
                  fig["y"] < head["y"] + head["height"] and fig["x"] > head["x"] + 40 and fig["y"] < acts["y"]
                  and [x.split(":")[0] for x in kv] == ["Mill", "Paid", "Against", "Right cost"], f"{fig} {head} {acts} {kv}")
            tiles.nth(3).click()
            page.wait_for_timeout(150)
            wide = page.evaluate("() => document.documentElement.scrollWidth - innerWidth")
            check("Home money: on an iPhone 13 the mills' tables read as cards, nothing sideways",
                  wide <= 1 and page.locator(".hm-body thead").first.is_hidden(), f"{wide}")
            page.context.close()

            # ------------------------------------------------------------ an iPhone SE (320 px): one tile a row, no figure cut
            page = person(p.devices["iPhone SE"])
            home(page)
            tiles = page.locator(".hm-tile")
            xs = {round(tiles.nth(i).bounding_box()["x"]) for i in range(4)}
            cut = page.evaluate("() => [...document.querySelectorAll('.hm-v')].filter(e => e.scrollWidth > e.clientWidth + 1 || e.getBoundingClientRect().right > e.parentElement.getBoundingClientRect().right).length")
            wide = page.evaluate("() => document.documentElement.scrollWidth - innerWidth")
            check("Home money: on an iPhone SE the tiles sit one a row and no figure is cut, nothing sideways",
                  len(xs) == 1 and cut == 0 and wide <= 1 and not page.errors, f"{xs} {cut} {wide} {page.errors[:3]}")
            page.context.close()
            browser.close()
    finally:
        app.stop()
