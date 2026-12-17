/* Rates and settings > Freight charges (GP, 1 Dec 2026; Dec 11 part F, GP, 11-12 Dec 2026; picture 08): prices paid
   (invoice prices) include freight and exclude GST, so a price paid is set against should-cost plus the freight of its lane,
   from the mill's factory (its SAP supplier code, and a factory location where one code serves several) to the receiving
   plant, in rupees a kilo. One sheet for every mill (F1): on the left the lanes of the bulk purchases, most metres first,
   with Factory location, Rs/kg and From as boxes (From blank: today) and a search box; a lane with no rate of its own says
   "Default" in grey when a Default is set (F2). On the right, one under the other: the Default Rs/kg, the Excel template
   (Download, Bring in, as before) and the History of every rate entered (F3). Editing, Save, Undo changes, the keys and
   leaving with changes as on the Rate card (F4: the engine of web/pages/rates-shared.js); no source line, no + Row, no
   Versions. A factory location is kept per supplier code: typed on one lane, it fills every lane of that code at once
   (GP's answer 3a). One Save: POST /api/freight-rates/batch (a rate is never written over an earlier one). */
(function () {
  "use strict";
  const { h, fill, fmt, day, getJSON, postJSON, toast, can, when } = RP.kit;
  const MON = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, sept: 9, oct: 10, nov: 11, dec: 12 };
  // a typed day as the server takes it (YYYY-MM-DD): "15/06/2026", "15/6/26", "15 Jun 26", "15 Jun 2026" or ISO; blank: today
  function isoOf(t) {
    t = String(t || "").trim();
    if (!t || /^today$/i.test(t)) return "";
    let m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(t); if (m) return t;
    let d, mo, y;
    if ((m = /^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2}|\d{4})$/.exec(t))) [d, mo, y] = [+m[1], +m[2], +m[3]];
    else if ((m = /^(\d{1,2})\s+([A-Za-z]{3,4})\w*\s+(\d{2}|\d{4})$/.exec(t)) && MON[m[2].toLowerCase()]) [d, mo, y] = [+m[1], MON[m[2].toLowerCase()], +m[3]];
    else return null;
    if (y < 100) y += 2000;
    const dt = new Date(Date.UTC(y, mo - 1, d));
    return dt.getUTCDate() === d && dt.getUTCMonth() === mo - 1 ? `${y}-${String(mo).padStart(2, "0")}-${String(d).padStart(2, "0")}` : null;
  }
  const COLS = ["Mill", "Supplier code", "Factory location", "Plant", "Rs/kg", "From"];

  RP.page("freight", { title: "Freight charges", section: "Rates and settings" }, async (arg, ctx) => {
    let d;
    try { d = await getJSON("/api/freight-rates"); } catch (e) { return [h("div", { class: "notice" }, e.message)]; }
    const edit = can("do:edit_rates");
    const s = RPRates.sheet({ edit });
    // a lane's own rate only: a lane read on the Default (how "Standard's default") shows an empty box and the Default tag
    const hasRate = x => x.rate !== null && x.rate !== undefined && !/default/i.test(x.how || "");
    s.table("Lanes", { label: "Lanes", columns: COLS, keys: ["Mill", "Supplier code", "Plant"], numeric: ["Rs/kg"],
      rows: d.lanes.map(x => [x.mill, x.supplier_code || "", x.location || "", x.plant ? "Plant " + x.plant : "(not known)", hasRate(x) ? x.rate : null, hasRate(x) && x.valid_from ? day(x.valid_from) : ""]) });
    const df = d.default, dfHas = df.rate !== null && df.rate !== undefined;
    s.table("Default", { label: "Default", columns: ["For", "Rs/kg", "From"], keys: ["For"], numeric: ["Rs/kg"],
      rows: [["Every lane with no rate", dfHas ? df.rate : null, dfHas && df.valid_from ? day(df.valid_from) : ""]] });
    const lanesT = s.tables.Lanes, I = c => COLS.indexOf(c);

    // the search box: a mill, a supplier code or a plant (F2)
    let q = "";
    const lanesCard = s.view("Lanes", { title: "Lanes of the bulk purchases", id: "lanes", cols: COLS.map(c => [c, c, c === "From" ? { placeholder: "today", min: 9 } : c === "Factory location" ? { min: 12, readonly: r => !r.cells[I("Supplier code")].orig } : c === "Rs/kg" ? { min: 5 } : null]),
      hints: ["Mill factory to receiving plant; the rate in force today. A rate is in rupees a kilo; a fabric's freight a metre is that rate times its kilos a metre (GSM × finished width in metres ÷ 1000).",
        "A factory location is kept per supplier code: typed on one lane, every lane of that code takes it.", "From blank: today. A lane's first rate also covers the invoices before it."],
      filter: r => !q || [0, 1, 3].some(i => String(r.cells[i].orig || "").toLowerCase().includes(q)) });
    lanesCard.querySelector("table").classList.add("freight-lanes");
    const view = lanesCard.rsView;
    // "Default" in grey on a lane with no rate of its own while a Default is set; the From boxes say "today" when blank
    const dfRow = s.tables.Default.rows[0];
    const dress = () => {
      const dfSet = dfRow.cells[1].text.trim() !== "";
      lanesCard.querySelectorAll("tbody tr").forEach((tr, i) => {
        const r = lanesT.rows.filter(x => !x.removed && view.spec.filter(x))[i];
        if (!r) return;
        let tag = tr.querySelector(".fr-dflt");
        if (!tag) { tag = h("td", { class: "fr-dflt" }); tr.append(tag); }
        tag.textContent = dfSet && r.cells[I("Rs/kg")].text.trim() === "" ? "Default" : "";
      });
    };
    const search = RPRates.ui.input({ cls: "fr-search", placeholder: "Find a mill, supplier code or plant", aria: "Find a lane" });
    search.type = "search";
    search.addEventListener("input", () => { q = search.value.trim().toLowerCase(); view.drawRows(); dress(); });
    lanesCard.querySelector(".rs-cardhead").append(search);
    lanesCard.querySelector("thead tr").append(h("th", {}, h("span", { class: "visually-hidden" }, "Default in use")));
    const defCard = s.view("Default", { title: "Default Rs/kg", id: "default", cols: [["For", "For"], ["Rs/kg", "Rs/kg", { min: 5 }], ["From", "From", { placeholder: "today", min: 9 }]], hints: [df.words] });
    defCard.classList.add("fr-default");
    defCard.dataset.default = dfHas ? String(df.rate) : "";
    // typing on a lane: its location fills every lane of the code (answer 3a); a new rate typed with From untouched holds from today
    const typedFrom = new Set();
    // a factory location is kept per supplier code (answer 3a): the lane typed on counts as the one change, the other lanes of its
    // code follow it on screen (not counted again)
    const fillCode = (r, c) => {
      const code = r.cells[I("Supplier code")].orig;
      if (code) lanesT.rows.forEach(o => { if (o !== r && o.cells[I("Supplier code")].orig === code && o.cells[c.ci].text !== c.text) s.setCell(o, c.ci, c.text, true); });
    };
    const onType = e => {
      const at = e.target.rsCell; if (!at) return;
      const { r, c } = at, col = at.t.columns[c.ci];
      if (col === "From") typedFrom.add(r);
      if (col === "Rs/kg" && !typedFrom.has(r)) { const f = r.cells[at.t.columns.indexOf("From")]; if (f.text !== "" && s.cellChanged(at.t, c)) s.setCell(r, f.ci, "", true); else if (!s.cellChanged(at.t, c)) s.setCell(r, f.ci, f.saved, true); }
      if (at.t === lanesT && col === "Factory location") {
        fillCode(r, c);
      }
      dress();
    };
    lanesCard.addEventListener("input", onType); lanesCard.addEventListener("change", onType); defCard.addEventListener("input", onType);
    // Esc on a lane's location puts back the other lanes of its code too
    lanesCard.addEventListener("keydown", e => { if (e.key === "Escape") setTimeout(() => {
      const at = e.target.rsCell;
      if (at && at.t === lanesT && at.t.columns[at.c.ci] === "Factory location") fillCode(at.r, at.c);
      dress();
    }, 0); });
    lanesCard.append(h("p", { class: "fr-foot" }, d.period ? `${day(d.period.from)} to ${day(d.period.to)}` : "The last 12 months", " · a new rate never writes over an earlier one"));
    if (!d.lanes.length) fill(lanesCard.querySelector(".rs-wrap"), h("p", { class: "empty" }, "No bulk purchase is in the history yet: its lanes show here once a purchase file is read."));

    // the Excel template, as before (Download, Bring in)
    const upload = () => {
      const input = h("input", { type: "file", accept: ".xlsx", "aria-label": "The freight rates template, filled in", class: "fr-file" });
      const msg = h("div", { "aria-live": "polite" });
      input.addEventListener("change", async () => {
        if (!input.files.length) return;
        const fd = new FormData(); fd.append("file", input.files[0]);
        try {
          const r = await fetch("/api/freight-rates/upload", { method: "POST", body: fd }), b = await r.json();
          if (!r.ok) throw new Error(b.detail || r.statusText);
          toast(`${b.added} ${b.added === 1 ? "rate" : "rates"} added` + (b.rejected.length ? `; ${b.rejected.length} rows not taken (listed)` : ""));
          fill(msg, b.rejected.length ? h("div", { class: "notice warn" }, h("b", {}, "Not taken: "), b.rejected.map(x => `row ${x.row}: ${x.why}`).join("; ")) : "");
          if (!b.rejected.length) ctx.reload();
        } catch (err) { fill(msg, h("div", { class: "notice err", role: "alert" }, err.message)); }
        input.value = "";
      });
      return h("section", { class: "card rs-table fr-template" }, h("div", { class: "rs-cardhead" }, h("h3", { class: "rs-th" }, "Excel template", RPRates.info("the template",
        "The template lists every lane seen in the bulk purchases, Rs per kg blank. Fill Rs per kg (0 or more; 0 is a rate) and the day it holds from (blank: today; a lane's first rate also covers the invoices before it); add a row for another factory location of a supplier code, or clear the code to give a whole mill group's rate. Each row is checked: a number of 0 or more, a lane of the purchases, a date; the others are listed."))),
        h("div", { class: "fr-tbtns" }, h("a", { class: "btn", href: "/api/freight-rates/template", download: "" }, "Download"),
          edit ? RPRates.ui.button("Bring in", { onclick: async () => { if (await RPRates.confirmLeave()) input.click(); } }) : null, edit ? input : null), msg);
    };
    // History: every rate entered, the lanes' and the Default's, newest first (F3)
    const laneName = r => { const x = d.lanes.find(l => (r.supplier_code ? l.supplier_code === r.supplier_code : l.mill_group === r.mill_group) && l.plant === r.plant);
      return `${x ? x.mill : r.mill_group}${r.location ? ` (${r.location})` : ""} to ${r.plant || "(not known)"}`; };          // the factory location in the lane's words (review, 12 Dec 2026)
    const hist = [...d.rates.map(r => ({ lane: laneName(r), rate: r.rs_per_kg, from: r.valid_from, by: r.updated_by, byName: r.updated_by_name, at: r.updated_at })),
      ...df.history.map(r => ({ lane: "Default", rate: r.rs_per_kg, from: r.valid_from, by: r.updated_by, byName: r.updated_by_name, at: r.updated_at }))]
      .sort((a, b) => String(b.at || "").localeCompare(String(a.at || "")));
    const history = h("section", { class: "card rs-table fr-history" }, h("div", { class: "rs-cardhead" }, h("h3", { class: "rs-th" }, "History")),
      hist.length ? h("div", { class: "rs-wrap" }, h("table", { class: "rs-grid" }, h("thead", {}, h("tr", {}, ["Lane", "Rs/kg", "From", "By"].map((t, i) => h("th", { scope: "col", class: i === 1 ? "n" : null }, t)))),
        h("tbody", {}, hist.map(x => h("tr", {}, h("td", {}, h("span", { class: "rs-cut", title: x.lane }, x.lane)), h("td", { class: "n" }, fmt(x.rate, 2)), h("td", {}, day(x.from)), h("td", {}, h("span", { class: "rs-cut", title: x.by || "" }, x.byName || x.by || "")))))))
        : h("p", { class: "sub" }, "No rate entered yet."));

    const acts = RPRates.actions({ sheet: s, label: "Freight charges",
      send: async (source, check) => {
        const changed = r => s.cellChanged(lanesT, r.cells[I("Rs/kg")]) || s.cellChanged(lanesT, r.cells[I("From")]);
        const bad = [];
        const fromOf = (r, i) => { const t = r.cells[i].text; if (!s.cellChanged(r.t, r.cells[i]) && t) return isoOf(t) || ""; const v = isoOf(t); if (v === null) bad.push(t); return v || ""; };
        const lanes = lanesT.rows.filter(changed).map(r => { const x = d.lanes[lanesT.rows.indexOf(r)];
          return { supplier_code: x.supplier_code || "", mill_group: x.mill_group, location: r.cells[I("Factory location")].text.trim(), plant: x.plant, rate: r.cells[I("Rs/kg")].text.trim(), from: fromOf(r, I("From")) }; });
        const locs = {};
        lanesT.rows.forEach((r, i) => { const x = d.lanes[i]; if (x.supplier_code && s.cellChanged(lanesT, r.cells[I("Factory location")])) locs[x.supplier_code] = r.cells[I("Factory location")].text.trim(); });
        const dfChanged = dfRow.cells.some(c => s.cellChanged(s.tables.Default, c));
        const body = { lanes, locations: Object.entries(locs).map(([supplier_code, location]) => ({ supplier_code, location })),
          default: dfChanged ? { rate: dfRow.cells[1].text.trim(), from: fromOf(dfRow, 2) } : null, check };
        if (bad.length) throw new Error(`From: "${bad[0]}" is not a day (type it as 15/06/2026 or 15 Jun 26). Nothing was saved.`);
        return (await postJSON("/api/freight-rates/batch", body)).json();
      },
      after: async r => {
        const n = (r.rates || []).length + (r.default ? 1 : 0), same = (r.not_added_same || []).length;
        toast(n || (r.locations || []).length ? `Saved: ${n} ${n === 1 ? "rate" : "rates"} added${(r.locations || []).length ? `, ${r.locations.length} factory ${r.locations.length === 1 ? "location" : "locations"}` : ""}${same ? `; ${same} the same as in force, not added again` : ""}: every comparison of its prices paid follows`
          : same ? "Nothing added: the same as the rates in force" : "Nothing changed");
        ctx.reload();
      } });

    const set = d.lanes.filter(hasRate).length;
    const last = hist.length ? hist[0].at : null;
    const lead = h("span", {}, "Every mill · ", d.set ? `${set} of ${d.lanes.length} lanes have a rate` : h("span", { class: "rs-warn" }, `No lane has a rate yet (0 of ${d.lanes.length})`),
      last ? ` · last saved ${when(last)}` : "");
    const out = [RPRates.headLine(ctx, RPRates.bar(lead, [d.set ? null : "Until one is entered, a price paid's difference includes freight.", d.set ? d.words : null, d.rule,
        "Prices paid include freight and exclude GST. A rate is in rupees a kilo; a fabric's freight a metre is that rate times its kilos a metre (GSM × finished width in metres ÷ 1000): 0.133 kg/m × Rs 6.00/kg = Rs 0.80/m, its own line of the cost break-up. A lane's first rate also covers the invoices before it.",
        df.words, edit ? null : "An admin enters the rates."]), acts.node),          // on the title row (GP, 17 Dec 2026)
      acts.line,
      h("div", { class: "rs-sheet fr-sheet" }, h("div", { class: "rs-cols fr-cols" }, h("div", { class: "rs-col fr-left" }, lanesCard), h("div", { class: "rs-col fr-right" }, defCard, upload(), history)))];
    acts.node.querySelector("[data-act='undo']")?.addEventListener("click", () => { typedFrom.clear(); setTimeout(dress, 0); });
    dress();
    return out;
  });
})();
