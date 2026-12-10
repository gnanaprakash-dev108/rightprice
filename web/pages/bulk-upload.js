/* FE-BulkUpload (IA v3 part H, GP 9 Dec 2026; picture 06): New cost > Bulk upload, the New cost pop-up's second tab
   (pop-up page id "bulk", do:upload). Today's Upload quotes, now checked in the background:
   - drop the file (the RightPrice template or a mill's own price sheet), or click to choose; Download the template;
   - the ticks Freight included, GST included (its % box shows when ticked) and Priced a kilo, all unticked at first (H1, H2);
   - Mill and Plant show only when Freight included is ticked, or when the dropped file names no mill on its rows: the file is
     read when dropped (POST /api/uploads/quotes/read: its layout and lines, nothing costed or kept). A layout RightPrice does
     not know shows today's "which column is which" form (calcColumnsForm, FE-RightCost-Shared; GP's answer 42), and the
     check starts once the columns are chosen. Each row keeps its own Supplier (answer 49: the server's rule);
   - Check the file (POST /api/uploads/quotes) starts the batch and says "Each line is costed in the background: see
     Uploads." The pop-up may be closed; left open it shows the same count as the Uploads page and, when ready, Import N
     rows (POST /api/uploads/{batch}/import). Nothing is kept until Import.
   - only the rows that passed are imported (10 Dec 2026): "Import 3 rows" (the costed ones), none passed: "No row passed
     the check" and no Import. Under the result line, the rows that failed (line, fabric, why; the first 10, "and N more on
     Uploads") and "Download the failed rows" (GET /api/uploads/{batch}/failed-rows: the file's own layout with a Reason
     column, to fix and drop here again). */
(function () {
  "use strict";
  const { h, fill, fmt, getJSON, api, toast, can, download } = RP.kit;
  const n0 = v => fmt(v || 0, 0);
  const EVERY = 1500;
  const UP = '<svg viewBox="0 0 24 24" width="26" height="26" fill="currentColor" aria-hidden="true"><path d="M12 3 4.5 11.5H9V20h6v-8.5h4.5z"/></svg>';

  RP.page("bulk", { title: "Bulk upload", popup: true }, async (arg, ctx) => {
    if (!can("do:upload")) return [h("div", { class: "bulk" }, h("p", { class: "empty" }, "Your role may not upload quote files."))];
    const S = { file: null, read: null, reading: false, mapping: null, remap: false, batch: null, sending: false, t: null, seq: 0, readSeq: 0 };
    const alive = () => !!root.isConnected;

    // ---- the drop zone
    const input = h("input", { type: "file", accept: ".xlsx,.xls", class: "bulk-input", "aria-label": "The quote file (Excel)" });
    const zoneWords = h("span", { class: "bulk-zt" }, "Drop the quote file or click to choose");
    const zoneSub = h("span", { class: "bulk-zs" }, "Excel, one row per fabric");
    const zone = h("label", { class: "bulk-zone" }, input, h("span", { class: "bulk-up", html: UP }), zoneWords, zoneSub);
    zone.addEventListener("dragover", e => { e.preventDefault(); zone.classList.add("over"); });
    zone.addEventListener("dragleave", () => zone.classList.remove("over"));
    zone.addEventListener("drop", e => { e.preventDefault(); zone.classList.remove("over"); const f = e.dataTransfer && e.dataTransfer.files[0]; if (f) chosen(f); });
    input.addEventListener("change", () => { if (input.files[0]) chosen(input.files[0]); });
    const tpl = calcTemplateLink("⬇ Download the template", "bulk-tpl");          // FE-RightCost-Shared
    const readLine = h("p", { class: "bulk-read", "aria-live": "polite" });

    // ---- the ticks, Mill and Plant
    const freight = h("input", { type: "checkbox" }), gst = h("input", { type: "checkbox" }), perKg = h("input", { type: "checkbox" });
    const gstPct = h("input", { type: "number", min: "0", max: "28", step: "0.5", value: "5", inputmode: "decimal", class: "bulk-pct", "aria-label": "GST %" });
    const pctBox = h("span", { class: "bulk-pctbox", hidden: true }, gstPct, " %");
    const mill = h("input", { type: "text", maxlength: "120", "aria-label": "Mill", placeholder: "The mill's name" });
    const plant = h("input", { type: "text", maxlength: "60", "aria-label": "Plant", placeholder: "The receiving plant" });
    const millBox = h("div", { class: "bulk-mill", hidden: true },
      h("label", { class: "bulk-f" }, h("span", {}, "Mill"), mill), h("label", { class: "bulk-f" }, h("span", {}, "Plant"), plant));
    const tick = (box, label, extra) => h("label", { class: "bulk-tick" }, box, h("span", {}, label), extra || null);
    const tplName = h("input", { type: "text", maxlength: "80", placeholder: "Blank: the mill's name + layout", "aria-label": "Template name" });
    const cols = h("div", { class: "bulk-cols" });
    const out = h("div", { class: "bulk-out", "aria-live": "polite" });
    const check = h("button", { type: "button", class: "btn primary bulk-check", onclick: () => startCheck() }, "Check the file");
    const seeUploads = batch => h("a", { href: "#all-uploads" + (batch ? "/" + encodeURIComponent(batch) : ""), onclick: e => { e.preventDefault(); leave(batch); } }, "see Uploads");
    const note = h("p", { class: "bulk-note" }, "Each line is costed in the background: ", seeUploads(null), ".");

    const showMill = () => freight.checked || !!(S.read && S.read.show_mill);
    const paint = () => { millBox.hidden = !showMill(); pctBox.hidden = !gst.checked; };
    freight.addEventListener("change", paint); gst.addEventListener("change", paint);

    const root = h("div", { class: "bulk" }, h("div", { class: "bulk-card" },
      h("div", { class: "bulk-left" }, zone, readLine, tpl),
      h("div", { class: "bulk-right" }, h("p", { class: "bulk-head" }, "The prices on this file"),
        tick(freight, "Freight included"), millBox, tick(gst, "GST included", pctBox), tick(perKg, "Priced a kilo"),
        note, check)),
      cols, out);

    // the pop-up closed, or the file changed: the page's own wait stops (the batch goes on, on the server)
    function leave(batch) {
      const pop = root.closest(".scrim[data-popup]");
      if (pop && pop.close) pop.close();
      setTimeout(() => { location.hash = "#all-uploads" + (batch ? "/" + encodeURIComponent(batch) : ""); }, 0);
    }
    function form() {
      const f = new FormData();
      f.append("file", S.file);
      f.append("freight_included", freight.checked ? "true" : "false");
      f.append("gst_included", gst.checked ? "true" : "false");
      if (gst.checked) f.append("gst_pct", gstPct.value || "5");
      f.append("per_kg", perKg.checked ? "true" : "false");
      if (showMill()) { if (mill.value.trim()) f.append("mill", mill.value.trim()); if (plant.value.trim()) f.append("plant", plant.value.trim()); }
      if (tplName.value.trim()) f.append("template", tplName.value.trim());
      if (S.mapping) f.append("mapping", JSON.stringify(S.mapping));
      if (S.remap) f.append("remap", "true");
      return f;
    }

    // ---- the file dropped: read (its layout and lines, whether its rows name a mill), nothing costed or kept
    async function chosen(file) {
      clearTimeout(S.t); S.seq++;
      Object.assign(S, { file, read: null, mapping: null, remap: false, batch: null, sending: false });
      tplName.value = "";                         // a second file never inherits the first one's layout name
      fill(cols); fill(out);
      zoneWords.textContent = file.name; zoneSub.textContent = "Drop another file or click to change it";
      zone.classList.add("has");
      await readFile();
    }
    // read (again: "Change the columns" asks with remap, so a remembered layout is set aside and the column form shows)
    async function readFile() {
      const my = ++S.readSeq;
      S.reading = true; check.disabled = true; fill(readLine, h("span", { class: "bulk-quiet" }, "Reading the file…")); paint();
      try {
        const d = await (await api("/api/uploads/quotes/read", { method: "POST", body: form() })).json();
        if (my !== S.readSeq || !alive()) return;
        S.read = d;
        if (d.needs_columns) {
          fill(readLine, h("span", { class: "bulk-quiet" }, "Which column is which? Choose below, then check the file."));
          fill(cols, h("div", { class: "bulk-colcard" }, calcColumnsForm(d, tplName, mapping => { S.mapping = mapping; S.remap = false; startCheck(); })));
        } else {
          const kind = d.kind === "RightPrice template" ? "The RightPrice template" : "A mill's price sheet";
          fill(readLine, h("span", {}, `${kind} · ${n0(d.lines)} ${d.lines === 1 ? "line" : "lines"}`), d.show_mill ? h("span", { class: "bulk-quiet" }, " · its rows name no mill") : null,
            d.template_used ? h("span", { class: "bulk-quiet bulk-used" }, ` · Read with ${d.template_used.whose} ("${d.template_used.name}"). `,
              h("button", { type: "button", class: "btn small bulk-remap", onclick: () => { S.mapping = null; S.remap = true; readFile(); } }, "Change the columns")) : null);
        }
      } catch (e) {
        if (my !== S.readSeq || !alive()) return;
        fill(readLine, h("span", { class: "bulk-err", role: "alert" }, e.message || String(e)));
      } finally {
        if (my === S.readSeq) { S.reading = false; check.disabled = !!S.batch; paint(); }
      }
    }

    // ---- Check the file: the batch, costed in the background
    async function startCheck() {
      if (!S.file) { toast("Choose the quote file first", false); return; }
      if (S.reading || S.sending || S.batch) return;          // one batch a file: a double click never makes two
      if (S.read && S.read.needs_columns && !S.mapping) { const go = cols.querySelector(".calc-map ~ .btn"); if (go) go.click(); return; }
      const my = S.readSeq;
      S.sending = true; check.disabled = true;
      fill(out, h("p", { class: "bulk-quiet" }, "Sending the file…"));
      try {
        const r = await (await api("/api/uploads/quotes", { method: "POST", body: form() })).json();
        if (!alive() || my !== S.readSeq) return;          // another file dropped meanwhile: this answer is not for it
        S.batch = r.batch;
        fill(cols);
        if (window.RP_UPLOADS) RP_UPLOADS.ring();
        follow(r);
      } catch (e) {
        if (alive() && my === S.readSeq) { fill(out, h("p", { class: "bulk-err", role: "alert" }, e.message || String(e))); check.disabled = false; }
      } finally {
        if (my === S.readSeq) S.sending = false;
      }
    }
    // left open: the same count as the Uploads page, and Import N rows once ready
    async function follow(first) {
      const my = ++S.seq;
      let d = first;
      const draw = () => {
        const total = d.lines_total, done = d.lines_done || 0, pct = total ? Math.round(100 * done / total) : 0;
        const working = d.status === "queued" || d.status === "working";
        const open = (text, cls) => h("a", { class: cls, href: "#all-uploads/" + encodeURIComponent(d.batch), onclick: e => { e.preventDefault(); leave(d.batch); } }, text);
        // the rows that failed, under the result line: line (its place in the file, as on Uploads), fabric code, why; the rest on Uploads
        const bad = !working && (d.failed_lines || []).length ? h("div", { class: "bulk-failed" },
          h("table", { class: "bulk-ftable", "aria-label": "The rows that failed" },
            h("thead", {}, h("tr", {}, h("th", { class: "n" }, "Line"), h("th", {}, "Fabric"), h("th", {}, "Why"))),
            h("tbody", {}, d.failed_lines.map(x => h("tr", {}, h("td", { class: "n" }, String(x.n)),          // the line's place in the file, 1..N, as the Uploads panel numbers it
              h("td", {}, x.fabric || "(no code)"), h("td", { class: "bulk-fail" }, x.status_words))))),
          h("div", { class: "bulk-facts" },
            d.failed_more ? open(`and ${n0(d.failed_more)} more on Uploads`, "bulk-more") : null,
            d.failed_rows_url ? h("button", { type: "button", class: "btn line small bulk-fdl", onclick: e => saveFailed(e.currentTarget, d) }, "Download the failed rows") : null)) : null;
        fill(out, h("div", { class: "bulk-batch" },
          h("p", { class: "bulk-bline" }, h("b", {}, d.batch), ` · ${d.status_words} · `, h("span", { class: "bulk-rec" }, `${d.records_shown} lines`),
            d.summary_shown ? [" · ", h("span", { class: "bulk-fail" }, `${n0(d.failed)} failed`), " · ", h("span", { class: "bulk-pass" }, `${n0(d.passed)} passed`)] : null),
          working || d.status === "ready" ? h("div", { class: "bulk-bar", role: "progressbar", "aria-label": "Lines costed", "aria-valuemin": "0", "aria-valuemax": String(total || 0), "aria-valuenow": String(done) }, h("i", { style: `width:${pct}%` })) : null,
          d.status === "failed" ? h("p", { class: "bulk-err", role: "alert" }, "Validation Failed" + (d.error ? `: ${d.error}` : "")) : null,
          bad,
          working ? h("p", { class: "bulk-quiet" }, "Each line is costed in the background: ", seeUploads(d.batch), ". This window may be closed.") : null,
          d.imported_words ? h("p", { class: "bulk-pass" }, d.imported_words) : null,
          d.no_import_words ? h("p", { class: "bulk-none" }, d.no_import_words) : null,
          d.status === "ready" || working || d.can_import ? h("div", { class: "bulk-acts" },
            d.can_import ? h("button", { type: "button", class: "btn primary bulk-import", onclick: e => importIt(e.currentTarget, d.batch) }, d.import_words || `Import ${n0(d.importable)} ${d.importable === 1 ? "row" : "rows"}`) : null,
            h("span", { class: "bulk-quiet" }, "Nothing is kept until you import."),
            !working ? open("Line by line", "bulk-open") : null) : null));
      };
      draw();
      while (alive() && my === S.seq && (d.status === "queued" || d.status === "working")) {
        await new Promise(res => setTimeout(res, EVERY));
        if (!alive() || my !== S.seq) return;
        if (document.hidden) continue;
        try { d = await getJSON(`/api/uploads/${encodeURIComponent(d.batch)}?limit=1`); } catch (e) { continue; }
        if (!alive() || my !== S.seq) return;
        draw();
      }
      if (window.RP_UPLOADS) RP_UPLOADS.ring();
    }
    async function importIt(btn, batch) {
      btn.disabled = true;
      try {
        const r = await (await api(`/api/uploads/${encodeURIComponent(batch)}/import`, { method: "POST" })).json();
        toast(r.words || "Imported");
        if (RP.shell && RP.shell.listChanged) RP.shell.listChanged();          // Right cost shows the rows costed, as today
        let now = Object.assign({}, r, { imported_words: r.words });
        try { now = await getJSON(`/api/uploads/${encodeURIComponent(batch)}?limit=1`); } catch (e) { /* the answer of Import is shown */ }
        if (alive()) follow(now);          // the rows that failed stay listed, now "Not imported: why"
      } catch (e) { toast(e.message, false); btn.disabled = false; }
    }
    // the failed rows in the file's own layout, a Reason column at the end: fixed, they are dropped here again
    async function saveFailed(btn, d) {
      btn.disabled = true;
      try { await download(await api(d.failed_rows_url), `${d.batch} failed rows.xlsx`); }
      catch (e) { toast(e.message, false); }
      finally { btn.disabled = false; }
    }

    paint();
    return [root];
  });
})();
