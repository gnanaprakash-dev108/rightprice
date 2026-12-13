/* Home > Dashboard: the money row and "Negotiate first" (part Home money, 3 Dec 2026). Four tiles on top of Home, each a key figure
   and one short line (the rest behind its ⓘ), and the list behind each under them (a tile pressed shows its list). The figures are
   the server's (rules/home_money.py, GET /api/home/money): the page adds nothing up of its own.
   web/pages/dashboard.js hands it the request: RP.homeMoney.card(getJSON("/api/home/money")). */
(function () {
  "use strict";
  const { h, fmt, plural, getJSON, can } = RP.kit;
  // big sums the Indian way in words, as the supplier pages write them: Rs 8.31 lakh, Rs 5.34 crore; under a lakh in full
  const money = v => { const a = Math.abs(v || 0); return a >= 1e7 ? `Rs ${(v / 1e7).toFixed(2)} crore` : a >= 1e5 ? `Rs ${(v / 1e5).toFixed(2)} lakh` : `Rs ${fmt(v || 0, 0)}`; };
  const rs2 = v => v === null || v === undefined ? "" : `Rs ${fmt(v, 2)}`;
  const signed = (v, d = 1) => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(d) + "%";
  const short = n => (typeof millName === "function" ? millName(n) : n);

  // a fabric's brief: its page, on the Negotiation tab (Right cost's fabric page, web/pages/rightcost-item.js)
  function openBrief(key) {
    try { if (typeof tabMemo === "function") tabMemo(key, "negotiation"); } catch (e) { /* the page opens on its first tab */ }
    RP.shell.go("item/" + encodeURIComponent(key));
  }
  // a row's button: Web Awesome's (look of 13 Dec 2026), small and outlined; until its components are in it reads as a button all the same
  const waBtn = (label, run) => h("wa-button", { size: "small", appearance: "outlined", class: "hm-btn", onclick: run }, label);
  function actions(r) {
    const out = [];
    if (can("page:rightcost")) out.push(waBtn("Open the brief", () => openBrief(r.key)));
    if (can("do:draft") && typeof draftDialog === "function") {
      if (r.draft) out.push(waBtn("Draft a message", () => draftDialog({ type: "fabric", key: r.key }, r.code_mill, r.code_mill_key)));
      else { const why = `A draft for ${r.code} goes to ${short(r.code_mill)}, the mill most of it was bought from`; out.push(h("span", { class: "hm-note", title: why }, why)); }
    }
    return out.length ? h("div", { class: "hm-acts" }, out) : null;
  }
  const barWords = r => r.bar_is === "range" ? `its group ${r.fab_group}'s usual top` : r.bar_is === "own" ? "its own should-cost + freight" : "its bar";
  // one "label: value" line: the label shows on a phone (each row a card) and beside Paid and Against on a computer
  const kv = (label, ...value) => h("div", { class: "hm-kv" }, h("span", { class: "hm-k" }, label + ": "), ...value);
  const small = t => h("span", { class: "hm-sm" }, t);
  /* Negotiate first's rows (13 Dec 2026, the live review: "a tidy list"): one line a purchase in columns on a computer (the
     fabric, the mill, paid and against, Right cost, the rupees above the range, the buttons), a card on a phone. The same
     facts as before, word for word in the cells' hover where a cell is short. */
  function row(r) {
    const mill = can("page:rightcost") && r.mill_key ? h("a", { href: "#supplier/" + encodeURIComponent(r.mill_key), title: short(r.mill) }, short(r.mill)) : h("span", { title: short(r.mill) }, short(r.mill));
    return h("li", { class: "hm-row hm-trow" },
      h("div", { class: "hm-head", title: r.description ? `${r.code} ${r.description}` : r.code }, h("b", {}, r.code), r.description ? h("span", { class: "hm-desc" }, " " + r.description) : null),
      h("div", { class: "hm-fig" }, h("b", { class: "hm-above" }, `+${rs2(r.above_per_m)}`), h("span", { class: "hm-pct" }, ` (${signed(r.above_pct)})`),
        h("div", { class: "hm-sub" }, `${money(r.above_range)} above the range`)),
      h("div", { class: "hm-c hm-cmill" }, kv("Mill", mill)),
      h("div", { class: "hm-c hm-cpaid" },
        kv("Paid", rs2(r.paid), small(` on ${fmt(r.well_metres, 0)} m` + (r.purchases > 1 ? ` (${r.purchases} purchases)` : ""))),
        kv("Against", rs2(r.bar), small(` (${barWords(r)})`))),
      h("div", { class: "hm-c hm-crc" }, kv("Right cost", `${r.band}, ${r.firm ? "firm" : "tool unsure"}`, small(` · ${signed(r.gap_pct)} on should-cost + freight (${rs2(r.delivered)}) over all its metres`))),
      actions(r));
  }
  // the column names over Negotiate first's rows (a computer only: a phone's rows are cards with their labels)
  const rowHead = () => h("div", { class: "hm-thead", "aria-hidden": "true" }, h("span", {}, "Fabric"), h("span", {}, "Mill"), h("span", {}, "Paid and against"),
    h("span", {}, "Right cost"), h("span", { class: "n" }, "Above the range"), h("span", {}, ""));
  const rowList = (tag, rows, each) => h("div", { class: "hm-tbl" }, rowHead(), h(tag, { class: "hm-list hm-grid" }, rows.map(each)));

  function card(promise) {
    const box = h("section", { class: "hm", "aria-label": "Money at stake" }, h("p", { class: "sub", style: "margin:0" }, "Working out the money row…"));
    let d = null, pick = "above", tries = 0;
    const load = async limit => {
      try {
        d = await (limit === undefined ? promise : getJSON("/api/home/money?limit=" + limit));
        if (d.updating && !d.negotiate.length && tries < 60) { tries += 1; paint(); setTimeout(() => { promise = getJSON("/api/home/money"); load(); }, 5000); return; }
        paint();
      } catch (e) { box.replaceChildren(h("p", { class: "notice warn", style: "margin:0" }, "The money row could not be worked out: " + e.message)); }
    };
    const seeAll = (total, shown) => total > shown ? h("button", { type: "button", class: "linkish hm-all", onclick: () => load(0) }, `See all ${fmt(total, 0)}`) : null;
    const apart = (title, rows, total, why) => rows.length ? h("details", { class: "hm-apart" }, h("summary", {}, `${title}: ${fmt(total, 0)}`), h("p", { class: "sub" }, why),
      rowList("ul", rows, r => r.purchases ? row(r) : h("li", { class: "hm-row" }, h("div", { class: "hm-main" },
        h("div", {}, h("b", {}, r.code), r.description ? h("span", { class: "hm-desc" }, " " + r.description) : null),
        h("div", { class: "hm-sub" }, `${short(r.code_mill)}: Rs ${fmt(r.price, 2)} paid, ${signed(r.gap_pct)} on should-cost + freight (${rs2(r.delivered)})`
          + (r.group_upper ? `; its group ${r.fab_group} usually pays up to ${rs2(r.group_upper)}` : "")), actions(r))))) : null;

    function list() {
      const t = d.tiles;
      if (pick === "codes") {
        return [h("div", { class: "card-head" }, h("div", {}, h("h2", {}, "Codes above the range"),
            h("div", { class: "sub", style: "margin:2px 0 0" }, `${fmt(t.codes.n, 0)} of the ${fmt(t.codes.m, 0)} codes bought with a reliable should-cost, the most rupees above the range first.`))),
          d.codes.length ? h("ol", { class: "hm-list" }, d.codes.map(c => h("li", { class: "hm-row" }, h("div", { class: "hm-main" },
            h("div", {}, h("b", {}, c.code), c.description ? h("span", { class: "hm-desc" }, " " + c.description) : null),
            h("div", { class: "hm-sub" }, `Bought from ${c.mills.map(short).join(", ")}: ${plural(c.purchases, "purchase")} above the range; ${signed(c.gap_pct)} on should-cost + freight (${rs2(c.delivered)}) over all its metres`),
            can("page:rightcost") ? h("div", { class: "hm-acts" }, h("button", { type: "button", class: "btn small line", onclick: () => openBrief(c.key) }, "Open the brief")) : null),
            h("div", { class: "hm-fig" }, h("b", { class: "hm-above" }, money(c.above_range)), h("div", { class: "hm-sub" }, "above the range"))))) : h("p", { class: "empty" }, "No code is above the range where the tool is sure of its verdict."),
          seeAll(d.codes_total, d.codes.length),
          d.inside_total ? h("p", { class: "sub" }, `Not counted: ${plural(d.inside_total, "Push code")} only on should-cost (inside what its group usually pays)` + (d.no_range_total ? `, ${fmt(d.no_range_total, 0)} with no group range yet` : "") + (d.unsure_total ? `, ${fmt(t.codes.unsure, 0)} the tool is unsure of` : "") + ". Negotiate first lists them apart.") : null];
      }
      if (pick === "above") {
        const rows = d.negotiate;
        return [h("div", { class: "card-head" }, h("div", {}, h("div", { class: "hm-h2" }, h("h2", {}, "Negotiate first"), RP.kit.infoBtn ? RP.kit.infoBtn(["Each mill's purchases of a fabric are one row."], "About Negotiate first") : null),
            h("div", { class: "sub", style: "margin:2px 0 0" }, "Purchases above the range that the tool is sure of, the most rupees first."))),
          rows.length ? rowList("ol", rows, row) : h("p", { class: "empty" }, "No purchase is above the range where the tool is sure of its verdict."),
          seeAll(d.negotiate_total, d.negotiate.length),
          apart("Push on should-cost, but inside what the group usually pays (not added)", d.inside, d.inside_total,
            "Above the top of the range against should-cost, so Push on the fabric's page, but no purchase is above what its Fab group usually pays: there is no case on the price paid. On its supplier page these count."),
          apart("Push, but the group has no range yet (not added)", d.no_range, d.no_range_total, "Its Fab group has purchases on fewer than 5 separate orders in the period, so there is no range to set a purchase against."),
          apart("Push the tool is unsure of (not added)", d.unsure, d.unsure_total, `${money(t.above.unsure_rs)} above the range on these. The tool is unsure of the verdict (open the fabric for why): ask the mill for its break-up before pushing.`)];
      }
      const millCell = m => h("td", { "data-l": "Mill" }, can("page:rightcost") ? h("a", { href: "#supplier/" + encodeURIComponent(m.key) }, short(m.name)) : short(m.name));
      const td = (label, v) => h("td", { class: "n", "data-l": label }, v);
      const table = (cols, rows) => h("div", { class: "table-wrap" }, h("table", { class: "hm-table" },
        h("thead", {}, h("tr", {}, cols.map((c, i) => h("th", i ? { class: "n" } : {}, c)))), h("tbody", {}, rows)));
      if (pick === "paid") {
        return [h("div", { class: "card-head" }, h("div", {}, h("h2", {}, "Paid against should-cost, by mill"),
            h("div", { class: "sub", style: "margin:2px 0 0" }, "The Supplier list's own figures: each mill's price paid over its should-cost plus freight, on the metres with a reliable should-cost."))),
          table(["Mill", "Paid Rs/m", "Should-cost + freight Rs/m", "Paid against should-cost", "Metres costed"], d.mills.map(m => h("tr", {}, millCell(m),
            td("Paid Rs/m", m.paid === null ? "" : fmt(m.paid, 2)), td("Should-cost + freight", m.should === null ? "" : fmt(m.should, 2)),
            td("Against should-cost", m.gap === null ? "not costed" : [signed(m.gap), m.gap_unsure ? h("span", { class: "tag warn", style: "margin-left:6px" }, "tool unsure") : null]),
            td("Metres costed", fmt(m.metres, 0)))))];
      }
      return [h("div", { class: "card-head" }, h("div", {}, h("h2", {}, "What was bought, by mill"),
          h("div", { class: "sub", style: "margin:2px 0 0" }, `Price paid times metres on every line that counts in prices, ${d.period.label}; each line under the mill written on it.`))),
        table(["Mill", "Bought", "Metres", "1% of it", "Above the range, firm"], d.bought_by_mill.map(m => h("tr", {}, millCell(m),
          td("Bought", money(m.value)), td("Metres", fmt(m.metres, 0)), td("1% of it", money(m.value / 100)),
          td("Above the range, firm", m.above_range ? `${money(m.above_range)} (${plural(m.codes_above, "code")})` : "none"))))];
    }

    /* a tile (13 Dec 2026, the live review): its key figure and one short line; the rest of what it said (its detail), its
       line and how it is worked out are its hover and behind its ⓘ (a phone has no hover). Every figure is the same. */
    function tile(id, value, line, detail, red) {
      const t = d.tiles[id], more = [detail, t.line, t.how].filter(Boolean);
      return h("div", { class: "hm-tbox" },
        h("button", { type: "button", class: "hm-tile" + (pick === id ? " on" : ""), "aria-pressed": String(pick === id), "aria-controls": "hm-list",
            onclick: () => { pick = id; paint(); }, title: more.join("\n\n") },
          h("span", { class: "hm-label" }, t.label), h("span", { class: "hm-v" + (red ? " hm-red" : "") }, value), h("span", { class: "hm-tsub" }, line)),
        RP.kit.infoBtn ? RP.kit.infoBtn(more, "About " + t.label) : null);
    }
    function paint() {
      if (!d) return;
      const t = d.tiles;
      if (d.updating && !d.negotiate.length) {
        box.replaceChildren(h("p", { class: "sub", style: "margin:0" }, "The purchases are being costed in the background: the money row shows here once it is done (a minute or two)."));
        return;
      }
      const ab = t.above, co = t.codes, pa = t.paid, le = t.lever;
      const tiles = h("div", { class: "hm-tiles" },
        tile("above", money(ab.rs), `on ${plural(ab.codes, "code")} (${plural(ab.purchases, "purchase")})`,
          ab.unsure_rs ? `${money(ab.unsure_rs)} more where the tool is unsure, not added.` : null, ab.rs > 0),
        tile("codes", `${fmt(co.n, 0)} of ${fmt(co.m, 0)}`, "codes bought and costed",
          co.inside ? `${fmt(co.inside, 0)} more Push only on should-cost.` : null, co.n > 0),
        tile("paid", pa.gap === null ? "not costed" : signed(pa.gap), pa.gap === null ? "no purchase with a reliable should-cost" : `Rs ${fmt(pa.paid, 2)} against Rs ${fmt(pa.should, 2)} a metre` + (pa.unsure ? ", tool unsure of most" : ""),
          pa.gap === null ? null : `Rs ${fmt(pa.paid, 2)} against Rs ${fmt(pa.should, 2)} a metre, over ${fmt(pa.metres, 0)} m` + (pa.unsure ? " (the tool is unsure of most)." : ".")),
        tile("lever", money(le.one_pct), `on ${money(le.base)} bought`,
          `On ${money(le.base)} bought, ${fmt(le.metres, 0)} m, ${d.period.label.replace(/^the last 12 months \((.*)\)$/, "$1")}.`));
      // one heading; its line and how it is worked out behind the ⓘ beside it (13 Dec 2026: one line on the page, under the title)
      const about = [`Bulk orders in rupees a metre, ${d.period.label}.`, "Press a tile for the list behind it.",
        ...Object.values(t).map(x => `${x.label} (${x.line}): ${x.how}`), d.basis, d.freight ? d.freight.words : null,
        `Against should-cost alone (the supplier pages' "paid above the range"): ${money(ab.vs_should_rs)} on ${plural(ab.vs_should_codes, "Push code")} the tool is sure of. Home counts a purchase only when it is also above what its Fab group usually pays.`].filter(Boolean);
      const head = h("div", { class: "card-head" }, h("div", { class: "hm-h2" }, h("h2", {}, "Money at stake"), RP.kit.infoBtn ? RP.kit.infoBtn(about, "About Money at stake") : null));
      box.replaceChildren(head, tiles, h("div", { id: "hm-list", class: "card hm-body" }, list()));
    }
    load();
    return box;
  }
  RP.homeMoney = { card };
})();
