/* Notifications (FE-Notifications, IA v3 part I, 9 Dec 2026): the sheet the bell opens (the foot of the side panel; on a
   phone, the account sheet). "Yarn prices at 7 AM": Turn on (this device: the browser's permission, a push subscription
   made with the server's key), Send a test (one of three words: refused, taken, shown; one per 10 seconds), Turn off,
   the message as it would go now, which figures it carries (saved per person), and this person's other devices.
   An iPhone in a Safari tab cannot get it (only the home-screen app, iOS 16.4 or later): the sheet says so and shows the
   Add to Home Screen steps instead of Turn on.
   The server is BE-Notifications (rules/notify_routes.py); the push itself arrives in web/sw.js. The shell calls
   window.RP_NOTIFY.open(anchor) (web/rightcost.js openNotifications); the bell is shown only to a role with page:prices
   (web/access.js). Loaded with the pages, before rightcost.js; it uses the shell's phone(), bottomSheet() and shutSheet()
   only when opened. */
(function () {
  "use strict";
  const { h, fill, fmt, changePill, sparkline } = RP.kit;
  const API = "/api/notifications";
  const S = { d: null, sub: null, err: "", msg: "", msgBad: false, test: null, testBusy: false, until: 0, busy: false, filter: "", saved: "", pending: null, el: null, body: null, anchor: null,
    tab: "today", tabs: null, panes: null, inbox: false, unread: null };

  // ------------------------------------------------------------------ this device
  const b64u = buf => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  const unb64u = s => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), c => c.charCodeAt(0));
  const ua = () => navigator.userAgent || "";
  const isIOS = () => /iPhone|iPad|iPod/.test(ua()) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  const standalone = () => navigator.standalone === true || matchMedia("(display-mode: standalone)").matches;
  // an iPhone or iPad in a Safari tab: only the home-screen app can get notifications there (I5)
  const iosTab = () => isIOS() && !standalone();
  const pushable = () => "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
  const permission = () => ("Notification" in window ? Notification.permission : "denied");

  // the app's service worker (web/offline.js registers it); not there within a few seconds: none
  async function worker() {
    if (!("serviceWorker" in navigator)) return null;
    return Promise.race([navigator.serviceWorker.ready, new Promise(r => setTimeout(() => r(null), 4000))]);
  }
  async function currentSub() {
    if (!pushable()) return null;
    try { const reg = await worker(); return reg ? await reg.pushManager.getSubscription() : null; } catch (e) { return null; }
  }

  // ------------------------------------------------------------------ the server
  async function call(path, body) {
    const r = await fetch(API + path, body === undefined ? { cache: "no-store" } : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    let d = null; try { d = await r.json(); } catch (e) { /* no JSON */ }
    if (!r.ok) { const e = new Error((d && d.detail) || `The server answered ${r.status}.`); e.status = r.status; throw e; }
    return d || {};
  }
  // only the latest load is drawn: an older answer that comes back after a newer one is dropped
  let loads = 0;
  async function load() {
    const mine = ++loads;
    const sub = await currentSub();
    let d = null, err = "";
    // Market today (GP, 17 Dec 2026, stage 3): the Dashboard's strip, from the same figures as the 7 AM message (GET /api/market)
    const market = fetch("/api/market?view=today", { cache: "no-store" }).then(r => r.ok ? r.json() : null).catch(() => null);
    try { d = await call("/yarn" + (sub ? "?endpoint=" + encodeURIComponent(sub.endpoint) : "")); }
    catch (e) { err = e.message; }
    const ch = fetch("/api/market/changes", { cache: "no-store" }).then(r => r.ok ? r.json() : null).catch(() => null);
    const m = await market, c = await ch;
    if (mine !== loads) return;
    S.loaded = true;
    S.market = m; S.changes = c; if (c && S.tab === "today") seenNow(c.sig);
    S.sub = sub; S.err = err;
    if (d) { S.d = d; if (S.pending) S.d.picks = S.pending; }
    draw();
  }
  const onHere = () => !!(S.d && S.d.on_this_device && S.sub && permission() === "granted");
  const say = (msg, bad) => { S.msg = msg; S.msgBad = !!bad; };

  // Turn on: the browser's permission, then a subscription made with the server's key; one made with an older key is
  // made again and the server told which it replaces
  async function turnOn() {
    if (S.busy) return;
    S.busy = true; S.refocus = true; say(""); draw();
    try {
      let p = permission();
      if (p !== "granted") p = await Notification.requestPermission();
      if (p !== "granted") { say("Notifications are blocked for RightPrice in this browser: allow them in the browser's settings for this site, then Turn on again.", true); return; }
      const reg = await worker();
      if (!reg) { say("This browser has not started the app's background worker yet: reload the page, then Turn on again.", true); return; }
      // replaces: the address the server may know this device by (the first one ended here), kept over the retry
      let replaces = null;
      for (let tries = 0; tries < 2; tries++) {
        const key = (await call("/key")).public_key;
        let sub = await reg.pushManager.getSubscription();
        if (sub && (!sub.options || !sub.options.applicationServerKey || b64u(sub.options.applicationServerKey) !== key)) {
          replaces = replaces || sub.endpoint; await sub.unsubscribe(); sub = null;
        }
        if (!sub) sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: unb64u(key) });
        try {
          await call("/yarn/on", Object.assign({ subscription: sub.toJSON(), public_key: key }, replaces ? { replaces } : {}));
          break;
        } catch (e) {
          if (e.status !== 409 || tries) throw e;          // the server's key changed meanwhile: once more with the new one
        }
      }
    } catch (e) { say(e.message || "This device could not be turned on.", true); }
    finally { S.busy = false; await load(); }
  }

  // Turn off: this device (its subscription ended here, and the server told), or another of this person's (by its id)
  async function turnOff(dev) {
    if (S.busy) return;
    S.busy = true; S.refocus = true; say(""); draw();
    try {
      if (!dev || dev.this_device) {
        const sub = S.sub || await currentSub();
        if (sub) { const endpoint = sub.endpoint; try { await sub.unsubscribe(); } catch (e) { /* ended already */ } await call("/yarn/off", { endpoint }); }
        if (dev && dev.this_device && !sub) await call("/yarn/off", { id: dev.id });
        say("Off for this device.");
      } else {
        await call("/yarn/off", { id: dev.id });
        say(`${dev.label || "That device"}: off.`);
      }
    } catch (e) { say(e.message, true); }
    finally { S.busy = false; await load(); }
  }

  // Send a test: the push service's answer at once; then "This device showed it." once the service worker says so
  async function sendTest() {
    if (S.testBusy || Date.now() < S.until || !S.sub) return;
    S.testBusy = true; S.refocus = true; S.test = { words: "Sending…", result: null }; draw();
    const every = ((S.d && S.d.test_every_seconds) || 10) * 1000;
    try {
      const t = await call("/yarn/test", { endpoint: S.sub.endpoint });
      S.test = t; S.until = Date.now() + every;
      setTimeout(() => draw(), every + 50);
      if (t.result === "taken") watchTest(t.token);
    } catch (e) {
      S.test = { words: e.message, result: "error" };
      if (e.status === 429) { S.until = Date.now() + every; setTimeout(() => draw(), every + 50); }
      if (e.status === 404 || e.status === 409) await load();
    } finally { S.testBusy = false; draw(); }
  }
  function watchTest(token) {
    let n = 0;
    const tick = async () => {
      if (!S.test || S.test.token !== token || S.test.result === "shown" || !S.el || !S.el.isConnected) return;
      try { const t = await call("/yarn/test/" + encodeURIComponent(token)); if (S.test && S.test.token === token && t.result) { S.test = Object.assign({}, S.test, t); draw(); } }
      catch (e) { /* asked again below */ }
      if (!S.test || S.test.token !== token || S.test.result === "shown") return;
      if (++n < 20) setTimeout(tick, 1000);
      else { S.test = Object.assign({}, S.test, { waited: true }); draw(); }          // not shown in 20 seconds: no more "Waiting…"
    };
    setTimeout(tick, 800);
  }
  // the service worker tells an open page at once when it showed a test (web/sw.js, "push-shown")
  if ("serviceWorker" in navigator && navigator.serviceWorker.addEventListener) {
    navigator.serviceWorker.addEventListener("message", e => {
      const m = e.data || {};
      if (m.type === "push-shown" && S.test && S.test.token === m.token) { S.test = Object.assign({}, S.test, { result: "shown", words: "This device showed it." }); draw(); }
    });
  }

  // which figures: saved for this person a moment after each change; the preview follows
  // (S.pending: the picks not yet saved, kept over a fresh answer from the server). A figure with nothing behind it now
  // (the server's "missing": a currency with no rate) cannot be saved, so it is left out of what is sent.
  // One save in flight at a time: a change made meanwhile is saved after it, so the last change is the one kept.
  let saveT = 0, saving = false;
  function setPicks(picks) {
    S.d.picks = picks; S.pending = picks; S.saved = ""; draw();
    clearTimeout(saveT);
    saveT = setTimeout(savePicks, 400);
  }
  async function savePicks() {
    if (saving || !S.pending) return;
    saving = true;
    const sent = S.pending, known = new Set(((S.d && S.d.choices) || []).map(c => c.pick));
    try { await call("/yarn/picks", { picks: sent.filter(p => known.has(p)) }); if (S.pending === sent) { S.pending = null; S.saved = "Saved."; } }
    catch (e) { if (S.pending === sent) S.pending = null; S.saved = e.message; }
    saving = false;
    if (S.pending) { savePicks(); return; }          // changed while this one was saving: that change next
    await load();
  }

  // ------------------------------------------------------------------ the sheet
  const KIND = { yarn: "Yarn", cotton: "Cotton", fx: "Currency" };
  const valueWords = c => c.kind === "cotton" ? `Rs ${fmt(c.value, 0)} a candy` : c.kind === "fx" ? `Rs ${fmt(c.value, 2)}` : `Rs ${fmt(c.value, 0)}`;
  const when = v => {
    if (v === null || v === undefined || v === "") return "";
    const d = typeof v === "number" ? new Date(v * 1000) : v;
    return isNaN(new Date(d)) ? String(v) : RP.kit.when(d);          // India time, the app's one style
  };
  const btn = (label, cls, run, extra) => h("button", Object.assign({ type: "button", class: "btn " + cls, onclick: run }, extra || {}), label);

  function deviceBlock() {
    if (iosTab()) {
      return h("div", { class: "nt-ios" },
        h("p", { class: "nt-line" }, "On an iPhone, only the RightPrice app on the home screen (iOS 16.4 or later) can get notifications, not a Safari tab."),
        h("ol", { class: "nt-steps" },
          h("li", {}, "In Safari, tap Share (the square with an arrow)."),
          h("li", {}, "Tap Add to Home Screen, then Add."),
          h("li", {}, "Open RightPrice from the home screen, tap your initials, then Notifications › Turn on.")));
    }
    if (!pushable()) return h("p", { class: "nt-line nt-warn" }, "This browser cannot get notifications. Use Chrome, Edge, Firefox or Safari, or the home-screen app on a phone.");
    const on = onHere(), cooling = Date.now() < S.until;
    const blocked = permission() === "denied";
    return [
      h("div", { class: "nt-state" + (on ? " on" : "") }, h("span", { class: "nt-dot", "aria-hidden": "true" }), on ? "On for this device" : "Off on this device"),
      blocked && !on ? h("p", { class: "nt-line nt-warn" }, "Notifications are blocked for RightPrice in this browser: allow them in the browser's settings for this site.") : null,
      h("div", { class: "nt-acts" },
        on ? [btn(S.testBusy ? "Sending…" : "Send a test", "line", sendTest, { disabled: S.testBusy || cooling || S.busy ? true : null, "data-nt": "test" }),
          btn("Turn off", "line", () => turnOff(null), { disabled: S.busy ? true : null, "data-nt": "off" })]
          : btn(S.busy ? "Turning on…" : "Turn on", "fill", turnOn, { disabled: S.busy ? true : null, "data-nt": "on" })),
      S.test ? h("p", { class: "nt-test nt-" + (S.test.result || "wait"), role: "status" }, S.test.words || "",
        S.test.result === "taken" && !S.test.waited ? h("span", { class: "nt-sub" }, " Waiting for this device to show it…") : null,
        S.test.detail && S.test.result === "refused" ? h("span", { class: "nt-sub" }, ` (${S.test.detail})`) : null) : null,
    ];
  }

  function preview() {
    const p = S.d && S.d.preview;
    if (!p) return null;
    return h("div", { class: "nt-sec" }, h("h3", {}, "The message"),
      h("div", { class: "nt-prev", "aria-label": "The message as it would go now" },
        h("div", { class: "nt-logo", "aria-hidden": "true" }, "R"),
        h("div", { class: "nt-ptext" }, h("div", { class: "nt-ptop" }, h("b", {}, p.title), h("span", {}, "7:00")), h("div", { class: "nt-pbody" }, p.body))),
      S.d.missing && S.d.missing.length ? h("p", { class: "nt-line nt-warn" }, `Not in the message (no figure now): ${S.d.missing.map(x => x.split(":").slice(1).join(":")).join(", ")}.`) : null);
  }

  function pickList() {
    const d = S.d, picks = d.picks || [], chosen = new Set(picks), q = S.filter.trim().toLowerCase();
    const groups = {};
    for (const c of d.choices || []) {
      if (q && !c.name.toLowerCase().includes(q) && !chosen.has(c.pick)) continue;
      (groups[c.kind] = groups[c.kind] || []).push(c);
    }
    const toggle = c => setPicks(chosen.has(c.pick) ? picks.filter(p => p !== c.pick) : picks.concat([c.pick]));
    return [["yarn", "cotton", "fx"].filter(k => groups[k]).map(k => [h("div", { class: "nt-g" }, KIND[k]),
      groups[k].map(c => h("label", { class: "nt-pick" + (chosen.has(c.pick) ? " on" : "") },
        h("input", { type: "checkbox", checked: chosen.has(c.pick) ? true : null, "data-pick": c.pick, onchange: () => toggle(c) }),
        h("span", { class: "nt-pname" }, c.name), h("span", { class: "nt-pval" }, valueWords(c))))]),
    !Object.keys(groups).length ? h("p", { class: "nt-line" }, "Nothing matches.") : null];
  }
  function picker() {
    const d = S.d; if (!d) return null;
    const picks = d.picks || [];
    const isDefault = picks.length === (d.defaults || []).length && picks.every((p, i) => p === d.defaults[i]);
    const list = h("div", { class: "nt-list", role: "group", "aria-labelledby": "nt-picks" }, pickList());
    return h("div", { class: "nt-sec" },
      h("div", { class: "nt-shead" }, h("h3", { id: "nt-picks" }, "Which yarns"), h("span", { class: "nt-count" }, `${picks.length} chosen`),
        S.saved ? h("span", { class: "nt-saved", role: "status" }, S.saved) : null,
        !isDefault ? h("button", { type: "button", class: "nt-link", onclick: () => setPicks((d.defaults || []).slice()) }, "Back to the first five") : null),
      h("input", { type: "search", class: "nt-find", placeholder: "Find a yarn, cotton or currency", "aria-label": "Find a yarn, cotton or currency", value: S.filter,
        oninput: e => { S.filter = e.target.value; fill(list, pickList()); } }),
      list);
  }

  function devices() {
    const list = (S.d && S.d.devices) || [];
    if (!list.length) return null;
    return h("div", { class: "nt-sec" }, h("h3", {}, "Your devices"),
      h("ul", { class: "nt-devs" }, list.map(dv => h("li", { class: "nt-dev" },
        h("div", { class: "nt-dtext" }, h("b", {}, dv.label || "A device"), dv.this_device ? h("span", { class: "nt-here" }, "This device") : null,
          h("div", { class: "nt-sub" }, [`On since ${when(dv.created_at)}`, dv.last_sent_at ? `last sent ${when(dv.last_sent_at)}` : "nothing sent yet"].join(" · ")),
          dv.turn_on_again ? h("div", { class: "nt-sub nt-warn" }, "Turn on again on that device to keep getting it.") : null),
        btn("Turn off", "line nt-small", () => turnOff(dv), { disabled: S.busy ? true : null, "aria-label": `Turn off ${dv.label || "this device"}` })))));
  }

  // the strip: USD, EUR, Shankar-6 and one yarn, each with its price, today's % and its small line; a row opens the Dashboard
  function marketToday() {
    const m = S.market;
    if (!m || !m.items || !m.items.length) return null;
    const money = it => it.kind === "fx" ? fmt(it.value, 2) : it.kind === "cotton" ? fmt(it.value, 0) : fmt(it.value, Math.abs(it.value - Math.round(it.value)) > 0.004 ? 2 : 0);
    return h("div", { class: "nt-sec nt-first nt-market" }, h("h3", {}, "Market today"),
      h("ul", { class: "nt-mlist" }, m.items.map(it => h("li", {}, h("a", { class: "nt-mrow", href: "#market/" + encodeURIComponent(it.id), "data-id": it.id, onclick: () => close() },
        h("span", { class: "nt-mname" }, it.name), sparkline(it.points, { w: 64, h: 22 }), h("span", { class: "nt-mval" }, "Rs " + money(it)), changePill(it.pct))))));
  }
  // Market changes (GP, 18 Dec 2026): each new USD/EUR rate and each kept yarn or cotton price change, newest first (GET /api/market/changes)
  const dayWords = (iso, kind) => { const d = new Date(iso + "T00:00:00Z"), thisYear = d.getUTCFullYear() === new Date().getFullYear();
    return d.toLocaleDateString("en-IN", kind === "yarn" ? { month: "short", year: thisYear ? undefined : "2-digit", timeZone: "UTC" } : { day: "numeric", month: "short", timeZone: "UTC" }); };
  const figure = (v, kind) => kind === "fx" ? fmt(v, 2) : fmt(v, Math.abs(v - Math.round(v)) > 0.004 ? 2 : 0);
  function marketChanges() {
    const c = S.changes;
    if (!c) return null;
    const list = c.changes || [];
    return h("div", { class: "nt-sec nt-changes" }, h("h3", {}, "Market changes"),
      !list.length ? h("p", { class: "nt-line" }, "No changes in the last month")
        : h("ul", { class: "nt-clist" }, list.map(x => h("li", { class: "nt-crow", "data-id": x.id },
          h("span", { class: "nt-cname" }, x.name),
          h("span", { class: "nt-cval", title: x.unit }, `Rs ${figure(x.old, x.kind)} → ${figure(x.new, x.kind)}`),
          changePill(x.pct), h("span", { class: "nt-cday" }, dayWords(x.date, x.kind))))));
  }
  // the bell's dot: the list of changes differs from the one this browser's sheet last showed (its fingerprint, sig); with no
  // storage (a private window) the dot shows on each load until the sheet is opened
  const SEEN = "rp.marketChangesSeen";
  function seenNow(sig) { try { if (sig) localStorage.setItem(SEEN, sig); } catch (e) { /* private mode */ } bellDot(false); }
  // on the page's root, so a bell drawn later (the phone's account sheet) shows it too
  function bellDot(on) { document.documentElement.classList.toggle("rp-market-new", !!on); }
  // asked once, as soon as the person is known (with the page's own first requests, never later in the middle of its work)
  let dotAsked = false, bellOk = false;
  async function dotCheck() {
    if (dotAsked || typeof RPA === "undefined" || !RPA.me) return;
    dotAsked = true;
    if (typeof can === "function" && !can("page:prices")) return;
    bellOk = true;
    // the unread messages' count, in the same moment (one request; FE-Messages' unread() sends it out as "rp:messages-unread")
    if (pushWant) { pushWant = false; openMessages(); } else askUnread();
    try {
      const r = await fetch("/api/market/changes", { cache: "no-store" }); if (!r.ok) return;
      const c = await r.json(); let seen = ""; try { seen = localStorage.getItem(SEEN) || ""; } catch (e) { /* none */ }
      if (c.sig && c.sig !== seen && !(S.el && S.el.isConnected)) bellDot(true);
    } catch (e) { /* offline: no dot */ }
  }
  addEventListener("rp-me", dotCheck);

  // ------------------------------------------------------------------ the unread messages' count on the bell
  // asked when the person is known, when the sheet opens, after a message is sent from it, and on the window's focus at most
  // once a minute; kept from FE-Messages' "rp:messages-unread" (the inbox marks what it shows read)
  let askedAt = 0;
  function askUnread() {
    if (!window.RP_MESSAGES || typeof RP_MESSAGES.unread !== "function") return;
    askedAt = Date.now();
    RP_MESSAGES.unread();
  }
  addEventListener("focus", () => { if (bellOk && Date.now() - askedAt >= 60000) askUnread(); });
  function setUnread(n) {
    S.unread = n;
    const root = document.documentElement;
    root.classList.toggle("rp-msg-new", n > 0);
    root.style.setProperty("--rp-msg-unread", n > 0 ? JSON.stringify(n > 99 ? "99+" : String(n)) : '""');
    const say = n > 0 ? `Notifications, ${n} new message${n === 1 ? "" : "s"}` : "Notifications";
    document.querySelectorAll('.rail .item[data-id="notifications"], [data-foot="notifications"]').forEach(b => b.setAttribute("aria-label", say));
    drawTabs();
  }
  document.addEventListener("rp:messages-unread", e => { const n = e.detail && e.detail.unread; if (typeof n === "number") setUnread(n); });
  // the side panel's bell (a computer); on a phone the sheet needs none
  const bellAnchor = () => { const b = document.querySelector('.rail .item[data-id="notifications"]'); return b && b.offsetParent ? b : null; };

  // a tap on a message's push opens /#messages (rules/messages.py URL): no page of that name; the bell opens on Messages and
  // the address stays the page's own. At the start: once the person is known; later: in place of the address change.
  let pushWant = false;
  if (location.hash === "#messages") { pushWant = true; history.replaceState(history.state, "", location.pathname + location.search); }
  addEventListener("hashchange", e => {
    if (location.hash !== "#messages") return;
    e.stopImmediatePropagation();          // the shell's router never sees it (web/rightcost.js, registered after this file)
    let back = ""; try { back = new URL(e.oldURL).hash; } catch (err) { /* none */ }
    history.replaceState(history.state, "", back || location.pathname + location.search);
    if (bellOk) openMessages(); else pushWant = true;
  });
  function openMessages() { if (S.el && S.el.isConnected) pickTab("messages"); else open(bellAnchor(), "messages"); }

  // ------------------------------------------------------------------ the tab row: Today · Messages (· N new) · Settings
  const TABS = [["today", "Today"], ["messages", "Messages"], ["settings", "Settings"]];
  function drawTabs() {
    if (!S.tabs || !S.tabs.isConnected) return;
    fill(S.tabs, TABS.map(([id, label]) => h("button", { type: "button", role: "tab", class: "nt-tab" + (S.tab === id ? " on" : ""), "data-tab": id,
      "aria-selected": S.tab === id ? "true" : "false", onclick: () => pickTab(id) },
      label, id === "messages" && newCount() > 0 ? h("span", { class: "nt-new" }, ` · ${fmt(newCount(), 0)} new`) : null)));
  }
  // on Messages the label keeps the count it opened with (the inbox marks what it shows read at once)
  const newCount = () => S.tab === "messages" ? Math.max(S.openedNew || 0, S.unread || 0) : S.unread;
  function pickTab(id) {
    if (!S.panes) return;
    S.openedNew = id === "messages" ? (S.tab === "messages" ? newCount() : S.unread) : 0;
    S.tab = id;
    if (id === "messages" && !S.inbox && window.RP_MESSAGES) { S.inbox = true; RP_MESSAGES.mountInbox(S.panes.messages); }
    if (id === "today" && S.changes) seenNow(S.changes.sig);
    const sc = S.el && (S.el.querySelector(".bsbody") || S.body); if (sc) sc.scrollTop = 0;
    draw();
  }
  // New message: FE-Messages' own pop-up over the sheet (a phone: its own sheet in place of this one)
  function newMessage() {
    if (!window.RP_MESSAGES) return;
    RP_MESSAGES.compose({ onSent: () => askUnread() });
  }

  function draw() {
    if (!S.body || !S.body.isConnected) return;
    const d = S.d;
    drawTabs();
    // drawn again in place: the list's scroll, the sheet's scroll and the box or tick box in use are kept
    const was = S.body.querySelector(".nt-list"), listTop = was ? was.scrollTop : 0, scroller = S.el && (S.el.querySelector(".bsbody") || S.body), top = scroller ? scroller.scrollTop : 0;
    const act = document.activeElement, focusSel = act && S.body.contains(act) ? (act.dataset.pick ? `[data-pick="${CSS.escape(act.dataset.pick)}"]` : act.dataset.nt ? `[data-nt="${act.dataset.nt}"]` : act.classList.contains("nt-find") ? ".nt-find" : null) : null;
    // Today: Market today and Market changes, as they were (GP, 18 Dec 2026: the bell's tabs)
    const today = [marketToday(), marketChanges()];
    if (!today[0] && today[1]) today[1].classList.add("nt-first");
    fill(S.panes.today, today.some(Boolean) ? today : h("p", { class: "nt-line" }, S.loaded ? "Nothing yet today." : "Loading…"));
    // Settings: the 7 AM message, which yarns and this person's devices
    fill(S.panes.settings,
      h("div", { class: "nt-sec nt-first" },
        // GP, 17 Dec 2026 (no explanation text): when it comes behind the ⓘ beside the heading
        h("div", { class: "nt-shead" }, h("h3", {}, "Yarn prices at 7 AM"), RP.kit.infoBtn([`${(d && d.window) || "Every day at 7:00 India time"}, on each device you turn it on.`], "About the 7 AM message")),
        S.err ? h("p", { class: "nt-line nt-warn", role: "alert" }, S.err) : !d ? h("p", { class: "nt-line" }, "Loading…") : deviceBlock(),
        S.msg ? h("p", { class: "nt-msg" + (S.msgBad ? " nt-warn" : ""), role: "status" }, S.msg) : null),
      d ? [preview(), picker(), devices()] : null);
    for (const k of Object.keys(S.panes)) S.panes[k].hidden = k !== S.tab;
    const now = S.body.querySelector(".nt-list"); if (now) now.scrollTop = listTop;
    if (scroller) scroller.scrollTop = top;
    if (S.refocus && !S.busy && !S.testBusy) {
      // after Turn on, Turn off or Send a test: the focus on the button that now leads (Send a test, else Turn off or Turn on)
      S.refocus = false;
      const f = [...S.body.querySelectorAll("[data-nt='test'], [data-nt='off'], [data-nt='on']")].find(b => !b.disabled);
      if (f) try { f.focus({ preventScroll: true }); } catch (e) { /* gone */ }
    } else if (focusSel) { const f = S.body.querySelector(focusSel); if (f && !f.disabled) try { f.focus({ preventScroll: true }); } catch (e) { /* gone */ } }
  }

  // ------------------------------------------------------------------ open and close
  function close() {
    const el = S.el; S.el = null; S.body = null;
    removeEventListener("pointerdown", outside, true); removeEventListener("keydown", esc, true);
    if (!el) return;
    if (el.classList.contains("bsheet")) { if (typeof shutSheet === "function" && el.isConnected) shutSheet(); else el.remove(); }
    else { el.remove(); if (S.anchor && S.anchor.isConnected) try { S.anchor.focus({ preventScroll: true }); } catch (e) { /* gone */ } }
  }
  // a pop-up opened from the sheet (New message, Reply, a whole table, Apply, the ⋮ menu) is not "beside" it
  const fromSheet = t => !!(t && t.closest && t.closest(".msg-scrim, .menu, .bsheet"));
  function outside(e) { if (S.el && !S.el.classList.contains("bsheet") && !S.el.contains(e.target) && !(S.anchor && S.anchor.contains(e.target)) && !fromSheet(e.target)) close(); }
  function esc(e) { if (e.key === "Escape" && S.el && !S.el.classList.contains("bsheet") && !document.querySelector(".msg-scrim")) { e.stopPropagation(); close(); } }

  function open(anchor, tab) {
    const phoneNow = typeof phone === "function" && phone();
    if (S.el && S.el.isConnected && !phoneNow) { close(); return null; }          // the bell again: closed
    // one sheet at a time: an open one closed the shell's way; a phone's keeps its history step, which the new sheet takes
    // (shutSheet(false): no Back that could land after the new sheet opens and close it)
    document.querySelectorAll(".nt-sheet").forEach(e => { if (e.classList.contains("bsheet") && typeof shutSheet === "function") shutSheet(false); else e.remove(); });
    removeEventListener("pointerdown", outside, true); removeEventListener("keydown", esc, true);
    S.anchor = anchor || null; S.msg = ""; S.test = null; S.saved = ""; S.filter = ""; S.loaded = false; S.inbox = false;
    // it opens on Messages when there are unread messages, else on Today; the tab picked last time is not kept
    S.openedNew = 0; S.tab = tab || (S.unread > 0 ? "messages" : "today");
    S.panes = { today: h("div", { class: "nt-pane nt-ptoday", role: "tabpanel" }), messages: h("div", { class: "nt-pane nt-pmsgs", role: "tabpanel" }),
      settings: h("div", { class: "nt-pane nt-pset", role: "tabpanel" }) };
    S.body = h("div", { class: "nt-body" }, S.panes.today, S.panes.messages, S.panes.settings);
    S.tabs = h("div", { class: "nt-tabs", role: "tablist", "aria-label": "Notifications" });
    const newBtn = h("button", { type: "button", class: "btn fill nt-newmsg", "aria-label": "New message", onclick: newMessage }, phoneNow ? "✎ New" : "✎ New message");
    if (phoneNow && typeof bottomSheet === "function") {
      S.el = bottomSheet("Notifications", S.body, null, "nt-sheet");
      const head = S.el.querySelector(".bshead"), x = head && head.querySelector(".bsx");
      if (head) { head.insertBefore(newBtn, x); head.after(S.tabs); }
    } else {
      S.el = h("div", { class: "nt-sheet nt-pop", role: "dialog", "aria-label": "Notifications" },
        h("div", { class: "nt-head" }, h("h2", {}, "Notifications"), newBtn,
          h("button", { type: "button", class: "nt-x", "aria-label": "Close", onclick: close, html: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"/></svg>' })),
        S.tabs, S.body);
      document.body.append(S.el);
      const r = anchor && anchor.getBoundingClientRect ? anchor.getBoundingClientRect() : null;
      S.el.style.left = (r ? Math.max(8, Math.min(r.right + 12, innerWidth - S.el.offsetWidth - 8)) : 72) + "px";
      setTimeout(() => { addEventListener("pointerdown", outside, true); addEventListener("keydown", esc, true); }, 0);
      const x = S.el.querySelector(".nt-x"); if (x) x.focus({ preventScroll: true });
    }
    pickTab(S.tab); load();
    if (S.tab !== "messages") askUnread();          // the count fresh (the inbox asks it itself)
    return S.el;
  }

  window.RP_NOTIFY = { open, close };
})();
