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
      h("div", { class: "calc-tablebox" }, h("table", { class: "grid rc ng-ctable" },
        h("thead", {}, h("tr", {}, ["Code", "Metres", "Alone: band", "Should-cost alone", "Together: band", "Should-cost together", "Saving Rs/m", "Saving Rs"].map((t, i) => h("th", { class: [1, 3, 5, 6, 7].includes(i) ? "n" : null }, t)))),
        h("tbody", {}, c.codes.map(x => h("tr", {}, h("td", { "data-l": "Code" }, h("b", {}, x.code), x.sure ? null : h("span", { class: "tag warn" }, " unsure")), h("td", { class: "n", "data-l": "Metres" }, fmt(x.metres, 0), h("div", { class: "muted" }, x.metres_from)),
          h("td", { "data-l": "Alone" }, x.band_alone), h("td", { class: "n", "data-l": "Should-cost alone" }, fmt(x.should_alone)), h("td", { "data-l": "Together" }, x.band_club), h("td", { class: "n", "data-l": "Should-cost together" }, fmt(x.should_club)),
          h("td", { class: "n", "data-l": "Saving Rs/m" }, fmt(x.saving_per_m)), h("td", { class: "n", "data-l": "Saving Rs" }, fmt(x.saving, 0))))))),
      h("p", {}, h("b", {}, `Saving: Rs ${fmt(c.saving_sure, 0)} the tool is sure of`), c.saving_unsure ? ` · apart, Rs ${fmt(c.saving_unsure, 0)} it is unsure of` : ""),
      c.left_out.length ? h("p", { class: "muted" }, "Not in the club: " + c.left_out.map(x => `${x.code} (${x.why})`).join("; ")) : null);
    // look v2 (10 Dec 2026): the one line (the figures) stays; how it is worked out goes behind the ⓘ beside the title
    if (d.how) ctx.info(d.how);
    return [h("p", { class: "sub" }, d.count ? `${fmt(d.count, 0)} ${d.count === 1 ? "club" : "clubs"} reach a better band: Rs ${fmt(d.saving_sure, 0)} the tool is sure of` + (d.saving_unsure ? `, and apart Rs ${fmt(d.saving_unsure, 0)} it is unsure of` : "") + "." : "No fabrics to club: none would reach a better band together."),
      d.group ? h("p", {}, h("a", { href: "#club" }, "Every Items group"), " · ", h("a", { href: "#group/" + encodeURIComponent(d.group) }, `The group's page (${d.group})`)) : null,
      d.clubs.length ? h("div", { class: "ng-clubs" }, d.clubs.map(club)) : emptyState({ icon: "inbox", title: "Nothing to club", line: "Two or more fabrics of one Items group from one mill whose metres together reach a better quantity band come here." })];
  });
})();
