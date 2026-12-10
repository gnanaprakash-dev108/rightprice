/* FE-Purchases-Lines (the block split, GP, 7 Dec 2026): #purchase-lines, every stored purchase line, filtered. Moved
   as is from web/purchases.js; the helpers the pages of Purchases share are web/pages/purchases-shared.js
   (window.RP_PUR). */
"use strict";
(function () {
  const { may, known, api, day, crumbs, table, wide, groupLink, openHistory, codeLink, needsDb, info, head, secHead,
    monthWords, unitLabel, qtyWords, priceWords, page, fillP, reloadCosts } = window.RP_PUR;
  // ---------------------------------------------------------------- #purchase-lines: every stored line, filtered (GP, 28 Nov 2026)
  // Filtered and paged on the server (it stays quick with a million lines); the download has what is filtered. The
  // table of order types is on this page too: a rates editor or an admin corrects it, and the lines are counted again.
  // Part F3-C (GP, 7 Dec 2026, "One table: Right cost's"): the lines are the one table, Right cost's (RP.table in
  // web/pages/rightcost-table.js): its toolbar, saved views, sort, Filters panel, Columns panel, ⋮ (Export as shown and the
  // ticked rows), cards, a phone's rows, the next page on the reader's own scroll. The page's own filters are in its Filters
  // panel; "Lines that count" (the default) and "All lines" are its saved views.
  const pl = { types: null, ready: false, table: null, skip: null, noted: false };
  const PL_LABELS = { order_type: "Order type", sourcing: "Mode of sourcing", unit: "Unit", currency: "Currency", month: "Month", mill: "Mill", counts: "Counts in the figures", group: "Fab group", code: "Fabric code" };
  const PL_TEXT = ["group", "code"];
  const PL_DEFAULT = { counts: ["counts"] };
  // the filters are kept in the address (#purchase-lines/<filters>), so a reload, a bookmark or Back keeps them, and in the
  // table's view in this browser, so the page opens again on the filters last used;
  // it opens on the lines that count (domestic bulk orders per metre, priced: what prices, ranges and verdicts rest on);
  // "All lines" is one click away and its own address (#purchase-lines/all)
  const plIsDefault = f => JSON.stringify(f || {}) === JSON.stringify(PL_DEFAULT);
  const plQuery = f => Object.entries(f).flatMap(([k, v]) => (Array.isArray(v) ? v : [v]).map(x => `${k}=${encodeURIComponent(x)}`)).join("&");
  const plAddress = f => plIsDefault(f) ? "#purchase-lines" : "#purchase-lines/" + (Object.keys(f).length ? encodeURIComponent(plQuery(f)) : "all");
  const plParse = arg => {          // the address's filters (the route has decoded it once: what is left is the query; "all": none)
    const f = {};
    for (const [k, v] of new URLSearchParams(arg)) {
      if (!(k in PL_LABELS) || !v.trim() || v.length > 200) continue;
      if (PL_TEXT.includes(k)) f[k] = v.trim(); else if (!(f[k] || []).includes(v)) f[k] = (f[k] || []).concat([v]);
    }
    return f;
  };
  const sameF = (a, b) => JSON.stringify(Object.entries(a || {}).sort()) === JSON.stringify(Object.entries(b || {}).sort());
  // a line with no price (a stock transfer between own plants is priced 0): said, never "Rs 0.00"
  const noPrice = r => !r.price ? h("span", { class: "muted" }, r.order_type === "Stock transfer" ? "transfer, no price" : "no price") : null;
  const lineRs = r => noPrice(r) ? "" : r.price_rs === null ? h("span", { class: "muted", title: r.rate_why || "" }, r.rate_why ? "no rate yet" : "") : n2(r.price_rs);
  // a card's one price (look v2, 10 Dec 2026): the price as ordered; its rupees beside it only for another currency (an
  // import), where they are another figure. Price and Price Rs are two fields (Price Rs is the price times the exchange
  // rate, 1 for rupees): on a computer both columns stay.
  const cardPrice = r => noPrice(r) || (r.currency && r.currency !== "INR" ? h("span", {}, priceWords(r), " · Rs ", lineRs(r)) : priceWords(r));
  const facet = L => (L.data && L.data.facets) || {};
  const linesTable = () => pl.table || (pl.table = plMake());
  function plMake() {
    // the table tool's earlier view of this list (part F3, "rp-grid:purchase-lines:v1"), read once by RP.table: its "all"
    // (every line chosen, no filter) is no filter of the new table, so it is read here first and opens All lines
    let wasAll = false;
    try { const old = localStorage.getItem("rp-table:purchase-lines:v1") === null && JSON.parse(localStorage.getItem("rp-grid:purchase-lines:v1") || "null");
      wasAll = !!(old && old.v === 1 && old.filters && typeof old.filters === "object" && old.filters.all); } catch (e) { wasAll = false; }
    const L = RP.table({
      id: "purchase-lines", label: "Purchase lines", code: "code",
      key: r => `${r.po}/${r.item}`, title: r => `order ${r.po}/${r.item}`,
      open: r => { if (r.code) openHistory(r.code); },
      // the ids are the server's download columns (rules/purchase_lines.py _line_cols); sort: true where the server sorts
      columns: [
        { id: "date", header: "Date", width: 104, pin: true, sort: true, firstDir: "desc", cell: r => day(r.date) },
        { id: "order", header: "Order", width: 130, sort: true, firstDir: "desc", cell: r => `${r.po}/${r.item}` },
        { id: "code", header: "Fabric code", width: 130, sort: true, cell: r => r.code ? codeLink(r.code) : "" },
        { id: "mill", header: "Mill", width: 200, sort: true, wrap: true, cell: r => r.mill || "" },
        // round 7: SAP's own document type is for the admin who maps it (Order types, below); everyone else reads the order type
        { id: "sap_type", header: "SAP type", width: 80, sort: true, can: () => may("do:edit_rates"), cell: r => r.sap_type },
        { id: "order_type", header: "Order type", width: 120, cell: r => r.order_type },
        { id: "sourcing", header: "Sourcing", width: 110, sort: true, cell: r => r.sourcing + (r.currency && r.currency !== "INR" ? `, ${r.currency}` : "") },
        { id: "qty", header: "Quantity", width: 110, num: true, sort: true, cell: r => qtyWords(r) },
        { id: "unit", header: "Unit", width: 70, sort: true, hidden: true, cell: r => r.unit },
        { id: "price", header: "Price", width: 130, num: true, sort: true, cell: r => noPrice(r) || priceWords(r) },
        { id: "currency", header: "Currency", width: 80, sort: true, hidden: true, cell: r => r.currency },
        { id: "rate", header: "Rate", width: 80, num: true, cell: r => r.rate === null ? "" : n2(r.rate) },
        { id: "price_rs", header: "Price Rs", width: 100, num: true, cell: r => lineRs(r) },
        { id: "value_rs", header: "Value Rs", width: 110, num: true, cell: r => r.value_rs === null || noPrice(r) ? "" : n0(r.value_rs) },
        { id: "counts", header: "Counts", width: 150, wrap: true, cell: r => r.counts ? "yes" : h("span", { class: "muted", title: r.why || "" }, "no: " + (r.why || "")) },
        { id: "why", header: "Why not", width: 200, wrap: true, hidden: true, cell: r => r.why || "" },
        { id: "group", header: "Fab group", width: 110, cell: r => r.group ? groupLink(r.group) : "" },
        { id: "construction", header: "Construction", width: 260, wrap: true, cell: r => h("span", { class: "muted" }, r.construction || "") },
      ],
      source: RP.grid.server("/api/purchases/lines", { rows: "rows" }),
      download: p => "/api/purchases/lines/download?" + p,
      exportShown: { url: "/api/lists/purchase-lines/download", method: "POST" },          // the ticked lines (RP.table POSTs them; the method named for check_server's reading of the calls)
      search: { placeholder: "Fabric code, mill or order number", label: "Search the purchase lines",
        like: "Search: the fabric code, the mill or the order (PO) number contains", exact: "Exact search: the fabric code matches exactly", exactWord: "Exact code" },
      sort: { field: "date", dir: "desc" },
      filters: [
        { id: "order_type", label: PL_LABELS.order_type, values: L => (facet(L).order_types || []).map(([v, n]) => [v, v, n]) },
        { id: "sourcing", label: PL_LABELS.sourcing, values: () => [["Domestic", "Domestic", null], ["Import", "Import", null]] },
        { id: "unit", label: PL_LABELS.unit, values: L => (facet(L).units || []).filter(([v]) => v).map(([v, n]) => [v, unitLabel(v), n]) },
        { id: "currency", label: PL_LABELS.currency, values: L => (facet(L).currencies || []).filter(([v]) => v).map(([v, n]) => [v, v, n]) },
        { id: "month", label: PL_LABELS.month, values: L => (facet(L).months || []).map(([v, n]) => [v, monthWords(v), n]) },
        { id: "mill", label: PL_LABELS.mill, values: L => (facet(L).mills || []).map(([v, n]) => [v, v, n]) },
        { id: "counts", label: PL_LABELS.counts, values: () => [["counts", "Yes", null], ["apart", "No: kept apart (in no rupees-per-metre figure)", null]] },
        { id: "group", label: PL_LABELS.group, text: true, placeholder: "F0012" },
        { id: "code", label: PL_LABELS.code, text: true, placeholder: "A fabric code" },
      ],
      views: [{ name: "Default", filters: PL_DEFAULT }, { name: "Lines that count", filters: PL_DEFAULT }, { name: "All lines", filters: {} }],
      card: r => ({ code: r.code || `${r.po}/${r.item}`, side: day(r.date), desc: [r.order_type, `${r.po}/${r.item}`].filter(Boolean).join(" · "), icon: "fabric",
        figs: [["Quantity", qtyWords(r)], ["Price", cardPrice(r)], ["Counts", r.counts ? "yes" : "no"]],
        lines: [h("span", { class: "plmill" }, r.mill || "", r.mill && r.group ? " · " : "", r.group ? h("span", {}, "Fab group ", groupLink(r.group)) : null)] }),
      onLoad: () => plRefresh(),
      // the address follows the filters (a reload, a bookmark or Back keeps them); the page's own words above the table too
      onFilters: L => { const to = plAddress(L.filters); if (location.hash !== to && state.page && state.page.id === "purchase-lines") { pl.skip = to; location.hash = to; } else plRefresh(); },
      empty: () => "No purchase line yet.",
    });
    // a browser that never chose (or whose kept view was damaged, or emptied by hand): the lines that count
    if (wasAll) { L.filters = {}; L.saved = "All lines"; L.keep(); }
    else if (!Object.keys(L.filters).length && L.saved === "Default") { L.filters = JSON.parse(JSON.stringify(PL_DEFAULT)); L.saved = "Lines that count"; L.keep(); }
    return L;
  }
  // what the table's answer or filters change on the page (the words above it), without drawing the table again (its scroll kept)
  function plRefresh() {
    if (!(state.page && state.page.id === "purchase-lines") || !pl.ready) return;
    const L = linesTable(), was = document.querySelector(".main .rp-purch .plshown");
    if (!L.el.isConnected || !was || (L.data && !pl.noted) || (L.error && !L.data && needsDb(L.error))) return render();
    was.replaceWith(plShown(L));
  }
  async function enterLines() {
    await known(); if (!may("page:purchase_lines")) return;
    const L = linesTable();
    const arg = (state.page && state.page.arg) || "";
    pl.ready = true;
    if (pl.skip && location.hash === pl.skip) { pl.skip = null; if (!L.el.isConnected) render(); return; }     // the table changed the address itself: it has asked already
    pl.skip = null;
    if (!arg && !plIsDefault(L.filters)) { location.hash = plAddress(L.filters); return; }      // the filters last used, in the address
    api("/api/purchases/order-types").then(t => { pl.types = t; if (state.page && state.page.id === "purchase-lines") render(); }).catch(() => { /* the table says */ });
    const f = arg ? plParse(arg) : L.filters;
    if (!sameF(f, L.filters)) L.setFilters(f); else L.reload();
    if (!L.el.isConnected) render();
  }
  // what is shown, said plainly above the list, with the way to the rest
  function plShown(L) {
    const p = plShownLine(L), cut = L.search.active && L.data && L.data.search_note;          // a search cut short by the server: said
    if (cut) p.append(h("span", { class: "muted plcut" }, cut));
    return p;
  }
  function plShownLine(L) {
    const f = L.filters, allBtn = h("button", { type: "button", class: "btn line", onclick: () => L.applySaved("All lines") }, "All lines");
    const words = (k, v) => (Array.isArray(v) ? v : [v]).map(x => k === "counts" ? (x === "counts" ? "yes" : "no (kept apart)") : k === "month" ? monthWords(x) : x).join(", ");
    return plIsDefault(f) ? h("p", { class: "plshown" }, h("b", {}, "Showing the lines that count in prices"), info("Showing the lines that count in prices: domestic bulk orders per metre, priced; letters of intent and prices held apart to check (far from the code’s other prices) left out. The same lines as “Purchase lines that count” on Purchase files.", "About the lines shown"), allBtn)
      : !Object.keys(f).length ? h("p", { class: "plshown" }, h("b", {}, "Showing all lines"), " (stock transfers, samples, letters of intent, imports and returns too). ",
        h("button", { type: "button", class: "btn line", onclick: () => L.applySaved("Lines that count") }, "Only the lines that count"))
      : h("p", { class: "plshown" }, h("b", {}, "Filtered: "), Object.entries(f).map(([k, v]) => `${PL_LABELS[k] || k} = ${words(k, v)}`).join("; ") + ". ", allBtn);
  }
  function renderLines(main) {
    tip.hidden = true;
    $("#selbar").hidden = true;
    const top = crumbs("Purchase lines"), L = linesTable(), d = L.data;
    // the one line under the title; the rest of the page's words behind its ⓘ (look v2, 10 Dec 2026)
    const title = head("Purchase lines", "Every order line of the purchase files, as in the orders.", "Only some count in prices, ranges and verdicts.", d ? d.note : null);
    if (L.error && !d && needsDb(L.error)) return fillP(main, top, title, h("p", { class: "note" }, L.error));
    if (!pl.ready) return fillP(main, top, title, h("div", { class: "empty" }, "Loading…"));
    pl.noted = !!d;
    fillP(main, top, title, plShown(L),
      window.RP_PUR.ticks(L), orderTypes());
  }
  function orderTypes() {
    const t = pl.types;
    if (!t) return null;
    const edit = may("do:edit_rates");
    const put = async (sap_type, category) => {
      try { const r = await api("/api/purchases/order-types", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ sap_type, category }) });
        toast(`${r.sap_type} is ${r.category} now` + (r.lines_now_counted || r.lines_now_apart ? `: ${n0(r.lines_now_counted)} lines count, ${n0(r.lines_now_apart)} kept apart` : "")); reloadCosts(); page.group = null; enterLines(); }
      catch (e) { toast(e.message, false); }
    };
    const pick = (sap, now) => edit ? h("select", { "aria-label": `Order type of ${sap}`, onchange: e => put(sap, e.target.value) }, (now ? [] : [h("option", { value: "" }, "Other (not in the table)")]).concat(t.categories.map(cat => h("option", { value: cat, selected: cat === now ? true : null }, cat)))) : (now || "Other");
    return h("section", { class: "sec" }, secHead("h2", "Order types", t.rule + (edit ? " Changing one counts its lines again at once." : " A rates editor or an admin changes them.")),
      table(["SAP type", "Order type", "Lines", "From"], t.types.map(x => [x.sap_type, pick(x.sap_type, x.category), n0(x.lines), wide(h("span", { class: "muted" }, x.basis + (x.changed_by ? `, ${x.changed_by}` : "") + (x.basis.startsWith("Set") ? ` on ${day(x.changed_at)}` : "")))]), [2]),
      t.not_in_table.length ? [h("h3", {}, "Types the history has that the table does not (counted as Other)"),
        table(["SAP type", "Order type", "Lines"], t.not_in_table.map(x => [x.sap_type || "(blank)", x.sap_type ? pick(x.sap_type, null) : "Other", n0(x.lines)]), [2])] : null);
  }

  // ---------------------------------------------------------------- what the shell sees
  window.RP_PAGES = Object.assign(window.RP_PAGES || {}, {
    "purchase-lines": { enter: enterLines, render: renderLines, title: () => "Purchase lines", rail: "purchases" },
  });
})();
