/* FE-Purchases-Shared (the block split, GP, 7 Dec 2026): what the pages of Purchases share, moved as is from
   web/purchases.js and web/pages/rightcost-suppliers.js; each page of Purchases is a file of its own in web/pages/
   (purchases-*.js, suppliers.js, supplier-page.js), and reads this file's helpers from window.RP_PUR. Loaded first.
   web/purchases.js's own note, as it was:
   Stage 2: purchase history and Fab groups. Loaded before rightcost.js and kept apart from it: everything here is
   inside one function, and only RP_PAGES (the pages this file draws) and RP_PURCH (the price popup, the Fab group cell)
   are seen outside. It uses the shell's own helpers (h, fill, svg, ib, tipOn, n0, n2, pc, toast, dayOf, state ...)
   when it runs, never while it loads.
   Pages: #group/<Fab code> (a Fab group), #groups (every Fab group; the admin merge), #purchase-files (the admin
   upload). Charts are plain SVG drawn here. Prices and supplier names come from this server only. */
"use strict";
// how figures are written (paisa, isFirm, rsShort, lakh) is FE-Kit's, one copy for every page: web/pages/common.js
// the basis of every comparison of a price paid (GP, 1 Dec 2026): prices paid include freight and exclude GST; with freight
// not set, the difference includes freight, said plainly with the way to set it
function freightNote(f) {
  if (!f) return null;
  return h("p", { class: (f.set ? "muted" : "note warn") + " basis" }, f.words + " ", !f.set && can("page:rates") ? h("a", { href: "#freight" }, "Freight charges") : null);
}
// lines returned to the supplier (series 930: the construction could not be made to standard): learning, never prices (GP,
// 1 Dec 2026). Shown on a supplier's page and a Fab group's page (web/purchases.js calls it too)
function returnedSection(x, whose) {
  return h("section", { class: "sec returned" }, h("h2", {}, "Returned to supplier"),
    h("p", { class: "note warn" }, x.text + (whose ? ` (${whose})` : "") + "."),
    h("div", { class: "gridscroll sup" }, h("table", { class: "grid", style: { width: "100%" } },
      h("thead", {}, h("tr", {}, ["Construction", "Codes", "Mill", "Lines", "Last"].map((t, i) => h("th", { class: i === 3 ? "n" : "" }, t)))),
      h("tbody", {}, x.constructions.map(c => h("tr", {},
        h("td", { class: "w" }, c.group ? h("a", { href: "#group/" + encodeURIComponent(c.group) }, c.group) : "Not in a Fab group", c.name ? h("div", { class: "muted" }, c.name) : null),
        h("td", { class: "w" }, c.codes.join(", ")), h("td", { class: "w" }, c.mills.map(millName).join(", ")), h("td", { class: "n" }, n0(c.lines)), h("td", {}, c.last ? RP.kit.day(c.last) : "")))))));
}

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
  const day = iso => iso ? RP.kit.day(iso) : "";
  // the crumb: home › Purchases (the rail's entry these pages are under) › the page: FE-Kit's one breadcrumb (a part: words, or
  // [words, "#address"] for a link). Purchases' tab row is under the page's title (head below, or the page's own title block),
  // as on every page of the frame (Look v2 frame pass, 10 Dec 2026)
  const SEP = "\u00A0›\u00A0";
  const crumbs = (...parts) => { const c = RP.kit.crumb("Purchases", ...parts); c.classList.add("noprint"); return [c]; };          // kept off paper, as before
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
  // the price popup is web/pages/purchases-price-popup.js (loaded next): asked for when a code is clicked
  const openHistory = (...a) => window.RP_PUR.openHistory(...a);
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
  /* Look v2 (GP, 10 Dec 2026: "No explanation paragraphs on a page"): the page's title with its ⓘ (FE-Kit's RP.kit.infoBtn)
     and at most one line under it; the rest of the page's explanation is behind the ⓘ. more: strings or nodes (none: no ⓘ). */
  // label: the ⓘ's name for a screen reader when it is not the page's ("About <the section>")
  const info = (parts, label) => { const p = [parts].flat(Infinity).filter(x => x !== null && x !== undefined && x !== false && x !== ""); return p.length && window.RP && RP.kit && RP.kit.infoBtn ? RP.kit.infoBtn(p, label) : null; };
  // the page's title, Purchases' one tab row (FE-Shell's purchTabs) and at most one line
  // GP, 17 Dec 2026 ("no explanation text on any page"): a line of words goes behind the ⓘ too, first, unless the ⓘ's words
  // already say it; only a count (a node: Fab groups' "N groups of N fabric codes") stays under the tabs
  const head = (title, line, ...more) => { const said = typeof line === "string" ? line : null;
    // the compact page head (GP, 17 Dec 2026): the title, Purchases' tabs and chips, a count and the page's button in one row
    const lead = h("div", { class: "headrow" }, h("h1", { class: "ptitle" }, title), info(said && !more.some(m => typeof m === "string" && m.startsWith(said.replace(/[.:]$/, ""))) ? [said, ...more] : more));
    const count = line && !said ? h("span", { class: "muted lead1" }, line) : null;
    return [purchTabs(lead, count) || [lead, count]]; };
  // a section's heading with its ⓘ: the footnote that sat under its table, moved behind it
  /* a table's node (RP.table) whose tick boxes take a tap anywhere in their cell: on a phone the cell is 44 px
     (purchases-shared.css), the box itself 16 (look v2, 10 Dec 2026). Installed once on the table's own box. */
  const ticks = L => {
    const el = L.node();
    if (el && !el.rpTicks) {
      el.rpTicks = true;
      el.addEventListener("click", e => {
        if (e.target.closest("input, a, button, label")) return;
        const cell = e.target.closest("td, th, .ag-cell, .ag-header-cell"), cb = cell && (cell.matches("td, th") ? cell.firstElementChild : cell.querySelector("input.cb"));          // AG Grid's cell too (Dec 11 C15)
        if (cb && cb.matches("input.cb")) cb.click();
      });
    }
    return el;
  };
  /* Web Awesome's controls on the pages of track 4's new look (13 Dec 2026: a supplier's page, a Fab group's, a code's,
     Purchase files, Samples vs bulk, the price popup, Plan purchases): the same words and the same click as the plain button
     they replace. Until Web Awesome's components are in (web/pages/wa-kit.js), or if they never come (offline, refused),
     today's plain control is drawn; once they are in, it is swapped in place for Web Awesome's (waLater: no redraw, nothing
     asked of the server again), unless it has left the page or is in use (focused, or a box with words typed in it).
     o: { appearance (outlined; "accent" with variant "brand": the aqua primary), variant, href, icon, cls, size, pressed } */
  const waLater = (plain, make, then) => {
    if (window.RP_WA && RP_WA.on()) { const el = make(); if (then) then(el); return el; }
    if (window.RP_WA) RP_WA.ready.then(() => {
      const a = document.activeElement;
      if (!plain.isConnected || (a && (a === plain || plain.contains(a))) || (plain.value !== undefined && plain.value !== "" && plain.localName !== "button")) return;
      const el = make(); plain.replaceWith(el); if (then) then(el);
    }, () => null);
    if (then) then(plain);
    return plain;
  };
  // a toggle's picked state, on the inner button a screen reader reads (a wa-button's own attribute does not reach it)
  const pressedOn = (el, on) => {
    if (on === undefined) return;
    if (el.localName !== "wa-button") return el.setAttribute("aria-pressed", String(!!on));
    const put = () => { const b = el.shadowRoot && el.shadowRoot.querySelector("button, a"); if (b) b.setAttribute("aria-pressed", String(!!on)); };
    customElements.whenDefined("wa-button").then(() => el.updateComplete).then(put, () => null);
  };
  const waBtn = (label, onclick, o = {}) => {
    const strong = o.appearance === "accent" || o.appearance === "filled";
    const plain = o.href ? h("a", { class: "btn " + (strong ? "fill" : "line") + (o.cls ? " " + o.cls : ""), href: o.href, download: o.download, onclick: onclick || null }, label)
      : h("button", { type: "button", class: "btn " + (strong ? "fill" : "line") + (o.variant === "danger" ? " danger" : "") + (o.cls ? " " + o.cls : ""), onclick: onclick || null }, label);
    return waLater(plain, () => h("wa-button", { size: o.size || "s", appearance: o.appearance || "outlined", variant: o.variant || "neutral",
      href: o.href || null, download: o.download, class: "wab" + (o.cls ? " " + o.cls : ""), onclick: onclick || null },
      o.icon ? h("wa-icon", { slot: "start", name: o.icon, "aria-hidden": "true" }) : null, label), el => pressedOn(el, o.pressed));
  };
  // an icon alone: its name is its label (said by a screen reader, and in a tip on a computer)
  const waIcon = (icon, label, onclick, o = {}) => waLater(ibIcon(icon, label, onclick, o.cls ? { class: "ib " + o.cls } : {}),
    () => tipOn(h("wa-button", { size: o.size || "s", appearance: "plain", variant: "neutral", class: "wab waib" + (o.cls ? " " + o.cls : ""), onclick },
      h("wa-icon", { name: icon, label })), label));
  // a key-figure tile: its label (with an ⓘ holding the detail), one key figure, one short line (look of 13 Dec 2026)
  // (on paper the detail is printed under the tile, as it was before it went behind the ⓘ)
  const keyTile = (label, big, line, cls, ...detail) => { const d = [detail].flat(Infinity).filter(x => x !== null && x !== undefined && x !== false && x !== "");
    return h("div", { class: "stile ktile" + (cls ? " " + cls : "") },
      h("div", { class: "sl" }, label, info(d, "About " + label)), h("div", { class: "sb" }, big), line ? h("div", { class: "ss" }, line) : null,
      d.length ? h("div", { class: "ss printonly" }, d.map(x => typeof x === "string" ? x + " " : x)) : null); };
  const secHead = (tag, words, ...more) => h(tag, { class: "sechead" }, words, info(more, typeof words === "string" ? "About " + words : null));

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
          at(q.cx - w / 2 - 9, q.cy - 12), at(q.cx - w / 2 - 9, q.cy + 20), at(q.cx + w / 2 + 9, q.cy - 12), at(q.cx + w / 2 + 9, q.cy + 20),
          at(q.cx, q.cy + 47), at(q.cx, q.cy - 37)].filter(b => b.y0 >= m.t - 4 && b.y1 <= H - m.b);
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
    const view = info("A view only: Right cost, the negotiation brief, quote alerts, supplier pages and Home stay on the last 12 months. Every purchase stays on the chart.", "About the period");
    if (months.length < 2) return h("div", { class: "pbar noprint" }, h("div", { class: "prow" }, said, view, reset));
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
    return h("div", { class: "pbar noprint" }, h("div", { class: "prow" }, said, view, reset),
      h("div", { class: "prow" }, h("span", { class: "muted" }, "Period:"), shown, h("span", { class: "muted" }, `(the history holds ${monthWords(months[0])} to ${monthWords(months[months.length - 1])})`)),
      h("div", { class: "pslide" }, h("label", {}, "From ", a), h("label", {}, "To ", b)));
  }
  const periodQuery = per => per ? `from=${encodeURIComponent(per.from)}&to=${encodeURIComponent(per.to)}` : "";

  // every other row of the purchase files (GP, 28 Nov 2026): stored and shown by its type, in no rupees-per-metre figure;
  // imports converted on their month's exchange rate, kept apart; domestic bulk lines per kg with their own per-kg figures
  const OTHER_WORDS = "Every row of the purchase files is stored: samples, stock transfers, returns, cancelled orders, imports, other units. Only domestic bulk orders per metre count in prices, ranges and verdicts; letters of intent are kept apart; imports are shown in rupees on their month's exchange rate, apart; lines per kg have their own per-kg figures.";
  // a unit as the filter offers it: blank said so, and SAP's sign for inches (") said in words
  const unitLabel = u => !u ? "(no unit given)" : u === '"' ? '" (inch, as in the order)' : u;
  const unitWords = u => u === "M" ? "m" : u === "KG" ? "kg" : (u || "").toLowerCase();
  // a return's quantity (below 0, as the file gives it) in brackets and red: (46 m) (RP.kit.bracketNeg, GP 17 Dec 2026)
  const qtyWords = o => o.qty === null ? "" : RP.kit.bracketNeg(o.qty, v => `${n0(v)} ${unitWords(o.unit)}`.trim());
  // rupees with no decimals, a return's (below 0) in brackets and red: (11,960)
  const rs0 = v => v === null || v === undefined ? "" : RP.kit.bracketNeg(v, n0);
  // a return to the supplier: its series, 930 (the server's series; GP's rule), or SAP's type RK (order type Return)
  const isReturn = o => !!o && (o.series === "Return to supplier" || o.order_type === "Return");
  // a line's order type, a return as a red Return tag (GP, 17 Dec 2026); o: the line
  const orderTypeCell = o => isReturn(o) ? h("span", { class: "rettag" }, "Return") : ((o && o.order_type) || "");
  const priceWords = o => o.price === null ? "" : (o.currency && o.currency !== "INR" ? `${o.currency} ` : "Rs ") + n2(o.price) + (o.unit && o.unit !== "M" ? ` per ${unitWords(o.unit)}` : "");
  const rsWords = o => o.currency && o.currency !== "INR" ? (o.price_rs === null ? h("span", { class: "muted", title: o.rate_why || "" }, "no rate yet") : `Rs ${n2(o.price_rs)}` + (o.unit && o.unit !== "M" ? ` per ${unitWords(o.unit)}` : "") + ` (at ${n2(o.rate)})`) : "";
  function otherTable(list, whose, withCode, total) {
    if (!list || !list.length) return null;
    // a buyer's words (recheck 3): no SAP type column; the order's kind, the mill's whole name (the admin's Purchase lines keep SAP's)
    const heads = ["Date", "Order", "Kind of order"].concat(withCode ? ["Fabric code"] : [], ["Mill", "Sourcing", "Quantity", "Price", "In rupees", "Why it counts in no figure"]);
    return h("div", { class: "othl" }, secHead("h3", `Other order lines of ${whose}, in no rupees-per-metre figure: ${n0(total || list.length)}`, OTHER_WORDS),
      table(heads, list.map(o => [day(o.date), `${o.po}/${o.item}`, orderTypeCell(o)].concat(withCode ? [codeLink(o.code)] : [], [millName(o.mill), o.sourcing + (o.currency && o.currency !== "INR" ? `, ${o.currency}` : ""), qtyWords(o), priceWords(o), rsWords(o),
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
        `. ${im.no_rate ? `${n0(im.no_rate)} with no exchange rate yet (Market prices > Exchange rates). ` : ""}${im.note}`, im.no_rate ? "amber" : "") : null);
  }
  const imports = (list, whose) => list && list.length ? h("div", { class: "othl" }, secHead("h3", `Imports of ${whose}: ${n0(list.length)} ${list.length === 1 ? "line" : "lines"}, kept apart`,
    "Bulk orders priced in another currency, shown in rupees on their order month's exchange rate (Market prices > Exchange rates; blank where none is entered). They are in none of the rupee figures on this page."),
    table(["Date", "Order", "Fabric code", "Quantity", "Price", "Exchange rate", "In rupees", "Value Rs"], list.map(o => [day(o.date), `${o.po}/${o.item}`, codeLink(o.code), qtyWords(o), priceWords(o),
      o.rate === null ? h("span", { class: "muted", title: o.rate_why || "" }, "no rate yet") : n2(o.rate), rsWords(o), rs0(o.value_rs)]), [3, 4, 5, 7])) : null;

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
    return h("div", { class: "outl" }, secHead("h3", `Prices to check in SAP: ${n0(list.length)} ${list.length === 1 ? "line" : "lines"} of ${whose}`,
      "A price more than ten times, or under a tenth of, the code's other purchases is held apart: it is in no figure (price paid, metres, ranges) until an admin, having checked it in SAP, counts it."),
      table(heads, list.map(cells), withCode ? [4, 5] : [3, 4]));
  }
  function outliers(list, whose, withCode) {
    if (!list || !list.length) return null;
    const heads = withCode ? ["Date", "Order", "Fabric code", "Mill", "Metres", "Price Rs/m"] : ["Date", "Order", "Mill", "Metres", "Price Rs/m"];
    const cells = o => withCode ? [day(o.date), `${o.po}/${o.item}`, codeLink(o.code), o.mill, n0(o.metres), n2(o.price)] : [day(o.date), `${o.po}/${o.item}`, o.mill, n0(o.metres), n2(o.price)];
    return h("div", { class: "outl" }, secHead("h3", `Letters of intent, kept apart: ${n0(list.length)} ${list.length === 1 ? "line" : "lines"} of ${whose}`, ZLOI_WORDS), table(heads, list.map(cells), withCode ? [4, 5] : [3, 4]));
  }

  // #group/<code>'s state (web/pages/purchases-fab-group.js); the Fab groups, Purchase files and order types pages clear it
  const page = { group: null };
  // a benchmark far below the tool's own should-cost is more likely another quality or a one-off than a price to quote
  const BENCH_FAR = 15;           // % below should-cost
  // GP, 1 Dec 2026: a price paid includes freight and excludes GST: it is set against should-cost + freight (FR, from the
  // page's own answer); with freight not set the page says the difference includes freight
  const FR = { per_m: 0, words: "" };
  const takeFreight = d => { if (d && d.freight) Object.assign(FR, d.freight); };
  const basisNote = () => FR.words ? h("p", { class: "muted basis" }, FR.words + " ", !FR.set && may("page:rates") ? h("a", { href: "#freight" }, "Freight charges") : null) : null;
  const benchFar = (median, should) => { const s = should ? should + (FR.per_m || 0) : should; return s && median && (median / s - 1) * 100 <= -BENCH_FAR ? (median / s - 1) * 100 : null; };
  // part P2: the shell's one confirm box (web/shell-base.js), its words in this file's styles
  const confirmBox = (title, body, yes, opts) => window.confirmBox(title, body, yes, Object.assign({ wrap: "rp-purch" }, opts || {}));
  // stage 2's pages draw inside a wrapper of their own, so this file's styles (.note, .err ...) never reach other pages
  const fillP = (main, ...kids) => fill(main, h("div", { class: "rp-purch" }, ...kids));
  const reloadCosts = () => { try { load(); } catch (e) { /* the list reloads at its next look */ } };

  /* The purchase lines' filters (Order › Order and Order › Order group, Dec 11 J9-J11, 12 Dec 2026): one list for both
     pages, as the server reads them (rules/purchase_lines.py _where); "Lines that count" is the default view. The Order
     chip keeps them in its address (#purchase-lines/<filters>); an Order group row opens it with its order's number ("po",
     an exact filter: that order's lines only) and the group's other filters. */
  const LINE_LABELS = { order_type: "Order type", sourcing: "Mode of sourcing", unit: "Unit", currency: "Currency", month: "Month", mill: "Mill",
    counts: "Counts in the figures", group: "Fab group", code: "Fabric code", po: "Order" };
  const LINE_TEXT = ["group", "code", "po"];
  const LINE_DEFAULT = { counts: ["counts"] };          // the lines that count: Order group's default view
  // Purchases › Order opens on Bulk (GP, 17 Dec 2026), with the chips Bulk / Sample / Return beside what is shown: each sets
  // the order type in one click (the order types' own names: Sample is "Sampling")
  const ORDER_DEFAULT = { order_type: ["Bulk"] };
  const ORDER_CHIPS = [["Bulk", "Bulk"], ["Sample", "Sampling"], ["Return", "Return"]];          // Return: the server takes series 930 too
  const sameLines = (a, b) => JSON.stringify(a || {}) === JSON.stringify(b || {});
  // Order's own address (#purchase-lines) is its default: Bulk
  const linesDefault = f => sameLines(f, ORDER_DEFAULT);
  const linesQuery = f => Object.entries(f).flatMap(([k, v]) => (Array.isArray(v) ? v : [v]).map(x => `${k}=${encodeURIComponent(x)}`)).join("&");
  // Order › Order's address for these filters ("all": none; the lines that count: the page's own)
  // with an order's filter (po) the address also carries the search that went with it (q, and match=exact), so Order shows
  // exactly the lines that made that Order group row's figures; the search is never kept with the order otherwise
  const linesAddress = (f, search) => {
    const s = f.po && search && search.text ? `&q=${encodeURIComponent(search.text)}` + (search.mode === "exact" ? "&match=exact" : "") : "";
    return linesDefault(f) ? "#purchase-lines" : "#purchase-lines/" + (Object.keys(f).length ? encodeURIComponent(linesQuery(f) + s) : "all");
  };
  // the search an order's address carries: { text, mode } or null (none: Order's own search is cleared)
  const linesSearch = arg => { const p = new URLSearchParams(arg), q = (p.get("q") || "").trim().slice(0, 2000);
    return q ? { text: q, mode: p.get("match") === "exact" ? "exact" : "like" } : null; };
  const linesParse = arg => {          // an address's filters (the route has decoded it once: what is left is the query; "all": none)
    const f = {};
    for (const [k, v] of new URLSearchParams(arg)) {
      if (!(k in LINE_LABELS) || !v.trim() || v.length > 200) continue;
      if (LINE_TEXT.includes(k)) f[k] = v.trim(); else if (!(f[k] || []).includes(v)) f[k] = (f[k] || []).concat([v]);
    }
    return f;
  };
  const lineFacet = L => (L.data && L.data.facets) || {};
  // the Filters panel's attributes (RP.table filters), the same on both pages
  const lineFilters = () => [
    { id: "order_type", label: LINE_LABELS.order_type, values: L => (lineFacet(L).order_types || []).map(([v, n]) => [v, v, n]) },
    { id: "sourcing", label: LINE_LABELS.sourcing, values: () => [["Domestic", "Domestic", null], ["Import", "Import", null]] },
    { id: "unit", label: LINE_LABELS.unit, values: L => (lineFacet(L).units || []).filter(([v]) => v).map(([v, n]) => [v, unitLabel(v), n]) },
    { id: "currency", label: LINE_LABELS.currency, values: L => (lineFacet(L).currencies || []).filter(([v]) => v).map(([v, n]) => [v, v, n]) },
    { id: "month", label: LINE_LABELS.month, values: L => (lineFacet(L).months || []).map(([v, n]) => [v, monthWords(v), n]) },
    { id: "mill", label: LINE_LABELS.mill, values: L => (lineFacet(L).mills || []).map(([v, n]) => [v, v, n]) },
    { id: "counts", label: LINE_LABELS.counts, values: () => [["counts", "Yes", null], ["apart", "No: kept apart (in no rupees-per-metre figure)", null]] },
    { id: "group", label: LINE_LABELS.group, text: true, placeholder: "F0012" },
    { id: "code", label: LINE_LABELS.code, text: true, placeholder: "A fabric code" },
    { id: "po", label: LINE_LABELS.po, text: true, placeholder: "An order number" },
  ];
  // order: Purchases › Order's views (Default: Bulk); else Order group's (Default: the lines that count)
  const lineViews = order => [{ name: "Default", filters: order ? ORDER_DEFAULT : LINE_DEFAULT }, { name: "Lines that count", filters: LINE_DEFAULT }, { name: "All lines", filters: {} }];
  // Bulk / Sample / Return (Purchases › Order): one click sets the order type, the other filters kept (but "counts in the
  // figures", which only bulk lines do); the chip on, clicked again, takes the order type off
  const chip = (label, on, data, onclick) => h("button", Object.assign({ type: "button", class: "chip" + (on ? " on" : ""), "aria-pressed": String(on), onclick }, data), label);
  const orderChips = L => {
    const now = (L.filters.order_type || []);
    return ORDER_CHIPS.map(([label, v]) => {
      const on = now.length === 1 && now[0] === v;
      return chip(label, on, { "data-type": v }, () => {
        const f = Object.assign({}, L.filters); delete f.counts;
        if (on) delete f.order_type; else f.order_type = [v];
        L.setFilters(f); }); });
  };
  /* The compact page head (GP, 17 Dec 2026, "use page efficiently"): what is shown is said by chips in the table's toolbar,
     after the search, with no sentence above the table (the chip picked and "Showing X of Y records" say it); any other
     filter is a tag under the toolbar. order: Purchases › Order (Bulk / Sample / Return, All lines); else Order group
     (Lines that count, All lines). The list's toolChips. */
  const linesChips = (L, order) => {
    const f = L.filters, none = !Object.keys(f).length, counts = sameLines(f, LINE_DEFAULT);
    const all = chip("All lines", none, { "data-type": "all" }, () => L.applySaved("All lines"));
    const cut = L.search.active && L.data && L.data.search_note;          // a search cut short by the server: said
    return h("span", { class: "plshown" }, h("span", { class: "plchips", role: "group", "aria-label": order ? "Order type" : "Lines shown" },
      order ? orderChips(L) : [chip("Lines that count", counts, { "data-type": "counts" }, () => L.applySaved("Lines that count")),
        info("The lines that count in prices: domestic bulk orders per metre, priced; letters of intent and prices held apart to check (far from the code’s other prices) left out. The same lines as “Purchase lines that count” on Purchase files.", "About the lines that count")],
      all), cut ? h("span", { class: "muted plcut" }, cut) : null);
  };
  // the filters those chips already say: no tag for them under the toolbar (the list's toolSays)
  const linesSays = order => (id, v) => order ? id === "order_type" && Array.isArray(v) && v.length === 1 && ORDER_CHIPS.some(c => c[1] === v[0])
    : id === "counts" && sameLines({ counts: v }, LINE_DEFAULT);

  // what the pages of Purchases read from here (each page's file takes the names it uses)
  window.RP_PUR = { WHY_WORDS, plainWhy, may, known, api, day, crumbs, costingNote, tile, table, wide, groupLink,
    openHistory, codeLink, closePopups, popStep, closeByUser, leave, millLink, needsDb, about, how, info, head, secHead, waBtn, waIcon, waLater, keyTile, SEP, ticks, priceChart,
    niceStep, millSeries, priceSpan, groupWord, groupMatches, rangeWords, rangeSub, MON, monthWords, periodBar,
    periodQuery, OTHER_WORDS, unitLabel, unitWords, qtyWords, rs0, isReturn, orderTypeCell, priceWords, rsWords, otherTable, apartTiles, imports,
    ZLOI_WORDS, toCheck, outliers, page, BENCH_FAR, FR, takeFreight, basisNote, benchFar, confirmBox, fillP,
    reloadCosts, LINE_LABELS, LINE_TEXT, LINE_DEFAULT, ORDER_DEFAULT, linesDefault, linesQuery, linesAddress, linesSearch, linesParse, lineFilters, lineViews, linesChips, linesSays
  };
})();
