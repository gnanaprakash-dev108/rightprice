/* Market prices > Yarn prices > Bring in prices: yarn prices from a file, a web page or a price service. Every route ends in a table a
   person reviews; only then is anything added to the market reference. The yarn master is never changed here.
   IA v3 part D4 (picture 02): three cards, Upload a file · From a web page · From a price service (do:edit_rates); below
   them Data sources and Our mills' prices with Price sites' data, moved from Yarn forecast (web/pages/intake-yarn-data.js),
   for a role with page:forecast (part D8: such a role without do:edit_rates sees those two only). #intake/sources and
   #intake/mills (#forecast/sources and /mills open them) bring that card into view. */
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
    const cards = ways ? h("div", { class: "ib-ways" },
      h("div", { class: "card ib-way", "data-way": "file" }, h("h3", {}, icon('<path d="M7 18a4.5 4.5 0 0 1-.5-9A6 6 0 0 1 18 9.5a4 4 0 0 1-.5 8.5"/><path d="M12 20v-9m0 0-3 3m3-3 3 3"/>'), "Upload a file"),
        h("p", { class: "sub" }, "Excel, CSV, PDF or a picture"), btn("Choose a file", { class: "ib-pick", onclick: () => file.click() }), file),
      h("form", { class: "card ib-way", "data-way": "page", onsubmit: send("/api/intake/link", () => ({ url: $("#in-url").value })) },
        h("h3", {}, icon('<path d="M14 4h6v6M20 4l-9 9M18 14v6H4V6h6"/>'), "From a web page"), h("p", { class: "sub" }, "Paste the page's address"),
        more("Read the page", [inp("in-url", "Page address", { placeholder: "https://...", required: true }), h("div", { class: "row-actions" }, btn("Read page", { type: "submit" }, "primary"))])),
      h("form", { class: "card ib-way", "data-way": "api", onsubmit: send("/api/intake/api", () => ({ url: $("#in-api").value, header_name: $("#in-hn").value, header_value: $("#in-hv").value })) },
        h("h3", {}, icon('<circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="18" cy="18" r="2.5"/><path d="m8.2 11 7.6-4M8.2 13l7.6 4"/>'), "From a price service (API)"),
        h("p", { class: "sub" }, "A connected service, its key typed here"),
        more("Connect", [inp("in-api", "Web address of the price service", { required: true }), h("div", { class: "fields", style: "margin-top:10px" }, inp("in-hn", "Header name", { placeholder: "x-api-key" }), inp("in-hv", "Header value", { type: "password", autocomplete: "off" })),
          h("div", { class: "row-actions" }, btn("Call", { type: "submit" }, "primary"))]))) : null;
    // Data sources and Our mills' prices (page:forecast), each drawn into its own card
    const srcBox = h("div", { class: "card ib-part yf-body", id: "ib-sources", "data-part": "sources" }, h("p", { class: "empty" }, "Loading…"));
    const millBox = h("div", { class: "card ib-part", id: "ib-mills", "data-part": "mills" }, h("p", { class: "empty" }, "Loading…"));
    if (forecastOk) {
      const draw = async (box, f, head) => { try { await f(box, ctx); if (head) box.prepend(head); } catch (e) { fill(box, h("div", { class: "notice err", role: "alert" }, e.message)); } };
      await Promise.all([draw(srcBox, RPYarnData.sources, h("div", { class: "card-head" }, h("h2", {}, "Data sources"))), draw(millBox, RPYarnData.mills)]);
    }
    const want = String(arg || "").split("/")[0];
    if (forecastOk && (want === "sources" || want === "mills")) setTimeout(() => { const el = want === "sources" ? srcBox : millBox; if (el.isConnected) el.scrollIntoView({ block: "start" }); }, 0);
    // one line at most on the page; the rest behind the ⓘ beside the title (CLAUDE.md rule 5)
    ctx.info("From a price list, a circular, a web page or a price service. Every route ends in a table you review; only then is anything added to the market reference. The yarn master is never changed here.",
      "A scanned PDF or a picture cannot be read; it is kept as the source and you type its rates. Pages behind a login cannot be read. A price service's key is used for that one call and is not saved.",
      forecastOk ? "Data sources: each source is read on the server into a review table; nothing is kept until you keep it. Keeping works the forecast out again. A source that is off is not read, and what is kept from it is left out of the forecast." : null,
      forecastOk ? "Our mills' prices and the price sites' data feed the forecast of the fibres whose scope is theirs, and today's should-cost of their yarns. A price site's PDF or Excel comes in through Upload a file above: review the rows, then \"Add as a price site's data\"." : null,
      // look v2 (10 Dec 2026): the review's and the Add prices form's notes, here instead of under them
      ways ? "Review before adding: each row needs a count and a rate. Nothing reaches the market reference until you press Add, and the yarn master is never changed from here." + (window.RPDated ? " Add as dated yarn rates keeps the rows instead as the rates of their month, for the purchase orders of that month (each row is given a yarn of the yarn master first)." : "") : null,
      forecastOk && ways ? "+ Add prices: a yarn of the yarn master, the month, rupees a kilo and the mill; the latest month's price becomes today's rate of its fibre's scope (the rate master is not changed)." : null);
    return [h("div", { class: "ib-page" }, cards, ways ? h("div", { class: "ib-work" }, work) : null, forecastOk ? [srcBox, millBox] : null)];
  });
})();
