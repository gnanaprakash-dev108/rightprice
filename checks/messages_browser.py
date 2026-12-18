"""Messages (FE-Messages and BE-Messages together, GP's plan of 18 Dec 2026), called from check_browser.py's section "messages"
with one line. An app of its own with users and roles on, the real messages server (no stand-in), made-up people of each kind
(an Admin, two Buyers, a Rates editor given "See everyone's Right cost", a Viewer) and one made-up Right cost line, a Buyer's.

On a computer and an iPhone 13, a Buyer writes to the Admin: the Admin picked in To, Excel cells pasted as a table (a heading
and 7 rows: "7 rows × 3 columns"; 16 columns refused; a heading and 229 rows cut to 200 with "Use Upload for more"; plain words
left alone), @ picks a person; the server keeps it. The Admin's inbox shows it unread with the table's first 4 rows, "+ 3 more
rows", "6 found · 1 new" and Apply to Yarn prices; Apply ticks every row found and not the one missing, and Save writes the six
prices to Yarn prices in one rate version noted "From <sender>'s message", then the message says "Applied by". On the fabric
page the line's card lists who can see the line and greys out who cannot; a message with @ goes on the line, the server refuses
naming a person who cannot see it, and the person named replies. Only the Admin has Delete forever (⋮) and Apply; Delete forever
takes the message away. The rates are put back after (check_browser's RATES_PUT_BACK). With RIGHTPRICE_CHECK_SHOTS set to a
folder, the pictures for GP are taken there."""
import json
import time
import urllib.error
import urllib.parse

import rp_ui  # noqa: E402
from check_inputs_browser import _person, _shot

GP, AMY, BEN, RITA, VIC = ("gp@example.com", "mu.amy@example.com", "mu.ben@example.com", "mu.rita@example.com", "mu.vic@example.com")
PEOPLE = ((AMY, "Buyer", "Amy Buyer"), (BEN, "Buyer", "Ben Buyer"), (RITA, "Rates editor", "Rita Rates"), (VIC, "Viewer", "Vic Viewer"))
MILL = "MU Message Mill"            # made up
# a heading and 7 rows of made-up prices: six yarns of the made-up list (none the example fabric uses) and one not in it
YARNS = ("Cotton 12S", "Cotton 16S", "Cotton 24S", "Cotton 30/2", "Cotton 50S", "Cotton 60/2")


def table(bump):
    return [["Yarn", "Count", "Rs/kg"]] + [[y, y.split(" ", 1)[1].lower(), str(300 + 11 * i + bump)] for i, y in enumerate(YARNS)] + [["MU Bamboo 40S", "40s", "298"]]


PASTE = """([text, html]) => { const box = document.querySelector('.msg-text'); const dt = new DataTransfer(); dt.setData('text/plain', text);
  if (html) dt.setData('text/html', html); const ev = new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true });
  box.dispatchEvent(ev); return ev.defaultPrevented }"""
MOUNT = """phone => { document.getElementById('mu-inbox')?.remove(); const el = document.createElement('div'); el.id = 'mu-inbox';
  el.style.cssText = phone ? 'position:fixed;inset:0;z-index:30;overflow:auto;background:var(--rp-card)'
    : 'position:fixed;top:0;bottom:0;left:48px;width:460px;z-index:30;overflow:auto;background:var(--rp-card);border-right:1px solid var(--rp-line)';
  document.body.append(el); RP_MESSAGES.mountInbox(el); }"""
ITEMS = """() => [...document.querySelectorAll('#mu-inbox .msg-item')].map(x => ({ id: x.dataset.id, who: x.querySelector('.msg-who').textContent,
  to: (x.querySelector('.msg-to') || {}).textContent, words: (x.querySelector('.msg-words') || {}).textContent, at: [...x.querySelectorAll('.msg-at')].map(a => a.textContent),
  rows: x.querySelectorAll('.msg-t tbody tr').length, more: (x.querySelector('.msg-more-rows') || {}).textContent, pill: (x.querySelector('.msg-pill') || {}).textContent,
  acts: [...x.querySelectorAll('.msg-acts button')].map(b => b.textContent), dots: !!x.querySelector('.msg-dots'),
  applied: (x.querySelector('.msg-applied') || {}).textContent, unread: x.classList.contains('unread') }))"""


def _api(app, path, who, body=None, method=None):
    """(status, answer) of a request as this person, a refusal included."""
    try:
        return 200, app.api(path, body, who=who, method=method)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"null")
        except ValueError:
            return e.code, None


def run(data, check, cb):
    import masters
    from playwright.sync_api import sync_playwright
    app = cb.App(data, {"RIGHTPRICE_ADMINS": GP})
    ids = []
    try:
        for email, role, name in PEOPLE:
            _api(app, "/api/users/add", GP, {"email": email, "role": role, "name": name})        # already there from an earlier run: refused, kept
        app.api("/api/users/permissions", {"changes": [{"role": "Rates editor", "permission": "do:see_everyone", "allowed": True}]}, who=GP)
        ids = [app.api("/api/list/add", dict(masters.EXAMPLE_ROW, Supplier=MILL, **{"Fabric code": "MU-MSG-1", "Description": "Made-up poplin"}), who=AMY)["id"]]
        key = f"Fabric list|{ids[0]}"
        with sync_playwright() as p:
            browser = rp_ui.launch(p)
            for n, (where, dev) in enumerate((("desktop", None), ("phone", "iPhone 13"))):
                walk(browser, cb, p, app, check, key, where, dev, n)
            browser.close()
    finally:
        try:
            app.api("/api/delete-forever", {"kind": "line", "ids": ids}, who=GP)
        except Exception:  # noqa: BLE001 - never added (the setup failed earlier)
            pass
        try:
            app.api("/api/users/permissions", {"changes": [{"role": "Rates editor", "permission": "do:see_everyone", "allowed": False}]}, who=GP)
        except Exception:  # noqa: BLE001 - the app is gone: nothing to put back
            pass
        app.stop()


def _open(browser, cb, p, app, who, dev):
    page = _person(browser, cb, who, dev, p)
    page.goto(f"{app.base}/?at={time.time()}#dashboard")
    page.wait_for_function("() => window.RP_MESSAGES && RP.kit && typeof RPA !== 'undefined' && RPA.me")
    return page


def _inbox(page, phone):
    page.evaluate(MOUNT, phone)
    page.wait_for_selector("#mu-inbox .msg-item, #mu-inbox .msg-empty")
    return page.evaluate(ITEMS)


def walk(browser, cb, p, app, check, key, where, dev, n):  # noqa: C901 - one path through the screens, step by step
    phone = dev is not None
    rows = table(n)
    words = f"Yarn prices from the mill ({where}). "
    # ---------------------------------------------------------------- a Buyer's New message: To, a pasted table, @
    amy = _open(browser, cb, p, app, AMY, dev)
    amy.evaluate("() => RP_MESSAGES.compose()")
    amy.wait_for_selector(".msg-toin")
    amy.focus(".msg-toin")
    amy.keyboard.type("gp")
    amy.wait_for_selector(".msg-pick:not([hidden]) .msg-pick-r")
    amy.keyboard.press("Enter")
    wide = amy.evaluate(PASTE, ["\n".join("\t".join(f"c{i}" for i in range(16)) for _ in range(3)), ""]) and amy.text_content(".msg-tslot")
    long = amy.evaluate(PASTE, ["\n".join("\t".join(("a", "1")) for _ in range(230)), ""]) and amy.text_content(".msg-tfoot")
    taken = amy.evaluate(PASTE, ["\n".join("\t".join(r) for r in rows), ""])
    foot = amy.text_content(".msg-tfoot")
    plain = amy.evaluate(PASTE, ["just words", ""])
    amy.focus(".msg-text")
    amy.keyboard.type(words + "@Ri")
    amy.wait_for_selector(".msg-box .msg-pick:not([hidden]) .msg-pick-r")
    under = amy.evaluate("""() => { const t = document.querySelector('.msg-text').getBoundingClientRect(), k = document.querySelector('.msg-box .msg-pick:not([hidden])').getBoundingClientRect();
      return k.top >= t.bottom - 1 && k.top - t.bottom < 12 }""")
    _shot(amy, f"messages-compose-{where}.png")
    amy.keyboard.press("Enter")
    amy.keyboard.type("please look too.")
    chips = amy.evaluate("() => [...document.querySelectorAll('.msg-chip')].map(c => c.firstChild.textContent)")
    tools = amy.evaluate("() => [...document.querySelectorAll('.msg-tools button')].map(b => b.textContent)")
    amy.click(".msg-send")
    amy.wait_for_function("() => !document.querySelector('.msg-text')")
    _, sent = _api(app, "/api/messages?box=sent", AMY)
    m = (sent or {}).get("messages", [{}])[0]
    check(f"Messages ({where}): a Buyer's New message: the Admin picked in To, pasted Excel cells taken as a table ('7 rows × 3 columns'), "
          "16 columns refused in one line, a heading and 229 rows cut to 200 with 'Use Upload for more', plain words left alone, the @ list "
          "right under the words, @Ri picks Rita Rates into To; the server keeps the words, the table (a heading and 7 rows) and both people"
          + (", with Paste table and @ Mention on a phone" if phone else ""),
          wide and "16 columns" in wide and long and "200 of 229 rows × 2 columns. Use Upload for more" in long and taken and "7 rows × 3 columns" in foot
          and plain is False and under and chips == ["gp@example.com · Admin", "Rita Rates · Rates editor"]
          and m.get("text", "").startswith(words + "@Rita Rates please look too.") and (m.get("table") or {}).get("rows") == rows
          and sorted(x["email"] for x in m.get("to", [])) == sorted([GP, RITA]) and (not phone or tools == ["Paste table", "@ Mention"]) and not amy.errors,
          f"{wide!r} {long!r} {taken} {foot!r} {plain} {under} {chips} {tools} {str(m)[:300]} {amy.errors[:3]}")
    mid = str(m.get("id"))

    # ---------------------------------------------------------------- the Admin's inbox and Apply to Yarn prices
    gp = _open(browser, cb, p, app, GP, dev)
    got = next((x for x in _inbox(gp, phone) if x["id"] == mid), {})
    _shot(gp, f"messages-inbox-{where}.png")
    check(f"Messages ({where}): the Admin's inbox has it, unread, 'to you', @Rita Rates marked, the table's first 4 rows then '+ 3 more rows', "
          "'6 found · 1 new' and Apply to Yarn prices, and the ⋮ for Delete forever",
          got.get("who") == "Amy Buyer" and got.get("unread") and got.get("to") == "to you and 1 more" and got.get("at") == ["@Rita Rates"]
          and got.get("rows") == 4 and got.get("more") == "+ 3 more rows" and got.get("pill") == "6 found · 1 new"
          and got.get("acts", [None])[0] == "Apply to Yarn prices" and got.get("dots") and not gp.errors, f"{got} {gp.errors[:3]}")
    _, before = _api(app, "/api/yarn-prices", GP)
    gp.locator(f"#mu-inbox .msg-item[data-id='{mid}']").get_by_role("button", name="Apply to Yarn prices").click()
    gp.wait_for_selector(".msg-ytab tbody tr")
    ap = gp.evaluate("""() => ({ ticks: [...document.querySelectorAll('.msg-ytab tbody .msg-cb')].map(c => c.checked),
      save: [...document.querySelectorAll('button')].map(b => b.textContent).find(t => /^Save \\d/.test(t)) })""")
    _shot(gp, f"messages-apply-{where}.png")
    gp.get_by_role("button", name=ap["save"] or "Save").click()
    gp.wait_for_function("() => !document.querySelector('.msg-ytab')", timeout=60000)
    _, after = _api(app, "/api/yarn-prices", GP)
    _, vers = _api(app, "/api/rates/versions", GP)
    was = {r["key"]: r["rate"] for r in (before or {}).get("rows", [])}
    now = {r["key"]: r["rate"] for r in (after or {}).get("rows", [])}
    want = {r[0]: float(r[2]) for r in rows[1:7]}
    moved = {k: v for k, v in now.items() if v != was.get(k)}
    reason = ((vers or {}).get("in_use") or {}).get("reason", "")
    gp.wait_for_function(f"() => !!document.querySelector(\"#mu-inbox .msg-item[data-id='{mid}'] .msg-applied\")")
    applied = gp.text_content(f"#mu-inbox .msg-item[data-id='{mid}'] .msg-applied")
    check(f"Messages ({where}): Apply to Yarn prices ticks the six yarns found and not the one missing; Save 6 prices writes exactly those "
          "six prices to Yarn prices in one rate version noted \"From Amy Buyer's message\", and the message says 'Applied by'",
          ap["ticks"] == [True] * 6 + [False] and ap["save"] == "Save 6 prices" and moved == want
          and reason.startswith("From Amy Buyer's message") and "Applied by" in applied and not gp.errors,
          f"{ap} {moved} {reason!r} {applied!r} {gp.errors[:3]}")

    # ---------------------------------------------------------------- a line's card on the fabric page
    amy.goto(f"{app.base}/?at={time.time()}#item/" + urllib.parse.quote(key, safe=""))
    amy.wait_for_selector(".fp-itemcols .msg-lcard")
    amy.locator(".msg-linein").scroll_into_view_if_needed()
    amy.click(".msg-linein")
    amy.keyboard.type("@")
    amy.wait_for_selector(".msg-lform .msg-pick:not([hidden]) .msg-pick-r")
    lb = amy.evaluate("""() => { const f = document.querySelector('.fp-itemcols > .form2').getBoundingClientRect(), c = document.querySelector('.msg-lcard').getBoundingClientRect();
      return { beside: c.left >= f.right - 1 && c.top < f.bottom, below: c.top >= f.bottom - 1, head: (document.querySelector('.msg-lhead h3') || {}).textContent,
        rows: [...document.querySelectorAll('.msg-lform .msg-pick-r')].map(r => [r.querySelector('.msg-pick-n').textContent, r.classList.contains('off')]) } }""")
    amy.keyboard.type("Rit")
    amy.keyboard.press("Enter")
    amy.keyboard.type(f"check the weft ({where}).")
    _shot(amy, f"messages-line-{where}.png")
    amy.click(".msg-lform .msg-send")
    amy.wait_for_function("w => [...document.querySelectorAll('.msg-lcard .msg-item')].some(x => x.textContent.includes(w))", arg=f"check the weft ({where}).")
    ben = _api(app, "/api/messages", AMY, {"to": [BEN], "everyone": False, "line": key, "text": "@Ben Buyer look", "table": None, "reply_to": None})
    ben_line = _api(app, "/api/messages/line/" + urllib.parse.quote(key, safe=""), BEN)
    check(f"Messages ({where}): the line's card 'Messages on this line' " + ("below the inputs" if phone else "beside the inputs")
          + ": its @ list greys out the Buyer and the Viewer who cannot see the line and offers the Admin and the Rates editor who sees "
          "everyone's; @Rita Rates goes on the line; the server refuses naming Ben (400, plain words) and does not show him the line (403)",
          lb["head"] == "Messages on this line" and (lb["below"] if phone else lb["beside"])
          and sorted(r for r in lb["rows"] if r[0] in ("Ben Buyer", "Rita Rates", "Vic Viewer", "gp@example.com"))   # earlier sections add people of their own
          == [["Ben Buyer", True], ["Rita Rates", False], ["Vic Viewer", True], ["gp@example.com", False]]
          and [r[1] for r in lb["rows"]] == sorted(r[1] for r in lb["rows"])        # who can see the line first, the greyed after
          and ben[0] == 400 and "Ben Buyer cannot see this line" in (ben[1] or {}).get("error", "") and ben_line[0] == 403 and not amy.errors,
          f"{lb} {ben} {ben_line} {amy.errors[:3]}")

    # ---------------------------------------------------------------- the person named replies; no Apply, no delete for them
    rita = _open(browser, cb, p, app, RITA, dev)
    items = _inbox(rita, phone)
    on_line = next((x for x in items if f"({where})" in (x["words"] or "") and x["to"] == "on MU-MSG-1"), {})
    table_msg = next((x for x in items if x["id"] == mid), {})
    rita.locator("#mu-inbox .msg-item", has_text=f"check the weft ({where}).").get_by_role("button", name="Reply").click()
    rita.wait_for_selector(".msg-text")
    rita.focus(".msg-text")
    rita.keyboard.type(f"Checked ({where}).")
    rita.click(".msg-send")
    rita.wait_for_function("() => !document.querySelector('.msg-text')")
    _, ab = _api(app, "/api/messages", AMY)
    reply = next((x for x in (ab or {}).get("messages", []) if x["text"] == f"Checked ({where})."), {})
    check(f"Messages ({where}): the Rates editor named on the line sees it with Reply and Open line, and the table without Apply; no ⋮ (Delete "
          "forever is an Admin's); the reply lands in the Buyer's inbox, on the line",
          on_line.get("acts") == ["Reply", "Open line"] and not on_line.get("dots") and table_msg and "Apply to Yarn prices" not in table_msg["acts"]
          and not table_msg["dots"] and reply.get("line", {}).get("key") == key and reply.get("reply_to") and not rita.errors,
          f"{on_line} {table_msg} {str(reply)[:200]} {rita.errors[:3]}")
    rita.context.close()

    # ---------------------------------------------------------------- the Admin's Delete forever
    gp.goto(f"{app.base}/?at={time.time()}#dashboard")
    gp.wait_for_function("() => window.RP_MESSAGES && typeof RPA !== 'undefined' && RPA.me")
    _inbox(gp, phone)
    gp.locator(f"#mu-inbox .msg-item[data-id='{mid}'] .msg-dots").click()
    gp.get_by_text("Delete forever").click()
    gp.wait_for_function(f"() => !document.querySelector(\"#mu-inbox .msg-item[data-id='{mid}']\")")
    _, sent2 = _api(app, "/api/messages?box=sent", AMY)
    gone = all(str(x["id"]) != mid for x in (sent2 or {}).get("messages", []))
    nodel = _api(app, f"/api/messages/{reply.get('id')}", AMY, method="DELETE")[0]
    check(f"Messages ({where}): the Admin's ⋮ › Delete forever takes the message away at one click (gone from the sender's box too); a Buyer's "
          "delete is refused (403)", gone and nodel == 403 and not gp.errors, f"{gone} {nodel} {gp.errors[:3]}")
    gp.context.close()
    amy.context.close()
