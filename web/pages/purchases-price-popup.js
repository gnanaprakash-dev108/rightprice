/* FE-Purchases-PricePopup (the block split, GP, 7 Dec 2026): the price popup (price over time for one fabric code),
   opened from anywhere, and Right cost's Fab group cell (RP_PURCH). Moved as is from web/purchases.js; the helpers
   the pages of Purchases share are web/pages/purchases-shared.js (window.RP_PUR). */
"use strict";
(function () {
  const { may, api, day, tile, table, closePopups, popStep, closeByUser, leave, needsDb, priceChart,
    priceSpan, rangeWords, periodBar, periodQuery, otherTable, apartTiles, imports, toCheck, outliers,
    takeFreight, basisNote, benchFar, keyTile, waBtn } = window.RP_PUR;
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
        // one key figure and one short line a tile, the rest behind the ⓘ beside its label (the look of 13 Dec 2026)
        !ip.lines && x.imports && x.imports.in_period ? keyTile("Bought", "No domestic purchase", "in the period", "", `In the period; ${n0(x.imports.in_period)} import ${x.imports.in_period === 1 ? "line" : "lines"}, kept apart (below)` + (outside ? `; ${outside} domestic outside it` : "") + ".") :
        keyTile("Bought", `${n0(ip.lines)} ${ip.lines === 1 ? "purchase" : "purchases"}`, `${n0(ip.metres)} m in the period`, "", `${n0(ip.metres)} m on ${ip.orders} ${ip.orders === 1 ? "order" : "orders"} in the period` + (outside ? `; ${outside} more outside it` : "") + "."),
        keyTile("Price paid", ip.lines ? (ip.lines > 1 ? priceSpan(ip.low, ip.high) : `Rs ${n2(ip.low)}`) : "None", x.lines.length ? `last on ${day(x.lines[x.lines.length - 1].date)}` + (ip.lines ? "" : " (outside the period)") : ""),
        keyTile("Should-cost", x.should ? `Rs ${n2(x.should)}` : "Not costed", x.should ? (x.should_on || "on today's rates") : "not costed", x.should && g && g.unreliable ? "amber" : "",
          x.should ? (x.should_on || "On today's rates") + (x.route_note ? `. ${x.route_note}` : "") + (g && g.unreliable ? ". Its Fab group is marked not reliable (data conflict); this fabric's own costing is fine." : "") : x.should_why),
        g ? keyTile(`Fab group ${g.code}`, g.range.enough ? rangeWords(g.range) : `${g.purchases} ${g.purchases === 1 ? "purchase" : "purchases"}`, g.range.enough ? `median Rs ${n2(g.range.median)}` : "too few orders for a range", "",
          g.range.enough ? `The Fab group price range: its median ${pc(g.range.lo)} to ${pc(g.range.hi)} (not the range against should-cost)` + ((g.mills || []).filter(m => m.lines).length === 1 ? "; one mill only: no cross-mill check" : "") + `; median Rs ${n2(g.range.median)} on ${g.purchases} purchases, ${g.range.orders} orders.` : `On ${g.range.orders || 0} separate ${g.range.orders === 1 ? "order" : "orders"} in the period: too few for a Fab group price range (needs ${g.min_for_range}).`)
          : keyTile("Fab group", "Not grouped", "", "", x.not_grouped),
        g && g.benchmark && g.benchmark.mill ? (() => { const b = g.benchmark, own = [...new Set(x.lines.filter(inside).map(l => l.mill_key))].map(k => g.mills.find(m => m.key === k)).filter(m => m && m.vs_cheapest !== null && m.vs_cheapest !== undefined);
          const far = benchFar(b.median, x.should);
          return keyTile("Cheapest regular mill", `Rs ${n2(b.median)}`, millName(b.mill), own.some(m => m.vs_cheapest > 10) || far !== null ? "amber" : "",
            (far !== null ? `${pc(far)} against this code's should-cost: it may be a different quality or a one-off, check it before quoting it. ` : "") + (b.saving > 0 ? `Up to Rs ${n0(b.saving)} (an upper bound: see the group page) in the group at its median; ` : "") + `${b.mill}'s median in ${g.code} (${n0(b.orders)} orders)` + own.map(m => m.key === b.key ? `; this code's mill ${m.name} is the benchmark` : `; this code's mill ${m.name}: median ${pc(m.vs_cheapest)} against it (${pc(m.vs_group)} against the group)`).join("") + "."); })() : null),
      g && benchFar(g.range.median, x.should) !== null ? h("div", { class: "note warn bench-far" }, `Fab group ${g.code}'s median price paid, Rs ${n2(g.range.median)}, is ${pc(benchFar(g.range.median, x.should))} against this code's should-cost of Rs ${n2(x.should)}: the purchases may be of another quality or one-offs, or the costing may be off. Check before quoting either figure to a mill.`) : null,
      basisNote(),
      pts.length ? priceChart({ points: pts, series, marks, period: x.period, band: g && g.range.enough ? { lower: g.range.lower, upper: g.range.upper, label: `${g.code} price range` } : null, label: `Price over time for ${x.code}` }) : null,
      g ? h("p", { class: "muted" }, others ? `Grey dots: ${others} ${others === 1 ? "purchase" : "purchases"} of ${otherCodes} other ${otherCodes === 1 ? "code" : "codes"} of Fab group ${g.code}, ${g.name} (the group has ${g.codes} ${g.codes === 1 ? "code" : "codes"} in all). Most codes are ordered once, so the group shows the history.`
        : `No other code of Fab group ${g.code} has been bought${x.imports && x.imports.lines ? " domestically" : ""} yet.`) : h("p", { class: "muted" }, `Not in a Fab group: ${x.not_grouped}. Nothing is guessed, so there is no group history to show.`),
      (x.moved || []).map(m => h("p", { class: "note" }, m.from && m.from === m.to ? `On ${day(m.at)}: ${m.why}.` : `Moved ${m.from ? "from " + m.from + " " : ""}on ${day(m.at)}: ${m.why}.`)),
      // the popup's footnote, behind the ⓘ beside its table's heading (look v2, 10 Dec 2026)
      window.RP_PUR.secHead("h3", "Purchases of this code", "Should-cost is as Right cost has it, for the metres bought (letters of intent left out). " + (g && g.basis ? g.basis + " " : "") + "Prices are the net price on each purchase-order line (ex-mill, Rs per metre)."),
      x.lines.length ? table(["Date", "Order", "Mill", "Metres", "Price Rs/m", "Against should-cost"], x.lines.map(l => [inside(l) ? day(l.date) : h("span", { class: "muted", title: "Outside the period chosen" }, day(l.date) + " (outside)"), `${l.po}/${l.item}`, l.mill, n0(l.metres), n2(l.price), x.should ? pc((l.price / x.should - 1) * 100) : ""]), [3, 4, 5])
        : h("p", { class: "muted" }, x.outliers.length ? "None but letters of intent, which are listed apart below: no price paid is shown." : "None."),
      outliers(x.outliers, "this code"),
      toCheck(x.to_check, "this code", false, () => { s.remove(); openHistory(code, per); }),
      apartTiles(x),
      otherTable(x.others, "this code", false, x.others_count),
      h("div", { class: "acts" }, g && may("page:groups") ? waBtn(`Open Fab group ${g.code}`, () => leave("#group/" + encodeURIComponent(g.code)), { appearance: "accent", variant: "brand" }) : null,
        waBtn("Close", () => s.remove())));
  }
  window.RP_PUR.openHistory = openHistory;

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
