"""check_browser.py's section "rates" (improvement round, 10 Dec 2026), called from checks/rates_browser.py with one line:
someone saves the rates while a person has a Rate card chip open in Edit. The person's Save is refused (409) with the plain
message, shown on the page, and every figure they typed stays in its box; nothing of theirs is saved. On the made-up rate
master; the other person's save holds the figures as they were, so the rates are left as found."""

MOVED = "Someone saved the rates since you opened this page"


def run(page, api, at, check):
    at(page, "ratecard/weaving")
    page.click(".pg .rs-chiphead button:has-text('Edit')")
    page.wait_for_selector(".pg .rs-chipbody table.edit")
    box = page.locator(".pg .rs-table[data-sheet='Dobby_Charges'] table.edit tbody tr").first.locator("input[type=number]").first
    was = box.input_value()
    typed = str(round(float(was) + 2.5, 2))
    box.fill(typed)
    # someone else saves the rates meanwhile (another table, its figures as they were: a new version, nothing moved)
    other = api("/api/table/Weft_Options")
    api("/api/table/Weft_Options", {"columns": other["columns"], "rows": other["rows"], "base_version": other["rate_version"]}, method="PUT")
    page.click(".pg .rs-chipbody button:has-text('Save')")
    page.wait_for_selector(".pg .rs-chipbody .notice.err[data-stale='rates']")
    # the browser logs the refused request itself (409); that one is expected, any other error is not
    page.errors[:] = [e for e in page.errors if "status of 409" not in e]
    words = page.locator(".pg .rs-chipbody .notice.err").inner_text()
    still = page.locator(".pg .rs-table[data-sheet='Dobby_Charges'] table.edit tbody tr").first.locator("input[type=number]").first.input_value()
    held = api("/api/table/Dobby_Charges")
    num = next(i for i in range(len(held["columns"]))          # the first column the page shows as numbers (common.js editTable)
               if all(r[i] is None or r[i] == "" or isinstance(r[i], (int, float)) for r in held["rows"]))
    first = held["rows"][0][num]
    check("Two saves at once (10 Dec 2026): a Rate card chip saved after someone else's save shows the plain refusal, keeps every "
          "figure typed on the screen, and saves none of them",
          MOVED in words and "Reload" in words and still == typed and abs(float(first) - float(was)) < 1e-9 and not page.errors,
          f"{words!r} {still} {typed} {first} {was} {page.errors[:3]}")
    page.click(".pg .rs-chipbody button:has-text('Cancel')")
    page.wait_for_selector(".pg .rs-chiphead button:has-text('Edit')")

    # a chip with two tables changed: the first saved, someone saves the rates, the second refused; the page says which was saved
    at(page, "ratecard/weaving")
    wr0 = api("/api/table/Weaving_Rates")
    page.click(".pg .rs-chiphead button:has-text('Edit')")
    page.wait_for_selector(".pg .rs-chipbody table.edit")
    first_box = lambda s: page.locator(f".pg .rs-table[data-sheet='{s}'] table.edit tbody tr").first.locator("input[type=number]").first
    w_was, d_was = first_box("Weaving_Rates").input_value(), first_box("Dobby_Charges").input_value()
    w_new, d_new = str(round(float(w_was) + 0.01, 4)), str(round(float(d_was) + 2.5, 2))
    first_box("Weaving_Rates").fill(w_new)
    first_box("Dobby_Charges").fill(d_new)
    w_label = page.locator(".pg .rs-table[data-sheet='Weaving_Rates'] .rs-th").text_content().strip()          # its words as written (the heading may be shown in capitals)

    def someone_first(route):          # someone saves the rates between the chip's two saves
        if route.request.method == "PUT":
            o = api("/api/table/Weft_Options")
            api("/api/table/Weft_Options", {"columns": o["columns"], "rows": o["rows"], "base_version": o["rate_version"]}, method="PUT")
        route.continue_()
    page.route("**/api/table/Dobby_Charges", someone_first)
    page.click(".pg .rs-chipbody button:has-text('Save')")
    page.wait_for_selector(".pg .rs-chipbody .notice.err[data-stale='rates']")
    page.unroute("**/api/table/Dobby_Charges")
    page.errors[:] = [e for e in page.errors if "status of 409" not in e]
    words = page.locator(".pg .rs-chipbody .notice.err").inner_text()
    still = first_box("Dobby_Charges").input_value()
    held_w, held_d = api("/api/table/Weaving_Rates"), api("/api/table/Dobby_Charges")
    col = lambda t: next(i for i in range(len(t["columns"])) if all(r[i] is None or r[i] == "" or isinstance(r[i], (int, float)) for r in t["rows"]))
    check("Two saves at once (10 Dec 2026): a chip with two tables changed, someone saving between them: the first table saved, the second "
          "refused in plain words, the message saying which was saved, the second table's typed figure kept",
          MOVED in words and f"({w_label} saved)" in words and still == d_new
          and abs(float(held_w["rows"][0][col(held_w)]) - float(w_new)) < 1e-9 and abs(float(held_d["rows"][0][col(held_d)]) - float(d_was)) < 1e-9
          and not page.errors, f"{words!r} {w_label} {still} {held_w['rows'][0]} {held_d['rows'][0]} {page.errors[:3]}")
    page.click(".pg .rs-chipbody button:has-text('Cancel')")
    page.wait_for_selector(".pg .rs-chiphead button:has-text('Edit')")
    api("/api/table/Weaving_Rates", {"columns": wr0["columns"], "rows": wr0["rows"],
                                     "base_version": api("/api/table/Weaving_Rates")["rate_version"]}, method="PUT")      # as it was
