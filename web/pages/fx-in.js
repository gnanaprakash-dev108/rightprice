/* Market prices > Exchange rates > Bring in exchange rates (FE-Market-FXIn). GP, 17 Dec 2026 ("Market prices like a trading
   app", picture 3): rates are fetched, never typed. Card "Fetch every day": the three switches (Fetch USD and EUR every working
   day; 7 AM notification: USD and EUR; 1:31 PM notification: USD and EUR, GP 18 Dec 2026), the source, the fetch time, the last fetch, Fetch now and Upload a file (an Admin's:
   do:edit_rates, as the page itself: web/access.js). Upload a file opens the two earlier forms (IA v3 part D6: "Bring in a table of
   rates" and "Enter a rate"), kept for old months. Card "Last 7 fetches": Date, USD, EUR, Status. GET /api/fx-daily,
   POST /api/fx-daily/settings and /api/fx-daily/fetch (rules/fx_daily.py); GET /api/fx-rates, POST /api/fx-rates and
   /api/fx-rates/import as before. One column on a phone. */
(function () {
  "use strict";
  const { $, h, fmt, when, getJSON, postJSON, toast, can } = RP.kit;
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const monthWords = ym => `${MON[+String(ym).slice(5, 7) - 1]} ${String(ym).slice(0, 4)}`;
  const good = f => f && f.ok && f.status === "OK";

  RP.page("fx-in", { title: "Bring in exchange rates", section: "Prices", v3: true }, async (arg, ctx) => {
    const [d, dd] = await Promise.all([getJSON("/api/fx-rates"), getJSON("/api/fx-daily")]);
    ctx.info("USD and EUR are fetched every working day from FBIL (the RBI reference rate), from 1:30 PM India time and again at 6:30 AM to catch up; when FBIL cannot be read, ECB's rate is kept instead, marked as a backup, until FBIL's comes. Each month's rate is the average of its daily FBIL rates; a rate paid, where entered, holds for its month. Upload a file is for old months.",
      "A table of rates: a .csv or .xlsx with one rate per row: the month (written year first, as 2026-10 for Oct 2026), currency, rate or rate_inr (rupees per unit), and its source (a source column, or days or method for RBI's monthly average), and a note or source_url. Every row is checked first: nothing is entered unless all read.");
    const admin = can("do:edit_rates");
    const forms = h("div", { class: "fxin-forms", hidden: true }, rateForm(d), importForm());
    return [h("div", { class: "fxin-page" }, h("div", { class: "fxin-cols" }, fetchCard(dd, admin, forms, ctx), lastCard(dd)), admin ? forms : null)];
  });

  function fetchCard(dd, admin, forms, ctx) {
    const msg = h("div", { "aria-live": "polite" });
    const sw = (key) => h("wa-switch", { class: "fxin-switch", "data-fx-switch": key, checked: dd.settings[key] || null, disabled: !admin || null,
      onchange: async e => {
        const box = e.currentTarget;
        try { const r = await (await postJSON("/api/fx-daily/settings", { [key]: box.checked })).json(); toast(`${dd.labels[key]}: ${r.settings[key] ? "on" : "off"}`); }
        catch (err) { box.checked = !box.checked; msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, err.message)); }
      } }, h("span", { class: "visually-hidden" }, dd.labels[key]));
    const row = (label, value, cls) => h("div", { class: "fxin-row" }, h("span", {}, label), h("span", { class: "fxin-v " + (cls || "") }, value));
    const f = dd.last_fetch;
    const lastWords = f ? `${when(f.at)} · ${f.status}` : "Not fetched yet";
    const busy = h("wa-button", { variant: "brand", "data-fx": "fetch-now", onclick: async e => {
      const b = e.currentTarget; b.loading = true; b.disabled = true;
      try { const r = await (await postJSON("/api/fx-daily/fetch", {})).json(); toast(`Fetched: ${r.status}` + (r.usd ? ` · USD Rs ${fmt(r.usd, 2)}` : "") + (r.eur ? ` · EUR Rs ${fmt(r.eur, 2)}` : "")); ctx.reload(); }
      catch (err) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, err.message)); }
      finally { b.loading = false; b.disabled = false; }
    } }, "Fetch now");
    const upload = h("wa-button", { variant: "neutral", appearance: "outlined", "data-fx": "upload", "aria-expanded": "false", onclick: e => {
      forms.hidden = !forms.hidden; e.currentTarget.setAttribute("aria-expanded", String(!forms.hidden));
      if (!forms.hidden) forms.scrollIntoView({ behavior: "smooth", block: "start" });
    } }, "Upload a file");
    return h("div", { class: "card fxin-fetch" }, h("h2", {}, "Fetch every day"),
      h("div", { class: "fxin-rows" },
        row(dd.labels.fetch, sw("fetch")),
        row("Source", dd.source),
        row("Fetch time", dd.fetch_time),
        row(dd.labels.notify, sw("notify")),
        row(dd.labels.fx_notify, sw("fx_notify")),
        row("Last fetch", lastWords, f ? (good(f) ? "fx-ok" : "fx-bad") : "")),
      admin ? h("div", { class: "fxin-actions" }, busy, upload) : null, msg);
  }

  function lastCard(dd) {
    const rows = dd.fetches;
    return h("div", { class: "card fxin-last" }, h("h2", {}, "Last 7 fetches"),
      rows.length ? h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Last 7 fetches" },
        h("table", {}, h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Date"), h("th", { class: "n", scope: "col" }, "USD"), h("th", { class: "n", scope: "col" }, "EUR"), h("th", { scope: "col" }, "Status"))),
          h("tbody", {}, rows.map(f => h("tr", {}, h("td", {}, when(f.at)), h("td", { class: "n" }, f.usd === null ? "—" : fmt(f.usd, 2)), h("td", { class: "n" }, f.eur === null ? "—" : fmt(f.eur, 2)),
            h("td", { class: good(f) ? "fx-ok" : "fx-bad", title: f.trigger + ((f.by_name || f.by) ? ` · ${f.by_name || f.by}` : "") }, f.status))))))
        : h("p", { class: "empty" }, "No fetch yet."));
  }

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
