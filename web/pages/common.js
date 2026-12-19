/* The pages of the shell (stage 4 of the rebuild, 27 Nov 2026): the screens of the earlier front end, moved into
   the shell one by one, each in its own file in web/pages/.

   Adding a page is one small registration. The page's file calls
       RP.page("yarn", { title: "Yarn prices", section: "Prices" }, async (arg, ctx) => [nodes]);
   and rightcost.html loads the file (one <script> line, before rightcost.js; and a <link> for its stylesheet if
   it has one). The shell then shows the page at #yarn (anything after a "/" in the address is passed as arg), under
   its heading and, when it names a section, among that section's tabs. A page with { popup: true } is a tab of the
   New cost popup instead. Options:
     title    the heading, the browser tab's title and the tab's label
     section  "Home" or "Prices" (a tab there, and the rail item lit); leave it out for a page reached from elsewhere
     popup    true: a tab of the New cost popup (the shell's CONFIG.popupTabs lists those tabs)
     look     "shell" for a page drawn with the shell's own classes (rightcost.css); by default a page has the look
              of the earlier screens (web/pages/common.css), scoped to it
   ctx, given to the page: ctx.root (the page's own box), ctx.reload() (draw the page again), ctx.inPopup, and in the
   popup ctx.tab(id) (go to another tab of the popup).
   Who may open the page is web/access.js's PAGE_NEEDS (a page) or TAB_NEEDS (a popup tab): name the page there too.
   Inside the page, RP.kit.can("do:...") says whether this person's role may do something; offer only what it may
   (the server refuses the rest whatever the page shows).

   This file is what the pages share: the page list, the state they share (the fabric open in Create cost, the
   list's ticks), small helpers, tables, and the requests to the server. Every number comes from the server; nothing
   is costed here. Plain JavaScript, no build step. Each file is wrapped in a function, so its names stay its own;
   what is shared is under RP. The exception is the four figure helpers just below, global on purpose. */
"use strict";
// How figures are written, one copy for every page (FE-Kit; GP, 7 Dec 2026: moved as they were from
// web/pages/purchases-shared.js). Global, as there, for the shell's pages (Right cost's, the supplier pages), and in RP.kit.
// They use the shell's own n0, h and phone (web/shell-base.js) when they run, never while this file loads.
// to the paisa exactly as Python's round(v, 2) does it on the server (the number's exact decimal value, a tie to even),
// so a figure worked out here and on the server gives the same rupee (174.35 x 1.1 is 191.78, not 191.79)
function paisa(v) {
  if (!isFinite(v)) return v;
  const neg = v < 0, [ip, fp = ""] = Math.abs(v).toFixed(100).split("."), d3 = +fp[2], rest = /[1-9]/.test(fp.slice(3));
  let n = BigInt(ip + fp.slice(0, 2));
  if (d3 > 5 || (d3 === 5 && (rest || n % 2n === 1n))) n += 1n;
  const out = Number(n) / 100;
  return neg ? -out : out;
}
const isFirm = r => !!r.trust && r.trust.level === "firm";
// a rupee figure said as phone.js says a tile's big figure (Rs 12.3 lakh on a phone, the full figure a tap away), so a
// tile's line beside its big figure reads the same way (cold review of 9c19945)
const rsShort = v => { const full = `Rs ${n0(v)}`, s = phone() && window.RPPhone ? RPPhone.short(full) : null;
  return s ? h("span", { class: "figshort", "data-full": full, "data-abbr": s, title: full + " (tap for the full figure)" }, s) : full; };
// big sums the Indian way in words (the cold review of 2 Dec 2026): Rs 8.31 lakh, Rs 5.34 crore; under a lakh in full
const lakh = v => { const a = Math.abs(v || 0); return a >= 1e7 ? `Rs ${(v / 1e7).toFixed(2)} crore` : a >= 1e5 ? `Rs ${(v / 1e5).toFixed(2)} lakh` : `Rs ${n0(v || 0)}`; };
// a figure below 0 (a return to the supplier: the purchase file gives its quantity and value below 0, kept as given) written
// as an account writes it, in brackets and red, never with a minus sign: (46 m), (11,960) (GP, 17 Dec 2026). write: how the
// figure itself is written (n0, n2, or with its unit), given the figure without its sign; blank stays blank
const bracketNeg = (v, write) => { if (v === null || v === undefined || v === "") return "";
  const t = write(Math.abs(Number(v))); return Number(v) < 0 ? h("span", { class: "negfig" }, `(${t})`) : t; };
window.RP = (function () {
  // ------------------------------------------------------------------ the page list
  const pages = {};
  function page(id, spec, render) {
    pages[id] = Object.assign({ id, title: id, section: null, popup: false, look: "pages" }, spec, { render });
  }

  // what the pages share while the shell is open; the popup's part starts afresh each time the popup opens
  const state = { meta: null, sel: null, list: null, listId: null, sim: null, visited: new Set(), bySize: true, chart: "bars", wfMode: "groups", wfOpen: new Set(), showZero: false, dash: null };
  function fresh() {
    Object.assign(state, { sel: null, listId: null, rowNotes: null, sim: null, reopened: null, openStep: null, countOpen: false, listUI: null, cmp: null, packUI: null,
      bySize: true, chart: "bars", wfMode: "groups", showZero: false });
    state.visited.clear(); state.wfOpen.clear();
  }

  // ------------------------------------------------------------------ small helpers
  const $ = (s, el = document) => el.querySelector(s);
  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "class") el.className = v;
      else if (k === "html") el.innerHTML = v;
      else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? "" : v);
    }
    for (const kid of kids.flat(Infinity)) if (kid !== null && kid !== undefined && kid !== false) el.append(kid);
    return el;
  }
  // replaceChildren turns an array or a null into text: flatten and drop the empties first
  const fill = (el, ...kids) => { el.replaceChildren(...kids.flat(Infinity).filter(k => k !== null && k !== undefined && k !== false)); return el; };
  const svg = (d, size = 18) => `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
  const tidy = (v, d) => (Math.abs(Number(v)) < 0.5 / 10 ** d ? 0 : Number(v));          // never "-0.00"
  const fmt = (v, d = 2) => tidy(v, d).toLocaleString("en-IN", { minimumFractionDigits: d, maximumFractionDigits: d }).replace("-", "−");
  const rs = (v, d = 2) => (tidy(v, d) < 0 ? "−" : "") + "Rs " + fmt(Math.abs(v), d);
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];    // "Sep", as the server writes it (en-IN writes "Sept")
  /* Dates and times, one style on every page (10 Dec 2026, the Uploads page's, GP-accepted): a day "09 Dec 26", a time
     "09 Dec 26 9:05 PM", always India time whatever the device's zone. A time the server keeps without a zone is UTC
     (foundation/clock.py); a day alone ("2026-12-09") is a day, never moved. todayIso(): India's today, for date boxes. */
  const IST_MS = 330 * 60000, two = n => String(n).padStart(2, "0");
  const india = v => {            // a Date whose UTC fields read India's wall clock, or null (blank, a day alone, not a time)
    let d = null;
    if (v instanceof Date) d = v;
    else if (typeof v === "number") d = new Date(v);
    else { const t = String(v ?? "").trim().replace(" ", "T"); if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(t)) return null; d = new Date(/(Z|[+-]\d\d:?\d\d)$/.test(t) ? t : t + "Z"); }
    return isNaN(d) ? null : new Date(d.getTime() + IST_MS);
  };
  const dayOf = t => `${two(t.getUTCDate())} ${MON[t.getUTCMonth()]} ${two(t.getUTCFullYear() % 100)}`;
  const day = v => { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(v ?? "").trim()); if (m) return `${m[3]} ${MON[+m[2] - 1]} ${m[1].slice(2)}`;
    const t = india(v); return t ? dayOf(t) : String(v ?? ""); };
  const when = v => { const t = india(v); if (!t) return day(v); const hr = t.getUTCHours();
    return `${dayOf(t)} ${hr % 12 || 12}:${two(t.getUTCMinutes())} ${hr < 12 ? "AM" : "PM"}`; };
  const todayIso = () => new Date(Date.now() + IST_MS).toISOString().slice(0, 10);
  const dayIso = v => { const t = india(v); return t ? t.toISOString().slice(0, 10) : String(v ?? "").slice(0, 10); };      // a kept time's day in India
  const pct = (v, d = 1) => fmt(v * 100, d) + "%";
  const pctSigned = (v, d = 1) => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(d) + "%";
  const plural = (n, w) => `${fmt(n, 0)} ${w}${n === 1 ? "" : "s"}`;
  const blank = v => v === null || v === undefined || v === "";

  async function api(path, opts) {
    const r = await fetch(path, opts);
    if (!r.ok) {
      let msg = r.statusText;
      try { msg = (await r.json()).detail || msg; } catch (e) { /* not JSON */ }
      throw Object.assign(new Error(msg), { status: r.status });          // the status kept: a page can tell a stale save (409) from a failure
    }
    return r;
  }
  const getJSON = async path => (await api(path)).json();
  const postJSON = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  async function download(resp, name) {
    const url = URL.createObjectURL(await resp.blob());
    const a = h("a", { href: url, download: name });
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  }
  // the shell's own message at the foot of the page (ok: false for something that went wrong; opts.undo: an Undo button)
  function toast(msg, ok = true, opts) { if (RP.shell) RP.shell.toast(msg, ok, opts); }

  /* One empty or error state for every page (package E, as Mailhub's emptyState): an icon in a tile, a title, one line,
     one button, and the technical detail behind "Details". It keeps the class "empty" the pages already style.
       emptyState({ icon: "inbox" | "alert" | "search", title, line, button: [label, run], detail, error }) */
  const ES_ICON = { inbox: '<path d="M4 13 6.5 5h11L20 13v6H4z"/><path d="M4 13h5l1 2h4l1-2h5"/>', alert: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v5.5M12 16.5h.01"/>',
    search: '<circle cx="11" cy="11" r="6"/><path d="m20 20-4.5-4.5"/>', offline: '<path d="M2 8.5a15 15 0 0 1 20 0M5 12a10 10 0 0 1 14 0M8.5 15.5a5 5 0 0 1 7 0M12 19h.01M3 3l18 18"/>' };
  // a page whose data the lapsed sign-in stopped (web/offline.js names the error SignedOut and shows the bar with Sign in):
  // the shared state says so, with Sign in, never "could not be loaded"
  const signedOutState = () => emptyState({ error: true, icon: "alert", title: "Your sign-in has ended",
    line: "Sign in again to see this page; RightPrice brings you back to it.",
    button: ["Sign in", () => { if (window.RPOffline && RPOffline.signIn) RPOffline.signIn(); else location.reload(); }] });
  function emptyState(o = {}) {
    const icon = o.icon || (o.error ? "alert" : "inbox");
    return h("div", { class: "empty estate" + (o.error ? " err" : ""), role: o.error ? "alert" : null },
      h("div", { class: "eicon", html: svg(ES_ICON[icon] || ES_ICON.inbox, 22) }),
      o.title ? h("h3", { class: "etitle" }, o.title) : null,
      o.line ? h("p", { class: "eline" }, o.line) : null,
      o.button ? h("button", { type: "button", class: "btn fill", onclick: o.button[1] }, o.button[0]) : null,
      o.detail ? h("details", { class: "edetail" }, h("summary", {}, "Details"), h("pre", {}, String(o.detail))) : null,
      o.extra || null);
  }
  /* What a page shows while it comes: its shape in grey (package E), not "Loading...". The Dashboard: tiles and a chart;
     the other pages: a heading, a row of chips and a table. It says "Loading" to a screen reader (aria-busy). */
  function skeleton(kind) {
    const bar = (w, ht = 12, more = "") => h("i", { class: "sk", style: `width:${w};height:${ht}px;${more}` });
    const tiles = n => h("div", { class: "sktiles" }, Array.from({ length: n }, (_, i) => h("div", { class: "skcard" }, bar("45%", 10), bar(["70%", "55%", "62%", "48%"][i % 4], 22, "margin-top:10px"))));
    const rows = n => h("div", { class: "skcard" }, bar("30%", 14), Array.from({ length: n }, (_, i) => h("div", { class: "skrow" }, bar("22%", 11), bar(["38%", "30%", "44%", "26%"][i % 4], 11), bar("14%", 11))));
    const body = kind === "dashboard"
      ? [bar("55%", 13, "margin-bottom:14px"), tiles(4), h("div", { class: "skcard" }, bar("35%", 14), h("div", { class: "skchart" }, Array.from({ length: 9 }, (_, i) => h("i", { class: "sk", style: `height:${[46, 70, 58, 88, 64, 40, 76, 52, 66][i]}%` })))), rows(4)]
      : [bar("60%", 13, "margin-bottom:8px"), bar("40%", 13, "margin-bottom:16px"), h("div", { class: "skchips" }, [70, 90, 60, 110].map(w => bar(w + "px", 30, "border-radius:15px"))), rows(8)];
    return h("div", { class: "skelpage", role: "status", "aria-busy": "true", "aria-label": "Loading" }, body);
  }
  // what this person's role may do (stage 3, web/access.js); everything while permissions are off or not yet known
  const allowed = perm => { try { return typeof can !== "function" || can(perm); } catch (e) { return true; } };
  const known = () => { try { return typeof RPA === "object" && RPA.ready ? RPA.ready : null; } catch (e) { return null; } };
  // Admin may delete anything forever (GP, 15-16 Dec 2026): the control only for an admin with user roles on (the server
  // refuses everyone else); one click deletes, nothing to type, no record kept (rules/delete_forever.py, POST /api/delete-forever)
  const mayDeleteForever = () => { try { return typeof RPA === "object" && !!RPA.me && !!RPA.me.permissions_on && allowed("do:delete_forever"); } catch (e) { return false; } };
  const deleteForever = async (kind, ids) => { const r = await (await postJSON("/api/delete-forever", { kind, ids })).json(); toast(r.words); return r; };
  // the rate master's drop-down lists, read afresh: each page opened and each New cost popup reads them again, so a yarn
  // added by someone else shows without reloading the browser
  async function loadMeta() { state.meta = await getJSON("/api/meta"); return state.meta; }

  // tooltip: one element, beside the pointer or the focused row; it may hold a little HTML (a name in bold, a line break)
  // In Web Awesome once its components are in (wa-tooltip, dec11 C11): one tooltip whose anchor is a hidden point moved to
  // (x, y) (wa-tooltip has no x, y of its own: the decisions file); it is placed below and right of it, kept on the screen
  let tipEl = null, tipAt = null;
  const waOn = () => !!(window.RP_WA && RP_WA.on());
  function showTip(html, x, y) {
    if (tipEl && (tipEl.localName === "wa-tooltip") !== waOn()) { tipEl.remove(); tipEl = null; }
    if (!tipEl && waOn()) {
      // the anchor by its id (wa-tooltip finds it through `for` when it is connected; an .anchor set by hand is not drawn)
      tipAt = h("span", { id: "pgtip-at", class: "pgtip-at", "aria-hidden": "true", style: "position:fixed;width:1px;height:1px;pointer-events:none;opacity:0" });
      tipEl = h("wa-tooltip", { class: "pgtip", for: "pgtip-at", trigger: "manual", placement: "bottom-start", distance: "14", "without-arrow": true, hidden: true });
      document.body.append(tipAt, tipEl);
    }
    if (!tipEl) { tipEl = h("div", { class: "pgtip", role: "tooltip", hidden: true }); document.body.append(tipEl); }
    tipEl.innerHTML = html; tipEl.hidden = false;
    if (tipEl.localName === "wa-tooltip") {
      tipAt.style.left = x + "px"; tipAt.style.top = y + "px";
      if (!tipEl.open) tipEl.open = true; else if (tipEl.popup) tipEl.popup.reposition();
      return;
    }
    const r = tipEl.getBoundingClientRect();
    tipEl.style.left = Math.max(8, Math.min(x + 14, innerWidth - r.width - 8)) + "px";
    tipEl.style.top = Math.max(8, Math.min(y + 14, innerHeight - r.height - 8)) + "px";
  }
  const hideTip = () => { if (tipEl) { tipEl.hidden = true; if (tipEl.localName === "wa-tooltip") tipEl.open = false; } };
  // Escape closes a chart's tooltip first (and nothing else); a second Escape is the shell's (it closes the popup)
  addEventListener("keydown", e => { if (e.key === "Escape" && tipEl && !tipEl.hidden) { hideTip(); e.stopImmediatePropagation(); } }, true);
  function withTip(el, html) {
    el.addEventListener("mousemove", e => showTip(html(), e.clientX, e.clientY));
    el.addEventListener("mouseleave", hideTip);
    el.addEventListener("focusin", () => { const r = el.getBoundingClientRect(); showTip(html(), r.left + 40, r.bottom - 10); });
    el.addEventListener("focusout", hideTip);
  }
  // the shell shows the page's title in its heading: the page itself starts with the line under it
  // the page's explanation: on a phone it folds behind "About this page" (web/phone.js), on a computer it is as it was
  /* A date typed as dd/mm/yyyy whatever the browser's language (package D: a browser's own date box follows its locale,
     mm/dd/yyyy in an en-US one), with a calendar button. The box's .value is the ISO day (2026-11-23), "" when what is
     typed is not a date; .typed is the text as typed. Its input and change events are the text box's. */
  function dateBox(o = {}) {
    const text = h("input", { type: "text", inputmode: "numeric", placeholder: "dd/mm/yyyy", "aria-label": o.label || "Date (dd/mm/yyyy)", class: "datebox-t", autocomplete: "off", maxlength: "10" });
    const pickr = h("input", { type: "date", tabindex: "-1", "aria-hidden": "true", class: "datebox-p", min: o.min || null, max: o.max || null });
    const btn = h("button", { type: "button", class: "datebox-b", "aria-label": "Choose the date on a calendar", title: "Choose on a calendar", html: svg('<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>', 16) });
    const box = h("span", { class: "datebox", id: o.id || null }, text, btn, pickr);
    const toIso = t => { const m = /^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})$/.exec(String(t).trim()); if (!m) return "";
      const [d, mo, y] = [+m[1], +m[2], +m[3]], dt = new Date(Date.UTC(y, mo - 1, d));
      return dt.getUTCDate() === d && dt.getUTCMonth() === mo - 1 ? `${y}-${String(mo).padStart(2, "0")}-${String(d).padStart(2, "0")}` : ""; };
    const toText = iso => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || ""); return m ? `${m[3]}/${m[2]}/${m[1]}` : ""; };
    Object.defineProperty(box, "value", { get: () => toIso(text.value), set: v => { text.value = toText(v); pickr.value = /^\d{4}-\d{2}-\d{2}$/.test(v || "") ? v : ""; } });
    Object.defineProperty(box, "typed", { get: () => text.value.trim() });
    box.focus = opts => text.focus(opts);
    box.value = o.value || "";
    btn.addEventListener("click", () => { pickr.value = box.value; try { pickr.showPicker(); } catch (e) { pickr.focus(); } });
    pickr.addEventListener("change", () => { box.value = pickr.value; text.dispatchEvent(new Event("input", { bubbles: true })); text.dispatchEvent(new Event("change", { bubbles: true })); });
    return box;
  }
  // a page's or a panel's method: one plain line stays in view; how it is worked out folds behind "How this is worked out"
  function how(...kids) {
    kids = kids.flat(Infinity).filter(k => k !== null && k !== undefined && k !== false && k !== "");
    if (!kids.length) return null;
    return h("details", { class: "howfold" }, h("summary", {}, "How this is worked out"), kids.map(k => typeof k === "string" ? h("p", {}, k) : k));
  }
  // pageHead(title, lead, method...): the lead in one line, the method folded under it
  function pageHead(title, sub, ...method) {
    const fold = how(method), p = fold ? h("div", { class: "sub leadbox" }, h("p", { class: "lead" }, sub), fold) : h("p", { class: "sub" }, sub);
    return window.RPPhone ? RPPhone.about(p) : [p];
  }

  // ------------------------------------------------------------------ tables
  const PCT_COLS = /^(Within |.*\(share\)|Share of total)/;
  // one style for figures app-wide: Indian grouping, a true minus, Rs a metre with 2 decimals, a % with 1, metres with none;
  // a date as "23 Nov 2026"
  const ISO_DAY = /^\d{4}-\d{2}-\d{2}(?:[T ][0-9:.]+Z?)?$/;
  function cellText(col, v) {
    if (blank(v)) return "";
    if (typeof v === "number") {
      if (PCT_COLS.test(col)) return pct(v, 1);
      if (/year|ne\b|count|code/i.test(col) && Number.isInteger(v)) return String(v);
      if (/Rs\/m\b|Rs a metre|Rs per metre/i.test(col)) return fmt(v, 2);
      if (/%/.test(col)) return fmt(v, 1);
      if (/^metres\b|\bmetres$/i.test(col)) return fmt(v, 0);
      if (Number.isInteger(v)) return fmt(v, 0);
      return tidy(v, 3).toLocaleString("en-IN", { maximumFractionDigits: Math.abs(v) < 10 ? 3 : 2 }).replace("-", "−");
    }
    if (typeof v === "string" && ISO_DAY.test(v)) return day(v.slice(0, 10));
    if (/basis/i.test(col)) return plainBasis(v);
    return words(String(v));
  }
  /* the rate master's Basis said in buyer's words (display only: the value kept is unchanged): its first workbook, the
     rates set or checked from past purchases */
  /* IA v3 part F (a mill's rate card beside Standard): whether a figure as typed ("1,234", " 0.40") is the same as another
     (numbers compared as numbers, the thousands commas dropped as the server drops them; words as words), and a difference
     said with its sign in the column's own way ("+0.03", "−2.0%") */
  const figureText = v => String(v ?? "").trim().replace(/,/g, "");
  function sameFigure(a, b) {
    const x = figureText(a), y = figureText(b);
    if (x === "" || y === "") return x === y;
    const p = Number(x), q = Number(y);
    return Number.isFinite(p) && Number.isFinite(q) ? Math.abs(p - q) < 1e-9 : String(a).trim() === String(b).trim();
  }
  /* a typed figure (Dec 11 review, 12 Dec 2026; the server's twin is rules/rates.py typed_number): a plain decimal, commas only
     as real grouping, Indian (1,23,456.50) or Western (123,456.50); the number, or null ("1,45", "0x10", "1e2", Infinity) */
  const TYPED_NUMBER = /^[+-]?(?:\d+(?:\.\d+)?|\.\d+|\d{1,2}(?:,\d{2})*,\d{3}(?:\.\d+)?|\d{1,3}(?:,\d{3})+(?:\.\d+)?)$/;
  const typedNumber = v => {
    if (typeof v === "number") return Number.isFinite(v) ? v : null;
    const t = String(v ?? "").trim();
    return TYPED_NUMBER.test(t) ? Number(t.replace(/,/g, "")) : null;
  };
  const signedFigure = (col, v) => (v > 0 ? "+" : "−") + cellText(col, Math.abs(Number(Number(v).toPrecision(10))));
  // text put inside a tooltip's or chart's HTML (showTip): a name or note a person typed is shown, never read as HTML
  const esc = t => String(t ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  function plainBasis(text) {
    const t = words(String(text));
    if (t === "V1 workbook") return "First costing workbook";
    let m = /^Pilot calibration (\d{1,2} \w{3} \d{4})(.*)$/.exec(t); if (m) return `Set from past purchases (${m[1]})${m[2]}`;
    m = /^Pilot-checked (\d{1,2} \w{3} \d{4})(?: \(unchanged\))?(.*)$/.exec(t); if (m) return `Checked against past purchases (${m[1]})${m[2]}`;
    return t.replace(/\bV1 workbook\b/g, "first costing workbook").replace(/\bPilot calibration\b/g, "set from past purchases").replace(/\bPilot-checked\b/g, "checked against past purchases");
  }
  /* the rate master's own words said for a buyer, wherever they show (display only: what is kept is unchanged): its notes'
     "V1" (its first workbook), the order size slab that meets the next at 3,000 m (an order of 3,000 m is in "3,000 m and
     above", as the purchase orders are put in a slab), and a switch's note */
  const sizeLabel = v => String(v).replace(/^1,000 to 3,000 m$/, "1,000 to 2,999 m");
  function words(t) {
    return sizeLabel(String(t)).replace(/\bthe V1 workbook\b/g, "the first costing workbook").replace(/\bthe V1 corrections\b/g, "the corrections to the first costing workbook")
      .replace(/Remove this row to add them again\.?/, "If this row is deleted, the app adds them again.")
      .replace(/\b(\d{4})-(\d{2})-(\d{2})\b(?![-\d])/g, m => /year-month-day/.test(t) ? m : day(m));          // an ISO day inside a note
  }
  function basisTag(text) {
    const t = String(text);
    if (t.startsWith("Placeholder")) return h("span", { class: "tag warn", title: words(t) }, "⚠ " + t);
    if (t === "Not set") return h("span", { class: "tag flat" }, t);
    return plainBasis(t);           // said in words, the value itself unchanged
  }
  function dataTable(data, opts = {}) {
    const { columns, rows } = data;
    const numeric = columns.map((c, i) => rows.length > 0 && rows.every(r => blank(r[i]) || typeof r[i] === "number"));
    const body = h("tbody");
    const paint = list => fill(body, list.map(r => {
      const tr = h("tr", { class: opts.onRow ? "click" : null, tabindex: opts.onRow ? "0" : null },
        r.map((v, i) => h("td", { class: numeric[i] ? "n" : (typeof v === "string" && v.length > 60 ? "wrap" : null) },
          /basis/i.test(columns[i]) && !blank(v) ? basisTag(v) : cellText(columns[i], v))));
      if (opts.onRow) { tr.addEventListener("click", () => opts.onRow(r)); tr.addEventListener("keydown", e => { if (e.key === "Enter") opts.onRow(r); }); }
      return tr;
    }));
    paint(rows);
    const table = h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": opts.label || "Table" },
      h("table", {}, h("thead", {}, h("tr", {}, columns.map((c, i) => h("th", { class: numeric[i] ? "n" : null, scope: "col", title: (opts.titles || {})[c] || null }, c)))), body));          // titles: the technical term behind a plain heading
    if (!rows.length) return h("p", { class: "empty" }, opts.empty || "No rows.");
    if (!opts.filter) return table;
    const count = h("span", { class: "sub", style: "margin:0" }, `${rows.length} rows`);
    const input = h("input", { class: "filter", type: "search", placeholder: "Filter rows...", "aria-label": "Filter rows", style: "max-width:280px", value: opts.query || "" });
    const apply = () => {
      const q = input.value.trim().toLowerCase();
      const list = q ? rows.filter(r => r.some(v => String(v ?? "").toLowerCase().includes(q))) : rows;
      paint(list); count.textContent = `${list.length} of ${rows.length} rows`;
    };
    input.addEventListener("input", apply); if (opts.query) apply();
    return h("div", {}, h("div", { class: "card-head" }, input, count), table);
  }

  /* Part F3-B (GP, 4 Dec 2026: every list the same table tool): dataTable's list ({columns, rows: [[values]]}) in the shared
     table (RP.grid, web/pages/grid.js) held in the browser: sort by a heading, the search, Columns…, Export as shown (to the
     page's own address, opts.export: {url, method: "POST", name}), a phone's cards, the view kept (opts.id). The cells as
     dataTable says them; a row's click (opts.onRow) as dataTable's; opts.hide: the columns (by place) hidden at first. */
  // a cell's sort value (the 1st review of F3-B): a day, a time or a month said in words ("09 Dec 26", "09 Dec 26 9:05 PM", "4 Dec 2026", "Jan 2026") or written
  // as ISO, in time order; a figure said in words ("−3.2", "1,23,456", "+1.2 [−0.3, 2.1]", "12%") as its number; a
  // dash as a blank; else its text (after the numbers, whichever way: RP.grid)
  const MONTH_NO = Object.fromEntries(MON.map((m, i) => [m.toLowerCase(), i + 1]));
  function sortKey(v) {
    if (blank(v)) return null;
    if (typeof v === "number") return Number.isFinite(v) ? v : null;
    const t = String(v).trim();
    if (!t || /^[—–-]$/.test(t)) return null;
    let m = /^(\d{4})-(\d{2})(?:-(\d{2}))?(?![\d])/.exec(t);
    if (m) return +m[1] * 10000 + +m[2] * 100 + (+m[3] || 0);
    m = /^(?:(\d{1,2})\s+)?([A-Za-z]{3})[a-z]*\.?\s+(\d{4}|\d{2})(?:,?\s+(\d{1,2}):(\d{2})\s*([AP]M))?$/i.exec(t);          // "09 Dec 26 9:05 PM" too
    if (m && MONTH_NO[m[2].toLowerCase()]) return (m[3].length === 2 ? 2000 + +m[3] : +m[3]) * 10000 + MONTH_NO[m[2].toLowerCase()] * 100 + (+m[1] || 0)
      + (m[4] ? ((+m[4] % 12) + (/p/i.test(m[6]) ? 12 : 0) + +m[5] / 60) / 24 : 0);
    m = /^([+\-\u2212]?)\s?(\d[\d,]*(?:\.\d+)?)(?=$|%|\s)/.exec(t);
    if (m) { const n = Number(m[2].replace(/,/g, "")); if (Number.isFinite(n)) return m[1] && m[1] !== "+" ? -n : n; }
    return t;
  }
  function dataGrid(data, opts = {}) {
    const { columns, rows } = data;
    if (!rows.length) return h("p", { class: "empty" }, opts.empty || "No rows.");
    const numeric = columns.map((c, i) => rows.every(r => blank(r[i]) || typeof r[i] === "number"));
    // opts.ids: the columns' own ids (kept in a saved view), where their places can change (a method added); else c0, c1…
    const ids = columns.map((c, i) => (opts.ids && opts.ids[i]) || "c" + i);
    const cols = columns.map((c, i) => ({ id: ids[i], at: i, head: c || "—", num: numeric[i], pin: i === 0, hidden: (opts.hide || []).includes(i) || null, wide: !numeric[i] && rows.some(r => typeof r[i] === "string" && r[i].length > 60),
      value: r => blank(r[i]) ? null : typeof r[i] === "number" ? r[i] : /basis/i.test(c) ? plainBasis(r[i]) : cellText(c, r[i]),
      sortBy: r => sortKey(r[i]),
      cell: r => /basis/i.test(c) && !blank(r[i]) ? basisTag(r[i]) : cellText(c, r[i]) }));
    // a phone's card: the columns shown (Columns… and the ones hidden at first kept off it), in their order
    const card = (r, shown) => {
      const on = (shown || cols).filter(c => c.at > 0);
      return { title: cellText(columns[0], r[0]), sub: on.map(c => c.num || blank(r[c.at]) ? null : `${columns[c.at]}: ${cellText(columns[c.at], r[c.at])}`).filter(Boolean).join(" · "),
        figs: on.map(c => c.num ? [columns[c.at], cellText(columns[c.at], r[c.at])] : null).filter(Boolean) };
    };
    const g = RP.grid({ id: opts.id, label: opts.label || "Table", unit: opts.unit, local: { rows: () => rows }, export: opts.export,
      search: opts.filter ? { placeholder: "Filter rows…", label: "Filter rows" } : null, onRow: opts.onRow, sort: opts.sort,
      columns: cols, empty: () => "No row matches the filter.", card });
    return g.node();
  }

  /* A table as inputs: change cells, add or remove rows, save the whole sheet back to the rate master.
     The server checks it (numbers where numbers belong, no duplicate keys, the example still costs).
     opts.parts (IA v3, Rates and settings: one Edit for the several tables of a chip): no Save or Cancel of its own; gives
     { node, rows(), changed(), saved(rows) } for the chip's one Save (saved: the rows just saved become the baseline). */
  function editTable(t, sheet, done, opts = {}) {
    const numeric = t.columns.map((c, i) => !(sheet === "Settings" && c === "Value") && t.rows.length > 0 && t.rows.every(r => blank(r[i]) || typeof r[i] === "number"));
    const body = h("tbody");
    // package D: a Basis is shown in words and an ISO date as dd/mm/yyyy; what is saved is the value as it was unless changed
    const dates = t.columns.map((c, i) => t.rows.length > 0 && t.rows.every(r => blank(r[i]) || (typeof r[i] === "string" && /^\d{4}-\d{2}-\d{2}$/.test(r[i]))) && t.rows.some(r => !blank(r[i])));
    const shownAs = (c, i, v) => blank(v) ? "" : /basis/i.test(c) ? plainBasis(v) : dates[i] ? String(v).replace(/^(\d{4})-(\d{2})-(\d{2})$/, "$3/$2/$1") : v;
    const addRow = r => {
      const tr = h("tr", {}, t.columns.map((c, i) => h("td", {}, h("input", { class: "cell" + (numeric[i] ? " n" : ""), type: numeric[i] ? "number" : "text", step: numeric[i] ? "any" : null,
        value: r ? shownAs(c, i, r[i]) : "", "data-orig": r && !blank(r[i]) ? String(r[i]) : null, placeholder: dates[i] ? "dd/mm/yyyy" : null, "aria-label": c }))),
        h("td", {}, h("button", { class: "icon-btn sm", type: "button", "aria-label": "Remove this row", title: "Remove this row", onclick: () => tr.remove() }, "×")));
      body.append(tr); return tr;
    };
    t.rows.forEach(addRow);
    const msg = h("div", { "aria-live": "polite" });
    const back = (inp, i) => {         // what is saved: the value kept where the words shown were not changed; a dd/mm/yyyy date as ISO
      const v = inp.value.trim(), orig = inp.dataset.orig;
      if (orig !== undefined && v === String(shownAs(t.columns[i], i, orig))) return numeric[i] ? Number(orig) : orig;
      if (dates[i]) { const m = /^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})$/.exec(v); if (m) return `${m[3]}-${m[2].padStart(2, "0")}-${m[1].padStart(2, "0")}`; }
      return numeric[i] ? Number(v) : v;
    };
    const collect = () => [...body.rows].map(tr => [...tr.querySelectorAll("input")].map((inp, i) => inp.value.trim() === "" ? null : back(inp, i)));
    const wrap = () => h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Editing " + t.label }, h("table", { class: "edit" }, h("thead", {}, h("tr", {}, t.columns.map(c => h("th", { scope: "col" }, c)), h("th", {}, h("span", { class: "visually-hidden" }, "Remove")))), body));
    const addBtn = () => h("button", { class: "btn", type: "button", onclick: () => { addRow(null).querySelector("input").focus(); } }, "Add a row");
    if (opts.parts) {
      let first = JSON.stringify(collect());
      // base: the rate version the table was read at (GET /api/table), sent back with the save so a save by someone since is refused
      return { node: h("div", {}, wrap(), h("div", { class: "row-actions" }, addBtn())), rows: collect, changed: () => JSON.stringify(collect()) !== first, saved: rows => { first = JSON.stringify(rows); }, columns: t.columns, label: t.label, base: t.rate_version };
    }
    const save = h("button", { class: "btn primary", type: "button", onclick: async () => {
      const rows = collect();
      if (opts.beforeSave && !(await opts.beforeSave(rows))) return;      // a page's own question first (Yarn prices: prices removed, part K)
      save.disabled = true;
      // base_version: the rate version this table was read at; someone's save since is refused (409) and what was typed stays on screen
      try { await api("/api/table/" + sheet, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ columns: t.columns, rows, base_version: t.rate_version }) }); state.meta = await getJSON("/api/meta"); state.dash = null; toast("Saved to the rate master"); done(); }
      catch (e) { fill(msg, h("div", { class: "notice err", role: "alert", "data-stale": e.status === 409 ? "rates" : null }, e.message)); save.disabled = false; }
    } }, "Save");
    return h("div", {},
      wrap(),
      msg,
      h("div", { class: "row-actions" }, save, addBtn(), h("button", { class: "btn", type: "button", onclick: done }, "Cancel")),
      h("p", { class: "sub", style: "margin:12px 0 0" }, "Saving changes the rate master for every costing from now on. The first change of each day keeps a dated copy of the workbook beside it."));
  }
  function tableCard(sheet, title, opts = {}) {
    const box = h("div"), editBtn = h("button", { class: "btn", type: "button" }, "Edit");
    const view = async () => { editBtn.hidden = !state.meta.editable.includes(sheet) || !allowed("do:edit_rates"); const t = await getJSON("/api/table/" + sheet); fill(box, dataTable(t, { filter: t.rows.length > 12, label: t.label, query: opts.query })); };
    editBtn.addEventListener("click", async () => { editBtn.hidden = true; fill(box, editTable(await getJSON("/api/table/" + sheet), sheet, view)); });
    const card = h("div", { class: "card" }, h("div", { class: "card-head" }, h("h2", {}, title), h("div", { style: "display:flex;gap:8px;flex-wrap:wrap" }, opts.extra, editBtn)), box);
    return view().then(() => card);
  }
  /* part P2 (gap study row 9): a mill's average gap against its own band, as a bar about 0: the band (the range against
     should-cost of the same fabrics its gap is over, weighted as the gap is, rules/supplier.py _bought_line) shaded, the bar red when the gap is
     above the band and green otherwise, and the same in words beside it. span: the per cent either side the bars of one list
     share, so they compare. x: {gap, band_lo, band_hi, against}. */
  function bandBar(x, span) {
    if (x.gap === null || x.gap === undefined) return h("span", { class: "bandbar-none" }, "not costed");
    const s = Math.max(span || 0, Math.abs(x.gap), Math.abs(x.band_lo || 0), Math.abs(x.band_hi || 0), 5);
    const at = v => 50 + Math.max(-50, Math.min(50, v / s * 50));
    const sign = v => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(1) + "%";
    const where = x.against === "above" ? "above its band" : x.against === "below" ? "below its band" : x.against === "inside" ? "inside its band" : x.band_note ? "band still being worked out" : "no band yet";
    const band = x.band_lo === null || x.band_lo === undefined ? "" : ` (${sign(x.band_lo)} to ${sign(x.band_hi)})`;
    const words_ = `${sign(x.gap)}: ${where}${band}`;
    const lo = Math.min(0, x.gap), hi = Math.max(0, x.gap);
    return h("span", { class: "bandbar " + (x.against || "none"), title: x.band_note || "Average gap to should-cost against this mill's own band: the range against should-cost of the same fabrics, weighted as the gap is (by the rupees of their should-cost)" },
      h("span", { class: "bb-track", role: "img", "aria-label": words_ },
        x.band_lo === null || x.band_lo === undefined ? null : h("span", { class: "bb-band", style: `left:${at(x.band_lo)}%;width:${Math.max(0.5, at(x.band_hi) - at(x.band_lo))}%` }),
        h("span", { class: "bb-zero" }),
        h("span", { class: "bb-bar", style: `left:${at(lo)}%;width:${Math.max(0.8, at(hi) - at(lo))}%` })),
      // the gap and where it sits, then the band: two unbreakable pieces, so a narrow cell puts the band on a second line
      // whole instead of cutting it short (a mill above its band: "+12.3%: above its band" / "(−5.0% to +3.1%)")
      h("span", { class: "bb-words" }, h("span", {}, `${sign(x.gap)}: ${where}`), band ? h("span", {}, band) : null));
  }

  /* part P2 (gap study row 13): who saved the rates in use and when, under the page's title; for an admin (with user roles on)
     the versions before it, each with "Go back to this version", asked in the one confirm box and kept in the change record
     (rules/rate_versions.py). reopen: draws the table shown again once the rates have changed. */
  // who did something: their name (Users and roles), the address in the hover; the address itself when there is no name
  // (GP, 13 Dec 2026). who: the address (or "AI assistant"), name: the name the server gave for it ("" when none)
  const byWho = (who, name) => name ? h("span", { class: "bywho", title: who }, name) : (who || "");
  const byWords = v => v.by ? ["by ", byWho(v.by, v.by_name)] : [v.by_words || "with no one signed in"];
  // when a version was saved, as GP wrote it (17 Dec 2026): "15 Dec 2026, 12:39 AM" in India time; the server's words when
  // its time cannot be read
  const savedAt = v => { const t = india(v.saved_at); if (!t) return v.saved_words || ""; const hr = t.getUTCHours();
    return `${t.getUTCDate()} ${MON[t.getUTCMonth()]} ${t.getUTCFullYear()}, ${hr % 12 || 12}:${two(t.getUTCMinutes())} ${hr < 12 ? "AM" : "PM"}`; };
  async function savedLine(el, reopen) {
    let d;
    try { d = await getJSON("/api/rates/versions?limit=10"); } catch (e) { fill(el, h("p", { class: "sub" }, "Who last saved the rates could not be read: " + e.message)); return; }
    if (!d.in_use) { fill(el); return; }
    const said = v => String(v.reason || "").replace(/^Table edited: (\w+)$/, (_, s) => "Table edited: " + ((state.meta && state.meta.tables && state.meta.tables[s]) || s.replace(/_/g, " ")));
    const u = d.in_use;
    const goBack = async v => {
      const w = x => x.by ? `by ${x.by_name || x.by}` : x.by_words;
      const yes = await window.confirmBox("Go back to this version?", `The rates saved ${v.saved_words} ${w(v)} (${said(v)}) become the rates in use again, as a new version. `
        + `The rates in use now (saved ${u.saved_words} ${w(u)}) are kept, so you can come back to them the same way. Every should-cost is worked out again on them, for everyone.`, "Go back to this version", { danger: true });
      if (!yes) return;
      try {
        const r = await (await postJSON("/api/rates/restore", { version_id: v.id, in_use_id: u.id })).json();
        state.meta = await getJSON("/api/meta"); state.dash = null; toast(r.words);
        await reopen(); savedLine(el, reopen);
      } catch (e) { toast(e.message, false); savedLine(el, reopen); }
    };
    // the line reads "Saved <day, time>" (and "by <name>" when known) only; the version's change note is in Versions, beside
    // the version in use (GP, 17 Dec 2026: no explanation text on a page)
    const earlier = d.can_go_back ? d.earlier : [];
    fill(el, h("p", { class: "sub savedby" }, `Saved ${savedAt(u)}`, ...(u.by ? [" ", ...byWords(u)] : [])),
      // folded away until the page's Versions button opens it (rate card, Calculation settings); closing it hides it again
      earlier.length || u.reason ? h("details", { class: "howfold versions", hidden: true, ontoggle: e => { if (!e.currentTarget.open) e.currentTarget.hidden = true; } }, h("summary", {}, "Versions"),
        earlier.length && d.note ? h("p", { class: "sub" }, d.note) : null,
        h("ul", { class: "verlist" }, h("li", { class: "inuse", "data-version": String(u.id) }, h("span", {}, h("b", {}, u.saved_words), u.by ? [" ", ...byWords(u)] : null, u.reason ? h("span", { class: "muted" }, ` · ${said(u)}`) : null),
          h("span", { class: "tag ok" }, "in use")), earlier.map(v => h("li", { "data-version": String(v.id) }, h("span", {}, h("b", {}, v.saved_words), " ", ...byWords(v), h("span", { class: "muted" }, ` · ${said(v)}`),
          v.same_as_in_use ? h("span", { class: "tag ok" }, "the same as the rates in use") : null),
          v.same_as_in_use ? null : h("button", { class: "btn", type: "button", onclick: () => goBack(v) }, "Go back to this version"),
          // an admin's Delete forever (GP, 15-16 Dec 2026): one click; the version in use is never listed here, and the server refuses it
          mayDeleteForever() ? h("button", { class: "btn danger del-forever", type: "button", "data-del": "rate_version", onclick: async () => {
            try { await deleteForever("rate_version", [v.id]); } catch (e) { toast(e.message, false); }
            savedLine(el, reopen); } }, "Delete forever") : null))),
        d.more ? h("p", { class: "sub" }, "Older versions are kept too: the AI assistant can list them all.") : null) : null);
  }

  /* part P2 (gap study row 14): what each allowance is worked on, in a line each, under its table (engine.py) */
  const HINTS = {
    Class_Defaults: [["Warp crimp", "On the warp yarn's weight: × (1 + crimp)."], ["Warp wastage", "On the warp yarn's weight after crimp: × (1 + wastage)."],
      ["Weft crimp (old method only)", "Used only when the Weft method (Calculation settings) is Old."], ["Weft wastage", "On the weft yarn's weight, on the reed space: × (1 + wastage)."],
      ["Process wastage", "Weaving wastage: on the woven cloth (yarn, yarn dyeing, sizing, weaving) only; finishing and dyeing take the final process wastage by route."],
      ["Overhead", "On the base, beside the wastages (not on top of them), unless Overhead on (Calculation settings) is Base + wastage."],
      ["Margin", "On the base, the wastages and overhead."]],
    Settings: [
      ["Overhead on", "Base (the default): overhead is a share of the base. Base + wastage: of the base and the wastages (weaving and final process)."], ["Reed space factor", "Reed space = finished width × this, where the reed space is left blank."],
      ["Yarn weight constant K", "Kilos of yarn for one end a metre long at count 1: the warp's weight is this × ends an inch × width in inches ÷ count."]],
    Order_Slab: [["Overhead add (points)", "Added to the overhead on the conversion lines only (dyeing, sizing, weaving, finishing), never on the yarn."]],
    Mill_Tier: [["Overhead add (points)", "Added to the overhead per cent of the mill's tier."], ["Margin add (points)", "Added to the margin per cent of the mill's tier."]],
  };
  function allowanceHints(sheet, t) {
    const hs = (HINTS[sheet] || []).filter(([name]) => t.columns.includes(name) || (sheet === "Settings" && t.rows.some(r => r[0] === name)));
    return hs.length ? h("dl", { class: "hints", "aria-label": "What each figure is worked on" }, hs.map(([name, line]) => [h("dt", {}, name), h("dd", {}, line)])) : null;
  }

  const GROUP_COLOR = ["--g1", "--g2", "--g3", "--g4", "--g5", "--g6", "--g7", "--g8"];

  /* ------------------------------------------------------------------ the ⓘ beside the title (CLAUDE.md rule 5, IA v3)
     A page says one line at most; the rest is behind an ⓘ beside the section's title, opened by a click (or Enter), closed
     by a click outside it or Esc. A page asks for it while it draws: ctx.info(text or node, ...) (nothing given: no ⓘ).
     It sits in the frame's heading (.framehead .headrow), drawn by the shell (web/rightcost.js renderPage), which puts it
     back with placeInfo(box) when it draws the heading again over the same page. */
  // label: the button's name for a screen reader ("About this page"; an ⓘ beside a section's heading or a tile names its own,
  // "About <the section>")
  // In Web Awesome once its components are in (dec11 C11): the words open in a wa-tooltip under the ⓘ (opened and closed by
  // the click, as before; its words can be selected); the ⓘ keeps its own name ("About this page")
  function infoBtn(parts, label) {
    let pop = h("div", { class: "pginfo-pop", role: "note", hidden: true }, parts.map(x => typeof x === "string" ? h("p", {}, x) : x));
    const btn = h("button", { type: "button", class: "pginfo-btn", "aria-label": label || "About this page", "aria-expanded": "false" }, "\u24D8");
    const wrap = h("span", { class: "pginfo" }, btn, pop);
    const close = () => { pop.hidden = true; if (pop.localName === "wa-tooltip") pop.open = false; btn.setAttribute("aria-expanded", "false"); document.removeEventListener("click", outside, true); document.removeEventListener("keydown", esc, true); };
    const outside = e => { if (!wrap.contains(e.target)) close(); };
    const esc = e => { if (e.key === "Escape") { e.stopPropagation(); close(); btn.focus(); } };
    btn.addEventListener("click", () => {
      if (!pop.hidden) return close();
      if (pop.localName !== "wa-tooltip" && waOn()) {
        const t = h("wa-tooltip", { class: "pginfo-pop", role: "note", trigger: "manual", placement: "bottom-start", distance: "6", "without-arrow": true, hidden: true });
        t.append(...pop.childNodes); pop.replaceWith(t); pop = t;
      }
      pop.hidden = false;
      // its anchor is set once it has drawn (its first update clears an anchor set before: it has no `for`, which would
      // also name the ⓘ by the words), then it opens
      if (pop.localName === "wa-tooltip") { const t = pop; t.updateComplete.then(() => { if (t.hidden) return; t.anchor = btn; t.open = true; }); }
      btn.setAttribute("aria-expanded", "true");
      document.addEventListener("click", outside, true); document.addEventListener("keydown", esc, true);
    });
    return wrap;
  }
  function placeInfo(box) {
    const head = box && box.previousElementSibling, row = head && head.classList.contains("framehead") ? head.querySelector(".headrow") : null;
    if (!row) return;
    row.querySelectorAll(":scope > .pginfo").forEach(e => e.remove());
    if (box.rpInfo && box.rpInfo.length) row.append(infoBtn(box.rpInfo));
  }

  /* ------------------------------------------------------------------ the page frame's pieces (Look v2, GP 10 Dec 2026)
     One breadcrumb, one title row and one tab row for every page; the shell draws its own heading with them, and a page that
     draws its own heading (step 2) calls them in place of its own copy. Their look is the shell's .crumb, .headrow, .title and
     .tabs (web/rightcost.css), sized from the type scale here (web/pages/common.css). */
  // the breadcrumb: Home's icon, then each part (words, or [words, "#address"] for a link), one " › " between, spaced alike
  function crumb(...parts) {
    const icon = typeof ICONS === "object" && ICONS.home          // the shell's icon (web/shell-base.js), as its own crumb draws it
      ? `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" width="12" height="12">${ICONS.home}</svg>` : "Home";
    const home = h("a", { href: "#dashboard", "aria-label": "Home", html: icon });
    const out = [home];
    parts.filter(x => x !== null && x !== undefined && x !== "").forEach(x => {
      out.push(h("span", { class: "crumb-sep", "aria-hidden": "true" }, " › "));
      out.push(Array.isArray(x) ? h("a", { href: x[1] }, x[0]) : typeof x === "string" ? h("span", {}, x) : x);
    });
    return h("nav", { class: "crumb", "aria-label": "Breadcrumb" }, out);
  }
  // a card's heading (GP, 17 Dec 2026: no explanation text on a page): its title, and the words that sat under it behind an ⓘ
  // beside it; tag: the heading's level (h2 by default)
  function cardHead(title, info, tag) {
    const parts = [info].flat(Infinity).filter(x => x !== null && x !== undefined && x !== false && x !== "");
    return h("div", { class: "card-head" }, h("div", { class: "kit-head" }, h(tag || "h2", {}, title), parts.length ? infoBtn(parts, "About " + (typeof title === "string" ? title : "this part")) : null));
  }
  // the title row: the page's title, and the ⓘ beside it when there is more to say (one line on the page at most, rule 5)
  function titleRow(title, ...info) {
    const parts = info.filter(x => x !== null && x !== undefined && x !== "");
    return h("div", { class: "headrow" }, h("h1", { class: "title", style: "cursor:default" }, title), parts.length ? infoBtn(parts) : null);
  }
  // a tab row (an element of .tab buttons, the one picked .on): it slides sideways when the tabs do not fit (a phone), keeps
  // the tab picked in view, and fades the edge that has more tabs beyond it
  function tabRow(el) { return slideRow(el, "rp-tabrow", ".tab.on, [aria-selected=\"true\"]"); }
  // a row of pill chips under the tab row (Purchases' Order · Order group, Yarn forecast's, Yarn prices' All · Cotton ...):
  // one row that slides sideways on a phone, as the tab row does, with the chip picked in view (GP, 13 Dec 2026); a computer
  // wraps them as before (web/pages/common.css .rp-chiprow)
  function chipRow(el) { return slideRow(el, "rp-chiprow", ".on, [aria-selected=\"true\"], [aria-pressed=\"true\"], [aria-current=\"page\"]"); }
  /* a sub-tab switch (GP, 17 Dec 2026, "sub tab, sub of sub tab ... take table toolbar"; Right cost is the model for space):
     the second level of a page (Purchases' Order · Order group, Yarn forecast's Forecast · Fabric cost ahead ...) as one small
     segmented switch at the left of the page's table toolbar, the height of the toolbar's controls, the one picked aqua.
     items: [[address, words, picked, extra attributes]]; a link each, so a click (or a middle click) opens that page. */
  function subSwitch(label, items, cls) {
    // where it slides sideways (a phone), the one picked is kept in view, as a tab row's
    return slideRow(h("nav", { class: "subseg" + (cls ? " " + cls : ""), "aria-label": label }, items.map(([href, words, on, attrs]) =>
      h("a", Object.assign({ class: "subseg-b" + (on ? " on" : ""), href, "aria-current": on ? "page" : null }, attrs || {}), words))), "rp-segrow", ".on");
  }
  /* a page's switch where it has no toolbar at all (Yarn forecast): beside the tab row in the frame's head, put back by the
     shell when it draws the heading again over the same page (as the ⓘ is) */
  function placeSwitch(box) {
    const head = box && box.previousElementSibling, row = head && head.classList.contains("framehead") ? head.querySelector(".tabsrow > div") : null;
    if (!row) return;
    row.querySelectorAll(":scope > .subseg:not(.secseg)").forEach(e => e.remove());          // the shell's own (a section's) stays
    if (box.rpSwitch) row.append(box.rpSwitch);
  }
  /* the page's status and its main buttons on the title row (GP, 17 Dec 2026, "Right cost is the model for space": Saved <date>
     and Save beside the title, never a row of their own), at the row's right; put back by the shell when it draws the
     heading again over the same page (as the ⓘ and the switch are). A page with no frame heading (a popup) keeps them where
     it drew them. */
  function placeActs(box) {
    const head = box && box.previousElementSibling, row = head && head.classList.contains("framehead") ? head.querySelector(".tabsrow") : null;
    if (!row) return false;
    row.querySelectorAll(":scope > .headacts").forEach(e => e.remove());
    if (box.rpActs && box.rpActs.length) row.append(h("div", { class: "headacts pg" }, box.rpActs));          // .pg: the page's own looks (and names) reach them
    return true;
  }
  /* a slim strip of key figures (GP, 17 Dec 2026: no tiles taking a third of the screen): one row, each figure its label,
     its value and its short line, the line cut with "…" and whole on hover; the tiles' own ⓘ kept. items: .stile nodes
     (the purchases' keyTile, a page's own tile) or [label, value, line, cls]. */
  function kpiStrip(...items) {
    const one = x => {
      if (!Array.isArray(x)) return x;
      const [label, value, line, cls] = x;
      return h("div", { class: "stile" + (cls ? " " + cls : "") }, h("div", { class: "sl" }, label), h("div", { class: "sb" }, value), line ? h("div", { class: "ss" }, line) : null);
    };
    const kids = items.flat(Infinity).filter(x => x !== null && x !== undefined && x !== false).map(one);
    kids.forEach(k => { const ss = k.querySelector && k.querySelector(":scope > .ss:not(.printonly)"); if (ss && !ss.title) ss.title = ss.textContent; });
    return h("div", { class: "kpistrip stiles", role: "group", "aria-label": "Key figures" }, kids);          // .stiles: still the page's key figures (the checks, print)
  }
  function slideRow(el, cls, picked) {
    if (!el || el.rpTabRow) return el;
    el.rpTabRow = true; el.classList.add(cls);
    const fade = () => { const max = el.scrollWidth - el.clientWidth; el.classList.toggle("fade-l", max > 1 && el.scrollLeft > 1); el.classList.toggle("fade-r", max > 1 && el.scrollLeft < max - 1); };
    // a row made before its page is on screen (a page drawn after its data came: Yarn forecast's chips) waits for it, a second at most
    let tries = 60;
    const settle = () => {
      if (!el.isConnected) { if (--tries > 0) requestAnimationFrame(settle); return; }
      const on = el.querySelector(picked);
      if (on && el.scrollWidth > el.clientWidth + 1) {
        const left = on.getBoundingClientRect().left - el.getBoundingClientRect().left + el.scrollLeft, right = left + on.offsetWidth;          // where it sits in the row, whatever the row's offset parent
        if (left < el.scrollLeft || right > el.scrollLeft + el.clientWidth) el.scrollLeft = Math.max(0, left - (el.clientWidth - on.offsetWidth) / 2);
      }
      fade();
    };
    el.addEventListener("scroll", fade, { passive: true });
    if (typeof ResizeObserver === "function") new ResizeObserver(fade).observe(el);
    requestAnimationFrame(settle);
    return el;
  }
  // the charts' colours, from the palette (aqua, navy, a warm tone): the CSS variables, or their values now (light or dark)
  const CHART = ["--rp-chart-1", "--rp-chart-2", "--rp-chart-3"];
  const chartColor = i => getComputedStyle(document.documentElement).getPropertyValue(CHART[((i % CHART.length) + CHART.length) % CHART.length]).trim();

  // ------------------------------------------------------------------ showing a page
  /* Draws page id into box, the shell's scrolling box for it: "Loading..." first, then the page. A page drawn again
     over itself (ctx.reload) or replaced by another before it finished is never painted twice. */
  async function show(id, arg, box, ctx = {}) {
    const p = pages[id], token = box.rpToken = Symbol(), fresh = !!ctx.freshMeta;
    const root = h("div", { class: p.look === "shell" ? "pgshell" : "pg" });
    const was = box.dataset.page;
    box.dataset.page = id;
    ctx = Object.assign({ inPopup: false }, ctx, { root: box, freshMeta: false, reload: () => show(id, arg, box, ctx),
      info: (...parts) => { if (box.rpToken !== token) return; box.rpInfo = parts.filter(x => x !== null && x !== undefined && x !== ""); placeInfo(box); },
      headSwitch: node => { if (box.rpToken !== token) return; box.rpSwitch = node || null; placeSwitch(box); },
      headActs: (...nodes) => { if (box.rpToken !== token) return false; box.rpActs = nodes.flat(Infinity).filter(x => x !== null && x !== undefined && x !== false); return placeActs(box); } });
    box.rpInfo = null; placeInfo(box);
    if (box.rpSwitch && was !== id) { box.rpSwitch = null; placeSwitch(box); }          // another page's switch goes; the same page's stays until it draws its own
    if (box.rpActs) { box.rpActs = null; placeActs(box); }          // its status and buttons on the title row: gone on every draw, the page puts its own back
    hideTip();
    fill(box, fill(root, ctx.inPopup ? h("p", { class: "empty" }, "Loading...") : skeleton(id)));
    const offline = () => navigator.onLine === false;
    // failed while offline: drawn again by itself once the connection is back (package E follow-up); a lapsed sign-in is not
    // "offline" nor a failure of the server: it says so, with Sign in (PR 45)
    const again = () => { if (offline()) addEventListener("online", () => { if (box.rpToken === token && box.isConnected) ctx.reload(); }, { once: true }); };
    const failed = (title, e) => e && e.name === "SignedOut" ? signedOutState()
      : emptyState({ error: true, icon: offline() ? "offline" : "alert", title,
      line: offline() ? "You're offline. Open the page again once there is a connection." : "Try again; if it keeps happening, the detail below says why.",
      button: ["Try again", () => ctx.reload()], detail: e && e.message ? e.message : String(e) });
    try {
      if (known()) await known();               // what this person may do is known before the page offers anything
      if (!state.meta || fresh) await loadMeta();
    } catch (e) { if (box.rpToken === token) { fill(root, failed("The page could not be loaded", e)); again(); } return; }          // the rate master's lists (/api/meta)
    try {
      const nodes = await p.render(arg || "", ctx);
      if (box.rpToken !== token) return;
      fill(root, nodes);
      box.scrollTop = 0;
    } catch (e) { if (box.rpToken === token) { fill(root, failed("This page could not be loaded", e)); again(); } }
  }

  return { pages, page, show, state, fresh, loadMeta, known, shell: null,
    kit: { $, h, fill, svg, fmt, rs, day, when, todayIso, dayIso, pct, pctSigned, plural, blank, api, getJSON, postJSON, download, toast, can: allowed, showTip, hideTip, withTip, pageHead, emptyState, signedOutState, skeleton, how, dateBox, plainBasis, sizeLabel, words, esc,
      mayDeleteForever, deleteForever, cellText, basisTag, dataTable, dataGrid, sortKey, editTable, tableCard, savedLine, savedAt, byWho, allowanceHints, GROUP_COLOR, bandBar, infoBtn, placeInfo, placeSwitch, placeActs, kpiStrip,
      crumb, titleRow, cardHead, tabRow, chipRow, subSwitch, CHART, chartColor,
      paisa, isFirm, rsShort, lakh, bracketNeg, sameFigure, signedFigure, typedNumber } };
})();
