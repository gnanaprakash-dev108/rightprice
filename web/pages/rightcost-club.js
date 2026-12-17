/* Club orders, #club and #club/<Items group> (block FE-Club; part F2.5): fabrics of one Items group from one mill ordered
   together to reach a better band. Split from web/pages/rightcost-nego.js on 7 Dec 2026, moved as it was; it uses
   web/pages/rightcost-shared.js (RP_RC). Data: /api/club (rules/negotiate_routes.py). */
"use strict";

// ---------------------------------------------------------------- the page: #club/<Items group>
(function () {
  const { h, fill, fmt, day, getJSON, postJSON, toast, pageHead, can, dateBox, emptyState } = RP.kit;
  const { shown, notYet } = RP_RC;

  RP.page("club", { title: "Club orders", rail: "costs" }, async (arg, ctx) => {
    if (!(await shown())) return notYet("Club orders");
    let d;
    try { d = await getJSON("/api/club" + (arg ? "?group=" + encodeURIComponent(decodeURIComponent(arg)) : "")); }
    catch (e) { return [...pageHead("Club orders", "Fabrics to order together."), emptyState({ error: true, title: "Club orders could not be worked out", line: e.message })]; }
    const club = c => h("article", { class: "ng-club" },
      h("header", {}, h("b", {}, `${c.items_group} · ${c.mill}`), c.group_name ? h("div", { class: "muted" }, c.group_name) : null),
      h("p", {}, c.words), c.next_band && c.next_band.short_by ? h("p", { class: "muted" }, `The next band, ${c.next_band.band}, is ${fmt(c.next_band.short_by, 0)} m more.`) : null,
      // the new look (13 Dec 2026, track 3): the codes in the one table (the table tool, RP.grid: AG Grid on a computer, a
      // card each on a phone), in place of a table box inside the club's card; an id of its own for each club (its Items
      // group and mill), so no two tables on the page share one
      RP.grid({ id: "club-codes-" + encodeURIComponent(`${c.items_group}|${c.mill}`), label: `Club ${c.items_group} · ${c.mill}`, unit: ["code", "codes"], local: { rows: () => c.codes }, search: null,
        export: { url: "/api/lists/rightcost/download", method: "POST", name: `Club ${c.items_group} ${c.mill}` }, classes: { table: "ng-ctable" },
        columns: [{ id: "code", head: "Code", pin: true, value: x => x.code, cell: x => h("span", {}, h("b", {}, x.code), x.sure ? null : h("span", { class: "tag warn" }, " unsure")) },
          { id: "metres", head: "Metres", num: true, value: x => x.metres, cell: x => h("span", {}, fmt(x.metres, 0), h("span", { class: "muted" }, ` ${x.metres_from}`)) },
          { id: "band_alone", head: "Alone: band", value: x => x.band_alone },
          { id: "should_alone", head: "Should-cost alone", num: true, value: x => x.should_alone, cell: x => fmt(x.should_alone) },
          { id: "band_club", head: "Together: band", value: x => x.band_club },
          { id: "should_club", head: "Should-cost together", num: true, value: x => x.should_club, cell: x => fmt(x.should_club) },
          { id: "saving_per_m", head: "Saving Rs/m", num: true, value: x => x.saving_per_m, cell: x => fmt(x.saving_per_m) },
          { id: "saving", head: "Saving Rs", num: true, value: x => x.saving, cell: x => fmt(x.saving, 0) }],
        card: x => ({ title: x.code + (x.sure ? "" : " (unsure)"), sub: `${fmt(x.metres, 0)} m (${x.metres_from}) · alone ${x.band_alone} · together ${x.band_club}`,
          figs: [["Should-cost alone", fmt(x.should_alone)], ["Should-cost together", fmt(x.should_club)], ["Saving Rs/m", fmt(x.saving_per_m)], ["Saving Rs", fmt(x.saving, 0)]] }) }).node(),
      h("p", {}, h("b", {}, `Saving: Rs ${fmt(c.saving_sure, 0)} the tool is sure of`), c.saving_unsure ? ` · apart, Rs ${fmt(c.saving_unsure, 0)} it is unsure of` : ""),
      c.left_out.length ? h("p", { class: "muted" }, "Not in the club: " + c.left_out.map(x => `${x.code} (${x.why})`).join("; ")) : null);
    // look v2 (10 Dec 2026): the one line (the figures) stays; how it is worked out goes behind the ⓘ beside the title
    if (d.how) ctx.info(d.how);
    // GP, 17 Dec 2026 (no line of text above the content): the figures as a small tag on the title row
    const sum = d.count ? `${fmt(d.count, 0)} ${d.count === 1 ? "club" : "clubs"} reach a better band: Rs ${fmt(d.saving_sure, 0)} the tool is sure of` + (d.saving_unsure ? `, and apart Rs ${fmt(d.saving_unsure, 0)} it is unsure of` : "") + "." : "No fabrics to club: none would reach a better band together.";
    const tag = h("wa-tag", { class: "club-sum", size: "small", variant: d.count ? "brand" : "neutral", appearance: "filled-outlined", role: "status" }, sum);
    const onHead = ctx.headActs ? ctx.headActs(tag) : false;
    return [onHead ? null : h("p", { class: "sub" }, sum),
      d.group ? h("p", {}, h("a", { href: "#club" }, "Every Items group"), " · ", h("a", { href: "#group/" + encodeURIComponent(d.group) }, `The group's page (${d.group})`)) : null,
      d.clubs.length ? h("div", { class: "ng-clubs" }, d.clubs.map(club)) : emptyState({ icon: "inbox", title: "Nothing to club", line: "Two or more fabrics of one Items group from one mill whose metres together reach a better quantity band come here." })];
  });
})();
