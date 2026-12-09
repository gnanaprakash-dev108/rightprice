/* Rates and settings > Freight charges (GP, 1 Dec 2026): prices paid (invoice prices) include freight and exclude GST, so a price paid
   is set against should-cost plus the freight of its lane, from the mill's factory (its SAP supplier code, and a factory
   location where one code serves several) to the receiving plant, in rupees a kilo (a fabric's a metre: its kilos a metre
   times it). Every lane seen in the bulk purchases is listed with its rate in force; a rate is added per row or from the
   template filled in Excel, never over an earlier one (each purchase takes the rate in force on its order date). Entering a
   rate is a rates editor's or an admin's action.
   IA v3 (part E4, E6): today's Freight rates page, renamed Freight charges; the Mill picker at the top right (Standard rates
   until the mill cards, part F); its explanations behind the ⓘ (CLAUDE.md rule 5). Screens only: no rate changes. */
(function () {
  "use strict";
  const { h, fmt, day, getJSON, postJSON, toast, dataTable, can } = RP.kit;

  // IA v3 part F4 (GP's answers 29 to 32): the picker lists every mill with a lane (its pick kept apart from the Rate card's,
  // as these are mills of the purchases, not mills with a card); a mill picked shows its lanes and rates only; Standard rates
  // show every lane and Standard's default Rs per kg (dated, with its history; empty at first: freight then works as before)
  const PICK = "rp-rates-freight-mill";
  RP.page("freight", { title: "Freight charges", section: "Rates and settings" }, async (arg, ctx) => {
    // (phones: the boxes 44 px tall, web/rightcost.css .freight-lanes)
    let d;
    const read = m => getJSON("/api/freight-rates" + (m ? "?mill=" + encodeURIComponent(m) : ""));
    try {
      d = await read(RPRates.mill(PICK));
      if (d.mill && !d.mills.some(x => x.key === d.mill)) { RPRates.setMill("", PICK); d = await read(""); }        // a mill with no lane now
    }
    catch (e) { return [h("div", { class: "notice" }, e.message)]; }
    const edit = can("do:edit_rates");
    const picked = d.mill ? (d.mills.find(x => x.key === d.mill) || {}).name : null;
    const picker = RPRates.picker(() => ctx.reload(), { store: PICK, add: null, note: "every lane",
      list: async () => d.mills.map(x => ({ key: x.key, name: x.name, note: "its lanes" })) });
    const set = d.lanes.filter(x => x.rate !== null && x.rate !== undefined).length;
    const rateBox = x => {
      const inp = h("input", { type: "number", min: "0", step: "0.01", inputmode: "decimal", style: "width:90px", "aria-label": `Rs per kg, ${x.mill} to ${x.plant}`, value: x.rate ?? "" });
      // the day it holds from: blank is today; a lane's first rate also covers the invoices before it (GP, 2 Dec 2026)
      const from = h("input", { type: "date", style: "width:140px", "aria-label": `Valid from (blank: today), ${x.mill} to ${x.plant}`, title: "Valid from (blank: today)" });
      const go = h("button", { type: "button", class: "btn small", onclick: async () => {
        if (inp.value === "") { toast("Type the rate in Rs a kg (0 is a rate: no freight on this lane)", false); return; }
        try {
          const r = await postJSON("/api/freight-rates", { supplier_code: x.supplier_code, mill_group: x.mill_group, location: x.location, plant: x.plant, rs_per_kg: inp.value, valid_from: from.value });
          if (!r.ok) throw new Error((await r.json()).detail || r.statusText);
          toast(`Freight Rs ${fmt(+inp.value, 2)} a kg from ${x.mill} to ${x.plant}, from ${from.value ? day(from.value) : "today"}: every comparison of its prices paid follows`); ctx.reload();
        } catch (e) { toast(e.message, false); }
      } }, "Save");
      return h("span", { class: "nw" }, inp, " ", from, " ", go);
    };
    const locBox = x => {
      if (!x.supplier_code) return x.location || "";
      const inp = h("input", { type: "text", style: "width:120px", "aria-label": `Factory location of supplier ${x.supplier_code}`, value: x.location || "" });
      return h("span", { class: "nw" }, inp, " ", h("button", { type: "button", class: "btn small", onclick: async () => {
        try { const r = await postJSON("/api/freight-rates/location", { supplier_code: x.supplier_code, location: inp.value }); if (!r.ok) throw new Error((await r.json()).detail || r.statusText); toast(`Supplier ${x.supplier_code}: location ${inp.value || "none"}`); ctx.reload(); }
        catch (e) { toast(e.message, false); }
      } }, "Save"));
    };
    // the standard list's look (a table in its own scrolling box); a row's boxes for an editor
    // the rate and its box first (never cut off at the right edge), then the lane's purchases; a plant named "Plant F012", so
    // it is never taken for a Fab group code (the cold review of 2 Dec 2026)
    const per = d.period ? `${day(d.period.from)} to ${day(d.period.to)}` : "the last 12 months";
    const heads = ["Mill", "Supplier code", "Receiving plant", "Rs per kg in force", ...(edit ? ["New rate: Rs a kg, valid from (blank: today)"] : []), "From", "Found by", "Factory location",
      `Lines, ${per}`, `Metres, ${per}`, "Last ordered"];
    const off = edit ? 1 : 0, num = new Set([3, 8 + off, 9 + off]);
    const lanes = d.lanes.length ? h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Freight lanes seen in the bulk purchases" },
      h("table", { class: "freight-lanes" }, h("thead", {}, h("tr", {}, heads.map((t, i) => h("th", { class: num.has(i) ? "n" : null }, t)))),
        h("tbody", {}, d.lanes.map(x => h("tr", {}, [millName(x.mill), x.supplier_code, x.plant ? "Plant " + x.plant : "(not known)",
          x.rate === null || x.rate === undefined ? "not set" : fmt(x.rate, 2), ...(edit ? [x.plant ? rateBox(x) : ""] : []), x.valid_from ? day(x.valid_from) : "", x.how || "",
          edit ? locBox(x) : x.location, fmt(x.lines, 0), fmt(x.metres, 0), day(x.last)]
          .map((v, i) => h("td", { class: num.has(i) ? "n" : null }, v)))))))
      : h("p", { class: "empty" }, "No bulk purchase is in the history yet: its lanes show here once a purchase file is read.");
    // Standard rates' default Rs per kg (F4): one line, the rate in force and since when (or not set), an editor's boxes, its history
    const defaultLine = () => {
      const df = d.default, has = df.rate !== null && df.rate !== undefined;
      const inp = h("input", { type: "number", min: "0", step: "0.01", inputmode: "decimal", style: "width:90px", "aria-label": "Default Rs per kg" });
      const from = h("input", { type: "date", style: "width:140px", "aria-label": "Default valid from (blank: today)", title: "Valid from (blank: today)" });
      const go = h("button", { type: "button", class: "btn small", onclick: async () => {
        if (inp.value === "") { toast("Type the default in Rs a kg (0 is a rate: no freight where a lane has none)", false); return; }
        try {
          const r = await postJSON("/api/freight-rates/default", { rs_per_kg: inp.value, valid_from: from.value });
          if (!r.ok) throw new Error((await r.json()).detail || r.statusText);
          toast(`Default freight Rs ${fmt(+inp.value, 2)} a kg from ${from.value ? day(from.value) : "today"}, for every line whose lane has no rate of its own`); ctx.reload();
        } catch (e) { toast(e.message, false); }
      } }, "Save");
      return h("div", { class: "card fr-default", "data-default": has ? String(df.rate) : "" },
        h("div", { class: "fr-defrow" }, h("h2", { class: "rs-th" }, "Default Rs per kg", RPRates.info("the default", df.words)),
          h("span", { class: "fr-defnow" }, has ? h("b", {}, `Rs ${fmt(df.rate, 2)} a kg`) : h("span", { class: "muted" }, "Not set"),
            has ? ` from ${day(df.valid_from)}` : ": a lane with no rate has no freight, as before"),
          edit ? h("span", { class: "nw fr-defedit" }, inp, " ", from, " ", go) : null),
        df.history.length ? h("details", { class: "howfold" }, h("summary", {}, `Every default entered (${df.history.length}), newest first`),
          dataTable({ columns: ["Rs per kg", "From", "Note", "By", "On"], rows: df.history.map(r => [fmt(r.rs_per_kg, 2), day(r.valid_from), r.note || "", r.updated_by || "", day(r.updated_at)]) },
            { label: "Every default freight rate entered" })) : null);
    };
    const upload = () => {
      const input = h("input", { type: "file", accept: ".xlsx", "aria-label": "The freight rates template, filled in" });
      const msg = h("div", { "aria-live": "polite" });
      return h("form", { class: "card", onsubmit: async e => {
        e.preventDefault();
        if (!input.files.length) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, "Choose the filled template first.")); return; }
        const fd = new FormData(); fd.append("file", input.files[0]);
        try {
          const r = await fetch("/api/freight-rates/upload", { method: "POST", body: fd }), b = await r.json();
          if (!r.ok) throw new Error(b.detail || r.statusText);
          toast(`${b.added} ${b.added === 1 ? "rate" : "rates"} added` + (b.rejected.length ? `; ${b.rejected.length} rows not taken (listed)` : ""));
          msg.replaceChildren(b.rejected.length ? h("div", { class: "notice warn" }, h("b", {}, "Not taken: "), b.rejected.map(x => `row ${x.row}: ${x.why}`).join("; ")) : "");
          if (!b.rejected.length) ctx.reload();
        } catch (err) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, err.message)); }
      } }, h("h3", { class: "rs-th" }, "Fill the template in Excel and bring it back", RPRates.info("the template", "The template lists every lane seen in the bulk purchases, Rs per kg blank. Fill Rs per kg (0 or more; 0 is a rate) and the day it holds from (blank: today; a lane's first rate also covers the invoices before it); add a row for another factory location of a supplier code, or clear the code to give a whole mill group's rate. Each row is checked: a number of 0 or more, a lane of the purchases, a date; the others are listed.")),
        h("div", { class: "fields", style: "grid-template-columns:repeat(auto-fit,minmax(200px,1fr));align-items:end" },
          h("a", { class: "btn line", href: "/api/freight-rates/template", download: "" }, "Download the template (Excel)"), input, h("button", { class: "btn primary", type: "submit" }, "Bring in the rates")), msg);
    };
    // the page's one line (a warning while no lane has a rate); the basis, and how a rate a kilo becomes rupees a metre, behind the ⓘ
    const lead = d.set ? `${set} of ${d.lanes.length} lanes have a rate.` : h("span", { class: "rs-warn" }, `No lane has a rate yet (0 of ${d.lanes.length}): until one is entered, a price paid's difference includes freight.`);
    return [RPRates.bar(lead, [d.set ? d.words : null, d.rule,
        "Prices paid include freight and exclude GST. A rate is in rupees a kilo; a fabric's freight a metre is that rate times its kilos a metre (GSM × finished width in metres ÷ 1000): 0.133 kg/m × Rs 6.00/kg = Rs 0.80/m, its own line of the cost break-up. A lane's first rate also covers the invoices before it.",
        d.default.words, edit ? null : "A rates editor or an admin enters the rates."], picker),
      d.mill ? null : defaultLine(),
      h("div", { class: "card" }, h("div", { class: "card-head" }, h("h2", {}, picked ? `${picked}'s lanes` : "Lanes of the bulk purchases"), h("span", { class: "sub" }, "mill factory to receiving plant; the rate in force today")), lanes),
      edit ? upload() : null,
      d.rates.length ? h("details", { class: "card" }, h("summary", {}, `Every rate entered (${d.rates.length}), newest first: none is ever overwritten`),
        dataTable({ columns: ["Mill group", "Supplier code", "Location", "Plant", "Rs per kg", "From", "Note", "By", "On"],
          rows: d.rates.map(r => [r.mill_group, r.supplier_code || "(the whole mill group)", r.location || "(any)", r.plant, fmt(r.rs_per_kg, 2), day(r.valid_from), r.note, r.updated_by, day(r.updated_at)]) },
          { label: "Every freight rate entered" })) : null];
  });
})();
