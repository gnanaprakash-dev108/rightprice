/* Market prices > Yarn prices > Yarn prices (FE-Market-Yarn). GP, 14 Dec 2026: yarn prices by year and month.
   One table per month, chosen by Year (from 2010, newest first) and Month (no month after this one) in one bar under the tab
   row, the month as its sub-heading, "N yarns · M at Rs 1 (ask price)" beside it; on the right, for whoever may edit rates,
   "N changed · Undo · Save" (when edited), Upload and Template. The address keeps the month (#yarn/2026-12); #yarn alone is
   this month (the server's clock). The table is Right cost's (RP.table, the rows held in the browser): Yarn (pinned) ·
   Similar names · Composition · Count · Resultant count in Ne · Rs/kg · Dye charge; a placeholder's Rs/kg (Rs 1: no price
   yet) a ⚠ before it in amber, its Basis on hover. Editors type Rs/kg, Dye charge and Similar names in the table's boxes; a
   changed box is aqua; one Save writes the month's changes (POST /api/yarn-prices/{month}, the stamp read with it; a save
   by someone since is refused, 409, and what was typed stays). Leaving the month or the page with unsaved changes asks
   first (the shell's RP.beforeLeave). A month with no prices says so, with "Migrate yarn price data" (its popup opens by
   itself for an editor: the nearest earlier month with prices, else the nearest later one). Upload: the template's
   columns (GET /api/yarn-prices/{month}/template), the rows that break a rule listed by row number. ⋮ more actions: Export
   as shown, Fibre factors (Fibre_Factors and its editor, as before) and Change history (the blend yarn prices' every
   change, as before). The table spans the page's width (GP: no unused room; this page's exception to "a table hugs its
   columns"): the room left over goes to the long words columns. Old addresses #yarn/blends, #yarn/cotton and #blendyarns
   open this month (D6); #yarn/<yarn key> opens this month found by that yarn, as before. Every figure is the server's. */
(function () {
  "use strict";
  const { h, fill, fmt, day, getJSON, postJSON, toast, dataTable, editTable, svg } = RP.kit;
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const MONTH_RE = /^(\d{4})-(\d{2})$/;
  const RATE_MAX = 20000;          // a typed month price: above 0 up to Rs 20,000 a kg (as the yarn list; R3)
  const NO_DATED = "No dated rate for this month: costings use today's rate";
  // the page's latest answer (the month's), its unsaved boxes (key -> { rate, dye, similar } as typed) and its parts
  const P = { d: null, rows: [], pending: new Map(), bad: new Set(), month: null, addrSearch: null, auto: null, guard: null, bar: null, box: null };
  const T = {};
  const plain = v => v === null || v === undefined ? "" : String(v);
  const figure = v => v === null || v === undefined || v === "" ? "" : fmt(Number(v), Number.isInteger(Number(v)) ? 0 : 2);
  const rs1 = r => !!r.placeholder;          // Rs 1: no price yet (a placeholder), costings on it say Ask break-up
  const similarList = r => plain(r.similar).split(";").map(s => s.trim()).filter(Boolean);
  const editing = () => !!(P.d && P.d.can_edit);
  const monthOf = (y, m) => `${y}-${String(m).padStart(2, "0")}`;
  const labelOf = m => { const x = MONTH_RE.exec(m || ""); return x ? new Date(Date.UTC(+x[1], +x[2] - 1, 1)).toLocaleString("en-GB", { month: "long", year: "numeric", timeZone: "UTC" }) : m; };
  const icon = d => h("span", { class: "yp-ic", html: svg(d, 15) });
  const UP = '<path d="M12 19V7M6 12l6-6 6 6M5 4h14"/>', DOWN = '<path d="M12 4v12M6 11l6 6 6-6M5 20h14"/>';

  // ------------------------------------------------------------------ a box's value: as typed, else as saved
  const field = { rate: r => r.rate === null || r.rate === undefined ? "" : String(r.rate), dye: r => plain(r.dye), similar: r => plain(r.similar) };
  const now = (r, f) => { const p = P.pending.get(r.key); return p && p[f] !== undefined ? p[f] : field[f](r); };
  const nChanged = () => [...P.pending.values()].reduce((n, p) => n + Object.keys(p).length, 0);
  // a typed Rs/kg: blank (Rs 1, a placeholder) or a figure above 0 up to Rs 20,000
  // (a plain figure only: digits, a point and decimals; commas allowed and dropped; no sign, exponent or hex)
  const rateOk = v => { const t = String(v).trim().replace(/,/g, ""); if (t === "") return true; if (!/^\d+(\.\d+)?$/.test(t)) return false; const n = Number(t); return n > 0 && n <= RATE_MAX; };
  function typed(r, f, inp) {
    const was = field[f](r), p = Object.assign({}, P.pending.get(r.key));
    if (inp.value === was) delete p[f]; else p[f] = inp.value;
    if (Object.keys(p).length) P.pending.set(r.key, p); else P.pending.delete(r.key);
    inp.classList.toggle("yp-changed", p[f] !== undefined);
    const bad = f === "rate" && !rateOk(inp.value);
    inp.classList.toggle("yp-bad", bad); inp.setAttribute("aria-invalid", String(bad));
    if (bad) P.bad.add(r.key); else if (f === "rate") P.bad.delete(r.key);
    drawBar();
  }
  // a box in a cell (an editor's): its value as typed or saved, aqua once changed
  function box(r, f, label, attrs) {
    const v = now(r, f), changed = (P.pending.get(r.key) || {})[f] !== undefined;
    const inp = h("input", Object.assign({ type: "text", class: "yp-box yp-" + f + (changed ? " yp-changed" : "") + (f === "rate" && !rateOk(v) ? " yp-bad" : ""), value: v,
      "aria-label": `${label}, ${r.key}`, "data-key": r.key, "data-f": f, autocomplete: "off", spellcheck: "false" }, attrs || {}));
    inp.addEventListener("input", () => typed(r, f, inp));
    inp.addEventListener("keydown", e => { if (e.key === "Enter") inp.blur(); e.stopPropagation(); });
    return inp;
  }
  const warn = r => rs1(r) ? h("span", { class: "yp-ph", title: r.basis || "Placeholder: no price yet (Rs 1)", "aria-label": "No price yet: " + (r.basis || "Rs 1") }, "⚠") : null;
  function rateCell(r) {
    const tip = r.rate === null && r.dated === false ? NO_DATED : null;
    if (editing()) return h("span", { class: "yp-rate", title: tip }, warn(r), box(r, "rate", "Rs a kg", { inputmode: "decimal", placeholder: tip ? "—" : null }));
    return h("span", { class: "yp-rate" + (rs1(r) ? " yp-one" : ""), title: tip }, warn(r), figure(r.rate));
  }

  // ------------------------------------------------------------------ the table (Right cost's, the month's rows in the browser)
  const yarnTable = () => T.yarn || (T.yarn = RP.table({ id: "yarn-prices", label: "Yarn prices", code: "key", exactWhole: true, key: r => r.key, title: r => r.key,
    grow: true,          // the table as tall as its rows, the page the one scroll (GP, 13 Dec 2026), its heading row sticky
    stretch: false,          // FE-Kit's own stretch off: the page widens its long words columns itself (stretch() below)
    pageSize: 500,          // a month's yarns at once (about 150): the boxes typed in are all on the page
    local: { rows: () => P.rows,
      // search: Yarn, Similar names, Composition and Count; an exact search finds a yarn by its Yarn or any Similar name
      hay: r => [r.key, r.similar, r.composition, r.count].map(plain).join(" \u0001 "),
      exact: r => similarList(r) },
    exportShown: { url: "/api/lists/yarn-prices/download", method: "POST", name: "Yarn prices" },
    search: { placeholder: "Search a yarn, composition or count", label: "Search the yarns", like: "Search: contains the words", exact: "Exact search: the yarn (or one of its similar names) is one of those typed", exactWord: "Exact yarn" },
    filters: [{ id: "composition", label: "Composition" },
      { id: "rs1", label: "Rs 1 (no price yet)", value: r => rs1(r) ? "Yes" : "No", options: [["Yes"], ["No"]] }],
    more: () => [{ label: "Fibre factors…", run: fibreFactors }, { label: "Change history…", run: changeHistory }, "-"],
    columns: [
      { id: "key", header: "Yarn", pin: true, width: 230, tdClass: "yp-key" },
      { id: "similar", header: "Similar names", width: 180, keepEmpty: true, value: r => plain(r.similar) || null, cell: r => editing() ? box(r, "similar", "Similar names", { placeholder: "" }) : plain(r.similar) },
      { id: "composition", header: "Composition", width: 170 },
      { id: "count", header: "Count", width: 140 },
      { id: "ne", header: "Resultant count in Ne", num: true, width: 100, help: "The count in Ne (resultant), as the costing reads it", value: r => r.ne === null || r.ne === "" ? null : Number(r.ne), cell: r => figure(r.ne) },
      { id: "rate", header: "Rs/kg", num: true, width: 110, keepEmpty: true, value: r => r.rate === null || r.rate === undefined ? null : Number(r.rate), cell: rateCell },
      { id: "dye", header: "Dye charge", width: 130, keepEmpty: true, value: r => plain(r.dye) || null, cell: r => editing() ? box(r, "dye", "Dye charge") : plain(r.dye) }],
    // a phone (picture 08): one card per yarn, the Yarn bold, "Composition · Count · Ne" and "Dye: … · also …" under it, the
    // Rs/kg box (or figure) on the right
    card: r => h("div", { class: "yp-card" },
      h("div", { class: "yp-cl" }, h("b", { class: "yp-cname" }, r.key),
        h("div", { class: "yp-cline" }, [r.composition, r.count, r.ne === null || r.ne === "" ? null : "Ne " + figure(r.ne)].filter(Boolean).join(" · ")),
        h("div", { class: "yp-cline" }, ["Dye: " + (plain(r.dye) || "—"), similarList(r).length ? "also " + similarList(r).join(", ") : null].filter(Boolean).join(" · "))),
      h("div", { class: "yp-cr" }, warn(r), editing() ? box(r, "rate", "Rs a kg", { inputmode: "decimal" }) : h("b", { class: "yp-cfig" + (rs1(r) ? " yp-one" : "") }, figure(r.rate)), h("span", { class: "yp-cunit" }, "Rs/kg"))),
    cardMin: 300,
    empty: () => P.d && !P.d.has_prices ? emptyMonth() : "No yarn here." }));

  // ------------------------------------------------------------------ the table across the page's width (Y4)
  // AG Grid's columns are fitted to their content (FE-Kit); here the room left in the card goes to the long words columns
  // (Yarn, Similar names, Composition, Count), worked out afresh from their fitted widths at each drawing and resize
  const STRETCH = { key: 3, similar: 3, composition: 2, count: 2 };
  function stretch() {
    const L = T.yarn, slot = L && L.ag, api = slot && slot.api, host = slot && slot.host;
    if (!api || api.isDestroyed() || !host || !host.isConnected || !host.dataset.drawn) return;
    const wrap = host.closest(".gridwrap"); if (!wrap) return;
    const side = wrap.querySelector(".colside"), vp = host.querySelector(".ag-grid-viewport");
    const sb = Math.max(vp ? vp.offsetWidth - vp.clientWidth : 0, 0);
    const room = wrap.clientWidth - (side ? side.offsetWidth : 0) - sb - 4;
    // FE-Kit measures the columns again after a drawing (a search, a filter) and puts them back to their fitted widths:
    // stretched again after each of its resizes (ours are told apart by their source, so this ends)
    if (!api.__ypStretch) { api.__ypStretch = true; api.addEventListener("columnResized", e => { if (e.finished && e.source !== "ypStretch") requestAnimationFrame(stretch); }); }
    const cols = api.getAllDisplayedColumns(), fit = slot.fit || {};
    const grow = cols.filter(c => STRETCH[c.getColId()] && !L.cols.widths[c.getColId()]);
    if (!grow.length) return;
    const fixed = cols.filter(c => !grow.includes(c)).reduce((t, c) => t + c.getActualWidth(), 0);
    const base = grow.map(c => fit[c.getColId()] || c.getActualWidth());
    const extra = room - fixed - base.reduce((a, b) => a + b, 0);
    // the columns fit the card: nothing to scroll sideways, so the heading row can stay at the top as the page scrolls
    wrap.classList.toggle("yp-fits", extra >= 0);
    if (extra <= 0) return;
    const weight = grow.reduce((t, c) => t + STRETCH[c.getColId()], 0);
    let left = Math.floor(extra);
    const want = grow.map((c, i) => { const add = i === grow.length - 1 ? left : Math.floor(extra * STRETCH[c.getColId()] / weight); left -= add; return { key: c.getColId(), newWidth: base[i] + add }; });
    if (want.every((w, i) => Math.round(grow[i].getActualWidth()) === w.newWidth)) return;
    api.setColumnWidths(want, true, "ypStretch");
  }
  // worked out again whenever the grid's box or the page's width changes: FE-Kit sizes the box to its fitted columns after
  // each drawing (a search, a filter, the rows coming in), and the page may be resized
  let stretchWatch = null;
  function watchStretch(el) {
    if (stretchWatch || typeof ResizeObserver !== "function") return;
    let frame = 0;
    const soon = () => { cancelAnimationFrame(frame); frame = requestAnimationFrame(stretch); };
    const ro = new ResizeObserver(soon), seen = new WeakSet();
    const look = () => { for (const g of el.querySelectorAll(".rpag")) if (!seen.has(g)) { seen.add(g); ro.observe(g); } soon(); };
    stretchWatch = new MutationObserver(look);
    stretchWatch.observe(el, { childList: true, subtree: true, attributes: true, attributeFilter: ["data-drawn"] });
    ro.observe(el);
    look();
  }

  // ------------------------------------------------------------------ the bar: Year · Month · the month · its counts; the editor's buttons
  function yearMonth() {
    const d = P.d, [ty, tm] = d.this_month.split("-").map(Number), fy = Number((d.first_month || "2010-01").slice(0, 4));
    const [y, m] = d.month.split("-").map(Number);
    const ys = h("select", { class: "yp-sel", "aria-label": "Year", "data-pick": "year" }, Array.from({ length: ty - fy + 1 }, (_, i) => ty - i).map(v => h("option", { value: String(v) }, String(v))));
    const ms = h("select", { class: "yp-sel", "aria-label": "Month", "data-pick": "month" }, MON.map((n, i) => h("option", { value: String(i + 1), disabled: y === ty && i + 1 > tm ? true : null }, n)));
    ys.value = String(y); ms.value = String(m);
    // the boxes show the month on screen until its address changes (Stay, when unsaved boxes ask first, keeps this month)
    // (the month on screen picked again, from #yarn too: nothing to open, so nothing to ask)
    const go = () => { let yy = Number(ys.value), mm = Number(ms.value); if (yy === ty && mm > tm) mm = tm; ys.value = String(y); ms.value = String(m);
      if (monthOf(yy, mm) !== P.d.month) openMonth(monthOf(yy, mm)); };
    ys.addEventListener("change", go); ms.addEventListener("change", go);
    return [h("label", { class: "yp-pick" }, h("span", { class: "yp-lbl" }, "Year"), h("span", { class: "yp-selw" }, ys)),
      h("label", { class: "yp-pick" }, h("span", { class: "yp-lbl" }, "Month"), h("span", { class: "yp-selw" }, ms))];
  }
  // the month's own address: the shell asks first when boxes are unsaved (RP.beforeLeave), then draws the page for it
  const openMonth = m => { const to = "#yarn/" + m; if (location.hash !== to) location.hash = to; };
  function countWords() {
    const d = P.d;
    if (!d.has_prices) return "No prices yet";
    return [`${fmt(d.counts.yarns, 0)} ${d.counts.yarns === 1 ? "yarn" : "yarns"}`, `${fmt(d.counts.rs1, 0)} at Rs 1 (ask price)`, d.copied_from ? "copied from " + d.copied_from : null].filter(Boolean).join(" · ");
  }
  function drawBar() {
    if (!P.bar) return;
    const d = P.d, n = nChanged();
    const acts = editing() ? [
      n ? h("span", { class: "yp-n", "aria-live": "polite" }, `${n} changed`) : null,
      n ? h("button", { type: "button", class: "btn line yp-undo", onclick: undo }, "Undo") : null,
      n ? h("button", { type: "button", class: "btn fill yp-save", onclick: save }, "Save") : null,
      h("button", { type: "button", class: "btn line yp-upload", onclick: uploadPopup }, icon(UP), "Upload"),
      h("a", { class: "btn line yp-template", href: `/api/yarn-prices/${d.month}/template`, download: "" }, icon(DOWN), "Template")] : [];
    fill(P.bar, h("div", { class: "yp-left" }, yearMonth(), h("h2", { class: "yp-month" }, d.label), h("span", { class: "yp-count" }, countWords())),
      acts.some(Boolean) ? h("div", { class: "yp-acts" }, acts) : null);
  }
  function undo() { P.pending.clear(); P.bad.clear(); drawBar(); T.yarn.paint(); }

  // ------------------------------------------------------------------ Save: the month's changes in one go
  async function save() {
    if (!P.pending.size) return true;
    if (P.bad.size) { toast(`Rs/kg is a figure above 0 up to Rs ${fmt(RATE_MAX, 0)} (blank: Rs 1, no price yet): ${[...P.bad].join(", ")}`, false); return false; }
    // only the boxes changed, each yarn's key with them; a blank Rs/kg is sent as "" (the server saves Rs 1, a placeholder)
    const changes = [...P.pending].map(([key, p]) => Object.assign({ key }, p.rate !== undefined ? { rate: p.rate.trim() === "" ? "" : Number(p.rate.trim().replace(/,/g, "")) } : {},
      p.dye !== undefined ? { dye: p.dye.trim() } : {}, p.similar !== undefined ? { similar: p.similar.trim() } : {}));
    const btn = P.bar && P.bar.querySelector(".yp-save"); if (btn) btn.disabled = true;
    const label = P.d.label;
    let b;
    try {
      // the answer is the month as saved (the page's payload, with saved and rate_version)
      b = await (await postJSON(`/api/yarn-prices/${P.d.month}`, { based_on: P.d.stamp, changes })).json();
    } catch (e) {
      if (e.status !== 409) { toast(e.message, false); if (btn) btn.disabled = false; return false; }
      // someone saved this month since it was read: the month read again (its new stamp and rows), the boxes typed kept
      try { await refresh(); toast("Someone saved this month; your changes are kept, press Save again", false); }
      catch (e2) { toast(`Not saved: ${e.message}`, false); if (btn) btn.disabled = false; }
      return false;
    }
    P.pending.clear(); P.bad.clear();
    const n = b && Number.isFinite(b.saved) ? b.saved : changes.length;
    toast(`${fmt(n, 0)} ${n === 1 ? "yarn" : "yarns"} saved for ${label}`);
    // saved: drawing it is apart (a fault there is not a failed save)
    try { shown(b); } catch (e) { toast(`Saved; the table could not be drawn again: ${e.message}`, false); }
    return true;
  }

  // ------------------------------------------------------------------ a month with no prices: Migrate (Y6)
  function emptyMonth() {
    return h("span", { class: "yp-empty" }, h("span", { class: "yp-emptyline" }, `No yarn prices for ${P.d.label} yet.`),
      editing() ? h("button", { type: "button", class: "btn fill yp-migrate", onclick: migratePopup }, "Migrate yarn price data") : null);
  }
  function migratePopup() {
    const d = P.d, from = (d.nearest && (d.nearest.earlier || d.nearest.later)) || prevMonth(d.month);
    const [ty, tm] = d.this_month.split("-").map(Number), fy = Number((d.first_month || "2010-01").slice(0, 4));
    const [fyy, fmm] = from.split("-").map(Number);
    const ys = h("select", { class: "yp-sel", "aria-label": "Copy from: year" }, Array.from({ length: ty - fy + 1 }, (_, i) => ty - i).map(v => h("option", { value: String(v) }, String(v))));
    const ms = h("select", { class: "yp-sel", "aria-label": "Copy from: month" }, MON.map((n, i) => h("option", { value: String(i + 1) }, n)));
    const months = () => { [...ms.options].forEach((o, i) => { o.disabled = Number(ys.value) === ty && i + 1 > tm; }); if (ms.selectedOptions[0] && ms.selectedOptions[0].disabled) ms.value = String(tm); };
    ys.value = String(fyy); ms.value = String(fmm); months();
    ys.addEventListener("change", months);
    const msg = h("div", { class: "yp-msg", "aria-live": "polite" });
    let s = null;
    const cancel = h("button", { type: "button", class: "btn yp-cancel", onclick: () => s.remove() }, "Cancel");
    const go = h("button", { type: "button", class: "btn fill yp-go", onclick: async () => {
      const src = monthOf(ys.value, ms.value);
      if (src === d.month) { fill(msg, h("div", { class: "notice err", role: "alert" }, "Pick another month to copy from.")); return; }
      go.disabled = true;
      try {
        // the answer is the month as copied (the page's payload, with copied, from, from_label and rate_version); drawn before the
        // popup goes, so a fault shows in it
        const b = await (await postJSON(`/api/yarn-prices/${d.month}/migrate`, { from: src })).json();
        shown(b);
        s.remove();
        toast(`${fmt(b.copied, 0)} yarn ${b.copied === 1 ? "price" : "prices"} copied from ${b.from_label} into ${d.label}`);
      } catch (e) { go.disabled = false; fill(msg, h("div", { class: "notice err", role: "alert" }, e.message)); }
    } }, "Migrate");
    s = dialog("Migrate yarn price data", h("div", { class: "yp-pop yp-migratepop" },
      h("p", {}, `${d.label} has no yarn prices yet. Copy them from:`),
      h("div", { class: "yp-pops" }, h("label", { class: "yp-pick" }, h("span", { class: "yp-lbl" }, "Year"), h("span", { class: "yp-selw" }, ys)),
        h("label", { class: "yp-pick" }, h("span", { class: "yp-lbl" }, "Month"), h("span", { class: "yp-selw" }, ms))),
      h("p", { class: "sub" }, "Same yarns and prices are copied; edit them in the table and Save."), msg), [cancel, go]);
    s.classList.add("yp-dialog"); s.dataset.yp = "migrate";
    return s;
  }
  const prevMonth = m => { const [y, mm] = m.split("-").map(Number); return mm === 1 ? monthOf(y - 1, 12) : monthOf(y, mm - 1); };

  // ------------------------------------------------------------------ Upload (Y7)
  function uploadPopup() {
    const d = P.d;
    if (P.pending.size) { toast("Save or undo the changes in the table first", false); return; }
    const input = h("input", { type: "file", accept: ".xlsx", class: "yp-file", "aria-label": "The filled yarn price file (Excel)" });
    const msg = h("div", { class: "yp-msg", "aria-live": "polite" });
    let s = null;
    const go = h("button", { type: "button", class: "btn fill yp-go", onclick: async () => {
      if (!input.files.length) { fill(msg, h("div", { class: "notice err", role: "alert" }, "Choose the filled file first.")); return; }
      go.disabled = true;
      try {
        const fd = new FormData(); fd.append("file", input.files[0]);
        const r = await fetch(`/api/yarn-prices/${d.month}/upload`, { method: "POST", body: fd }), b = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(b.detail || r.statusText);
        const said = `${fmt(b.taken, 0)} ${b.taken === 1 ? "row" : "rows"} taken` + (b.added ? `, ${fmt(b.added, 0)} new ${b.added === 1 ? "yarn" : "yarns"} added` : "");
        toast(said + (b.rejected.length ? `; ${b.rejected.length} not taken (listed)` : ""));
        if (b.taken || b.added) await refresh();
        if (!b.rejected.length) { s.remove(); return; }
        fill(msg, h("div", { class: "notice warn yp-rejected", role: "status" }, h("b", {}, said + ". Not taken:"),
          h("ul", {}, b.rejected.map(x => h("li", {}, x.text || `Row ${x.row}: ${x.why}`)))));
        input.value = "";
      } catch (e) { fill(msg, h("div", { class: "notice err", role: "alert" }, e.message)); }
      finally { go.disabled = false; }
    } }, "Upload");
    s = dialog(`Upload yarn prices · ${d.label}`, h("div", { class: "yp-pop yp-uploadpop" },
      h("a", { class: "btn line yp-tpl", href: `/api/yarn-prices/${d.month}/template`, download: "" }, icon(DOWN), "Download template (Excel)"),
      input,
      h("p", { class: "sub" }, "Columns as the table: Yarn · Similar names · Composition · Count · Resultant count in Ne · Rs/kg · Dye charge. All filled except Similar names and Rs/kg (blank = Rs 1, Ask break-up)."),
      h("p", { class: "sub" }, "A yarn already in the list (by Yarn or a similar name) gets the file's price for this month; a new yarn is added to the list."), msg),
      [h("button", { type: "button", class: "btn yp-cancel", onclick: () => s.remove() }, "Cancel"), go]);
    s.classList.add("yp-dialog"); s.dataset.yp = "upload";
    return s;
  }

  // ------------------------------------------------------------------ ⋮ Fibre factors and Change history (Y8), as before
  const sheet = name => getJSON("/api/table/" + name);
  async function fibreFactors() {
    const body = h("div", { class: "yp-pop yp-wide" }, h("p", { class: "empty" }, "Loading…"));
    const s = dialog("Fibre factors", body, [h("button", { type: "button", class: "btn", onclick: () => s.remove() }, "Close")]);
    s.classList.add("yp-dialog", "yp-big"); s.dataset.yp = "fibre";
    const view = async () => {
      try {
        const t = await sheet("Fibre_Factors");
        const may = RP.kit.can("do:edit_rates") && RP.state.meta && RP.state.meta.editable.includes("Fibre_Factors");
        fill(body, h("p", { class: "sub" }, "Each fibre's yarn family, its ratios to cotton and its process adds, used by blend costing."),
          dataTable(t, { label: t.label, filter: t.rows.length > 12 }),
          may ? h("div", { class: "row-actions" }, h("button", { class: "btn", type: "button", onclick: async () => fill(body, editTable(await sheet("Fibre_Factors"), "Fibre_Factors", view)) }, "Edit the fibre factors")) : null);
      } catch (e) { fill(body, h("div", { class: "notice err", role: "alert" }, e.message)); }
    };
    view();
  }
  async function changeHistory() {
    const body = h("div", { class: "yp-pop yp-wide" }, h("p", { class: "empty" }, "Loading…"));
    const s = dialog("Change history", body, [h("button", { type: "button", class: "btn", onclick: () => s.remove() }, "Close")]);
    s.classList.add("yp-dialog", "yp-big"); s.dataset.yp = "history";
    try {
      const b = await getJSON("/api/blend-yarns");
      fill(body, b.entries.length ? dataTable({ columns: ["On", "By", "How", "File", "Taken", "Not taken"],
        rows: b.entries.map(x => [day(x.at), x.by, x.how, x.file, x.taken.map(t => `${t.key} Rs ${fmt(t.new, 0)}`).join("; "), x.refused.map(t => `row ${t.row}: ${t.why}`).join("; ")]) },
        { label: "Every yarn price change" }) : h("p", { class: "empty" }, "No change yet."));
    } catch (e) { fill(body, h("div", { class: "notice err", role: "alert" }, e.message)); }
  }

  // ------------------------------------------------------------------ the month's answer, read and drawn
  // (the boxes typed, P.pending, are left as they are: a stale save's re-read keeps them)
  function take(d) {
    P.d = d; P.month = d.month;
    P.rows = d.has_prices ? d.rows : [];
    return d;
  }
  const read = async month => take(await getJSON("/api/yarn-prices" + (month ? "?month=" + encodeURIComponent(month) : "")));
  // a month's answer drawn in place (the page stays): the bar and the table
  function shown(d) {
    take(d);
    if (!P.bar || !P.bar.isConnected) return;
    drawBar();
    if (P.box) P.box.classList.toggle("yp-none", !d.has_prices);
    T.yarn.reload();
  }
  // the month read again after an upload or a stale save, and drawn
  const refresh = async () => shown(await getJSON("/api/yarn-prices?month=" + encodeURIComponent(P.month)));

  // leaving the month or the page with unsaved boxes asks first (the shell's guard: Save, Discard or Stay)
  const guard = () => P.pending.size && P.bar && P.bar.isConnected ? { label: `Yarn prices for ${P.d.label}`, save } : null;

  // the page's popups (Upload, Migrate, Fibre factors, Change history) go when the page is left
  addEventListener("hashchange", () => { if (!/^#yarn(\/|$)/.test(location.hash)) document.querySelectorAll(".scrim.yp-dialog").forEach(e => e.remove()); });

  RP.page("yarn", { title: "Yarn prices", section: "Prices", v3: true }, async (arg, ctx) => {
    if (!P.guard && RP.beforeLeave) P.guard = RP.beforeLeave(guard);
    document.querySelectorAll(".scrim.yp-dialog").forEach(e => e.remove());          // another month's popup goes with it
    let want = decodeURIComponent(arg || "").trim(), month = null;
    // an address put in place goes through the shell (a hashchange), so the address it holds as shown is the new one, and the
    // page is drawn for it there (this drawing is then dropped)
    const instead = to => { history.replaceState(history.state, "", to); dispatchEvent(new HashChangeEvent("hashchange")); return []; };
    // D6: the old chips' addresses (#yarn/blends, #yarn/cotton, and #blendyarns through them) open this month
    if (want === "blends" || want === "cotton") return instead("#yarn");
    if (MONTH_RE.test(want)) { month = want; want = ""; }
    // a month before 2010 or after this one (the server refuses it, 400): this month's address
    if (month && month < "2010-01") return instead("#yarn");
    let d;
    try { d = await read(month); } catch (e) { if (month && e.status === 400) return instead("#yarn"); throw e; }
    P.pending.clear(); P.bad.clear();
    const L = yarnTable();
    // #yarn/<yarn key>: this month found by that yarn (as before); the yarn an address searched is cleared on leaving it
    if (want) { L.search.text = want; L.search.mode = "exact"; L.search.active = { text: want, mode: "exact" }; if (L.input) L.input.value = want; }
    else if (P.addrSearch && L.search.active && L.search.active.text === P.addrSearch) { L.search.text = ""; L.search.active = null; if (L.input) L.input.value = ""; }
    P.addrSearch = want || null;
    P.bar = h("div", { class: "yp-bar" });
    drawBar();
    const tableBox = P.box = h("div", { class: "yp-table" + (d.has_prices ? "" : " yp-none") });
    fill(tableBox, L.node());
    if (L.loaded) L.reload();
    watchStretch(L.el);
    // one line behind the ⓘ beside the title (Y9)
    ctx.info("Yarn prices by month. Pick a year and month, edit Rs/kg in the table and Save. Rs 1 = no price yet: costings on it say Ask break-up.");
    // an editor picking a month with no prices: the Migrate popup opens by itself, once for that month
    if (!d.has_prices && d.can_edit && P.auto !== d.month) { P.auto = d.month; setTimeout(() => { if (P.bar && P.bar.isConnected && P.d.month === d.month && !P.d.has_prices) migratePopup(); }, 0); }
    if (d.has_prices) P.auto = null;
    return [h("div", { class: "yarnp" }, P.bar, tableBox)];
  });
})();
