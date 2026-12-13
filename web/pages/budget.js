/* Market prices > Yarn prices > Yarn forecast > Fabric cost ahead (stage 6, GP's decision of 29 Nov 2026): fabric costs worked out from the yarn forecast, for budgeting.
   IA v3 part D3: drawn under Yarn forecast's chips (#forecast/ahead: web/pages/forecast.js calls this page's render;
   #budget opens it there).
   Every figure comes from the server (rules/forecast.py); nothing is worked out here but the drawing. Moved as it was from
   web/pages/forecast.js (one block per page, GP, 7 Dec 2026); its helpers shared with Yarn forecast are in
   web/pages/forecast-shared.js. */
(function () {
  "use strict";
  const { h, fill, fmt, rs, getJSON, postJSON, dataGrid, can } = RP.kit;
  const { exp, sgn, err, note, stat, wv, btn, pick } = RP_FC;
  // ------------------------------------------------------------------ Budget
  RP.page("budget", { title: "Budget", section: "Prices" }, async (arg, ctx) => {
    const c = await getJSON("/api/budget/choices");
    // the new look (13 Dec 2026): Web Awesome's controls, the same choices and the same defaults (the 6th month ahead, the 12th back)
    const month = pick({ id: "bg-month", label: "Month ahead" }, c.months.map(m => [m.month, m.label]), (c.months[5] || c.months[c.months.length - 1] || {}).month);
    const prev = pick({ id: "bg-prev", label: "Previous month" }, c.previous.map(m => [m.month, m.label]), (c.previous[11] || c.previous[c.previous.length - 1] || {}).month);
    const codes = h("wa-textarea", { id: "bg-codes", label: "Fabric codes (Right cost rows)", rows: "3", resize: "auto", placeholder: "Fabric codes of Right cost, separated by commas or lines" });
    const group = pick({ id: "bg-group", label: "or a Fab group", placeholder: "None", "with-clear": true }, c.groups.map(g => [g.code, `${g.code} ${g.name ? "· " + g.name.slice(0, 60) : ""} (${g.fabrics})`]));
    const list = pick({ id: "bg-list", label: "or rows of the fabric list", multiple: true, placeholder: "None", "with-clear": true, "max-options-visible": "3" }, c.list_rows.map(r => [String(r.id), `${r.code} · ${r.supplier || ""}`]));
    const listIds = () => { const v = wv(list); return (Array.isArray(v) ? v : v ? [v] : []).filter(Boolean); };
    const out = h("div", { "aria-live": "polite" });
    if (arg) codes.value = decodeURIComponent(arg);
    // the months shown are always the ones chosen: a change of either worked out again once a result is shown
    for (const sel of [month, prev]) sel.addEventListener("change", () => { if (out.childElementCount) run(); });
    const run = async () => {
      // nothing chosen: said here, not sent to the server to be refused
      if (!String(codes.value || "").trim() && !wv(group) && !listIds().length) return fill(out, h("div", { class: "notice warn", role: "alert" }, "Choose the fabrics first: type fabric codes, pick a Fab group, or tick rows of the fabric list."));
      fill(out, h("p", { class: "empty" }, "Working it out…"));
      try {
        const r = await (await postJSON("/api/budget", { month: wv(month), previous: wv(prev), codes: String(codes.value || "").split(/[\s,;]+/).filter(Boolean), group: wv(group) || "", list_ids: listIds() })).json();
        const t = r.total;
        const pctTag = v => v === null || v === undefined ? "—" : h("span", { class: "tag " + (v > 0.05 ? "down" : v < -0.05 ? "up" : "flat") }, sgn(v) + "%");
        const none = !!r.no_forecast, allFlat = !none && r.rows.length && t.flat === r.rows.length;
        fill(out, none ? h("div", { class: "card yf-empty", role: "status" }, h("h2", {}, r.no_forecast.replace(": ", " — ")),
            h("p", { style: "margin:6px 0 0" }, `So there is no predicted cost for ${r.month_label}: only the previous month and today's are worked out. ` + (can("do:yarn_data") ? "Work out the forecast on Market prices > Yarn prices > Yarn forecast." : "An admin works it out on Market prices > Yarn prices > Yarn forecast."))) : null,
          h("div", { class: "grid g4" }, stat(`Previous (${r.previous_label})`, t.previous === null ? "—" : rs(t.previous), t.previous_is_today ? "the same as today's: no dated yarn rate of that month" : "per metre, " + r.weighted),
          stat("Current (today's rates)", t.current === null ? "—" : rs(t.current), t.previous_is_today ? "today's rates; the previous month could not be told apart" : t.from_previous_pct === null || t.from_previous_pct === undefined ? "" : `${sgn(t.from_previous_pct)}% from ${r.previous_label}`),
          stat(`Predicted (${r.month_label})`, none || t.predicted === null ? "—" : rs(t.predicted), none ? "No forecast yet" : allFlat ? r.flat_label : t.change_pct === undefined ? "" : `${sgn(t.change_pct)}% from today, all of it yarn` + (t.flat ? `; ${t.flat} of ${r.rows.length} flat` : "")),
          stat("With the mill cost sheets", t.with_sheets ? rs(t.with_sheets) : "—", t.with_sheets ? `${sgn(t.with_sheets_pct)}% from today` : !(r.sheets && r.sheets.length) ? "no mill cost sheet changes a mill cost input" : none ? "no forecast yet: this figure is the month ahead's, with the mill cost sheets' inputs" : "no mill input changed")),
          r.previous_note ? h("div", { class: "notice warn", role: "note" }, h("b", {}, `${r.previous_label}: `), r.previous_note + ". Add dated yarn rates (Market prices > Yarn prices) or keep a price series reaching back to it to tell the two apart.") : null,
          !none && t.flat ? h("div", { class: "notice warn", role: "note" }, h("b", {}, `${r.flat_label}: `), allFlat ? `no model beat "price stays as today" for the yarns of these fabrics, so the predicted cost is today's cost. It is not a prediction that prices will hold.` : `${t.flat} of these ${r.rows.length} fabrics rest only on yarns for which no model beat "price stays as today"; their predicted cost is today's (marked flat in the table).`) : null,
          h("div", { class: "card" }, h("h2", {}, `${r.rows.length} fabrics`),
            none ? dataGrid({ columns: ["Code", "Source", "Supplier", "Warp", "Weft", "Metres", `Previous (${r.previous_label})`, "Current", "Change from previous %"],
              rows: r.rows.map(x => [x.code, x.source, x.supplier, x.warp, x.weft, x.metres, x.previous, x.current, x.previous_is_today ? "the same: no dated rate" : x.from_previous_pct]) }, { id: none ? "budget-untrained" : "budget", label: "Budget", unit: ["fabric", "fabrics"], export: exp("Budget"), filter: r.rows.length > 12, onRow: row => { const x = r.rows.find(y => y.code === row[0]); if (x) fill(rests, restsOn(x, r)); rests.scrollIntoView({ block: "nearest" }); } }) :
            dataGrid({ columns: ["Code", "Source", "Supplier", "Warp", "Weft", "Metres", `Previous (${r.previous_label})`, "Current", `Predicted (${r.month_label})`, "Change %", "Of which yarn Rs/m", "With mill cost sheets", "Its change %"],
              rows: r.rows.map(x => [x.code, x.source, x.supplier, x.warp, x.weft, x.metres, x.previous, x.current, x.flat ? `${fmt(x.predicted, 2)} (flat)` : x.predicted, x.change_pct, x.yarn_part, x.with_sheets ?? null, x.with_sheets_pct ?? null]) },
              { id: none ? "budget-untrained" : "budget", label: "Budget", unit: ["fabric", "fabrics"], export: exp("Budget"), filter: r.rows.length > 12, onRow: row => { const x = r.rows.find(y => y.code === row[0]); if (x) fill(rests, restsOn(x, r)); rests.scrollIntoView({ block: "nearest" }); } }),
            h("p", { class: "sub", style: "margin:8px 0 0" }, "Click a fabric to see the yarn prices each of its figures rests on."), rests),
          r.skipped.length ? h("details", { class: "card" }, h("summary", {}, `${r.skipped.length} not costed`), dataGrid({ columns: ["Code", "Why"], rows: r.skipped.map(s => [s.code, s.why]) }, { id: "budget-not-costed", label: "Not costed", unit: ["fabric", "fabrics"], export: exp("Not costed") })) : null);
        if (r.rows[0]) fill(rests, restsOn(r.rows[0], r));
        info(r.note, r.sheets_note);          // look v2 (10 Dec 2026): the result's two method notes behind the ⓘ, not on the page
      } catch (e) { err(out, e); }
    };
    const rests = h("div", { class: "yf-rests" });
    const restsOn = (x, r) => h("div", { class: "notice info" }, h("b", {}, `${x.code}: what each figure rests on`),
      [["previous", `Previous (${r.previous_label})`], ["current", "Current"], ["predicted", `Predicted (${r.month_label})`]].map(([k, lbl]) => h("div", { style: "margin-top:6px" }, h("b", {}, lbl + ": "), x.rests_on[k].join("; "))));
    // no paragraph on the page: what it does is behind the ⓘ beside the title (CLAUDE.md rule 5, IA v3)
    const info = (...extra) => { if (ctx.info) ctx.info("What a fabric, or a set of fabrics, would cost on last month's, today's and a coming month's yarn prices.",
      "A fabric or a set of fabrics on a previous month's yarn prices, today's, and a month ahead's from the yarn forecast; and with the latest mill cost sheets' inputs. Every figure says which yarn prices it rests on.", ...extra); };
    info();
    return [
      h("div", { class: "card" }, h("div", { class: "fields bg-fields" },
        h("div", { class: "field wide" }, h("label", { for: "bg-codes" }, "Fabric codes (Right cost rows)"), codes),
        h("div", { class: "field" }, h("label", { for: "bg-group" }, "or a Fab group"), group),
        h("div", { class: "field" }, h("label", { for: "bg-list" }, "or rows of the fabric list"), list),
        h("div", { class: "field" }, h("label", { for: "bg-month" }, "Month ahead"), month),
        h("div", { class: "field" }, h("label", { for: "bg-prev" }, "Previous month"), prev)),
        h("div", { class: "row-actions" }, btn("Work out", { onclick: run }, "primary"))), out];
  });
})();
