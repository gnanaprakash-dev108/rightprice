/* FE-BulkUpload (IA v3 part H, GP 9 Dec 2026; picture 06): New cost > Bulk upload, the New cost pop-up's second tab
   (pop-up page id "bulk", do:upload). Today's Upload quotes, checked in the background:
   - drop the file (the RightPrice template or a mill's own price sheet), or click to choose; Download the template;
   - the ticks Freight included, GST included (its % box shows when ticked) and Priced a kilo, all unticked at first (H1, H2);
   - Mill and Plant show only when Freight included is ticked, or when the dropped file names no mill on its rows: the file is
     read when dropped (POST /api/uploads/quotes/read: its layout and lines, nothing costed or kept). A layout RightPrice does
     not know shows today's "which column is which" form (calcColumnsForm, FE-RightCost-Shared; GP's answer 42), and the
     check starts once the columns are chosen. Each row keeps its own Supplier (answer 49: the server's rule);
   - Add to Right cost (POST /api/uploads/quotes; "Check the file" until Stage 4, GP 16 Dec 2026: it adds the lines that pass) starts the batch and says "Each line is costed in the background: see
     Uploads." The pop-up may be closed while the check runs: the result is on Uploads. Left open it shows the same count
     as the Uploads page (GET /api/uploads/{batch}).
   - dec11 part I (GP, 12 Dec 2026; picture 10): no Import. When the check ends the lines that pass are already added to the
     uploader's Right cost. The result: "U-0007 · Done · 9 lines · 2 not added · 7 added to Right cost" (the server's words,
     result.words; "· 7 already in your Right cost" when some were held already), the lines not added with their reason
     (Line, Fabric, Not added because; the first 10, "and N more on Uploads"), Download the failed rows (GET
     /api/uploads/{batch}/failed-rows: the file's own layout with a Reason column, to fix and drop here again), Open Right
     cost, and See on Uploads (the batch's side panel). Right cost's list is read again once the lines are added. */
(function () {
  "use strict";
  const { h, fill, fmt, getJSON, api, toast, can, download } = RP.kit;
  const n0 = v => fmt(v || 0, 0);
  const EVERY = 1500;
  // Stage 4, plain words (GP, 16 Dec 2026): a line's reason says Process where the server says Route ("Route missing" reads
  // "Process missing: pick one"); the server's words (the failed rows' file, the assistant's answers) stay as they are
  const plainReason = s => String(s || "").replace(/\bRoute missing\b/g, "Process missing: pick one").replace(/\bRoute '/g, "Process '");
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
    const check = h("button", { type: "button", class: "btn primary bulk-check", onclick: () => startCheck() }, "Add to Right cost");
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
    // hash: where to go instead of Uploads (Open Right cost)
    function leave(batch, hash) {
      const pop = root.closest(".scrim[data-popup]");
      if (pop && pop.close) pop.close();
      setTimeout(() => { location.hash = hash || "#all-uploads" + (batch ? "/" + encodeURIComponent(batch) : ""); }, 0);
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
          fill(readLine, h("span", { class: "bulk-quiet" }, "Which column is which? Choose below, then add to Right cost."));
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
    // left open: the same count as the Uploads page while the check runs; once it ends, picture 10's result
    async function follow(first) {
      const my = ++S.seq;
      let d = first, told = false;
      const go = (hash, batch) => e => { e.preventDefault(); leave(batch, hash); };
      const draw = () => {
        const total = d.lines_total, done = d.lines_done || 0, pct = total ? Math.round(100 * done / total) : 0;
        const working = d.status === "queued" || d.status === "working", res = d.result;
        // the rows not added, under the result line: line (its place in the file, as on Uploads), fabric code, the reason
        const bad = !working && (d.failed_lines || []).length ? h("div", { class: "bulk-failed" },
          h("table", { class: "bulk-ftable", "aria-label": res ? "The lines not added" : "The rows that failed" },
            h("thead", {}, h("tr", {}, h("th", { class: "n" }, "Line"), h("th", {}, "Fabric"), h("th", {}, res ? "Not added because" : "Why"), h("th", { class: "bulk-und" }, "Understood as"))),
            h("tbody", {}, d.failed_lines.map(x => h("tr", {}, h("td", { class: "n" }, String(x.n)),          // the line's place in the file, 1..N, as the Uploads panel numbers it
              h("td", {}, x.fabric || "(no code)"), h("td", { class: "bulk-fail" }, plainReason(res ? x.reason || x.status_words : x.status_words)),
              h("td", { class: "bulk-und" }, h("div", { class: "bulk-und-t", title: x.understood || "" }, x.understood || "—")))))),      // "Understood as" (Q14)
          d.failed_more || d.failed_rows_url ? h("div", { class: "bulk-facts" },
            d.failed_more ? h("a", { class: "bulk-more", href: "#all-uploads/" + encodeURIComponent(d.batch), onclick: go(null, d.batch) }, `and ${n0(d.failed_more)} more on Uploads`) : null,
            d.failed_rows_url ? h("button", { type: "button", class: "btn line small bulk-fdl", onclick: e => saveFailed(e.currentTarget, d) }, "Download the failed rows") : null) : null) : null;
        // picture 10's line: "U-0007 · Done · 9 lines · 2 not added · 7 added to Right cost" (the server's words, coloured)
        const parts = res ? String(res.words || "").split(" · ").filter(Boolean).map(w => /not added/.test(w) ? h("span", { class: "bulk-fail" }, w)
          : /added to Right cost|already in your Right cost/.test(w) ? h("span", { class: "bulk-pass" }, w) : w) : null;
        const line = res ? h("p", { class: "bulk-bline" }, h("b", {}, d.batch), " · Done", parts.map(x => [" · ", x]))
          : h("p", { class: "bulk-bline" }, h("b", {}, d.batch), ` · ${d.status_words} · `, h("span", { class: "bulk-rec" }, `${d.records_shown} lines`),
            d.summary_shown ? [" · ", h("span", { class: "bulk-fail" }, `${n0(d.failed)} failed`), " · ", h("span", { class: "bulk-pass" }, `${n0(d.passed)} passed`)] : null);
        const fix = res && res.not_added ? `Fix the ${n0(res.not_added)} ${res.not_added === 1 ? "row" : "rows"} and drop the file again: only ${res.not_added === 1 ? "it is" : "they are"} added.` : null;
        fill(out, h("div", { class: "bulk-batch" + (res ? " bulk-done" : "") },
          line,
          working || res ? h("div", { class: "bulk-bar", role: "progressbar", "aria-label": "Lines checked", "aria-valuemin": "0", "aria-valuemax": String(total || 0), "aria-valuenow": String(done) }, h("i", { style: `width:${res ? 100 : pct}%` })) : null,
          d.status === "failed" ? h("p", { class: "bulk-err", role: "alert" }, "Validation Failed" + (d.error ? `: ${d.error}` : "")) : null,
          bad,
          working ? h("p", { class: "bulk-quiet" }, "Each line is costed in the background: ", seeUploads(d.batch), ". This window may be closed.") : null,
          working && d.nothing_kept ? h("p", { class: "bulk-quiet bulk-kept" }, d.nothing_kept) : null,
          res ? h("div", { class: "bulk-acts" },
            h("button", { type: "button", class: "btn primary bulk-rc", onclick: go(res.right_cost || "#rightcost") }, "Open Right cost"),
            fix ? h("span", { class: "bulk-quiet" }, fix) : null,
            h("a", { class: "bulk-open", href: "#all-uploads/" + encodeURIComponent(d.batch), onclick: go(null, d.batch) }, "See on Uploads")) : null,
          // a batch the check left in any other state (Validation Failed): its line by line on Uploads
          !working && !res ? h("div", { class: "bulk-acts" }, h("a", { class: "bulk-open", href: "#all-uploads/" + encodeURIComponent(d.batch), onclick: go(null, d.batch) }, "See on Uploads")) : null));
        // the lines were added: Right cost's list read again, once
        if (res && !told) { told = true; if (res.added && RP.shell && RP.shell.listChanged) RP.shell.listChanged(); }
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
