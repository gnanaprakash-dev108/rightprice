/* Rates and settings > Mill rate card > Rate card (IA v3 part E1, E2; GP, 9 Dec 2026; picture 03): today's Rate tables and
   Mill rate card in one tab. Chips in costing order, each table of the rate master once; a chip with several tables shows
   them one under the other, each with a small heading, and has one Edit. Who last saved the rates, the earlier versions
   and Go back are as before (an admin's). An old address of a table (#rates/<table>, #ratecard/<table>,
   #settings/Mill_Tier, #settings/Order_Slab) opens the chip that now holds it (GP's answer 16).
   A rate card per mill (IA v3 part F; GP's answers 24 to 40, with 26, 33 and 35 GP's own; GP's answer 2 before the build):
   the Mill picker lists Standard rates, each mill with a card (how many of its rates differ) and "+ Add a mill's card"
   (the mill chosen from the supplier list; do:edit_rates). With a mill picked, each chip shows its tables with Standard's
   figure, the mill's and the difference; a figure the same as Standard reads a grey "same". Edit on a mill's chip saves
   only the figures that differ from Standard, each with its Basis (its source), one version a chip; Remove card; the
   card's versions and Go back (do:restore_rates). Its Finishing chip holds the mill's Finishing shrinkage (answer 35;
   used only when PPI is Greige, never on the warp: GP, 12 Dec 2026).
   Screens only: the server keeps the one rule (rules/mill_cards.py); no rate changes here. */
(function () {
  "use strict";
  const { h, fill, getJSON, postJSON, toast, can, cellText, basisTag, savedLine } = RP.kit;
  // E2: the 14 tables, each once, in costing order
  const CHIPS = [
    { id: "yarn-dyeing", label: "Yarn dyeing", sheets: ["Yarn_Dyeing"] },
    { id: "sizing", label: "Sizing", sheets: ["Sizing_Rates"] },
    { id: "weaving", label: "Weaving", sheets: ["Weaving_Rates", "Weaving_Uplifts", "Dobby_Charges", "Weft_Options"] },
    { id: "dyeing-printing", label: "Dyeing and printing", sheets: ["Piece_Dyeing", "Print_Methods"] },
    { id: "finishing", label: "Finishing", sheets: ["Finishing_Rates"] },
    { id: "wastage", label: "Wastage, overhead and margin", sheets: ["Class_Defaults", "Mill_Tier"] },
    { id: "quantity", label: "Order quantity", sheets: ["Quantity_Terms", "Order_Slab"] },
    { id: "sheet-terms", label: "Mill sheet terms", sheets: ["Mill_Sheet_Terms"] },
  ];
  const INFO = ["Every drop-down choice of a costing looks up a number here; the rate master is the source of truth for all of them.",
    "The upcharges (print method, dobby, weft, rate card quantity) are rupees a metre on the price and are not marked up.",
    h("p", {}, "Basis says where each number came from. ", h("span", { class: "tag warn" }, "⚠ Placeholder"), " marks a starting guess with no data behind it; a costing warns whenever one is used.")];
  const CARD_INFO = ["A mill's card holds only the figures changed on it; every other figure, and any row Standard rates add later, follows Standard rates.",
    "A costing that names this mill (Create cost's Supplier, a quote's Supplier, a purchase line's supplier) uses its card; any other mill uses Standard rates.",
    "Each figure changed on the card keeps its source as its Basis. Every save of a chip is one version of the card."];
  const enc = encodeURIComponent;
  const differWords = n => n === 1 ? "1 rate differs" : `${n} rates differ`;

  // ------------------------------------------------------------------ the Mill picker's mills (FE-Rates-Shared's hooks)
  RPRates.cards.list = async () => (await getJSON("/api/mill-cards")).cards
    .map(c => ({ key: c.key, name: c.name, note: c.differ ? `own card · ${c.differ} differ` : "own card" }));
  // "+ Add a mill's card": the mill chosen from the supplier list (answer 40), its card copied from Standard rates that day
  RPRates.cards.add = async (anchor, done) => {
    let d;
    try { d = await getJSON("/api/mill-cards"); } catch (e) { toast(e.message, false); return; }
    const free = d.suppliers.filter(s => !s.has_card);
    const q = h("input", { type: "search", class: "rc-addq", placeholder: "Find a mill…", "aria-label": "Find a mill on the supplier list" });
    const list = h("div", { class: "rc-addlist", role: "listbox", "aria-label": "The supplier list" });
    const msg = h("div", { "aria-live": "polite" });
    let picked = null;
    const go = h("button", { type: "button", class: "btn fill", disabled: true }, "Add card");
    const paint = () => {
      const t = q.value.trim().toLowerCase();
      const shown = free.filter(s => !t || s.name.toLowerCase().includes(t));
      fill(list, shown.length ? shown.map(s => h("button", { type: "button", role: "option", class: "rc-additem" + (picked === s ? " on" : ""), "aria-selected": String(picked === s),
        "data-key": s.key, onclick: () => { picked = s; go.disabled = false; go.textContent = `Add ${s.name}'s card`; paint(); } }, s.name))
        : h("p", { class: "empty" }, free.length ? "No mill on the supplier list matches." : "Every mill on the supplier list has a card."));
    };
    q.addEventListener("input", paint);
    paint();
    const s = dialog("Add a mill's card", [h("p", { class: "sub" }, "The card starts as a copy of Standard rates; then change its own figures."), q, list, msg],
      [h("button", { type: "button", class: "btn", onclick: () => s.remove() }, "Cancel"), go]);
    s.querySelector(".dialog").classList.add("rc-adddlg");
    q.focus();
    go.addEventListener("click", async () => {
      if (!picked) return;
      go.disabled = true;
      try {
        const r = await (await postJSON("/api/mill-cards", { mill: picked.key })).json();
        s.remove();
        toast(`${r.name}'s card added, copied from Standard rates: its costings stay the same until a figure is changed on it`);
        done(r.key);
      } catch (e) { fill(msg, h("div", { class: "notice err", role: "alert" }, e.message)); go.disabled = false; }
    });
  };

  // ------------------------------------------------------------------ a mill's card
  const same = RP.kit.sameFigure, signed = RP.kit.signedFigure;          // FE-Kit's, the one copy (CLAUDE.md rule 5)

  /* one table of a mill's chip: the row's names, then each figure as Standard's · the mill's · the difference, then Basis */
  function compareTable(t, name) {
    const head = [...t.keys.map(k => h("th", { scope: "col" }, k)),
      ...t.figures.flatMap(f => [h("th", { scope: "col", class: "n" }, `Standard ${f}`), h("th", { scope: "col", class: "n rc-millh" }, `${name} ${f}`), h("th", { scope: "col", class: "n" }, "Difference")]),
      h("th", { scope: "col" }, "Basis")];
    const body = t.rows.map(r => h("tr", { class: r.changed ? "rc-changed" : null },
      ...r.key.map((k, i) => h("td", {}, cellText(t.keys[i], k))),
      ...t.figures.flatMap(f => {
        const c = r.cells[f] || {};
        return [h("td", { class: "n" }, cellText(f, c.standard)),
          c.same ? h("td", { class: "n rc-same" }, "same") : h("td", { class: "n rc-mine" }, h("b", {}, cellText(f, c.card))),
          h("td", { class: "n rc-diff" + (c.diff > 0 ? " up" : c.diff < 0 ? " down" : "") }, c.same ? "" : c.diff === null || c.diff === undefined ? "changed" : signed(f, c.diff))];
      }),
      // (Finishing shrinkage has no Basis of its own on Standard: only a figure changed on the card shows its source)
      h("td", { class: "wrap" }, r.basis && (r.changed || t.table !== "Settings") ? basisTag(r.basis) : "")));
    return h("section", { class: "rs-table", "data-sheet": t.table },
      h("h3", { class: "rs-th" }, t.label, t.differ ? h("span", { class: "rc-count" }, differWords(t.differ)) : null),
      h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": `${t.label}: Standard rates and ${name}'s card` },
        h("table", { class: "rc-compare" }, h("thead", {}, h("tr", {}, head)), h("tbody", {}, body))));
  }

  /* Edit on a mill's chip: each figure as an input (the mill's), Standard's beside it; each row's Basis; one source for the
     figures changed; one Save = one version of the card (answer 38) holding only the figures that differ from Standard */
  function editTables(c, name) {
    const parts = c.tables.map(t => {
      const inputs = [];
      const rows = t.rows.map(r => {
        const cells = t.figures.map(f => {
          const x = r.cells[f] || {};
          const num = typeof x.standard === "number";
          // a text box (inputmode decimal on a phone): a figure typed with commas ("1,234") is kept, sent without them
          const inp = h("input", { class: "cell" + (num ? " n" : ""), type: "text", inputmode: num ? "decimal" : null, value: x.card ?? "",
            "aria-label": `${name} ${f}, ${r.key.join(" / ")}`, "data-col": f });
          inp.addEventListener("input", () => inp.closest("td").classList.toggle("rc-off", !same(inp.value, x.standard)));
          inputs.push(inp);
          return [h("td", { class: "n rc-std" }, cellText(f, x.standard)), h("td", { class: "n" + (x.same ? "" : " rc-off") }, inp)];
        });
        const basis = h("input", { class: "cell", type: "text", value: r.changed ? r.basis : "", placeholder: "its source, if changed", "aria-label": `Basis, ${r.key.join(" / ")}`, "data-col": "Basis" });
        return { r, tr: h("tr", {}, ...r.key.map((k, i) => h("td", {}, cellText(t.keys[i], k))), ...cells.flat(), h("td", {}, basis)), basis,
          read: () => Object.fromEntries([...t.keys.map((k, i) => [k, r.key[i]]), ...t.figures.map((f, i) => {
            const v = cells[i][1].querySelector("input").value.trim();
            return [f, typeof (r.cells[f] || {}).standard === "number" ? v.replace(/,/g, "") : v];
          })]) };
      });
      const moved = x => t.figures.some(f => !same(x.read()[f], x.r.cells[f].card));
      const was = x => x.r.changed ? x.r.basis : "";
      const changed = () => rows.some(x => moved(x) || x.basis.value.trim() !== was(x));
      // a row's Basis as typed; a figure changed again under the Basis it had, with a source given above: the source
      const payload = source => ({ rows: rows.map(x => { const o = x.read(); const b = x.basis.value.trim();
        if (b && !(source && moved(x) && b === was(x))) o.Basis = b; return o; }) });
      const node = h("section", { class: "rs-table", "data-sheet": t.table }, h("h3", { class: "rs-th" }, t.label),
        h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": `Editing ${t.label} on ${name}'s card` },
          h("table", { class: "edit rc-edit" }, h("thead", {}, h("tr", {}, ...t.keys.map(k => h("th", { scope: "col" }, k)),
            ...t.figures.flatMap(f => [h("th", { scope: "col", class: "n" }, `Standard ${f}`), h("th", { scope: "col", class: "n" }, `${name} ${f}`)]), h("th", { scope: "col" }, "Basis"))),
          h("tbody", {}, rows.map(x => x.tr)))));
      return { t, node, changed, payload };
    });
    return parts;
  }

  async function cardView(key, want, ctx) {
    const d = await getJSON(`/api/mill-cards/${enc(key)}`);
    const name = d.name, mayEdit = can("do:edit_rates");
    const idOf = sc => (CHIPS.find(x => sc.tables.some(t => x.sheets.includes(t.table))) || { id: sc.key }).id;
    const chips = d.chips.map(sc => Object.assign({ id: idOf(sc) }, sc));
    const chip = chips.find(c => c.id === want) || chips.find(c => c.tables.some(t => t.table === want)) || chips[0];
    const strip = h("div", { class: "chips rs-chips", role: "tablist", "aria-label": `${name}'s card` });
    const head = h("div", { class: "rs-chiphead" }), line = h("p", { class: "rc-line", "aria-live": "polite" }), body = h("div", { class: "rs-chipbody" });
    let current = null, editing = null;          // editing: the chip's Edit open (its tables), so a chip clicked asks first
    const saved = h("div", { class: "ratesaved rs-saved rc-saved", "aria-live": "polite" });
    // the card saved or removed meanwhile (409), or gone (404): said, then the page drawn again on the card as it is now
    const stale = e => e && (e.status === 409 || e.status === 404);
    const refused = e => { toast(e.message, false); if (stale(e)) ctx.reload(); };

    function open(c, scrollTo) {
      current = c;
      editing = null;
      [...strip.children].forEach(b => { const on = b.dataset.chip === c.id; b.setAttribute("aria-selected", String(on)); b.classList.toggle("on", on); });
      const addr = `#ratecard/${c.id}`;
      if (decodeURIComponent(location.hash.split("?")[0]) !== addr && (want || c !== chips[0])) history.replaceState(history.state, "", addr);
      line.textContent = c.differ ? `${name}'s card: ${differWords(c.differ)} from Standard.` : `${name}'s card: every rate on this chip is the same as Standard.`;
      fill(head, mayEdit ? h("div", { class: "rs-chipacts" }, h("button", { class: "btn", type: "button", onclick: () => edit(c) }, "Edit")) : null);
      fill(body, c.tables.map(t => compareTable(t, name)));
      if (scrollTo && scrollTo !== c.tables[0].table) { const sec = [...body.querySelectorAll(".rs-table")].find(x => x.dataset.sheet === scrollTo); if (sec) { sec.classList.add("rs-asked"); sec.scrollIntoView({ block: "start" }); } }
    }

    function edit(c) {
      fill(head);
      const parts = editTables(c, name);
      editing = parts;
      const source = h("input", { type: "text", class: "rc-source", placeholder: "e.g. the mill's letter of 9 Dec 2026", "aria-label": "Where the new figures come from" });
      const msg = h("div", { "aria-live": "polite" });
      const save = h("button", { class: "btn primary", type: "button", onclick: async () => {
        const changed = parts.filter(p => p.changed());
        if (!changed.length) { toast("Nothing changed"); open(c); return; }
        save.disabled = true;
        try {
          const src = source.value.trim();
          const r = await (await postJSON(`/api/mill-cards/${enc(key)}/chip/${enc(c.key)}`, { tables: Object.fromEntries(changed.map(p => [p.t.table, p.payload(src)])),
            source: src, in_use_id: d.version })).json();
          toast(r.saved ? `${c.label} saved on ${name}'s card` : r.words || "Nothing changed");
          ctx.reload();
        } catch (e) {
          if (stale(e)) { refused(e); return; }
          fill(msg, h("div", { class: "notice err", role: "alert" }, e.message)); save.disabled = false;
        }
      } }, "Save");
      fill(body, h("label", { class: "rc-sourcel" }, h("span", {}, "Where the new figures come from"), source),
        parts.map(p => p.node), msg,
        h("div", { class: "row-actions" }, save, h("button", { class: "btn", type: "button", onclick: () => open(c) }, "Cancel")),
        h("p", { class: "sub", style: "margin:12px 0 0" }, `Saving changes ${name}'s card only. A figure the same as Standard's follows Standard; a figure changed keeps its Basis, or else the source above.`));
      const f = body.querySelector(".rc-edit input"); if (f) f.focus();
    }

    for (const c of chips) strip.append(h("button", { class: "chip", type: "button", role: "tab", "data-chip": c.id, "data-sheets": c.tables.map(t => t.table).join(" "), onclick: async () => {
      if (current === c) return;
      if (editing && editing.some(p => p.changed()) && !(await window.confirmBox("Drop the figures typed?", `The figures typed on ${current.label} are not saved yet: they go if you open ${c.label}.`, "Drop them", { danger: true }))) return;
      open(c);
    } }, c.label));
    open(chip, want);

    // who saved the card and when; its versions with Go back (do:restore_rates, answer 39); Remove card (do:edit_rates)
    const goBack = async (v, u) => {
      const yes = await window.confirmBox("Go back to this version?", `${name}'s card as saved ${v.saved_words}${v.by ? " by " + v.by : ""} (${v.reason}) becomes the card in use again, as a new version. `
        + `The card in use now is kept, so you can come back to it the same way. Every costing for ${name} is worked out again on it.`, "Go back to this version", { danger: true });
      if (!yes) return;
      try { const r = await (await postJSON(`/api/mill-cards/${enc(key)}/restore`, { version_id: v.id, in_use_id: u.id })).json(); toast(r.words); ctx.reload(); }
      catch (e) { refused(e); }
    };
    (async () => {
      let v;
      try { v = await getJSON(`/api/mill-cards/${enc(key)}/versions?limit=10`); } catch (e) { fill(saved, h("p", { class: "sub" }, "Who last saved the card could not be read: " + e.message)); return; }
      const u = v.in_use;
      fill(saved, h("p", { class: "sub savedby" }, `${name}'s card, last saved ${u.saved_words}${u.by ? " by " + u.by : ""}`, u.reason ? h("span", { class: "muted" }, ` · ${u.reason}`) : null),
        v.can_go_back && v.earlier.length ? h("details", { class: "howfold versions" }, h("summary", {}, `Earlier versions of ${name}'s card (an admin's)`),
          h("ul", { class: "verlist" }, v.earlier.map(x => h("li", { "data-version": String(x.id) }, h("span", {}, h("b", {}, x.saved_words), x.by ? ` by ${x.by}` : "", h("span", { class: "muted" }, ` · ${x.reason}`),
            x.same_as_in_use ? h("span", { class: "tag ok" }, "the same as the card in use") : null),
            x.same_as_in_use || x.removed ? null : h("button", { class: "btn", type: "button", onclick: () => goBack(x, u) }, "Go back to this version")))),
          v.more ? h("p", { class: "sub" }, "Older versions are kept too.") : null) : null);
    })();
    const remove = mayEdit ? h("button", { type: "button", class: "btn rc-remove", onclick: async () => {
      const yes = await window.confirmBox(`Remove ${name}'s card?`, `${name}'s costings use Standard rates again, for everyone. The card is kept in its versions.`, "Remove card", { danger: true });
      if (!yes) return;
      try { const r = await (await postJSON(`/api/mill-cards/${enc(key)}/remove`, { in_use_id: d.version })).json(); RPRates.setMill(""); toast(r.words); ctx.reload(); }
      catch (e) { refused(e); }
    } }, "Remove card") : null;
    const card = h("div", { class: "card rs-card rc-card" }, strip, h("div", { class: "rc-top" }, line, head), body);
    return [RPRates.bar(saved, [...CARD_INFO, d.words], h("div", { class: "rc-right" }, remove, RPRates.picker(() => ctx.reload()))), card];
  }

  RP.page("ratecard", { title: "Rate card", section: "Rates and settings", v3: true }, async (want, ctx) => {
    // drawn again after a pick (ctx.reload keeps the first address): the chip shown now
    const here = decodeURIComponent(location.hash.split("?")[0]);
    if (here.startsWith("#ratecard/")) want = here.slice("#ratecard/".length);
    const key = RPRates.mill();
    if (key) {
      try { return await cardView(key, want, ctx); }
      catch (e) { RPRates.setMill(""); toast(e.message, false); }          // the card gone meanwhile: Standard rates
    }
    const saved = h("div", { class: "ratesaved rs-saved", "aria-live": "polite" });
    const card = await RPRates.chips({ page: "ratecard", label: "Rate card", chips: CHIPS, want, saved });
    savedLine(saved, () => card.reopen());
    return [RPRates.bar(saved, INFO, RPRates.picker(() => ctx.reload())), card];
  });
})();
