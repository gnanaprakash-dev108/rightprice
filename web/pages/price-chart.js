/* FE-Kit: the trading look's pieces (GP, 17 Dec 2026, "Market prices like a trading app", stage 3), one copy for every page
   that shows a price over time (Market prices › Dashboard, Cotton prices, the bell's Market today):
   - RP.priceChart(box, opts): one line chart with its area, drawn by TradingView Lightweight Charts 5.4.0 (Apache 2.0, copied
     into web/vendor/lightweight-charts-5.4.0/ with its LICENSE and NOTICE; the TradingView logo kept, attributionLogo on),
     loaded the first time a chart is drawn. Range buttons 1W 1M 3M 6M 1Y 5Y All; the line green when the range ends up, red
     when down, a dashed line at the range's first price; the crosshair on hover with its value; it follows its box's size.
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
  const LIB = "/vendor/lightweight-charts-5.4.0/lightweight-charts.standalone.production.js";
  const RANGES = { "1W": 7, "1M": 31, "3M": 92, "6M": 183, "1Y": 366, "5Y": 1827, All: 1e6 };
  let asked = null;
  const needLib = () => asked || (asked = window.LightweightCharts ? Promise.resolve(window.LightweightCharts) : new Promise((ok, no) => {
    const s = document.createElement("script");
    s.src = LIB; s.onload = () => ok(window.LightweightCharts); s.onerror = () => { asked = null; no(new Error("The chart could not be loaded.")); };
    document.head.append(s);
  }));
  const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const upDown = v => (v > 0 ? "up" : v < 0 ? "down" : "flat");
  const DAY = 864e5, t = iso => Date.parse(String(iso).slice(0, 10) + "T00:00:00Z");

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

  // the line breaks across a gap of more than GAP days (a month with no price; the 13 Dec fix of the yarn charts): Lightweight
  // Charts draws the stretch after a point in that point's own colours, so the point before a gap carries clear ones
  const GAP = 31, CLEAR = "rgba(0,0,0,0)";
  const withGaps = pts => pts.map((p, i) => Object.assign({ time: String(p[0]).slice(0, 10), value: p[1] },
    i + 1 < pts.length && t(pts[i + 1][0]) - t(p[0]) > GAP * DAY ? { lineColor: CLEAR, topColor: CLEAR, bottomColor: CLEAR } : {}));
  // every chart drawn: one whose box has left the page (another page drawn in its place) is destroyed at the next change
  // of page, so a page's teardown never leaves a chart behind
  const live = new Set();
  const sweep = () => { for (const c of [...live]) if (!c.box.isConnected) c.destroy(); };
  addEventListener("hashchange", () => setTimeout(sweep, 0));

  function priceChart(box, opts = {}) {
    let points = (opts.points || []).slice(), range = opts.range || "1Y", chart = null, series = null, base = null, gone = false;
    const digits = opts.digits === undefined ? 2 : opts.digits;
    const area = h("div", { class: "rp-pchart", role: "img", "aria-label": opts.label || "Price over time" });
    const btns = h("div", { class: "rp-ranges", role: "group", "aria-label": "Range" }, (opts.ranges || Object.keys(RANGES)).map(r =>
      h("button", { type: "button", "data-range": r, "aria-pressed": String(r === range), onclick: () => setRange(r) }, r)));
    box.replaceChildren(area, btns);
    function paint() {
      if (!chart) return;
      const pts = inRange(points, range), info = about(pts, range);
      const dir = upDown(info.change || 0), col = css(dir === "down" ? "--rp-red" : "--rp-green") || "#12703a";
      series.applyOptions({ lineColor: col, topColor: col + "33", bottomColor: col + "05", priceFormat: { type: "price", precision: digits, minMove: 1 / 10 ** digits } });
      series.setData(withGaps(pts));
      if (base) series.removePriceLine(base);
      base = info.first !== null && pts.length > 1 ? series.createPriceLine({ price: info.first, color: css("--rp-text2"), lineWidth: 1, lineStyle: 2, axisLabelVisible: false }) : null;
      chart.timeScale().fitContent();
      btns.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.range === range)));
      if (opts.onRange) opts.onRange(info);
    }
    function setRange(r) { range = r; paint(); }
    needLib().then(LC => {
      if (gone) return;
      chart = LC.createChart(area, {
        autoSize: true,
        layout: { background: { type: "solid", color: "transparent" }, textColor: css("--rp-text2"), fontFamily: css("--rp-font") || "Poppins, sans-serif", fontSize: 12, attributionLogo: true },
        grid: { vertLines: { visible: false }, horzLines: { color: css("--rp-line") } },
        rightPriceScale: { borderVisible: false }, timeScale: { borderVisible: false, fixLeftEdge: true, fixRightEdge: true },
        crosshair: { mode: 0, vertLine: { labelBackgroundColor: css("--rp-text") }, horzLine: { labelBackgroundColor: css("--rp-text") } },
        handleScroll: false, handleScale: false, localization: { locale: "en-US" },
      });
      series = chart.addSeries(LC.AreaSeries, { lineWidth: 2, priceLineVisible: false, lastValueVisible: true, crosshairMarkerRadius: 4 });
      if (opts.onHover) chart.subscribeCrosshairMove(p => {
        const d = p && p.time && p.seriesData && p.seriesData.get(series);
        opts.onHover(d ? { day: typeof p.time === "string" ? p.time : `${p.time.year}-${String(p.time.month).padStart(2, "0")}-${String(p.time.day).padStart(2, "0")}`, value: d.value } : null);
      });
      paint();
    }, e => { area.replaceChildren(h("p", { class: "empty" }, e.message)); });
    if (!window.LightweightCharts && opts.onRange) opts.onRange(about(inRange(points, range), range));      // the figures before the line comes
    const me = { box, set: p => { points = (p || []).slice(); paint(); }, range: setRange, about: () => about(inRange(points, range), range),
      destroy: () => { gone = true; live.delete(me); if (chart) chart.remove(); chart = null; } };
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
