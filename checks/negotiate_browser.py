"""Part F2.5's browser checks (GP, 4 Dec 2026), called from check_browser.py's section "f25" with one line: the walk-away
ladder and quote history on a fabric's Negotiation tab, the Negotiation desk's links, ladders and re-quote count, the meeting
sheet per mill (on a computer, on paper as A4, and on an iPhone 13, the agreed prices typed back and saved), the supplier
page's link to it and club orders (web/pages/rightcost-meeting.js, rightcost-club.js, and the parts in rightcost-desk.js and rightcost-item.js). `cb` is check_browser itself (its App, the desktop size,
the start-up script, the console messages ignored), so this file needs nothing else from it.

The quotes are made up here (made-up mills and codes, as checks/negotiate_checks.py's, under names of their own so the two
never meet): three sheets of the example fabric in two constructions, uploaded through the Calculator as a buyer does. Every
figure the pages show is checked against what the server gives for the same thing."""
import io
import json
import re
import time
import urllib.request
import uuid
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

MILL_A, MILL_B = "MU Browser Ladder Mills", "MU Browser Rival Weaves"
G1, G2 = dict(EPI=132, PPI=76), dict(EPI=144, PPI=88)


def _in(v, d=2):
    """As the page writes a figure (en-IN): 1,23,456.78."""
    neg, v = v < 0, abs(v)
    whole, frac = f"{v:.{d}f}".partition(".")[::2]
    head, tail = whole[:-3], whole[-3:]
    while len(head) > 2:
        tail, head = head[-2:] + "," + tail, head[:-2]
    out = (head + "," + tail if head else tail) + ("." + frac if d else "")
    return ("\u2212" if neg else "") + out


def _form(app, path, fields, name, data):
    """A file and form fields sent as the page sends them (multipart form), its answer."""
    b = uuid.uuid4().hex
    body = b"".join(f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode() for k, v in fields.items())
    body += (f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\nContent-Type: application/octet-stream\r\n\r\n").encode() + data + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request(app.base + path, data=body, headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())


def _upload(app, name, rows, mill):
    import pandas as pd
    buf = io.BytesIO()
    pd.DataFrame(rows).to_excel(buf, index=False)
    terms = {"mill": mill, "freight_included": "true", "gst_included": "false"}
    ck = _form(app, "/api/calculator/check", terms, name, buf.getvalue())
    return _form(app, "/api/calculator/upload", dict(terms, sha256=ck.get("sha256") or ""), name, buf.getvalue()).get("upload_id")


def setup(app):
    """The made-up sheets, uploaded and costed: Right cost's rows of them."""
    import masters
    base = dict(masters.EXAMPLE_ROW)

    def row(code, mill, price, metres, size, g):
        return dict(base, **{"Fabric code": code, "Supplier": mill, "Quoted price (Rs/m)": price, "Order quantity (m)": metres, "Order size": size}, **g)
    up = [_upload(app, "mub_first.xlsx", [row("MUB1", MILL_A, 262, 600, "Below 1,000 m", G1), row("MUB2", MILL_A, 251, 500, "Below 1,000 m", G1),
                                          row("MUB3", MILL_A, 172, 1200, "1,000 to 3,000 m", G2)], MILL_A),
          _upload(app, "mub_rival.xlsx", [row("MUB1", MILL_B, 241, 1500, "1,000 to 3,000 m", G1)], MILL_B),
          _upload(app, "mub_again.xlsx", [row("MUB1", MILL_A, 256, 600, "Below 1,000 m", G1)], MILL_A)]
    for _ in range(300):
        rows = [r for r in app.costs() if r["source"] == "Fabric list" and r.get("upload_id") in up]
        if len(rows) == 5 and not any(r.get("band") == "Working it out" for r in rows):
            return sorted(rows, key=lambda r: int(r["id"]))
        time.sleep(1)
    raise RuntimeError(f"the made-up quotes were not costed: {up}")


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    App, DESK, INIT, IGNORE = cb.App, cb.DESK, cb.INIT, cb.IGNORE
    app = App(data)
    try:
        rows = setup(app)
        a1 = rows[-1]                   # MILL_A's latest quote of MUB1
        key = f"Fabric list|{a1['id']}"
        mills = app.api("/api/meeting/mills")["mills"]
        mk = next(x["mill_key"] for x in mills if x["mill"] == MILL_A)
        sheet = app.api("/api/meeting?mill=" + urllib.request.quote(mk))
        lad = app.api("/api/walkaway?key=" + urllib.request.quote(key))["rows"][0]
        hist = app.api("/api/quotes/history?code=MUB1")["rows"]
        req = app.api("/api/quotes/requote")
        with sync_playwright() as p:
            browser = rp_ui.launch(p)

            def person(size=None):
                ctx = browser.new_context(**(size or {"viewport": DESK}), accept_downloads=True)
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
            page = person()
            # ------------------------------------------------------------ a fabric's Negotiation tab
            go(page, "item/" + urllib.request.quote(key, safe=""), ".dtabs")
            page.click(".dtabs .tab:has-text('Negotiation')")
            page.wait_for_selector(".ng-card .ng-ladder")
            figs = page.locator(".ng-card .ng-ladder .ng-step b").all_inner_texts()
            want = [f"Rs {_in(lad[k])}" for k in ("opening", "aim", "walk_away")]
            # Stage 4 (GP, 16 Dec 2026): the card reads "Counter offers, step by step", its walk-away "Highest you should pay"
            card = page.locator(".ng-card", has=page.locator(".ng-ladder"))
            steps = card.locator(".ng-ladder .ng-step .ng-l").all_inner_texts()
            check("F2.5 walk-away: a fabric's Negotiation tab shows its counter ladder (\"Counter offers, step by step\"), opening, aim and walk-away "
                  "(\"Highest you should pay\") as the server gives them, the walk-away naming the other mill, no \"walk-away\" word left",
                  figs == want and MILL_B in page.inner_text(".ng-card .ng-ladder") and lad["walk_from"]["kind"] == "other mill"
                  and card.locator("h3").first.inner_text() == "Counter offers, step by step" and steps == ["Opening", "Aim", "Highest you should pay"]
                  and "walk-away" not in card.inner_text().lower() and not page.errors,
                  f"{figs} {want} {steps} {page.errors[:3]}")
            page.wait_for_selector(".ng-htable :is(tbody tr, .ag-row)")
            hrows = page.locator(".ng-htable :is(tbody tr, .ag-row)").count()
            check("F2.5 quote history: the Negotiation tab lists every quote of the code from every mill, newest first, this quote marked",
                  hrows == len(hist) == 3 and page.locator(".ng-htable :is(tbody tr, .ag-row).on").count() == 1 and "Latest" in page.inner_text(".ng-htable"),
                  f"{hrows} of {len(hist)}")
            # ------------------------------------------------------------ the Negotiation desk
            go(page, "rightcost", ".main .tabs")
            page.click(".main .tabs .tab:has-text('Negotiation desk')")
            page.wait_for_selector(".ng-deskbar .ng-requote")
            page.wait_for_selector(".ng-dl")
            bar = page.inner_text(".ng-deskbar")
            dl = " ".join(page.locator(".ng-dl").all_inner_texts())
            check("F2.5 desk: the Negotiation desk links to the meeting sheets and club orders, counts the quotes to re-quote as the server "
                  "does, shows each fabric's ladder and a Meeting sheet button on each row",
                  "Meeting sheets" in bar and "Club orders" in bar and f"{_in(req['count'], 0)} quote" in bar and f"MUB1 open {_in(lad['opening'])}" in dl
                  and page.locator(".desk-acts a:has-text('Meeting sheet'), a.btn:has-text('Meeting sheet')").count() >= 1 and not page.errors,
                  f"{bar!r} {dl[:200]!r} {page.errors[:3]}")
            # ------------------------------------------------------------ the supplier page and the meeting sheets
            go(page, "supplier/" + urllib.request.quote(mk, safe=""), ".main")
            page.wait_for_selector(f":is(a, wa-button)[href='#meeting/{urllib.request.quote(mk, safe='')}']")          # a wa-button since the look of 13 Dec 2026
            check("F2.5 meeting: the supplier page links to the mill's meeting sheet", not page.errors, str(page.errors[:3]))
            go(page, "meeting", ".ng-mills")
            mtxt = page.inner_text(".ng-mills")
            # part F3-B: a row each (RP.grid), the mill's own exactly once
            mrow = page.locator(".ng-mills :is(tbody tr, .ag-row)").filter(has=page.locator("a.ng-mill b", has_text=re.compile("^" + re.escape(MILL_A) + "$")))
            check("F2.5 meeting: Meeting sheets lists each mill with its fabrics, and the quotes to re-quote with their reason in words",
                  MILL_A in mtxt and mrow.count() == 1 and "3 fabrics" in mrow.inner_text()
                  and f"Quotes to re-quote ({_in(req['count'], 0)})" in page.inner_text(".main") and not page.errors, f"{mrow.count()} {mtxt[:200]}")
            mrow.locator("a.ng-mill").click()
            page.wait_for_selector(".ng-fab")
            codes = [page.locator(".ng-fab .ng-code").nth(i).inner_text() for i in range(page.locator(".ng-fab").count())]
            tots = page.text_content(".ng-tots")
            check("F2.5 meeting: the mill's sheet has its fabrics in the server's order (the most rupees above the range first), each with "
                  "its quote, should-cost, gap, ladder and a box for the agreed price, the sure and unsure rupees apart",
                  codes == [x["code"] for x in sheet["rows"]] and page.locator(".ng-fab .ng-agreed").count() == len(codes)
                  and f"Rs {_in(sheet['above_range_sure'], 0)}" in tots and "Apart: the tool unsure" in tots and not page.errors, f"{codes} {tots!r}")
            with page.expect_download() as got:
                page.click(".ng-acts :is(button, wa-button):has-text('Download Excel')")
            dl_ = got.value
            check("F2.5 meeting: Download Excel gives the sheet as an Excel file named after the mill",
                  dl_.suggested_filename.endswith(".xlsx") and "meeting" in dl_.suggested_filename and open(dl_.path(), "rb").read(2) == b"PK",
                  dl_.suggested_filename)
            page.emulate_media(media="print")
            on_paper = page.evaluate("""() => ({acts: getComputedStyle(document.querySelector('.ng-acts')).display, save: getComputedStyle(document.querySelector('.ng-save')).display,
                rail: (document.querySelector('#rail') || {offsetParent: null}).offsetParent === null, split: getComputedStyle(document.querySelector('.ng-fab')).breakInside,
                box: getComputedStyle(document.querySelector('.ng-agreed')).borderBottomStyle})""")
            pdf = page.pdf(format="Letter", prefer_css_page_size=True)      # the sheet's own A4 wins over the Letter asked for
            sizes = {tuple(round(float(v), 1) for v in m) for m in re.findall(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]", pdf)}
            a4 = bool(sizes) and all(abs(w - 595.3) < 2 and abs(h_ - 841.9) < 2 for w, h_ in sizes)     # A4, 210 x 297 mm (Letter is 612 x 792 pt)
            check("F2.5 meeting: printed, the sheet is on A4 (its own page size, set on this sheet alone; the buttons, the rail and the save "
                  "box left off paper, no fabric split across two pages, the agreed-price boxes as lines to write on)",
                  on_paper["acts"] == "none" and on_paper["save"] == "none" and on_paper["rail"] and on_paper["split"] == "avoid"
                  and on_paper["box"] == "solid" and a4, f"{on_paper} {sizes}")
            page.emulate_media(media="screen")
            page.fill(f".ng-agreed[aria-label='Agreed price of MUB1, Rs a metre']", "0")
            page.click(".ng-save :is(button, wa-button):has-text('Save the agreed prices')")
            page.wait_for_selector(".ng-save .formmsg:not([hidden])")
            said = page.inner_text(".ng-save .formmsg")
            page.fill(f".ng-agreed[aria-label='Agreed price of MUB1, Rs a metre']", "243.5")
            page.click(".ng-save :is(button, wa-button):has-text('Save the agreed prices')")
            page.wait_for_function("() => /agreed price saved/.test((document.querySelector('#toast') || {}).textContent || '')")
            page.wait_for_selector(".ng-agree:has-text('Recorded: Rs 243.50')")
            after = next(x for x in app.api("/api/meeting?mill=" + urllib.request.quote(mk))["rows"] if x["code"] == "MUB1")
            steps = app.api("/api/negotiations")["items"].get(after.get("tracker_key") or "", {}).get("events", [])
            check("F2.5 meeting: an agreed price of 0 is refused on the page; 243.50 typed and saved goes to the tracker as the Agreed step "
                  "and shows on the sheet as recorded",
                  "between Rs 1 and Rs 50,000" in said and after["agreed"] == 243.5 and any(e.get("kind") == "Agreed" and e.get("price") == 243.5 for e in steps) and not page.errors,
                  f"{said!r} {after.get('agreed')} {steps} {page.errors[:3]}")
            # ------------------------------------------------------------ club orders
            club = app.api("/api/club")
            go(page, "club", ".main h1, .main h2")
            page.wait_for_timeout(300)
            if club["clubs"]:          # the new look (13 Dec 2026): each club's codes in the table tool, drawn once AG Grid is in
                page.wait_for_selector(".ng-club :is(tbody tr, .ag-row)", timeout=30000)
            mine = next((c for c in club["clubs"] if c["mill"] == MILL_A), None)
            ctext = page.inner_text(".main")
            check("F2.5 meeting: the sheet's A4 page size leaves with it (no other page gets a print page size)", not page.evaluate(cb.PAGE_RULES))
            check("F2.5 club: Club orders lists the fabrics to order together with the Rs a metre and the total saved, as the server gives",
                  mine is not None and page.locator(".ng-club").count() == len(club["clubs"]) and "MUB1" in ctext and "MUB2" in ctext
                  and f"Rs {_in(mine['saving_sure'], 0)} the tool is sure of" in ctext and not page.errors, f"{mine} {page.errors[:3]}")
            go(page, "club/" + urllib.request.quote(mine["items_group"] if mine else "", safe=""), ".main h1, .main h2")
            page.wait_for_timeout(300)
            check("F2.5 club: one Items group's club orders, with a link back to every group", page.locator(".ng-club").count() >= 1
                  and page.locator("a[href='#club']").count() >= 1 and not page.errors, str(page.errors[:3]))
            page.context.close()

            # ------------------------------------------------------------ an iPhone 13
            page = person(p.devices["iPhone 13"])
            go(page, "meeting/" + urllib.request.quote(mk, safe=""), ".ng-fab")
            box = page.locator(".ng-agreed").first.bounding_box()
            check("F2.5 meeting on an iPhone 13: the sheet reads one fabric under another, nothing sideways, the agreed-price boxes a finger high",
                  page.evaluate(wide) <= 1 and box["height"] >= 43 and not page.errors, f"{page.evaluate(wide)} {box} {page.errors[:3]}")
            go(page, "club", ".main h1, .main h2")
            page.wait_for_timeout(300)
            check("F2.5 club on an iPhone 13: the table reads as cards, nothing sideways",
                  page.evaluate(wide) <= 1 and (page.locator(".ng-ctable thead").count() == 0 or page.locator(".ng-ctable thead").first.is_hidden()) and not page.errors,
                  str(page.errors[:3]))
            go(page, "item/" + urllib.request.quote(key, safe=""), ".dtabs")
            page.click(".dtabs .tab:has-text('Negotiation')")
            page.wait_for_selector(".ng-hist .ng-hrow")
            check("F2.5 on an iPhone 13: the ladder's steps one under another and the quote history as rows, nothing sideways",
                  page.evaluate(wide) <= 1 and page.locator(".ng-hist .ng-hrow").count() == len(hist) and not page.errors, str(page.errors[:3]))
            page.context.close()
            browser.close()
    finally:
        app.stop()
