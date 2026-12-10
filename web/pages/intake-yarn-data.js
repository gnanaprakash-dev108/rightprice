/* Market prices > Yarn prices > Bring in prices: Data sources, Our mills' prices and Price sites' data (FE-Market-BringIn;
   IA v3 part D4 and the check round's 36: moved from Yarn forecast's tabs as they were, BE-Forecast unchanged). They keep
   their permission, page:forecast (part D8): Bring in prices (web/pages/intake.js) draws them for a role with it, beside the
   three ways in of do:edit_rates. Every figure is the server's (rules/yarn_data.py); a reading is reviewed before it is
   kept, and keeping works the forecast out again. Seen outside: window.RPYarnData.sources(box, ctx) and .mills(box, ctx),
   each filling its box. */
(function () {
  "use strict";
  const { h, fill, fmt, day, getJSON, postJSON, toast, dataGrid, can } = RP.kit;
  const { exp, err, note } = RP_FC;          // the forecast pages' helpers (web/pages/forecast-shared.js): the lists' Export is theirs
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const ml = m => m ? `${MON[Number(m.slice(5, 7)) - 1]} ${m.slice(0, 4)}` : "—";
  const SOURCE_LINK = { worldbank: "World Bank Pink Sheet, monthly prices", wpi: "Office of the Economic Adviser: wholesale price index", txc_note: "Textile Commissioner: Statistical Note on Textile and Apparel",
    txc_lint: "Textile Commissioner: lint cotton prices", cai: "Cotton Association of India: daily spot rates" };

  // ------------------------------------------------------------------ Data sources: one row a source (picture 02)
  async function sources(body, ctx) {
    const d = await getJSON("/api/yarn-data");
    const review = h("div", { "aria-live": "polite" });
    const read = async (source, how) => {
      try { const r = await (await postJSON("/api/yarn-data/fetch", { source, how })).json(); toast("Reading in the background"); watch(r.fetch_id); } catch (e) { err(review, e); }
    };
    const watch = async id => {
      let f;
      try { f = await getJSON("/api/yarn-data/fetch/" + id); } catch (e) { return err(review, e); }
      if (f.status === "reading" && !f.stale) { fill(review, note(`Reading ${f.source_name}… ${f.progress || ""}`, "info")); setTimeout(() => { if (review.isConnected) watch(id); }, 2000); return; }
      showReview(f);
    };
    const showReview = f => {
      if (f.status === "failed" || f.stale) return fill(review, note(`Reading ${f.id} of ${f.source_name} ${f.stale ? "stopped" : "failed"}: ${f.error || ""}`, "err"));
      const acts = f.status === "review" && can("do:yarn_data") ? h("div", { class: "row-actions" },
        h("button", { class: "btn primary", type: "button", onclick: async () => { try { const r = await (await postJSON("/api/yarn-data/keep", { fetch_id: f.id })).json(); toast(`${r.kept} figures kept; ${r.replaced} replaced`); ctx.reload(); } catch (e) { toast(e.message, false); } } }, "Keep these figures"),
        h("button", { class: "btn", type: "button", onclick: async () => { try { await postJSON("/api/yarn-data/discard", { fetch_id: f.id }); toast("Discarded"); ctx.reload(); } catch (e) { toast(e.message, false); } } }, "Discard")) : null;
      fill(review, h("div", { class: "ib-review" }, h("h3", {}, `Review: ${f.source_name} (reading ${f.id}, ${f.how})`),
        h("p", { class: "sub", style: "margin:6px 0 12px" }, `${f.status === "review" ? "Waiting for review" : "This reading was " + f.status}. ${f.points} monthly figures in ${f.series.length} series: ${f.counts.new} new, ${f.counts.changed} changed, ${f.counts.same} the same as held. ` +
          ((f.about && f.about.files) || []).map(x => `the copy saved${x.taken ? " on " + day(x.taken) : ""}`).join("; ")),
        dataGrid({ columns: ["Series", "Unit", "Months", "From", "Through", "New", "Changed", "Same", "Note"], rows: f.series.map(s => [s.label, s.unit, s.months, ml(s.first), ml(s.last), s.new, s.changed, s.same, s.note || ""]) }, { id: "forecast-read-series", label: "Series read", unit: ["series", "series"], export: exp("Series read") }),
        h("details", { style: "margin-top:12px" }, h("summary", {}, `The figures (first ${f.rows_shown}, changed first)`),
          dataGrid({ columns: ["Series", "Month", "Figure", "Held now", "State"], rows: f.rows.map(r => [r.label, r.month, r.value, r.held, r.state]) }, { id: "forecast-read-figures", label: "Figures read", unit: ["figure", "figures"], export: exp("Figures read"), filter: true })),
        acts));
      review.scrollIntoView({ block: "start" });
    };
    // the latest reading of each source (the readings come newest first)
    const last = {};
    for (const f of d.fetches) if (!last[f.source]) last[f.source] = f;
    const lastOf = s => { const f = last[s.id]; return f ? `${f.stale ? "stopped" : f.status === "kept" ? "Read" : f.status}, ${day(f.asked_at)}` : "—"; };
    const rows = d.sources.map(s => h("tr", { class: "yf-src", "data-source": s.id },
      h("td", {}, h("b", {}, s.name), h("div", { class: "sub" }, s.what),
        s.url ? h("div", { class: "sub yf-url" }, h("a", { href: s.url, target: "_blank", rel: "noopener" }, SOURCE_LINK[s.id] || `${s.name.split(":")[0]}: its web page`)) : null,
        h("details", { class: "ib-terms" }, h("summary", {}, "Terms"), h("p", { class: "sub" }, s.terms), s.on ? null : h("p", { class: "sub" }, s.why_off))),
      h("td", { "data-label": "Switch" }, h("span", { class: "tag " + (s.on ? "ok" : "warn") }, s.on ? "On" : "Off")),
      h("td", { "data-label": "Held" }, s.held.series ? `${s.held.series} series, ${fmt(s.held.points, 0)} monthly figures, ${ml(s.held.first)} to ${ml(s.held.last)}` : "nothing yet"),
      h("td", { "data-label": "Last read" }, lastOf(s)),
      h("td", { class: "ib-acts" }, s.on && can("do:yarn_data") ? (s.local ? h("button", { class: "btn small", type: "button", onclick: () => read(s.id, "web") }, "Read") :
        [h("button", { class: "btn small", type: "button", onclick: () => read(s.id, "web") }, "Read from the web"),
          s.saved_copy.length ? h("button", { class: "btn small", type: "button", onclick: () => read(s.id, "saved copy") }, `Read the saved copy (${day(s.saved_copy[0].taken)})`) : null]) : null)));
    const fl = d.fetches.length ? dataGrid({ columns: ["Reading", "Source", "From", "State", "Asked", "By", "Note"], rows: d.fetches.map(f => [f.id, f.source_name, f.how, f.stale ? "stopped" : f.status, day(f.asked_at), f.asked_by, f.error || f.progress || ""]) },
      { id: "forecast-readings", label: "Readings", unit: ["reading", "readings"], export: exp("Readings lately"), onRow: r => watch(r[0]) }) : h("p", { class: "empty" }, "Nothing read yet.");
    fill(body, h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Data sources" },
      h("table", { class: "ib-sources" }, h("thead", {}, h("tr", {}, ["Source", "Switch", "Held", "Last read", ""].map(c => h("th", { scope: "col" }, c)))), h("tbody", {}, rows))),
      h("details", { class: "ib-readings" }, h("summary", {}, `Readings lately (${d.fetches.length})`), h("p", { class: "sub", style: "margin:6px 0 12px" }, "Click a reading to see it."), fl), review);
  }

  // ------------------------------------------------------------------ Our mills' prices (and a price site's, typed)
  async function mills(body, ctx) {
    const [mill, site] = await Promise.all([getJSON("/api/yarn-data/prices?scope=mills"), getJSON("/api/yarn-data/prices?scope=site")]);
    const msg = h("div", { "aria-live": "polite" });
    const whose = h("select", { id: "ym-whose", "aria-label": "Whose prices" }, h("option", { value: "" }, "Our mills' prices"), mill.sites.map(s => h("option", { value: s }, "Price site: " + s)));
    const lines = h("tbody");
    const addLine = () => {
      const yarn = h("select", { "aria-label": "Yarn" }, mill.yarns.map(y => h("option", { value: y.key }, y.key)));
      const tr = h("tr", {}, h("td", { "data-label": "Yarn" }, yarn), h("td", { "data-label": "Month" }, h("input", { type: "month", "aria-label": "Month", max: RP.kit.todayIso().slice(0, 7) })),
        h("td", { "data-label": "Rs/kg" }, h("input", { type: "number", min: "50", max: "5000", step: "any", class: "cell n", "aria-label": "Rs/kg" })),
        h("td", { "data-label": "Mill" }, h("input", { type: "text", class: "cell", "aria-label": "Mill", placeholder: "Mill" })), h("td", { "data-label": "GST" }, h("label", { class: "ib-tick" }, h("input", { type: "checkbox", "aria-label": "Includes GST" }))),
        h("td", { "data-label": "Note" }, h("input", { type: "text", class: "cell", "aria-label": "Note" })), h("td", {}, h("button", { class: "icon-btn sm", type: "button", "aria-label": "Remove this line", onclick: () => tr.remove() }, "×")));
      lines.append(tr);
    };
    addLine();
    const form = can("do:edit_rates") ? h("div", { class: "ib-add", hidden: true },
      h("div", { class: "field", style: "max-width:320px" }, h("label", { for: "ym-whose" }, "Whose prices"), whose),
      h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Prices to add", style: "margin-top:12px" },
        h("table", { class: "edit" }, h("thead", {}, h("tr", {}, ["Yarn", "Month", "Rs/kg", "Mill", "GST", "Note", ""].map(c => h("th", { scope: "col" }, c)))), lines)), msg,
      h("div", { class: "row-actions" }, h("button", { class: "btn", type: "button", onclick: addLine }, "Add a line"),
        h("button", { class: "btn primary", type: "button", "data-add": "prices", onclick: async () => {
          const rows = [...lines.rows].map(tr => { const i = tr.querySelectorAll("input,select"); return { yarn_key: i[0].value, month: i[1].value, rate: i[2].value, mill: i[3].value, gst: i[4].checked, note: i[5].value }; });
          try { const r = await (await postJSON("/api/yarn-data/prices", { scope: whose.value ? "site" : "mills", site: whose.value, rows })).json(); toast(`${r.added} prices added`); ctx.reload(); }
          catch (e) { err(msg, e); }
        } }, "Add"))) : null;
    const open = form ? h("button", { class: "btn", type: "button", "aria-expanded": "false", onclick: e => { form.hidden = !form.hidden; e.currentTarget.setAttribute("aria-expanded", String(!form.hidden)); } }, "+ Add prices") : null;
    const list = (d, title) => d.rows.length ? dataGrid({ columns: ["Yarn", "Month", "Rs/kg", d.scope === "site" ? "Site" : "Mill", "GST", "Note", "Entered", "Number"],
      rows: d.rows.map(r => [r.yarn_key, ml(r.month), r.rate, d.scope === "site" ? r.site : r.mill, r.gst ? "with GST" : "", r.note + (r.via !== "typed" ? ` (${r.via})` : ""), `${day(r.entered_at)} ${r.entered_by}`, r.id]) },
      { id: d.scope === "site" ? "forecast-site-prices" : "forecast-mill-prices", label: title, unit: ["price", "prices"], export: exp(title), hide: [7], filter: d.rows.length > 12, onRow: can("do:edit_rates") ? async r => { if (!(await confirmBox("Remove this price?", `Remove ${r[0]}, ${r[1]}, Rs ${r[2]}? It is kept, marked removed, and the forecast is worked out again.`, "Remove", { danger: true }))) return; try { await postJSON("/api/yarn-data/prices/remove", { id: r[7] }); toast("Removed"); ctx.reload(); } catch (e) { toast(e.message, false); } } : null })
      : h("p", { class: "empty" }, "None yet.");
    // Price sites' data (check round 36): with Our mills' prices, the prices of a price site, typed or brought in
    fill(body, h("div", { class: "card-head" }, h("h2", {}, "Our mills' prices"), open), form, list(mill, "Our mills' prices"),
      h("div", { class: "ib-sites" }, h("h3", {}, "Price sites' data"), list(site, "Price sites' data")));
  }

  window.RPYarnData = { sources, mills };
})();
