/* Market prices > Yarn prices > Bring in prices: yarn prices from a file, a web page or a price service. Every route ends in a table a
   person reviews; only then is anything added to the market reference. The yarn master is never changed here.
   IA v3 part D4 (picture 02): three cards, Upload a file · From a web page · From a price service (do:edit_rates); below
   them Data sources and Our mills' prices with Price sites' data, moved from Yarn forecast (web/pages/intake-yarn-data.js),
   for a role with page:forecast (part D8: such a role without do:edit_rates sees those two only). #intake/sources and
   #intake/mills (#forecast/sources and /mills open them) bring that card into view.
   Stage 4 (GP, 17 Dec 2026, "Market prices like a trading app"): Yarn prices' chips above (In-house · From the web · Suggestions
   · Yarn forecast · Bring in prices), then three sub-tabs: Upload (#intake: the yarn prices file into a target, Standard or a
   mill's sheet, by month (do:edit_rates); below it the file and web page ways and Our mills' prices, as before) · Web sites
   (#intake/web and #intake/sources: intake-yarn-data.js's table of sites with their switches, + Add a web address, Waiting for
   your OK; the forecast's every data source folded under it) · API (Coming soon, said only when clicked). */
(function () {
  "use strict";
  const { $, h, fill, api, postJSON, toast, dataTable, can } = RP.kit;

  RP.page("intake", { title: "Bring in prices", section: "Prices", v3: true }, async (arg, ctx) => {
    const { wv, btn, pick } = RP_FC;          // Web Awesome's controls (web/pages/forecast-shared.js, the new look of 13 Dec 2026; read here: it loads after this file)
    const ways = can("do:edit_rates"), forecastOk = can("page:forecast") && !!window.RPYarnData;
    const work = h("div", { "aria-live": "polite" });
    const fail = e => work.replaceChildren(h("div", { class: "notice err", role: "alert" }, e.message));
    const busy = () => work.replaceChildren(h("p", { class: "empty" }, "Reading..."));
    const COLS = ["Date", "Yarn", "Count", "Low Rs/kg", "High Rs/kg", "Source"];
    const review = (data) => {            // every source ends here: rows a person checks before they are added
      const body = h("tbody");
      // the review is a sheet: its boxes stay plain inputs (dec11 C11), the buttons under it Web Awesome's
      const addRow = r => { const tr = h("tr", {}, COLS.map((c, i) => h("td", { "data-label": c }, h("input", { class: "cell" + (i === 3 || i === 4 ? " n" : ""), type: i === 3 || i === 4 ? "number" : "text", step: "any", value: r ? (r[i] ?? "") : (i === 0 ? (data.date_read ? data.date_found || "" : RP.kit.todayIso()) : ""), "aria-label": c }))), h("td", {}, h("button", { class: "icon-btn sm", type: "button", "aria-label": "Remove this row", onclick: () => tr.remove() }, "×"))); body.append(tr); return tr; };
      data.rows.forEach(addRow);
      const msg = h("div");
      work.replaceChildren(h("div", { class: "card" }, h("div", { class: "card-head" }, h("h2", {}, "Review before adding")),
        data.note ? h("div", { class: "notice info", style: "margin:0 0 14px" }, data.note) : null,
        h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Rows to review" }, h("table", { class: "edit" }, h("thead", {}, h("tr", {}, COLS.map(c => h("th", { scope: "col" }, c)), h("th", {}))), body)), msg,
        h("div", { class: "row-actions" },
          btn("Add to market reference", { onclick: async () => {
            const rows = [...body.rows].map(tr => [...tr.querySelectorAll("input")].map(i => i.value.trim() === "" ? null : i.value.trim()));
            try { const r = await (await postJSON("/api/intake/add", { rows, source: data.source })).json(); RP.state.dash = null; toast(`${r.added} rows added to the market reference`); location.hash = "#yarn"; }
            catch (e) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, e.message)); }
          } }, "primary"),
          window.RPDated ? btn("Add as dated yarn rates…", { onclick: () => {          // stage 5: the same rows as dated yarn rates
            const rows = [...body.rows].map(tr => [...tr.querySelectorAll("input")].map(i => i.value.trim() === "" ? null : i.value.trim()));
            const box = h("div"); msg.replaceChildren(box); RPDated.fromIntake(rows, data.source, box, data);      // with what the server read of the document's date
          } }) : null,
          window.RPYarn && RP.kit.can("page:forecast") ? btn("Add as a price site's data…", { onclick: () => {          // stage 6: the same rows as a price site's data
            const rows = [...body.rows].map(tr => [...tr.querySelectorAll("input")].map(i => i.value.trim() === "" ? null : i.value.trim()));
            const box = h("div"); msg.replaceChildren(box); RPYarn.siteFromIntake(rows, data.source, box);
          } }) : null,
          btn("Add a row", { onclick: () => addRow(null).querySelector("input").focus() }),
          btn("Discard", { onclick: () => work.replaceChildren() }))));
    };
    const mapper = (data) => {            // a table was read: say which column is which
      const names = Object.keys(data.sheets);
      const pickSheet = pick({ id: "map-sheet", label: "Sheet or table" }, names.map(n => [n, n]), names[0]);
      const preview = h("div"), picks = h("div", { class: "fields", style: "grid-template-columns:repeat(auto-fit,minmax(150px,1fr));margin-top:14px" });
      const sel = {};
      const draw = () => {
        const t = data.sheets[wv(pickSheet)] || data.sheets[names[0]];
        preview.replaceChildren(dataTable(t, { label: "First rows of the file" }));
        picks.replaceChildren(...[["count", "Count column"], ["low", "Rate (or low) column"], ["high", "High rate column"], ["yarn", "Yarn description column"], ["date", "Date column"]].map(([k, label]) => {
          sel[k] = pick({ id: "map-" + k, label, placeholder: k === "count" || k === "low" ? "Choose..." : "None", "with-clear": true }, t.columns.map(c => [String(c), String(c)]));
          return h("div", { class: "field" }, h("label", { for: "map-" + k }, label), sel[k]);
        }));
      };
      pickSheet.addEventListener("change", draw); draw();
      const msg = h("div");
      work.replaceChildren(h("div", { class: "card" }, h("div", { class: "card-head" }, h("h2", {}, "Which column is which?"), names.length > 1 ? h("div", { class: "field", style: "min-width:220px" }, h("label", { for: "map-sheet" }, "Sheet or table"), pickSheet) : null),
        preview, picks, msg,
        h("div", { class: "row-actions" }, btn("Send to review", { onclick: async () => {
          try { const r = await (await postJSON("/api/intake/map", { token: data.token, sheet: wv(pickSheet), count: wv(sel.count), low: wv(sel.low), high: wv(sel.high), yarn: wv(sel.yarn), date: wv(sel.date) })).json(); review(Object.assign(r, { source: data.source })); }
          catch (e) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, e.message)); }
        } }, "primary"))));
    };
    const got = d => d.kind === "tables" ? mapper(d) : review(d);
    const file = h("input", { type: "file", id: "in-file", accept: ".xlsx,.xls,.csv,.pdf,.png,.jpg,.jpeg,.webp" });
    file.addEventListener("change", async () => { if (!file.files[0]) return; const fd = new FormData(); fd.append("file", file.files[0]); busy(); try { got(await (await api("/api/intake/file", { method: "POST", body: fd })).json()); } catch (e) { fail(e); } });
    const inp = (id, label, attrs) => h("div", { class: "field" }, h("label", { for: id }, label), h("wa-input", Object.assign({ id, type: "text", label }, attrs)));
    const send = (path, body) => async e => { e.preventDefault(); busy(); try { got(await (await postJSON(path, body())).json()); } catch (err) { fail(err); } };
    // a card's fields open under its button (picture 02: each card a title, one line and its button)
    const more = (label, fields) => {
      const box = h("div", { class: "ib-more", hidden: true }, fields);
      return [btn(label, { "aria-expanded": "false", onclick: e => { box.hidden = !box.hidden; e.currentTarget.setAttribute("aria-expanded", String(!box.hidden)); if (!box.hidden) { const f = box.querySelector("wa-input"); if (f) f.focus(); } } }), box];
    };
    const icon = d => h("span", { class: "ib-icon", html: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>` });
    const cards = ways ? h("div", { class: "ib-ways ib-ways2" },
      h("div", { class: "card ib-way", "data-way": "file" }, h("h3", {}, icon('<path d="M7 18a4.5 4.5 0 0 1-.5-9A6 6 0 0 1 18 9.5a4 4 0 0 1-.5 8.5"/><path d="M12 20v-9m0 0-3 3m3-3 3 3"/>'), "Upload a file"),
        h("p", { class: "sub" }, "Excel, CSV, PDF or a picture"), btn("Choose a file", { class: "ib-pick", onclick: () => file.click() }), file),
      h("form", { class: "card ib-way", "data-way": "page", onsubmit: send("/api/intake/link", () => ({ url: $("#in-url").value })) },
        h("h3", {}, icon('<path d="M14 4h6v6M20 4l-9 9M18 14v6H4V6h6"/>'), "From a web page"), h("p", { class: "sub" }, "Paste the page's address"),
        more("Read the page", [inp("in-url", "Page address", { placeholder: "https://...", required: true }), h("div", { class: "row-actions" }, btn("Read page", { type: "submit" }, "primary"))]))) : null;
    const want = String(arg || "").split("/")[0];
    const tab = want === "web" || want === "sources" ? "web" : "upload";
    // Data sources and Our mills' prices (page:forecast), each drawn into its own card; Web sites (stage 4) on its own tab
    const srcBox = h("div", { class: "ib-part yf-body", id: "ib-sources", "data-part": "sources" }, h("p", { class: "empty" }, "Loading…"));
    const millBox = h("div", { class: "card ib-part", id: "ib-mills", "data-part": "mills" }, h("p", { class: "empty" }, "Loading…"));
    const siteBox = h("div", { class: "ib-sitesbox", "data-part": "web" }, h("p", { class: "empty" }, "Loading…"));
    if (forecastOk) {
      const draw = async (box, f) => { try { await f(box, ctx); } catch (e) { fill(box, h("div", { class: "notice err", role: "alert" }, e.message)); } };
      await (tab === "web" ? Promise.all([draw(siteBox, RPYarnData.sites), draw(srcBox, RPYarnData.sources)]) : draw(millBox, RPYarnData.mills));
    }
    if (forecastOk && want === "mills") setTimeout(() => { if (millBox.isConnected) millBox.scrollIntoView({ block: "start" }); }, 0);
    // one line at most on the page; the rest behind the ⓘ beside the title (CLAUDE.md rule 5)
    ctx.info("Upload: the yarn prices file into Standard or a mill's sheet, or any price list for review. Web sites: read once a week when on; every reading waits for your OK. Web prices never go into a costing by themselves.",
      "A scanned PDF or a picture cannot be read; it is kept as the source and you type its rates. Pages behind a login cannot be read.",
      forecastOk ? "Data sources: each source is read on the server into a review table; nothing is kept until you keep it. Keeping works the forecast out again. A source that is off is not read, and what is kept from it is left out of the forecast." : null,
      forecastOk ? "Our mills' prices and the price sites' data feed the forecast of the fibres whose scope is theirs, and today's should-cost of their yarns. A price site's PDF or Excel comes in through Upload a file above: review the rows, then \"Add as a price site's data\"." : null,
      // look v2 (10 Dec 2026): the review's and the Add prices form's notes, here instead of under them
      ways ? "Review before adding: each row needs a count and a rate. Nothing reaches the market reference until you press Add, and the yarn master is never changed from here." + (window.RPDated ? " Add as dated yarn rates keeps the rows instead as the rates of their month, for the purchase orders of that month (each row is given a yarn of the yarn master first)." : "") : null,
      forecastOk && ways ? "+ Add prices: a yarn of the yarn master, the month, rupees a kilo and the mill; the latest month's price becomes today's rate of its fibre's scope (the rate master is not changed)." : null);
    const body = tab === "web"
      ? (forecastOk ? [siteBox, h("details", { class: "ib-allsrc" }, h("summary", {}, "Every data source of the yarn forecast"), srcBox)] : h("p", { class: "empty" }, "Web sites need the Yarn forecast's permission."))
      : [ways ? await targetCard() : null, cards, ways ? h("div", { class: "ib-work" }, work) : null, forecastOk ? millBox : null];
    // Yarn prices' switch beside the tab row (the page has no table toolbar; GP, 17 Dec 2026, "Right cost is the model for space")
    ctx.headSwitch(chips());
    return [h("div", { class: "ib-page" }, subTabs(tab), body)];
  });

  // ------------------------------------------------------------------ stage 4: the chips, the sub-tabs, Upload's target
  const CHIPS = [["inhouse", "In-house", "#yarn"], ["web", "From the web", "#yarn/web"], ["sug", "Suggestions", "#yarn/suggestions"],
    ["forecast", "Yarn forecast", "#forecast"], ["intake", "Bring in prices", "#intake"]];
  const chips = () => RP.kit.subSwitch("Yarn prices", CHIPS.map(([id, label, to]) => [to, label, id === "intake", { "data-chip": id }]), "ib-chips noprint");
  // Upload · Web sites · API: API is not built (Coming soon, said only when clicked; never a badge)
  // one small switch, as every sub-tab (GP, 17 Dec 2026), at the page's start
  const subTabs = on => h("nav", { class: "subseg ib-tabs", "aria-label": "Bring in prices" },
    [["upload", "Upload", "#intake"], ["web", "Web sites", "#intake/web"]].map(([id, label, to]) =>
      h("a", { class: "subseg-b ib-tab" + (on === id ? " on" : ""), "aria-current": on === id ? "page" : null, href: to, "data-tab": id }, label)),
    h("button", { type: "button", class: "subseg-b ib-tab", "data-tab": "api", onclick: () => RP.kit.toast("Coming soon: prices from a price service's API.") }, "API"));
  // the yarn prices file into Standard or a mill's sheet, for a month (the template is the table's columns)
  async function targetCard() {
    const { h, fill, fmt } = RP.kit;
    let t;
    try { t = await RP.kit.getJSON("/api/yarn-upload-targets"); } catch (e) { return h("div", { class: "notice err", role: "alert" }, e.message); }
    const target = h("select", { class: "ib-sel", "aria-label": "Into" }, h("option", { value: "" }, "Standard"), t.sheets.map(m => h("option", { value: String(m.id) }, m.name + "'s sheet")));
    const month = h("input", { type: "month", class: "ib-sel", "aria-label": "Month", value: t.this_month, max: t.this_month, min: t.first_month });
    const tpl = h("a", { class: "btn line ib-tpl", download: "" }, "Template");
    // Standard's template, or the chosen mill's own (its prices of the month, blank where none)
    const setTpl = () => { const m = month.value || t.this_month;
      tpl.href = target.value ? t.sheet_template.replace("{sheet}", target.value).replace("{month}", m) : t.template.replace("{month}", m); };
    month.addEventListener("change", setTpl); target.addEventListener("change", setTpl); setTpl();
    const input = h("input", { type: "file", accept: ".xlsx", class: "ib-file", "aria-label": "The filled yarn price file (Excel)" });
    const msg = h("div", { "aria-live": "polite" });
    const go = h("button", { type: "button", class: "btn fill ib-up", onclick: async () => {
      if (!input.files.length) { fill(msg, h("div", { class: "notice err", role: "alert" }, "Choose the filled file first.")); return; }
      const m = month.value || t.this_month, sid = target.value;
      go.disabled = true;
      try {
        const fd = new FormData(); fd.append("file", input.files[0]);
        const r = await fetch(sid ? `/api/yarn-sheets/${sid}/${m}/upload` : `/api/yarn-prices/${m}/upload`, { method: "POST", body: fd }), b = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(b.detail || r.statusText);
        const said = `${fmt(b.taken, 0)} ${b.taken === 1 ? "row" : "rows"} taken into ${sid ? target.selectedOptions[0].textContent : "Standard"}` + (b.added ? `, ${fmt(b.added, 0)} new ${b.added === 1 ? "yarn" : "yarns"} added` : "")
          + (b.skipped ? `, ${fmt(b.skipped, 0)} blank left as ${b.skipped === 1 ? "it was" : "they were"}` : "");
        RP.kit.toast(said);
        fill(msg, b.rejected.length ? h("div", { class: "notice warn", role: "status" }, h("b", {}, said + ". Not taken:"), h("ul", {}, b.rejected.map(x => h("li", {}, x.text || `Row ${x.row}: ${x.why}`)))) : null);
        input.value = "";
      } catch (e) { fill(msg, h("div", { class: "notice err", role: "alert" }, e.message)); }
      finally { go.disabled = false; }
    } }, "Upload");
    return h("div", { class: "card ib-target", "data-part": "target" }, h("div", { class: "card-head" }, h("h2", {}, "Yarn prices file")),
      h("div", { class: "ib-trow" },
        h("label", { class: "ib-f" }, h("span", { class: "ib-lbl" }, "Into"), target),
        h("label", { class: "ib-f" }, h("span", { class: "ib-lbl" }, "Month"), month),
        h("label", { class: "ib-f ib-ffile" }, h("span", { class: "ib-lbl" }, "File"), input),
        h("div", { class: "ib-tacts" }, tpl, go)), msg);
  }
})();
