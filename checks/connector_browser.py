"""Claude's own sign-in to RightPrice (BE-Connect, 8 Dec 2026): the browser checks of check_browser.py's section
"connector": the "Allow Claude?" page (FE-Connect-Allow) and Claude connections (FE-Connections), on a computer (1366)
and an iPhone 13, with made-up people. `cb` is check_browser itself (its App, DESK, INIT, IGNORE, READY).

Claude's client document is never fetched from the internet: the app is started through this file (run as a program
below), which puts a fake fetcher in rules/connector.py before the server starts. Claude's callback is answered by the
browser itself (a route), so nothing leaves this machine. Pictures go to RIGHTPRICE_SHOTS/connector/ when that is set."""
import base64
import hashlib
import os
import secrets
import subprocess
import sys
import time
import urllib.parse
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIENT = "https://claude.ai/oauth/mcp-oauth-client-metadata"
CALLBACK = "https://claude.ai/api/mcp/auth_callback"
DOCS = {CLIENT: {"client_id": CLIENT, "client_name": "Claude", "redirect_uris": [CALLBACK], "token_endpoint_auth_method": "none"}}


def serve():
    """The app, as `python -m uvicorn server:app ...`, with the fake client-document fetcher (no network)."""
    sys.path.insert(0, HERE)
    from rules import connector

    def fake(url):
        if url not in DOCS:
            raise connector.ClientError("fetch_http_404")
        return DOCS[url]
    connector.FETCHER = fake
    import uvicorn
    sys.argv = ["uvicorn", *sys.argv[1:]]
    uvicorn.main()


def _app(cb, data, extra):
    """check_browser's App, started through serve() above."""
    real = subprocess.Popen

    def popen(cmd, **kw):       # [python, -m, uvicorn, server:app, --host, ..., --port, N]
        return real([sys.executable, os.path.abspath(__file__), *cmd[3:]], **kw)
    cb.subprocess.Popen = popen
    try:
        return cb.App(data, extra)
    finally:
        cb.subprocess.Popen = real


def run(data, check, cb):
    """Bea (a Buyer) opens Claude's sign-in link: the "Allow Claude?" page shows her name, her role, the app and where it sends
    her back, with Allow and Deny, on a computer and an iPhone 13 with nothing sideways and no error; Allow sends her back to
    Claude's callback with a code. Her account menu offers Claude connections, which lists the connection; Withdraw takes
    it off the list. An admin sees everyone's."""
    from playwright.sync_api import sync_playwright
    DESK, INIT, IGNORE, READY = cb.DESK, cb.INIT, cb.IGNORE, cb.READY
    admin, bea = "gp@example.com", "bea.connect@example.com"
    shots = os.environ.get("RIGHTPRICE_SHOTS")
    shots = os.path.join(shots, "connector") if shots else None
    if shots:
        os.makedirs(shots, exist_ok=True)
    app = _app(cb, data, {"RIGHTPRICE_ADMINS": admin, "RIGHTPRICE_MCP_TOKEN": "b" * 40})
    try:
        try:
            app.api("/api/users/add", {"email": bea, "role": "Buyer", "name": "Bea Buyer"}, who=admin)
        except Exception:  # noqa: BLE001 - already added by an earlier run on this data
            pass
        with sync_playwright() as p:
            browser = rp_ui.launch(p)
            sizes = (("desktop", {"viewport": DESK, "device_scale_factor": 2}),
                     ("iphone13", dict(p.devices["iPhone 13"], device_scale_factor=2)))

            def person(who, size):
                ctx = browser.new_context(**size, extra_http_headers={"X-MS-CLIENT-PRINCIPAL-NAME": who})
                ctx.add_init_script(INIT)
                back = []
                # nothing leaves this machine; the answer to Allow or Deny is read here and never followed to Claude's
                # callback (the browser follows a redirect without asking a route again)
                ctx.route(lambda url: not url.startswith(app.base), lambda route: route.abort())

                def answered(route):
                    r = route.fetch(max_redirects=0)
                    back.append(r.headers.get("location", ""))
                    route.fulfill(status=200, content_type="text/plain", body="back in Claude")
                ctx.route(f"{app.base}/oauth/consent", answered)
                page = ctx.new_page()
                page.set_default_timeout(60000)
                page.errors, page.back = [], back
                page.on("pageerror", lambda e: page.errors.append(str(e)))
                page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
                return page

            def link():
                v = secrets.token_urlsafe(48)
                ch = base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()
                q = {"response_type": "code", "client_id": CLIENT, "redirect_uri": CALLBACK, "code_challenge": ch, "code_challenge_method": "S256",
                     "state": "made-up-state", "resource": app.base + "/mcp", "scope": "rightprice"}
                return f"{app.base}/oauth/authorize?{urllib.parse.urlencode(q)}"

            for label, size in sizes:
                page = person(bea, size)
                page.goto(link())
                page.wait_for_selector("button[value=allow]")
                wide = page.evaluate("() => document.documentElement.scrollWidth - innerWidth")
                txt = page.inner_text("main")
                if shots:
                    page.screenshot(path=os.path.join(shots, f"consent-{label}.png"), full_page=True)
                buttons = page.locator("button[value=allow]").is_visible() and page.locator("button[value=deny]").is_visible()
                check(f"Claude sign-in page: \"Allow Claude?\" on {'a computer' if label == 'desktop' else 'an iPhone 13'} names the person, "
                      "the role, the app and where it sends back, with Allow and Deny; nothing sideways, no error",
                      "Bea Buyer" in txt and "Buyer:" in txt and "claude.ai" in txt and "Allow" in txt and buttons and wide <= 1 and not page.errors,
                      f"{wide} px {page.errors[:3]} {txt[:160]!r}")
                warn = page.evaluate("""() => { const w = document.querySelector('.cc-warn'), f = document.querySelector('form.cc-actions');
                    if (!w || !f) return null;
                    const s = getComputedStyle(w);
                    return {text: w.textContent, above: w.getBoundingClientRect().bottom <= f.getBoundingClientRect().top,
                            boxed: s.backgroundColor !== 'rgba(0, 0, 0, 0)' && parseFloat(s.borderLeftWidth) >= 4}; }""")
                check(f"Claude sign-in page: on {'a computer' if label == 'desktop' else 'an iPhone 13'} the warning to allow only a "
                      "connection started just now stands out, above the Allow and Deny buttons",
                      bool(warn) and "Only allow this if you started connecting RightPrice in Claude just now." in warn["text"]
                      and warn["above"] and warn["boxed"], str(warn)[:200])
                page.click("button[value=allow]")
                page.wait_for_function("() => document.body && /back in Claude/.test(document.body.textContent)")
                q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(page.back[-1] if page.back else "").query))
                check(f"Claude sign-in page: Allow ({label}) sends the person back to Claude's callback with a code, the state and iss",
                      q.get("code", "").startswith("rpc_cd_") and q.get("state") == "made-up-state" and q.get("iss") == app.base, str(page.back[-1:]))
                page.context.close()

            for label, size in sizes:
                page = person(bea, size)
                page.goto(f"{app.base}/?at={time.time()}#connections")
                page.wait_for_function(READY, arg=".main")
                page.wait_for_selector(".cn-item")
                page.wait_for_timeout(300)
                wide = page.evaluate("() => document.documentElement.scrollWidth - innerWidth")
                txt = page.inner_text(".main")
                if shots:
                    page.screenshot(path=os.path.join(shots, f"connections-{label}.png"), full_page=True)
                check(f"Claude connections on {'a computer' if label == 'desktop' else 'an iPhone 13'}: the person's connections with "
                      "when each was allowed and last used, and Withdraw; nothing sideways, no error",
                      "Claude connections" in txt and page.locator(".cn-item").count() == 2 and "Allowed" in txt and "last used" in txt.lower()          # a heading on a computer (13 Dec 2026), words on a phone
                      and page.locator(".cn-out").first.is_visible() and wide <= 1 and not page.errors and "Everyone else" not in txt,
                      f"{wide} px {page.locator('.cn-item').count()} rows {page.locator('.cn-out').first.is_visible()} {page.errors[:3]} {txt[:200]!r}")
                page.context.close()

            page = person(bea, sizes[0][1])
            page.goto(f"{app.base}/?at={time.time()}#dashboard")
            page.wait_for_function("() => typeof RPA !== 'undefined' && !!RPA.me")
            page.click("#avatar")
            page.wait_for_selector(".flyout:not([hidden])")
            page.get_by_role("button", name="Claude connections").click()
            page.wait_for_selector(".cn-item")
            before = page.locator(".cn-item").count()
            page.locator(".cn-out").first.click()
            page.get_by_role("button", name="Withdraw", exact=True).last.click()
            page.wait_for_function(f"() => document.querySelectorAll('.cn-item').length === {before - 1}")
            left = len(app.api("/api/connections", who=bea)["connections"])
            check("Claude connections: the account menu leads there; Withdraw asks first, then the connection leaves the list and the server",
                  before == 2 and left == 1 and not page.errors, f"{before} {left} {page.errors[:3]}")
            page.context.close()

            page = person(admin, sizes[0][1])
            page.goto(f"{app.base}/?at={time.time()}#connections")
            page.wait_for_function(READY, arg=".main")
            txt = page.inner_text(".main")
            if shots:
                page.screenshot(path=os.path.join(shots, "connections-admin-desktop.png"), full_page=True)
            # whom each works as by name, the e-mail in its hover (GP, 13 Dec 2026: names, not e-mails; /api/connections sends
            # email_name beside the e-mail, which stays)
            hover = page.locator(".cn-item .bywho").evaluate_all("els => els.map(e => [e.textContent, e.title])")
            check("Claude connections: an admin sees everyone's, with whom each works as by name, the e-mail in its hover",
                  "Everyone else" in txt and "Bea Buyer" in txt and bea not in txt and ["Bea Buyer", bea] in hover and not page.errors,
                  f"{hover} {txt[:300]!r}")
            page.context.close()
            # the name only beside an e-mail this person already sees: an admin every one, Bea only her own
            seen_a, seen_b = app.api("/api/connections", who=admin)["connections"], app.api("/api/connections", who=bea)["connections"]
            check("Claude connections: the server sends the name beside the e-mail (kept), only for the connections the person sees",
                  any(r["email"] == bea and r.get("email_name") == "Bea Buyer" for r in seen_a)
                  and seen_b and all(r["email"] == bea and r["mine"] and r.get("email_name") == "Bea Buyer" for r in seen_b),
                  f"{[(r['email'], r.get('email_name')) for r in seen_a]} {[(r['email'], r.get('email_name')) for r in seen_b]}")
            browser.close()
    finally:
        app.stop()


if __name__ == "__main__":
    serve()
