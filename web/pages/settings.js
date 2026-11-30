/* Prices > Calculation settings: shrinkage, reed space factor, mill tiers, order size slabs, supplier benchmarks.
   #settings/<sheet> opens on that table. */
(function () {
  "use strict";
  const page = RP.kit.tabbed("Settings", "Calculation settings, mill tiers and order size slabs. Prices are ex-mill, so freight is left out; the arithmetic is that of the first should-cost workbook, corrected.",
    ["Settings", "Mill_Tier", "Order_Slab", "Supplier_Benchmarks"]);
  // Create cost checks (weave merge suggestions, Create cost's limits): its own page, for an admin or a rates editor
  const more = () => RP.kit.can("do:edit_rates") ? RP.kit.h("div", { class: "card cc-link" }, RP.kit.h("h2", {}, "Create cost checks"),
    RP.kit.h("p", { class: "sub", style: "margin:4px 0 8px" }, "Weave names that look alike (merge or keep separate), and the range each figure typed in Create cost may take."),
    RP.kit.h("a", { class: "btn", href: "#cost-checks" }, "Open Create cost checks")) : null;
  RP.page("settings", { title: "Calculation settings", section: "Prices" }, async want => [...await page(want), more()].filter(Boolean));
})();
