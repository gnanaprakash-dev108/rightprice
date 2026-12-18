/* Market prices › Dashboard (FE-Market-Dashboard, `#market`; GP, 17 Dec 2026, "Market prices like a trading app", stage 3):
   the first tab of Market prices, like Groww / Kite. A computer: a strip of four tiles (USD, EUR, Shankar-6, one yarn: the
   bell's Market today), the watchlist (its toolbar: the switch Yarn · Cotton · Exchange rate and the Updated line) (name, a small line, the price, today's %)
   on the left and the picked one on the right: its name, the big price, its change over the range picked, one chart with
   1W to All, and four key figures (the range's low and high, the year's low · high, and for a yarn the cheapest mill when
   our mills' prices have it). A phone: the strip as one card, the chips, a Groww list; a row opens its own view
   (`#market/<id>`): the big price, the chart and its ranges, and for a yarn our mills' prices.
   Every figure is the server's (GET /api/market, rules/market.py: the same figures as the bell and the 7 AM message):
   a yarn's price is the Standard sheet's month price, its "Today %" against last month (1M); cotton against its previous
   reading; a currency against the working day before (1D). The chart is FE-Kit's RP.priceChart. */
(function () {
  "use strict";
  const { h, fill, fmt, when, day, getJSON, changePill, sparkline, upDown, pctSigned } = RP.kit;
  const GROUPS = [["yarn", "Yarn"], ["cotton", "Cotton"], ["fx", "Exchange rate"]];
  const HEAD = { yarn: ["Yarn", "Rs/kg"], cotton: ["Cotton", "Rs/candy"], fx: ["Currency", "Rs"] };
  const KIND_WORDS = { yarn: "Yarn · Standard sheet", cotton: "Cotton", fx: "Exchange rate" };
  const SPARK = 30;
  const phoneNow = () => matchMedia("(max-width: 699.98px)").matches;
  const keep = { get: (k, d) => { try { return localStorage.getItem("rp-mk-" + k) || d; } catch (e) { return d; } }, set: (k, v) => { try { localStorage.setItem("rp-mk-" + k, v); } catch (e) { /* private */ } } };
  let cache = null;
  // the charts this page drew: destroyed when it is drawn again (FE-Kit's RP.priceChart also sweeps a chart left off the page)
  let charts = [];
  const keepChart = c => { charts.push(c); return c; };
  const dropCharts = () => { charts.forEach(c => c.destroy()); charts = []; };
  async function data() {
    if (cache && Date.now() - cache.at < 60000) return cache.d;
    const d = await getJSON("/api/market");
    cache = { d, at: Date.now() };
    return d;
  }
  // how a figure is written: a currency to the paisa, cotton in whole rupees, a yarn whole unless it has paise
  // a world cotton index (Cotlook's A Index, 18 Dec 2026) is in US cents a pound, never rupees: its own sign, to the cent
  const world = it => it.kind === "cotton" && !!it.unit && !/candy/i.test(it.unit);
  const cur = it => world(it) ? "US¢ " : "Rs ";
  const digitsOf = it => it.kind === "fx" || world(it) ? 2 : it.kind === "cotton" ? 0 : Math.abs(it.value - Math.round(it.value)) > 0.004 ? 2 : 0;
  const price = (it, v = it.value, d = digitsOf(it)) => v === null || v === undefined ? "—" : fmt(v, d);
  const signed = (v, d) => (v > 0 ? "+" : v < 0 ? "−" : "") + fmt(Math.abs(v), d);
  const unitShort = it => it.kind === "yarn" ? "kg" : it.kind === "cotton" ? (world(it) ? "lb" : "candy") : (it.sub || "FBIL");
  const tileName = it => `${it.name} · ${unitShort(it)}`;
  const monthWords = iso => { const d = new Date(String(iso).slice(0, 10) + "T00:00:00Z"); return d.toLocaleString("en-IN", { month: "short", year: "numeric", timeZone: "UTC" }); };
  const subOf = it => it.kind === "yarn" ? [it.sub, it.date ? monthWords(it.date) : null].filter(Boolean).join(" · ") : it.kind === "cotton" ? (it.date ? day(it.date) : it.unit) : `${it.sub || "FBIL"}${it.date ? " · " + day(it.date) : ""}`;

  RP.page("market", { title: "Market prices", section: "Prices", v3: true }, async (arg, ctx) => {
    dropCharts();               // the last drawing's charts go with it (page teardown)
    ctx.info("Today's market at a glance: a yarn's price is the Standard sheet's month price (Today % against last month); cotton against its previous reading; USD and EUR are FBIL's reference rates against the working day before. The same figures make the bell's Market today and the 7 AM message.");
    let d;
    try { d = await data(); } catch (e) { return [h("div", { class: "notice" }, e.message)]; }
    const all = {};
    for (const [g] of GROUPS) for (const it of d.groups[g] || []) all[it.id] = it;
    const list = g => (d.groups[g] || []).filter(it => !it.placeholder && it.value !== null);
    const want = arg ? decodeURIComponent(arg) : null;
    let group = want && all[want] ? all[want].kind : keep.get("group", "yarn");
    if (!list(group).length) group = (GROUPS.find(([g]) => list(g).length) || ["yarn"])[0];
    let picked = want && all[want] ? all[want] : (all[keep.get("pick-" + group)] && all[keep.get("pick-" + group)].kind === group ? all[keep.get("pick-" + group)] : list(group)[0]);
    const strip = d.today.map(id => all[id]).filter(Boolean);
    const updated = h("div", { class: "mk-updated sub" }, "Updated " + when(d.as_of));
    if (phoneNow()) return want && all[want] ? phoneDetail(all[want], d) : phoneList();

    // ---------------------------------------------------------------- a computer
    const tiles = h("div", { class: "mk-strip" }, strip.map(it => h("button", { type: "button", class: "card mk-tile", "data-id": it.id, onclick: () => pick(it) },
      h("div", { class: "mk-tlbl" }, tileName(it)),
      h("div", { class: "mk-trow" }, h("div", { class: "mk-tval num" }, cur(it) + price(it)), changePill(it.pct), sparkline(it.points.slice(-SPARK), { w: 110, h: 30, pct: it.pct })))));
    // Yarn · Cotton · Exchange rate (GP, 17 Dec 2026, "Right cost is the model for space"): one small switch at the left of the
    // watchlist's own toolbar, the Updated line at its right; never a row of their own across the page
    const chips = groupSwitch(g => { group = g; keep.set("group", g); const k = all[keep.get("pick-" + g)]; pick(k && k.kind === g ? k : list(g)[0]); });
    const listBody = h("div", { class: "mk-lbody" });
    const listBox = h("div", { class: "card mk-list" }, h("div", { class: "mk-tool" }, chips, updated), listBody), detailBox = h("div", { class: "card mk-detail" });
    let chart = null;
    function drawList() {
      const [n1, n2] = HEAD[group];
      fill(listBody, list(group).length ? h("table", { class: "mk-table" },
        h("thead", {}, h("tr", {}, h("th", { scope: "col" }, n1), h("th", { scope: "col", class: "mk-sp", "aria-label": "Its line" }), h("th", { scope: "col", class: "n" }, n2), h("th", { scope: "col", class: "n" }, "Today"))),
        h("tbody", {}, list(group).map(it => h("tr", { class: "mk-row" + (picked && it.id === picked.id ? " on" : ""), "data-id": it.id, tabindex: "0", "aria-selected": String(!!picked && it.id === picked.id),
          onclick: () => pick(it), onkeydown: e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(it); } } },
          h("td", { class: "mk-name", title: it.name }, it.name), h("td", { class: "mk-sp" }, sparkline(it.points.slice(-SPARK), { pct: it.pct })),
          h("td", { class: "n num" }, world(it) ? cur(it) + price(it) : price(it)), h("td", { class: "n" }, changePill(it.pct, null))))))
        : h("p", { class: "empty" }, "No prices yet."));
    }
    function drawDetail() {
      if (chart) { chart.destroy(); chart = null; }
      if (!picked) { fill(detailBox, h("p", { class: "empty" }, "No prices yet.")); return; }
      const it = picked, dg = digitsOf(it);
      const big = h("div", { class: "mk-big num" }, cur(it) + fmt(it.value, dg)), ch = h("div", { class: "mk-ch" }), keys = h("div", { class: "mk-keys" }), box = h("div", { class: "mk-chart" });
      const head = h("div", { class: "mk-dhead" }, h("div", { class: "mk-kind" }, KIND_WORDS[it.kind] + (it.kind === "cotton" ? (world(it) ? " · " + it.unit : " · Rs per candy") : it.kind === "fx" ? " · " + (it.sub || "FBIL") : "")),
        h("h2", { class: "mk-dname" }, it.name), h("div", { class: "mk-bigrow" }, big, ch));
      fill(detailBox, head, box, keys);
      const showChange = info => {
        drawKeys(info);
        if (info.change === null || info.change === undefined) { ch.className = "mk-ch rp-flat-t"; ch.textContent = it.date ? "as of " + day(it.date) : ""; return; }
        ch.className = "mk-ch rp-" + upDown(Math.round(info.change * 100)) + "-t";
        ch.textContent = `${signed(info.change, dg)} (${pctSigned(info.pct, 2)}) ${info.range}`;
      };
      function drawKeys(info) {
        const yr = it.points.filter(p => Date.parse(p[0]) >= Date.parse(it.date) - 366 * 864e5).map(p => p[1]);
        const mills = it.kind === "yarn" && d.mills && d.mills[it.name];
        fill(keys, 
          key(`${info.range === "All" ? "All-time" : info.range} low`, cur(it) + price(it, info.low)), key(`${info.range === "All" ? "All-time" : info.range} high`, cur(it) + price(it, info.high)),
          key("1 year low · high", `${cur(it)}${price(it, Math.min(...yr))} · ${cur(it)}${price(it, Math.max(...yr))}`),
          mills && mills.length ? key("Cheapest mill", `${mills[0].mill} Rs ${price(it, mills[0].rate)}`) : null);
      }
      let last = null;
      chart = keepChart(RP.priceChart(box, { points: it.points, range: keep.get("range", it.kind === "yarn" ? "1Y" : "1M"), digits: it.kind === "fx" ? 2 : 0, label: `${it.name} over time`,
        onRange: info => { keep.set("range", info.range); last = info; showChange(info); },
        onHover: p => { if (p) { big.textContent = cur(it) + fmt(p.value, dg); ch.className = "mk-ch rp-flat-t"; ch.textContent = it.kind === "yarn" ? monthWords(p.day) : day(p.day); } else { big.textContent = cur(it) + fmt(it.value, dg); if (last) showChange(last); } } }));
    }
    function pick(it) {
      if (!it) { picked = null; drawList(); drawDetail(); return; }
      if (it.kind !== group) { group = it.kind; keep.set("group", group); }
      picked = it; keep.set("pick-" + group, it.id);
      chips.querySelectorAll(".subseg-b").forEach(b => { b.setAttribute("aria-pressed", String(b.dataset.group === group)); b.classList.toggle("on", b.dataset.group === group); });
      drawList(); drawDetail();
    }
    drawList(); drawDetail();
    return [h("div", { class: "mk-page" }, tiles, h("div", { class: "mk-cols" }, listBox, detailBox))];
    // the groups as one switch (FE-Kit's look: .subseg); on(g) when one is picked
    function groupSwitch(on) {
      const nav = h("div", { class: "subseg mk-chips", role: "group", "aria-label": "Market" }, GROUPS.map(([g, label]) =>
        h("button", { type: "button", class: "subseg-b" + (g === group ? " on" : ""), "data-group": g, "aria-pressed": String(g === group), onclick: e => {
          nav.querySelectorAll(".subseg-b").forEach(b => { b.setAttribute("aria-pressed", String(b === e.currentTarget)); b.classList.toggle("on", b === e.currentTarget); }); on(g); } }, label)));
      return nav;
    }

    // ---------------------------------------------------------------- a phone
    function phoneList() {
      const today = h("div", { class: "card mk-ptoday" }, h("div", { class: "mk-plbl" }, "Today, " + when(d.as_of).split(" ").slice(3).join(" ")),
        strip.map(it => h("a", { class: "mk-prow", href: "#market/" + encodeURIComponent(it.id) }, h("span", {}, it.name),
          h("span", { class: "mk-pval num" }, cur(it) + price(it), " ", h("span", { class: "rp-" + upDown(Math.round((it.pct || 0) * 100)) + "-t" }, it.pct === null ? "" : pctSigned(it.pct, 2))))));
      const box = h("div", { class: "mk-plist" });
      const draw = () => fill(box, list(group).length ? list(group).map(it => h("a", { class: "mk-pitem", href: "#market/" + encodeURIComponent(it.id), "data-id": it.id },
        h("span", { class: "mk-pname" }, h("b", {}, it.name), h("span", { class: "sub" }, subOf(it))),
        sparkline(it.points.slice(-SPARK), { w: 84, h: 28, pct: it.pct }),
        h("span", { class: "mk-pfig" }, h("b", { class: "num" }, cur(it) + price(it)), h("span", { class: "rp-" + upDown(Math.round((it.pct || 0) * 100)) + "-t" }, it.pct === null ? "—" : pctSigned(it.pct, 2)))))
        : h("p", { class: "empty" }, "No prices yet."));
      const pchips = groupSwitch(g => { group = g; keep.set("group", g); draw(); });
      draw();
      return [h("div", { class: "mk-page mk-phone" }, pchips, today, box)];
    }
    function phoneDetail(it) {
      const dg = digitsOf(it);
      const big = h("span", { class: "mk-big num" }, cur(it) + fmt(it.value, dg)), ch = h("div", { class: "mk-ch" }), box = h("div", { class: "mk-chart" });
      const mills = it.kind === "yarn" && d.mills && d.mills[it.name];
      let last = null;
      const show = info => { last = info; if (info.change === null) { ch.className = "mk-ch rp-flat-t"; ch.textContent = it.date ? "as of " + day(it.date) : ""; return; }
        ch.className = "mk-ch rp-" + upDown(Math.round(info.change * 100)) + "-t"; ch.textContent = `${signed(info.change, dg)} (${pctSigned(info.pct, 2)}) ${info.range}`; };
      const node = h("div", { class: "mk-page mk-phone mk-pdetail" },
        h("a", { class: "mk-back", href: "#market", "aria-label": "Back to the list" }, "‹ Market prices"),
        h("div", { class: "mk-kind" }, KIND_WORDS[it.kind]), h("h2", { class: "mk-dname" }, it.name),
        h("div", { class: "mk-bigrow" }, big, h("span", { class: "mk-unit" }, "/" + unitShort(it))), ch, box,
        mills && mills.length ? h("div", { class: "card mk-mills" }, h("table", {}, h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Mill"), h("th", { scope: "col", class: "n" }, "Rs/kg"), h("th", { scope: "col", class: "n" }, "1M"))),
          h("tbody", {}, mills.map(m => h("tr", {}, h("td", {}, m.mill), h("td", { class: "n num" }, price(it, m.rate)), h("td", { class: "n rp-" + upDown(Math.round((m.pct || 0) * 100)) + "-t" }, m.pct === null ? "—" : pctSigned(m.pct, 1))))))) : null);
      keepChart(RP.priceChart(box, { points: it.points, range: keep.get("range", it.kind === "yarn" ? "1Y" : "1M"), digits: it.kind === "fx" ? 2 : 0, label: `${it.name} over time`,
        onRange: info => { keep.set("range", info.range); show(info); },
        onHover: p => { if (p) { big.textContent = cur(it) + fmt(p.value, dg); ch.className = "mk-ch rp-flat-t"; ch.textContent = it.kind === "yarn" ? monthWords(p.day) : day(p.day); } else { big.textContent = cur(it) + fmt(it.value, dg); if (last) show(last); } } }));
      return [node];
    }
  });
  const key = (label, value) => h("div", { class: "mk-key" }, h("div", { class: "mk-klbl" }, label), h("div", { class: "mk-kval num" }, value));
})();
