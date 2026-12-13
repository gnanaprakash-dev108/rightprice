/* Market prices > Exchange rates > Bring in exchange rates (FE-Market-FXIn; IA v3 part D6): "Bring in a table of rates" and
   "Enter a rate", moved as they were from the Exchange rates page (web/pages/fx.js). A rates editor's or an admin's
   (do:edit_rates, part D8); POST /api/fx-rates/import and POST /api/fx-rates (BE-Rates) as before; GET /api/fx-rates for the
   sources a rate may name. Once entered, Exchange rates opens with it. */
(function () {
  "use strict";
  const { $, h, fmt, getJSON, postJSON, toast } = RP.kit;
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const monthWords = ym => `${MON[+String(ym).slice(5, 7) - 1]} ${String(ym).slice(0, 4)}`;

  RP.page("fx-in", { title: "Bring in exchange rates", section: "Prices", v3: true }, async (arg, ctx) => {
    const d = await getJSON("/api/fx-rates");
    ctx.info("Rupees per unit of a currency for a month: the RBI (FBIL) reference rate by default; the rate actually paid, where entered, holds for that month (the RBI rate kept, marked replaced).",
      "A table of rates: a .csv or .xlsx with one rate per row: the month (written year first, as 2026-10 for Oct 2026), currency, rate or rate_inr (rupees per unit), and its source (a source column, or days or method for RBI's monthly average), and a note or source_url. Every row is checked first: nothing is entered unless all read.");
    return [h("div", { class: "fxin-page" }, rateForm(d), importForm())];
  });

  // a table of rates brought in as it is: the RBI monthly averages (month, currency, rate_inr, method or days, source_url)
  function importForm() {
    const input = h("input", { type: "file", id: "fx-file", accept: ".csv,.xlsx", "aria-label": "Table of exchange rates" });
    const msg = h("div", { "aria-live": "polite" });
    return h("form", { class: "card", onsubmit: async e => {
      e.preventDefault();
      if (!input.files.length) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, "Choose the table of rates first.")); return; }
      const fd = new FormData(); fd.append("file", input.files[0]);
      try {
        const r = await fetch("/api/fx-rates/import", { method: "POST", body: fd });
        const b = await r.json();
        if (!r.ok) throw new Error(b.detail || r.statusText);
        toast(`${b.entered} ${b.entered === 1 ? "row" : "rows"} read: ${b.in_force} ${b.in_force === 1 ? "rate" : "rates"} in force (${b.currencies.join(", ")}, ${monthWords(b.months[0])} to ${monthWords(b.months[b.months.length - 1])})` +
          (b.entered > b.in_force ? `; ${b.entered - b.in_force} kept, not in force` + (b.repeated_in_file ? ` (${b.repeated_in_file} repeat a month of the same file: the later row holds)` : " (a rate paid holds for its month)") : "")); location.hash = "#fx";
      } catch (err) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, err.message)); }
    } }, h("h2", {}, "Bring in a table of rates"),
      h("p", { class: "sub" }, "A .csv or .xlsx, one rate per row; nothing is entered unless every row reads."),
      h("div", { class: "fields fx-in-file" }, input, h("wa-button", { variant: "brand", type: "submit" }, "Bring in the rates")), msg);
  }

  function rateForm(d) {
    // a Web Awesome control named by its label attribute too (a label for= outside does not reach the input inside it)
    const f = (id, label, el) => { if (el.localName.startsWith("wa-")) el.setAttribute("label", label); return h("div", { class: "field" }, h("label", { for: id }, label), el); };
    const msg = h("div", { "aria-live": "polite" });
    // the new look (13 Dec 2026): Web Awesome's boxes, select and button. No source: the select cleared (it shows "No source (a
    // Placeholder)"; Web Awesome has no empty option); the first source picked at first, as before
    const src = h("wa-select", { id: "fx-source", value: d.sources[0] || null, placeholder: "No source (a Placeholder)", "with-clear": true }, d.sources.map(s => h("wa-option", { value: s }, s)));
    // the value attribute only until Web Awesome has defined the select: once defined, a cleared select (null) is no source
    const srcOf = () => customElements.get(src.localName) && src.isConnected ? (src.value ?? "") : (src.getAttribute("value") || "");
    return h("form", { class: "card", onsubmit: async e => {
      e.preventDefault();
      try {
        const r = await (await postJSON("/api/fx-rates", { currency: $("#fx-cur").value, month: $("#fx-month").value, rate: $("#fx-rate").value, source: srcOf(), note: $("#fx-note").value || "" })).json();
        toast(`Rate entered: ${r.currency} ${monthWords(r.month)} Rs ${fmt(r.rate, 4)}` + (r.in_force ? "" : " (kept: the rate paid holds for that month)")); location.hash = "#fx";
      } catch (err) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, err.message)); }
    } }, h("h2", {}, "Enter a rate"),
      h("div", { class: "fields fx-in-fields" },
        f("fx-cur", "Currency", h("wa-input", { id: "fx-cur", type: "text", maxlength: "3", required: true, placeholder: "USD" })),
        f("fx-month", "Month", h("input", { id: "fx-month", type: "month", required: true })),
        f("fx-rate", "Rupees per unit", h("wa-input", { id: "fx-rate", type: "number", min: "0.01", step: "any", required: true })),
        f("fx-source", "Source", src),
        f("fx-note", "Where the figure is from", h("wa-input", { id: "fx-note", type: "text", placeholder: "RBI circular, bank advice ..." })),
        h("wa-button", { variant: "brand", type: "submit" }, "Enter the rate")), msg);
  }
})();
