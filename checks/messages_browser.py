"""Messages (FE-Messages, GP's plan of 18 Dec 2026; web/pages/messages.js), called from check_browser.py's section "messages"
with one line. An app of its own on made-up data, one made-up Right cost line. The messages' server (BE-Messages) is stood in
for by a fake in the browser (Playwright's routes on /api/messages...), holding a few made-up messages and people, so these
checks read the screens alone: the inbox list (unread dot, @Name marked, a table's first 4 rows and "+ N more rows", Apply to
Yarn prices only where it may), New message (Excel cells pasted as a table, over 15 columns refused, over 200 rows cut, the @
picker, a refusal said in one line), the fabric page's "Messages on this line" card (who cannot see the line greyed) and the
Apply to Yarn prices pop-up (found rows ticked, the rest not; Save N prices sends the ticked rows). On a computer and an
iPhone 13. With RIGHTPRICE_CHECK_SHOTS set to a folder, the pictures for GP are taken there."""
import json
import time
import urllib.parse

import rp_ui  # noqa: E402
from check_inputs_browser import _person, _shot

GP = "gp@example.com"
PEOPLE = [{"email": GP, "name": "GP", "role": "Admin", "initials": "GP", "can_see": True},
          {"email": "mu.meena@example.com", "name": "Meena V", "role": "Buyer", "initials": "MV", "can_see": True},
          {"email": "mu.priya@example.com", "name": "Priya R", "role": "Buyer", "initials": "PR", "can_see": False}]
TABLE = [["Yarn", "Count", "Rs/kg"], ["Cotton 40S combed", "40s", "348"], ["30s cotton", "30s", "306"], ["Cotton 60S", "60s", "442"],
         ["PC 65/35 30S", "30s", "214"], ["Viscose 30S", "30s", "232"], ["Linen 40 Lea", "40 Lea", "1,185"], ["Bamboo 40S", "40s", "298"]]
YARN = {"month": "2026-12", "months": ["2026-12", "2026-11"], "rows": [
    {"given": "Cotton 40S combed", "price": 348, "yarn": "Cotton 40S", "via": "similar", "now": 340, "change": 8, "pct": 2.4, "big": False},
    {"given": "Linen 40 Lea", "price": 1185, "yarn": "Linen 40 Lea", "via": "name", "now": 1050, "change": 135, "pct": 12.9, "big": True},
    {"given": "Bamboo 40S", "price": 298, "yarn": None, "via": None, "now": None, "change": None, "pct": None, "big": False}]}


def _messages(line_key):
    who = {k: {"email": p["email"], "name": p["name"], "initials": p["initials"]} for k, p in zip(("gp", "mv", "pr"), PEOPLE)}
    at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 600))
    base = {"to": [who["gp"]], "everyone": False, "line": None, "table": None, "read": False, "reply_to": None, "yarn": None, "applied": None,
            "can_apply": False, "can_delete": True, "at": at}
    return [dict(base, id="m3", **{"from": who["pr"]}, text="New yarn prices for December.", table={"rows": TABLE, "cols": 3, "total_rows": 8},
                 yarn={"found": 2, "new": 1}, can_apply=True),
            dict(base, id="m2", **{"from": who["mv"]}, text="@GP please check the weft.", line={"key": line_key, "code": "MU-MSG-1", "title": "Made-up poplin"}),
            dict(base, id="m1", **{"from": who["mv"]}, to=[], everyone=True, text="Mill visit on Friday.", read=True)]


def _fake(page, line_key, sent):
    msgs = _messages(line_key)

    def route(r):
        u = urllib.parse.urlparse(r.request.url)
        path, method = u.path, r.request.method
        q = urllib.parse.parse_qs(u.query)

        def j(body, status=200):
            r.fulfill(status=status, content_type="application/json", body=json.dumps(body))
        if path == "/api/messages" and method == "GET":
            return j({"messages": msgs, "unread": 2, "more": False})
        if path == "/api/messages/people":
            return j({"people": PEOPLE, "everyone": not q.get("line")})
        if path == "/api/messages/read":
            return j({"unread": 0})
        if path.startswith("/api/messages/line/"):
            return j({"messages": [msgs[1]], "can_post": True})
        if path.endswith("/yarn") and method == "GET":
            return j(YARN)
        if path.endswith("/yarn"):
            sent.append(json.loads(r.request.post_data))
            return j({"saved": 1, "added": 0, "version": 2})
        if path == "/api/messages" and method == "POST":
            sent.append(json.loads(r.request.post_data))
            return j({"error": "Meena V cannot see this line."}, 400)
        return j({"ok": True})
    page.route("**/api/messages**", route)


PASTE = """([text, html]) => { const box = document.querySelector('.msg-text'); const dt = new DataTransfer(); dt.setData('text/plain', text);
  if (html) dt.setData('text/html', html); const ev = new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true });
  box.dispatchEvent(ev); return ev.defaultPrevented }"""


def run(data, check, cb):
    import masters
    from playwright.sync_api import sync_playwright
    app = cb.App(data, {"RIGHTPRICE_ADMINS": GP})
    ids = []
    try:
        ids = [app.api("/api/list/add", dict(masters.EXAMPLE_ROW, Supplier="MU Message Mill", **{"Fabric code": "MU-MSG-1", "Description": "Made-up poplin"}), who=GP)["id"]]
        key = f"Fabric list|{ids[0]}"
        with sync_playwright() as p:
            browser = rp_ui.launch(p)
            for where, dev in (("desktop", None), ("phone", "iPhone 13")):
                page = _person(browser, cb, GP, dev, p)
                sent = []
                _fake(page, key, sent)
                walk(page, app, check, key, where, sent)
                page.context.close()
            browser.close()
    finally:
        try:
            app.api("/api/delete-forever", {"kind": "line", "ids": ids}, who=GP)
        except Exception:  # noqa: BLE001 - never added (the setup failed earlier)
            pass
        app.stop()


def walk(page, app, check, key, where, sent):
    page.goto(f"{app.base}/?at={time.time()}#dashboard")
    page.wait_for_function("() => window.RP_MESSAGES && RP.kit")
    # the inbox, in a box of the check's own (the bell's wiring is FE-Notifications', later)
    page.evaluate("() => { const el = document.createElement('div'); el.id = 'mu-inbox'; el.style.cssText = 'position:fixed;inset:0;z-index:30;overflow:auto;background:var(--rp-card)';"
                  " document.body.append(el); RP_MESSAGES.mountInbox(el); }")
    page.wait_for_selector("#mu-inbox .msg-item")
    got = page.evaluate("""() => { const it = [...document.querySelectorAll('#mu-inbox .msg-item')];
      return { n: it.length, unread: it.filter(x => x.classList.contains('unread')).length, rows: it[0].querySelectorAll('.msg-t tbody tr').length,
        more: (it[0].querySelector('.msg-more-rows') || {}).textContent, apply: it.map(x => !!x.querySelector('.btn.fill')),
        pill: (it[0].querySelector('.msg-pill') || {}).textContent, at: (it[1].querySelector('.msg-at') || {}).textContent,
        on: (it[1].querySelector('.msg-code') || {}).textContent, everyone: (it[2].querySelector('.msg-to') || {}).textContent } }""")
    _shot(page, f"messages-inbox-{where}.png")
    check(f"Messages ({where}): the inbox lists each message, the unread ones marked, a table's first 4 rows then '+ 3 more rows', "
          "Apply to Yarn prices with '2 found · 1 new' on the one that may, @GP marked, 'on <code>' and 'to everyone'",
          got["n"] == 3 and got["unread"] == 2 and got["rows"] == 4 and got["more"] == "+ 3 more rows" and got["apply"] == [True, False, False]
          and got["pill"] == "2 found · 1 new" and got["at"] == "@GP" and got["on"] == "MU-MSG-1" and got["everyone"] == "to everyone" and not page.errors,
          f"{got} {page.errors[:3]}")
    # Apply to Yarn prices: found rows ticked, the one not found not; Save sends the ticked rows
    page.locator("#mu-inbox .msg-item").first.locator(".btn.fill").click()
    page.wait_for_selector(".msg-ytab tbody tr")
    ap = page.evaluate("""() => ({ ticks: [...document.querySelectorAll('.msg-ytab tbody .msg-cb')].map(c => c.checked),
      save: [...document.querySelectorAll('button')].map(b => b.textContent).find(t => /^Save \\d/.test(t)), big: document.querySelectorAll('.msg-bigtag').length })""")
    _shot(page, f"messages-apply-{where}.png")
    page.get_by_role("button", name=ap["save"] or "Save").click()
    page.wait_for_function("() => !document.querySelector('.msg-ytab')")
    check(f"Messages ({where}): Apply to Yarn prices ticks the yarns found and not the one missing, marks the change over 10%, and Save 2 prices "
          "sends the two ticked rows for December 2026",
          ap["ticks"] == [True, True, False] and ap["save"] == "Save 2 prices" and ap["big"] == 1
          and sent and sent[-1].get("month") == "2026-12" and [r["given"] for r in sent[-1]["rows"]] == ["Cotton 40S combed", "Linen 40 Lea"] and not page.errors,
          f"{ap} {sent[-1:]} {page.errors[:3]}")
    page.evaluate("() => { document.getElementById('mu-inbox').remove(); if (typeof shutSheet === 'function') shutSheet(false); }")
    # New message: Excel cells pasted as a table; too wide refused; too long cut; the @ picker; a refusal in one line
    page.evaluate("() => RP_MESSAGES.compose({ to: [{ email: 'gp@example.com', name: 'GP', role: 'Admin' }] })")
    page.wait_for_selector(".msg-text")
    taken = page.evaluate(PASTE, ["\n".join("\t".join(r) for r in TABLE), ""])
    foot = page.text_content(".msg-tfoot")
    wide = page.evaluate(PASTE, ["\n".join("\t".join(f"c{i}" for i in range(16)) for _ in range(3)), ""]) and page.text_content(".msg-tslot")
    long = page.evaluate(PASTE, ["\n".join("\t".join(("a", "1")) for _ in range(230)), ""]) and page.text_content(".msg-tfoot")
    words = page.evaluate(PASTE, ["just words", ""])
    page.focus(".msg-text")
    page.keyboard.type("Hello @Mee")
    page.wait_for_selector(".msg-pick:not([hidden]) .msg-pick-r")
    _shot(page, f"messages-compose-{where}.png")
    page.keyboard.press("Enter")
    chips = page.evaluate("() => [...document.querySelectorAll('.msg-chip')].map(c => c.firstChild.textContent)")
    page.click(".msg-send")
    page.wait_for_selector(".msg-compose .msg-bad:not([hidden])")
    err = page.text_content(".msg-compose .msg-bad:not([hidden])")
    page.errors[:] = [e for e in page.errors if "status of 400" not in e]          # the fake server's refusal, asked for above
    phone_btns = page.evaluate("() => [...document.querySelectorAll('.msg-tools button')].map(b => b.textContent)")
    check(f"Messages ({where}): New message takes pasted Excel cells as a table ('7 rows × 3 columns'), refuses 16 columns in one line, keeps 200 "
          "of 230 rows with 'Use Upload for more', leaves plain words alone, @Mee picks Meena V into To, and the server's refusal shows in one line"
          + (", with Paste table and @ Mention on a phone" if where == "phone" else ""),
          taken and "7 rows × 3 columns" in foot and wide and "16 columns" in wide and long and "199 of 229 rows × 2 columns. Use Upload for more" in long and "Use Upload for more" in long
          and words is False and chips == ["GP · Admin", "Meena V · Buyer"] and err == "Meena V cannot see this line."
          and (where != "phone" or phone_btns == ["Paste table", "@ Mention"]) and not page.errors,
          f"{taken} {foot!r} {wide!r} {long!r} {words} {chips} {err!r} {phone_btns} {page.errors[:3]}")
    page.keyboard.press("Escape")
    page.evaluate("() => { document.querySelectorAll('.msg-scrim').forEach(e => e.remove()); if (typeof shutSheet === 'function') shutSheet(false); }")
    # the fabric page: Messages on this line, beside the inputs (computer) or below them (phone); who cannot see it greyed
    page.goto(f"{app.base}/?at={time.time()}#item/" + urllib.parse.quote(key, safe=""))
    page.wait_for_selector(".fp-itemcols .msg-lcard .msg-item")
    page.click(".msg-linein")
    page.keyboard.type("@")
    page.wait_for_selector(".msg-lform .msg-pick:not([hidden]) .msg-pick-r")
    lb = page.evaluate("""() => { const f = document.querySelector('.fp-itemcols > .form2').getBoundingClientRect(), c = document.querySelector('.msg-lcard').getBoundingClientRect();
      return { beside: c.left >= f.right - 1 && c.top < f.bottom, below: c.top >= f.bottom - 1,
        off: [...document.querySelectorAll('.msg-lform .msg-pick-r.off')].map(r => r.textContent), head: (document.querySelector('.msg-lhead h3') || {}).textContent } }""")
    _shot(page, f"messages-line-{where}.png")
    check(f"Messages ({where}): a Right cost line's Item tab has 'Messages on this line' "
          + ("beside the inputs" if where == "desktop" else "below the inputs") + ", its @ list greys out who cannot see the line",
          lb["head"] == "Messages on this line" and (lb["beside"] if where == "desktop" else lb["below"])
          and len(lb["off"]) == 1 and "Priya R" in lb["off"][0] and "Can't see this line" in lb["off"][0] and not page.errors,
          f"{lb} {page.errors[:3]}")
