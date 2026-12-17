/* FE-Purchases-FabGroup (the block split, GP, 7 Dec 2026): #group/<code>, one Fab group's page. Moved as is from
   web/purchases.js; the helpers the pages of Purchases share are web/pages/purchases-shared.js (window.RP_PUR). */
"use strict";
(function () {
  const { plainWhy, may, known, api, day, crumbs, tile, table, wide, codeLink, millLink, priceChart,
    millSeries, priceSpan, rangeWords, rangeSub, periodBar, periodQuery, otherTable, apartTiles, ZLOI_WORDS,
    outliers, page, FR, takeFreight, basisNote, benchFar, info, secHead, waBtn, waIcon, keyTile } = window.RP_PUR;
  // the page draws inside .rp-purch (Purchases' look) and .fg-page, its own (purchases-fab-group.css)
  const fillP = (main, ...kids) => fill(main, h("div", { class: "rp-purch fg-page" }, ...kids));
  // ---------------------------------------------------------------- #group/<code>: one Fab group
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
    const top = crumbs(["Fabric group", "#groups"], (d && d.code) || p.code || "");
    $("#selbar").hidden = true;
    if (p.error) return fillP(main, top, purchTabs(), h("div", { class: "empty" }, p.error));
    if (!d) return fillP(main, top, purchTabs(), h("div", { class: "empty" }, "Loading…"));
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
    const aboutG = () => [`Fab group · ${n0(d.fabrics.length)} fabric ${d.fabrics.length === 1 ? "code" : "codes"} · the same construction in any colour` + (d.first ? (d.first === d.last ? ` · all bought on ${day(d.first)}` : ` · bought ${day(d.first)} to ${day(d.last)}`) : "") + ".", basisNote(), `"Priced well above the group" uses the negotiation brief's own rule: the Fab group price range is the middle half of the group's prices in the period (by default the last 12 months, ending today), kept between 5% and 10% either side of its median, and it needs purchases on at least ${d.min_for_range} separate orders. ${ZLOI_WORDS} A purchase whose code has no reliable should-cost is judged against the range's top alone. Should-cost is as Right cost has it, each code for the metres bought. ${d.basis || ""}`];
    // the merge and the printing notes (GP, 17 Dec 2026, "no explanation text"): a small tag beside the title each, the whole
    // sentence behind the tag's ⓘ (on paper, printed under the title); a conflict stays a red tag
    const asked = d.asked ? `${d.asked.code} (${d.asked.name}) was merged into this group` + (d.asked.merged_at ? ` on ${day(d.asked.merged_at)}` : "") + (d.asked.merged_by ? ` by ${d.asked.merged_by}` : "") + `. Its code stays ${d.asked.code} and is never given to another group.` : null;
    const printSaid = (() => { const pr = d.fabrics.filter(f => f.route_note && /^Costed as Printed/.test(f.route_note)).length, yd = d.fabrics.filter(f => f.route_note && !/^Costed as Printed/.test(f.route_note)).length;
      return pr || yd ? { n: pr + yd, words: (conflict ? "Should-cost not reliable: the data conflicts. " : "") + [pr ? `${n0(pr)} ${pr === 1 ? "code is" : "codes are"} costed as Printed` : "", yd ? `${n0(yd)} ${yd === 1 ? "code is" : "codes are"} costed with a print added to the yarn dyeing` : ""].filter(Boolean).join("; ")
        + ` because ${pr + yd === 1 ? "its" : "their"} Fab library pattern says print, though the group's dye method is ${d.fields.route}. ${pr + yd === 1 ? "Its" : "Their"} should-cost includes the printing, so it is above the other codes'.` } : null; })();
    const tagged = (cls, words, about, role) => h("span", { class: "fg-tag " + cls + " printnote", role: role || null }, words, info(about, "About: " + words));
    fillP(main, top,
      // the look of 13 Dec 2026: the title first; what the group is, the freight basis and the method behind its ⓘ; the
      // construction the one line under it; the actions as Web Awesome buttons
      h("div", { class: "dhead" }, h("div", {},
        h("div", { class: "headrow" }, h("h1", {}, d.code), info(aboutG(), `About Fab group ${d.code}`),
          // freight not set: said beside the title (its words behind the ⓘ), as the warning it was before
          FR.words && !FR.set ? h("span", { class: "fg-warn noprint", title: FR.words }, "Freight not set") : null,
          asked ? tagged("fg-merged", `Merged from ${d.asked.code}`, asked) : null,
          printSaid ? (conflict ? tagged("fg-red", "Should-cost not reliable", printSaid.words, "alert") : tagged("fg-note", `${n0(printSaid.n)} costed with printing`, printSaid.words)) : null),
        h("div", { class: "gname lead1" }, d.name),
        // on paper, what is behind the ⓘ is printed under the title, as before (what the group is, the freight basis, the method)
        h("div", { class: "printonly fg-about" }, aboutG().concat(asked || [], printSaid ? printSaid.words : []).map(x => typeof x === "string" ? h("p", { class: "muted" }, x) : x))),
        purchTabs(),          // Purchases' one tab row, on the title's row (GP, 17 Dec 2026, "Right cost is the model for space")
        h("div", { class: "dicons noprint" }, may("page:rightcost") ? waBtn("Club orders", null, { href: "#club/" + encodeURIComponent(d.code) }) : null,          // part F2.5: fabrics to order together
          waIcon("pdf", "Print this page", () => print()))),
      // one key figure and one short line each, in one slim strip (FE-Kit; GP, 17 Dec 2026); the rest behind each label's ⓘ
      RP.kit.kpiStrip(
        d.purchases === 0 && d.imports && d.imports.lines ? keyTile("Purchases", "No domestic purchase", "in the period", "", `In the period; the group's ${n0(d.imports.lines)} import ${d.imports.lines === 1 ? "line is" : "lines are"} kept apart, below` + (zlIn ? `; ${zlIn} ${zlIn === 1 ? "letter" : "letters"} of intent in the period left out` : "") + ".") :
        keyTile("Purchases", `${n0(d.purchases)}`, `${n0(d.orders)} ${d.orders === 1 ? "order" : "orders"}, ${n0(d.metres)} m`, "", `${n0(d.orders)} ${d.orders === 1 ? "order" : "orders"}, ${n0(d.metres)} m in the period` + (d.outside_period ? `; ${n0(d.outside_period)} more outside it` : "") + (zlIn ? `; ${zlIn} ${zlIn === 1 ? "letter" : "letters"} of intent in the period left out` : "") + "."),
        (() => { const bought = d.mills.filter(m => m.lines), only = d.mills.length - bought.length;
          return keyTile("Mills", `${bought.length}`, bought.length ? millName(bought[0].name) + (bought.length > 1 ? ` and ${bought.length - 1} more` : "") : only ? "letters of intent only" : "", "",
            [bought.slice(0, 3).map(m => millName(m.name)).join(", ") + (bought.length > 3 ? ` and ${bought.length - 3} more` : ""),
              only ? `${bought.length ? only + " more" : only} with letters of intent only, not counted` : ""].filter(Boolean).join(" · ")); })(),
        keyTile("Median price paid", r.median ? `Rs ${n2(r.median)}` : "None", r.median ? "paid " + priceSpan(r.low, r.high) : (d.imports && d.imports.lines ? "no domestic purchase in the period" : "")),
        (() => { const one = r.enough && d.mills.filter(m => m.lines).length === 1 ? "; one mill only: no cross-mill check" : "";
          return keyTile("Fab group price range", rangeWords(r), r.enough ? `${pc(r.lo)} to ${pc(r.hi)} round the median` : "too few orders", r.enough ? "" : "amber", rangeSub(r, d.min_for_range) + one); })(),
        conflict ? keyTile("Should-cost", "Not reliable", "the data conflicts", "amber", `The group says ${d.fields.route}, ${n0(clash)} of its ${n0(d.unreliable.of)} codes' pattern in the Fab library says print: the data conflicts; correct the Fab library first.`) :
        keyTile("Should-cost", sh.median ? `Rs ${n2(sh.median)}` : "Not costed", sh.median ? (vsShould !== null ? `the median paid is ${pc(vsShould)} against it` : "weighted by the metres bought") : "", "",
          sh.median ? (sh.low !== sh.high ? `Rs ${n2(sh.low)} to ${n2(sh.high)} across its codes (order size, pattern); ` : "") + (d.basis || "") + (vsShould !== null ? `; the median paid is ${pc(vsShould)} against it` : "") : (sh.why_not[0] || "")),
        keyTile("Priced well above the group", r.enough ? (d.above.length ? `Rs ${n0(d.above_rs)}` : "None") : "No range yet", r.enough ? (d.above.length ? `on ${n0(d.buckets.well)} ${d.buckets.well === 1 ? "purchase" : "purchases"} well above` : "none well above") : "too few orders to say", d.above.length ? "red" : "",
          r.enough ? [d.above.length ? `On ${n0(d.buckets.well)} ${d.buckets.well === 1 ? "purchase" : "purchases"} well above` : "None well above", d.buckets.slight ? `${n0(d.buckets.slight)} slightly above` : null, d.buckets.under_own ? `${n0(d.buckets.under_own)} above the range, under their own should-cost` : null].filter(Boolean).join("; ") + "." : null)),
      // the period chosen in the chart card's own header (GP, 17 Dec 2026)
      h("section", { class: "sec fg-chart" }, h("div", { class: "fg-charthead" }, secHead("h2", "Price over time, by mill", "One dot per purchase (lines of one order at one price share a dot). " + (matchMedia("(hover: none)").matches ? "Tap" : "Point at") + " a dot for its date, price, metres, mill and code." + (r.enough ? " The band is the Fab group price range (its median, " + pc(r.lo) + " to " + pc(r.hi) + ")." : "")), periodBar(d, choose)),
        pts.length ? priceChart({ points: pts, series, marks: conflict ? marks.filter(k => k.cls !== "should") : marks, period: d.period, band: r.enough ? { lower: r.lower, upper: r.upper, label: "Fab group price range" } : null, label: `Prices paid for ${d.code} by date and mill`, height: 300 }) : h("p", { class: "muted" }, d.imports && d.imports.lines ? "No domestic purchase on record, and no import line with an exchange rate to show in rupees." : "No purchase on record."),
      ),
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
      h("section", { class: "sec" }, secHead("h2", "Fabric codes in this group", "Every code of the group bought is listed here, from every mill, each costed as the supplier pages cost it. " + (d.basis || "")),
        table(["Fabric code", "Mills", "Purchases", "Metres", "Last price Rs/m", "Last bought", "Should-cost Rs/m", "Merged from · order remark"],
          d.fabrics.slice(0, p.all ? undefined : 25).map(f => [codeLink(f.code), wide(f.mills.join(", ")), n0(f.lines), n0(f.metres), f.last_price === null ? "" : n2(f.last_price), day(f.last_date), f.route_note && f.should_reliable === false ? h("span", { class: "muted", title: f.route_note }, "not reliable (data conflict)") : f.should ? [f.route_note ? h("span", { title: f.route_note }, n2(f.should) + (/^Costed as Printed/.test(f.route_note) ? " (as Printed)" : " (with printing)")) : n2(f.should),
            conflict ? h("div", { class: "small grpconf" }, "Its Fab group is marked not reliable (data conflict); this fabric's own costing is fine.") : null] : h("span", { class: "muted", title: f.should_why || "" }, "not costed"),
            h("span", { class: "muted", title: f.description ? "Order remark: " + f.description : null }, (f.in_group !== d.code ? `from ${f.in_group}` : "") + (f.description ? (f.in_group !== d.code ? " · " : "") + "remark ⓘ" : ""))]), [2, 3, 4, 6]),
        d.fabrics.length > 25 && !p.all ? h("p", { class: "noprint" }, waBtn(`Show all ${n0(d.fabrics.length)} codes (the 25 bought most often are shown)`, () => { p.all = true; render(); })) : null),
      h("section", { class: "sec" }, secHead("h2", "What makes this group", "The nine fields of each code's fabric spec, tidied (spellings of a count or a fibre made one) and then matched exactly, but for the finished width: codes whose widths are within half an inch of each other (directly or through other codes) are one group. A code whose specification is missing or incomplete is not put in any group."),
        h("dl", { class: "kv gfields" }, [["Content", d.fields.content], ["Dye method", d.fields.route], ["Weave", d.fields.weave], ["Warp", d.fields.warp], ["Weft", d.fields.weft], ["EPI x PPI", `${d.fields.epi} x ${d.fields.ppi}`], ["Finished width", d.fields.width_to && d.fields.width_to !== d.fields.width_in ? `${d.fields.width_in} to ${d.fields.width_to} in` : `${d.fields.width_in} in`], ["Finish", d.fields.finish]].map(([k, v]) => [h("dt", {}, k), h("dd", {}, String(v))])),
        (d.renamed || []).length ? [h("h3", {}, "Renamed"), h("ul", { class: "mon" }, d.renamed.map(x => h("li", {}, `On ${day(x.at)}: ${x.why}. It was ${x.from}; it is ${x.to}. Its code stays ${d.code}.`)))] : null,
        (d.respecified || []).length ? [h("h3", {}, "Specifications corrected"), h("ul", { class: "mon" }, d.respecified.map(m => h("li", {}, `${m.code} on ${day(m.at)}: ${m.why}.`)))] : null,
        (d.merges || []).length ? [h("h3", {}, "Merges"), h("ul", { class: "mon" }, d.merges.map(m => h("li", {}, `${m.code} ${m.why} on ${day(m.at)}${m.by ? " by " + m.by : ""}.`)))] : null,
        d.merged_in.length ? h("p", {}, "Also counted here, merged in by an admin: " + d.merged_in.map(x => `${x.code} (${x.name})`).join("; ") + ".") : null,
        d.moved_in.length || d.moved_out.length ? h("details", { class: "fold" }, h("summary", {}, h("b", {}, "Codes moved since"), ` (${n0(d.moved_in.length)} came in, ${n0(d.moved_out.length)} went out: show)`), h("ul", { class: "mon" },
          d.moved_in.map(m => h("li", {}, `${m.code} came in${m.from ? " from " + m.from : ""} on ${day(m.at)}: ${m.why}.`)),
          d.moved_out.map(m => h("li", {}, `${m.code} went ${m.to ? "to " + m.to : "out of every group"} on ${day(m.at)}: ${m.why}.`)))) : null));
  }

  // ---------------------------------------------------------------- what the shell sees
  window.RP_PAGES = Object.assign(window.RP_PAGES || {}, {
    group: { enter: enterGroup, render: renderGroup, title: p => p.arg || "Fab group", rail: "purchases" },
  });
})();
