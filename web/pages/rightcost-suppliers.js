/* Purchases > Supplier: the supplier list (one line a mill) and a supplier's page (one mill, for the meeting with it).
   Split from web/rightcost.js on 1 Dec 2026; moved from Right cost's Suppliers tab to Purchases the same day (part F1, GP:
   the purchases are the brain). The list's figures are the server's (/api/suppliers, rules/supplier.py), over every
   purchase of the last 12 months as the brain costed it (rules/brain.py): the same figures as each supplier's page. */
"use strict";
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
// the list's columns: id (also its sort, and the server's download column), header, and how a supplier's figure is shown
// (the fields of /api/suppliers); width in pixels, so each header reads whole on two lines and nothing is cut short at 1280 px
const SUP_COLS = [
  { id: "name", label: () => "Supplier (opens its page)", sort: "Supplier", width: 240 },
  { id: "bought", label: () => "Fabrics bought", n: true, width: 96, show: x => n0(x.bought) },
  // paid, should-cost and the gap on the same costed metres; what is not costed in a column of its own (recheck, 2 Dec 2026)
  { id: "metres", label: () => "Metres costed", n: true, width: 104, show: x => x.metres ? n0(x.metres) : h("span", { class: "muted" }, "none") },
  { id: "paid", label: () => "Paid Rs/m, on those metres", sort: "Paid Rs/m", n: true, width: 132, show: x => x.paid === null ? "" : n2(x.paid) },
  { id: "should", label: () => "Should-cost Rs/m, same metres", sort: "Should-cost Rs/m", n: true, width: 160, show: x => x.should === null ? h("span", { class: "muted" }, "not costed") : n2(x.should) },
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
  id: "suppliers", label: "Suppliers", code: "name", exactWhole: true, exactKey: true, tableClass: "suptab",
  key: x => x.key, title: x => x.name,
  open: x => { location.hash = "#supplier/" + encodeURIComponent(x.key); },
  columns: SUP_COLS.map(c => c.id === "name"
    ? { id: "name", header: c.label(), sortLabel: c.sort, width: c.width, pin: true, sort: true, firstDir: "asc", cell: x => h("div", { class: "supname" }, supMillLink(x), supZNote(x)), value: x => x.name }
    : { id: c.id, header: c.label(), sortLabel: c.sort, width: c.width, num: !!c.n, sort: true, firstDir: "desc",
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
  const crumbs = h("div", { class: "crumb noprint" }, h("a", { href: "#dashboard", "aria-label": "Home", html: svg("home", 'width="12" height="12"') }), " › Purchases › ", h("span", {}, "Supplier list"));
  const head = [crumbs, purchTabs(), h("h1", { class: "ptitle" }, "Suppliers")];
  const L = suppliersList(), d = L.data || {};
  const zOnly = d.zloi_only || [];
  fill(main, h("div", { class: "rp-purch suppage" }, head,
    h("p", { class: "lead" }, "Every mill bought from in the last 12 months (bulk orders, per metre, in rupees), each purchase costed on the yarn rates of its order month; open a mill for its page: the money paid above the range, what the tool is sure of and unsure of, and the questions for the next meeting."),
    d.updating ? h("p", { class: "note", role: "status" }, "The purchases are being costed again after a change (a minute or two); the figures shown are the last worked out.") : null,
    L.data ? freightNote(d.freight) : null,
    L.node(),
    L.rows.length ? h("p", { class: "muted", style: "margin-top:10px;font-size:12px" }, "Push, firm: the purchases above the range against should-cost whose verdict the tool is sure of; their rupees above the range are the figure to negotiate on, as on each supplier's page. Push rows the tool is unsure of are counted apart, never added in. Not costed: a fabric whose construction the Fab library lacks, or that the tool does not cost yet (not 100% cotton). Returned to supplier: the order lines sent back, the constructions the mill could not make to standard (a quality flag; never in prices).") : null,
    zOnly.length ? h("p", { class: "muted", style: "margin-top:10px;font-size:12px" }, "Bought only on letters of intent, so not in the table: ", zOnly.map((x, i) => [i ? ", " : "", h("button", { type: "button", class: "code", onclick: () => { location.hash = "#supplier/" + encodeURIComponent(x.key); } }, x.name), ` (${n0(x.codes)} ${x.codes === 1 ? "fabric" : "fabrics"})`])) : null));
}
window.RP_PAGES = Object.assign(window.RP_PAGES || {}, {
  suppliers: { enter: () => enterSuppliers(), render: renderSuppliers, title: () => "Suppliers", rail: "purchases" },
});

// the basis of every comparison of a price paid (GP, 1 Dec 2026): prices paid include freight and exclude GST; with freight
// not set, the difference includes freight, said plainly with the way to set it
function freightNote(f) {
  if (!f) return null;
  return h("p", { class: (f.set ? "muted" : "note warn") + " basis" }, f.words + " ", !f.set && can("page:prices") ? h("a", { href: "#freight" }, "Freight rates") : null);
}
// lines returned to the supplier (series 930: the construction could not be made to standard): learning, never prices (GP,
// 1 Dec 2026). Shown on a supplier's page and a Fab group's page (web/purchases.js calls it too)
function returnedSection(x, whose) {
  return h("section", { class: "sec returned" }, h("h2", {}, "Returned to supplier"),
    h("p", { class: "note warn" }, x.text + (whose ? ` (${whose})` : "") + "."),
    h("div", { class: "gridscroll sup" }, h("table", { class: "grid", style: { width: "100%" } },
      h("thead", {}, h("tr", {}, ["Construction", "Codes", "Mill", "Lines", "Last"].map((t, i) => h("th", { class: i === 3 ? "n" : "" }, t)))),
      h("tbody", {}, x.constructions.map(c => h("tr", {},
        h("td", { class: "w" }, c.group ? h("a", { href: "#group/" + encodeURIComponent(c.group) }, c.group) : "Not in a Fab group", c.name ? h("div", { class: "muted" }, c.name) : null),
        h("td", { class: "w" }, c.codes.join(", ")), h("td", { class: "w" }, c.mills.map(millName).join(", ")), h("td", { class: "n" }, n0(c.lines)), h("td", {}, c.last ? dayOf(String(c.last).slice(0, 10)) : "")))))));
}

// ------------------------------------------------------------------ supplier page: one mill, for the meeting with it
async function loadSupplier() {
  await RPA.ready; if (!can("page:rightcost")) return;            // who may see it is known first (web/access.js)
  const sp = state.supplier; if (!sp) return;
  try {
    const res = await fetch("/api/supplier?mill=" + encodeURIComponent(sp.key));
    if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
    const d = await res.json(); if (state.supplier !== sp) return;
    sp.data = d; sp.error = null; document.title = d.name + " - RightPrice";
  } catch (e) { if (state.supplier !== sp) return; sp.error = e.message; }
  render();
}
const bandPill = band => h("span", { class: "pill" }, h("i", { style: { background: BAND_COLOR[band] || "#B9BEC7" } }), h("span", { class: "pt" }, band));
const BAND_WORDS = [["Push", "above the range against should-cost (Push)"], ["Ask break-up, above range", "above the range, but the tool is unsure"], ["Ask break-up", "tool unsure (ask for the break-up)"], ["Check quote", "price far below should-cost (check it)"], ["Fair", "in the range against should-cost"], ["Below", "below the range against should-cost"], ["Not costed", "not costed"], ["Not reliable (data conflict)", "not reliable (the data conflicts: no should-cost)"], ["No price", "no price"], ["Working it out", "being worked out"]];
function renderSupplier(main) {
  const sp = state.supplier, d = sp.data;
  $("#selbar").hidden = true;
  const crumbs = h("div", { class: "crumb noprint" }, h("a", { href: "#dashboard", html: svg("home", 'width="12" height="12"') }), " › ", "Purchases", " › ", h("button", { type: "button", onclick: () => { location.hash = "#suppliers"; } }, "Supplier list"), " › ", h("span", {}, d ? d.name : sp.key));
  if (sp.error) return fill(main, crumbs, purchTabs(), h("div", { class: "empty" }, sp.error));
  if (!d) return fill(main, crumbs, purchTabs(), h("div", { class: "empty" }, "Loading…"));
  const B = d.bought, Q = d.quoted, T = d.tracker, qs = d.questions;
  const openRow = r => { const row = state.rows.find(x => x.source === r.source && (r.id ? x.id === r.id : x.code === r.code)) || (r.source === "Purchase orders" ? Object.assign({}, r) : null); if (row) { openDetail(row); state.detail.tab = "negotiation"; tabMemo(keyOf(row), "negotiation"); } };
  const code = r => h("button", { type: "button", class: "code", onclick: () => openRow(r) }, r.code);
  const tile = (label, big, sub, cls) => h("div", { class: "stile" + (cls ? " " + cls : "") }, h("div", { class: "sl" }, label), h("div", { class: "sb" }, big), sub ? h("div", { class: "ss" }, sub) : null);
  const counts = side => BAND_WORDS.filter(([b]) => side.counts[b]).map(([b, w]) => `${n0(side.counts[b])} ${w}`).join("; ");
  const firmPush = side => (side.counts.Push || 0) - (side.push_unsure || 0);
  const money = (side, bought) => [
    firmPush(side) ? h("li", {}, h("b", {}, `${lakh(side.above_range)} above the top of the range against should-cost`), ` on ${n0(firmPush(side))} Push ${firmPush(side) === 1 ? "fabric" : "fabrics"} the tool is sure of (${lakh(side.push_excess)} above should-cost on them). `,
        bought ? "These are paid: the figure is the case for a better price on the next order of the same cloth. " + (side.rates ? side.rates.text : "It is on today's rates, not the rates of the order date.") : "This is the figure the mill has to explain" + (side.moved ? "; where the mill has moved since its sheet, it is on the price it is at now." : "."))
      : h("li", {}, side.unsure_high || side.push_unsure ? "None the tool is sure of is above its range against should-cost." : "No fabric is above its range against should-cost."),
    side.push_unsure ? h("li", {}, h("b", {}, `${n0(side.push_unsure)} more Push ${side.push_unsure === 1 ? "fabric" : "fabrics"} the tool is unsure of`), `: ${lakh(side.above_range_unsure)} above the top of the range against should-cost (${lakh(side.push_unsure_excess)} above should-cost), shown apart and not in the figure above. Its Fab group always paid far more than the should-cost, or a placeholder rate could change the advice (point at the badge in the table for why): ask for the break-up before pushing.`) : null,
    side.unsure_high ? h("li", {}, h("b", {}, `${n0(side.unsure_high)} ${side.counts.Push ? "more " : ""}${side.unsure_high === 1 ? "looks" : "look"} high`), ` (${lakh(side.unsure_high_excess)} above should-cost), but the tool is unsure of ${side.unsure_high === 1 ? "it" : "them"} (placeholder rates, or a fabric type it fits poorly): get the break-up before pushing. Not counted in the figure above.`) : null,
    side.unsure_other ? h("li", {}, `${n0(side.unsure_other)} more the tool is unsure of, in or below the range: no rupee figure is given for them.`) : null,
    side.agreed ? h("li", {}, `${n0(side.agreed)} already agreed in the tracker: closed, and not in the figures above` + (side.agreed_above_range ? ` (those the tool is sure of were agreed ${lakh(side.agreed_above_range)} above the top of the range against should-cost in all` : " (none above the top of its range against should-cost") + (side.agreed_unsure ? `; ${n0(side.agreed_unsure)} of the agreed ${side.agreed_unsure === 1 ? "is a fabric" : "are fabrics"} the tool is unsure of, with no figure).` : ").")) : null,
    side.below_saving > 0 ? h("li", {}, `Below the range against should-cost: ${lakh(side.below_saving)} under should-cost. A saving only if the specification held; never netted off the figure above.`) : null,
    side.counts["Check quote"] ? h("li", {}, `${n0(side.counts["Check quote"])} priced more than 30% below should-cost: check the price and the specification; counted nowhere.`) : null,
    side.no_metres ? h("li", {}, `${n0(side.no_metres)} with no metres: no rupee figure for them.`) : null];
  const swipe = () => h("p", { class: "muted swipe noprint" }, "Swipe the table sideways for the verdict and the money.");
  // a fabric's construction leads (the PO's remark, "REQD-DL", is its hover title: the cold review of 2 Dec 2026)
  const constr = r => [r.route, r.weave, r.warp && r.weft ? `${String(r.warp).replace(/^Cotton /, "")} x ${String(r.weft).replace(/^Cotton /, "")}` : null, r.epi && r.ppi ? `${r.epi} x ${r.ppi}` : null, r.width ? `${r.width} in` : null].filter(Boolean).join(" · ");
  const table = (rows, paidWord, withNego) => h("div", { class: "gridscroll sup" }, h("table", { class: "grid", style: { width: "100%" } }, h("thead", {}, h("tr", {}, ["Fabric", "Construction", "Should-cost Rs/m", paidWord + " Rs/m", "Against", "Metres", "Verdict", "Above range, Rs", withNego ? "Negotiation" : null].filter(Boolean).map((t, i) => h("th", { class: [2, 3, 4, 5, 7].includes(i) ? "n" : i === 1 ? "desc" : "" }, t)))),
    h("tbody", {}, rows.map(r => h("tr", {}, h("td", {}, code(r)), h("td", { class: "w desc", title: r.description ? "Order remark: " + r.description : null }, constr(r) || h("span", { class: "muted" }, "construction not known")), h("td", { class: "n" }, r.band === "Not reliable (data conflict)" ? h("span", { class: "muted" }, "Not reliable (data conflict)") : n2(r.should)), h("td", { class: "n" }, n2(r.price), r.tracked && r.sheet_price && Math.abs(r.sheet_price - r.price) >= 0.005 ? h("div", { class: "muted" }, `${r.tracked === "Agreed" ? "agreed" : "now"}; sheet ${n2(r.sheet_price)}`) : null), h("td", { class: "n" }, pc(r.gap_pct)), h("td", { class: "n" }, n0(r.metres)),
      h("td", { class: "w" }, r.duplicate_of ? "Repeats " + r.duplicate_of : [r.tracked === "Agreed" ? h("b", {}, "Agreed \u00B7 ") : null, bandPill(r.band), r.trust ? h("div", {}, trustBadge(r, true)) : null]), h("td", { class: "n" }, r.above_range ? n0(r.above_range) : r.above_range_unsure ? h("span", { class: "muted", title: "The tool is unsure of this verdict: not in the totals" }, `(${n0(r.above_range_unsure)}, unsure)`) : ""),
      withNego ? h("td", { class: "w" }, (() => { const row = state.rows.find(x => x.source === r.source && x.id === r.id); return row ? val(row, "nego") : ""; })()) : null)))));
  const qlist = (items, empty) => items.length ? h("ol", { class: "qs" }, items.map(q => h("li", {}, q.text || q))) : h("p", { class: "muted" }, empty);
  const shown = sp.all ? B.rows : B.rows.slice(0, 25);
  const trackWords = t => (t.warnings.length ? "Check a step · " : "") + (t.status === "Agreed" ? `Agreed Rs ${n2(t.agreed)}` + (t.first === null ? " (no mill quote recorded)" : t.won_per_m === 0 ? " (the first quote)" : ` (${n2(Math.abs(t.won_per_m))} ${t.won_per_m > 0 ? "below" : "above"} the first quote of ${n2(t.first)})`)
    : (t.reopened !== null ? "Open again: " : "Open: ") + (t.latest !== null ? `mill at Rs ${n2(t.latest)}` : "no mill quote yet") + (t.counter !== null ? `, our counter Rs ${n2(t.counter)}` : ""));
  fill(main, crumbs, purchTabs(), freightNote(d.freight),
    h("div", { class: "dhead" }, h("div", {}, h("div", { class: "small" }, "Supplier" + (d.names.length > 1 ? " \u00B7 also written " + d.names.slice(1).join(", ") : "")), h("h1", { title: d.name }, millName(d.name)), d.line && d.line.gap !== null ? h("div", { class: "millline" }, `Paid Rs ${n2(d.line.paid)}/m against should-cost Rs ${n2(d.line.should)}/m: ${pc(d.line.gap)}, over ${n0(d.line.metres)} costed metres`, d.line.gap_unsure ? [" ", h("span", { class: "tag warn" }, "tool unsure")] : null) : null, h("div", { class: "muted" }, `As of ${d.today}: quotes on that day's rates, purchases on the rates said at the foot of the page.`)),
      h("div", { class: "dicons noprint" }, can("do:draft") ? h("button", { type: "button", class: "btn line", onclick: () => draftDialog({ type: "supplier", mill: d.key }, d.name, d.key) }, "Draft a message to the mill") : null, ib("pdf", "Print this page", () => print()),
        typeof negoSupplierLink === "function" ? negoSupplierLink(d.key) : null,     // part F2.5: the mill's meeting sheet
        ib("pin", "Show this mill's fabrics in the list", () => { state.filters.mill = [d.key]; state.cls = "*"; store.set("cls", "*"); state.tab = "items"; location.hash = "#rightcost"; }))),
    !d.ready ? h("p", { class: "muted" }, "The verdicts on the purchase orders are still being worked out; this page fills in when they are ready (about 20 seconds).") : null,
    h("div", { class: "stiles" },
      tile("Bought (purchase orders)", `${n0(B.fabrics)} ${B.fabrics === 1 ? "fabric" : "fabrics"}`, B.fabrics ? `${n0(B.metres_all ?? B.metres)} m · ${lakh(B.value_all ?? B.value)} paid` : "none on record"),
      tile("Paid above the range against should-cost", !B.above_range && (B.unsure_high || B.push_unsure) ? "Not sure yet" : lakh(B.above_range), [(firmPush(B) ? `on ${n0(firmPush(B))} Push ${firmPush(B) === 1 ? "fabric" : "fabrics"} the tool is sure of, on ${B.rates && B.rates.dated ? "the order months' yarn rates where dated" : "today's rates"}` : B.unsure_high || B.push_unsure ? "none the tool is sure of" : "no fabric above its range"), B.push_unsure ? [" \u00B7 apart: ", lakh(B.above_range_unsure), ` on ${n0(B.push_unsure)} Push the tool is unsure of`] : null, (B.unsure_high ? ` \u00B7 ${n0(B.unsure_high)} more "Ask break-up, above range" (high, the verdict itself unsure)` : "")], B.above_range ? "red" : B.unsure_high || B.push_unsure ? "amber" : ""),
      tile("Quoted now (fabric list)", `${n0(Q.fabrics)} ${Q.fabrics === 1 ? "fabric" : "fabrics"}`, Q.fabrics ? `Rs ${n0(Q.above_range)} above the range against should-cost, still to settle` + (Q.unsure_high ? ` \u00B7 ${n0(Q.unsure_high)} more "Ask break-up, above range" (high, the verdict itself unsure)` : "") + (Q.agreed ? ` \u00B7 ${Q.agreed} agreed` : "") + (Q.duplicates ? ` \u00B7 ${Q.duplicates} repeated ${Q.duplicates === 1 ? "row" : "rows"} left out` : "") : "no quote in the fabric list"),
      tile("Its sheets' sums", d.sums.length ? `${d.sums.length} off` : Q.sheets ? "none off" : "not checked", d.sums.length ? "see below" : Q.sheets ? "the mill's arithmetic agrees" : "no price sheet from this mill has been uploaded"),
      tile("Negotiation tracker", T.fabrics ? `${T.agreed} agreed, ${T.open} open` : "nothing tracked", T.agreed ? (T.won < 0 ? `Rs ${n0(Math.abs(T.won))} lost against first quotes` : `Rs ${n0(T.won)} won against first quotes` + (T.lost ? `, after Rs ${n0(T.lost)} lost` : "")) : "", T.won < 0 ? "red" : "")),
    h("section", { class: "sec" }, h("h2", {}, "Questions for the next meeting"),
      h("h3", { class: Q.fabrics ? null : "noprint" }, "On the quotes in hand"), qs.quoted.length ? qlist(qs.quoted, "") : h("p", { class: "muted" + (Q.fabrics ? "" : " noprint") }, Q.fabrics ? "Nothing to ask on the quotes in hand." : "No quote from this mill is in the fabric list. Upload its price sheet (Right cost > Upload quotes) to get questions on it."),
      h("h3", {}, "From past purchases (already paid: use them for the next order of the same cloth)"), qlist(qs.bought, !B.fabrics ? "No purchase on record." : B.unsure_high ? "No purchase the tool is sure of was above its range against should-cost; those that look high are asked about under Also." : "No purchase from this mill was above its range against should-cost."),
      qs.general.length ? [h("h3", {}, "Also"), qlist(qs.general, "")] : null,
      d.hint ? h("p", { class: "muted noprint" }, d.hint) : null),
    Q.rows.length ? h("section", { class: "sec" }, h("h2", {}, "Quoted now"), h("p", { class: "muted" }, counts(Q) + "."), h("ul", { class: "mon" }, money(Q, false)), swipe(), table(Q.rows, "Quote", true),
      Q.not_costed.length ? h("p", { class: "muted" }, "Not costed: " + Q.not_costed.map(n => `${n.code} (${n.why})`).join("; ") + ".") : null) : null,
    d.sums.length ? h("section", { class: "sec" }, h("h2", {}, "The mill's own sums that are off"), h("ul", { class: "mon" }, d.sums.map(x => h("li", {}, h("b", {}, x.code), ": " + x.sums.join("; ") + (x.own_gap !== null && x.own_gap !== undefined && Math.abs(x.own_gap) >= 0.01 ? `. Its own build-up comes to Rs ${n2(x.own_price)}, Rs ${n2(Math.abs(x.own_gap))} ${x.own_gap > 0 ? "less than" : "more than"} the price it asks` + (x.own_at_stake ? ` (Rs ${n0(Math.abs(x.own_at_stake))} on the order)` : "") : "") + ".")))) : null,
    T.items.length ? h("section", { class: "sec" }, h("h2", {}, "Negotiations with this mill"), h("div", { class: "gridscroll sup" }, h("table", { class: "grid", style: { width: "100%" } }, h("thead", {}, h("tr", {}, ["Fabric", "Where it stands", "Last step", "Won, Rs"].map((t, i) => h("th", { class: i === 3 ? "n" : "" }, t)))),
      h("tbody", {}, T.items.map(t => h("tr", {}, h("td", {}, (() => { const row = state.rows.find(x => keyOf(x) === t.key); return row ? h("button", { type: "button", class: "code", onclick: () => { openDetail(row); state.detail.tab = "negotiation"; tabMemo(t.key, "negotiation"); } }, t.code) : t.code; })()), h("td", { class: "w" }, trackWords(t)), h("td", {}, t.last_date ? dayOf(t.last_date) : ""),
        h("td", { class: "n" + (t.won < 0 ? " loss" : "") }, t.status !== "Agreed" ? "open" : !t.counted ? "not counted" : t.won < 0 ? `${n0(Math.abs(t.won))} lost` : n0(t.won)))))))) : null,
    B.rows.length ? h("section", { class: "sec" }, h("h2", {}, "Bought"),
      // one headline (the recheck of 2 Dec 2026): the firm Push money and its fabrics; the unsure below it, folded
      firmPush(B) ? h("p", { class: "headline" }, h("b", {}, `Push: ${lakh(B.above_range)} on ${n0(firmPush(B))} ${firmPush(B) === 1 ? "fabric" : "fabrics"}`), " ",
        h("button", { type: "button", class: "btn small", onclick: () => { sp.only = sp.only === "push" ? null : "push"; sp.all = true; render(); } }, sp.only === "push" ? "Show every fabric" : `See the ${n0(firmPush(B))}`)) : null,
      h("ul", { class: "mon" }, money(B, true)[0]),
      h("details", { class: "fold" }, h("summary", {}, "What the tool is unsure of, and the rest (not in the figure above)"), h("p", { class: "muted" }, counts(B) + "."), h("ul", { class: "mon" }, money(B, true).slice(1))),
      swipe(), table(sp.only === "push" ? B.rows.filter(r => r.band === "Push" && !(r.trust && r.trust.level !== "firm")) : shown, "Paid", false),
      B.rows.length > shown.length ? h("p", { class: "noprint" }, h("button", { type: "button", class: "btn line", onclick: () => { sp.all = true; render(); } }, `Show all ${n0(B.rows.length)} (the ${shown.length} with the most money above the range are shown)`)) : null,
      B.rows.length > shown.length ? h("p", { class: "muted printonly" }, `The ${shown.length} purchases with the most money above the range are printed, of ${n0(B.rows.length)}.`) : null) : null,
    d.returned && d.returned.lines ? returnedSection(d.returned, "this mill") : null,          // returned to supplier: a quality flag (GP, 1 Dec 2026)
    typeof RP_PURCH !== "undefined" && (d.outliers || []).length ? h("section", { class: "sec" }, RP_PURCH.outliers(d.outliers, "this mill", true)) : null,      // stage 2
    typeof RP_PURCH !== "undefined" && (d.to_check || []).length ? h("section", { class: "sec" }, RP_PURCH.toCheck(d.to_check, "this mill", true, () => loadSupplier())) : null,
    d.history_only ? h("p", { class: "note" }, "Nothing bought from this mill in rupees per metre, and nothing quoted: its lines in the purchase history are " + ((d.imports || []).length ? "imports (below) or " : "") + "orders that count in no rupee figure (see Purchase lines, under your initials, filtered by this mill).") : null,
    typeof RP_PURCH !== "undefined" && (d.imports || []).length ? h("section", { class: "sec rp-purch" }, RP_PURCH.imports(d.imports, "this mill")) : null,      // imports, apart (GP, 28 Nov 2026)
    h("p", { class: "muted", style: "margin-top:18px" }, "Quotes: should-cost and verdicts on today's rates. " + (B.rates && B.rates.text ? B.rates.text + " " : "") + "“Above the range against should-cost” is the price less the top of the range for that fabric type, times the metres; it is counted only where the tool is sure of the fabric."));
}
