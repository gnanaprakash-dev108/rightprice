/* Stage 2: purchase history and Fab groups. Loaded before rightcost.js and kept apart from it: everything here is
   inside one function, and only RP_PAGES (the pages this file draws) and RP_PURCH (the price popup, the Fab group cell)
   are seen outside. It uses the shell's own helpers (h, fill, svg, ib, tipOn, n0, n2, pc, toast, dayOf, state ...)
   when it runs, never while it loads.
   Pages: #group/<Fab code> (a Fab group), #groups (every Fab group; the admin merge), #purchase-files (the admin
   upload). Charts are plain SVG drawn here. Prices and supplier names come from this server only. */
"use strict";
(function () {
  // ---------------------------------------------------------------- small helpers
  // why a line is in no figure, in a buyer's words (the server's words stay its keys: recheck 2)
  const WHY_WORDS = { "Deleted or blocked in SAP": "Cancelled order", "No PLM specification for this code": "No fabric spec for this code" };
  const plainWhy = w => WHY_WORDS[w] || String(w || "").replace(/\bPLM specification\b/g, "fabric spec").replace(/\bin SAP\b/g, "");
  // who may (stage 3, web/access.js): a page's data is asked for only once the person's permissions are known
  const may = perm => typeof can !== "function" || can(perm);
  const known = async () => { if (typeof RPA !== "undefined") await RPA.ready; };
  const api = async (path, opts) => {
    const r = await fetch(path, opts);
    let body = null; try { body = await r.json(); } catch (e) { /* not JSON */ }
    if (!r.ok) throw new Error((body && body.detail) || r.statusText || "Request failed");
    return body;
  };
  const day = iso => iso ? dayOf(String(iso).slice(0, 10)) : "";
  // the crumb: home › Purchases (the rail's entry these pages are under) › the page
  const crumbs = (...parts) => [h("div", { class: "crumb noprint" }, h("a", { href: "#dashboard", "aria-label": "Home", html: svg("home", 'width="12" height="12"') }),
    ["Purchases", ...parts].map(p => [" › ", typeof p === "string" ? h("span", {}, p) : h("button", { type: "button", onclick: () => { location.hash = p[1]; } }, p[0])])), purchTabs()];
  // the brain (part F1, 1 Dec 2026): every purchase costed in the background (rules/brain.py), how far it is
  const costingNote = x => {
    const last = x.last_done, run = x.run;
    if (run) return h("p", { class: "note costing", role: "status" }, `Costing every purchase: ${run.step || "starting"}. The figures shown meanwhile are the last worked out.`);
    if (x.pending) return h("p", { class: "note costing", role: "status" }, "A change was made: every purchase it touches is costed again in a moment.");
    return last ? h("p", { class: "muted costing" }, `Every purchase costed: ${n0(last.codes)} fabric codes on ${n0(last.costs_total)} constructions, last worked out ${day(last.finished_at)} in ${n0(last.seconds)} s.`) : null;
  };
  const tile = (label, big, sub, cls) => h("div", { class: "stile" + (cls ? " " + cls : "") }, h("div", { class: "sl" }, label), h("div", { class: "sb" }, big), sub ? h("div", { class: "ss" }, sub) : null);
  const table = (heads, rows, numeric) => h("div", { class: "gridscroll sup pgt" }, h("table", { class: "grid", style: { width: "100%" } },
    h("thead", {}, h("tr", {}, heads.map((t, i) => h("th", { class: numeric.includes(i) ? "n" : "" }, t)))),
    h("tbody", {}, rows.map(cells => h("tr", {}, cells.map((c, i) => h("td", { class: numeric.includes(i) ? "n" : (c && c.wide ? "w" : "") }, c && c.wide ? c.el : c)))))));
  const wide = el => ({ wide: true, el });
  const groupLink = code => may("page:groups") ? h("button", { type: "button", class: "code", onclick: () => leave("#group/" + encodeURIComponent(code)) }, code) : code;
  const codeLink = code => h("button", { type: "button", class: "code", title: "Price over time for this code", onclick: () => openHistory(code) }, code);
  const closePopups = () => { document.querySelectorAll(".scrim.pdlg").forEach(e => e.remove()); tip.hidden = true; };
  addEventListener("hashchange", () => closePopups());          // Back, or a link: the price popup goes with the page it was over
  /* The price popup is a step in the history (package C): opening it adds one, so Back closes the popup and only the popup
     (on Android the home-screen app would otherwise close); × and a tap beside it give the step back; a link out of it
     takes the step's place, so Back from there returns to the page under the popup. */
  const popStep = () => !!(history.state && history.state.rpPop);
  const closeByUser = () => { if (popStep() && document.querySelector(".scrim.pdlg")) history.back(); else closePopups(); };
  const leave = hash => { closePopups(); if (popStep()) { history.replaceState(null, "", hash); dispatchEvent(new HashChangeEvent("hashchange")); } else location.hash = hash; };
  addEventListener("popstate", e => {
    const open = document.querySelector(".scrim.pdlg");
    if (!(e.state && e.state.rpPop)) { if (open) closePopups(); }
    else if (!open) history.back();            // a popup's step whose popup has gone (Back from a page opened out of it): passed over
  });
  // a mill's page (Purchases > Supplier: every mill bought from has one, part F1)
  const millLink = (name, key) => key && may("page:rightcost") ? h("button", { type: "button", class: "code", title: name, onclick: () => leave("#supplier/" + encodeURIComponent(key)) }, millName(name)) : name;
  const needsDb = msg => /kept in the database/.test(msg || "");
  // a page's explanation and its filters fold on a phone (web/phone.js); on a computer they are as they were
  const about = p => typeof RPPhone !== "undefined" ? RPPhone.about(p) : p;
  // a page's method, folded under its one-line lead ("How this is worked out", web/phone.js)
  const how = (...kids) => typeof RPPhone !== "undefined" ? RPPhone.how(...kids) : h("div", {}, kids);

  // ---------------------------------------------------------------- the chart: price over time, one dot per purchase
  // series: [{key, name, cls}] in a fixed order; points: [{date, price, metres, series, text}]; band: {lower, upper, label};
  // marks: [{y, label, cls}] horizontal lines (should-cost, median). Drawn at the width the box has, again when it changes.
  function priceChart(o) {
    const box = h("div", { class: "pchart" });
    const legend = h("div", { class: "plegend" }, o.series.filter(s => o.points.some(p => p.series === s.key)).map(s => h("span", {}, h("i", { class: "dot " + s.cls }), s.name)),
      (o.marks || []).filter(m => m.y).map(m => h("span", {}, h("i", { class: "key " + m.cls }), o.legendMarks ? `${m.label}: Rs ${n2(m.y)}${o.unit || ""}` : m.label)),
      o.band ? h("span", {}, h("i", { class: "bandkey" }), o.band.label) : null,
      o.points.some(p => p.inside === false) ? h("span", {}, h("i", { class: "dot s0 faded" }), "Faded: bought outside the period chosen") : null);
    const draw = () => {
      const W = Math.max(240, box.clientWidth || 600), H = o.height || 260, m = { l: 52, r: 16, t: 12, b: 28 };
      const t = p => new Date(p + "T00:00:00").getTime();
      const xs = o.points.map(p => t(p.date)), DAY = 86400000;
      let x0 = Math.min(...xs), x1 = Math.max(...xs);
      if (x1 - x0 < 30 * DAY) { const mid = (x0 + x1) / 2; x0 = mid - 20 * DAY; x1 = mid + 20 * DAY; } else { const pad = (x1 - x0) * 0.04; x0 -= pad; x1 += pad; }
      const ys = o.points.map(p => p.price).concat((o.marks || []).filter(k => k.y).map(k => k.y), o.band ? [o.band.lower, o.band.upper] : []);
      let y0 = Math.min(...ys), y1 = Math.max(...ys);
      const span = Math.max(y1 - y0, y1 * 0.06, 1); y0 -= span * 0.12; y1 += span * 0.12; y0 = Math.max(0, y0);
      const step = niceStep((y1 - y0) / 4), yt = []; y0 = Math.max(0, Math.floor(y0 / step) * step); y1 = Math.ceil(y1 / step) * step;
      for (let v = y0; v <= y1 + step / 1000; v += step) yt.push(v);
      const X = v => m.l + (v - x0) / (x1 - x0) * (W - m.l - m.r), Y = v => m.t + (1 - (v - y0) / (y1 - y0)) * (H - m.t - m.b);
      const NS = "http://www.w3.org/2000/svg", el = (tag, a, ...kids) => { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(a || {})) if (v !== null && v !== undefined) e.setAttribute(k, v); kids.forEach(k => e.append(k)); return e; };
      const s = el("svg", { width: W, height: H, viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": o.label || "Price over time" });
      for (const v of yt) { s.append(el("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), class: "grid" }), el("text", { x: m.l - 6, y: Y(v) + 4, class: "tick", "text-anchor": "end" }, n0(v))); }
      const months = []; const d = new Date(x0); d.setDate(1); d.setHours(0, 0, 0, 0); d.setMonth(d.getMonth() + 1);
      while (d.getTime() <= x1) { months.push(new Date(d)); d.setMonth(d.getMonth() + 1); }
      const every = Math.max(1, Math.ceil(months.length / Math.max(1, Math.floor((W - m.l - m.r) / 70))));
      months.forEach((mo, i) => { if (i % every) return; s.append(el("line", { x1: X(mo.getTime()), x2: X(mo.getTime()), y1: H - m.b, y2: H - m.b + 4, class: "axis" }), el("text", { x: X(mo.getTime()), y: H - m.b + 16, class: "tick", "text-anchor": "middle" }, MON[mo.getMonth()] + (months.length > 10 ? " " + String(mo.getFullYear()).slice(2) : ""))); });
      s.append(el("line", { x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b, class: "axis" }));
      // the band is the usual range of the period chosen (the last 12 months by default): drawn over that period only
      const bx0 = o.period ? Math.max(m.l, Math.min(W - m.r, X(t(o.period.from)))) : m.l, bx1 = o.period ? Math.max(m.l, Math.min(W - m.r, X(t(o.period.to)))) : W - m.r;
      if (o.band && bx1 > bx0) s.append(el("rect", { x: bx0, width: bx1 - bx0, y: Y(o.band.upper), height: Math.max(1, Y(o.band.lower) - Y(o.band.upper)), class: "band" }));
      for (const k of (o.marks || []).filter(k => k.y)) s.append(el("line", { x1: m.l, x2: W - m.r, y1: Y(k.y), y2: Y(k.y), class: "mark " + k.cls }));
      // one dot per date, price and series: lines of one order at one price sit on one dot
      const dots = {};
      for (const p of o.points) { const key = p.series + "|" + p.date + "|" + p.price + "|" + (p.inside === false ? "out" : "in"); (dots[key] = dots[key] || Object.assign({ n: 0, metres: 0, texts: [] }, p)).n++; dots[key].metres += p.metres || 0; dots[key].texts.push(p.text); }
      const order = o.series.map(x => x.key);
      const drawn = Object.values(dots).sort((a, b) => order.indexOf(b.series) - order.indexOf(a.series)).map(p => Object.assign(p, { cx: X(t(p.date)), cy: Y(p.price),
        words: `${day(p.date)} · Rs ${n2(p.price)}${o.unit || ""} · ${n0(p.metres)} m` + (p.n > 1 ? ` (${p.n} lines)` : "") + " · " + [...new Set(p.texts)].slice(0, 3).join("; ") + (p.inside === false ? " · outside the period chosen" : "") }));
      // points that sit on one another (within 7 px): one pile, that says how many purchases it holds (package C, 30 Nov 2026)
      const piles = [];
      for (const p of drawn) { const near = piles.find(q => Math.hypot(q.cx - p.cx, q.cy - p.cy) < 7); if (near) { near.dots.push(p); near.n += p.n; } else piles.push({ cx: p.cx, cy: p.cy, n: p.n, dots: [p] }); }
      const pileOf = p => piles.find(q => q.dots.includes(p));
      const pileWords = q => q.dots.length === 1 ? q.dots[0].words : `${q.n} purchases here:\n` + q.dots.slice(0, 8).map(d => d.words).join("\n") + (q.dots.length > 8 ? `\n… and ${q.dots.length - 8} more (in the table below)` : "");
      for (const p of drawn) {
        const ser = o.series.find(x => x.key === p.series) || {}, cx = p.cx, cy = p.cy;
        const g = el("g", { class: "pt" + (p.inside === false ? " out" : "") }, el("circle", { cx, cy, r: ser.big ? 5.5 : 4.5, class: "dotm " + (ser.cls || "") }), el("circle", { cx, cy, r: 10, class: "hit" }));
        g.addEventListener("mouseenter", ev => { tip.classList.remove("tapped"); tip.textContent = p.words; tip.hidden = false; tip.style.left = Math.min(ev.clientX + 12, innerWidth - tip.offsetWidth - 8) + "px"; tip.style.top = (ev.clientY + 14) + "px"; });
        g.addEventListener("mouseleave", () => { if (!tip.classList.contains("tapped")) tip.hidden = true; });
        // a tap (a phone has no pointer to rest on a point): the value of the point, or of every purchase in its pile
        g.addEventListener("click", ev => {
          ev.stopPropagation();
          const r = g.getBoundingClientRect();
          tip.classList.add("tapped"); tip.style.whiteSpace = "pre-line"; tip.textContent = pileWords(pileOf(p)); tip.hidden = false;
          tip.style.left = Math.max(8, Math.min(r.left + r.width / 2 - tip.offsetWidth / 2, innerWidth - tip.offsetWidth - 8)) + "px";
          tip.style.top = (r.top - tip.offsetHeight - 8 > 8 ? r.top - tip.offsetHeight - 8 : r.bottom + 8) + "px";
          const off = e2 => { if (!g.contains(e2.target)) { tip.hidden = true; tip.classList.remove("tapped"); tip.style.whiteSpace = ""; removeEventListener("pointerdown", off, true); } };
          setTimeout(() => addEventListener("pointerdown", off, true), 0);
        });
        s.append(g);
      }
      fill(box, legend, s);          // drawn first, so the labels below are measured as they are set, not guessed
      // labels of the lines, on the right, inside the plot; kept apart if two are close
      let lastY = -99; const taken = [];
      const wide = (t, words, per) => { let w = 0; try { w = t.getComputedTextLength(); } catch (e) { w = 0; } return w > 0 ? w : words.length * per; };
      // how far a label reaches above and below its baseline, as drawn (or a 12 px font's, before it is drawn)
      const tall = t => { try { const b = t.getBBox(), y = Number(t.getAttribute("y")); if (b.height > 0) return [y - b.y, b.y + b.height - y]; } catch (e) { /* not drawn yet */ } return [12, 4]; };
      // (o.legendMarks: the lines are named in the legend with their values instead, the cold review of 2 Dec 2026)
      for (const k of (o.legendMarks ? [] : o.marks || []).filter(k => k.y).sort((a, b) => Y(a.y) - Y(b.y))) {
        let y = Y(k.y) - 5; if (y - lastY < 16) y = lastY + 16; lastY = y;          // 16 px apart: two lines close together never print over each other
        const words = `${k.label} ${n2(k.y)}`, t = el("text", { x: W - m.r - 4, y, class: "mlabel", "text-anchor": "end" }, words);
        s.append(t);
        const [up, down] = tall(t);
        taken.push({ x0: W - m.r - 4 - wide(t, words, 6.6) - 4, x1: W - m.r, y0: y - up - 1, y1: y + down + 1 });
      }
      // how many purchases a pile holds: over the pile, inside the plot, never on a line's label nor on another count (moved
      // under the pile, beside it, or further off; where every place is taken, the one that covers least)
      const cover = b => taken.reduce((a, t) => a + Math.max(0, Math.min(b.x1, t.x1) - Math.max(b.x0, t.x0)) * Math.max(0, Math.min(b.y1, t.y1) - Math.max(b.y0, t.y0)), 0);
      for (const q of piles) if (q.n > 1 && W >= (o.countsFrom || 0)) {          // (o.countsFrom: no counts on a narrower chart, where they cover the dots)
        const words = "×" + q.n, t = el("text", { x: q.cx, y: q.cy - 9, class: "pcount", "text-anchor": "middle" }, words);
        s.append(t);
        const w = wide(t, words, 7) + 4, [up, down] = tall(t);
        const at = (cx, cy) => { const x = Math.max(m.l + w / 2 + 2, Math.min(W - m.r - w / 2 - 2, cx)); return { x, y: cy, x0: x - w / 2, x1: x + w / 2, y0: cy - up - 1, y1: cy + down + 1 }; };
        const tries = [at(q.cx, q.cy - 9), at(q.cx, q.cy + 19), at(q.cx - w / 2 - 9, q.cy + 4), at(q.cx + w / 2 + 9, q.cy + 4), at(q.cx, q.cy - 23), at(q.cx, q.cy + 33),
          at(q.cx - w / 2 - 9, q.cy - 12), at(q.cx - w / 2 - 9, q.cy + 20)].filter(b => b.y0 >= m.t - 4 && b.y1 <= H - m.b);
        const b = tries.find(b => !cover(b)) || tries.sort((a, c) => cover(a) - cover(c))[0] || at(q.cx, q.cy - 9);
        taken.push(b);
        t.setAttribute("x", b.x); t.setAttribute("y", b.y);
      }
    };
    box.redraw = draw;
    requestAnimationFrame(draw);
    if (window.ResizeObserver) { let w = 0; new ResizeObserver(() => { if (box.isConnected && Math.abs(box.clientWidth - w) > 20) { w = box.clientWidth; draw(); } }).observe(box); }
    return box;
  }
  function niceStep(raw) { const p = Math.pow(10, Math.floor(Math.log10(raw || 1))), f = raw / p; return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * p; }
  // mills: the three with the most metres in their own colours, the rest together (four or more colours on one scatter
  // cannot all be told apart); the legend and the table below name every mill
  function millSeries(mills) {
    const top = mills.slice(0, 3).map((m, i) => ({ key: m.key, name: millName(m.name), cls: "s" + (i + 1) }));
    return mills.length > 3 ? top.concat([{ key: "*", name: `${mills.length - 3} other ${mills.length - 3 === 1 ? "mill" : "mills"}`, cls: "s0" }]) : top;
  }
  // one price for every purchase is said once: "Rs 208.00 (every purchase)", never "Rs 208.00 to 208.00"
  const priceSpan = (lo, hi) => n2(lo) === n2(hi) ? `Rs ${n2(lo)} (every purchase)` : `Rs ${n2(lo)} to ${n2(hi)}`;
  // GROUP SEARCH: every word of the search, anywhere in the code or the name ("Twill 40s" finds "Twill-2/1 · 40s x 40s")
  // a group number typed the old way (Fab-0012, fab-12) or short (F12) is read as the number shown, F0012 (part F1)
  const groupWord = w => { const m = /^(?:fab-?|f)0*(\d{1,6})$/.exec(w); return m ? "f" + m[1].padStart(4, "0") : w; };
  function groupMatches(g, q) {
    const t = (g.code + " " + g.name).toLowerCase();
    return String(q || "").toLowerCase().split(/\s+/).filter(Boolean).map(groupWord).every(w => t.includes(w));
  }
  // END GROUP SEARCH
  const rangeWords = r => r.enough ? `Rs ${n2(r.lower)} to ${n2(r.upper)}` : "Too few purchases";
  const rangeSub = (r, min) => r.enough ? `${pc(r.lo)} to ${pc(r.hi)} round the median` + ((r.lo !== r.p25 || r.hi !== r.p75) && r.p25 !== r.p75 ? `: half its prices fall ${pc(r.p25)} to ${pc(r.p75)} from the median, and the range is never narrower than 5% or wider than 10% either side` : ": where the middle half of its prices fall")
    : `${r.orders || 0} separate ${r.orders === 1 ? "order" : "orders"}; a Fab group price range needs at least ${min}`;
  // ---------------------------------------------------------------- the period: what we usually pay over time (GP, 28 Nov 2026)
  // By default the last 12 months, ending today; the slider runs over the months the purchase history holds and chooses
  // another period, from the start of a month to the end of a month. A view only: every verdict elsewhere (Right cost, the
  // brief, alerts, supplier pages, the dashboard) stays on the last 12 months.
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const monthWords = ym => `${MON[+String(ym).slice(5, 7) - 1]} ${String(ym).slice(0, 4)}`;
  function periodBar(d, choose) {
    const per = d.period, months = d.months || [];
    const said = h("span", { class: "pwords" }, `What we usually pay rests on ${per.label}`);
    const reset = per.default ? null : h("button", { type: "button", class: "btn line", onclick: () => choose(null) }, "Last 12 months");
    const view = h("p", { class: "muted pnote" }, "A view only: Right cost, the negotiation brief, quote alerts, supplier pages and the Dashboard stay on the last 12 months. Every purchase stays on the chart.");
    if (months.length < 2) return h("div", { class: "pbar noprint" }, h("div", { class: "prow" }, said, reset), view);
    const at = (day, end) => { const i = months.indexOf(String(day).slice(0, 7)); return i >= 0 ? i : end ? months.length - 1 : day < months[0] ? 0 : months.length - 1; };
    const a = h("input", { type: "range", min: "0", max: String(months.length - 1), step: "1", value: String(at(per.from, false)), "aria-label": "From the month" });
    const b = h("input", { type: "range", min: "0", max: String(months.length - 1), step: "1", value: String(at(per.to, true)), "aria-label": "To the month" });
    const shown = h("b", { class: "pmonths" });
    // the exact days: the period in force until a slider moves (the default runs from a day, not a month's start), then the
    // first day of the first month chosen to the last day of the last
    const a0 = a.value, b0 = b.value;
    const monthEnd = ym => { const [y, m] = ym.split("-").map(Number); return `${ym}-${String(new Date(y, m, 0).getDate()).padStart(2, "0")}`; };
    const show = () => { const i = Math.min(+a.value, +b.value), j = Math.max(+a.value, +b.value), still = a.value === a0 && b.value === b0;
      shown.textContent = `${day(still && per.from > "0001-01-01" ? per.from : months[i] + "-01")} to ${day(still ? per.to : monthEnd(months[j]))}`; };
    const go = () => { const i = Math.min(+a.value, +b.value), j = Math.max(+a.value, +b.value); choose({ from: months[i], to: months[j] }); };
    for (const x of [a, b]) { x.addEventListener("input", show); x.addEventListener("change", go); }
    show();
    return h("div", { class: "pbar noprint" }, h("div", { class: "prow" }, said, reset),
      h("div", { class: "prow" }, h("span", { class: "muted" }, "Period:"), shown, h("span", { class: "muted" }, `(the history holds ${monthWords(months[0])} to ${monthWords(months[months.length - 1])})`)),
      h("div", { class: "pslide" }, h("label", {}, "From ", a), h("label", {}, "To ", b)), view);
  }
  const periodQuery = per => per ? `from=${encodeURIComponent(per.from)}&to=${encodeURIComponent(per.to)}` : "";

  // every other row of the purchase files (GP, 28 Nov 2026): stored and shown by its type, in no rupees-per-metre figure;
  // imports converted on their month's exchange rate, kept apart; domestic bulk lines per kg with their own per-kg figures
  const OTHER_WORDS = "Every row of the purchase files is stored: samples, stock transfers, returns, cancelled orders, imports, other units. Only domestic bulk orders per metre count in prices, ranges and verdicts; letters of intent are kept apart; imports are shown in rupees on their month's exchange rate, apart; lines per kg have their own per-kg figures.";
  // a unit as the filter offers it: blank said so, and SAP's sign for inches (") said in words
  const unitLabel = u => !u ? "(no unit given)" : u === '"' ? '" (inch, as in the order)' : u;
  const unitWords = u => u === "M" ? "m" : u === "KG" ? "kg" : (u || "").toLowerCase();
  const qtyWords = o => o.qty === null ? "" : `${n0(o.qty)} ${unitWords(o.unit)}`.trim();
  const priceWords = o => o.price === null ? "" : (o.currency && o.currency !== "INR" ? `${o.currency} ` : "Rs ") + n2(o.price) + (o.unit && o.unit !== "M" ? ` per ${unitWords(o.unit)}` : "");
  const rsWords = o => o.currency && o.currency !== "INR" ? (o.price_rs === null ? h("span", { class: "muted", title: o.rate_why || "" }, "no rate yet") : `Rs ${n2(o.price_rs)}` + (o.unit && o.unit !== "M" ? ` per ${unitWords(o.unit)}` : "") + ` (at ${n2(o.rate)})`) : "";
  function otherTable(list, whose, withCode, total) {
    if (!list || !list.length) return null;
    // a buyer's words (recheck 3): no SAP type column; the order's kind, the mill's whole name (the admin's Purchase lines keep SAP's)
    const heads = ["Date", "Order", "Kind of order"].concat(withCode ? ["Fabric code"] : [], ["Mill", "Sourcing", "Quantity", "Price", "In rupees", "Why it counts in no figure"]);
    return h("div", { class: "othl" }, h("h3", {}, `Other order lines of ${whose}, in no rupees-per-metre figure: ${n0(total || list.length)}`),
      h("p", { class: "muted" }, OTHER_WORDS),
      table(heads, list.map(o => [day(o.date), `${o.po}/${o.item}`, o.order_type || ""].concat(withCode ? [codeLink(o.code)] : [], [millName(o.mill), o.sourcing + (o.currency && o.currency !== "INR" ? `, ${o.currency}` : ""), qtyWords(o), priceWords(o), rsWords(o),
        wide(h("span", { class: "muted" }, plainWhy(o.why)))])), withCode ? [6, 7] : [5, 6]),
      total && total > list.length ? h("p", { class: "muted" }, `The newest ${list.length} are shown.`) : null);
  }
  // what is kept apart, in tiles: the per-kg figures (their own range; no should-cost per kg yet) and the imports
  function apartTiles(d) {
    const k = d.per_kg, im = d.imports;
    if (!k || !im || (!k.lines && !im.lines)) return null;
    const r = k.range || {};
    return h("div", { class: "stiles apart" },
      k.lines ? tile("Bought per kg (domestic bulk)", r.median ? `Rs ${n2(r.median)} per kg` : `${n0(k.lines)} lines`, `${n0(k.lines)} ${k.lines === 1 ? "line" : "lines"}, ${n0(k.kg)} kg in the period; ` +
        (r.enough ? `Fab group price range Rs ${n2(r.lower)} to ${n2(r.upper)} per kg` + (r.above ? `, ${r.above} above it` : "") : `${r.orders || 0} separate ${r.orders === 1 ? "order" : "orders"}: too few for a range`) + `. Never mixed with metres; ${k.should}.`) : null,
      im.lines ? tile("Imports, kept apart", im.median_rs_m !== null && im.median_rs_m !== undefined ? `Rs ${n2(im.median_rs_m)} a metre` : `${n0(im.in_period)} ${im.in_period === 1 ? "line" : "lines"}`,
        (im.in_period ? `the median in rupees, converted on each line's month (${n0(im.with_rs)} of ${n0(im.in_period)} with a rate); ${n0(im.in_period)} ${im.in_period === 1 ? "line" : "lines"} on ${n0(im.orders)} ${im.orders === 1 ? "order" : "orders"}, ${n0(im.metres)} m in the period` +
          ((im.median_by_currency || []).length ? "; as ordered: " + im.median_by_currency.map(x => `${x.currency} ${n2(x.median)} per ${unitWords(x.unit) || "unit"} (median of ${x.lines})`).join(", ") : "")
          : `none in the period (${n0(im.lines)} in all)`) +
        `. ${im.no_rate ? `${n0(im.no_rate)} with no exchange rate yet (Prices > Exchange rates). ` : ""}${im.note}`, im.no_rate ? "amber" : "") : null);
  }
  const imports = (list, whose) => list && list.length ? h("div", { class: "othl" }, h("h3", {}, `Imports of ${whose}: ${n0(list.length)} ${list.length === 1 ? "line" : "lines"}, kept apart`),
    h("p", { class: "muted" }, "Bulk orders priced in another currency, shown in rupees on their order month's exchange rate (Prices > Exchange rates; blank where none is entered). They are in none of the rupee figures on this page."),
    table(["Date", "Order", "Fabric code", "Quantity", "Price", "Exchange rate", "In rupees", "Value Rs"], list.map(o => [day(o.date), `${o.po}/${o.item}`, codeLink(o.code), qtyWords(o), priceWords(o),
      o.rate === null ? h("span", { class: "muted", title: o.rate_why || "" }, "no rate yet") : n2(o.rate), rsWords(o), o.value_rs === null ? "" : n0(o.value_rs)]), [3, 4, 5, 7])) : null;

  // ZLOI order lines: kept, in no figure, listed apart (GP, 27 Nov 2026)
  const ZLOI_WORDS = "Letters of intent are left out of every figure on this page (price paid, metres, medians, ranges, should-cost).";
  // prices held apart to check in SAP (more than ten times, or under a tenth of, the code's other purchases): counted
  // nowhere until an admin counts them (the build lead's guard, 28 Nov 2026)
  function toCheck(list, whose, withCode, after) {
    if (!list || !list.length) return null;
    const count = async (x, yes) => {
      try { await api("/api/purchases/price-check", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ line_id: x.id, count: yes }) });
        toast(yes ? `Counted: ${x.po}/${x.item} at Rs ${n2(x.price)}` : `Held apart again: ${x.po}/${x.item}`); if (after) after(); }
      catch (e) { toast(e.message, false); }
    };
    const act = x => may("do:upload_purchases") ? h("button", { type: "button", class: "btn line", onclick: () => count(x, !x.counted_by) }, x.counted_by ? "Hold apart again" : "Count it") : "";
    const heads = (withCode ? ["Date", "Order", "Fabric code", "Mill"] : ["Date", "Order", "Mill"]).concat(["Metres", "Price Rs/m", "Why", ""]);
    const cells = x => (withCode ? [day(x.date), `${x.po}/${x.item}`, codeLink(x.code), x.mill] : [day(x.date), `${x.po}/${x.item}`, x.mill])
      .concat([n0(x.metres), n2(x.price), wide(x.counted_by ? `counted by ${x.counted_by} (${x.why})` : x.why), act(x)]);
    return h("div", { class: "outl" }, h("h3", {}, `Prices to check in SAP: ${n0(list.length)} ${list.length === 1 ? "line" : "lines"} of ${whose}`),
      h("p", { class: "muted" }, "A price more than ten times, or under a tenth of, the code's other purchases is held apart: it is in no figure (price paid, metres, ranges) until an admin, having checked it in SAP, counts it."),
      table(heads, list.map(cells), withCode ? [4, 5] : [3, 4]));
  }
  function outliers(list, whose, withCode) {
    if (!list || !list.length) return null;
    const heads = withCode ? ["Date", "Order", "Fabric code", "Mill", "Metres", "Price Rs/m"] : ["Date", "Order", "Mill", "Metres", "Price Rs/m"];
    const cells = o => withCode ? [day(o.date), `${o.po}/${o.item}`, codeLink(o.code), o.mill, n0(o.metres), n2(o.price)] : [day(o.date), `${o.po}/${o.item}`, o.mill, n0(o.metres), n2(o.price)];
    return h("div", { class: "outl" }, h("h3", {}, `Letters of intent, kept apart: ${n0(list.length)} ${list.length === 1 ? "line" : "lines"} of ${whose}`),
      h("p", { class: "muted" }, ZLOI_WORDS), table(heads, list.map(cells), withCode ? [4, 5] : [3, 4]));
  }

  // ---------------------------------------------------------------- the price popup: one fabric code
  async function openHistory(code, per) {
    closePopups();
    const body = h("div", { class: "pbody" }, h("div", { class: "empty" }, "Loading…"));
    const d = h("div", { class: "dialog pdialog rp-purch", role: "dialog", "aria-modal": "true", "aria-label": "Price over time: " + code },
      h("div", { class: "phead" }, h("h2", {}, "Price over time: " + code), ib("x", "Close", closeByUser)), body);
    const s = h("div", { class: "scrim pdlg", onmousedown: e => { if (e.target === s) closeByUser(); } }, d);
    $("#layer").append(s);
    if (!popStep()) history.pushState({ rpPop: 1 }, "", location.href);
    if (!matchMedia("(pointer: coarse)").matches) d.querySelector("button").focus();          // on a touch screen no "Close" tip over the heading
    let x;
    try { x = await api("/api/purchases/history?code=" + encodeURIComponent(code) + (per ? "&" + periodQuery(per) : "")); takeFreight(x); }
    catch (e) { fill(body, h("p", { class: needsDb(e.message) ? "muted" : "err" }, e.message)); return; }
    const g = x.group, sp = x.spec;
    const num = v => v === "" || isNaN(Number(v)) ? v : String(Number(v));
    const specLine = sp ? "Fabric spec: " + [sp.blend_name, sp.dyemethod_name, sp.weavetype_name, `${sp.warpcount} x ${sp.weftcount}`, sp.epi || sp.ppi ? `${sp.epi ? num(sp.epi) : "blank"} x ${sp.ppi ? num(sp.ppi) : "blank"}` : "EPI and PPI blank", sp.finishedwidth ? `${num(sp.finishedwidth)} ${sp.finishedwidth_uom}` : "width blank", String(sp.finish_name || "").replace(/^F\s*-\s*/, "")].filter(Boolean).join(" · ") : "No PLM specification for this code";
    const inside = l => l.date >= x.period.from && l.date <= x.period.to, ip = x.in_period;
    const pts = x.lines.map(l => ({ date: l.date, price: l.price, metres: l.metres, series: "this", inside: inside(l), text: `${l.mill}, order ${l.po}/${l.item}` }));
    if (g) for (const l of g.lines) if (l.code !== x.code) pts.push({ date: l.date, price: l.price, metres: l.metres, series: "group", inside: l.inside !== false, text: `${l.code}, ${l.mill}` });
    for (const o of x.others || []) if (o.plotted) pts.push({ date: o.date, price: o.price_rs_m, metres: o.qty || 0, series: o.import ? "import" : "other", text: `${o.type || "no type"} (${o.order_type}): ${o.import ? `import, ${o.currency} ${n2(o.price)} at ${n2(o.rate)}` : o.why}, ${o.mill}, order ${o.po}/${o.item}` });
    const series = [{ key: "this", name: `This code, ${x.code}`, cls: "s1", big: true }, { key: "group", name: g ? `Other codes of ${g.code} (the same construction, any colour)` : "", cls: "s0" },
      { key: "import", name: "This code's imports, in rupees on their month's rate (kept apart)", cls: "imp" },
      { key: "other", name: "This code's other orders, in no figure (sampling, stock transfer, deleted ...)", cls: "oth" }];
    const marks = [x.should ? { y: x.should, label: "Should-cost", cls: "should" } : null, g && g.range.enough ? { y: g.range.median, label: `${g.code} median`, cls: "median" } : null].filter(Boolean);
    const others = g ? g.lines.filter(l => l.code !== x.code).length : 0, otherCodes = g ? new Set(g.lines.filter(l => l.code !== x.code).map(l => l.code)).size : 0;
    const outside = x.lines.length - ip.lines;
    fill(body,
      h("p", { class: "muted" }, specLine),
      periodBar(x, per2 => openHistory(code, per2)),
      h("div", { class: "stiles" },
        !ip.lines && x.imports && x.imports.in_period ? tile("Bought", "No domestic purchase", `in the period; ${n0(x.imports.in_period)} import ${x.imports.in_period === 1 ? "line" : "lines"}, kept apart (below)` + (outside ? `; ${outside} domestic outside it` : "")) :
        tile("Bought", `${n0(ip.lines)} ${ip.lines === 1 ? "purchase" : "purchases"}`, `${n0(ip.metres)} m on ${ip.orders} ${ip.orders === 1 ? "order" : "orders"} in the period` + (outside ? `; ${outside} more outside it` : "")),
        tile("Price paid", ip.lines ? (ip.lines > 1 ? priceSpan(ip.low, ip.high) : `Rs ${n2(ip.low)}`) : "None", x.lines.length ? `last on ${day(x.lines[x.lines.length - 1].date)}` + (ip.lines ? "" : " (outside the period)") : ""),
        tile("Should-cost", x.should ? `Rs ${n2(x.should)}` : "Not costed", x.should ? (x.should_on || "on today's rates") + (x.route_note ? `. ${x.route_note}` : "") + (g && g.unreliable ? ". Its Fab group is marked not reliable (data conflict); this fabric's own costing is fine." : "") : x.should_why, x.should && g && g.unreliable ? "amber" : ""),
        g ? tile(`Fab group ${g.code}`, g.range.enough ? rangeWords(g.range) : `${g.purchases} ${g.purchases === 1 ? "purchase" : "purchases"}`, g.range.enough ? `the Fab group price range: its median ${pc(g.range.lo)} to ${pc(g.range.hi)} (not the range against should-cost)` + ((g.mills || []).filter(m => m.lines).length === 1 ? "; one mill only: no cross-mill check" : "") + `; median Rs ${n2(g.range.median)} on ${g.purchases} purchases, ${g.range.orders} orders` : `on ${g.range.orders || 0} separate ${g.range.orders === 1 ? "order" : "orders"} in the period: too few for a Fab group price range (needs ${g.min_for_range})`) : tile("Fab group", "Not grouped", x.not_grouped),
        g && g.benchmark && g.benchmark.mill ? (() => { const b = g.benchmark, own = [...new Set(x.lines.filter(inside).map(l => l.mill_key))].map(k => g.mills.find(m => m.key === k)).filter(m => m && m.vs_cheapest !== null && m.vs_cheapest !== undefined);
          const far = benchFar(b.median, x.should);
          return tile("Cheapest regular mill", `Rs ${n2(b.median)}`, (far !== null ? `${pc(far)} against this code's should-cost: it may be a different quality or a one-off, check it before quoting it. ` : "") + (b.saving > 0 ? `Up to Rs ${n0(b.saving)} (an upper bound: see the group page) in the group at its median; ` : "") + `${b.mill}'s median in ${g.code} (${n0(b.orders)} orders)` + own.map(m => m.key === b.key ? `; this code's mill ${m.name} is the benchmark` : `; this code's mill ${m.name}: median ${pc(m.vs_cheapest)} against it (${pc(m.vs_group)} against the group)`).join(""), own.some(m => m.vs_cheapest > 10) || far !== null ? "amber" : ""); })() : null),
      g && benchFar(g.range.median, x.should) !== null ? h("div", { class: "note warn bench-far" }, `Fab group ${g.code}'s median price paid, Rs ${n2(g.range.median)}, is ${pc(benchFar(g.range.median, x.should))} against this code's should-cost of Rs ${n2(x.should)}: the purchases may be of another quality or one-offs, or the costing may be off. Check before quoting either figure to a mill.`) : null,
      basisNote(),
      pts.length ? priceChart({ points: pts, series, marks, period: x.period, band: g && g.range.enough ? { lower: g.range.lower, upper: g.range.upper, label: `${g.code} price range` } : null, label: `Price over time for ${x.code}` }) : null,
      g ? h("p", { class: "muted" }, others ? `Grey dots: ${others} ${others === 1 ? "purchase" : "purchases"} of ${otherCodes} other ${otherCodes === 1 ? "code" : "codes"} of Fab group ${g.code}, ${g.name} (the group has ${g.codes} ${g.codes === 1 ? "code" : "codes"} in all). Most codes are ordered once, so the group shows the history.`
        : `No other code of Fab group ${g.code} has been bought${x.imports && x.imports.lines ? " domestically" : ""} yet.`) : h("p", { class: "muted" }, `Not in a Fab group: ${x.not_grouped}. Nothing is guessed, so there is no group history to show.`),
      (x.moved || []).map(m => h("p", { class: "note" }, m.from && m.from === m.to ? `On ${day(m.at)}: ${m.why}.` : `Moved ${m.from ? "from " + m.from + " " : ""}on ${day(m.at)}: ${m.why}.`)),
      h("h3", {}, "Purchases of this code"),
      x.lines.length ? table(["Date", "Order", "Mill", "Metres", "Price Rs/m", "Against should-cost"], x.lines.map(l => [inside(l) ? day(l.date) : h("span", { class: "muted", title: "Outside the period chosen" }, day(l.date) + " (outside)"), `${l.po}/${l.item}`, l.mill, n0(l.metres), n2(l.price), x.should ? pc((l.price / x.should - 1) * 100) : ""]), [3, 4, 5])
        : h("p", { class: "muted" }, x.outliers.length ? "None but letters of intent, which are listed apart below: no price paid is shown." : "None."),
      outliers(x.outliers, "this code"),
      toCheck(x.to_check, "this code", false, () => { s.remove(); openHistory(code, per); }),
      apartTiles(x),
      otherTable(x.others, "this code", false, x.others_count),
      h("div", { class: "acts" }, g && may("page:groups") ? h("button", { type: "button", class: "btn fill", onclick: () => leave("#group/" + encodeURIComponent(g.code)) }, `Open Fab group ${g.code}`) : null,
        h("button", { type: "button", class: "btn line", onclick: () => s.remove() }, "Close")),
      h("p", { class: "muted" }, "Should-cost is as Right cost has it, for the metres bought (letters of intent left out). " + (g && g.basis ? g.basis + " " : "") + "Prices are the net price on each purchase-order line (ex-mill, Rs per metre)."));
  }

  // ---------------------------------------------------------------- #group/<code>: one Fab group
  const page = { group: null };
  async function enterGroup(p) {
    await known(); if (!may("page:groups")) return;
    const code = p.arg;
    if (page.group && page.group.code === code && page.group.data) return;
    const per = page.group && page.group.code === code ? page.group.per : null;          // the period chosen stays while on the group
    page.group = { code, data: null, error: null, per };
    try { page.group.data = await api("/api/groups/" + encodeURIComponent(code) + (per ? "?" + periodQuery(per) : "")); } catch (e) { page.group.error = e.message; }
    if (state.page && state.page.id === "group") render();
  }
  // the cheapest regular mill (rules/fab_groups.py benchmark): an extra view beside the usual range, never in place of it
  function benchCell(d, m) {
    if (m.vs_cheapest === null || m.vs_cheapest === undefined) return "";
    return d.benchmark && d.benchmark.key === m.key ? "the benchmark" : pc(m.vs_cheapest);
  }
  // a benchmark far below the tool's own should-cost is more likely another quality or a one-off than a price to quote
  const BENCH_FAR = 15;           // % below should-cost
  // GP, 1 Dec 2026: a price paid includes freight and excludes GST: it is set against should-cost + freight (FR, from the
  // page's own answer); with freight not set the page says the difference includes freight
  const FR = { per_m: 0, words: "" };
  const takeFreight = d => { if (d && d.freight) Object.assign(FR, d.freight); };
  const basisNote = () => FR.words ? h("p", { class: "muted basis" }, FR.words + " ", !FR.set && may("page:prices") ? h("a", { href: "#freight" }, "Freight rates") : null) : null;
  const benchFar = (median, should) => { const s = should ? should + (FR.per_m || 0) : should; return s && median && (median / s - 1) * 100 <= -BENCH_FAR ? (median / s - 1) * 100 : null; };
  // round 7: `should` is the mill's own, from the reliable codes it was bought on (rules/fab_groups.py history); none, no sentence
  const benchWarn = (median, should, millNameOf) => { const v = benchFar(median, should); return v === null ? null : h("div", { class: "note warn bench-far" }, `${millNameOf || "Its"} median, Rs ${n2(median)}, is ${pc(v)} against the tool's should-cost of its fabrics, Rs ${n2(should)}: it may be a different quality or a one-off, so check it before quoting it to a mill.`); };
  // a price far below the tool's should-cost, said before any figure rests on it: the group's median paid (whatever the
  // number of mills), and the cheapest regular mill's median (the second review of package B, 30 Nov 2026)
  function groupWarn(d) {
    const sh = d.should && d.should.median, med = d.range && d.range.median, v = benchFar(med, sh);
    return v === null ? null : h("div", { class: "note warn bench-far" }, `The group's median price paid, Rs ${n2(med)}, is ${pc(v)} against the tool's should-cost of Rs ${n2(sh)}: the purchases may be of another quality or one-offs, or the costing may be off. Check before quoting either figure to a mill.`);
  }
  function benchWords(d) {
    const b = d.benchmark;
    if (!b) return groupWarn(d);
    if (!b.mill) return [groupWarn(d), h("p", { class: "muted" }, `Cheapest regular mill: none, as ${b.why}.`)];
    if (b.why) return [groupWarn(d), h("p", { class: "muted" }, `Cheapest regular mill: ${millName(b.mill)}, median Rs ${n2(b.median)} on ${n0(b.orders)} orders; ${b.why}.`)];
    return [groupWarn(d), !d.unreliable && b.should ? benchWarn(b.median, b.should, millName(b.mill) + "'s") : null,
      h("div", { class: "note bench" }, h("b", {}, b.saving > 0 ? `Up to Rs ${n0(b.saving)} (an upper bound) had the other ${b.others === 1 ? "mill's" : `${n0(b.others)} mills'`} metres in the period been bought at the cheapest regular mill's median. ` : "No other mill paid above the cheapest regular mill's median in the period. "),
        `Cheapest regular mill: ${millName(b.mill)}, median Rs ${n2(b.median)} a metre on ${n0(b.orders)} orders (${n0(b.metres)} m). Each mill's median is set against it in the table (beside its median against the group's median). A regular mill has purchases on at least ${b.min_orders} separate orders. ${b.caveat}`)];
  }
  // the bar a purchase was judged against: the range's top alone when its code has no reliable should-cost (round 7)
  const topOnly = (a, bar) => a.top_only ? h("span", {}, n2(bar), h("span", { class: "small muted" }, " the range's top (no reliable should-cost)")) : n2(bar);
  function renderGroup(main) {
    tip.hidden = true;
    const p = page.group || {}, d = p.data;
    const top = crumbs(["Fab groups", "#groups"], (d && d.code) || p.code || "");
    $("#selbar").hidden = true;
    if (p.error) return fillP(main, top, h("div", { class: "empty" }, p.error));
    if (!d) return fillP(main, top, h("div", { class: "empty" }, "Loading…"));
    document.title = d.code + " - RightPrice";
    const r = d.range, sh = d.should, series = millSeries(d.mills_all || d.mills), shown = new Set(series.map(x => x.key));
    const pts = d.lines.filter(l => !l.implausible).map(l => ({ date: l.date, price: l.price, metres: l.metres, inside: l.inside !== false, series: shown.has(l.mill_key) ? l.mill_key : "*", text: `${l.mill}, ${l.code}` }));
    for (const o of d.others || []) if (o.plotted && o.import) pts.push({ date: o.date, price: o.price_rs_m, metres: o.qty || 0, series: "import", inside: o.date >= d.period.from && o.date <= d.period.to, text: `import, ${o.currency} ${n2(o.price)} at ${n2(o.rate)}, ${o.mill}, ${o.code}` });
    if (pts.some(x => x.series === "import")) series.push({ key: "import", name: "Imports, in rupees on their month's rate (kept apart)", cls: "imp" });
    const choose = async per => { p.per = per; p.data = null; render(); try { p.data = await api("/api/groups/" + encodeURIComponent(p.code) + (per ? "?" + periodQuery(per) : "")); } catch (e) { p.error = e.message; } render(); };
    const marks = [sh.median ? { y: sh.median, label: "Should-cost", cls: "should" } : null, r.enough ? { y: r.median, label: "Median paid", cls: "median" } : null].filter(Boolean);
    takeFreight(d);
    // the group's dye method and its codes' PLM pattern disagree (a Yarn Dyed group costed with a print added): its should-cost
    // is not to be relied on, and that, not a saving, is the headline (the cold review of 2 Dec 2026)
    const conflict = !!d.unreliable, clash = conflict ? d.unreliable.codes : 0;       // the server's one rule, any route (recheck 2)
    // while the data conflict no should-cost figure is shown on this page (the warnings and the codes' rows neither: the recheck)
    if (conflict) d.should = Object.assign({}, d.should, { median: null });
    const vsShould = sh.median && r.median && !conflict ? (r.median / (sh.median + (FR.per_m || 0)) - 1) * 100 : null;
    const zlIn = d.outliers.filter(o => o.date >= d.period.from && o.date <= d.period.to).length;     // ZLOI follows the period too
    fillP(main, top, basisNote(),
      h("div", { class: "dhead" }, h("div", {}, h("div", { class: "small" }, `Fab group · ${n0(d.fabrics.length)} fabric ${d.fabrics.length === 1 ? "code" : "codes"} · the same construction in any colour` + (d.first ? (d.first === d.last ? ` · all bought on ${day(d.first)}` : ` · bought ${day(d.first)} to ${day(d.last)}`) : "")),
        h("h1", {}, d.code), h("div", { class: "gname" }, d.name)),
        h("div", { class: "dicons noprint" }, ib("pdf", "Print this page", () => print()),
          may("page:rightcost") ? h("a", { class: "btn line", href: "#club/" + encodeURIComponent(d.code) }, "Club orders") : null)),       // part F2.5: fabrics to order together
      d.asked ? h("p", { class: "note" }, `${d.asked.code} (${d.asked.name}) was merged into this group` + (d.asked.merged_at ? ` on ${day(d.asked.merged_at)}` : "") + (d.asked.merged_by ? ` by ${d.asked.merged_by}` : "") + `. Its code stays ${d.asked.code} and is never given to another group.`) : null,
      // codes costed with printing because their PLM pattern says print (decided on 30 Nov 2026), said under the heading, not
      // only in a hover (the cold review of 9aa559a)
      (() => { const pr = d.fabrics.filter(f => f.route_note && /^Costed as Printed/.test(f.route_note)).length, yd = d.fabrics.filter(f => f.route_note && !/^Costed as Printed/.test(f.route_note)).length;
        return pr || yd ? h("p", { class: (conflict ? "notice warn" : "note") + " printnote", role: conflict ? "alert" : null }, conflict ? h("b", {}, "Should-cost not reliable: the data conflicts. ") : null, [pr ? `${n0(pr)} ${pr === 1 ? "code is" : "codes are"} costed as Printed` : "", yd ? `${n0(yd)} ${yd === 1 ? "code is" : "codes are"} costed with a print added to the yarn dyeing` : ""].filter(Boolean).join("; ")
          + ` because ${pr + yd === 1 ? "its" : "their"} Fab library pattern says print, though the group's dye method is ${d.fields.route}. ${pr + yd === 1 ? "Its" : "Their"} should-cost includes the printing, so it is above the other codes'.`) : null; })(),
      periodBar(d, choose),
      h("div", { class: "stiles" },
        d.purchases === 0 && d.imports && d.imports.lines ? tile("Purchases", "No domestic purchase", `in the period; the group's ${n0(d.imports.lines)} import ${d.imports.lines === 1 ? "line is" : "lines are"} kept apart, below` + (zlIn ? `; ${zlIn} ${zlIn === 1 ? "letter" : "letters"} of intent in the period left out` : "")) :
        tile("Purchases", `${n0(d.purchases)}`, `${n0(d.orders)} ${d.orders === 1 ? "order" : "orders"}, ${n0(d.metres)} m in the period` + (d.outside_period ? `; ${n0(d.outside_period)} more outside it` : "") + (zlIn ? `; ${zlIn} ${zlIn === 1 ? "letter" : "letters"} of intent in the period left out` : "")),
        (() => { const bought = d.mills.filter(m => m.lines), only = d.mills.length - bought.length;
          return tile("Mills", `${bought.length}`, [bought.slice(0, 3).map(m => millName(m.name)).join(", ") + (bought.length > 3 ? ` and ${bought.length - 3} more` : ""),
            only ? `${bought.length ? only + " more" : only} with letters of intent only, not counted` : ""].filter(Boolean).join(" · ")); })(),
        tile("Median price paid", r.median ? `Rs ${n2(r.median)}` : "None", r.median ? "paid " + priceSpan(r.low, r.high) : (d.imports && d.imports.lines ? "no domestic purchase in the period" : "")),
        tile("Fab group price range", rangeWords(r), rangeSub(r, d.min_for_range) + (r.enough && d.mills.filter(m => m.lines).length === 1 ? "; one mill only: no cross-mill check" : ""), r.enough ? "" : "amber"),
        conflict ? tile("Should-cost", "Not reliable", `the group says ${d.fields.route}, ${n0(clash)} of its ${n0(d.unreliable.of)} codes' pattern in the Fab library says print: the data conflicts; correct the Fab library first`, "amber") :
        tile("Should-cost", sh.median ? `Rs ${n2(sh.median)}` : "Not costed", sh.median ? (sh.low !== sh.high ? `Rs ${n2(sh.low)} to ${n2(sh.high)} across its codes (order size, pattern); ` : "") + (d.basis || "") + (vsShould !== null ? `; the median paid is ${pc(vsShould)} against it` : "") : (sh.why_not[0] || "")),
        tile("Priced well above the group", r.enough ? (d.above.length ? `Rs ${n0(d.above_rs)}` : "None") : "No range yet", r.enough ? [d.above.length ? `on ${n0(d.buckets.well)} ${d.buckets.well === 1 ? "purchase" : "purchases"} well above` : "none well above", d.buckets.slight ? `${n0(d.buckets.slight)} slightly above` : null, d.buckets.under_own ? `${n0(d.buckets.under_own)} above the range, under their own should-cost` : null].filter(Boolean).join("; ") : "too few orders to say", d.above.length ? "red" : "")),
      h("section", { class: "sec" }, h("h2", {}, "Price over time, by mill"),
        pts.length ? priceChart({ points: pts, series, marks: conflict ? marks.filter(k => k.cls !== "should") : marks, period: d.period, band: r.enough ? { lower: r.lower, upper: r.upper, label: "Fab group price range" } : null, label: `Prices paid for ${d.code} by date and mill`, height: 300 }) : h("p", { class: "muted" }, d.imports && d.imports.lines ? "No domestic purchase on record, and no import line with an exchange rate to show in rupees." : "No purchase on record."),
        h("p", { class: "muted" }, "One dot per purchase (lines of one order at one price share a dot). " + (matchMedia("(hover: none)").matches ? "Tap" : "Point at") + " a dot for its date, price, metres, mill and code." + (r.enough ? " The band is the Fab group price range (its median, " + pc(r.lo) + " to " + pc(r.hi) + ")." : ""))),
      // the two figures side by side, in one line (the recheck of 2 Dec 2026)
      r.enough && sh.median && !conflict ? h("p", { class: "muted bandvs" }, `What was paid: the Fab group price range, Rs ${n2(r.lower)} to ${n2(r.upper)} round its median Rs ${n2(r.median)}. What it should cost: Rs ${n2(sh.median)} a metre, its codes' should-costs weighted by the metres bought` + (vsShould !== null ? `; the median paid is ${pc(vsShould)} against it.` : ".")) : null,
      apartTiles(d),
      (d.implausible || []).length ? h("div", { class: "notice warn" }, h("b", {}, `${n0(d.implausible.length)} ${d.implausible.length === 1 ? "price looks" : "prices look"} implausible, held apart: `),
        d.implausible.map(l => `${day(l.date)} ${l.code} (${l.mill}) ${n0(l.metres)} m at Rs ${n2(l.price)}/m`).join("; ") + `. More than ${n2(d.implausible[0].far)} times the group's median (or under it divided by that): check them in SAP. They are in no median, range or verdict here.`) : null,
      h("section", { class: "sec" }, h("h2", {}, "By mill"),
        !d.mills.length ? h("p", { class: "muted" }, "No domestic purchase" + (d.imports && d.imports.lines ? ": the import lines are kept apart (above, and listed below)." : ".")) :
        benchWords(d),
        h("div", { class: "millt" }, table(["Mill", "Purchases", "Orders", "Metres", "Share of metres", "Median Rs/m", "Lowest", "Highest", "Median against the group", "Median against the cheapest regular mill", "Paid above the cheapest regular mill's median, Rs (sum of each purchase)", "Above the range: well · slightly · under own should-cost", "Last bought", "Letters of intent"],
          d.mills.map(m => [millLink(m.name, m.key), n0(m.lines), n0(m.orders), n0(m.metres), m.share === null ? "" : Math.round(m.share * 100) + "%", m.median === null ? "" : n2(m.median), m.low === null ? "" : n2(m.low), m.high === null ? "" : n2(m.high),
            m.vs_group === null ? "" : pc(m.vs_group), benchCell(d, m), m.saving === null || m.saving === undefined ? "" : d.benchmark && d.benchmark.key === m.key ? "the benchmark" : n0(m.saving),
            m.buckets && r.enough ? `${n0(m.buckets.well)} · ${n0(m.buckets.slight)} · ${n0(m.buckets.under_own)}` : "", day(m.last), m.outliers.length ? h("span", { class: "nw" }, `${n0(m.outliers.length)} `, h("button", { type: "button", class: "code", title: `${m.name}'s letters of intent, in the list below`, onclick: () => { const el = document.getElementById("group-zloi"); if (el) { el.open = true; el.scrollIntoView({ behavior: "smooth", block: "start" }); } } }, "show")) : ""]), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10])),
        // long lists folded (the second review of package B: Fab-1993's page ran to 15,500 px): their counts stay in view
        d.returned && d.returned.lines && typeof returnedSection === "function" ? returnedSection(d.returned, "this group") : null,     // GP, 1 Dec 2026: learning, never prices
        d.outliers.length ? h("details", { id: "group-zloi", class: "fold" }, h("summary", {}, `Letters of intent: ${n0(d.outliers.length)} ${d.outliers.length === 1 ? "line" : "lines"}, in no figure (show)`), outliers(d.outliers, "this group", true)) : null,
        d.others_count ? [h("p", { class: "muted" }, "In no figure, by why: " + d.others_by_kind.map(([k, n]) => `${plainWhy(k)}: ${n0(n)}`).join("; ") + "."),
          h("details", { class: "fold" }, h("summary", {}, `Other order lines of this group, in no rupees-per-metre figure: ${n0(d.others_count)} (show)`), otherTable(d.others, "this group", true, d.others_count))] : null),
      h("section", { class: "sec" }, h("h2", {}, "Priced well above the group"),
        !r.enough ? h("p", { class: "muted" }, `${r.n} ${r.n === 1 ? "purchase" : "purchases"} on ${r.orders || 0} separate ${r.orders === 1 ? "order" : "orders"} in the period: too few for a Fab group price range (it needs purchases on at least ${d.min_for_range} orders, ZLOI left out), so no purchase is called high. Load more purchase files as they come.`)
          // every sentence from the one classifier's counts (rules/fab_groups.py classify: recheck 3), the purchases listed under it
          : [h("div", { class: "aboveword" }, (d.above_words || []).map(t => h("p", { class: "muted", style: "margin:4px 0" }, t))),
            d.above.length ? table(["Date", "Fabric code", "Mill", "Metres", "Price Rs/m", "Judged against Rs/m", "Above it Rs/m", "Against the median", "Above it, Rs"],
              d.above.map(a => [day(a.date), codeLink(a.code), millLink(a.mill, a.mill_key), n0(a.metres), n2(a.price), topOnly(a, a.against ?? r.upper), n2(a.above), pc(a.pct), n0(a.above_rs)]), [3, 4, 5, 6, 7, 8]) : null,
            (d.above_slight || []).length ? h("details", { class: "fold" }, h("summary", {}, `Slightly above: ${n0(d.above_slight.length)} (show)`),
              table(["Date", "Fabric code", "Mill", "Metres", "Price Rs/m", "Judged against Rs/m", "Above it Rs/m"], d.above_slight.map(a => [day(a.date), codeLink(a.code), millLink(a.mill, a.mill_key), n0(a.metres), n2(a.price), topOnly(a, a.against), n2(a.over)]), [3, 4, 5, 6])) : null,
            (d.above_range_only || []).length ? h("details", { class: "fold" }, h("summary", {}, `Above the range, under their own should-cost: ${n0(d.above_range_only.length)} (show)`),
              table(["Date", "Fabric code", "Mill", "Metres", "Price Rs/m", "Its own should-cost Rs/m", "Above the range's top Rs/m"], d.above_range_only.map(a => [day(a.date), codeLink(a.code), millLink(a.mill, a.mill_key), n0(a.metres), n2(a.price), n2(a.own), n2(a.over_top)]), [3, 4, 5, 6])) : null]),
      h("section", { class: "sec" }, h("h2", {}, "Fabric codes in this group"),
        h("p", { class: "muted" }, "Every code of the group bought is listed here, from every mill, each costed as the supplier pages cost it. " + (d.basis || "")),
        table(["Fabric code", "Mills", "Purchases", "Metres", "Last price Rs/m", "Last bought", "Should-cost Rs/m", "Merged from · order remark"],
          d.fabrics.slice(0, p.all ? undefined : 25).map(f => [codeLink(f.code), wide(f.mills.join(", ")), n0(f.lines), n0(f.metres), f.last_price === null ? "" : n2(f.last_price), day(f.last_date), f.route_note && f.should_reliable === false ? h("span", { class: "muted", title: f.route_note }, "not reliable (data conflict)") : f.should ? [f.route_note ? h("span", { title: f.route_note }, n2(f.should) + (/^Costed as Printed/.test(f.route_note) ? " (as Printed)" : " (with printing)")) : n2(f.should),
            conflict ? h("div", { class: "small grpconf" }, "Its Fab group is marked not reliable (data conflict); this fabric's own costing is fine.") : null] : h("span", { class: "muted", title: f.should_why || "" }, "not costed"),
            h("span", { class: "muted", title: f.description ? "Order remark: " + f.description : null }, (f.in_group !== d.code ? `from ${f.in_group}` : "") + (f.description ? (f.in_group !== d.code ? " · " : "") + "remark ⓘ" : ""))]), [2, 3, 4, 6]),
        d.fabrics.length > 25 && !p.all ? h("p", { class: "noprint" }, h("button", { type: "button", class: "btn line", onclick: () => { p.all = true; render(); } }, `Show all ${n0(d.fabrics.length)} codes (the 25 bought most often are shown)`)) : null),
      h("section", { class: "sec" }, h("h2", {}, "What makes this group"),
        h("dl", { class: "kv gfields" }, [["Content", d.fields.content], ["Dye method", d.fields.route], ["Weave", d.fields.weave], ["Warp", d.fields.warp], ["Weft", d.fields.weft], ["EPI x PPI", `${d.fields.epi} x ${d.fields.ppi}`], ["Finished width", d.fields.width_to && d.fields.width_to !== d.fields.width_in ? `${d.fields.width_in} to ${d.fields.width_to} in` : `${d.fields.width_in} in`], ["Finish", d.fields.finish]].map(([k, v]) => [h("dt", {}, k), h("dd", {}, String(v))])),
        h("p", { class: "muted" }, "The nine fields of each code's fabric spec, tidied (spellings of a count or a fibre made one) and then matched exactly, but for the finished width: codes whose widths are within half an inch of each other (directly or through other codes) are one group. A code whose specification is missing or incomplete is not put in any group."),
        (d.renamed || []).length ? [h("h3", {}, "Renamed"), h("ul", { class: "mon" }, d.renamed.map(x => h("li", {}, `On ${day(x.at)}: ${x.why}. It was ${x.from}; it is ${x.to}. Its code stays ${d.code}.`)))] : null,
        (d.respecified || []).length ? [h("h3", {}, "Specifications corrected"), h("ul", { class: "mon" }, d.respecified.map(m => h("li", {}, `${m.code} on ${day(m.at)}: ${m.why}.`)))] : null,
        (d.merges || []).length ? [h("h3", {}, "Merges"), h("ul", { class: "mon" }, d.merges.map(m => h("li", {}, `${m.code} ${m.why} on ${day(m.at)}${m.by ? " by " + m.by : ""}.`)))] : null,
        d.merged_in.length ? h("p", {}, "Also counted here, merged in by an admin: " + d.merged_in.map(x => `${x.code} (${x.name})`).join("; ") + ".") : null,
        d.moved_in.length || d.moved_out.length ? h("details", { class: "fold" }, h("summary", {}, h("b", {}, "Codes moved since"), ` (${n0(d.moved_in.length)} came in, ${n0(d.moved_out.length)} went out: show)`), h("ul", { class: "mon" },
          d.moved_in.map(m => h("li", {}, `${m.code} came in${m.from ? " from " + m.from : ""} on ${day(m.at)}: ${m.why}.`)),
          d.moved_out.map(m => h("li", {}, `${m.code} went ${m.to ? "to " + m.to : "out of every group"} on ${day(m.at)}: ${m.why}.`)))) : null),
      h("p", { class: "muted", style: "margin-top:18px" }, `"Priced well above the group" uses the negotiation brief's own rule: the Fab group price range is the middle half of the group's prices in the period (by default the last 12 months, ending today), kept between 5% and 10% either side of its median, and it needs purchases on at least ${d.min_for_range} separate orders. ${ZLOI_WORDS} A purchase whose code has no reliable should-cost is judged against the range's top alone. Should-cost is as Right cost has it, each code for the metres bought. ${d.basis || ""}`));
  }

  // ---------------------------------------------------------------- #groups: every Fab group, and the admin merge
  // part F3 (GP, 4 Dec 2026): searched, filtered, sorted and paged on the server (GET /api/groups). Part F3-C (GP, 7 Dec
  // 2026, "One table: Right cost's"): on Right cost's table (RP.table, web/pages/rightcost-table.js), as the Fab library,
  // Purchase lines and the Supplier list: its toolbar (like and exact search, "Showing X of Y records", cards or list, saved
  // views, sort, the Filters panel with "Bought in the last 12 months", ⋮ with Export as shown and the ticked rows), the tick
  // column, the Columns panel, the next 100 on the reader's own scroll, cards on a phone. The columns and figures as before.
  const list = { ready: false, table: null, noted: false };
  const GROUP_RECENT = [["yes", "In the last 12 months"], ["no", "Not in the last 12 months"]];
  const groupsTable = () => list.table || (list.table = RP.table({
    id: "groups", label: "Fab groups", code: "code",
    key: g => g.code, title: g => g.code,
    open: g => { if (may("page:groups")) leave("#group/" + encodeURIComponent(g.code)); },
    // the ids are the server's download columns (rules/table_tool.py GROUP_COLS); the server sorts by each
    columns: [
      { id: "code", header: "Fab group", width: 110, pin: true, sort: true, firstDir: "asc", cell: g => groupLink(g.code), value: g => g.code },
      { id: "name", header: "Construction", width: 360, wrap: true, sort: true, firstDir: "asc", cell: g => g.name, value: g => g.name || null },
      { id: "codes", header: "Codes", width: 80, num: true, sort: true, cell: g => n0(g.codes), value: g => g.codes },
      { id: "purchases", header: "Purchases (all dates)", width: 120, num: true, sort: true, cell: g => n0(g.purchases), value: g => g.purchases },
      { id: "metres", header: "Metres (all dates)", width: 120, num: true, sort: true, cell: g => n0(g.metres), value: g => g.metres },
      { id: "median", header: "Median Rs/m, last 12 months", width: 140, num: true, sort: true, cell: g => g.median === null ? h("span", { class: "muted" }, "none in 12 months") : n2(g.median), value: g => g.median },
      { id: "last", header: "Last bought", width: 110, sort: true, firstDir: "desc", cell: g => day(g.last), value: g => g.last ? String(g.last).slice(0, 10) : null },
      { id: "orders", header: "Orders (all dates)", width: 110, num: true, sort: true, hidden: true, cell: g => n0(g.orders), value: g => g.orders },
    ],
    source: RP.grid.server("/api/groups", { rows: "groups" }),
    download: p => "/api/groups/download?" + p,
    exportShown: { url: "/api/lists/fab-groups/download", method: "POST" },          // the ticked groups (RP.table POSTs them; the method named for check_server's reading of the calls)
    search: { placeholder: "Search a code or the construction (e.g. Twill 40s)", label: "Search the Fab groups",
      like: "Search: the code or the construction contains the words", exact: "Exact search: the Fab group code is one of those typed", exactWord: "Exact code" },
    sort: { field: "purchases", dir: "desc" },
    filters: [{ id: "recent", label: "Bought", values: () => GROUP_RECENT.map(([v, w]) => [v, w, null]) }],
    views: [{ name: "Default", filters: {} }, { name: "Bought in the last 12 months", filters: { recent: ["yes"] } }, { name: "Not bought in the last 12 months", filters: { recent: ["no"] } }],
    card: g => ({ code: g.code, side: `${n0(g.codes)} ${g.codes === 1 ? "code" : "codes"}`, desc: g.name, icon: "fabric",
      figs: [["Purchases", n0(g.purchases)], ["Metres", n0(g.metres)], ["Median Rs/m, 12 months", g.median === null ? "none" : n2(g.median)], ["Last bought", day(g.last)]] }),
    // the words above the table (the counts, the merged groups) drawn once the first answer is in, or again after a merge;
    // a further page only adds rows (the scroll kept)
    onLoad: L => { if (state.page && state.page.id === "groups" && list.ready && (!list.noted || !L.el.isConnected || (L.error && !L.data))) render(); },
    empty: () => "No Fab groups yet: load a purchase file first.",
  }));
  async function enterGroups() {
    await known(); if (!may("page:groups")) return;
    list.ready = true; list.noted = false;
    groupsTable().reload();
    render();
  }
  // a group's name for the merge box: asked for (the list holds only the page in view)
  const groupNamed = async code => {
    try { const d = await api("/api/groups?" + new URLSearchParams({ code, limit: "1" })); return d.groups[0] || null; }
    catch (e) { return null; }
  };
  function renderGroups(main) {
    tip.hidden = true;
    const top = crumbs("Fab groups");
    $("#selbar").hidden = true;
    const g = groupsTable(), d = g.data;
    if (g.error && !d && needsDb(g.error)) return fillP(main, top, h("h1", { class: "ptitle" }, "Fab groups"), h("p", { class: "note" }, g.error));
    if (!list.ready) return fillP(main, top, h("div", { class: "empty" }, "Loading…"));
    list.noted = !!d;
    const a = h("input", { type: "text", placeholder: "F0012", "aria-label": "The group to merge" }), b = h("input", { type: "text", placeholder: "F0003", "aria-label": "The group to merge it into" });
    const merge = async () => {
      const from = a.value.trim(), into = b.value.trim();
      if (!from || !into) return toast("Give both Fab group codes", false);
      const [ga, gb] = await Promise.all([groupNamed(from), groupNamed(into)]);
      const ok = await confirmBox(`Merge ${from} into ${into}?`, [h("p", {}, `${from}: ${ga ? ga.name : "?"}`), h("p", {}, `into ${into}: ${gb ? gb.name : "?"}`),
        h("p", { class: "muted" }, `From now on the codes of ${from} count in ${into}, and its page says so. The code ${from} is kept and never given to another group. It can be undone below.`)], "Merge");
      if (!ok) return;
      const send = body => api("/api/groups/merge", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      try {
        let res = await send({ code: from, into });
        if (res.needs_confirm) {
          const sure = await confirmBox(`${res.code} and ${res.into} are different cloths?`, [h("p", { class: "err" }, res.detail),
            h("ul", { class: "mon" }, res.differences.map(x => h("li", {}, `${x.field}: ${x.a} against ${x.b}`))),
            h("p", {}, "Width and finish may differ in a merge; these may not, unless the two really are one cloth. Merge anyway?")], "Merge anyway");
          if (!sure) return;
          res = await send({ code: from, into, confirm: true });
        }
        toast(`${res.merged} merged into ${res.into}`); page.group = null; reloadCosts(); await enterGroups();
      } catch (e) { toast(e.message, false); }
    };
    const undo = async code => {
      if (!await confirmBox(`Undo the merge of ${code}?`, [h("p", {}, `${code} counts on its own again.`)], "Undo the merge")) return;
      try { await api("/api/groups/unmerge", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ code }) }); toast(`${code} is on its own again`); page.group = null; reloadCosts(); await enterGroups(); }
      catch (e) { toast(e.message, false); }
    };
    const c = d ? d.counts : null;
    fillP(main, top, h("div", { class: "headrow" }, h("h1", { class: "ptitle" }, "Fab groups")),
      c ? about(h("div", { class: "muted leadbox" }, h("p", { class: "lead" }, `Each Fab group is one cloth: the same construction in any colour, from any mill. ${n0(c.groups)} ${c.groups === 1 ? "group" : "groups"} of ${n0(c.fabrics_grouped)} fabric codes.`),
        how(h("p", {}, `From ${n0(c.lines)} purchase lines` + (c.first ? `, ${day(c.first)} to ${day(c.last)}` : "") + `. ${n0(c.fabrics - c.fabrics_grouped)} codes are not grouped` + (d.not_grouped.length ? ` (${d.not_grouped.map(([k, n]) => `${k}: ${n0(n)}`).join("; ")})` : "") + ". A group is the nine fields of the PLM specification: content, route, weave, warp and weft count, EPI, PPI, finished width (within half an inch) and finish.",
          " ", may("page:purchase_files") ? h("a", { href: "#purchase-files" }, "Purchase files") : null)))) : null,
      g.node(),
      may("do:merge_groups") ? h("section", { class: "sec noprint" }, h("h2", {}, "Admin: merge two Fab groups"),
        h("p", { class: "muted" }, "When two groups are really one cloth (a finish or a count written two ways), merge one into the other. When they differ in more than width or finish you are asked twice."),
        h("div", { class: "mergerow" }, h("label", {}, "Merge ", a), h("label", {}, " into ", b), h("button", { type: "button", class: "btn fill", onclick: merge }, "Merge…"))) : null,
      d && d.merged.length ? h("section", { class: "sec" }, h("h3", {}, "Merged so far"), table(["Fab group", "Construction", "Counts in", "When", "By", ""], d.merged.map(m => [m.code, wide(m.name), groupLink(m.into), day(m.merged_at), m.merged_by || "",
        may("do:merge_groups") ? h("button", { type: "button", class: "btn line", onclick: () => undo(m.code) }, "Undo") : ""]), [])) : null);
  }
  // part P2: the shell's one confirm box (web/shell-base.js), its words in this file's styles
  const confirmBox = (title, body, yes, opts) => window.confirmBox(title, body, yes, Object.assign({ wrap: "rp-purch" }, opts || {}));
  // stage 2's pages draw inside a wrapper of their own, so this file's styles (.note, .err ...) never reach other pages
  const fillP = (main, ...kids) => fill(main, h("div", { class: "rp-purch" }, ...kids));
  const reloadCosts = () => { try { load(); } catch (e) { /* the list reloads at its next look */ } };

  // ---------------------------------------------------------------- #purchase-files: the admin upload
  const files = { data: null, error: null, open: null, detail: null, timer: null, rows: 30 };
  async function enterFiles() {
    clearTimeout(files.timer);
    await known(); if (!may("page:purchase_files")) return;
    try { files.data = await api("/api/purchases/uploads"); files.error = null; } catch (e) { files.error = e.message; }
    if (!(state.page && state.page.id === "purchase-files")) return;
    const busy = (files.data && files.data.uploads || []).some(u => u.status === "queued" || u.status === "working");
    if (files.open && files.data) {
      const u = files.data.uploads.find(x => x.id === files.open);
      if (u && (!files.detail || files.detail.id !== u.id || files.detail.status !== u.status)) { try { files.detail = await api("/api/purchases/uploads/" + u.id); } catch (e) { files.detail = null; } }
    }
    if (busy) files.timer = setTimeout(() => { if (state.page && state.page.id === "purchase-files") enterFiles(); }, 2000);
    else if (files.wasBusy) { reloadCosts(); page.group = null; }
    files.wasBusy = busy;
    render();
  }
  const STATUS_WORDS = { queued: "Waiting to be read", working: "Being read", done: "Read", failed: "Failed" };
  function renderFiles(main) {
    tip.hidden = true;
    const top = crumbs("Purchase files");
    $("#selbar").hidden = true;
    const title = h("div", { class: "headrow" }, h("h1", { class: "ptitle" }, "Purchase files"));
    if (files.error) return fillP(main, top, title, h("p", { class: needsDb(files.error) ? "note" : "err" }, files.error));
    if (!files.data) return fillP(main, top, title, h("div", { class: "empty" }, "Loading…"));
    const d = files.data, c = d.counts;
    files.max = d.max_bytes;
    const [input, fileNote] = fileBox(files, h, tooBig);       // kept across redraws: a chosen file is never lost
    const send = async () => {
      if (!input.files.length) return toast("Choose the purchase-order file first", false);
      files.serverError = null; sayFile(files, tooBig);
      if (files.uploadError) return;
      const fd = new FormData(); fd.append("file", input.files[0]);
      try { const r = await api("/api/purchases/upload", { method: "POST", body: fd }); files.open = r.id; files.detail = null; input.value = ""; sayFile(files, tooBig); toast("Uploaded: it is read in the background, then every purchase is costed again"); enterFiles(); }
      catch (e) { files.serverError = e.message; sayFile(files, tooBig); }
    };
    const readAgain = async () => {
      const ids = d.read_before_every_line || [];
      if (!await confirmBox(`Read ${ids.length === 1 ? "upload" : "uploads"} ${ids.map(i => "#" + i).join(", ")} again with every line?`, [h("p", {}, "Each is read again from the file kept, oldest first, in the background, and every row is stored. Each line keeps the word of the newest file; nothing counted changes unless a file says so.")], "Read them again")) return;
      try { const r = await api("/api/purchases/read-again", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}) }); files.open = null; files.detail = null; toast(`Reading ${r.read_again.length === 1 ? "upload" : "uploads"} ${r.read_again.map(i => "#" + i).join(", ")} again with every line, in the background`); enterFiles(); }
      catch (e) { toast(e.message, false); }
    };
    const row = u => {
      const counts = u.status === "done" || u.rows_loaded !== null ? [u.rows_total !== null ? `${n0(u.rows_total)} rows` : null, u.rows_loaded !== null ? `${n0(u.rows_loaded)} order lines kept (` + [`${n0(u.rows_new || 0)} new`, `${n0(u.rows_changed || 0)} changed`, `${n0(u.rows_same || 0)} already in, the same`,
          u.rows_older ? `${n0(u.rows_older)} not used: a newer file has them (newer by what it covers, or saved later)` : null, u.rows_disagree ? `${n0(u.rows_disagree)} not used: the history disagrees and which is newer cannot be told, nor by when they were saved` : null].filter(Boolean).join(", ") + ")" : null,
        savedNote(u), u.disagree_open ? `${n0(u.disagree_open)} ${u.disagree_open === 1 ? "disagreement" : "disagreements"} open, for an admin` : null,
        (u.summary || {}).disagreements ? `${n0(u.summary.disagreements)} ${u.summary.disagreements === 1 ? "disagreement" : "disagreements"} with the history listed for an admin (open the upload)` : null, u.rows_removed ? `${n0(u.rows_removed)} removed (this newer file shows them deleted, blocked or no longer bulk)` : null,
        u.rows_outliers ? `${n0(u.rows_outliers)} ${u.rows_outliers === 1 ? "letter" : "letters"} of intent, kept apart` : null,
        u.rows_stored !== null && u.rows_stored !== undefined ? `${n0(u.rows_stored)} rows stored, of which ${n0(u.rows_other || 0)} in no figure (sample and yardage orders, deleted lines, other currencies or units: shown in the price history by type)` : null,
        (u.summary || {}).marks_filled ? `${n0(u.summary.marks_filled)} ${u.summary.marks_filled === 1 ? "line" : "lines"} held only as a mark until now (read before every line was stored) given ${u.summary.marks_filled === 1 ? "its" : "their"} figures` : null,
        u.rows_skipped !== null ? `${n0(u.rows_skipped - (u.rows_other || 0))} left out, not stored` : null].filter(Boolean).join(" · ") : "";
      return h("tr", { class: files.open === u.id ? "picked" : null },
        h("td", {}, h("button", { type: "button", class: "code", onclick: async () => { files.open = files.open === u.id ? null : u.id; files.detail = null; if (files.open) { try { files.detail = await api("/api/purchases/uploads/" + u.id); } catch (e) { toast(e.message, false); } } render(); } }, `#${u.id}`)),
        h("td", { class: "w" }, fileWords(u.filename), h("div", { class: "muted" }, `${day(u.uploaded_at)}${u.uploaded_by ? " by " + u.uploaded_by : ""}` + (u.file_date_from ? ` · ${isoWords(u.file_date_from)}` : ""))),
        h("td", { class: "w" }, h("span", { class: "upst " + u.status }, STATUS_WORDS[u.status] || u.status), u.step ? h("div", { class: "muted" }, u.step) : null, u.error ? h("div", { class: "err" }, u.error) : null),
        h("td", { class: "w" }, counts, u.status === "done" ? h("div", { class: "muted" }, `${n0(u.fabrics_new || 0)} new fabric codes, ${n0(u.groups_new || 0)} new Fab groups, ${n0(u.mills_new || 0)} new mills`) : null));
    };
    const det = files.open && files.detail && files.detail.id === files.open ? files.detail : null;
    fillP(main, top, title,
      about(h("div", { class: "muted leadbox" }, h("p", { class: "lead" }, "The purchase-order files from SAP that the purchase history is read from. Uploading is for an admin or a rates editor."),
        how("Purchase-order files, as SAP exports them (Purchasing Document, Item, Document Date, Material, Short Text, Order Quantity, Net Price, Name of Supplier, Purchasing Doc. Type, Deletion Indicator ...). Each is read in the background: the page shows where it stands. The same order line uploaded twice is one line."))),

      h("div", { class: "stiles" }, tile("Purchase lines that count", n0(c.lines), (c.first ? `bought ${day(c.first)} to ${day(c.last)}; the figures use the 12 months ${d.period ? `${day(d.period.from)} to ${day(d.period.to)}` : "to today"}; ` : "none yet; ") + `${n0(c.stored)} stored in all, with ${n0(c.outliers)} letters of intent in force, kept apart, and the other lines in no figure: see Purchase lines`),
        tile("Fabric codes", n0(c.fabrics), `${n0(c.fabrics_grouped)} in Fab groups`),
        tile("Fab groups", n0(c.groups), c.groups_merged ? `${c.groups_merged} merged into others` : "", ""), tile("Mills", n0(c.mills), "every spelling kept" + (c.plants ? `; and ${n0(c.plants)} of our own plants (stock transfers), not counted as mills` : ""))),
      // the brain (part F1): how far the costing of every purchase is
      d.costing ? costingNote(d.costing) : null,
      !d.uploads.length ? h("p", { class: "note" }, "Nothing is loaded yet. Upload SAP's purchase-order export: only bulk orders, samples and returns to the supplier are kept; every purchase is then costed in the background.") : null,
      (d.read_before_every_line || []).length ? h("div", { class: "note readagain" },
        h("p", {}, `${d.read_before_every_line.length === 1 ? "Upload" : "Uploads"} ${d.read_before_every_line.map(i => "#" + i).join(", ")} ${d.read_before_every_line.length === 1 ? "was" : "were"} read before every row of a file was stored (28 Nov 2026): ${d.read_before_every_line.length === 1 ? "it holds" : "they hold"} only the lines that count, so Purchase lines, the imports, the per-kg lines and the sampling and stock-transfer orders of ${d.read_before_every_line.length === 1 ? "that file" : "those files"} are not shown. ` +
          (may("do:upload_purchases") ? "Reading them again from the files kept stores every row; each line keeps the word of the newest file. It is never done by itself." : "An admin can read them again with every line.")),
        may("do:upload_purchases") ? h("button", { type: "button", class: "btn fill", onclick: readAgain }, "Read them again with every line") : null) : null,
      !may("do:upload_purchases") ? h("p", { class: "note" }, `Your role${typeof RPA !== "undefined" && RPA.me && RPA.me.role ? " (" + RPA.me.role + ")" : ""} may look at the uploads but not upload: that is an admin action.`) :
      h("section", { class: "sec" }, h("h2", {}, "Upload a purchase-order file"), h("div", { class: "uprow" }, input, h("button", { type: "button", class: "btn fill", onclick: send }, "Upload")),
        fileNote,
        null),
      h("section", { class: "sec" }, h("h2", {}, "Uploads"), c.disagreements ? h("p", { class: "note" }, `${n0(c.disagreements)} ${c.disagreements === 1 ? "disagreement" : "disagreements"} between a file and the history ${c.disagreements === 1 ? "is" : "are"} open, for an admin: the uploads with them are listed below, however old.`) : null,
        d.uploads.length ? h("div", { class: "gridscroll sup pgt" }, h("table", { class: "grid", style: { width: "100%" } }, h("thead", {}, h("tr", {}, ["Upload", "File", "Where it stands", "What was read"].map(t => h("th", {}, t)))), h("tbody", {}, d.uploads.map(row))))
          : h("p", { class: "muted" }, "No file uploaded yet."),
        det ? skippedView(det) : null),
      purgeSection(),
      h("details", { class: "howfold", style: "margin-top:14px" }, h("summary", {}, "How the files are read, and which file wins"), h("p", {}, "Every row of a file is stored and shown in the price history by its type; what counts in prices, ranges and verdicts is as the first test of the tool kept it: bulk orders (BO, BF), priced, in rupees, per metre, not deleted or blocked in SAP; letters of intent are kept apart and left out of every figure. The newest file wins. Which is newer is read first from what a file covers: a file was taken no earlier than its latest document date (or the report date it carries in a column of its own) and no later than it was saved; one file taken after the other for certain is newer, and that decides. Where what they cover cannot tell (a correction of the same orders, the same file saved again), the file saved later wins, exactly as a newer file does. A saved date after the upload (a clock set wrong) is not used: such a file, or one with no saved date, is taken by its upload at the latest and never wins by a saved date. A row dated after the file was saved (a forward-dated order, or a typo) is left out, listed with why, so the file keeps its saved date; a report date counts only between its latest order and its saved date. Document dates are days in India; saved times are UTC. The upload's page says which file won and why, with both saved times, and every date it did not use. Every order line keeps the word of the newest file that covered it: its figures, or that it was deleted, blocked, no longer bulk, not in rupees or not per metre; an older or earlier-saved file never changes it or brings it back. A line simply not in a newer file is never taken as cancelled: the history keeps it, so a later download covering a longer span takes each line once. Only where nothing can tell (saved at the very same moment, or either file without a saved date it can be dated by) and a file disagrees with the history, the history stands and the upload lists the disagreement, for an admin to keep or to take the file's figures. Dates in a file may be date cells or text; text is read year first, as year-month-day (2026-04-03 is 3 Apr 2026), and a date that could be read two ways is left out with why. Fabric codes are matched to their PLM specification and Fab group; a code whose specification is missing or incomplete is not grouped. The PLM specifications come from the Fab library once the PLM fabric code list is uploaded there (a list that corrects a code moves it to its Fab group and costs it again at once); before that, from the fabric list that came with RightPrice.")));
  }
  // the series not kept, deleted for good (GP, 1 Dec 2026): an admin's alone, and only with user roles on (with them off the
  // server refuses it and the owner asks Claude to run it, 2 Dec 2026): the dry run first, then the word DELETE with its plan
  const purge = { plan: null, error: null, done: null };
  function purgeSection() {
    const on = typeof RPA !== "undefined" && RPA.me && RPA.me.permissions_on;
    if (!on || !may("do:purge_purchases")) return null;
    const look = async () => { try { purge.plan = await api("/api/purchases/purge"); purge.error = null; } catch (e) { purge.error = e.message; } render(); };
    const word = h("input", { type: "text", "aria-label": "Type DELETE to delete these lines for good", placeholder: "Type DELETE", style: "width:140px" });
    const go = async () => {
      try {
        const r = await fetch("/api/purchases/purge", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ plan: purge.plan.plan, confirm: word.value.trim() }) });
        const b = await r.json(); if (!r.ok) throw new Error(b.detail || r.statusText);
        if (b.dry_run) throw new Error("Type DELETE to delete them.");
        purge.done = b; purge.plan = null; toast(`${n0(b.deleted.purchase_line || 0)} lines deleted; the backup is kept`); enterFiles();
      } catch (e) { purge.error = e.message; render(); }
    };
    const p_ = purge.plan;
    return h("section", { class: "sec purge" }, h("h2", {}, "Series not kept (an admin's action)"),
      h("p", { class: "muted" }, "Only bulk orders, samples and returns to the supplier are kept. Lines of other series read before that are in no figure; they can be deleted for good, after a backup of every row."),
      purge.error ? h("p", { class: "err", role: "alert" }, purge.error) : null,
      purge.done && purge.done.backup ? h("p", { class: "note" }, `Deleted: ${n0(purge.done.deleted.purchase_line || 0)} lines, ${n0(purge.done.deleted.mill || 0)} mills. `, h("a", { href: purge.done.backup.download, download: "" }, "Download the backup")) : null,
      !p_ ? h("button", { type: "button", class: "btn line", onclick: look }, "Look at what would be deleted (dry run)")
        : !p_.lines ? h("p", { class: "note" }, "No line of another series is held: nothing to delete.")
        : h("div", {}, h("p", {}, `${n0(p_.lines)} lines: ` + p_.by_series.map(([k, n]) => `${k}: ${n0(n)}`).join(", ") + `; ${n0(p_.mills.length)} mills left with no line.`),
            h("div", { class: "uprow" }, word, h("button", { type: "button", class: "btn fill", onclick: go }, "Delete these lines for good"))));
  }
  // FILE BOX: the file box and the words under it are made once and kept across the page's redraws (it redraws every two
  // seconds while a file is read, and redrew on choosing a file: the chosen file was lost, the cold review of 28 Nov), so a
  // chosen file stays chosen; a file too large is said at once, in place, before anything is sent. check_server.py drives
  // these two functions under node.
  function fileBox(files, h, tooBig) {
    if (!files.input) {
      files.input = h("input", { type: "file", accept: ".xlsx,.xlsm", "aria-label": "Purchase-order file" });
      files.note = h("p", { class: "muted" });
      files.input.addEventListener("change", () => { files.serverError = null; sayFile(files, tooBig); });
    }
    sayFile(files, tooBig);
    return [files.input, files.note];
  }
  function sayFile(files, tooBig) {
    const f = files.input.files && files.input.files[0];
    files.uploadError = files.serverError || (f ? tooBig(f.size, files.max, f.name) : null);
    files.note.className = files.uploadError ? "err" : "muted";
    if (files.uploadError) files.note.setAttribute("role", "alert"); else files.note.removeAttribute("role");
    files.note.textContent = files.uploadError || `Up to ${Math.floor(files.max / 1048576)} MB a file: a longer period goes in as several files, by 6 months or by year.`;
  }
  // END FILE BOX
  // TOO BIG: what a file over the limit is told on the screen at once, before it is sent (as rules/purchases.py too_big;
  // check_server.py runs this function and compares the two)
  function tooBig(size, max, name) {
    return size > max ? `${name} is ${(size / 1048576).toFixed(1).replace(/\.0$/, "")} MB: larger than ${Math.floor(max / 1048576)} MB, the most read at once. Split it in SAP by 6 months or by year, and upload each part.` : null;
  }
  // END TOO BIG
  // what the saved date decided (GP, 28 Nov 2026): where what two files cover cannot tell which is newer, the file saved
  // later wins; the upload's page says which won and why, with both saved times
  // the upload of the purchase orders that came with RightPrice is named so (the name kept says "the purchase file that came with the code")
  const fileWords = n => String(n || "").replace(/\s*\(the purchase file that came with the code[^)]*\)/, " (the purchase orders that came with RightPrice)");
  const utc = t => `${day(t.slice(0, 10))}, ${t.slice(11, 16)} UTC`;
  // the server's words about a file carry ISO dates ("orders up to 2026-11-25; saved 2026-11-23 05:48 UTC"): said as "25 Nov 2026"
  const isoWords = text => String(text || "").replace(/\b(\d{4}-\d{2}-\d{2})(?:[T ](\d{2}:\d{2})(?::\d{2}(?:\.\d+)?)?)?/g, (m, d, t) => day(d) + (t ? ", " + t : ""));
  const savedWhen = x => (x.report_used ? `taken on ${day(x.report_used.slice(0, 10))} (the report date it carries), ` : "") +
    (x.covers_saved ? `saved ${utc(x.covers_saved)}` : "with no saved date it can be dated by");
  const upName = x => `upload #${x.id}${x.filename ? " (" + x.filename + ")" : ""}`;
  const nLines = k => `${n0(k)} ${k === 1 ? "line" : "lines"}`;
  function savedNote(u) {
    const s = u.summary || {}, won = (s.saved_later_than || []).reduce((a, x) => a + x.lines, 0), lost = (s.saved_earlier_than || []).reduce((a, x) => a + x.lines, 0);
    return won || lost ? [won ? `saved later than another file covering the same orders: its word taken on ${nLines(won)}` : null,
      lost ? `${nLines(lost)} where a file covering the same orders, saved later, stands` : null].filter(Boolean).join("; ") + " (open the upload)" : null;
  }
  function savedView(u) {
    const s = u.summary || {}, later = s.saved_later_than || [], earlier = s.saved_earlier_than || [];
    if (!later.length && !earlier.length) return null;
    return [h("h3", {}, "Decided by when the files were saved"),
      h("p", { class: "muted" }, "What these files cover cannot tell which is newer (each could have been taken before the other), so the file saved later wins, as a newer file does: its figures, and the lines it shows deleted or no longer bulk."),
      later.map(x => h("p", {}, `This file won on ${nLines(x.lines)} over ${upName(x)}, because it was saved later: this file ${savedWhen(u)}; ${upName(x)} ${savedWhen(x)}. This file's word replaced that one's.`)),
      earlier.map(x => h("p", {}, `${upName(x)} won on ${nLines(x.lines)} where this file says otherwise, because it was saved later: ${upName(x)} ${savedWhen(x)}; this file ${savedWhen(u)}. Its word stands there; this file's is not used.`))];
  }
  // what a file and the history disagree on (which is newer could not be told, nor by the saved dates): listed, to keep or to take the file's
  const side = x => x.code ? `${x.code} · ${day(x.date)} · ${x.type} · ${x.mill} · ${n0(x.metres)} m at Rs ${n2(x.price)}` + (x.removed ? ` (not counted: ${x.removed})` : "") : `not counted: ${x.removed || "no figures"}`;
  function disagreeView(u) {
    if (!u.disagree_count) return null;
    const settle = async take => {
      if (!(await confirmBox(take === "file" ? "Take this file's figures?" : "Keep the history's figures?", take === "file" ? `Take this file's figures for the ${u.disagree_open} lines still open? Each line the history still holds as it did then takes this file's word.` : `Keep the history's figures for the ${u.disagree_open} lines still open?`, take === "file" ? "Take this file's" : "Keep the history's"))) return;
      try { const r = await api("/api/purchases/disagreements", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ upload_id: u.id, take }) }); toast(`Settled ${r.settled}: ${r.took} kept` + (r.left_as_they_are ? `; ${r.left_as_they_are} left as they are (decided since)` : "")); files.detail = null; enterFiles(); }
      catch (e) { toast(e.message, false); }
    };
    return [h("h3", {}, `This file and the history disagree on ${n0(u.disagree_count)} ${u.disagree_count === 1 ? "line" : "lines"}`),
      h("p", { class: "muted" }, "Which of the two is newer could not be told: not from what they cover (their latest document dates, a report date), and not from when they were saved, because they were saved at the very same moment, or one of them has no saved date it can be dated by (none, or one after it was uploaded). So nothing was guessed: the history's figures were kept." +
        (u.disagree_open ? " An admin can keep them, or take this file's." : u.disagreements.some(x => x.settled_as === "file") ? " Settled: this file's figures were taken." : " Settled: the history's figures were kept.")),
      u.disagree_open && may("do:upload_purchases") ? h("div", { class: "acts" }, h("button", { type: "button", class: "btn line", onclick: () => settle("kept") }, "Keep the history's figures"), h("button", { type: "button", class: "btn fill", onclick: () => settle("file") }, "Take this file's figures")) : null,
      table(["Order", "Item", "Kept (from)", "This file says", "Settled"], u.disagreements.map(x => [x.po, x.item, wide(side(x.kept) + (x.kept.file ? ` [${x.kept.file}]` : "")), wide(side(x.file)), x.settled_at ? `${day(x.settled_at)}${x.settled_by ? " by " + x.settled_by : ""}: ${x.settled_as === "file" ? "this file's taken" : "the history's kept"}` : "open"]), []),
      u.disagree_count > u.disagreements.length ? h("p", { class: "muted" }, `The first ${u.disagreements.length} are shown; settling covers all ${n0(u.disagree_count)}.`) : null];
  }
  function skippedView(u) {
    const s = u.summary || {};
    const fut = (u.skipped || []).filter(x => x.kind === "Dated after the file was saved"), notes = s.dating_notes || [], ch = s.changed_lines || [];
    const brief = x => x.removed ? `not counted: ${x.removed}` : `${day(x.date)} · ${x.type} · ${n0(x.metres)} m at Rs ${n2(x.price)}`;
    const noSpec = (s.not_grouped || []).filter(([k]) => /PLM specification/.test(k)).reduce((a, [, n]) => a + n, 0);
    return h("div", { class: "updetail" }, h("h3", {}, `Upload #${u.id}: ${fileWords(u.filename)}`), savedView(u), disagreeView(u),
      u.status === "done" ? h("p", {}, `Already in the history: ${n0(u.rows_same || 0)} order lines, the same in this file (one line each, counted once). Updated by this file: ${n0((u.rows_changed || 0) + (u.rows_removed || 0))}` +
        ((u.rows_changed || 0) + (u.rows_removed || 0) ? ` (${n0(u.rows_changed || 0)} with its newer figures, ${n0(u.rows_removed || 0)} it shows no longer bought)` : "") + ". New: " + n0(u.rows_new || 0) + ".") : null,
      (s.price_checks || []).length ? h("p", { class: "note" }, `${n0(s.price_checks.length)} ${s.price_checks.length === 1 ? "price is" : "prices are"} held apart to check in SAP (counted nowhere until an admin counts ${s.price_checks.length === 1 ? "it" : "them"}, in the price popup of the code): ` +
        s.price_checks.slice(0, 5).map(x => `${x.code} ${x.po}/${x.item} at Rs ${n2(x.price)} (the others' median Rs ${n2(x.reference)})`).join("; ") + (s.price_checks.length > 5 ? `; and ${n0(s.price_checks.length - 5)} more` : "") + ".") : null,
      s.read_again_own ? h("p", { class: "note" }, `Read again from the start after the server restarted: ${n0(s.read_again_own)} of the lines counted as already in had been written by this file's own first reading, before the restart.`) : null,
      ch.length ? table(["Order", "Item", "Was", "Now (this file)"], ch.map(x => [x.po, x.item, wide(brief(x.was)), wide(brief(x.now))]), []) : null,
      ch.length && ch.length < (u.rows_changed || 0) + (u.rows_removed || 0) ? h("p", { class: "muted" }, `The first ${ch.length} are shown.`) : null,
      noSpec ? h("p", { class: "note" }, `${n0(noSpec)} ${noSpec === 1 ? "code has" : "codes have"} no PLM specification, or an incomplete one: ${noSpec === 1 ? "its lines are" : "their lines are"} loaded and counted in ${noSpec === 1 ? "its" : "their"} prices like any other, with the construction blank (not in a Fab group, no should-cost).`) : null,
      notes.filter(t => !/left out \(check them in SAP\)/.test(t)).length ? h("p", { class: "note" }, "Dates not used to put this file in order: " + notes.filter(t => !/left out \(check them in SAP\)/.test(t)).join("; ") + ".") : null,
      (s.series_skipped || []).length ? h("p", { class: "note series-skipped" }, `Not kept: ${n0(s.series_skipped.reduce((a, x) => a + x[1], 0))} rows of other order series (only bulk 331 and M33, and sample 321 and M70, are kept: GP, 1 Dec 2026), not stored: ` + s.series_skipped.map(([k, n]) => `${k}: ${n0(n)}`).join(", ") + ".") : null,
      s.future_count ? h("p", { class: "note" }, `${n0(s.future_count)} ${s.future_count === 1 ? "row is" : "rows are"} dated after the file was saved (a forward-dated order, or a typo), so ${s.future_count === 1 ? "it is" : "they are"} left out and the file keeps its saved date: check ${s.future_count === 1 ? "it" : "them"} in SAP. ` +
        (fut.length ? fut.slice(0, 5).map(x => `row ${x.row} (order ${x.po}/${x.item}): ${x.why}`).join("; ") + (s.future_count > 5 ? `; and ${n0(s.future_count - 5)} more (in the rows left out below)` : "") : "")) : null,
      u.status === "done" ? h("p", {}, `Order lines dated ${day(s.first)} to ${day(s.last)}, from ${n0(s.mills)} ${s.mills === 1 ? "spelling of a mill" : "mill spellings"}, for ${n0(s.fabrics)} fabric codes: ${n0(s.grouped)} in Fab groups, ${n0(s.costed)} costed.` +
        (s.not_grouped && s.not_grouped.length ? ` Not grouped: ${s.not_grouped.map(([k, n]) => `${k}: ${n0(n)}`).join("; ")}.` : "")) : null,
      u.status === "done" && u.rows_stored !== null && u.rows_stored !== undefined ? h("p", {}, `Stored: ${n0(u.rows_stored)} rows. They count in prices, ranges and verdicts: ${n0((u.rows_loaded || 0) - (u.rows_outliers || 0))} (bulk orders BO and BF, in rupees per metre)` +
        `; kept apart: ${n0(u.rows_outliers || 0)} letters of intent; in no figure, shown in the price history by type: ${n0(u.rows_other || 0)}` + ((s.other_by_kind || []).length ? ` (${s.other_by_kind.map(([k, n]) => `${k}: ${n0(n)}`).join("; ")})` : "") + ".") : null,
      u.skipped_count ? [h("p", {}, `Not counted: ${n0(u.skipped_count)} rows, ${n0(u.skipped_count - (u.rows_other || 0))} of them left out, not stored (no order number, repeated, no material or supplier, a date that cannot be read). ` + (s.skipped_by_kind || []).map(([k, n]) => `${k}: ${n0(n)}`).join("; ") + ".",
        " ", h("a", { href: `/api/purchases/skipped/${u.id}`, download: "" }, "Download every row not counted (Excel)")),
      table(["Row", "Order", "Item", "Material", "Why it is not counted", "Stored"], u.skipped.slice(0, files.rows).map(x => [String(x.row), x.po, x.item, x.material, wide(x.why), x.stored ? "stored, in the price history" : "left out"]), [0]),
      u.skipped.length > files.rows ? h("p", {}, h("button", { type: "button", class: "btn line", onclick: () => { files.rows = u.skipped.length; render(); } }, `Show the first ${u.skipped.length}`)) : null,
      u.skipped_count > Math.min(files.rows, u.skipped.length) ? h("p", { class: "muted" }, `The first ${Math.min(files.rows, u.skipped.length)} are shown; the download has ${u.skipped_listed < u.skipped_count ? "the first " + n0(u.skipped_listed) + " (the counts above cover all " + n0(u.skipped_count) + ")" : "all " + n0(u.skipped_count)}.`) : null] : (u.status === "done" ? h("p", { class: "muted" }, "No row was left out.") : null));
  }

  // ---------------------------------------------------------------- #purchase-lines: every stored line, filtered (GP, 28 Nov 2026)
  // Filtered and paged on the server (it stays quick with a million lines); the download has what is filtered. The
  // table of order types is on this page too: a rates editor or an admin corrects it, and the lines are counted again.
  // Part F3-C (GP, 7 Dec 2026, "One table: Right cost's"): the lines are the one table, Right cost's (RP.table in
  // web/pages/rightcost-table.js): its toolbar, saved views, sort, Filters panel, Columns panel, ⋮ (Export as shown and the
  // ticked rows), cards, a phone's rows, the next page on the reader's own scroll. The page's own filters are in its Filters
  // panel; "Lines that count" (the default) and "All lines" are its saved views.
  const pl = { types: null, ready: false, table: null, skip: null, noted: false };
  const PL_LABELS = { order_type: "Order type", sourcing: "Mode of sourcing", unit: "Unit", currency: "Currency", month: "Month", mill: "Mill", counts: "Counts in the figures", group: "Fab group", code: "Fabric code" };
  const PL_TEXT = ["group", "code"];
  const PL_DEFAULT = { counts: ["counts"] };
  // the filters are kept in the address (#purchase-lines/<filters>), so a reload, a bookmark or Back keeps them, and in the
  // table's view in this browser, so the page opens again on the filters last used;
  // it opens on the lines that count (domestic bulk orders per metre, priced: what prices, ranges and verdicts rest on);
  // "All lines" is one click away and its own address (#purchase-lines/all)
  const plIsDefault = f => JSON.stringify(f || {}) === JSON.stringify(PL_DEFAULT);
  const plQuery = f => Object.entries(f).flatMap(([k, v]) => (Array.isArray(v) ? v : [v]).map(x => `${k}=${encodeURIComponent(x)}`)).join("&");
  const plAddress = f => plIsDefault(f) ? "#purchase-lines" : "#purchase-lines/" + (Object.keys(f).length ? encodeURIComponent(plQuery(f)) : "all");
  const plParse = arg => {          // the address's filters (the route has decoded it once: what is left is the query; "all": none)
    const f = {};
    for (const [k, v] of new URLSearchParams(arg)) {
      if (!(k in PL_LABELS) || !v.trim() || v.length > 200) continue;
      if (PL_TEXT.includes(k)) f[k] = v.trim(); else if (!(f[k] || []).includes(v)) f[k] = (f[k] || []).concat([v]);
    }
    return f;
  };
  const sameF = (a, b) => JSON.stringify(Object.entries(a || {}).sort()) === JSON.stringify(Object.entries(b || {}).sort());
  // a line with no price (a stock transfer between own plants is priced 0): said, never "Rs 0.00"
  const noPrice = r => !r.price ? h("span", { class: "muted" }, r.order_type === "Stock transfer" ? "transfer, no price" : "no price") : null;
  const lineRs = r => noPrice(r) ? "" : r.price_rs === null ? h("span", { class: "muted", title: r.rate_why || "" }, r.rate_why ? "no rate yet" : "") : n2(r.price_rs);
  const facet = L => (L.data && L.data.facets) || {};
  const linesTable = () => pl.table || (pl.table = plMake());
  function plMake() {
    // the table tool's earlier view of this list (part F3, "rp-grid:purchase-lines:v1"), read once by RP.table: its "all"
    // (every line chosen, no filter) is no filter of the new table, so it is read here first and opens All lines
    let wasAll = false;
    try { const old = localStorage.getItem("rp-table:purchase-lines:v1") === null && JSON.parse(localStorage.getItem("rp-grid:purchase-lines:v1") || "null");
      wasAll = !!(old && old.v === 1 && old.filters && typeof old.filters === "object" && old.filters.all); } catch (e) { wasAll = false; }
    const L = RP.table({
      id: "purchase-lines", label: "Purchase lines", code: "code",
      key: r => `${r.po}/${r.item}`, title: r => `order ${r.po}/${r.item}`,
      open: r => { if (r.code) openHistory(r.code); },
      // the ids are the server's download columns (rules/purchase_lines.py _line_cols); sort: true where the server sorts
      columns: [
        { id: "date", header: "Date", width: 104, pin: true, sort: true, firstDir: "desc", cell: r => day(r.date) },
        { id: "order", header: "Order", width: 130, sort: true, firstDir: "desc", cell: r => `${r.po}/${r.item}` },
        { id: "code", header: "Fabric code", width: 130, sort: true, cell: r => r.code ? codeLink(r.code) : "" },
        { id: "mill", header: "Mill", width: 200, sort: true, wrap: true, cell: r => r.mill || "" },
        // round 7: SAP's own document type is for the admin who maps it (Order types, below); everyone else reads the order type
        { id: "sap_type", header: "SAP type", width: 80, sort: true, can: () => may("do:edit_rates"), cell: r => r.sap_type },
        { id: "order_type", header: "Order type", width: 120, cell: r => r.order_type },
        { id: "sourcing", header: "Sourcing", width: 110, sort: true, cell: r => r.sourcing + (r.currency && r.currency !== "INR" ? `, ${r.currency}` : "") },
        { id: "qty", header: "Quantity", width: 110, num: true, sort: true, cell: r => qtyWords(r) },
        { id: "unit", header: "Unit", width: 70, sort: true, hidden: true, cell: r => r.unit },
        { id: "price", header: "Price", width: 130, num: true, sort: true, cell: r => noPrice(r) || priceWords(r) },
        { id: "currency", header: "Currency", width: 80, sort: true, hidden: true, cell: r => r.currency },
        { id: "rate", header: "Rate", width: 80, num: true, cell: r => r.rate === null ? "" : n2(r.rate) },
        { id: "price_rs", header: "Price Rs", width: 100, num: true, cell: r => lineRs(r) },
        { id: "value_rs", header: "Value Rs", width: 110, num: true, cell: r => r.value_rs === null || noPrice(r) ? "" : n0(r.value_rs) },
        { id: "counts", header: "Counts", width: 150, wrap: true, cell: r => r.counts ? "yes" : h("span", { class: "muted", title: r.why || "" }, "no: " + (r.why || "")) },
        { id: "why", header: "Why not", width: 200, wrap: true, hidden: true, cell: r => r.why || "" },
        { id: "group", header: "Fab group", width: 110, cell: r => r.group ? groupLink(r.group) : "" },
        { id: "construction", header: "Construction", width: 260, wrap: true, cell: r => h("span", { class: "muted" }, r.construction || "") },
      ],
      source: RP.grid.server("/api/purchases/lines", { rows: "rows" }),
      download: p => "/api/purchases/lines/download?" + p,
      exportShown: { url: "/api/lists/purchase-lines/download", method: "POST" },          // the ticked lines (RP.table POSTs them; the method named for check_server's reading of the calls)
      search: { placeholder: "Fabric code, mill or order number", label: "Search the purchase lines",
        like: "Search: the fabric code, the mill or the order (PO) number contains", exact: "Exact search: the fabric code matches exactly", exactWord: "Exact code" },
      sort: { field: "date", dir: "desc" },
      filters: [
        { id: "order_type", label: PL_LABELS.order_type, values: L => (facet(L).order_types || []).map(([v, n]) => [v, v, n]) },
        { id: "sourcing", label: PL_LABELS.sourcing, values: () => [["Domestic", "Domestic", null], ["Import", "Import", null]] },
        { id: "unit", label: PL_LABELS.unit, values: L => (facet(L).units || []).filter(([v]) => v).map(([v, n]) => [v, unitLabel(v), n]) },
        { id: "currency", label: PL_LABELS.currency, values: L => (facet(L).currencies || []).filter(([v]) => v).map(([v, n]) => [v, v, n]) },
        { id: "month", label: PL_LABELS.month, values: L => (facet(L).months || []).map(([v, n]) => [v, monthWords(v), n]) },
        { id: "mill", label: PL_LABELS.mill, values: L => (facet(L).mills || []).map(([v, n]) => [v, v, n]) },
        { id: "counts", label: PL_LABELS.counts, values: () => [["counts", "Yes", null], ["apart", "No: kept apart (in no rupees-per-metre figure)", null]] },
        { id: "group", label: PL_LABELS.group, text: true, placeholder: "F0012" },
        { id: "code", label: PL_LABELS.code, text: true, placeholder: "A fabric code" },
      ],
      views: [{ name: "Default", filters: PL_DEFAULT }, { name: "Lines that count", filters: PL_DEFAULT }, { name: "All lines", filters: {} }],
      card: r => ({ code: r.code || `${r.po}/${r.item}`, side: day(r.date), desc: [r.mill || "", r.order_type, `${r.po}/${r.item}`].filter(Boolean).join(" · "), icon: "fabric",
        figs: [["Quantity", qtyWords(r)], ["Price", noPrice(r) || priceWords(r)], ["Price Rs", lineRs(r)], ["Counts", r.counts ? "yes" : "no"]],
        lines: [r.group ? h("span", {}, "Fab group ", groupLink(r.group)) : null] }),
      onLoad: () => plRefresh(),
      // the address follows the filters (a reload, a bookmark or Back keeps them); the page's own words above the table too
      onFilters: L => { const to = plAddress(L.filters); if (location.hash !== to && state.page && state.page.id === "purchase-lines") { pl.skip = to; location.hash = to; } else plRefresh(); },
      empty: () => "No purchase line yet.",
    });
    // a browser that never chose (or whose kept view was damaged, or emptied by hand): the lines that count
    if (wasAll) { L.filters = {}; L.saved = "All lines"; L.keep(); }
    else if (!Object.keys(L.filters).length && L.saved === "Default") { L.filters = JSON.parse(JSON.stringify(PL_DEFAULT)); L.saved = "Lines that count"; L.keep(); }
    return L;
  }
  // what the table's answer or filters change on the page (the words above it), without drawing the table again (its scroll kept)
  function plRefresh() {
    if (!(state.page && state.page.id === "purchase-lines") || !pl.ready) return;
    const L = linesTable(), was = document.querySelector(".main .rp-purch .plshown");
    if (!L.el.isConnected || !was || (L.data && !pl.noted) || (L.error && !L.data && needsDb(L.error))) return render();
    was.replaceWith(plShown(L));
  }
  async function enterLines() {
    await known(); if (!may("page:purchase_lines")) return;
    const L = linesTable();
    const arg = (state.page && state.page.arg) || "";
    pl.ready = true;
    if (pl.skip && location.hash === pl.skip) { pl.skip = null; if (!L.el.isConnected) render(); return; }     // the table changed the address itself: it has asked already
    pl.skip = null;
    if (!arg && !plIsDefault(L.filters)) { location.hash = plAddress(L.filters); return; }      // the filters last used, in the address
    api("/api/purchases/order-types").then(t => { pl.types = t; if (state.page && state.page.id === "purchase-lines") render(); }).catch(() => { /* the table says */ });
    const f = arg ? plParse(arg) : L.filters;
    if (!sameF(f, L.filters)) L.setFilters(f); else L.reload();
    if (!L.el.isConnected) render();
  }
  // what is shown, said plainly above the list, with the way to the rest
  function plShown(L) {
    const p = plShownLine(L), cut = L.search.active && L.data && L.data.search_note;          // a search cut short by the server: said
    if (cut) p.append(h("span", { class: "muted plcut" }, cut));
    return p;
  }
  function plShownLine(L) {
    const f = L.filters, allBtn = h("button", { type: "button", class: "btn line", onclick: () => L.applySaved("All lines") }, "All lines");
    const words = (k, v) => (Array.isArray(v) ? v : [v]).map(x => k === "counts" ? (x === "counts" ? "yes" : "no (kept apart)") : k === "month" ? monthWords(x) : x).join(", ");
    return plIsDefault(f) ? h("p", { class: "plshown" }, h("b", {}, "Showing the lines that count in prices: "), "domestic bulk orders per metre, priced; letters of intent and prices held apart to check (far from the code’s other prices) left out. The same lines as “Purchase lines that count” on Purchase files. ", allBtn)
      : !Object.keys(f).length ? h("p", { class: "plshown" }, h("b", {}, "Showing all lines"), " (stock transfers, samples, letters of intent, imports and returns too). ",
        h("button", { type: "button", class: "btn line", onclick: () => L.applySaved("Lines that count") }, "Only the lines that count"))
      : h("p", { class: "plshown" }, h("b", {}, "Filtered: "), Object.entries(f).map(([k, v]) => `${PL_LABELS[k] || k} = ${words(k, v)}`).join("; ") + ". ", allBtn);
  }
  function renderLines(main) {
    tip.hidden = true;
    $("#selbar").hidden = true;
    const top = crumbs("Purchase lines"), title = h("div", { class: "headrow" }, h("h1", { class: "ptitle" }, "Purchase lines"));
    const L = linesTable(), d = L.data;
    if (L.error && !d && needsDb(L.error)) return fillP(main, top, title, h("p", { class: "note" }, L.error));
    if (!pl.ready) return fillP(main, top, title, h("div", { class: "empty" }, "Loading…"));
    pl.noted = !!d;
    fillP(main, top, title, about(h("div", { class: "muted leadbox" }, h("p", { class: "lead" }, "Every order line of the purchase files, as in the orders. Only some count in prices, ranges and verdicts."), d ? how(d.note) : null)), plShown(L),
      L.node(), orderTypes());
  }
  function orderTypes() {
    const t = pl.types;
    if (!t) return null;
    const edit = may("do:edit_rates");
    const put = async (sap_type, category) => {
      try { const r = await api("/api/purchases/order-types", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ sap_type, category }) });
        toast(`${r.sap_type} is ${r.category} now` + (r.lines_now_counted || r.lines_now_apart ? `: ${n0(r.lines_now_counted)} lines count, ${n0(r.lines_now_apart)} kept apart` : "")); reloadCosts(); page.group = null; enterLines(); }
      catch (e) { toast(e.message, false); }
    };
    const pick = (sap, now) => edit ? h("select", { "aria-label": `Order type of ${sap}`, onchange: e => put(sap, e.target.value) }, (now ? [] : [h("option", { value: "" }, "Other (not in the table)")]).concat(t.categories.map(cat => h("option", { value: cat, selected: cat === now ? true : null }, cat)))) : (now || "Other");
    return h("section", { class: "sec" }, h("h2", {}, "Order types"), h("p", { class: "muted" }, t.rule + (edit ? " Changing one counts its lines again at once." : " A rates editor or an admin changes them.")),
      table(["SAP type", "Order type", "Lines", "From"], t.types.map(x => [x.sap_type, pick(x.sap_type, x.category), n0(x.lines), wide(h("span", { class: "muted" }, x.basis + (x.changed_by ? `, ${x.changed_by}` : "") + (x.basis.startsWith("Set") ? ` on ${day(x.changed_at)}` : "")))]), [2]),
      t.not_in_table.length ? [h("h3", {}, "Types the history has that the table does not (counted as Other)"),
        table(["SAP type", "Order type", "Lines"], t.not_in_table.map(x => [x.sap_type || "(blank)", x.sap_type ? pick(x.sap_type, null) : "Other", n0(x.lines)]), [2])] : null);
  }

  // ---------------------------------------------------------------- what the shell sees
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
    const head = h("h1", { class: "ptitle" }, "Samples vs bulk");
    if (smp.error) return fillP(main, top, head, h("p", { class: needsDb(smp.error) ? "note" : "err" }, smp.error));
    if (!smp.list) return fillP(main, top, head, h("div", { class: "empty" }, "Loading…"));
    const lead = about(h("p", { class: "lead" }, "What samples cost against the bulk purchases of the same Fab group, and against should-cost, over time, in rupees a metre. Samples are never in a price, a range or a verdict: they are here to learn from."));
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
                g.sample_vs_bulk === null ? "" : pc(g.sample_vs_bulk), n0(g.outliers)]), [1, 2, 3, 4, 5, 6])),
        md ? h("p", { class: "muted" }, md.note) : null);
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
            m.sample_vs_bulk === null ? "" : pc(m.sample_vs_bulk)]), [1, 2, 3, 4, 5])),
      h("p", { class: "muted" }, d.note));
  }

  window.RP_PAGES = {
    samples: { enter: enterSamples, render: renderSamples, title: () => "Samples vs bulk", rail: "purchases" },
    group: { enter: enterGroup, render: renderGroup, title: p => p.arg || "Fab group", rail: "purchases" },
    groups: { enter: () => enterGroups(), render: renderGroups, title: () => "Fab groups", rail: "purchases" },
    "purchase-files": { enter: enterFiles, render: renderFiles, title: () => "Purchase files", rail: "purchases" },
    "purchase-lines": { enter: enterLines, render: renderLines, title: () => "Purchase lines", rail: "purchases" },
  };
  window.RP_PURCH = {
    openHistory, outliers, toCheck, imports,
    // Right cost's Fab group cell: the group (to its page) and the price popup
    cell(r) {
      if (r.source !== "Purchase orders" || (r.fab_group === undefined && r.fab_group_name === undefined) || (r.fab_group === null && !r.fab_group_name)) return "";
      const chart = tipOn(h("button", { type: "button", class: "ib pib", onclick: e => { e.stopPropagation(); openHistory(r.code); }, html: svg("chart") }), "Price over time for " + r.code);
      return h("span", { class: "fgcell" }, r.fab_group ? tipOn(may("page:groups") ? h("button", { type: "button", class: "code", onclick: () => { location.hash = "#group/" + encodeURIComponent(r.fab_group); } }, r.fab_group) : h("span", {}, r.fab_group), r.fab_group_name || "")
        : tipOn(h("span", { class: "muted" }, "Not grouped"), r.fab_group_name || "Not grouped"), chart);
    },
  };
})();
