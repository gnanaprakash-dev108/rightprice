/* Rates and settings > Calculation settings (Dec 11 part G, GP, 11-12 Dec 2026; picture 09): one sheet, one set for every
   mill, in 3 columns: General, Tool unsure and Create cost checks; Weave list; Content groups. Supplier cost ratios across
   the full width below (G1). Every figure a box for whoever may edit rates (the engine of web/pages/rates-shared.js); a
   choice a drop-down with today's values (G2); a value shows every digit as stored (G3); each note behind an ⓘ on its row.
   The two switches the app keeps for itself stay under "Details for an admin" (G4). One Save (D5, G11): the rate tables
   (Settings, Weaves, Supplier_Benchmarks) through PUT /api/tables as one rate version, then Tool unsure through
   POST /api/app-settings; if the second is refused: "Rates saved. Tool unsure not saved: <why>", its boxes kept.
   #settings/<table or old chip> opens the sheet scrolled to that card; #settings/checks opens the Create cost checks page
   (web/pages/costchecks.js) as before. "PPI is" and Finishing shrinkage are no longer settings (GP, 16 Dec 2026). Screens only: no rate, setting or rule changes here. */
(function () {
  "use strict";
  const { h, fill, getJSON, api, postJSON, toast, can, savedLine, dataTable, words } = RP.kit;
  const LABEL = { trust_group_far: "Fab group always paid far more", trust_group_orders: "... on at least", trust_gap_pct: "Few purchases, large gap",
    trust_gap_purchases: "... with fewer than", above_min_pct: "Priced well above its Fab group", above_min_rs: "... and at least", outlier_far: "A price paid looks implausible" };
  // the app's own switches in Settings: not settings of the costing (an admin finds them under Details, as before)
  const SWITCHES = ["Blend yarn placeholders added", "Fibre yarn placeholders added"];
  const CHOICES = { "Weft method": ["Corrected", "Old"], "Order size slabs with rate card quantity": ["Replaced", "Added"], "Overhead on": ["Base", "Base + wastage"],
    "Rates for older costings": ["Today's standard", "By month"] };          // GP, 18 Dec 2026: rate card by month (rules/rate_month.py)
  // dropped (GP, 16 Dec 2026, "Drop the setting, keep today"): a Settings table that still holds them keeps the rows, not shown, never read
  const RETIRED = ["PPI is", "Finishing shrinkage"];
  // Content groups' headings, short on the sheet (the rate master keeps its own)
  const CG_HEAD = { "Blend spellings in master data": "Spellings", "...of which with stretch": "With stretch", "PLM fabric codes": "PLM codes",
    "Fabric codes in purchase orders": "Order codes" };
  const SHEETS = ["Settings", "Weaves", "Supplier_Benchmarks", "Content_Groups"];
  // an old chip's address (IA v3) or a table: the card it names
  const ANCHOR = { general: "Settings", Settings: "Settings", "supplier-ratios": "Supplier_Benchmarks", Supplier_Benchmarks: "Supplier_Benchmarks", weaves: "Weaves", Weaves: "Weaves",
    "content-groups": "Content_Groups", Content_Groups: "Content_Groups", unsure: "Tool_unsure" };

  // the rates saved but Tool unsure refused: the page is read again (the rate tables' figures and version as saved), and only
  // Tool unsure's boxes come back as typed, with the message (Dec 11 review, 12 Dec 2026)
  let keptTrust = null;
  RP.page("settings", { title: "Calculation settings", section: "Rates and settings", v3: true }, async (want, ctx) => {
    want = decodeURIComponent(want || "");
    // taken (and cleared) at once: kept only for the reload of the same view, never for a failed read or another view
    const kept = keptTrust && keptTrust.want === want ? keptTrust : null;
    keptTrust = null;
    // the Create cost checks page, as before (weave merge suggestions and Create cost's limits)
    if (want === "checks") { const b = h("div", { class: "rs-sub" }); RP.show("cost-checks", "", b); return [b]; }
    const mayEdit = can("do:edit_rates") && RP.state.meta.editable.includes("Settings");
    const [tabs, trust, checks] = await Promise.all([Promise.all(SHEETS.map(k => getJSON("/api/table/" + k))), getJSON("/api/app-settings"),
      can("do:edit_rates") ? getJSON("/api/cost-checks").catch(() => null) : Promise.resolve(null)]);
    const T = Object.fromEntries(SHEETS.map((k, i) => [k, tabs[i]]));
    const versions = ["Settings", "Weaves", "Supplier_Benchmarks"].map(k => T[k].rate_version).filter(v => v !== null && v !== undefined);
    const base = versions.length ? Math.min(...versions) : null;
    const s = RPRates.sheet({ edit: mayEdit });
    const groups = [...new Set(T.Weaves.rows.map(r => r[1]).filter(Boolean))];
    s.table("Settings", { label: T.Settings.label, columns: T.Settings.columns, rows: T.Settings.rows, keys: ["Setting"], numeric: [],
      choices: { Value: r => CHOICES[r.cells[0].orig] } });
    s.table("Weaves", { label: T.Weaves.label, columns: T.Weaves.columns, rows: T.Weaves.rows, keys: ["Weave"], choices: { "Weave group": groups } });
    const sb = T.Supplier_Benchmarks;
    s.table("Supplier_Benchmarks", { label: sb.label, columns: sb.columns, rows: sb.rows, keys: ["Supplier", "Year"], basis: i => sb.rows[i][sb.columns.indexOf("Source")] });
    // Tool unsure: the app's settings (rules/app_settings.py), each a Value box with its unit
    s.table("Tool_unsure", { label: "Tool unsure", columns: ["Setting", "Value"], rows: trust.settings.map(x => [x.name, x.value]), keys: ["Setting"], numeric: ["Value"] });

    // General: the Setting's words with its note behind an ⓘ; the Value a box or a drop-down
    const noteOf = Object.fromEntries(T.Settings.rows.map(r => [r[0], r[2]]));
    const general = s.view("Settings", { title: "General", id: "general", cols: [["Setting", "Setting"], ["Value", "Value"]], filter: r => !SWITCHES.includes(r.cells[0].orig) && !RETIRED.includes(r.cells[0].orig),
      extra: T.Settings.rows.some(r => SWITCHES.includes(r[0])) && can("do:edit_rates") ? h("details", { class: "howfold rs-admin" }, h("summary", {}, "Details for an admin"),
        h("p", {}, "Switches the app keeps for itself in this table (not settings of the costing):"),
        dataTable({ columns: T.Settings.columns, rows: T.Settings.rows.filter(r => SWITCHES.includes(r[0])) }, { label: "Switches the app keeps" })) : null });
    general.dataset.sheet = "Settings";
    // each row's note behind its own ⓘ (G2)
    for (const tr of general.querySelectorAll("tbody tr")) {
      const name = tr.cells[0].textContent.trim();
      if (noteOf[name]) tr.cells[0].append(" ", RPRates.info(name, words(String(noteOf[name]))));
    }
    const unit = Object.fromEntries(trust.settings.map(x => [x.name, x]));
    const unsure = s.view("Tool_unsure", { title: "Tool unsure", id: "unsure", anchor: "trust-settings", hints: ["A row the tool is unsure of says why on Right cost, and its rupees are kept apart from the firm figures (supplier pages, the Suppliers tab, Home). These Fab group rules are settings; the others (placeholder rates, a fabric type the tool fits poorly, a quote far below should-cost) follow the brief. No costing number or rate changes with them.",
      mayEdit ? null : "An admin or a rates editor changes these."], cols: [["Setting", "Setting", { word: true, readonly: true }], ["Value", "Value"]] });
    unsure.removeAttribute("data-sheet");
    for (const tr of unsure.querySelectorAll("tbody tr")) {
      const k = tr.cells[0].textContent.trim(), x = unit[k];
      if (!x) continue;
      tr.dataset.name = k;
      const inp = tr.cells[1].querySelector("input"); if (inp) inp.dataset.name = k;
      fill(tr.cells[0], LABEL[k] || k, " ", RPRates.info(LABEL[k] || k, x.what, `Default ${x.default}; from ${x.min} to ${x.max}.`, x.at ? `Last changed by ${x.by || "not signed in"}, ${RP.kit.when(x.at)}.` : null));
      tr.append(h("td", { class: "rs-unit" }, x.unit));
    }
    unsure.querySelector("thead tr").append(h("th", {}, h("span", { class: "visually-hidden" }, "Unit")));
    if (trust.log.length) unsure.append(h("details", { class: "howfold" }, h("summary", {}, `Changes (${trust.log.length})`),
      h("ul", {}, trust.log.map(e => h("li", {}, `${RP.kit.when(e.at)}, ${e.by || "not signed in"}: ${LABEL[e.name] || e.name} ${e.old === null ? "set" : "from " + e.old} to ${e.new}`)))));
    // Create cost checks: one line, for whoever may edit rates (G8)
    const toDecide = checks ? checks.pairs.filter(p => !p.decision).length : null;
    const cc = checks ? h("section", { class: "card rs-table st-checks", id: "st-checks" }, h("div", { class: "rs-cardhead" }, h("h3", { class: "rs-th" }, "Create cost checks",
      RPRates.info("Create cost checks", "Which weave names Create cost offers, and the range each typed figure may take."))),
      h("p", { class: "st-ccline" }, "Weave merge suggestions: ", h("b", {}, `${toDecide} to decide`), " · ", h("a", { href: "#settings/checks", onclick: e => { e.preventDefault(); RPRates.leaveTo("#settings/checks"); } }, "Open"))) : null;
    const weaves = s.view("Weaves", { title: "Weave list", cols: [["Weave", "Weave"], ["Weave group", "Weave group"]], add: true, limit: 16 });
    // Content groups: read only, every column but "Costed in this version" (G7)
    const cg = T.Content_Groups, ro = RPRates.sheet({ edit: false });
    ro.table("Content_Groups", { label: cg.label, columns: cg.columns, rows: cg.rows, keys: ["Content group"] });
    const content = ro.view("Content_Groups", { title: "Content groups", hints: false, cols: cg.columns.filter(c => c !== "Costed in this version").map(c => [c, CG_HEAD[c] || c]) });
    const ratios = s.view("Supplier_Benchmarks", { title: "Supplier cost ratios", cols: sb.columns.filter(c => c !== "Source").map(c => [c, c]), add: true });

    const saved = h("div", { class: "ratesaved rs-saved", "aria-live": "polite" });
    const versionsBtn = RPRates.ui.button("Versions", { act: "versions", onclick: () => { const d = saved.querySelector("details.versions"); if (d) { d.hidden = false; d.open = true; d.querySelector("summary").focus(); } } });
    versionsBtn.hidden = true;
    savedLine(saved, () => ctx.reload()).then(() => { versionsBtn.hidden = !saved.querySelector("details.versions"); });
    const rateTables = () => s.changedTables().filter(k => k !== "Tool_unsure");
    const acts = RPRates.actions({ sheet: s, label: "Calculation settings", before: versionsBtn, sourceHint: "e.g. annual reports 2025-26",
      source: () => s.changedTables().includes("Supplier_Benchmarks") && s.figuresChanged("Supplier_Benchmarks"),
      send: async (source, check) => {
        const tables = Object.fromEntries(rateTables().map(k => [k, { columns: s.tables[k].columns, rows: s.rowsOf(k) }]));
        const trustChanged = s.changedTables().includes("Tool_unsure");
        let rates = { saved: false, tables: [], placeholders_cleared: [], ok: true };
        if (Object.keys(tables).length) {
          rates = await (await api("/api/tables", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ tables, base_version: base, source, check }) })).json();
        }
        if (check) return rates;
        if (trustChanged) {
          // only the values changed, as numbers (the page's and the server's one rule for a typed figure)
          const values = Object.fromEntries(s.tables.Tool_unsure.rows.filter(r => s.cellChanged(s.tables.Tool_unsure, r.cells[1]))
            .map(r => { const x = RP.kit.typedNumber(r.cells[1].text); return [r.cells[0].orig, x === null ? r.cells[1].text.trim() : x]; }));
          try { await postJSON("/api/app-settings", { values }); rates.trust = true; }
          catch (e) {
            if (!Object.keys(tables).length) throw e;
            rates.trustError = e.message;
          }
        }
        return rates;
      },
      after: async r => {
        if (r.tables && r.tables.length) { RP.state.meta = await getJSON("/api/meta"); RP.state.dash = null; }
        if (r.trustError) {
          // the rates are saved: the page is read again (their figures and version as saved), Tool unsure's boxes as typed
          keptTrust = { want, words: `Rates saved. Tool unsure not saved: ${r.trustError}`,
            typed: Object.fromEntries(s.tables.Tool_unsure.rows.map(x => [x.cells[0].orig, x.cells[1].text])) };
          ctx.reload();
          return;
        }
        toast(r.trust && !(r.tables || []).length ? "Saved: the verdicts follow these from now on (the purchases are costed again in the background)"
          : r.trust ? "Saved: the rates as one version, and Tool unsure" : "Saved: one rate version");
        ctx.reload();
      } });

    const page = [RPRates.headLine(ctx, RPRates.bar(h("span", { class: "st-lead" }, saved, h("span", { class: "st-one" }, "One set for every mill")),
        ["The costing's own settings (reed space, the yarn weight constant, how overhead is read), the supplier cost ratios, the weave list and the content groups.",
          "Should-cost is ex-mill; a price paid (with freight, without GST) is set against it plus the freight of its lane (Rates and settings › Freight charges). The arithmetic is that of the first costing workbook, corrected."]), acts.node),
      acts.line,
      h("div", { class: "rs-sheet st-sheet" },
        h("div", { class: "rs-cols st-cols" }, h("div", { class: "rs-col" }, general, unsure, cc), h("div", { class: "rs-col" }, weaves), h("div", { class: "rs-col" }, content)),
        h("div", { class: "st-full" }, ratios))];
    if (kept) {          // after "Rates saved. Tool unsure not saved": Tool unsure's boxes as typed, the message kept
      for (const row of s.tables.Tool_unsure.rows) { const v = kept.typed[row.cells[0].orig]; if (v !== undefined && v !== row.cells[1].text) s.setCell(row, 1, v); }
      acts.say(kept.words);
    }
    const anchor = ANCHOR[want];
    if (anchor) setTimeout(() => {
      const sec = anchor === "Tool_unsure" ? ctx.root.querySelector("#trust-settings") : ctx.root.querySelector(`.rs-table[data-sheet="${anchor}"]`);
      if (sec) { sec.classList.add("rs-asked"); sec.scrollIntoView({ block: "start" }); }
    }, 0);
    return page;
  });
})();
