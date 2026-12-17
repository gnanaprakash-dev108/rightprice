"""Admin shares chosen Right cost lines with people, to look at (GP, 17 Dec 2026; rules/line_share.py, web/pages/rightcost-list.js
shareLines, web/pages/rightcost-item.js shareLine), called from check_browser.py's section "share" with one line. An app of its
own with users and roles on: a made-up Buyer owns three made-up lines; the Admin ticks two, ⋮ › Share with… picks a made-up
Viewer and shares. The Viewer's list shows those two, each marked "Shared by", and not the third; their fabric page is read
only (no status and remarks, no steps). On a computer and an iPhone 13. With RIGHTPRICE_CHECK_SHOTS set to a folder, the
pictures for GP are taken there."""
import time
import urllib.parse

import rp_ui  # noqa: E402
from check_inputs_browser import _person, _shot

GP, BUYER, VIEWER, BUYER2 = "gp@example.com", "sy.buyer@example.com", "sy.viewer@example.com", "sy.second@example.com"
MILL = "MU Share Mill"          # made up


def run(data, check, cb):
    import masters
    from playwright.sync_api import sync_playwright
    app = cb.App(data, {"RIGHTPRICE_ADMINS": GP})
    try:
        for email, role, name in ((GP, "Admin", "Gee Admin"), (BUYER, "Buyer", "Sy Buyer"), (VIEWER, "Viewer", "Sy Viewer"), (BUYER2, "Buyer", "Sy Second")):
            try:
                app.api("/api/users/add", {"email": email, "role": role, "name": name}, who=GP)
            except Exception:  # noqa: BLE001 - already added by an earlier run on this data
                pass
        ids = [app.api("/api/list/add", dict(masters.EXAMPLE_ROW, Supplier=MILL, **{"Fabric code": f"MU-SHR-{n}", "Description": f"Made-up shirting {n}"}),
                       who=BUYER)["id"] for n in (1, 2, 3)]
        keys = [f"Fabric list|{i}" for i in ids]
        for _ in range(240):
            mine = [r for r in app.costs(who=BUYER) if r["source"] == "Fabric list" and r.get("id") in ids]
            if len(mine) == 3 and all(r.get("band") != "Working it out" and r.get("should") is not None for r in mine):
                break
            time.sleep(1)
        with sync_playwright() as p:
            browser = rp_ui.launch(p)
            page = _person(browser, cb, GP)
            admin(page, app, check, keys, "desktop")
            page.context.close()
            page = _person(browser, cb, VIEWER)
            viewer(page, app, check, keys, "desktop")
            page.context.close()
            buyer(browser, cb, app, check, keys)
            app.api("/api/lines/unshare", {"keys": keys, "emails": [VIEWER]}, who=GP)          # shared again on the phone
            page = _person(browser, cb, GP, "iPhone 13", p)
            admin(page, app, check, keys, "phone")
            page.context.close()
            page = _person(browser, cb, VIEWER, "iPhone 13", p)
            viewer(page, app, check, keys, "phone")
            page.context.close()
            browser.close()
    finally:
        app.stop()


def _list(page, app):
    page.goto(f"{app.base}/?at={time.time()}#rightcost")
    page.wait_for_selector(":is(.grid :is(tbody tr, .ag-row) td .code, .rc-card .ccode)", timeout=60000)


def admin(page, app, check, keys, where):
    _list(page, app)
    page.evaluate("ks => { state.selection.clear(); ks.slice(0, 2).forEach(k => state.selection.add(k)); render(); }", keys)
    page.click("#selbar button[aria-label='Actions on the selected rows']")
    page.get_by_role("menuitem", name="Share with…").click()
    page.wait_for_selector(".rc-share-list .rc-share-p")
    people = page.evaluate("() => [...document.querySelectorAll('.rc-share-list .rc-share-p')].map(l => l.textContent)")
    _shot(page, f"share-dialog-{where}.png")
    page.locator(".rc-share-p", has_text="Sy Viewer").locator("input").check()
    page.locator("#layer").get_by_role("button", name="Share", exact=True).click()
    page.wait_for_function("() => /shared with/.test((document.querySelector('#toast') || {}).textContent || '')")
    got = app.api("/api/lines/shares?keys=" + urllib.parse.quote(",".join(keys)), who=GP)["shares"]
    check(f"Share lines ({where}): the Admin ticks 2 lines, ⋮ › Share with… lists the people (not Admins) and shares with the one ticked",
          any("Sy Viewer" in x for x in people) and not any("Gee Admin" in x for x in people)
          and all([x["email"] for x in got.get(k, [])] == [VIEWER] for k in keys[:2]) and keys[2] not in got and not page.errors,
          f"{people} {got} {page.errors[:3]}")
    page.goto(f"{app.base}/?at={time.time()}#item/{urllib.parse.quote(keys[0])}")
    page.wait_for_selector(".dhead h1")
    page.wait_for_selector(".fp-share-with")
    words = page.inner_text(".fp-share-with")
    _shot(page, f"admin-fabric-page-{where}.png")
    check(f"Share lines ({where}): the Admin's fabric page says who the line is shared with", "Shared with: Sy Viewer" in words and not page.errors,
          f"{words!r} {page.errors[:3]}")


def viewer(page, app, check, keys, where):
    _list(page, app)
    page.wait_for_selector(".rc-shared")
    shown = page.evaluate("""ks => [state.rows.filter(r => r.source === 'Fabric list').map(r => r.code).sort(),
        [...document.querySelectorAll('.rc-shared')].map(e => e.textContent), document.documentElement.scrollWidth <= innerWidth]""", keys)
    _shot(page, f"viewer-list-{where}.png")
    check(f"Share lines ({where}): the Viewer's Right cost shows the 2 shared lines, each marked 'Shared by Gee Admin', not the third",
          shown[0] == ["MU-SHR-1", "MU-SHR-2"] and len(shown[1]) == 2 and all(x == "Shared by Gee Admin" for x in shown[1]) and shown[2]
          and not page.errors, f"{shown} {page.errors[:3]}")
    page.goto(f"{app.base}/?at={time.time()}#item/{urllib.parse.quote(keys[0])}")
    page.wait_for_selector(".dhead h1")
    page.wait_for_selector(".fp-shared-chip")
    ro = page.evaluate("""() => [document.querySelector('.fp-shared-chip').textContent,
        [...document.querySelectorAll('.d-acts button')].some(b => /Edit status/.test(b.textContent)),
        [...document.querySelectorAll('.dicons button')].some(b => b.getAttribute('aria-label') === 'Remarks'),
        document.documentElement.scrollWidth <= innerWidth]""")
    _shot(page, f"viewer-fabric-page-{where}.png")
    check(f"Share lines ({where}): the Viewer's fabric page is marked 'Shared by Gee Admin' and read only (no Edit status, no Remarks)",
          ro[0] == "Shared by Gee Admin" and ro[1] is False and ro[2] is False and ro[3] and not page.errors, f"{ro} {page.errors[:3]}")


def buyer(browser, cb, app, check, keys):
    """The cold review of 17 Dec 2026, on a computer: a Buyer a line is shared with (who may record steps and save in New cost
    on their own lines) gets no Check the inputs on it; New cost opens it, and its Save is refused in plain words (a toast);
    on the meeting sheet its Agreed box is shut and says it is shared."""
    app.api("/api/lines/share", {"keys": keys[:2], "emails": [BUYER2]}, who=GP)
    was = next(x["value"] for x in app.api("/api/calculator/settings", who=GP)["settings"] if x["name"] == "calc_feature")
    app.api("/api/calculator/settings", {"values": {"calc_feature": "everyone"}}, who=GP)       # the meeting sheet, for everyone a moment
    page = _person(browser, cb, BUYER2)
    try:
        page.goto(f"{app.base}/?at={time.time()}#item/{urllib.parse.quote(keys[0])}")
        page.wait_for_selector(".fp-shared-chip")
        no_check = page.evaluate("""() => ![...document.querySelectorAll('.d-acts button, .dicons button')].some(b =>
            /Check the inputs/.test(b.textContent + ' ' + (b.getAttribute('aria-label') || '')))""")
        page.click(".dicons button[aria-label='Open in New cost']")
        page.wait_for_selector(".popup .nc-save:not([hidden])", timeout=60000)
        page.click(".popup .nc-save")
        page.wait_for_function("() => /Not saved/.test((document.querySelector('#toast') || {}).textContent || '')", timeout=30000)
        said = page.inner_text("#toast")
        _shot(page, "buyer-new-cost-refused-desktop.png")
        check("Share lines (desktop): a Buyer it is shared with has no Check the inputs; New cost's Save on it is refused in a plain toast",
              no_check and "shared with you to look at" in said and not _errors(page), f"{no_check} {said!r} {_errors(page)[:3]}")
        mk = next(m["mill_key"] for m in app.api("/api/meeting/mills", who=BUYER2)["mills"] if m["mill"].lower().startswith("mu share"))
        page.goto(f"{app.base}/?at={time.time()}#meeting/{urllib.parse.quote(mk, safe='')}")
        page.wait_for_selector(".ng-fab")
        shut = page.evaluate("""() => [...document.querySelectorAll('.ng-fab')].map(f => [(f.querySelector('.ng-agreed') || {}).disabled,
            /Shared by Gee Admin, to look at/.test(f.textContent)])""")
        _shot(page, "buyer-meeting-sheet-desktop.png")
        check("Share lines (desktop): on the meeting sheet each shared line's Agreed box is shut and says 'Shared by Gee Admin, to look at'",
              len(shut) == 2 and all(x == [True, True] for x in shut) and not _errors(page), f"{shut} {_errors(page)[:3]}")
    finally:
        page.context.close()
        app.api("/api/calculator/settings", {"values": {"calc_feature": was}}, who=GP)
        app.api("/api/lines/unshare", {"keys": keys, "emails": [BUYER2]}, who=GP)


def _errors(page):
    """The page's errors, but the refused Save's own 403 (the toast says it): the one answer expected here."""
    return [e for e in page.errors if "status of 403" not in str(e)]
