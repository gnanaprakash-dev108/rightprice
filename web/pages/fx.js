/* Market prices > Exchange rates > Exchange rates (FE-Market-FX, `#fx`). GP, 17 Dec 2026 ("Market prices like a trading app",
   picture 2): the whole width in two columns. Left: a tile each for USD and EUR (the last FBIL rate, its change and % against
   the working day before, green or red) and one line chart of both with 1M / 6M / 1Y / 5Y / All (the daily FBIL rates, the
   months' rates before the first of them). Right: the month table (Month, USD, change %, EUR, change %, Import lines): each
   month's rate in force, the one the purchases use (the average of its daily FBIL rates, or the rate paid where entered).
   Every rate with its source and who entered it, and the rates kept but not in force, folded under the table. The words
   behind the ⓘ. Rates are fetched (rules/fx_daily.py); Bring in exchange rates (FE-Market-FXIn) has the switches and upload. */
(function () {
  "use strict";
  const { $, h, fmt, day, when, getJSON, showTip, hideTip, dataTable, can, pctSigned } = RP.kit;
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const monthWords = ym => `${MON[+String(ym).slice(5, 7) - 1]} ${String(ym).slice(0, 4)}`;
  const CURS = ["USD", "EUR"];
  const sign = v => (v > 0 ? "+" : v < 0 ? "−" : "");
  const upDown = v => (v > 0 ? "fx-up" : v < 0 ? "fx-down" : "fx-flat");
  // "Entered by": the person's name in the cell, the address in its hover (GP, 13 Dec 2026), put in once the table is drawn
  const named = (table, list) => {
    const at = [...table.querySelectorAll("thead th")].findIndex(th => th.textContent === "Entered by");
    if (at >= 0) table.querySelectorAll("tbody tr").forEach((tr, i) => { const td = tr.children[at], r = list[i]; if (td && r) td.replaceChildren(RP.kit.byWho(r.entered_by, r.entered_by_name)); });
    return table;
  };

  RP.page("fx", { title: "Exchange rates", section: "Prices", v3: true }, async (arg, ctx) => {
    let d, dd;
    try { [d, dd] = await Promise.all([getJSON("/api/fx-rates"), getJSON("/api/fx-daily")]); }
    catch (e) { return [h("div", { class: "notice" }, e.message)]; }
    const held = d.rates.filter(r => r.in_force), kept = d.rates.filter(r => !r.in_force);
    ctx.info("Rupees per unit of each currency. USD and EUR are fetched every working day: FBIL's reference rate (the RBI reference rate), ECB's as a marked backup when FBIL cannot be read. Each month's rate, the one the import purchase lines are shown in rupees on, is the average of its daily FBIL rates; a rate paid, where entered, holds for its month.", d.rule);
    const last = dd.last_fetch;
    // the source and the last fetch: in the chart card's head, no line of its own above the page (GP, 17 Dec 2026, compact head)
    const line = h("span", { class: "fx-line sub" }, "FBIL reference rate" + (last ? ` · fetched ${when(last.at)}` : " · not fetched yet"));
    return [h("div", { class: "fx-page" },
      h("div", { class: "fx-cols" },
        h("div", { class: "fx-left" }, h("div", { class: "fx-tiles" }, CURS.map(c => tile(c, dd.latest[c], held))), chartCard(dd, held, line)),
        h("div", { class: "fx-right" }, monthCard(held, d.needed), detailsOf(held, kept))))];
  });

  // a currency's tile: the last daily rate (FBIL's; a backup's when it is the only one), its change and % 1D; else the month's
  function tile(cur, v, held) {
    const mine = held.filter(r => r.currency === cur).sort((a, b) => a.month < b.month ? -1 : 1).pop();
    const rate = v ? v.rate : mine ? +mine.rate : null;
    const note = v ? (v.source === "FBIL" ? "FBIL, " : "ECB backup, ") + day(v.day) : mine ? `${monthWords(mine.month)} average` : "no rate yet";
    const ch = v && v.change !== null && v.change !== undefined
      ? h("div", { class: "fx-ch " + upDown(v.change) }, `${sign(v.change)}${fmt(Math.abs(v.change), 2)} (${pctSigned(v.pct, 2)}) 1D`) : h("div", { class: "fx-ch fx-flat" }, "—");
    return h("div", { class: "card fx-tile", "data-fx": cur }, h("div", { class: "lbl" }, `${cur} in Rs`),
      h("div", { class: "fx-val num" }, rate === null ? "—" : "Rs " + fmt(rate, 2)), ch, h("div", { class: "sub fx-note" }, note));
  }

  // the chart's points: [{t (ms), USD, EUR}] daily from the first daily rate; the months' rates in force before it (mid-month)
  function points(dd, held) {
    const byDay = new Map();
    for (const r of dd.daily) { const o = byDay.get(r.day) || { t: Date.parse(r.day + "T00:00:00Z") }; o[r.currency] = r.rate; byDay.set(r.day, o); }
    const first = dd.daily.length ? dd.daily[0].day.slice(0, 7) : "9999-99";
    const byMonth = new Map();
    for (const r of held) {
      if (!CURS.includes(r.currency) || r.month >= first) continue;
      const o = byMonth.get(r.month) || { t: Date.parse(r.month + "-15T00:00:00Z"), month: true }; o[r.currency] = +r.rate; byMonth.set(r.month, o);
    }
    return [...byMonth.values(), ...byDay.values()].sort((a, b) => a.t - b.t);
  }

  function chartCard(dd, held, line) {
    const pts = points(dd, held);
    const box = h("div", { class: "chart fx-chart" });
    const RANGES = { "1M": 31, "6M": 183, "1Y": 366, "5Y": 1827, All: 1e6 };
    let range = "1Y";
    const draw = () => {
      if (!pts.length) { box.replaceChildren(h("p", { class: "empty" }, "No rate yet.")); return; }
      const end = pts[pts.length - 1].t, from = end - RANGES[range] * 864e5;
      box.replaceChildren(lineChart(pts.filter(p => p.t >= from)));
    };
    const chips = h("div", { class: "seg fx-range", role: "group", "aria-label": "Period" });
    for (const r of Object.keys(RANGES)) chips.append(h("button", { type: "button", "aria-pressed": String(r === range), onclick: e => { range = r; [...chips.children].forEach(b => b.setAttribute("aria-pressed", String(b === e.target))); draw(); } }, r));
    draw();
    return h("div", { class: "card fx-chart-card" }, h("div", { class: "card-head" }, h("div", { class: "fx-ch-t" }, h("h2", {}, "USD and EUR"), line), chips), box);
  }

  function lineChart(pts) {
    const W = 640, H = 300, m = { l: 48, r: 44, t: 12, b: 28 };
    const vals = pts.flatMap(p => CURS.map(c => p[c]).filter(v => v !== undefined));
    const x0 = pts[0].t, x1 = pts[pts.length - 1].t;
    const lo = Math.floor(Math.min(...vals) - 0.5), hi = Math.ceil(Math.max(...vals) + 0.5);
    const X = v => m.l + (v - x0) / ((x1 - x0) || 1) * (W - m.l - m.r), Y = v => m.t + (1 - (v - lo) / ((hi - lo) || 1)) * (H - m.t - m.b);
    let g = "";
    for (let i = 0; i <= 4; i++) { const v = lo + (hi - lo) * i / 4; g += `<line class="grid-line" x1="${m.l}" x2="${W - m.r}" y1="${Y(v).toFixed(1)}" y2="${Y(v).toFixed(1)}"/><text class="axis-text" x="${m.l - 6}" y="${(Y(v) + 4).toFixed(1)}" text-anchor="end">${fmt(v, 0)}</text>`; }
    const a = new Date(x0), b = new Date(x1);
    g += `<text class="axis-text" x="${m.l}" y="${H - 8}">${MON[a.getUTCMonth()]} ${a.getUTCFullYear()}</text><text class="axis-text" x="${W - m.r}" y="${H - 8}" text-anchor="end">${MON[b.getUTCMonth()]} ${b.getUTCFullYear()}</text>`;
    const paths = CURS.map((c, i) => {
      const mine = pts.filter(p => p[c] !== undefined);
      if (!mine.length) return "";
      const d = mine.map((p, j) => (j ? "L" : "M") + X(p.t).toFixed(1) + " " + Y(p[c]).toFixed(1)).join("");
      const lastP = mine[mine.length - 1];
      return `<path class="fx-l fx-l${i}" d="${d}"/>` + (mine.length === 1 ? `<circle class="fx-d${i}" r="3" cx="${X(lastP.t).toFixed(1)}" cy="${Y(lastP[c]).toFixed(1)}"/>` : "")
        + `<text class="fx-name fx-n${i}" x="${(X(lastP.t) + 6).toFixed(1)}" y="${(Y(lastP[c]) + 4).toFixed(1)}">${c}</text>`;
    }).join("");
    const el = h("div", { html: `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="USD and EUR in rupees over time">${g}${paths}<line class="cross" y1="${m.t}" y2="${H - m.b}" visibility="hidden"/><rect x="${m.l}" y="${m.t}" width="${W - m.l - m.r}" height="${H - m.t - m.b}" fill="transparent"/></svg>` }).firstChild;
    const cross = $(".cross", el), hit = $("rect", el);
    hit.addEventListener("mousemove", e => {
      const r = el.getBoundingClientRect(), t = x0 + ((e.clientX - r.left) / r.width * W - m.l) / (W - m.l - m.r) * (x1 - x0);
      let best = 0; for (let i = 1; i < pts.length; i++) if (Math.abs(pts[i].t - t) < Math.abs(pts[best].t - t)) best = i;
      const p = pts[best], cx = X(p.t);
      cross.setAttribute("x1", cx); cross.setAttribute("x2", cx); cross.setAttribute("visibility", "visible");
      const iso = new Date(p.t).toISOString().slice(0, 10);
      showTip(`<b>${p.month ? monthWords(iso.slice(0, 7)) + " average" : day(iso)}</b>` + CURS.filter(c => p[c] !== undefined).map(c => `${c} Rs ${fmt(p[c], 2)}`).join("<br>"), e.clientX, e.clientY);
    });
    hit.addEventListener("mouseleave", () => { cross.setAttribute("visibility", "hidden"); hideTip(); });
    return el;
  }

  // the month table: each month a USD or EUR rate is in force, or import lines need one; the newest first
  function monthCard(held, needed) {
    const rate = {}, lines = {};
    for (const r of held) if (CURS.includes(r.currency)) rate[r.currency + r.month] = +r.rate;
    for (const n of needed) lines[n.month] = (lines[n.month] || 0) + n.lines;
    const months = [...new Set([...held.filter(r => CURS.includes(r.currency)).map(r => r.month), ...needed.map(n => n.month)])].sort().reverse();
    const prevMonth = ym => { const y = +ym.slice(0, 4), mo = +ym.slice(5, 7); return mo === 1 ? `${y - 1}-12` : `${y}-${String(mo - 1).padStart(2, "0")}`; };
    const cells = (cur, ym) => {
      const v = rate[cur + ym], p = rate[cur + prevMonth(ym)];
      const pc = v !== undefined && p !== undefined ? Math.round((v / p - 1) * 10000) / 100 : null;     // to 0.01%: never "−0.00%"
      return [h("td", { class: "n" }, v === undefined ? "—" : fmt(v, 2)), h("td", { class: "n " + (pc === null ? "" : upDown(pc)) }, pc === null ? "—" : pctSigned(pc, 2))];
    };
    const body = months.map(ym => h("tr", {}, h("td", {}, monthWords(ym)), cells("USD", ym), cells("EUR", ym), h("td", { class: "n" }, lines[ym] ? fmt(lines[ym], 0) : "—")));
    return h("div", { class: "card fx-months" },
      months.length ? h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Exchange rates by month" },
        h("table", {}, h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Month"), h("th", { class: "n", scope: "col" }, "USD (Rs)"), h("th", { class: "n", scope: "col" }, "Change"),
          h("th", { class: "n", scope: "col" }, "EUR (Rs)"), h("th", { class: "n", scope: "col" }, "Change"), h("th", { class: "n", scope: "col", title: "Import purchase lines of the month, any currency" }, "Import lines"))), h("tbody", {}, body)))
        : h("p", { class: "empty" }, "No rate yet.", can("do:edit_rates") ? [" ", h("a", { href: "#fx-in" }, "Bring in exchange rates")] : null));
  }

  // every rate in force with its source and who entered it, and the rates kept but not in force: folded
  function detailsOf(held, kept) {
    return [held.length ? h("details", { class: "card fx-more" }, h("summary", {}, `Rates in force, with their source (${held.length})`),
      named(dataTable({ columns: ["Currency", "Month", "Rs per unit", "Source", "Note", "Entered by", "On"], rows: held.map(r => [r.currency, monthWords(r.month), r.rate, r.source, r.note, r.entered_by, day(r.entered_at)]) }, { label: "Rates in force" }), held)) : null,
    kept.length ? h("details", { class: "card fx-more" }, h("summary", {}, `Kept, not in force (${kept.length})`),
      named(dataTable({ columns: ["Currency", "Month", "Rs per unit", "Source", "Why", "Entered by", "On"], rows: kept.map(r => [r.currency, monthWords(r.month), r.rate, r.source, r.removed_why || "", r.entered_by, day(r.entered_at)]) }, { label: "Rates kept" }), kept)) : null];
  }
})();
