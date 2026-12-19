/* New cost on GP's 24 elements (E1 to E24, GP 16 Dec 2026; the path finder's 64 situations stay inside situations.py): the
   inputs in six stages (construction, yarns per side, colour, weave, finish, price terms), each field showing the elements it
   decides; the key figures, the path maths, and the cost break-up (E, line, maths, Rs/m, remarks); the Count breakup and
   Dyed coverage breakup pop-ups; the Path map tab with the 24, each with "Edit for this fabric". Nothing is costed here:
   every figure, and which elements a costing follows (situations.py), comes from /api/cost and /api/meta.
   What the other tabs of the popup need from it (the stages, the stance words, opening a fabric) is RP.cost. */
(function () {
  "use strict";
  const { $, h, svg, fmt, rs, day, pct, pctSigned, blank, postJSON, download, toast, withTip, dataTable, GROUP_COLOR, can, esc } = RP.kit;
  const state = RP.state;
  let costBox = null;                      // the popup's box the page is drawn in: its size is what the window's was in the frame
  const boxWidth = () => costBox && costBox.isConnected ? costBox.clientWidth : innerWidth;

  const contentOfYarn = key => (state.meta.yarns.find(y => y.key === key) || {}).content;
  function blankSel() { return { Content: "", Route: "" }; }
  function exampleSel() {
    const ex = state.meta.example;
    return Object.assign(blankSel(), ex, { Content: contentOfYarn(ex["Warp yarn"]) || state.meta.contents[0], "Weft (yarn dyed)": "" });
  }
  function selFromRow(row) {          // a bulk upload row opened in the cost view
    const s = Object.assign(blankSel(), Object.fromEntries(Object.entries(row).filter(([, v]) => !blank(v))));
    s.Content = contentOfYarn(s["Warp yarn"]) || state.meta.contents[0];
    return s;
  }
  // what each route asks for in the colouring step; anything else is not shown and not sent
  const ROUTE_FIELDS = { "Yarn Dyed": ["Warp yarn dyeing", "Warp dyed %", "Weft (yarn dyed)", "Weft yarn dyeing", "Weft dyed %", "Print method"], "Piece Dyed": ["Piece shade"],
    "Printed": ["Print method", "Print ground", "Piece shade"], "RFD / Bleached": [] };
  const ROUTE_ONLY = ["Warp yarn dyeing", "Warp dyed %", "Weft (yarn dyed)", "Weft yarn dyeing", "Weft dyed %", "Piece shade", "Print method", "Print ground"];
  const yarnText = (sel, side) => blank(sel[side + " count"]) ? sel[side + " yarn"] : `${sel[side + " yarn"]} typed as ${sel[side + " count"]} ${String(sel["Count system"] || "English count (Ne)").replace(/ count| \(linen\)/g, "")}`;
  const COUNT_TO_NE = { "English count (Ne)": v => v, "Metric count (Nm)": v => v / 1.6934, Tex: v => 590.5 / v, Denier: v => 5315 / v, "Lea (linen)": v => v * 300 / 840, "Worsted count (Nw)": v => v * 560 / 840 };
  const NE_TO_COUNT = { "English count (Ne)": v => v, "Metric count (Nm)": v => v * 1.6934, Tex: v => 590.5 / v, Denier: v => 5315 / v, "Lea (linen)": v => v * 840 / 300, "Worsted count (Nw)": v => v * 840 / 560 };
  function fieldOn(sel, name) {
    const L = state.meta.lists, first = n => L[n][0];
    if (ROUTE_ONLY.includes(name)) {
      if (!(ROUTE_FIELDS[sel.Route] || []).includes(name)) return false;
      if (name === "Piece shade" && sel.Route === "Printed") return sel["Print ground"] === "Dyed";      // a dyed ground takes its shade
      if (name === "Weft yarn dyeing" || name === "Weft dyed %") return (sel["Weft (yarn dyed)"] || first("Weft (yarn dyed)")) === first("Weft (yarn dyed)");
      return true;
    }
    // GP's cost table (14 Dec 2026): the satin / dobby up to 8 shafts and dobby above 8 shafts weave types
    if (name === "Dobby shafts" || name === "Top beam") return (state.meta.dobby_types || []).includes(state.meta.weave_group[sel.Weave]);
    if (name === "Order size") return (sel["Rate card quantity"] || first("Rate card quantity")) === first("Rate card quantity");
    return true;
  }
  /* What may be typed (package D): each typed figure's range comes with the rate master's lists (/api/meta cost_limits),
     set on Rates and settings > Calculation settings > Create cost checks; the defaults are the costing's own limits where it has them
     (rules/costing.py sanity), else a range a woven fabric's figures sit in (rules/choices.py LIMITS). Outside them the
     field says so in words and the cost waits: nothing out of range is costed here. */
  const DEFAULT_LIMITS = { "EPI": [20, 400], "PPI": [20, 400], "Finished width (in)": [30, 130], "Reed space (in)": [30, 176], "Yarn count (Ne)": [4, 200],
    "Quoted price (Rs/m)": [1, 5000], "Order quantity (m)": [1, 1000000], "Extra charge (Rs/m)": [-500, 500], "Weaving rate override (Rs/pick)": [0.05, 2],
    "GSM on the spec sheet": [20, 1000], "Warp dyed %": [0, 100], "Weft dyed %": [0, 100] };          // part P2 (gap study row 12): shown beside the worked-out GSM, never costed
  const limitOf = name => ((state.meta && state.meta.cost_limits) || DEFAULT_LIMITS)[name] || DEFAULT_LIMITS[name];
  const sayN = v => fmt(v, Number.isInteger(v) ? 0 : 2);
  const sayRs = v => (v < 0 ? "−Rs " : "Rs ") + sayN(Math.abs(v));
  const LIMIT_WORDS = {
    "EPI": (a, b) => `Ends per inch (EPI) is from ${sayN(a)} to ${sayN(b)}`,
    "PPI": (a, b) => `Picks per inch (PPI) is from ${sayN(a)} to ${sayN(b)}`,
    "Finished width (in)": (a, b) => `Finished width is from ${sayN(a)} to ${sayN(b)} inches (inches, not centimetres)`,
    "Reed space (in)": (a, b) => `Reed space is from ${sayN(a)} to ${sayN(b)} inches; leave it blank to work it out from the width`,
    "Quoted price (Rs/m)": (a, b) => `A quote is from ${sayRs(a)} to ${sayRs(b)} a metre`,
    "Order quantity (m)": (a, b) => `An order is from ${sayN(a)} to ${sayN(b)} metres`,
    "Extra charge (Rs/m)": (a, b) => `An extra charge is from ${sayRs(a)} to ${sayRs(b)} a metre`,
    "Weaving rate override (Rs/pick)": (a, b) => `A weaving rate is from ${sayRs(a)} to ${sayRs(b)} a pick; leave it blank for the rate table's`,
    "GSM on the spec sheet": (a, b) => `A spec sheet's weight is from ${sayN(a)} to ${sayN(b)} g/m²; leave it blank if there is none`,
    "Warp dyed %": (a, b) => `The warp's dyed share is from ${sayN(a)} to ${sayN(b)}%; leave it blank for the usual`,
    "Weft dyed %": (a, b) => `The weft's dyed share is from ${sayN(a)} to ${sayN(b)}%; leave it blank for the usual`,
  };
  const LIMITS = new Proxy({}, { get: (t, name) => LIMIT_WORDS[name] ? [...limitOf(name), LIMIT_WORDS[name](...limitOf(name))] : undefined,
    has: (t, name) => name in LIMIT_WORDS, ownKeys: () => Object.keys(LIMIT_WORDS), getOwnPropertyDescriptor: () => ({ enumerable: true, configurable: true }) });
  const COUNT_FIELDS = ["Warp count", "Weft count"];
  function fieldError(sel, name) {
    const v = sel[name];
    if (blank(v)) return null;
    if (typeof v !== "number" || !isFinite(v)) return (LIMITS[name] || [0, 0, "Type a number"])[2];
    if (COUNT_FIELDS.includes(name)) {
      const [nlo, nhi] = limitOf("Yarn count (Ne)");
      const sys = sel["Count system"] || "English count (Ne)", ne = v > 0 && COUNT_TO_NE[sys] ? COUNT_TO_NE[sys](v) : NaN;
      if (!(ne >= nlo && ne <= nhi)) {
        const lo = NE_TO_COUNT[sys](nlo), hi = NE_TO_COUNT[sys](nhi), [a, b] = [Math.min(lo, hi), Math.max(lo, hi)];
        return `${name.split(" ")[0]} count: in ${sys.replace(/ \(.*\)/, "")} a yarn is from ${fmt(a, a < 10 ? 1 : 0)} to ${fmt(b, 0)} (Ne ${sayN(nlo)} to ${sayN(nhi)})`;
      }
      return null;
    }
    const lim = LIMITS[name]; if (!lim) return null;
    if (v < lim[0] || v > lim[1]) return lim[2];
    if (name === "Reed space (in)") {
      const w = sel["Finished width (in)"];
      if (w > 0 && v < w) return `Reed space cannot be narrower than the finished width (${fmt(w, w % 1 ? 2 : 0)} inches)`;
      if (w > 0 && v > w * 1.35) return `Reed space is at most 35% wider than the finished width: up to ${fmt(w * 1.35, 1)} inches here`;
    }
    return null;
  }
  const errorsOf = (sel, names) => (names || [...Object.keys(LIMIT_WORDS), ...COUNT_FIELDS]).map(n => [n, fieldError(sel, n)]).filter(x => x[1]);
  /* The weave drop-down (GP, 30 Nov 2026): the rate master's weave list, less a weave that is not woven (a knit) and less a
     name merged into another on Create cost checks (Rates and settings > Calculation settings). The rate master is never changed. */
  function weaveOptions(sel) {
    const M = state.meta, merged = M.weave_merged || {}, hidden = M.weave_hidden || [];
    return M.lists.Weave.filter(w => sel.Weave === w || (!merged[w] && !hidden.includes(w))).map(w => ({ value: w, text: w }));
  }
  // what /api/cost is sent: the choices, plus the remarks of the list row the fabric was opened from
  const costBody = sel => Object.assign(payload(sel), state.listId && state.rowNotes && state.rowNotes.length ? { _notes: state.rowNotes } : {});
  function payload(sel) {
    const out = {};
    for (const [k, v] of Object.entries(sel)) if (!blank(v) && fieldOn(sel, k)) out[k] = v;
    return out;
  }
  /* GP, 15 Dec 2026 ("New cost is where a person meets the system"; the mock-up GP approved, answers of 16 Dec): the inputs in
     the path finder's six stages, each field with the elements (E-numbers, GP 16 Dec 2026) it sets; the cost with its key
     figures, the path's maths and the cost break-up (E · Line · Maths · Rs/m · Remarks); a Path map tab of the 24 elements;
     the Count breakup and Dyed coverage breakup pop-ups. The map of the 24 is the server's (situations.py, /api/meta), and so
     is which of them a costing follows (/api/cost "elements", each line's "e"): nothing here decides an element. */
  const STAGES = [
    { id: "cons", n: 1, title: "Construction", need: "Type EPI, PPI and the finished width",
      done: s => s.EPI > 0 && s.PPI > 0 && s["Finished width (in)"] > 0 && !errorsOf(s, ["EPI", "PPI", "Finished width (in)", "Reed space (in)", "GSM on the spec sheet"]).length,
      sum: s => `${s.EPI || "?"} × ${s.PPI || "?"} · ${s["Finished width (in)"] || "?"} in` },
    { id: "yarn", n: 2, title: "Yarns per side", need: "Choose the fabric content and the warp and weft yarn",
      done: s => !!s.Content && !!s["Warp yarn"] && !!s["Weft yarn"] && !errorsOf(s, COUNT_FIELDS).length,
      sum: s => s["Warp yarn"] ? `${yarnText(s, "Warp")} × ${yarnText(s, "Weft")}` : s.Content || "" },
    { id: "colour", n: 3, title: "Colour", need: "Choose how it is coloured", done: s => !!s.Route,
      sum: s => [s.Route, s.Pattern].concat([["Warp yarn dyeing", "warp "], ["Weft (yarn dyed)", "weft "], ["Piece shade", ""], ["Print method", "print: "]].filter(([f]) => fieldOn(s, f) && s[f]).map(([f, p]) => p + s[f])).filter(Boolean).join(" · ") },
    { id: "weave", n: 4, title: "Weave", need: "Choose the weave", done: s => !!s.Weave, sum: s => [s.Weave, s["Loom type"], s["Mill tier"]].filter(Boolean).join(" · ") },
    { id: "finish", n: 5, title: "Finish", done: () => true, sum: s => s.Finish || "" },
    { id: "terms", n: 6, title: "Price terms", done: s => !errorsOf(s, ["Quoted price (Rs/m)", "Order quantity (m)", "Extra charge (Rs/m)", "Weaving rate override (Rs/pick)"]).length,
      sum: s => [s["Fabric code"], s["Quoted price (Rs/m)"] ? "quote Rs " + s["Quoted price (Rs/m)"] : "", fieldOn(s, "Order size") ? s["Order size"] : s["Rate card quantity"]].filter(Boolean).join(" · ") },
  ];
  const STEPS = STAGES;                   // RP.cost's name for them (the popup's other tabs)
  const ready = sel => STAGES.every(st => st.done(sel));
  // the stage each field is set in (an element's "Edit for this fabric" opens it)
  const FIELD_STAGE = { cons: ["EPI", "PPI", "Finished width (in)", "Reed space (in)", "GSM on the spec sheet"],
    yarn: ["Content", "Warp yarn", "Weft yarn", "Warp yarn mix", "Weft yarn mix", "Count system", "Warp count", "Weft count"],
    colour: ["Route", "Pattern", "Warp yarn dyeing", "Warp dyed %", "Weft (yarn dyed)", "Weft yarn dyeing", "Weft dyed %", "Print method", "Print ground", "Piece shade"],
    weave: ["Weave", "Dobby shafts", "Top beam", "Loom type", "Mill tier"], finish: ["Finish"],
    terms: ["Fabric code", "Supplier", "Description", "Quoted price (Rs/m)", "Order quantity (m)", "Order size", "Rate card quantity", "Extra charge (Rs/m)", "Weaving rate override (Rs/pick)"] };
  const stageOfField = f => Object.keys(FIELD_STAGE).find(k => FIELD_STAGE[k].includes(f));

  // ---------------------------------------------------------------- the 24 elements (the server's map, GP 16 Dec 2026)
  const SIT = () => (state.meta && state.meta.situations) || { stages: [], list: [] };
  const EL = () => SIT().elements || { stages: [], list: [] };
  const elOf = n => EL().list[n - 1];
  const applies = () => state.applies || {};          // this costing's elements: {"E7": {text, assumed}}
  // an S-number (a remark or line saved before the elements) or an E-number, as its element's number
  const eNum = s => { const t = String(s || ""); if (/^E\d+$/.test(t)) return Number(t.slice(1)); const x = /^S(\d+)$/.test(t) && SIT().list[Number(t.slice(1)) - 1]; return x && x.element ? Number(x.element.slice(1)) : null; };
  // "chiplink": a tag in a line of words, not a 44 px button on a phone (look D2); a click only lights it up
  const chipClass = n => { const a = applies()["E" + n]; return "e-chip chiplink" + (a ? (a.assumed ? " as" : " on") : ""); };
  const chipTitle = n => { const x = elOf(n), a = applies()["E" + n]; return x ? `E${n} ${x.name}${a && a.text ? ": " + a.text : ""}` : "E" + n; };
  // one chip: hover names it; a click lights it up everywhere on the page (the mock-up's "hot")
  const chip = n => h("button", { type: "button", class: chipClass(n), "data-e": String(n), title: chipTitle(n), "aria-label": chipTitle(n),
    onclick: e => { e.stopPropagation(); lightChip(n); } }, "E" + n);
  function lightChip(n, keep) {
    const was = document.querySelector(`.pg .e-chip.hot[data-e="${n}"], .pg .nc-el.hot[data-e="${n}"]`);
    document.querySelectorAll(".pg .hot[data-e], .pg .field.hot").forEach(x => x.classList.remove("hot"));
    if (!was || keep) document.querySelectorAll(`.pg .e-chip[data-e="${n}"], .pg .nc-el[data-e="${n}"]`).forEach(x => { x.classList.add("hot"); const f = x.closest(".field"); if (f) f.classList.add("hot"); });
  }
  // repaint every chip once a costing says which elements it follows (no rebuild of the fields)
  function paintChips(root) {
    (root || document).querySelectorAll(".pg .e-chip[data-e]").forEach(c => { const n = Number(c.dataset.e); c.className = chipClass(n) + (c.classList.contains("hot") ? " hot" : ""); c.title = chipTitle(n); c.setAttribute("aria-label", chipTitle(n)); });
  }
  // the chips a field carries: the elements it sets that this costing follows
  const fieldChips = name => EL().list.filter(x => x.fields.includes(name) && applies()["E" + x.e]).slice(0, 3).map(x => chip(x.e));

  /* The Elements column (GP, 16 Dec 2026: Elements 25% · Inputs 25% · Right price 50%): E1 to E24 by the six stages, each written
     out; green when it applies to this fabric, amber when on an assumption, grey when not in this fabric. A click goes to its
     panel for this fabric (GP, 19 Dec 2026: its inputs, its figures and Add to this fabric) and lights it up in the other columns. */
  function elementsList(act) {
    const a = applies();
    return EL().stages.map(st => {
      const k = st.ids.filter(i => a["E" + i]).length;
      return h("div", { class: "nc-elst", role: "group", "aria-label": st.name }, h("h3", {}, h("b", {}, String(st.n)), st.name, state.applies ? h("small", {}, `${k} of ${st.ids.length}`) : null),
        h("ul", {}, st.ids.map(n => {
          const x = elOf(n), got = a["E" + n], cls = got ? (got.assumed ? "as" : "on") : "off";
          const said = got ? (got.assumed ? "on an assumption" : "applies") : "not in this fabric";
          return h("li", {}, h("button", { type: "button", class: "nc-el " + cls, "data-e": String(n), title: `${said}${got && got.text ? ": " + got.text : ""}`,
            "aria-label": `E${n} ${x.name}: ${said}`, onclick: () => act(x) }, h("i", { class: "nc-dot", "aria-hidden": "true" }), h("b", {}, "E" + n), h("span", {}, x.name)));
        })));
    });
  }

  RP.page("cost", { title: "Create cost", popup: true }, async (arg, ctx) => {
    costBox = ctx.root;
    const L = state.meta.lists, M = state.meta;
    if (!state.sel) state.sel = blankSel();
    const sel = state.sel;
    if (!state.ncTab) state.ncTab = "cost";
    // a fabric with a weave name merged into another (Create cost checks): costed as the name kept, and said so
    const mergedFrom = sel.Weave && (M.weave_merged || {})[sel.Weave] ? sel.Weave : null;
    if (mergedFrom) { sel.Weave = M.weave_merged[mergedFrom]; state.reopened = null; }
    const flow = h("div", { class: "flow" }), out = h("div", { class: "cost-out", "aria-live": "polite" });
    // the Elements column: open beside the others; on a phone folded at the foot of the page (GP, 16 Dec 2026)
    const elsBody = h("div", { class: "nc-els-body" });
    const drawEls = () => { elsBody.replaceChildren(...elementsList(x => { elAction(x); requestAnimationFrame(() => lightChip(x.e, true)); })); };
    const phone = () => matchMedia("(max-width: 699.98px)").matches;
    const elsBox = h("details", { class: "nc-els", open: !phone() || null }, h("summary", {}, h("span", { class: "nc-col-h" }, "Elements"), h("span", { class: "nc-col-n" }, "E1–E24")), elsBody);
    const guideBox = h("div", { class: "nc-guide", role: "tabpanel", "aria-label": "Path map" });
    const similarBox = h("div", { class: "nc-similar", role: "tabpanel", "aria-label": "Paid for similar" }, h("p", { class: "sub" }, "Cost the fabric first: what was paid for similar cloth follows its construction."));
    const headTitle = h("span", { class: "nc-fab" }, "New fabric");
    const saveBtn = h("button", { type: "button", class: "btn primary nc-save", hidden: !can("do:upload") || null, onclick: e => saveLine(e.currentTarget) }, "Save");
    const barFig = h("div", { class: "k num" }), barTag = h("span", { class: "tag flat" });
    const saveBar = h("div", { class: "nc-savebar", hidden: true }, h("div", {}, h("div", { class: "lbl" }, "Should-cost"), barFig), barTag,
      can("do:upload") ? h("button", { type: "button", class: "btn primary", onclick: e => saveLine(e.currentTarget) }, "Save") : null);
    if (state.listId) saveBtn.dataset.saved = state.listId;
    // Save (GP, 16 Dec 2026, Q1 b): the costing, with every element as changed here, saved on its Right cost line (a new
    // line the first time, that line after)
    async function saveLine(b) {
      b.disabled = true;
      try {
        const r = await (await postJSON("/api/list/add", Object.assign({}, payload(sel), state.listId ? { _id: state.listId } : {}))).json();
        // GP, 16 Dec 2026 (Stage 1): an update is that same line; the toast gives its should-cost before and after
        const was = r.updated && r.before != null && r.after != null ? `Saved: should-cost ${rs(r.before)} → ${rs(r.after)}` : null;
        toast(was || (state.listId ? "Row updated in the list" : "Added to Right cost")); state.listId = r.id; saveBtn.dataset.saved = r.id; RP.shell.listChanged(); state.list = null;
      } catch (err) { toast("Not saved: " + err.message, false); }
      b.disabled = false;
    }

    let timer, last = 0;
    const recalc = () => {
      clearTimeout(timer);
      if (!ready(sel)) { ++last; saveBar.hidden = true; state.res = null; state.applies = null; repaintAfterCost(); return out.replaceChildren(waiting(sel)); }
      timer = setTimeout(async () => {
        const mine = ++last;
        try {
          const res = await (await postJSON("/api/cost", costBody(sel))).json();
          if (mine !== last) return;
          state.res = res; state.applies = res.elements || {};
          out.replaceChildren(...costView(res, sel));
          similarBox.replaceChildren(printed.similar || h("p", { class: "sub" }, "Nothing to show for this fabric."));
          barFig.textContent = `${rs(res.total_per_m)} / m`; const v = verdictOf(res); barTag.className = "tag " + v[0]; barTag.textContent = v[1]; saveBar.hidden = false;
          repaintAfterCost();
        }
        catch (e) { if (mine === last) { const old = out.querySelector(".cannot"); if (old) old.remove(); out.prepend(h("div", { class: "notice err cannot", role: "alert", style: "margin-top:0" }, h("b", {}, "Cannot cost this as typed: "), e.message + (out.children.length ? " The figures below are from before this change." : ""))); } }
      }, 160);
    };
    // what follows a new costing: the Elements column, the chips, the yarn lists, the Path map and Paid for similar
    function repaintAfterCost() {
      const hot = document.querySelector(".pg .nc-el.hot");
      drawEls(); paintChips(flow); if (hot) lightChip(Number(hot.dataset.e), true);
      flow.querySelectorAll("[data-live]").forEach(el => el.replaceWith(liveBits[el.dataset.live]()));
      if (state.ncTab === "map") drawGuide();
      headTitle.textContent = [[sel["Fabric code"], sel.Description].filter(v => !blank(v)).join(" — "), sel.Supplier].filter(v => !blank(v)).join(" · ") || "New fabric";
    }
    const set = (name, value, repaint = true) => {
      if (!["Fabric code", "Description", "Supplier", "Quoted price (Rs/m)", "Order quantity (m)", "GSM on the spec sheet"].includes(name)) state.reopened = null;      // once a costed choice changes, it is no longer the costing that was saved
      if (name === "Count system") {          // the same yarn, written in the new system: the typed numbers follow
        const from = COUNT_TO_NE[sel["Count system"] || "English count (Ne)"], to = NE_TO_COUNT[value];
        for (const f of ["Warp count", "Weft count"]) if (!blank(sel[f]) && sel[f] > 0 && from && to) sel[f] = Number(to(from(sel[f])).toPrecision(6));
      }
      sel[name] = value;
      if (name === "Pattern") { state.patternChosen = true; state.patternAuto = false; }
      if (name === "Print ground" && value === "Dyed" && blank(sel["Piece shade"])) sel["Piece shade"] = "Medium";
      if (name === "Content") { let cleared = false; for (const y of ["Warp yarn", "Weft yarn"]) if (sel[y] && contentOfYarn(sel[y]) !== value) { sel[y] = ""; cleared = true; } if (cleared) toast(`Yarn cleared: choose a ${value.toLowerCase()} yarn in stage 2`); }
      if (name === "Route") {                    // each route starts from its own defaults
        // choices made for another route are kept, out of sight, in case the buyer comes back to it
        const fill = (f, v) => { if (blank(sel[f])) sel[f] = v; };
        // "Weft (yarn dyed)" stays blank (as the pattern: a check's weft dyed, a stripe's not) until picked (GP, 15 Dec 2026, Q6)
        if (value === "Yarn Dyed") { fill("Warp yarn dyeing", "Medium"); fill("Weft yarn dyeing", "Medium"); }
        if (value === "Piece Dyed") fill("Piece shade", "Medium");
        // a printed fabric's pattern is its print: "Print" rather than "Solid", unless the buyer chose one themselves
        const PRINT = L.Pattern.includes("Print") ? "Print" : null;
        // a pattern woven in yarn-dyed cloth (checks, stripes, dual tone, solid) is not a printed fabric's: it becomes Print
        const WOVEN_PATTERN = /check|stripe|striper|tartan|dual tone|solid/i;
        if (PRINT && value === "Printed" && (blank(sel.Pattern) || WOVEN_PATTERN.test(sel.Pattern))) { sel.Pattern = PRINT; state.patternAuto = true; }
        else if (PRINT && value !== "Printed" && sel.Pattern === PRINT && state.patternAuto) { sel.Pattern = L.Pattern[0]; state.patternAuto = false; }
        if (value !== "Yarn Dyed" && M.small_lot_bands.includes(sel["Rate card quantity"])) { sel["Rate card quantity"] = L["Rate card quantity"][0]; toast("Quantity band cleared: bands below 800 m are for yarn dyed fabrics only"); }
      }
      if (name === "Warp yarn" && !sel["Weft yarn"]) sel["Weft yarn"] = value;      // most fabrics use one yarn both ways
      // a side's yarn changed: the lines set in Count breakup for that side no longer describe it
      if ((name === "Warp yarn" || name === "Weft yarn") && !blank(sel[name.split(" ")[0] + " yarn lines"])) { sel[name.split(" ")[0] + " yarn lines"] = ""; toast(`${name.split(" ")[0]} yarns from Count breakup cleared: the side's yarn changed`); }
      if (repaint) paint(name);
      recalc();
    };

    // --- field builders
    const idOf = n => "f-" + n.replace(/[^a-z0-9]+/gi, "-").toLowerCase();
    const wrap = (name, label, input, hint, wide) => h("div", { class: "field" + (wide ? " wide" : "") }, h("label", { for: idOf(name) }, label || name, h("span", { class: "nc-fchips", "data-field": name }, fieldChips(name))), input, hint ? h("span", { class: "hint" }, hint) : null);
    const pick = (name, list, o = {}) => {
      const opts = (o.options || L[list]).map(v => typeof v === "string" ? { value: v, text: v } : v);
      // a choice not made shows the list's first, which is the costing's own default (masters.resolve); it is not written into
      // the choices just by being drawn (every stage is open since 16 Dec 2026), so a fabric opened and saved unchanged keeps its choices
      const input = h("select", { id: idOf(name) }, o.blank ? h("option", { value: "" }, o.blank) : null, opts.map(v => h("option", { value: v.value, disabled: v.disabled || null }, v.text)));
      input.value = blank(sel[name]) && !o.blank ? opts[0].value : sel[name] ?? "";
      input.addEventListener("change", () => set(name, input.value));
      return wrap(name, o.label, input, o.hint, o.wide);
    };
    // every typed figure's message, under its box: said as soon as it is typed, gone once it is put right
    const showErrors = () => flow.querySelectorAll("[data-err]").forEach(el => {
      const n = el.dataset.err, e = fieldError(sel, n), inp = document.getElementById(idOf(n));
      el.textContent = e || ""; el.hidden = !e; if (inp) inp.setAttribute("aria-invalid", e ? "true" : "false");
    });
    const typed = (name, o = {}) => {
      const checked = !o.text && (LIMITS[name] || COUNT_FIELDS.includes(name));
      const input = h("input", { id: idOf(name), type: o.text ? "text" : "number", value: sel[name] ?? "", step: o.step || (o.text ? null : "any"), min: o.text || checked ? null : "0", inputmode: o.text ? null : "decimal", placeholder: o.placeholder,
        "aria-describedby": checked ? idOf(name) + "-err" : null });
      let wasDone = STAGES.map(st => st.done(sel)).join();
      // a box that holds what is not a number ("12a", "-") reads as empty: said as "Type a number", not taken as blank
      input.addEventListener("input", () => { const bad = !o.text && input.value === "" && input.validity && input.validity.badInput; set(name, o.text ? input.value : bad ? NaN : (input.value === "" ? "" : Number(input.value)), false); showErrors(); });
      input.addEventListener("change", () => {      // typing finished (or unfinished) a stage: its tick and summary follow, the buyer stays where they are
        const now = STAGES.map(st => st.done(sel)).join();
        if (now !== wasDone) { wasDone = now; setTimeout(() => { const id = document.activeElement && document.activeElement.id; paint(); const el = id && document.getElementById(id); if (el) el.focus({ preventScroll: true }); }, 0); }
      });
      const field = wrap(name, o.label, input, o.hint, o.wide);
      if (checked) { const e = fieldError(sel, name); field.append(h("span", { class: "ferr", id: idOf(name) + "-err", "data-err": name, role: "alert", hidden: !e || null }, e || "")); if (e) input.setAttribute("aria-invalid", "true"); }
      return field;
    };
    const chipset = (name, values, label) => h("div", { class: "field wide" }, h("span", { class: "lbl", id: idOf(name) + "-l" }, label, h("span", { class: "nc-fchips", "data-field": name }, fieldChips(name))),
      h("div", { class: "chips", role: "group", "aria-labelledby": idOf(name) + "-l" }, values.map(v => h("button", { type: "button", class: "chip", "aria-pressed": String(sel[name] === v), "data-v": v, onclick: () => set(name, v) }, v))));
    // a choice that is not built yet: says Coming soon when it is clicked (GP: never a badge)
    const soon = what => () => toast(`${what}: coming soon`);
    const segOf = (label, values, on, chips, later) => h("div", { class: "field wide" }, h("span", { class: "lbl" }, label, h("span", { class: "nc-fchips" }, chips || [])),
      h("div", { class: "nc-seg", role: "group", "aria-label": label }, values.map(v => h("button", { type: "button", "aria-pressed": String(v === on), onclick: v === on ? null : (later || soon(v)) }, v))));
    const yarnOptions = () => M.yarns.filter(y => y.content === sel.Content).sort((a, b) => (a.ne || 0) - (b.ne || 0) || a.key.localeCompare(b.key)).map(y => ({ value: y.key, text: y.rate === null || y.rate === undefined ? `${y.key} · no price yet` : `${y.key} · Rs ${fmt(y.rate, 0)}/kg${y.basis.startsWith("Placeholder") ? " · rate not yet sourced" : ""}` }));
    const isAdmin = () => can("do:edit_rates");

    // the bits of a stage that follow the costing (its yarn lines and shades): redrawn after each costing
    const liveBits = {
      lines: () => h("div", { class: "field wide", "data-live": "lines" }, yarnList("count")),
      shades: () => h("div", { class: "field wide", "data-live": "shades" }, sel.Route === "Yarn Dyed" ? yarnList("dyed") : []),
    };
    // the yarns of each side as the last costing has them: a letter, the yarn, its share; Count breakup or Dyed coverage breakup
    function yarnList(kind) {
      const res = state.res;
      if (!res) return [];
      const sides = sideLines(res, sel);
      const rows = [];
      for (const [side, lines] of Object.entries(sides)) for (const x of lines)
        rows.push(h("div", { class: "nc-yl-row" }, h("span", { class: "nc-tag" }, x.letter),
          kind === "dyed" ? h("span", {}, h("i", { class: "nc-sw", style: `background:${SHADE_SW[x.shade] || "#fff"}` }), `${x.shade || "Undyed"} · ${x.label}`) : h("span", {}, x.label, x.ne ? h("span", { class: "nc-muted" }, ` · ${fmt(x.ne, x.ne % 1 ? 1 : 0)} Ne`) : null),
          h("span", { class: "num" + (kind === "dyed" && x.assumed ? " nc-as" : "") }, `${fmt(x.share * 100, 0)}% of ${side === "Warp" ? "ends" : "picks"}${kind === "dyed" && x.assumed ? " ⚠" : ""}`)));
      const link = kind === "dyed"
        ? h("button", { type: "button", class: "lnk", onclick: () => openDyed() }, "Dyed coverage breakup")
        : h("button", { type: "button", class: "lnk", onclick: () => openCount() }, "Count breakup");
      return [h("span", { class: "lbl" }, kind === "dyed" ? "Each yarn's shade" : "Warp and weft yarns", h("span", { class: "nc-fchips" }, (kind === "dyed" ? [12, 13] : [5, 6, 7]).filter(n => applies()["E" + n]).map(chip))),
        h("div", { class: "nc-yl" }, rows), h("div", { class: "nc-links" }, link)];
    }

    const bodies = {
      cons: () => [
        typed("EPI", { label: "Ends per inch (EPI)" }), typed("PPI", { label: "Picks per inch (PPI)" }), typed("Finished width (in)", { label: "Finished width (inch)" }), typed("Reed space (in)", { label: "Reed space (inch)", hint: "Blank = from width" }),
        typed("GSM on the spec sheet", { label: "GSM on the spec sheet (g/m²)", hint: "Optional: set beside the worked-out weight" }),
        segOf("Width is", ["Full", "Cuttable"], "Full", [], soon("A cuttable width"))],
      yarn: () => { const opts = yarnOptions(); return [chipset("Content", M.contents, "Fabric content"),
        sel.Content && sel.Content !== M.contents[0] ? h("div", { class: "notice wide", style: "margin:0" }, "Yarn rates for this content are placeholders, and the weaving, dyeing and finishing rates were measured on 100% cotton. Treat the cost as provisional.") : null,
        !sel.Content ? h("p", { class: "sub wide", style: "margin:0" }, "Choose the fabric content first: the yarns follow it.")
          : opts.length ? [pick("Warp yarn", null, { options: opts, blank: "Choose...", wide: true }), pick("Weft yarn", null, { options: opts, blank: "Choose...", wide: true }),
            liveBits.lines(),
            // GP, 15 Dec 2026: several yarns on a side, each its share of the ends (warp) or picks (weft), each costed as its own line
            blank(sel["Warp yarn lines"]) ? typed("Warp yarn mix", { text: true, wide: true, placeholder: "e.g. 30s 50% + 2/70 50%", hint: "Optional: the warp's yarns and their shares of the ends" }) : null,
            blank(sel["Weft yarn lines"]) ? typed("Weft yarn mix", { text: true, wide: true, placeholder: "e.g. 40s 70% + 30s 30%", hint: "Optional: the weft's yarns and their shares of the picks" }) : null,
            h("details", { class: "wide more", open: state.countOpen || !blank(sel["Warp count"]) || !blank(sel["Weft count"]) || null, ontoggle: e => { state.countOpen = e.target.open; } }, h("summary", {}, "Type a different count (optional)"),
              h("div", { class: "fields", style: "margin-top:10px" }, pick("Count system", "Count system", { wide: true, hint: "Ne for cotton, lea for linen, denier for filament" }),
                typed("Warp count", { hint: "Blank = the yarn's own" }), typed("Weft count", { hint: "Blank = the yarn's own" })))]
            : h("div", { class: "notice wide", style: "margin:0" }, "No yarn of this content is in the yarn master yet. Add one under Yarn prices.")]; },
      colour: () => {
        const f = [chipset("Route", L.Route, "How it is coloured"), pick("Pattern", "Pattern", { wide: true, hint: "A stripe pattern on yarn dyed cloth takes the YD stripe weaving rate" })];
        if (fieldOn(sel, "Warp yarn dyeing")) f.push(pick("Warp yarn dyeing", "Yarn shade", { label: "Warp shade" }));
        if (fieldOn(sel, "Warp dyed %")) f.push(typed("Warp dyed %", { label: "Warp dyed %", hint: "Blank = 100" }));
        if (fieldOn(sel, "Weft (yarn dyed)")) f.push(pick("Weft (yarn dyed)", "Weft (yarn dyed)", { label: "Weft: dyed or undyed", blank: "As the pattern" }));
        if (fieldOn(sel, "Weft yarn dyeing")) f.push(pick("Weft yarn dyeing", "Yarn shade", { label: "Weft shade" }));
        if (fieldOn(sel, "Weft dyed %")) f.push(typed("Weft dyed %", { label: "Weft dyed %", hint: "Blank = 100; 0 for a stripe unless the weft is Dyed" }));
        if (fieldOn(sel, "Print method")) f.push(pick("Print method", "Print method", sel.Route === "Printed" ? { hint: "Rs a metre on top of the ground's dyeing" }
          : { label: "Print over the cloth", blank: "No print", hint: "Leave at No print for none" }));
        if (fieldOn(sel, "Print ground")) f.push(pick("Print ground", "Print ground", { hint: "White: scouring / bleaching; Dyed: the piece shade" }));
        if (fieldOn(sel, "Piece shade")) f.push(pick("Piece shade", "Piece shade"));
        f.push(liveBits.shades());
        return f;
      },
      weave: () => [mergedFrom && sel.Weave === M.weave_merged[mergedFrom] ? h("div", { class: "notice wide", style: "margin:0" }, `${mergedFrom} is merged into ${sel.Weave} (Rates and settings > Calculation settings > Create cost checks): this fabric is costed as ${sel.Weave}.`) : null,
        pick("Weave", null, { blank: "Choose...", options: weaveOptions(sel), label: "Weave type" }),
        fieldOn(sel, "Dobby shafts") ? pick("Dobby shafts", "Dobby shafts") : null, fieldOn(sel, "Top beam") ? pick("Top beam", "Top beam") : null,
        pick("Loom type", "Loom type"), pick("Mill tier", "Mill tier")],
      finish: () => [pick("Finish", "Finish", { wide: true })],
      terms: () => [typed("Fabric code", { text: true }), typed("Supplier", { text: true }), typed("Description", { text: true, wide: true }),
        typed("Quoted price (Rs/m)", { label: "Supplier's quote (Rs/m)", hint: "Ex-mill" }), typed("Order quantity (m)", { hint: "Shows the money at stake" }),
        // quantity is charged once: by the mill rate card's quantity band when one is chosen, else by the order size
        h("p", { class: "sub wide qtyhow", style: "margin:4px 0 0;font-size:12.5px" }, h("b", {}, "Order quantity is charged once. "),
          fieldOn(sel, "Order size") ? `This costing uses the order size (${RP.kit.sizeLabel(sel["Order size"] || L["Order size"][0])}). Choose a quantity band below to cost on the mill rate card's quantity terms instead.`
            : `This costing uses the quantity band (${sel["Rate card quantity"]}): the order size is not used while a band is chosen.`),
        // the slabs' own names meet at 3,000 m; an order of exactly 3,000 m is "3,000 m and above" (as the purchase orders are
        // put in a slab), so the middle one is shown as ending at 2,999 m (the value kept is the rate master's name)
        fieldOn(sel, "Order size") ? pick("Order size", null, { label: "Order size", hint: "Adds overhead for a smaller order", options: L["Order size"].map(v => ({ value: v, text: RP.kit.sizeLabel(v) })) }) : null,
        pick("Rate card quantity", null, { label: "Quantity band (mill rate card)", hint: "Optional: takes the place of the order size", wide: true, options: L["Rate card quantity"].map(v => ({ value: v, text: v === L["Rate card quantity"][0] ? "Not chosen (use the order size)" : v, disabled: sel.Route !== "Yarn Dyed" && M.small_lot_bands.includes(v) })) }),
        typed("Extra charge (Rs/m)", { wide: true }), typed("Weaving rate override (Rs/pick)", { step: "0.01", wide: true, hint: "Blank = use the rate table" })],
    };

    /* The six stages, each open (GP, 16 Dec 2026: the Inputs column, every step open by default). A stage's name goes to it
       (opened if folded); its caret folds it to a line that says what was chosen. The cost waits until the stages that need
       a choice have it. */
    const folded = () => (state.ncFolded = state.ncFolded || []);
    const goStage = id => { state.ncFolded = folded().filter(x => x !== id); paint(); const el = flow.querySelector(`[data-step="${id}"]`); if (el) { el.focus({ preventScroll: true }); el.scrollIntoView({ block: "nearest" }); } };
    const paint = (focusName) => {
      flow.replaceChildren(...STAGES.map((st, i) => {
        const open = !folded().includes(st.id), done = st.done(sel);
        const ids = (EL().stages[i] || { ids: [] }).ids, k = ids.filter(n => applies()["E" + n]).length;
        const sum = !open ? st.sum(sel) : "";
        const head = [h("span", { class: "step-n", "aria-hidden": "true" }, done && st.need ? "✓" : String(st.n)), h("h2", {}, st.title),
          state.applies ? h("span", { class: "nc-k" }, `${k} of ${ids.length}`) : null, sum ? h("span", { class: "step-sum" }, sum) : null];
        const fold = h("button", { type: "button", class: "step-caret", "aria-expanded": String(open), "aria-label": `${open ? "Fold" : "Open"} stage ${st.n}: ${st.title}`,
          html: svg('<path d="m6 9 6 6 6-6"/>', 14), onclick: () => { state.ncFolded = open ? folded().concat(st.id) : folded().filter(x => x !== st.id); paint(); } });
        return h("section", { class: "step" + (done ? " done" : "") + (open ? " open" : ""), "aria-label": `Stage ${st.n}: ${st.title}` },
          h("div", { class: "step-row" }, h("button", { type: "button", class: "step-head", "data-step": st.id, onclick: () => goStage(st.id) }, head), fold),
          open ? h("div", { class: "fields" }, bodies[st.id]()) : null);
      }));
      if (focusName) { const el = flow.querySelector(`[data-v="${CSS.escape(String(sel[focusName] ?? ""))}"]`) || $("#" + idOf(focusName), flow); if (el) el.focus({ preventScroll: true }); }
    };
    // an element's "Edit for this fabric": the Inputs tab, its stage open, the field in focus
    const goToField = f => {
      const st = stageOfField(f); if (!st) return false;
      showTab("cost"); state.ncFolded = folded().filter(x => x !== st); paint();
      const el = document.getElementById(idOf(f)) || flow.querySelector(`[data-step="${st}"]`);
      if (el) { el.scrollIntoView({ block: "center" }); el.focus({ preventScroll: true }); }
      return true;
    };
    state.setChoice = (name, value) => { set(name, value); };
    paint(); recalc(); drawEls();

    // --- the pop-ups: Count breakup (E5, E6, E7) and Dyed coverage breakup (E12, E13); each writes its choices to the costing
    const apply = changes => { Object.assign(sel, changes); state.reopened = null; paint(); recalc(); };
    const openCount = () => countBreakup(sel, state.res, apply);
    const openDyed = () => dyedBreakup(sel, state.res, apply);
    state.ncPop = { count: openCount, dyed: openDyed, ratio: openCount, own: n => elAction(elOf(n)) };

    /* --- an element clicked (the Path map's "Edit for this fabric", the Elements column, a remark's Change): its panel for this
       fabric (GP, 19 Dec 2026: every element, never Coming soon): its inputs on the page, its figures as boxes (the rate card's
       filled in) and Add to this fabric. Before the fabric is costed: its field in Inputs, as before. */
    function elAction(x) {
      if (state.res) return elementPanel(x);
      if (x.fields.length && goToField(x.fields.find(f => stageOfField(f) && (fieldOn(sel, f) || !ROUTE_ONLY.includes(f))) || x.fields[0])) return;
      toast("Cost the fabric first: fill the stages that need a choice", false);
    }
    const OWN = () => (SIT().elements && SIT().elements.own) || { figures: [], added: { key: "Added costs", limit: "Added cost (Rs/m)", note_max: 60, max: 20 } };
    const ownLimit = f => ((state.meta && state.meta.cost_limits) || {})[f.key] || [f.lo, f.hi];
    const UNIT = { "%": "%", "Rs/kg": "Rs/kg", "Rs/m": "Rs/m", "Rs/pick": "Rs/pick" };
    const sayFig = (v, u) => v === null || v === undefined || v === "" ? "—" : u === "%" ? `${fmt(v, v % 1 ? 2 : 0)}%` : `Rs ${fmt(v, u === "Rs/pick" ? 3 : v % 1 ? 2 : 0)}`;
    const addedOf = () => { try { const v = sel[OWN().added.key]; const got = typeof v === "string" ? JSON.parse(v) : v; return Array.isArray(got) ? got : []; } catch (e) { return []; } };
    // "E3 Unusual density" from "Unusual density: density stripes, empty dents"
    const shortName = x => `E${x.e} ${x.name.split(":")[0]}`;
    /* The panel "<E-n> for this fabric": what changes it on the page (fields, pop-ups, the rate read-only, a setting); each figure
       the element costs with, a box with the figure used (the rate card's, or the one typed), blank or the rate card's figure =
       the rate card; Add to this fabric: Rs a metre and a note, several, each its own cost line. Apply recosts; Save keeps it on
       the line, and its Log names each change. The rate card is never changed here. */
    function elementPanel(x) {
      const res = state.res, own = res.own || {}, figs = OWN().figures.filter(f => f.e === x.e), ak = OWN().added.key;
      const got = applies()["E" + x.e];
      const vals = {}, errs = {};
      for (const f of figs) vals[f.key] = blank(sel[f.key]) ? ((own[f.key] || {}).used ?? "") : sel[f.key];
      const mine = addedOf().filter(a => Number(String(a.e).replace(/^E/i, "")) === x.e).map(a => ({ rs: a.rs, note: a.note }));
      const others = addedOf().filter(a => Number(String(a.e).replace(/^E/i, "")) !== x.e);
      const body = h("div", { class: "nc-own" });
      const lim = OWN().added.limit, aLim = ((state.meta && state.meta.cost_limits) || {})[lim] || [-500, 500];
      const errOf = f => {
        const v = vals[f.key]; if (v === "" || v === null || v === undefined) return null;
        const [lo, hi] = ownLimit(f), card = (own[f.key] || {}).card;
        if (typeof v !== "number" || !isFinite(v)) return "Type a number";
        // the rate card's own figure, left as it is, is never range-checked (it is not sent: Apply blanks it), e.g. a weaving rate
        // of Rs 0.01 a pick on the card, below the 0.05 a person may type
        if (card !== null && card !== undefined && Math.abs(v - card) < 1e-9) return null;
        const per = f.unit === "%" ? "" : "/" + f.unit.split("/")[1];
        if (v < lo || v > hi) return `From ${sayFig(lo, f.unit)}${per} to ${sayFig(hi, f.unit)}${per}; blank for the rate card's`;
        return null;
      };
      const links = [];
      for (const f of x.fields) if (stageOfField(f) && (fieldOn(sel, f) || !ROUTE_ONLY.includes(f))) links.push(h("button", { type: "button", class: "lnk", onclick: () => { s.remove(); goToField(f); requestAnimationFrame(() => lightChip(x.e, true)); } }, f));
      if (x.popups.includes("count")) links.push(h("button", { type: "button", class: "lnk", onclick: () => { s.remove(); openCount(); } }, "Count breakup"));
      if (x.popups.includes("dyed") && sel.Route === "Yarn Dyed") links.push(h("button", { type: "button", class: "lnk", onclick: () => { s.remove(); openDyed(); } }, "Dyed coverage breakup"));
      for (const t of x.rates) links.push(h("button", { type: "button", class: "lnk", onclick: () => rateCard(t, (res.rates_used || []).find(u => u.table === t)) }, `${tableWords(t)} (rate card)`));
      if (x.settings.length) links.push(h("button", { type: "button", class: "lnk", onclick: () => settingCard(x) }, x.settings.join(", ")));
      const draw = () => {
        const rows = figs.map(f => {
          const o = own[f.key] || {}, typedNow = !blank(sel[f.key]);
          const box = h("input", { type: "number", step: f.unit === "Rs/pick" ? "0.001" : "any", inputmode: "decimal", value: vals[f.key] ?? "", "aria-label": `${f.label} for this fabric (${f.unit})`,
            class: typedNow ? "nc-typed" : null, "aria-invalid": errOf(f) ? "true" : "false" });
          box.addEventListener("input", () => { vals[f.key] = box.value === "" ? (box.validity && box.validity.badInput ? NaN : "") : Number(box.value); const e = errOf(f); box.setAttribute("aria-invalid", e ? "true" : "false"); const el = box.closest("td").querySelector(".ferr"); el.textContent = e || ""; el.hidden = !e; });
          const e = errOf(f);
          return h("tr", { "data-own": f.key }, h("td", { "data-l": "Figure", class: "full" }, h("b", {}, f.label), h("small", {}, typedNow ? "Typed for this fabric" : (o.source ? "Rate card: " + o.source.replace(/^(\w+): /, (m_, t) => tableWords(t) + ": ") : "Not in this fabric: 0"))),
            h("td", { "data-l": "Rate card", class: "n" }, sayFig(o.card, f.unit)),
            h("td", { "data-l": "For this fabric", class: "n" }, h("span", { class: "nc-ownbox" }, box, h("span", { class: "nc-unit" }, UNIT[f.unit])),
              h("span", { class: "ferr", role: "alert", hidden: !e || null }, e || "")),
            h("td", { class: "c" }, h("button", { type: "button", class: "lnk", title: "Use the rate card's figure", onclick: () => { vals[f.key] = o.card ?? ""; draw(); } }, "Rate card")));
        });
        const addRows = mine.map((a, k) => {
          const rsIn = h("input", { type: "number", step: "any", inputmode: "decimal", value: a.rs ?? "", "aria-label": "Rs a metre" });
          rsIn.addEventListener("input", () => { a.rs = rsIn.value === "" ? "" : Number(rsIn.value); });
          const noteIn = h("input", { type: "text", maxlength: String(OWN().added.note_max), value: a.note || "", placeholder: "What it is for", "aria-label": "What it is for" });
          noteIn.addEventListener("input", () => { a.note = noteIn.value; });
          return h("tr", {}, h("td", { "data-l": "What it is for", class: "full" }, noteIn), h("td", { "data-l": "Rs/m", class: "n" }, h("span", { class: "nc-ownbox" }, rsIn, h("span", { class: "nc-unit" }, "Rs/m"))),
            h("td", { class: "c" }, h("button", { type: "button", class: "lnk", "aria-label": "Remove this added cost", onclick: () => { mine.splice(k, 1); draw(); } }, "Remove")));
        });
        body.replaceChildren(...[
          links.length ? h("div", { class: "nc-own-links" }, h("span", { class: "lbl" }, "On the page"), links) : null,
          figs.length ? h("div", { class: "nc-side" }, h("h3", {}, "Figures", h("span", { class: "nc-sp" }, "Blank = the rate card's; for this fabric only")),
            h("table", { class: "nc-dt nc-own-t" }, h("thead", {}, h("tr", {}, ["Figure", "Rate card", "For this fabric", ""].map((t, i) => h("th", { class: i === 1 || i === 2 ? "n" : null }, t)))), h("tbody", {}, rows))) : null,
          h("div", { class: "nc-side" }, h("h3", {}, "Add to this fabric", h("span", { class: "nc-sp" }, "Rs a metre, its own cost line, not marked up")),
            mine.length ? h("table", { class: "nc-dt nc-own-t" }, h("tbody", {}, addRows)) : null,
            h("button", { type: "button", class: "lnk nc-add", onclick: () => { mine.push({ rs: "", note: "" }); draw(); const ins = body.querySelectorAll(".nc-own-t:last-of-type input[type=text]"); if (ins.length) ins[ins.length - 1].focus(); } }, `+ Add a cost to ${shortName(x)}`))].filter(Boolean));
      };
      draw();
      const s = popup(`${shortName(x)} for this fabric`, [chip(x.e)], got && got.text ? got.text : "Not in this fabric yet", body, () => {
        const ch = {};
        for (const f of figs) {
          const e = errOf(f); if (e) { toast(`${f.label}: ${e}`, false); return false; }
          const v = vals[f.key], o = own[f.key] || {};
          // the rate card's figure left as it was (or cleared): blank, so the line keeps following the rate card
          ch[f.key] = v === "" || v === null || (o.card !== null && o.card !== undefined && Math.abs(v - o.card) < 1e-9) ? "" : v;
        }
        const keep = [];
        for (const a of mine) {
          const empty = (a.rs === "" || a.rs === null || a.rs === undefined) && !String(a.note || "").trim();
          if (empty) continue;
          if (typeof a.rs !== "number" || !isFinite(a.rs) || a.rs === 0 || a.rs < aLim[0] || a.rs > aLim[1]) { toast(`An added cost is from Rs ${fmt(aLim[0], 0)} to Rs ${fmt(aLim[1], 0)} a metre, not zero`, false); return false; }
          if (!String(a.note || "").trim()) { toast("Say in a few words what each added cost is for", false); return false; }
          if (/[<>&"]/.test(a.note)) { toast('A note cannot hold < > & or "', false); return false; }
          keep.push({ e: "E" + x.e, rs: a.rs, note: String(a.note).trim() });
        }
        const all = others.concat(keep);
        const most = OWN().added.max || 20;
        if (all.length > most) { toast(`At most ${most} costs can be added to one fabric`, false); return false; }
        ch[ak] = all.length ? JSON.stringify(all) : "";
        apply(ch);
      }, "nc-dlg-own");
      s.querySelector(".dialog").style.setProperty("--width", "min(760px, calc(100vw - 32px))");
      return s;
    }
    /* --- the Path map tab (GP, 16 Dec 2026): the 24 elements in page order, in plain words, this fabric's reading of each, with
       "Edit for this fabric" and, for Admin where a setting backs it, "Use for all fabrics"; the ones not in this fabric folded */
    function drawGuide() {
      const a = applies(), all = EL().list, on = all.filter(x => a["E" + x.e]), off = all.filter(x => !a["E" + x.e]);
      const row = x => {
        const got = a["E" + x.e];
        return h("tr", { class: got ? "" : "off", "data-e": String(x.e) }, h("td", { class: "c" }, chip(x.e)),
          h("td", {}, x.name, got && got.text ? h("div", { class: "rd" + (got.assumed ? " nc-as" : "") }, got.text + (got.assumed ? " (assumed)" : "")) : null),
          h("td", { class: "c" }, h("button", { type: "button", class: "lnk", onclick: () => elAction(x) }, "Edit for this fabric"),
            x.settings.length && isAdmin() ? h("button", { type: "button", class: "lnk nc-rule", onclick: () => useForAll(x) }, "Use for all fabrics") : null));
      };
      const table = xs => h("table", { class: "nc-gt" }, h("tbody", {}, xs.map(row)));
      guideBox.replaceChildren(h("div", { class: "card nc-gst" },
        h("h3", {}, "In this fabric", h("small", {}, `${on.length} of ${all.length}`)), on.length ? table(on) : h("p", { class: "sub", style: "margin:12px 16px" }, "Cost the fabric first."),
        off.length ? h("details", { class: "nc-off" }, h("summary", {}, `Not in this fabric (${off.length})`), table(off)) : null));
    }

    // --- the tabs: Inputs and cost · Path map · Paid for similar
    const tabBtn = (id, label, extra) => h("button", { type: "button", role: "tab", class: "nc-tab", "data-tab": id, "aria-selected": String(state.ncTab === id), onclick: () => showTab(id) }, label, extra || null);
    const tabRow = h("div", { class: "nc-tabs", role: "tablist", "aria-label": "New cost" }, tabBtn("cost", "Inputs and cost"), tabBtn("map", "Path map", h("span", { class: "nc-cnt" }, "E1–E24")), tabBtn("similar", "Paid for similar"));
    function showTab(id) {
      state.ncTab = id;
      tabRow.querySelectorAll(".nc-tab").forEach(b => b.setAttribute("aria-selected", String(b.dataset.tab === id)));
      split.hidden = id !== "cost"; guideBox.hidden = id !== "map"; similarBox.hidden = id !== "similar";
      if (id === "map") drawGuide();
      requestAnimationFrame(fit);
    }

    const head = h("div", { class: "nc-head" },
      h("h1", {}, headTitle, h("span", { class: "nc-info", tabindex: "0", role: "img", "aria-label": INFO, title: INFO }, "i")),
      h("button", { class: "btn", type: "button", onclick: async () => { try { await download(await postJSON("/api/cost-sheet", payload(sel)), `Should cost ${sel["Fabric code"] || "fabric"}.xlsx`); } catch (err) { toast(err.message, false); } } }, "Download cost sheet"),
      h("button", { class: "btn nc-print", type: "button", onclick: printSheet }, "Print / PDF"),
      // the bar chart repeats the cost lines' shares: printed only when asked, so the report keeps to two pages (GP, 8 Dec 2026)
      // "Paid for similar cloth" likewise, printed only with "with paid for similar" ticked (GP, 9 Dec 2026)
      h("label", { class: "pr-with pr-with-chart" }, (() => { const c = h("input", { type: "checkbox" }); c.checked = printChart; c.addEventListener("change", () => { printChart = c.checked; }); return c; })(), " with chart"),
      h("label", { class: "pr-with pr-with-paid" }, (() => { const c = h("input", { type: "checkbox" }); c.checked = printPaid; c.addEventListener("change", () => { printPaid = c.checked; }); return c; })(), " with paid for similar"),
      saveBtn);
    // the Elements column's key, one line (GP: no explanation paragraphs)
    const legend = h("div", { class: "nc-legend" }, h("span", {}, h("i", { class: "nc-dot on" }), "applies"), h("span", {}, h("i", { class: "nc-dot as" }), "assumed"),
      h("span", {}, h("i", { class: "nc-dot off" }), "not in this fabric"));
    elsBody.before(legend);
    const actions = h("div", { class: "row-actions", style: "margin:0" },
      h("button", { class: "btn small", type: "button", onclick: () => { open(null, null); ctx.reload(); } }, "New fabric"),
      h("button", { class: "btn small", type: "button", onclick: () => { state.sel = exampleSel(); state.listId = null; state.rowNotes = null; state.sim = null; state.reopened = null; state.ncFolded = null; ctx.reload(); } }, "Load the example"));
    /* GP, 16 Dec 2026: three columns under the head and the tabs, Elements 25% · Inputs 25% · Right price 50%, each scrolling on
       its own in exactly the height left in the popup, so the page itself does not scroll. A phone: one long page, Right price
       first, then Inputs, then Elements folded (cost.css orders them), the Save bar at the bottom. */
    const split = h("div", { class: "cost-split", role: "tabpanel", "aria-label": "Inputs and cost" },
      h("div", { class: "pane pane-els", role: "navigation", "aria-label": "Elements" }, elsBox),
      h("div", { class: "pane pane-in", role: "form", "aria-label": "Fabric inputs" }, h("div", { class: "pane-head" }, h("span", { class: "nc-col-h" }, "Inputs"), actions), flow),
      h("div", { class: "pane pane-out" }, h("div", { class: "nc-col-h nc-out-h" }, "Right price"), out));
    const fit = () => {
      if (!split.isConnected) return removeEventListener("resize", fit);
      const box = ctx.root, top = split.getBoundingClientRect().top - box.getBoundingClientRect().top + box.scrollTop;
      split.style.height = box.clientWidth > 1000 ? Math.max(420, box.clientHeight - top - 14) + "px" : "";
    };
    addEventListener("resize", fit); requestAnimationFrame(() => showTab(state.ncTab)); setTimeout(fit, 300);
    return [head, tabRow, split, guideBox, similarBox, saveBar];
  });
  const INFO = "Fill each stage; the cost updates as you type. Every cost line names the element (E-number) it follows, and every assumption is a remark you can change. Save keeps the costing, with what you changed, on its Right cost line.";

  /* The negotiation brief: what to say about one quote. Where the tool is unsure of this kind of fabric it
     gives no target and says to ask for the break-up instead. Every figure is compared as printed, so the
     sums can be checked on the page. */
  const STANCE = { check: ["warn", "Check the quote first: it is more than 30% below should-cost"], push: ["down", "Push: the quote is above the range against should-cost"], fair: ["flat", "Fair: inside the range against should-cost"], below: ["up", "Below should-cost: a saving, if the specification holds"], ask: ["warn", "Ask for the break-up before naming a price"] };
  // the stance of a row once its gap has moved (a yarn move on the list): the same range, the new gap
  const stanceFor = (b, gapPct) => b.stance === "ask" ? "ask" : gapPct > b.band.hi + 1e-9 ? "push" : gapPct < b.band.lo - 1e-9 ? "below" : "fair";
  function briefCard(b, sel, moved) {
    const w = b.would_need, above = b.gap > 0, st = b.implausible ? ["warn", "Check the quote first"] : STANCE[b.stance];
    const lines = [], gapText = `${rs(Math.abs(b.gap))} (${pct(Math.abs(b.gap_pct))}) ${b.gap > 0 ? "above" : b.gap < 0 ? "below" : "at"} should-cost`;
    const band = `${rs(b.lower)} to ${rs(b.settle_up_to)}`;
    for (const c of b.caveats || []) lines.push(h("li", { class: "caveat" }, h("b", {}, "Before you use these figures: "), c));
    if (b.stance === "ask") {
      if (b.qty_only) lines.push(h("li", {}, h("b", {}, "Set the quantity first. "), b.weak[0].charAt(0).toUpperCase() + b.weak[0].slice(1) + ". Change it in step 6, and the brief will give a stance."));
      else lines.push(h("li", {}, h("b", {}, "Do not open with a number. "), "The should-cost is not firm here: " + b.weak.join("; ") + ". Ask for yarn count and rate, wastage, weaving per pick, dyeing per kilo, finish and margin, then cost it again."));
      if (b.qty_fix && state.setChoice) lines.push(h("li", {}, h("button", { type: "button", class: "btn small", onclick: () => state.setChoice(b.qty_fix.field, b.qty_fix.value) }, `Set ${b.qty_fix.field === "Order size" ? "the order size" : "the quantity band"} to ${b.qty_fix.value}`), " to cost it on the quantity typed."));
    } else if (b.stance === "push") lines.push(h("li", {}, h("b", {}, `Open at ${rs(b.open_at)} a metre and aim to settle at ${rs(b.settle_up_to)}, the top of the range against should-cost. `), `The range against should-cost for this fabric is ${band}: ${b.band.why}. The quote is ${rs(b.above_band)} above its top; ask the mill to show where that comes from. ` + (b.open_at > b.should + 0.005 ? `The opening figure is as far below the top of the range as the quote is above it, so it moves with the quote; it never goes below the should-cost, ${rs(b.should)}, which is where it stops once the quote is ${rs(b.settle_up_to - b.should)} or more above the range.` : `The opening figure is the should-cost: the quote is so far above the range that the mill has to justify all of the gap.`)));
    else if (b.stance === "fair") lines.push(h("li", {}, h("b", {}, "The quote is in line. "), `It is ${gapText}, inside the range against should-cost of ${band}: ${b.band.why}. Use the time on quantity terms, finish and delivery instead.`));
    else if (b.implausible) lines.push(h("li", {}, h("b", {}, "Check the quote first. "), `It is ${gapText}. No saving is counted until the quote is confirmed for this cloth, per metre.`));
    else lines.push(h("li", {}, h("b", {}, "The quote is below the range against should-cost: a saving, if the specification holds. "), `It is ${gapText}; the range against should-cost is ${band}. Before taking it, confirm the yarn, the construction and the finish are the ones costed here: a low price sometimes means a lighter cloth or a different yarn.`));
    if (above && (b.stance === "push" || b.stance === "ask")) {
      const parts = [], about = v => `about ${v}`;
      const phNote = " (the tool's own rate here is a placeholder, so ask for the mill's figure)";
      if (w.yarn) {
        const same = Math.abs(w.yarn.weft_now - w.yarn.warp_now) < 0.5;
        const t = same ? `warp and weft yarn both cost ${about("Rs " + fmt(w.yarn.warp, 0))} a kilo` + (w.yarn.placeholder ? phNote : `, not Rs ${fmt(w.yarn.warp_now, 0)}`)
          : `warp yarn costs ${about("Rs " + fmt(w.yarn.warp, 0))} a kilo and weft yarn ${about("Rs " + fmt(w.yarn.weft, 0))}` + (w.yarn.placeholder ? phNote : `, not Rs ${fmt(w.yarn.warp_now, 0)} and Rs ${fmt(w.yarn.weft_now, 0)}`);
        parts.push(h("li", {}, `${t} (${pctSigned(w.yarn.pct, 1)})`));
      }
      parts.push(h("li", {}, `or weaving is ${about("Rs " + w.weaving.rate.toFixed(3))} a pick` + (w.weaving.placeholder ? phNote : `, not Rs ${w.weaving.now.toFixed(3)}`) + ` (the gap less the losses, overhead and margin the mill adds on it is ${rs(w.weaving.per_m_before)} a metre, over ${fmt(w.weaving.picks, 0)} picks)`));
      parts.push(h("li", {}, `or the mill's margin is ${about(pct(w.margin.rate, 1))}` + (w.margin.placeholder ? phNote : `, not ${pct(w.margin.now, 1)}`)));
      lines.push(h("li", {}, h("b", {}, `For the quote to be right, one of these would have to be true; each alone explains the whole ${rs(b.gap)} a metre: `), h("ul", {}, parts), "Ask which it is. Each can be checked: the yarn against the yarn master and the market, the others against the mill's own sheet."));
    }
    if (b.at_stake !== null && b.quantity && !b.implausible) {
      const amt = `Rs ${fmt(Math.abs(b.at_stake), 0)}`, per = `${fmt(b.quantity, 0)} m × ${rs(Math.abs(b.gap))} a metre`;
      lines.push(h("li", {}, b.gap > 0 ? [h("b", {}, `At stake: ${amt} `), `above should-cost (${per}).`] : b.gap < 0 ? [h("b", {}, `Saving against should-cost: ${amt} `), `(${per}).`] : [h("b", {}, "Nothing at stake: "), "the quote equals the should-cost."]));
    }
    const fit = b.fit ? h("p", { class: "sub", style: "margin:8px 0 0;font-size:12px" }, `On ${b.fit.type} the tool is within 10% of the price paid for ${pct(b.fit.within10, 0)} of ${fmt(b.fit.fabrics, 0)} fabrics bought; on average they were paid ${pctSigned(b.fit.gap)} against should-cost, and the middle half between ${pctSigned(b.fit.p25)} and ${pctSigned(b.fit.p75)} (dashboard panel 1).`) : null;
    return h("div", { class: "card brief" }, h("div", { class: "card-head", style: "margin-bottom:8px" }, h("h2", {}, "For the negotiation" + (moved ? ` · ${moved}` : "")), h("span", { class: "tag " + st[0] }, st[1])),
      h("p", { class: "sub", style: "margin:0 0 8px" }, `Quote ${rs(b.quote)}, should-cost ${rs(b.should)}: the quote is ${gapText}.`),
      h("ul", { class: "brief-list" }, lines), fit);
  }

  /* What a move in the yarn price does to this fabric. The sliders re-cost it with the warp and weft
     rates moved; nothing is saved and the rate master is untouched. */
  function yarnSim(res, sel) {
    const y = res.yarn, sim = state.sim = state.sim || { warp: 0, weft: 0, both: true };
    const out = h("div", { class: "whatif-out", "aria-live": "polite" });
    let turn = 0, timer;
    const show = async () => {
      const mine = ++turn;
      const swapBrief = (b, label) => { const old = document.querySelector(".cost-out .brief"); if (old && b) old.replaceWith(briefCard(b, sel, label)); };
      const heroMoved = r => { const el = document.querySelector(".cost-out .hero-moved"); if (!el) return; el.hidden = !r; if (r) el.textContent = `With the yarn moved on the sliders below (warp Rs ${fmt(y.warp_rate * (1 + sim.warp / 100), 0)}/kg, weft Rs ${fmt(y.weft_rate * (1 + sim.weft / 100), 0)}/kg) the should-cost is ${rs(r.total_per_m)}` + (r.quote !== null ? `, and the quote is ${rs(Math.abs(r.gap))} (${pct(Math.abs(r.gap_pct))}) ${r.gap >= 0 ? "above" : "below"} it.` : "."); };
      if (!sim.warp && !sim.weft) { heroMoved(null); swapBrief(res.brief, null); return out.replaceChildren(h("span", { class: "sub", style: "margin:0" }, "Move a slider to see the price at a different yarn rate.")); }
      try {
        const body = Object.assign(costBody(sel), { "Warp yarn price override": y.warp_rate * (1 + sim.warp / 100), "Weft yarn price override": y.weft_rate * (1 + sim.weft / 100) });
        const r = await (await postJSON("/api/cost", body)).json(); if (mine !== turn) return;
        // one yarn-move rule everywhere (What-if's step 1, rules/costing.py yarn_sensitivity): overhead and margin the same in rupees
        const d = y.warp_per_10 * y.warp_rate * sim.warp / 1000 + y.weft_per_10 * y.weft_rate * sim.weft / 1000;
        r.total_per_m = res.total_per_m + d;
        if (r.quote !== null) { r.gap = r.quote - r.total_per_m; r.gap_pct = r.gap / r.total_per_m * 100; }
        heroMoved(r);
        swapBrief(r.brief, sim.warp === sim.weft ? `with yarn ${pctSigned(sim.warp, 0)}` : `with warp ${pctSigned(sim.warp, 0)}, weft ${pctSigned(sim.weft, 0)}`);
        out.replaceChildren(h("div", { class: "whatif-fig" }, h("span", { class: "lbl" }, `Warp at Rs ${fmt(y.warp_rate * (1 + sim.warp / 100), 0)}/kg, weft at Rs ${fmt(y.weft_rate * (1 + sim.weft / 100), 0)}/kg`), h("b", { class: "num" }, `${rs(res.total_per_m)} → ${rs(r.total_per_m)}`), h("span", { class: "tag " + (d > 0.005 ? "down" : d < -0.005 ? "up" : "flat") }, `${d >= 0 ? "+" : "−"}${fmt(Math.abs(d))} /m (${pctSigned(d / res.total_per_m * 100)})`),
          r.quote !== null ? h("span", { class: "sub", style: "margin:0" }, `the quote would be ${pct(Math.abs(r.gap_pct))} ${r.gap >= 0 ? "above" : "below"}`) : null));
      } catch (e) { if (mine === turn) out.replaceChildren(h("span", { class: "sub", style: "margin:0" }, e.message)); }
    };
    const row = (key, label, rate) => {
      const span = String(Math.max(20, Math.abs(sim.warp), Math.abs(sim.weft)));
      const slider = h("input", { type: "range", min: "-" + span, max: span, step: "1", value: String(sim[key]), id: "sim-" + key, "aria-label": label + " yarn price change, per cent" });
      const val = h("span", { class: "num simval" }, pctSigned(sim[key], 0));
      slider.addEventListener("input", () => { sim[key] = Number(slider.value); if (sim.both) { sim.warp = sim.weft = sim[key]; for (const k of ["warp", "weft"]) { $("#sim-" + k).value = sim[k]; $("#sim-" + k).nextSibling.textContent = pctSigned(sim[k], 0); } } else val.textContent = pctSigned(sim[key], 0); clearTimeout(timer); timer = setTimeout(show, 120); });
      return h("div", { class: "simrow" }, h("label", { for: "sim-" + key }, `${label} · Rs ${fmt(rate, 0)}/kg`), slider, val);
    };
    const both = h("input", { type: "checkbox", id: "sim-both" }); both.checked = sim.both; both.addEventListener("change", () => { sim.both = both.checked; });
    show();
    return h("div", { class: "card whatif" }, h("div", { class: "card-head", style: "margin-bottom:8px" }, h("div", { class: "kit-head" }, h("h2", {}, "If yarn prices move"), RP.kit.infoBtn([`On this fabric 10% on yarn is about ${(y.yarn_share * 10).toFixed(1)}% on the price. Each Rs 10 a kilo on the warp is ${rs(y.warp_per_10)} a metre; on the weft, ${rs(y.weft_per_10)}.`], "About If yarn prices move")),
        h("div", { style: "display:flex;gap:12px;align-items:center" }, h("label", { for: "sim-both", class: "opt" }, both, "Move both together"), h("button", { class: "btn small", type: "button", onclick: () => { state.sim = null; const c = document.querySelector(".cost-out .whatif"); c.replaceWith(yarnSim(res, sel)); } }, "Reset"))),
      row("warp", "Warp", y.warp_rate), row("weft", "Weft", y.weft_rate), out);
  }

  /* A saved costing opened again is costed on today's rates. Say what it cost then, what it costs now,
     and which rates behind it have changed. */
  function movedCard(res, re) {
    const then = re.then, diff = res.total_per_m - then.total_per_m, same = Math.abs(diff) < 0.005;
    const was = Object.fromEntries((then.rates || []).map(u => [u.Item, u]));
    const show = u => `${typeof u.Value === "number" ? fmt(u.Value, Math.abs(u.Value) < 10 ? 3 : 2).replace(/\.?0+$/, "") : u.Value}${u.Unit ? " " + u.Unit : ""}`;
    const rates = res.rates_used.filter(u => was[u.Item] && (String(was[u.Item].Value) !== String(u.Value) || String(was[u.Item].Choice) !== String(u.Choice)))
      .map(u => h("tr", {}, h("td", {}, u.Item), h("td", {}, show(was[u.Item])), h("td", {}, show(u)), h("td", { class: "wrap" }, String(was[u.Item].Choice) !== String(u.Choice) ? `${was[u.Item].Choice} → ${u.Choice}` : String(u.Choice))));
    const groupWas = Object.fromEntries(then.buckets.map(b => [b.name, b.amount]));
    const groups = res.buckets.filter(b => Math.abs(b.amount - (groupWas[b.name] ?? 0)) >= 0.005)
      .map(b => h("tr", {}, h("td", {}, b.name), h("td", { class: "n" }, fmt(groupWas[b.name] ?? 0)), h("td", { class: "n" }, fmt(b.amount)), h("td", { class: "n" }, (b.amount >= (groupWas[b.name] ?? 0) ? "+" : "") + fmt(b.amount - (groupWas[b.name] ?? 0)))));
    return h("div", { class: "card moved" },
      h("div", { class: "card-head", style: "margin-bottom:8px" }, h("h2", {}, `Since it was added on ${day(re.on)}`),
        h("span", { class: "tag " + (same ? "flat" : diff > 0 ? "down" : "up") }, same ? "no change" : `${diff > 0 ? "▲" : "▼"} ${rs(Math.abs(diff))} (${pct(Math.abs(diff) / then.total_per_m)}) ${diff > 0 ? "dearer" : "cheaper"}`)),
      h("p", { class: "sub", style: "margin:0 0 10px" }, same ? `It cost ${rs(then.total_per_m)} per metre then and costs the same on today's rates.` : `It cost ${rs(then.total_per_m)} per metre then and costs ${rs(res.total_per_m)} on today's rates.`),
      rates.length && !same ? h("div", { class: "table-wrap tall" }, stackable(h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Rate that changed"), h("th", {}, "Then"), h("th", {}, "Now"), h("th", {}, "Choice"))), h("tbody", {}, rates)))) : (same ? null : h("p", { class: "sub", style: "margin:0" }, "No single rate in the list differs; a table behind the costing (for example crimp, wastage or a setting) has changed.")),
      groups.length ? h("details", { style: "margin-top:10px" }, h("summary", { style: "cursor:pointer;color:var(--muted)" }, "By cost group, Rs per metre"), h("div", { class: "table-wrap tall", style: "margin-top:8px" }, stackable(h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Group"), h("th", { class: "n" }, "Then"), h("th", { class: "n" }, "Now"), h("th", { class: "n" }, "Change"))), h("tbody", {}, groups))))) : null);
  }

  function waiting(sel) {
    const errs = errorsOf(sel).filter(([n]) => fieldOn(sel, n));
    return h("div", { class: "card waiting" }, h("h2", {}, "The cost appears here"),
      errs.length ? h("div", { class: "notice err", role: "alert" }, h("b", {}, "Put these right first: "), h("ul", { style: "margin:4px 0 0;padding-left:18px" }, errs.map(([, e]) => h("li", {}, e)))) : null,
      h("ol", { class: "todo" }, STAGES.filter(st => st.need).map(st => { const ok = st.done(sel); return h("li", { class: ok ? "ok" : "" }, h("span", { "aria-hidden": "true" }, ok ? "✓" : "○"), " ", st.need, ok ? h("span", { class: "visually-hidden" }, " (done)") : null); })));
  }

  // the verdict in a word, as the brief has it (the stance words of Right cost)
  const VERDICT = { push: ["down", "Push"], fair: ["flat", "Fair"], below: ["up", "Below"], ask: ["warn", "Ask break-up"] };
  const verdictOf = res => !res.brief ? (res.quote === null || res.quote === undefined ? ["flat", "No quote"] : ["flat", "Not compared"])
    : res.brief.implausible ? ["warn", "Check quote"] : VERDICT[res.brief.stance] || ["flat", res.brief.stance];
  // a line's elements: its "e", else its S-numbers read as elements (a line costed before the elements)
  const eChips = l => [...new Set((l.e && l.e.length ? l.e : l.s || []).map(eNum).filter(n => n >= 1 && n <= 24))].sort((p, q) => p - q).map(chip);

  /* The path's maths (the mock-up's strip): Yarn + Dyeing + Weaving = Woven cloth, × (1 + weaving wastage), + Finish,
     ÷ (1 − final process wastage), + overhead, + margin (+ upcharges) = Should-cost. Every figure is the engine's: the strip
     only adds its groups up, as the engine did. */
  function pathMaths(res) {
    const bucket = n => (res.buckets.find(b => b.name === n) || { amount: 0, lines: [] });
    const line = n => res.buckets.flatMap(b => b.lines).find(l => l.name === n) || { amount: 0 };
    const cst = n => ((res.constants || []).find(c => c.name === n) || {}).value || 0;
    const Y = bucket("Yarn").amount, D = bucket("Yarn dyeing").amount, W = bucket("Sizing and weaving").amount;
    const extra = line("Extra charge").amount, F = bucket("Dyeing and finishing").amount - extra;
    const ww = line("Weaving wastage").amount, fw = line("Final process wastage").amount;
    const woven = Y + D + W, cloth = woven + ww + F + fw, oh = bucket("Overhead").amount, mg = bucket("Margin").amount;
    const up = res.total_per_m - cloth - oh - mg;
    const sp = n => applies()["E" + n] ? chip(n) : null;
    const step = (t, v, chips, cls) => h("div", { class: "nc-pstep" + (cls ? " " + cls : "") }, h("span", { class: "t" }, t), h("span", { class: "v num" }, fmt(v)), h("span", { class: "o" }, chips.filter(Boolean)));
    const op = t => h("span", { class: "nc-pop" }, t);
    const p = v => `${fmt(v * 100, v * 100 % 1 ? 1 : 0)}%`;
    return h("div", { class: "nc-path", role: "group", "aria-label": "Path maths" },
      step("Yarn", Y, [sp(7), sp(11)]), op("+"), step("Dyeing", D, [sp(12), sp(13)]), op("+"), step("Weaving", W, [sp(16)]), op("="),
      step("Woven cloth", woven, []), op(`× (1 + ${p(cst("Weaving wastage"))})`), op("+"), step("Finish", F, [sp(20), sp(14)]), op(`÷ (1 − ${p(cst("Final process wastage"))})`), op("="),
      step("With wastage", cloth, [sp(21)]), op(`+ ${p(cst("Overhead"))}`), step("Overhead", oh, [sp(21), sp(22)]), op(`+ ${p(cst("Margin"))}`), step("Margin", mg, [sp(21)]),
      Math.abs(up) >= 0.005 ? [op("+"), step("Upcharges", up, [sp(15), sp(20)])] : null, op("="), step("Should-cost", res.total_per_m, [sp(24)], "tot"));
  }

  // the links a remark offers (GP, 15 Dec 2026): the pop-up that changes what was assumed
  // own: a figure typed for this fabric (GP, 19 Dec 2026), changed in its element's panel
  const LINK_WORDS = { count_breakup: ["Count breakup", "count"], count_ratio: ["count ratio", "ratio"], dyed_breakup: ["Dyed coverage breakup", "dyed"], own: ["Change", "own"] };
  const remarkNode = r => h("span", { class: "nc-r" + (r.link === "own" ? " own" : " as") }, h("span", {}, r.text), LINK_WORDS[r.link] ? h("button", { type: "button", class: "lnk linkish", onclick: () => state.ncPop && state.ncPop[LINK_WORDS[r.link][1]](eNum(r.element || r.situation)) }, LINK_WORDS[r.link][0]) : null);
  // a step of the yarn's weight (engine.py yarn_steps' labels) in words: which factor it multiplies by
  const stepWord = label => /^x K\b/.test(label) ? "yarn constant" : /crimp/i.test(label) ? "crimp" : /wastage/i.test(label) ? "wastage" : "";
  // a rate inside the Maths column opens that rate, read-only (GP, 16 Dec 2026, Q2 a)
  function mathsCell(l, res) {
    const u = (l.rates || []).map(i => (res.rates_used || [])[i]).find(Boolean);
    const calc = String(l.calc || RP.kit.plainBasis(l.basis || ""));
    const m = u ? calc.match(/Rs [\d,.]+\/(?:kg|pick)/) : null;
    const top = m ? [calc.slice(0, m.index), h("button", { type: "button", class: "lnk linkish nc-rate", title: "Open this rate, read-only", onclick: () => rateCard(u.table, u) }, m[0]), calc.slice(m.index + m[0].length)] : calc;
    let under = null;
    const side = /^(Warp|Weft) yarn$/.exec(l.name);
    if (side && res.yarn_steps && res.yarn_steps[side[1].toLowerCase()]) {
      // Stage 4 (GP, 16 Dec 2026): the yarn's chain behind "Show maths" (the first line stays), each factor named where the
      // engine's step says which it is ("x 0.00059 yarn constant", "x 1.05 crimp", "x 1.03 wastage"); the figures are the engine's
      const chain = res.yarn_steps[side[1].toLowerCase()].map(s => s.calc + (stepWord(s.label) ? " " + stepWord(s.label) : "")).join(" → ");
      return h("td", { class: "mx" }, top, h("details", { class: "nc-mxmore" }, h("summary", {}, "Show maths"), h("small", {}, chain)));
    }
    if (l.basis && RP.kit.plainBasis(l.basis) !== calc) under = RP.kit.plainBasis(l.basis);
    return h("td", { class: "mx" }, top, under ? h("small", {}, under) : null);
  }
  /* The cost break-up (the mock-up's table): one row a line, grouped as the engine groups them, each group's subtotal;
     columns E · Line · Maths · Rs/m · Remarks. A remark sits on the first line that follows its element; the others above. */
  function breakup(res) {
    const shown = l => Math.abs(l.amount) >= 0.005;
    const lines = res.buckets.flatMap(b => b.lines.filter(shown));
    const at = new Map(), general = [];
    for (const r of res.remarks || []) {
      const e = eNum(r.element || r.situation);         // a remark saved with an S-number shows as its element
      const l = e && lines.find(x => eChips(x).some(c => Number(c.dataset.e) === e));
      if (l) { if (!at.has(l)) at.set(l, []); at.get(l).push(r); } else general.push(r);
    }
    const rows = [];
    for (const b of res.buckets) {
      const ls = b.lines.filter(shown);
      if (!ls.length) continue;
      rows.push(h("tr", { class: "grp" }, h("td", { colspan: "5" }, b.name)));
      for (const l of ls) {
        const [name, label] = l.name.split(": ");
        const rem = at.get(l) || [];
        rows.push(h("tr", { class: rem.length ? "hl" : null }, h("td", { class: "sn", "data-l": "E" }, eChips(l)),
          h("td", { class: "nm" }, name, label ? h("small", {}, label) : null), mathsCell(l, res), h("td", { class: "n amt num" }, fmt(l.amount)),
          h("td", { class: "rmk" }, h("div", { class: "nc-rm" }, rem.map(remarkNode)))));
      }
      if (ls.length > 1) rows.push(h("tr", { class: "sub" }, h("td", { class: "empty" }), h("td", { colspan: "2" }, b.name), h("td", { class: "n num" }, fmt(b.amount)), h("td", { class: "empty" })));
    }
    rows.push(h("tr", { class: "tot" }, h("td", { class: "empty" }), h("td", { colspan: "2" }, "Should-cost, ex-mill ", applies().E24 ? chip(24) : null), h("td", { class: "n num" }, rs(res.total_per_m)), h("td", { class: "empty" })));
    return h("div", { class: "card nc-break" },
      h("div", { class: "nc-ct-head" }, h("h2", {}, "Cost break-up"), h("span", { class: "nc-sp" }, "Rs per metre · " + ratesWords(res.rates_card))),
      general.length ? h("div", { class: "nc-rm nc-general" }, general.map(remarkNode)) : null,
      h("div", { class: "nc-ct-wrap" }, h("table", { class: "nc-ct" }, h("thead", {}, h("tr", {}, h("th", {}, "E"), h("th", {}, "Line"), h("th", {}, "Maths"), h("th", { class: "n" }, "Rs/m"), h("th", {}, "Remarks"))), h("tbody", {}, rows))));
  }

  const CHARTS = [["bars", "Bars"], ["waterfall", "Waterfall"], ["pie", "Pie"], ["treemap", "Treemap"], ["line", "Line"]];
  const CHART_NOTE = { bars: "One bar per cost, from zero, largest at the top. Best for seeing what matters most.", waterfall: "Each step starts where the one before ended. Best for seeing how the price builds up.", pie: "Each group's share of the price.", treemap: "Area is rupees per metre; sub-costs sit inside their group. Best for seeing where the money is.", line: "The running total after each step." };
  function costView(res, sel) {
    const title = [[sel["Fabric code"], sel.Description].filter(v => !blank(v)).join(" — "), sel.Supplier].filter(v => !blank(v)).join(" · ");
    const v = verdictOf(res), gc = res.gsm_check;
    const key = (lbl, ...kids) => h("div", { class: "nc-key" }, h("div", { class: "lbl" }, lbl), kids);
    const hero = h("div", { class: "card hero" },
      h("div", { class: "nc-keys" },
        key("Ex-mill should-cost", h("div", { class: "big num" }, `${rs(res.total_per_m)} / m`)),
        key("Supplier's quote", h("div", { class: "mid num" }, res.quote !== null && res.quote !== undefined ? [rs(res.quote), h("small", {}, ` ${pctSigned(res.gap_pct * 100, 1)}`)] : "None typed")),
        key("Verdict", h("span", { class: "tag " + v[0] }, v[1])),
        key("Weight", h("div", { class: "mid num" }, `${fmt(res.gsm, 1)} g/m²`, gc ? h("small", { class: "gsmspec" + (gc.warn ? " warn" : "") }, ` spec ${fmt(gc.spec, 0)}`) : null))),
      h("div", { class: "facts num" }, h("span", {}, `${rs(res.per_kg, 0)} / kg`), h("span", {}, `${fmt(res.finished_g_per_m, 0)} g per running metre`),
        gc ? h("span", { class: "gsmspec" + (gc.warn ? " warn" : "") }, `spec sheet ${fmt(gc.spec, 0)} g/m² (worked out ${pctSigned(gc.gap_pct, 1)})`) : null),
      gc && gc.warn ? h("div", { class: "notice warn gsmwarn", role: "note", style: "margin:8px 0 0" }, gc.words) : null,      // part P2 (gap study row 12)
      res.rates_of ? h("div", { class: "facts rates-of" }, h("span", {}, plainRatesOf(res.rates_of.text) + (res.rates_of.notes && res.rates_of.notes.length ? ". " + res.rates_of.notes.join("; ") : ""))) : null,      // stage 5: which rates
      pathMaths(res), h("div", { class: "notice info hero-moved", hidden: true, style: "margin:10px 0 0" }));

    const box = h("div"), note = h("div", { class: "sub", style: "margin:2px 0 0" });
    const negative = res.buckets.some(b => b.lines.some(l => l.amount < -0.005));
    const draw = () => {
      const fn = { bars: barsChart, waterfall, pie: pieChart, treemap: treemapChart, line: buildLine }[state.chart];
      box.replaceChildren(fn(res));
      if (negative && (state.chart === "pie" || state.chart === "treemap")) box.append(h("p", { class: "sub", style: "margin:10px 0 0" }, "A discount cannot be drawn as an area, so it is left out of this view. The bars and the waterfall show it."));
      note.textContent = state.chart === "pie" && state.wfMode === "all" ? "Each sub-cost's share of the price; sub-costs of one group share its colour and sit together."
        : state.chart === "bars" && !state.bySize ? "One bar per cost, from zero, in the order the price is built." : CHART_NOTE[state.chart];
      bigLabel.hidden = !(state.chart === "bars" || state.chart === "pie");
    };
    const seg = (items, key_, label) => { const g = h("div", { class: "seg", role: "group", "aria-label": label }); for (const [val, text] of items) g.append(h("button", { type: "button", "aria-pressed": String(state[key_] === val), onclick: () => { state[key_] = val; state.wfOpen.clear(); [...g.children].forEach(b => b.setAttribute("aria-pressed", String(b.textContent === text))); draw(); } }, text)); return g; };
    const zero = h("input", { type: "checkbox", id: "zero" }); zero.checked = state.showZero;
    zero.addEventListener("change", () => { state.showZero = zero.checked; draw(); });
    const big = h("input", { type: "checkbox", id: "bysize" }); big.checked = state.bySize;
    big.addEventListener("change", () => { state.bySize = big.checked; draw(); });
    const bigLabel = h("label", { for: "bysize", class: "opt", title: "Largest cost first. Untick for the order the price is built in." }, big, "Largest first");
    draw();
    const chart = h("div", { class: "card" },
      h("div", { class: "card-head" }, h("div", {}, h("h2", {}, "Where the price comes from"), note),
        h("div", { style: "display:flex;gap:10px 14px;align-items:center;flex-wrap:wrap" }, seg(CHARTS, "chart", "Chart"), seg([["groups", "Groups"], ["all", "All sub-costs"]], "wfMode", "Level of detail"),
          bigLabel,
          h("label", { for: "zero", class: "opt" }, zero, "Lines at zero"))),
      box,
      h("div", { class: "legend", "aria-hidden": "true" }, res.buckets.map((b, i) => Math.abs(b.amount) < 0.005 && b.lines.every(l => Math.abs(l.amount) < 0.005) ? null : h("span", {}, h("i", { style: `background:var(${GROUP_COLOR[i % 8]})` }), b.name))));

    const used = { columns: ["Item", "Choice", "Value", "Unit", "Basis"], rows: res.rates_used.map(u => [u.Item, u.Choice, u.Value, u.Unit, u.Basis]) };
    const ratesView = h("details", { class: "card" }, h("summary", {}, "Rates used and where each came from"), dataTable(used, { label: "Rates used" }));
    const odd = (res.warnings || []).length ? h("div", { class: "notice err", role: "alert" }, h("b", {}, "Check what was typed. "), res.warnings.join(" ")) : null;
    const moved = state.reopened ? movedCard(res, state.reopened) : null;
    const chosen = Object.entries(payload(sel)).filter(([k]) => !["Fabric code", "Description", "Supplier"].includes(k));
    const sayChoice = (k, val) => k === "Added costs" ? (() => { try { return JSON.parse(val).map(a => `${a.e} ${a.note} Rs ${a.rs}/m`).join("; "); } catch (e) { return String(val); } })() : String(val);
    const choices = h("details", { class: "card" }, h("summary", {}, "Choices behind this cost"), dataTable({ columns: ["Choice", "Value"], rows: chosen.map(([k, val]) => [k, sayChoice(k, val)]) }, { label: "Choices behind this cost" }));
    const fib = res.fibres && res.fibres.summary;     // a blend: which fibres are on confirmed rates (blends.py)
    const warn = res.placeholders.length ? h("div", { class: "notice", role: "status" }, h("b", {}, "Provisional. "), "Placeholder rates were used for: " + res.placeholders.join(", ") + ". These are starting guesses with no data behind them." + (fib ? ` Fibres: ${fib.text}.` : "")) : fib ? h("div", { class: "notice", role: "status" }, `Fibres: ${fib.text}.`) : null;
    const similar = similarCard(sel, res);
    printed = { res, sel, hero, similar, chosen, title };          // what Print lays out (printReport)
    return [hero, odd, warn, breakup(res), res.brief ? briefCard(res.brief, sel) : null, moved, yarnSim(res, sel), chart, choices, ratesView].filter(Boolean);
  }

  // ---------------------------------------------------------------- the yarns of each side, as the costing has them
  const SHADE_SW = { Undyed: "#ffffff", Light: "#cfe3f2", Medium: "#6c93c4", Dark: "#1f3a68", "Extra dark": "#0b1530" };
  const SHADES = ["Undyed", "Light", "Medium", "Dark", "Extra dark"];
  const LETTERS = "ABCDEFGHIJ";
  // a yarn key read for the pop-up's columns: '2/80' -> ply 2, count 80; '40S' -> 40 (Ne); else the resultant Ne
  function readKey(key, ne) {
    const t = String(key || ""), p = /(\d)\s*\/\s*(\d+(?:\.\d+)?)/.exec(t), s = /(\d+(?:\.\d+)?)\s*[sS]\b/.exec(t);
    if (p) return { count: Number(p[2]), ply: Number(p[1]) };
    if (s) return { count: Number(s[1]), ply: 1 };
    return { count: ne ? Number(fmt(ne, 2).replace(/,/g, "")) : "", ply: 1 };
  }
  // the ply the costing used (its line's plies) wins over a guess from the yarn's name: a lost ply moves the sizing band
  const plyKept = (rk, x) => x.ply && rk.ply !== x.ply && x.ne ? { count: Number(fmt(x.ne * x.ply, 2).replace(/,/g, "")), ply: x.ply } : rk;
  const linesOf = (sel, side) => { try { const v = sel[side + " yarn lines"]; const got = typeof v === "string" ? JSON.parse(v) : v; return Array.isArray(got) && got.length ? got : null; } catch (e) { return null; } };
  /* {Warp: [...], Weft: [...]}: each yarn with its letter, label, share (a fraction), Ne, kg, dye Rs/kg and shade. The shade is
     the line's own where Count / Dyed breakup set one, else the side's shade on its dyed share (the costing's dyed %). */
  function sideLines(res, sel) {
    const out = {}; let i = 0;
    const sits = (state.res && state.res.situations) || {}, assumed = (sits.S28 || {}).assumed || (sits.S30 || {}).assumed;      // the situations inside E12 and E13
    for (const side of ["Warp", "Weft"]) {
      const got = res[side.toLowerCase() + "_lines"] || [], given = linesOf(sel, side) || [];
      const sideShade = sel.Route === "Yarn Dyed" ? (sel[side + " yarn dyeing"] || "Medium") : "Undyed";
      const lines = got.length ? got : [{ label: sel[side + " yarn"], share: 1, ne: null }];
      out[side] = lines.map((x, k) => ({ letter: LETTERS[i++] || "?", label: x.label || x.yarn, yarn: x.yarn || x.label, share: x.share ?? 1, ne: x.ne, ply: x.plies, kg: x.kg, dye: x.dye,
        shade: (given[k] && given[k].shade) || (x.dye === 0 ? "Undyed" : sideShade), assumed: !!assumed && !(given[k] && given[k].shade) }));
    }
    return out;
  }

  // ---------------------------------------------------------------- the pop-ups
  function popup(title, chips, sub, body, onApply, cls) {
    const cancel = h("button", { type: "button", class: "btn" }, "Cancel");
    const go = h("button", { type: "button", class: "btn primary" }, "Apply and recost");
    const s = window.dialog(title, h("div", { class: "nc-dlg-body" }, h("div", { class: "nc-dlg-chips" }, chips, sub ? h("span", { class: "sub" }, sub) : null), body), [cancel, go]);
    const d = s.querySelector(".dialog"); d.classList.add("nc-dlg", cls); d.style.setProperty("--width", "min(980px, calc(100vw - 32px))");
    cancel.addEventListener("click", () => s.remove());
    go.addEventListener("click", () => { const ok = onApply(); if (ok !== false) s.remove(); });
    return s;
  }
  const SYSTEMS = ["English count (Ne)", "Metric count (Nm)", "Lea (linen)", "Denier", "Tex", "Worsted count (Nw)"];
  const FIBRES = ["Cotton", "Linen", "Polyester", "Viscose", "Modal", "Nylon", "Elastane", "Wool", "Silk"];
  const neOf = r => { const c = Number(r.count), f = COUNT_TO_NE[r.system]; return c > 0 && f ? f(c) / (Number(r.ply) || 1) : null; };
  const understood = r => { const ne = neOf(r); if (!ne) return "Type a count"; const sys = r.system.replace(/.*\((\w+)\)$/, "$1"); return (Number(r.ply) > 1 ? `${r.ply}-ply ${fmt(Number(r.count), 0)} ${sys} = ` : `${fmt(Number(r.count), Number(r.count) % 1 ? 1 : 0)} ${sys}${sys === "Ne" ? " single" : " = "}`) + (sys === "Ne" && !(Number(r.ply) > 1) ? "" : `${fmt(ne, ne % 1 ? 2 : 0)} Ne resultant`); };

  /* Count breakup (E5, E6, E7; GP, 15 Dec 2026): each yarn of the warp and the weft, its count, system, ply, fibre and share
     of the ends (warp) or picks (weft); a side of two or more yarns is saved as that side's yarn lines; a side of one yarn as
     its count. Shares add to 100% on each side. */
  function countBreakup(sel, res, apply) {
    if (!res) return toast("Cost the fabric first", false);
    const sides = sideLines(res, sel), yarns = state.meta.yarns.filter(y => !sel.Content || y.content === sel.Content);
    const fibreOf = key => { const y = state.meta.yarns.find(z => z.key === key); const c = y ? String(y.content || "") : ""; return /linen/i.test(c) ? "Linen" : /poly/i.test(c) && !/100% cotton/i.test(c) ? "Polyester" : "Cotton"; };
    const rows = {};
    for (const side of ["Warp", "Weft"]) {
      const given = linesOf(sel, side);
      rows[side] = (given || sides[side]).map((x, k) => {
        const sysTyped = !given && sides[side].length === 1 && !blank(sel[side + " count"]);
        const r = given ? { yarn: x.yarn || "", count: x.count ?? readKey(x.yarn, x.ne).count, system: SYSTEMS.find(s => s.includes(`(${x.system})`) || s === x.system) || "English count (Ne)", ply: x.ply || 1, fibre: x.fibre || fibreOf(x.yarn), share: x.share, shade: x.shade }
          : Object.assign({ yarn: x.yarn, system: sysTyped ? sel["Count system"] || "English count (Ne)" : "English count (Ne)", fibre: fibreOf(x.yarn), share: Math.round(x.share * 1000) / 10 },
            sysTyped ? { count: sel[side + " count"], ply: 1 } : plyKept(readKey(x.yarn, x.ne), x));
        r.letter = sides[side][k] ? sides[side][k].letter : LETTERS[k]; return r;
      });
    }
    const body = h("div", { class: "nc-count" });
    const ratio = h("input", { type: "text", class: "nc-ratio", placeholder: "1 : 1", "aria-label": "Warp count ratio" });
    const draw = () => {
      const sideBox = side => {
        const tot = rows[side].reduce((a, r) => a + (Number(r.share) || 0), 0), okSum = Math.abs(tot - 100) <= 0.5;
        const cell = (l, el, cls) => h("td", { "data-l": l, class: cls || null }, el);
        const inp = (r, k, attrs) => { const i = h("input", Object.assign({ value: r[k] ?? "", "aria-label": k }, attrs || {})); i.addEventListener("change", () => { r[k] = attrs && attrs.type === "number" ? (i.value === "" ? "" : Number(i.value)) : i.value; draw(); }); return i; };
        const selIn = (r, k, list) => { const s_ = h("select", { "aria-label": k }, list.map(v => h("option", { value: v }, v))); s_.value = r[k] ?? list[0]; s_.addEventListener("change", () => { r[k] = list === yarnKeys ? s_.value : s_.value; if (k === "yarn") Object.assign(r, readKey(s_.value, (state.meta.yarns.find(y => y.key === s_.value) || {}).ne), { system: "English count (Ne)", fibre: fibreOf(s_.value) }); draw(); }); return s_; };
        const yarnKeys = yarns.map(y => y.key);
        return h("div", { class: "nc-side" }, h("h3", {}, side, h("span", { class: "nc-sp" + (okSum ? "" : " nc-bad") }, rows[side].map(r => fmt(Number(r.share) || 0, 0)).join(" + ") + ` = ${fmt(tot, 0)}% of ${side === "Warp" ? "ends" : "picks"} ${okSum ? "✓" : "(must be 100)"}`)),
          h("table", { class: "nc-dt" }, h("thead", {}, h("tr", {}, ["Yarn", "Count", "System", "Ply", "Fibre", "Share %", "Understood as", ""].map(t => h("th", {}, t)))),
            h("tbody", {}, rows[side].map((r, k) => h("tr", {}, cell("Yarn", [h("b", {}, r.letter + " "), selIn(r, "yarn", yarnKeys.includes(r.yarn) ? yarnKeys : [r.yarn, ...yarnKeys])], "full"),
              cell("Count", inp(r, "count", { type: "number", min: "0", step: "any" })), cell("System", selIn(r, "system", SYSTEMS)), cell("Ply", selIn(r, "ply", [1, 2, 3, 4].map(String))),
              cell("Fibre", selIn(r, "fibre", FIBRES)), cell("Share %", inp(r, "share", { type: "number", min: "0", max: "100", step: "any" }), "n"), cell("Understood as", understood(r), "ua full"),
              cell("", rows[side].length > 1 ? h("button", { type: "button", class: "lnk", "aria-label": "Remove yarn " + r.letter, onclick: () => { rows[side].splice(k, 1); draw(); } }, "×") : null))))),
          h("button", { type: "button", class: "lnk nc-add", onclick: () => { const last = rows[side][rows[side].length - 1]; rows[side].push(Object.assign({}, last, { letter: LETTERS[rows.Warp.length + rows.Weft.length] || "?", share: 0, shade: undefined })); draw(); } }, `+ Add a ${side.toLowerCase()} yarn`));
      };
      const check = (res.remarks || []).find(r => r.situation === "S7");
      body.replaceChildren(
        h("div", { class: "nc-ratio-row" }, h("span", { class: "lbl" }, "Warp count ratio"), ratio,
          h("span", { class: "nc-seg" }, h("button", { type: "button", "aria-pressed": "true" }, "by ends"), h("button", { type: "button", "aria-pressed": "false", onclick: () => toast("A ratio by weight: coming soon") }, "by weight")),
          h("button", { type: "button", class: "btn small", onclick: () => { const parts = ratio.value.split(/[:/]/).map(Number).filter(x => x > 0); if (parts.length !== rows.Warp.length) return toast(`Type one figure for each of the ${rows.Warp.length} warp yarns`, false); const t = parts.reduce((a, b) => a + b, 0); parts.forEach((x, k) => { rows.Warp[k].share = Math.round(x / t * 1000) / 10; }); draw(); } }, "Fill the warp shares")),
        sideBox("Warp"), sideBox("Weft"),
        ...(check ? [h("div", { class: "nc-check" + (/agrees/.test(check.text) ? "" : " warn") }, h("b", {}, "Reverse check "), check.text)] : []));
    };
    draw();
    return popup("Count breakup", [5, 6, 7].map(chip), "Each yarn of the warp and the weft: its count, system and share.", body, () => {
      for (const side of ["Warp", "Weft"]) {
        const tot = rows[side].reduce((a, r) => a + (Number(r.share) || 0), 0);
        if (Math.abs(tot - 100) > 0.5) { toast(`${side}: the shares add to ${fmt(tot, 1)}%, not 100%`, false); return false; }
        if (rows[side].some(r => !neOf(r))) { toast(`${side}: type every yarn's count`, false); return false; }
      }
      const ch = {};
      const singles = ["Warp", "Weft"].filter(s => rows[s].length === 1);
      // one count system for both sides' single yarns (the costing's one Count system): both in Ne when they differ
      const sys = new Set(singles.map(s => rows[s][0].system)).size > 1 ? "English count (Ne)" : (singles.length ? rows[singles[0]][0].system : sel["Count system"]);
      for (const side of ["Warp", "Weft"]) {
        const rs_ = rows[side];
        if (rs_.length > 1) {
          ch[side + " yarn lines"] = JSON.stringify(rs_.map(r => ({ yarn: r.yarn, count: Number(r.count), system: r.system.replace(/.*\((\w+)\)$/, "$1").replace("linen", "lea"), ply: Number(r.ply) || 1,
            ne: Number(neOf(r).toFixed(4)), fibre: r.fibre, share: Number(r.share), ...(r.shade ? { shade: r.shade } : {}) })));
          ch[side + " yarn mix"] = ""; ch[side + " count"] = "";
        } else {
          const r = rs_[0], own = (state.meta.yarns.find(y => y.key === r.yarn) || {}).ne, ne = neOf(r);
          ch[side + " yarn lines"] = ""; ch[side + " yarn mix"] = "";
          if (r.yarn && r.yarn !== sel[side + " yarn"] && state.meta.yarns.some(y => y.key === r.yarn)) ch[side + " yarn"] = r.yarn;
          ch[side + " count"] = own && Math.abs(own - ne) < 0.01 ? "" : Number(NE_TO_COUNT[sys](ne).toPrecision(6));
        }
      }
      if (!blank(ch["Warp count"]) || !blank(ch["Weft count"])) ch["Count system"] = sys;
      apply(ch);
    }, "nc-dlg-count");
  }

  /* Dyed coverage breakup (E12, E13; GP, 15 Dec 2026 and 16 Dec, Q5 a): each warp and weft yarn with its shade and its share
     of that side's ends or picks; warp and weft toggles for a yarn-dyed stripe or check. A side of one yarn may be split into
     a shade and undyed (the side's shade and dyed %). A side of several yarns writes each line's "shade" (the yarn lines), and
     until the costing reads a line's shade (shade per yarn, another track), the side's shade and dyed % on the dyed yarns'
     weight, the costing's fallback; two dyed shades on one side wait for that track. */
  function dyedBreakup(sel, res, apply) {
    if (!res) return toast("Cost the fabric first", false);
    if (sel.Route !== "Yarn Dyed") return toast("Dyed coverage is for a yarn-dyed fabric: choose Yarn dyed in Colour", false);
    const sides = sideLines(res, sel);
    // Stage 4 (the buyer walk-through, GP 16 Dec 2026): it opens on what is costed: a side the costing gives no yarn dyeing
    // (its "<side> yarn dyeing" lines at Rs 0, e.g. a stripe's weft) opens unticked, Undyed
    const dyeLines = side => res.buckets.flatMap(b => b.lines).filter(l => l.name === side + " yarn dyeing" || l.name.startsWith(side + " yarn dyeing:"));
    const costedOn = side => { const ls = dyeLines(side); return ls.length ? ls.some(l => Math.abs(l.amount) >= 0.005) : null; };
    // a shade the person chose for a side keeps it ticked, whatever the line came to (a missing dye rate never turns it Undyed)
    const chosen = side => { const v = sel[side === "Warp" ? "Warp yarn dyeing" : "Weft (yarn dyed)"]; return !blank(v) && v !== "Undyed"; };
    const on = { Warp: chosen("Warp") || (costedOn("Warp") ?? sides.Warp.some(x => x.shade !== "Undyed")),
      Weft: chosen("Weft") || (costedOn("Weft") ?? (sides.Weft.some(x => x.shade !== "Undyed") && sel["Weft (yarn dyed)"] !== "Undyed")) };
    // the dye rate the costing used for a side's shade (its rates used), shown in place of "after you press Apply and recost"
    const dyeRate = (side, shade) => { const u = (res.rates_used || []).find(x => x.Item === side + " yarn dyeing" && String(x.Choice) === shade && /^Rs\/kg/.test(String(x.Unit || ""))); return u ? Number(u.Value) : null; };
    const rows = {};
    for (const side of ["Warp", "Weft"]) {
      rows[side] = sides[side].map(x => ({ letter: x.letter, label: x.label, yarn: x.yarn, ne: x.ne, ply: x.ply, kg: x.kg, dye: x.dye, assumed: x.assumed, parts: [{ shade: x.shade, share: x.share * 100 }] }));
      // a side of one yarn on a dyed share below 100: that share in the shade, the rest undyed
      const p = Number(sel[side + " dyed %"]);
      if (rows[side].length === 1 && !blank(sel[side + " dyed %"]) && p > 0 && p < 100) rows[side][0].parts = [{ shade: sel[side + " yarn dyeing"] || "Medium", share: p }, { shade: "Undyed", share: 100 - p }];
    }
    const body = h("div", { class: "nc-dyed" });
    const draw = () => {
      const tog = side => h("label", { class: "nc-tog" }, (() => { const c = h("input", { type: "checkbox", role: "switch" }); c.checked = on[side]; c.addEventListener("change", () => { on[side] = c.checked; draw(); }); return c; })(), side);
      const shadeRow = (r, part) => h("div", { class: "nc-shades", role: "group", "aria-label": `Shade of yarn ${r.letter}` }, SHADES.map(sh => h("button", { type: "button", "aria-pressed": String(part.shade === sh), onclick: () => { part.shade = sh; draw(); } }, h("i", { style: `background:${SHADE_SW[sh]}` }), sh)));
      const sideBox = side => {
        const dyed = rows[side].reduce((a, r) => a + r.parts.filter(p => p.shade !== "Undyed").reduce((b, p) => b + p.share * (rows[side].length > 1 ? 1 : 1), 0) * (rows[side].length > 1 ? 1 : 1), 0);
        const lines = rows[side].flatMap(r => r.parts.map((part, k) => h("tr", {}, h("td", { "data-l": "Yarn", class: "full" }, h("b", {}, r.letter + " "), r.label, k ? h("span", { class: "nc-muted" }, " (split)") : null),
          h("td", { "data-l": "Shade", class: "full" }, on[side] ? shadeRow(r, part) : "Undyed"),
          h("td", { "data-l": "Share %", class: "n" }, rows[side].length === 1 ? (() => { const i = h("input", { type: "number", min: "0", max: "100", step: "any", value: fmt(part.share, part.share % 1 ? 1 : 0).replace(/,/g, ""), class: r.assumed ? "nc-as" : null, "aria-label": "Share %" }); i.addEventListener("change", () => { part.share = Number(i.value) || 0; if (r.parts.length === 2) r.parts[1 - k].share = Math.max(0, 100 - part.share); draw(); }); return i; })()
            : h("span", { class: "num" + (r.assumed ? " nc-as" : "") }, fmt(part.share, part.share % 1 ? 1 : 0))),
          h("td", { "data-l": "Dye Rs/kg", class: "n num" }, !on[side] || part.shade === "Undyed" ? "0" : r.dye ? fmt(r.dye, 0) : dyeRate(side, part.shade) !== null ? fmt(dyeRate(side, part.shade), 0) : "after you press Apply and recost"))));
        return h("div", { class: "nc-side" }, h("h3", {}, side, h("span", { class: "nc-sp" }, on[side] ? `dyed ${fmt(dyed, 0)}% of ${side === "Warp" ? "ends" : "picks"}` : "not dyed")),
          h("table", { class: "nc-dt" }, h("thead", {}, h("tr", {}, ["Yarn", "Shade", "Share %", "Dye Rs/kg"].map((t, i) => h("th", { class: i > 1 ? "n" : null }, t)))), h("tbody", {}, lines)),
          on[side] && rows[side].length === 1 && rows[side][0].parts.length === 1 ? h("button", { type: "button", class: "lnk nc-add", onclick: () => { const r = rows[side][0]; r.parts = [{ shade: r.parts[0].shade === "Undyed" ? "Medium" : r.parts[0].shade, share: 60 }, { shade: "Undyed", share: 40 }]; draw(); } }, "+ Split this yarn into shades (e.g. 60% medium, 40% undyed)") : null);
      };
      body.replaceChildren(h("div", { class: "nc-togrow" }, h("span", { class: "lbl" }, `Yarn-dyed ${String(sel.Pattern || "fabric").toLowerCase()}: dye the`), tog("Warp"), tog("Weft"), h("span", { class: "nc-muted" }, "Stripe default: warp on, weft off")),
        sideBox("Warp"), sideBox("Weft"));
    };
    draw();
    return popup("Dyed coverage breakup", [12, 13].map(chip), "Each warp and weft yarn with its shade and share. Shade rates from the rate card.", body, () => {
      const ch = {};
      for (const side of ["Warp", "Weft"]) {
        const rs_ = rows[side];
        if (!on[side]) {
          if (side === "Weft") { ch["Weft (yarn dyed)"] = "Undyed"; ch["Weft dyed %"] = ""; } else { ch["Warp yarn dyeing"] = "Undyed"; ch["Warp dyed %"] = ""; }
          continue;
        }
        if (side === "Weft" && sel["Weft (yarn dyed)"] !== "Chambray, dyed weft") ch["Weft (yarn dyed)"] = "Dyed";
        if (rs_.length === 1) {
          const dyedParts = rs_[0].parts.filter(p => p.shade !== "Undyed");
          if (dyedParts.length > 1) { toast("Two dyed shades on one yarn: coming soon", false); return false; }
          const p = dyedParts.length ? dyedParts[0].share : 0;
          if (!dyedParts.length) { ch[side + " yarn dyeing"] = "Undyed"; ch[side + " dyed %"] = ""; continue; }
          ch[side + " yarn dyeing"] = dyedParts[0].shade; ch[side + " dyed %"] = p >= 99.95 ? "" : Number(p.toFixed(2));
          continue;
        }
        // several yarns: each line's own shade, and the side's shade and dyed % on the dyed yarns' weight until a line's shade is read
        const dyedShades = [...new Set(rs_.map(r => r.parts[0].shade).filter(s => s !== "Undyed"))];
        if (dyedShades.length > 1) { toast(`${side}: two dyed shades on one side wait for shade per yarn: coming soon`, false); return false; }
        const given = linesOf(sel, side) || rs_.map(r => ({ yarn: r.yarn, ne: r.ne ? Number(Number(r.ne).toFixed(4)) : undefined, ply: r.ply || 1, share: Number((r.parts[0].share).toFixed(2)) }));
        ch[side + " yarn lines"] = JSON.stringify(given.map((g, k) => Object.assign({}, g, { shade: rs_[k] ? rs_[k].parts[0].shade : g.shade })));
        ch[side + " yarn mix"] = "";
        const kgAll = rs_.reduce((a, r) => a + (r.kg || 0), 0), kgDyed = rs_.filter(r => r.parts[0].shade !== "Undyed").reduce((a, r) => a + (r.kg || 0), 0);
        if (!dyedShades.length) { ch[side + " yarn dyeing"] = "Undyed"; ch[side + " dyed %"] = ""; continue; }
        ch[side + " yarn dyeing"] = dyedShades[0];
        ch[side + " dyed %"] = kgAll > 0 && kgDyed < kgAll - 1e-9 ? Number((kgDyed / kgAll * 100).toFixed(2)) : "";
      }
      apply(ch);
    }, "nc-dlg-dyed");
  }

  /* Stage 4, plain words (GP, 16 Dec 2026): the rates a costing is on read "Today's rates" (the server's "Standard rates" and
     "Today's rates: the rate master in use"); a mill's card keeps its name. A rate table's name as the rate card titles it
     (web/pages/ratecard.js), never its sheet name (Warp_Crimp). The server's words and keys stay as they are. */
  const ratesWords = card => !card || card === "Standard rates" ? "Today's rates" : card;
  const plainRatesOf = t => String(t || "").replace(/^Today's rates: the rate master in use\b/, "Today's rates").replace(/ \(the rate master in use\)/g, "");
  const TABLE_WORDS = { Yarn_Rates: "Yarn prices", Warp_Crimp: "Warp crimp", Dye_Wastage: "Yarn and process wastage", Reed_Width: "Reed width",
    Weaving_Types: "Weaving", Warp_Sizing: "Warping and sizing", Yarn_Dyeing: "Yarn dyeing", Piece_Dye_Shades: "Piece dyeing", Dye_Process: "Dyeing process by fibre",
    Print_Methods: "Printing", Finishing_Base: "Finishing", Finishing_Rates: "Finish top-ups", Dobby_Charges: "Corduroy and top beam",
    Class_Defaults: "Overhead, margin, weaving wastage", Final_Wastage: "Final process wastage", Weft_Options: "Weft options", Mill_Tier: "Mill tiers",
    Quantity_Terms: "Order quantity", Order_Slab: "Order size slab", Mill_Sheet_Terms: "Mill sheet terms" };
  const tableWords = t => TABLE_WORDS[t] || String(t || "").replace(/_/g, " ").replace(/^(.)(.*)$/, (_, a, b) => a + b.toLowerCase());
  // a rate opened from the Maths column or the Path map: that rate, read-only (GP, 16 Dec 2026, Q2 a), and the rate card at its table
  const RATE_PAGE = { Yarn_Rates: ["yarn", "page:prices", "Yarn prices"] };
  function rateCard(table, u) {
    const [page, need, name] = RATE_PAGE[table] || ["ratecard/" + table, "page:rates", "the rate card"];
    const ph = u && (u.placeholder || /^Placeholder/i.test(String(u.Basis || "")));
    const rows = u ? [["Rate table", tableWords(u.table || table)], ["Item", u.Item], ["Choice", String(u.Choice ?? "")], ["Figure", `${num(u.Value)}${blank(u.Unit) ? "" : " " + u.Unit}`], ["Basis", String(u.Basis ?? "")]] : [["Rate table", table]];
    const body = h("div", { class: "nc-ratecard" }, h("table", { class: "nc-dt" }, h("tbody", {}, rows.map(([k, val]) => h("tr", {}, h("th", {}, k), h("td", {}, val))))),
      ph ? h("p", { class: "notice warn", style: "margin:8px 0 0" }, "⚠ A placeholder: no data behind this rate yet.") : null);
    const close = h("button", { type: "button", class: "btn" }, "Close");
    const open_ = can(need) ? h("a", { class: "btn", href: "#" + page, target: "_blank", rel: "noopener" }, `Open ${name}`) : null;
    const s = window.dialog(u ? `Rate: ${u.Item}` : "Rate", body, [open_, close].filter(Boolean));
    close.addEventListener("click", () => s.remove());
    return s;
  }
  // an element backed by a Calculation setting (a rule for every fabric): what it is now; Admin changes it there (Q1 b)
  function settingCard(x) {
    const a = applies()["E" + x.e], what = x.settings.join(", ");
    const close = h("button", { type: "button", class: "btn" }, "Close");
    const go = can("do:edit_rates") ? h("button", { type: "button", class: "btn primary", onclick: () => { s.remove(); useForAll(x); } }, "Use for all fabrics") : null;
    const s = window.dialog(`E${x.e} ${x.name}`, h("p", {}, `${what}${a ? ": " + a.text : ""}. The rule for every fabric, on Rates and settings › Calculation settings` + (go ? "." : "; Admin changes it there.")), [go, close].filter(Boolean));
    close.addEventListener("click", () => s.remove());
    return s;
  }
  // "Use for all fabrics" (Admin, GP 16 Dec 2026): asked first, as it moves every fabric's should-cost; then Calculation settings
  async function useForAll(x) {
    const what = x.settings.join(", ");
    const yes = typeof window.confirmBox === "function" ? await window.confirmBox("Use for all fabrics?", `${what} is one rule for every fabric: changing it moves the should-cost of every fabric. It is changed on Rates and settings › Calculation settings.`, "Open Calculation settings") : true;
    if (yes) window.open("#settings", "_blank", "noopener");
  }

  /* "Paid for similar cloth" (read only): the Fab groups of this construction (the same content, route, weave, counts,
     EPI and PPI, a width within an inch; any finish), with what was paid for them in the last 12 months. Nothing here
     changes the cost or the brief. */
  /* look v2 (10 Dec 2026): a wide table reads on a phone as one card a row; each cell carries its column's name (cost.css
     .cc-stack). The table itself is unchanged on a computer and on paper. */
  function stackable(table) {
    const names = [...table.querySelectorAll("thead th")].map(th => th.textContent.trim());
    table.classList.add("cc-stack");
    for (const tr of table.querySelectorAll("tbody tr")) [...tr.children].forEach((td, i) => { if (names[i]) td.dataset.l = names[i]; });
    return table;
  }
  function similarCard(sel, res) {
    if (!can("page:groups") && !can("page:cost")) return null;
    const box = h("div", { class: "card similar", hidden: true });
    const q = new URLSearchParams({ content: sel.Content || "", route: sel.Route || "", weave: sel.Weave || "", warp: sel["Warp yarn"] || "", weft: sel["Weft yarn"] || "",
      epi: sel.EPI, ppi: sel.PPI, width: sel["Finished width (in)"], warp_count: blank(sel["Warp count"]) ? "" : sel["Warp count"], weft_count: blank(sel["Weft count"]) ? "" : sel["Weft count"], count_system: sel["Count system"] || "" });
    (async () => {
      let d; try { d = await (await RP.kit.api("/api/groups/similar?" + q)).json(); } catch (e) { return; }       // no purchase history on this server: no card
      const groupLink = code => can("page:groups") ? h("a", { href: "#group/" + encodeURIComponent(code), onclick: e => { e.preventDefault(); RP.shell.go("group/" + encodeURIComponent(code)); } }, code) : h("b", {}, code);
      const bought = d.matches.filter(m => m.n);
      const head = RP.kit.cardHead("Paid for similar cloth", `What was paid in ${d.period.label} for Fab groups of this construction (the same content, route, weave, counts, EPI and PPI, a width within an inch; any finish).`);
      if (!d.matches.length) {
        // the same cloth filed on another dye method is named and linked (the cold review of 9aa559a: MUFAB0002 costed as
        // Printed, its group Fab-2078 filed as Piece Dyed)
        const other = d.other_routes || [];
        RP.kit.fill(box, head, h("p", { class: "sub", style: "margin:0" }, other.length ? [`No Fab group has this construction as ${sel.Route}, but the same construction is filed as `,
          other.map((m, i) => [i ? ", " : "", groupLink(m.code), ` (${m.route})`]), ": its purchases are on that group's page."] : "No Fab group has this construction yet."));
        box.hidden = false; return; }
      // nothing bought in the period: the sentence only, with the groups named (no table of empty cells)
      if (!bought.length) { RP.kit.fill(box, head, h("p", { class: "sub", style: "margin:0" }, `${d.matches.length === 1 ? "One Fab group has" : d.matches.length + " Fab groups have"} this construction (`,
        d.matches.slice(0, 6).map((m, i) => [i ? ", " : "", groupLink(m.code)]), `), but none was bought in ${d.period.label}.`)); box.hidden = false; return; }
      const row = m => h("tr", {}, h("td", {}, groupLink(m.code), h("div", { class: "sub", style: "margin:0" }, m.finish || "")),
        h("td", { class: "n" }, m.n ? fmt(m.n, 0) : "none"), h("td", { class: "n" }, m.median === null ? "" : fmt(m.median)),
        h("td", { class: "n" }, m.n ? `${fmt(m.low)} to ${fmt(m.high)}` : ""), h("td", { class: "n" }, m.enough ? `${fmt(m.lower)} to ${fmt(m.upper)}` : m.n ? "too few orders" : ""),
        h("td", { class: "n" }, m.median === null ? "" : pctSigned((m.median / res.total_per_m - 1) * 100)));
      RP.kit.fill(box, head,
        h("div", { class: "table-wrap" }, stackable(h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Fab group"), h("th", { class: "n" }, "Purchases"), h("th", { class: "n" }, "Median Rs/m"),
          h("th", { class: "n" }, "Lowest to highest Rs/m"), h("th", { class: "n", title: `The median, ±5% to ±10%: the middle half of the group's prices round its median; it needs purchases on ${d.min_for_range} separate orders` }, "Fab group price range Rs/m"),
          h("th", { class: "n", title: "The median paid against this should-cost" }, "Median against should-cost"))), h("tbody", {}, bought.slice(0, 6).map(row))))),
        d.matches.length > Math.min(6, bought.length) ? h("p", { class: "sub", style: "margin:6px 0 0" }, `And ${d.matches.length - Math.min(6, bought.length)} more groups of this construction` + (d.matches.length > bought.length ? ", some not bought in the period." : ".")) : null);
      box.hidden = false;
    })();
    return box;
  }

  /* Print / PDF: the should-cost report, laid out as GP's reference (docs/reference/create-cost-print.pdf; GP, 8 and 9 Dec
     2026). Built from the cost as drawn, only while it prints (the screen keeps its own view), whether from the Print button
     or the browser's own menu. On paper: A4 portrait, 12 mm margins, the footer on every page (@page margin boxes: the
     fabric, its should-cost, when it was printed, page n of N). Each section moves whole to the next page when it does not
     fit; only a table longer than a page splits, its header row repeated and no row cut. GP's sections, in GP's order: the
     header (the figure and three stats), the inputs (two tables side by side), the constants (8 tiles, value and name), the
     yarn weight per metre, the cost lines (the share strip on top), the rates used (one row when warp and weft share a
     rate), then what was paid for similar cloth and the bar chart, each only with its tick box beside Print. A section the
     answer does not carry (an older server) is left out; the rest still prints. */
  let printed = null;                      // the cost drawn last: { res, sel, hero, similar, chosen, title } (costView)
  // up to 5 decimals, trailing zeros dropped, written by FE-Kit's fmt (K 0.00059, a share 6.5%)
  const num = v => typeof v === "number" ? fmt(v, 5).replace(/(\.\d*?)0+$/, "$1").replace(/\.$/, "") : String(v ?? "");
  const stepNum = v => typeof v !== "number" ? String(v ?? "") : Number.isInteger(v) ? fmt(v, 0) : Math.abs(v) >= 1 ? fmt(v, 3) : fmt(v, 4);
  const cssString = t => '"' + String(t).replace(/\\/g, "\\\\").replace(/"/g, '\\"').replace(/[\r\n]+/g, " ") + '"';
  const td = (text, cls, attrs) => h("td", Object.assign({ class: cls || null }, attrs || {}), text);
  // a table of fixed column widths (its <colgroup>), its header row repeated on every page it runs onto
  const prTable = (cls, cols, ...bodies) => h("table", { class: "pr-table " + cls },
    h("colgroup", {}, cols.map(([, w]) => h("col", { style: `width:${w}%` }))),
    h("thead", {}, h("tr", {}, cols.map(([t, , c]) => h("th", { class: c || null }, t)))), bodies);
  const prSection = (cls, title, ...kids) => h("section", { class: "pr-sec " + cls }, h("h2", { class: "pr-h" }, title), kids);
  // the constants printed as tiles, by name (GP, 9 Dec 2026): the old weft method's weft crimp stands in for the weft wastage;
  // a name the costing does not list is left out: 7 tiles (no Finishing shrinkage since "PPI is" was dropped, GP 16 Dec 2026)
  const TILES = ["K (kg per m of Ne 1)", "Warp crimp", "Warp wastage", ["Weft wastage", "Weft crimp (old weft method)"], "Weaving wastage", "Overhead", "Margin"];
  // the strip's blues, darkest first: group i of n, from the report's blue to a pale one
  const BLUE = [11, 102, 204], PALE = [212, 228, 246];
  const blue = (i, n) => { const t = n > 1 ? i / (n - 1) : 0; return `rgb(${BLUE.map((c, k) => Math.round(c + (PALE[k] - c) * t)).join(",")})`; };

  let printChart = false, printPaid = false;      // "with chart" and "with paid for similar" beside Print
  function printReport() {
    const { res, sel, similar, chosen, title } = printed, tot = res.total_per_m;
    const share = v => pct(tot ? v / tot : 0);
    const shown = l => Math.abs(l.amount) >= 0.005;           // a line at Rs 0 is not printed (GP); any line above it is

    // 1. the header: what is costed and on which rates, the figure, and three stats beside it
    const stat = (fig, lbl) => h("div", { class: "pr-stat" }, h("b", {}, fig), h("span", {}, lbl));
    const ro = res.rates_of;
    const head = h("header", { class: "pr-hero" },
      h("div", { class: "pr-title" }, title ? title + " · " : "", "ex-mill should-cost"),
      ro ? h("div", { class: "pr-rates-of" }, ro.text + (ro.notes && ro.notes.length ? ". " + ro.notes.join("; ") : "")) : null,
      h("div", { class: "pr-hero-row" },
        h("div", { class: "pr-big" }, rs(tot), h("small", {}, " / m")),
        h("div", { class: "pr-stats" }, stat(rs(res.per_kg, 0), "/ kg"), stat(`about ${fmt(res.gsm, 0)}`, "g/m²"), stat(`${fmt(res.finished_g_per_m, 0)} g`, "per running metre"))),
      // a quote typed, or a spec-sheet weight, says so under the figure as on screen
      res.quote !== null && res.quote !== undefined ? h("div", { class: "pr-hero-note" }, `Quote ${rs(res.quote)}/m is ${rs(Math.abs(res.gap))} (${pct(Math.abs(res.gap_pct))}) ${res.gap >= 0 ? "above" : "below"} should-cost`) : null,
      res.gsm_check ? h("div", { class: "pr-hero-note" + (res.gsm_check.warn ? " warn" : "") }, `Spec sheet ${fmt(res.gsm_check.spec, 0)} g/m² (worked out ${pctSigned(res.gsm_check.gap_pct, 1)})` + (res.gsm_check.warn ? ". " + res.gsm_check.words : "")) : null);

    // 2. the inputs: the choices behind this cost, in two tables side by side (down the left one, then the right)
    const half = Math.ceil(chosen.length / 2);
    const inTable = list => prTable("pr-inputs-t", [["Choice", 52], ["Value", 48]], h("tbody", {}, list.map(([k, v]) => h("tr", {}, td(k, "k"), td(String(v), "v")))));
    const inputs = prSection("pr-inputs", "Inputs", h("div", { class: "pr-two" }, inTable(chosen.slice(0, half)), inTable(chosen.slice(half))));

    // 3. the constants it uses: 8 tiles, the value and its name (no source, GP's decision of 9 Dec 2026)
    const byName = Object.fromEntries((res.constants || []).map(c => [c.name, c]));
    const tiles = TILES.map(n => [].concat(n).map(x => byName[x]).find(Boolean)).filter(Boolean);
    const constValue = c => c.unit === "share" && typeof c.value === "number" ? `${num(+(c.value * 100).toFixed(3))}%` : `${num(c.value)}${blank(c.unit) ? "" : " " + c.unit}`;
    const constants = tiles.length ? prSection("pr-constants", "Constants it uses",
      h("div", { class: "pr-tiles" }, tiles.map(c => h("div", { class: "pr-tile" }, h("b", {}, constValue(c)), h("span", {}, c.name))))) : null;

    // 4. the yarn weight per metre, step by step: the warp a to e, the weft a to d, then the two together
    const ys = res.yarn_steps || null;
    const side = (name, steps) => steps && steps.length ? h("tbody", { class: "pr-keep" },
      h("tr", { class: "pr-sub" }, h("td", { colspan: "3" }, name)),
      steps.map(s => h("tr", {}, td(`${s.step}. ${s.label || ""}`), td(s.calc || "", "nw c"), td(stepNum(s.result), "n b")))) : null;
    const kgTotal = (Number(res.warp_kg) || 0) + (Number(res.weft_kg) || 0);
    const yarn = ys ? prSection("pr-yarn", "Yarn weight per metre",
      prTable("pr-yarn-t", [["Step", 56], ["Calculation", 28], ["Result", 16, "n"]], side("Warp", ys.warp), side("Weft", ys.weft),
        h("tbody", { class: "pr-yarn-total" }, h("tr", {}, td("Total yarn"), td(`warp ${fmt(res.warp_kg, 4)} + weft ${fmt(res.weft_kg, 4)}`, "nw"), td(`${fmt(kgTotal, 4)} kg/m`, "n")))),
      h("p", { class: "pr-note" }, "PPI x reed space (in) = metres of weft per metre, because 39.37 in/m x 0.0254 m/in = 1.")) : null;

    // 5. the cost lines: the share strip on top (one segment a group, darkest first), then one row a line, its group named on
    //    its first line; the base after the direct costs, then wastage, overhead, margin, the extra charge, and the
    //    should-cost. The running total adds the printed lines; a group never splits across pages.
    const bodies = [], hasBase = typeof res.base === "number";
    let run = 0, n = 0, baseDone = !hasBase;
    // the extra charge is not in the base (the engine adds it after the margin, not marked up): it prints on its own
    // row after the margin, so the base row closes on the direct costs only
    const isExtra = l => l.name === "Extra charge";
    const extras = res.buckets.flatMap(b => b.lines.filter(l => isExtra(l) && shown(l)));
    const order = res.buckets.map(b => ({ ...b, lines: b.lines.filter(l => !isExtra(l)) }));
    const at = order.findIndex(b => b.name === "Margin");
    if (extras.length) order.splice(at < 0 ? order.length : at + 1, 0, { name: "Extra charge (not marked up)", lines: extras });
    const groups = order.map(b => ({ name: b.name, lines: b.lines.filter(shown) })).filter(g => g.lines.length)
      .map(g => Object.assign(g, { sum: g.lines.reduce((a, l) => a + l.amount, 0) }));
    for (const g of groups) {
      const rows = g.lines.map((l, i) => {
        run += l.amount; n += 1;
        // the group's name on its first line, its sum and share under it when it has more than one line
        const grp = i ? null : td([h("b", {}, g.name), g.lines.length > 1 ? h("div", { class: "pr-grp-sum" }, `${fmt(g.sum)} · ${share(g.sum)}`) : null], "g", { rowspan: String(g.lines.length) });
        return h("tr", {}, grp, td(String(n), "i"), td(l.name), td(l.calc || RP.kit.plainBasis(l.basis || ""), "c"), td(fmt(l.amount), "n b"), td(fmt(run), "n c"), td(share(l.amount), "n c"));
      });
      bodies.push(h("tbody", { class: "pr-keep" }, rows));
      if (!baseDone && run >= res.base - 0.006) {          // the direct costs are in: the base, as the engine has it
        baseDone = true;
        // the base row shaded, a little white space above and below it (two empty rows)
        const gap = () => h("tr", { class: "pr-gap", "aria-hidden": "true" }, h("td", { colspan: "7" }));
        bodies.push(h("tbody", { class: "pr-base" }, gap(), h("tr", {}, td("Base", null, { colspan: "3" }), td(`direct costs, lines 1 to ${n}`), td(fmt(res.base), "n"),
          td(Math.abs(run - res.base) < 0.006 ? fmt(run) : "", "n"), td(share(res.base), "n")), gap()));
      }
    }
    // the should-cost said as its parts, each named with its value
    const parts = [["base", res.base], ["wastage", res.process_wastage], ["overhead", res.overhead], ["order-size overhead", res.order_size_overhead],
      ["margin", res.margin], ["extra charge", extras.reduce((a, l) => a + l.amount, 0)]].filter(([k, v]) => typeof v === "number" && (Math.abs(v) >= 0.005 || ["base", "margin"].includes(k)));
    const rest = tot - parts.reduce((a, [, v]) => a + v, 0);
    if (parts.length && Math.abs(rest) >= 0.005) parts.push(["upcharges and terms", rest]);
    bodies.push(h("tbody", { class: "pr-total" }, h("tr", {}, td("Should-cost", null, { colspan: "3" }), td(parts.length >= 2 ? parts.map(([k, v]) => `${k} ${fmt(v)}`).join(" + ") : "every line above", "c"),
      td(fmt(tot), "n pr-fig"), td(fmt(run), "n"), td("100.0%", "n"))));
    // the strip draws the groups that add to the price (a discount has no width), its legend one dot a group
    const pos = groups.filter(g => g.sum > 0.005), posSum = pos.reduce((a, g) => a + g.sum, 0) || 1;
    const strip = h("div", { class: "pr-strip-wrap" },
      h("div", { class: "pr-strip", role: "img", "aria-label": "Share of the price by cost group" }, pos.map((g, i) => h("span", { style: `width:${g.sum / posSum * 100}%;background-color:${blue(i, pos.length)}` }))),
      h("div", { class: "pr-legend" }, pos.map((g, i) => h("span", {}, h("i", { style: `background-color:${blue(i, pos.length)}` }), g.name, " ", h("b", {}, share(g.sum))))));
    const lines = prSection("pr-lines", "Cost lines (Rs per metre)", strip,
      prTable("pr-lines-t", [["Group", 20.5], ["#", 3.5], ["Line", 19.5], ["Calculation", 27], ["Rs/m", 10, "n"], ["Running total", 11.5, "n"], ["Share", 8, "n"]], bodies));

    // 6. the rates used and where each came from (no basis or date, GP's decision of 9 Dec 2026); a warp rate and its weft
    //    rate print as one row when they have the same choice, value, unit and table; a placeholder rate marked in red
    const isPh = u => u.placeholder !== undefined ? !!u.placeholder : /^Placeholder/i.test(String(u.Basis || ""));
    const used = (res.rates_used || []).map(u => ({ ...u, ph: isPh(u) }));
    const rateRows = [];
    for (const u of used) {
      const it = String(u.Item ?? "");
      if (/^Weft /.test(it) && used.some(w => w.merged === u)) continue;
      const weft = /^Warp /.test(it) ? used.find(w => w.Item === "Weft " + it.slice(5)) : null;
      const same = weft && ["Choice", "Value", "Unit", "table", "ph"].every(k => String(weft[k] ?? "") === String(u[k] ?? ""));
      if (same) u.merged = weft;
      rateRows.push(same ? { ...u, Item: "Warp and weft " + it.slice(5) } : u);
    }
    const rates = prSection("pr-rates", "Rates used and where each came from",
      prTable("pr-rates-t", [["Rate", 26], ["Choice", 23], ["Value", 23], ["Unit", 13], ["Rate table", 15]],
        h("tbody", {}, rateRows.map(u => h("tr", { class: u.ph ? "pr-is-ph" : null }, h("td", {}, u.Item, u.ph ? h("span", { class: "pr-ph" }, "Placeholder") : null), td(String(u.Choice ?? "")),
          td(num(u.Value), "v"), td(String(u.Unit ?? ""), "nw c"), td(tableWords(u.table), "nw c"))))));

    // 7. what was paid for similar cloth, as the screen shows it, only with "with paid for similar" ticked (left out while
    //    it is still being read, or not there)
    let paid = null;
    if (printPaid && similar && !similar.hidden && similar.isConnected) {
      paid = similar.cloneNode(true); paid.classList.add("pr-sec", "pr-similar");
      const t = paid.querySelector("table");
      if (t) { t.classList.add("pr-table"); t.prepend(h("colgroup", {}, [22, 12, 14, 18, 18, 16].map(w => h("col", { style: `width:${w}%` })))); }
    }

    // 8. where the price comes from: one bar a cost group, in the order the price is built, only with "with chart" ticked
    let chart = null;
    if (printChart) {
      const bars = res.buckets.map((b, i) => ({ b, i, amount: b.lines.filter(shown).reduce((a, l) => a + l.amount, 0) })).filter(g => Math.abs(g.amount) >= 0.005);
      const top = Math.max(tot, ...bars.map(g => Math.abs(g.amount)), 0.01);
      const bar = (name, amount, style) => [h("span", { class: "pr-bar-name" }, name), h("span", { class: "pr-track" }, h("span", { class: "pr-bar", style: `width:${Math.max(0.5, Math.abs(amount) / top * 100)}%;${style}` })),
        h("span", { class: "n" }, share(amount)), h("span", { class: "n" }, `${rs(amount)} / m`)];
      chart = prSection("pr-chart", "Where the price comes from", h("div", { class: "pr-bars" },
        bars.map(g => bar(g.b.name, g.amount, `background-color:var(${GROUP_COLOR[g.i % 8]})`)), bar("Should-cost", tot, "background-color:var(--total)")));
    }

    return h("div", { class: "print-report" }, head, inputs, constants, yarn, lines, rates, paid, chart);
  }

  // the page the cost prints on, with its footer: set only while the cost prints, so no other page's print changes
  // the footer's type, grey and small, under a thin rule (as the reference)
  const FOOT = "font: 8pt Poppins, 'Segoe UI', system-ui, sans-serif; color: #6b7075; vertical-align: top; padding-top: 2.5mm; border-top: 0.5pt solid #d5d8dc;";
  function pageStyle() {
    const res = printed.res, now = new Date(), code = printed.sel["Fabric code"];
    const foot = [blank(code) ? "Fabric" : code, `Should-cost ${rs(res.total_per_m)}/m`, `printed ${RP.kit.when(now)}`].join(" · ");
    return h("style", { "data-print": "cost" }, `@page { size: A4 portrait; margin: 12mm;
      @bottom-left { content: ${cssString(foot)}; ${FOOT} }
      @bottom-right { content: "Page " counter(page) " of " counter(pages); text-align: right; ${FOOT} } }`);
  }
  const costOpen = () => { const pop = document.querySelector(".scrim[data-popup]"); return !!pop && pop.dataset.tab === "cost" && !!printed && printed.hero.isConnected; };
  // lay the report out in place of the cost on screen; returns what puts the screen back
  function startPrint() {
    const out = $(".cost-out"), page = out.closest(".pg"), report = printReport(), st = pageStyle();
    out.append(report); document.head.append(st);
    page.classList.add("paper"); document.body.classList.add("printing");
    return () => { page.classList.remove("paper"); document.body.classList.remove("printing"); report.remove(); st.remove(); };
  }
  // printed from the browser's own menu: the same report
  addEventListener("beforeprint", () => { if (document.body.classList.contains("printing") || !costOpen()) return; const done = startPrint(); addEventListener("afterprint", done, { once: true }); });
  /* Print the cost on paper or to PDF. Only the page printed turns light (.paper, web/pages/common.css), not the shell
     around it. */
  function printSheet() {
    if (!costOpen()) return;
    const back = startPrint();
    const done = () => { back(); removeEventListener("afterprint", done); };
    addEventListener("afterprint", done);
    setTimeout(() => print(), 60);
  }

  // the steps a chart draws: groups, or every sub-cost, each with its group's colour
  function chartItems(res, positiveOnly) {
    const items = [];
    res.buckets.forEach((b, i) => {
      const color = GROUP_COLOR[i % 8];
      if (state.wfMode === "groups") items.push({ name: b.name, group: b.name, amount: b.amount, color, basis: `${b.lines.length} sub-costs` });
      else for (const l of b.lines) items.push({ name: l.name, group: b.name, amount: l.amount, color, basis: l.basis });
    });
    return items.filter(it => positiveOnly ? it.amount > 0.005 : (state.showZero || Math.abs(it.amount) >= 0.005));
  }
  const bySize = (list, get) => state.bySize ? [...list].sort((p, q) => Math.abs(get(q)) - Math.abs(get(p))) : list;
  // a line's name, group and basis are escaped: a note typed for an added cost is part of its name (GP, 19 Dec 2026)
  const itemTip = (it, total) => () => (it = Object.assign({}, it, { basis: it.basis && RP.kit.plainBasis(it.basis) }), 0) || `<b>${esc(it.name)}</b>${it.group !== it.name ? esc(it.group) + "<br>" : ""}${rs(it.amount)} per metre · ${pct(total ? it.amount / total : 0)} of the price${it.basis && it.group !== it.name ? "<br>" + esc(it.basis) : ""}`;

  /* Bars: one bar per group from zero, with its name, share and rupees beside it. A group opens
     into its sub-costs on a click; 'All sub-costs' opens every group. */
  function barsChart(res) {
    const total = res.total_per_m;
    // with a quote on the chart, every bar shares the scale of the quote and the should-cost
    const top = res.quote !== null ? Math.max(total, res.quote) : Math.max(...res.buckets.map(b => Math.abs(b.amount)), 0.01);
    const box = h("div", { class: "bars", role: "list" });
    const row = (name, amount, color, cls, tipFn, button) => {
      const bar = h("div", { class: "bar" + (amount < 0 ? " neg" : ""), style: `width:${Math.max(0.6, Math.abs(amount) / top * 62)}%;background-color:var(${color})` });
      const text = h("span", { class: "bar-text" }, button || h("span", { class: "bar-name" }, name), h("span", { class: "bar-pct num" }, pct(total ? amount / total : 0, 0)), h("span", { class: "bar-amt num" }, `${rs(amount)} / m`));
      const el = h("div", { class: "bar-row " + cls, role: "listitem", tabindex: button ? null : "0" }, bar, text);
      withTip(el, tipFn); box.append(el);
    };
    bySize(res.buckets.map((b, i) => ({ b, i })), g => g.b.amount).forEach(({ b, i }) => {      // colour stays with the group, whatever the order
      const color = GROUP_COLOR[i % 8], open = state.wfMode === "all" || state.wfOpen.has(b.name);
      const btn = h("button", { type: "button", class: "bar-name", "aria-expanded": String(open), onclick: () => { open ? state.wfOpen.delete(b.name) : state.wfOpen.add(b.name); box.replaceWith(barsChart(res)); } }, h("span", { class: "caret", html: svg('<path d="m9 6 6 6-6 6"/>', 10) }), b.name);
      if (!state.showZero && Math.abs(b.amount) < 0.005 && b.lines.every(l => Math.abs(l.amount) < 0.005)) return;      // a cost that does not apply (yarn dyeing on a piece-dyed cloth)
      row(b.name, b.amount, color, "grp", () => `<b>${esc(b.name)}</b>${rs(b.amount)} per metre · ${pct(b.pct)} of the price`, btn);
      if (open) for (const l of bySize(b.lines.filter(l => state.showZero || Math.abs(l.amount) >= 0.005), l => l.amount))
        row(l.name, l.amount, color, "sub-row", itemTip({ name: l.name, group: b.name, amount: l.amount, basis: l.basis }, total));
    });
    if (res.quote !== null) {
      box.append(h("div", { class: "wf-sep", role: "presentation" }));
      const top2 = top;
      for (const [name, v, cls] of [["Should-cost", total, "totalbar"], ["Supplier's quote", res.quote, "quotebar"]])
        box.append(h("div", { class: "bar-row grp" }, h("div", { class: "bar " + cls, style: `width:${v / top2 * 62}%` }), h("span", { class: "bar-text" }, h("span", { class: "bar-name" }, name), h("span", { class: "bar-amt num" }, `${rs(v)} / m`))));
    }
    return box;
  }

  function pieChart(res) {
    let items = chartItems(res, true);
    if (state.bySize) {            // largest group first, and inside a group its largest sub-cost first, so one colour stays in one piece
      const groupSize = {}; for (const it of items) groupSize[it.group] = (groupSize[it.group] || 0) + it.amount;
      items = [...items].sort((p, q) => groupSize[q.group] - groupSize[p.group] || q.amount - p.amount);
    }
    const sum = items.reduce((a, it) => a + it.amount, 0) || 1, total = res.total_per_m;
    const R = 100, r = 58, C = 110;
    let a0 = -Math.PI / 2;
    const g = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    g.setAttribute("viewBox", "0 0 220 220"); g.setAttribute("role", "img"); g.setAttribute("aria-label", "Share of the price by " + (state.wfMode === "groups" ? "cost group" : "sub-cost"));
    for (const it of items) {
      const a1 = a0 + it.amount / sum * Math.PI * 2, big = a1 - a0 > Math.PI ? 1 : 0, pt = (a, rad) => `${(C + rad * Math.cos(a)).toFixed(2)} ${(C + rad * Math.sin(a)).toFixed(2)}`;
      const p = document.createElementNS(g.namespaceURI, "path");
      p.setAttribute("d", items.length === 1 ? `M${C} ${C - R}A${R} ${R} 0 1 1 ${C - 0.01} ${C - R}L${C - 0.01} ${C - r}A${r} ${r} 0 1 0 ${C} ${C - r}Z` : `M${pt(a0, R)}A${R} ${R} 0 ${big} 1 ${pt(a1, R)}L${pt(a1, r)}A${r} ${r} 0 ${big} 0 ${pt(a0, r)}Z`);
      p.setAttribute("class", "slice"); p.style.fill = `var(${it.color})`; p.setAttribute("tabindex", "0");
      withTip(p, itemTip(it, total)); g.append(p); a0 = a1;
    }
    const mid = document.createElementNS(g.namespaceURI, "g");
    mid.innerHTML = `<text x="${C}" y="${C - 4}" text-anchor="middle" class="pie-big">${fmt(total)}</text><text x="${C}" y="${C + 16}" text-anchor="middle" class="pie-small">Rs per metre</text>`;
    g.append(mid);
    const list = h("div", { class: "pie-list" }, items.map(it => h("div", { class: "pie-item" }, h("span", { class: "dot", style: `background:var(${it.color})` }), h("span", { class: "pie-name" }, it.name), h("span", { class: "num" }, pct(it.amount / total, 0)), h("span", { class: "num pie-amt" }, fmt(it.amount)))));
    return h("div", { class: "pie" }, h("div", { class: "pie-svg" }, g), list);
  }

  function splitRects(items, x, y, w, hgt) {      // halve the list by value, cut the longer side, repeat
    if (!items.length) return [];
    if (items.length === 1) return [Object.assign({}, items[0], { x, y, w, h: hgt })];
    const total = items.reduce((a, it) => a + it.v, 0);
    let acc = 0, i = 0;
    while (i < items.length - 1 && (i === 0 || acc + items[i].v <= total / 2)) { acc += items[i].v; i++; }
    const f = acc / total, a = items.slice(0, i), b = items.slice(i);
    return w >= hgt ? [...splitRects(a, x, y, w * f, hgt), ...splitRects(b, x + w * f, y, w * (1 - f), hgt)] : [...splitRects(a, x, y, w, hgt * f), ...splitRects(b, x, y + hgt * f, w, hgt * (1 - f))];
  }
  function treemapChart(res) {
    const total = res.total_per_m, W = 100, H = 46;      // drawn in a 100 x 46 box, as percentages
    const groups = res.buckets.map((b, i) => ({ b, color: GROUP_COLOR[i % 8], v: b.lines.reduce((a, l) => a + Math.max(l.amount, 0), 0) })).filter(g => g.v > 0.005).sort((p, q) => q.v - p.v);
    const box = h("div", { class: "treemap", role: "list", style: `aspect-ratio:${W}/${H}` });
    const place = (el, r, bw, bh) => { el.style.cssText += `left:${r.x / bw * 100}%;top:${r.y / bh * 100}%;width:${r.w / bw * 100}%;height:${r.h / bh * 100}%;`; return el; };
    for (const g of splitRects(groups, 0, 0, W, H)) {
      const cell = place(h("div", { class: "tm-group", role: "listitem", tabindex: "0", style: `background-color:var(${g.color});` }), g, W, H);
      const fits = (r, bw, bh) => r.w / bw * (g.w / W) > 0.085 && r.h / bh * (g.h / H) > 0.11;      // room for a label, as a share of the whole chart
      const label = h("div", { class: "tm-label" }, h("b", {}, g.b.name), h("span", { class: "num" }, `${fmt(g.b.amount)} · ${pct(g.b.pct, 0)}`));
      if (state.wfMode === "groups") { cell.append(label); withTip(cell, () => `<b>${esc(g.b.name)}</b>${rs(g.b.amount)} per metre · ${pct(g.b.pct)} of the price`); }
      else {
        const inner = h("div", { class: "tm-inner" });
        const kids = g.b.lines.filter(l => l.amount > 0.005).map(l => ({ l, v: l.amount })).sort((p, q) => q.v - p.v);
        for (const k of splitRects(kids, 0, 0, g.w, g.h)) {
          const kid = place(h("div", { class: "tm-kid", tabindex: "0", "aria-label": `${k.l.name}, ${fmt(k.l.amount)} rupees per metre` }, fits(k, g.w, g.h) ? h("div", { class: "tm-label" }, h("b", {}, k.l.name), h("span", { class: "num" }, fmt(k.l.amount))) : null), k, g.w, g.h);
          withTip(kid, itemTip({ name: k.l.name, group: g.b.name, amount: k.l.amount, basis: k.l.basis }, total)); inner.append(kid);
        }
        cell.removeAttribute("tabindex"); cell.append(inner);
      }
      box.append(cell);
    }
    return box;
  }

  function buildLine(res) {
    const items = chartItems(res, false), total = res.total_per_m;
    const narrow = boxWidth() < 700, W = narrow ? 430 : 760, H = narrow ? 380 : 360, m = { l: 46, r: 16, t: 20, b: state.wfMode === "all" ? 130 : 100 };
    let run = 0; const pts = items.map(it => { run += it.amount; return { it, y: run }; });
    const top = Math.max(...pts.map(p => p.y), total, 1), n = pts.length;
    const X = i => m.l + (n === 1 ? 0.5 : i / (n - 1)) * (W - m.l - m.r), Y = v => m.t + (1 - v / top) * (H - m.t - m.b);
    let g = "";
    for (let k = 0; k <= 4; k++) { const v = top * k / 4; g += `<line class="grid-line" x1="${m.l}" x2="${W - m.r}" y1="${Y(v)}" y2="${Y(v)}"/><text class="axis-text" x="${m.l - 8}" y="${Y(v) + 4}" text-anchor="end">${fmt(v, 0)}</text>`; }
    const path = pts.map((p, i) => `${i ? "L" : "M"}${X(i).toFixed(1)} ${Y(p.y).toFixed(1)}`).join("");
    const el = h("div", { class: "chart", html: `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Running total of the price after each step, ending at ${fmt(total)} rupees per metre">${g}<path class="line" style="stroke:var(--total)" d="${path}"/></svg>` });
    const s = el.firstChild, ns = s.namespaceURI;
    pts.forEach((p, i) => {
      const c = document.createElementNS(ns, "circle"); c.setAttribute("cx", X(i)); c.setAttribute("cy", Y(p.y)); c.setAttribute("r", 6); c.setAttribute("class", "pt"); c.style.fill = `var(${p.it.color})`; c.setAttribute("tabindex", "0");
      withTip(c, () => `<b>${esc(p.it.name)}</b>+${fmt(p.it.amount)} → running total ${rs(p.y)}`); s.append(c);
      const t = document.createElementNS(ns, "text"); t.setAttribute("class", "axis-text"); t.setAttribute("text-anchor", "end"); t.setAttribute("transform", `translate(${X(i) + 4} ${H - m.b + 16}) rotate(-50)`); const cut = narrow ? 15 : 22; t.textContent = p.it.name.length > cut ? p.it.name.slice(0, cut - 1) + "…" : p.it.name; if (!(narrow && n > 12 && i % 2)) s.append(t);
    });
    const end = document.createElementNS(ns, "text"); end.setAttribute("class", "pie-small"); end.setAttribute("x", X(n - 1)); end.setAttribute("y", Y(pts[n - 1].y) - 12); end.setAttribute("text-anchor", "end"); end.textContent = `Rs ${fmt(total)} / m`; s.append(end);
    return el;
  }

  /* Waterfall: each step starts where the one before ended. In 'groups' a group is one bar that
     opens into its sub-costs; in 'all' every group is open. A discount steps back to the left. */
  function waterfall(res) {
    const total = res.total_per_m;
    let run = 0, peak = 0;
    for (const b of res.buckets) for (const l of b.lines) { run += l.amount; peak = Math.max(peak, run); }
    if (res.quote !== null) peak = Math.max(peak, res.quote);
    const scale = v => (v / (peak || 1)) * 100;
    const box = h("div", { class: "wf", role: "list" });
    const bar = (from, amount, cls, color) => {
      const lo = Math.min(from, from + amount), w = Math.abs(amount);
      return h("div", { class: "wf-bar " + cls + (amount < 0 ? " neg" : ""), style: `left:${scale(lo)}%;width:${scale(w)}%;${color ? `background-color:var(${color})` : ""}` });
    };
    const row = (o) => {
      const el = h("div", { class: "wf-row " + (o.cls || ""), role: "listitem", tabindex: o.button ? null : "0" },
        h("div", { class: "wf-label " + (o.labelCls || ""), title: o.name || null }, o.button || [o.color ? h("span", { class: "dot", style: `background:var(${o.color})` }) : null, h("span", { class: "txt" }, o.name)]),
        h("div", { class: "wf-track" }, o.bar),
        h("div", { class: "wf-val " + (o.labelCls || "") }, o.value));
      if (o.tip) withTip(el, o.tip);
      box.append(el);
    };
    run = 0;
    res.buckets.forEach((b, i) => {
      const color = GROUP_COLOR[i % 8], start = run, open = state.wfMode === "all" || state.wfOpen.has(b.name);
      const lines = b.lines.filter(l => state.showZero || Math.abs(l.amount) >= 0.005);
      const tipG = () => `<b>${esc(b.name)}</b>${rs(b.amount)} per metre · ${pct(b.pct)} of the price<br>Running total ${rs(start + b.amount)}`;
      const toggle = state.wfMode === "groups" ? h("button", { type: "button", "aria-expanded": String(open), onclick: () => { open ? state.wfOpen.delete(b.name) : state.wfOpen.add(b.name); box.replaceWith(waterfall(res)); } },
        h("span", { class: "caret", html: svg('<path d="m9 6 6 6-6 6"/>', 10) }), h("span", { class: "dot", style: `background:var(${color})` }), h("span", { class: "txt" }, b.name)) : null;
      if (!open || (state.wfMode === "all" && !lines.length)) {       // closed, or nothing in it to show
        if (!toggle) { row({ name: b.name, color, labelCls: "total", bar: bar(start, b.amount, "", color), value: fmt(b.amount), tip: tipG }); run += b.amount; return; }
        row({ button: toggle, bar: bar(start, b.amount, "", color), value: fmt(b.amount), tip: tipG });
        run += b.amount;
        return;
      }
      row({ cls: "head", button: toggle, name: b.name, color, labelCls: "total", bar: bar(start, b.amount, "sumbar"), value: [fmt(b.amount), h("small", {}, pct(b.pct))], tip: tipG });
      for (const l of lines) {
        const from = run;
        row({ name: l.name, labelCls: "step", bar: bar(from, l.amount, "", color), value: fmt(l.amount),
          tip: () => `<b>${esc(l.name)}</b>${rs(l.amount)} per metre · ${pct(total ? l.amount / total : 0)} of the price<br>${esc(RP.kit.plainBasis(l.basis || ""))}` });
        run += l.amount;
      }
      run = start + b.amount;
    });
    box.append(h("div", { class: "wf-sep", role: "presentation" }));
    row({ cls: "sum", name: "Should-cost", labelCls: "total", bar: bar(0, total, "totalbar"), value: fmt(total), tip: () => `<b>Should-cost</b>${rs(total)} per metre, ex-mill` });
    if (res.quote !== null) {
      const above = res.gap >= 0;
      row({ cls: "sum", name: "Supplier's quote", labelCls: "total", bar: [bar(0, res.quote, "quotebar"), h("div", { class: "wf-gap " + (above ? "over" : "under"), style: `left:${scale(Math.min(total, res.quote))}%;width:${scale(Math.abs(res.gap))}%` })],
        value: [fmt(res.quote), h("small", {}, `${above ? "+" : "−"}${pct(Math.abs(res.gap_pct))}`)],
        tip: () => `<b>Supplier's quote</b>${rs(res.quote)} per metre<br>${rs(Math.abs(res.gap))} (${pct(Math.abs(res.gap_pct))}) ${above ? "above" : "below"} should-cost` });
    }
    box.append(h("div", { class: "wf-axis", "aria-hidden": "true" }, h("span", {}, "Rs 0"), h("span", { class: "mid" }, `Rs ${fmt(peak / 2, 0)}`), h("span", {}, `Rs ${fmt(peak, 0)}/m`)));
    return box;
  }

  /* A fabric opened in Create cost from elsewhere (Right cost, a list row): its choices and the list row it came from.
     With no choices, a new fabric. */
  function open(choices, listId) {
    state.sel = choices ? selFromRow(choices) : blankSel(); state.listId = listId || null; state.rowNotes = null; state.sim = null; state.reopened = null; state.ncFolded = null;
    state.ncTab = "cost"; state.res = null; state.applies = null;
  }

  RP.cost = { open, STEPS, STANCE, stanceFor, ready, payload, selFromRow, blankSel };
})();
