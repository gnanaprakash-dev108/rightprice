/* Rates and settings > Mill rate card > Mill cost sheets: a mill's own figures for a fabric, set beside the rate master, and drafted into rate
   changes. Nothing changes a rate until GP ticks drafts and presses Apply, which keeps a dated copy of the rate master.
   IA v3 (part E3): the Mill cost sheets tab of Mill rate card, as before; its explanations behind the ⓘ (CLAUDE.md rule 5). */
(function () {
  "use strict";
  const { h, fmt, rs, pct, pctSigned, plural, api, getJSON, postJSON, can } = RP.kit;

  // the new look (13 Dec 2026): Web Awesome's buttons (a phone: 44 px to tap); the draft tick boxes stay the table's own
  const tap = () => typeof phone === "function" && phone();
  function waBtn(label, o = {}) {
    const b = h("wa-button", { size: tap() ? "medium" : o.size || "small", variant: o.variant || "neutral", appearance: o.variant === "brand" ? "accent" : "outlined",
      href: o.href || null, class: o.class || null, disabled: o.disabled || null, style: tap() ? "--wa-form-control-height:44px" : null }, label);
    if (o.onclick) b.addEventListener("click", e => { if (!b.disabled) o.onclick(e); });
    return b;
  }
  // a button that asks once more before it acts: the shell's one confirm box (part P2, web/shell-base.js)
  function sureButton(label, ask, run) {
    return waBtn(label, { variant: "danger", onclick: async () => {
      if (!(await confirmBox(label + "?", ask, "Remove", { danger: true }))) return;
      await run();
    } });
  }

  RP.page("costsheets", { title: "Mill cost sheets", section: "Rates and settings" }, async (arg, ctx) => {
    const box = h("div"), status = h("div", { "aria-live": "polite" });
    const picked = new Set(), apply = can("do:apply_drafts"), change = can("do:upload");      // what this role may do (stage 3)
    const fig = (v, unit) => v === null || v === undefined ? "—" : unit === "%" ? pct(v, 1) : unit === "Rs/pick" ? "Rs " + Number(v).toFixed(3) : "Rs " + fmt(v, unit === "Rs/m" ? 2 : 0);
    const load = async () => {
      const d = await getJSON("/api/costsheet");
      if (!d.rows.length) return box.replaceChildren(h("div", { class: "card" }, h("p", { class: "empty" }, "No mill cost sheet yet. Download the template, ask the mill to fill one row per fabric with its own figures, and upload it here.")));
      const drafts = d.drafts.map(x => {
        const cb = h("input", { type: "checkbox", "aria-label": "Apply " + x.label }); cb.checked = picked.has(x.id);
        cb.addEventListener("change", () => { cb.checked ? picked.add(x.id) : picked.delete(x.id); applyBtn.disabled = !picked.size; applyBtn.textContent = picked.size ? `Apply ${plural(picked.size, "draft")}` : "Apply"; });
        const show = v => x.pct ? pct(v, 1) : x.table === "Weaving_Types" ? fmt(Number(v) * 100, 2) + " paise" : "Rs " + fmt(v, Number.isInteger(Number(v)) ? 0 : 2);
        // a percentage moves in points; a rupee rate in per cent; from nothing it is new
        const move = x.pct ? `${x.proposed >= x.now ? "+" : "−"}${(Math.abs(x.proposed - x.now) * 100).toFixed(1)} points` : x.now ? pctSigned((x.proposed / x.now - 1) * 100) : "new";
        // each cell names its heading (data-label): a phone shows one card a draft (web/pages/rates-shared.css, .cs-drafts)
        return h("tr", {}, h("td", { class: "cs-tick" }, apply ? cb : null), h("td", { class: "wrap cs-what" }, x.label, h("div", { class: "sub", style: "margin:2px 0 0;font-size:12px" }, "Changes " + x.scope), x.mill_count === 1 ? h("div", { class: "sub", style: "margin:2px 0 0;font-size:12px;color:var(--amber)" }, "From one mill only") : null),
          h("td", { class: "n", "data-label": "Now" }, show(x.now)), h("td", { class: "n", "data-label": "Draft" }, h("b", {}, show(x.proposed))), h("td", { class: "n", "data-label": "Change" }, move), h("td", { class: "wrap", "data-label": "Basis now" }, RP.kit.plainBasis(x.basis)),
          h("td", { class: "n", "data-label": "Behind it" }, `${plural(x.mill_count, "mill")}, ${plural(x.sheets, "sheet")}`), h("td", { class: "wrap", "data-label": "The mills' figures" }, x.values.map(show).join(", ") + " · " + x.rows.join(", ")));
      });
      const applyBtn = waBtn("Apply", { variant: "brand", size: "medium", class: "cs-apply", disabled: true, onclick: async e => {
        // part P2 (gap study row 15): asked in the one confirm box, as every change for everyone
        const yes = await window.confirmBox(`Change ${plural(picked.size, "rate")} in the rate master?`,
          `The ${plural(picked.size, "draft")} ticked become the rates in use, for everyone: every should-cost is worked out again on them. The rate master as it is now is kept on the server, so it can be gone back to.`,
          `Change ${plural(picked.size, "rate")}`);
        if (!yes) return;
        try { const r = await (await postJSON("/api/costsheet/apply", { ids: [...picked], expect: Object.fromEntries(d.drafts.filter(x => picked.has(x.id)).map(x => [x.id, { now: x.now, proposed: x.proposed }])) })).json(); picked.clear(); RP.state.meta = await getJSON("/api/meta");
          status.replaceChildren(h("div", { class: "notice info" }, h("b", {}, "Applied. "), r.applied.join("; ") + `. The rate master as it was is kept on the server, beside the rate master, as "${r.backup}".`)); load(); }
        catch (err) { status.replaceChildren(h("div", { class: "notice err", role: "alert" }, err.message)); picked.clear(); load(); }   // the drafts as they are now
      } });
      // IA v3 part F (GP's answer 28): a row from a mill with a card is set beside that card, and says so
      const cardOf = r => r.rates_card && r.rates_card !== "Standard rates" ? r.rates_card : null;
      const rows = d.rows.map(r => h("details", { class: "card cs-row", "data-card": cardOf(r) || "" },
        h("summary", {}, h("b", {}, [r.mill, r.code].filter(Boolean).join(" · ") || "Row"), " ",
          r.problems.length ? h("span", { class: "tag warn", style: "white-space:normal" }, "not read: " + r.problems[0]) :
          h("span", { class: "sub", style: "margin:0" }, `should-cost ${rs(r.should)} on ${cardOf(r) || "the rate master"} ·${rs(r.own)} on the mill's own figures` + (r.partial ? " (some of its figures not used: see the notes)" : "") + (r.price !== null ? ` · the mill's price ${rs(r.price)}` : "")),
          r.own_gap !== null && r.own_gap !== undefined && Math.abs(r.own_gap) >= 0.5 ? h("span", { class: "tag down", style: "margin-left:8px;white-space:normal" }, `its own figures come to ${rs(Math.abs(r.own_gap))} ${r.own_gap > 0 ? "less" : "more"} than its price`) : null),
        (r.notes || []).length ? h("ul", { class: "sub", style: "margin:0 0 8px;padding-left:18px" }, r.notes.map(n => h("li", {}, n))) : null,
        r.problems.length ? h("p", { class: "sub" }, "Not read: " + r.problems.join("; ") + ".") : h("div", { class: "table-wrap" }, h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Figure"), h("th", { class: "n" }, "The mill's"), h("th", { class: "n" }, cardOf(r) || "Rate master"), h("th", {}, cardOf(r) ? `Basis on ${cardOf(r)}` : "Basis of the rate master's"), h("th", {}, "Where it lives"))),
          h("tbody", {}, r.figures.map(f => h("tr", {}, h("td", {}, f.column), h("td", { class: "n" }, fig(f.mill, f.unit)), h("td", { class: "n" }, f.ignored ? "not used" : fig(f.now, f.unit)), h("td", { class: "wrap" }, RP.kit.plainBasis(f.basis || "")), h("td", { class: "wrap" }, f.target || "—")))))),
        h("div", { style: "display:flex;gap:8px;margin-top:8px;flex-wrap:wrap" },
          !change ? null : sureButton("Remove this row", "This mill cost sheet row goes for good, with the drafts worked out from it. Rates already applied stay as they are.", async () => { await postJSON("/api/costsheet/remove", { ids: [r.id] }); status.replaceChildren(h("div", { class: "notice info" }, "Row removed.")); load(); }),
          r.upload && change ? sureButton(`Remove every row of ${r.upload}`, `Every row brought in from ${r.upload} goes for good, with the drafts worked out from them. Rates already applied stay as they are.`, async () => { const x = await (await postJSON("/api/costsheet/remove", { upload: r.upload })).json(); status.replaceChildren(h("div", { class: "notice info" }, `${plural(x.removed, "row")} removed.`)); load(); }) : null)));
      box.replaceChildren(
        h("div", { class: "card" }, h("div", { class: "card-head" }, h("h2", { class: "rs-th" }, "Draft rate changes", RPRates.info("Draft rate changes", "Each is the middle of the mills' figures for that rate, where they differ from the rate master. Nothing changes until you tick drafts and press Apply; the rate master before the change is kept with the date.")), apply ? applyBtn : null),
          drafts.length ? h("div", { class: "table-wrap" }, h("table", { class: "cs-drafts" }, h("thead", {}, h("tr", {}, h("th", {}, ""), h("th", {}, "Rate"), h("th", { class: "n" }, "Now"), h("th", { class: "n" }, "Draft"), h("th", { class: "n" }, "Change"), h("th", {}, "Basis now"), h("th", { class: "n" }, "Behind it"), h("th", {}, "The mills' figures"))), h("tbody", {}, drafts)))
            : h("p", { class: "empty" }, "Every figure on the sheets matches the rate master.")),
        h("h2", { style: "margin:18px 0 8px" }, `${plural(d.rows.length, "row")} from the mills`), ...rows);
    };
    // the mill's sheet: Web Awesome's button opens the browser's file picker (the file box itself hidden; GP, 13 Dec 2026)
    const file = h("input", { type: "file", accept: ".xlsx,.xls", id: "cs-file", class: "cs-file", tabindex: "-1", "aria-hidden": "true" });
    const pick = waBtn("Upload a mill's cost sheet", { variant: "brand", size: "medium", class: "cs-pick", onclick: () => file.click() });
    file.addEventListener("change", async () => {
      if (!file.files[0]) return;
      const fd = new FormData(); fd.append("file", file.files[0]);
      try { const r = await (await api("/api/costsheet/upload", { method: "POST", body: fd })).json(); status.replaceChildren(h("div", { class: r.not_read ? "notice" : "notice info" }, `${plural(r.added, "row")} brought in` + (r.replaced ? `, in place of ${plural(r.replaced, "earlier row")} from the same mills and fabrics` : "") + (r.not_read ? `. ${plural(r.not_read, "row")} could not be read; the reason is on each` : "") + ".")); file.value = ""; load(); }
      catch (e) { status.replaceChildren(h("div", { class: "notice err", role: "alert" }, e.message)); }
    });
    await load();
    // the space rule (GP, 17 Dec 2026): the page's words behind the title's ⓘ (no line under it); the upload and the template on
    // the title row, so the page holds one card (the drafts) and the mills' rows, not two cards stacked
    ctx.info("A mill's own figures for a fabric, set beside the rate master.", "Its yarn, sizing, weaving, dyeing, finishing, wastage, overhead and margin. Where the tool uses a placeholder, this is how a real figure comes in.",
      "One row per fabric in the template's columns. Percentages as numbers (7 for 7%). Excel, on the cost sheet template.");
    const head = RPRates.headLine(ctx, h("div", { class: "rs-bar cs-headbar" }, change ? h("div", { class: "cs-up" }, pick, file) : null,
      waBtn("Cost sheet template", { href: "/api/costsheet/template", size: "medium" })));
    return [head, status, box].filter(Boolean);
  });
})();
