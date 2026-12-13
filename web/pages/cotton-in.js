/* Market prices > Cotton prices > Bring in prices (FE-Market-CottonIn; IA v3 part D5): the form to add a Shankar-6 price,
   moved as it was from the Cotton prices page (web/pages/cotton.js). A rates editor's or an admin's (do:edit_rates, part
   D8); POST /api/cotton, the rate master's cotton prices (BE-Rates) as before. Once added, Cotton prices opens with it. */
(function () {
  "use strict";
  const { $, h, postJSON, toast } = RP.kit;

  RP.page("cotton-in", { title: "Bring in prices", section: "Prices", v3: true }, async (arg, ctx) => {
    ctx.info("A Shankar-6 price in rupees per candy (355.6 kg of lint), the date it is for and where it is from. It is added to the cotton price history; no yarn rate changes with it.");
    // the new look (13 Dec 2026): Web Awesome's boxes and button; Enter in a box adds the price, as before
    const f = (id, label, attrs) => h("div", { class: "field" }, h("label", { for: id }, label), h("wa-input", Object.assign({ id, label }, attrs)));
    const msg = h("div", { "aria-live": "polite" });
    return [h("form", { class: "card cotin-page", onsubmit: async e => {
      e.preventDefault();
      if (!$("#cot-date").value) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, "Type the date as dd/mm/yyyy (23/11/2026), or choose it on the calendar.")); return; }
      try { await postJSON("/api/cotton", { date: $("#cot-date").value, price: $("#cot-price").value, source: $("#cot-source").value }); toast("Cotton price added"); location.hash = "#cotton"; }
      catch (err) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, err.message)); }
    } }, h("h2", {}, "Add a cotton price"),
      h("div", { class: "fields cot-in-fields" },
        h("div", { class: "field" }, h("label", {}, "Date"), RP.kit.dateBox({ id: "cot-date", label: "Date (dd/mm/yyyy)", value: RP.kit.todayIso() })), f("cot-price", "Shankar-6, Rs per candy", { type: "number", min: "1", step: "any", required: true }), f("cot-source", "Source", { type: "text", placeholder: "Where the price is from" }),
        h("wa-button", { variant: "brand", type: "submit" }, "Add price")), msg)];
  });
})();
