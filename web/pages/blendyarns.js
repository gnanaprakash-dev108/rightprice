/* Market prices > Yarn prices (3 Dec 2026, blends.py, rules/blend_rates.py): the fibre and blended yarns a blend is costed on
   (polyester, viscose, linen, elastane, wool, PV, PC ...). Each without a price from a source is a placeholder, and every
   blend costed on it says "Tool unsure: rates not confirmed yet" (out of every firm total). A rates editor or an admin enters
   a price per row (with its source; a move to more than twice or under half the rate in use asks to confirm) or fills the
   template in Excel; every save is a new rate master version, the one before kept. The page's stamp keeps a change from
   overwriting a newer one. */
(function () {
  "use strict";
  const { h, fmt, day, getJSON, postJSON, toast, dataTable, pageHead, can } = RP.kit;

  RP.page("blendyarns", { title: "Blend yarns", section: "Prices", tab: false, parent: "rates" }, async (arg, ctx) => {
    let d;
    try { d = await getJSON("/api/blend-yarns"); }
    catch (e) { return [...pageHead("Blend yarns", "Yarn prices for blends and linen."), h("div", { class: "notice" }, e.message)]; }
    const edit = can("do:edit_rates");
    const send = async (body, confirmed) => {
      const r = await postJSON("/api/blend-yarns", Object.assign({}, body, { based_on: d.stamp, large_change_confirmed: !!confirmed }));
      const b = await r.json();
      if (r.status === 409 && /twice/.test(b.detail || "") && !confirmed) {
        if (await confirmBox("Save this large change?", b.detail.replace(" Nothing was saved.", "") + "\n\nSave it all the same?", "Save it")) return send(body, true);
        throw new Error("Not saved");
      }
      if (!r.ok) throw new Error(b.detail || r.statusText);
      return b;
    };
    const rateBox = y => {
      const inp = h("input", { type: "number", min: "0", step: "0.5", inputmode: "decimal", style: "width:90px", "aria-label": `New rate, Rs a kg, ${y.key}` });
      const src = h("input", { type: "text", style: "width:170px", placeholder: "Source (a quote, a price list)", "aria-label": `Source of the price, ${y.key}` });
      const go = h("button", { type: "button", class: "btn small", onclick: async () => {
        if (inp.value === "" || !src.value.trim()) { toast("Type the rate in Rs a kg and what it rests on (its source)", false); return; }
        try { await send({ key: y.key, rate: inp.value, source: src.value }); toast(`${y.key}: Rs ${fmt(+inp.value, 0)} a kg saved; every blend on it is costed again`); ctx.reload(); }
        catch (e) { toast(e.message, false); }
      } }, "Save");
      return h("span", { class: "nw" }, inp, " ", src, " ", go);
    };
    const heads = ["Yarn", "Family", "Count", "Ne", "Rs per kg in use", "Confirmed", ...(edit ? ["New rate and its source"] : []), "Date", "Basis"];
    const num = new Set([3, 4]);
    const table = h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Blend yarns of the yarn master" },
      h("table", { class: "blend-yarns" }, h("thead", {}, h("tr", {}, heads.map((t, i) => h("th", { class: num.has(i) ? "n" : null }, t)))),
        h("tbody", {}, d.yarns.map(y => h("tr", {}, [y.key, y.family, y.count, fmt(y.ne, 2), fmt(y.rate, 0), y.confirmed ? "Yes" : "No: not confirmed yet",
          ...(edit ? [rateBox(y)] : []), y.date ? day(y.date) : "", y.basis].map((v, i) => h("td", { class: num.has(i) ? "n" : null }, v)))))));
    const addNew = () => {
      const fam = h("select", { "aria-label": "Yarn family" }, d.families.map(f => h("option", { value: f }, f)));
      const cnt = h("input", { type: "text", placeholder: "40s, 2/40, 60 lea, 36 Nm, 75D", "aria-label": "Count" });
      const rate = h("input", { type: "number", min: "0", step: "0.5", inputmode: "decimal", "aria-label": "Rate, Rs a kg" });
      const src = h("input", { type: "text", placeholder: "Source", "aria-label": "Source of the price" });
      return h("form", { class: "card", onsubmit: async e => {
        e.preventDefault();
        try { await send({ family: fam.value, count: cnt.value, rate: rate.value, source: src.value }); toast(`${fam.value} ${cnt.value} added`); ctx.reload(); }
        catch (err) { toast(err.message, false); }
      } }, h("h3", {}, "Add a yarn the master has not got"),
        h("div", { class: "fields", style: "grid-template-columns:repeat(auto-fit,minmax(160px,1fr));align-items:end" },
          fam, cnt, rate, src, h("button", { class: "btn primary", type: "submit" }, "Add")));
    };
    const upload = () => {
      const input = h("input", { type: "file", accept: ".xlsx", "aria-label": "The blend yarn prices template, filled in" });
      const msg = h("div", { "aria-live": "polite" });
      const post = async confirmed => {
        const fd = new FormData(); fd.append("file", input.files[0]);
        const r = await fetch("/api/blend-yarns/upload" + (confirmed ? "?large_change_confirmed=true" : ""), { method: "POST", body: fd }), b = await r.json();
        if (!r.ok) throw new Error(b.detail || r.statusText);
        return b;
      };
      return h("form", { class: "card", onsubmit: async e => {
        e.preventDefault();
        if (!input.files.length) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, "Choose the filled template first.")); return; }
        try {
          // a large move not confirmed saves nothing (the server holds every row back), so the confirmed upload saves them all at once
          let b = await post(false);
          const large = b.refused.filter(x => x.large);
          if (large.length && await confirmBox("Take these large changes?", `${large.length} ${large.length === 1 ? "row moves its rate" : "rows move their rates"} to more than twice, or under half, the rate in use:\n` + large.map(x => `row ${x.row}: ${x.why}`).join("\n") + "\n\nTake them all the same?", "Take them")) {
            b = await post(true);
          } else if (large.length) {
            msg.replaceChildren(h("div", { class: "notice warn" }, h("b", {}, "Nothing saved. "), `Confirm the large changes, or correct those rows and bring the file in again. Not taken: ` + b.refused.map(x => `row ${x.row}: ${x.why}`).join("; ")));
            return;
          }
          toast(`${b.taken} ${b.taken === 1 ? "price" : "prices"} saved` + (b.refused.length ? `; ${b.refused.length} rows not taken (listed)` : ""));
          msg.replaceChildren(b.refused.length ? h("div", { class: "notice warn" }, h("b", {}, "Not taken: "), b.refused.map(x => `row ${x.row}: ${x.why}`).join("; ")) : "");
          if (!b.refused.length) ctx.reload();
        } catch (err) { msg.replaceChildren(h("div", { class: "notice err", role: "alert" }, err.message)); }
      } }, h("h3", {}, "Fill the template in Excel and bring it back"),
        h("p", { class: "sub" }, "The template lists every blend yarn with its rate in use. Fill the new rate (Rs a kg, without GST), the date it is for and its source; add rows for yarns the master has not got (family and count). Each row is checked; the others are listed by row number. A template downloaded before the blend yarns last changed is refused: download a fresh one."),
        h("div", { class: "fields", style: "grid-template-columns:repeat(auto-fit,minmax(200px,1fr));align-items:end" },
          h("a", { class: "btn line", href: "/api/blend-yarns/template", download: "" }, "Download the template (Excel)"), input, h("button", { class: "btn primary", type: "submit" }, "Bring in the prices")), msg);
    };
    return [...pageHead("Blend yarns", `${d.confirmed} of ${d.yarns.length} blend yarns have a confirmed price.`, d.rule),
      h("div", { class: d.placeholders ? "notice warn" : "notice info" }, d.note),
      h("div", { class: "card" }, h("div", { class: "card-head" }, h("h2", {}, "Fibre and blended yarns"), h("span", { class: "sub" }, `a fibre yarn within ${fmt(d.tolerance * 100, 0)}% of a count prices it as it is`)), table),
      edit ? upload() : h("p", { class: "sub" }, "A rates editor or an admin enters the prices."),
      edit ? addNew() : null,
      h("details", { class: "card" }, h("summary", {}, "The prices asked for"),
        dataTable({ columns: ["Yarn family", "Counts"], rows: d.asked.map(a => [a.family, a.counts]) }, { label: "Blend yarn prices asked for" })),
      d.entries.length ? h("details", { class: "card" }, h("summary", {}, `Every change (${d.entries.length}), newest first`),
        dataTable({ columns: ["On", "By", "How", "File", "Taken", "Not taken"],
          rows: d.entries.map(x => [day(x.at), x.by, x.how, x.file, x.taken.map(t => `${t.key} Rs ${fmt(t.new, 0)}`).join("; "), x.refused.map(t => `row ${t.row}: ${t.why}`).join("; ")]) },
          { label: "Every blend yarn price change" })) : null];
  });
})();
