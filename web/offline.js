/* Offline and the service worker (package C, 30 Nov 2026). Loaded first, before every other script of the shell.
   - registers web/sw.js (with the deployed version the server writes into <html data-v>), which keeps the app and the
     last answers seen so the app opens and shows them with no connection;
   - every request of the pages goes through fetch here: an answer the worker gave from its copy shows
     "You're offline – showing data from <time>" with Retry; a request that cannot reach the server at all says so in
     words (a change "needs a connection, nothing was changed"), never the browser's "Failed to fetch";
   - the kept answers are one person's: when another person signs in on this browser, or at Log out, they are deleted.
   Seen outside: RPOffline (forget, saved, online). Plain JavaScript, no build step. */
"use strict";
// the safety net of the start (13 Dec 2026): when a script of the shell did not load (cut off, refused, a network error) or
// failed as it ran, the app cannot start and "Loading RightPrice…" would stay for ever. Once every script has had its turn
// (DOMContentLoaded), or after BOOT_LIMIT if they never all arrive, the page reloads once by itself (GP, 16 Dec 2026), and if
// the start fails again the loading screen becomes one line with Reload; a shell
// that has drawn is left as it is. Here, in the first script, because an inline script would be outside the stricter CSP.
(function () {
  const BOOT_LIMIT = 60000;
  let broken = false, started = false;          // started: DOMContentLoaded seen (the deferred scripts run before it, readyState "interactive")
  const ours = src => { try { return new URL(src, location.href).origin === location.origin; } catch (e) { return false; } };
  addEventListener("error", e => {
    if (started) return;          // after the start: a page's own error, not the start's
    const t = e.target;
    if (t && t.tagName === "SCRIPT" ? ours(t.src) : e.filename && ours(e.filename)) broken = true;
  }, true);
  // one reload by itself first (GP, 16 Dec 2026): a script cut off by the browser (about 1 load in 500) comes on the second
  // try; only when the start fails again within RETRY_WINDOW does the line with Reload show
  const RETRY_KEY = "rp-boot-retry", RETRY_WINDOW = 180000;      // more than BOOT_LIMIT + a slow second load: never a second reload by itself
  const retried = () => { try { const at = Number(sessionStorage.getItem(RETRY_KEY)); return at > 0 && Date.now() - at < RETRY_WINDOW; } catch (e) { return true; } };
  function failed() {
    const boot = document.querySelector("#main > .boot");
    if (!boot) return;          // the shell has drawn
    if (!retried()) {
      try { sessionStorage.setItem(RETRY_KEY, String(Date.now())); location.reload(); return; } catch (e) { /* no storage: the line */ }
    }
    const line = document.createElement("div"), words = document.createElement("span"), again = document.createElement("button");
    line.className = "bootfail"; line.setAttribute("role", "alert");
    words.textContent = "RightPrice did not finish loading.";
    again.type = "button"; again.textContent = "Reload";
    again.addEventListener("click", () => location.reload());
    line.append(words, again);
    boot.replaceWith(line);
  }
  const limit = setTimeout(failed, BOOT_LIMIT);
  document.addEventListener("DOMContentLoaded", () => {
    started = true;
    clearTimeout(limit);
    // after the other scripts' own DOMContentLoaded work: the shell's state then
    setTimeout(() => {
      if (broken || !(window.RP && window.RP.kit)) failed();
      else try { sessionStorage.removeItem(RETRY_KEY); } catch (e) { /* private window */ }     // started: a later failure may retry again
    }, 0);
  });
})();
window.RPOffline = (function () {
  const bar = () => document.getElementById("offline");
  // "09 Dec 26 9:05 PM", India time, as every page writes a time (FE-Kit's when)
  const when = iso => { const k = window.RP && window.RP.kit; return !k || isNaN(new Date(iso)) ? "your last visit" : k.when(iso); };
  let oldest = null;          // the oldest kept answer on the screen now: what "showing data from" names

  let missing = false;          // a request of this page found nothing kept: the bar names no time
  // a new page: what the bar said was the last page's; until this one shows a kept answer it says only "You're offline"
  addEventListener("hashchange", () => { missing = false; oldest = null; if (off && navigator.onLine === false) show("You're offline", "Retry"); });
  function show(words, button, action) {
    const b = bar(); if (!b) return;
    b.replaceChildren();
    const t = document.createElement("span"); t.textContent = words; b.append(t);
    if (button) {
      const r = document.createElement("button"); r.type = "button"; r.textContent = button;
      r.addEventListener("click", action || (() => location.reload())); b.append(r);
    }
    b.hidden = false;
    document.body.classList.add("is-offline");
    document.body.style.setProperty("--offbar-h", b.offsetHeight + "px");          // what sits at the foot of the page goes above it
  }
  let off = false;          // showing kept answers, or no connection: a change cannot be made
  function hide() { const b = bar(); if (b) b.hidden = true; document.body.classList.remove("is-offline"); oldest = null; off = false; out = false; }
  function saved(iso) {
    off = true;
    if (!oldest || (iso && iso < oldest)) oldest = iso || oldest;
    show(missing ? "You're offline" : `You're offline – showing data from ${when(oldest)}`, "Retry");
  }
  function offline() { off = true; show(oldest && !missing ? `You're offline – showing data from ${when(oldest)}` : "You're offline", "Retry"); }

  // ---------------------------------------------------------------- the sign-in ended (Azure's session lapsed)
  const SIGNED_OUT = "Your sign-in has ended. Sign in again to see current figures.";
  let out = false;
  function signedOut() {
    if (out) return; out = true;
    show(SIGNED_OUT, "Sign in", signIn);
  }
  function signIn() {
    // Azure's sign-in comes back to "/": the page the person was on is kept for this tab, and opened again on return
    try { sessionStorage.setItem("rp-return", JSON.stringify({ hash: location.hash, at: Date.now() })); } catch (e) { /* private window */ }
    location.reload();
  }
  // back from signing in at "/": the page the person was on (within 15 minutes), before the shell reads the address
  try {
    const back = JSON.parse(sessionStorage.getItem("rp-return") || "null"); sessionStorage.removeItem("rp-return");
    if (back && back.hash && /^#[^<>"'\s]*$/.test(back.hash) && !location.hash && Date.now() - back.at < 15 * 60 * 1000)
      history.replaceState(history.state, "", location.pathname + location.search + back.hash);
  } catch (e) { /* nothing kept */ }
  // a request the sign-in stopped needs no second message: the bar says it
  addEventListener("unhandledrejection", e => { if (e.reason && e.reason.name === "SignedOut") e.preventDefault(); });

  // ---------------------------------------------------------------- every request of the pages
  const plain = window.fetch.bind(window);
  // what this page read before the worker took charge of it (a first visit): asked for again once it has, so it is kept
  const seenBefore = new Set();
  const methodOf = (input, init) => String((init && init.method) || (input && typeof input === "object" && input.method) || "GET").toUpperCase();
  const urlOf = input => { try { return new URL(typeof input === "string" ? input : input.url, location.href); } catch (e) { return null; } };
  window.fetch = async function (input, init) {
    const method = methodOf(input, init), url = urlOf(input), ours = url && url.origin === location.origin;
    let res;
    // the app's own API calls see Azure's sign-in redirect as such (opaqueredirect), not as a failed fetch
    const api = ours && url.pathname.startsWith("/api/");
    try { res = await plain(input, api && !(init && init.redirect) ? Object.assign({}, init, { redirect: "manual" }) : init); }
    catch (err) {
      if (!ours || (err && err.name === "AbortError")) throw err;
      // the server could not be reached at all (no connection, or it is down): said in words
      if (navigator.onLine === false) { if (method === "GET" && url.pathname.startsWith("/api/")) missing = true; offline(); }
      throw new Error(method !== "GET" && method !== "HEAD"
        ? (navigator.onLine === false ? (/^\/api\/(list|cost|compare|pack)(\/|$)/.test(url.pathname) ? "You're offline: working this out needs a connection. Try again when you're back online."
          : "You're offline: this needs a connection. Nothing was changed; try again when you're back online.")
          : "RightPrice could not be reached: nothing was changed. Check the connection and try again.")
        : (navigator.onLine === false ? "You're offline, and this has not been opened on this phone or computer before. Try again when you're back online."
          : "RightPrice could not be reached. Check the connection and try again."));
    }
    if (ours && method === "GET" && url.pathname.startsWith("/api/") && !(navigator.serviceWorker && navigator.serviceWorker.controller)) seenBefore.add(url.href);
    if (api && (res.type === "opaqueredirect" || res.headers.get("X-RP-Signed-Out") !== null)) {
      // Azure's sign-in answered instead of RightPrice (the session lapsed): the bar says so, with one button that signs in
      // again and comes back to this page; the request fails with these words, never "Unexpected end of JSON input"
      signedOut();
      const err = new Error(SIGNED_OUT); err.name = "SignedOut"; throw err;
    }
    if (ours && url.pathname.startsWith("/api/")) {
      const kept = res.headers.get("X-RP-Saved");
      if (kept !== null) saved(kept);
      else if (res.ok && bar() && !bar().hidden && navigator.onLine !== false) hide();
      if (kept === null && res.ok && url.pathname === "/api/me") res.clone().json().then(whoIsIt).catch(() => null);
    }
    return res;
  };

  // ---------------------------------------------------------------- one person's answers
  function forget() {
    try { if (navigator.serviceWorker && navigator.serviceWorker.controller) navigator.serviceWorker.controller.postMessage({ type: "forget-data" }); } catch (e) { /* no worker */ }
    try { if (window.caches) caches.keys().then(keys => keys.filter(k => k.startsWith("rp-api-")).forEach(k => caches.delete(k))); } catch (e) { /* no caches here */ }
  }
  function whoIsIt(me) {
    const who = String((me && (me.email || me.name)) || (me && me.signed_in ? "signed in" : "nobody")).toLowerCase();
    let before = null; try { before = localStorage.getItem("rp-sw-who"); } catch (e) { /* private window */ }
    if (before !== null && before !== who) forget();
    try { localStorage.setItem("rp-sw-who", who); } catch (e) { /* private window */ }
  }
  // Log out (the profile menu's button, or a link to it): the kept answers go first
  document.addEventListener("click", e => { const a = e.target.closest && e.target.closest('a[href^="/.auth/logout"], [data-logout]'); if (a) forget(); }, true);

  addEventListener("offline", offline);
  addEventListener("online", () => { off = false; if (!bar() || bar().hidden) return; show("You're back online", "Refresh"); });

  // ---------------------------------------------------------------- offline, a change is refused at the first tap
  // (Edit, Add, Save, Delete, Upload ... anywhere in the app): it says so at once, before any field opens; nothing is changed
  const CHANGE = /^(edit|add|save|delete|remove|upload|apply|import|rename|merge|approve|replace|bring in|choose (a )?file)\b/i;
  let back = 0;
  document.addEventListener("click", e => {
    if (!off && navigator.onLine !== false) return;
    const b = e.target.closest && e.target.closest('button, [role="button"], input[type="file"], label.btn');
    if (!b || b.closest("#offline, #rail, #flyout")) return;
    const words = (b.getAttribute("aria-label") || b.textContent || "").trim();
    if (!b.matches('input[type="file"]') && !CHANGE.test(words)) return;
    e.preventDefault(); e.stopImmediatePropagation();
    const was = bar() && !bar().hidden ? bar().firstChild && bar().firstChild.textContent : null;
    show("You're offline: this change needs a connection. Nothing was changed.", "Retry");
    clearTimeout(back); back = setTimeout(() => { if (off && was) show(was, "Retry"); }, 5000);
  }, true);

  // ---------------------------------------------------------------- the worker
  const version = document.documentElement.dataset.v;
  if (version && "serviceWorker" in navigator && window.isSecureContext) {
    // a notification clicked while this page could not be moved by the worker (web/sw.js notificationclick): go to its address
    navigator.serviceWorker.addEventListener("message", e => {
      const m = e.data || {};
      if (m.type !== "open" || !m.url) return;
      let u; try { u = new URL(m.url, location.href); } catch (err) { return; }
      if (u.origin !== location.origin) return;
      if (u.pathname === location.pathname && u.search === location.search) location.hash = u.hash;
      else location.href = u.href;
    });
    addEventListener("load", () => {
      navigator.serviceWorker.register("/sw.js?v=" + encodeURIComponent(version), { scope: "/" }).catch(() => { /* the app works without it */ });
      // the app opened: a push subscription made with a server key that has since changed is made again (web/sw.js "push-check", I7)
      navigator.serviceWorker.ready.then(reg => { if (reg.active) reg.active.postMessage({ type: "push-check" }); }).catch(() => null);
      navigator.serviceWorker.addEventListener("controllerchange", () => {
        // through the worker now: kept; the answer read to its end, so one it never keeps (no-store, e.g. the unread messages) ends too
        for (const href of seenBefore) plain(href, { credentials: "same-origin" }).then(r => r.arrayBuffer()).catch(() => null);
        seenBefore.clear();
      });
    });
  }
  return { forget, saved, offline, online: hide, signIn };
})();
