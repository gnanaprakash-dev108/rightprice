/* RightPrice offline (package C, 30 Nov 2026): the service worker of the app added to a phone's home screen.
   Registered by web/offline.js as /sw.js?v=<version>; the version is the deployed code's (server.py index()), so every
   deploy is a new worker whose install starts new caches and whose activate removes the old ones.

   What it does, for requests of the app's own pages only:
   - the page itself (/ and its addresses): network first; offline, the copy saved at the last visit
   - scripts and stylesheets with ?v= in the address (the server stamps each with its file's time, so an address never
     changes its content): from the saved copy, else the network; fonts and icons the same, within this version
   - GET /api/... answers: network first, and each good answer kept; offline, the kept answer, marked with the time it
     was kept (header X-RP-Saved) so the page can say "showing data from <time>"
   - a list's further page (offset above 0, the table tool's paging: web/pages/grid.js): the network only, never kept
     and never answered from a kept copy (an older page added under fresh rows would repeat or skip rows); of a list's
     first pages (asked with a search, a sort or a filter) only the latest MAX_LISTS are kept (part F3-B, the 4th review
     of F3-A)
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
        assets.push("/manifest.webmanifest", "/fonts/manrope-latin.woff2", "/icons/icon-192.png");
        await Promise.all([...new Set(assets)].map(a => fetch(a, { credentials: "same-origin" }).then(r => r.ok && !r.redirected ? cache.put(a, r) : null).catch(() => null)));
      }
    } catch (e) { /* offline at install: the next visit fills the cache */ }
    await self.skipWaiting();
  })());
});

// on activate: the caches of earlier versions go
self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    for (const k of await caches.keys()) if (k.startsWith("rp-") && k !== SHELL && k !== API) await caches.delete(k);
    await self.clients.claim();
  })());
});

const MAX_LISTS = 40;
const offsetOf = url => Number(url.searchParams.get("offset") || 0);
// the big lists' addresses (RP.grid.server in web/purchases.js, web/library.js, web/pages/rightcost-suppliers.js; a check
// keeps this in step): only their answers count as lists, kept the latest MAX_LISTS (another answer with a limit, the
// change record's say, is kept as any other)
const LIST_PATHS = ["/api/groups", "/api/purchases/lines", "/api/suppliers", "/api/fab-library/search"];
const isList = url => LIST_PATHS.includes(url.pathname);

const keepable = res => res && res.ok && res.status === 200 && res.type === "basic" && !res.redirected
  && !/no-store/i.test(res.headers.get("Cache-Control") || "");

function marked(res, savedAt) {
  // the kept answer, with the time it was kept, for the page's "showing data from <time>"
  const headers = new Headers(res.headers);
  headers.set("X-RP-Saved", savedAt || res.headers.get("Date") || "");
  return new Response(res.body, { status: res.status, statusText: res.statusText, headers });
}

async function networkFirst(req, cacheName, key) {
  const cache = await caches.open(cacheName);
  try {
    // an API answer that is a redirect is Azure's sign-in (the session lapsed): said as 401, never "offline" from the cache
    const res = await fetch(req, req.mode === "navigate" ? undefined : { redirect: "manual" });
    if (res.type === "opaqueredirect" && req.mode !== "navigate")
      return new Response("", { status: 401, statusText: "Sign in again", headers: { "X-RP-Signed-Out": "1" } });
    if (keepable(res)) {
      const copy = res.clone(), headers = new Headers(copy.headers);
      headers.set("X-RP-Saved", new Date().toISOString());
      // kept with its time; a body read once here, so the page's answer is the network's own
      const put = cache.put(key || req, new Response(await copy.blob(), { status: 200, statusText: copy.statusText, headers })).catch(() => null);
      if (isList(new URL(req.url))) put.then(trimLists);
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

// the list answers kept: the latest MAX_LISTS (a cache's keys come oldest first)
async function trimLists() {
  try {
    const cache = await caches.open(API), lists = (await cache.keys()).filter(r => isList(new URL(r.url)));
    for (const r of lists.slice(0, Math.max(0, lists.length - MAX_LISTS))) await cache.delete(r);
  } catch (e) { /* kept as they are */ }
}

async function savedFirst(req) {
  const cache = await caches.open(SHELL);
  const hit = await cache.match(req);
  if (hit) return hit;
  const res = await fetch(req);
  if (keepable(res)) cache.put(req, res.clone()).catch(() => null);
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
  if (url.pathname.startsWith("/api/")) { event.respondWith(offsetOf(url) > 0 ? networkOnly(req) : networkFirst(req, API)); return; }
  if (url.searchParams.has("v") || /^\/(fonts|icons)\//.test(url.pathname) || url.pathname === "/manifest.webmanifest") {
    event.respondWith(savedFirst(req)); return;
  }
});

// the page asks for the kept API answers to go (another person signed in; Log out)
self.addEventListener("message", event => {
  if (event.data && event.data.type === "forget-data") event.waitUntil((async () => {
    for (const k of await caches.keys()) if (k.startsWith("rp-api-")) await caches.delete(k);
  })());
});
