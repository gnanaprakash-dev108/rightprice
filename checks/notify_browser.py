"""The Notifications sheet (FE-Notifications, IA v3 part I4 and I5, 9 Dec 2026): the browser checks of check_browser.py's
section "notify". `cb` is check_browser itself (its App, DESK, PHONE, INIT, IGNORE).

Nothing leaves this machine: the browser's Push API is a fake put in the page before it loads (a subscription with a
made-up push address and real P-256 keys, made here), and the push service is a fake put in the server's rules
(rules/notify.py use(post=...)) by starting the app through this file (run as a program below), as connector_browser
does. The service worker's "shown" answer is posted by the check itself, as web/sw.js would. Pictures go to
RIGHTPRICE_SHOTS/notify/ when that is set."""
import base64
import json
import os
import subprocess
import sys
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADMIN, VIEWER, BUYER = "gp@example.com", "vera.viewer@example.com", "nt.amy@example.com"
IPHONE_SAFARI = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 "
                 "Mobile/15E148 Safari/604.1")


def serve():
    """The app, as `python -m uvicorn server:app ...`, with a push service that takes every message (no network)."""
    sys.path.insert(0, HERE)
    from rules import notify, webpush
    notify.use(post=lambda endpoint, headers, body, *a, **k: webpush.Outcome(kind="answer", status=201, text=""))
    import uvicorn
    sys.argv = ["uvicorn", *sys.argv[1:]]
    uvicorn.main()


def _app(cb, data, extra):
    real = subprocess.Popen

    def popen(cmd, **kw):       # [python, -m, uvicorn, server:app, --host, ..., --port, N]
        return real([sys.executable, os.path.abspath(__file__), *cmd[3:]], **kw)
    cb.subprocess.Popen = popen
    try:
        return cb.App(data, extra)
    finally:
        cb.subprocess.Popen = real


def _keys():
    """A browser's keys for its push subscription: a real P-256 public key and a 16-byte secret (made up here)."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    pub = ec.generate_private_key(ec.SECP256R1()).public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    return b64(pub), b64(os.urandom(16))


# the browser's Push API, faked in the page: a service worker that is ready, a push manager that subscribes, and the
# browser's permission (asked once, granted). window.__push records what was asked.
FAKE_PUSH = """(() => {
  const K = %s, rec = window.__push = { asked: 0, subscribed: 0, unsubscribed: 0 };
  let sub = null;
  const b64u = buf => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\\+/g, "-").replace(/\\//g, "_").replace(/=+$/, "");
  class Sub {
    constructor(key) { this.endpoint = "https://fcm.googleapis.com/fcm/send/made-up-" + Math.random().toString(36).slice(2); this.options = { userVisibleOnly: true, applicationServerKey: key }; }
    toJSON() { return { endpoint: this.endpoint, expirationTime: null, keys: { p256dh: K.p256dh, auth: K.auth } }; }
    async unsubscribe() { if (sub === this) sub = null; rec.unsubscribed++; return true; }
  }
  const pushManager = { getSubscription: async () => sub,
    subscribe: async o => { rec.subscribed++; rec.key = b64u(o.applicationServerKey); sub = new Sub(new Uint8Array(o.applicationServerKey).buffer); return sub; } };
  const reg = { pushManager, active: { postMessage: m => { rec.posted = (rec.posted || []).concat([m.type]); } }, showNotification: async () => null };
  const sw = { ready: Promise.resolve(reg), controller: null, register: async () => reg, getRegistration: async () => reg,
    addEventListener: () => null, removeEventListener: () => null };
  Object.defineProperty(Navigator.prototype, "serviceWorker", { configurable: true, get: () => sw });
  window.PushManager = function PushManager() {};
  const N = function Notification() {};
  N.permission = "default";
  N.requestPermission = async () => { rec.asked++; N.permission = "granted"; return "granted"; };
  window.Notification = N;
})();"""


def run(data, check, cb):
    """GP (an admin) opens the bell: the sheet shows "Yarn prices at 7 AM" with Turn on; Turn on asks the browser and posts
    a subscription made with the server's key (the server then has this device); the figures picked are saved for him;
    Send a test shows the push service's words, then "This device showed it."; Turn off removes the device. An iPhone in a
    Safari tab gets the Add to Home Screen steps and no Turn on. Vera, a Viewer whose role has no page:prices, has no bell
    (on a computer nor in a phone's account sheet). Desktop and phone, light and dark, with no error in the console."""
    from playwright.sync_api import sync_playwright
    DESK, PHONE, INIT, IGNORE = cb.DESK, cb.PHONE, cb.INIT, cb.IGNORE
    shots = os.environ.get("RIGHTPRICE_SHOTS")
    shots = os.path.join(shots, "notify") if shots else None
    if shots:
        os.makedirs(shots, exist_ok=True)
    app = _app(cb, data, {"RIGHTPRICE_ADMINS": ADMIN, "RIGHTPRICE_NOTIFY_TIMER": "off", "RIGHTPRICE_FX_TIMER": "off"})
    p256dh, auth = _keys()
    fake = FAKE_PUSH % json.dumps({"p256dh": p256dh, "auth": auth})
    try:
        try:
            app.api("/api/users/add", {"email": VIEWER, "role": "Viewer", "name": "Vera Viewer"}, who=ADMIN)
        except Exception:  # noqa: BLE001 - already added by an earlier run on this data
            pass
        try:
            app.api("/api/users/add", {"email": BUYER, "role": "Buyer", "name": "Amy Buyer"}, who=ADMIN)
        except Exception:  # noqa: BLE001 - already added by an earlier run on this data
            pass
        app.api("/api/users/permissions", {"changes": [{"role": "Viewer", "permission": "page:prices", "allowed": False}]}, who=ADMIN)
        with sync_playwright() as p:
            browser = rp_ui.launch(p)

            def person(who, size, theme="light", ua=None, push=True, scale=1, asked=None):
                kw = {"viewport": size, "device_scale_factor": scale, "extra_http_headers": {"X-MS-CLIENT-PRINCIPAL-NAME": who}}
                if ua:
                    kw.update(user_agent=ua, is_mobile=True, has_touch=True)
                ctx = browser.new_context(**kw)
                ctx.add_init_script(f"try {{ localStorage.setItem('rp-theme', '{theme}'); }} catch (e) {{}}\n" + INIT + ("\n" + fake if push else ""))
                ctx.route(lambda url: not url.startswith(app.base), lambda route: route.abort())          # nothing leaves this machine
                pg = ctx.new_page()
                pg.errors = []
                pg.on("console", lambda m: pg.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
                pg.on("pageerror", lambda e: pg.errors.append(str(e)))
                if asked is not None:           # the page's own requests from its start (the bell's tab: one each)
                    pg.on("request", lambda r: asked.append(r.url.split("/api/", 1)[1].split("?")[0]) if "/api/" in r.url else None)
                pg.set_default_timeout(30000)
                pg.goto(app.base + "/#dashboard")
                pg.wait_for_function("() => typeof RPA !== 'undefined' && RPA.me && window.RP_NOTIFY")
                pg.wait_for_timeout(300)
                return pg

            def open_sheet(pg, on_phone, tab="settings"):
                """The bell's sheet, on its tab (GP, 18 Dec 2026): Today (Market today, Market changes), Messages or Settings (the 7 AM message)."""
                if on_phone:
                    pg.click("#avatar")
                    pg.click("#flyout [data-foot='notifications']")
                else:
                    pg.hover(".rail")
                    pg.click(".rail .item[data-id='notifications']")
                pg.wait_for_selector(".nt-sheet .nt-tab")
                if tab:
                    pg.click(f".nt-sheet .nt-tab[data-tab='{tab}']")
                if tab in ("today", "settings"):
                    pg.wait_for_selector(".nt-sheet .nt-pane:not([hidden]) .nt-sec h3")
                pg.wait_for_function("() => !document.querySelector('.nt-sheet').textContent.includes('Loading…')")

            def shot(pg, name):
                if shots:
                    pg.wait_for_timeout(600)          # the sheet's opening slide over
                    pg.screenshot(path=os.path.join(shots, name + ".png"))

            # ---- GP on a computer: open, Turn on, picks, Send a test, Turn off
            bell_tabs(app, person, open_sheet, check, DESK, PHONE)
            pg = person(ADMIN, DESK)
            open_sheet(pg, False, "today")
            txt = pg.inner_text(".nt-sheet")
            pg.click(".nt-sheet .nt-tab[data-tab='settings']")
            pg.wait_for_selector(".nt-sheet .nt-pset .nt-sec h3")
            txt += pg.inner_text(".nt-sheet")
            dot = pg.evaluate("() => document.documentElement.classList.contains('rp-market-new')")
            check("Notifications: the bell at the side panel's foot opens the sheet, Yarn prices at 7 AM with Turn on, the message and which yarns; "
                  "Market changes under Market today (GP, 18 Dec 2026), the bell's dot gone once the sheet is open",
                  "Yarn prices at 7 AM" in txt and pg.locator(".nt-sheet [data-nt='on']").count() == 1 and "Market today" in txt
                  and "Market changes" in txt and not dot
                  and "Which yarns" in txt and not pg.errors, f"{txt[:200]!r} dot={dot} {pg.errors[:3]}")
            # Market changes with made-up changes (the made-up data has none in the last month): the bell's dot shows for a list not
            # seen yet and goes once the sheet is open; pictures when RIGHTPRICE_SHOTS is set
            made_up = {"newest": "2026-12-18", "sig": "made-up-1", "changes": [
                {"id": "fx:USD:2026-12-18", "kind": "fx", "name": "USD", "unit": "Rs", "date": "2026-12-18", "old": 91.94, "new": 92.10, "change": 0.16, "pct": 0.17},
                {"id": "fx:EUR:2026-12-18", "kind": "fx", "name": "EUR", "unit": "Rs", "date": "2026-12-18", "old": 107.66, "new": 107.42, "change": -0.24, "pct": -0.22},
                {"id": "cotton:Shankar-6:2026-12-17", "kind": "cotton", "name": "Shankar-6", "unit": "Rs/candy", "date": "2026-12-17", "old": 55000, "new": 55500, "change": 500, "pct": 0.91},
                {"id": "fx:USD:2026-12-17", "kind": "fx", "name": "USD", "unit": "Rs", "date": "2026-12-17", "old": 92.05, "new": 91.94, "change": -0.11, "pct": -0.12},
                {"id": "yarn:Cotton 40S:2026-12-01", "kind": "yarn", "name": "Cotton 40S", "unit": "Rs/kg", "date": "2026-12-01", "old": 334, "new": 340, "change": 6, "pct": 1.8},
                {"id": "yarn:Cotton 30S:2026-12-01", "kind": "yarn", "name": "Cotton 30S", "unit": "Rs/kg", "date": "2026-12-01", "old": 308, "new": 302, "change": -6, "pct": -1.95}]}
            for on_phone, size in ((False, DESK), (True, PHONE)):
                sp = person(ADMIN, size, ua=IPHONE_SAFARI if on_phone else None) if on_phone else person(ADMIN, size)
                sp.route("**/api/market/changes", lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(made_up)))
                sp.evaluate("() => localStorage.removeItem('rp.marketChangesSeen')")
                sp.reload(); sp.wait_for_function("() => typeof RPA !== 'undefined' && RPA.me && window.RP_NOTIFY")
                sp.wait_for_function("() => document.documentElement.classList.contains('rp-market-new')")
                if shots and not on_phone:
                    sp.screenshot(path=os.path.join(shots, "market-changes-bell-dot.png"), clip={"x": 0, "y": 600, "width": 300, "height": 300})
                open_sheet(sp, on_phone, "today")
                sp.wait_for_selector(".nt-sheet .nt-crow")
                rows = sp.locator(".nt-sheet .nt-crow").count()
                after = sp.evaluate("() => [document.documentElement.classList.contains('rp-market-new'), localStorage.getItem('rp.marketChangesSeen')]")
                check(f"Notifications ({'phone' if on_phone else 'desktop'}): the bell's dot shows for Market changes not seen yet; the sheet lists them "
                      "(one row a change) and the dot goes once it is open",
                      rows == len(made_up["changes"]) and after == [False, "made-up-1"] and not sp.errors, f"{rows} {after} {sp.errors[:3]}")
                shot(sp, "market-changes-" + ("phone" if on_phone else "desktop"))
                sp.context.close()
            picked = pg.evaluate("() => [...document.querySelectorAll('.nt-sheet input[data-pick]:checked')].map(i => i.dataset.pick)")
            want = ["yarn:Cotton 30S", "yarn:Cotton 40S", "yarn:Cotton 60S", "cotton:Shankar-6", "fx:USD"]
            have = {c["pick"] for c in app.api("/api/notifications/yarn", who=ADMIN)["choices"]}
            check("Notifications: the first picks are the five named (those the made-up master has), ticked",
                  sorted(picked) == sorted(x for x in want if x in have) and picked, f"{picked}")
            with pg.expect_request("**/api/notifications/yarn/on") as req:
                pg.click(".nt-sheet [data-nt='on']")
            sent = req.value.post_data_json
            pg.wait_for_selector(".nt-sheet [data-nt='test']")
            rec = pg.evaluate("() => window.__push")
            key = app.api("/api/notifications/key", who=ADMIN)["public_key"]
            devs = app.api("/api/notifications/yarn", who=ADMIN)["devices"]
            check("Notifications: Turn on asks the browser once and posts a subscription made with the server's key; the server has this device",
                  rec["asked"] == 1 and rec["subscribed"] == 1 and rec.get("key") == key and sent.get("public_key") == key
                  and sent["subscription"]["keys"] == {"p256dh": p256dh, "auth": auth} and sent["subscription"]["endpoint"].startswith("https://fcm.googleapis.com/")
                  and len(devs) == 1 and "On for this device" in pg.inner_text(".nt-sheet"), f"{rec} {sent} {devs}")
            shot(pg, "desktop-light-on")

            # picks: one more ticked and one unticked, saved for GP (the server's answer), the preview following
            extra = next((c["pick"] for c in app.api("/api/notifications/yarn", who=ADMIN)["choices"] if c["pick"] not in picked and c["kind"] == "yarn"), None)
            pg.fill(".nt-sheet .nt-find", extra.split(":", 1)[1])
            pg.click(f".nt-sheet input[data-pick='{extra}']")
            pg.fill(".nt-sheet .nt-find", "")
            drop = picked[0]
            pg.click(f".nt-sheet input[data-pick='{drop}']")
            pg.wait_for_function("() => (document.querySelector('.nt-sheet .nt-saved') || {}).textContent === 'Saved.'")
            saved = app.api("/api/notifications/yarn", who=ADMIN)
            body = pg.inner_text(".nt-sheet .nt-pbody")
            check(f"Notifications: a yarn ticked ({extra}) and one unticked ({drop}) are saved for this person, and the message follows",
                  extra in saved["picks"] and drop not in saved["picks"] and body == saved["preview"]["body"], f"{saved['picks']} {body!r} {saved['preview']}")

            # Send a test: the push service's words; then this device's "shown" (posted as web/sw.js would)
            with pg.expect_response("**/api/notifications/yarn/test") as res:
                pg.click(".nt-sheet [data-nt='test']")
            token = res.value.json()["token"]
            pg.wait_for_selector(".nt-sheet .nt-test.nt-taken")
            took = pg.inner_text(".nt-sheet .nt-test")
            again = pg.locator(".nt-sheet [data-nt='test']").is_disabled()
            pg.evaluate("t => fetch('/api/notifications/yarn/test/shown', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ token: t }) })", token)
            pg.wait_for_selector(".nt-sheet .nt-test.nt-shown", timeout=15000)
            check("Notifications: Send a test says the push service took it, then This device showed it.; one test per 10 seconds",
                  "The push service took it." in took and again and pg.inner_text(".nt-sheet .nt-test").startswith("This device showed it.") and not pg.errors,
                  f"{took!r} disabled={again} {pg.inner_text('.nt-sheet .nt-test')!r} {pg.errors[:3]}")
            shot(pg, "desktop-light-test")
            pg.click(".nt-sheet [data-nt='off']")
            pg.wait_for_selector(".nt-sheet [data-nt='on']")
            check("Notifications: Turn off ends this device's subscription and the server forgets it",
                  pg.evaluate("() => window.__push.unsubscribed") == 1 and not app.api("/api/notifications/yarn", who=ADMIN)["devices"] and not pg.errors, f"{pg.errors[:3]}")
            pg.keyboard.press("Escape")
            check("Notifications: Escape closes the sheet", pg.locator(".nt-sheet").count() == 0)
            pg.context.close()

            # ---- the other looks, for GP's pictures: desktop dark, phone light and dark (opened from the account sheet)
            for theme, size, name in (("dark", DESK, "desktop-dark"), ("light", PHONE, "phone-light"), ("dark", PHONE, "phone-dark")):
                pg = person(ADMIN, size, theme)
                on_phone = size is PHONE
                open_sheet(pg, on_phone)
                pg.click(".nt-sheet [data-nt='on']")
                pg.wait_for_selector(".nt-sheet [data-nt='test']")
                wide = pg.evaluate("() => [document.documentElement.scrollWidth - innerWidth, [...document.querySelectorAll('.nt-sheet *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1).length]")
                check(f"Notifications: the sheet opens and turns on ({name}){', from the account sheet' if on_phone else ''}, nothing past the screen's edge",
                      wide[0] <= 1 and wide[1] == 0 and not pg.errors and (not on_phone or pg.locator(".bsheet.nt-sheet").count() == 1), f"{wide} {pg.errors[:3]}")
                shot(pg, name)
                pg.click(".nt-sheet [data-nt='off']")
                pg.wait_for_selector(".nt-sheet [data-nt='on']")
                pg.context.close()

            # ---- an iPhone in a Safari tab: the home-screen app only, the steps, no Turn on
            for theme in ("light", "dark"):
                pg = person(ADMIN, PHONE, theme, ua=IPHONE_SAFARI)
                open_sheet(pg, True)
                txt = pg.inner_text(".nt-sheet")
                check(f"Notifications: an iPhone in a Safari tab is told only the home-screen app (iOS 16.4+) gets it, with the Add to Home Screen steps and no Turn on ({theme})",
                      "iOS 16.4" in txt and "Add to Home Screen" in txt and pg.locator(".nt-sheet [data-nt='on']").count() == 0 and not pg.errors, f"{txt[:240]!r} {pg.errors[:3]}")
                shot(pg, f"iphone-safari-{theme}")
                pg.context.close()

            # ---- Vera, a Viewer without page:prices: no bell, on a computer or in a phone's account sheet
            pg = person(VIEWER, DESK)
            bell = pg.evaluate("() => { const b = document.querySelector(\".rail .item[data-id='notifications']\"); return b ? getComputedStyle(b).display : 'none'; }")
            pg.context.close()
            pg = person(VIEWER, PHONE)
            pg.click("#avatar")
            pg.wait_for_selector("#flyout [data-logout]")
            foot = pg.locator("#flyout [data-foot='notifications']").count()
            check("Notifications: a Viewer whose role has no page:prices has no bell (side panel, phone's account sheet)",
                  bell == "none" and foot == 0 and pg.locator("#flyout [data-foot='uploads']").count() == 1 and not pg.errors, f"{bell} {foot} {pg.errors[:3]}")
            pg.context.close()
            browser.close()
    finally:
        try:            # the Viewer's role as it was, for the sections after this one
            app.api("/api/users/permissions", {"changes": [{"role": "Viewer", "permission": "page:prices", "allowed": True}]}, who=ADMIN)
        except Exception:  # noqa: BLE001 - reported by the checks above
            pass
        app.stop()


# the bell's count of unread messages, as the side panel draws it (the CSS variable FE-Notifications sets from FE-Messages' count)
BADGE = """() => { const b = document.querySelector(".rail .item[data-id='notifications'] .ico"); return b ? getComputedStyle(b, '::after').content : null; }"""
UNREAD = "() => (document.querySelector('.nt-sheet .nt-tab[data-tab=\"messages\"]') || {}).textContent"


def _read_all(app, who):
    """Every message to this person marked read (a clean start for the default-tab check)."""
    ids = [m["id"] for m in app.api("/api/messages?box=inbox&limit=100", who=who).get("messages", []) if not m.get("read")]
    if ids:
        app.api("/api/messages/read", {"ids": ids}, who=who)


def bell_tabs(app, person, open_sheet, check, DESK, PHONE):
    """GP, 18 Dec 2026: the bell's sheet has a head with New message and the tabs Today · Messages (· N new) · Settings; it opens on
    Messages when there are unread messages, else Today; the bell carries the unread count; the page's start asks the count and
    the Market changes once each; a push's /#messages opens the bell on Messages. Pictures (both sizes, 2x) when RIGHTPRICE_SHOTS is set."""
    shots = os.environ.get("RIGHTPRICE_SHOTS")
    shots = os.path.join(shots, "bell") if shots else None
    if shots:
        os.makedirs(shots, exist_ok=True)
    _read_all(app, ADMIN)
    asked = []
    pg = person(ADMIN, DESK, asked=asked)
    pg.wait_for_timeout(2500)
    start = {k: asked.count(k) for k in ("messages", "market/changes")}
    open_sheet(pg, False, None)
    tabs = pg.evaluate("() => [...document.querySelectorAll('.nt-sheet .nt-tab')].map(t => [t.dataset.tab, t.getAttribute('aria-selected')])")
    head = pg.inner_text(".nt-sheet .nt-head")
    check("Notifications (bell tabs): the page's start asks the unread count and the Market changes once each; the sheet's head has "
          "New message and the tabs Today · Messages · Settings, open on Today with no unread message",
          start == {"messages": 1, "market/changes": 1} and [t[0] for t in tabs] == ["today", "messages", "settings"] and tabs[0][1] == "true"
          and "New message" in head and pg.locator(".nt-sheet .nt-ptoday .nt-sec").count() >= 1 and not pg.errors, f"{start} {tabs} {head!r} {pg.errors[:3]}")
    pg.click(".nt-sheet .nt-newmsg")
    pg.wait_for_selector(".msg-compose .msg-toin")
    check("Notifications (bell tabs): New message opens FE-Messages' New message, the sheet kept under it",
          pg.locator(".nt-sheet").count() == 1 and not pg.errors, f"{pg.errors[:3]}")
    pg.context.close()
    # two messages to GP from a Buyer (made up): the bell's count, and the sheet opens on Messages · 2 new
    rows = [["Yarn", "Rs/kg"], ["Cotton 40S", "348"], ["Cotton 30S", "306"], ["Cotton 60S", "442"], ["PC 65/35 30S", "214"], ["Linen 40 Lea", "1180"]]
    app.api("/api/messages", {"to": [ADMIN], "text": "New yarn prices from the spinner for December, please update.", "table": rows}, who=BUYER)
    app.api("/api/messages", {"to": [ADMIN], "text": "Mill visit on Friday: send me any fabric you want me to ask about."}, who=BUYER)
    for on_phone, size in ((False, DESK), (True, PHONE)):
        where = "phone" if on_phone else "desktop"
        if on_phone:
            app.api("/api/messages", {"to": [ADMIN], "text": "Two more to read on the phone."}, who=BUYER)
            app.api("/api/messages", {"to": [ADMIN], "text": "And one about the weft."}, who=BUYER)
        if shots and not on_phone:
            size = {"width": 1366, "height": 800}          # GP's pictures: a 1366 x 800 screen
        pg = person(ADMIN, size, scale=2 if shots else 1)
        pg.wait_for_function("() => document.documentElement.classList.contains('rp-msg-new')")
        badge = None if on_phone else pg.evaluate(BADGE)
        if shots:
            pg.route("**/api/market/changes", lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(SHOT_CHANGES)))
        open_sheet(pg, on_phone, None)
        pg.wait_for_selector(".nt-sheet .nt-pmsgs .msg-item")
        if not on_phone:
            pg.mouse.move(size["width"] - 5, 5)          # off the side panel: it folds
        first = pg.evaluate("() => document.querySelector('.nt-sheet .nt-tab.on').dataset.tab")
        label = pg.evaluate(UNREAD)
        if shots:
            pg.wait_for_timeout(700)
            pg.screenshot(path=os.path.join(shots, f"{where}-messages.png"))
        pg.wait_for_function("() => !document.documentElement.classList.contains('rp-msg-new')")
        wide = pg.evaluate("() => [document.documentElement.scrollWidth - innerWidth, [...document.querySelectorAll('.nt-sheet *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1 && !e.closest('.msg-tbox')).length]")
        check(f"Notifications (bell tabs, {where}): with 2 unread messages the bell shows 2, the sheet opens on Messages · 2 new with the inbox; "
              "once shown the count goes; nothing past the screen's edge",
              (on_phone or badge == '"2"') and first == "messages" and "2 new" in (label or "") and wide == [0, 0] and not pg.errors,
              f"{badge} {first} {label!r} {wide} {pg.errors[:3]}")
        if shots:
            for tab in ("today", "settings"):
                pg.click(f".nt-sheet .nt-tab[data-tab='{tab}']")
                pg.wait_for_selector(".nt-sheet .nt-pane:not([hidden]) .nt-sec h3")
                pg.wait_for_function("() => !document.querySelector('.nt-sheet').textContent.includes('Loading…')")
                pg.wait_for_timeout(400)
                pg.screenshot(path=os.path.join(shots, f"{where}-{tab}.png"))
            pg.click(".nt-sheet .nt-newmsg")
            pg.wait_for_selector(".msg-compose .msg-toin")
            pg.wait_for_timeout(700)
            pg.screenshot(path=os.path.join(shots, f"{where}-new-message.png"))
        pg.context.close()
    # a push tapped later: /#messages opens the bell on Messages, the address left on the page
    app.api("/api/messages", {"to": [ADMIN], "text": "A push to tap."}, who=BUYER)
    pg = person(ADMIN, DESK)
    pg.evaluate("() => { location.hash = '#messages'; }")
    pg.wait_for_selector(".nt-sheet .nt-pmsgs .msg-item")
    on = pg.evaluate("() => [document.querySelector('.nt-sheet .nt-tab.on').dataset.tab, location.hash]")
    check("Notifications (bell tabs): a push's /#messages opens the bell on Messages; the page's address stays",
          on == ["messages", "#dashboard"] and not pg.errors, f"{on} {pg.errors[:3]}")
    pg.context.close()


# Market changes for the pictures (made up)
SHOT_CHANGES = {"newest": "2026-12-18", "sig": "made-up-shot", "changes": [
    {"id": "fx:USD:2026-12-18", "kind": "fx", "name": "USD", "unit": "Rs", "date": "2026-12-18", "old": 90.35, "new": 90.46, "change": 0.11, "pct": 0.12},
    {"id": "fx:EUR:2026-12-18", "kind": "fx", "name": "EUR", "unit": "Rs", "date": "2026-12-18", "old": 106.05, "new": 105.97, "change": -0.08, "pct": -0.08},
    {"id": "yarn:Cotton 40S:2026-12-01", "kind": "yarn", "name": "Cotton 40S", "unit": "Rs/kg", "date": "2026-12-01", "old": 340, "new": 348, "change": 8, "pct": 2.4},
    {"id": "yarn:Cotton 30S:2026-12-01", "kind": "yarn", "name": "Cotton 30S", "unit": "Rs/kg", "date": "2026-12-01", "old": 302, "new": 306, "change": 4, "pct": 1.3}]}


if __name__ == "__main__":
    serve()
