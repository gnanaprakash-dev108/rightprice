/* Rates and settings > Mill rate card > Rate card (Dec 11 part E, GP, 11-12 Dec 2026; pictures 03-07). One sheet: every
   table of the Rate card in its own small card, packed in CSS columns, 3 at 1366 px (E2; L, GP 14 Dec 2026), with a sheet tab per mill above it: Standard
   first, then each mill with a card (A to Z, "N differ"), then "+ Create new" (E17). A mill's sheet is the same sheet: a
   figure that differs from Standard is shaded aqua with "Std <figure>" under it (E18); its Finishing card also holds the
   mill's Finishing shrinkage (E19; used only when PPI is Greige, never on the warp: GP, 12 Dec 2026). For whoever may edit rates every figure is a box (one engine: web/pages/rates-shared.js);
   one Save is one rate version (Standard: PUT /api/tables) or one card version (a mill: POST /api/mill-cards/<key>/save).
   GP's cost table (14 Dec 2026): the cards in GP's order; shares shown as %, weaving's Rs a pick shown in paise; Class_Defaults
   is one card (Overhead, margin, weaving wastage). Basis, Note, "Weft crimp (old method only)" and Mill sheet terms' "Reference column" are off the
   screen and kept (E5). #ratecard/<table or old chip> opens Standard scrolled to that table (E8); a mill's sheet is
   #ratecard/mill/<mill key>. Versions and Go back as before (E16). Screens only: no rate or rule changes here. */
(function () {
  "use strict";
  const { h, fill, getJSON, api, postJSON, toast, can, savedLine, byWho } = RP.kit;
  const enc = encodeURIComponent;

  // E2: the cards in this order, with the screen's own headings (the rate master keeps its own); [column, heading, opts]. Packed
  // in CSS columns, the browser balancing them (L1, GP 14 Dec 2026). unit: the grey line under the title (L3), only where
  // today's headings name it; Finishing's repeated "Rs/kg" moved from its headings to that line
  const PCT = ["Warp crimp", "Warp wastage", "Weft crimp (old method only)", "Weft wastage", "Process wastage", "Overhead", "Margin", "Final process wastage"];
  // GP's cost table (14 Dec 2026): the cards in GP's order. Weaving is kept in Rs a pick and shown in paise (x100, as a %)
  const PAISE = ["Greige", "YD stripe", "YD checks"];
  const LAYOUT = [
    [{ sheet: "Warp_Crimp", title: "Warp crimp", unit: "% of the warp", cols: [["Crimp line", "Crimp line"], ["Warp crimp", "Warp crimp %"]] },
      { sheet: "Dye_Wastage", title: "Yarn and process wastage", unit: "% of the yarn", cols: [["Dye type", "Dye type"], ["Warp wastage", "Warp %"], ["Weft wastage", "Weft %"]] },
      { sheet: "Reed_Width", title: "Reed width", unit: "inches", cols: [["Fabric", "Fabric"], ["Finished (in)", "Finished"], ["Shirting (in)", "Shirting"], ["Bottom (in)", "Bottom"]] },
      { sheet: "Weaving_Types", title: "Weaving", unit: "paise a pick", cols: [["Weave type", "Weave type"], ["Greige", "Greige"], ["YD stripe", "YD stripe"], ["YD checks", "YD checks"]] },
      { sheet: "Warp_Sizing", title: "Warping and sizing", unit: "Rs/kg warp", cols: [["Fabric", "Fabric"], ["Warp count", "Warp count"], ["Single ply", "Single ply"], ["2 ply", "2 ply"]] },
      { sheet: "Yarn_Dyeing", title: "Yarn dyeing", unit: "Rs/kg yarn", cols: [["Shade", "Shade"], ["Rs per kg yarn", "Rs/kg yarn"]] },
      { sheet: "Piece_Dye_Shades", title: "Piece dyeing", unit: "Rs/kg greige", cols: [["Shade", "Shade"], ["Single", "Single"], ["Heat set + dye", "Heat set + dye"], ["Double", "Double"]] },
      { sheet: "Dye_Process", title: "Dyeing process by fibre", cols: [["Fibres", "Fibres"], ["Process", "Process"]] },
      { sheet: "Print_Methods", title: "Printing", unit: "Rs/m", cols: [["Print method", "Print method"], ["Rs per metre", "Rs/m"]] },
      { sheet: "Finishing_Base", title: "Finishing", unit: "Rs/kg greige", cols: [["Weight", "Weight"], ["GSM", "GSM"], ["Without merc.", "Without merc."], ["With merc.", "With merc."]] },
      { sheet: "Finishing_Rates", title: "Finish top-ups", unit: "top-up Rs/kg · upcharge Rs/m", cols: [["Finish", "Finish"], ["Top-up Rs per kg", "Top-up"], ["Upcharge Rs per metre", "+ Rs/m"]] },
      { sheet: "Dobby_Charges", title: "Corduroy and top beam", unit: "Rs/m", cols: [["Type", "Type"], ["Value", "Value"], ["Rs per metre", "Rs/m"]] },
      { sheet: "Class_Defaults", title: "Overhead, margin, weaving wastage", cols: [["Weave group", "Weave group"], ["Route", "Route"], ["Process wastage", "Weaving wastage %"], ["Overhead", "Overhead %"], ["Margin", "Margin %"]] },
      // GP, 15 Dec 2026: the final process wastage by route, cost / (1 - %) on everything before it
      { sheet: "Final_Wastage", title: "Final process wastage", unit: "% by route", cols: [["Process", "Process"], ["Final process wastage", "Final wastage %"]] },
      { sheet: "Weft_Options", title: "Weft options", unit: "Rs/m", cols: [["Weft (yarn dyed)", "Weft"], ["Rs per kg weft dyeing applies", "Dyeing at Rs/kg"], ["Rs per metre", "Rs/m"]] },
      { sheet: "Mill_Tier", title: "Mill tiers", cols: [["Mill tier", "Tier"], ["Overhead add (points)", "Overhead +pts"], ["Margin add (points)", "Margin +pts"]] },
      { sheet: "Quantity_Terms", title: "Order quantity", cols: [["Quantity band", "Quantity band"], ["Small-lot upcharge %", "Small-lot %"], ["Volume discount Rs per metre", "Discount Rs/m"]] },
      { sheet: "Order_Slab", title: "Order size slab", cols: [["Order size", "Order size"], ["Overhead add (points)", "Overhead +pts"]] },
      { sheet: "Mill_Sheet_Terms", title: "Mill sheet terms", cols: [["Mill", "Mill", { withNew: [["Reference column", "Reference column"]] }], ["Per end Rs", "Per end"],
        ["Per pick up to 90 Rs", "Pick ≤90"], ["Per pick above 90 Rs", "Pick >90"], ["C2FO factor", "C2FO"]] }],
  ];
  const SHEETS = [...new Set(LAYOUT.flat().map(v => v.sheet))];
  // each table's row key (the server's own, rules/mill_cards.py KEYS)
  const KEYS = { Warp_Crimp: ["Crimp line"], Dye_Wastage: ["Dye type"], Reed_Width: ["Fabric", "Finished (in)"], Weaving_Types: ["Weave type"],
    Warp_Sizing: ["Fabric", "Warp count"], Yarn_Dyeing: ["Shade"], Piece_Dye_Shades: ["Shade"], Dye_Process: ["Fibres"], Print_Methods: ["Print method"],
    Finishing_Base: ["Weight"], Finishing_Rates: ["Finish"], Dobby_Charges: ["Type", "Value"], Weft_Options: ["Weft (yarn dyed)"],
    Class_Defaults: ["Weave group", "Route"], Final_Wastage: ["Process"], Mill_Tier: ["Mill tier"], Quantity_Terms: ["Quantity band"], Order_Slab: ["Order size"], Mill_Sheet_Terms: ["Mill"], Settings: ["Setting"] };
  // the figures shown x100: shares as %, weaving's Rs a pick as paise
  const pctOf = k => k === "Weaving_Types" ? PAISE : ["Class_Defaults", "Final_Wastage", "Warp_Crimp", "Dye_Wastage"].includes(k) ? PCT : [];
  // an old address (an IA v3 chip, or a table the cost table replaced) names the first table it held now
  const OLD_CHIPS = { "yarn-dyeing": "Yarn_Dyeing", sizing: "Warp_Sizing", weaving: "Weaving_Types", "dyeing-printing": "Piece_Dye_Shades", finishing: "Finishing_Base",
    wastage: "Class_Defaults", "wastage-overhead-margin": "Class_Defaults", "crimp-wastage": "Warp_Crimp", quantity: "Quantity_Terms", "order-quantity": "Quantity_Terms",
    "sheet-terms": "Mill_Sheet_Terms", "mill-sheet-terms": "Mill_Sheet_Terms", Sizing_Rates: "Warp_Sizing", Weaving_Rates: "Weaving_Types", Weaving_Uplifts: "Weaving_Types",
    Piece_Dyeing: "Piece_Dye_Shades" };
  const INFO = ["Every drop-down choice of a costing looks up a number here; the rate master is the source of truth for all of them.",
    "The upcharges (printing, corduroy pile cutting, top beam, weft, rate card quantity) are rupees a metre on the price and are not marked up.",
    h("p", {}, "A figure in a white box with an amber edge and ⚠ is a placeholder: a starting guess with no data behind it; a costing warns whenever one is used."),
    "Each figure keeps its source in the rate master; the source typed on Save is written there for every changed or new row."];
  const CARD_INFO = ["A mill's card holds only the figures changed on it; every other figure, and any row Standard rates add later, follows Standard rates.",
    "A costing that names this mill (Create cost's Supplier, a quote's Supplier, a purchase line's supplier) uses its card; any other mill uses Standard rates.",
    "A figure shaded aqua differs from Standard (Standard's under it); typing Standard's figure back removes the difference. Each Save is one version of the card."];
  const differWords = n => n === 1 ? "1 rate differs" : `${n} rates differ`;

  // the Weft options' Yes / No, and each table's choices
  const CHOICES = { Weft_Options: { "Rs per kg weft dyeing applies": ["Yes", "No"] }, Dye_Process: { Process: ["Single", "Heat set + dye", "Double"] } };
  const classChoices = rows => ({ "Weave group": [...new Set(rows.map(r => r[0]).filter(Boolean))] });

  // ------------------------------------------------------------------ the sheet tabs (E17) and Create new (E21)
  function tabs(cards, here, mayEdit) {
    const go = async (addr, key) => {
      if (key === here) return;
      await RPRates.leaveTo(addr);
    };
    const strip = h("div", { class: "rs-sheettabs", role: "tablist", "aria-label": "Rate card sheets" },
      h("button", { type: "button", role: "tab", class: "rs-stab" + (here === "" ? " on" : ""), "aria-selected": String(here === ""), "data-mill": "", onclick: () => go("#ratecard", "") }, "Standard"),
      cards.map(c => h("button", { type: "button", role: "tab", class: "rs-stab" + (here === c.key ? " on" : ""), "aria-selected": String(here === c.key), "data-mill": c.key,
        onclick: () => go("#ratecard/mill/" + enc(c.key), c.key) }, c.name, h("span", { class: "rs-differn" }, `${c.differ} differ`))));
    const create = mayEdit ? RPRates.ui.link("+ Create new", { cls: "rs-create", onclick: () => createNew() }) : null;
    return h("div", { class: "rs-tabrow" }, strip, create);
  }

  // + Create new (picture 06): the mill from the supplier list (one with a card can't be picked) and what it copies
  async function createNew() {
    let d;
    try { d = await getJSON("/api/mill-cards"); } catch (e) { toast(e.message, false); return; }
    const { ui } = RPRates;
    const q = ui.input({ cls: "rc-addq", placeholder: "Search mills…", aria: "Find a mill on the supplier list" });
    q.type = "search";
    const list = h("div", { class: "rc-addlist", role: "listbox", "aria-label": "The supplier list" });
    const from = ui.select(["Standard rates", ...d.cards.map(c => c.name)], "Standard rates", { aria: "Copy from", cls: "rc-from" });
    const msg = h("div", { "aria-live": "polite" });
    let picked = null;
    const go = ui.button("Create", { primary: true, disabled: true, cls: "rc-create" });
    const paint = () => {
      const t = q.value.trim().toLowerCase();
      const shown = d.suppliers.filter(s => !t || s.name.toLowerCase().includes(t));
      shown.sort((a, b) => (a.has_card - b.has_card) || a.name.localeCompare(b.name));
      fill(list, shown.length ? shown.map(s => h("button", { type: "button", role: "option", class: "rc-additem" + (picked === s ? " on" : "") + (s.has_card ? " has" : ""),
        "aria-selected": String(picked === s), "aria-disabled": s.has_card ? "true" : null, "data-key": s.key,
        onclick: () => { if (s.has_card) return; picked = s; go.disabled = false; paint(); } }, s.name, s.has_card ? h("span", { class: "rc-has" }, " · has a card") : null))
        : h("p", { class: "empty" }, "No mill on the supplier list matches."));
    };
    q.addEventListener("input", paint);
    paint();
    const pop = ui.popup("New mill rate card", h("div", { class: "rc-addbody" },
      h("label", { class: "rc-field" }, h("span", {}, "Mill"), q), list,
      h("label", { class: "rc-field" }, h("span", {}, "Copy from"), from), msg),
    [ui.button("Cancel", { onclick: () => pop.remove() }), go], "rc-adddlg");
    q.focus();
    go.addEventListener("click", async () => {
      if (!picked) return;
      // unsaved boxes on the sheet: asked before the card is made, never after (Stay: nothing made)
      if (!(await RPRates.confirmLeave())) return;
      go.disabled = true;
      const src = d.cards.find(c => c.name === from.value);
      try {
        const r = await (await postJSON("/api/mill-cards", { mill: picked.key, copy_from: src ? src.key : "" })).json();
        pop.remove();
        toast(src ? `${r.name}'s card made, copied from ${src.name}'s` : `${r.name}'s card made from Standard rates: its costings stay the same until a figure is changed on it`);
        RPRates.go("#ratecard/mill/" + enc(r.key));          // the question already answered: not asked again
      } catch (e) { fill(msg, h("div", { class: "notice err", role: "alert" }, e.message)); go.disabled = false; }
    });
  }

  // ------------------------------------------------------------------ the sheet's cards, packed in columns (L1: 3 at 1366 px)
  function cardsOf(s, mill, extra) {
    const all = LAYOUT.flat();
    const cards = all.map(v => {
      const first = all.find(x => x.sheet === v.sheet) === v;
      const card = s.view(v.sheet, { title: v.title, id: v.id || v.sheet, cols: v.cols, add: !mill, anchor: first ? "rc-" + v.sheet : null,
        dataSheet: first ? v.sheet : "", hints: first ? undefined : false, extra: extra && extra[v.sheet] });
      if (v.unit) card.querySelector(".rs-cardhead").after(h("p", { class: "rc-unit" }, v.unit));          // L3: the unit, once
      return card;
    });
    return h("div", { class: "rc-cols" }, cards);
  }

  // a mill's Finishing card: the mill's own Finishing shrinkage under the finishes (E19)
  function shrinkLine(s, t) {
    if (!t) return null;
    const r = t.rows[0];
    const fake = { title: "Finishing shrinkage", cols: [["Setting", "Setting"], ["Value", "Finishing shrinkage"]] };
    const sec = s.view("Settings", Object.assign(fake, { id: "shrink", dataSheet: "", hints: false }));
    sec.classList.remove("card");
    sec.classList.add("rc-shrink");
    return r ? sec : null;
  }

  // ------------------------------------------------------------------ Standard
  async function standard(want, cards, ctx) {
    const mayEdit = can("do:edit_rates") && RP.state.meta.editable.includes("Weaving_Types");
    const got = await Promise.all(SHEETS.map(k => getJSON("/api/table/" + k)));
    const s = RPRates.sheet({ edit: mayEdit });
    const versions = got.map(t => t.rate_version).filter(v => v !== null && v !== undefined);
    const base = versions.length ? Math.min(...versions) : null;
    SHEETS.forEach((k, i) => {
      const t = got[i], bi = t.columns.indexOf("Basis");
      s.table(k, { label: t.label, columns: t.columns, rows: t.rows, keys: KEYS[k], pct: pctOf(k),
        choices: Object.assign({}, CHOICES[k], k === "Class_Defaults" ? classChoices(t.rows) : {}), basis: i_ => bi >= 0 ? t.rows[i_][bi] : "" });
    });
    // a new Class_Defaults row: its off-screen "Weft crimp (old method only)" from the first row of its Weave group, else the
    // first row (E13); its Basis, Note and other words blank (the source is written as its Basis)
    const fillNew = (t, r, ci) => {
      const col = t.columns[ci];
      if (t.name === "Class_Defaults" && col === "Weft crimp (old method only)") {
        const g = r.cells[0].text.trim(), src = t.rows.find(x => !x.isNew && String(x.cells[0].orig) === g) || t.rows.find(x => !x.isNew);
        return src ? src.cells[ci].orig : 0;
      }
      return undefined;
    };
    const saved = h("div", { class: "ratesaved rs-saved", "aria-live": "polite" });
    const versionsBtn = RPRates.ui.button("Versions", { act: "versions", onclick: () => { const d = saved.querySelector("details.versions"); if (d) { d.open = true; d.querySelector("summary").focus(); d.scrollIntoView({ block: "nearest" }); } } });
    versionsBtn.hidden = true;
    const showSaved = () => savedLine(saved, () => ctx.reload()).then(() => { versionsBtn.hidden = !saved.querySelector("details.versions"); });
    const acts = RPRates.actions({ sheet: s, label: "Standard rates", before: versionsBtn,
      source: () => s.changedTables().some(k => s.tables[k].columns.includes("Basis") && s.figuresChanged(k)),
      send: async (source, check) => {
        const tables = Object.fromEntries(s.changedTables().map(k => [k, { columns: s.tables[k].columns, rows: s.rowsOf(k, fillNew) }]));
        return (await api("/api/tables", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ tables, base_version: base, source, check }) })).json();
      },
      after: async r => {
        RP.state.meta = await getJSON("/api/meta"); RP.state.dash = null;
        toast(r.saved ? `Saved: ${r.tables.length === 1 ? "1 table" : r.tables.length + " tables"}, one rate version` : r.words || "Nothing changed");
        ctx.reload();
      } });
    showSaved();
    const body = cardsOf(s, null);
    const node = [h("div", { class: "rs-line" }, RPRates.bar(saved, INFO), acts.node), acts.line, h("div", { class: "rs-sheet rc-sheet" }, body)];
    return { node, scroll: want };
  }

  // ------------------------------------------------------------------ a mill's sheet
  async function millSheet(key, cards, ctx) {
    const d = await getJSON(`/api/mill-cards/${enc(key)}`);
    const name = d.name, mayEdit = can("do:edit_rates");
    const s = RPRates.sheet({ edit: mayEdit, card: true });
    const figsOf = {};
    for (const c of d.chips) for (const t of c.tables) {
      figsOf[t.table] = t.figures;
      s.table(t.table, { label: t.label, columns: t.columns, rows: t.rows.map(r => r.card), std: t.rows.map(r => r.standard), keys: t.keys,
        pct: pctOf(t.table), choices: CHOICES[t.table] || {}, basis: i => t.rows[i].basis,
        numeric: t.table === "Settings" ? ["Value"] : [] });
    }
    const acts = RPRates.actions({ sheet: s, label: `${name}'s sheet`,
      source: () => s.changedTables().length > 0,
      send: async (source, check) => {
        const tables = Object.fromEntries(s.changedTables().map(k => [k, s.cardRows(k, figsOf[k])]));
        return (await postJSON(`/api/mill-cards/${enc(key)}/save`, { tables, source, in_use_id: d.version, base_version: d.rates_version, check })).json();
      },
      after: async r => { toast(r.saved ? `Saved on ${name}'s card: one version` : r.words || "Nothing changed"); ctx.reload(); },
      before: [mayEdit ? RPRates.ui.button("Remove card", { cls: "rc-remove", act: "remove", onclick: () => removeCard() }) : null,
        // an admin's Delete forever (GP, 15-16 Dec 2026): the card and every version of it, one click
        RP.kit.mayDeleteForever() ? RPRates.ui.button("Delete forever", { cls: "danger del-forever", act: "delete-forever", onclick: () => deleteCard() }) : null,
        RPRates.ui.button("Versions", { act: "versions", onclick: () => { vers.hidden = false; const x = vers.querySelector("details"); if (x) { x.open = true; x.querySelector("summary").focus(); } } })] });
    // who saved the card and when; its versions with Go back (do:restore_rates); Remove card (do:edit_rates)
    const vers = h("div", { class: "ratesaved rc-saved", hidden: true });
    const refused = e => { toast(e.message, false); if (e && (e.status === 409 || e.status === 404)) ctx.reload(); };
    const goBack = async (v, u) => {
      const yes = await RPRates.ui.ask("Go back to this version?", `${name}'s card as saved ${v.saved_words}${v.by ? " by " + (v.by_name || v.by) : ""} (${v.reason}) becomes the card in use again, as a new version. `
        + `The card in use now is kept, so you can come back to it the same way. Every costing for ${name} is worked out again on it.`, "Go back to this version", { danger: true });
      if (!yes) return;
      try { const r = await (await postJSON(`/api/mill-cards/${enc(key)}/restore`, { version_id: v.id, in_use_id: u.id })).json(); toast(r.words); ctx.reload(); }
      catch (e) { refused(e); }
    };
    let savedWords = "";
    (async () => {
      let v;
      try { v = await getJSON(`/api/mill-cards/${enc(key)}/versions?limit=10`); } catch (e) { fill(vers, h("p", { class: "sub" }, "Who last saved the card could not be read: " + e.message)); vers.hidden = false; return; }
      const u = v.in_use;
      savedWords = `Last saved ${u.saved_words}${u.by ? " by " + (u.by_name || u.by) : ""}`;
      fill(vers, h("p", { class: "sub savedby" }, `${name}'s card, last saved ${u.saved_words}`, u.by ? [" by ", byWho(u.by, u.by_name)] : null, u.reason ? h("span", { class: "muted" }, ` · ${u.reason}`) : null),
        v.can_go_back && v.earlier.length ? h("details", { class: "howfold versions" }, h("summary", {}, `Earlier versions of ${name}'s card (an admin's)`),
          h("ul", { class: "verlist" }, v.earlier.map(x => h("li", { "data-version": String(x.id) }, h("span", {}, h("b", {}, x.saved_words), x.by ? [" by ", byWho(x.by, x.by_name)] : "", h("span", { class: "muted" }, ` · ${x.reason}`),
            x.same_as_in_use ? h("span", { class: "tag ok" }, "the same as the card in use") : null),
            x.same_as_in_use || x.removed ? null : RPRates.ui.button("Go back to this version", { onclick: () => goBack(x, u) })))),
          v.more ? h("p", { class: "sub" }, "Older versions are kept too.") : null) : null);
      lineInfo.replaceWith(lineInfo = RPRates.info(`${name}'s card`, [savedWords, ...CARD_INFO]));
    })();
    const removeCard = async () => {
      const yes = await RPRates.ui.ask(`Remove ${name}'s card?`, `${name}'s costings use Standard rates again, for everyone. The card is kept in its versions.`, "Remove card", { danger: true });
      if (!yes) return;
      try { const r = await (await postJSON(`/api/mill-cards/${enc(key)}/remove`, { in_use_id: d.version })).json(); toast(r.words); RPRates.guard(null); location.hash = "#ratecard"; }
      catch (e) { refused(e); }
    };
    const deleteCard = async () => {
      try { await RP.kit.deleteForever("mill_card", [key]); RPRates.guard(null); location.hash = "#ratecard"; }
      catch (e) { refused(e); }
    };
    const shrink = s.tables.Settings ? shrinkLine(s, s.tables.Settings) : null;
    let lineInfo = RPRates.info(`${name}'s card`, CARD_INFO);
    const lead = h("p", { class: "rc-line" }, `${name} · ${differWords(d.differ)} from Standard`, lineInfo);
    const body = cardsOf(s, key, shrink ? { Finishing_Base: shrink } : null);
    return { node: [h("div", { class: "rs-line" }, h("div", { class: "rs-bar" }, h("div", { class: "rs-lead" }, lead)), acts.node), acts.line, vers,
      h("div", { class: "rs-sheet rc-sheet rc-mill", "data-mill": key }, body)] };
  }

  // ------------------------------------------------------------------ the mills with a card (Mill cost sheets' picker too)
  RP.page("ratecard", { title: "Rate card", section: "Rates and settings", v3: true }, async (want, ctx) => {
    want = decodeURIComponent(want || "");
    const list = await getJSON("/api/mill-cards");
    const cards = list.cards.slice().sort((a, b) => a.name.localeCompare(b.name));
    const mill = want.startsWith("mill/") ? want.slice(5) : "";
    let got;
    if (mill && cards.some(c => c.key === mill)) got = await millSheet(mill, cards, ctx);
    else {
      if (mill) toast(`${mill} has no card of its own: Standard rates shown`, false);
      got = await standard(mill ? "" : want, cards, ctx);
    }
    const here = mill && cards.some(c => c.key === mill) ? mill : "";
    const out = [tabs(cards, here, can("do:edit_rates")), ...got.node];
    // an old address of a table or chip: Standard scrolled to that table (E8)
    const table = got.scroll && (OLD_CHIPS[got.scroll] || (SHEETS.includes(got.scroll) ? got.scroll : null));
    if (table) setTimeout(() => {
      const sec = ctx.root.querySelector(`.rs-table[data-sheet="${table}"]`);
      if (sec) { sec.classList.add("rs-asked"); sec.scrollIntoView({ block: "start" }); }
    }, 0);
    return out;
  });
})();
