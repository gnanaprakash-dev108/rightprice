/* FE-Purchases-FabGroups (the block split, GP, 7 Dec 2026): #groups, every Fab group, and the admin merge. Moved as
   is from web/purchases.js; the helpers the pages of Purchases share are web/pages/purchases-shared.js
   (window.RP_PUR). */
"use strict";
(function () {
  const { may, known, api, day, crumbs, table, wide, groupLink, leave, needsDb, head, secHead, page, confirmBox,
    fillP, reloadCosts } = window.RP_PUR;
  // ---------------------------------------------------------------- #groups: every Fab group, and the admin merge
  // part F3 (GP, 4 Dec 2026): searched, filtered, sorted and paged on the server (GET /api/groups). Part F3-C (GP, 7 Dec
  // 2026, "One table: Right cost's"): on Right cost's table (RP.table, web/pages/rightcost-table.js), as the Fab library,
  // Purchase lines and the Supplier list: its toolbar (like and exact search, "Showing X of Y records", cards or list, saved
  // views, sort, the Filters panel with "Bought in the last 12 months", ⋮ with Export as shown and the ticked rows), the tick
  // column, the Columns panel, the next 100 on the reader's own scroll, cards on a phone. The columns and figures as before.
  const list = { ready: false, table: null, noted: false };
  const GROUP_RECENT = [["yes", "In the last 12 months"], ["no", "Not in the last 12 months"]];
  const groupsTable = () => list.table || (list.table = RP.table({
    id: "groups", label: "Fab groups", code: "code", tableClass: "fg-fill",          // the table fills the page's width (look v2)
    key: g => g.code, title: g => g.code,
    toolLead: () => purchSwitch(),          // Fabric list · Fabric group at the toolbar's left (GP, 17 Dec 2026)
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
    const top = crumbs("Fabric group");          // Purchases › Fabric › Fabric group (Dec 11 J4)
    $("#selbar").hidden = true;
    const g = groupsTable(), d = g.data;
    if (g.error && !d && needsDb(g.error)) return fillP(main, top, head("Purchases"), h("p", { class: "note" }, g.error));
    if (!list.ready) return fillP(main, top, head("Purchases"), h("div", { class: "empty" }, "Loading…"));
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
    // the one line under the title (the counts); the rest of the page's words behind its ⓘ (look v2, 10 Dec 2026)
    fillP(main, top, c ? head("Purchases", h("span", {}, `${n0(c.groups)} ${c.groups === 1 ? "group" : "groups"} of ${n0(c.fabrics_grouped)} fabric codes.`),          // a count: stays on the page (GP, 17 Dec 2026)
      "Each Fab group is one cloth: the same construction in any colour, from any mill.",
        h("p", {}, `From ${n0(c.lines)} purchase lines` + (c.first ? `, ${day(c.first)} to ${day(c.last)}` : "") + `. ${n0(c.fabrics - c.fabrics_grouped)} codes are not grouped` + (d.not_grouped.length ? ` (${d.not_grouped.map(([k, n]) => `${k}: ${n0(n)}`).join("; ")})` : "") + ". A group is the nine fields of the PLM specification: content, route, weave, warp and weft count, EPI, PPI, finished width (within half an inch) and finish.",
          " ", may("page:purchase_files") ? h("a", { href: "#purchase-files" }, "Purchase files") : null)) : head("Purchases"),
      window.RP_PUR.ticks(g),
      may("do:merge_groups") ? h("section", { class: "sec noprint" }, secHead("h2", "Admin: merge two Fab groups",
        "When two groups are really one cloth (a finish or a count written two ways), merge one into the other. When they differ in more than width or finish you are asked twice."),
        h("div", { class: "mergerow" }, h("label", {}, "Merge ", a), h("label", {}, " into ", b), h("button", { type: "button", class: "btn fill", onclick: merge }, "Merge…"))) : null,
      d && d.merged.length ? h("section", { class: "sec" }, h("h3", {}, "Merged so far"), table(["Fab group", "Construction", "Counts in", "When", "By", ""], d.merged.map(m => [m.code, wide(m.name), groupLink(m.into), day(m.merged_at), m.merged_by || "",
        may("do:merge_groups") ? h("button", { type: "button", class: "btn line", onclick: () => undo(m.code) }, "Undo") : ""]), [])) : null);
  }

  // ---------------------------------------------------------------- what the shell sees
  window.RP_PAGES = Object.assign(window.RP_PAGES || {}, {
    groups: { enter: () => enterGroups(), render: renderGroups, title: () => "Fabric group · Purchases", rail: "purchases" },
  });
})();
