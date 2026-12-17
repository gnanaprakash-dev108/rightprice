/* FE-Purchases-SamplesBulk (the block split, GP, 7 Dec 2026): #samples, Purchases > Samples vs bulk. Moved as is
   from web/purchases.js; the helpers the pages of Purchases share are web/pages/purchases-shared.js (window.RP_PUR).
   */
"use strict";
(function () {
  const { may, known, api, day, crumbs, table, groupLink, millLink, needsDb, priceChart, fillP } = window.RP_PUR;
  const { waBtn, keyTile } = window.RP_PUR;
  /* The look of 13 Dec 2026: a picker is Web Awesome's select once its components are in (until then, or offline, today's
     select; the page is drawn again once they are). Its options' values are their places in the list (a mill's key holds
     spaces, which a wa-select's value does not keep); pick(value) gets the option's own value. */
  let waAsked = false;
  const picker = (label, opts, pick) => {
    const on = window.RP_WA && RP_WA.on();
    if (!on && window.RP_WA && !waAsked) { waAsked = true; RP_WA.ready.then(() => { if (state.page && state.page.id === "samples") render(); }, () => null); }
    const at = Math.max(0, opts.findIndex(o => o[2]));
    const box = on ? h("wa-select", { class: "smpsel", size: "s", label, value: String(at) }, opts.map(([v, t], i) => h("wa-option", { value: String(i) }, t)))
      : h("select", { class: "smpsel", "aria-label": label }, opts.map(([v, t], i) => h("option", { value: String(i), selected: i === at || null }, t)));
    box.addEventListener("change", e => { const o = opts[Number(e.target.value)]; if (o) pick(o[0]); });
    return box;
  };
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
    // by Fab group, or a mill across its groups (the cold review of 2 Dec 2026): two buttons in the toolbar, the picked one
    // filled (the look of 13 Dec 2026: the page's one tab row is Purchases')
    const seg = h("div", { class: "smpview", role: "group", "aria-label": "Look at" }, [["group", "By Fab group"], ["mill", "By mill"]].map(([k, t]) => {
      return waBtn(t, () => { if (smp.view === k) return; smp.view = k; render(); enterSamples(); }, { appearance: smp.view === k ? "filled" : "outlined", variant: smp.view === k ? "brand" : "neutral", cls: smp.view === k ? "on" : null, pressed: smp.view === k }); }));
    if (smp.view === "mill") {
      const mp = picker("Mill", (smp.list.mills || []).map(([k, n]) => [k, n, k === smp.millKey]), k => { smp.millKey = k; smp.millData = null; render(); enterSamples(); });
      const md = smp.millData;
      return fillP(main, top, head, lead, h("div", { class: "toolbar smpbar" }, seg, mp),
        md && md.groups.length ? RP.kit.kpiStrip(keyTile("Samples, median", md.sample_median ? `Rs ${n2(md.sample_median)}/m` : "None", `${n0(md.samples)} used` + (md.outliers ? `, ${n0(md.outliers)} more left out` : "")),
          keyTile("Bulk, median", md.bulk_median ? `Rs ${n2(md.bulk_median)}/m` : "None", `${n0(md.bulk)} bulk lines`),
          keyTile("Samples against bulk", md.sample_vs_bulk === null ? "Not comparable" : pc(md.sample_vs_bulk), `the medians, across ${n0(md.groups.length)} Fab ${md.groups.length === 1 ? "group" : "groups"}`)) : null,
        !md ? h("div", { class: "empty" }, "Loading…") : !md.groups.length ? h("p", { class: "muted" }, `${md.mill} has no Fab group with both samples and bulk purchases.`)
          : h("section", { class: "sec" }, h("h2", {}, `${md.mill}: samples against bulk, by Fab group`),
            table(["Fab group", "Samples", "Sample median Rs/m", "Bulk lines", "Bulk median Rs/m", "Samples against bulk", "Left out (far off)"],
              md.groups.map(g => [groupLink(g.code), n0(g.samples), g.sample_median === null ? "" : n2(g.sample_median), n0(g.bulk), g.bulk_median === null ? "" : n2(g.bulk_median),
                g.sample_vs_bulk === null ? "" : pc(g.sample_vs_bulk), n0(g.outliers)]), [1, 2, 3, 4, 5, 6])));
    }
    const pick = picker("Fab group", smp.list.groups.map(g => [g.code, `${g.code} · ${n0(g.sample_lines ?? g.samples)} ${(g.sample_lines ?? g.samples) === 1 ? "sample" : "samples"}, ${n0(g.samples)} compared · ${n0(g.bulk)} bulk · ${g.name || ""}`.slice(0, 130), g.code === smp.group]),
      code => { smp.group = code; smp.mill = ""; smp.data = null; render(); enterSamples(); });
    const d = smp.data;
    if (!d) return fillP(main, top, head, lead, h("div", { class: "toolbar smpbar" }, seg, pick), h("div", { class: "empty" }, "Loading…"));
    const millPick = picker("Mill", [["", "Every mill", !smp.mill], ...d.mills.map(m => [m.key, m.name, m.key === smp.mill])], k => { smp.mill = k; smp.data = null; render(); enterSamples(); });
    const series = [{ key: "bulk", name: "Bulk purchases", cls: "s1" }, { key: "sample", name: "Samples", cls: "s2" }];
    const shown = d.points.filter(x => !x.outlier), far = d.points.filter(x => x.outlier);       // a sample far off the bulk: listed, not drawn (it would squash the chart)
    const pts = shown.map(x => ({ date: x.date, price: x.price, metres: x.metres, series: x.kind, text: `${x.kind === "sample" ? "Sample" : "Bulk"} · ${x.code} · ${x.mill}` }));
    const marks = [d.should ? { y: d.should, label: "Should-cost (the group's)", cls: "should" } : null, d.bulk_median ? { y: d.bulk_median, label: "Bulk median", cls: "median" } : null].filter(Boolean);
    return fillP(main, top, head, lead, h("div", { class: "toolbar smpbar" }, seg, pick, millPick),
      RP.kit.kpiStrip(keyTile("Samples, median", d.sample_median ? `Rs ${n2(d.sample_median)}${per}` : "None", `${n0(shown.filter(x => x.kind === "sample").length)} compared`, "",
        d.sample_lines !== null && d.sample_lines !== undefined ? `${n0(d.sample_lines)} samples: ${n0(shown.filter(x => x.kind === "sample").length)} compared, ${n0(far.length)} far off, ${n0(d.not_compared)} not in rupees a metre or free.` : `${n0(shown.filter(x => x.kind === "sample").length)} compared, ${n0(far.length)} far off.`),
        keyTile("Bulk, median", d.bulk_median ? `Rs ${n2(d.bulk_median)}${per}` : "None", `${n0(shown.filter(x => x.kind === "bulk").length)} bulk lines`),
        keyTile("Samples against bulk", d.sample_vs_bulk === null ? "Not comparable" : pc(d.sample_vs_bulk), "the medians, in rupees a metre"),
        keyTile("Should-cost", d.should ? `Rs ${n2(d.should)}${per}` : d.unreliable ? "Not reliable" : "Not costed", d.unreliable ? "the data conflicts, as its page says" : "the group's, as its page shows it", d.unreliable ? "amber" : "")),
      // the chart and the mills' table side by side on a wide screen (GP, 17 Dec 2026, the space audit: 495 px unused at the right)
      h("div", { class: "smp-pair" }, h("div", { class: "smp-chart" },
      pts.length ? priceChart({ points: pts, series, marks, label: `Samples and bulk purchases of ${d.group} by date`, height: 300, unit: per, legendMarks: true, countsFrom: 480 }) : h("p", { class: "muted" }, "No line to show."),
      h("p", { class: "muted chartcap" }, (matchMedia("(hover: none)").matches ? "Tap a dot" : "Point at a dot") + " for its purchases.")),
      h("section", { class: "sec smp-mills" }, h("h2", {}, "By mill"),
        table(["Mill", "Samples", "Sample median Rs/m", "Bulk lines", "Bulk median Rs/m", "Samples against bulk"],
          d.mills.map(m => [millLink(m.name, m.key), n0(m.samples), m.sample_median === null ? "" : n2(m.sample_median), n0(m.bulk), m.bulk_median === null ? "" : n2(m.bulk_median),
            m.sample_vs_bulk === null ? "" : pc(m.sample_vs_bulk)]), [1, 2, 3, 4, 5]))),
      far.length ? h("section", { class: "sec" }, h("h2", {}, "Samples far off the bulk (left out of the medians and the chart)"),
        table(["Date", "Mill", "Price Rs/m", "Lines", "Fabric codes", "Metres"], Object.values(far.reduce((a, x) => { const k = x.date + "|" + x.mill + "|" + x.price;
          const g = a[k] = a[k] || { date: x.date, mill: x.mill, price: x.price, n: 0, codes: [], metres: 0 }; g.n++; g.codes.push(x.code); g.metres += x.metres || 0; return a; }, {}))
          .map(g => [day(g.date), millName(g.mill), n2(g.price), n0(g.n), g.codes.length > 3 ? `${g.codes.slice(0, 3).join(", ")} and ${g.codes.length - 3} more` : g.codes.join(", "), n0(g.metres)]), [2, 3, 5])) : null);
  }

  // ---------------------------------------------------------------- what the shell sees
  window.RP_PAGES = Object.assign(window.RP_PAGES || {}, {
    samples: { enter: enterSamples, render: renderSamples, title: () => "Samples vs bulk", rail: "purchases" },
  });
})();
