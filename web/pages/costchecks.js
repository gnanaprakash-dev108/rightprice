/* Rates and settings > Calculation settings > Create cost checks (UI package D, GP's decisions of 30 Nov 2026), for an admin or a
   rates editor (do:edit_rates). Two parts, every decision kept with who and when, and undoable (rules/choices.py):
   - Weave merge suggestions, "like contact merge suggestions": near-duplicate names of the rate master's weave list, each
     pair with whether the two cost the same on every route. Keep separate, or Merge (choosing the name that stays): a
     merge only changes what Create cost's drop-down offers; the rate master's weave list is never changed.
   - Create cost's limits: the range each typed figure may take, the defaults until changed.
   IA v3 (part E5): the Create cost checks chip of Calculation settings draws this page (#settings/checks; #cost-checks
   opens it there); its explanation behind the ⓘ (CLAUDE.md rule 5). */
(function () {
  "use strict";
  const { h, fmt, day, getJSON, postJSON, toast, can } = RP.kit;
  const who = by => by || "(not signed in)";          // off Azure nobody is signed in: said so, as package B does
  const when = iso => iso ? RP.kit.when(iso) : "";
  // a decision of the record in words: a weave pair's, a limit's, or its undo
  const said = r => r.value === null ? (r.area === "weave" ? "undone: not decided" : "undone: back to the default")
    : r.area === "weave" ? (r.value.decision === "merge" ? `merged, keeping ${r.value.keep}` : "kept separate") : `${num(r.value[0])} to ${num(r.value[1])}`;
  const num = v => v === null || v === undefined ? "" : fmt(v, Number.isInteger(v) ? 0 : 2);
  // the new look (13 Dec 2026): Web Awesome's buttons and drop-down (a phone: 44 px to tap); the limits' figure boxes stay
  // plain, as every sheet's (dec11 C11)
  const tap = () => typeof phone === "function" && phone();
  function waBtn(label, o = {}) {
    const b = h("wa-button", { size: tap() ? "medium" : o.size || "small", variant: o.variant || "neutral", appearance: o.variant === "brand" ? "accent" : "outlined",
      style: tap() ? "--wa-form-control-height:44px" : null }, label);
    if (o.onclick) b.addEventListener("click", o.onclick);
    return b;
  }

  RP.page("cost-checks", { title: "Create cost checks", section: "Rates and settings", tab: false, parent: "settings" }, async (arg, ctx) => {
    if (!can("do:edit_rates")) return [h("p", { class: "notice" }, "Create cost checks are for an admin.")];
    const d = await getJSON("/api/cost-checks");
    const send = async (path, body, said) => {
      try { await (await postJSON(path, body)).json(); toast(said); ctx.reload(); }
      catch (e) { toast(e.message, false); }
    };
    const undo = (name, said) => send("/api/cost-checks/undo", { name }, said);

    // ---------------------------------------------------------------- weave merge suggestions
    // one table row a pair (GP, 17 Dec 2026, the space audit: each pair took 142 px as a block): the two names, whether they cost
    // the same (where not, each route that differs, in a short line), and Keep separate / the name kept / Merge in the row
    const pairRow = p => {
      const dec = p.decision, keepSel = h("wa-select", { class: "cc-keep", size: tap() ? "medium" : "small", label: `Name that stays: ${p.a} or ${p.b}`, value: p.a }, [p.a, p.b].map(n => h("wa-option", { value: n }, n)));
      keepSel.value = p.a;
      const differs = p.routes.filter(r => r.diff !== 0);
      const sign = v => (v > 0 ? "+" : v < 0 ? "−" : "") + fmt(Math.abs(v));
      const how = p.same ? h("span", { class: "tag flat" }, "Cost the same")
        : [h("span", { class: "tag warn" }, "Cost differently"), RPRates.info("What a merge changes", "A merge costs a fabric with the merged name at the kept name's rate: its cost moves by the difference."),
          h("div", { class: "cc-routes" }, differs.map(r => h("div", {}, `${r.route}: ${r.a === null ? "not costed" : fmt(r.a)} · ${r.b === null ? "not costed" : fmt(r.b)}` + (r.diff === null ? "" : ` (${sign(r.diff)})`))))];
      const act = dec ? [h("b", {}, dec.decision === "merge" ? `Merged: Create cost offers ${dec.keep} only` : "Kept separate"), ` · ${who(dec.by)}, ${when(dec.at)} `,
          waBtn("Undo", { onclick: () => undo(dec.name, "Decision undone: not decided again") })]
        : h("div", { class: "row-actions" },
          waBtn("Keep separate", { onclick: () => send("/api/cost-checks/weave", { a: p.a, b: p.b, decision: "separate" }, `${p.a} and ${p.b} kept separate`) }),
          h("span", { class: "sub", style: "margin:0" }, "or merge, keeping"), keepSel,
          waBtn("Merge", { variant: "brand", onclick: () => send("/api/cost-checks/weave", { a: p.a, b: p.b, decision: "merge", keep: keepSel.value || p.a }, `Merged: Create cost offers ${keepSel.value || p.a}`) }));
      return h("tr", { class: "cc-pair", "data-pair": p.key }, h("td", { class: "cc-pairname", "data-label": "Weave names" }, `${p.a}  ·  ${p.b}`),
        h("td", { "data-label": "Rs/m on each route" }, how), h("td", { class: "cc-act" }, act));
    };
    const pairTable = list => h("div", { class: "table-wrap" }, h("table", { class: "cc-pairs" }, h("thead", {}, h("tr", {}, ["Weave names", "Rs/m on each route", ""].map(t => h("th", {}, t)))), h("tbody", {}, list.map(pairRow))));
    const open = d.pairs.filter(p => !p.decision), done = d.pairs.filter(p => p.decision);

    // ---------------------------------------------------------------- Create cost's limits
    const limitRow = l => {
      const lo = h("input", { type: "number", step: "any", value: l.lo, "aria-label": l.label + ", lowest", class: "cc-num" });
      const hi = h("input", { type: "number", step: "any", value: l.hi, "aria-label": l.label + ", highest", class: "cc-num" });
      return h("tr", { "data-field": l.field }, h("td", {}, h("b", {}, l.label), l.unit ? h("div", { class: "sub", style: "margin:0;font-size:12px" }, l.unit) : null),
        h("td", { "data-label": "Lowest" }, lo), h("td", { "data-label": "Highest" }, hi),
        h("td", { class: "sub", style: "font-size:12px", "data-label": "To begin with" }, `${num(l.default[0])} to ${num(l.default[1])}, ${l.why}`),
        h("td", { class: "sub", style: "font-size:12px", "data-label": "Changed" }, l.changed ? [`${who(l.changed.by)}, ${when(l.changed.at)} `, waBtn("Undo", { onclick: () => undo(l.changed.name, `${l.label}: back to the default`) })] : "not changed"),
        h("td", {}, waBtn("Save", { variant: "brand", onclick: () => send("/api/cost-checks/limits", { field: l.field, lo: lo.value, hi: hi.value }, `${l.label}: ${lo.value} to ${hi.value}`) })));
    };
    const log = d.log.length ? h("details", { class: "cc-fold" }, h("summary", {}, `Record of decisions (${d.log.length})`),
      h("table", { class: "cc-diff" }, h("thead", {}, h("tr", {}, ["What", "Decision", "By", "When"].map(t => h("th", {}, t)))),
        h("tbody", {}, d.log.map(r => h("tr", {}, h("td", {}, r.area === "weave" ? r.key.replace("|", " · ") : r.key),
          h("td", {}, said(r)), h("td", {}, who(r.decided_by)), h("td", {}, when(r.decided_at))))))) : null;

    // GP, 17 Dec 2026 (no line of text above the content): the lead and the words behind the ⓘ beside the title
    const words = ["Nothing here changes a rate.",
        "The rate master's weave list has names that look like the same weave written two ways. Each pair is suggested here with whether the two cost the same; until it is decided Create cost offers both. A merge only changes what Create cost's drop-down offers: the merged name is no longer offered, and a costing that had it is costed as the name kept. The rate master itself is never changed. " +
        "Weaves that are not woven (" + (d.hidden.join(", ") || "none") + ") are not offered in Create cost; the rate master keeps them."];
    const lead = "Which weave names Create cost offers, and the range each typed figure may take.";
    return [h("h2", { class: "cc-h cc-first" }, `Weave merge suggestions: ${open.length} to decide`, " ", RP.kit.infoBtn([lead, ...words], "About this page")),
      open.length ? pairTable(open) : h("p", { class: "sub" }, "Every suggested pair is decided."),
      done.length ? h("details", { class: "cc-fold", open: true }, h("summary", {}, `Decided (${done.length})`), pairTable(done)) : null,
      h("h2", { class: "cc-h rs-th" }, "Create cost's limits", RPRates.info("Create cost's limits", "A figure typed outside its range is said in words under its box and the cost waits until it is put right. Reed space is also never narrower than the finished width and at most 35% wider, as the costing checks it.")),
      h("div", { class: "table-wrap" }, h("table", { class: "cc-limits" }, h("thead", {}, h("tr", {}, ["Figure", "Lowest", "Highest", "To begin with", "Changed", ""].map(t => h("th", {}, t)))), h("tbody", {}, d.limits.map(limitRow)))),
      log];
  });
})();
