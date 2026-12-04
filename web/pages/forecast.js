/* Prices > Yarn forecast and Prices > Budget (stage 6, GP's decision of 29 Nov 2026): yarn prices a year ahead, for
   budgeting, and fabric costs worked out from them. Every figure comes from the server (rules/forecast.py,
   rules/yarn_data.py); nothing is worked out here but the drawing. A forecast never changes a rate or a verdict; a fibre's scope that
   holds a price in rupees a kilo sets today's yarn rate (GP, 29 Nov 2026).
   Yarn forecast's tabs: the forecast (each yarn: its history and forecast with the interval, the model used, its backtest
   against the baseline, the series it rests on and through which month), Data sources (each source, read into a review
   table and kept), Our mills' prices (typed), Backtest report (on the page and as Excel), Settings (the sources'
   switches, each fibre's scope, the price sites). window.RPYarn.siteFromIntake adds Bring in prices' reviewed rows to a
   price site's data. */
(function () {
  "use strict";
  const { $, h, fill, fmt, rs, day, getJSON, postJSON, api, download, toast, dataTable, dataGrid, pageHead, can, showTip, hideTip } = RP.kit;
  // part F3-B (GP, 4 Dec 2026: every list the same table tool): the lists here (every yarn, our mills' and the price sites'
  // prices, the report's lists, Budget's fabrics) in the shared table, held in the browser; Export as shown writes them on
  // this page's own address
  const exp = name => ({ url: "/api/lists/forecast/download", method: "POST", name });
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const ml = m => m ? `${MON[Number(m.slice(5, 7)) - 1]} ${m.slice(0, 4)}` : "—";
  const sgn = v => v === null || v === undefined ? "—" : (v > 0 ? "+" : v < 0 ? "−" : "") + fmt(Math.abs(v), 1);
  const esc = t => String(t ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const err = (box, e) => fill(box, h("div", { class: "notice err", role: "alert" }, e.message || String(e)));
  const note = (text, kind) => h("div", { class: "notice" + (kind ? " " + kind : "") }, text);
  const TABS = [["forecast", "Forecast"], ["sources", "Data sources"], ["mills", "Our mills' prices"], ["report", "How well it predicted the past"], ["settings", "Settings"]];

  // ------------------------------------------------------------------ a line chart: history, forecast and its interval
  function chart(hist, fcs, unit, label) {
    const W = 900, H = 300, m = { l: 64, r: 16, t: 12, b: 28 };
    const pts = hist.map(([mo, v]) => [mo, v]), f = (fcs || []).filter(x => x.value !== null && x.value !== undefined);
    const all = pts.map(p => p[1]).concat(f.flatMap(x => [x.value, x.lo, x.hi].filter(v => v !== null && v !== undefined)));
    if (!all.length) return h("p", { class: "empty" }, "No figures to draw.");
    const months = pts.map(p => p[0]).concat(f.map(x => x.month));
    const idx = mo => Number(mo.slice(0, 4)) * 12 + Number(mo.slice(5, 7)) - 1;
    const x0 = Math.min(...months.map(idx)), x1 = Math.max(...months.map(idx));
    let y0 = Math.min(...all), y1 = Math.max(...all); const pad = (y1 - y0) * .08 || 1; y0 -= pad; y1 += pad;
    const X = mo => m.l + (idx(mo) - x0) / ((x1 - x0) || 1) * (W - m.l - m.r), Y = v => m.t + (1 - (v - y0) / ((y1 - y0) || 1)) * (H - m.t - m.b);
    const line = arr => arr.map((p, i) => (i ? "L" : "M") + X(p[0]).toFixed(1) + " " + Y(p[1]).toFixed(1)).join("");
    let g = "";
    for (let k = 0; k <= 4; k++) { const v = y0 + (y1 - y0) * k / 4; g += `<line class="grid-line" x1="${m.l}" x2="${W - m.r}" y1="${Y(v)}" y2="${Y(v)}"/><text class="axis-text" x="${m.l - 8}" y="${Y(v) + 4}" text-anchor="end">${fmt(v, v < 20 ? 2 : 0)}</text>`; }
    for (let yr = Math.ceil(x0 / 12); yr * 12 <= x1; yr++) g += `<text class="axis-text" x="${X(`${yr}-01`)}" y="${H - 8}" text-anchor="middle">${yr}</text>`;
    const band = f.filter(x => x.lo !== null && x.lo !== undefined);
    const last = pts[pts.length - 1];
    const fl = last ? [last].concat(f.map(x => [x.month, x.value])) : f.map(x => [x.month, x.value]);
    const bandPath = band.length ? "M" + band.map(x => `${X(x.month).toFixed(1)} ${Y(x.hi).toFixed(1)}`).join("L") + "L" + band.slice().reverse().map(x => `${X(x.month).toFixed(1)} ${Y(x.lo).toFixed(1)}`).join("L") + "Z" : "";
    const el = h("div", { class: "chart yf-chart", html: `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}: history and forecast, ${esc(unit)}">${g}` +
      (bandPath ? `<path class="yf-band" d="${bandPath}"/>` : "") + `<path class="line" d="${line(pts)}"/>` + (f.length ? `<path class="yf-fc" d="${line(fl)}"/>` : "") +
      `<rect x="${m.l}" y="${m.t}" width="${W - m.l - m.r}" height="${H - m.t - m.b}" fill="transparent"/></svg>` });
    const all2 = pts.map(p => ({ month: p[0], v: p[1], kind: "held" })).concat(f.map(x => ({ month: x.month, v: x.value, lo: x.lo, hi: x.hi, kind: "forecast" })));
    const rect = $("rect", el);
    rect.addEventListener("mousemove", e => {
      const r = el.getBoundingClientRect(), t = x0 + ((e.clientX - r.left) / r.width * W - m.l) / (W - m.l - m.r) * (x1 - x0);
      const best = all2.reduce((a, b) => Math.abs(idx(b.month) - t) < Math.abs(idx(a.month) - t) ? b : a);
      showTip(`<b>${fmt(best.v, 2)} ${esc(unit)}</b>${ml(best.month)}, ${best.kind}` + (best.lo ? `<br>95% interval ${fmt(best.lo, 2)} to ${fmt(best.hi, 2)}` : ""), e.clientX, e.clientY);
    });
    rect.addEventListener("mouseleave", hideTip);
    return el;
  }

  const SOURCE_LINK = { worldbank: "World Bank Pink Sheet, monthly prices", wpi: "Office of the Economic Adviser: wholesale price index", txc_note: "Textile Commissioner: Statistical Note on Textile and Apparel",
    txc_lint: "Textile Commissioner: lint cotton prices", cai: "Cotton Association of India: daily spot rates" };
  const modelTable = (models, labels) => dataTable({ columns: ["Forecasting method", "Typical error over 12 months, %", "Better than “price stays as today” by (points)", "95% interval of that", "Months tested"],
    rows: Object.entries(models || {}).map(([k, v]) => [labels[k] || k, v.mape, k === "naive" ? "the comparison" : v.fitted === 0 ? "could not be fitted" : v.gain, k === "naive" || !v.ci ? "" : `${sgn(v.ci[0])} to ${sgn(v.ci[1])}`, v.origins]) }, { label: "Tested on past prices", titles: { "Typical error over 12 months, %": "MAPE: mean absolute percentage error of the forecasts made 12 months ahead in the backtest", "Better than “price stays as today” by (points)": "Gain over the baseline (the naive forecast), in points of MAPE" } });

  // ------------------------------------------------------------------ Yarn forecast
  RP.page("forecast", { title: "Yarn forecast", section: "Prices" }, async (arg, ctx) => {
    const tab = TABS.some(t => t[0] === arg) ? arg : "forecast";
    const p = await getJSON("/api/forecast");
    const st = p.status;
    const head = h("div", { class: "card yf-head" },
      h("div", { class: "yf-headrow" },
        h("div", {}, p.run ? h("b", {}, `Forecast worked out (run ${p.run.id}): ${day(p.run.finished_at)}, data through ${ml(p.run.data_through)}`) : h("b", {}, "Not worked out yet"),
          h("div", { class: "sub", style: "margin:4px 0 0" }, st.training ? "A training is running in the background; this page shows the last one until it ends."
            : st.out_of_date ? "The data has changed since the forecast was worked out; it is worked out again when data is kept." : p.run ? `Why: ${p.run.why}${p.run.asked_by ? ", " + p.run.asked_by : ""}.` : "Read and keep a source on Data sources: the forecast is then worked out by itself.")),
        can("do:yarn_data") && (p.trained || st.training) ? h("button", { class: "btn", type: "button", disabled: st.training || null, onclick: async () => {
          try { await postJSON("/api/forecast/train", {}); toast("Working out the forecast in the background"); ctx.reload(); } catch (e) { toast(e.message, false); }
        } }, st.training ? "Working it out…" : p.trained ? "Work it out again" : "Work out the forecast") : null),
      st.runs.some(r => r.status === "failed") && st.runs[0].status === "failed" ? note(`The last working-out failed: ${st.runs[0].error || "it stopped"}`, "err") : null);
    if (st.training) {         // the training runs in the background: ask how it is going, and draw the page again once it ends
      const poll = async () => {
        if (!(ctx.root && ctx.root.isConnected && location.hash.startsWith("#forecast"))) return;
        try { if (!(await getJSON("/api/forecast/status")).training) return ctx.reload(); } catch (e) { /* asked again */ }
        setTimeout(poll, 5000);
      };
      setTimeout(poll, 5000);
    }
    const chips = h("div", { class: "chips", role: "tablist", "aria-label": "Yarn forecast" }, TABS.map(([id, label]) =>
      h("a", { class: "chip", role: "tab", href: "#forecast/" + id, "aria-selected": String(id === tab) }, label)));
    const body = h("div", { class: "yf-body" });
    const views = { forecast: () => forecastTab(p, body), sources: () => sourcesTab(body, ctx), mills: () => millsTab(body, ctx), report: () => reportTab(body), settings: () => settingsTab(body, ctx) };
    try { await views[tab](); } catch (e) { err(body, e); }
    // one plain line; the method and the backtest's limits fold under it ("How this is worked out")
    return [...pageHead("Yarn forecast", "Yarn prices a year ahead, for budgeting. A forecast never changes a rate or a verdict.",
        "Each yarn's history and forecast with its interval, the method used, how it did on past prices against \"price stays as today\", and the data it rests on.", p.note, p.caveats || null),
      p.trained ? null : emptyState(p, st, ctx),
      // the cotton forecasts' spinner is kept as chosen; the data picking another is said here, never switched by itself
      p.cotton_spinner && p.cotton_spinner.words ? h("div", { class: "notice warn", role: "status", id: "yf-spinner-note" }, p.cotton_spinner.words) : null, head, h("div", { style: "margin:16px 0" }, chips), body];
  });

  // no training yet: say so plainly, and show no figure ahead (a flat line shown as a prediction misled: UI review, 30 Nov 2026)
  function emptyState(p, st, ctx) {
    return h("div", { class: "card yf-empty", role: "status" }, h("h2", {}, "No forecast yet — the forecast has not been worked out"),
      h("p", { style: "margin:6px 0 0" }, "Nothing on this page is a prediction yet: the months ahead are left blank until the forecast has been worked out. Today's rates are shown as they are. " +
        (can("do:yarn_data") ? "Work out the forecast now (it runs in the background), or read and keep a source on Data sources, which starts it by itself." : "An admin works it out (or keeps a source on Data sources, which starts it).")),
      can("do:yarn_data") ? h("div", { class: "row-actions" }, h("button", { class: "btn primary", type: "button", disabled: st.training || null, onclick: async () => {
        try { await postJSON("/api/forecast/train", {}); toast("Working out the forecast in the background"); ctx.reload(); } catch (e) { toast(e.message, false); }
      } }, st.training ? "Working it out…" : "Work out the forecast")) : null);
  }
  const ahead = (p, y, f) => !p.trained ? "—" : f && f.rate !== null && f.rate !== undefined ? (y.today === null ? fmt(f.rate, 0) : rs(f.rate)) : "—";
  const aheadSub = (p, y, f) => !p.trained ? "No forecast yet" : y.flat ? y.flat_label : ml((f || {}).month);
  function forecastTab(p, body) {
    const yarns = p.yarns;
    const pick = h("select", { id: "yf-yarn", "aria-label": "Yarn" }, yarns.map(y => h("option", { value: y.yarn }, y.yarn)));
    const detail = h("div");
    const show = async () => {
      const y = yarns.find(x => x.yarn === pick.value);
      let hist = [], res = null;
      if (y.reference) { try { const d = await getJSON("/api/forecast/series?key=" + encodeURIComponent(y.reference)); hist = d.history.slice(-84); res = d.result; } catch (e) { /* drawn without the history */ } }
      const unit = y.today === null ? (y.ref_unit || "") : "Rs/kg";
      fill(detail, h("div", { class: "grid g4" },
        stat("Today's rate", y.today === null ? (y.now_value ? fmt(y.now_value, 0) + " " + (y.ref_unit || "") : "—") : rs(y.today), y.today === null ? "the series' latest" : "the rate master: today's should-cost"),
        stat("In 6 months", ahead(p, y, y.forecast[5]), aheadSub(p, y, y.forecast[5])),
        stat("In 12 months", ahead(p, y, y.forecast[11]), aheadSub(p, y, y.forecast[11])),
        stat("Data through", ml(y.data_through), y.ref_source || "no series")),
      h("div", { class: "card" }, h("h2", {}, !p.trained ? p.no_forecast : y.flat ? y.flat_label : y.model_label),
        p.trained && y.flat ? h("p", { class: "yf-flat", style: "margin:6px 0 0;font-weight:600" }, `No model beat "price stays as today" for ${y.yarn}, so its months ahead are today's rate, flat: they are not a prediction that the price will hold.`) : null,
        h("p", { class: "sub", style: "margin:6px 0 0" }, y.why),
        h("p", { class: "sub", style: "margin:10px 0 0" }, h("b", {}, "Rests on: "), y.reference ? `${y.ref_label} (${y.ref_unit}), ${y.ref_source}; ${y.reference_why}. Scope: ${y.scope_name}${y.site ? " (" + y.site + ")" : ""}.` : `no series (scope: ${y.scope_name}).`),
        y.reference ? chart(hist, res ? res.forecast : [], y.ref_unit || "", y.ref_label) : null,
        y.reference ? h("p", { class: "sub", style: "margin:8px 0 0" }, "The solid line is the series as held; the dashed line its forecast; the shaded band the 95% interval (from the backtest's errors at each horizon).") : null),
      y.backtest ? h("div", { class: "card" }, h("h2", { title: "The backtest against the baseline (the naive forecast)" }, "Tested on past prices, against “price stays as today”"), h("p", { class: "sub", style: "margin:6px 0 12px" }, p.rule), modelTable(y.backtest, p.models)) : null,
      !p.trained ? null : h("div", { class: "card" }, h("h2", {}, `${y.yarn}: the 12 months ahead` + (y.flat ? ` (${y.flat_label.toLowerCase()})` : "")), h("p", { class: "sub", style: "margin:6px 0 12px" }, y.today === null ? "In the series' own unit." : p.ref_rule),
        y.forecast.some(f => f.lo !== null && f.lo !== undefined)
          ? dataTable({ columns: ["Month", y.today === null ? unit : "Rs/kg", "95% low", "95% high", "Movement from this month"], rows: y.forecast.map(f => [ml(f.month), f.rate, f.lo, f.hi, f.ratio === null || f.ratio === undefined ? (f.why || "") : sgn((f.ratio - 1) * 100) + "%"]) }, { label: "The months ahead" })
          : dataTable({ columns: ["Month", y.today === null ? unit : "Rs/kg", "Movement from this month"], rows: y.forecast.map(f => [ml(f.month), f.rate, f.ratio === null || f.ratio === undefined ? (f.why || "") : y.flat ? "flat: today's rate" : sgn((f.ratio - 1) * 100) + "%"]) }, { label: "The months ahead" })),
      y.candidates && y.candidates.length ? h("details", { class: "card" }, h("summary", {}, "The series this yarn could rest on, and why this one"),
        dataTable({ columns: ["Series", "Why it is close", "Used", "Why not"], rows: y.candidates.map(c => [c.series, c.why, c.used ? "yes" : "", c.note]) }, { label: "Candidates" })) : null);
    };
    pick.addEventListener("change", show);
    const all = p.trained ? dataGrid({ columns: ["Yarn", "Fibre", "Scope", "Rests on", "Data through", "Used", "Today Rs/kg", "In 6 months", "In 12 months"],
      rows: yarns.map(y => [y.yarn, y.fibre, y.scope_name, y.ref_label || "no series", ml(y.data_through), y.flat ? y.flat_label : y.model_label, y.today, (y.forecast[5] || {}).rate ?? null, (y.forecast[11] || {}).rate ?? null]) },
      { id: "forecast-yarns", label: "Every yarn", unit: ["yarn", "yarns"], export: exp("Every yarn"), filter: true, onRow: r => { pick.value = r[0]; show(); pick.scrollIntoView({ block: "center" }); } })
      : dataGrid({ columns: ["Yarn", "Fibre", "Scope", "Rests on", "Today Rs/kg", "Months ahead"],
      rows: yarns.map(y => [y.yarn, y.fibre, y.scope_name, y.ref_label || "no series", y.today, "No forecast yet"]) },
      { id: "forecast-yarns-untrained", label: "Every yarn", unit: ["yarn", "yarns"], export: exp("Every yarn"), filter: true, onRow: r => { pick.value = r[0]; show(); pick.scrollIntoView({ block: "center" }); } });
    fill(body, h("div", { class: "card" }, h("div", { class: "field", style: "max-width:360px" }, h("label", { for: "yf-yarn" }, "Yarn"), pick)), detail,
      h("div", { class: "card" }, h("h2", {}, "Every yarn of the yarn master"), h("p", { class: "sub", style: "margin:6px 0 12px" }, "Click a row to see it above."), all));
    return show();
  }

  const stat = (lbl, val, sub) => h("div", { class: "card stat" }, h("div", { class: "lbl" }, lbl), h("div", { class: "val num" }, val), sub ? h("div", { class: "note" }, sub) : null);

  // ------------------------------------------------------------------ Data sources
  async function sourcesTab(body, ctx) {
    const d = await getJSON("/api/yarn-data");
    const review = h("div", { "aria-live": "polite" });
    const read = async (source, how) => {
      try { const r = await (await postJSON("/api/yarn-data/fetch", { source, how })).json(); toast("Reading in the background"); watch(r.fetch_id); } catch (e) { err(review, e); }
    };
    const watch = async id => {
      let f;
      try { f = await getJSON("/api/yarn-data/fetch/" + id); } catch (e) { return err(review, e); }
      if (f.status === "reading" && !f.stale) { fill(review, note(`Reading ${f.source_name}… ${f.progress || ""}`, "info")); setTimeout(() => { if (review.isConnected) watch(id); }, 2000); return; }
      showReview(f);
    };
    const showReview = f => {
      if (f.status === "failed" || f.stale) return fill(review, note(`Reading ${f.id} of ${f.source_name} ${f.stale ? "stopped" : "failed"}: ${f.error || ""}`, "err"));
      const acts = f.status === "review" && can("do:yarn_data") ? h("div", { class: "row-actions" },
        h("button", { class: "btn primary", type: "button", onclick: async () => { try { const r = await (await postJSON("/api/yarn-data/keep", { fetch_id: f.id })).json(); toast(`${r.kept} figures kept; ${r.replaced} replaced`); ctx.reload(); } catch (e) { toast(e.message, false); } } }, "Keep these figures"),
        h("button", { class: "btn", type: "button", onclick: async () => { try { await postJSON("/api/yarn-data/discard", { fetch_id: f.id }); toast("Discarded"); ctx.reload(); } catch (e) { toast(e.message, false); } } }, "Discard")) : null;
      fill(review, h("div", { class: "card" }, h("h2", {}, `Review: ${f.source_name} (reading ${f.id}, ${f.how})`),
        h("p", { class: "sub", style: "margin:6px 0 12px" }, `${f.status === "review" ? "Waiting for review" : "This reading was " + f.status}. ${f.points} monthly figures in ${f.series.length} series: ${f.counts.new} new, ${f.counts.changed} changed, ${f.counts.same} the same as held. ` +
          ((f.about && f.about.files) || []).map(x => `the copy saved${x.taken ? " on " + day(x.taken) : ""}`).join("; ")),
        dataGrid({ columns: ["Series", "Unit", "Months", "From", "Through", "New", "Changed", "Same", "Note"], rows: f.series.map(s => [s.label, s.unit, s.months, ml(s.first), ml(s.last), s.new, s.changed, s.same, s.note || ""]) }, { id: "forecast-read-series", label: "Series read", unit: ["series", "series"], export: exp("Series read") }),
        h("details", { style: "margin-top:12px" }, h("summary", {}, `The figures (first ${f.rows_shown}, changed first)`),
          dataGrid({ columns: ["Series", "Month", "Figure", "Held now", "State"], rows: f.rows.map(r => [r.label, r.month, r.value, r.held, r.state]) }, { id: "forecast-read-figures", label: "Figures read", unit: ["figure", "figures"], export: exp("Figures read"), filter: true })),
        acts));
      review.scrollIntoView({ block: "start" });
    };
    const cards = d.sources.map(s => h("div", { class: "card yf-src" },
      h("div", { class: "card-head" }, h("h2", {}, s.name), h("span", { class: "tag " + (s.on ? "ok" : "warn") }, s.on ? "On" : "Off")),
      h("p", { class: "sub", style: "margin:6px 0 0" }, s.what),
      s.on ? null : note(s.why_off),
      h("p", { class: "sub", style: "margin:8px 0 0" }, h("b", {}, "Terms: "), s.terms),
      h("p", { class: "sub", style: "margin:8px 0 0" }, h("b", {}, "Held: "), s.held.series ? `${s.held.series} series, ${fmt(s.held.points, 0)} monthly figures, ${ml(s.held.first)} to ${ml(s.held.last)}` : "nothing yet"),
      // the source's page as a named link, never a raw address of a file
      s.url ? h("p", { class: "sub yf-url", style: "margin:4px 0 0" }, h("a", { href: s.url, target: "_blank", rel: "noopener" }, SOURCE_LINK[s.id] || `${s.name.split(":")[0]}: its web page`)) : null,
      s.on && can("do:yarn_data") ? h("div", { class: "row-actions" }, s.local ? h("button", { class: "btn", type: "button", onclick: () => read(s.id, "web") }, "Read") :
        [h("button", { class: "btn", type: "button", onclick: () => read(s.id, "web") }, "Read from the web"),
          s.saved_copy.length ? h("button", { class: "btn", type: "button", onclick: () => read(s.id, "saved copy") }, `Read the saved copy (${day(s.saved_copy[0].taken)})`) : null]) : null));
    const fl = d.fetches.length ? dataGrid({ columns: ["Reading", "Source", "From", "State", "Asked", "By", "Note"], rows: d.fetches.map(f => [f.id, f.source_name, f.how, f.stale ? "stopped" : f.status, day(f.asked_at), f.asked_by, f.error || f.progress || ""]) },
      { id: "forecast-readings", label: "Readings", unit: ["reading", "readings"], export: exp("Readings lately"), onRow: r => watch(r[0]) }) : h("p", { class: "empty" }, "Nothing read yet.");
    fill(body, note("Each source is read on the server into a review table; nothing is kept until you keep it. Keeping works the forecast out again. A source that is off is not read, and what is kept from it is left out of the forecast.", "info"),
      h("div", { class: "grid g2 yf-grid" }, cards), h("div", { class: "card" }, h("h2", {}, "Readings lately"), h("p", { class: "sub", style: "margin:6px 0 12px" }, "Click a reading to see it."), fl), review);
  }

  // ------------------------------------------------------------------ Our mills' prices (and a price site's, typed)
  async function millsTab(body, ctx) {
    const [mills, site] = await Promise.all([getJSON("/api/yarn-data/prices?scope=mills"), getJSON("/api/yarn-data/prices?scope=site")]);
    const msg = h("div", { "aria-live": "polite" });
    const whose = h("select", { id: "ym-whose", "aria-label": "Whose prices" }, h("option", { value: "" }, "Our mills' prices"), mills.sites.map(s => h("option", { value: s }, "Price site: " + s)));
    const lines = h("tbody");
    const addLine = () => {
      const yarn = h("select", { "aria-label": "Yarn" }, mills.yarns.map(y => h("option", { value: y.key }, y.key)));
      const tr = h("tr", {}, h("td", {}, yarn), h("td", {}, h("input", { type: "month", "aria-label": "Month", max: new Date().toISOString().slice(0, 7) })),
        h("td", {}, h("input", { type: "number", min: "50", max: "5000", step: "any", class: "cell n", "aria-label": "Rs/kg" })),
        h("td", {}, h("input", { type: "text", class: "cell", "aria-label": "Mill", placeholder: "Mill" })), h("td", {}, h("input", { type: "checkbox", "aria-label": "Includes GST" })),
        h("td", {}, h("input", { type: "text", class: "cell", "aria-label": "Note" })), h("td", {}, h("button", { class: "icon-btn sm", type: "button", "aria-label": "Remove this line", onclick: () => tr.remove() }, "×")));
      lines.append(tr);
    };
    addLine();
    const form = can("do:edit_rates") ? h("div", { class: "card" }, h("h2", {}, "Add prices"),
      h("p", { class: "sub", style: "margin:6px 0 12px" }, "A yarn of the yarn master, the month, rupees a kilo, and the mill it is from. These feed the forecast of the fibres whose scope is \"Our mills' prices\" (or that price site), and today's should-cost of their yarns: the latest month's price becomes today's rate (the rate master itself is not changed)."),
      h("div", { class: "field", style: "max-width:320px" }, h("label", { for: "ym-whose" }, "Whose prices"), whose),
      h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Prices to add", style: "margin-top:12px" },
        h("table", { class: "edit" }, h("thead", {}, h("tr", {}, ["Yarn", "Month", "Rs/kg", "Mill", "GST", "Note", ""].map(c => h("th", { scope: "col" }, c)))), lines)), msg,
      h("div", { class: "row-actions" }, h("button", { class: "btn", type: "button", onclick: addLine }, "Add a line"),
        h("button", { class: "btn primary", type: "button", onclick: async () => {
          const rows = [...lines.rows].map(tr => { const i = tr.querySelectorAll("input,select"); return { yarn_key: i[0].value, month: i[1].value, rate: i[2].value, mill: i[3].value, gst: i[4].checked, note: i[5].value }; });
          try { const r = await (await postJSON("/api/yarn-data/prices", { scope: whose.value ? "site" : "mills", site: whose.value, rows })).json(); toast(`${r.added} prices added`); ctx.reload(); }
          catch (e) { err(msg, e); }
        } }, "Add"))) : null;
    const table = (d, title) => h("div", { class: "card" }, h("h2", {}, title), d.rows.length ? dataGrid({ columns: ["Yarn", "Month", "Rs/kg", d.scope === "site" ? "Site" : "Mill", "GST", "Note", "Entered", "Number"],
      rows: d.rows.map(r => [r.yarn_key, ml(r.month), r.rate, d.scope === "site" ? r.site : r.mill, r.gst ? "with GST" : "", r.note + (r.via !== "typed" ? ` (${r.via})` : ""), `${day(r.entered_at)} ${r.entered_by}`, r.id]) },
      { id: d.scope === "site" ? "forecast-site-prices" : "forecast-mill-prices", label: title, unit: ["price", "prices"], export: exp(title), hide: [7], filter: d.rows.length > 12, onRow: can("do:edit_rates") ? async r => { if (!(await confirmBox("Remove this price?", `Remove ${r[0]}, ${r[1]}, Rs ${r[2]}? It is kept, marked removed, and the forecast is worked out again.`, "Remove", { danger: true }))) return; try { await postJSON("/api/yarn-data/prices/remove", { id: r[7] }); toast("Removed"); ctx.reload(); } catch (e) { toast(e.message, false); } } : null })
      : h("p", { class: "empty" }, "None yet."), d.rows.length && can("do:edit_rates") ? h("p", { class: "sub", style: "margin:8px 0 0" }, "Click a row to remove it (it is kept, marked removed).") : null);
    fill(body, form, table(mills, "Our mills' prices"), table(site, "Price sites' data"),
      h("p", { class: "sub" }, "A price site's PDF or Excel comes in through Prices > Bring in prices: review the rows there, then \"Add as a price site's data\". A site's API is called there too, with its key typed on the screen for that one call (never kept, never through the chat)."));
  }

  // ------------------------------------------------------------------ the disagreement and backtest report
  async function reportTab(body) {
    let r;
    try { r = await getJSON("/api/forecast/report"); } catch (e) { return err(body, e); }
    const models = { seasonal_naive: "Seasonal naive", ar: "ARIMA(2,1,0)", gbm: "Gradient boosting" };
    fill(body, h("div", { class: "card" }, h("div", { class: "card-head" }, h("h2", {}, "Disagreement and backtest report"),
      h("button", { class: "btn", type: "button", onclick: async () => { try { await download(await api("/api/forecast/report/download"), "RightPrice yarn forecast backtest.xlsx"); } catch (e) { toast(e.message, false); } } }, "Download as Excel")),
      h("p", { class: "sub", style: "margin:6px 0 0" }, r.summary), h("p", { class: "sub", style: "margin:6px 0 0" }, r.rule)),
      h("div", { class: "card" }, h("h2", {}, "Which methods are good enough to use"), r.passing.length ? dataGrid({ columns: ["Series", "Method used", "Gain (points)", "95% interval"], rows: r.passing.map(p => [p.label, p.model, p.gain, `${sgn(p.ci[0])} to ${sgn(p.ci[1])}`]) }, { id: "forecast-passing", label: "Passing", unit: ["series", "series"], export: exp("Methods good enough to use") })
        : h("p", { class: "empty" }, "None: every series' forecast is \"price stays as today\".")),
      h("div", { class: "card" }, h("h2", {}, "Where a method and “price stays as today” disagree about the year ahead (5% or more)"),
        r.disagree.length ? dataGrid({ columns: ["Series", "Method", "Says in 12 months (%)", "Used", "Its gain (points)", "95% interval"], rows: r.disagree.map(x => [x.label, x.model_label, x.change_12m, x.used ? "yes" : "no: not clearly better", x.gain, x.ci ? `${sgn(x.ci[0])} to ${sgn(x.ci[1])}` : ""]) }, { id: "forecast-disagree", label: "Disagreements", unit: ["series", "series"], export: exp("Disagreements"), filter: r.disagree.length > 12 })
          : h("p", { class: "empty" }, "No method disagrees with “price stays as today” by 5% or more.")),
      h("div", { class: "card" }, h("h2", {}, "Every series: each method against “price stays as today”"),
        dataGrid({ columns: ["Series", "Unit", "Through", "Origins", "Typical error of “price stays as today”, %", ...Object.values(models).map(m => m + ": gain [95%]"), "Used"],
          rows: r.series.map(s => [s.label, s.unit, s.last, s.models.naive.origins, s.models.naive.mape, ...Object.keys(models).map(k => s.models[k].gain === null ? "" : `${sgn(s.models[k].gain)} [${sgn(s.models[k].ci[0])}, ${sgn(s.models[k].ci[1])}]`), s.chosen === "naive" ? "Price stays as today" : s.chosen_label]) },
          { id: "forecast-series", ids: ["series", "unit", "through", "origins", "naive-error", ...Object.keys(models).map(k => "gain-" + k), "used"], label: "Every series", unit: ["series", "series"], export: exp("Every series"), filter: true })));
  }

  // ------------------------------------------------------------------ Settings
  async function settingsTab(body, ctx) {
    const s = await getJSON("/api/yarn-data/settings");
    const edit = can("do:yarn_data"), msg = h("div", { "aria-live": "polite" });
    const send = async payload => { try { const r = await (await postJSON("/api/yarn-data/settings", payload)).json(); toast(r.changed.length ? r.changed.join("; ") : "Nothing changed"); ctx.reload(); } catch (e) { err(msg, e); } };
    const srcRows = s.sources.map(x => h("tr", {}, h("td", {}, h("label", { class: "yf-switch" }, h("input", { type: "checkbox", checked: x.on || null, disabled: !edit || null, "aria-label": x.name + " on",
      onchange: async e => { const box = e.target; if (box.checked && !x.default_on && !(await confirmBox("Turn this source on?", x.why_off + "\n\nTurn it on?", "Turn it on"))) { box.checked = false; return; } send({ sources: { [x.id]: box.checked } }); } }), " ", x.on ? "On" : "Off")),
      h("td", {}, h("b", {}, x.name), h("div", { class: "sub", style: "margin:2px 0 0" }, x.on ? x.terms : x.why_off))));
    const siteOpts = s.sites.map(x => x.name);
    const fibreRows = s.fibres.map(f => {
      const sel = h("select", { "aria-label": `Scope for ${f.fibre}`, disabled: !edit || null }, s.scopes.map(x => h("option", { value: x.scope, selected: x.scope === f.scope || null }, `${x.scope}. ${x.name}`)));
      const site = h("select", { "aria-label": `Price site for ${f.fibre}`, disabled: !edit || null, hidden: f.scope !== 2 || null }, h("option", { value: "" }, "Choose a site"), siteOpts.map(n => h("option", { value: n, selected: n === f.site || null }, n)));
      const go = async () => {
        site.hidden = Number(sel.value) !== 2;
        if (Number(sel.value) === 2 && !site.value) return;
        if (!(await confirmBox("Change the scope?", `Change ${f.fibre} to scope ${sel.value}? Today's should-cost of its yarns follows the scope where it holds a price in rupees a kilo, for everyone; Right cost is worked out again.`, "Change it"))) { sel.value = f.scope; site.hidden = f.scope !== 2; return; }
        send({ fibres: { [f.fibre]: { scope: Number(sel.value), site: site.value } } });
      };
      sel.addEventListener("change", go); site.addEventListener("change", go);
      return h("tr", {}, h("td", {}, f.fibre), h("td", {}, sel, " ", site), h("td", { class: "sub" }, f.scope === f.default ? "the default" : `default: ${f.default}`));
    });
    const sites = h("tbody");
    const siteLine = x => sites.append(h("tr", {}, ["name", "address", "api_url", "header_name"].map(k => h("td", {}, h("input", { type: "text", class: "cell", value: x[k] || "", "aria-label": k, disabled: !edit || null }))),
      edit ? h("td", {}, h("button", { class: "icon-btn sm", type: "button", "aria-label": "Remove this site", onclick: e => e.target.closest("tr").remove() }, "×")) : null));
    s.sites.forEach(siteLine);
    const fibreName = h("input", { type: "text", id: "yf-add-fibre", placeholder: "e.g. nylon", "aria-label": "A fibre to add" });
    fill(body, note(s.note, "info"), msg,
      h("div", { class: "card" }, h("h2", {}, "Sources"), h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Sources" }, h("table", { class: "yf-wrap" }, h("tbody", {}, srcRows)))),
      h("div", { class: "card" }, h("h2", {}, "Where the forecast takes a yarn price, per fibre"),
        h("p", { class: "sub", style: "margin:6px 0 12px" }, s.scopes.map(x => `${x.scope}. ${x.name}: ${x.what}.`).join(" ")),
        h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Fibres" }, h("table", {}, h("thead", {}, h("tr", {}, ["Fibre", "Scope", ""].map(c => h("th", { scope: "col" }, c)))), h("tbody", {}, fibreRows))),
        edit ? h("div", { class: "row-actions" }, h("div", { class: "field", style: "max-width:240px" }, h("label", { for: "yf-add-fibre" }, "Add a fibre"), fibreName),
          h("button", { class: "btn", type: "button", style: "align-self:end", onclick: () => send({ add_fibre: fibreName.value }) }, "Add")) : null),
      spinnerCard(s, edit, send),
      h("div", { class: "card" }, h("h2", {}, "Today's yarn rates from the scope"),
        h("p", { class: "sub", style: "margin:6px 0 12px" }, "The yarns today's should-cost takes from their fibre's scope instead of the rate master (the rate master itself is not changed). Every other yarn is on the rate master's rate."),
        s.today.length ? dataGrid({ columns: ["Yarn", "Rs/kg", "Month", "From"], rows: s.today.map(t => [t.yarn, t.rate === null ? "rate master's rate" : t.rate, ml(t.month), t.basis || t.note]) }, { id: "forecast-scope-rates", label: "Today's yarn rates from the scope", unit: ["yarn", "yarns"], export: exp("Today's yarn rates from the scope") })
          : h("p", { class: "empty" }, "None: every yarn is on the rate master's rate.")),
      h("div", { class: "card" }, h("h2", {}, "Price sites"), h("p", { class: "sub", style: "margin:6px 0 12px" }, "A site's name, its address, and if you subscribe, its API's address and the header its key goes in. The key itself is never kept: type it on Bring in prices each time you call the API."),
        h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Price sites" }, h("table", { class: "edit" }, h("thead", {}, h("tr", {}, ["Name", "Address", "API address", "Key header", ""].map(c => h("th", { scope: "col" }, c)))), sites)),
        edit ? h("div", { class: "row-actions" }, h("button", { class: "btn", type: "button", onclick: () => siteLine({}) }, "Add a site"),
          h("button", { class: "btn primary", type: "button", onclick: () => send({ sites: [...sites.rows].map(tr => { const i = tr.querySelectorAll("input"); return { name: i[0].value, address: i[1].value, api_url: i[2].value, header_name: i[3].value }; }).filter(x => x.name.trim()) }) }, "Save the sites")) : null),
      h("details", { class: "card" }, h("summary", {}, "Changes made"), s.log.length ? dataGrid({ columns: ["When", "Who", "Setting", "Now"], rows: s.log.map(l => [day(l.at), l.by, l.name, JSON.stringify(l.new)]) }, { id: "forecast-changes", label: "Changes", unit: ["change", "changes"], export: exp("Changes made") }) : h("p", { class: "empty" }, "None yet.")));
  }

  // the spinner whose semi-combed cotton series the cotton yarns' forecasts rest on: kept as chosen, changed only here
  function spinnerCard(s, edit, send) {
    const cs = s.cotton_spinner;
    if (!cs || !cs.choices.length) return null;
    const up = x => x.replace(/_/g, " ").toUpperCase();
    const sel = h("select", { id: "yf-spinner", "aria-label": "Spinner for the cotton forecasts", disabled: !edit || null },
      cs.choices.map(x => h("option", { value: x, selected: x === cs.chosen || null }, up(x) + (x === cs.data_pick ? " (most counts in the data)" : ""))));
    sel.addEventListener("change", () => send({ cotton_spinner: sel.value }));
    return h("div", { class: "card" }, h("h2", {}, "Spinner for the cotton forecasts"),
      h("p", { class: "sub", style: "margin:6px 0 12px" }, "The semi-combed cotton series of the market file the cotton yarns' forecasts rest on. It stays as chosen when new data is kept."),
      cs.words ? h("div", { class: "notice warn", role: "status" }, cs.words) : null, h("label", { for: "yf-spinner" }, "Spinner "), sel);
  }

  // ------------------------------------------------------------------ Budget
  RP.page("budget", { title: "Budget", section: "Prices" }, async (arg, ctx) => {
    const c = await getJSON("/api/budget/choices");
    const month = h("select", { id: "bg-month" }, c.months.map((m, i) => h("option", { value: m.month, selected: i === 5 || null }, m.label)));
    const prev = h("select", { id: "bg-prev" }, c.previous.map((m, i) => h("option", { value: m.month, selected: i === 11 || null }, m.label)));
    const codes = h("textarea", { id: "bg-codes", rows: "3", placeholder: "Fabric codes of Right cost, separated by commas or lines" });
    const group = h("select", { id: "bg-group" }, h("option", { value: "" }, "None"), c.groups.map(g => h("option", { value: g.code }, `${g.code} ${g.name ? "· " + g.name.slice(0, 60) : ""} (${g.fabrics})`)));
    const list = h("select", { id: "bg-list", multiple: true, size: "4" }, c.list_rows.map(r => h("option", { value: r.id }, `${r.code} · ${r.supplier || ""}`)));
    const out = h("div", { "aria-live": "polite" });
    if (arg) codes.value = decodeURIComponent(arg);
    // the months shown are always the ones chosen: a change of either worked out again once a result is shown
    for (const sel of [month, prev]) sel.addEventListener("change", () => { if (out.childElementCount) run(); });
    const run = async () => {
      // nothing chosen: said here, not sent to the server to be refused
      if (!codes.value.trim() && !group.value && !list.selectedOptions.length) return fill(out, h("div", { class: "notice warn", role: "alert" }, "Choose the fabrics first: type fabric codes, pick a Fab group, or tick rows of the fabric list."));
      fill(out, h("p", { class: "empty" }, "Working it out…"));
      try {
        const r = await (await postJSON("/api/budget", { month: month.value, previous: prev.value, codes: codes.value.split(/[\s,;]+/).filter(Boolean), group: group.value, list_ids: [...list.selectedOptions].map(o => o.value) })).json();
        const t = r.total;
        const pctTag = v => v === null || v === undefined ? "—" : h("span", { class: "tag " + (v > 0.05 ? "down" : v < -0.05 ? "up" : "flat") }, sgn(v) + "%");
        const none = !!r.no_forecast, allFlat = !none && r.rows.length && t.flat === r.rows.length;
        fill(out, none ? h("div", { class: "card yf-empty", role: "status" }, h("h2", {}, r.no_forecast.replace(": ", " — ")),
            h("p", { style: "margin:6px 0 0" }, `So there is no predicted cost for ${r.month_label}: only the previous month and today's are worked out. ` + (can("do:yarn_data") ? "Work out the forecast on Prices > Yarn forecast." : "An admin works it out on Prices > Yarn forecast."))) : null,
          h("div", { class: "grid g4" }, stat(`Previous (${r.previous_label})`, t.previous === null ? "—" : rs(t.previous), t.previous_is_today ? "the same as today's: no dated yarn rate of that month" : "per metre, " + r.weighted),
          stat("Current (today's rates)", t.current === null ? "—" : rs(t.current), t.previous_is_today ? "today's rates; the previous month could not be told apart" : t.from_previous_pct === null || t.from_previous_pct === undefined ? "" : `${sgn(t.from_previous_pct)}% from ${r.previous_label}`),
          stat(`Predicted (${r.month_label})`, none || t.predicted === null ? "—" : rs(t.predicted), none ? "No forecast yet" : allFlat ? r.flat_label : t.change_pct === undefined ? "" : `${sgn(t.change_pct)}% from today, all of it yarn` + (t.flat ? `; ${t.flat} of ${r.rows.length} flat` : "")),
          stat("With the mill cost sheets", t.with_sheets ? rs(t.with_sheets) : "—", t.with_sheets ? `${sgn(t.with_sheets_pct)}% from today` : !(r.sheets && r.sheets.length) ? "no mill cost sheet changes a mill cost input" : none ? "no forecast yet: this figure is the month ahead's, with the mill cost sheets' inputs" : "no mill input changed")),
          r.previous_note ? h("div", { class: "notice warn", role: "note" }, h("b", {}, `${r.previous_label}: `), r.previous_note + ". Add dated yarn rates (Prices > Yarn prices) or keep a price series reaching back to it to tell the two apart.") : null,
          !none && t.flat ? h("div", { class: "notice warn", role: "note" }, h("b", {}, `${r.flat_label}: `), allFlat ? `no model beat "price stays as today" for the yarns of these fabrics, so the predicted cost is today's cost. It is not a prediction that prices will hold.` : `${t.flat} of these ${r.rows.length} fabrics rest only on yarns for which no model beat "price stays as today"; their predicted cost is today's (marked flat in the table).`) : null,
          note(r.note, "info"), note(r.sheets_note, "info"),
          h("div", { class: "card" }, h("h2", {}, `${r.rows.length} fabrics`),
            none ? dataGrid({ columns: ["Code", "Source", "Supplier", "Warp", "Weft", "Metres", `Previous (${r.previous_label})`, "Current", "Change from previous %"],
              rows: r.rows.map(x => [x.code, x.source, x.supplier, x.warp, x.weft, x.metres, x.previous, x.current, x.previous_is_today ? "the same: no dated rate" : x.from_previous_pct]) }, { id: none ? "budget-untrained" : "budget", label: "Budget", unit: ["fabric", "fabrics"], export: exp("Budget"), filter: r.rows.length > 12, onRow: row => { const x = r.rows.find(y => y.code === row[0]); if (x) fill(rests, restsOn(x, r)); rests.scrollIntoView({ block: "nearest" }); } }) :
            dataGrid({ columns: ["Code", "Source", "Supplier", "Warp", "Weft", "Metres", `Previous (${r.previous_label})`, "Current", `Predicted (${r.month_label})`, "Change %", "Of which yarn Rs/m", "With mill cost sheets", "Its change %"],
              rows: r.rows.map(x => [x.code, x.source, x.supplier, x.warp, x.weft, x.metres, x.previous, x.current, x.flat ? `${fmt(x.predicted, 2)} (flat)` : x.predicted, x.change_pct, x.yarn_part, x.with_sheets ?? null, x.with_sheets_pct ?? null]) },
              { id: none ? "budget-untrained" : "budget", label: "Budget", unit: ["fabric", "fabrics"], export: exp("Budget"), filter: r.rows.length > 12, onRow: row => { const x = r.rows.find(y => y.code === row[0]); if (x) fill(rests, restsOn(x, r)); rests.scrollIntoView({ block: "nearest" }); } }),
            h("p", { class: "sub", style: "margin:8px 0 0" }, "Click a fabric to see the yarn prices each of its figures rests on."), rests),
          r.skipped.length ? h("details", { class: "card" }, h("summary", {}, `${r.skipped.length} not costed`), dataGrid({ columns: ["Code", "Why"], rows: r.skipped.map(s => [s.code, s.why]) }, { id: "budget-not-costed", label: "Not costed", unit: ["fabric", "fabrics"], export: exp("Not costed") })) : null);
        if (r.rows[0]) fill(rests, restsOn(r.rows[0], r));
      } catch (e) { err(out, e); }
    };
    const rests = h("div", { class: "yf-rests" });
    const restsOn = (x, r) => h("div", { class: "notice info" }, h("b", {}, `${x.code}: what each figure rests on`),
      [["previous", `Previous (${r.previous_label})`], ["current", "Current"], ["predicted", `Predicted (${r.month_label})`]].map(([k, lbl]) => h("div", { style: "margin-top:6px" }, h("b", {}, lbl + ": "), x.rests_on[k].join("; "))));
    return [...pageHead("Budget", "What a fabric, or a set of fabrics, would cost on last month's, today's and a coming month's yarn prices.",
        "A fabric or a set of fabrics on a previous month's yarn prices, today's, and a month ahead's from the yarn forecast; and with the latest mill cost sheets' inputs. Every figure says which yarn prices it rests on."),
      h("div", { class: "card" }, h("div", { class: "fields bg-fields" },
        h("div", { class: "field wide" }, h("label", { for: "bg-codes" }, "Fabric codes (Right cost rows)"), codes),
        h("div", { class: "field" }, h("label", { for: "bg-group" }, "or a Fab group"), group),
        h("div", { class: "field" }, h("label", { for: "bg-list" }, "or rows of the fabric list"), list),
        h("div", { class: "field" }, h("label", { for: "bg-month" }, "Month ahead"), month),
        h("div", { class: "field" }, h("label", { for: "bg-prev" }, "Previous month"), prev)),
        h("div", { class: "row-actions" }, h("button", { class: "btn primary", type: "button", onclick: run }, "Work out"))), out];
  });

  // ------------------------------------------------------------------ Bring in prices: the reviewed rows as a price site's data
  async function siteFromIntake(rows, source, box) {
    let meta, s;
    try { [meta, s] = await Promise.all([getJSON("/api/meta"), getJSON("/api/yarn-data/settings")]); } catch (e) { return err(box, e); }
    if (!s.sites.length) return fill(box, note("Add the price site first: Prices > Yarn forecast > Settings > Price sites.", "err"));
    const items = rows.filter(r => r[2] && r[3] !== null && r[3] !== "");
    if (!items.length) return fill(box, note("No row has a count and a rate to add.", "err"));
    const site = h("select", { "aria-label": "Price site" }, s.sites.map(x => h("option", { value: x.name }, x.name)));
    const month = h("input", { type: "month", "aria-label": "Month of these prices", max: new Date().toISOString().slice(0, 7) });
    const norm = v => String(v || "").toLowerCase().replace(/[^a-z0-9/]/g, "");
    const lines = items.map((r, i) => {
      const sel = h("select", { "aria-label": `Yarn for row ${i + 1}` }, h("option", { value: "" }, "Leave out"), meta.yarns.map(y => h("option", { value: y.key }, y.key)));
      sel.value = (meta.yarns.find(y => norm(y.key) === norm(`${r[1] || ""} ${r[2] || ""}`)) || {}).key || "";
      return { r, sel };
    });
    const msg = h("div");
    fill(box, h("div", { class: "card" }, h("h3", {}, "Add as a price site's data"),
      h("div", { class: "fields" }, h("div", { class: "field" }, h("label", {}, "Price site"), site), h("div", { class: "field" }, h("label", {}, "Month (rows without a date)"), month)),
      h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Rows" }, h("table", {}, h("tbody", {}, lines.map(l => h("tr", {}, h("td", {}, `${l.r[1] || ""} ${l.r[2]}`), h("td", { class: "n" }, String(l.r[3])), h("td", {}, l.r[0] || ""), h("td", {}, l.sel)))))), msg,
      h("div", { class: "row-actions" }, h("button", { class: "btn primary", type: "button", onclick: async () => {
        const out = lines.filter(l => l.sel.value).map(l => ({ yarn_key: l.sel.value, month: (l.r[0] || "").slice(0, 7) || month.value, rate: l.r[4] && l.r[4] !== l.r[3] ? (Number(l.r[3]) + Number(l.r[4])) / 2 : Number(l.r[3]), note: source || "" }));
        try { const r = await (await postJSON("/api/yarn-data/prices", { scope: "site", site: site.value, rows: out, via: "brought in" })).json(); toast(`${r.added} prices added to ${site.value}'s data`); location.hash = "#forecast/mills"; }
        catch (e) { err(msg, e); }
      } }, "Add"))));
  }
  window.RPYarn = { siteFromIntake };
})();
