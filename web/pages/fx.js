/* Market prices > Exchange rates (GP, 28 Nov 2026): rupees per unit of each currency, by month, so an import purchase line is shown
   in rupees, apart from the rupee figures. The RBI (FBIL) reference rate by default; the rate actually paid, where it is
   entered, holds for that month (the RBI rate kept, marked replaced). Nothing is seeded: a month with no rate leaves the
   rupee price blank, and says why. Entering a rate is a rates editor's or an admin's action: IA v3 part D6 moved its two
   forms, "Bring in a table of rates" and "Enter a rate", to the Bring in exchange rates tab (web/pages/fx-in.js,
   FE-Market-FXIn). */
(function () {
  "use strict";
  const { h, day, getJSON, dataTable, can } = RP.kit;
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const monthWords = ym => `${MON[+String(ym).slice(5, 7) - 1]} ${String(ym).slice(0, 4)}`;
  // "Entered by": the person's name in the cell (Users and roles), the address in its hover; the address where there is no
  // name (GP, 13 Dec 2026: names, not e-mails). dataTable's cells are words: each one is put in after it is drawn (no filter
  // here, so it is drawn once)
  const named = (table, list) => {
    const at = [...table.querySelectorAll("thead th")].findIndex(th => th.textContent === "Entered by");
    if (at >= 0) table.querySelectorAll("tbody tr").forEach((tr, i) => { const td = tr.children[at], r = list[i]; if (td && r) td.replaceChildren(RP.kit.byWho(r.entered_by, r.entered_by_name)); });
    return table;
  };

  RP.page("fx", { title: "Exchange rates", section: "Prices", v3: true }, async (arg, ctx) => {
    let d;
    try { d = await getJSON("/api/fx-rates"); }
    catch (e) { return [h("div", { class: "notice" }, e.message)]; }
    const held = d.rates.filter(r => r.in_force), kept = d.rates.filter(r => !r.in_force);
    const need = d.needed;
    // no paragraph on the page: what it is and the rule are behind the ⓘ beside the title (CLAUDE.md rule 5)
    ctx.info("Rupees per unit of each currency, by month: the import purchase lines are shown in rupees on their order month's rate, apart from every rupee figure (never in a range or a verdict).", d.rule);
    // the new look (13 Dec 2026, the live review): the two tables hug their columns and the page scrolls, no box of their own
    return [h("div", { class: "fx-page" },
      need.length ? h("div", { class: "card fx-need" }, h("div", { class: "card-head" }, h("h2", {}, "What the purchase history needs"),
        h("span", { class: "sub" }, d.missing ? `${d.missing} of ${need.length} months have no rate yet: their import lines show no rupee price` : "every month has a rate")),
        dataTable({ columns: ["Currency", "Month", "Import lines", "Rate in force (Rs)", "Source"], rows: need.map(x => [x.currency, monthWords(x.month), x.lines, x.rate === null ? "no rate yet" : x.rate, x.source || ""]) },
          { label: "Months and currencies the purchase history needs" })) : h("p", { class: "sub" }, "No import line is in the purchase history yet."),
      h("div", { class: "card" }, h("div", { class: "card-head" }, h("h2", {}, "Rates in force")),
        held.length ? named(dataTable({ columns: ["Currency", "Month", "Rs per unit", "Source", "Note", "Entered by", "On"], rows: held.map(r => [r.currency, monthWords(r.month), r.rate, r.source, r.note, r.entered_by, day(r.entered_at)]) }, { label: "Rates in force" }), held)
          : h("p", { class: "empty" }, "No rate entered yet; until then import lines show their own currency only.", can("do:edit_rates") ? [" ", h("a", { href: "#fx-in" }, "Bring in exchange rates")] : null)),
      kept.length ? h("details", { class: "card" }, h("summary", {}, `Kept, not in force (${kept.length})`),
        named(dataTable({ columns: ["Currency", "Month", "Rs per unit", "Source", "Why", "Entered by", "On"], rows: kept.map(r => [r.currency, monthWords(r.month), r.rate, r.source, r.removed_why || "", r.entered_by, day(r.entered_at)]) }, { label: "Rates kept" }), kept)) : null)];
  });
})();
