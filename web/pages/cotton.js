/* Market prices › Cotton prices › Cotton prices (FE-Market-Cotton, `#cotton`). GP, 17 Dec 2026 ("Market prices like a trading
   app", stage 3, GP's picture 6): the whole width in two columns. Left: the picked cotton (Shankar-6 first) with its big price,
   its change over the range picked and one chart with 1W to All (FE-Kit's RP.priceChart). Right: every cotton series with its
   price, today's % (against its previous reading) and a small line of its last month; a row picks it. Under the list, the
   sites read every day in short (each on or off; switched on Cotton › Bring in prices). No yarn here. The figures are the
   Dashboard's (GET /api/market's cotton, rules/market.py); the words behind the ⓘ. */
(function () {
  "use strict";
  const { h, fmt, day, getJSON, changePill, sparkline, upDown, pctSigned, can } = RP.kit;

  let lastChart = null;          // the chart of the last drawing: destroyed when the page is drawn again (page teardown)
  RP.page("cotton", { title: "Cotton prices", section: "Prices", v3: true }, async (arg, ctx) => {
    if (lastChart) { lastChart.destroy(); lastChart = null; }
    let d, sites = null;
    try { [d, sites] = await Promise.all([getJSON("/api/market?view=cotton"), getJSON("/api/cotton-sites").catch(() => null)]); }
    catch (e) { return [h("div", { class: "notice" }, e.message)]; }
    ctx.info("Raw cotton, rupees per candy (355.6 kg of lint) unless the series says otherwise. Today % is against each series' previous reading. Prices come from the sites read every day (Cotton › Bring in prices: CAI's Shankar-6 goes in by itself, the other sites' readings wait for a person's OK) and from prices added there by hand.");
    const list = (d.groups.cotton || []).filter(it => it.value !== null);
    if (!list.length) return [h("div", { class: "card" }, h("p", { class: "empty" }, "No cotton price yet.", can("do:edit_rates") ? [" ", h("a", { href: "#cotton-in" }, "Bring in prices")] : null))];
    let picked = list.find(it => it.id === decodeURIComponent(arg || "")) || list[0], chart = null;
    const left = h("div", { class: "card cot-main" }), rows = h("tbody", {});
    const unitWords = it => /candy/i.test(it.unit) ? "Rs per candy (356 kg)" : it.unit;
    // a world index (Cotlook's A Index, US cents a pound, 18 Dec 2026) never reads as rupees
    const rs = it => /candy/i.test(it.unit) || /^Rs/.test(it.unit || "");
    const money = (it, v) => rs(it) ? "Rs " + fmt(v, 0) : "US¢ " + fmt(v, 2);
    function drawLeft() {
      if (chart) chart.destroy();
      const it = picked, old = Math.round((Date.now() - Date.parse(it.date)) / 864e5);
      const big = h("span", { class: "cot-big num" }, money(it, it.value)), ch = h("span", { class: "cot-ch" }), box = h("div", { class: "cot-chart" });
      left.replaceChildren(h("div", { class: "cot-lbl" }, `${it.name} · ${unitWords(it)}`), h("div", { class: "cot-bigrow" }, big, ch),
        h("div", { class: "cot-asof" + (old > 30 ? " cot-stale" : "") }, "As of " + day(it.date) + (old > 30 ? ` · ${old} days old` : "")), box);
      let last = null;
      const show = info => { last = info; if (info.change === null) { ch.className = "cot-ch rp-flat-t"; ch.textContent = ""; return; }
        ch.className = "cot-ch rp-" + upDown(Math.round(info.change)) + "-t"; ch.textContent = `${info.change > 0 ? "+" : info.change < 0 ? "−" : ""}${fmt(Math.abs(info.change), rs(it) ? 0 : 2)} (${pctSigned(info.pct, 2)}) ${info.range}`; };
      chart = lastChart = RP.priceChart(box, { points: it.points, range: "1Y", digits: rs(it) ? 0 : 2, label: `${it.name} over time`, onRange: show,
        onHover: p => { if (p) { big.textContent = money(it, p.value); ch.className = "cot-ch rp-flat-t"; ch.textContent = day(p.day); } else { big.textContent = money(it, it.value); if (last) show(last); } } });
    }
    function drawRows() {
      rows.replaceChildren(...list.map(it => {
        const month = it.points.filter(p => Date.parse(p[0]) >= Date.parse(it.date) - 31 * 864e5);
        return h("tr", { class: "cot-row" + (it.id === picked.id ? " on" : ""), "data-id": it.id, tabindex: "0", "aria-selected": String(it.id === picked.id),
          onclick: () => pick(it), onkeydown: e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(it); } } },
        h("td", { class: "cot-name", title: it.name }, it.name + (/candy/i.test(it.unit) ? " (candy)" : ` (${it.unit})`)), h("td", { class: "n num" }, fmt(it.value, it.value < 1000 ? 2 : 0)),
        h("td", { class: "n" }, changePill(it.pct)), h("td", { class: "cot-sp" }, sparkline(month.length > 1 ? month : it.points.slice(-20), { w: 110, h: 28, pct: it.pct })));
      }));
    }
    function pick(it) { picked = it; drawRows(); drawLeft(); }
    drawRows(); drawLeft();
    const listCard = h("div", { class: "card cot-list" }, h("table", { class: "cot-table" },
      h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Cotton"), h("th", { scope: "col", class: "n" }, "Price"), h("th", { scope: "col", class: "n" }, "Today"), h("th", { scope: "col" }, "1 month"))), rows));
    const siteCard = sites && sites.sites ? h("div", { class: "card cot-sites" }, h("h2", {}, "Sites read every day"),
      h("ul", { class: "cot-slist" }, sites.sites.map(s => h("li", {}, h("span", { class: "cot-sname" }, s.name), h("span", { class: "sub" }, s.how),
        h("span", { class: "cot-son " + (s.on ? "on" : "off") }, s.on ? "On" : "Off")))),
      can("do:edit_rates") ? h("a", { class: "cot-more", href: "#cotton-in" }, "Bring in prices") : null) : null;
    return [h("div", { class: "cot-page" }, h("div", { class: "cot-cols" }, left, h("div", { class: "cot-right" }, listCard, siteCard)))];
  });
})();
