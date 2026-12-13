/* Market prices > Yarn prices > Yarn forecast and Market prices > Yarn prices > Yarn forecast > Fabric cost ahead (stage 6, GP's decision of 29 Nov 2026): yarn prices a year ahead, for
   budgeting, and fabric costs worked out from them. Every figure comes from the server (rules/forecast.py,
   rules/yarn_data.py); nothing is worked out here but the drawing. A forecast never changes a rate or a verdict; a fibre's scope that
   holds a price in rupees a kilo sets today's yarn rate (GP, 29 Nov 2026).
   Yarn forecast's chips (IA v3 part D3): Forecast (each yarn: its history and forecast with the interval, the model used,
   its backtest against the baseline, the series it rests on and through which month) · Fabric cost ahead (today's Budget
   page, web/pages/budget.js, drawn here as it is: #forecast/ahead; #budget opens it) · How well it predicted the past (on
   the page and as Excel) · Settings (the sources' switches, each fibre's scope, the price sites). Data sources and Our
   mills' prices moved to Bring in prices (web/pages/intake-yarn-data.js; #forecast/sources and /mills open them there).
   window.RPYarn.siteFromIntake adds Bring in prices' reviewed rows to a price site's data. */
(function () {
  "use strict";
  const { $, h, fill, fmt, rs, day, getJSON, postJSON, api, download, toast, dataTable, dataGrid, can, showTip, hideTip } = RP.kit;
  const { exp, sgn, err, note, stat, wv, btn, pick: waPick } = RP_FC;          // the helpers Budget uses too (web/pages/forecast-shared.js)
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const ml = m => m ? `${MON[Number(m.slice(5, 7)) - 1]} ${m.slice(0, 4)}` : "—";
  const esc = t => String(t ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const TABS = [["forecast", "Forecast"], ["ahead", "Fabric cost ahead"], ["report", "How well it predicted the past"], ["settings", "Settings"]];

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

  const modelTable = (models, labels) => dataTable({ columns: ["Forecasting method", "Typical error over 12 months, %", "Better than “price stays as today” by (points)", "95% interval of that", "Months tested"],
    rows: Object.entries(models || {}).map(([k, v]) => [labels[k] || k, v.mape, k === "naive" ? "the comparison" : v.fitted === 0 ? "could not be fitted" : v.gain, k === "naive" || !v.ci ? "" : `${sgn(v.ci[0])} to ${sgn(v.ci[1])}`, v.origins]) }, { label: "Tested on past prices", titles: { "Typical error over 12 months, %": "MAPE: mean absolute percentage error of the forecasts made 12 months ahead in the backtest", "Better than “price stays as today” by (points)": "Gain over the baseline (the naive forecast), in points of MAPE" } });

  // ------------------------------------------------------------------ Yarn forecast
  RP.page("forecast", { title: "Yarn forecast", section: "Prices", v3: true }, async (arg, ctx) => {
    const [first, ...more] = String(arg || "").split("/");
    const tab = TABS.some(t => t[0] === first) ? first : "forecast";
    // the new look (13 Dec 2026): the second level as Purchases' chips (Order · Order group) under the area's one tab row
    const chips = RP.kit.chipRow(h("div", { class: "yf-chiprow", role: "tablist", "aria-label": "Yarn forecast" }, TABS.map(([id, label]) =>
      h("a", { class: "chip yf-chip" + (id === tab ? " on" : ""), role: "tab", href: "#forecast" + (id === "forecast" ? "" : "/" + id), "aria-selected": String(id === tab) }, label))));          // one row sliding sideways on a phone (FE-Kit)
    // Fabric cost ahead: the Budget page (FE-Market-CostAhead) as it is, under these chips
    if (tab === "ahead") return [h("div", { class: "yf-page" }, h("div", { class: "yf-chips" }, chips), ...await RP.pages.budget.render(more.join("/"), ctx))];
    const p = await getJSON("/api/forecast");
    const st = p.status;
    const head = h("div", { class: "card yf-head" },
      h("div", { class: "yf-headrow" },
        h("div", {}, p.run ? h("b", {}, `Forecast worked out (run ${p.run.id}): ${day(p.run.finished_at)}, data through ${ml(p.run.data_through)}`) : h("b", {}, "Not worked out yet"),
          h("div", { class: "sub", style: "margin:4px 0 0" }, st.training ? "A training is running in the background; this page shows the last one until it ends."
            : st.out_of_date ? "The data has changed since the forecast was worked out; it is worked out again when data is kept." : p.run ? [`Why: ${p.run.why}`, p.run.asked_by ? [", ", RP.kit.byWho(p.run.asked_by, p.run.asked_by_name)] : "", "."] : "Read and keep a source on Bring in prices > Data sources: the forecast is then worked out by itself.")),
        can("do:yarn_data") && (p.trained || st.training) ? btn(st.training ? "Working it out…" : p.trained ? "Work it out again" : "Work out the forecast", { disabled: st.training || null, onclick: async () => {
          try { await postJSON("/api/forecast/train", {}); toast("Working out the forecast in the background"); ctx.reload(); } catch (e) { toast(e.message, false); }
        } }) : null),
      st.runs.some(r => r.status === "failed") && st.runs[0].status === "failed" ? note(`The last working-out failed: ${st.runs[0].error || "it stopped"}`, "err") : null);
    if (st.training) {         // the training runs in the background: ask how it is going, and draw the page again once it ends
      const poll = async () => {
        if (!(ctx.root && ctx.root.isConnected && location.hash.startsWith("#forecast"))) return;
        try { if (!(await getJSON("/api/forecast/status")).training) return ctx.reload(); } catch (e) { /* asked again */ }
        setTimeout(poll, 5000);
      };
      setTimeout(poll, 5000);
    }
    const body = h("div", { class: "yf-body" });
    // look v2 (10 Dec 2026): the tab's explanations go behind the ⓘ too, after the page's own (one line at most on the page)
    const infoMore = p.trained ? [] : [emptyWords()];
    const views = { forecast: () => forecastTab(p, body, infoMore), report: () => reportTab(body, infoMore), settings: () => settingsTab(body, ctx, infoMore) };
    try { await views[tab](); } catch (e) { err(body, e); }
    // no paragraph on the page: the method and the backtest's limits are behind the ⓘ beside the title (CLAUDE.md rule 5)
    ctx.info("Yarn prices a year ahead, for budgeting. A forecast never changes a rate or a verdict.",
      "Each yarn's history and forecast with its interval, the method used, how it did on past prices against \"price stays as today\", and the data it rests on.", p.note, ...(Array.isArray(p.caveats) ? p.caveats : [p.caveats]), ...infoMore);
    return [h("div", { class: "yf-page" }, h("div", { class: "yf-chips" }, chips),
      p.trained ? null : emptyState(p, st, ctx),
      // the cotton forecasts' spinner is kept as chosen; the data picking another is said here, never switched by itself
      p.cotton_spinner && p.cotton_spinner.words ? h("div", { class: "notice warn", role: "status", id: "yf-spinner-note" }, p.cotton_spinner.words) : null, head, body)];
  });

  // no training yet: say so plainly, and show no figure ahead (a flat line shown as a prediction misled: UI review, 30 Nov 2026)
  function emptyState(p, st, ctx) {
    return h("div", { class: "card yf-empty", role: "status" }, h("h2", {}, "No forecast yet — the forecast has not been worked out"),
      can("do:yarn_data") ? h("div", { class: "row-actions" }, btn(st.training ? "Working it out…" : "Work out the forecast", { disabled: st.training || null, onclick: async () => {
        try { await postJSON("/api/forecast/train", {}); toast("Working out the forecast in the background"); ctx.reload(); } catch (e) { toast(e.message, false); }
      } }, "primary")) : null);
  }
  // what the empty state says, behind the ⓘ (look v2: no paragraph on the page)
  const emptyWords = () => "Nothing on this page is a prediction yet: the months ahead are left blank until the forecast has been worked out. Today's rates are shown as they are. " +
    (can("do:yarn_data") ? "Work out the forecast now (it runs in the background), or read and keep a source on Bring in prices > Data sources, which starts it by itself." : "An admin works it out (or keeps a source on Bring in prices > Data sources, which starts it).");
  const ahead = (p, y, f) => !p.trained ? "—" : f && f.rate !== null && f.rate !== undefined ? (y.today === null ? fmt(f.rate, 0) : rs(f.rate)) : "—";
  // the live review (13 Dec 2026): "No better than today's price: shown flat" said once, as the card's heading; a tile says its
  // month and "flat: today's rate", so its figure is never read as a prediction
  const aheadSub = (p, y, f) => !p.trained ? "No forecast yet" : f && (f.rate === null || f.rate === undefined) && f.why ? `${ml(f.month)}: ${f.why}`
    : y.flat ? `${f && f.month ? ml(f.month) + ", " : ""}flat: today's rate` : ml((f || {}).month);
  function forecastTab(p, body, more) {
    const yarns = p.yarns;
    more.push("The chart: the solid line is the series as held; the dashed line its forecast; the shaded band the 95% interval (from the backtest's errors at each horizon).", p.rule, p.ref_rule);
    const pick = waPick({ id: "yf-yarn", "aria-label": "Yarn", label: "Yarn" }, yarns.map(y => [y.yarn, y.yarn]), (yarns[0] || {}).yarn);
    const detail = h("div");
    const show = async () => {
      const y = yarns.find(x => x.yarn === wv(pick)) || yarns[0];
      if (!y) return;
      let hist = [], res = null;
      if (y.reference) { try { const d = await getJSON("/api/forecast/series?key=" + encodeURIComponent(y.reference)); hist = d.history.slice(-84); res = d.result; } catch (e) { /* drawn without the history */ } }
      const unit = y.today === null ? (y.ref_unit || "") : "Rs/kg";
      fill(detail, h("div", { class: "grid g4" },
        stat("Today's rate", y.today === null ? (y.now_value ? fmt(y.now_value, 0) + " " + (y.ref_unit || "") : "—") : rs(y.today), y.today === null ? "the series' latest" : "the rate master: today's should-cost"),
        stat("In 6 months", ahead(p, y, y.forecast[5]), aheadSub(p, y, y.forecast[5])),
        stat("In 12 months", ahead(p, y, y.forecast[11]), aheadSub(p, y, y.forecast[11])),
        // no series: said once, in the tile ("Data through: No series"), and the line under the chart's heading names the scope only
        y.reference ? stat("Data through", ml(y.data_through), y.ref_source) : stat("Data through", "No series")),
      h("div", { class: "card" }, h("h2", {}, !p.trained ? p.no_forecast : y.flat ? y.flat_label : y.model_label),
        // flat: one plain line (the method's own words in its hover); else the method's words as before
        p.trained && y.flat ? h("p", { class: "sub yf-flat", title: y.why }, `No method was clearly better than "price stays as today" for ${y.yarn}, so its months ahead are today's rate. That is not a prediction that the price will hold.`)
          : h("p", { class: "sub yf-why" }, y.why),
        y.reference ? h("p", { class: "sub yf-rests-on" }, h("b", {}, "Rests on: "), `${y.ref_label} (${y.ref_unit}), ${y.ref_source}; ${y.reference_why}. Scope: ${y.scope_name}${y.site ? " (" + y.site + ")" : ""}.`)
          : h("p", { class: "sub yf-rests-on" }, `Scope: ${y.scope_name}${y.site ? " (" + y.site + ")" : ""}.`),
        y.reference ? chart(hist, res ? res.forecast : [], y.ref_unit || "", y.ref_label) : null),
      y.backtest ? h("div", { class: "card" }, h("h2", { title: "The backtest against the baseline (the naive forecast)" }, "Tested on past prices, against “price stays as today”"), modelTable(y.backtest, p.models)) : null,
      !p.trained ? null : h("div", { class: "card" }, h("h2", {}, `${y.yarn}: the 12 months ahead`), y.today === null ? h("p", { class: "sub", style: "margin:6px 0 12px" }, "In the series' own unit.") : null,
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
    fill(body, h("div", { class: "card" }, h("div", { class: "field yf-pick" }, h("label", { for: "yf-yarn" }, "Yarn"), pick)), detail,
      h("div", { class: "card" }, h("h2", {}, "Every yarn of the yarn master"), h("p", { class: "sub", style: "margin:6px 0 12px" }, "Click a row to see it above."), all));
    return show();
  }

  // ------------------------------------------------------------------ the disagreement and backtest report
  async function reportTab(body, more) {
    let r;
    try { r = await getJSON("/api/forecast/report"); } catch (e) { return err(body, e); }
    more.push(r.rule);
    const models = { seasonal_naive: "Seasonal naive", ar: "ARIMA(2,1,0)", gbm: "Gradient boosting" };
    fill(body, h("div", { class: "card" }, h("div", { class: "card-head" }, h("h2", {}, "Disagreement and backtest report"),
      btn("Download as Excel", { onclick: async () => { try { await download(await api("/api/forecast/report/download"), "RightPrice yarn forecast backtest.xlsx"); } catch (e) { toast(e.message, false); } } })),
      h("p", { class: "sub", style: "margin:6px 0 0" }, r.summary)),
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
  async function settingsTab(body, ctx, more) {
    const s = await getJSON("/api/yarn-data/settings");
    // the explanations behind the ⓘ (look v2): the settings' note, the scopes, today's rates from the scope, the price sites, the spinner
    more.push(s.note, s.scopes.map(x => `${x.scope}. ${x.name}: ${x.what}.`).join(" "),
      "Today's yarn rates from the scope: the yarns today's should-cost takes from their fibre's scope instead of the rate master (the rate master itself is not changed). Every other yarn is on the rate master's rate.",
      "Price sites: a site's name, its address, and if you subscribe, its API's address and the header its key goes in. The key itself is never kept: type it on Bring in prices each time you call the API.",
      s.cotton_spinner && s.cotton_spinner.choices.length ? "Spinner for the cotton forecasts: the semi-combed cotton series of the market file the cotton yarns' forecasts rest on. It stays as chosen when new data is kept." : null);
    const edit = can("do:yarn_data"), msg = h("div", { "aria-live": "polite" });
    const send = async payload => { try { const r = await (await postJSON("/api/yarn-data/settings", payload)).json(); toast(r.changed.length ? r.changed.join("; ") : "Nothing changed"); ctx.reload(); } catch (e) { err(msg, e); } };
    // a source's switch: Web Awesome's (13 Dec 2026), as before: turning on a source that is off by default asks first
    const srcRows = s.sources.map(x => h("tr", {}, h("td", {}, h("wa-switch", { class: "yf-switch", checked: x.on || null, disabled: !edit || null,
      onchange: async e => { const box = e.currentTarget; if (box.checked && !x.default_on && !(await confirmBox("Turn this source on?", x.why_off + "\n\nTurn it on?", "Turn it on"))) { box.checked = false; return; } send({ sources: { [x.id]: box.checked } }); } }, h("span", { class: "visually-hidden" }, x.name + ": "), x.on ? "On" : "Off")),
      h("td", {}, h("b", {}, x.name), h("div", { class: "sub", style: "margin:2px 0 0" }, x.on ? x.terms : x.why_off))));
    const siteOpts = s.sites.map(x => x.name);
    const fibreRows = s.fibres.map(f => {
      const sel = waPick({ class: "yf-scope", "aria-label": `Scope for ${f.fibre}`, label: `Scope for ${f.fibre}`, disabled: !edit || null }, s.scopes.map(x => [String(x.scope), `${x.scope}. ${x.name}`]), String(f.scope));
      const site = waPick({ class: "yf-site", "aria-label": `Price site for ${f.fibre}`, label: `Price site for ${f.fibre}`, placeholder: "Choose a site", disabled: !edit || null, hidden: f.scope !== 2 || null }, siteOpts.map(n => [n, n]), f.site);
      const go = async () => {
        site.hidden = Number(wv(sel)) !== 2;
        if (Number(wv(sel)) === 2 && !wv(site)) return;
        if (!(await confirmBox("Change the scope?", `Change ${f.fibre} to scope ${wv(sel)}? Today's should-cost of its yarns follows the scope where it holds a price in rupees a kilo, for everyone; Right cost is worked out again.`, "Change it"))) { sel.value = String(f.scope); site.hidden = f.scope !== 2; return; }
        send({ fibres: { [f.fibre]: { scope: Number(wv(sel)), site: wv(site) || "" } } });
      };
      sel.addEventListener("change", go); site.addEventListener("change", go);
      return h("tr", {}, h("td", {}, f.fibre), h("td", {}, sel, " ", site), h("td", { class: "sub" }, f.scope === f.default ? "the default" : `default: ${f.default}`));
    });
    const sites = h("tbody");
    const SITE_HEAD = { name: "Name", address: "Address", api_url: "API address", header_name: "Key header" };
    const siteLine = x => sites.append(h("tr", {}, ["name", "address", "api_url", "header_name"].map(k => h("td", { "data-label": SITE_HEAD[k] }, h("input", { type: "text", class: "cell", value: x[k] || "", "aria-label": k, disabled: !edit || null }))),
      edit ? h("td", {}, h("button", { class: "icon-btn sm", type: "button", "aria-label": "Remove this site", onclick: e => e.target.closest("tr").remove() }, "×")) : null));
    s.sites.forEach(siteLine);
    const fibreName = h("wa-input", { id: "yf-add-fibre", placeholder: "e.g. nylon", "aria-label": "A fibre to add", label: "Add a fibre" });
    fill(body, msg,
      h("div", { class: "card" }, h("h2", {}, "Sources"), h("div", { class: "table-wrap yf-plain", tabindex: "0", role: "region", "aria-label": "Sources" }, h("table", { class: "yf-wrap" }, h("tbody", {}, srcRows)))),
      h("div", { class: "card" }, h("div", { class: "card-head" }, h("h2", {}, "Where the forecast takes a yarn price, per fibre")),
        h("div", { class: "table-wrap yf-plain", tabindex: "0", role: "region", "aria-label": "Fibres" }, h("table", {}, h("thead", {}, h("tr", {}, ["Fibre", "Scope", ""].map(c => h("th", { scope: "col" }, c)))), h("tbody", {}, fibreRows))),
        edit ? h("div", { class: "row-actions yf-addfibre" }, h("div", { class: "field" }, h("label", { for: "yf-add-fibre" }, "Add a fibre"), fibreName),
          btn("Add", { onclick: () => send({ add_fibre: wv(fibreName) }) })) : null),
      spinnerCard(s, edit, send),
      h("div", { class: "card" }, h("div", { class: "card-head" }, h("h2", {}, "Today's yarn rates from the scope")),
        s.today.length ? dataGrid({ columns: ["Yarn", "Rs/kg", "Month", "From"], rows: s.today.map(t => [t.yarn, t.rate === null ? "rate master's rate" : t.rate, ml(t.month), t.basis || t.note]) }, { id: "forecast-scope-rates", label: "Today's yarn rates from the scope", unit: ["yarn", "yarns"], export: exp("Today's yarn rates from the scope") })
          : h("p", { class: "empty" }, "None: every yarn is on the rate master's rate.")),
      h("div", { class: "card" }, h("div", { class: "card-head" }, h("h2", {}, "Price sites")),
        h("div", { class: "table-wrap yf-plain", tabindex: "0", role: "region", "aria-label": "Price sites" }, h("table", { class: "edit" }, h("thead", {}, h("tr", {}, ["Name", "Address", "API address", "Key header", ""].map(c => h("th", { scope: "col" }, c)))), sites)),
        edit ? h("div", { class: "row-actions" }, btn("Add a site", { onclick: () => siteLine({}) }),
          btn("Save the sites", { onclick: () => send({ sites: [...sites.rows].map(tr => { const i = tr.querySelectorAll("input"); return { name: i[0].value, address: i[1].value, api_url: i[2].value, header_name: i[3].value }; }).filter(x => x.name.trim()) }) }, "primary")) : null),
      h("details", { class: "card" }, h("summary", {}, "Changes made"), s.log.length ? changesGrid(s.log) : h("p", { class: "empty" }, "None yet.")));
  }

  // the spinner whose semi-combed cotton series the cotton yarns' forecasts rest on: kept as chosen, changed only here
  function spinnerCard(s, edit, send) {
    const cs = s.cotton_spinner;
    if (!cs || !cs.choices.length) return null;
    const up = x => x.replace(/_/g, " ").toUpperCase();
    const sel = waPick({ id: "yf-spinner", "aria-label": "Spinner for the cotton forecasts", label: "Spinner", disabled: !edit || null },
      cs.choices.map(x => [x, up(x) + (x === cs.data_pick ? " (most counts in the data)" : "")]), cs.chosen);
    sel.addEventListener("change", () => send({ cotton_spinner: wv(sel) }));
    return h("div", { class: "card" }, h("div", { class: "card-head" }, h("h2", {}, "Spinner for the cotton forecasts")),
      cs.words ? h("div", { class: "notice warn", role: "status" }, cs.words) : null, h("div", { class: "field yf-pick" }, h("label", { for: "yf-spinner" }, "Spinner"), sel));
  }

  // the settings' changes made: dataGrid's table (the one table tool, the same id, export and columns), with who changed it by
  // name and the address in its hover (RP.kit.byWho; GP, 13 Dec 2026: names, not e-mails), which dataGrid's text cells cannot hold
  function changesGrid(log) {
    const who = l => l.by_name || l.by || "", now = l => JSON.stringify(l.new);
    const text = { c0: l => day(l.at), c1: who, c2: l => l.name, c3: now };
    const col = (i, head, more) => Object.assign({ id: "c" + i, at: i, head, num: false, pin: i === 0,
      value: l => text["c" + i](l) || null, sortBy: l => RP.kit.sortKey(text["c" + i](l)), cell: l => text["c" + i](l) || "" }, more);
    const cols = [col(0, "When"), col(1, "Who", { cell: l => RP.kit.byWho(l.by, l.by_name) }), col(2, "Setting"), col(3, "Now", { wide: true })];
    // a phone's card as dataGrid's: the columns shown (Columns… kept off it), each with its heading
    const card = (l, shown) => ({ title: day(l.at),
      sub: (shown || cols).filter(c => c.at > 0).map(c => text[c.id](l) ? `${c.head}: ${text[c.id](l)}` : null).filter(Boolean).join(" · "), figs: [] });
    return RP.grid({ id: "forecast-changes", label: "Changes", unit: ["change", "changes"], local: { rows: () => log }, export: exp("Changes made"),
      columns: cols, empty: () => "No row matches the filter.", card }).node();
  }

  // ------------------------------------------------------------------ Bring in prices: the reviewed rows as a price site's data
  async function siteFromIntake(rows, source, box) {
    let meta, s;
    try { [meta, s] = await Promise.all([getJSON("/api/meta"), getJSON("/api/yarn-data/settings")]); } catch (e) { return err(box, e); }
    if (!s.sites.length) return fill(box, note("Add the price site first: Market prices > Yarn prices > Yarn forecast > Settings > Price sites.", "err"));
    const items = rows.filter(r => r[2] && r[3] !== null && r[3] !== "");
    if (!items.length) return fill(box, note("No row has a count and a rate to add.", "err"));
    const site = waPick({ "aria-label": "Price site", label: "Price site" }, s.sites.map(x => [x.name, x.name]), s.sites[0].name);
    const month = h("input", { type: "month", "aria-label": "Month of these prices", max: RP.kit.todayIso().slice(0, 7) });
    const norm = v => String(v || "").toLowerCase().replace(/[^a-z0-9/]/g, "");
    const lines = items.map((r, i) => {
      const sel = h("select", { "aria-label": `Yarn for row ${i + 1}` }, h("option", { value: "" }, "Leave out"), meta.yarns.map(y => h("option", { value: y.key }, y.key)));
      sel.value = (meta.yarns.find(y => norm(y.key) === norm(`${r[1] || ""} ${r[2] || ""}`)) || {}).key || "";
      return { r, sel };
    });
    const msg = h("div");
    fill(box, h("div", { class: "yf-siteadd" }, h("h3", {}, "Add as a price site's data"),          // no card: it opens inside the review card
      h("div", { class: "fields" }, h("div", { class: "field" }, h("label", {}, "Price site"), site), h("div", { class: "field" }, h("label", {}, "Month (rows without a date)"), month)),
      h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Rows" }, h("table", {}, h("tbody", {}, lines.map(l => h("tr", {}, h("td", {}, `${l.r[1] || ""} ${l.r[2]}`), h("td", { class: "n" }, String(l.r[3])), h("td", {}, l.r[0] || ""), h("td", {}, l.sel)))))), msg,
      h("div", { class: "row-actions" }, btn("Add", { onclick: async () => {
        const out = lines.filter(l => l.sel.value).map(l => ({ yarn_key: l.sel.value, month: (l.r[0] || "").slice(0, 7) || month.value, rate: l.r[4] && l.r[4] !== l.r[3] ? (Number(l.r[3]) + Number(l.r[4])) / 2 : Number(l.r[3]), note: source || "" }));
        try { const r = await (await postJSON("/api/yarn-data/prices", { scope: "site", site: wv(site), rows: out, via: "brought in" })).json(); toast(`${r.added} prices added to ${wv(site)}'s data`); location.hash = "#intake/mills"; }
        catch (e) { err(msg, e); }
      } }, "primary"))));
  }
  window.RPYarn = { siteFromIntake };
})();
