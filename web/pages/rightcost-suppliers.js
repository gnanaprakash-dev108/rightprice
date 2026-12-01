/* Right cost: the Suppliers tab and a supplier's page (one mill, for the meeting with it). Split from
   web/rightcost.js on 1 Dec 2026, moved as it was. */
"use strict";
// SUPPLIER COUNTS: what the Suppliers tab counts for each mill, as /api/suppliers counts it (rules/supplier.py): a
// purchase-order code only with a price paid (one bought only on ZLOI orders is never counted: GP, 27 Nov 2026); a
// fabric-list row unless it repeats another. Beside them, each mill's codes it sold on ZLOI orders and is not counted
// for, named by the ZLOI lines' own mill (not the row's supplier). check_server.py runs this function on the server's
// rows and compares it with /api/suppliers.
function supplierCounts(rows) {
  const by = {}, at = k => by[k] = by[k] || { counted: [], zloi: [], names: {}, ids: new Set() };
  for (const r of rows) {
    if (r.source === "Purchase orders" ? r.price !== null && r.price !== undefined : !r.duplicate_of) { const x = at(r.mill || "(none)"); x.counted.push(r); x.ids.add(r); }
  }
  for (const r of rows) {
    if (r.source !== "Purchase orders") continue;
    const seen = new Set();
    for (const o of r.outliers || []) {
      const k = o.mill_key || "(none)", x = at(k);
      x.names[o.mill] = (x.names[o.mill] || 0) + 1;
      if (!seen.has(k) && !x.ids.has(r)) x.zloi.push(r);
      seen.add(k);
    }
  }
  return by;
}
// END SUPPLIER COUNTS
// the Suppliers tab's columns: id (also its sort), header, and how a supplier's figure is shown
const paidWord = () => ({ "Purchase orders": "Paid", "Fabric list": "Quoted" })[state.cls] || "Paid or quoted";
const SUP_COLS = [
  { id: "s", label: () => "Supplier (opens its page)", sort: "Supplier" },
  { id: "n", label: () => "Fabrics", n: true, show: x => n0(x.n) },
  { id: "met", label: () => "Metres", n: true, show: x => n0(x.met) },
  { id: "paid", label: () => paidWord() + " Rs/m, average over metres", sort: paidWord() + " Rs/m", n: true, show: x => n2(x.paid) },
  { id: "should", label: () => "Should-cost Rs/m, same metres", sort: "Should-cost Rs/m", n: true, show: x => n2(x.should) },
  { id: "gap", label: () => "Average gap %", n: true, show: x => x.gap === null ? "" : pc(x.gap) },
  { id: "above_rs", label: () => "Rs " + paidWord().toLowerCase() + " above range (Push, firm)", n: true, show: x => n0(x.above_rs) },
  { id: "above", label: () => "Push, firm", sort: "Push, firm (fabrics)", n: true, show: x => n0(x.above) },
  { id: "above_rs_unsure", label: () => "Push, tool unsure: fabrics, Rs above range (apart)", sort: "Push, tool unsure (Rs above range)", n: true, show: x => unsureOut() ? h("span", { class: "muted" }, "filtered out") : x.push_unsure ? h("span", { class: "nw" }, `${n0(x.push_unsure)} \u00B7 Rs ${n0(x.above_rs_unsure)}`) : "0" },
  { id: "high", label: () => "Ask break-up, above range", n: true, show: x => n0(x.high) },
  { id: "unsure", label: () => "Ask break-up", n: true, show: x => n0(x.unsure) },
  { id: null, label: () => "In the list" },
];
// rupees above the top of the range against should-cost on a Push row, as rules/supplier.py _above_range works it out
// (price less the top, both to the paisa, times the metres); a repeated fabric-list row counts nothing. Only on a row
// whose verdict is firm; with unsure, only on a Push row the tool is unsure of (kept apart, as the supplier page does)
// to the paisa exactly as Python's round(v, 2) does it on the server (the number's exact decimal value, a tie to even),
// so the Suppliers tab, the supplier page and the Dashboard give the same rupee (174.35 x 1.1 is 191.78, not 191.79)
function paisa(v) {
  if (!isFinite(v)) return v;
  const neg = v < 0, [ip, fp = ""] = Math.abs(v).toFixed(100).split("."), d3 = +fp[2], rest = /[1-9]/.test(fp.slice(3));
  let n = BigInt(ip + fp.slice(0, 2));
  if (d3 > 5 || (d3 === 5 && (rest || n % 2n === 1n))) n += 1n;
  const out = Number(n) / 100;
  return neg ? -out : out;
}
const isFirm = r => !!r.trust && r.trust.level === "firm";
function aboveRange(r, unsure = false) {
  if (r.band !== "Push" || r.duplicate_of || !r.range || !r.metres || r.should === null || r.should === undefined || r.price === null || r.price === undefined) return 0;
  if (isFirm(r) === unsure) return 0;
  return Math.max(0, paisa(paisa(r.price) - paisa(paisa(r.should) * (1 + r.range[1] / 100)))) * r.metres;
}
// the list's "Tool sure?" filter leaves out the rows the tool is unsure of: the Suppliers tab says so, not "0" (cold review of 9c19945)
const unsureOut = () => { const t = state.filters.trust; return !!t && t.length > 0 && !t.includes("Tool unsure"); };
// a rupee figure said as phone.js says a tile's big figure (Rs 28.5 lakh on a phone, the full figure a tap away), so a
// tile's line beside its big figure reads the same way (cold review of 9c19945)
const rsShort = v => { const full = `Rs ${n0(v)}`, s = phone() && window.RPPhone ? RPPhone.short(full) : null;
  return s ? h("span", { class: "figshort", "data-full": full, "data-abbr": s, title: full + " (tap for the full figure)" }, s) : full; };
function suppliersTab(rows) {
  if (!rows.length) return h("div", { class: "empty" }, "No records to view");
  const by = supplierCounts(rows);
  const nameOf = rs => { const n = {}; rs.forEach(r => { if (r.supplier) n[r.supplier] = (n[r.supplier] || 0) + 1; }); return (Object.entries(n).sort((a, b) => b[1] - a[1] || b[0].length - a[0].length)[0] || ["(no supplier)"])[0]; };
  const list = Object.entries(by).filter(([, x]) => x.counted.length).map(([k, x]) => { const rs = x.counted, m = rs.filter(r => r.metres && r.price && r.should && !r.duplicate_of); const met = m.reduce((a, r) => a + r.metres, 0); const paid = met ? m.reduce((a, r) => a + r.price * r.metres, 0) / met : null, should = met ? m.reduce((a, r) => a + r.should * r.metres, 0) / met : null; return { k, s: nameOf(rs), n: rs.length, zloi: x.zloi.length, met, paid, should, gap: paid ? (paid / should - 1) * 100 : null, above_rs: Math.round(rs.reduce((a, r) => a + aboveRange(r), 0)), above_rs_unsure: Math.round(rs.reduce((a, r) => a + aboveRange(r, true), 0)), above: rs.filter(r => r.band === "Push" && !r.duplicate_of && isFirm(r)).length, push_unsure: rs.filter(r => r.band === "Push" && !r.duplicate_of && !isFirm(r)).length, high: rs.filter(r => r.band === "Ask break-up, above range").length, unsure: rs.filter(r => r.band === "Ask break-up").length }; });
  const { field, dir } = state.supSort, sgn = dir === "asc" ? 1 : -1;
  list.sort((a, b) => { const x = a[field], y = b[field]; if (x === null || x === undefined) return 1; if (y === null || y === undefined) return -1; return (typeof x === "string" ? x.localeCompare(y, "en", { numeric: true }) : x - y) * sgn || b.n - a.n; });
  const zName = x => (Object.entries(x.names).sort((a, b) => b[1] - a[1] || b[0].length - a[0].length)[0] || ["(no supplier)"])[0];
  const zOnly = Object.entries(by).filter(([, x]) => !x.counted.length && x.zloi.length).map(([k, x]) => ({ k, s: zName(x), n: x.zloi.length })).sort((a, b) => b.n - a.n);
  const anyZ = list.some(x => x.zloi) || zOnly.length;
  const millLink = x => x.k === "(none)" ? x.s : h("button", { type: "button", class: "code", onclick: () => { location.hash = "#supplier/" + encodeURIComponent(x.k); } }, x.s);
  const zNote = x => x.zloi ? h("div", { class: "muted znote" }, `+ ${n0(x.zloi)} bought only on letters of intent (ZLOI), not counted`) : null;
  const inList = x => h("button", { type: "button", class: "btn line inlist", "aria-label": `Show ${x.s}'s fabrics in the list`, onclick: () => { state.filters.mill = [x.k]; state.tab = "items"; rerunWithSkeleton(); } }, "Its fabrics");
  const sortBy = id => { if (!id) return; state.supSort = { field: id, dir: state.supSort.field === id ? (state.supSort.dir === "asc" ? "desc" : "asc") : id === "s" ? "asc" : "desc" }; render(); };
  let shown;
  if (!list.length) shown = h("div", { class: "empty" }, "No fabric bought (with a price paid) or quoted among these rows");
  else if (phone()) {
    // a phone: one card per supplier, its money first
    shown = h("div", { class: "supcards" }, list.map(x => h("div", { class: "card supcard" }, h("div", { class: "txt" },
      h("div", { class: "ctop" }, millLink(x), inList(x)), zNote(x),
      h("div", { class: "fig" }, h("span", { class: "nw" }, `${n0(x.n)} ${x.n === 1 ? "fabric" : "fabrics"}`), " · ", h("span", { class: "nw" }, `${n0(x.met)} m`)),
      h("div", { class: "figs" }, fig(paidWord() + " Rs/m", n2(x.paid)), fig("Should-cost", n2(x.should)), fig("Average gap %", x.gap === null ? "" : pc(x.gap))),
      h("div", { class: "fig" }, h("span", { class: "nw" }, h("b", {}, `Push, firm ${n0(x.above)}`)), x.above_rs ? [" · ", h("span", { class: "nw" }, `Rs ${n0(x.above_rs)} above range`)] : null),
      unsureOut() ? h("div", { class: "fig muted" }, "Push, tool unsure: filtered out") : x.push_unsure ? h("div", { class: "fig" }, h("span", { class: "nw" }, `Push, tool unsure ${n0(x.push_unsure)}`), " · ", h("span", { class: "nw" }, `Rs ${n0(x.above_rs_unsure)} apart`)) : null,
      h("div", { class: "fig" }, h("span", { class: "nw" }, `Ask break-up, above range ${n0(x.high)}`), " · ", h("span", { class: "nw" }, `Ask break-up ${n0(x.unsure)}`))))));
  } else {
    shown = h("div", { class: "gridscroll supscroll" }, h("table", { class: "grid suptab" }, h("thead", {}, h("tr", {}, SUP_COLS.map(c => {
      const on = c.id && state.supSort.field === c.id;
      return h("th", { class: (c.n ? "n" : "") + (c.id === "s" ? " name" : ""), scope: "col", "aria-sort": on ? (state.supSort.dir === "asc" ? "ascending" : "descending") : null, onclick: () => sortBy(c.id) },
        c.label(), on ? h("span", { class: "sorted" }, state.supSort.dir === "asc" ? "▲" : "▼") : null);
    }))),
      h("tbody", {}, list.map(x => h("tr", {}, SUP_COLS.map(c => c.id === "s" ? h("td", { class: "name" }, millLink(x), zNote(x)) : c.id ? h("td", { class: "n" }, c.show(x)) : h("td", {}, inList(x))))))));
  }
  return h("div", { class: "suppage" }, unsureOut() && list.length ? h("p", { class: "muted unsureout", role: "note", style: "margin:0 0 10px;font-size:13px;font-weight:600" }, "The filter \u201CTool sure?: Firm\u201D is on, so the rows the tool is unsure of are left out of these figures (the column \u201CPush, tool unsure\u201D says filtered out). Clear that filter to count them apart.") : null, shown,
    list.length ? h("p", { class: "muted", style: "margin-top:10px;font-size:12px" }, "Push, firm: the Push rows whose verdict the tool is sure of; their rupees above the range are the figure to negotiate on, as on each supplier's page. Push rows the tool is unsure of (point at the badge in the Items tab for why) are counted apart and are in neither firm figure.") : null,
    anyZ ? h("p", { class: "muted", style: "margin-top:10px;font-size:12px" }, "A fabric bought from a mill only on letters of intent (ZLOI) is not counted for that mill: the figure under a mill's name is how many it sold only on letters of intent, named by the mill on those lines; its page lists them apart." +
      (zOnly.length ? " Bought only on letters of intent, so not in the table: " : ""), zOnly.map((x, i) => [i ? ", " : "", millLink(x), ` (${n0(x.n)} ${x.n === 1 ? "fabric" : "fabrics"})`])) : null);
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
const BAND_WORDS = [["Push", "above the range against should-cost (Push)"], ["Ask break-up, above range", "above the range, but the tool is unsure"], ["Ask break-up", "tool unsure (ask for the break-up)"], ["Check quote", "price far below should-cost (check it)"], ["Fair", "in the range against should-cost"], ["Below", "below the range against should-cost"], ["Not costed", "not costed"], ["No price", "no price"], ["Working it out", "being worked out"]];
function renderSupplier(main) {
  const sp = state.supplier, d = sp.data;
  $("#selbar").hidden = true;
  const crumbs = h("div", { class: "crumb noprint" }, h("a", { href: "#dashboard", html: svg("home", 'width="12" height="12"') }), " › ", h("button", { type: "button", onclick: () => { state.tab = "suppliers"; location.hash = "#rightcost"; } }, "Right cost: suppliers"), " › ", h("span", {}, d ? d.name : sp.key));
  if (sp.error) return fill(main, crumbs, h("div", { class: "empty" }, sp.error));
  if (!d) return fill(main, crumbs, h("div", { class: "empty" }, "Loading…"));
  const B = d.bought, Q = d.quoted, T = d.tracker, qs = d.questions;
  const openRow = r => { const row = state.rows.find(x => x.source === r.source && (r.id ? x.id === r.id : x.code === r.code)); if (row) { openDetail(row); state.detail.tab = "negotiation"; tabMemo(keyOf(row), "negotiation"); } };
  const code = r => h("button", { type: "button", class: "code", onclick: () => openRow(r) }, r.code);
  const tile = (label, big, sub, cls) => h("div", { class: "stile" + (cls ? " " + cls : "") }, h("div", { class: "sl" }, label), h("div", { class: "sb" }, big), sub ? h("div", { class: "ss" }, sub) : null);
  const counts = side => BAND_WORDS.filter(([b]) => side.counts[b]).map(([b, w]) => `${n0(side.counts[b])} ${w}`).join("; ");
  const firmPush = side => (side.counts.Push || 0) - (side.push_unsure || 0);
  const money = (side, bought) => [
    firmPush(side) ? h("li", {}, h("b", {}, `Rs ${n0(side.above_range)} above the top of the range against should-cost`), ` on ${n0(firmPush(side))} Push ${firmPush(side) === 1 ? "fabric" : "fabrics"} the tool is sure of (Rs ${n0(side.push_excess)} above should-cost on them). `,
        bought ? "These are paid: the figure is the case for a better price on the next order of the same cloth. " + (side.rates ? side.rates.text : "It is on today's rates, not the rates of the order date.") : "This is the figure the mill has to explain" + (side.moved ? "; where the mill has moved since its sheet, it is on the price it is at now." : "."))
      : h("li", {}, side.unsure_high || side.push_unsure ? "None the tool is sure of is above its range against should-cost." : "No fabric is above its range against should-cost."),
    side.push_unsure ? h("li", {}, h("b", {}, `${n0(side.push_unsure)} more Push ${side.push_unsure === 1 ? "fabric" : "fabrics"} the tool is unsure of`), `: Rs ${n0(side.above_range_unsure)} above the top of the range against should-cost (Rs ${n0(side.push_unsure_excess)} above should-cost), shown apart and not in the figure above. Its Fab group always paid far more than the should-cost, or a placeholder rate could change the advice (point at the badge in the table for why): ask for the break-up before pushing.`) : null,
    side.unsure_high ? h("li", {}, h("b", {}, `${n0(side.unsure_high)} ${side.counts.Push ? "more " : ""}${side.unsure_high === 1 ? "looks" : "look"} high`), ` (Rs ${n0(side.unsure_high_excess)} above should-cost), but the tool is unsure of ${side.unsure_high === 1 ? "it" : "them"} (placeholder rates, or a fabric type it fits poorly): get the break-up before pushing. Not counted in the figure above.`) : null,
    side.unsure_other ? h("li", {}, `${n0(side.unsure_other)} more the tool is unsure of, in or below the range: no rupee figure is given for them.`) : null,
    side.agreed ? h("li", {}, `${n0(side.agreed)} already agreed in the tracker: closed, and not in the figures above` + (side.agreed_above_range ? ` (those the tool is sure of were agreed Rs ${n0(side.agreed_above_range)} above the top of the range against should-cost in all` : " (none above the top of its range against should-cost") + (side.agreed_unsure ? `; ${n0(side.agreed_unsure)} of the agreed ${side.agreed_unsure === 1 ? "is a fabric" : "are fabrics"} the tool is unsure of, with no figure).` : ").")) : null,
    side.below_saving > 0 ? h("li", {}, `Below the range against should-cost: Rs ${n0(side.below_saving)} under should-cost. A saving only if the specification held; never netted off the figure above.`) : null,
    side.counts["Check quote"] ? h("li", {}, `${n0(side.counts["Check quote"])} priced more than 30% below should-cost: check the price and the specification; counted nowhere.`) : null,
    side.no_metres ? h("li", {}, `${n0(side.no_metres)} with no metres: no rupee figure for them.`) : null];
  const swipe = () => h("p", { class: "muted swipe noprint" }, "Swipe the table sideways for the verdict and the money.");
  const table = (rows, paidWord, withNego) => h("div", { class: "gridscroll sup" }, h("table", { class: "grid", style: { width: "100%" } }, h("thead", {}, h("tr", {}, ["Fabric", "Description", "Should-cost", paidWord, "Against", "Metres", "Verdict", "Above range, Rs", withNego ? "Negotiation" : null].filter(Boolean).map((t, i) => h("th", { class: [2, 3, 4, 5, 7].includes(i) ? "n" : i === 1 ? "desc" : "" }, t)))),
    h("tbody", {}, rows.map(r => h("tr", {}, h("td", {}, code(r)), h("td", { class: "w desc" }, r.description || ""), h("td", { class: "n" }, n2(r.should)), h("td", { class: "n" }, n2(r.price), r.tracked && r.sheet_price && Math.abs(r.sheet_price - r.price) >= 0.005 ? h("div", { class: "muted" }, `${r.tracked === "Agreed" ? "agreed" : "now"}; sheet ${n2(r.sheet_price)}`) : null), h("td", { class: "n" }, pc(r.gap_pct)), h("td", { class: "n" }, n0(r.metres)),
      h("td", { class: "w" }, r.duplicate_of ? "Repeats " + r.duplicate_of : [r.tracked === "Agreed" ? h("b", {}, "Agreed \u00B7 ") : null, bandPill(r.band), r.trust ? h("div", {}, trustBadge(r, true)) : null]), h("td", { class: "n" }, r.above_range ? n0(r.above_range) : r.above_range_unsure ? h("span", { class: "muted", title: "The tool is unsure of this verdict: not in the totals" }, `(${n0(r.above_range_unsure)}, unsure)`) : ""),
      withNego ? h("td", { class: "w" }, (() => { const row = state.rows.find(x => x.source === r.source && x.id === r.id); return row ? val(row, "nego") : ""; })()) : null)))));
  const qlist = (items, empty) => items.length ? h("ol", { class: "qs" }, items.map(q => h("li", {}, q.text || q))) : h("p", { class: "muted" }, empty);
  const shown = sp.all ? B.rows : B.rows.slice(0, 25);
  const trackWords = t => (t.warnings.length ? "Check a step · " : "") + (t.status === "Agreed" ? `Agreed Rs ${n2(t.agreed)}` + (t.first === null ? " (no mill quote recorded)" : t.won_per_m === 0 ? " (the first quote)" : ` (${n2(Math.abs(t.won_per_m))} ${t.won_per_m > 0 ? "below" : "above"} the first quote of ${n2(t.first)})`)
    : (t.reopened !== null ? "Open again: " : "Open: ") + (t.latest !== null ? `mill at Rs ${n2(t.latest)}` : "no mill quote yet") + (t.counter !== null ? `, our counter Rs ${n2(t.counter)}` : ""));
  fill(main, crumbs,
    h("div", { class: "dhead" }, h("div", {}, h("div", { class: "small" }, "Supplier" + (d.names.length > 1 ? " \u00B7 also written " + d.names.slice(1).join(", ") : "")), h("h1", {}, d.name), h("div", { class: "muted" }, `As of ${d.today}: quotes on that day's rates, purchases on the rates said at the foot of the page.`)),
      h("div", { class: "dicons noprint" }, can("do:draft") ? h("button", { type: "button", class: "btn line", onclick: () => draftDialog({ type: "supplier", mill: d.key }, d.name, d.key) }, "Draft a message to the mill") : null, ib("pdf", "Print this page", () => print()), ib("pin", "Show this mill's fabrics in the list", () => { state.filters.mill = [d.key]; state.cls = "*"; store.set("cls", "*"); state.tab = "items"; location.hash = "#rightcost"; }))),
    !d.ready ? h("p", { class: "muted" }, "The verdicts on the purchase orders are still being worked out; this page fills in when they are ready (about 20 seconds).") : null,
    h("div", { class: "stiles" },
      tile("Bought (purchase orders)", `${n0(B.fabrics)} ${B.fabrics === 1 ? "fabric" : "fabrics"}`, B.fabrics ? `${n0(B.metres)} m · Rs ${n0(B.value)} paid` : "none on record"),
      tile("Paid above the range against should-cost", !B.above_range && (B.unsure_high || B.push_unsure) ? "Not sure yet" : `Rs ${n0(B.above_range)}`, [(firmPush(B) ? `on ${n0(firmPush(B))} Push ${firmPush(B) === 1 ? "fabric" : "fabrics"} the tool is sure of, on ${B.rates && B.rates.dated ? "the order months' yarn rates where dated" : "today's rates"}` : B.unsure_high || B.push_unsure ? "none the tool is sure of" : "no fabric above its range"), B.push_unsure ? [" \u00B7 apart: ", rsShort(B.above_range_unsure), ` on ${n0(B.push_unsure)} Push the tool is unsure of`] : null, (B.unsure_high ? ` \u00B7 ${n0(B.unsure_high)} more "Ask break-up, above range" (high, the verdict itself unsure)` : "")], B.above_range ? "red" : B.unsure_high || B.push_unsure ? "amber" : ""),
      tile("Quoted now (fabric list)", `${n0(Q.fabrics)} ${Q.fabrics === 1 ? "fabric" : "fabrics"}`, Q.fabrics ? `Rs ${n0(Q.above_range)} above the range against should-cost, still to settle` + (Q.unsure_high ? ` \u00B7 ${n0(Q.unsure_high)} more "Ask break-up, above range" (high, the verdict itself unsure)` : "") + (Q.agreed ? ` \u00B7 ${Q.agreed} agreed` : "") + (Q.duplicates ? ` \u00B7 ${Q.duplicates} repeated ${Q.duplicates === 1 ? "row" : "rows"} left out` : "") : "no quote in the fabric list"),
      tile("Its sheets' sums", d.sums.length ? `${d.sums.length} off` : Q.sheets ? "none off" : "not checked", d.sums.length ? "see below" : Q.sheets ? "the mill's arithmetic agrees" : "no price sheet from this mill has been uploaded"),
      tile("Negotiation tracker", T.fabrics ? `${T.agreed} agreed, ${T.open} open` : "nothing tracked", T.agreed ? (T.won < 0 ? `Rs ${n0(Math.abs(T.won))} lost against first quotes` : `Rs ${n0(T.won)} won against first quotes` + (T.lost ? `, after Rs ${n0(T.lost)} lost` : "")) : "", T.won < 0 ? "red" : "")),
    h("section", { class: "sec" }, h("h2", {}, "Questions for the next meeting"),
      h("h3", { class: Q.fabrics ? null : "noprint" }, "On the quotes in hand"), qs.quoted.length ? qlist(qs.quoted, "") : h("p", { class: "muted" + (Q.fabrics ? "" : " noprint") }, Q.fabrics ? "Nothing to ask on the quotes in hand." : "No quote from this mill is in the fabric list. Upload its price sheet (New cost > Bulk upload) to get questions on it."),
      h("h3", {}, "From past purchases (already paid: use them for the next order of the same cloth)"), qlist(qs.bought, !B.fabrics ? "No purchase on record." : B.unsure_high ? "No purchase the tool is sure of was above its range against should-cost; those that look high are asked about under Also." : "No purchase from this mill was above its range against should-cost."),
      qs.general.length ? [h("h3", {}, "Also"), qlist(qs.general, "")] : null,
      d.hint ? h("p", { class: "muted noprint" }, d.hint) : null),
    Q.rows.length ? h("section", { class: "sec" }, h("h2", {}, "Quoted now"), h("p", { class: "muted" }, counts(Q) + "."), h("ul", { class: "mon" }, money(Q, false)), swipe(), table(Q.rows, "Quote", true),
      Q.not_costed.length ? h("p", { class: "muted" }, "Not costed: " + Q.not_costed.map(n => `${n.code} (${n.why})`).join("; ") + ".") : null) : null,
    d.sums.length ? h("section", { class: "sec" }, h("h2", {}, "The mill's own sums that are off"), h("ul", { class: "mon" }, d.sums.map(x => h("li", {}, h("b", {}, x.code), ": " + x.sums.join("; ") + (x.own_gap !== null && x.own_gap !== undefined && Math.abs(x.own_gap) >= 0.01 ? `. Its own build-up comes to Rs ${n2(x.own_price)}, Rs ${n2(Math.abs(x.own_gap))} ${x.own_gap > 0 ? "less than" : "more than"} the price it asks` + (x.own_at_stake ? ` (Rs ${n0(Math.abs(x.own_at_stake))} on the order)` : "") : "") + ".")))) : null,
    T.items.length ? h("section", { class: "sec" }, h("h2", {}, "Negotiations with this mill"), h("div", { class: "gridscroll sup" }, h("table", { class: "grid", style: { width: "100%" } }, h("thead", {}, h("tr", {}, ["Fabric", "Where it stands", "Last step", "Won, Rs"].map((t, i) => h("th", { class: i === 3 ? "n" : "" }, t)))),
      h("tbody", {}, T.items.map(t => h("tr", {}, h("td", {}, (() => { const row = state.rows.find(x => keyOf(x) === t.key); return row ? h("button", { type: "button", class: "code", onclick: () => { openDetail(row); state.detail.tab = "negotiation"; tabMemo(t.key, "negotiation"); } }, t.code) : t.code; })()), h("td", { class: "w" }, trackWords(t)), h("td", {}, t.last_date ? dayOf(t.last_date) : ""),
        h("td", { class: "n" + (t.won < 0 ? " loss" : "") }, t.status !== "Agreed" ? "open" : !t.counted ? "not counted" : t.won < 0 ? `${n0(Math.abs(t.won))} lost` : n0(t.won)))))))) : null,
    B.rows.length ? h("section", { class: "sec" }, h("h2", {}, "Bought"), h("p", { class: "muted" }, counts(B) + "."), h("ul", { class: "mon" }, money(B, true)), swipe(), table(shown, "Paid", false),
      B.rows.length > shown.length ? h("p", { class: "noprint" }, h("button", { type: "button", class: "btn line", onclick: () => { sp.all = true; render(); } }, `Show all ${n0(B.rows.length)} (the ${shown.length} with the most money above the range are shown)`)) : null,
      B.rows.length > shown.length ? h("p", { class: "muted printonly" }, `The ${shown.length} purchases with the most money above the range are printed, of ${n0(B.rows.length)}.`) : null) : null,
    typeof RP_PURCH !== "undefined" && (d.outliers || []).length ? h("section", { class: "sec" }, RP_PURCH.outliers(d.outliers, "this mill", true)) : null,      // stage 2
    typeof RP_PURCH !== "undefined" && (d.to_check || []).length ? h("section", { class: "sec" }, RP_PURCH.toCheck(d.to_check, "this mill", true, () => loadSupplier())) : null,
    d.history_only ? h("p", { class: "note" }, "Nothing bought from this mill in rupees per metre, and nothing quoted: its lines in the purchase history are " + ((d.imports || []).length ? "imports (below) or " : "") + "orders that count in no rupee figure (see Purchase lines, under your initials, filtered by this mill).") : null,
    typeof RP_PURCH !== "undefined" && (d.imports || []).length ? h("section", { class: "sec rp-purch" }, RP_PURCH.imports(d.imports, "this mill")) : null,      // imports, apart (GP, 28 Nov 2026)
    h("p", { class: "muted", style: "margin-top:18px" }, "Quotes: should-cost and verdicts on today's rates. " + (B.rates && B.rates.text ? B.rates.text + " " : "") + "“Above the range against should-cost” is the price less the top of the range for that fabric type, times the metres; it is counted only where the tool is sure of the fabric."));
}
