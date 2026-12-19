/* Market prices > Cotton prices > Bring in prices (FE-Market-CottonIn; IA v3 part D5). GP, 17 Dec 2026 ("Market prices like a
   trading app", stage 3): "Sites read every day": CAI's upcountry spot rates, CCI's daily sale prices, MCX cotton candy, ICE cotton
   No. 2 and the Cotlook A Index, each with its link, how often, when it was last read and an on/off switch (an Admin's,
   do:edit_rates; stored on the server, rules/cotton_sites.py). CAI, CCI and Cotlook are read for real (18 Dec 2026); MCX
   and ICE have no free page a program may read: Read now on them says Coming soon (only when clicked). A site's readings wait
   for a person's OK, every time (Keep / Discard); kept, they join the cotton prices. Under it, folded under "Add a price",
   the form to add a Shankar-6 price by hand (POST /api/cotton, the rate master's cotton prices, as before). */
(function () {
  "use strict";
  const { $, h, fmt, day, when, getJSON, postJSON, toast, can } = RP.kit;

  RP.page("cotton-in", { title: "Bring in prices", section: "Prices", v3: true }, async (arg, ctx) => {
    ctx.info("Each site switched on is read once a day from 4 PM India time, Monday to Saturday (tried again until 8 PM while nothing new has come). Gujcot: Shankar-6, 29 mm, ex-gin, the average of the day's range, rupees a candy; Shankar-6 follows Gujcot, and CAI's price is used only for a day Gujcot has none. CAI: Shankar-6, Gujarat ICS-105, 29 mm, rupees a candy. CCI: its floor price for e-auction, a price per branch and variety, rupees a candy. Cotlook: the A Index, world cotton in US cents a pound (published at 2:30 PM GMT, so the day before's is read), its own series. MCX and ICE have no free page a program may read. Gujcot's and CAI's Shankar-6 go into the cotton prices by themselves; every other reading waits for a person's OK (Keep). No yarn rate changes with a cotton price.");
    let d = null;
    try { d = await getJSON("/api/cotton-sites"); } catch (e) { d = null; }
    const admin = can("do:edit_rates");
    return [h("div", { class: "cotin-page" }, d ? h("div", { class: "cotin-cols" }, sitesCard(d, admin, ctx), readingsCard(d, admin, ctx)) : null, addForm())];
  });

  function sitesCard(d, admin, ctx) {
    const msg = h("div", { "aria-live": "polite" });
    const row = s => {
      const sw = h("wa-switch", { class: "cotin-switch", "data-site": s.id, checked: s.on || null, disabled: !admin || null,
        onchange: async e => {
          const box = e.currentTarget;
          try { await postJSON("/api/cotton-sites/switch", { site: s.id, on: box.checked }); toast(`${s.name}: ${box.checked ? "on" : "off"}`); }
          catch (err) { box.checked = !box.checked; msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, err.message)); }
        } }, h("span", { class: "visually-hidden" }, s.name));
      const read = admin ? h("button", { type: "button", class: "linkish cotin-read", "data-read": s.id, onclick: async e => {
        if (!s.reader) return;
        const b = e.currentTarget; b.disabled = true; b.textContent = "Reading…";
        try { const r = await (await postJSON("/api/cotton-sites/read", { site: s.id })).json(); toast(r.ok ? `${s.name}: ${r.status}` : r.status, !!r.ok); ctx.reload(); }
        catch (err) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, err.message)); b.disabled = false; b.textContent = "Read now"; }
      } }, "Read now") : null;
      if (read && !s.reader && RP.shell && RP.shell.soon) RP.shell.soon(read);          // Coming soon, only when hovered or clicked
      const last = s.last_read ? `${when(s.last_read)}${s.last_status ? " · " + s.last_status : ""}` : "Not read yet";
      return h("tr", { "data-site": s.id },
        h("td", {}, h("a", { href: s.url, target: "_blank", rel: "noopener noreferrer", class: "cotin-name" }, s.name)),
        h("td", { class: "sub" }, s.how),
        h("td", { class: "cotin-last" + (/^Failed/.test(s.last_status) ? " cotin-bad" : ""), title: last }, last),
        h("td", { class: "cotin-act" }, read),
        h("td", { class: "cotin-sw" }, sw));
    };
    return h("div", { class: "card cotin-sites" }, h("h2", {}, "Sites read every day"),
      h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Sites read every day" },
        h("table", { class: "cotin-table" }, h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Site"), h("th", { scope: "col" }, "How often"), h("th", { scope: "col" }, "Last read"),
          h("th", { scope: "col" }, h("span", { class: "visually-hidden" }, "Read now")), h("th", { scope: "col" }, "On"))), h("tbody", {}, d.sites.map(row)))), msg);
  }

  // a reading's figure: rupees a candy, or a world index in its own unit (Cotlook's A Index, US cents a pound)
  const money = r => /candy/i.test(r.unit || "") || /^Rs/.test(r.unit || "") ? `Rs ${fmt(r.price, 0)}` : `${fmt(r.price, 2)} ${r.unit}`;

  function readingsCard(d, admin, ctx) {
    const msg = h("div", { "aria-live": "polite" });
    const decide = async (id, keep) => {
      try { await postJSON("/api/cotton-sites/decide", { id, keep }); toast(keep ? "Kept: added to the cotton prices" : "Discarded"); ctx.reload(); }
      catch (err) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, err.message)); }
    };
    const waiting = d.waiting || [], recent = (d.recent || []).filter(r => r.status !== "waiting");
    return h("div", { class: "card cotin-readings" }, h("h2", {}, waiting.length ? `Waiting for your OK (${waiting.length})` : "Readings"),
      waiting.length ? h("ul", { class: "cotin-wait" }, waiting.map(r => h("li", { "data-reading": r.id },
        h("span", {}, h("b", {}, `${r.variety} ${money(r)}`), h("span", { class: "sub" }, ` ${day(r.day)} · ${r.site.toUpperCase()}`)),
        admin ? h("span", { class: "cotin-btns" }, h("wa-button", { size: "small", variant: "brand", onclick: () => decide(r.id, true) }, "Keep"),
          h("wa-button", { size: "small", variant: "neutral", appearance: "outlined", onclick: () => decide(r.id, false) }, "Discard")) : null)))
        : h("p", { class: "empty" }, "Nothing waiting."),
      recent.length ? h("ul", { class: "cotin-recent" }, recent.slice(0, 5).map(r => h("li", {}, `${day(r.day)} · ${r.variety} ${money(r)}`, h("span", { class: "sub" }, ` ${r.status === "kept" ? "Kept" : r.status === "discarded" ? "Discarded" : r.status}`)))) : null, msg);
  }

  // the form to add a price by hand, folded (GP, 17 Dec 2026); Enter in a box adds the price, as before
  function addForm() {
    const f = (id, label, attrs) => h("div", { class: "field" }, h("label", { for: id }, label), h("wa-input", Object.assign({ id, label }, attrs)));
    const msg = h("div", { "aria-live": "polite" });
    return h("details", { class: "card cotin-add" }, h("summary", {}, "Add a price"),
      h("form", { class: "cotin-form", onsubmit: async e => {
        e.preventDefault();
        if (!$("#cot-date").value) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, "Type the date as dd/mm/yyyy (23/11/2026), or choose it on the calendar.")); return; }
        try { await postJSON("/api/cotton", { date: $("#cot-date").value, price: $("#cot-price").value, source: $("#cot-source").value }); toast("Cotton price added"); location.hash = "#cotton"; }
        catch (err) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, err.message)); }
      } },
      h("div", { class: "fields cot-in-fields" },
        h("div", { class: "field" }, h("label", {}, "Date"), RP.kit.dateBox({ id: "cot-date", label: "Date (dd/mm/yyyy)", value: RP.kit.todayIso() })), f("cot-price", "Shankar-6, Rs per candy", { type: "number", min: "1", step: "any", required: true }), f("cot-source", "Source", { type: "text", placeholder: "Where the price is from" }),
        h("wa-button", { variant: "brand", type: "submit" }, "Add price")), msg));
  }
})();
