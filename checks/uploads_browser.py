"""Right cost > Quote uploads on Right cost's table (GP, 7 Dec 2026: every list page on Right cost's table): its three lists, the
uploads, the mills' rate cards and the layouts kept, each RP.table with the rows held in the browser (cfg.local). Called
from checks/f3b_browser.py's run() at its end (its app, after its own lists were checked), with one line. Made-up data
only: the f3b setup's two quote sheets, then a made-up mill price sheet (a rate card) and a made-up sheet in a mill's own
layout kept as a template (a layout), uploaded here.

On a computer (1366 px): each list's toolbar in Right cost's order (like and exact search, the search box, "Showing X of
Y records", card and list views, saved views, the sort, the filters, ⋮), the header's tick box, the Columns rail, every
row; the Uploads' Mill filter in the Filters drawer (the rows it keeps); Columns (a column unticked goes, Reset brings it
back); ⋮ Export CSV, as shown (POSTed to the page's own address, the headings and rows as shown); the card view (the
page's own card, its Download the file kept). On an iPhone 13: each list as rows of the page's own cards, a tick box each,
Sort and filter, nothing sideways. No error on the page."""
import csv
import io
import datetime as dt
import json
import time
from zoneinfo import ZoneInfo

URL = "/api/lists/uploads/download"
LISTS = (("uploads", "uploads"), ("rate-cards", "rate_cards"), ("layouts", "mappings"))
# GP (7 Dec 2026): each list starts newest first, the sort named in the toolbar: its column, its heading, the row's date
SORT = {"uploads": ("uploaded_at", "Uploaded", "uploaded_at"), "rate-cards": ("at", "Worked out", "at"), "layouts": ("saved_at", "Saved", "saved_at")}
# the made-up own layout's columns, as GP's synonyms read them (when a layout already kept reads the sheet, no guess is given)
LAYOUT = {"Fab Code": "Article", "EPI": "Ends", "PPI": "Picks", "Ex mill price": "Rate", "Total order qnty": "Qty", "F.W.": "Finished width",
          "Warp": "Warp", "Weft": "Weft", "Weave": "Weave", "YD/NYD": "YD/NYD"}
TOOLBAR = """t => { const b = document.querySelector(`.rpt[data-table="${t}"] .rctool`); return b ? [...b.children].map(e => e.matches('input.search') ? 'search' : e.getAttribute('aria-label')
    || (e.classList.contains('count') ? 'count' : e.classList.contains('selbtn') ? 'saved' : e.tagName === 'SPAN' && e.querySelector('button') ? 'sort'
    : [...e.classList].join('.'))) : null; }"""
HEADS = """t => [...document.querySelectorAll(`.rpt[data-table="${t}"] :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col]`)].map(x => x.dataset.col)"""


def _setup(app):
    """A made-up mill price sheet (its rate card) and a made-up sheet in a mill's own layout, kept as a template."""
    import made_up
    import negotiate_browser as nb
    import pandas as pd
    tag = str(int(time.time()))[-5:]          # codes of their own: a sheet already kept in the run's database is refused again
    ms = made_up.mill_sheet_xlsx([{k: (v.replace("MUAR", "MUUP" + tag) if isinstance(v, str) and v.startswith("MUAR") else v) for k, v in r.items()}
                                  for r in made_up.mill_sheet_rows()])
    ck = nb._form(app, "/api/calculator/check", {"freight_included": "true"}, "mu_upl_mill_sheet.xlsx", ms)
    nb._form(app, "/api/calculator/upload", {"freight_included": "true", "sha256": ck.get("sha256") or ""}, "mu_upl_mill_sheet.xlsx", ms)
    df = pd.read_excel(io.BytesIO(made_up.own_layout_xlsx()))
    df["Article"] = [f"MUUPO{tag}{i}" for i in range(len(df))]
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    own = buf.getvalue()
    o1 = nb._form(app, "/api/calculator/check", {"mill": "MU Upl Own Mills"}, "mu_upl_own.xlsx", own)
    nb._form(app, "/api/calculator/upload", {"mill": "MU Upl Own Mills", "mapping": json.dumps(o1.get("guess") or LAYOUT), "template": "MU Upl Own Mills quote"}, "mu_upl_own.xlsx", own)
    for _ in range(300):            # the new rows costed before the pages are read (Right cost's list settled for the sections after)
        if not any(r.get("band") == "Working it out" for r in app.costs() if r["source"] == "Fabric list"):
            break
        time.sleep(1)
    return app.api("/api/calculator")


def _tab(browser, size, cb):
    ctx = browser.new_context(**size, accept_downloads=True, service_workers="block")
    ctx.add_init_script(cb.INIT)
    page = ctx.new_page()
    page.set_default_timeout(60000)
    page.errors, page.posted = [], []
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in cb.IGNORE) else None)
    page.on("request", lambda r: page.posted.append(json.loads(r.post_data or "{}")) if r.method == "POST" and r.url.endswith(URL) else None)
    return page


def _open(page, app):
    page.goto(f"{app.base}/?at={time.time()}#uploads")
    page.wait_for_function("""() => ['uploads', 'rate-cards', 'layouts'].every(t => { const e = document.querySelector(`.rpt[data-table="${t}"]`);
        return e && !e.querySelector('.skel') && e.querySelector(':is(tbody tr, .ag-row), .card, .crow'); })""")
    page.wait_for_timeout(300)


def _ist_day(stamp):
    """The day of the month of a stored time as the page shows it, in India time (a time with no zone is UTC, as stored): the
    UTC day differs from the page's from 18:30 UTC on."""
    at = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    return str((at if at.tzinfo else at.replace(tzinfo=dt.timezone.utc)).astimezone(ZoneInfo("Asia/Kolkata")).day)


def _rows(page, t):
    return page.locator(f".rpt[data-table='{t}'] :is(table, .rpag).grid :is(tbody tr, .ag-row), .rpt[data-table='{t}'] .cards > .card, .rpt[data-table='{t}'] .crows > .crow").count()


def run(browser, app, p, check, cb):
    v = _setup(app)
    n = {t: len(v[k]) for t, k in LISTS}
    page = _tab(browser, {"viewport": cb.DESK}, cb)
    page.goto(f"{app.base}/#dashboard")
    page.evaluate("() => { for (const k of Object.keys(localStorage)) if (k.startsWith('rp-table:') || k.startsWith('rp-grid:')) localStorage.removeItem(k); }")
    _open(page, app)
    # 14 Dec 2026 (the flaky Uploads check): the admin's settings answering slowly (held 3 s here) while AG Grid arrives
    # left the three lists as grey outlines for good; they are read before the lists are drawn, so the lists still show
    slow = _tab(browser, {"viewport": cb.DESK}, cb)
    slow.route("**/api/calculator/settings", lambda r: (slow.wait_for_timeout(3000), r.continue_()))
    slow.set_default_timeout(20000)
    try:
        _open(slow, app)
        drawn = True
    except Exception as e:  # noqa: BLE001 - a timeout here is the failure checked
        drawn = repr(e)[:200]
    check("Uploads (1366 px): with the admin's settings slow to answer (3 s), the three lists still draw their rows (no grey outline left)",
          drawn is True and not slow.errors, f"{drawn} {slow.errors[:3]}")
    slow.context.close()
    want = ["Search: contains the words", None, "vdiv", "search", "Search", "count", "spacer", "Cards", "List", "saved", "sort", "Filters", "More"]
    for t, k in LISTS:
        col, name, field = SORT[t]
        sort_label = page.get_attribute(f".rpt[data-table='{t}'] .rctool button[aria-label^='Sort by:']", "aria-label")
        aria = page.get_attribute(f".rpt[data-table='{t}'] :is(thead th, .ag-header-cell)[data-col='{col}']", "aria-sort")
        newest = sorted((str(x.get(field) or "") for x in v[k]), reverse=True)[0]
        first = page.evaluate(f"""() => document.querySelector(".rpt[data-table='{t}'] :is(tbody tr, .ag-row) td[data-col='{col}']").textContent.trim()""")
        check(f"Uploads, {t} (1366 px): starts sorted by {name}, newest first, the sort named in the toolbar and on its heading",
              sort_label == f"Sort by: {name}" and aria == "descending" and _ist_day(newest) in first, f"{sort_label!r} {aria} {first!r} {newest!r}")
        bar = page.evaluate(TOOLBAR, t)
        count = page.inner_text(f".rpt[data-table='{t}'] .rctool .count")
        # GP, 17 Dec 2026 (the space rule): the quote uploads' Bulk upload button sits in their toolbar, after the search
        w_t = want[:5] + ["btn.fill.upl-bulk"] + want[5:] if t == "uploads" else want
        ok_bar = bar is not None and len(bar) == len(w_t) and all(w is None or b == w for b, w in zip(bar, w_t)) and bar[1].startswith("Exact search")
        check(f"Uploads, {t} (1366 px): Right cost's toolbar in its order (like and exact search, the search, the quote uploads' Bulk upload, Showing X of Y, card and list, saved views, sort, filters, ⋮), "
              "the header's tick box, the Columns rail, every row",
              ok_bar and count == (f"Showing {n[t]} of {n[t]} records" if n[t] > 1 else "1 record") and page.locator(f".rpt[data-table='{t}'] :is(thead, .ag-header) input.cb").count() == 1
              and page.locator(f".rpt[data-table='{t}'] .colside button").count() == 1 and _rows(page, t) == n[t] > 0, f"{bar} {count!r} {_rows(page, t)} of {n[t]}")
    # the Uploads' Mill filter, in the Filters drawer: the rows of that mill only; then cleared
    T = ".rpt[data-table='uploads']"
    mill = sorted({u["mill"] for u in v["uploads"] if u.get("mill")})[0]
    keeps = sum(u.get("mill") == mill for u in v["uploads"])
    page.click(f"{T} .rctool button[aria-label='Filters']")
    page.wait_for_selector("#drawer:not([hidden]) .attr[data-attr='kind']")
    page.click("#drawer .attr[data-attr='mill'] > button")
    page.check(f"#drawer .attr[data-attr='mill'] input.cb[value='{mill}']")
    page.click("#drawer button:has-text('Apply')")
    page.wait_for_function(f"""() => document.querySelectorAll("{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").length === {keeps}""")
    chip = page.locator(f"{T} .chips .chip").all_inner_texts()
    # the chip as the page shows it: a mill named as SAP writes it ("1290002    TUNGA COTTON MILLS", from the p1 section's
    # sheet when it ran first) reads with single spaces on the page
    one = lambda x: " ".join(str(x).split())
    check("Uploads (1366 px): the Mill and Kind filters in the Filters drawer; a mill ticked keeps its uploads only, said in a chip",
          _rows(page, "uploads") == keeps < n["uploads"] and any(one(mill) in one(c) for c in chip), f"{_rows(page, 'uploads')} of {keeps} {chip}")
    page.click(f"{T} .chips .chip button")
    page.wait_for_function(f"""() => document.querySelectorAll("{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").length === {n['uploads']}""")
    # the cold review (7 Dec 2026): an exact search takes a name with spaces in it whole ("Mill Alpha" one entry, as the
    # Supplier list), a pasted comma list still each entry: on the rate cards (a mill's name) or else the layouts (a name)
    t2, k2, f2 = next(((t, k, f) for t, k, f in (("rate-cards", "rate_cards", "mill"), ("layouts", "mappings", "name")) if any(" " in one(x.get(f) or "") for x in v[k])), (None, None, None))
    X = f".rpt[data-table='{t2}']"
    name = next(one(x[f2]) for x in v[k2] if " " in one(x.get(f2) or "")) if t2 else ""
    want_n = sum(one(x.get(f2) or "").casefold() == name.casefold() for x in v[k2]) if t2 else 0

    def exact(text):
        page.fill(f"{X} .rctool input.search", text)
        page.click(f"{X} .rctool button[aria-label^='Exact search']")
        page.wait_for_timeout(500)
        return _rows(page, t2), page.locator(f"{X} .chips .chip.bad").all_inner_texts()
    whole = exact(name.upper()) if t2 else (0, [])
    listed = exact(f"{name}, No such mill (made up)") if t2 else (0, [])
    if t2:
        page.fill(f"{X} .rctool input.search", "")
        page.click(f"{X} .rctool button[aria-label^='Exact search']")
        page.wait_for_function(f"""() => document.querySelectorAll("{X} :is(table, .rpag).grid :is(tbody tr, .ag-row)").length === {n[t2]}""")
    check(f"Uploads (1366 px): an exact search of a name with a space ({name!r}, {t2}) finds it whole, case aside; a pasted comma list "
          "still each entry, the one no row has named in a No Results For chip",
          bool(t2) and whole == (want_n, []) and want_n > 0 and listed[0] == want_n and listed[1] == ["No Results For: No such mill (made up)"], f"{t2} {whole} {listed} {want_n}")
    # Columns: Terms unticked goes; Reset to default brings it back
    page.click(f"{T} .colside button")
    page.uncheck(".colpanel label[data-col='terms_words'] input")
    gone = "terms_words" not in page.evaluate(HEADS, "uploads")
    page.click(".colpanel button:has-text('Reset to default')")
    back = "terms_words" in page.evaluate(HEADS, "uploads")
    page.click(".colpanel button[aria-label='Close']")
    check("Uploads (1366 px): the Columns panel at the right edge: a column unticked goes, Reset to default brings it back", gone and back, f"{gone} {back}")
    # ⋮ Export CSV, as shown: POSTed to the page's own address, the headings and the rows as shown
    heads = page.evaluate(f"""() => [...document.querySelectorAll("{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col]")].filter(x => x.dataset.col !== 'acts').map(x => x.querySelector('.hl').textContent.replace(/[▲▼]/g, '').trim())""")
    with page.expect_download() as dl:
        page.click(f"{T} .rctool button[aria-label='More']")
        page.click(".menu :is(button, wa-dropdown-item):has-text('Export CSV, as shown')")
    got = list(csv.reader(io.StringIO(open(dl.value.path(), "rb").read().decode("utf-8-sig"))))
    sent = page.posted[-1].get("shown", {}) if page.posted else {}
    check("Uploads (1366 px): ⋮ Export CSV, as shown: POST /api/lists/uploads/download with {shown}, the headings shown (no Actions) and every row",
          sent.get("fmt") == "csv" and sent.get("heads") == heads and got and got[0] == heads and len(got) - 1 == n["uploads"],
          f"{sent.get('heads')} {heads} {got[:1]} {len(got) - 1}")
    # the card view: the page's own card, its actions kept
    page.click(f"{T} .rctool button[aria-label='Cards']")
    page.wait_for_selector(f"{T} .cards .card.rpt-own .upl")
    cards = page.locator(f"{T} .cards .card.rpt-own .upl").count()
    widths = page.evaluate(f"""() => [...document.querySelectorAll("{T} .cards > .card")].map(c => Math.round(c.getBoundingClientRect().width))""")
    whole = page.evaluate(f"""() => [...document.querySelectorAll("{T} .cards .upl-top b")].every(b => b.scrollWidth <= b.clientWidth + 1 && b.getBoundingClientRect().right <= b.closest('.card').getBoundingClientRect().right + 1)""")
    dl_btns = page.locator(f"{T} .cards .upl-acts button:has-text('Download the file')").count()
    page.click(f"{T} .rctool button[aria-label='List']")
    check("Uploads (1366 px): the card view is the page's own card (its Download the file kept), a tick box each, each card at least 300 px wide, "
          "each file's name whole; no error on the page",
          cards == n["uploads"] and dl_btns >= 1 and min(widths) >= 300 and whole and page.locator(f"{T} .cards .card input.cb").count() == 0 and not page.errors, f"{cards} {dl_btns} {widths} {whole} {page.errors[:3]}")
    page.context.close()
    # an iPhone 13: each list as rows of the page's own cards, a tick box each, Sort and filter, nothing sideways
    page = _tab(browser, p.devices["iPhone 13"], cb)
    _open(page, app)
    for t, _ in LISTS:
        rows = page.locator(f".rpt[data-table='{t}'] .crows > .crow.rpt-own").count()
        ticks = page.locator(f".rpt[data-table='{t}'] .crows > .crow.rpt-own > label.ck input.cb").count()
        placed = page.evaluate("""t => [...document.querySelectorAll(`.rpt[data-table="${t}"] .crow > label.ck`)].every(l => { const r = l.getBoundingClientRect(), c = l.parentElement.getBoundingClientRect();
            return r.top >= c.top - 1 && r.bottom <= c.bottom + 1; })""", t)
        wide = page.evaluate("() => { const b = document.querySelector('.pgbox'); return Math.max(document.documentElement.scrollWidth - innerWidth, b ? b.scrollWidth - b.clientWidth : 0); }")
        check(f"Uploads, {t} on an iPhone 13: every row as the page's own card with its tick box inside it, Sort and filter, nothing sideways",
              rows == ticks == n[t] and placed and page.locator(f".rpt[data-table='{t}'] .rctool .sfbtn").count() == 1 and wide <= 1 and not page.errors,
              f"{rows} {ticks} of {n[t]} {placed} {wide} {page.errors[:3]}")
    page.context.close()
