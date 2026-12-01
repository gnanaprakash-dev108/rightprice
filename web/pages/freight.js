/* Prices > Freight rates (GP, 1 Dec 2026): prices paid (invoice prices) include freight and exclude GST, so a price paid
   is set against should-cost plus the freight of its lane, from the mill's factory (its SAP supplier code, and a factory
   location where one code serves several) to the receiving plant, in rupees a kilo (a fabric's a metre: its kilos a metre
   times it). Every lane seen in the bulk purchases is listed with its rate in force; a rate is added per row or from the
   template filled in Excel, never over an earlier one (each purchase takes the rate in force on its order date). Entering a
   rate is a rates editor's or an admin's action. */
(function () {
  "use strict";
  const { h, fmt, day, getJSON, postJSON, toast, dataTable, pageHead, can } = RP.kit;

  RP.page("freight", { title: "Freight rates", section: "Prices" }, async (arg, ctx) => {
    let d;
    try { d = await getJSON("/api/freight-rates"); }
    catch (e) { return [...pageHead("Freight rates", "Freight by lane, in rupees a kilo."), h("div", { class: "notice" }, e.message)]; }
    const edit = can("do:edit_rates");
    const set = d.lanes.filter(x => x.rate !== null && x.rate !== undefined).length;
    const rateBox = x => {
      const inp = h("input", { type: "number", min: "0", step: "0.01", inputmode: "decimal", style: "width:90px", "aria-label": `Rs per kg, ${x.mill} to ${x.plant}`, value: x.rate ?? "" });
      const go = h("button", { type: "button", class: "btn small", onclick: async () => {
        try {
          const r = await postJSON("/api/freight-rates", { supplier_code: x.supplier_code, mill_group: x.mill_group, location: x.location, plant: x.plant, rs_per_kg: inp.value });
          if (!r.ok) throw new Error((await r.json()).detail || r.statusText);
          toast(`Freight Rs ${fmt(+inp.value, 2)} a kg from ${x.mill} to ${x.plant}, from today: every comparison of its prices paid follows`); ctx.reload();
        } catch (e) { toast(e.message, false); }
      } }, "Save");
      return h("span", { class: "nw" }, inp, " ", go);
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
    const heads = ["Mill", "Supplier code", "Factory location", "Receiving plant", "Lines", "Metres", "Last ordered", "Rs per kg in force", "From", "Found by", ...(edit ? ["New rate (from today)"] : [])];
    const num = new Set([4, 5, 7]);
    const lanes = d.lanes.length ? h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Freight lanes seen in the bulk purchases" },
      h("table", { class: "freight-lanes" }, h("thead", {}, h("tr", {}, heads.map((t, i) => h("th", { class: num.has(i) ? "n" : null }, t)))),
        h("tbody", {}, d.lanes.map(x => h("tr", {}, [x.mill, x.supplier_code, edit ? locBox(x) : x.location, x.plant || "(not known)", fmt(x.lines, 0), fmt(x.metres, 0), day(x.last),
          x.rate === null || x.rate === undefined ? "not set" : fmt(x.rate, 2), x.valid_from ? day(x.valid_from) : "", x.how || "", ...(edit ? [x.plant ? rateBox(x) : ""] : [])]
          .map((v, i) => h("td", { class: num.has(i) ? "n" : null }, v)))))))
      : h("p", { class: "empty" }, "No bulk purchase is in the history yet: its lanes show here once a purchase file is read.");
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
      } }, h("h3", {}, "Fill the template in Excel and bring it back"),
        h("p", { class: "sub" }, "The template lists every lane seen in the bulk purchases, Rs per kg blank. Fill Rs per kg (0 or more) and the day it holds from (blank: today); add a row for another factory location of a supplier code, or clear the code to give a whole mill group's rate. Each row is checked: a number of 0 or more, a lane of the purchases, a date; the others are listed."),
        h("div", { class: "fields", style: "grid-template-columns:repeat(auto-fit,minmax(200px,1fr));align-items:end" },
          h("a", { class: "btn line", href: "/api/freight-rates/template", download: "" }, "Download the template (Excel)"), input, h("button", { class: "btn primary", type: "submit" }, "Bring in the rates")), msg);
    };
    return [...pageHead("Freight rates", `Prices paid include freight and exclude GST: each is set against should-cost plus its lane's freight. ${set} of ${d.lanes.length} lanes have a rate.`,
        d.rule),
      h("div", { class: d.set ? "notice info" : "notice warn" }, d.words),
      h("div", { class: "card" }, h("div", { class: "card-head" }, h("h2", {}, "Lanes of the bulk purchases"), h("span", { class: "sub" }, "mill factory to receiving plant; the rate in force today")), lanes),
      edit ? upload() : h("p", { class: "sub" }, "A rates editor or an admin enters the rates."),
      d.rates.length ? h("details", { class: "card" }, h("summary", {}, `Every rate entered (${d.rates.length}), newest first: none is ever overwritten`),
        dataTable({ columns: ["Mill group", "Supplier code", "Location", "Plant", "Rs per kg", "From", "Note", "By", "On"],
          rows: d.rates.map(r => [r.mill_group, r.supplier_code || "(the whole mill group)", r.location || "(any)", r.plant, fmt(r.rs_per_kg, 2), day(r.valid_from), r.note, r.updated_by, day(r.updated_at)]) },
          { label: "Every freight rate entered" })) : null];
  });
})();
