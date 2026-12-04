/* Part F2.5 (GP, 4 Dec 2026): the walk-away price, the meeting sheet per mill, quote history and re-quote, and clubbing
   orders to the next band. The counter ladder (opening, aim, walk-away) on a fabric's Negotiation tab and on the Negotiation
   desk; a fabric's quote history on its Negotiation tab; the desk's links and its count of quotes to re-quote; and two pages:
   #meeting/<mill> (one printable A4 page per mill, the agreed prices typed back after the meeting) and #club/<Items group>.
   Data: /api/walkaway, /api/quotes/history, /api/quotes/requote, /api/meeting, /api/meeting/mills, /api/club
   (rules/negotiate_routes.py). Every figure comes from the server; sure and unsure rupees are never added into one. */
"use strict";
const NEGO = { ladders: null, requote: null, asked: false };

// ---------------------------------------------------------------- shown to admins first (the Calculator's feature switch)
// A page opened straight from its address (a supplier's, a fabric's) can be drawn before /api/calculator is read: then a
// placeholder takes the part's place and is filled once the switch is known (nothing, for someone it is not shown to).
// part P1: the meeting sheet's quotes above the range with no metres add Rs 0: said beside the sum, not counted in its fabrics
function noMetres(n) {
  return n ? ` (${n} more above the range without metres, not in the Rs)` : "";
}

function negoWhenShown(make) {
  if (typeof calcShown !== "function") return null;
  if (calcShown()) return make();
  if (CALC.data) return null;
  const box = h("span", { class: "ng-wait" });
  calcJSON("/api/calculator").then(d => { if (!CALC.data) CALC.data = d; const el = d.feature && d.feature.shown ? make() : null; if (el) box.replaceWith(el); else box.remove(); }).catch(() => box.remove());
  return box;
}

// ---------------------------------------------------------------- the ladder, as words and three figures
function negoLadderFigs(x) {
  const step = (label, v, sub) => h("div", { class: "ng-step" }, h("span", { class: "ng-l" }, label), h("b", {}, `Rs ${n2(v)}`), sub ? h("small", { class: "muted" }, sub) : null);
  return h("div", { class: "ng-ladder" }, step("Opening", x.opening, "the tool's counter"), h("span", { class: "ng-arrow", "aria-hidden": "true" }, "→"),
    step("Aim", x.aim, x.capped.includes("aim") ? "held at the walk-away" : "top of the range"), h("span", { class: "ng-arrow", "aria-hidden": "true" }, "→"),
    step("Walk-away", x.walk_away, x.walk_from.kind === "other mill" ? (x.walk_from.over_range ? `top of the range: ${x.walk_from.mill}'s quote is itself above its range` : `${x.walk_from.mill}'s ${x.walk_from.same === "code" ? "quote" : "quote, same group"}`) : "no other quote the tool is sure of: top of the range"));
}
// part P1 (4 Dec 2026): a cheaper rival the walk-away's rule does not count, said above the ladder with why; the quotes set
// aside listed apart (never used for a figure)
function negoRival(x) {
  const c = x.walk_from && x.walk_from.cheaper_not_counted;
  return c ? h("p", { class: "ng-rival", role: "note" }, h("b", {}, `Rival offers Rs ${n2(c.price)}`), ` (not counted: ${c.why}): ${c.mill}, ${c.code}.`) : null;
}
// the ladder's words without the "Rival offers ..." sentence negoRival already shows above it: said once (the cold review of PR 68)
function negoWordsAfterRival(x) {
  const c = x.walk_from && x.walk_from.cheaper_not_counted, w = x.words || "";
  return c && c.words && w.startsWith(c.words) ? w.slice(c.words.length).trim() : w;
}
function negoApart(x) {
  const ls = (x.walk_from && x.walk_from.not_counted) || [];
  return ls.length ? h("p", { class: "muted ng-apart" }, `Set aside, not counted (${x.walk_from.not_counted_n} from ${x.walk_from.not_counted_mills} ${x.walk_from.not_counted_mills === 1 ? "mill" : "mills"}): ` + ls.map(y => `${y.mill} ${y.code} Rs ${n2(y.price)} (${y.why})`).join("; ") + (x.walk_from.not_counted_n > ls.length ? "; …" : "") + ".") : null;
}
function negoLadderCard(r) {
  if (r.source !== "Fabric list") return null;
  return negoWhenShown(() => negoLadder(r));
}
function negoLadder(r) {
  const box = h("section", { class: "brief ng-card" }, h("h3", {}, "Counter ladder"), h("p", { class: "muted" }, "Loading…"));
  calcJSON("/api/walkaway?key=" + encodeURIComponent(keyOf(r))).then(v => {
    const x = v.rows[0];
    fill(box, h("h3", {}, "Counter ladder"), x.none ? h("p", { class: "muted" }, `No ladder: ${x.none}.`) : [negoRival(x), negoLadderFigs(x), h("p", { class: "ng-words" }, negoWordsAfterRival(x)), negoApart(x),
      h("p", { class: "muted" }, `Rs a metre, delivered, before GST, as the quote; against ${x.basis_label || "should-cost + freight"} Rs ${n2(x.should_delivered)}. ` + (x.sure ? "" : "The tool is unsure of this fabric's verdict: its rupees are kept apart from the sure ones."))]);
  }).catch(e => fill(box, h("h3", {}, "Counter ladder"), h("p", { class: "muted" }, e.message)));
  return box;
}

// ---------------------------------------------------------------- a fabric's quote history
function negoHistoryCard(r) {
  if (r.source !== "Fabric list" || !r.code || r.code === "(no code)") return null;
  return negoWhenShown(() => negoHistory(r));
}
function negoHistory(r) {
  const box = h("section", { class: "brief ng-card" }, h("h3", {}, "Quote history"), h("p", { class: "muted" }, "Loading…"));
  calcJSON("/api/quotes/history?code=" + encodeURIComponent(r.code)).then(v => {
    const flag = x => x.requote ? h("span", { class: "tag warn", title: x.reasons.map(y => y.words).join(" ") }, "Re-quote") : x.latest ? h("span", { class: "tag" }, "Latest") : !x.in_right_cost ? h("span", { class: "muted" }, "cleared") : null;
    const why = x => [x.requote ? h("div", { class: "calc-why" }, x.reasons.map(y => y.words).join(" ")) : null, (x.notes || []).length ? h("div", { class: "muted" }, x.notes.map(y => y.words).join(" ")) : null];
    const fig = (x, k) => x[k] === null || x[k] === undefined ? "" : n2(x[k]);
    // part F3-B: the quotes in RP.grid held in the browser (this answer): sort, Columns…, Export as shown, a phone's rows
    const list = RP.grid({ id: "quote-history", label: "Quote history", unit: ["quote", "quotes"], local: { rows: () => v.rows },
      export: { url: "/api/lists/rightcost/download", method: "POST", name: `Quote history ${v.code}` },
      classes: { table: "rc ng-htable", cards: "ng-hist" },
      filters: [{ id: "mill", label: "Mill", options: g => [...new Set(g.all.map(x => x.mill))].sort().map(x => [x, x]) }],
      columns: [
        { id: "mill", head: "Mill", pin: true },
        { id: "quoted_on", head: "Quoted on", cell: x => x.quoted_on ? RP.kit.day(x.quoted_on) : "" },
        { id: "price", head: "Quote Rs/m", num: true, cell: x => fig(x, "price") },
        { id: "should_delivered", head: "Should-cost + freight Rs/m", num: true, cell: x => fig(x, "should_delivered") },
        { id: "gap", head: "Gap Rs/m", num: true, cell: x => fig(x, "gap") },
        { id: "metres", head: "Metres", num: true, value: x => x.metres || null, cell: x => x.metres ? n0(x.metres) : "" },
        { id: "upload", head: "Upload", cell: x => h("span", { class: "muted" }, x.upload || "") },
        { id: "flag", head: "Flag", value: x => x.requote ? "Re-quote" : x.latest ? "Latest" : !x.in_right_cost ? "cleared" : null, cell: x => [flag(x), why(x)] }],
      rowClass: x => x.key === keyOf(r) ? "on" : null,
      card: x => h("div", { class: "ng-hrow" + (x.key === keyOf(r) ? " on" : "") },
        h("div", {}, h("b", {}, x.mill), " · ", x.quoted_on ? RP.kit.day(x.quoted_on) : "no date", " ", flag(x)),
        h("div", {}, `Rs ${n2(x.price)}` + (x.should_delivered !== null ? ` · should-cost + freight Rs ${n2(x.should_delivered)} · gap Rs ${n2(x.gap)}` : "") + (x.metres ? ` · ${n0(x.metres)} m` : "")), why(x)) }).node();
    fill(box, h("h3", {}, "Quote history"), h("p", { class: "muted" }, `Every quote of ${v.code} from ${v.mills} ${v.mills === 1 ? "mill" : "mills"}, the newest first; a quote cleared from Right cost stays here with its figures then. ` +
      `A mill's latest quote is flagged Re-quote when it is older than ${v.days} days, or the yarn rates or an index it rests on moved beyond ±${v.band_pct}% since.`), list);
  }).catch(e => fill(box, h("h3", {}, "Quote history"), h("p", { class: "muted" }, e.message)));
  return box;
}

// ---------------------------------------------------------------- the Negotiation desk: the ladders, links, the re-quote count
async function negoDeskLoad() {
  if (NEGO.asked) return;
  NEGO.asked = true;
  try { const [w, q] = await Promise.all([calcJSON("/api/walkaway"), calcJSON("/api/quotes/requote")]); NEGO.ladders = Object.fromEntries(w.rows.map(x => [x.key, x])); NEGO.requote = q; }
  catch (e) { NEGO.ladders = {}; NEGO.requote = { count: null, error: e.message }; }
  if (onRightCost() && state.tab === "desk") render();
}
function negoDeskHead() {
  if (!NEGO.asked) negoDeskLoad();
  const q = NEGO.requote;
  return h("div", { class: "ng-deskbar noprint" }, h("a", { class: "btn line small", href: "#meeting" }, "Meeting sheets"), h("a", { class: "btn line small", href: "#club" }, "Club orders"),
    q && q.count !== null && q.count !== undefined ? h("a", { class: "ng-requote" + (q.count ? " warn" : ""), href: "#meeting", title: q.line }, `${n0(q.count)} ${q.count === 1 ? "quote" : "quotes"} to re-quote`) : null);
}
function negoDeskLadders(r) {
  if (!NEGO.ladders) return null;
  const xs = (r.codes || []).map(c => NEGO.ladders[c.key]).filter(x => x && !x.none);
  if (!xs.length) return null;
  return h("div", { class: "ng-dl" }, xs.map(x => h("div", {}, h("b", {}, x.code), ` open ${n2(x.opening)} · aim ${n2(x.aim)} · walk-away ${n2(x.walk_away)}`)));
}
const negoMeetingLink = r => h("a", { class: "btn small", href: "#meeting/" + encodeURIComponent(r.mill_key) }, "Meeting sheet");
const negoSupplierLink = key => negoWhenShown(() => h("a", { class: "btn line", href: "#meeting/" + encodeURIComponent(key) }, "Meeting sheet"));

// ---------------------------------------------------------------- the pages: #meeting/<mill> and #club/<Items group>
(function () {
  const { h, fill, fmt, day, getJSON, postJSON, toast, pageHead, can, dateBox, emptyState } = RP.kit;
  const rs = v => v === null || v === undefined ? "" : `Rs ${fmt(v)}`;
  const today = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };
  const shown = async () => { try { const c = await getJSON("/api/calculator"); return !(c.feature && !c.feature.shown); } catch (e) { return true; } };
  const notYet = t => [...pageHead(t, "Shown to admins first."), h("div", { class: "notice info" }, "The meeting sheets and club orders, with the Negotiation desk, are shown to admins first.")];

  async function mills() {
    const [m, q] = await Promise.all([getJSON("/api/meeting/mills"), getJSON("/api/quotes/requote")]);
    const reqs = q.rows.filter(x => x.requote);
    return [...pageHead("Meeting sheets", "One page per mill to take into the meeting: each fabric's quote, should-cost, the counter ladder and what to ask, with a blank for the price agreed.",
      "The fabrics are in the order of the rupees above the range against should-cost. Print it (A4) or download it; after the meeting, type the agreed prices back on the sheet and save them: each goes to the negotiation tracker and the Negotiation desk."),
    // part F3-B: the mills and the quotes to re-quote in RP.grid held in the browser (these answers): sort, search,
    // Columns…, Export as shown (POST /api/lists/rightcost/download), a phone's cards, the view kept
    !m.mills.length ? emptyState({ icon: "inbox", title: "No quotes yet", line: "A mill's sheet comes once its quotes are uploaded to Right cost." })
      : RP.grid({ id: "meeting-mills", label: "Meeting sheets", unit: ["mill", "mills"], local: { rows: () => m.mills },
        export: { url: "/api/lists/rightcost/download", method: "POST", name: "Meeting sheets" }, classes: { scroll: "ng-mills", cards: "ng-mills" },
        search: { placeholder: "Search a mill", label: "Search the mills" },
        columns: [{ id: "mill", head: "Mill", pin: true, cell: x => h("a", { class: "ng-mill", href: "#meeting/" + encodeURIComponent(x.mill_key) }, h("b", {}, x.mill)) },
          { id: "fabrics", head: "Fabrics", num: true, cell: x => `${fmt(x.fabrics, 0)} ${x.fabrics === 1 ? "fabric" : "fabrics"}` }],
        onRow: x => { location.hash = "#meeting/" + encodeURIComponent(x.mill_key); },
        card: x => h("a", { class: "ng-mill", href: "#meeting/" + encodeURIComponent(x.mill_key) }, h("b", {}, x.mill), h("span", { class: "muted" }, ` ${fmt(x.fabrics, 0)} ${x.fabrics === 1 ? "fabric" : "fabrics"}`)) }).node(),
    h("h2", { class: "ng-h2" }, `Quotes to re-quote (${fmt(q.count, 0)})`), h("p", { class: "sub" }, q.line),
    reqs.length ? RP.grid({ id: "requote", label: "Quotes to re-quote", unit: ["quote", "quotes"], local: { rows: () => reqs },
        export: { url: "/api/lists/rightcost/download", method: "POST", name: "Quotes to re-quote" }, classes: { cards: "ng-reqs" },
        search: { placeholder: "Search a code or mill", label: "Search the quotes to re-quote" },
        filters: [{ id: "mill", label: "Mill", options: g => [...new Set(g.all.map(x => x.mill))].sort().map(x => [x, x]) }],
        columns: [{ id: "code", head: "Fabric code", pin: true, cell: x => h("b", {}, x.code) }, { id: "mill", head: "Mill" },
          { id: "quoted_on", head: "Quoted on", cell: x => x.quoted_on ? day(x.quoted_on) : "no date" },
          { id: "quote", head: "Quote Rs/m", num: true, cell: x => fmt(x.quote) }, { id: "why", head: "Why", wide: true }],
        card: x => h("div", { class: "ng-req" }, h("div", {}, h("b", {}, x.code), ` · ${x.mill} · quoted ${x.quoted_on ? day(x.quoted_on) : "on no date"} · Rs ${fmt(x.quote)}`), h("div", { class: "muted" }, x.why)) }).node()
      : h("p", { class: "muted" }, "None: every mill's latest quote is recent and its yarn has not moved beyond the band.")];
  }

  function fabric(x, typed) {
    const inp = h("input", { type: "number", step: "0.01", min: "1", max: "50000", inputmode: "decimal", class: "ng-agreed", "aria-label": `Agreed price of ${x.code}, Rs a metre`, value: typed[x.key] ?? "", disabled: !can("do:record_steps") || !x.tracker_key || null });
    inp.addEventListener("input", () => { typed[x.key] = inp.value; });
    const ladder = x.none ? h("p", { class: "muted" }, `No figures: ${x.none}.`) : [h("div", { class: "ng-ladder" }, [["Opening", x.opening], ["Aim", x.aim], ["Walk-away", x.walk_away]].map(([l, v], i) => [i ? h("span", { class: "ng-arrow", "aria-hidden": "true" }, "→") : null, h("div", { class: "ng-step" }, h("span", { class: "ng-l" }, l), h("b", {}, rs(v)))])), h("p", { class: "ng-words" }, negoWordsAfterRival(x)), negoApart(x)];
    const gap = x.gap === null || x.gap === undefined ? "" : `${x.gap > 0 ? "+" : ""}${fmt(x.gap)}` + (x.gap_pct !== null && x.gap_pct !== undefined ? ` (${x.gap_pct > 0 ? "+" : ""}${fmt(x.gap_pct, 1)}%)` : "");
    return h("article", { class: "ng-fab" + (x.sure ? "" : " unsure") },
      h("header", {}, h("b", { class: "ng-code" }, x.code), x.description ? h("span", { class: "ng-desc" }, ` ${x.description}`) : null,
        h("div", { class: "muted" }, [x.items_group ? `Items group ${x.items_group}` : null, x.quoted_on ? `quoted ${day(x.quoted_on)}` : null, x.metres ? `${fmt(x.metres, 0)} m` : null,
          x.above_range_rs ? `Rs ${fmt(x.above_range_rs, 0)} above the top of the range` : null, x.sure || x.none ? null : "tool unsure: kept apart"].filter(Boolean).join(" · "))),
      h("div", { class: "ng-figs" }, h("div", {}, h("span", { class: "ng-l" }, "Quote"), h("b", {}, rs(x.quote))), h("div", {}, h("span", { class: "ng-l" }, "Should-cost + freight"), h("b", {}, x.should_delivered === null ? "not shown" : rs(x.should_delivered))),
        h("div", {}, h("span", { class: "ng-l" }, "Gap Rs/m"), h("b", {}, gap))),
      x.none ? null : negoRival(x), ladder,
      x.asks && x.asks.length ? h("div", { class: "ng-asks" }, h("span", { class: "ng-l" }, `Ask (${x.asks_from})`), h("ol", {}, x.asks.map(a => h("li", {}, a.words)))) : null,
      h("div", { class: "ng-agree" }, h("label", {}, h("span", { class: "ng-l" }, "Agreed Rs/m"), inp), x.agreed !== null && x.agreed !== undefined ? h("span", { class: "muted" }, ` Recorded: Rs ${fmt(x.agreed)} on ${day(x.agreed_on)}`) : null, x.no_tracker ? h("span", { class: "muted" }, ` Not kept here: ${x.no_tracker}.`) : null));
  }

  async function sheet(mill, ctx) {
    const s = await getJSON("/api/meeting?mill=" + encodeURIComponent(mill));
    const typed = {};
    const date = dateBox({ value: today(), max: today(), label: "The meeting's date (dd/mm/yyyy)" });
    const say = h("p", { class: "formmsg", role: "alert", hidden: true });
    const save = h("button", { type: "button", class: "btn fill", onclick: async () => {
      const prices = Object.fromEntries(Object.entries(typed).filter(([, v]) => String(v).trim() !== ""));
      const bad = Object.entries(prices).find(([, v]) => !(Number(v) >= 1 && Number(v) <= 50000));
      if (!Object.keys(prices).length) { say.textContent = "Type at least one agreed price, Rs a metre."; say.hidden = false; return; }
      if (bad) { say.textContent = "An agreed price is between Rs 1 and Rs 50,000 a metre: check what was typed."; say.hidden = false; return; }
      if (!date.value) { say.textContent = "Type the meeting's date as dd/mm/yyyy."; say.hidden = false; return; }
      save.disabled = true; say.hidden = true;
      try { const got = await (await postJSON("/api/meeting/agreed", { mill: s.mill_key, stamp: s.stamp, date: date.value, prices })).json();
        toast(`${got.saved.length} agreed ${got.saved.length === 1 ? "price" : "prices"} saved to the tracker and the Negotiation desk`); ctx.reload(); }
      catch (e) { say.textContent = e.message; say.hidden = false; save.disabled = false; }
    } }, "Save the agreed prices");
    const nf = s.no_figures.length;
    return [h("div", { class: "ng-sheet" }, h("style", {}, "@media print { @page { size: A4; margin: 12mm; } }"),      // A4 for this sheet only: it goes when the page does
      h("div", { class: "ng-top" }, h("div", {}, h("h2", { class: "ng-mill-h" }, s.mill), h("p", { class: "muted" }, `Meeting sheet · ${day(s.today)} · ${s.fabrics} ${s.fabrics === 1 ? "fabric" : "fabrics"}, the most rupees above the range first`)),
        h("div", { class: "ng-acts noprint" }, h("button", { type: "button", class: "btn line", onclick: () => print() }, "Print"),
          h("button", { type: "button", class: "btn line", onclick: async () => { try { await RP.kit.download(await RP.kit.api("/api/meeting/download?mill=" + encodeURIComponent(s.mill_key)), `RightPrice_meeting_${s.mill}.xlsx`); } catch (e) { toast(e.message, false); } } }, "Download Excel"),
          h("a", { class: "btn line", href: "#supplier/" + encodeURIComponent(s.mill_key) }, "Supplier page"), h("a", { class: "btn line", href: "#meeting" }, "Every mill"))),
      h("div", { class: "ng-tots" }, h("div", {}, h("span", { class: "ng-l" }, "Rs above the top of the range, the tool sure"), h("b", {}, `Rs ${fmt(s.above_range_sure, 0)}`), h("small", { class: "muted" }, ` on ${s.sure_fabrics} ${s.sure_fabrics === 1 ? "fabric" : "fabrics"}` + noMetres(s.sure_no_metres))),
        h("div", {}, h("span", { class: "ng-l" }, "Apart: the tool unsure"), h("b", {}, `Rs ${fmt(s.above_range_unsure, 0)}`), h("small", { class: "muted" }, ` on ${s.unsure_fabrics} ${s.unsure_fabrics === 1 ? "fabric" : "fabrics"}` + noMetres(s.unsure_no_metres))),
        nf ? h("div", {}, h("span", { class: "ng-l" }, "No figures"), h("b", {}, String(nf)), h("small", { class: "muted" }, " (should-cost not to be relied on, or not costed)")) : null),
      h("p", { class: "muted ng-basis" }, s.basis.line + " " + s.how),
      s.rows.map(x => fabric(x, typed)),
      can("do:record_steps") ? h("div", { class: "ng-save noprint" }, h("label", { class: "calc-f" }, h("span", { class: "cl" }, "The meeting's date"), date), save, say,
        h("p", { class: "muted" }, "Each price is kept as the Agreed step in the negotiation tracker (with the mill's quote as its first step when none is recorded) and as a line on the Negotiation desk row, whose step moves to Confirm. Marking the desk row Agreed stays an admin's.")) : null)];
  }

  RP.page("meeting", { title: "Meeting sheet", rail: "costs" }, async (arg, ctx) => {
    if (!(await shown())) return notYet("Meeting sheet");
    try { return arg ? await sheet(decodeURIComponent(arg), ctx) : await mills(); }
    catch (e) { return [...pageHead("Meeting sheet", "One page per mill to take into the meeting."), emptyState({ error: true, title: "The sheet could not be made", line: e.message })]; }
  });

  RP.page("club", { title: "Club orders", rail: "costs" }, async (arg) => {
    if (!(await shown())) return notYet("Club orders");
    let d;
    try { d = await getJSON("/api/club" + (arg ? "?group=" + encodeURIComponent(decodeURIComponent(arg)) : "")); }
    catch (e) { return [...pageHead("Club orders", "Fabrics to order together."), emptyState({ error: true, title: "Club orders could not be worked out", line: e.message })]; }
    const club = c => h("article", { class: "ng-club" },
      h("header", {}, h("b", {}, `${c.items_group} · ${c.mill}`), c.group_name ? h("div", { class: "muted" }, c.group_name) : null),
      h("p", {}, c.words), c.next_band && c.next_band.short_by ? h("p", { class: "muted" }, `The next band, ${c.next_band.band}, is ${fmt(c.next_band.short_by, 0)} m more.`) : null,
      h("div", { class: "calc-tablebox" }, h("table", { class: "grid rc ng-ctable" },
        h("thead", {}, h("tr", {}, ["Code", "Metres", "Alone: band", "Should-cost alone", "Together: band", "Should-cost together", "Saving Rs/m", "Saving Rs"].map((t, i) => h("th", { class: [1, 3, 5, 6, 7].includes(i) ? "n" : null }, t)))),
        h("tbody", {}, c.codes.map(x => h("tr", {}, h("td", { "data-l": "Code" }, h("b", {}, x.code), x.sure ? null : h("span", { class: "tag warn" }, " unsure")), h("td", { class: "n", "data-l": "Metres" }, fmt(x.metres, 0), h("div", { class: "muted" }, x.metres_from)),
          h("td", { "data-l": "Alone" }, x.band_alone), h("td", { class: "n", "data-l": "Should-cost alone" }, fmt(x.should_alone)), h("td", { "data-l": "Together" }, x.band_club), h("td", { class: "n", "data-l": "Should-cost together" }, fmt(x.should_club)),
          h("td", { class: "n", "data-l": "Saving Rs/m" }, fmt(x.saving_per_m)), h("td", { class: "n", "data-l": "Saving Rs" }, fmt(x.saving, 0))))))),
      h("p", {}, h("b", {}, `Saving: Rs ${fmt(c.saving_sure, 0)} the tool is sure of`), c.saving_unsure ? ` · apart, Rs ${fmt(c.saving_unsure, 0)} it is unsure of` : ""),
      c.left_out.length ? h("p", { class: "muted" }, "Not in the club: " + c.left_out.map(x => `${x.code} (${x.why})`).join("; ")) : null);
    return [...pageHead("Club orders" + (d.group ? ` · ${d.group}` : ""), d.count ? `${fmt(d.count, 0)} ${d.count === 1 ? "club" : "clubs"} reach a better band: Rs ${fmt(d.saving_sure, 0)} the tool is sure of` + (d.saving_unsure ? `, and apart Rs ${fmt(d.saving_unsure, 0)} it is unsure of` : "") + "." : "No fabrics to club: none would reach a better band together.", d.how),
      d.group ? h("p", {}, h("a", { href: "#club" }, "Every Items group"), " · ", h("a", { href: "#group/" + encodeURIComponent(d.group) }, `The group's page (${d.group})`)) : null,
      d.clubs.length ? h("div", { class: "ng-clubs" }, d.clubs.map(club)) : emptyState({ icon: "inbox", title: "Nothing to club", line: "Two or more fabrics of one Items group from one mill whose metres together reach a better quantity band come here." })];
  });
})();
