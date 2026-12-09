/* Rates and settings > Mill rate card > Rate card (IA v3 part E1, E2; GP, 9 Dec 2026; picture 03): today's Rate tables and
   Mill rate card in one tab. Chips in costing order, each table of the rate master once; a chip with several tables shows
   them one under the other, each with a small heading, and has one Edit. Who last saved the rates, the earlier versions
   and Go back are as before (an admin's). The Mill picker at the top right holds "Standard rates" until the mill cards
   (part F) plug into it (web/pages/rates-shared.js). An old address of a table (#rates/<table>, #ratecard/<table>,
   #settings/Mill_Tier, #settings/Order_Slab) opens the chip that now holds it (GP's answer 16). Screens only: the tables,
   their rates and how they are saved are unchanged. */
(function () {
  "use strict";
  const { h, savedLine } = RP.kit;
  // E2: the 14 tables, each once, in costing order
  const CHIPS = [
    { id: "yarn-dyeing", label: "Yarn dyeing", sheets: ["Yarn_Dyeing"] },
    { id: "sizing", label: "Sizing", sheets: ["Sizing_Rates"] },
    { id: "weaving", label: "Weaving", sheets: ["Weaving_Rates", "Weaving_Uplifts", "Dobby_Charges", "Weft_Options"] },
    { id: "dyeing-printing", label: "Dyeing and printing", sheets: ["Piece_Dyeing", "Print_Methods"] },
    { id: "finishing", label: "Finishing", sheets: ["Finishing_Rates"] },
    { id: "wastage", label: "Wastage, overhead and margin", sheets: ["Class_Defaults", "Mill_Tier"] },
    { id: "quantity", label: "Order quantity", sheets: ["Quantity_Terms", "Order_Slab"] },
    { id: "sheet-terms", label: "Mill sheet terms", sheets: ["Mill_Sheet_Terms"] },
  ];

  RP.page("ratecard", { title: "Rate card", section: "Rates and settings", v3: true }, async want => {
    const saved = h("div", { class: "ratesaved rs-saved", "aria-live": "polite" });
    const card = await RPRates.chips({ page: "ratecard", label: "Rate card", chips: CHIPS, want, saved });
    savedLine(saved, () => card.reopen());
    return [RPRates.bar(saved, ["Every drop-down choice of a costing looks up a number here; the rate master is the source of truth for all of them.",
      "The upcharges (print method, dobby, weft, rate card quantity) are rupees a metre on the price and are not marked up.",
      h("p", {}, "Basis says where each number came from. ", h("span", { class: "tag warn" }, "⚠ Placeholder"), " marks a starting guess with no data behind it; a costing warns whenever one is used.")],
      RPRates.picker(() => card.reopen())), card];
  });
})();
