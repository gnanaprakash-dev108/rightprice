/* Rates and settings > Calculation settings: shrinkage, reed space factor, mill tiers, order size slabs, supplier benchmarks.
   #settings/<sheet> opens on that table. Below them, Right cost's "Tool unsure" thresholds (GP, 30 Nov 2026: "keep all as
   in setting"): settings of the app, not rates (rules/app_settings.py), changed by an admin or a rates editor. */
(function () {
  "use strict";
  const { h, fill, getJSON, postJSON, toast, can } = RP.kit;
  const page = RP.kit.tabbed("Settings", "Calculation settings, mill tiers and order size slabs. Should-cost is ex-mill; a price paid (with freight, without GST) is set against it plus the freight of its lane (Rates and settings > Freight charges). The arithmetic is that of the first costing workbook, corrected.",
    ["Settings", "Mill_Tier", "Order_Slab", "Supplier_Benchmarks"]);
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const when = iso => { const d = new Date(iso); return isNaN(d) ? String(iso || "") : `${d.getDate()} ${MON[d.getMonth()]} ${d.getFullYear()} at ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`; };
  const LABEL = { trust_group_far: "Fab group always paid far more: times the should-cost", trust_group_orders: "... on at least this many orders",
    trust_gap_pct: "Few purchases behind a large gap: % above should-cost", trust_gap_purchases: "... with fewer than this many purchases",
    above_min_pct: "Priced well above its Fab group: at least this % above", above_min_rs: "... and at least this many rupees a metre above",
    outlier_far: "A price paid looks implausible: this many times its group's median" };

  async function trustCard() {
    const box = h("div", { class: "card", id: "trust-settings" });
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
      fill(box, h("div", { class: "card-head" }, h("h2", {}, "Right cost: when the tool says “Tool unsure”")),
        h("p", { class: "sub" }, "A row the tool is unsure of says why on Right cost, and its rupees are kept apart from the firm figures (supplier pages, the Suppliers tab, the Dashboard). These two Fab group rules are settings; the others (placeholder rates, a fabric type the tool fits poorly, a quote far below should-cost) follow the brief. No costing number or rate changes with them."),
        h("div", { class: "table-wrap" }, h("table", { class: "edit" }, h("thead", {}, h("tr", {}, ["Setting", "Value", "Default", "Last changed"].map(t => h("th", { scope: "col" }, t)))), h("tbody", {}, rows))),
        msg, edit ? h("div", { class: "row-actions" }, save) : h("p", { class: "sub" }, "Only an admin or a rates editor may change these."),
        d.log.length ? h("details", {}, h("summary", {}, `Changes (${d.log.length})`), h("ul", {}, d.log.map(e => h("li", {}, `${when(e.at)}, ${e.by || "not signed in"}: ${LABEL[e.name] || e.name} ${e.old === null ? "set" : "from " + e.old} to ${e.new}`)))) : null);
    };
    try { draw(await getJSON("/api/app-settings")); } catch (e) { fill(box, h("div", { class: "notice err" }, "The Right cost settings could not be read: " + e.message)); }
    return box;
  }
  // Create cost checks (weave merge suggestions, Create cost's limits): its own page, for an admin or a rates editor
  const more = () => can("do:edit_rates") ? h("div", { class: "card cc-link" }, h("h2", {}, "Create cost checks"),
    h("p", { class: "sub", style: "margin:4px 0 8px" }, "Weave names that look alike (merge or keep separate), and the range each figure typed in Create cost may take."),
    h("a", { class: "btn", href: "#cost-checks" }, "Open Create cost checks")) : null;
  RP.page("settings", { title: "Calculation settings", section: "Prices" }, async want => [...await page(want), await trustCard(), more()].filter(Boolean));
})();
