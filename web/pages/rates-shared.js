/* Rates and settings: what its pages share (IA v3 part E, GP, 9 Dec 2026; block FE-Rates-Shared). Dec 11 parts E, F, G
   (GP, 11-12 Dec 2026): the three sheets (Mill rate card, Freight charges, Calculation settings) edit in one way, here.
   - info(label, ...lines): the ⓘ that holds a page's or a table's explanation (CLAUDE.md rule 5: one line at most on a
     page, the rest behind an ⓘ). A click opens it (a hover too, with a mouse); Esc, a click elsewhere or a second click close it.
   - bar(lead, infoLines, right): the page's one line, its ⓘ, and on the right its buttons.
   - ui: the few controls the sheets draw themselves (a button, a drop-down, a text box, a pop-up, a question), in one
     place, so that moving them to the new look is one change.
   - sheet(opts): the one editing engine (E9-E14, F4, G11). Tables of the rate master (or of a mill's card, or of the app's
     settings) are held once; each "view" draws some of a table's columns as a small card. For whoever may edit (opts.edit)
     every figure is a box, always: a changed box turns yellow (--rp-edited); a Placeholder figure is a white box with an
     amber edge and ⚠ ("Placeholder: no data behind it"); Tab and Shift+Tab go along a row, Enter down a column, Esc puts
     the box back; a figure may be typed with Indian commas. Class_Defaults' fractions show as % (0.05 shows 5; 5 typed
     stores 0.05), and a figure not changed is sent back exactly as it was read. Each figure box is as wide as the longest
     figure in its column (C22): a plain input sized from its content, the table laid out by its content.
   - actions(cfg): Undo changes and "Save · N changes", the one source line (when a changed table keeps a Basis), the
     check first ("check": true) and the warning when a Placeholder row's other figures will count as checked too (GP's
     answer 2a), the refusals in plain words (a save since: 409, the boxes kept), and leaving with changes (E15).
   Screens only: every figure is read and saved through the server's addresses (track 2, part D); no rate or rule here. */
(function () {
  "use strict";
  const { h, fill, toast, can, cellText, words, allowanceHints } = RP.kit;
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

  // ------------------------------------------------------------------ the page's one line, its ⓘ, and its buttons
  function bar(lead, infoLines, right) {
    return h("div", { class: "rs-bar" }, h("div", { class: "rs-lead" }, lead, info("this page", infoLines)), right ? h("div", { class: "rs-right" }, right) : null);
  }

  // ------------------------------------------------------------------ the controls (one place: the new look swaps them here)
  const ui = {
    button: (label, o = {}) => h("button", { type: "button", class: "btn" + (o.primary ? " primary" : "") + (o.cls ? " " + o.cls : ""), onclick: o.onclick || null,
      disabled: o.disabled || null, "aria-label": o.aria || null, title: o.title || null, "data-act": o.act || null }, label),
    link: (label, o = {}) => h("button", { type: "button", class: "rs-link" + (o.cls ? " " + o.cls : ""), onclick: o.onclick || null, "aria-label": o.aria || null }, label),
    select: (choices, value, o = {}) => {
      const list = choices.includes(value) || value === null || value === undefined || value === "" ? choices : [value, ...choices];
      const s = h("select", { class: "rs-sel" + (o.cls ? " " + o.cls : ""), "aria-label": o.aria || null, disabled: o.disabled || null },
        o.blank ? h("option", { value: "" }, o.blank) : null, list.map(c => h("option", { value: c, selected: String(c) === String(value ?? "") || null }, c)));
      if (value === null || value === undefined || value === "") s.value = "";
      return s;
    },
    input: (o = {}) => h("input", { type: o.type || "text", class: "rs-text" + (o.cls ? " " + o.cls : ""), value: o.value ?? "", placeholder: o.placeholder || null,
      "aria-label": o.aria || null, autocomplete: "off", inputmode: o.inputmode || null }),
    popup: (title, body, buttons, cls) => { const s = window.dialog(title, body, buttons); if (cls) s.querySelector(".dialog").classList.add(cls); return s; },
    ask: (title, body, yes, o) => window.confirmBox(title, body, yes, o),
  };

  // a heading on two lines at most, broken at a word (C23): the split that keeps the longer line shortest
  function twoLines(text) {
    const w = String(text).split(" ");
    if (w.length < 2) return text;
    let best = 1, len = Infinity;
    for (let i = 1; i < w.length; i++) { const m = Math.max(w.slice(0, i).join(" ").length, w.slice(i).join(" ").length); if (m < len) { len = m; best = i; } }
    return [h("span", { class: "rs-hl" }, w.slice(0, best).join(" ")), " ", h("span", { class: "rs-hl" }, w.slice(best).join(" "))];
  }

  // ------------------------------------------------------------------ figures as the boxes show them
  const blank = v => v === null || v === undefined || (typeof v === "string" && v.trim() === "");
  const isPh = basis => /^Placeholder/.test(String(basis || "").trim());
  const tidyNum = x => Number(Number(x).toPrecision(12));
  // a number with every digit as stored (G3), Indian grouping from 1,000
  const numText = v => { const x = tidyNum(v); return Math.abs(x) >= 1000 ? x.toLocaleString("en-IN", { maximumFractionDigits: 12 }) : String(x); };
  const pctText = v => numText(tidyNum(Number(v) * 100));
  // a typed figure: FE-Kit's one rule, the server's too (a plain decimal, commas only as real Indian or Western grouping)
  const numOf = t => RP.kit.typedNumber(t);
  const isNum = t => numOf(t) !== null;
  const PH_WORDS = "Placeholder: no data behind it";

  /* sheet(opts): opts.edit (boxes; else plain figures), opts.card (a mill's sheet: Standard's figure beside each), opts.onCount(n)
     t = s.table(name, { label, columns, rows, keys, pct: [cols], numeric: [cols], choices: {col: [..] | row => [..]},
                         basis: row index => its Basis (Placeholder rows), std: [rows] (a mill's sheet: Standard's rows) }) */
  function sheet(opts = {}) {
    const tables = {}, order = [];
    let counter = () => {};
    const s = { tables, order, edit: !!opts.edit, card: !!opts.card };

    function cellShown(t, ci, v) {
      if (blank(v)) return "";
      if (typeof v === "number") return t.pct.has(t.columns[ci]) ? pctText(v) : numText(v);
      if (t.pct.has(t.columns[ci]) && isNum(v)) return pctText(numOf(v));          // a % stored as text, read as its number
      return String(v);
    }
    function table(name, d) {
      const t = { name, label: d.label || name, columns: d.columns.slice(), keys: d.keys || [d.columns[0]], pct: new Set(d.pct || []), choices: d.choices || {},
        views: [], rows: [], removed: [], base: d.base, extra: d.extra || {} };
      const numericCol = c => (d.numeric || []).includes(c) || (!t.choices[c] && d.rows.length > 0 && d.rows.every(r => blank(r[d.columns.indexOf(c)]) || typeof r[d.columns.indexOf(c)] === "number")
        && d.rows.some(r => typeof r[d.columns.indexOf(c)] === "number"));
      t.numeric = new Set(t.columns.filter(numericCol));
      d.rows.forEach((r, i) => t.rows.push(rowOf(t, r, { std: d.std ? d.std[i] : null, ph: d.basis ? isPh(d.basis(i)) : false })));
      tables[name] = t; order.push(name);
      return t;
    }
    function rowOf(t, raw, o = {}) {
      const r = { t, raw, isNew: !raw, ph: !!o.ph, std: o.std || null, removed: false, trs: [] };
      r.cells = t.columns.map((c, ci) => {
        const v = raw ? raw[ci] : null, text = cellShown(t, ci, v);
        return { ci, orig: v, saved: text, text, boxes: [], std: r.std ? r.std[ci] : undefined };
      });
      return r;
    }
    const cellChanged = (t, c) => t.numeric.has(t.columns[c.ci]) || isNum(c.saved) ? !(isNum(c.text) && isNum(c.saved) ? Math.abs(numOf(c.text) - numOf(c.saved)) < 1e-12 : c.text.trim() === c.saved.trim())
      : c.text.trim() !== c.saved.trim();
    s.cellChanged = cellChanged;
    // what a figure is sent as: as read when not changed; else Class_Defaults' % back to its fraction (6 decimals), a
    // number as a number (Indian commas dropped), words as typed; a blank as nothing (the server names the row)
    function newValue(t, c) {
      const col = t.columns[c.ci], tx = c.text.trim();
      if (tx === "") return null;
      if (t.pct.has(col) && isNum(tx)) return Number((numOf(tx) / 100).toFixed(6));
      if (numCell(t, c) && isNum(tx)) return numOf(tx);
      return tx;
    }
    // a mill's sheet: a figure typed back to Standard's (as shown) sends Standard's figure exactly as stored
    const sendValue = (t, c) => !cellChanged(t, c) ? c.orig : s.card && c.std !== undefined && sameAsStd(t, c) ? c.std : newValue(t, c);
    // a cell that holds a number (its column's figures, a % column, or a figure read as a number)
    function numCell(t, c) { const col = t.columns[c.ci]; return t.numeric.has(col) || t.pct.has(col) || typeof c.orig === "number"; }
    // a figure typed that is not a number by the one rule ("1,45", "0x10", "1e2"): its box marked, Save refused naming it
    const badNum = (t, c) => numCell(t, c) && c.text.trim() !== "" && !isNum(c.text) && (c.text !== c.saved);
    s.sendValue = sendValue;
    s.count = () => order.reduce((n, k) => { const t = tables[k];
      return n + t.removed.length + t.rows.reduce((m, r) => m + (r.isNew ? 1 : r.cells.filter(c => !c.auto && cellChanged(t, c)).length), 0); }, 0);
    s.changedTables = () => order.filter(k => { const t = tables[k]; return t.removed.length || t.rows.some(r => r.isNew || r.cells.some(c => cellChanged(t, c))); });
    // a table whose figures (not only its rows' order or a removal) changed: its source is asked for
    s.figuresChanged = k => { const t = tables[k]; return t.rows.some(r => r.isNew || r.cells.some(c => cellChanged(t, c))); };
    s.onCount = f => { counter = f; };
    const recount = () => counter(s.count());

    // ---------------------------------------------------------------- drawing a cell
    function paint(t, r, c) {
      const changed = r.isNew ? c.text.trim() !== "" : cellChanged(t, c);
      for (const b of c.boxes) {
        b.wrap.classList.toggle("rs-edited", !!changed);
        const bad = badNum(t, c);
        b.wrap.classList.toggle("rs-bad", bad);
        if (bad) b.el.setAttribute("aria-invalid", "true"); else b.el.removeAttribute("aria-invalid");
        if (b.el.value !== c.text) b.el.value = c.text;
        if (s.card && c.std !== undefined) {
          const differs = !sameAsStd(t, c);
          b.td.classList.toggle("rs-differ", differs);
          b.stdLine.hidden = !differs;
        }
      }
    }
    function sameAsStd(t, c) {
      const std = cellShown(t, c.ci, c.std);
      return isNum(c.text) && isNum(std) ? Math.abs(numOf(c.text) - numOf(std)) < 1e-12 : c.text.trim() === std.trim();          // at the shown precision
    }
    function setText(t, r, c, v, from, auto) {
      c.text = v; c.touched = true; c.auto = !!auto;
      for (const b of c.boxes) if (b.el !== from) b.el.value = v;
      paint(t, r, c);
      fitColumn(t, c.ci);
      recount();
    }
    // C22: a figure box as wide as the longest figure in its column (each view's table: its own boxes of that column)
    function fitColumn(t, ci) {
      for (const v of t.views) {
        const boxes = v.boxesOf(ci);
        if (!boxes.length) continue;
        const n = Math.max(2, (t.minW || {})[ci] || 0, ...boxes.map(b => Math.max(String(b.el.value || "").length, String(b.el.placeholder || "").length)));
        boxes.forEach(b => { if (b.el.tagName === "INPUT") { b.el.size = n + 1; b.el.style.setProperty("--w", n + "ch"); } });
      }
    }

    function box(t, r, c, label, o = {}) {
      const col = t.columns[c.ci];
      const choices = typeof t.choices[col] === "function" ? t.choices[col](r) : t.choices[col];
      let el;
      if (choices) {
        el = ui.select(choices, c.text, { aria: label, cls: "rs-in", blank: r.isNew ? "Choose" : null });
        el.addEventListener("change", () => setText(t, r, c, el.value, el));
      } else {
        const num = numCell(t, c);
        el = h("input", { type: "text", class: "cell rs-in" + (num ? " n" : ""), value: c.text, inputmode: num ? "decimal" : null, "aria-label": label,
          autocomplete: "off", spellcheck: "false", "data-col": col });
        el.addEventListener("input", () => setText(t, r, c, el.value, el));
      }
      el.dataset.col = col;
      el.addEventListener("keydown", e => keys(e, t, r, c, el));
      const wrap = h("span", { class: "rs-box" + (r.ph && !r.isNew && !o.word ? " rs-ph" : "") }, el,
        r.ph && !r.isNew && !o.word ? h("span", { class: "rs-phmark", "aria-hidden": "true" }, "⚠") : null);
      if (r.ph && !r.isNew && !o.word) { wrap.title = PH_WORDS; el.setAttribute("aria-description", PH_WORDS); }
      el.rsCell = { t, r, c };
      const b = { el, wrap, td: null, stdLine: null };
      c.boxes.push(b);
      return b;
    }
    // the keys (E12): Tab / Shift+Tab along a row (the browser's own), Enter down a column, Esc puts the box back
    function keys(e, t, r, c, el) {
      if (e.key === "Escape") {
        if (c.text !== c.saved) { e.preventDefault(); e.stopPropagation(); setText(t, r, c, c.saved, null); el.value = c.saved; el.select && el.select(); }
        return;
      }
      if (e.key === "Enter" && el.tagName === "INPUT") {
        e.preventDefault();
        const tb = el.closest("tbody"); if (!tb) return;
        const col = el.closest("td").cellIndex;
        const rows = [...tb.rows].filter(x => !x.hidden);
        const at = rows.indexOf(el.closest("tr"));
        const step = e.shiftKey ? -1 : 1;
        for (let i = at + step; i >= 0 && i < rows.length; i += step) {
          const nx = rows[i].cells[col] && rows[i].cells[col].querySelector("input, select");
          if (nx) { nx.focus(); if (nx.select) nx.select(); return; }
        }
      }
    }

    /* view(name, spec): one small card of a table. spec: { title, cols: [[column, heading]], id, info (nodes), add (a + Row),
       limit (the first N, then "Show all N"), filter (row => shown), extra (nodes under the table), hints (the table's ⓘ) } */
    function view(name, spec) {
      const t = tables[name];
      const cols = spec.cols.map(([c, head, o]) => ({ ci: t.columns.indexOf(c), col: c, head, o: o || {} })).filter(x => x.ci >= 0);
      t.minW = t.minW || {};
      cols.forEach(x => { if (x.o.min) t.minW[x.ci] = x.o.min; });
      const isFig = x => !t.keys.includes(x.col) && !x.o.word;
      const body = h("tbody");
      const v = { t, spec, cols, body, boxesOf: ci => t.rows.filter(r => !r.removed).flatMap(r => r.cells[ci].boxes.filter(b => body.contains(b.el))) };
      let showAll = !spec.limit;
      const rowName = r => t.keys.map(k => r.cells[t.columns.indexOf(k)].text).filter(Boolean).join(" / ") || "new row";
      function tr(r) {
        const cells = cols.map(x => {
          const c = r.cells[x.ci], fig = isFig(x);
          const td = h("td", { class: (fig && (t.numeric.has(x.col) || typeof c.orig === "number") ? "n" : "") + (fig ? " rs-fig" : " rs-word"), "data-col": x.col });
          if (s.edit && (fig || r.isNew) && !(typeof x.o.readonly === "function" ? x.o.readonly(r) : x.o.readonly)) {
            const b = box(t, r, c, `${x.head}, ${rowName(r)}`, { word: !fig });
            b.td = td;
            if (x.o.placeholder) b.el.placeholder = x.o.placeholder;
            td.append(b.wrap);
            if (s.card && fig && c.std !== undefined) {
              b.stdLine = h("div", { class: "rs-std", hidden: true }, "Std ", cellShown(t, c.ci, c.std));
              td.append(b.stdLine);
            }
            // a new Mill sheet terms row: its Reference column too (rules: a row with it blank is ignored)
            if (r.isNew && x.o.withNew) for (const extra of x.o.withNew) {
              const ec = r.cells[t.columns.indexOf(extra[0])];
              if (ec) { const eb = box(t, r, ec, `${extra[1]}, new row`, { word: true }); eb.td = td; eb.el.placeholder = extra[1]; td.append(h("div", { class: "rs-also" }, eb.wrap)); }
            }
          } else if (fig) {
            const shown = c.text;
            const differs = s.card && c.std !== undefined && !sameAsStd(t, c);
            if (differs) td.classList.add("rs-differ");
            td.append(h("span", { class: "rs-fixed" + (r.ph ? " rs-phfixed" : ""), title: r.ph ? PH_WORDS : null }, shown, r.ph ? h("span", { class: "rs-phmark", "aria-hidden": "true" }, " ⚠") : null));
            if (differs) td.append(h("div", { class: "rs-std" }, "Std ", cellShown(t, c.ci, c.std)));
          } else { const w = cellText(x.col, c.orig); td.append(h("span", { class: "rs-cut", title: String(w).length > 24 ? w : null }, w)); }
          return td;
        });
        const row = h("tr", { class: r.isNew ? "rs-new" : null }, cells,
          s.edit && spec.add ? h("td", { class: "rs-x" }, h("button", { type: "button", class: "rs-del", "aria-label": `Remove ${rowName(r)}`, title: "Remove this row",
            onclick: () => remove(r) }, "×")) : null);
        r.trs.push(row);
        return row;
      }
      const head = h("tr", {}, cols.map(x => h("th", { scope: "col", class: isFig(x) && t.numeric.has(x.col) ? "n" : null }, twoLines(x.head))), s.edit && spec.add ? h("th", { class: "rs-x" }, h("span", { class: "visually-hidden" }, "Remove")) : null);
      const shown = () => t.rows.filter(r => !r.removed && (!spec.filter || spec.filter(r)));
      const more = h("div", { class: "rs-more" });
      function drawRows() {
        t.rows.forEach(r => { r.trs = r.trs.filter(x => !body.contains(x)); });
        for (const r of t.rows) for (const c of r.cells) c.boxes = c.boxes.filter(b => !body.contains(b.el));
        const list = shown();
        const cut = showAll ? list : list.filter((r, i) => i < spec.limit || r.isNew);
        fill(body, cut.map(tr));
        fill(more, !showAll && list.length > cut.length ? ui.link(`Show all ${list.length}`, { onclick: () => { showAll = true; drawRows(); } }) : null);
        for (const r of t.rows) for (const c of r.cells) paint(t, r, c);
        cols.forEach(x => fitColumn(t, x.ci));
      }
      v.drawRows = drawRows;
      t.views.push(v);
      const addBtn = s.edit && spec.add ? ui.link("+ Row", { cls: "rs-add", aria: `Add a row to ${spec.title}`, onclick: () => add(t, v) }) : null;
      const card = h("section", { class: "card rs-table", "data-sheet": spec.dataSheet === undefined ? name : spec.dataSheet || null, "data-table": name, "data-view": spec.id || name, id: spec.anchor || null },
        h("div", { class: "rs-cardhead" }, h("h3", { class: "rs-th" }, spec.title, spec.hints === false ? null : info(spec.title, spec.hints || allowanceHints(name, { columns: t.columns, rows: t.rows.map(r => r.raw || []) }))), addBtn),
        h("div", { class: "rs-wrap", role: "region", "aria-label": spec.title, tabindex: s.edit ? null : "0" },
          h("table", { class: "rs-grid" }, h("thead", {}, head), body)), more, spec.extra || null);
      drawRows();
      card.rsView = v;
      return card;
    }

    // + Row (Standard only): a row at the bottom of the table, shown on every view of it; its words are boxes too
    function add(t, from) {
      const r = rowOf(t, null);
      t.rows.push(r);
      for (const v of t.views) v.drawRows();
      recount();
      const first = r.cells.flatMap(c => c.boxes).find(b => from.body.contains(b.el));
      if (first) first.el.focus();
    }
    function remove(r) {
      const t = r.t;
      if (r.isNew) t.rows.splice(t.rows.indexOf(r), 1);
      else { r.removed = true; t.removed.push(r); }
      for (const v of t.views) v.drawRows();
      recount();
    }
    // Undo changes: every box back to the last saved figure, new rows gone, removed rows back
    s.undo = () => {
      for (const k of order) {
        const t = tables[k];
        t.rows = t.rows.filter(r => !r.isNew);
        t.rows.forEach(r => { r.removed = false; r.cells.forEach(c => { c.text = c.saved; c.touched = false; c.auto = false; }); });
        t.removed = [];
        for (const v of t.views) v.drawRows();
      }
      recount();
    };
    s.view = view;
    // a cell set from the page (Freight charges: a factory location typed on one lane fills every lane of its code)
    // (auto: set by the page as a consequence of another change, not counted as a change of its own)
    s.setCell = (r, ci, text, auto) => setText(r.t, r, r.cells[ci], text, null, auto);
    s.table = table;
    s.isPh = isPh;
    s.shown = cellShown;
    // a new row's blank figure, said before anything is sent: the card and the row (E13)
    s.blanks = () => {
      const out = [];
      for (const k of order) {
        const t = tables[k];
        t.rows.forEach((r, i) => {
          if (r.removed || !r.isNew) return;
          for (const v of t.views) for (const x of v.cols) {
            const c = r.cells[x.ci];
            if (c.text.trim() === "") { out.push(`${v.spec.title}: the new row ${i + 1} has no ${x.head}: fill it in, or remove the row (×)`); return; }
            for (const extra of (x.o.withNew || [])) { const ec = r.cells[t.columns.indexOf(extra[0])]; if (ec && ec.text.trim() === "") { out.push(`${v.spec.title}: the new row ${i + 1} has no ${extra[1]}: fill it in, or remove the row (×)`); return; } }
          }
        });
        // a figure that is not a number by the one rule, named with its card and row
        t.rows.forEach((r, i) => {
          if (r.removed) return;
          for (const v of t.views) for (const x of v.cols) {
            const c = r.cells[x.ci];
            if (!badNum(t, c)) continue;
            const words = t.keys.map(k => r.cells[t.columns.indexOf(k)].text).filter(Boolean).join(" / ");
            out.push(`${v.spec.title}: ${x.head} in row ${i + 1}${words ? ` (${words})` : ""} is not a number: "${c.text.trim()}" (a plain figure; commas only as in 1,23,456.50)`);
          }
        });
      }
      return [...new Set(out)];
    };
    // a table's rows as the server's PUT /api/tables takes them: every column, every row in order, a figure not changed as read
    s.rowsOf = (k, fillNew) => {
      const t = tables[k];
      return t.rows.filter(r => !r.removed).map(r => r.cells.map(c => r.isNew ? (fillNew && fillNew(t, r, c.ci) !== undefined ? fillNew(t, r, c.ci) : newValue(t, c)) : sendValue(t, c)));
    };
    // a mill's sheet: the rows with a changed figure, as {column: value}, keys and figures (the card keeps only those that
    // differ from Standard). A row not touched is not sent: the server keeps what the card holds for it, so a row read as
    // Standard's figures is never written onto the card as they were when the page was read
    s.cardRows = (k, figs) => {
      const t = tables[k];
      return t.rows.filter(r => !r.removed && figs.some(col => { const c = r.cells[t.columns.indexOf(col)]; return c && cellChanged(t, c); })).map(r => Object.fromEntries([...t.keys, ...figs].map(col => { const c = r.cells[t.columns.indexOf(col)]; return [col, t.keys.includes(col) ? c.orig : sendValue(t, c)]; })));
    };
    return s;
  }

  // ------------------------------------------------------------------ leaving with changes (E15)
  // the router's hook (track 1: RP.beforeLeave(fn) -> unregister; fn() null when nothing is unsaved, else { label, save });
  // until it is there, the browser's own warning when the tab closes
  let unguard = null, guardFn = null, guardHash = null, passHash = null, asking = false;
  window.addEventListener("beforeunload", e => { if (!RP.beforeLeave && guardFn && guardFn()) { e.preventDefault(); e.returnValue = ""; } });
  function guard(fn) {
    if (unguard) { try { unguard(); } catch (e) { /* gone */ } unguard = null; }
    guardFn = fn;
    guardHash = fn ? location.hash : null;
    passHash = null;
    if (RP.beforeLeave) unguard = RP.beforeLeave(fn);
  }
  // Until the router has RP.beforeLeave (track 1): leaving by an address change (the side menu, the phone's bottom bar,
  // Back, an in-page link) asks first. The router calls RP.holdRoute() before drawing a page (web/rightcost.js route);
  // true: hold. The sheet's address is put back without drawing anything, then the question: Stay keeps every box as
  // typed; Discard, or a Save that went through, goes on to the address asked for. With RP.beforeLeave there, nothing here.
  const pageOf = a => decodeURIComponent(String(a || "").replace(/^#/, "")).split("?")[0];
  const onlyPopup = (a, b) => pageOf(a) === pageOf(b) && /[?&]new=/.test(decodeURIComponent(b));          // ?new=: a popup over the same page
  // how the address changed (the Navigation API, where the browser has it): "traverse" is Back or Forward
  let lastNav = null;
  if (window.navigation && navigation.addEventListener) navigation.addEventListener("navigate", e => { lastNav = { type: e.navigationType, url: e.destination && e.destination.url }; });
  const unsaved = to => !RP.beforeLeave && guardHash !== null && !!guardFn && !onlyPopup(guardHash, to) && !!guardFn();
  // to: the address asked for (default: the address now); replace: the phone's open menu sheet asks (its step closed
  // first; on Discard the page takes the sheet's step, as without the question)
  RP.holdRoute = (to, replace) => {
    if (RP.beforeLeave) return false;
    to = to || location.hash;
    if (passHash !== null && decodeURIComponent(to) === decodeURIComponent(passHash)) { passHash = null; return false; }          // the question answered: used up
    // the same address (the page already open picked again in the menu): the shell keeps the page as it is (renderPage
    // keeps a page box of the same address), so nothing is lost and nothing is asked
    if (decodeURIComponent(to) === decodeURIComponent(guardHash) || !unsaved(to)) return false;
    const back = !replace && lastNav && lastNav.type === "traverse" && lastNav.url && lastNav.url.endsWith(to);
    lastNav = null;
    // the sheet's address back as a step of its own, nothing drawn: after Back it is the step Back left, so Back asks again
    // (a replaced step would leave two of the sheet's steps, and the next Back would do nothing)
    if (location.hash !== guardHash) history.pushState(null, "", guardHash || location.pathname + location.search);
    if (asking && document.querySelector(".dialog.rs-leave")) return true;          // the question is already up
    asking = true;
    confirmLeave().then(ok => { asking = false; if (ok) go(to, back ? "back" : replace ? "replace" : null); }, () => { asking = false; });
    return true;
  };
  RP.holdRoute.wants = to => decodeURIComponent(to) !== decodeURIComponent(guardHash) && unsaved(to);
  // on to an address, the question already answered: the router is not held for it again (the pass is used up there).
  // how: "back" (it was Back: Back again, so the sheet's step is left behind, not added), "replace" (the phone's menu
  // sheet: the page takes the sheet's step), else a new step (the same address: drawn again)
  function go(to, how) {
    passHash = to;
    if (how === "back") history.back();
    else if (how === "replace") { history.replaceState(null, "", to); if (typeof route === "function") route(); }
    else if (location.hash === to) { if (typeof route === "function") route(); }
    else location.hash = to;
  }
  // an in-page link or a sheet tab: the question (when something is unsaved), then the address
  async function leaveTo(to) {
    if (!(await confirmLeave())) return false;
    go(to.startsWith("#") ? to : "#" + to);
    return true;
  }
  // an in-page switch (a sheet tab): the router's question when it has one; else asked here: Save, Discard or Stay
  async function confirmLeave() {
    if (RP.confirmLeave) return RP.confirmLeave();
    const g = guardFn && guardFn();
    if (!g) return true;
    return new Promise(done => {
      let s = null;
      const end = v => { if (s) s.remove(); done(v); };
      s = ui.popup("Save your changes?", h("p", { class: "confirm-words" }, `${g.label} has changes that are not saved.`),
        [ui.button("Stay", { onclick: () => end(false) }), ui.button("Discard", { onclick: () => end(true) }),
          ui.button("Save", { primary: true, onclick: async () => { s.remove(); done(await g.save()); } })], "rs-leave");
      s.addEventListener("keydown", e => { if (e.key === "Escape") { e.stopPropagation(); end(false); } });
      s.addEventListener("mousedown", e => { if (e.target === s) end(false); });          // a tap beside it: Stay
    });
  }

  /* actions(cfg): the sheet's buttons and the one Save. cfg: { sheet, label (for the question on leaving), source: () => true
     when a source is needed, sourceHint, send: async (source, check) => the server's answer, after: async answer => (),
     before: extra buttons (Remove card, Versions), live } */
  function actions(cfg) {
    const s = cfg.sheet;
    const msg = h("div", { class: "rs-msg", "aria-live": "polite" });
    const src = ui.input({ cls: "rs-source", placeholder: cfg.sourceHint || "e.g. Mill rate card " + RP.kit.day(RP.kit.todayIso()).replace(/^0/, ""), aria: "Where the new figures come from" });
    const srcLine = h("label", { class: "rs-srcline", hidden: true }, h("span", {}, "Source of the new figures"), src);
    const undo = ui.button("Undo changes", { act: "undo", onclick: () => { s.undo(); fill(msg); } });
    const save = ui.button("Save", { primary: true, act: "save", onclick: () => run() });
    const count = n => {
      save.textContent = n ? `Save · ${n} change${n === 1 ? "" : "s"}` : "Save";
      save.disabled = !n; undo.disabled = !n;
      srcLine.hidden = !(n && cfg.source && cfg.source());
    };
    s.onCount(count);
    count(s.count());
    const say = (text, o = {}) => fill(msg, h("div", { class: "notice " + (o.warn ? "warn" : "err"), role: "alert", "data-stale": o.stale ? "rates" : null }, text));
    let busy = false;
    async function run() {
      if (busy) return false;
      fill(msg);
      if (!s.count()) return true;
      const blanks = s.blanks();
      if (blanks.length) { say(blanks.join(". ") + ". Nothing was saved."); return false; }
      const need = cfg.source && cfg.source();
      const source = src.value.trim();
      if (need && !source) { srcLine.hidden = false; say("Say where the new figures come from (the source line), then Save."); src.focus(); return false; }
      busy = true; save.disabled = true; save.setAttribute("aria-busy", "true");
      try {
        const probe = await cfg.send(need ? source : "", true);
        if (probe && probe.ok === false) {
          const why = (probe.refusals || []).map(x => x.detail || x).join(" ");
          say(why || "Not saved.");
          return false;
        }
        const cleared = (probe && probe.placeholders_cleared) || [];
        if (cleared.length) {
          const yes = await ui.ask("This row's other figures will count as checked too", h("div", {},
            h("p", { class: "confirm-words" }, "A row keeps one source. Saving a changed figure with the source marks the whole row as real, so its other figures stop counting as placeholders:"),
            h("ul", { class: "rs-cleared" }, cleared.map(x => h("li", {}, `${x.label}: ${x.row}`)))), "Save anyway");
          if (!yes) return false;
        }
        const got = await cfg.send(need ? source : "", false);
        src.value = "";
        await cfg.after(got);
        return true;
      } catch (e) {
        say(e.message, { stale: e.status === 409 });
        return false;
      } finally { busy = false; save.removeAttribute("aria-busy"); count(s.count()); }
    }
    const node = h("div", { class: "rs-acts" }, cfg.before || null, s.edit ? [undo, save] : null);
    const line = h("div", { class: "rs-actline" }, s.edit ? srcLine : null, msg);
    if (s.edit) guard(() => s.count() && node.isConnected ? { label: cfg.label || "This sheet", save: run } : null);
    return { node, line, save: run, say, msg, count };
  }

  /* the sheet's status (Saved <day, time> and its ⓘ) and its buttons on the page's title row (GP, 17 Dec 2026, "Right cost
     is the model for space"; FE-Kit's ctx.headActs); where the page has no frame heading, the line they made on the page */
  function headLine(ctx, ...nodes) {
    nodes = nodes.flat(Infinity).filter(Boolean);
    if (ctx && ctx.headActs && ctx.headActs(h("div", { class: "rs-line rs-headline" }, nodes))) return null;
    return h("div", { class: "rs-line" }, nodes);
  }

  // a sheet's tab row (Standard, each mill ...): buttons that change the address, asking first when something is unsaved
  async function leaveOk() { return confirmLeave(); }

  window.RPRates = { info, bar, ui, sheet, actions, headLine, guard, confirmLeave, leaveOk, leaveTo, go, numText, pctText, isPh, PH_WORDS, words };
})();
