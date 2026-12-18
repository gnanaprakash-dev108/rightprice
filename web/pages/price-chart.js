/* FE-Kit: the trading look's pieces (GP, 17 Dec 2026, "Market prices like a trading app", stage 3), one copy for every page
   that shows a price over time (Market prices › Dashboard, Cotton prices, the bell's Market today):
   - RP.priceChart(box, opts): one line chart with its area, drawn by uPlot 1.6.32 (MIT, copied into web/vendor/uplot-1.6.32/
     with its LICENSE; no mark or logo on the chart: GP, 18 Dec 2026, "Switch chart library" from TradingView's), loaded the
     first time a chart is drawn. Range buttons 1W 1M 3M 6M 1Y 5Y All; the line green when the range ends up, red when down,
     a dashed line at the range's first price, the last price in a tag on the right-hand scale; the crosshair on hover with
     its value; it follows its box's size; the line breaks across a gap of more than a month.
     opts: points [[ISO day, value]], range (default "1Y"), ranges, digits, onRange({range, first, last, change, pct, from}),
     onHover({day, value} or null). Returns { set(points), range(r), destroy() }.
   - RP.kit.sparkline(points, {w, h, pct}): the small line of a watchlist row (plain SVG), green up, red down; given pct (the %
     shown beside it, null for none) it takes that pill's colour, so a line and its % never disagree (grey only at 0.00% or none).
   - RP.kit.changePill(pct): today's % in a green, red or grey pill ("+0.18%", "−0.22%", "0.00%").
   - RP.kit.upDown(v): "up", "down" or "flat", for a figure's colour.
   The colours are FE-Kit's (--rp-green, --rp-red, --rp-line, --rp-text2); the look is web/pages/common.css's .rp-ranges,
   .rp-pill, .rp-spark. */
(function () {
  "use strict";
  const { h, pctSigned } = RP.kit;
  const LIB = "/vendor/uplot-1.6.32/uPlot.iife.min.js", LIB_CSS = "/vendor/uplot-1.6.32/uPlot.min.css";
  const RANGES = { "1W": 7, "1M": 31, "3M": 92, "6M": 183, "1Y": 366, "5Y": 1827, All: 1e6 };
  let asked = null;
  const needLib = () => asked || (asked = window.uPlot ? Promise.resolve(window.uPlot) : new Promise((ok, no) => {
    if (!document.querySelector(`link[href="${LIB_CSS}"]`)) document.head.append(h("link", { rel: "stylesheet", href: LIB_CSS }));
    const s = document.createElement("script");
    s.src = LIB; s.onload = () => ok(window.uPlot); s.onerror = () => { asked = null; no(new Error("The chart could not be loaded.")); };
    document.head.append(s);
  }));
  const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const upDown = v => (v > 0 ? "up" : v < 0 ? "down" : "flat");
  const DAY = 864e5, t = iso => Date.parse(String(iso).slice(0, 10) + "T00:00:00Z");
  const iso = sec => new Date(sec * 1000).toISOString().slice(0, 10);
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

  // the points of a range: those from its first day, and the one before it (a monthly line keeps a start in a short range)
  function inRange(points, range) {
    if (!points.length) return [];
    const from = t(points[points.length - 1][0]) - (RANGES[range] || 1e6) * DAY;
    let i = points.findIndex(p => t(p[0]) >= from);
    if (i < 0) i = points.length - 1;
    if (i > 0 && t(points[i][0]) > from) i -= 1;
    return points.slice(i);
  }
  function about(pts, range) {
    if (!pts.length) return { range, first: null, last: null, change: null, pct: null };
    const first = pts[0][1], last = pts[pts.length - 1][1], change = pts.length > 1 ? last - first : null;
    return { range, first, last, change, pct: change !== null && first ? change / first * 100 : null, from: pts[0][0], to: pts[pts.length - 1][0],
      low: Math.min(...pts.map(p => p[1])), high: Math.max(...pts.map(p => p[1])) };
  }

  // the line breaks across a gap of more than GAP days (a month with no price; the 13 Dec fix of the yarn charts): a blank
  // point in the gap, which uPlot leaves undrawn
  const GAP = 31;
  function columns(pts) {
    const xs = [], ys = [];
    pts.forEach((p, i) => {
      const x = t(p[0]) / 1000;
      if (i && x - xs[xs.length - 1] > GAP * 86400) { xs.push((x + xs[xs.length - 1]) / 2); ys.push(null); }
      xs.push(x); ys.push(p[1]);
    });
    return [xs, ys];
  }
  // the date words under the line: a day ("18 Dec") over a short span, a month ("Dec 26") over a long one
  const dateWords = (sec, span) => { const d = new Date(sec * 1000); return span > 200 * 86400 ? `${MONTHS[d.getUTCMonth()]} ${String(d.getUTCFullYear()).slice(2)}` : `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}`; };
  // the dates under the line: whole days (UTC midnights) a few days apart, or the first of the month a few months apart, about
  // one every 90 px
  function dateSplits(u, axis, lo, hi) {
    const want = Math.max(2, Math.floor(u.bbox.width / (devicePixelRatio || 1) / 90)), days = (hi - lo) / 86400, out = [];
    if (days / want <= 20) {
      const step = [1, 2, 3, 7, 14].find(k => days / k <= want) || 14, start = Math.ceil(lo / 86400) * 86400;
      for (let x = start; x <= hi; x += step * 86400) out.push(x);
      return out;
    }
    const months = days / 30.44, step = [1, 2, 3, 6, 12, 24, 60].find(k => months / k <= want) || 120, d = new Date(lo * 1000);
    let y = d.getUTCFullYear(), m = d.getUTCMonth() + (d.getUTCDate() > 1 ? 1 : 0);
    m = Math.ceil(m / step) * step;
    for (;;) { const x = Date.UTC(y + Math.floor(m / 12), m % 12, 1) / 1000; if (x > hi) break; if (x >= lo) out.push(x); m += step; }
    return out;
  }
  const num = (v, digits) => v === null || v === undefined ? "" : Number(v).toLocaleString("en-IN", { minimumFractionDigits: digits, maximumFractionDigits: digits });
  // every chart drawn: one whose box has left the page (another page drawn in its place) is destroyed at the next change
  // of page, so a page's teardown never leaves a chart behind
  const live = new Set();
  const sweep = () => { for (const c of [...live]) if (!c.box.isConnected) c.destroy(); };
  addEventListener("hashchange", () => setTimeout(sweep, 0));

  function priceChart(box, opts = {}) {
    let points = (opts.points || []).slice(), range = opts.range || "1Y", chart = null, gone = false, info = about([], range), col = "", ro = null, xr = [0, 1];
    const digits = opts.digits === undefined ? 2 : opts.digits;
    const area = h("div", { class: "rp-pchart", role: "img", "aria-label": opts.label || "Price over time" });
    const btns = h("div", { class: "rp-ranges", role: "group", "aria-label": "Range" }, (opts.ranges || Object.keys(RANGES)).map(r =>
      h("button", { type: "button", "data-range": r, "aria-pressed": String(r === range), onclick: () => setRange(r) }, r)));
    box.replaceChildren(area, btns);
    const font = () => `12px ${css("--rp-font") || "Poppins, sans-serif"}`;
    // the dashed line at the range's first price and the last price's tag on the scale, drawn over the line
    function overlay(u) {
      const ys = u.data[1], ctx = u.ctx, b = u.bbox, px = devicePixelRatio || 1;
      if (info.first !== null && ys.filter(v => v !== null).length > 1) {
        const y = Math.round(u.valToPos(info.first, "y", true)) + 0.5;
        ctx.save(); ctx.strokeStyle = css("--rp-text2"); ctx.lineWidth = px; ctx.setLineDash([4 * px, 4 * px]);
        ctx.beginPath(); ctx.moveTo(b.left, y); ctx.lineTo(b.left + b.width, y); ctx.stroke(); ctx.restore();
      }
      if (info.last !== null) {
        const y = u.valToPos(info.last, "y", true), text = num(info.last, digits);
        ctx.save(); ctx.font = `${12 * px}px ${css("--rp-font") || "Poppins, sans-serif"}`;
        const w = ctx.measureText(text).width + 10 * px, hgt = 18 * px, x = b.left + b.width + 2 * px;
        ctx.fillStyle = col; ctx.fillRect(x, y - hgt / 2, w, hgt);
        ctx.fillStyle = css("--rp-page") || "#fff"; ctx.textBaseline = "middle"; ctx.fillText(text, x + 5 * px, y); ctx.restore();
      }
    }
    function size() { const r = area.getBoundingClientRect(); return { width: Math.max(120, Math.floor(r.width)), height: Math.max(120, Math.floor(r.height)) }; }
    function build(U, data) {
      const sz = size();
      chart = new U({
        ...sz, legend: { show: false }, padding: [8, 4, 0, 4],
        // a lone point sits in the middle of a month; the scale hugs the line (not from 0), as a trading chart does
        scales: { x: { time: false, auto: false, range: () => xr },
          y: { range: (u, lo, hi) => { if (lo === null || hi === null) return [0, 1]; const pad = (hi - lo) * 0.08 || Math.abs(hi) * 0.05 || 1; return [lo - pad, hi + pad]; } } },
        cursor: { y: false, points: { size: 8, fill: () => col }, drag: { x: false, y: false, setScale: false } },
        axes: [
          { stroke: css("--rp-text2"), font: font(), grid: { show: false }, ticks: { show: false }, size: 28, splits: dateSplits,
            values: (u, splits) => { const span = (u.scales.x.max || 0) - (u.scales.x.min || 0); return splits.map(s => dateWords(s, span)); } },
          { side: 1, stroke: css("--rp-text2"), font: font(), grid: { stroke: css("--rp-line"), width: 1 }, ticks: { show: false },
            size: (u, values) => 16 + Math.max(40, ...(values || []).map(v => String(v).length * 7.5)), values: (u, splits) => splits.map(v => (info.last !== null && Math.abs(u.valToPos(v, "y") - u.valToPos(info.last, "y")) < 14 ? "" : num(v, digits))) },     // none under the last price's tag
        ],
        series: [{}, { stroke: () => col, width: 2, fill: () => col + "26", spanGaps: false, points: { show: false } }],
        hooks: {
          draw: [overlay],
          setCursor: [u => { if (!opts.onHover) return; const i = u.cursor.idx, v = i === null || i === undefined ? null : u.data[1][i];
            opts.onHover(v === null || v === undefined ? null : { day: iso(u.data[0][i]), value: v }); }],
        },
      }, data, area);
      ro = new ResizeObserver(() => { if (chart && area.isConnected) { const s2 = size(); if (s2.width !== chart.width || s2.height !== chart.height) chart.setSize(s2); } });
      ro.observe(area);
    }
    function paint() {
      const pts = inRange(points, range);
      info = about(pts, range);
      col = css(upDown(info.change || 0) === "down" ? "--rp-red" : "--rp-green") || "#12703a";
      btns.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.range === range)));
      if (opts.onRange) opts.onRange(info);
      if (!window.uPlot || gone) return;
      const data = columns(pts), xs = data[0];
      xr = !xs.length ? [0, 1] : xs.length === 1 ? [xs[0] - 15 * 86400, xs[0] + 15 * 86400] : [xs[0], xs[xs.length - 1]];
      if (!chart) build(window.uPlot, data); else { chart.setData(data); chart.setScale("x", { min: xr[0], max: xr[1] }); }
    }
    function setRange(r) { range = r; paint(); }
    paint();            // the figures before the line comes
    needLib().then(() => { if (!gone) paint(); }, e => { area.replaceChildren(h("p", { class: "empty" }, e.message)); });
    area.addEventListener("mouseleave", () => { if (opts.onHover) opts.onHover(null); });
    const me = { box, set: p => { points = (p || []).slice(); paint(); }, range: setRange, about: () => about(inRange(points, range), range),
      destroy: () => { gone = true; live.delete(me); if (ro) ro.disconnect(); if (chart) chart.destroy(); chart = null; } };
    live.add(me);
    return me;
  }
  // the small line of a row: its last points, in its % pill's colour when o.pct is given, else green when it ends up, red when down
  function sparkline(points, o = {}) {
    const w = o.w || 96, hh = o.h || 28, vals = (points || []).map(p => Array.isArray(p) ? p[1] : p).filter(v => v !== null && v !== undefined);
    if (vals.length < 2) return h("span", { class: "rp-spark rp-spark-none", "aria-hidden": "true" });
    const lo = Math.min(...vals), hi = Math.max(...vals), pad = 2;
    const X = i => pad + i / (vals.length - 1) * (w - 2 * pad), Y = v => pad + (1 - (v - lo) / ((hi - lo) || 1)) * (hh - 2 * pad);
    const d = vals.map((v, i) => (i ? "L" : "M") + X(i).toFixed(1) + " " + Y(v).toFixed(1)).join("");
    const dir = "pct" in o ? pctDir(o.pct) : upDown(vals[vals.length - 1] - vals[0]);
    return h("span", { class: "rp-spark rp-" + dir, "aria-hidden": "true", html: `<svg viewBox="0 0 ${w} ${hh}" preserveAspectRatio="none" width="${w}" height="${hh}"><path d="${d}"/></svg>` });
  }
  // a % as shown (2 decimals): "up", "down" or "flat" (0.00% or none), one rule for the pill and its row's line
  const pctDir = pct => (pct === null || pct === undefined ? "flat" : upDown(Math.round(pct * 100)));
  // today's % in a pill: green up, red down, grey unchanged; blank (—) when there is nothing to compare with
  const changePill = (pct, extra) => pct === null || pct === undefined ? h("span", { class: "rp-pill rp-flat" }, "—")
    : h("span", { class: "rp-pill rp-" + pctDir(pct) }, (Math.round(pct * 100) === 0 ? "0.00%" : pctSigned(pct, 2)) + (extra ? " " + extra : ""));

  RP.priceChart = priceChart;
  Object.assign(RP.kit, { sparkline, changePill, upDown, pctDir, priceRanges: Object.keys(RANGES) });
})();
