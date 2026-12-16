"""The Negotiation desk on Right cost's table (RP.table with the rows in the browser, GP 7 Dec 2026: every list page on
Right cost's table), called from checks/f3b_browser.py (section "f3b") on its made-up quotes, on a computer and an iPhone
13: Right cost's toolbar and "Showing X of Y records", the tick box column and the Columns rail; Status, Step, Mill and
Against the range in the Filters panel, made in the browser (nothing asked of the server); Status: Agreed keeps a row agreed
at a price (shown as "Agreed at Rs …"); ⋮ Export as shown; a remark saved from its row, the rows and the ticks kept (read
again in place); the table tool's earlier saved view read once into the new one; a phone's rows: the desk's own card with
its controls; the biggest Gap Rs/m first unless the reader chose a sort, and an exact search by a fabric code (GP, 7 Dec
2026)."""
import csv
import io
import json
import re
import time

T = ".rpt[data-table='desk']"
KEY, OLD = "rp-table:desk:v1", "rp-grid:desk:v1"
SIG = """sel => { const t = document.querySelector(sel); return t ? [...t.children].map(e => e.tagName.toLowerCase() + '.' + [...e.classList].filter(c => c !== 'on').join('.')
  + (['Cards', 'List', 'Filters', 'More', 'Search'].includes(e.getAttribute('aria-label')) ? '[' + e.getAttribute('aria-label') + ']' : '')
  + (e.tagName === 'SPAN' && e.querySelector('button') ? '(' + [...e.querySelectorAll('button')].map(b => b.getAttribute('aria-haspopup') || 'flip').join(',') + ')' : '')) : null; }"""
WANT_SIG = ["button.ib", "button.ib", "span.vdiv", "input.search", "button.ib[Search]", "span.count", "span.spacer", "button.ib[Cards]", "button.ib[List]",
            "button.selbtn", "span.(flip,menu)", "button.ib[Filters]", "button.ib[More]"]


def rows_at(phone):
    return f"{T} .crows .crow" if phone else f"{T} :is(table, .rpag).grid.desk-table :is(tbody tr, .ag-row)"


def open_desk(page, app, phone):
    page.goto(f"{app.base}/?at={time.time()}#rightcost")
    page.wait_for_selector(".main .tabs", timeout=60000)
    page.click(".main .tabs .tab:has-text('Negotiation desk')")
    page.wait_for_function("""([T, s]) => { const e = document.querySelector(T); return e && !e.querySelector('.skel') && (e.querySelector(s) || e.querySelector('.estate')); }""",
                           arg=[T, rows_at(phone)], timeout=60000)
    page.wait_for_timeout(400)


def filters(page, phone, picks):
    """The Filters panel (a phone: from Sort and filter): each (attribute, value) ticked, then Apply. The labels of its attributes."""
    if phone:
        page.click(f"{T} .rctool .sfbtn")
        page.click(".bsheet button:has-text('Filter the rows'), .bsheet button:has-text('Change the filters')")
    else:
        page.click(f"{T} .rctool button[aria-label='Filters']")
    page.wait_for_selector("#drawer:not([hidden]) .attr[data-attr=status]")
    labels = page.evaluate("() => [...document.querySelectorAll('#drawer .attr')].map(a => a.dataset.attr)")
    for a, v in picks:
        if not page.locator(f"#drawer .attr[data-attr={a}] .vals").count():
            page.click(f"#drawer .attr[data-attr={a}] > button")
        page.check(f"#drawer .attr[data-attr={a}] input[value='{v}']")
    page.click("#drawer .ft button:has-text('Apply')")
    page.wait_for_timeout(500)
    return labels


def run(page, app, look, phone, check, mill_a):
    asked = lambda: [u for u in page.asked if "/api/" in u and "/download" not in u and "/api/desk" not in u]
    page.goto(f"{app.base}/?at={time.time()}#dashboard")
    page.evaluate("ks => ks.forEach(k => localStorage.removeItem(k))", [KEY, OLD])
    real = app.api("/api/desk")
    n = len(real["rows"])
    open_desk(page, app, phone)
    errors0 = len(page.errors)

    # ---- 1. Right cost's structure
    sig = page.evaluate(SIG, f"{T} .toolbar.rctool")
    if phone:
        got = page.evaluate(f"""() => [...document.querySelectorAll("{T} .crows .crow")].map(c => [c.classList.contains('rpt-own'), !!c.querySelector('.desk-crow select'),
            !!c.querySelector('label.ck input.cb'), c.getBoundingClientRect().right <= innerWidth + 1])""")
        count = page.inner_text(f"{T} .chips .count")
        check(f"Desk on Right cost's table ({look}): each row the desk's own card (its Step and Status kept) with a tick box beside it, inside the "
              "screen; the toolbar one row (the search, Sort and filter, ⋮); the count under it; nothing sideways",
              len(got) == n > 0 and all(all(x) for x in got) and sig == ["input.search", "button.selbtn.sfbtn", "button.ib[More]"]
              and count in (f"{n} of {n} records", "1 record") and page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
              and len(page.errors) == errors0, f"{got[:2]} {n} {sig} {count!r} {page.errors[errors0:][:3]}")
    else:
        head = page.evaluate(f"""() => ({{ tick: !!document.querySelector("{T} :is(table, .rpag).grid.rc.desk-table :is(thead th.pin, .ag-grid-pinned-left-cells .ag-header-cell) input.cb[aria-label='Select all loaded rows']"),
            rail: !!document.querySelector("{T} .gridwrap > .colside button"), pinned: [...document.querySelectorAll("{T} :is(table, .rpag).grid :is(thead th.pin, .ag-grid-pinned-left-cells .ag-header-cell)")].map(t => t.dataset.col || 'select'),
            rows: document.querySelectorAll("{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").length, steps: document.querySelectorAll("{T} :is(tbody, .ag-row) td[data-col=step] select").length,
            remarks: document.querySelectorAll("{T} :is(tbody, .ag-row) td[data-col=remarks] input[type=text]").length, old: !!document.querySelector('.rpg[data-grid=desk]'),
            count: (document.querySelector("{T} .rctool .count") || {{}}).textContent }})""")
        check(f"Desk on Right cost's table ({look}): Right cost's toolbar (like and exact search, \"Showing X of Y records\", cards and list, saved "
              "views, sort, Filters, ⋮), the tick box column pinned with the Items group, the Columns rail; each row's Step and Remarks kept; the old table gone",
              sig == WANT_SIG and head["tick"] and head["rail"] and head["pinned"] == ["select", "items_group"] and head["rows"] == head["steps"] == head["remarks"] == n > 0
              and not head["old"] and head["count"] in (f"Showing {n} of {n} records", "1 record") and len(page.errors) == errors0, f"{sig} {head} {n} {page.errors[errors0:][:3]}")

    # ---- 2. the Filters panel: Status, Step, Mill, Against the range; Mill made in the browser
    a0 = len(asked())
    labels = filters(page, phone, [("mill", mill_a)])
    keeps = sum(r["mill"] == mill_a for r in real["rows"])
    shown = page.evaluate("s => [...document.querySelectorAll(s)].map(r => r.textContent)", rows_at(phone))
    chip = page.inner_text(f"{T} .chips")
    check(f"Desk on Right cost's table ({look}): the Filters panel holds Status, Step, Mill and Against the range; Mill = {mill_a} keeps its rows "
          "(made in the browser, nothing asked of the server), a chip names it",
          labels == ["status", "step", "mill", "above"] and len(shown) == keeps > 0 and all(mill_a in t for t in shown) and f"Mill: {mill_a}" in chip
          and len(asked()) == a0 and len(page.errors) == errors0, f"{labels} {len(shown)} vs {keeps} {chip!r} {asked()[a0:][:3]} {page.errors[errors0:][:3]}")

    # ---- 3. ⋮ Export CSV as shown (a computer): the headings shown (Actions left out), the rows the filter keeps
    if not phone:
        heads = page.evaluate(f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col]")].filter(t => t.dataset.col !== 'acts').map(t => t.textContent.replace(/[▲▼]/g, '').trim())""")
        page.click(f"{T} .rctool button[aria-label='More']")
        with page.expect_download(timeout=120000) as dl:
            page.click(".menu :is(button, wa-dropdown-item):has-text('Export CSV, as shown')")
        frows = list(csv.reader(io.StringIO(open(dl.value.path(), "rb").read().decode("utf-8-sig"))))
        check(f"Desk on Right cost's table ({look}): ⋮ Export CSV, as shown: the headings shown in their order (Actions left out), the rows the filter keeps",
              dl.value.suggested_filename.endswith(".csv") and [h.upper() for h in frows[0]] == [h.upper() for h in heads] and len(frows) - 1 == keeps
              and len(page.errors) == errors0, f"{frows[:1]} {heads} {len(frows) - 1} vs {keeps} {page.errors[errors0:][:3]}")

    # ---- 4. a remark saved from its row (a computer): the rows read again in place, the tick kept
    if not phone:
        page.evaluate("k => localStorage.removeItem(k)", KEY)
        open_desk(page, app, phone)
        page.check(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row):nth-child(1) td.pin input.cb")
        box = f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row):nth-child(2) td[data-col=remarks] input"
        page.fill(box, "MU made-up remark")
        with page.expect_response(lambda r: r.url.endswith("/api/desk/change")):
            page.press(box, "Enter")
            page.locator(box).blur()
        page.wait_for_function("T => [...document.querySelectorAll(T + ' td[data-col=remarks] input')].some(i => i.value === 'MU made-up remark')", arg=T, timeout=30000)
        page.wait_for_timeout(800)
        after = [page.locator(rows_at(phone)).count(), page.locator(f"{T} :is(table, .rpag).grid :is(tbody, .ag-row) td.pin input.cb:checked").count(), page.inner_text("#selbar .n")]
        saved = any(r.get("remarks") == "MU made-up remark" for r in app.api("/api/desk")["rows"])
        check(f"Desk on Right cost's table ({look}): a remark typed in its row is saved as before, and the rows are read again in place (every row, the tick kept)",
              saved and after == [n, 1, "1"] and len(page.errors) == errors0, f"{saved} {after} {n} {page.errors[errors0:][:3]}")
        page.click("#selbar .clear")

    # ---- 5. Status: Agreed keeps a row agreed at a price (the desk's answer as the page reads it, nothing saved)
    mine = [r for r in real["rows"] if r["mill"] == mill_a]
    agreed_id = mine[0]["id"]

    def desk_answer(route):
        d = json.loads(json.dumps(app.api("/api/desk")))
        for r in d["rows"]:
            if r["id"] == agreed_id:
                r.update(status="Agreed", agreed_price=250.5)
        route.fulfill(status=200, content_type="application/json", body=json.dumps(d))
    page.route(re.compile(r".*/api/desk(\?.*)?$"), desk_answer)
    page.evaluate("k => localStorage.removeItem(k)", KEY)
    open_desk(page, app, phone)
    filters(page, phone, [("status", "Agreed")])
    shown = " ".join(page.evaluate("s => [...document.querySelectorAll(s)].map(r => r.textContent)", rows_at(phone)))
    n_ag = page.locator(rows_at(phone)).count()
    agreed_class = page.locator(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row).desk-agreed").count() if not phone else n_ag
    want = sum(r["status"] == "Agreed" for r in real["rows"]) + (mine[0]["status"] != "Agreed")
    check(f"Desk on Right cost's table ({look}): Status: Agreed keeps a row agreed at a price (shown as \"Agreed at Rs …\", its row marked agreed), "
          "filtered by its status itself",
          n_ag == want >= 1 and agreed_class == n_ag and mill_a in shown and "250.50" in shown and len(page.errors) == errors0,
          f"{n_ag} vs {want} {agreed_class} {shown[:160]!r} {page.errors[errors0:][:3]}")
    page.unroute(re.compile(r".*/api/desk(\?.*)?$"))

    # ---- 6. the table tool's earlier saved view (rp-grid:desk:v1): read once into Right cost's table's, then removed; a mill
    # no row has any more is dropped without a word (GP, 7 Dec 2026), the other filter kept
    page.evaluate("ks => { localStorage.removeItem(ks[0]); localStorage.setItem(ks[1], JSON.stringify({ v: 1, filters: { mill: 'MU Gone Mill', status: 'Open' } })); }", [KEY, OLD])
    open_desk(page, app, phone)
    page.wait_for_timeout(300)
    got = [page.locator(rows_at(phone)).count(), page.inner_text(f"{T} .chips")]
    kept = json.loads(page.evaluate("k => localStorage.getItem(k)", KEY) or "{}")
    old = page.evaluate("k => localStorage.getItem(k)", OLD)
    opens = sum(r["status"] == "Open" for r in app.api("/api/desk")["rows"])
    check(f"Desk on Right cost's table ({look}): the earlier saved view (rp-grid:desk:v1) is read once into rp-table:desk:v1 and removed; its mill no "
          "row has any more is dropped without a word (no chip, no error), its Status: Open kept (the Open rows)",
          got[0] == opens > 0 and "Mill:" not in got[1] and "Status: Open" in got[1] and kept.get("filters") == {"status": ["Open"]}
          and old is None and len(page.errors) == errors0, f"{got} vs {opens} {kept.get('filters')} {old} {page.errors[errors0:][:3]}")
    page.evaluate("ks => ks.forEach(k => localStorage.removeItem(k))", [KEY, OLD])

    # ---- 7. GP, 7 Dec 2026: the desk opens sorted by the biggest Gap Rs/m first (a blank gap last), the toolbar naming it; a sort
    # the reader chose wins; an exact search finds a row by its Items group or any of its fabric codes
    rows = app.api("/api/desk")["rows"]
    by_gap = [r for _, r in sorted(enumerate(rows), key=lambda x: (x[1]["gap"] is None, -(x[1]["gap"] or 0), x[0]))]
    want = [(r["items_group"], r["mill"]) for r in by_gap]
    open_desk(page, app, phone)
    if phone:
        got = page.evaluate(f"""() => [...document.querySelectorAll("{T} .crows .crow .desk-crow > div:first-child")].map(d => [...d.querySelectorAll('b')].map(b => b.textContent))""")
        named = None
    else:
        got = page.evaluate(f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)")].map(t => [t.querySelector('td[data-col=items_group] b').textContent,
            t.querySelector('td[data-col=mill]').textContent.trim()])""")
        named = [page.get_attribute(f"{T} .rctool .selbtn[aria-label^='Sort by']", "aria-label"), page.get_attribute(f"{T} :is(th, .ag-header-cell)[data-col=gap]", "aria-sort")]
    gaps = [r["gap"] for r in by_gap]
    check(f"Desk on Right cost's table ({look}): it opens sorted by the biggest Gap Rs/m first, a blank gap last"
          + ("" if phone else ", the toolbar naming the sort (Sort by: Gap Rs/m, descending)"),
          [tuple(x) for x in got] == want and len(want) == n and any(g is not None for g in gaps)
          and (phone or named == ["Sort by: Gap Rs/m", "descending"]) and len(page.errors) == errors0, f"{got} vs {want} {gaps} {named} {page.errors[errors0:][:3]}")
    if not phone:
        page.click(f"{T} :is(th, .ag-header-cell)[data-col=mill]")
        page.wait_for_timeout(400)
        open_desk(page, app, phone)
        named = page.get_attribute(f"{T} .rctool .selbtn[aria-label^='Sort by']", "aria-label")
        mills = page.evaluate(f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).grid :is(tbody, .ag-row) td[data-col=mill]")].map(t => t.textContent.trim())""")
        check(f"Desk on Right cost's table ({look}): a sort the reader chose (Mill) is kept over the default when the desk opens again",
              named == "Sort by: Mill" and mills == sorted(mills, key=str.lower) and len(page.errors) == errors0, f"{named} {mills} {page.errors[errors0:][:3]}")

        def exact(text):
            page.fill(f"{T} input.search", text)
            page.click(f"{T} .rctool button[aria-label='Exact search: the Upload group or a fabric code matches exactly']")
            page.wait_for_timeout(500)
            return [sorted(page.evaluate(f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)")].map(t => t.querySelector('td[data-col=items_group] b').textContent
                + ' | ' + t.querySelector('td[data-col=mill]').textContent.trim())""")), page.inner_text(f"{T} .chips")]
        codes = lambda r: {str(c["code"]).lower() for c in r["codes"]}
        one = next(r for r in rows if len(codes(r)) and not any(codes(r) & codes(x) for x in rows if x is not r))
        code = sorted(codes(one))[0].upper()
        other = next(r for r in rows if r["items_group"] != one["items_group"])
        got1, got2 = exact(f"{code} MUNOPE9"), exact(f"{other['items_group'].lower()} {code}")
        want1 = [f"{one['items_group']} | {one['mill']}"]
        want2 = sorted({f"{r['items_group']} | {r['mill']}" for r in rows if r["items_group"] == other["items_group"]} | set(want1))
        check(f"Desk on Right cost's table ({look}): exact search finds a row by one of its fabric codes ({code}: its one row, no \"No Results For\" for it) "
              "and says the entry no row has; an Items group and a fabric code typed together find the rows of either",
              got1[0] == want1 and "No Results For: MUNOPE9" in got1[1] and f"No Results For: {code}" not in got1[1]
              and got2[0] == want2 and "No Results For" not in got2[1] and len(page.errors) == errors0, f"{got1} {want1} {got2} {want2} {page.errors[errors0:][:3]}")
        # the cold review (7 Dec 2026): rows ticked, the selection bar's "Search for exactly these" searches their Items groups
        # (the code column, what the exact search reads), not the rows' inner ids, and finds those rows
        page.fill(f"{T} input.search", "")
        page.click(f"{T} .rctool button[aria-label='Exact search: the Upload group or a fabric code matches exactly']")
        page.wait_for_function(f"""() => document.querySelectorAll("{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").length === {n}""")
        ticked = page.evaluate(f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)")].slice(0, 2).map(t => t.querySelector('td[data-col=items_group] b').textContent)""")
        for i in (1, 2):
            page.check(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row):nth-child({i}) td.pin input.cb")
        page.click("#selbar button[aria-label='Actions on the selected rows']")
        page.click(".menu :is(button, wa-dropdown-item):has-text('Search for exactly these')")
        page.wait_for_timeout(500)
        typed = page.input_value(f"{T} input.search")
        found = sorted(page.evaluate(f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)")].map(t => t.querySelector('td[data-col=items_group] b').textContent
            + ' | ' + t.querySelector('td[data-col=mill]').textContent.trim())"""))
        want3 = sorted(f"{r['items_group']} | {r['mill']}" for r in rows if r["items_group"] in ticked)
        check(f"Desk on Right cost's table ({look}): two rows ticked, the selection bar's \"Search for exactly these\" searches their Items groups "
              "(not the rows' inner ids) and finds those rows, no \"No Results For\"",
              sorted(x.strip() for x in typed.split(",")) == sorted(ticked) and found == want3 and len(want3) >= 2
              and "No Results For" not in page.inner_text(f"{T} .chips") and len(page.errors) == errors0, f"{typed!r} {ticked} {found} {want3} {page.errors[errors0:][:3]}")
    page.evaluate("ks => ks.forEach(k => localStorage.removeItem(k))", [KEY, OLD])
