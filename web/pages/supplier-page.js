/* FE-Supplier-Page (the block split, GP, 7 Dec 2026): a supplier's page (#supplier/<mill>), one mill, for the meeting
   with it. Moved as is from web/pages/rightcost-suppliers.js; the supplier list is web/pages/suppliers.js, and what both
   use (freightNote, returnedSection) is web/pages/purchases-shared.js; lakh is FE-Kit's (web/pages/common.js). */
"use strict";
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
  const crumbs = RP.kit.crumb("Purchases", ["Suppliers", "#suppliers"], d ? d.name : sp.key);
  crumbs.classList.add("noprint");          // FE-Kit's one breadcrumb, kept off paper as before
  if (sp.error) return fill(main, h("div", { class: "sp-page" }, crumbs, purchTabs(), h("div", { class: "empty" }, sp.error)));          // the tab row: under the title once there is one
  if (!d) return fill(main, h("div", { class: "sp-page" }, crumbs, purchTabs(), h("div", { class: "empty" }, "Loading…")));
  const B = d.bought, Q = d.quoted, T = d.tracker, qs = d.questions;
  const openRow = r => { const row = state.rows.find(x => x.source === r.source && (r.id ? x.id === r.id : x.code === r.code)) || (r.source === "Purchase orders" ? Object.assign({}, r) : null); if (row) { openDetail(row); state.detail.tab = "negotiation"; tabMemo(keyOf(row), "negotiation"); } };
  const code = r => h("button", { type: "button", class: "code", onclick: () => openRow(r) }, r.code);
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
  const shown = sp.all ? B.rows : B.rows.slice(0, 25);
  const trackWords = t => (t.warnings.length ? "Check a step · " : "") + (t.status === "Agreed" ? `Agreed Rs ${n2(t.agreed)}` + (t.first === null ? " (no mill quote recorded)" : t.won_per_m === 0 ? " (the first quote)" : ` (${n2(Math.abs(t.won_per_m))} ${t.won_per_m > 0 ? "below" : "above"} the first quote of ${n2(t.first)})`)
    : (t.reopened !== null ? "Open again: " : "Open: ") + (t.latest !== null ? `mill at Rs ${n2(t.latest)}` : "no mill quote yet") + (t.counter !== null ? `, our counter Rs ${n2(t.counter)}` : ""));
  // the look of 13 Dec 2026 (GP's live review): the title first; the freight basis, the other spellings and the dates behind
  // its ⓘ; one line under it (what was paid against should-cost); the actions as Web Awesome buttons
  const { waBtn, waIcon, keyTile, info } = window.RP_PUR;
  const fr = d.freight;
  const about = () => [fr ? h("p", {}, fr.words + " ", !fr.set && can("page:rates") ? h("a", { href: "#freight" }, "Freight charges") : null) : null,
    d.names.length > 1 ? `Also written ${d.names.slice(1).join(", ")}.` : null,
    `As of ${d.today}: quotes on that day's rates, purchases on the rates said at the foot of the page.`,
    "Quotes: should-cost and verdicts on today's rates. " + (B.rates && B.rates.text ? B.rates.text + " " : "") + "“Above the range against should-cost” is the price less the top of the range for that fabric type, times the metres; it is counted only where the tool is sure of the fabric."];
  // part F2.5: the mill's meeting sheet, shown to whom the Negotiation desk is (FE-RightCost-Shared's negoWhenShown: a placeholder
  // until the switch is known), as a Web Awesome button with the address negoSupplierLink gives
  const meeting = typeof negoWhenShown === "function" ? negoWhenShown(() => waBtn("Meeting sheet", null, { href: "#meeting/" + encodeURIComponent(d.key) })) : null;
  // what was paid against should-cost: a figure in the key-figure strip (GP, 17 Dec 2026, "no explanation text"; it was the
  // line under the title); "tool unsure" a tag beside the title
  const paidTile = d.line && d.line.gap !== null ? keyTile("Paid against should-cost", pc(d.line.gap), `Rs ${n2(d.line.paid)}/m against Rs ${n2(d.line.should)}/m`, d.line.gap_unsure ? "amber" : "",
    `Paid Rs ${n2(d.line.paid)}/m against should-cost Rs ${n2(d.line.should)}/m: ${pc(d.line.gap)}, over ${n0(d.line.metres)} costed metres.`) : null;
  // a question for the next meeting: its rupee figure in bold and a short line; the whole question folded under it (open on paper).
  // The figure is the server's, and each rupee of it is shown once (never the same money twice, the cold review of 13 Dec
  // 2026): on the first question of each purchase (the server's figure for it, its twins at the same price already added in)
  // and on the first question that names each quoted code (its own or as "the same holds for"), the codes it names first summed.
  const quotedFigs = (() => {
    const per = code => { const r = Q.rows.find(x => x.code === code && !x.duplicate_of) || Q.rows.find(x => x.code === code); return r && r.above_range ? r.above_range : 0; };
    const seen = new Set();
    return new Map(qs.quoted.map(q => { const fresh = [q.code, ...(q.also || [])].filter(c => !seen.has(c)); fresh.forEach(c => seen.add(c));
      const sum = fresh.reduce((t, c) => t + per(c), 0); return [q, sum > 0 ? sum : null]; }));
  })();
  const boughtFigs = (() => {
    // a purchase's questions come one after the other, each opening "Bought at Rs … a metre (… m)."; its first carries its figure
    const lead = q => String(q.text || "").match(/^Bought at Rs [^ ]+ a metre \([^)]*\)\./);
    let last = null;
    return new Map(qs.bought.map(q => { const k = q.code + "\u0001" + ((lead(q) || [""])[0]); const first = k !== last; last = k;
      return [q, first && q.above_range ? q.above_range : null]; }));
  })();
  // a question's short line: its first sentence; a long one cut before its bracket, or at a word, with "…" (the whole is folded under it)
  const firstWords = t => { const s = String(t), m = s.match(/^(.{20,}?[.?])(\s|$)/); let w = m ? m[1] : s;
    if (w.length > 96) { const b = w.indexOf(" (", 20), c = w.indexOf(": ", 20); const at = [b, c].filter(x => x > 0 && x <= 96); w = at.length ? w.slice(0, Math.min(...at)) + " …" : w.slice(0, w.lastIndexOf(" ", 92)) + " …"; }
    return w; };
  const qItem = (q, fig) => {
    const text = q.text || q, li = h("li", { class: "spq-item" });
    const more = h("button", { type: "button", class: "spq-more noprint", "aria-expanded": "false" }, "Details");
    more.addEventListener("click", () => { const on = li.classList.toggle("open"); more.setAttribute("aria-expanded", String(on)); more.textContent = on ? "Less" : "Details"; });
    const lead = q.code && fig === null ? `${q.code}: ` : "";
    return fill(li, h("div", { class: "spq-head" }, fig !== null && fig !== undefined ? [h("b", { class: "spq-fig" }, lakh(fig)), ` above the range · ${q.code}: `] : lead,
      h("span", { class: "spq-short" }, firstWords(q.code && text.startsWith(q.code) ? text.slice(q.code.length).replace(/^[:\s]+/, "") : text)), " ", more),          // the code said once
      h("div", { class: "spq-body" }, text));
  };
  const draft = () => draftDialog({ type: "supplier", mill: d.key }, d.name, d.key);
  const inList = () => { state.filters.mill = [d.key]; state.cls = "*"; store.set("cls", "*"); state.tab = "items"; location.hash = "#rightcost"; };
  const qlist = (items, figOf, empty) => items.length ? h("ol", { class: "qs" }, items.map(q => qItem(q, figOf ? figOf(q) : null))) : h("p", { class: "muted" }, empty);
  fill(main, h("div", { class: "sp-page" }, crumbs,
    h("div", { class: "dhead" }, h("div", {}, h("div", { class: "headrow" }, h("h1", { title: d.name }, millName(d.name)), info(about(), "About " + d.name),
        // freight not set: said beside the title (its words behind the ⓘ), as the warning it was under the title before
        fr && !fr.set ? h("span", { class: "sp-warn noprint", title: fr.words }, "Freight not set") : null,
        d.line && d.line.gap !== null && d.line.gap_unsure ? h("span", { class: "tag warn noprint" }, "tool unsure") : null),
        // on paper, what is behind the ⓘ is printed under the title, as before (the freight basis, the dates, the method)
        h("div", { class: "printonly sp-about" }, freightNote(fr), about().slice(1).filter(Boolean).map(x => h("p", { class: "muted" }, x)))),
      purchTabs(),          // Purchases' one tab row, on the title's row (GP, 17 Dec 2026, "Right cost is the model for space")
      h("div", { class: "dicons sp-icons noprint" }, can("do:draft") ? waBtn("Draft a message to the mill", draft, { icon: "comment" }) : null,
        meeting,
        waIcon("pdf", "Print this page", () => print()),
        waIcon("pin", "Show this mill's fabrics in the list", inList),
        // a phone: the actions in one ⋮ (the head took half the screen, the space audit of 17 Dec 2026)
        ib("dots", "More", e => menu(e.currentTarget, [can("do:draft") ? { label: "Draft a message to the mill", run: draft } : null,
          meeting ? { label: "Meeting sheet", run: () => { location.hash = "#meeting/" + encodeURIComponent(d.key); } } : null,
          { label: "Print this page", run: () => print() }, { label: "Show this mill's fabrics in the list", run: inList }].filter(Boolean), { right: true, title: "More" }), { class: "ib sp-more" }))),
    !d.ready ? h("p", { class: "muted" }, "The verdicts on the purchase orders are still being worked out; this page fills in when they are ready (about 20 seconds).") : null,
    // one key figure and one short line each, in one slim strip (FE-Kit; GP, 17 Dec 2026); the rest behind each label's ⓘ
    RP.kit.kpiStrip(
      keyTile("Bought (purchase orders)", `${n0(B.fabrics)} ${B.fabrics === 1 ? "fabric" : "fabrics"}`, B.fabrics ? `${lakh(B.value_all ?? B.value)} paid` : "none on record",
        "", B.fabrics ? `${n0(B.metres_all ?? B.metres)} m · ${lakh(B.value_all ?? B.value)} paid.` : null),
      paidTile,
      keyTile("Paid above the range against should-cost", !B.above_range && (B.unsure_high || B.push_unsure) ? "Not sure yet" : lakh(B.above_range),
        firmPush(B) ? `on ${n0(firmPush(B))} Push ${firmPush(B) === 1 ? "fabric" : "fabrics"}, firm` : B.unsure_high || B.push_unsure ? "none the tool is sure of" : "no fabric above its range",
        B.above_range ? "red" : B.unsure_high || B.push_unsure ? "amber" : "",
        h("p", {}, (firmPush(B) ? `On ${n0(firmPush(B))} Push ${firmPush(B) === 1 ? "fabric" : "fabrics"} the tool is sure of, on ${B.rates && B.rates.dated ? "the order months' yarn rates where dated" : "today's rates"}` : B.unsure_high || B.push_unsure ? "None the tool is sure of" : "No fabric above its range"),
          B.push_unsure ? [" · apart: ", lakh(B.above_range_unsure), ` on ${n0(B.push_unsure)} Push the tool is unsure of`] : null, (B.unsure_high ? ` · ${n0(B.unsure_high)} more "Ask break-up, above range" (high, the verdict itself unsure)` : ""), ".")),
      keyTile("Quoted now (fabric list)", `${n0(Q.fabrics)} ${Q.fabrics === 1 ? "fabric" : "fabrics"}`, Q.fabrics ? `Rs ${n0(Q.above_range)} above the range` : "no quote in the fabric list", "",
        Q.fabrics ? `Rs ${n0(Q.above_range)} above the range against should-cost, still to settle` + (Q.unsure_high ? ` · ${n0(Q.unsure_high)} more "Ask break-up, above range" (high, the verdict itself unsure)` : "") + (Q.agreed ? ` · ${Q.agreed} agreed` : "") + (Q.duplicates ? ` · ${Q.duplicates} repeated ${Q.duplicates === 1 ? "row" : "rows"} left out` : "") + "." : null),
      keyTile("Its sheets' sums", d.sums.length ? `${d.sums.length} off` : Q.sheets ? "none off" : "not checked", d.sums.length ? "see below" : Q.sheets ? "the mill's arithmetic agrees" : "no price sheet yet", "",
        !d.sums.length && !Q.sheets ? "No price sheet from this mill has been uploaded." : null),
      keyTile("Negotiation tracker", T.fabrics ? `${T.agreed} agreed, ${T.open} open` : "nothing tracked", T.agreed ? (T.won < 0 ? `Rs ${n0(Math.abs(T.won))} lost` : `Rs ${n0(T.won)} won`) : "", T.won < 0 ? "red" : "",
        T.agreed ? (T.won < 0 ? `Rs ${n0(Math.abs(T.won))} lost against first quotes.` : `Rs ${n0(T.won)} won against first quotes` + (T.lost ? `, after Rs ${n0(T.lost)} lost` : "") + ".") : null)),
    h("section", { class: "sec spq" }, h("h2", {}, "Questions for the next meeting"),
      h("h3", { class: Q.fabrics ? null : "noprint" }, "On the quotes in hand"), qs.quoted.length ? qlist(qs.quoted, q => quotedFigs.get(q), "") : h("p", { class: "muted" + (Q.fabrics ? "" : " noprint") }, Q.fabrics ? "Nothing to ask on the quotes in hand." : "No quote from this mill is in the fabric list. Upload its price sheet (Right cost › New cost › Bulk upload) to get questions on it."),
      h("h3", {}, "From past purchases (already paid: use them for the next order of the same cloth)"), qlist(qs.bought, q => boughtFigs.get(q), !B.fabrics ? "No purchase on record." : B.unsure_high ? "No purchase the tool is sure of was above its range against should-cost; those that look high are asked about under Also." : "No purchase from this mill was above its range against should-cost."),
      qs.general.length ? [h("h3", {}, "Also"), qlist(qs.general, null, "")] : null,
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
        waBtn(sp.only === "push" ? "Show every fabric" : `See the ${n0(firmPush(B))}`, () => { sp.only = sp.only === "push" ? null : "push"; sp.all = true; render(); })) : null,
      h("ul", { class: "mon" }, money(B, true)[0]),
      h("details", { class: "fold" }, h("summary", {}, "What the tool is unsure of, and the rest (not in the figure above)"), h("p", { class: "muted" }, counts(B) + "."), h("ul", { class: "mon" }, money(B, true).slice(1))),
      swipe(), table(sp.only === "push" ? B.rows.filter(r => r.band === "Push" && !(r.trust && r.trust.level !== "firm")) : shown, "Paid", false),
      B.rows.length > shown.length ? h("p", { class: "noprint" }, waBtn(`Show all ${n0(B.rows.length)} (the ${shown.length} with the most money above the range are shown)`, () => { sp.all = true; render(); })) : null,
      B.rows.length > shown.length ? h("p", { class: "muted printonly" }, `The ${shown.length} purchases with the most money above the range are printed, of ${n0(B.rows.length)}.`) : null) : null,
    d.returned && d.returned.lines ? returnedSection(d.returned, "this mill") : null,          // returned to supplier: a quality flag (GP, 1 Dec 2026)
    typeof RP_PURCH !== "undefined" && (d.outliers || []).length ? h("section", { class: "sec" }, RP_PURCH.outliers(d.outliers, "this mill", true)) : null,      // stage 2
    typeof RP_PURCH !== "undefined" && (d.to_check || []).length ? h("section", { class: "sec" }, RP_PURCH.toCheck(d.to_check, "this mill", true, () => loadSupplier())) : null,
    d.history_only ? h("p", { class: "note" }, "Nothing bought from this mill in rupees per metre, and nothing quoted: its lines in the purchase history are " + ((d.imports || []).length ? "imports (below) or " : "") + "orders that count in no rupee figure (see Purchases › Order, filtered by this mill).") : null,
    typeof RP_PURCH !== "undefined" && (d.imports || []).length ? h("section", { class: "sec rp-purch" }, RP_PURCH.imports(d.imports, "this mill")) : null));      // imports, apart (GP, 28 Nov 2026)
}
