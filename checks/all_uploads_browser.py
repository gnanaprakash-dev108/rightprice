"""IA v3 part H's screens (FE-BulkUpload, FE-Uploads; GP, 9 Dec 2026, pictures 06 and 07), with dec11 parts H and I (GP,
12 Dec 2026, pictures 10 to 14: Right cost per person, bulk upload adding only complete lines at once), called from
check_browser.py's section "uploads" with one line. An app of its own with users and roles on (an admin, a Buyer and a
Viewer), on made-up files only:
- New cost > Bulk upload: Freight included, GST included and Priced a kilo start unticked; Mill and Plant show when Freight
  included is ticked (and GST's % box when GST included is), and stay hidden for a file whose rows name their mill;
- I5 (picture 10): a made-up quote file dropped is read (its layout and lines), Check the file costs it in the background
  and, when the check ends, the lines that pass are added at once (no Import): "<batch> · Done · 12 lines · 2 not added ·
  10 added to Right cost", the lines not added with their reason ("PPI missing", "Fabric code missing"), "Download the
  failed rows" (the file's layout with a Reason column in the plain words), Open Right cost (the 10 there at once) and See
  on Uploads; the pop-up closed while the check runs: the batch finishes and its result is on Uploads;
- a file whose rows all fail: "12 lines · 12 not added", nothing added, the first 10 lines not added and "and 2 more on
  Uploads", which opens the batch on the Uploads page;
- I6: the Uploads page (#all-uploads): picture 07's columns in its order, the newest first, the batch "Partly added", its
  Records Processed and Summary ("2 failed · 10 passed"), the Status filter's new words, an exact search by the batch ID,
  and the next page only when asked (a page of PAGE rows);
- a batch's side panel: "<Batch ID> · line by line", "12 of 12 lines · 10 added · 2 not added", one row per line (Line,
  Fabric, Should-cost Rs/m, Status) with "Added" and "Not added: <reason>";
- I8: a batch left Ready to import from before keeps Import N rows, "Nothing is kept until you import." and Discard, which
  leaves it Discarded;
- H11: an admin sees the "Uploaded by" column (the owner's name) and filters by a person (the server's filter, with its
  counts); a Buyer sees only their own uploads, and neither the column nor the filter;
- H11, H12, H13 on Right cost: the Buyer sees only their own lines; a Viewer with none sees "No lines of yours yet" and no
  upload button; the admin sees everyone's lines, the "Uploaded by" column and its filter (Mine, each person, Nobody's)
  (the column and the filter are FE-Shell's CONFIG, web/shell-base.js);
- an iPhone 13: the page and the side panel inside the screen, the controls at least 44 px tall;
- no error in the browser's console. `cb` is check_browser itself."""
import time
import urllib.parse
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

ADMIN, BUYER, VIEWER = "gp@example.com", "bea.bulk@example.com", "vic.view@example.com"
BUYER2 = "bea.other@example.com"          # a second Buyer of the same name, "Bea Bulk": the Uploaded by filter keeps them apart
CE_LINES = 40                             # the file closed early: lines enough that its check is still running when closed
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
        for email, role, name in ((BUYER, "Buyer", "Bea Bulk"), (BUYER2, "Buyer", "Bea Bulk"), (VIEWER, "Viewer", "Vic View")):
            try:
                app.api("/api/users/add", {"email": email, "role": role, "name": name}, who=ADMIN)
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
            closed_early(page, app, check, data)
            uploads_page(page, app, check)
            side_panel(page, app, check, cb)
            none_passed(page, app, check, data)
            paging(page, app, check, cb)
            check("Bulk upload and the Uploads page: no error in the browser's console", not page.errors, str(page.errors[:3]))
            page.context.close()
            buyer(person(BUYER), app, check, cb)
            owners_uploads(person(ADMIN), app, check)
            right_cost_people(person, app, check, cb)
            phone(person(ADMIN, "dark", "iPhone 13"), app, check, cb, data)
            browser.close()
    finally:
        app.stop()


def go(page, app, address):
    page.goto(f"{app.base}/?at={time.time()}#{address}")
    page.wait_for_function("() => typeof RPA !== 'undefined' && !!RPA.me")


def drawn(page):
    page.wait_for_function("""t => { const e = document.querySelector(t); if (!e || e.querySelector('.skel')) return false;
        if (e.querySelector('.rpt-more button[disabled]')) return false;
        return !!e.querySelector(':is(table, .rpag).grid :is(tbody tr, .ag-row), .cards .card, .crows .crow, .empty'); }""", arg=T, timeout=60000)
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
    # dec11 I5 (picture 10): no Import; when the check ends the lines that pass are added at once
    page.wait_for_selector(".popup .bulk-done", timeout=180000)
    batch_txt = page.inner_text(".popup .bulk-bline")
    heads = page.locator(".popup .bulk-ftable :is(thead th, .ag-header-cell)").all_inner_texts()
    failed = page.evaluate("() => [...document.querySelectorAll('.popup .bulk-ftable :is(tbody tr, .ag-row)')].map(tr => [...tr.cells].map(td => td.textContent.trim()))")
    acts = [x.strip() for x in page.locator(".popup .bulk-done .bulk-acts > button, .popup .bulk-done .bulk-acts > a").all_inner_texts()]
    imp = page.locator(".popup .bulk-import").count()
    with page.expect_download() as got:
        page.click(".popup .bulk-fdl")
    xlsx = got.value.path()
    import pandas as pd
    sheet = pd.read_excel(xlsx)
    sent = list(pd.read_excel(path).columns)
    check("Bulk upload, I5 (picture 10): under the result line the lines not added, each with its line as the file has it, its fabric code and "
          "its reason in plain words and what it was understood as (Line, Fabric, Not added because, Understood as: GP's Q14, 15 Dec 2026); "
          "\"Download the failed rows\" gives an Excel in the file's own template with an Understood as and a Reason column (the same words), "
          "the failed rows only",
          heads == ["Line", "Fabric", "Not added because", "Understood as"] and [f[:3] for f in failed] == [["2", "MUBU002", "PPI missing"], ["5", "(no code)", "Fabric code missing"]]
          and all(f[3].startswith("Warp ") and " in · " in f[3] for f in failed)
          and got.value.suggested_filename.endswith("failed rows.xlsx") and list(sheet.columns) == sent + ["Understood as", "Reason"] and len(sheet) == 2
          and sheet["Fabric code"].iloc[0] == "MUBU002" and sheet["Reason"].iloc[0] == "PPI missing" and sheet["Reason"].iloc[1] == "Fabric code missing",
          f"{heads} {failed} {list(sheet.columns)[-2:]} {len(sheet)} {list(sheet.get('Reason', []))}")
    kept = sorted({str((r.get("mill") or {}).get("Fab Code") or "") for r in app.api("/api/list", {}, who=ADMIN)["rows"]} & {f"MUBU{k:03d}" for k in range(1, 13)})
    batches = [r for r in app.api("/api/uploads?limit=50", who=ADMIN)["rows"] if r["filename"] == "MU bulk quotes.xlsx"]
    paths = [urllib.parse.urlsplit(u).path for u in page.asked]
    check("Bulk upload, I5 (picture 10): the made-up file read when dropped (the RightPrice template, 12 lines; its rows name their mill, so Mill "
          "stays hidden); Check the file (clicked twice: one batch) says each line is costed in the background (see Uploads), the ring asked; "
          "when the check ends \"<batch> · Done · 12 lines · 2 not added · 10 added to Right cost\", the 10 lines that pass added at once (not "
          "MUBU002, not the line without a code), no Import; Open Right cost and See on Uploads",
          read.startswith("The RightPrice template · 12 lines") and mill_hidden and "background" in said and len(batches) == 1
          and batch_txt == f"{batches[0]['batch']} · Done · 12 lines · 2 not added · 10 added to Right cost"
          and len(kept) == 10 and "MUBU005" not in kept and "MUBU002" not in kept and imp == 0 and acts == ["Open Right cost", "See on Uploads"]
          and "/api/uploads/quotes/read" in paths and "/api/uploads/working" in paths,
          f"{read!r} {mill_hidden} {said!r} {batch_txt!r} {len(batches)} batches {kept} {imp} {acts}")
    page.popup_lines = {r[1]: r[0] for r in failed}
    # Open Right cost: the pop-up closes on Right cost, the 10 lines in its list at once
    page.click(".popup .bulk-done .bulk-rc")
    page.wait_for_function("() => !document.querySelector('.scrim[data-popup]')", timeout=30000)
    page.wait_for_function("() => typeof state !== 'undefined' && state.rows && state.rows.filter(r => /^MUBU/.test(r.code)).length === 10", timeout=120000)
    check("Bulk upload, I5: Open Right cost closes the pop-up on Right cost, the 10 lines added there", page.url.split("#")[1].startswith("rightcost"), page.url)


def closed_early(page, app, check, data):
    """I5: the pop-up may be closed while the check runs; the batch goes on and its result is on Uploads."""
    import os
    path = os.path.join(data, "MU closed early.xlsx")
    with open(path, "wb") as f:
        f.write(quote_file(CE_LINES, "MUCE", no_ppi=3))          # big enough that the check still runs when the pop-up is closed
    go(page, app, "rightcost?new=bulk")
    page.wait_for_selector(".popup .bulk-zone")
    page.set_input_files(".popup .bulk input[type=file]", path)
    page.wait_for_selector(".popup .bulk-read:has-text('lines')")
    page.click(".popup .bulk-check")
    page.wait_for_selector(".popup .bulk-batch")
    done_at_close = page.locator(".popup .bulk-done").count()
    page.keyboard.press("Escape")
    page.wait_for_function("() => !document.querySelector('.scrim[data-popup]')", timeout=30000)
    b = next(r for r in app.api("/api/uploads?limit=50", who=ADMIN)["rows"] if r["filename"] == "MU closed early.xlsx")
    at_close = app.api(f"/api/uploads/{b['batch']}?limit=1", who=ADMIN).get("status")          # still being checked once closed
    ready(app, b["batch"], ADMIN)
    go(page, app, "all-uploads/" + b["batch"])
    page.wait_for_selector(".upl-side .upl-table :is(tbody tr, .ag-row)")
    count = page.inner_text(".upl-side .upl-count").replace("\n", " ")
    kept = sorted(str((r.get("mill") or {}).get("Fab Code") or "") for r in app.api("/api/list", {}, who=ADMIN)["rows"] if str((r.get("mill") or {}).get("Fab Code") or "").startswith("MUCE"))
    want = [f"MUCE{k:03d}" for k in range(1, CE_LINES + 1) if k != 3]
    check(f"Bulk upload, I5: the pop-up closed while the check runs (the batch still Queued or In Progress then), the batch finishes all the "
          f"same: its {CE_LINES - 1} complete lines added, its result on Uploads (\"{CE_LINES} of {CE_LINES} lines · {CE_LINES - 1} added · 1 not added\")",
          done_at_close == 0 and at_close in ("queued", "working") and f"{CE_LINES} of {CE_LINES} lines" in count and f"{CE_LINES - 1} added" in count
          and "1 not added" in count and kept == want, f"{done_at_close} {at_close!r} {count!r} {len(kept)}")
    page.keyboard.press("Escape")


def uploads_page(page, app, check):
    go(page, app, "all-uploads")
    drawn(page)
    heads = page.evaluate("t => [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(thead th, .ag-header-cell)')].filter(x => x.dataset.col).map(x => x.textContent.replace(/[▲▼▾]/g, '').trim())", T)
    first = page.evaluate("t => { const tr = document.querySelector(t + ' :is(table, .rpag).grid :is(tbody tr, .ag-row)'); return tr ? Object.fromEntries([...tr.querySelectorAll('td[data-col]')].map(td => [td.dataset.col, td.textContent.trim()])) : {}; }", T)
    api_first = app.api("/api/uploads?limit=1", who=ADMIN)["rows"][0]
    crumb = page.inner_text(".main .title")
    check("The Uploads page: picture 07's columns in its order (the status icon, Batch ID, Status, File Name, Object, Imported On, Completed On, "
          "Records Processed, Summary), the newest first; I6: the quote file with a line not added reads \"Partly added\", "
          f"{CE_LINES} | {CE_LINES}, Summary \"1 failed · {CE_LINES - 1} passed\", India time",
          crumb == "Uploads" and heads == HEADS and first.get("batch") == api_first["batch"] and first.get("status") == "Partly added"
          and first.get("filename") == "MU closed early.xlsx" and first.get("object") == "Right cost quotes" and first.get("records") == f"{CE_LINES} | {CE_LINES}"
          and first.get("summary") == f"1 failed · {CE_LINES - 1} passed" and first.get("imported_on", "")[-2:] in ("AM", "PM"), f"{crumb!r} {heads} {first}")
    # I6: the Status filter offers the new words; Partly added keeps the two quote files with a line not added
    page.click(f"{T} .rctool button[aria-label='Filters']")
    page.wait_for_selector("#drawer:not([hidden]) .attr[data-attr='status']")
    page.click("#drawer .attr[data-attr='status'] > button")
    words = [x.strip() for x in page.locator("#drawer .attr[data-attr=status] label").all_inner_texts()]
    page.check("#drawer .attr[data-attr='status'] input[value='Partly added']")
    page.click("#drawer .ft button:has-text('Apply')")
    page.wait_for_function("t => { const r = [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(tbody, .ag-row) td[data-col=status]')]; return r.length && r.every(td => td.textContent.trim() === 'Partly added'); }", arg=T, timeout=30000)
    # the server's own words, row by row (other sections may have left files of their own on a shared run)
    want_partly = sorted(r["filename"] for r in app.api("/api/uploads?limit=200", who=ADMIN)["rows"] if r.get("status_words") == "Partly added")
    partly = sorted(page.evaluate("t => [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(tbody, .ag-row) td[data-col=filename]')].map(td => td.textContent.trim())", T))
    asked_s = [dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(u).query)).get("status") for u in page.asked if urllib.parse.urlsplit(u).path == "/api/uploads"]
    check("The Uploads page, I6: the Status filter offers Added, Partly added and Not added; Partly added asks the server and keeps the files "
          "with lines not added (the two quote files among them), as the server words each row", all(w in words for w in ("Added", "Partly added", "Not added")) and "Partly added" in asked_s
          and partly == want_partly and {"MU bulk quotes.xlsx", "MU closed early.xlsx"} <= set(partly), f"{words} {asked_s[-2:]} {partly}")
    page.evaluate("() => localStorage.removeItem('rp-table:all-uploads:v1')")
    go(page, app, "all-uploads")
    drawn(page)
    # an exact search by the batch ID
    page.fill(f"{T} .rctool input", api_first["batch"])
    page.click(f"{T} .rctool button[aria-label^='Exact search']")
    page.wait_for_function("([t, b]) => { const r = [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(tbody tr, .ag-row)')]; return r.length === 1 && r[0].textContent.includes(b); }",
                           arg=[T, api_first["batch"]], timeout=30000)
    asked = [dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(u).query)) for u in page.asked if urllib.parse.urlsplit(u).path == "/api/uploads"]
    check("The Uploads page: an exact search by the batch ID finds that batch alone (the server asked with match=exact)",
          any(a.get("match") == "exact" and a.get("q") == api_first["batch"] for a in asked), str(asked[-2:]))


def legacy_ready(app, cb, data, name, who):
    """I8: a batch as the job left it before part I (GP, 12 Dec 2026): Ready to import with its file held. The app's own job adds
    the lines that pass when its check ends (it runs in the app, out of this check's reach), so the batch is set back to Ready
    to import in the run's database afterwards, as checks/uploads_checks.py legacy_ready does in the server's checks: only the
    page's words and buttons for such a batch are checked here (Import itself: checks/uploads_checks.py)."""
    import datetime as dt
    import json
    import psycopg
    b = start(app, cb, data, name, who)
    ready(app, b["batch"], who)
    i = int(b["batch"].split("-")[-1])
    held = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=30)).isoformat(timespec="seconds")
    with psycopg.connect(cb.DB["url"], autocommit=True) as c:
        summ = json.loads(c.execute("SELECT summary FROM upload_log WHERE id = %s", (i,)).fetchone()[0] or "{}")
        n = c.execute("SELECT count(*) FROM upload_log_line WHERE log_id = %s AND status = 'costed'", (i,)).fetchone()[0]
        summ = {k: v for k, v in summ.items() if k not in ("added_at_once", "added", "upload_id")}
        c.execute("UPDATE upload_log SET status = 'ready', held_until = %s, file = %s, summary = %s WHERE id = %s",
                  (held, data, json.dumps(dict(summ, importable=n)), i))
    return b


def side_panel(page, app, check, cb):
    batch = next(r["batch"] for r in app.api("/api/uploads?limit=50", who=ADMIN)["rows"] if r["filename"] == "MU bulk quotes.xlsx")
    # line 1 is the example fabric: its should-cost as the server costs it now (an earlier section in the same run may have
    # changed the made-up rates, so not a fixed figure; 198.48 on the fresh made-up master)
    ex = app.api("/api/meta", who=ADMIN)["example"]
    ex_cost = f"{app.api('/api/cost', ex, who=ADMIN)['total_per_m']:.2f}"
    go(page, app, "all-uploads/" + batch)          # its address opens its side panel (the list may still hold the exact search before)
    page.wait_for_selector(".upl-side .upl-table :is(tbody tr, .ag-row)")
    head = page.inner_text(".upl-side h2")
    count = page.inner_text(".upl-side .upl-count").replace("\n", " ")
    cols = page.locator(".upl-side .upl-table :is(thead th, .ag-header-cell)").all_inner_texts()
    lines = {r[0]: r for r in page.evaluate("() => [...document.querySelectorAll('.upl-side .upl-table :is(tbody tr, .ag-row)')].map(tr => [...tr.cells].map(td => td.textContent.trim()))")}
    state_ = page.locator(".upl-side .upl-state").count()
    more = page.inner_text(".upl-side .upl-more") if page.locator(".upl-side .upl-more").count() else ""
    dl_btn = page.locator(".upl-side .upl-foot .upl-fdl:has-text('Download the failed rows')").count()
    no_import = page.locator(".upl-side .upl-import, .upl-side .upl-discard").count()
    page.click(".upl-side .upl-more")
    page.wait_for_function("() => document.querySelectorAll('.upl-side .upl-table :is(tbody tr, .ag-row)').length === 10")
    page.click(".upl-side .upl-more")
    page.wait_for_function("() => document.querySelectorAll('.upl-side .upl-table :is(tbody tr, .ag-row)').length === 12")
    after = page.evaluate("() => [...document.querySelectorAll('.upl-side .upl-table :is(tbody tr, .ag-row)')].map(tr => tr.cells[0].textContent.trim())")
    pop = getattr(page, "popup_lines", {})
    panel = {r[1] or "(no code)": r[0] for r in lines.values()} | {r[1]: r[0] for r in [lines.get(n_) for n_ in ("2", "5")] if r}
    check("The same line number for a failed row in Bulk upload's pop-up and in the batch's side panel on Uploads (its place in the file, 1..N)",
          pop and all(panel.get("" if f == "(no code)" else f, panel.get(f)) == ln for f, ln in pop.items()), f"{pop} {panel}")
    check("A batch's side panel (picture 11, GP's answer 48): \"<Batch ID> · line by line\", I6's count \"12 of 12 lines · 10 added · 2 not "
          "added\" over a bar, one row per line (Line, Fabric, Should-cost Rs/m, Status, Understood as: GP's Q14), a page of 5 and the next 5 when asked: \"Added\" at the "
          "example's should-cost (Rs 198.48 on the fresh made-up master), \"Not added: PPI missing\", \"Not added: Fabric code missing\"; no "
          "Import or Discard, no other state line; Download the failed rows",
          head == f"{batch} · line by line" and "12 of 12 lines" in count and "10 added" in count and "2 not added" in count and "costed" not in count
          and cols == ["Line", "Fabric", "Should-cost Rs/m", "Status", "Understood as"] and lines["1"][4].startswith("Warp ") and len(lines) == 5 and more == "Show the next 5"
          and after == [str(k) for k in range(1, 13)] and lines["1"][2] == ex_cost and lines["1"][3] == "Added"
          and lines["2"][3] == "Not added: PPI missing" and lines["5"][3] == "Not added: Fabric code missing" and lines["5"][1] == ""
          and page.locator(".upl-side .upl-bar").count() == 1 and state_ == 0 and no_import == 0 and dl_btn == 1,
          f"{head!r} {count!r} {cols} {lines.get('1')} {lines.get('2')} {lines.get('5')} {state_} {no_import} {more!r} {after} {ex_cost} {dl_btn}")
    page.keyboard.press("Escape")
    # I8: a batch left Ready to import from before part I: Import N rows, "Nothing is kept until you import.", Discard
    b = legacy_ready(app, cb, quote_file(2, "MUBW"), "MU waiting.xlsx", ADMIN)
    go(page, app, "all-uploads/" + b["batch"])
    page.wait_for_selector(".upl-side .upl-import")
    foot = page.inner_text(".upl-side .upl-foot")
    page.wait_for_selector(f"{T} :is(tr, .ag-row).upl-open")          # dec11 C15: AG Grid draws its rows a moment after the list
    on_row = page.locator(f"{T} :is(tr, .ag-row).upl-open").count()
    status = page.inner_text(f"{T} :is(tr, .ag-row).upl-open td[data-col=status]")
    page.click(".upl-side .upl-discard")
    page.click("[data-confirm] .dialog button.fill")
    page.wait_for_selector(".upl-side .upl-state:has-text('Discarded')")
    gone = app.api(f"/api/uploads/{b['batch']}?limit=1", who=ADMIN)["status"]
    check("I8: a batch left Ready to import from before (its address opens its side panel) keeps Import 2 rows, \"Nothing is kept until you "
          "import.\" and Discard; Discard leaves it Discarded", status == "Ready to import" and "Import 2 rows" in foot
          and "Nothing is kept until you import." in foot and "Discard" in foot and on_row == 1 and gone == "discarded", f"{status!r} {foot!r} {on_row} {gone}")
    page.keyboard.press("Escape")


def none_passed(page, app, check, data):
    """A file whose rows all fail (12 lines without PPI): "12 lines · 12 not added", nothing added (dec11 part I), no Import; the
    first 10 lines not added listed and "and 2 more on Uploads", which opens the batch's side panel on the Uploads page."""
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
    page.wait_for_selector(".popup .bulk-done", timeout=180000)
    none = page.inner_text(".popup .bulk-bline")
    added = [r for r in app.api("/api/list", {}, who=ADMIN)["rows"] if str((r.get("mill") or {}).get("Fab Code") or "").startswith("MUNP")]
    rows = page.locator(".popup .bulk-ftable :is(tbody tr, .ag-row)").count()
    more = page.inner_text(".popup .bulk-more")
    imp = page.locator(".popup .bulk-import").count()
    dl = page.locator(".popup .bulk-fdl").count()
    page.click(".popup .bulk-more")
    page.wait_for_selector(".upl-side .upl-table :is(tbody tr, .ag-row)")
    head = page.inner_text(".upl-side h2")
    batch = app.api("/api/uploads?limit=1", who=ADMIN)["rows"][0]
    check("Bulk upload: a file whose rows all fail says \"12 lines · 12 not added\" and adds nothing (dec11 part I), no Import button; the "
          "first 10 lines not added listed and \"and 2 more on Uploads\", which opens that batch on the Uploads page; its failed rows download",
          "· Done · 12 lines · 12 not added" in none and not added and imp == 0 and rows == 10 and more == "and 2 more on Uploads" and dl == 1
          and batch["filename"] == "MU none passed.xlsx" and head == f"{batch['batch']} · line by line" and "#all-uploads/" in page.url,
          f"{none!r} {len(added)} {imp} {rows} {more!r} {dl} {head!r} {page.url}")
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
    first = page.locator(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").count()
    n_first = len([u for u in page.asked if urllib.parse.urlsplit(u).path == "/api/uploads"])
    count1 = page.inner_text(f"{T} .rctool .count")
    page.click(f"{T} .rpt-more button")
    page.wait_for_function(f"n => document.querySelectorAll(\"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)\").length > n", arg=first)
    second = page.locator(f"{T} :is(table, .rpag).grid :is(tbody tr, .ag-row)").count()
    offsets = [dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(u).query)).get("offset") for u in page.asked if urllib.parse.urlsplit(u).path == "/api/uploads"]
    check(f"The Uploads page with a page of {PAGE}: the first {PAGE} asked once, \"Showing {PAGE} of {total} records\", the next {PAGE} only when asked",
          first == PAGE and n_first == 1 and count1 == f"Showing {PAGE} of {total} records" and second >= 2 * PAGE and offsets[:2] == ["0", str(PAGE)],
          f"{first} {n_first} {count1!r} {second} {offsets}")


def columns_offered(page, scope=""):
    """The columns the Columns panel offers (its rail at the table's right edge), the panel closed again."""
    page.click(f"{scope} .gridwrap > .colside button".strip())
    page.wait_for_selector(".colpanel")
    ids = page.evaluate("() => [...document.querySelectorAll('.colpanel label[data-col]')].map(l => l.dataset.col)")
    page.evaluate("() => document.querySelectorAll('.colpanel').forEach(e => e.remove())")
    return ids


def filter_attrs(page, button):
    """The Filters panel's attributes (data-attr), the panel closed again."""
    page.click(button)
    page.wait_for_selector("#drawer:not([hidden]) .attr")
    ids = page.evaluate("() => [...document.querySelectorAll('#drawer .attr')].map(a => a.dataset.attr)")
    page.keyboard.press("Escape")
    page.evaluate("() => { const d = document.getElementById('drawer'); if (d && !d.hidden && d.localName !== 'wa-drawer') d.hidden = true; }")
    return ids


def buyer(page, app, check, cb):
    mine = start(app, cb, quote_file(2, "MUBB"), "MU bea.xlsx", BUYER)
    ready(app, mine["batch"], BUYER)
    go(page, app, "all-uploads")
    drawn(page)
    page.wait_for_timeout(500)
    ids = page.evaluate("t => [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(tbody, .ag-row) td[data-col=batch]')].map(td => td.textContent.trim())", T)
    every = app.api("/api/uploads?limit=1", who=ADMIN)["total"]
    check("A Buyer sees only their own uploads on the Uploads page (an admin sees everyone's)", ids == [mine["batch"]] and every > 1
          and not page.errors, f"{ids} admin sees {every} {page.errors[:3]}")
    cols = columns_offered(page, T)
    attrs = filter_attrs(page, f"{T} .rctool button[aria-label='Filters']")
    sent = app.api("/api/uploads?limit=5", who=BUYER)
    check("H11 (GP's answer 9a): a Buyer has no \"Uploaded by\" column and no \"Uploaded by\" filter on the Uploads page, and the server sends "
          "them no owner names", "uploaded_by" not in cols and "filename" in cols and "uploaded_by" not in attrs and "status" in attrs
          and sent.get("uploaded_by") is None and not any("owner_name" in r for r in sent["rows"]), f"{cols} {attrs} {sent.get('uploaded_by')}")
    page.context.close()


def owners_uploads(page, app, check):
    """H11 on the Uploads page, for whoever sees everyone (the admin): the "Uploaded by" column (hidden at first, offered in Columns:
    the owner's name) and the server's "Uploaded by" filter (Mine, each person, Nobody's, each with its count)."""
    go(page, app, "all-uploads")
    page.evaluate("() => localStorage.removeItem('rp-table:all-uploads:v1')")
    go(page, app, "all-uploads")
    drawn(page)
    shown0 = page.locator(f"{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col=uploaded_by]").count()
    cols = columns_offered(page, T)
    page.click(f"{T} .gridwrap > .colside button")
    page.check(".colpanel label[data-col='uploaded_by'] input")
    page.wait_for_selector(f"{T} :is(table, .rpag).grid :is(thead th, .ag-header-cell)[data-col=uploaded_by]")
    page.evaluate("() => document.querySelectorAll('.colpanel').forEach(e => e.remove())")
    bea = page.evaluate("t => [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(tbody tr, .ag-row)')].filter(tr => tr.querySelector('td[data-col=filename]').textContent.trim() === 'MU bea.xlsx').map(tr => tr.querySelector('td[data-col=uploaded_by]').textContent.trim())", T)
    if not bea:          # Bea's batch is not on the first page: an exact search finds it
        page.fill(f"{T} .rctool input", "MU bea.xlsx")
        page.click(f"{T} .rctool button[aria-label^='Exact search']")
        page.wait_for_function("t => [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(tbody, .ag-row) td[data-col=filename]')].some(td => td.textContent.trim() === 'MU bea.xlsx')", arg=T)
        bea = page.evaluate("t => [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(tbody tr, .ag-row)')].map(tr => tr.querySelector('td[data-col=uploaded_by]').textContent.trim())", T)
        page.evaluate("() => localStorage.removeItem('rp-table:all-uploads:v1')")
        go(page, app, "all-uploads")
        drawn(page)
    every_ = app.api("/api/uploads?limit=500", who=ADMIN)["rows"]
    mine_n = sum(1 for r in every_ if r.get("owner_email") == ADMIN)
    nobody_n = sum(1 for r in every_ if not r.get("owner_email"))          # the setup's files, brought in with no one signed in
    page.asked.clear()
    page.click(f"{T} .rctool button[aria-label='Filters']")
    page.wait_for_selector("#drawer:not([hidden]) .attr[data-attr='uploaded_by']")
    page.click("#drawer .attr[data-attr='uploaded_by'] > button")
    vals = [x.strip() for x in page.locator("#drawer .attr[data-attr=uploaded_by] label").all_inner_texts()]
    page.check(f"#drawer .attr[data-attr='uploaded_by'] input[value='{BUYER}']")
    page.click("#drawer .ft button:has-text('Apply')")
    page.wait_for_function("t => { const r = [...document.querySelectorAll(t + ' :is(table, .rpag).grid :is(tbody, .ag-row) td[data-col=filename]')]; return r.length === 1 && r[0].textContent.trim() === 'MU bea.xlsx'; }", arg=T, timeout=30000)
    asked = [dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(u).query)).get("uploaded_by") for u in page.asked if urllib.parse.urlsplit(u).path == "/api/uploads"]
    chips = [x.strip() for x in page.locator(f"{T} .chips .chip").all_inner_texts()]
    check("H11 on the Uploads page (GP's answers 9a, D4): an admin has the \"Uploaded by\" column (hidden at first, offered in Columns: the owner's "
          "name, \"Bea Bulk\") and the \"Uploaded by\" filter (Mine first with its count, each person, Nobody's last); Bea Bulk picked asks the "
          "server for her uploads and shows hers alone",
          shown0 == 0 and "uploaded_by" in cols and bea == ["Bea Bulk"] and vals == [f"Mine ({mine_n})", "Bea Bulk (1)", f"Nobody's ({nobody_n})"] and BUYER in asked and any(c.startswith("Uploaded by: Bea Bulk") for c in chips) and not page.errors,
          f"{shown0} {cols} {bea} {vals} {asked[-2:]} {chips} {page.errors[:3]}")
    page.evaluate("() => localStorage.removeItem('rp-table:all-uploads:v1')")
    page.context.close()


def right_cost_people(person, app, check, cb):
    """H11, H12, H13 on Right cost (picture 13, 14): each person their own lines; a Viewer with none sees "No lines of yours yet" and
    no upload button; the admin sees everyone's, with the "Uploaded by" column and filter (FE-Shell's CONFIG, web/shell-base.js)."""
    def rows(page):
        page.wait_for_function("() => typeof state !== 'undefined' && state.loaded && !state.loading", timeout=120000)
        return page.evaluate("() => state.rows.filter(r => r.source === 'Fabric list').map(r => r.code).sort()")
    own = lambda who: sorted(r["code"] for r in app.costs(who=who) if r["source"] == "Fabric list")
    # the Buyer: only her two lines, counted so; no "Uploaded by"
    page = person(BUYER)
    go(page, app, "rightcost")
    bea = rows(page)
    page.wait_for_selector(".rctool .count")
    count = page.inner_text(".rctool .count")
    attrs = page.evaluate("() => CONFIG.modules.costs.filterAttrs.map(a => a.id)")
    cols = columns_offered(page)
    check("H11, H13 on Right cost (picture 13): a Buyer sees only her own lines (MUBB001, MUBB002), \"Showing 2 of 2 records\", and neither the "
          "\"Uploaded by\" column nor its filter", bea == ["MUBB001", "MUBB002"] == own(BUYER) and count == "Showing 2 of 2 records"
          and "uploaded_by_who" not in attrs and "uploaded_by" not in cols and not page.errors, f"{bea} {count!r} {attrs[-3:]} {cols[-6:]} {page.errors[:3]}")
    page.context.close()
    # a Viewer: no line of theirs, and no way to upload
    page = person(VIEWER)
    go(page, app, "rightcost")
    page.wait_for_selector(".main .estate", timeout=60000)
    words = page.inner_text(".main .estate")
    btn = page.locator(".main .estate button").count()
    check("H12: a Viewer (no line of theirs) sees \"No lines of yours yet\" on Right cost, with no upload button",
          "No lines of yours yet" in words and btn == 0 and not own(VIEWER) and not page.errors, f"{words!r} {btn} {page.errors[:3]}")
    page.context.close()
    # the admin: everyone's lines, the "Uploaded by" column (hidden at first) and filter; a second Buyer of the same name has a line
    ready(app, start(app, cb, quote_file(1, "MUBC"), "MU bea other.xlsx", BUYER2)["batch"], BUYER2)
    page = person(ADMIN)
    go(page, app, "rightcost")
    every = rows(page)
    mine_n = sum(1 for r in app.costs(who=ADMIN) if r["source"] == "Fabric list" and (r.get("owner_email") or "") == ADMIN)
    names = {r["code"]: r.get("owner_name") for r in app.costs(who=ADMIN) if r["source"] == "Fabric list"}
    nobody_n = sum(1 for r in app.costs(who=ADMIN) if r["source"] == "Fabric list" and not r.get("owner_email"))          # the setup's rows
    cols = columns_offered(page)
    page.click(".rctool button[aria-label='Filters']")
    page.wait_for_selector("#drawer:not([hidden]) .attr[data-attr='uploaded_by_who']")
    page.click("#drawer .attr[data-attr='uploaded_by_who'] > button")
    vals = [x.strip() for x in page.locator("#drawer .attr[data-attr=uploaded_by_who] label").all_inner_texts()]
    page.check(f"#drawer .attr[data-attr='uploaded_by_who'] input[value='{BUYER}']")          # a person is their e-mail, shown by name
    page.click("#drawer .ft button:has-text('Apply')")
    page.wait_for_function("() => filtered().filter(r => r.source === 'Fabric list').length === 2", timeout=30000)
    picked = page.evaluate("() => filtered().filter(r => r.source === 'Fabric list').map(r => r.code).sort()")
    check("H11, H13 on Right cost (picture 14, D4): the admin sees everyone's lines (hers and the Buyer's), the \"Uploaded by\" column offered in "
          "Columns, and the \"Uploaded by\" filter (Mine with its count first, each person by name, two people both named Bea Bulk kept apart by "
          "e-mail, Nobody's last); the first Bea Bulk picked leaves her two lines",
          every == own(ADMIN) and set(own(BUYER)) < set(every) and names.get("MUBB001") == "Bea Bulk" and "uploaded_by" in cols
          and vals == [f"Mine ({mine_n})", f"Bea Bulk ({BUYER}) (2)", f"Bea Bulk ({BUYER2}) (1)", f"Nobody's ({nobody_n})"]
          and own(BUYER2) == ["MUBC001"] and picked == own(BUYER) and not page.errors,
          f"{len(every)} {names.get('MUBB001')} {cols[-6:]} {vals} {picked} {page.errors[:3]}")
    page.evaluate("() => { localStorage.removeItem('rc-filters'); }")
    page.context.close()


def phone(page, app, check, cb, data):
    import os
    # the controls (a link inside a sentence, as the form's "see Uploads", is text, not a control); the result's own links counted
    small_js = """() => [...document.querySelectorAll('.popup .bulk button, .popup .bulk input, .popup .bulk .bulk-tick, .popup .bulk .bulk-open, .popup .bulk .bulk-more')].filter(e => e.offsetParent && !['checkbox', 'file'].includes(e.type))
        .filter(e => e.getBoundingClientRect().height < 44).map(e => e.textContent || e.getAttribute('aria-label'))"""
    go(page, app, "rightcost?new=bulk")
    page.wait_for_selector(".popup .bulk-zone")
    page.click(".popup .bulk-tick:has-text('Freight included') input")
    wide_b = page.evaluate(cb.SIDEWAYS, ".popup .pgbox")
    small_b = page.evaluate(small_js)
    page.click(".popup .bulk-tick:has-text('Freight included') input")
    # the result (picture 10) on the phone too: a file with a line not added, so the failed table, the hint and the links show
    path = os.path.join(data, "MU phone.xlsx")
    with open(path, "wb") as f:
        f.write(quote_file(3, "MUPH", no_ppi=2))
    page.set_input_files(".popup .bulk input[type=file]", path)
    page.wait_for_selector(".popup .bulk-read:has-text('lines')")
    page.click(".popup .bulk-check")
    page.wait_for_selector(".popup .bulk-done .bulk-rc", timeout=120000)
    wide_r = page.evaluate(cb.SIDEWAYS, ".popup .pgbox")
    small_r = page.evaluate(small_js)
    parts_r = [page.locator(".popup .bulk-done " + q).count() for q in (".bulk-ftable", ".bulk-rc", ".bulk-open")]
    page.keyboard.press("Escape")
    go(page, app, "all-uploads")
    drawn(page)
    wide_p = page.evaluate(cb.SIDEWAYS, ".main")
    page.locator(f"{T} .crows .crow .ctext, {T} .cards .card").first.click()
    page.wait_for_selector(".upl-side .upl-table :is(tbody tr, .ag-row)")
    try:          # once it has slid in
        page.wait_for_function("() => { const r = document.querySelector('.upl-side').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 0.5 && r.bottom <= innerHeight + 0.5; }", timeout=5000)
        inside = True
    except Exception:  # noqa: BLE001 - reported by the check
        inside = False
    small_p = page.evaluate("""() => [...document.querySelectorAll('.upl-side button')].filter(e => e.offsetParent).filter(e => e.getBoundingClientRect().height < 44)
        .map(e => e.textContent || e.getAttribute('aria-label'))""")
    check("An iPhone 13: Bulk upload (its form and its result, picture 10) and the Uploads page nothing sideways, a batch's side panel inside "
          "the screen, every control at least 44 px tall",
          wide_b[0] <= 1 and wide_r[0] <= 1 and wide_p[0] <= 1 and inside and not small_b and not small_r and not small_p
          and parts_r == [1, 1, 1] and not page.errors,
          f"{wide_b} {wide_r} {wide_p} {inside} small {small_b[:4]} {small_r[:4]} {small_p[:4]} {parts_r} {page.errors[:3]}")
    page.context.close()
