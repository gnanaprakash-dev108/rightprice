/* The meeting sheets, #meeting and #meeting/<mill> (block FE-Meeting; part F2.5): one printable A4 page per mill, the
   agreed prices typed back after the meeting. Split from web/pages/rightcost-nego.js on 7 Dec 2026, moved as it was; it
   uses web/pages/rightcost-shared.js (RP_RC, negoRival, negoApart, negoWordsAfterRival). */
/* Part F2.5 (GP, 4 Dec 2026): the walk-away price, the meeting sheet per mill, quote history and re-quote, and clubbing
   orders to the next band. The counter ladder (opening, aim, walk-away) on a fabric's Negotiation tab and on the Negotiation
   desk; a fabric's quote history on its Negotiation tab; the desk's links and its count of quotes to re-quote; and two pages:
   #meeting/<mill> (one printable A4 page per mill, the agreed prices typed back after the meeting) and #club/<Items group>.
   Data: /api/walkaway, /api/quotes/history, /api/quotes/requote, /api/meeting, /api/meeting/mills, /api/club
   (rules/negotiate_routes.py). Every figure comes from the server; sure and unsure rupees are never added into one. */
"use strict";

// part P1: the meeting sheet's quotes above the range with no metres add Rs 0: said beside the sum, not counted in its fabrics
function noMetres(n) {
  return n ? ` (${n} more above the range without metres, not in the Rs)` : "";
}

// ---------------------------------------------------------------- the page: #meeting/<mill>
(function () {
  const { h, fill, fmt, day, getJSON, postJSON, toast, pageHead, can, dateBox, emptyState } = RP.kit;
  const rs = v => v === null || v === undefined ? "" : `Rs ${fmt(v)}`;
  const today = () => RP.kit.todayIso();          // India's today
  const { shown, notYet } = RP_RC;
  // the new look (13 Dec 2026, track 3): Web Awesome's buttons once its components are in (waited for a moment while the
  // sheet comes; today's plain ones if not by then); the agreed-price boxes stay plain boxes (on paper, a line to write on)
  const waOn = () => !!(window.RP_WA && RP_WA.on());
  const waWait = () => window.RP_WA ? Promise.race([RP_WA.ready.catch(() => null), new Promise(ok => setTimeout(ok, 2500))]) : null;
  const button = (label, onclick, o = {}) => waOn() ? h("wa-button", { variant: o.primary ? "brand" : "neutral", appearance: o.primary ? "accent" : "outlined", size: "s", href: o.href || null, onclick }, label)
    : o.href ? h("a", { class: "btn line", href: o.href }, label) : h("button", { type: "button", class: o.primary ? "btn fill" : "btn line", onclick }, label);

  async function mills(ctx) {
    const [m, q] = await Promise.all([getJSON("/api/meeting/mills"), getJSON("/api/quotes/requote")]);
    const reqs = q.rows.filter(x => x.requote);
    // look v2 (10 Dec 2026): one line under the title, the rest behind the ⓘ beside it
    ctx.info("One page per mill to take into the meeting: each fabric's quote, should-cost, the counter ladder and what to ask, with a blank for the price agreed.",
      "The fabrics are in the order of the rupees above the range against should-cost. Print it (A4) or download it; after the meeting, type the agreed prices back on the sheet and save them: each goes to the negotiation tracker and the Negotiation desk.");
    // GP, 17 Dec 2026 (use the whole page): no line under the title (it is in the ⓘ); the mills' 2-column table and the
    // quotes to re-quote side by side on a wide screen, stacked on a narrow one
    return [h("div", { class: "ng-meetpair" }, h("div", { class: "ng-meetmills" },
    // part F3-B: the mills and the quotes to re-quote in RP.grid held in the browser (these answers): sort, search,
    // Columns…, Export as shown (POST /api/lists/rightcost/download), a phone's cards, the view kept
    !m.mills.length ? emptyState({ icon: "inbox", title: "No quotes yet", line: "A mill's sheet comes once its quotes are uploaded to Right cost." })
      : RP.grid({ id: "meeting-mills", label: "Meeting sheets", unit: ["mill", "mills"], local: { rows: () => m.mills },
        export: { url: "/api/lists/rightcost/download", method: "POST", name: "Meeting sheets" }, classes: { scroll: "ng-mills", cards: "ng-mills" },
        search: { placeholder: "Search a mill", label: "Search the mills" },
        columns: [{ id: "mill", head: "Mill", pin: true, cell: x => h("a", { class: "ng-mill", href: "#meeting/" + encodeURIComponent(x.mill_key) }, h("b", {}, x.mill)) },
          { id: "fabrics", head: "Fabrics", num: true, cell: x => `${fmt(x.fabrics, 0)} ${x.fabrics === 1 ? "fabric" : "fabrics"}` }],
        onRow: x => { location.hash = "#meeting/" + encodeURIComponent(x.mill_key); },
        card: x => h("a", { class: "ng-mill", href: "#meeting/" + encodeURIComponent(x.mill_key) }, h("b", {}, x.mill), h("span", { class: "muted" }, ` ${fmt(x.fabrics, 0)} ${x.fabrics === 1 ? "fabric" : "fabrics"}`)) }).node()),
    h("div", { class: "ng-meetreq" },
    h("div", { class: "ng-h2row" }, h("h2", { class: "ng-h2" }, `Quotes to re-quote (${fmt(q.count, 0)})`), q.line ? RP.kit.infoBtn([q.line], "About the quotes to re-quote") : null),
    reqs.length ? RP.grid({ id: "requote", label: "Quotes to re-quote", unit: ["quote", "quotes"], local: { rows: () => reqs },
        export: { url: "/api/lists/rightcost/download", method: "POST", name: "Quotes to re-quote" }, classes: { cards: "ng-reqs" },
        search: { placeholder: "Search a code or mill", label: "Search the quotes to re-quote" },
        filters: [{ id: "mill", label: "Mill", options: g => [...new Set(g.all.map(x => x.mill))].sort().map(x => [x, x]) }],
        columns: [{ id: "code", head: "Fabric code", pin: true, cell: x => h("b", {}, x.code) }, { id: "mill", head: "Mill" },
          { id: "quoted_on", head: "Quoted on", cell: x => x.quoted_on ? day(x.quoted_on) : "no date" },
          { id: "quote", head: "Quote Rs/m", num: true, cell: x => fmt(x.quote) }, { id: "why", head: "Why", wide: true }],
        card: x => h("div", { class: "ng-req" }, h("div", {}, h("b", {}, x.code), ` · ${x.mill} · quoted ${x.quoted_on ? day(x.quoted_on) : "on no date"} · Rs ${fmt(x.quote)}`), h("div", { class: "muted" }, x.why)) }).node()
      : h("p", { class: "muted" }, "None: every mill's latest quote is recent and its yarn has not moved beyond the band.")))];
  }

  function fabric(x, typed) {
    const inp = h("input", { type: "number", step: "0.01", min: "1", max: "50000", inputmode: "decimal", class: "ng-agreed", "aria-label": `Agreed price of ${x.code}, Rs a metre`, value: typed[x.key] ?? "", disabled: !can("do:record_steps") || !x.tracker_key || !!x.shared_by || null });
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
      h("div", { class: "ng-agree" }, h("label", {}, h("span", { class: "ng-l" }, "Agreed Rs/m"), inp), x.agreed !== null && x.agreed !== undefined ? h("span", { class: "muted" }, ` Recorded: Rs ${fmt(x.agreed)} on ${day(x.agreed_on)}`) : null, x.no_tracker ? h("span", { class: "muted" }, ` Not kept here: ${x.no_tracker}.`) : null, x.shared_by ? h("span", { class: "muted" }, ` Shared by ${x.shared_by}, to look at: no agreed price here.`) : null));
  }

  async function sheet(mill, ctx) {
    const [s] = await Promise.all([getJSON("/api/meeting?mill=" + encodeURIComponent(mill)), waWait()]);
    const typed = {};
    const date = dateBox({ value: today(), max: today(), label: "The meeting's date (dd/mm/yyyy)" });
    const say = h("p", { class: "formmsg", role: "alert", hidden: true });
    const save = button("Save the agreed prices", async () => {
      const prices = Object.fromEntries(Object.entries(typed).filter(([, v]) => String(v).trim() !== ""));
      const bad = Object.entries(prices).find(([, v]) => !(Number(v) >= 1 && Number(v) <= 50000));
      if (!Object.keys(prices).length) { say.textContent = "Type at least one agreed price, Rs a metre."; say.hidden = false; return; }
      if (bad) { say.textContent = "An agreed price is between Rs 1 and Rs 50,000 a metre: check what was typed."; say.hidden = false; return; }
      if (!date.value) { say.textContent = "Type the meeting's date as dd/mm/yyyy."; say.hidden = false; return; }
      save.disabled = true; say.hidden = true;
      try { const got = await (await postJSON("/api/meeting/agreed", { mill: s.mill_key, stamp: s.stamp, date: date.value, prices })).json();
        toast(`${got.saved.length} agreed ${got.saved.length === 1 ? "price" : "prices"} saved to the tracker and the Negotiation desk`); ctx.reload(); }
      catch (e) { say.textContent = e.message; say.hidden = false; save.disabled = false; }
    }, { primary: true });
    const nf = s.no_figures.length;
    // the new look: the sheet's basis and what Save does behind the ⓘ beside the title (the basis still prints on the sheet)
    ctx.info(s.basis.line + " " + s.how, can("do:record_steps") ? "Save the agreed prices: each price is kept as the Agreed step in the negotiation tracker (with the mill's quote as its first step when none is recorded) and as a line on the Negotiation desk row, whose step moves to Confirm. Marking the desk row Agreed stays an admin's." : null);
    return [h("div", { class: "ng-sheet" }, h("style", {}, "@media print { @page { size: A4; margin: 12mm; } }"),      // A4 for this sheet only: it goes when the page does
      h("div", { class: "ng-top" }, h("div", {}, h("h2", { class: "ng-mill-h" }, s.mill), h("p", { class: "muted" }, `Meeting sheet · ${day(s.today)} · ${s.fabrics} ${s.fabrics === 1 ? "fabric" : "fabrics"}, the most rupees above the range first`)),
        h("div", { class: "ng-acts noprint" }, button("Print", () => print(), { primary: true }),
          button("Download Excel", async () => { try { await RP.kit.download(await RP.kit.api("/api/meeting/download?mill=" + encodeURIComponent(s.mill_key)), `RightPrice_meeting_${s.mill}.xlsx`); } catch (e) { toast(e.message, false); } }),
          button("Supplier page", null, { href: "#supplier/" + encodeURIComponent(s.mill_key) }), button("Every mill", null, { href: "#meeting" }))),
      h("div", { class: "ng-tots" }, h("div", {}, h("span", { class: "ng-l" }, "Rs above the top of the range, the tool sure"), h("b", {}, `Rs ${fmt(s.above_range_sure, 0)}`), h("small", { class: "muted" }, ` on ${s.sure_fabrics} ${s.sure_fabrics === 1 ? "fabric" : "fabrics"}` + noMetres(s.sure_no_metres))),
        h("div", {}, h("span", { class: "ng-l" }, "Apart: the tool unsure"), h("b", {}, `Rs ${fmt(s.above_range_unsure, 0)}`), h("small", { class: "muted" }, ` on ${s.unsure_fabrics} ${s.unsure_fabrics === 1 ? "fabric" : "fabrics"}` + noMetres(s.unsure_no_metres))),
        nf ? h("div", {}, h("span", { class: "ng-l" }, "No figures"), h("b", {}, String(nf)), h("small", { class: "muted" }, " (should-cost not to be relied on, or not costed)")) : null),
      h("p", { class: "muted ng-basis printonly" }, s.basis.line + " " + s.how),          // on paper as before; on screen behind the title's ⓘ
      s.rows.map(x => fabric(x, typed)),
      can("do:record_steps") ? h("div", { class: "ng-save noprint" }, h("div", { class: "ng-saverow" }, h("label", { class: "calc-f" }, h("span", { class: "cl" }, "The meeting's date"), date), save), say) : null)];
  }

  RP.page("meeting", { title: "Meeting sheet", rail: "costs" }, async (arg, ctx) => {
    if (!(await shown())) return notYet("Meeting sheet");
    try { return arg ? await sheet(decodeURIComponent(arg), ctx) : await mills(ctx); }
    catch (e) { return [...pageHead("Meeting sheet", "One page per mill to take into the meeting."), emptyState({ error: true, title: "The sheet could not be made", line: e.message })]; }
  });

})();
