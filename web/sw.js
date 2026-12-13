/* RightPrice offline (package C, 30 Nov 2026): the service worker of the app added to a phone's home screen.
   Registered by web/offline.js as /sw.js?v=<version>; the version is the deployed code's (server.py index()), so every
   deploy is a new worker whose install starts new caches and whose activate removes the old ones. It takes over once no
   page of the app is open on the worker before it (no skipWaiting: see install).

   What it does, for requests of the app's own pages only:
   - the page itself (/ and its addresses): network first; offline, the copy saved at the last visit
   - scripts and stylesheets with ?v= in the address (the server stamps each with its file's time, so an address never
     changes its content): from the saved copy, else the network; fonts and icons the same, within this version; the
     libraries of /vendor/ (Web Awesome, AG Grid: the folder carries the version, dec11 C8) the same. The page hands this
     worker the /vendor/ and /icons/ addresses it loaded on every load ("keep", from web/pages/wa-kit.js): Web Awesome's
     files come by import(), so they are not in the page's HTML, and a first visit loads them before this worker runs
   - GET /api/... answers: network first, and each good answer kept; offline, the kept answer, marked with the time it
     was kept (header X-RP-Saved) so the page can say "showing data from <time>"
   - a list's further page (offset above 0, the table tool's paging: web/pages/grid.js): the network only, never kept
     and never answered from a kept copy (an older page added under fresh rows would repeat or skip rows); of a list's
     first pages (asked with a search, a sort or a filter) only the latest MAX_LISTS are kept (part F3-B, the 4th review
     of F3-A)
   - a request the page makes on its own on a timer (header X-RP-Poll, web/rightcost.js POLL: the costings looked at while
     they are worked out, the alerts' count, Right cost's steps): network first, never kept (a copy of the whole list
     written to the phone's storage every few seconds, track 5, 10 Dec 2026); offline, the kept answer as any other
   - every kept API answer counts towards MAX_API: past it the oldest go (a fabric's or a mill's page asked once each is
     no longer kept until the next deploy)
   Never touched: anything but GET (saving, uploads, sign-in), /mcp (the AI assistant), /.auth (Azure's sign-in),
   /classic and /rightcost (redirects), downloads, a request carrying an Authorization header, another site.
   An answer that is not a plain 200 from this site (a redirect to sign in, an error, a refusal) is never kept.
   The kept API answers are one person's: web/offline.js deletes them when another person signs in on this browser,
   and at Log out. */
"use strict";
const VERSION = new URL(self.location.href).searchParams.get("v") || "0";
const SHELL = "rp-shell-" + VERSION, API = "rp-api-" + VERSION;

const never = url => url.origin !== self.location.origin || /^\/(mcp|\.auth|classic)(\/|$)/.test(url.pathname) || url.pathname === "/rightcost"
  || /\/download(\/|$)/.test(url.pathname) || url.pathname === "/sw.js";

// on install: the page and every script and stylesheet it names, so the app opens offline after one visit
self.addEventListener("install", event => {
  event.waitUntil((async () => {
    const cache = await caches.open(SHELL);
    try {
      const res = await fetch("/", { credentials: "same-origin", cache: "no-store" });
      if (res.ok && !res.redirected) {
        const html = await res.clone().text();
        await cache.put("/", res);
        const assets = [...html.matchAll(/(?:src|href)="([^"#:]+\?v=[^"]+)"/g)].map(m => "/" + m[1].replace(/^\//, ""));
        // every weight the pages use, Latin and Latin Extended (web/fonts.css: a name with ā, ś or ’ needs the second)
        assets.push("/manifest.webmanifest", ...[400, 500, 600, 700].flatMap(w => [`/fonts/poppins-latin-${w}.woff2`, `/fonts/poppins-latin-ext-${w}.woff2`]), "/icons/icon-192.png");
        await Promise.all([...new Set(assets)].map(a => fetch(a, { credentials: "same-origin" }).then(r => r.ok && !r.redirected && (!a.includes("?v=") || /immutable/i.test(r.headers.get("Cache-Control") || "")) ? cache.put(a, r) : null).catch(() => null)));
      }
    } catch (e) { /* offline at install: the next visit fills the cache */ }
    // no skipWaiting (13 Dec 2026, the "Loading RightPrice…" stall): a worker that took over at once made the one it
    // replaced redundant, and the browser cut the requests that one was still answering for a page being opened (its
    // scripts: net::ERR_ABORTED, and the page stayed on "Loading RightPrice…"). A new version now waits until no page of the
    // app is open on the old one; meanwhile the old worker serves the new page as before (the page from the network, each
    // new ?v= file from the network). A first visit has no worker to wait for: this one starts at once, as before.
  })());
});

// on activate: the caches of earlier versions go
self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    for (const k of await caches.keys()) if (k.startsWith("rp-") && k !== SHELL && k !== API) await caches.delete(k);
    await self.clients.claim();
  })());
});

const MAX_LISTS = 40, MAX_API = 200;
const offsetOf = url => Number(url.searchParams.get("offset") || 0);
// the big lists' addresses (RP.grid.server in web/pages/purchases-*.js, web/pages/suppliers.js and web/pages/all-uploads.js;
// a check keeps this in step): only their answers count as lists, kept the latest MAX_LISTS (another answer with a limit, the
// change record's say, is kept as any other)
const LIST_PATHS = ["/api/groups", "/api/purchases/lines", "/api/suppliers", "/api/fab-library/search", "/api/uploads", "/api/purchases/orders"];
const isList = url => LIST_PATHS.includes(url.pathname);

const keepable = res => res && res.ok && res.status === 200 && res.type === "basic" && !res.redirected
  && !/no-store/i.test(res.headers.get("Cache-Control") || "");

function marked(res, savedAt) {
  // the kept answer, with the time it was kept, for the page's "showing data from <time>"
  const headers = new Headers(res.headers);
  headers.set("X-RP-Saved", savedAt || res.headers.get("Date") || "");
  return new Response(res.body, { status: res.status, statusText: res.statusText, headers });
}

async function networkFirst(req, cacheName, key, keep = true) {
  const cache = await caches.open(cacheName);
  try {
    // an API answer that is a redirect is Azure's sign-in (the session lapsed): said as 401, never "offline" from the cache
    const res = await fetch(req, req.mode === "navigate" ? undefined : { redirect: "manual" });
    if (res.type === "opaqueredirect" && req.mode !== "navigate")
      return new Response("", { status: 401, statusText: "Sign in again", headers: { "X-RP-Signed-Out": "1" } });
    if (keep && keepable(res)) {
      const copy = res.clone(), headers = new Headers(copy.headers);
      headers.set("X-RP-Saved", new Date().toISOString());
      // kept with its time; a body read once here, so the page's answer is the network's own
      const put = cache.put(key || req, new Response(await copy.blob(), { status: 200, statusText: copy.statusText, headers })).catch(() => null);
      if (cacheName === API) put.then(trimApi);
    }
    return res;
  } catch (err) {
    const hit = await cache.match(key || req);
    if (hit) return marked(hit, hit.headers.get("X-RP-Saved"));
    throw err;
  }
}

// a list's further page: the network's answer only (a lapsed sign-in said as 401, as above)
async function networkOnly(req) {
  const res = await fetch(req, { redirect: "manual", cache: "no-store" });
  if (res.type === "opaqueredirect") return new Response("", { status: 401, statusText: "Sign in again", headers: { "X-RP-Signed-Out": "1" } });
  return res;
}

// the API answers kept: the latest MAX_LISTS of the lists, and the latest MAX_API in all (a cache's keys come oldest first; an
// answer kept again moves to the end). One trim at a time; answers kept meanwhile are trimmed by one more pass
let trimming = null, trimAgain = false;
function trimApi() {
  if (trimming) { trimAgain = true; return trimming; }          // one going: it trims once more when it ends
  trimming = (async () => {
    do {
      trimAgain = false;
      try {
        const cache = await caches.open(API), keys = await cache.keys(), lists = keys.filter(r => isList(new URL(r.url)));
        const gone = new Set(lists.slice(0, Math.max(0, lists.length - MAX_LISTS)));
        const rest = keys.filter(r => !gone.has(r));
        for (const r of rest.slice(0, Math.max(0, rest.length - MAX_API))) gone.add(r);
        for (const r of gone) await cache.delete(r);
      } catch (e) { /* kept as they are */ }
    } while (trimAgain);
    trimming = null;
  })();
  return trimming;
}

async function savedFirst(req) {
  const cache = await caches.open(SHELL);
  const hit = await cache.match(req);
  if (hit) return hit;
  const res = await fetch(req);
  // a script or stylesheet kept only when the server says its address never changes (immutable: the ?v= is its content's
  // stamp); fonts, icons and the manifest as before. A file answered during a deploy under a stamp it does not match
  // (no-cache) is never pinned under that stamp
  const url = new URL(req.url), stamped = url.searchParams.has("v");
  if (keepable(res) && (!stamped || /immutable/i.test(res.headers.get("Cache-Control") || ""))) cache.put(req, res.clone()).catch(() => null);
  return res;
}

self.addEventListener("fetch", event => {
  const req = event.request, url = new URL(req.url);
  if (req.method !== "GET" || never(url) || req.headers.has("Authorization")) return;     // the network, untouched
  if (req.mode === "navigate") {
    // the app is one page: every address of it is "/" (the part after # never reaches here)
    if (url.pathname === "/" || url.pathname === "/index.html") event.respondWith(networkFirst(req, SHELL, "/"));
    return;
  }
  if (url.pathname.startsWith("/api/")) {
    event.respondWith(offsetOf(url) > 0 ? networkOnly(req) : networkFirst(req, API, undefined, !req.headers.has("X-RP-Poll")));
    return;
  }
  if (url.searchParams.has("v") || /^\/(fonts|icons|vendor)\//.test(url.pathname) || url.pathname === "/manifest.webmanifest") {
    event.respondWith(savedFirst(req)); return;
  }
});

// the page hands over the /vendor/ and /icons/ files it loaded (web/pages/wa-kit.js, dec11 C8): each one not kept yet is
// asked for and kept, so the app opens offline after one visit, Web Awesome's own files included
self.addEventListener("message", event => {
  const d = event.data || {};
  if (d.type !== "keep" || !Array.isArray(d.urls)) return;
  event.waitUntil((async () => {
    const cache = await caches.open(SHELL);
    for (const u of d.urls.slice(0, 2000)) {
      let url; try { url = new URL(u, self.location.origin); } catch (e) { continue; }
      if (url.origin !== self.location.origin || !/^\/(vendor|icons)\//.test(url.pathname)) continue;
      try { if (await cache.match(url.href)) continue; const res = await fetch(url.href, { credentials: "same-origin" }); if (keepable(res)) await cache.put(url.href, res); } catch (e) { /* the next load hands it over again */ }
    }
  })());
});

// the page asks for the kept API answers to go (another person signed in; Log out)
self.addEventListener("message", event => {
  if (event.data && event.data.type === "forget-data") event.waitUntil((async () => {
    for (const k of await caches.keys()) if (k.startsWith("rp-api-")) await caches.delete(k);
  })());
});

/* ---------------------------------------------------------------- notifications (BE-Notifications, IA v3 part I, 9 Dec 2026)
   The yarn prices at 7 AM, by Web Push: the server sends an encrypted message (rules/notify.py); the browser gives it here
   as JSON {kind: "yarn" | "test", title, body, url, tag, test?}. Shown with the app's icon; a tap opens (or brings back)
   the app at its url, Market prices › Yarn prices (#yarn). A test's message is confirmed to the server ("this device
   showed it", POST /api/notifications/yarn/test/shown) and to any open page of the app (postMessage {type: "push-shown"}).
   Log out and another person signing in (the page's "forget-data") turn this device's notifications off: the push
   subscription is ended here (its push service then refuses the next message and the server removes the device) and the
   server is told. A subscription the browser replaced, or one made with a server key that has since changed ("push-check",
   sent by a page when the app opens), is made again and the server told which one it replaces. */
const PUSH_ICON = "/icons/icon-192.png";

function pushData(event) {
  try { return event.data ? event.data.json() : {}; } catch (e) { return { body: event.data ? event.data.text() : "" }; }
}

self.addEventListener("push", event => {
  const d = pushData(event);
  event.waitUntil((async () => {
    await self.registration.showNotification(d.title || "RightPrice", {
      body: d.body || "", icon: PUSH_ICON, badge: PUSH_ICON, tag: d.tag || "rightprice", renotify: true,
      data: { url: d.url || "/#yarn", test: d.test || null },
    });
    if (d.kind === "test" && d.test) {
      try {
        await fetch("/api/notifications/yarn/test/shown", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ token: d.test }) });
      } catch (e) { /* offline: the page still hears it below */ }
      for (const c of await self.clients.matchAll({ type: "window", includeUncontrolled: true })) c.postMessage({ type: "push-shown", token: d.test });
    }
  })());
});

self.addEventListener("notificationclick", event => {
  event.notification.close();
  const url = new URL((event.notification.data && event.notification.data.url) || "/#yarn", self.location.origin).href;
  event.waitUntil((async () => {
    const wins = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    const mine = wins.find(c => new URL(c.url).origin === self.location.origin);
    if (mine) {
      try { await mine.focus(); } catch (e) { /* not allowed here: it still moves to the page below */ }
      try { if ("navigate" in mine) { await mine.navigate(url); return; } } catch (e) { /* not controlled yet: the page is told instead */ }
      mine.postMessage({ type: "open", url });
      return;
    }
    await self.clients.openWindow(url);
  })());
});

async function pushServerKey() {
  const res = await fetch("/api/notifications/key", { credentials: "same-origin", cache: "no-store", redirect: "manual" });
  if (!res.ok) return null;
  return (await res.json()).public_key || null;
}

const b64u = buf => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const unb64u = s => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), ch => ch.charCodeAt(0));

/* A new subscription made and the server told; true once the server has it. The new one is made first where the
   browser allows it; a browser holds one subscription per worker, so one with an older key (old) is ended first
   (subscribe with another key refuses while it lives). The server's answer is checked: refused, the device shows Off in
   the sheet, whose Turn on sends the new subscription again; the old address is removed by the push service's 404/410. */
async function pushResubscribe(oldEndpoint, old, key) {
  key = key || await pushServerKey();
  if (!key) return false;
  const opts = { userVisibleOnly: true, applicationServerKey: unb64u(key) };
  let sub;
  try { sub = await self.registration.pushManager.subscribe(opts); }
  catch (e) {
    if (!old) throw e;
    await old.unsubscribe(); old = null;
    sub = await self.registration.pushManager.subscribe(opts);
  }
  const res = await fetch("/api/notifications/yarn/on", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ subscription: sub.toJSON(), public_key: key, replaces: oldEndpoint || null }) });
  if (!res.ok) return false;
  if (old && old.endpoint !== sub.endpoint) { try { await old.unsubscribe(); } catch (e) { /* ended already */ } }
  return true;
}

// the browser replaced this device's subscription (it expired, or the push service changed it)
self.addEventListener("pushsubscriptionchange", event => {
  event.waitUntil((async () => {
    try { await pushResubscribe(event.oldSubscription ? event.oldSubscription.endpoint : null); } catch (e) { /* turned on again from the sheet */ }
  })());
});

self.addEventListener("message", event => {
  const t = event.data && event.data.type;
  if (t === "forget-data") event.waitUntil((async () => {
    // Log out, or another person on this browser: this device's notifications off
    try {
      const sub = await self.registration.pushManager.getSubscription();
      if (sub) {
        const endpoint = sub.endpoint;
        await sub.unsubscribe();
        await fetch("/api/notifications/yarn/off", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ endpoint }) }).catch(() => null);
      }
    } catch (e) { /* no push here */ }
  })());
  if (t === "push-check") event.waitUntil((async () => {
    // the app opened: a subscription made with a server key that has changed is made again (I7)
    try {
      const sub = await self.registration.pushManager.getSubscription();
      if (!sub || !sub.options || !sub.options.applicationServerKey) return;
      const key = await pushServerKey();
      if (!key || b64u(sub.options.applicationServerKey) === key) return;
      await pushResubscribe(sub.endpoint, sub, key);
    } catch (e) { /* the sheet's Turn on still works */ }
  })());
});
