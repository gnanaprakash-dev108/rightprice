"""IA v3 part H's screens (FE-BulkUpload, FE-Uploads; GP, 9 Dec 2026, pictures 06 and 07), called from check_browser.py's
section "uploads" with one line. An app of its own with users and roles on (an admin and a Buyer), on made-up files only:
- New cost > Bulk upload: Freight included, GST included and Priced a kilo start unticked; Mill and Plant show when Freight
  included is ticked (and GST's % box when GST included is), and stay hidden for a file whose rows name their mill;
- a made-up quote file dropped is read (its layout and lines), Check the file costs it in the background, the pop-up left
  open shows the count and, once ready, "Import N rows" (only the rows that passed, 10 Dec 2026) with "Nothing is kept
  until you import."; under the result line the rows that failed (line, fabric, why) and "Download the failed rows" (the
  file's layout with a Reason column); nothing is kept before Import; Import keeps the rows that passed only (Right cost's
  list has them), the failed ones then "Not imported: why";
- a file whose rows all fail: "No row passed the check", no Import, the first 10 failed rows and "and 2 more on Uploads",
  which opens the batch on the Uploads page;
- the Uploads page (#all-uploads): picture 07's columns in its order, the newest first, the batch's Records Processed and
  Summary, an exact search by the batch ID, and the next page only when asked (a page of PAGE rows);
- a batch's side panel: "<Batch ID> · line by line", the count words, one row per line (Line, Fabric, Should-cost Rs/m,
  Status) with "Not costed: why" and "Left out: no fabric code"; a batch at Ready to import has Import N rows, "Nothing is
  kept until you import." and Discard, which leaves it Discarded;
- a Buyer sees only their own uploads;
- an iPhone 13: the page and the side panel inside the screen, the controls at least 44 px tall;
- no error in the browser's console. `cb` is check_browser itself."""
import time
import urllib.parse
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

ADMIN, BUYER = "gp@example.com", "bea.bulk@example.com"
MILL = "MU Bulk Mill"           # a made-up mill name
PAGE = 5          # the table's smallest page (RP_TABLE_PAGE_SIZE is held at 5 or more)
T = ".rpt[data-table='all-uploads']"
HEADS = ["", "Batch ID", "Status", "File Name", "Object", "Imported On", "Completed On", "Records Processed", "Summary"]


def quote_file(n, prefix, no_ppi=0, no_code=0):
    """A made-up quote file in the RightPrice template's layout (uploads_checks' own): line no_ppi without PPI, line no_code
    without a fabric code."""
    import uploads_checks
    return uploads_checks._book(uploads_checks.quote_rows(n, prefix, no_ppi, no_code, MILL))


def start(app, cb, data, name, who):
    """Check the file through the address Bulk upload uses, as this person: the batch."""
    return cb.post_file(app, "/api/uploads/quotes", name, data, who=who)


def ready(app, batch, who, seconds=180):
    t0 = time.time()
    while time.time() - t0 < seconds:
        b = app.api(f"/api/uploads/{batch}?limit=1", who=who)
        if b.get("status") not in ("queued", "working"):
            return b
        time.sleep(0.3)
    return app.api(f"/api/uploads/{batch}?limit=1", who=who)


def run(data, check, cb):
    import os
    from playwright.sync_api import sync_playwright
    app = cb.App(data, {"RIGHTPRICE_ADMINS": ADMIN})
    try:
        try:
            app.api("/api/users/add", {"email": BUYER, "role": "Buyer", "name": "Bea Bulk"}, who=ADMIN)
        except Exception:  # noqa: BLE001 - already added by an earlier run on this data
            pass
        path = os.path.join(data, "MU bulk quotes.xlsx")
        with open(path, "wb") as f:
            f.write(quote_file(12, "MUBU", no_ppi=2, no_code=5))
        with sync_playwright() as p:
            browser = rp_ui.launch(p)

            def person(who, theme="light", dev=None):
                ctx = browser.new_context(**(p.devices[dev] if dev else {"viewport": cb.DESK, "device_scale_factor": 1}),
                                          extra_http_headers={"X-MS-CLIENT-PRINCIPAL-NAME": who})
                ctx.add_init_script(f"try {{ localStorage.setItem('rp-theme', '{theme}'); }} catch (e) {{}}\n" + cb.INIT
                                    + f"\nwindow.RP_TABLE_PAGE_SIZE = {PAGE};")
                page = ctx.new_page()
                page.set_default_timeout(60000)
                page.errors, page.asked = [], []
                page.on("pageerror", lambda e: page.errors.append(str(e)))
                page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in cb.IGNORE) else None)
                page.on("request", lambda r: page.asked.append(r.url))
                return page

            page = person(ADMIN)
            bulk_upload(page, app, check, path)
            uploads_page(page, app, check)
            side_panel(page, app, check, cb)
            none_passed(page, app, check, data)
            paging(page, app, check, cb)
            check("Bulk upload and the Uploads page: no error in the browser's console", not page.errors, str(page.errors[:3]))
            page.context.close()
            buyer(person(BUYER), app, check, cb)
            phone(person(ADMIN, "dark", "iPhone 13"), app, check, cb)
            browser.close()
    finally:
        app.stop()


def go(page, app, address):
    page.goto(f"{app.base}/?at={time.time()}#{address}")
    page.wait_for_function("() => typeof RPA !== 'undefined' && !!RPA.me")


def drawn(page):
    page.wait_for_function("""t => { const e = document.querySelector(t); if (!e || e.querySelector('.skel')) return false;
        if (e.querySelector('.rpt-more button[disabled]')) return false;
        return !!e.querySelector('table.grid tbody tr, .cards .card, .crows .crow, .empty'); }""", arg=T, timeout=60000)
    page.wait_for_timeout(300)


def bulk_upload(page, app, check, path):
    go(page, app, "rightcost?new=bulk")
    page.wait_for_selector(".popup .bulk-zone")
    ticks = page.evaluate("() => [...document.querySelectorAll('.popup .bulk-tick')].map(t => [t.querySelector(':scope > span').textContent.trim(), t.querySelector(':scope > input').checked])")
    hidden = [page.is_visible(".popup .bulk-mill"), page.is_visible(".popup .bulk-pctbox")]
    page.click(".popup .bulk-tick:has-text('Freight included') input")
    page.click(".popup .bulk-tick:has-text('GST included') input")
    shown = [page.is_visible(".popup .bulk-mill input[aria-label='Mill']"), page.is_visible(".popup .bulk-mill input[aria-label='Plant']"),
             page.is_visible(".popup .bulk-pctbox input[aria-label='GST %']")]
    check("Bulk upload: Freight included, GST included and Priced a kilo start unticked, Mill, Plant and the GST % hidden; Freight included "
          "ticked shows Mill and Plant, GST included its % box", ticks == [["Freight included", False], ["GST included", False], ["Priced a kilo", False]]
          and hidden == [False, False] and shown == [True, True, True], f"{ticks} {hidden} {shown}")
    page.click(".popup .bulk-tick:has-text('Freight included') input")
    page.click(".popup .bulk-tick:has-text('GST included') input")
    page.asked.clear()
    page.set_input_files(".popup .bulk input[type=file]", path)
    page.wait_for_selector(".popup .bulk-read:has-text('lines')")
    read = page.inner_text(".popup .bulk-read")
    mill_hidden = not page.is_visible(".popup .bulk-mill")
    page.dblclick(".popup .bulk-check")          # a double click: one batch all the same
    page.wait_for_selector(".popup .bulk-batch")
    said = page.inner_text(".popup .bulk-batch")
    page.wait_for_selector(".popup .bulk-import", timeout=180000)
    batch_txt = page.inner_text(".popup .bulk-batch")
    label = page.inner_text(".popup .bulk-import")
    failed = page.evaluate("() => [...document.querySelectorAll('.popup .bulk-ftable tbody tr')].map(tr => [...tr.cells].map(td => td.textContent.trim()))")
    with page.expect_download() as got:
        page.click(".popup .bulk-fdl")
    xlsx = got.value.path()
    import pandas as pd
    sheet = pd.read_excel(xlsx)
    sent = list(pd.read_excel(path).columns)
    check("Bulk upload (10 Dec 2026): under the result line the rows that failed, each with its line as the file has it, its fabric code and why; "
          "\"Download the failed rows\" gives an Excel in the file's own template with a Reason column, the failed rows only",
          len(failed) == 2 and failed[0][:2] == ["2", "MUBU002"] and failed[0][2].startswith("Not costed: ")
          and failed[1] == ["5", "(no code)", "Left out: no fabric code"] and got.value.suggested_filename.endswith("failed rows.xlsx")
          and list(sheet.columns) == sent + ["Reason"] and len(sheet) == 2 and sheet["Fabric code"].iloc[0] == "MUBU002"
          and sheet["Reason"].iloc[1] == "Left out: no fabric code", f"{failed} {list(sheet.columns)[-2:]} {len(sheet)}")
    kept_before = any(str((r.get("mill") or {}).get("Fab Code") or r.get("code") or "").startswith("MUBU") for r in app.api("/api/list", {}, who=ADMIN)["rows"])
    paths = [urllib.parse.urlsplit(u).path for u in page.asked]
    check("Bulk upload: the made-up file read when dropped (the RightPrice template, 12 lines; its rows name their mill, so Mill stays hidden); "
          "Check the file says each line is costed in the background (see Uploads), the ring asked; left open: 12 | 12, 2 failed · 10 passed, "
          "Import 10 rows (the rows that passed), \"Nothing is kept until you import.\", and nothing kept yet",
          read.startswith("The RightPrice template · 12 lines") and mill_hidden and ("background" in said or "Ready to import" in said)
          and "12 | 12" in batch_txt and "2 failed · 10 passed" in batch_txt and label == "Import 10 rows" and "Nothing is kept until you import." in batch_txt and not kept_before
          and "/api/uploads/quotes/read" in paths and "/api/uploads/working" in paths, f"{read!r} {mill_hidden} {said!r} {batch_txt!r} {label!r} {kept_before}")
    page.click(".popup .bulk-import")
    page.wait_for_selector(".popup .bulk-batch .bulk-pass:has-text('Imported')")
    toast = page.inner_text("#toast")
    page.wait_for_selector(".popup .bulk-ftable td:has-text('Not imported')")
    after = page.evaluate("() => [...document.querySelectorAll('.popup .bulk-ftable tbody tr')].map(tr => tr.cells[2].textContent.trim())")
    page.popup_lines = {r[1]: r[0] for r in page.evaluate("() => [...document.querySelectorAll('.popup .bulk-ftable tbody tr')].map(tr => [...tr.cells].map(td => td.textContent.trim()))")}
    kept = sorted({str((r.get("mill") or {}).get("Fab Code") or "") for r in app.api("/api/list", {}, who=ADMIN)["rows"]} & {f"MUBU{k:03d}" for k in range(1, 13)})
    batches = sum(1 for r in app.api("/api/uploads?limit=50", who=ADMIN)["rows"] if r["filename"] == "MU bulk quotes.xlsx")
    check("Bulk upload: Check the file clicked twice made one batch; Import keeps only the 10 rows that passed (not the one not costed, not "
          "the line without a code) and says so; the failed rows stay listed, \"Not imported: why\"",
          batches == 1 and "Imported: 10 added" in toast and len(kept) == 10 and "MUBU005" not in kept and "MUBU002" not in kept
          and len(after) == 2 and all(x.startswith("Not imported: ") for x in after), f"{batches} batches {toast!r} {kept} {after}")
    page.keyboard.press("Escape")


def uploads_page(page, app, check):
    go(page, app, "all-uploads")
    drawn(page)
    heads = page.evaluate("t => [...document.querySelectorAll(t + ' table.grid thead th')].filter(x => x.dataset.col).map(x => x.textContent.replace(/[▲▼▾]/g, '').trim())", T)
    first = page.evaluate("t => { const tr = document.querySelector(t + ' table.grid tbody tr'); return tr ? Object.fromEntries([...tr.querySelectorAll('td[data-col]')].map(td => [td.dataset.col, td.textContent.trim()])) : {}; }", T)
    api_first = app.api("/api/uploads?limit=1", who=ADMIN)["rows"][0]
    crumb = page.inner_text(".main .title")
    check("The Uploads page: picture 07's columns in its order (the status icon, Batch ID, Status, File Name, Object, Imported On, Completed On, "
          "Records Processed, Summary), the newest first; the quote file Completed, 12 | 12, Summary \"2 failed · 10 passed\", India time",
          crumb == "Uploads" and heads == HEADS and first.get("batch") == api_first["batch"] and first.get("status") == "Completed"
          and first.get("filename") == "MU bulk quotes.xlsx" and first.get("object") == "Right cost quotes" and first.get("records") == "12 | 12"
          and first.get("summary") == "2 failed · 10 passed" and first.get("imported_on", "")[-2:] in ("AM", "PM"), f"{crumb!r} {heads} {first}")
    # an exact search by the batch ID
    page.fill(f"{T} .rctool input", api_first["batch"])
    page.click(f"{T} .rctool button[aria-label^='Exact search']")
    page.wait_for_function("([t, b]) => { const r = [...document.querySelectorAll(t + ' table.grid tbody tr')]; return r.length === 1 && r[0].textContent.includes(b); }",
                           arg=[T, api_first["batch"]], timeout=30000)
    asked = [dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(u).query)) for u in page.asked if urllib.parse.urlsplit(u).path == "/api/uploads"]
    check("The Uploads page: an exact search by the batch ID finds that batch alone (the server asked with match=exact)",
          any(a.get("match") == "exact" and a.get("q") == api_first["batch"] for a in asked), str(asked[-2:]))


def side_panel(page, app, check, cb):
    batch = app.api("/api/uploads?limit=1", who=ADMIN)["rows"][0]["batch"]
    # line 1 is the example fabric: its should-cost as the server costs it now (an earlier section in the same run may have
    # changed the made-up rates, so not a fixed figure; 177.16 on the fresh made-up master)
    ex = app.api("/api/meta", who=ADMIN)["example"]
    ex_cost = f"{app.api('/api/cost', ex, who=ADMIN)['total_per_m']:.2f}"
    page.locator(f"{T} table.grid tbody tr").first.locator("td[data-col=filename]").click()
    page.wait_for_selector(".upl-side .upl-table tbody tr")
    head = page.inner_text(".upl-side h2")
    count = page.inner_text(".upl-side .upl-count").replace("\n", " ")
    cols = page.locator(".upl-side .upl-table thead th").all_inner_texts()
    lines = {r[0]: r for r in page.evaluate("() => [...document.querySelectorAll('.upl-side .upl-table tbody tr')].map(tr => [...tr.cells].map(td => td.textContent.trim()))")}
    state_ = page.inner_text(".upl-side .upl-state") if page.locator(".upl-side .upl-state").count() else ""
    more = page.inner_text(".upl-side .upl-more") if page.locator(".upl-side .upl-more").count() else ""
    dl_btn = page.locator(".upl-side .upl-foot .upl-fdl:has-text('Download the failed rows')").count()
    page.click(".upl-side .upl-more")
    page.wait_for_function("() => document.querySelectorAll('.upl-side .upl-table tbody tr').length === 10")
    page.click(".upl-side .upl-more")
    page.wait_for_function("() => document.querySelectorAll('.upl-side .upl-table tbody tr').length === 12")
    after = page.evaluate("() => [...document.querySelectorAll('.upl-side .upl-table tbody tr')].map(tr => tr.cells[0].textContent.trim())")
    pop = getattr(page, "popup_lines", {})
    panel = {r[1] or "(no code)": r[0] for r in lines.values()} | {r[1]: r[0] for r in [lines.get(n_) for n_ in ("2", "5")] if r}
    check("The same line number for a failed row in Bulk upload's pop-up and in the batch's side panel on Uploads (its place in the file, 1..N)",
          pop and all(panel.get("" if f == "(no code)" else f, panel.get(f)) == ln for f, ln in pop.items()), f"{pop} {panel}")
    check("A batch's side panel (picture 07, GP's answer 48): \"<Batch ID> · line by line\", the count over a bar, one row per line (Line, "
          "Fabric, Should-cost Rs/m, Status), a page of 5 and the next 5 when asked: Costed at the example's should-cost (Rs 177.16 on the fresh made-up master); "
          "after Import, Imported: 10 added, the failed lines \"Not imported: why\" (\"Not imported: no fabric code\") and Download the failed rows",
          head == f"{batch} · line by line" and "12 of 12 lines" in count and "10 costed" in count and "1 not costed" in count and "1 left out" in count
          and cols == ["Line", "Fabric", "Should-cost Rs/m", "Status"] and len(lines) == 5 and more == "Show the next 5"
          and after == [str(k) for k in range(1, 13)] and lines["1"][2] == ex_cost and lines["1"][3] == "Costed"
          and lines["2"][3].startswith("Not imported: ") and lines["5"][3] == "Not imported: no fabric code" and lines["5"][1] == ""
          and page.locator(".upl-side .upl-bar").count() == 1 and state_.startswith("Imported: 10 added") and dl_btn == 1,
          f"{head!r} {count!r} {cols} {lines.get('2')} {lines.get('5')} {state_!r} {more!r} {after} {ex_cost} {dl_btn}")
    page.keyboard.press("Escape")
    # a batch waiting for Import: Import N rows, "Nothing is kept until you import.", Discard
    b = start(app, cb, quote_file(2, "MUBW"), "MU waiting.xlsx", ADMIN)
    ready(app, b["batch"], ADMIN)
    go(page, app, "all-uploads/" + b["batch"])
    page.wait_for_selector(".upl-side .upl-import")
    foot = page.inner_text(".upl-side .upl-foot")
    on_row = page.locator(f"{T} tr.upl-open").count()
    page.click(".upl-side .upl-discard")
    page.click("[data-confirm] .dialog button.fill")
    page.wait_for_selector(".upl-side .upl-state:has-text('Discarded')")
    gone = app.api(f"/api/uploads/{b['batch']}?limit=1", who=ADMIN)["status"]
    check("A batch at Ready to import (its address opens its side panel): Import 2 rows, \"Nothing is kept until you import.\" and Discard; "
          "Discard leaves it Discarded, nothing kept", "Import 2 rows" in foot and "Nothing is kept until you import." in foot and "Discard" in foot
          and on_row == 1 and gone == "discarded", f"{foot!r} {on_row} {gone}")
    page.keyboard.press("Escape")


def none_passed(page, app, check, data):
    """A file whose rows all fail (12 lines without PPI): "No row passed the check", no Import; the first 10 failed rows listed
    and "and 2 more on Uploads", which opens the batch's side panel on the Uploads page."""
    import os
    import uploads_checks
    path = os.path.join(data, "MU none passed.xlsx")
    with open(path, "wb") as f:
        f.write(uploads_checks._book([dict(r, PPI=None) for r in uploads_checks.quote_rows(12, "MUNP", 0, 0, MILL)]))
    go(page, app, "rightcost?new=bulk")
    page.wait_for_selector(".popup .bulk-zone")
    page.set_input_files(".popup .bulk input[type=file]", path)
    page.wait_for_selector(".popup .bulk-read:has-text('lines')")
    page.click(".popup .bulk-check")
    page.wait_for_selector(".popup .bulk-none", timeout=180000)
    none = page.inner_text(".popup .bulk-none")
    rows = page.locator(".popup .bulk-ftable tbody tr").count()
    more = page.inner_text(".popup .bulk-more")
    imp = page.locator(".popup .bulk-import").count()
    dl = page.locator(".popup .bulk-fdl").count()
    page.click(".popup .bulk-more")
    page.wait_for_selector(".upl-side .upl-table tbody tr")
    head = page.inner_text(".upl-side h2")
    batch = app.api("/api/uploads?limit=1", who=ADMIN)["rows"][0]
    check("Bulk upload: a file whose rows all fail says \"No row passed the check\" with no Import button; the first 10 failed rows listed and "
          "\"and 2 more on Uploads\", which opens that batch on the Uploads page; its failed rows download",
          none == "No row passed the check" and imp == 0 and rows == 10 and more == "and 2 more on Uploads" and dl == 1
          and batch["filename"] == "MU none passed.xlsx" and head == f"{batch['batch']} · line by line" and "#all-uploads/" in page.url,
          f"{none!r} {imp} {rows} {more!r} {dl} {head!r} {page.url}")
    page.keyboard.press("Escape")


def paging(page, app, check, cb):
    for k in range(PAGE * 2 + 1 - app.api("/api/uploads?limit=1", who=ADMIN)["total"]):
        ready(app, start(app, cb, quote_file(1, f"MUP{k}"), f"MU page {k}.xlsx", ADMIN)["batch"], ADMIN)
    total = app.api("/api/uploads?limit=1", who=ADMIN)["total"]
    page.goto(f"{app.base}/?at={time.time()}#dashboard")
    page.evaluate("() => localStorage.removeItem('rp-table:all-uploads:v1')")
    page.asked.clear()
    go(page, app, "all-uploads")
    drawn(page)
    page.wait_for_timeout(1500)
    first = page.locator(f"{T} table.grid tbody tr").count()
    n_first = len([u for u in page.asked if urllib.parse.urlsplit(u).path == "/api/uploads"])
    count1 = page.inner_text(f"{T} .rctool .count")
    page.click(f"{T} .rpt-more button")
    page.wait_for_function(f"n => document.querySelectorAll(\"{T} table.grid tbody tr\").length > n", arg=first)
    second = page.locator(f"{T} table.grid tbody tr").count()
    offsets = [dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(u).query)).get("offset") for u in page.asked if urllib.parse.urlsplit(u).path == "/api/uploads"]
    check(f"The Uploads page with a page of {PAGE}: the first {PAGE} asked once, \"Showing {PAGE} of {total} records\", the next {PAGE} only when asked",
          first == PAGE and n_first == 1 and count1 == f"Showing {PAGE} of {total} records" and second >= 2 * PAGE and offsets[:2] == ["0", str(PAGE)],
          f"{first} {n_first} {count1!r} {second} {offsets}")


def buyer(page, app, check, cb):
    mine = start(app, cb, quote_file(2, "MUBB"), "MU bea.xlsx", BUYER)
    ready(app, mine["batch"], BUYER)
    go(page, app, "all-uploads")
    drawn(page)
    page.wait_for_timeout(500)
    ids = page.evaluate("t => [...document.querySelectorAll(t + ' table.grid tbody td[data-col=batch]')].map(td => td.textContent.trim())", T)
    every = app.api("/api/uploads?limit=1", who=ADMIN)["total"]
    check("A Buyer sees only their own uploads on the Uploads page (an admin sees everyone's)", ids == [mine["batch"]] and every > 1
          and not page.errors, f"{ids} admin sees {every} {page.errors[:3]}")
    page.context.close()


def phone(page, app, check, cb):
    go(page, app, "rightcost?new=bulk")
    page.wait_for_selector(".popup .bulk-zone")
    page.click(".popup .bulk-tick:has-text('Freight included') input")
    wide_b = page.evaluate(cb.SIDEWAYS, ".popup .pgbox")
    small_b = page.evaluate("""() => [...document.querySelectorAll('.popup .bulk button, .popup .bulk input, .popup .bulk .bulk-tick')].filter(e => e.offsetParent && !['checkbox', 'file'].includes(e.type))
        .filter(e => e.getBoundingClientRect().height < 44).map(e => e.textContent || e.getAttribute('aria-label'))""")
    go(page, app, "all-uploads")
    drawn(page)
    wide_p = page.evaluate(cb.SIDEWAYS, ".main")
    page.locator(f"{T} .crows .crow .ctext, {T} .cards .card").first.click()
    page.wait_for_selector(".upl-side .upl-table tbody tr")
    try:          # once it has slid in
        page.wait_for_function("() => { const r = document.querySelector('.upl-side').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 0.5 && r.bottom <= innerHeight + 0.5; }", timeout=5000)
        inside = True
    except Exception:  # noqa: BLE001 - reported by the check
        inside = False
    small_p = page.evaluate("""() => [...document.querySelectorAll('.upl-side button')].filter(e => e.offsetParent).filter(e => e.getBoundingClientRect().height < 44)
        .map(e => e.textContent || e.getAttribute('aria-label'))""")
    check("An iPhone 13: Bulk upload and the Uploads page nothing sideways, a batch's side panel inside the screen, every control at least 44 px tall",
          wide_b[0] <= 1 and wide_p[0] <= 1 and inside and not small_b and not small_p and not page.errors,
          f"{wide_b} {wide_p} {inside} small {small_b[:4]} {small_p[:4]} {page.errors[:3]}")
    page.context.close()
