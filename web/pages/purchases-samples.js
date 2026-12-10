/* FE-Purchases-SamplesBulk (the block split, GP, 7 Dec 2026): #samples, Purchases > Samples vs bulk. Moved as is
   from web/purchases.js; the helpers the pages of Purchases share are web/pages/purchases-shared.js (window.RP_PUR).
   */
"use strict";
(function () {
  const { may, known, api, day, crumbs, tile, table, groupLink, millLink, needsDb, priceChart, fillP } = window.RP_PUR;
  // ---------------------------------------------------------------- Purchases > Samples vs bulk (GP, 1 Dec 2026)
  // samples (orders 321, M70) are never in a price, a range or a verdict: shown beside the bulk purchases and should-cost,
  // over time, for a Fab group (and a mill), to learn from. The chart is the price popup's own (priceChart).
  const smp = { list: null, data: null, group: "", mill: "", view: "group", millData: null, millKey: "", error: null };
  async function enterSamples(p) {
    await known(); if (!may("page:groups")) return;
    const want = decodeURIComponent((p && p.arg) || "");
    try {
      if (!smp.list) smp.list = await api("/api/purchases/samples");
      if (!want && smp.list.groups.length && !smp.group) smp.group = smp.list.groups[0].code;
      if (want) smp.group = want;
      if (smp.view === "mill") {
        if (!smp.millKey && (smp.list.mills || []).length) smp.millKey = smp.list.mills[0][0];
        smp.millData = smp.millKey ? await api("/api/purchases/samples?mill=" + encodeURIComponent(smp.millKey)) : null;
      } else smp.data = smp.group ? await api("/api/purchases/samples?group=" + encodeURIComponent(smp.group) + (smp.mill ? "&mill=" + encodeURIComponent(smp.mill) : "")) : null;
      smp.error = null;
    } catch (e) { smp.error = e.message; }
    if (state.page && state.page.id === "samples") render();
  }
  function renderSamples(main) {
    tip.hidden = true;
    $("#selbar").hidden = true;
    const top = crumbs("Samples vs bulk");
    // the one line under the title; the page's full lead and its data's note behind the ⓘ (look v2, 10 Dec 2026)
    const note = smp.view === "mill" ? smp.millData && smp.millData.note : smp.data && smp.data.note;
    const head = window.RP_PUR.head("Samples vs bulk", smp.list ? "What samples cost against bulk purchases and should-cost." : null,
      "What samples cost against the bulk purchases of the same Fab group, and against should-cost, over time, in rupees a metre. Samples are never in a price, a range or a verdict: they are here to learn from.", note);
    if (smp.error) return fillP(main, top, head, h("p", { class: needsDb(smp.error) ? "note" : "err" }, smp.error));
    if (!smp.list) return fillP(main, top, head, h("div", { class: "empty" }, "Loading…"));
    const lead = null;
    if (!smp.list.groups.length) return fillP(main, top, head, lead, h("div", { class: "empty" }, "No Fab group has both samples and bulk purchases yet."));
    const per = "/m";
    // by Fab group, or a mill across its groups (the cold review of 2 Dec 2026)
    const seg = h("div", { class: "purchsub smpview", role: "tablist", "aria-label": "Look at" }, [["group", "By Fab group"], ["mill", "By mill"]].map(([k, t]) =>
      h("a", { href: "javascript:void 0", role: "tab", class: smp.view === k ? "on" : null, "aria-selected": String(smp.view === k), onclick: e => { e.preventDefault(); smp.view = k; render(); enterSamples(); } }, t)));
    if (smp.view === "mill") {
      const mp = h("select", { class: "smpsel", "aria-label": "Mill", onchange: e => { smp.millKey = e.target.value; smp.millData = null; render(); enterSamples(); } },
        (smp.list.mills || []).map(([k, n]) => h("option", { value: k, selected: k === smp.millKey || null }, n)));
      const md = smp.millData;
      return fillP(main, top, head, lead, seg, h("div", { class: "toolbar smpbar" }, mp),
        md && md.groups.length ? h("div", { class: "stiles" }, tile("Samples, median", md.sample_median ? `Rs ${n2(md.sample_median)}/m` : "None", `${n0(md.samples)} used` + (md.outliers ? `, ${n0(md.outliers)} more left out` : "")),
          tile("Bulk, median", md.bulk_median ? `Rs ${n2(md.bulk_median)}/m` : "None", `${n0(md.bulk)} bulk lines`),
          tile("Samples against bulk", md.sample_vs_bulk === null ? "Not comparable" : pc(md.sample_vs_bulk), `the medians, across ${n0(md.groups.length)} Fab ${md.groups.length === 1 ? "group" : "groups"}`)) : null,
        !md ? h("div", { class: "empty" }, "Loading…") : !md.groups.length ? h("p", { class: "muted" }, `${md.mill} has no Fab group with both samples and bulk purchases.`)
          : h("section", { class: "sec" }, h("h2", {}, `${md.mill}: samples against bulk, by Fab group`),
            table(["Fab group", "Samples", "Sample median Rs/m", "Bulk lines", "Bulk median Rs/m", "Samples against bulk", "Left out (far off)"],
              md.groups.map(g => [groupLink(g.code), n0(g.samples), g.sample_median === null ? "" : n2(g.sample_median), n0(g.bulk), g.bulk_median === null ? "" : n2(g.bulk_median),
                g.sample_vs_bulk === null ? "" : pc(g.sample_vs_bulk), n0(g.outliers)]), [1, 2, 3, 4, 5, 6])));
    }
    const pick = h("select", { class: "smpsel", "aria-label": "Fab group", onchange: e => { smp.group = e.target.value; smp.mill = ""; smp.data = null; render(); enterSamples(); } },
      smp.list.groups.map(g => h("option", { value: g.code, selected: g.code === smp.group || null }, `${g.code} · ${n0(g.sample_lines ?? g.samples)} ${(g.sample_lines ?? g.samples) === 1 ? "sample" : "samples"}, ${n0(g.samples)} compared · ${n0(g.bulk)} bulk · ${g.name || ""}`.slice(0, 130))));
    const d = smp.data;
    if (!d) return fillP(main, top, head, lead, seg, h("div", { class: "toolbar smpbar" }, pick), h("div", { class: "empty" }, "Loading…"));
    const millPick = h("select", { class: "smpsel", "aria-label": "Mill", onchange: e => { smp.mill = e.target.value; smp.data = null; render(); enterSamples(); } },
      h("option", { value: "" }, "Every mill"), d.mills.map(m => h("option", { value: m.key, selected: m.key === smp.mill || null }, m.name)));
    const series = [{ key: "bulk", name: "Bulk purchases", cls: "s1" }, { key: "sample", name: "Samples", cls: "s2" }];
    const shown = d.points.filter(x => !x.outlier), far = d.points.filter(x => x.outlier);       // a sample far off the bulk: listed, not drawn (it would squash the chart)
    const pts = shown.map(x => ({ date: x.date, price: x.price, metres: x.metres, series: x.kind, text: `${x.kind === "sample" ? "Sample" : "Bulk"} · ${x.code} · ${x.mill}` }));
    const marks = [d.should ? { y: d.should, label: "Should-cost (the group's)", cls: "should" } : null, d.bulk_median ? { y: d.bulk_median, label: "Bulk median", cls: "median" } : null].filter(Boolean);
    return fillP(main, top, head, lead, seg, h("div", { class: "toolbar smpbar" }, pick, millPick),
      h("div", { class: "stiles" }, tile("Samples, median", d.sample_median ? `Rs ${n2(d.sample_median)}${per}` : "None", d.sample_lines !== null && d.sample_lines !== undefined ? `${n0(d.sample_lines)} samples: ${n0(shown.filter(x => x.kind === "sample").length)} compared, ${n0(far.length)} far off, ${n0(d.not_compared)} not in rupees a metre or free` : `${n0(shown.filter(x => x.kind === "sample").length)} compared, ${n0(far.length)} far off`),
        tile("Bulk, median", d.bulk_median ? `Rs ${n2(d.bulk_median)}${per}` : "None", `${n0(shown.filter(x => x.kind === "bulk").length)} bulk lines`),
        tile("Samples against bulk", d.sample_vs_bulk === null ? "Not comparable" : pc(d.sample_vs_bulk), "the medians, in rupees a metre"),
        tile("Should-cost", d.should ? `Rs ${n2(d.should)}${per}` : d.unreliable ? "Not reliable" : "Not costed", d.unreliable ? "the data conflicts, as its page says" : "the group's, as its page shows it", d.unreliable ? "amber" : "")),
      pts.length ? priceChart({ points: pts, series, marks, label: `Samples and bulk purchases of ${d.group} by date`, height: 300, unit: per, legendMarks: true, countsFrom: 480 }) : h("p", { class: "muted" }, "No line to show."),
      h("p", { class: "muted chartcap" }, (matchMedia("(hover: none)").matches ? "Tap a dot" : "Point at a dot") + " for its purchases."),
      far.length ? h("section", { class: "sec" }, h("h2", {}, "Samples far off the bulk (left out of the medians and the chart)"),
        table(["Date", "Mill", "Price Rs/m", "Lines", "Fabric codes", "Metres"], Object.values(far.reduce((a, x) => { const k = x.date + "|" + x.mill + "|" + x.price;
          const g = a[k] = a[k] || { date: x.date, mill: x.mill, price: x.price, n: 0, codes: [], metres: 0 }; g.n++; g.codes.push(x.code); g.metres += x.metres || 0; return a; }, {}))
          .map(g => [day(g.date), millName(g.mill), n2(g.price), n0(g.n), g.codes.length > 3 ? `${g.codes.slice(0, 3).join(", ")} and ${g.codes.length - 3} more` : g.codes.join(", "), n0(g.metres)]), [2, 3, 5])) : null,
      h("section", { class: "sec" }, h("h2", {}, "By mill"),
        table(["Mill", "Samples", "Sample median Rs/m", "Bulk lines", "Bulk median Rs/m", "Samples against bulk"],
          d.mills.map(m => [millLink(m.name, m.key), n0(m.samples), m.sample_median === null ? "" : n2(m.sample_median), n0(m.bulk), m.bulk_median === null ? "" : n2(m.bulk_median),
            m.sample_vs_bulk === null ? "" : pc(m.sample_vs_bulk)]), [1, 2, 3, 4, 5])));
  }

  // ---------------------------------------------------------------- what the shell sees
  window.RP_PAGES = Object.assign(window.RP_PAGES || {}, {
    samples: { enter: enterSamples, render: renderSamples, title: () => "Samples vs bulk", rail: "purchases" },
  });
})();
