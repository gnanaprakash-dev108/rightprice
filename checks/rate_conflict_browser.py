"""check_browser.py's section "rates" (improvement round, 10 Dec 2026; the one sheet since 11 Dec 2026), called from
checks/rates_browser.py with one line: someone saves the rates while a person has figures typed on Mill rate card's Standard
sheet. The person's Save is refused (409) with the plain message, shown on the page, and every figure they typed stays in its
box; nothing of theirs is saved. Since one Save is one version (Dec 11 D), two tables typed are refused together: neither is
saved. On the made-up rate master; the other person's save holds the figures as they were, so the rates are left as found;
the typed figures are undone before the page is left."""

MOVED = "Someone saved the rates since you opened this page"


def run(page, api, at, check):
    at(page, "ratecard")
    first_box = lambda s: page.locator(f".pg .rs-table[data-table='{s}'] :is(tbody tr, .ag-row)").first.locator("input.rs-in").first
    held0 = {s: api(f"/api/table/{s}") for s in ("Dobby_Charges", "Weaving_Rates")}
    d_was, w_was = first_box("Dobby_Charges").input_value(), first_box("Weaving_Rates").input_value()
    d_new, w_new = f"{float(d_was.replace(',', '')) + 2.5:g}", f"{float(w_was.replace(',', '')) + 0.01:g}"
    first_box("Dobby_Charges").fill(d_new)
    first_box("Weaving_Rates").fill(w_new)
    # someone else saves the rates meanwhile (another table, its figures as they were: a new version, nothing moved)
    other = api("/api/table/Weft_Options")
    api("/api/table/Weft_Options", {"columns": other["columns"], "rows": other["rows"], "base_version": other["rate_version"]}, method="PUT")
    page.fill(".pg .rs-source", "Made-up rate letter") if page.locator(".pg .rs-source").is_visible() else None
    page.click(".pg [data-act=save]")
    if page.locator(".pg .rs-msg .notice").count() and not page.locator(".pg .rs-msg .notice.err[data-stale='rates']").count():
        page.fill(".pg .rs-source", "Made-up rate letter")          # the source line asked first
        page.click(".pg [data-act=save]")
    page.wait_for_selector(".pg .rs-msg .notice.err[data-stale='rates']")
    # the browser logs the refused request itself (409); that one is expected, any other error is not
    page.errors[:] = [e for e in page.errors if "status of 409" not in e]
    words = page.locator(".pg .rs-msg .notice.err").inner_text()
    still = (first_box("Dobby_Charges").input_value(), first_box("Weaving_Rates").input_value())
    held = {s: api(f"/api/table/{s}")["rows"] for s in held0}
    check("Two saves at once (10 Dec 2026, the one sheet since 11 Dec): a Save on Mill rate card's Standard sheet after someone else's "
          "save shows the plain refusal, keeps every figure typed on the screen (two tables), and saves neither",
          MOVED in words and "Reload" in words and still == (d_new, w_new) and all(held[s] == held0[s]["rows"] for s in held0) and not page.errors,
          f"{words!r} {still} {(d_new, w_new)} {[held[s] == held0[s]['rows'] for s in held0]} {page.errors[:3]}")
    page.click(".pg [data-act=undo]")
