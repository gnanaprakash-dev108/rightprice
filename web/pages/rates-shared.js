/* Rates and settings: what its pages share (IA v3 part E, GP, 9 Dec 2026; block FE-Rates-Shared).
   - info(label, ...lines): the ⓘ that holds a page's or a table's explanation (CLAUDE.md rule 5: one line at most on a
     page, the rest behind an ⓘ). A click opens it (a hover too, with a mouse); Esc, a click elsewhere or a second click close it.
   - bar(lead, infoLines, right): the page's one line, its ⓘ, and on the right the Mill picker (Rate card, Freight charges).
   - picker(onPick, opts): the Mill picker (part E6). The Rate card's mills come through RPRates.cards (IA v3 part F,
     web/pages/ratecard.js): list() gives the mills with a card ([{ key, name, note }]), add(anchor, done) starts
     "+ Add a mill's card" (offered to whoever may edit rates); the pick is RPRates.mill() ("" = Standard rates).
     opts, for a page with mills of its own (Freight charges: every mill with a lane): { list, add, store (where the pick is
     kept this visit; read with RPRates.mill(store)), note (the line beside Standard rates) }.
   - chips(cfg): chips, each holding one or more tables of the rate master shown one under the other with a small heading,
     and one Edit per chip (Rate card, Calculation settings). A chip may instead draw something of its own (Create cost
     checks, Tool unsure). The address names the chip: #<page>/<chip>; an old address naming a table (#rates/Dobby_Charges)
     opens the chip that holds it, scrolled to that table (GP's answer 16).
   Screens only: every table is read and saved through the same addresses as before; no rate or rule changes here. */
(function () {
  "use strict";
  const { h, fill, getJSON, api, toast, can, dataTable, editTable, savedLine, allowanceHints, skeleton } = RP.kit;
  const NO_HOVER = matchMedia("(hover: none)");

  // ------------------------------------------------------------------ the ⓘ
  let openInfo = null;
  const closeInfo = () => { if (openInfo) { openInfo.panel.hidden = true; openInfo.btn.setAttribute("aria-expanded", "false"); openInfo = null; } };
  document.addEventListener("click", e => { if (openInfo && !openInfo.wrap.contains(e.target)) closeInfo(); });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && openInfo) { const b = openInfo.btn; closeInfo(); b.focus(); } });
  function info(label, ...lines) {
    lines = lines.flat(Infinity).filter(x => x !== null && x !== undefined && x !== false && x !== "");
    if (!lines.length) return null;
    const panel = h("div", { class: "rs-infop", role: "note", hidden: true }, lines.map(x => typeof x === "string" ? h("p", {}, x) : x));
    const btn = h("button", { type: "button", class: "rs-info", "aria-label": "About " + label, "aria-expanded": "false", title: "About " + label }, "ⓘ");
    const wrap = h("span", { class: "rs-infow" }, btn, panel);
    const me = { wrap, btn, panel };
    const open = () => {
      if (openInfo === me) return;
      closeInfo(); panel.hidden = false; btn.setAttribute("aria-expanded", "true"); openInfo = me;
      // kept on the screen: it opens to the left when there is no room to the right
      panel.classList.remove("left"); const r = panel.getBoundingClientRect(); if (r.right > innerWidth - 8) panel.classList.add("left");
    };
    btn.addEventListener("click", e => { e.stopPropagation(); if (openInfo === me && !me.hovered) closeInfo(); else { me.hovered = false; open(); } });
    wrap.addEventListener("mouseenter", () => { if (!NO_HOVER.matches && openInfo !== me) { me.hovered = true; open(); } });
    wrap.addEventListener("mouseleave", () => { if (!NO_HOVER.matches && me.hovered && openInfo === me) { me.hovered = false; closeInfo(); } });
    return wrap;
  }

  // ------------------------------------------------------------------ the page's one line, its ⓘ, and the picker
  function bar(lead, infoLines, right) {
    return h("div", { class: "rs-bar" }, h("div", { class: "rs-lead" }, lead, info("this page", infoLines)), right ? h("div", { class: "rs-right" }, right) : null);
  }

  // ------------------------------------------------------------------ the Mill picker (part E6)
  const MILL_KEY = "rp-rates-mill";
  const cards = { list: async () => [], add: null };
  const mill = (store = MILL_KEY) => { try { return sessionStorage.getItem(store) || ""; } catch (e) { return ""; } };
  const setMill = (k, store = MILL_KEY) => { try { k ? sessionStorage.setItem(store, k) : sessionStorage.removeItem(store); } catch (e) { /* this visit only */ } };
  function picker(onPick, opts) {
    opts = opts || {};
    const store = opts.store || MILL_KEY, listOf = opts.list || (() => cards.list()), addOf = "add" in opts ? opts.add : cards.add;
    const mill_ = () => mill(store), setMill_ = k => setMill(k, store);
    const btn = h("button", { type: "button", class: "rs-pick", "aria-haspopup": "menu", "aria-expanded": "false" });
    const menu = h("div", { class: "rs-pmenu", role: "menu", hidden: true });
    const wrap = h("div", { class: "rs-pickw" }, btn, menu);
    let known = [];
    const nameOf = k => (known.find(c => c.key === k) || {}).name;
    const label = () => { btn.textContent = ""; btn.append("Mill: ", h("b", {}, nameOf(mill_()) || "Standard rates"), " ▾"); };
    const close = () => { menu.hidden = true; btn.setAttribute("aria-expanded", "false"); };
    const item = (key, name, note) => h("button", { type: "button", role: "menuitemradio", class: "rs-pitem" + (mill_() === key ? " on" : ""), "aria-checked": String(mill_() === key),
      "data-mill": key, onclick: () => { close(); if (mill_() === key) return; setMill_(key); label(); if (onPick) onPick(key); } }, h("span", {}, name), h("span", { class: "rs-pnote" }, note));
    const draw = () => fill(menu, h("div", { class: "rs-phead" }, "Rates for"),
      item("", "Standard rates", opts.note || "every other mill"),
      known.map(c => item(c.key, c.name, c.note || "own card")),
      addOf && can("do:edit_rates") ? [h("div", { class: "rs-psep", role: "separator" }),
        h("button", { type: "button", role: "menuitem", class: "rs-padd", onclick: () => { close(); addOf(btn, async key => { if (key) setMill_(key); await refresh(); if (onPick) onPick(mill_()); }); } }, "+ Add a mill's card")] : null);
    async function refresh() {
      try { known = await listOf() || []; } catch (e) { known = []; }
      if (mill_() && !nameOf(mill_())) {          // a card gone (or none yet): Standard rates, and the page drawn on them
        setMill_(""); if (onPick) onPick("");
      }
      label(); draw();
    }
    btn.addEventListener("click", e => { e.stopPropagation(); const show = menu.hidden; close(); if (show) { draw(); menu.hidden = false; btn.setAttribute("aria-expanded", "true"); const f = menu.querySelector(".rs-pitem.on"); if (f) f.focus(); } });
    // one document listener per picker, taken off once the picker has left the page (a click before it is placed keeps it)
    let placed = false;
    const away = e => { if (!wrap.isConnected) { if (placed) document.removeEventListener("click", away); return; } placed = true; if (!wrap.contains(e.target)) close(); };
    document.addEventListener("click", away);
    wrap.addEventListener("keydown", e => { if (e.key === "Escape" && !menu.hidden) { e.stopPropagation(); close(); btn.focus(); } });
    label(); refresh();
    return wrap;
  }

  // ------------------------------------------------------------------ chips of tables, one Edit per chip
  // a switch the app keeps for itself in Calculation settings (not a setting of the costing) is not listed with them: an
  // admin finds it under "Details" (it stays in the table, and in Edit)
  const SWITCHES = ["Blend yarn placeholders added", "Fibre yarn placeholders added"];
  const label = sheet => (RP.state.meta && RP.state.meta.tables && RP.state.meta.tables[sheet]) || sheet.replace(/_/g, " ");
  const editable = sheet => RP.state.meta.editable.includes(sheet) && can("do:edit_rates");

  async function tableView(sheet, t) {
    const k = t.columns.indexOf("Setting");
    const own = sheet === "Settings" && k >= 0 ? t.rows.filter(r => SWITCHES.includes(r[k])) : [];
    const shown = own.length ? Object.assign({}, t, { rows: t.rows.filter(r => !own.includes(r)) }) : t;
    const hints = allowanceHints(sheet, t);
    return h("section", { class: "rs-table", "data-sheet": sheet },
      h("h3", { class: "rs-th" }, label(sheet), hints ? info(label(sheet), hints) : null),
      dataTable(shown, { filter: shown.rows.length > 12, label: t.label }),
      own.length && can("do:edit_rates") ? h("details", { class: "howfold" }, h("summary", {}, "Details for an admin"),
        h("p", {}, "Switches the app keeps for itself in this table (not settings of the costing):"), dataTable(Object.assign({}, t, { rows: own }), { label: "Switches the app keeps" })) : null);
  }

  /* cfg: { page (its address), label (the chips' name), chips: [{ id, label, sheets: [...] } or { id, label, draw: async box
     => nodes, need }], want (the part of the address after "/"), saved (an element: who last saved the rates, with Go back) } */
  async function chips(cfg) {
    const list = cfg.chips.filter(c => !c.need || can(c.need));
    const wanted = cfg.want || "";
    const chip = list.find(c => c.id === wanted) || list.find(c => (c.sheets || []).includes(wanted)) || list[0];
    const strip = h("div", { class: "chips rs-chips", role: "tablist", "aria-label": cfg.label });
    const head = h("div", { class: "rs-chiphead" }), body = h("div", { class: "rs-chipbody" });
    let current = null, drawn = false;
    const editBtn = h("button", { class: "btn", type: "button", onclick: () => edit(current) }, "Edit");
    const card = h("div", { class: "card rs-card" }, strip, head, body);

    async function open(c, scrollTo) {
      current = c;
      [...strip.children].forEach(b => { const on = b.dataset.chip === c.id; b.setAttribute("aria-selected", String(on)); b.classList.toggle("on", on); });
      // the address names the chip shown (an old table address becomes its chip's)
      const want = `#${cfg.page}/${c.id}`;
      if ((c !== list[0] || wanted || drawn) && decodeURIComponent(location.hash.split("?")[0]) !== want) history.replaceState(history.state, "", want);
      drawn = true;
      editBtn.hidden = true;
      fill(head);
      fill(body, skeleton("table"));
      try {
        if (c.draw) { fill(body, await c.draw(body)); return; }
        const tables = await Promise.all(c.sheets.map(s => getJSON("/api/table/" + s)));
        if (current !== c) return;
        fill(body, await Promise.all(c.sheets.map((s, i) => tableView(s, tables[i]))));
        editBtn.hidden = !c.sheets.some(editable);
        fill(head, h("div", { class: "rs-chipacts" }, editBtn));
        if (scrollTo && scrollTo !== c.sheets[0]) { const sec = [...body.querySelectorAll(".rs-table")].find(x => x.dataset.sheet === scrollTo); if (sec) { sec.classList.add("rs-asked"); sec.scrollIntoView({ block: "start" }); } }
      } catch (e) { fill(body, h("div", { class: "notice err" }, e.message)); }
    }

    // one Edit for the chip's tables: each editable table as inputs, one Save; a table not changed is not saved again
    async function edit(c) {
      editBtn.hidden = true;
      let parts;
      try { parts = await Promise.all(c.sheets.filter(editable).map(async s => [s, editTable(await getJSON("/api/table/" + s), s, null, { parts: true })])); }
      catch (e) { fill(body, h("div", { class: "notice err" }, e.message)); return; }
      const msg = h("div", { "aria-live": "polite" });
      const bases = parts.map(([, p]) => p.base).filter(v => v != null);
      let base = bases.length ? Math.min(...bases) : null;
      const done = async () => { await open(c); if (cfg.saved) savedLine(cfg.saved, () => open(current)); };
      const save = h("button", { class: "btn primary", type: "button", onclick: async () => {
        const changed = parts.filter(([, p]) => p.changed());
        if (!changed.length) { toast("Nothing changed"); await done(); return; }
        save.disabled = true;
        const saved = [];
        for (const [s, p] of changed) {
          // a table saved becomes its own baseline, so a second Save after a later table failed does not save it again.
          // base_version: the rate version the tables were read at (the oldest, if read across a save); each save of ours
          // moves it on, so the chip's next table is refused only for someone else's save (409), never for our own
          try {
            const rows = p.rows();
            const r = await (await api("/api/table/" + s, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ columns: p.columns, rows, base_version: base }) })).json();
            if (r.rate_version != null) base = r.rate_version;
            p.saved(rows); saved.push(label(s));
          }
          catch (e) {
            fill(msg, h("div", { class: "notice err", role: "alert", "data-stale": e.status === 409 ? "rates" : null }, `${label(s)}: ${e.message}`, saved.length ? ` (${saved.join(", ")} saved)` : ""));
            save.disabled = false; if (saved.length) { RP.state.meta = await getJSON("/api/meta"); RP.state.dash = null; }
            return;
          }
        }
        RP.state.meta = await getJSON("/api/meta"); RP.state.dash = null;
        toast("Saved to the rate master"); await done();
      } }, "Save");
      fill(head);
      fill(body, parts.map(([s, p]) => h("section", { class: "rs-table", "data-sheet": s }, h("h3", { class: "rs-th" }, label(s)), p.node)), msg,
        h("div", { class: "row-actions" }, save, h("button", { class: "btn", type: "button", onclick: done }, "Cancel")),
        h("p", { class: "sub", style: "margin:12px 0 0" }, "Saving changes the rate master for every costing from now on."));
      const f = body.querySelector("input"); if (f) f.focus();
    }

    for (const c of list) {
      strip.append(h("button", { class: "chip", type: "button", role: "tab", "data-chip": c.id, "data-sheets": (c.sheets || []).join(" "), onclick: () => { if (current !== c) open(c); } }, c.label));
    }
    await open(chip, wanted);
    card.reopen = () => open(current);          // the rates changed (Go back): the chip shown drawn again
    return card;
  }

  window.RPRates = { info, bar, picker, chips, cards, mill, setMill };
})();
