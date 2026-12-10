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
