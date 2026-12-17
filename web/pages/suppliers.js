/* FE-Suppliers (the block split, GP, 7 Dec 2026): Purchases > Supplier, the supplier list (#suppliers). Moved as is from
   web/pages/rightcost-suppliers.js; a supplier's page is web/pages/supplier-page.js, and what both use (freightNote,
   returnedSection) is web/pages/purchases-shared.js (lakh is FE-Kit's, web/pages/common.js). rightcost-suppliers.js's
   own note, as it was:
   Purchases > Supplier: the supplier list (one line a mill) and a supplier's page (one mill, for the meeting with it).
   Split from web/rightcost.js on 1 Dec 2026; moved from Right cost's Suppliers tab to Purchases the same day (part F1, GP:
   the purchases are the brain). The list's figures are the server's (/api/suppliers, rules/supplier.py), over every
   purchase of the last 12 months as the brain costed it (rules/brain.py): the same figures as each supplier's page. */
"use strict";
// the list's columns: id (also its sort, and the server's download column), header, and how a supplier's figure is shown
// (the fields of /api/suppliers); width in pixels, so each header reads whole on two lines and nothing is cut short at 1280 px,
// and at 1440 px the columns up to "Not costed: metres, paid Rs/m" end inside the table, none cut at its edge (10 Dec 2026)
const SUP_COLS = [
  { id: "name", label: () => "Supplier (opens its page)", sort: "Supplier", width: 240 },
  { id: "bought", label: () => "Fabrics bought", n: true, width: 88, show: x => n0(x.bought) },
  // paid, should-cost and the gap on the same costed metres; what is not costed in a column of its own (recheck, 2 Dec 2026)
  { id: "metres", label: () => "Metres costed", n: true, width: 96, show: x => x.metres ? n0(x.metres) : h("span", { class: "muted" }, "none") },
  { id: "paid", label: () => "Paid Rs/m, on those metres", sort: "Paid Rs/m", n: true, width: 112, show: x => x.paid === null ? "" : n2(x.paid) },
  { id: "should", label: () => "Should-cost Rs/m, same metres", sort: "Should-cost Rs/m", n: true, width: 140, show: x => x.should === null ? h("span", { class: "muted" }, "not costed") : n2(x.should) },
  { id: "gap", label: () => "Average gap %", n: true, width: 150, show: x => x.gap === null ? h("span", { class: "muted" }, "not costed") : x.gap_unsure ? h("span", { class: "nw", title: "The tool is unsure of most of these metres' verdicts: not a figure to push on" }, pc(x.gap), " ", h("span", { class: "tag warn" }, "tool unsure")) : pc(x.gap) },
  // part P2 (gap study row 9): the gap against the mill's own band, as a bar about 0 (web/pages/common.js bandBar)
  { id: "band", label: () => "Gap against its own band", sort: "Gap against its own band", width: 300, show: (x, span) => RP.kit.bandBar(x, span) },
  { id: "metres_uncosted", label: () => "Not costed: metres, paid Rs/m", n: true, width: 160, show: x => x.metres_uncosted ? h("span", { class: "nw" }, `${n0(x.metres_uncosted)} m · ${n2(x.paid_uncosted)}`) : "0" },
  { id: "bought_above_range", label: () => "Rs paid above range (Push, firm)", n: true, width: 160, show: x => n0(x.bought_above_range) },
  { id: "bought_push", label: () => "Push, firm", sort: "Push, firm (fabrics)", n: true, width: 92, show: x => n0(x.bought_push) },
  { id: "bought_above_range_unsure", label: () => "Push, tool unsure: fabrics, Rs above range (not in the totals)", sort: "Push, tool unsure (Rs above range)", n: true, width: 260, show: x => x.bought_push_unsure ? h("span", { class: "nw" }, `${n0(x.bought_push_unsure)} · Rs ${n0(x.bought_above_range_unsure)}`) : "0" },
  { id: "bought_high", label: () => "Ask break-up, above range", n: true, width: 124, show: x => n0(x.bought_high) },
  { id: "bought_unsure", label: () => "Ask break-up", n: true, width: 100, show: x => n0(x.bought_unsure) },
  { id: "bought_not_costed", label: () => "Not costed", n: true, width: 92, show: x => n0(x.bought_not_costed) },
  { id: "returned", label: () => "Returned to supplier (lines)", n: true, width: 144, show: x => x.returned ? h("span", { class: "tag warn" }, n0(x.returned)) : "0" },
  { id: "quoted", label: () => "Quoted (fabric list)", n: true, width: 120, show: x => n0(x.quoted) },
];
// the band in words as the server writes it in a download (rules/table_tool.py _band_words), for the ticked rows' export
const supBandWords = x => x.gap === null || x.gap === undefined ? null : x.band_lo === null || x.band_lo === undefined || x.band_hi === null || x.band_hi === undefined ? "band still being worked out"
  : `${x.gap.toFixed(1)}% against ${x.band_lo.toFixed(1)}% to ${x.band_hi.toFixed(1)}%` + ({ above: ": above its band", inside: ": inside its band", below: ": below its band" }[x.against] || "");
// part F3-C (GP, 7 Dec 2026, "One table: Right cost's"): the list is Right cost's table (RP.table, web/pages/rightcost-table.js):
// its toolbar, the column header with the tick box, the Columns panel; asked of the server a page at a time, searched (like,
// or exact on the whole name), sorted and filtered there (/api/suppliers, rules/table_tool.py); Export in ⋮; cards on a phone
const supList = { L: null };
const supMillLink = x => h("button", { type: "button", class: "code", onclick: e => { e.stopPropagation(); location.hash = "#supplier/" + encodeURIComponent(x.key); } }, millName(x.name));
const supZNote = x => x.zloi ? h("div", { class: "muted znote" }, `+ ${n0(x.zloi)} bought only on letters of intent, not counted`) : null;
// the bars of the list share one scale (the server's: the largest gap or band edge over every mill, at most 40%)
const supSpan = () => (supList.L && supList.L.data && supList.L.data.span) || 40;
const supEmpty = id => !!(supList.L && supList.L.data && (supList.L.data.empty_cols || []).includes(id));
// a card (a computer's card view, a phone's Detailed) and a phone's compact row (the name, the first three figures, the bar)
function supCard(x) {
  return { code: millName(x.name), side: `${n0(x.bought)} ${x.bought === 1 ? "fabric" : "fabrics"} · ${n0(x.metres_all ?? x.metres)} m`, icon: "fabric",
    bar: x.against === "above" ? "var(--above)" : x.against === "inside" || x.against === "below" ? BAND_COLOR.Fair : "#B9BEC7",
    desc: x.zloi ? `+ ${n0(x.zloi)} bought only on letters of intent, not counted` : null,
    figs: [["Paid Rs/m", n2(x.paid)], ["Should-cost", n2(x.should)], ["Push, firm", n0(x.bought_push)], ["Average gap %", x.gap === null ? "" : pc(x.gap)]],
    lines: [x.gap === null ? null : RP.kit.bandBar(x, supSpan()),
      x.bought_above_range ? `Rs ${n0(x.bought_above_range)} above range (Push, firm)` : null,
      x.bought_push_unsure ? `Push, tool unsure ${n0(x.bought_push_unsure)} · Rs ${n0(x.bought_above_range_unsure)} apart` : null,
      `Ask break-up, above range ${n0(x.bought_high)} · Ask break-up ${n0(x.bought_unsure)}`,
      x.returned ? h("span", { class: "tag warn" }, `Returned to supplier: ${n0(x.returned)} ${x.returned === 1 ? "line" : "lines"}`) : null] };
}
const SUP_AGAINST = [["above", "Above its own band"], ["inside", "Inside its own band"], ["below", "Below its own band"]];
const suppliersList = () => supList.L || (supList.L = RP.table({
  id: "suppliers", label: "Suppliers", code: "name", exactWhole: true, exactKey: true, tableClass: "suptab", fillPage: true,          // the list to the screen's foot (GP, 17 Dec 2026)
  key: x => x.key, title: x => x.name,
  open: x => { location.hash = "#supplier/" + encodeURIComponent(x.key); },
  columns: SUP_COLS.map(c => c.id === "name"
    ? { id: "name", header: c.label(), sortLabel: c.sort, width: c.width, pin: true, sort: true, firstDir: "asc", cell: x => h("div", { class: "supname" }, supMillLink(x), supZNote(x)), value: x => x.name }
    : { id: c.id, header: c.label(), sortLabel: c.sort, width: c.width, num: !!c.n, cap: c.id === "band" ? 0 : undefined,          // the band's words never cut (Dec 11 C24)
      sort: true, firstDir: "desc",
      can: ["quoted", "returned", "metres_uncosted"].includes(c.id) ? () => !supEmpty(c.id) : null,
      cell: x => c.show(x, supSpan()), value: c.id === "band" ? supBandWords : x => x[c.id] }),
  source: RP.grid.server("/api/suppliers", { rows: "suppliers" }),
  download: p => "/api/suppliers/download?" + p,
  exportShown: { url: "/api/lists/rightcost/download", method: "POST" },          // the ticked rows (RP.table POSTs them; "method" names it for check_server's reading of the calls)
  search: { placeholder: "Search a supplier", label: "Search the suppliers", like: "Search: the supplier's name contains the words",
    exact: "Exact search: the supplier's whole name", exactWord: "Exact name" },
  sort: { field: "bought", dir: "desc" },
  filters: [{ id: "against", label: "Against its band", values: () => SUP_AGAINST.map(([v, w]) => [v, w, null]) }],
  views: [{ name: "Default", filters: {} }, ...SUP_AGAINST.map(([v, w]) => ({ name: w, filters: { against: [v] } }))],
  card: supCard,
  empty: () => "No fabric bought (with a price paid) or quoted yet",
  onLoad: L => {
    clearTimeout(enterSuppliers.t);
    if (L.data && L.data.updating) enterSuppliers.t = setTimeout(() => { if (state.page && state.page.id === "suppliers") L.refresh(); }, 8000);          // in place: the rows and the scroll stay
    if (state.page && state.page.id === "suppliers") render();
  },
}));
async function enterSuppliers() {
  await RPA.ready; if (!can("page:rightcost")) return;
  suppliersList().reload();
}
function renderSuppliers(main) {
  $("#selbar").hidden = true;
  const crumbs = window.RP_PUR.crumbs("Suppliers");          // FE-Kit's one breadcrumb: Purchases › Supplier › Suppliers (Dec 11 J4)
  const L = suppliersList(), d = L.data || {};
  // the one line under the title; the page's lead and the table's footnote behind its ⓘ (look v2, 10 Dec 2026)
  const head = [crumbs, window.RP_PUR.head("Purchases", "Every mill bought from in the last 12 months; open a mill for its page.",
    "Every mill bought from in the last 12 months (bulk orders, per metre, in rupees), each purchase costed on the yarn rates of its order month; open a mill for its page: the money paid above the range, what the tool is sure of and unsure of, and the questions for the next meeting.",
    "Push, firm: the purchases above the range against should-cost whose verdict the tool is sure of; their rupees above the range are the figure to negotiate on, as on each supplier's page. Push rows the tool is unsure of are counted apart, never added in. Not costed: a fabric whose construction the Fab library lacks, or that the tool does not cost yet (not 100% cotton). Returned to supplier: the order lines sent back, the constructions the mill could not make to standard (a quality flag; never in prices).",
    L.data ? freightNote(d.freight) : null)];          // the freight words behind the ⓘ: no line of text above the toolbar (GP, 17 Dec 2026)
  const zOnly = d.zloi_only || [];
  fill(main, h("div", { class: "rp-purch suppage" }, head,
    d.updating ? h("p", { class: "note", role: "status" }, "The purchases are being costed again after a change (a minute or two); the figures shown are the last worked out.") : null,
    window.RP_PUR.ticks(L),
    zOnly.length ? h("p", { class: "muted", style: "margin-top:10px" }, "Bought only on letters of intent, so not in the table: ", zOnly.map((x, i) => [i ? ", " : "", h("button", { type: "button", class: "code", onclick: () => { location.hash = "#supplier/" + encodeURIComponent(x.key); } }, x.name), ` (${n0(x.codes)} ${x.codes === 1 ? "fabric" : "fabrics"})`])) : null));
}
window.RP_PAGES = Object.assign(window.RP_PAGES || {}, {
  suppliers: { enter: () => enterSuppliers(), render: renderSuppliers, title: () => "Suppliers · Purchases", rail: "purchases" },
});
