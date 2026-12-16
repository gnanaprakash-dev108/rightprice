"""check_browser.py's section "speed" (track 5, 10 Dec 2026), called with one line: what the pages ask for on their own,
and what the service worker keeps. Its own app on an empty data folder (no real data); the costings are held "being
worked out" by the check (page.route answers /api/costs and /api/costs/status with ready false), so the looks run
whatever the background work does. `cb` is check_browser itself (its App, DESK, INIT, IGNORE, DRAWN).

1. Home while the costings are being worked out: in 20 s the whole list (/api/costs) is asked once (the shell's start),
   the small status (/api/costs/status) instead, and the alerts once (Home shows the shell's: no ask of its own);
   Right cost's list then: the rows at once and again after 8 s (marked as the page's own look, X-RP-Poll), no more in 20 s.
2. The service worker: the Poppins files, Latin and Latin Extended, kept at install; of 230 API answers the newest 200
   kept and the oldest gone; a look of the page's own (X-RP-Poll) never kept; offline, a kept answer still answers,
   marked with the time it was kept.
3. The start (13 Dec 2026, "Loading RightPrice…" that stayed): a new version's worker registered while a page of the app is
   open waits (it never takes over a page mid-load, which cut the scripts the worker before it was answering); and when the
   shared script (web/pages/common.js) does not come, the loading screen becomes one line with Reload, which opens the app."""
import json
import time
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables

HELD = {"ready": False, "updating": True}


def _held(route):
    """/api/costs as the server answers it, but still being worked out."""
    res = route.fetch()
    d = res.json()
    d.update(HELD)
    route.fulfill(status=200, content_type="application/json", body=json.dumps(d))


def looks(browser, app, check, cb):
    ctx = browser.new_context(viewport=cb.DESK, service_workers="block")          # the worker would fetch past page.route
    ctx.add_init_script(cb.INIT)
    page = ctx.new_page()
    page.set_default_timeout(60000)
    page.errors, asked = [], []
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in cb.IGNORE) else None)
    page.on("request", lambda r: asked.append((time.time(), r.url.split("://", 1)[1].split("/", 1)[1].split("?")[0], r.headers.get("x-rp-poll"))))
    page.route("**/api/costs", _held)
    page.route("**/api/costs/status", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(HELD)))
    t0 = time.time()
    page.goto(f"{app.base}/?at={t0}#dashboard")
    page.wait_for_function(cb.DRAWN, arg=".pgbox > .pg", timeout=60000)
    page.wait_for_timeout(max(0, 20000 - int((time.time() - t0) * 1000)))
    count = lambda path, since: [a for a in asked if a[1] == path and a[0] >= since]
    home = {p: len(count(p, t0)) for p in ("api/costs", "api/costs/status", "api/alerts")}
    check("Speed: Home while the costings are worked out asks for the whole list once (the start), then only the small status "
          "(after 8 s), and the alerts once (Home shows the shell's, no ask of its own), in 20 s",
          home == {"api/costs": 1, "api/costs/status": 1, "api/alerts": 1} and not page.errors, f"{home} {page.errors[:3]}")
    t1 = time.time()
    page.evaluate("location.hash = '#rightcost'")
    page.wait_for_timeout(20000)
    rc = count("api/costs", t1)
    check("Speed: Right cost's list while the costings are worked out reads the rows at once and again after 8 s (marked as the "
          "page's own look, X-RP-Poll, which the service worker never keeps), no more in 20 s; the status is not asked there",
          len(rc) == 2 and rc[0][2] is None and rc[1][2] == "1" and 6 <= rc[1][0] - rc[0][0] <= 12 and not count("api/costs/status", t1 + 1)
          and not page.errors, f"{[(round(a[0] - t1, 1), a[2]) for a in rc]} {page.errors[:3]}")
    ctx.close()


def worker(browser, app, check, cb):
    ctx = browser.new_context(viewport=cb.DESK)
    ctx.add_init_script(cb.INIT)
    page = ctx.new_page()
    page.set_default_timeout(60000)
    page.goto(f"{app.base}/?at={time.time()}#dashboard")
    page.wait_for_function(cb.DRAWN, arg=".pgbox > .pg", timeout=60000)
    page.evaluate("() => navigator.serviceWorker.ready.then(() => true)")
    if not page.evaluate("() => !!navigator.serviceWorker.controller"):
        page.reload()
        page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=60000)
    got = page.evaluate("""async () => {
        const names = await caches.keys(), shell = names.find(k => k.startsWith('rp-shell-')), api = names.find(k => k.startsWith('rp-api-'));
        const fonts = (await (await caches.open(shell)).keys()).map(r => new URL(r.url).pathname).filter(p => p.startsWith('/fonts/')).sort();
        for (let i = 0; i < 230; i++) await fetch('/api/costs/status?n=' + i);
        await fetch('/api/costs/status?n=poll', { headers: { 'X-RP-Poll': '1' } });
        let kept = [];
        for (let t = 0; t < 40; t++) {          // the worker trims after each answer is kept: until it has
          await new Promise(r => setTimeout(r, 250));
          kept = (await (await caches.open(api)).keys()).map(r => new URL(r.url).search);
          if (kept.length <= 200 && kept.includes('?n=229')) break;
        }
        return { fonts, total: kept.length, newest: kept.includes('?n=229'), oldest: kept.includes('?n=0'), cut: kept.includes('?n=29'),
                 poll: kept.includes('?n=poll') }; }""")
    ctx.set_offline(True)
    off = page.evaluate("""async () => { try { const r = await fetch('/api/costs/status?n=229'); return r.status + ' ' + (r.headers.get('X-RP-Saved') ? 'saved' : 'network'); }
        catch (e) { return 'failed'; } }""")
    ctx.set_offline(False)
    want = sorted(f"/fonts/poppins-latin{x}-{w}.woff2" for w in (400, 500, 600, 700) for x in ("", "-ext"))
    check("Speed: the service worker keeps the eight Poppins files (Latin and Latin Extended) at install; of 230 API answers the newest "
          "200 in all are kept and the oldest go; a look of the page's own (X-RP-Poll) is never kept; offline a kept answer answers, "
          "marked with the time it was kept",
          got["fonts"] == want and got["total"] <= 200 and got["newest"] and not got["oldest"] and not got["cut"] and not got["poll"]
          and off == "200 saved", f"{got} offline {off}")
    ctx.close()


def waits(browser, app, check, cb):
    """3a. A worker of another version, registered while the app is open on this one, waits: the page keeps its worker."""
    ctx = browser.new_context(viewport=cb.DESK)
    ctx.add_init_script(cb.INIT)
    page = ctx.new_page()
    page.set_default_timeout(60000)
    page.goto(f"{app.base}/?at={time.time()}#dashboard")
    page.wait_for_function(cb.DRAWN, arg=".pgbox > .pg", timeout=60000)
    page.evaluate("() => navigator.serviceWorker.ready.then(() => true)")
    if not page.evaluate("() => !!navigator.serviceWorker.controller"):
        page.reload()
        page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=60000)
    got = page.evaluate("""async () => {
        const was = navigator.serviceWorker.controller.scriptURL;
        const reg = await navigator.serviceWorker.register('/sw.js?v=check-next-version', { scope: '/' });
        for (let t = 0; t < 120 && !reg.waiting && !(reg.active && reg.active.scriptURL.endsWith('check-next-version')); t++)
          await new Promise(r => setTimeout(r, 250));
        await new Promise(r => setTimeout(r, 1000));
        return { kept: navigator.serviceWorker.controller.scriptURL === was, waiting: !!reg.waiting && reg.waiting.scriptURL.endsWith('check-next-version') }; }""")
    check("Speed: a new version's service worker, installed while a page of the app is open, waits and never takes over that page "
          "(taking over mid-load cut the scripts the worker before it was answering: \"Loading RightPrice…\" stayed)",
          got["kept"] and got["waiting"], str(got))
    ctx.close()


def boot_net(browser, app, check, cb, script="pages/common.js", said="the shared script"):
    """3b. A script of the start not come (the shared script; the shell's own, rightcost.js): one line with Reload in place of
    the loading screen; Reload then opens the app."""
    ctx = browser.new_context(viewport=cb.DESK, service_workers="block")          # the worker would fetch past page.route
    ctx.add_init_script(cb.INIT)
    page = ctx.new_page()
    page.set_default_timeout(60000)
    asked = []
    page.route(f"**/{script}*", lambda r: (asked.append(1), r.abort()))
    page.goto(f"{app.base}/?at={time.time()}#dashboard")
    shown = cb.until(page, "() => !!document.querySelector('#main > .bootfail')", timeout=40000)
    line = page.evaluate("""() => { const b = document.querySelector('#main > .bootfail'); if (!b) return null;
        const btn = b.querySelector('button'), cs = getComputedStyle(b), bs = btn && getComputedStyle(btn);
        return { text: b.innerText.replace(/\\s+/g, ' ').trim(), buttons: b.querySelectorAll('button').length, boot: !!document.querySelector('#main .boot'),
                 size: cs.fontSize, radius: bs && bs.borderRadius, bg: bs && bs.backgroundColor, oneLine: (r => Math.abs(r(b.firstElementChild) - r(btn)) < 4)(e => { const q = e.getBoundingClientRect(); return q.top + q.height / 2; }) }; }""")
    good = bool(shown and len(asked) == 2 and line and line["text"] == "RightPrice did not finish loading. Reload" and line["buttons"] == 1 and not line["boot"]
                and line["size"] == "14px" and line["radius"] == "8px" and line["bg"] == "rgb(43, 185, 189)" and line["oneLine"])
    page.unroute(f"**/{script}*")
    if shown:
        page.click("#main > .bootfail button")
    opened = cb.until(page, cb.DRAWN, arg=".pgbox > .pg", timeout=60000) and page.evaluate("() => !!(window.RP && RP.kit) && !document.querySelector('.bootfail')")
    check(f"Speed: when {said} does not come, the page reloads once by itself (GP, 16 Dec 2026) and, failing again, the loading screen "
          "becomes one line, \"RightPrice did not finish loading.\" with Reload (body 14 px, the aqua button, radius 8), never the loading "
          "screen for ever; Reload then opens the app",
          good and opened, f"{line} asked {len(asked)} opened {opened}")
    ctx.close()
    # cut off once only (as Chromium now and then aborts a script): the one reload by itself opens the app, no line shown
    ctx = browser.new_context(viewport=cb.DESK, service_workers="block")
    ctx.add_init_script(cb.INIT)
    page = ctx.new_page()
    page.set_default_timeout(60000)
    once = []
    page.route(f"**/{script}*", lambda r: (once.append(1), r.abort()) if not once else r.continue_())
    page.goto(f"{app.base}/?at={time.time()}#dashboard")
    opened = cb.until(page, cb.DRAWN, arg=".pgbox > .pg", timeout=60000) and page.evaluate(
        "() => !!(window.RP && RP.kit) && !document.querySelector('.bootfail') && !sessionStorage.getItem('rp-boot-retry')")
    check(f"Speed: when {said} is cut off once only, the page reloads once by itself and opens, with no line shown and nothing kept "
          "for the next start", opened and len(once) == 1, f"opened {opened} cut {len(once)}")
    ctx.close()


def run(data, check, cb):
    from playwright.sync_api import sync_playwright
    app = cb.App(data)
    try:
        with sync_playwright() as p:
            browser = rp_ui.launch(p)
            looks(browser, app, check, cb)
            worker(browser, app, check, cb)
            waits(browser, app, check, cb)
            boot_net(browser, app, check, cb)
            boot_net(browser, app, check, cb, "rightcost.js", "the shell's own script (rightcost.js)")
            browser.close()
    finally:
        app.stop()
