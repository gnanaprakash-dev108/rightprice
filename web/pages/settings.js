/* Rates and settings > Calculation settings (IA v3 part E5; GP, 9 Dec 2026): chips General (Settings) · Supplier cost
   ratios · Weave list · Content groups · Create cost checks (an admin's or a rates editor's: web/pages/costchecks.js, drawn
   in its chip) · Tool unsure. Mill tiers and Order size slabs moved to the Rate card. No Mill picker here (GP's answer 35:
   a mill's Finishing shrinkage is edited on its Rate card, Finishing chip). #settings/<chip or table> opens that chip; an
   old #rates/Weaves or #rates/Content_Groups opens its chip here (GP's answer 16). Tool unsure: Right cost's thresholds
   (GP, 30 Nov 2026: "keep all as in setting"), settings of the app, not rates (rules/app_settings.py), changed by an admin
   or a rates editor. Screens only: no rate, setting or rule changes. */
(function () {
  "use strict";
  const { h, fill, getJSON, postJSON, toast, can, savedLine } = RP.kit;
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const when = iso => { const d = new Date(iso); return isNaN(d) ? String(iso || "") : `${d.getDate()} ${MON[d.getMonth()]} ${d.getFullYear()} at ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`; };
  const LABEL = { trust_group_far: "Fab group always paid far more: times the should-cost", trust_group_orders: "... on at least this many orders",
    trust_gap_pct: "Few purchases behind a large gap: % above should-cost", trust_gap_purchases: "... with fewer than this many purchases",
    above_min_pct: "Priced well above its Fab group: at least this % above", above_min_rs: "... and at least this many rupees a metre above",
    outlier_far: "A price paid looks implausible: this many times its group's median" };

  async function trustCard() {
    const box = h("div", { class: "rs-trust", id: "trust-settings" });          // inside the chip's card (web/pages/settings.css)
    const draw = d => {
      const edit = can("do:edit_rates"), inputs = {};
      const rows = d.settings.map(s => {
        const inp = h("input", { class: "cell n", type: "number", step: s.integer ? "1" : "any", min: String(s.min), max: String(s.max), value: String(s.value), "aria-label": LABEL[s.name] || s.name, disabled: !edit || null, "data-name": s.name });
        inputs[s.name] = inp;
        return h("tr", {}, h("td", {}, h("b", {}, LABEL[s.name] || s.name), h("div", { class: "sub" }, s.what)), h("td", {}, inp, " ", s.unit),
          h("td", {}, String(s.default)), h("td", {}, s.at ? `${s.by || "not signed in"}, ${when(s.at)}` : "never changed (the default)"));
      });
      const msg = h("div", { "aria-live": "polite" });
      const save = edit ? h("button", { class: "btn primary", type: "button", onclick: async () => {
        const values = {}; for (const [k, inp] of Object.entries(inputs)) values[k] = inp.value;
        save.disabled = true;
        try { const got = await (await postJSON("/api/app-settings", { values })).json(); toast("Saved: the verdicts follow these from now on (the purchases are costed again in the background)"); draw(got); }
        catch (e) { fill(msg, h("div", { class: "notice err", role: "alert" }, e.message)); save.disabled = false; }
      } }, "Save") : null;
      fill(box, h("div", { class: "card-head" }, h("h2", { class: "rs-th" }, "Right cost: when the tool says “Tool unsure”",
          RPRates.info("Tool unsure", "A row the tool is unsure of says why on Right cost, and its rupees are kept apart from the firm figures (supplier pages, the Suppliers tab, the Dashboard). These Fab group rules are settings; the others (placeholder rates, a fabric type the tool fits poorly, a quote far below should-cost) follow the brief. No costing number or rate changes with them.",
            edit ? null : "An admin or a rates editor changes these."))),
        h("div", { class: "table-wrap" }, h("table", { class: "edit" }, h("thead", {}, h("tr", {}, ["Setting", "Value", "Default", "Last changed"].map(t => h("th", { scope: "col" }, t)))), h("tbody", {}, rows))),
        msg, edit ? h("div", { class: "row-actions" }, save) : null,
        d.log.length ? h("details", {}, h("summary", {}, `Changes (${d.log.length})`), h("ul", {}, d.log.map(e => h("li", {}, `${when(e.at)}, ${e.by || "not signed in"}: ${LABEL[e.name] || e.name} ${e.old === null ? "set" : "from " + e.old} to ${e.new}`)))) : null);
    };
    try { draw(await getJSON("/api/app-settings")); } catch (e) { fill(box, h("div", { class: "notice err" }, "The Right cost settings could not be read: " + e.message)); }
    return box;
  }

  const CHIPS = [
    { id: "general", label: "General", sheets: ["Settings"] },
    { id: "supplier-ratios", label: "Supplier cost ratios", sheets: ["Supplier_Benchmarks"] },
    { id: "weaves", label: "Weave list", sheets: ["Weaves"] },
    { id: "content-groups", label: "Content groups", sheets: ["Content_Groups"] },
    // weave merge suggestions and Create cost's limits: a page of its own (FE-Rates-CostChecks), drawn in this chip
    { id: "checks", label: "Create cost checks", need: "do:edit_rates", draw: () => { const b = h("div", { class: "rs-sub" }); RP.show("cost-checks", "", b); return b; } },
    { id: "unsure", label: "Tool unsure", draw: () => trustCard() },
  ];
  RP.page("settings", { title: "Calculation settings", section: "Rates and settings", v3: true }, async want => {
    const saved = h("div", { class: "ratesaved rs-saved", "aria-live": "polite" });
    const card = await RPRates.chips({ page: "settings", label: "Calculation settings", chips: CHIPS, want, saved });
    savedLine(saved, () => card.reopen());
    return [RPRates.bar(saved, ["The costing's own settings (finishing shrinkage, reed space, the yarn weight constant, how PPI and overhead are read), the supplier cost ratios, the weave list and the content groups.",
      "Should-cost is ex-mill; a price paid (with freight, without GST) is set against it plus the freight of its lane (Rates and settings › Freight charges). The arithmetic is that of the first costing workbook, corrected."]), card];
  });
})();
