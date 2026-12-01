/* Home > Pilot results: the 100% cotton purchase-order fabrics costed on the current rate master against the price
   paid, and the calibration draft (for review; nothing in it is applied). */
(function () {
  "use strict";
  const { h, fmt, pct, getJSON, dataTable, pageHead } = RP.kit;
  const pc1 = v => fmt(v, 1) + "%";

  RP.page("pilot", { title: "Pilot results", section: "Home" }, async () => {
    let p;
    try { p = await getJSON("/api/pilot"); }
    catch (e) { return [...pageHead("Pilot results", "Should-cost against purchase order prices."), h("div", { class: "notice info" }, e.message + ".")]; }
    const o = p.Overall, c = o.columns, all = o.rows[0], hb = o.rows[1], v = (r, n) => r[c.indexOf(n)];
    const stat = (lbl, val, note) => h("div", { class: "card stat" }, h("div", { class: "lbl" }, lbl), h("div", { class: "val num" }, val), h("div", { class: "note" }, note));
    // the test's own words, said plainly (display only): its "held-back third" is the third of the fabrics kept aside as a fair test
    const words = v => typeof v === "string" ? v.replace(/Held-back third/g, "Third kept aside (fair test)").replace(/held-back/gi, "kept aside")
      .replace(/\bPO\b/g, "purchase order").replace(/\bthe pilot result\b/g, "the first test's result").replace(/\bTraining fabrics\b/g, "Fabrics it was set on")
      .replace(/\b(\d+) training fabrics\b/g, "$1 fabrics to set it on").replace(/\bthe pilot\b/g, "the first test") : v;
    const plain = t => Object.assign({}, t, { columns: t.columns.map(words), rows: t.rows.map(r => r.map(words)) });
    const sect = (title, key, sub, open) => p[key] ? h("details", { class: "card", open: open || null }, h("summary", {}, title), sub ? h("p", { class: "sub" }, sub) : null, dataTable(plain(p[key]), { label: title, filter: p[key].rows.length > 15 })) : null;
    // one plain line; how the test was run folds under it (and on a phone the two behind "About this page")
    const head = pageHead("Pilot results", "The first test of the tool: 100% cotton wovens costed with today's rate master, against the price paid. Gap is the price paid above should-cost.", p.as_run || null);
    return [...head,
      h("div", { class: "grid g4" },
        stat("Fabrics costed", fmt(v(all, "Fabrics"), 0), `${fmt(v(hb, "Fabrics"), 0)} kept aside as a fair test`),
        stat("Median gap", pc1(v(all, "Median gap %")), `Third kept aside: ${pc1(v(hb, "Median gap %"))}`),
        stat("Within 10%", pct(v(all, "Within 10%"), 1), `Third kept aside: ${pct(v(hb, "Within 10%"), 1)}`),
        stat("Within 20%", pct(v(all, "Within 20%"), 1), `Within 5%: ${pct(v(all, "Within 5%"), 1)}`)),
      // the Dashboard counts other fabrics over another period: said here, so the two sets of figures are not mistaken for one
      h("p", { class: "sub pilot-set", style: "margin:4px 0 14px" }, "These figures are the first test as it was run: every 100% cotton fabric bought from 1 Aug to 23 Nov 2026, letters of intent included. The Dashboard's figures are of the fabrics bought in the last 12 months with a price paid other than on letters of intent, so they differ."),
      sect("Overall and the known over-costed groups", "Overall", null, true),
      sect("By route and weave", "By route and weave", null, true),
      sect("By supplier", "By supplier"),
      sect("Mill rate card, step by step", "Rate card steps", "The same fabrics with the rate card inputs switched on one at a time, then two what-ifs."),
      sect("What the first test could read from the PLM", "Rate card inputs"),
      sect("How many fabrics reached each step", "Funnel"),
      h("div", { class: "notice info" }, "The sheets below are suggested rate changes, a draft for review. Nothing in them has been applied to the rate master."),
      sect("Suggested: order size", "Draft: Order size"), sect("Suggested: weaving rates", "Draft: Weaving"), sect("Suggested: printing", "Draft: Printing"), sect("Suggested changes tested on the third kept aside", "Draft: Held-back test")].filter(Boolean);
  });
})();
