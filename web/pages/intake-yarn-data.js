/* Market prices > Yarn prices > Bring in prices: Data sources, Our mills' prices and Price sites' data (FE-Market-BringIn;
   IA v3 part D4 and the check round's 36: moved from Yarn forecast's tabs as they were, BE-Forecast unchanged). They keep
   their permission, page:forecast (part D8): Bring in prices (web/pages/intake.js) draws them for a role with it, beside the
   three ways in of do:edit_rates. Every figure is the server's (rules/yarn_data.py); a reading is reviewed before it is
   kept, and keeping works the forecast out again. Seen outside: window.RPYarnData.sources(box, ctx) and .mills(box, ctx),
   each filling its box. Stage 4 (GP, 17 Dec 2026): .sites(box, ctx), Bring in prices > Web sites: a row a yarn web site (name,
   web address, what it gives, how often, last read, prices held, on/off for an Admin), + Add a web address (Admin; stored, its
   reader to be built), and Waiting for your OK (each reading of a site: Keep or Skip, an Admin's). rules/yarn_web.py. */
(function () {
  "use strict";
  const { h, fill, fmt, day, when, getJSON, postJSON, toast, dataGrid, can, infoBtn } = RP.kit;
  const { exp, err, note, wv, btn, pick } = RP_FC;          // the forecast pages' helpers (web/pages/forecast-shared.js): the lists' Export is theirs
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const ml = m => m ? `${MON[Number(m.slice(5, 7)) - 1]} ${m.slice(0, 4)}` : "—";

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
        btn("Keep these figures", { onclick: async () => { try { const r = await (await postJSON("/api/yarn-data/keep", { fetch_id: f.id })).json(); toast(`${r.kept} figures kept; ${r.replaced} replaced`); ctx.reload(); } catch (e) { toast(e.message, false); } } }, "primary"),
        btn("Discard", { onclick: async () => { try { await postJSON("/api/yarn-data/discard", { fetch_id: f.id }); toast("Discarded"); ctx.reload(); } catch (e) { toast(e.message, false); } } })) : null;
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
    // the live review (13 Dec 2026): one table, a row a source: its name (a link to its web page), the switch, what is held, the
    // last reading and its buttons; what it is, its terms and why it is off behind the ⓘ beside its name
    const rows = d.sources.map(s => h("tr", { class: "yf-src", "data-source": s.id },
      h("td", { "data-label": "Source" }, h("div", { class: "ib-src" }, h("span", { class: "ib-name" }, s.url ? h("a", { href: s.url, target: "_blank", rel: "noopener", title: s.name }, s.name) : h("b", { title: s.name }, s.name)),
        infoBtn([s.what, "Terms: " + s.terms, s.on ? null : s.why_off].filter(Boolean), "About " + s.name))),
      h("td", { "data-label": "Switch" }, h("wa-tag", { size: "small", variant: s.on ? "success" : "neutral", class: "ib-onoff" }, s.on ? "On" : "Off")),
      h("td", { "data-label": "Held" }, s.held.series ? `${s.held.series} series, ${fmt(s.held.points, 0)} monthly figures, ${ml(s.held.first)} to ${ml(s.held.last)}` : "nothing yet"),
      h("td", { class: "nw", "data-label": "Last read" }, lastOf(s)),
      h("td", {}, h("div", { class: "ib-acts" }, s.on && can("do:yarn_data") ? (s.local ? btn("Read", { onclick: () => read(s.id, "web") }, "small") :
        [btn("Read from the web", { onclick: () => read(s.id, "web") }, "small"),
          s.saved_copy.length ? btn(`Read the saved copy (${day(s.saved_copy[0].taken)})`, { onclick: () => read(s.id, "saved copy") }, "small") : null]) : null))));
    const fl = d.fetches.length ? dataGrid({ columns: ["Reading", "Source", "From", "State", "Asked", "By", "Note"], rows: d.fetches.map(f => [f.id, f.source_name, f.how, f.stale ? "stopped" : f.status, day(f.asked_at), f.asked_by, f.error || f.progress || ""]) },
      { id: "forecast-readings", label: "Readings", unit: ["reading", "readings"], export: exp("Readings lately"), onRow: r => watch(r[0]) }) : h("p", { class: "empty" }, "Nothing read yet.");
    fill(body, h("div", { class: "table-wrap ib-plain", tabindex: "0", role: "region", "aria-label": "Data sources" },
      h("table", { class: "ib-sources" }, h("thead", {}, h("tr", {}, ["Source", "Switch", "Held", "Last read", ""].map(c => h("th", { scope: "col" }, c ? c : h("span", { class: "visually-hidden" }, "Actions"))))), h("tbody", {}, rows))),
      h("details", { class: "ib-readings" }, h("summary", {}, `Readings lately (${d.fetches.length})`), h("p", { class: "sub", style: "margin:6px 0 12px" }, "Click a reading to see it."), fl), review);
  }

  // ------------------------------------------------------------------ Our mills' prices (and a price site's, typed)
  async function mills(body, ctx) {
    const [mill, site] = await Promise.all([getJSON("/api/yarn-data/prices?scope=mills"), getJSON("/api/yarn-data/prices?scope=site")]);
    const msg = h("div", { "aria-live": "polite" });
    // whose prices: "mills", or "site:<its name>" (a Web Awesome select has no empty value)
    const whose = pick({ id: "ym-whose", "aria-label": "Whose prices", label: "Whose prices" }, [["mills", "Our mills' prices"], ...mill.sites.map(s => ["site:" + s, "Price site: " + s])], "mills");
    const siteOf = () => { const v = wv(whose); return v.startsWith("site:") ? v.slice(5) : ""; };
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
      h("div", { class: "row-actions" }, btn("Add a line", { onclick: addLine }),
        btn("Add", { "data-add": "prices", onclick: async () => {
          const rows = [...lines.rows].map(tr => { const i = tr.querySelectorAll("input,select"); return { yarn_key: i[0].value, month: i[1].value, rate: i[2].value, mill: i[3].value, gst: i[4].checked, note: i[5].value }; });
          try { const r = await (await postJSON("/api/yarn-data/prices", { scope: siteOf() ? "site" : "mills", site: siteOf(), rows })).json(); toast(`${r.added} prices added`); ctx.reload(); }
          catch (e) { err(msg, e); }
        } }, "primary"))) : null;
    const open = form ? btn("+ Add prices", { "aria-expanded": "false", onclick: e => { form.hidden = !form.hidden; e.currentTarget.setAttribute("aria-expanded", String(!form.hidden)); } }) : null;
    const list = (d, title) => d.rows.length ? dataGrid({ columns: ["Yarn", "Month", "Rs/kg", d.scope === "site" ? "Site" : "Mill", "GST", "Note", "Entered", "Number"],
      rows: d.rows.map(r => [r.yarn_key, ml(r.month), r.rate, d.scope === "site" ? r.site : r.mill, r.gst ? "with GST" : "", r.note + (r.via !== "typed" ? ` (${r.via})` : ""), `${day(r.entered_at)} ${r.entered_by}`, r.id]) },
      { id: d.scope === "site" ? "forecast-site-prices" : "forecast-mill-prices", label: title, unit: ["price", "prices"], export: exp(title), hide: [7], filter: d.rows.length > 12, onRow: can("do:edit_rates") ? async r => { if (!(await confirmBox("Remove this price?", `Remove ${r[0]}, ${r[1]}, Rs ${r[2]}? It is kept, marked removed, and the forecast is worked out again.`, "Remove", { danger: true }))) return; try { await postJSON("/api/yarn-data/prices/remove", { id: r[7] }); toast("Removed"); ctx.reload(); } catch (e) { toast(e.message, false); } } : null })
      : h("p", { class: "empty" }, "None yet.");
    // Price sites' data (check round 36): with Our mills' prices, the prices of a price site, typed or brought in
    fill(body, h("div", { class: "card-head" }, h("h2", {}, "Our mills' prices"), open), form, list(mill, "Our mills' prices"),
      h("div", { class: "ib-sites" }, h("h3", {}, "Price sites' data"), list(site, "Price sites' data")));
  }

  // ------------------------------------------------------------------ Web sites (stage 4): the table, + Add a web address, Waiting for your OK
  async function sites(body, ctx) {
    const d = await getJSON("/api/yarn-web/sites");
    const admin = !!d.can_edit;
    const msg = h("div", { "aria-live": "polite" });
    const sw = s => h("wa-switch", { class: "ib-switch", "data-site": s.id, checked: s.on || null, disabled: !admin || null, onchange: async e => {
      const box = e.currentTarget;
      try { await postJSON("/api/yarn-web/sites/switch", { id: s.id, on: box.checked }); toast(`${s.name}: ${box.checked ? "on" : "off"}`); }
      catch (err) { box.checked = !box.checked; fill(msg, h("div", { class: "notice err", role: "alert" }, err.message)); }
    } }, h("span", { class: "visually-hidden" }, s.name + " on"));
    const del = RP.kit.mayDeleteForever() && d.sites.some(s => !s.reader);
    const short = u => String(u || "").replace(/^https?:\/\//, "").replace(/\/$/, "");
    const rows = d.sites.map(s => h("tr", { "data-site": s.id },
      h("td", { "data-label": "Site" }, h("b", {}, s.name), s.why_off ? infoBtn([s.why_off], "Why " + s.name + " is off") : null),
      h("td", { "data-label": "Web address" }, s.url ? h("a", { href: s.url, target: "_blank", rel: "noopener", class: "ib-url", title: s.url }, short(s.url)) : "—"),
      h("td", { "data-label": "Gives", class: "ib-gives" }, h("span", { class: "ib-cut", title: s.gives || "" }, s.gives || "—")),
      h("td", { "data-label": "How often", class: "nw" }, s.reader ? s.how_often : h("span", { class: "ib-tobuild" }, s.how_often)),
      // a last reading that failed says so in a few words, the whole error on hover (18 Dec 2026: the WPI's certificate)
      h("td", { "data-label": "Last read", class: "nw" }, s.last_read ? when(s.last_read) : "—",
        s.last_status ? h("span", { class: "ib-failed", title: s.last_error || s.last_status }, " · " + s.last_status) : null),
      h("td", { "data-label": "Prices", class: "n" }, fmt(s.prices || 0, 0)),
      h("td", { "data-label": "On", class: "ib-on" }, sw(s)),
      // an admin's Delete forever (GP, 15-16 Dec 2026): an address a person added, one click; never a built-in reader
      del ? h("td", { class: "ib-acts" }, s.reader ? null : h("button", { type: "button", class: "btn danger del-forever", "data-del": "yarn_site", onclick: async () => {
        try { await RP.kit.deleteForever("yarn_site", [s.id]); ctx.reload(); } catch (e) { toast(e.message, false); } } }, "Delete forever")) : null));
    const form = admin ? (() => {
      const f = (id, label, attrs) => h("label", { class: "ib-f" }, h("span", { class: "ib-lbl" }, label), h("input", Object.assign({ id, type: "text", class: "ib-sel" }, attrs)));
      const box = h("div", { class: "ib-addsite", hidden: true },
        f("ws-name", "Site", { placeholder: "Name" }), f("ws-url", "Web address", { placeholder: "https://…" }), f("ws-gives", "Gives", { placeholder: "e.g. cotton yarn 20s-40s" }),
        h("div", { class: "ib-tacts" }, h("button", { type: "button", class: "btn fill", "data-act": "add-site", onclick: async () => {
          try {
            await postJSON("/api/yarn-web/sites", { name: box.querySelector("#ws-name").value, url: box.querySelector("#ws-url").value, gives: box.querySelector("#ws-gives").value });
            toast("Web address added: its reader is to be built"); ctx.reload();
          } catch (e) { fill(msg, h("div", { class: "notice err", role: "alert" }, e.message)); }
        } }, "Add")));
      const open = h("button", { type: "button", class: "ib-addlink", "aria-expanded": "false", onclick: e => { box.hidden = !box.hidden; e.currentTarget.setAttribute("aria-expanded", String(!box.hidden)); if (!box.hidden) box.querySelector("input").focus(); } }, "+ Add a web address");
      return [open, box];
    })() : null;
    const decide = (f, how) => async () => {
      try { const r = await (how === "keep" ? await postJSON("/api/yarn-web/keep", { fetch_id: f.fetch_id }) : await postJSON("/api/yarn-web/skip", { fetch_id: f.fetch_id })).json();
        toast(how === "keep" ? `${fmt(r.kept, 0)} figures kept` : "Skipped"); ctx.reload(); }
      catch (e) { toast(e.message, false); }
    };
    const waiting = d.waiting.length ? h("div", { class: "table-wrap ib-plain", tabindex: "0", role: "region", "aria-label": "Waiting for your OK" },
      h("table", { class: "ib-sitetable ib-waiting" }, h("thead", {}, h("tr", {}, ["Site", "Read on", "Figures", "Through", ""].map(c => h("th", { scope: "col", class: c === "Figures" ? "n" : null }, c)))),
        h("tbody", {}, d.waiting.map(f => h("tr", { "data-fetch": String(f.fetch_id) },
          h("td", { "data-label": "Site" }, f.site),
          h("td", { "data-label": "Read on", class: "nw" }, when(f.read_at)),
          h("td", { "data-label": "Figures", class: "n" }, `${fmt(f.points, 0)} (${fmt(f.counts.new || 0, 0)} new, ${fmt(f.counts.changed || 0, 0)} changed)`),
          h("td", { "data-label": "Through", class: "nw" }, ml(f.last)),
          h("td", { class: "ib-acts" }, admin ? [h("button", { type: "button", class: "btn line", "data-act": "keep", onclick: decide(f, "keep") }, "Keep"),
            h("button", { type: "button", class: "btn line", "data-act": "skip", onclick: decide(f, "skip") }, "Skip")] : null))))))
      : h("p", { class: "empty ib-none" }, "Nothing waiting.");
    fill(body, h("div", { class: "card ib-sitescard" },
      h("div", { class: "table-wrap ib-plain ib-wide", tabindex: "0", role: "region", "aria-label": "Web sites" },
        h("table", { class: "ib-sitetable" }, h("thead", {}, h("tr", {}, ["Site", "Web address", "Gives", "How often", "Last read", "Prices", "On", ...(del ? [""] : [])].map(c => h("th", { scope: "col", class: c === "Prices" ? "n" : null }, c)))),
          h("tbody", {}, rows))), form, msg),
      h("div", { class: "card ib-waitcard" }, h("div", { class: "card-head" }, h("h2", {}, "Waiting for your OK")), waiting));
  }

  window.RPYarnData = { sources, mills, sites };
})();
