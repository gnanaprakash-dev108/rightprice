/* Market prices > Yarn prices > Yarn prices (FE-Market-Yarn; IA v3 part D2, GP's answer 1 and the check round's 36): one
   table of every yarn of the yarn master (Yarn_Rates), the blend and other fibre yarns among them, on Right cost's table
   (RP.table with the rows held in the browser: the WFX toolbar, the views, the Columns panel), with the chips All · Cotton ·
   Blends and other fibres and Edit above it. Cotton: a yarn whose Blend starts with "Cotton" or "Organic Cotton", as the
   Blend yarns page counted (rules/blend_rates.py _is_cotton). Edit: on All or Cotton, the yarn master as before (RP.kit's
   editTable, PUT /api/table/Yarn_Rates); on Blends and other fibres, the Blend yarns page's functions moved here as they
   were (a rate confirmed with its source, Add a yarn, the template brought back, the fibre factors), every save through
   the same addresses as before (POST /api/blend-yarns, /api/blend-yarns/upload). Under the table, folded: the dated yarn
   rates (FE-Market-Shared), the market reference, the master against the market, the prices asked for and every change.
   #yarn/blends and #yarn/cotton open on that chip (#blendyarns opens #yarn/blends: CONFIG.moved); #yarn/<yarn key>
   opens the table found by that yarn. No rate is worked out here: every figure is the server's.
   GP's yarn list format (12 Dec 2026, part K): the table shows Composition · Count · Resultant count in Ne · Rs/kg, in that
   order (Yarn, Rate date, Basis and Confirmed in Columns, hidden at first; the column ids unchanged); a placeholder rate a
   ⚠ before its figure; a yarn with no price yet (D14) Rs/kg blank, sorted last, "No price yet" in its hidden Basis; Export
   as shown (POST /api/lists/yarn-prices/download). Edit on All: "Bring in a yarn list" (POST /api/yarn-list/upload,
   rules/yarn_list.py): the yarns of GP's list the master has not got, added with no price yet. */
(function () {
  "use strict";
  const { h, fill, fmt, day, getJSON, postJSON, toast, dataTable, editTable, tableCard, basisTag, plainBasis, can } = RP.kit;
  const sheet = name => getJSON("/api/table/" + name);          // a rate table, as read by every page (GET /api/table/{sheet})
  const isCotton = blend => /^(Cotton|Organic Cotton)/.test(String(blend ?? ""));          // rules/blend_rates.py _is_cotton
  const PH = "Placeholder";                                                                  // blends.py PH
  const CHIPS = [["all", "All"], ["cotton", "Cotton"], ["blends", "Blends and other fibres"]];
  const P = { rows: [], chip: "all", blend: null, ctx: null, addrSearch: null };          // the page's latest answer; the table reads it
  const T = {};
  const rateWords = v => v === null || v === undefined || v === "" ? "" : fmt(Number(v), Number.isInteger(Number(v)) ? 0 : 2);
  const noPrice = r => r.rate === null || r.rate === undefined || r.rate === "";          // D14: a yarn with no price yet
  const placeholder = r => !noPrice(r) && r.basis.startsWith(PH);
  // the resultant count in Ne: a whole number without decimals, else two (40, 70.87)
  const neWords = v => v === null || v === undefined || v === "" ? "" : fmt(Number(v), Number.isInteger(Number(v)) ? 0 : 2);
  const neOf = r => r.ne === null || r.ne === "" ? null : Number(r.ne);
  const warn = r => placeholder(r) ? h("span", { class: "yp-ph", title: r.basis, "aria-label": "Placeholder: " + r.basis }, "⚠ ") : null;
  const shown = () => P.rows.filter(r => P.chip === "all" || (P.chip === "cotton") === r.cotton);

  // the yarn master's rows by its column names (the sheet's order kept: the table starts as the master lists them)
  function rowsOf(t) {
    const at = name => t.columns.indexOf(name);
    const k = { key: at("Yarn key"), blend: at("Blend"), count: at("Count"), ne: at("Count Ne (resultant)"), rate: at("Rate Rs/kg"), date: at("Rate date"), basis: at("Basis") };
    return t.rows.filter(r => r[k.key] !== null && r[k.key] !== "").map(r => ({
      key: String(r[k.key]), fibre: String(r[k.blend] ?? ""), count: String(r[k.count] ?? ""), ne: r[k.ne], rate: r[k.rate],
      date: r[k.date] ? String(r[k.date]).slice(0, 10) : "", basis: String(r[k.basis] ?? ""),
      cotton: isCotton(r[k.blend]),
      // a yarn with no price yet has nothing confirmed (its Basis "No price yet" does not start "Placeholder")
      confirmed: !String(r[k.basis] ?? "").startsWith(PH) && !(r[k.rate] === null || r[k.rate] === "") }));
  }

  // GP's yarn list format (12 Dec 2026, K1-K6): Composition (pinned) · Count · Resultant count in Ne · Rs/kg; the rest in Columns
  const yarnTable = () => T.yarn || (T.yarn = RP.table({ id: "yarn-prices", label: "Yarn prices", code: "key", exactWhole: true, key: r => r.key, title: r => r.key,
    grow: true,          // the table as tall as its rows, the page the one scroll (GP, 13 Dec 2026)
    local: { rows: () => shown() }, cardMin: 260, exportShown: { url: "/api/lists/yarn-prices/download", method: "POST", name: "Yarn prices" },          // the method named for check_server's reading of the calls
    search: { placeholder: "Search a yarn or count", label: "Search the yarns", like: "Search: contains the words", exact: "Exact search: the yarn is one of those typed", exactWord: "Exact yarn" },
    filters: [{ id: "fibre", label: "Composition" }, { id: "confirmed", label: "Confirmed", value: r => r.confirmed ? "Yes" : "No: not confirmed yet" }],
    columns: [
      { id: "fibre", header: "Composition", pin: true, width: 190, help: "The yarn's blend, as the yarn master writes it" },
      { id: "count", header: "Count", width: 140 },
      { id: "ne", header: "Resultant count in Ne", num: true, width: 110, help: "The count in Ne (resultant), as the costing reads it", value: neOf, cell: r => neWords(r.ne) },
      // Rs/kg: the figure alone sorts and exports; a placeholder's ⚠ before it, its Basis in the hover; no price yet: blank (sorted last)
      { id: "rate", header: "Rs/kg", num: true, width: 100, value: r => noPrice(r) ? null : Number(r.rate), cell: r => noPrice(r) ? "" : h("span", { class: "yp-rate" }, warn(r), rateWords(r.rate)) },
      { id: "key", header: "Yarn", width: 230, hidden: true },
      { id: "date", header: "Rate date", width: 120, hidden: true, value: r => r.date || null, cell: r => r.date ? day(r.date) : "" },
      { id: "basis", header: "Basis", width: 380, wrap: true, hidden: true, value: r => plainBasis(r.basis), cell: r => basisTag(r.basis) },
      { id: "confirmed", header: "Confirmed", width: 170, hidden: true, value: r => r.confirmed ? "Yes" : "No: not confirmed yet" }],
    // a phone's card: "Composition · Count", the price on the right (⚠ before a placeholder's; "No price yet" in grey), one figure
    card: r => ({ code: `${r.fibre} · ${r.count}`, side: noPrice(r) ? h("span", { class: "muted yp-noprice" }, "No price yet") : h("span", {}, warn(r), `Rs ${rateWords(r.rate)}/kg`),
      figs: [["Resultant count in Ne", neWords(r.ne)]] }),
    empty: () => "No yarn here." }));

  // ------------------------------------------------------------------ Edit on Blends and other fibres (the Blend yarns page's functions)
  async function blendEdit(box, done) {
    let d;
    try { d = await getJSON("/api/blend-yarns"); }
    catch (e) { return fill(box, h("div", { class: "notice err", role: "alert" }, e.message)); }
    const send = async (body, confirmed) => {
      const r = await postJSON("/api/blend-yarns", Object.assign({}, body, { based_on: d.stamp, large_change_confirmed: !!confirmed }));
      const b = await r.json();
      if (r.status === 409 && /twice/.test(b.detail || "") && !confirmed) {
        if (await confirmBox("Save this large change?", b.detail.replace(" Nothing was saved.", "") + "\n\nSave it all the same?", "Save it")) return send(body, true);
        throw new Error("Not saved");
      }
      if (!r.ok) throw new Error(b.detail || r.statusText);
      return b;
    };
    const rateBox = y => {
      const inp = h("input", { type: "number", min: "0", step: "0.5", inputmode: "decimal", style: "width:90px", "aria-label": `New rate, Rs a kg, ${y.key}` });
      const src = h("input", { type: "text", style: "width:170px", placeholder: "Source (a quote, a price list)", "aria-label": `Source of the price, ${y.key}` });
      const go = h("button", { type: "button", class: "btn small", onclick: async () => {
        if (inp.value === "" || !src.value.trim()) { toast("Type the rate in Rs a kg and what it rests on (its source)", false); return; }
        try { await send({ key: y.key, rate: inp.value, source: src.value }); toast(`${y.key}: Rs ${fmt(+inp.value, 0)} a kg saved; every blend on it is costed again`); P.ctx.reload(); }
        catch (e) { toast(e.message, false); }
      } }, "Save");
      return h("span", { class: "nw" }, inp, " ", src, " ", go);
    };
    const heads = ["Yarn", "Fibre", "Count", "Ne", "Rs per kg in use", "Confirmed", "New rate and its source", "Date", "Basis"];
    const num = new Set([3, 4]);
    const table = h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Blend and other fibre yarns: confirm a rate" },
      h("table", { class: "blend-yarns" }, h("thead", {}, h("tr", {}, heads.map((t, i) => h("th", { scope: "col", class: num.has(i) ? "n" : null }, t)))),
        h("tbody", {}, d.yarns.map(y => h("tr", { "data-key": y.key }, [y.key, y.family, y.count, fmt(y.ne, 2), y.rate === null ? "" : fmt(y.rate, 0), y.rate === null ? "No price yet" : y.confirmed ? "Yes" : "No: not confirmed yet",
          rateBox(y), y.date ? day(y.date) : "", y.basis].map((v, i) => h("td", { class: num.has(i) ? "n" : null }, v)))))));
    // Add a yarn the master has not got (check round 36: in the Blends Edit)
    const fam = h("select", { "aria-label": "Yarn family" }, d.families.map(f => h("option", { value: f }, f)));
    const cnt = h("input", { type: "text", placeholder: "40s, 2/40, 60 lea, 36 Nm, 75D", "aria-label": "Count" });
    const rate = h("input", { type: "number", min: "0", step: "0.5", inputmode: "decimal", placeholder: "Rs a kg", "aria-label": "Rate, Rs a kg" });
    const src = h("input", { type: "text", placeholder: "Source", "aria-label": "Source of the price" });
    const addNew = h("form", { class: "yp-sub", onsubmit: async e => {
      e.preventDefault();
      try { await send({ family: fam.value, count: cnt.value, rate: rate.value, source: src.value }); toast(`${fam.value} ${cnt.value} added`); P.ctx.reload(); }
      catch (err) { toast(err.message, false); }
    } }, h("h3", {}, "Add a yarn"),
      h("div", { class: "fields yp-fields" }, fam, cnt, rate, src, h("button", { class: "btn primary", type: "submit" }, "Add")));
    // the template, filled in Excel and brought back
    const input = h("input", { type: "file", accept: ".xlsx", "aria-label": "The blend yarn prices template, filled in" });
    const msg = h("div", { "aria-live": "polite" });
    const post = async confirmed => {
      const fd = new FormData(); fd.append("file", input.files[0]);
      const r = await fetch("/api/blend-yarns/upload" + (confirmed ? "?large_change_confirmed=true" : ""), { method: "POST", body: fd }), b = await r.json();
      if (!r.ok) throw new Error(b.detail || r.statusText);
      return b;
    };
    const upload = h("form", { class: "yp-sub", onsubmit: async e => {
      e.preventDefault();
      if (!input.files.length) { fill(msg, h("div", { class: "notice err", role: "alert" }, "Choose the filled template first.")); return; }
      try {
        // a large move not confirmed saves nothing (the server holds every row back), so the confirmed upload saves them all at once
        let b = await post(false);
        const large = b.refused.filter(x => x.large);
        if (large.length && await confirmBox("Take these large changes?", `${large.length} ${large.length === 1 ? "row moves its rate" : "rows move their rates"} to more than twice, or under half, the rate in use:\n` + large.map(x => `row ${x.row}: ${x.why}`).join("\n") + "\n\nTake them all the same?", "Take them")) {
          b = await post(true);
        } else if (large.length) {
          fill(msg, h("div", { class: "notice warn" }, h("b", {}, "Nothing saved. "), `Confirm the large changes, or correct those rows and bring the file in again. Not taken: ` + b.refused.map(x => `row ${x.row}: ${x.why}`).join("; ")));
          return;
        }
        toast(`${b.taken} ${b.taken === 1 ? "price" : "prices"} saved` + (b.refused.length ? `; ${b.refused.length} rows not taken (listed)` : ""));
        fill(msg, b.refused.length ? h("div", { class: "notice warn" }, h("b", {}, "Not taken: "), b.refused.map(x => `row ${x.row}: ${x.why}`).join("; ")) : null);
        if (!b.refused.length) P.ctx.reload();
      } catch (err) { fill(msg, h("div", { class: "notice err", role: "alert" }, err.message)); }
    } }, h("h3", {}, "Fill the template in Excel and bring it back"),
      h("p", { class: "sub" }, "The new rate (Rs a kg, without GST), its date and its source on each row; a template older than the last change is refused."),
      h("div", { class: "fields yp-fields" }, h("a", { class: "btn line", href: "/api/blend-yarns/template", download: "" }, "Download the template (Excel)"), input,
        h("button", { class: "btn primary", type: "submit" }, "Bring in the prices")), msg);
    // the fibre factors (Fibre_Factors): each fibre's yarn family, its ratios to cotton and its process adds
    const facBox = h("div");
    const facView = async () => {
      const t = await sheet("Fibre_Factors");
      const edit = RP.state.meta && RP.state.meta.editable.includes("Fibre_Factors") ? h("button", { class: "btn", type: "button", onclick: async () => fill(facBox, editTable(await sheet("Fibre_Factors"), "Fibre_Factors", facView)) }, "Edit the fibre factors") : null;
      fill(facBox, dataTable(t, { label: t.label, filter: t.rows.length > 12 }), edit ? h("div", { class: "row-actions" }, edit) : null);
    };
    try { await facView(); } catch (e) { fill(facBox, h("div", { class: "notice err" }, e.message)); }
    fill(box, h("div", { class: "card yp-edit", "data-edit": "blends" },
      h("div", { class: "card-head" }, h("h2", {}, "Blend and other fibre yarns: confirm a rate"), h("button", { class: "btn", type: "button", onclick: done }, "Done")),
      h("p", { class: "sub" }, `${d.confirmed} of ${d.yarns.length} have a confirmed price. A rate is saved with its source; a fibre yarn within ${fmt(d.tolerance * 100, 0)}% of a count prices it as it is.`),
      table, addNew, upload,
      h("div", { class: "yp-sub" }, h("h3", {}, "Fibre factors"), facBox)));
  }

  // ------------------------------------------------------------------ Edit on All: bring in a yarn list (K16-K17; do:edit_rates)
  // the yarn master's Edit: a save that blanks a priced yarn's Rs/kg asks first (part K: its price would be removed, the yarn
  // then "No price yet" and not costed)
  function masterEdit(t) {
    const at = n => t.columns.indexOf(n), ik = at("Yarn key"), ir = at("Rate Rs/kg");
    const priced = new Set(t.rows.filter(r => r[ir] !== null && r[ir] !== "").map(r => String(r[ik])));
    return editTable(t, "Yarn_Rates", () => P.ctx.reload(), { beforeSave: async rows => {
      // a priced yarn whose price goes: its Rs/kg blanked, its row deleted, or renamed and blanked (a priced yarn renamed with
      // its price kept is no price removed)
      const has = r => r[ir] !== null && r[ir] !== "";
      const pricedNow = new Set(rows.filter(has).map(r => String(r[ik])));
      const gone = [...priced].filter(k => !pricedNow.has(k));
      const lost = priced.size - rows.filter(has).length;
      const blanked = rows.some(r => priced.has(String(r[ik])) && !has(r));
      if (!gone.length || (lost <= 0 && !blanked)) return true;
      return confirmBox("Remove these prices?", `${gone.length} ${gone.length === 1 ? "price" : "prices"} will be removed: ${gone.join(", ")}. Go on?`, "Go on");
    } });
  }
  // GP's yarn list in its own format (Composition, Count, Resultant count in Ne, Rs/kg): the yarns the master has not got are
  // added, with no price yet where the file has none; one rate version for the file (rules/yarn_list.py)
  function yarnListForm() {
    const input = h("input", { type: "file", accept: ".xlsx,.xls", "aria-label": "Your yarn list (Excel)" });
    const src = h("input", { type: "text", maxlength: "200", placeholder: "Source of its prices (blank: kept as placeholders)", "aria-label": "Where the prices in the file come from" });
    const msg = h("div", { "aria-live": "polite" });
    const btn = h("button", { class: "btn primary", type: "submit" }, "Bring in a yarn list");
    return h("form", { class: "yp-sub yp-list", onsubmit: async e => {
      e.preventDefault();
      if (!input.files.length) { fill(msg, h("div", { class: "notice err", role: "alert" }, "Choose your yarn list (Excel) first.")); return; }
      btn.disabled = true;
      try {
        const fd = new FormData(); fd.append("file", input.files[0]); fd.append("source", src.value.trim());
        const r = await fetch("/api/yarn-list/upload", { method: "POST", body: fd }), b = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(b.detail || r.statusText);
        P.listDone = b; toast(b.words);
        P.ctx.reload();
      } catch (err) { fill(msg, h("div", { class: "notice err", role: "alert" }, err.message)); }
      finally { btn.disabled = false; }
    } }, h("h3", {}, "Bring in a yarn list"),
      h("div", { class: "fields yp-fields" }, input, src, btn), msg);
  }
  // what the last yarn list did, in one line, and the rows not added with their reason
  const listDone = b => h("div", { class: "notice " + (b.refused.length ? "warn" : "ok") + " yp-done", role: "status" }, h("b", {}, b.words),
    b.refused.length ? h("ul", { class: "yp-refused" }, b.refused.map(x => h("li", {}, `Row ${x.row}, ${x.yarn || "(blank)"}: ${x.why}`))) : null);

  // ------------------------------------------------------------------ the folded cards under the table
  // each drawn when first opened (one request less for whoever never opens it)
  const fold = (title, draw, attrs) => {
    const body = h("div", { class: "yp-fold-body" });
    const d = h("details", Object.assign({ class: "card yp-fold" }, attrs || {}), h("summary", {}, title), body);
    d.addEventListener("toggle", async () => {
      if (!d.open || d.dataset.drawn) return;
      d.dataset.drawn = "1"; fill(body, h("p", { class: "empty" }, "Loading…"));
      try { fill(body, await draw()); } catch (e) { delete d.dataset.drawn; fill(body, h("div", { class: "notice err", role: "alert" }, e.message)); }
    });
    return d;
  };
  const master = async () => {
    const d = await getJSON("/api/dashboard");
    RP.state.dash = d;
    const cmp = { columns: ["Yarn key", "Master Rs/kg", "Market low", "Market high", "Position"],
      rows: d.yarns.filter(y => y.position).map(y => [y.key, y.rate, y.market_low, y.market_high, { inside: "Inside range", above: "Above market", below: "Below market" }[y.position]]) };
    return dataTable(cmp, { label: "Master against market", empty: "No yarn in the master has a market reference yet." });
  };

  // #yarn alone after a chip was picked here: the shell keeps the page (its address did not change for it), so All is put
  // back here
  addEventListener("hashchange", () => { if (location.hash === "#yarn" && P.chip !== "all" && P.setChip && document.querySelector(".pg .yarnp")) P.setChip("all"); });

  RP.page("yarn", { title: "Yarn prices", section: "Prices", v3: true }, async (arg, ctx) => {
    P.ctx = ctx;
    const [t, b] = await Promise.all([sheet("Yarn_Rates"), getJSON("/api/blend-yarns").catch(() => null)]);
    P.rows = rowsOf(t); P.blend = b;
    const want = decodeURIComponent(arg || "");
    P.chip = CHIPS.some(c => c[0] === want) ? want : "all";          // #yarn alone: All, whichever chip was on before
    const L = yarnTable();
    const byAddress = want && !CHIPS.some(c => c[0] === want);
    if (byAddress) { L.search.text = want; L.search.mode = "exact"; L.search.active = { text: want, mode: "exact" }; if (L.input) L.input.value = want; }
    else if (P.addrSearch && L.search.active && L.search.active.text === P.addrSearch) { L.search.text = ""; L.search.active = null; if (L.input) L.input.value = ""; }          // the yarn an address searched, cleared
    P.addrSearch = byAddress ? want : null;
    const count = id => id === "all" ? P.rows.length : P.rows.filter(r => (id === "cotton") === r.cotton).length;
    const editBox = h("div", { class: "yp-editbox" });
    const tableBox = h("div", { class: "yp-table" });          // no card round the table: the table is the card (look v2)
    const chips = RP.kit.chipRow(h("div", { class: "chips yp-chips", role: "group", "aria-label": "Which yarns" }, CHIPS.map(([id, label]) =>
      h("button", { type: "button", class: "chip", "data-chip": id, "aria-pressed": String(id === P.chip), onclick: () => {
        history.replaceState(history.state, "", "#yarn" + (id === "all" ? "" : "/" + id));
        P.setChip(id);
      } }, label, " ", h("span", { class: "yp-n" }, String(count(id)))))));          // one row sliding sideways on a phone (FE-Kit)
    let editing = false;
    P.setChip = id => {
      P.chip = id; [...chips.children].forEach(c => c.setAttribute("aria-pressed", String(c.dataset.chip === id)));
      if (editing) { editing = false; fill(editBox); tableBox.hidden = false; editBtn.hidden = false; }
      L.reload();
    };
    const done = () => { editing = false; fill(editBox); tableBox.hidden = false; editBtn.hidden = false; };
    const editable = can("do:edit_rates") && RP.state.meta && RP.state.meta.editable.includes("Yarn_Rates");
    const editBtn = h("button", { class: "btn", type: "button", hidden: !editable || null, onclick: async () => {
      editing = true; editBtn.hidden = true; tableBox.hidden = true;
      fill(editBox, h("p", { class: "empty" }, "Loading…"));
      if (P.chip === "blends") return blendEdit(editBox, done);
      try { fill(editBox, h("div", { class: "card yp-edit", "data-edit": "master" }, h("div", { class: "card-head" }, h("h2", {}, "Yarn master")), masterEdit(await sheet("Yarn_Rates")),
        P.chip === "all" ? yarnListForm() : null)); }
      catch (e) { fill(editBox, h("div", { class: "notice err", role: "alert" }, e.message)); }
    } }, "Edit");
    fill(tableBox, L.node());
    const done_ = P.listDone; P.listDone = null;          // the yarn list just brought in: its line above the table, once
    if (L.loaded) L.reload();
    // one line; the rest behind the ⓘ beside the title (CLAUDE.md rule 5)
    ctx.info("The yarn master is used in every costing: edit a rate and its date, then save. The market reference is for comparison only and is never used in a costing.",
      "Cotton is a yarn whose blend starts with Cotton or Organic Cotton; every other yarn is under Blends and other fibres.",
      b ? b.note : null, b && b.placeholders ? `${b.confirmed} of ${b.yarns.length} blend and other fibre yarns have a confirmed price.` : null);
    const edit = can("do:edit_rates");
    return [h("div", { class: "yarnp" },
      h("div", { class: "yp-bar" }, chips, editBtn), done_ ? listDone(done_) : null, editBox, tableBox,
      fold("Dated yarn rates", async () => window.RPDated ? RPDated.card({ edit }) : h("p", { class: "empty" }, "Not available."), { "data-fold": "dated" }),
      fold("Market reference", () => tableCard("Market_Yarn", "Market reference"), { "data-fold": "market" }),
      fold("Master against market, combed compact cotton", master, { "data-fold": "against" }),
      b ? h("details", { class: "card yp-fold", "data-fold": "asked" }, h("summary", {}, "The prices asked for"),
        dataTable({ columns: ["Yarn family", "Counts"], rows: b.asked.map(a => [a.family, a.counts]) }, { label: "Blend yarn prices asked for" })) : null,
      b && b.entries.length ? h("details", { class: "card yp-fold", "data-fold": "changes" }, h("summary", {}, `Every change (${b.entries.length}), newest first`),
        dataTable({ columns: ["On", "By", "How", "File", "Taken", "Not taken"],
          rows: b.entries.map(x => [day(x.at), x.by, x.how, x.file, x.taken.map(t_ => `${t_.key} Rs ${fmt(t_.new, 0)}`).join("; "), x.refused.map(t_ => `row ${t_.row}: ${t_.why}`).join("; ")]) },
          { label: "Every blend yarn price change" })) : null)];
  });
})();
