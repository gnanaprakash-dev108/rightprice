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
   what is shared is under RP. */
"use strict";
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
  const day = iso => { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(iso ?? "")); if (m) return `${+m[3]} ${MON[+m[2] - 1]} ${m[1]}`;
    const d = new Date(iso); return isNaN(d) ? String(iso ?? "") : `${d.getDate()} ${MON[d.getMonth()]} ${d.getFullYear()}`; };
  const pct = (v, d = 1) => fmt(v * 100, d) + "%";
  const pctSigned = (v, d = 1) => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(d) + "%";
  const plural = (n, w) => `${fmt(n, 0)} ${w}${n === 1 ? "" : "s"}`;
  const blank = v => v === null || v === undefined || v === "";

  async function api(path, opts) {
    const r = await fetch(path, opts);
    if (!r.ok) {
      let msg = r.statusText;
      try { msg = (await r.json()).detail || msg; } catch (e) { /* not JSON */ }
      throw new Error(msg);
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
  // the rate master's drop-down lists, read afresh: each page opened and each New cost popup reads them again, so a yarn
  // added by someone else shows without reloading the browser
  async function loadMeta() { state.meta = await getJSON("/api/meta"); return state.meta; }

  // tooltip: one element, beside the pointer or the focused row; it may hold a little HTML (a name in bold, a line break)
  let tipEl = null;
  function showTip(html, x, y) {
    if (!tipEl) { tipEl = h("div", { class: "pgtip", role: "tooltip", hidden: true }); document.body.append(tipEl); }
    tipEl.innerHTML = html; tipEl.hidden = false;
    const r = tipEl.getBoundingClientRect();
    tipEl.style.left = Math.max(8, Math.min(x + 14, innerWidth - r.width - 8)) + "px";
    tipEl.style.top = Math.max(8, Math.min(y + 14, innerHeight - r.height - 8)) + "px";
  }
  const hideTip = () => { if (tipEl) tipEl.hidden = true; };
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
      .replace(/\b(\d{4})-(\d{2})-(\d{2})\b(?![-\d])/g, (m, y, mo, d) => /year-month-day/.test(t) ? m : `${+d} ${MON[+mo - 1]} ${y}`);          // an ISO day inside a note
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

  /* A table as inputs: change cells, add or remove rows, save the whole sheet back to the rate master.
     The server checks it (numbers where numbers belong, no duplicate keys, the example still costs). */
  function editTable(t, sheet, done) {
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
    const save = h("button", { class: "btn primary", type: "button", onclick: async () => {
      const back = (inp, i) => {         // what is saved: the value kept where the words shown were not changed; a dd/mm/yyyy date as ISO
        const v = inp.value.trim(), orig = inp.dataset.orig;
        if (orig !== undefined && v === String(shownAs(t.columns[i], i, orig))) return numeric[i] ? Number(orig) : orig;
        if (dates[i]) { const m = /^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})$/.exec(v); if (m) return `${m[3]}-${m[2].padStart(2, "0")}-${m[1].padStart(2, "0")}`; }
        return numeric[i] ? Number(v) : v;
      };
      const rows = [...body.rows].map(tr => [...tr.querySelectorAll("input")].map((inp, i) => inp.value.trim() === "" ? null : back(inp, i)));
      save.disabled = true;
      try { await api("/api/table/" + sheet, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ columns: t.columns, rows }) }); state.meta = await getJSON("/api/meta"); state.dash = null; toast("Saved to the rate master"); done(); }
      catch (e) { fill(msg, h("div", { class: "notice err", role: "alert" }, e.message)); save.disabled = false; }
    } }, "Save");
    return h("div", {},
      h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Editing " + t.label }, h("table", { class: "edit" }, h("thead", {}, h("tr", {}, t.columns.map(c => h("th", { scope: "col" }, c)), h("th", {}, h("span", { class: "visually-hidden" }, "Remove")))), body)),
      msg,
      h("div", { class: "row-actions" }, save, h("button", { class: "btn", type: "button", onclick: () => { addRow(null).querySelector("input").focus(); } }, "Add a row"), h("button", { class: "btn", type: "button", onclick: done }, "Cancel")),
      h("p", { class: "sub", style: "margin:12px 0 0" }, "Saving changes the rate master for every costing from now on. The first change of each day keeps a dated copy of the workbook beside it."));
  }
  function tableCard(sheet, title, opts = {}) {
    const box = h("div"), editBtn = h("button", { class: "btn", type: "button" }, "Edit");
    const view = async () => { editBtn.hidden = !state.meta.editable.includes(sheet) || !allowed("do:edit_rates"); const t = await getJSON("/api/table/" + sheet); fill(box, dataTable(t, { filter: t.rows.length > 12, label: t.label, query: opts.query })); };
    editBtn.addEventListener("click", async () => { editBtn.hidden = true; fill(box, editTable(await getJSON("/api/table/" + sheet), sheet, view)); });
    const card = h("div", { class: "card" }, h("div", { class: "card-head" }, h("h2", {}, title), h("div", { style: "display:flex;gap:8px;flex-wrap:wrap" }, opts.extra, editBtn)), box);
    return view().then(() => card);
  }
  // a page of rate tables, one shown at a time, chosen by the chips above it (Rate tables, Mill rate card, Settings)
  function tabbed(title, sub, sheets, first) {
    return async (want) => {
      const box = h("div");
      const chips = h("div", { class: "chips", role: "tablist", "aria-label": title });
      const open = async sheet => {
        [...chips.children].forEach(c => c.setAttribute("aria-selected", String(c.dataset.sheet === sheet)));
        fill(box, skeleton("table"));
        current = sheet; editBtn.hidden = !state.meta.editable.includes(sheet) || !allowed("do:edit_rates");
        try {
          const t = await getJSON("/api/table/" + sheet);
          // a switch the app keeps for itself in Calculation settings (not a setting of the costing) is not listed with
          // them: an admin finds it under "Details" (it stays in the table, and in Edit)
          const SWITCHES = ["Blend yarn placeholders added", "Fibre yarn placeholders added"], k = t.columns.indexOf("Setting");
          const own = sheet === "Settings" && k >= 0 ? t.rows.filter(r => SWITCHES.includes(r[k])) : [];
          const shown = own.length ? Object.assign({}, t, { rows: t.rows.filter(r => !own.includes(r)) }) : t;
          fill(box, dataTable(shown, { filter: shown.rows.length > 12, label: t.label }),
            own.length && allowed("do:edit_rates") ? h("details", { class: "howfold" }, h("summary", {}, "Details for an admin"),
              h("p", {}, "Switches the app keeps for itself in this table (not settings of the costing):"), dataTable(Object.assign({}, t, { rows: own }), { label: "Switches the app keeps" })) : null);
        }
        catch (e) { fill(box, h("div", { class: "notice err" }, e.message)); }
      };
      let current;
      const editBtn = h("button", { class: "btn", type: "button", onclick: async () => { editBtn.hidden = true; const sheet = current; fill(box, editTable(await getJSON("/api/table/" + sheet), sheet, () => open(sheet))); } }, "Edit this table");
      for (const s of sheets) chips.append(h("button", { class: "chip", role: "tab", "data-sheet": s, onclick: () => open(s) }, state.meta.tables[s]));
      await open(sheets.includes(want) ? want : first || sheets[0]);
      return [...pageHead(title, sub),
        h("div", { class: "card" }, h("div", { class: "card-head" }, chips, editBtn), box,
          h("div", { class: "notice info" }, "Basis shows where each number came from. ", h("span", { class: "tag warn" }, "⚠ Placeholder"), " marks a starting guess with no data behind it; the cost view warns whenever one is used."))];
    };
  }
  const GROUP_COLOR = ["--g1", "--g2", "--g3", "--g4", "--g5", "--g6", "--g7", "--g8"];

  // ------------------------------------------------------------------ showing a page
  /* Draws page id into box, the shell's scrolling box for it: "Loading..." first, then the page. A page drawn again
     over itself (ctx.reload) or replaced by another before it finished is never painted twice. */
  async function show(id, arg, box, ctx = {}) {
    const p = pages[id], token = box.rpToken = Symbol(), fresh = !!ctx.freshMeta;
    const root = h("div", { class: p.look === "shell" ? "pgshell" : "pg" });
    box.dataset.page = id;
    ctx = Object.assign({ inPopup: false }, ctx, { root: box, freshMeta: false, reload: () => show(id, arg, box, ctx) });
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
    } catch (e) { if (box.rpToken === token) { fill(root, failed("Prices could not be loaded", e)); again(); } return; }          // the rate master's lists (/api/meta)
    try {
      const nodes = await p.render(arg || "", ctx);
      if (box.rpToken !== token) return;
      fill(root, nodes);
      box.scrollTop = 0;
    } catch (e) { if (box.rpToken === token) { fill(root, failed("This page could not be loaded", e)); again(); } }
  }

  return { pages, page, show, state, fresh, loadMeta, known, shell: null,
    kit: { $, h, fill, svg, fmt, rs, day, pct, pctSigned, plural, blank, api, getJSON, postJSON, download, toast, can: allowed, showTip, hideTip, withTip, pageHead, emptyState, signedOutState, skeleton, how, dateBox, plainBasis, sizeLabel, words,
      cellText, basisTag, dataTable, editTable, tableCard, tabbed, GROUP_COLOR } };
})();
