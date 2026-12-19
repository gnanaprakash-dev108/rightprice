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
   open this month (D6); #yarn/<yarn key> opens this month found by that yarn, as before. Every figure is the server's.
   Stage 4 (GP, 17 Dec 2026, "Market prices like a trading app"; rules/yarn_sheets.py): chips In-house · From the web ·
   Suggestions · Yarn forecast · Bring in prices. In-house: sheet tabs like the Mill rate card, Standard first (the month table
   above, the one costings read), then a tab per mill (#yarn/mill/<id>[/<YYYY-MM>]: the same yarns, the mill's own Rs/kg, typed
   by an Admin, one Save), "+ Create new" (Admin). Every sheet adds "vs last month" (a green or red pill) and 12 months (a small
   line). From the web (#yarn/web[/<YYYY-MM>]): the kept web readings matched to the yarn list, read only. Suggestions
   (#yarn/suggestions[/<YYYY-MM>]): Standard, each mill and the web side by side, the gap of web vs Standard, and "Keep into a
   mill's sheet" (Admin; never into Standard). */
(function () {
  "use strict";
  const { h, fill, fmt, day, getJSON, postJSON, toast, dataTable, editTable, svg } = RP.kit;
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const MONTH_RE = /^(\d{4})-(\d{2})$/;
  const RATE_MAX = 20000;          // a typed month price: above 0 up to Rs 20,000 a kg (as the yarn list; R3)
  const NO_DATED = "No dated rate for this month: costings use today's rate";
  // the page's latest answer (the month's), its unsaved boxes (key -> { rate, dye, similar } as typed) and its parts
  const P = { d: null, rows: [], pending: new Map(), bad: new Set(), month: null, addrSearch: null, auto: null, guard: null, bar: null, box: null,
    view: "standard", sheet: null, sheets: [], millNames: [], L: null };
  const mill = () => P.view === "mill";
  // a view's own address (without its month), and its month's address
  const base = () => P.view === "mill" ? `#yarn/mill/${P.sheet}` : P.view === "web" ? "#yarn/web" : P.view === "sug" ? "#yarn/suggestions" : "#yarn";
  const where = () => mill() ? `${(P.d.sheet || {}).name || "Mill"}'s yarn prices for ${P.d.label}` : `Yarn prices for ${P.d.label}`;
  const T = {};
  const plain = v => v === null || v === undefined ? "" : String(v);
  const figure = v => v === null || v === undefined || v === "" ? "" : fmt(Number(v), Number.isInteger(Number(v)) ? 0 : 2);
  const rs1 = r => !!r.placeholder;          // Rs 1: no price yet (a placeholder), costings on it say Ask break-up
  const similarList = r => plain(r.similar).split(";").map(s => s.trim()).filter(Boolean);
  const editing = () => !!(P.d && P.d.can_edit) && (P.view === "standard" || P.view === "mill");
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
  const warn = r => rs1(r) ? h("span", { class: "yp-ph", title: r.basis || "Placeholder: no price yet (Rs 1)", "aria-label": "No price yet: " + (r.basis || "Rs 1") }, "⚠")
    // a past month's price from web indices (GP, 18 Dec 2026): marked ⚠ as a rate from research, its Basis on hover
    : r.from_web ? h("span", { class: "yp-web", title: r.basis, "aria-label": "From web indices: " + r.basis }, "⚠") : null;
  function rateCell(r) {
    const tip = r.rate === null && r.dated === false ? NO_DATED : null;
    if (editing()) return h("span", { class: "yp-rate", title: tip }, warn(r), box(r, "rate", "Rs a kg", { inputmode: "decimal", placeholder: tip ? "—" : null }));
    return h("span", { class: "yp-rate" + (rs1(r) ? " yp-one" : ""), title: tip }, warn(r), figure(r.rate));
  }

  // ------------------------------------------------------------------ the change % (a pill: green up, red down) and 12 months (a small line)
  function pill(v) {
    if (v === null || v === undefined) return h("span", { class: "yp-none-fig" }, "—");
    const n = Number(v), cls = n > 0 ? "up" : n < 0 ? "down" : "flat";
    return h("span", { class: "yp-pill " + cls }, (n > 0 ? "+" : "") + fmt(n, 2) + "%");
  }
  function spark(vals) {
    const pts = (vals || []).map((v, i) => [i, v]).filter(p => p[1] !== null && p[1] !== undefined);
    if (pts.length < 2) return h("span", { class: "yp-none-fig" }, "—");
    const W = 72, H = 22, lo = Math.min(...pts.map(p => p[1])), hi = Math.max(...pts.map(p => p[1])), span = hi - lo || 1;
    const xy = pts.map(([i, v]) => `${(i / 11 * (W - 4) + 2).toFixed(1)},${(H - 3 - (v - lo) / span * (H - 6)).toFixed(1)}`).join(" ");
    const up = pts[pts.length - 1][1] >= pts[0][1];
    return h("span", { class: "yp-spark " + (up ? "up" : "down"), title: `12 months: ${pts.length} prices, Rs ${fmt(lo, 0)} to Rs ${fmt(hi, 0)}`,
      html: `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" aria-hidden="true"><polyline points="${xy}" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/></svg>` });
  }

  // ------------------------------------------------------------------ the table (Right cost's, the month's rows in the browser)
  const yarnTable = () => T.yarn || (T.yarn = RP.table({ id: "yarn-prices", toolLead: () => chips(), label: "Yarn prices", code: "key", exactWhole: true, key: r => r.key, title: r => r.key,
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
      { id: "similar", header: "Similar names", width: 180, keepEmpty: true, value: r => plain(r.similar) || null, cell: r => editing() && !mill() ? box(r, "similar", "Similar names", { placeholder: "" }) : plain(r.similar) },
      { id: "composition", header: "Composition", width: 170 },
      { id: "count", header: "Count", width: 140 },
      { id: "ne", header: "Resultant count in Ne", num: true, width: 100, help: "The count in Ne (resultant), as the costing reads it", value: r => r.ne === null || r.ne === "" ? null : Number(r.ne), cell: r => figure(r.ne) },
      { id: "rate", header: "Rs/kg", num: true, width: 110, keepEmpty: true, value: r => r.rate === null || r.rate === undefined ? null : Number(r.rate), cell: rateCell },
      { id: "change", header: "vs last month", num: true, width: 92, keepEmpty: true, export: false, help: "The change of Rs/kg from last month (both priced, neither Rs 1)", value: r => r.change ?? null, cell: r => pill(r.change) },
      { id: "trend", header: "12 months", width: 92, keepEmpty: true, export: false, value: r => (r.trend || []).filter(v => v !== null).length || null, cell: r => spark(r.trend) },
      { id: "dye", header: "Dye charge", width: 130, keepEmpty: true, value: r => plain(r.dye) || null, cell: r => editing() && !mill() ? box(r, "dye", "Dye charge") : plain(r.dye) }],
    // a phone (picture 08): one card per yarn, the Yarn bold, "Composition · Count · Ne" and "Dye: … · also …" under it, the
    // Rs/kg box (or figure) on the right
    card: r => h("div", { class: "yp-card" },
      h("div", { class: "yp-cl" }, h("b", { class: "yp-cname" }, r.key),
        h("div", { class: "yp-cline" }, [r.composition, r.count, r.ne === null || r.ne === "" ? null : "Ne " + figure(r.ne)].filter(Boolean).join(" · ")),
        h("div", { class: "yp-cline" }, ["Dye: " + (plain(r.dye) || "—"), similarList(r).length ? "also " + similarList(r).join(", ") : null].filter(Boolean).join(" · "))),
      h("div", { class: "yp-cr" }, warn(r), editing() ? box(r, "rate", "Rs a kg", { inputmode: "decimal" }) : h("b", { class: "yp-cfig" + (rs1(r) ? " yp-one" : "") }, figure(r.rate)), h("span", { class: "yp-cunit" }, "Rs/kg"))),
    cardMin: 300,
    empty: () => P.d && !P.d.has_prices ? emptyMonth() : "No yarn here." }));

  // ------------------------------------------------------------------ From the web: the kept web readings, read only (no mills)
  const figCell = (v, one) => v === null || v === undefined ? h("span", { class: "yp-none-fig" }, "—") : h("span", { class: one ? "yp-one" : null }, figure(v));
  const webTable = () => T.web || (T.web = RP.table({ id: "yarn-web", toolLead: () => chips(), label: "Yarn prices from the web", code: "key", exactWhole: true, key: r => r.key, title: r => r.key,
    grow: true, pageSize: 500,
    local: { rows: () => P.rows, hay: r => [r.key, r.similar, r.composition, r.count, r.site].map(plain).join(" \u0001 "), exact: r => similarList(r) },
    search: { placeholder: "Search a yarn, composition or site", label: "Search the yarns", like: "Search: contains the words", exact: "Exact search: the yarn (or one of its similar names) is one of those typed", exactWord: "Exact yarn" },
    filters: [{ id: "composition", label: "Composition" }, { id: "site", label: "Site" }],
    columns: [
      { id: "key", header: "Yarn", pin: true, width: 230, tdClass: "yp-key" },
      { id: "similar", header: "Similar names", width: 180, keepEmpty: true, value: r => plain(r.similar) || null },
      { id: "composition", header: "Composition", width: 170 },
      { id: "count", header: "Count", width: 120 },
      { id: "ne", header: "Ne", num: true, width: 80, value: r => r.ne ?? null, cell: r => figure(r.ne) },
      { id: "rate", header: "Rs/kg", num: true, width: 100, value: r => r.rate ?? null, cell: r => figCell(r.rate) },
      { id: "change", header: "vs last reading", num: true, width: 110, keepEmpty: true, help: "The change from the reading before (an earlier month)", value: r => r.change ?? null, cell: r => pill(r.change) },
      { id: "trend", header: "12 months", width: 92, keepEmpty: true, export: false, value: r => (r.trend || []).filter(v => v !== null).length || null, cell: r => spark(r.trend) },
      { id: "site", header: "Site", width: 150 },
      { id: "date", header: "Read on", width: 110, value: r => r.date || null, cell: r => r.date ? day(r.date) : "—" }],
    card: r => h("div", { class: "yp-card" },
      h("div", { class: "yp-cl" }, h("b", { class: "yp-cname" }, r.key), h("div", { class: "yp-cline" }, [r.site, r.date ? day(r.date) : null].filter(Boolean).join(" · "))),
      h("div", { class: "yp-cr" }, pill(r.change), h("b", { class: "yp-cfig" }, figure(r.rate)), h("span", { class: "yp-cunit" }, "Rs/kg"))),
    cardMin: 300,
    empty: () => P.d ? `No web prices for ${P.d.label} yet.` : "No yarn here." }));

  // ------------------------------------------------------------------ Suggestions: Standard, each mill and the web side by side (read only)
  const gapCell = v => v === null || v === undefined ? h("span", { class: "yp-none-fig" }, "—") : h("span", { class: "yp-gap " + (v > 0 ? "up" : v < 0 ? "down" : "flat") }, (v > 0 ? "+" : "") + fmt(v, 2) + "%");
  function sugTable() {
    const sheets = (P.d && P.d.sheets) || [], id = "sug:" + sheets.map(x => x.id).join(",");
    if (T[id]) return T[id];
    const keep = r => P.d.can_edit && r.web !== null && sheets.length ? h("button", { type: "button", class: "btn line yp-keep", "data-key": r.key, title: "Keep into a mill's sheet", "aria-label": `Keep ${r.key}'s web price into a mill's sheet`, onclick: () => keepPopup(r) }, "Keep…") : null;
    return (T[id] = RP.table({ id: "yarn-suggestions", toolLead: () => chips(), label: "Yarn price suggestions", code: "key", exactWhole: true, key: r => r.key, title: r => r.key,
      grow: true, pageSize: 500,
      local: { rows: () => P.rows, hay: r => [r.key, r.similar, r.composition, r.count, r.web_site].map(plain).join(" \u0001 "), exact: r => similarList(r) },
      search: { placeholder: "Search a yarn, composition or count", label: "Search the yarns", like: "Search: contains the words", exact: "Exact search: the yarn (or one of its similar names) is one of those typed", exactWord: "Exact yarn" },
      filters: [{ id: "composition", label: "Composition" }],
      columns: [
        { id: "key", header: "Yarn", pin: true, width: 230, tdClass: "yp-key" },
        { id: "composition", header: "Composition", width: 170 },
        { id: "count", header: "Count", width: 120 },
        { id: "standard", header: "Standard Rs/kg", num: true, width: 110, keepEmpty: true, value: r => r.standard ?? null, cell: r => figCell(r.standard, r.standard_placeholder) },
        ...sheets.map(m => ({ id: "m" + m.id, header: m.name, num: true, width: 110, keepEmpty: true, value: r => r.mills[String(m.id)] ?? null, cell: r => figCell(r.mills[String(m.id)]) })),
        { id: "web", header: "Web Rs/kg", num: true, width: 100, keepEmpty: true, value: r => r.web ?? null, cell: r => figCell(r.web) },
        { id: "gap", header: "Web vs Standard", num: true, width: 120, keepEmpty: true, value: r => r.gap ?? null, cell: r => gapCell(r.gap) },
        { id: "web_site", header: "Site", width: 140, keepEmpty: true, value: r => r.web_site || null },
        { id: "act", header: "", width: 90, keepEmpty: true, value: () => null, cell: keep }],
      card: r => h("div", { class: "yp-card" },
        h("div", { class: "yp-cl" }, h("b", { class: "yp-cname" }, r.key),
          h("div", { class: "yp-cline" }, ["Standard " + (r.standard === null ? "—" : figure(r.standard)), "Web " + (r.web === null ? "—" : figure(r.web))].join(" · ")),
          keep(r)),
        h("div", { class: "yp-cr" }, gapCell(r.gap))),
      cardMin: 300,
      empty: () => P.d ? `No prices to set side by side for ${P.d.label}.` : "No yarn here." }));
  }
  // Keep into a mill's sheet (Admin): the month's web price into a chosen mill sheet, never Standard
  function keepPopup(r) {
    const sheets = P.d.sheets || [];
    const sel = h("select", { class: "yp-sel", "aria-label": "Mill's sheet" }, sheets.map(m => h("option", { value: String(m.id) }, m.name)));
    const msg = h("div", { class: "yp-msg", "aria-live": "polite" });
    let s = null;
    const go = h("button", { type: "button", class: "btn fill yp-go", onclick: async () => {
      go.disabled = true;
      try {
        const b = await (await postJSON("/api/yarn-suggestions/keep", { month: P.d.month, key: r.key, sheet: Number(sel.value) })).json();
        s.remove();
        toast(b.kept ? `${r.key} Rs ${figure(b.rate)} kept into ${b.sheet.name}'s sheet for ${P.d.label}` : `${b.sheet.name}'s sheet has this price already`);
        await refresh();
      } catch (e) { go.disabled = false; fill(msg, h("div", { class: "notice err", role: "alert" }, e.message)); }
    } }, "Keep");
    s = dialog(`Keep into a mill's sheet · ${r.key}`, h("div", { class: "yp-pop" },
      h("p", {}, `Web price Rs ${figure(r.web)} (${r.web_site || "web"}), ${P.d.label}, into:`),
      h("label", { class: "yp-pick" }, h("span", { class: "yp-lbl" }, "Mill's sheet"), h("span", { class: "yp-selw" }, sel)), msg),
      [h("button", { type: "button", class: "btn yp-cancel", onclick: () => s.remove() }, "Cancel"), go]);
    s.classList.add("yp-dialog"); s.dataset.yp = "keep";
    return s;
  }

  // ------------------------------------------------------------------ the table across the page's width (Y4)
  // AG Grid's columns are fitted to their content (FE-Kit); here the room left in the card goes to the long words columns
  // (Yarn, Similar names, Composition, Count), worked out afresh from their fitted widths at each drawing and resize
  const STRETCH = { key: 3, similar: 3, composition: 2, count: 2 };
  function stretch() {
    const L = P.L, slot = L && L.ag, api = slot && slot.api, host = slot && slot.host;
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
    // no room left (a column beside them grew after they were stretched): back to their fitted widths
    const spare = Math.max(extra, 0), weight = grow.reduce((t, c) => t + STRETCH[c.getColId()], 0);
    let left = Math.floor(spare);
    const want = grow.map((c, i) => { const add = i === grow.length - 1 ? left : Math.floor(spare * STRETCH[c.getColId()] / weight); left -= add; return { key: c.getColId(), newWidth: Math.round(base[i] + add) }; });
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
  const openMonth = m => { const to = base() + "/" + m; if (location.hash !== to) location.hash = to; };
  function countWords() {
    const d = P.d;
    if (mill()) return d.has_prices ? `${fmt(d.counts.priced, 0)} of ${fmt(d.counts.yarns, 0)} yarns priced` + (d.counts.rs1 ? ` · ${fmt(d.counts.rs1, 0)} at Rs 1 (ask price)` : "") : "No prices yet";
    if (P.view === "web") return d.has_prices ? `${fmt(d.counts.yarns, 0)} ${d.counts.yarns === 1 ? "yarn" : "yarns"} from the web` : "No web prices yet";
    if (P.view === "sug") return `${fmt(d.rows.length, 0)} ${d.rows.length === 1 ? "yarn" : "yarns"}`;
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
      h("a", { class: "btn line yp-template", href: tplHref(d), download: "" }, icon(DOWN), "Template")] : [];
    // an admin's Delete forever (GP, 15-16 Dec 2026): a mill's sheet with every month's prices, one click; never Standard
    if (mill() && RP.kit.mayDeleteForever()) acts.push(h("button", { type: "button", class: "btn danger del-forever", "data-del": "yarn_sheet", onclick: deleteSheet }, "Delete forever"));
    fill(P.bar, h("div", { class: "yp-left" }, yearMonth(), h("h2", { class: "yp-month" }, d.label), h("span", { class: "yp-count" }, countWords())),
      acts.some(Boolean) ? h("div", { class: "yp-acts" }, acts) : null);
  }
  async function deleteSheet() {
    try { await RP.kit.deleteForever("yarn_sheet", [P.sheet]); P.pending.clear(); P.bad.clear(); location.hash = "#yarn/" + P.d.month; }
    catch (e) { toast(e.message, false); }
  }
  // a mill's sheet has its own template (its prices of the month, blank where none), never Standard's
  function tplHref(d) { return mill() ? `/api/yarn-sheets/${P.sheet}/${d.month}/template` : `/api/yarn-prices/${d.month}/template`; }
  function undo() { P.pending.clear(); P.bad.clear(); drawBar(); P.L.paint(); }

  // ------------------------------------------------------------------ Save: the month's changes in one go
  async function save() {
    if (!P.pending.size) return true;
    if (P.bad.size) { toast(`Rs/kg is a figure above 0 up to Rs ${fmt(RATE_MAX, 0)} (blank: Rs 1, no price yet): ${[...P.bad].join(", ")}`, false); return false; }
    // only the boxes changed, each yarn's key with them; a blank Rs/kg is sent as "" (the server saves Rs 1, a placeholder)
    const changes = [...P.pending].map(([key, p]) => Object.assign({ key }, p.rate !== undefined ? { rate: p.rate.trim() === "" ? "" : Number(p.rate.trim().replace(/,/g, "")) } : {},
      p.dye !== undefined ? { dye: p.dye.trim() } : {}, p.similar !== undefined ? { similar: p.similar.trim() } : {}));
    const btn = P.bar && P.bar.querySelector(".yp-save"); if (btn) btn.disabled = true;
    const label = mill() ? `${P.d.sheet.name}, ${P.d.label}` : P.d.label;
    let b;
    try {
      // the answer is the month as saved (the page's payload, with saved and rate_version); a mill's sheet: its Rs/kg only
      const rates = changes.map(x => ({ key: x.key, rate: x.rate })).filter(x => x.rate !== undefined);
      b = await (await (mill() ? postJSON(`/api/yarn-sheets/${P.sheet}/${P.d.month}`, { based_on: P.d.stamp, changes: rates })
        : postJSON(`/api/yarn-prices/${P.d.month}`, { based_on: P.d.stamp, changes }))).json();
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
      editing() ? h("button", { type: "button", class: "btn fill yp-migrate", onclick: migratePopup }, "Migrate yarn price data") : null,
      editing() && P.d.web_fill ? h("button", { type: "button", class: "btn line yp-webfill", onclick: () => webFillPopup() }, "Fill from web indices") : null);
  }
  // ------------------------------------------------------------------ Fill from web indices (Admin, GP 18 Dec 2026; rules/yarn_backfill.py)
  // a past month (or a range): the dry run's proposals as a table, then one Save of the months chosen
  function webFillPopup() {
    const d = P.d;
    const from = h("input", { type: "month", class: "yp-mon", "aria-label": "From month", min: "2017-01", value: d.month });
    const to = h("input", { type: "month", class: "yp-mon", "aria-label": "To month", min: "2017-01", value: d.month });
    const body = h("div", { class: "yp-wfbody" }), msg = h("div", { class: "yp-msg", "aria-live": "polite" });
    let s = null, got = null;
    const go = h("button", { type: "button", class: "btn fill yp-go", disabled: true, onclick: async () => {
      const months = got.months.filter(m => m.counts.proposed).map(m => m.month);
      go.disabled = true;
      try {
        const b = await (await postJSON("/api/yarn-backfill", { months, stamp: got.stamp })).json();
        s.remove();
        toast(`${fmt(b.written, 0)} yarn ${b.written === 1 ? "price" : "prices"} filled from web indices`);
        await refresh();
      } catch (e) { go.disabled = false; fill(msg, h("div", { class: "notice err", role: "alert" }, e.message)); if (e.status === 409) show(); }
    } }, "Save");
    const show = async () => {
      fill(msg); fill(body, h("p", { class: "empty" }, "Loading…")); go.disabled = true;
      try {
        got = await getJSON(`/api/yarn-backfill?from=${encodeURIComponent(from.value)}&to=${encodeURIComponent(to.value || from.value)}`);
        const many = got.months.length > 1, rows = [];
        for (const m of got.months) for (const r of m.rows) {
          const idx = r.rate === null ? r.why : `${fmt(r.index_then, 1)} → ${fmt(r.index_anchor, 1)}`;
          rows.push([...(many ? [m.label] : []), r.key, r.rate === null ? "—" : r.rate, r.series_label || "—", idx]);
        }
        const n = got.months.reduce((t, m) => t + m.counts.proposed, 0);
        fill(body, h("p", { class: "yp-wfcount" }, `${fmt(n, 0)} proposed · from ${got.anchor_label} prices`),
          dataTable({ columns: [...(many ? ["Month"] : []), "Yarn", "Rs/kg proposed", "Series", "Index then → anchor"], rows }, { label: "Proposed yarn prices", filter: true }));
        go.textContent = n ? `Save ${fmt(n, 0)}` : "Save"; go.disabled = !n;
      } catch (e) { fill(body); fill(msg, h("div", { class: "notice err", role: "alert" }, e.message)); }
    };
    from.addEventListener("change", () => { if (!to.value || to.value < from.value) to.value = from.value; show(); });
    to.addEventListener("change", show);
    s = dialog("Fill from web indices", h("div", { class: "yp-pop yp-wide yp-wfpop" },
      h("div", { class: "yp-pops" }, h("label", { class: "yp-pick" }, h("span", { class: "yp-lbl" }, "From"), from),
        h("label", { class: "yp-pick" }, h("span", { class: "yp-lbl" }, "To"), to),
        h("span", { class: "yp-info", tabindex: "0", title: "Latest month's price x the web index of the month / the index at the latest month, rounded to Rs 1. A yarn priced in the month already is left as it is. Saved prices are marked ⚠ From web." }, "ⓘ")),
      body, msg), [h("button", { type: "button", class: "btn yp-cancel", onclick: () => s.remove() }, "Cancel"), go]);
    s.classList.add("yp-dialog", "yp-big"); s.dataset.yp = "webfill";
    show();
    return s;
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
        const r = await fetch(mill() ? `/api/yarn-sheets/${P.sheet}/${d.month}/upload` : `/api/yarn-prices/${d.month}/upload`, { method: "POST", body: fd }), b = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(b.detail || r.statusText);
        const said = `${fmt(b.taken, 0)} ${b.taken === 1 ? "row" : "rows"} taken` + (b.added ? `, ${fmt(b.added, 0)} new ${b.added === 1 ? "yarn" : "yarns"} added` : "")
          + (b.skipped ? `, ${fmt(b.skipped, 0)} blank left as ${b.skipped === 1 ? "it was" : "they were"}` : "");
        toast(said + (b.rejected.length ? `; ${b.rejected.length} not taken (listed)` : ""));
        if (b.taken || b.added) await refresh();
        if (!b.rejected.length) { s.remove(); return; }
        fill(msg, h("div", { class: "notice warn yp-rejected", role: "status" }, h("b", {}, said + ". Not taken:"),
          h("ul", {}, b.rejected.map(x => h("li", {}, x.text || `Row ${x.row}: ${x.why}`)))));
        input.value = "";
      } catch (e) { fill(msg, h("div", { class: "notice err", role: "alert" }, e.message)); }
      finally { go.disabled = false; }
    } }, "Upload");
    s = dialog(`Upload yarn prices · ${mill() ? d.sheet.name + ", " : ""}${d.label}`, h("div", { class: "yp-pop yp-uploadpop" },
      h("a", { class: "btn line yp-tpl", href: tplHref(d), download: "" }, icon(DOWN), "Download template (Excel)"),
      input,
      mill() ? h("p", { class: "sub" }, `Each yarn of the list (by Yarn or a similar name) gets the file's Rs/kg in ${d.sheet.name}'s sheet; a blank Rs/kg leaves the yarn as it is, 1 is Rs 1 (no price yet); a yarn not on the list is not taken.`)
        : h("p", { class: "sub" }, "Columns as the table: Yarn · Similar names · Composition · Count · Resultant count in Ne · Rs/kg · Dye charge. All filled except Similar names and Rs/kg (blank = Rs 1, Ask break-up)."),
      mill() ? null : h("p", { class: "sub" }, "A yarn already in the list (by Yarn or a similar name) gets the file's price for this month; a new yarn is added to the list."), msg),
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
    P.rows = d.has_prices || mill() ? d.rows : [];
    return d;
  }
  const url = month => (mill() ? `/api/yarn-sheets/${P.sheet}` : P.view === "web" ? "/api/yarn-web" : P.view === "sug" ? "/api/yarn-suggestions" : "/api/yarn-prices")
    + (month ? "?month=" + encodeURIComponent(month) : "");
  const read = async month => take(await getJSON(url(month)));
  // a month's answer drawn in place (the page stays): the bar and the table
  function shown(d) {
    take(d);
    if (!P.bar || !P.bar.isConnected) return;
    drawBar();
    if (P.box) P.box.classList.toggle("yp-none", P.view === "standard" && !d.has_prices);
    P.L.reload();
  }
  // the month read again after an upload, a stale save or a web price kept, and drawn
  const refresh = async () => shown(await getJSON(url(P.month)));

  // leaving the month or the page with unsaved boxes asks first (the shell's guard: Save, Discard or Stay)
  const guard = () => P.pending.size && P.bar && P.bar.isConnected ? { label: where(), save } : null;

  // the page's popups (Upload, Migrate, Fibre factors, Change history) go when the page is left
  addEventListener("hashchange", () => { if (!/^#yarn(\/|$)/.test(location.hash)) document.querySelectorAll(".scrim.yp-dialog").forEach(e => e.remove()); });

  // ------------------------------------------------------------------ the switch (stage 4) and In-house's sheet tabs
  const CHIPS = [["inhouse", "In-house", "#yarn"], ["web", "From the web", "#yarn/web"], ["sug", "Suggestions", "#yarn/suggestions"],
    ["forecast", "Yarn forecast", "#forecast"], ["intake", "Bring in prices", "#intake"]];
  function chips() {
    const on = P.view === "web" ? "web" : P.view === "sug" ? "sug" : "inhouse";
    const keepMonth = to => /^#yarn/.test(to) && P.d ? (to === "#yarn" ? "#yarn/" : to + "/") + P.d.month : to;
    // one small switch at the left of the table's toolbar (GP, 17 Dec 2026, "Right cost is the model for space"; FE-Kit's subSwitch)
    return RP.kit.subSwitch("Yarn prices", CHIPS.map(([id, label, to]) => [keepMonth(to), label, id === on, { "data-chip": id }]), "yp-chips noprint");
  }
  function sheetTabs() {
    const here = mill() ? String(P.sheet) : "";
    const go = to => { if (location.hash !== to) location.hash = to; };
    return h("div", { class: "yp-sheetrow" }, h("div", { class: "yp-sheettabs", role: "tablist", "aria-label": "Yarn price sheets" },
      h("button", { type: "button", role: "tab", class: "yp-stab" + (here === "" ? " on" : ""), "aria-selected": String(here === ""), "data-sheet": "", onclick: () => go("#yarn/" + P.d.month) }, "Standard"),
      P.sheets.map(m => h("button", { type: "button", role: "tab", class: "yp-stab" + (here === String(m.id) ? " on" : ""), "aria-selected": String(here === String(m.id)),
        "data-sheet": String(m.id), onclick: () => go(`#yarn/mill/${m.id}/${P.d.month}`) }, m.name)),
      P.canCreate ? h("button", { type: "button", class: "yp-create", onclick: createPopup }, "+ Create new") : null));
  }
  // + Create new (Admin): a mill's name, picked from the list or typed; the sheet starts with no prices
  function createPopup() {
    const inp = h("input", { type: "text", class: "yp-name", list: "yp-mills", "aria-label": "Mill's name", placeholder: "Pick or type a mill", autocomplete: "off" });
    const msg = h("div", { class: "yp-msg", "aria-live": "polite" });
    let s = null;
    const go = h("button", { type: "button", class: "btn fill yp-go", onclick: async () => {
      if (!inp.value.trim()) { fill(msg, h("div", { class: "notice err", role: "alert" }, "Give the mill's name.")); return; }
      go.disabled = true;
      try {
        const b = await (await postJSON("/api/yarn-sheets", { name: inp.value.trim() })).json();
        s.remove();
        toast(`${b.name}'s yarn sheet made` + (b.copied ? `, ${fmt(b.copied, 0)} prices from Our mills' prices` : "")
          + (b.skipped_gst ? `; ${fmt(b.skipped_gst, 0)} with GST not copied` : ""));
        location.hash = `#yarn/mill/${b.id}/${P.d.month}`;
      } catch (e) { go.disabled = false; fill(msg, h("div", { class: "notice err", role: "alert" }, e.message)); }
    } }, "Create");
    inp.addEventListener("keydown", e => { if (e.key === "Enter") go.click(); });
    s = dialog("Create a mill's yarn sheet", h("div", { class: "yp-pop" },
      h("label", { class: "yp-field" }, h("span", { class: "yp-lbl" }, "Mill"), inp),
      h("datalist", { id: "yp-mills" }, P.millNames.map(n => h("option", { value: n }))),
      h("p", { class: "sub" }, "Same yarns as Standard, no prices yet."), msg),
      [h("button", { type: "button", class: "btn yp-cancel", onclick: () => s.remove() }, "Cancel"), go]);
    s.classList.add("yp-dialog"); s.dataset.yp = "create";
    setTimeout(() => inp.focus(), 0);
    return s;
  }

  RP.page("yarn", { title: "Yarn prices", section: "Prices", v3: true }, async (arg, ctx) => {
    if (!P.guard && RP.beforeLeave) P.guard = RP.beforeLeave(guard);
    document.querySelectorAll(".scrim.yp-dialog").forEach(e => e.remove());          // another month's popup goes with it
    let want = decodeURIComponent(arg || "").trim(), month = null;
    // an address put in place goes through the shell (a hashchange), so the address it holds as shown is the new one, and the
    // page is drawn for it there (this drawing is then dropped)
    const instead = to => { history.replaceState(history.state, "", to); dispatchEvent(new HashChangeEvent("hashchange")); return []; };
    // D6: the old chips' addresses (#yarn/blends, #yarn/cotton, and #blendyarns through them) open this month
    if (want === "blends" || want === "cotton") return instead("#yarn");
    // stage 4: the view in the address: mill/<id>, web or suggestions, then the month
    let view = "standard", sheet = null, x;
    if ((x = /^mill\/(\d+)(?:\/(.*))?$/.exec(want))) { view = "mill"; sheet = Number(x[1]); want = x[2] || ""; }
    else if ((x = /^(web|suggestions)(?:\/(.*))?$/.exec(want))) { view = x[1] === "web" ? "web" : "sug"; want = x[2] || ""; }
    if (MONTH_RE.test(want)) { month = want; want = ""; }
    if (view !== "standard" && want) return instead("#yarn");
    P.view = view; P.sheet = sheet;
    // a month before 2010 or after this one (the server refuses it, 400): this month's address
    if (month && month < "2010-01") return instead("#yarn");
    let d, list = null;
    try { [d, list] = await Promise.all([read(month), view === "standard" || view === "mill" ? getJSON("/api/yarn-sheets") : null]); }
    catch (e) { if (month && e.status === 400) return instead(view === "standard" ? "#yarn" : base()); if (e.status === 404) return instead("#yarn"); throw e; }
    if (list) { P.sheets = list.sheets; P.millNames = list.mill_names || []; P.canCreate = !!list.can_edit; }
    P.pending.clear(); P.bad.clear();
    const L = P.L = view === "web" ? webTable() : view === "sug" ? sugTable() : yarnTable();
    // #yarn/<yarn key>: this month found by that yarn (as before); the yarn an address searched is cleared on leaving it
    if (want) { L.search.text = want; L.search.mode = "exact"; L.search.active = { text: want, mode: "exact" }; if (L.input) L.input.value = want; }
    else if (P.addrSearch && L.search.active && L.search.active.text === P.addrSearch) { L.search.text = ""; L.search.active = null; if (L.input) L.input.value = ""; }
    P.addrSearch = want || null;
    P.bar = h("div", { class: "yp-bar" });
    drawBar();
    const tableBox = P.box = h("div", { class: "yp-table" + (view === "standard" && !d.has_prices ? " yp-none" : "") });
    fill(tableBox, L.node());
    if (L.loaded) L.reload();
    watchStretch(L.el);
    // one line behind the ⓘ beside the title (Y9)
    ctx.info("Yarn prices by month. Pick a year and month, edit Rs/kg in the table and Save. Rs 1 = no price yet: costings on it say Ask break-up.",
      "In-house: Standard is the sheet costings use; a mill's sheet holds that mill's prices and never feeds a costing. From the web: prices read from web sites, kept after a person's OK. Suggestions: Standard, each mill and the web side by side; a web price goes into a mill's sheet only when kept.");
    // an editor picking a month with no prices: the Migrate popup opens by itself, once for that month (Standard only)
    if (view === "standard" && !d.has_prices && d.can_edit && P.auto !== d.month) { P.auto = d.month; setTimeout(() => { if (P.bar && P.bar.isConnected && P.view === "standard" && P.d.month === d.month && !P.d.has_prices) migratePopup(); }, 0); }
    if (d.has_prices) P.auto = null;
    return [h("div", { class: "yarnp" }, view === "standard" || view === "mill" ? sheetTabs() : null, P.bar, tableBox)];
  });
})();
