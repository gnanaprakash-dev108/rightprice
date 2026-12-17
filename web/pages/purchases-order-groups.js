/* FE-Purchases-OrderGroups (GP's Dec 11 job, part J9-J13, 12 Dec 2026): Purchases › Order › Order group (#order-groups), one
   row per purchase order number, its lines added up (rules/order_groups.py, GET /api/purchases/orders), over the lines Order
   › Order's view and filters keep: the same Filters panel and saved views ("Lines that count", "All lines"), the same search
   (an order number, a fabric code or a mill). On Right cost's table (RP.table, web/pages/rightcost-table.js), as the other
   Purchases lists: "Showing X of Y records", the server's sort (Order, Date, Mill, Lines, Metres), 100 orders at a time,
   Export as shown, cards on a phone. A row opens Order › Order on that order's lines only (the exact "Order" filter, kept
   in its address), with this page's other filters. The helpers the pages of Purchases share are
   web/pages/purchases-shared.js (window.RP_PUR). */
"use strict";
(function () {
  const { may, known, day, crumbs, needsDb, head, fillP, leave, linesAddress, lineFilters, lineViews, linesShown, LINE_DEFAULT } = window.RP_PUR;
  const og = { ready: false, table: null, noted: false };
  const plural = (n, one, many) => `${n0(n)} ${n === 1 ? one : many}`;
  // a cell's ⓘ: what is left out of its figure, said on hover (and to a screen reader)
  const note = words => h("span", { class: "og-i", title: words, "aria-label": words, role: "img" }, "ⓘ");
  const noMetresWords = r => [r.no_metres - (r.no_qty || 0) ? `${plural(r.no_metres - (r.no_qty || 0), "line", "lines")} not in metres (kg or pieces)` : "",
    r.no_qty ? `${plural(r.no_qty, "line", "lines")} with no quantity` : ""].filter(Boolean).join("; ") + ": left out of Metres and Avg Rs/m";
  const metresCell = r => h("span", { class: "og-fig" }, r.metres === null ? "" : RP.kit.bracketNeg(r.metres, v => `${n0(v)} m`), r.no_metres ? note(noMetresWords(r)) : null);
  const noValueWords = r => [r.no_rate ? `${plural(r.no_rate, "line", "lines")} with no exchange rate for its month` : "",
    r.no_price ? `${plural(r.no_price, "line", "lines")} with no price` : "",
    r.no_value - r.no_rate - r.no_price > 0 ? `${plural(r.no_value - r.no_rate - r.no_price, "line", "lines")} with no quantity` : ""].filter(Boolean).join("; ")
    + ": left out of Value Rs and Avg Rs/m";
  const valueCell = r => h("span", { class: "og-fig" }, r.value_rs === null ? "" : RP.kit.bracketNeg(r.value_rs, n0), r.no_value ? note(noValueWords(r)) : null);
  const millWords = r => r.mill_words || "";          // the server's words, as the download writes them (one rule)
  const codesWords = r => !r.codes.length ? "" : r.codes[0] + (r.codes.length > 1 ? ` +${r.codes.length - 1}` : "");
  const codesCell = r => h("span", { title: r.codes.length > 1 ? r.codes.join(", ") : null }, codesWords(r));
  // a row's click: Order › Order on that order's lines only, with this page's filters (Dec 11 J11)
  const openOrder = (L, r) => { if (may("page:purchase_lines")) leave(linesAddress(Object.assign({}, L.filters, { po: r.po }), L.search.active)); };
  const groupsTable = () => og.table || (og.table = (() => {
    const L = RP.table({
      id: "order-groups", label: "Order groups", code: "order",
      key: r => r.po, title: r => `order ${r.po}`,
      grow: true,          // the table as tall as its rows, the page the one scroll (GP, 13 Dec 2026)
      open: r => openOrder(L, r),
      // the ids are the server's download columns (rules/order_groups.py _cols); sort: true where the server sorts
      columns: [
        { id: "order", header: "Order", width: 120, pin: true, sort: true, firstDir: "desc", value: r => r.po,
          cell: r => h("button", { type: "button", class: "code og-po", title: `Open order ${r.po}'s lines`, onclick: e => { e.stopPropagation(); openOrder(L, r); } }, r.po) },
        { id: "date", header: "Date", width: 100, sort: true, firstDir: "desc", cell: r => day(r.date), value: r => r.date ? String(r.date).slice(0, 10) : null },
        { id: "mill", header: "Mill", width: 200, sort: true, firstDir: "asc", wrap: true, cell: r => h("span", { title: r.mills_more ? `${r.mill || ""} and ${plural(r.mills_more, "other mill", "other mills")}` : null }, millWords(r)), value: millWords },
        { id: "lines", header: "Lines", width: 70, num: true, sort: true, cell: r => n0(r.lines), value: r => r.lines },
        { id: "codes", header: "Fabric codes", width: 130, cell: codesCell, value: r => r.codes.join(", ") },
        { id: "metres", header: "Metres", width: 110, num: true, sort: true, cell: metresCell, value: r => r.metres },
        { id: "value_rs", header: "Value Rs", width: 120, num: true, cell: valueCell, value: r => r.value_rs },
        { id: "avg_rs_m", header: "Avg Rs/m", width: 100, num: true, cell: r => r.avg_rs_m === null ? "" : n2(r.avg_rs_m), value: r => r.avg_rs_m },
      ],
      source: RP.grid.server("/api/purchases/orders", { rows: "orders" }),
      download: p => "/api/purchases/orders/download?" + p,
      exportShown: { url: "/api/lists/purchase-lines/download", method: "POST" },          // the ticked orders (Order › Order's own address: the same permission)
      search: { placeholder: "Order number, fabric code or mill", label: "Search the orders",
        like: "Search: the order number, a fabric code or the mill contains", exact: "Exact search: the order number or a fabric code of the order matches exactly", exactWord: "Exact" },
      sort: { field: "date", dir: "desc" },
      filters: lineFilters(),
      views: lineViews(),
      card: r => ({ code: r.po, side: day(r.date), desc: millWords(r), icon: "fabric",
        figs: [["Lines", n0(r.lines)], ["Metres", metresCell(r)], ["Value Rs", valueCell(r)], ["Avg Rs/m", r.avg_rs_m === null ? "" : n2(r.avg_rs_m)]],
        lines: r.codes.length ? [h("span", { class: "muted", title: r.codes.join(", ") }, codesWords(r))] : [] }),
      onLoad: () => ogRefresh(),
      onFilters: () => ogRefresh(),
      empty: () => "No purchase order yet.",
    });
    // a browser that never chose: the lines that count, as Order › Order opens
    if (!Object.keys(L.filters).length && L.saved === "Default") { L.filters = JSON.parse(JSON.stringify(LINE_DEFAULT)); L.saved = "Lines that count"; L.keep(); }
    return L;
  })());
  // the words above the table follow its answer and filters, without drawing the table again (its scroll kept)
  function ogRefresh() {
    if (!(state.page && state.page.id === "order-groups") || !og.ready) return;
    const L = groupsTable(), was = document.querySelector(".main .rp-purch .plshown");
    if (!L.el.isConnected || !was || (L.data && !og.noted) || (L.error && !L.data && needsDb(L.error))) return render();
    was.replaceWith(shown(L));
  }
  function shown(L) {
    const p = linesShown(L), cut = L.search.active && L.data && L.data.search_note;          // a search cut short by the server: said
    if (cut) p.append(h("span", { class: "muted plcut" }, cut));
    return p;
  }
  // a computer's table: a click anywhere on a row (not its tick box or a button) opens the order, as a phone's row does; the
  // row is known by its Order cell (the rows hold no key of their own)
  const rowClicks = L => {
    const el = window.RP_PUR.ticks(L);
    if (el && !el.rpOgRows) {
      el.rpOgRows = true;
      el.addEventListener("click", e => {
        const td = e.target.closest("td, .ag-cell"), tr = e.target.closest("tr, .ag-row");          // today's table or AG Grid's (Dec 11 C15)
        if (e.target.closest("input, a, button, label, .ck") || !td || !tr || !tr.closest("table.grid tbody, .rpag.grid") || td.querySelector("input.cb")) return;          // the tick box's cell ticks
        const cell = tr.querySelector("td[data-col='order']"), po = cell ? cell.textContent.trim() : "";
        const r = po && L.rows.find(x => x.po === po);
        if (r) openOrder(L, r);
      });
    }
    return el;
  };
  async function enterGroups() {
    await known(); if (!may("page:purchase_lines")) return;
    og.ready = true; og.noted = false;
    groupsTable().reload();
    render();
  }
  function renderGroups(main) {
    tip.hidden = true;
    $("#selbar").hidden = true;
    const top = crumbs("Order group"), L = groupsTable(), d = L.data;
    // the one line under the title; the rest behind its ⓘ (CLAUDE.md rule 5)
    const title = head("Purchases", "One row per purchase order: its lines added up.",
      "One row per purchase order number, over the lines Order › Order keeps with the same view and filters. Date: the order's earliest line. Mill: the mill of most metres (+1 when another mill has lines on the order). Metres: its lines in metres (a line in kg or pieces is left out, and counted in the ⓘ on its cell). Value Rs: its lines' Value Rs, as Order › Order shows them (a line with no exchange rate for its month is left out, and counted in the ⓘ). Avg Rs/m: Value Rs over the metres of its metre lines that have a value.",
      "Open an order for its lines on Order › Order. Value Rs and Avg Rs/m are worked out after the list is read, so they do not sort.");
    if (L.error && !d && needsDb(L.error)) return fillP(main, top, title, h("p", { class: "note" }, L.error));
    if (!og.ready) return fillP(main, top, title, h("div", { class: "empty" }, "Loading…"));
    og.noted = !!d;
    fill(main, h("div", { class: "rp-purch og-page" }, top, title, shown(L), rowClicks(L)));
  }

  // ---------------------------------------------------------------- what the shell sees
  window.RP_PAGES = Object.assign(window.RP_PAGES || {}, {
    "order-groups": { enter: enterGroups, render: renderGroups, title: () => "Order group · Purchases", rail: "purchases" },
  });
})();
