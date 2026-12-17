/* FE-Purchases-Files (the block split, GP, 7 Dec 2026): #purchase-files, the admin upload of purchase files. Moved
   as is from web/purchases.js; the helpers the pages of Purchases share are web/pages/purchases-shared.js
   (window.RP_PUR). */
"use strict";
(function () {
  const { may, known, api, day, crumbs, costingNote, tile, table, wide, needsDb, head, secHead, page, confirmBox,
    reloadCosts, waBtn, waLater, keyTile } = window.RP_PUR;
  // the page draws inside .rp-purch (Purchases' look) and .pf-page, its own (purchases-files.css, the look of 13 Dec 2026)
  const fillP = (main, ...kids) => fill(main, h("div", { class: "rp-purch pf-page" }, ...kids));
  // ---------------------------------------------------------------- #purchase-files: the admin upload
  const files = { data: null, error: null, open: null, detail: null, timer: null, rows: 30 };
  async function enterFiles() {
    clearTimeout(files.timer);
    await known(); if (!may("page:purchase_files")) return;
    try { files.data = await api("/api/purchases/uploads"); files.error = null; } catch (e) { files.error = e.message; }
    if (!(state.page && state.page.id === "purchase-files")) return;
    const busy = (files.data && files.data.uploads || []).some(u => u.status === "queued" || u.status === "working");
    if (files.open && files.data) {
      const u = files.data.uploads.find(x => x.id === files.open);
      if (u && (!files.detail || files.detail.id !== u.id || files.detail.status !== u.status)) { try { files.detail = await api("/api/purchases/uploads/" + u.id); } catch (e) { files.detail = null; } }
    }
    if (busy) files.timer = setTimeout(() => { if (state.page && state.page.id === "purchase-files") enterFiles(); }, 2000);
    else if (files.wasBusy) { reloadCosts(); page.group = null; }
    files.wasBusy = busy;
    render();
  }
  const STATUS_WORDS = { queued: "Waiting to be read", working: "Being read", done: "Read", failed: "Failed" };
  function renderFiles(main) {
    tip.hidden = true;
    const top = crumbs("Purchase files");
    $("#selbar").hidden = true;
    // the one line under the title; the rest of the page's words behind its ⓘ (look v2, 10 Dec 2026)
    if (files.data && files.data.max_bytes) files.max = files.data.max_bytes;
    const title = head("Purchase files", "The purchase-order files from SAP that the purchase history is read from.", "Uploading is for an admin or a rates editor.",
      files.max ? `Up to ${Math.floor(files.max / 1048576)} MB a file: a longer period goes in as several files, by 6 months or by year.` : null,
      "Purchase-order files, as SAP exports them (Purchasing Document, Item, Document Date, Material, Short Text, Order Quantity, Net Price, Name of Supplier, Purchasing Doc. Type, Deletion Indicator ...). Each is read in the background: the page shows where it stands. The same order line uploaded twice is one line.",
      h("p", {}, h("b", {}, "How the files are read, and which file wins")), HOW_READ);
    if (files.error) return fillP(main, top, title, h("p", { class: needsDb(files.error) ? "note" : "err" }, files.error));
    if (!files.data) return fillP(main, top, title, h("div", { class: "empty" }, "Loading…"));
    const d = files.data, c = d.counts;
    files.max = d.max_bytes;
    const [input, fileNote] = fileBox(files, h, tooBig);       // kept across redraws: a chosen file is never lost
    const send = async () => {
      if (!input.files.length) return toast("Choose the purchase-order file first", false);
      files.serverError = null; sayFile(files, tooBig);
      if (files.uploadError) return;
      const fd = new FormData(); fd.append("file", input.files[0]);
      try { const r = await api("/api/purchases/upload", { method: "POST", body: fd }); files.open = r.id; files.detail = null; input.value = ""; sayFile(files, tooBig); toast("Uploaded: it is read in the background, then every purchase is costed again"); enterFiles(); }
      catch (e) { files.serverError = e.message; input.value = ""; sayFile(files, tooBig); render(); }          // the same file can be chosen again
    };
    const readAgain = async () => {
      const ids = d.read_before_every_line || [];
      if (!await confirmBox(`Read ${ids.length === 1 ? "upload" : "uploads"} ${ids.map(i => "#" + i).join(", ")} again with every line?`, [h("p", {}, "Each is read again from the file kept, oldest first, in the background, and every row is stored. Each line keeps the word of the newest file; nothing counted changes unless a file says so.")], "Read them again")) return;
      try { const r = await api("/api/purchases/read-again", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}) }); files.open = null; files.detail = null; toast(`Reading ${r.read_again.length === 1 ? "upload" : "uploads"} ${r.read_again.map(i => "#" + i).join(", ")} again with every line, in the background`); enterFiles(); }
      catch (e) { toast(e.message, false); }
    };
    const row = u => {
      const counts = u.status === "done" || u.rows_loaded !== null ? [u.rows_total !== null ? `${n0(u.rows_total)} rows` : null, u.rows_loaded !== null ? `${n0(u.rows_loaded)} order lines kept (` + [`${n0(u.rows_new || 0)} new`, `${n0(u.rows_changed || 0)} changed`, `${n0(u.rows_same || 0)} already in, the same`,
          u.rows_older ? `${n0(u.rows_older)} not used: a newer file has them (newer by what it covers, or saved later)` : null, u.rows_disagree ? `${n0(u.rows_disagree)} not used: the history disagrees and which is newer cannot be told, nor by when they were saved` : null].filter(Boolean).join(", ") + ")" : null,
        savedNote(u), u.disagree_open ? `${n0(u.disagree_open)} ${u.disagree_open === 1 ? "disagreement" : "disagreements"} open, for an admin` : null,
        (u.summary || {}).disagreements ? `${n0(u.summary.disagreements)} ${u.summary.disagreements === 1 ? "disagreement" : "disagreements"} with the history listed for an admin (open the upload)` : null, u.rows_removed ? `${n0(u.rows_removed)} removed (this newer file shows them deleted, blocked or no longer bulk)` : null,
        u.rows_outliers ? `${n0(u.rows_outliers)} ${u.rows_outliers === 1 ? "letter" : "letters"} of intent, kept apart` : null,
        u.rows_stored !== null && u.rows_stored !== undefined ? `${n0(u.rows_stored)} rows stored, of which ${n0(u.rows_other || 0)} in no figure (sample and yardage orders, deleted lines, other currencies or units: shown in the price history by type)` : null,
        (u.summary || {}).marks_filled ? `${n0(u.summary.marks_filled)} ${u.summary.marks_filled === 1 ? "line" : "lines"} held only as a mark until now (read before every line was stored) given ${u.summary.marks_filled === 1 ? "its" : "their"} figures` : null,
        u.rows_skipped !== null ? `${n0(u.rows_skipped - (u.rows_other || 0))} left out, not stored` : null].filter(Boolean).join(" · ") : "";
      return h("tr", { class: files.open === u.id ? "picked" : null },
        h("td", {}, h("button", { type: "button", class: "code", onclick: async () => { files.open = files.open === u.id ? null : u.id; files.detail = null; if (files.open) { try { files.detail = await api("/api/purchases/uploads/" + u.id); } catch (e) { toast(e.message, false); } } render(); } }, `#${u.id}`)),
        h("td", { class: "w" }, fileWords(u.filename), h("div", { class: "muted" }, day(u.uploaded_at), u.uploaded_by ? [" by ", RP.kit.byWho(u.uploaded_by, u.uploaded_by_name)] : "", u.file_date_from ? ` · ${isoWords(u.file_date_from)}` : "")),
        h("td", { class: "w" }, h("span", { class: "upst " + u.status }, STATUS_WORDS[u.status] || u.status), u.step ? h("div", { class: "muted" }, u.step) : null, u.error ? h("div", { class: "err" }, u.error) : null),
        h("td", { class: "w" }, counts, u.status === "done" ? h("div", { class: "muted" }, `${n0(u.fabrics_new || 0)} new fabric codes, ${n0(u.groups_new || 0)} new Fab groups, ${n0(u.mills_new || 0)} new mills`) : null));
    };
    const det = files.open && files.detail && files.detail.id === files.open ? files.detail : null;
    // the space rule (GP, 17 Dec 2026, "Right cost is the model for space"): Upload a purchase file is the head row's button;
    // it opens the file chooser, then the file chosen is named beside an Upload button that sends it (two steps, as before);
    // "Series not kept" in the head row's ⋮; the key figures one slim strip (FE-Kit)
    const mayUpload = may("do:upload_purchases"), mayPurge = !!purgeSection.allowed();
    input.classList.add("pf-file");
    if (!input.rpShows) { input.rpShows = true; input.addEventListener("change", () => render()); }
    const chosen = input.files && input.files[0];
    const upActs = !mayUpload ? null : [input, chosen
      ? [h("button", { type: "button", class: "btn pf-chosen", title: `${chosen.name}: choose another file`, onclick: () => input.click() }, chosen.name),
         h("button", { type: "button", class: "fab pf-send", disabled: !!files.uploadError, onclick: async () => { await send(); render(); } }, h("span", { html: svg("upload") }), "Upload")]
      : h("button", { type: "button", class: "fab purchup", onclick: () => input.click() }, h("span", { html: svg("upload") }), "Upload purchase file")];
    const acts = h("div", { class: "pf-acts noprint" }, upActs,
      mayPurge ? ib("dots", "More", e => menu(e.currentTarget, [{ label: "Series not kept…", run: () => { purge.open = true; render(); requestAnimationFrame(() => { const el = document.querySelector(".pf-page .purge"); if (el) el.scrollIntoView({ block: "start", behavior: "smooth" }); }); } }], { right: true })) : null);
    const headEl = title[0];
    if (headEl && headEl.classList && headEl.classList.contains("tabsrow")) headEl.append(acts); else title.push(acts);
    fillP(main, top, title,
      mayUpload && files.uploadError ? fileNote : null,
      RP.kit.kpiStrip(keyTile("Purchase lines that count", n0(c.lines), c.first ? `bought ${day(c.first)} to ${day(c.last)}` : "none yet", "",
          (c.first ? `Bought ${day(c.first)} to ${day(c.last)}; the figures use the 12 months ${d.period ? `${day(d.period.from)} to ${day(d.period.to)}` : "to today"}; ` : "None yet; ") + `${n0(c.stored)} stored in all, with ${n0(c.outliers)} letters of intent in force, kept apart, and the other lines in no figure: see Purchase lines.`),
        keyTile("Fabric codes", n0(c.fabrics), `${n0(c.fabrics_grouped)} in Fab groups`),
        keyTile("Fab groups", n0(c.groups), c.groups_merged ? `${c.groups_merged} merged into others` : "", ""),
        keyTile("Mills", n0(c.mills), "every spelling kept", "", c.plants ? `And ${n0(c.plants)} of our own plants (stock transfers), not counted as mills.` : null)),
      // the brain (part F1): how far the costing of every purchase is
      d.costing ? costingNote(d.costing) : null,
      !d.uploads.length ? h("p", { class: "note" }, "Nothing is loaded yet. Upload SAP's purchase-order export: only bulk orders, samples and returns to the supplier are kept; every purchase is then costed in the background.") : null,
      (d.read_before_every_line || []).length ? h("div", { class: "note readagain" },
        h("p", {}, `${d.read_before_every_line.length === 1 ? "Upload" : "Uploads"} ${d.read_before_every_line.map(i => "#" + i).join(", ")} ${d.read_before_every_line.length === 1 ? "was" : "were"} read before every row of a file was stored (28 Nov 2026): ${d.read_before_every_line.length === 1 ? "it holds" : "they hold"} only the lines that count, so Purchase lines, the imports, the per-kg lines and the sampling and stock-transfer orders of ${d.read_before_every_line.length === 1 ? "that file" : "those files"} are not shown. ` +
          (may("do:upload_purchases") ? "Reading them again from the files kept stores every row; each line keeps the word of the newest file. It is never done by itself." : "An admin can read them again with every line.")),
        may("do:upload_purchases") ? waBtn("Read them again with every line", readAgain, { appearance: "accent", variant: "brand" }) : null) : null,
      !mayUpload ? h("p", { class: "note" }, `Your role${typeof RPA !== "undefined" && RPA.me && RPA.me.role ? " (" + RPA.me.role + ")" : ""} may look at the uploads but not upload: that is an admin action.`) : null,
      h("section", { class: "sec" }, h("h2", {}, "Uploads"), c.disagreements ? h("p", { class: "note" }, `${n0(c.disagreements)} ${c.disagreements === 1 ? "disagreement" : "disagreements"} between a file and the history ${c.disagreements === 1 ? "is" : "are"} open, for an admin: the uploads with them are listed below, however old.`) : null,
        d.uploads.length ? h("div", { class: "gridscroll sup pgt" }, h("table", { class: "grid", style: { width: "100%" } }, h("thead", {}, h("tr", {}, ["Upload", "File", "Where it stands", "What was read"].map(t => h("th", {}, t)))), h("tbody", {}, d.uploads.map(row))))
          : h("p", { class: "muted" }, "No file uploaded yet."),
        det ? skippedView(det) : null),
      purge.open || purge.plan || purge.done ? purgeSection() : null);
  }
  // how the files are read, and which file wins: behind the page's ⓘ (look v2, 10 Dec 2026; it was folded at the page's foot)
  const HOW_READ = "Every row of a file is stored and shown in the price history by its type; what counts in prices, ranges and verdicts is as the first test of the tool kept it: bulk orders (BO, BF), priced, in rupees, per metre, not deleted or blocked in SAP; letters of intent are kept apart and left out of every figure. The newest file wins. Which is newer is read first from what a file covers: a file was taken no earlier than its latest document date (or the report date it carries in a column of its own) and no later than it was saved; one file taken after the other for certain is newer, and that decides. Where what they cover cannot tell (a correction of the same orders, the same file saved again), the file saved later wins, exactly as a newer file does. A saved date after the upload (a clock set wrong) is not used: such a file, or one with no saved date, is taken by its upload at the latest and never wins by a saved date. A row dated after the file was saved (a forward-dated order, or a typo) is left out, listed with why, so the file keeps its saved date; a report date counts only between its latest order and its saved date. Document dates are days in India; saved times are UTC. The upload's page says which file won and why, with both saved times, and every date it did not use. Every order line keeps the word of the newest file that covered it: its figures, or that it was deleted, blocked, no longer bulk, not in rupees or not per metre; an older or earlier-saved file never changes it or brings it back. A line simply not in a newer file is never taken as cancelled: the history keeps it, so a later download covering a longer span takes each line once. Only where nothing can tell (saved at the very same moment, or either file without a saved date it can be dated by) and a file disagrees with the history, the history stands and the upload lists the disagreement, for an admin to keep or to take the file's figures. Dates in a file may be date cells or text; text is read year first, as year-month-day (2026-04-03 is 3 Apr 2026), and a date that could be read two ways is left out with why. Fabric codes are matched to their PLM specification and Fab group; a code whose specification is missing or incomplete is not grouped. The PLM specifications come from the Fab library once the PLM fabric code list is uploaded there (a list that corrects a code moves it to its Fab group and costs it again at once); before that, from the fabric list that came with RightPrice.";
  // the series not kept, deleted for good (GP, 1 Dec 2026): an admin's alone, and only with user roles on (with them off the
  // server refuses it and the owner asks Claude to run it, 2 Dec 2026): the dry run first, then the word DELETE with its plan
  const purge = { plan: null, error: null, done: null, open: false };
  purgeSection.allowed = () => typeof RPA !== "undefined" && RPA.me && RPA.me.permissions_on && may("do:purge_purchases");
  function purgeSection() {
    if (!purgeSection.allowed()) return null;
    const look = async () => { try { purge.plan = await api("/api/purchases/purge"); purge.error = null; } catch (e) { purge.error = e.message; } render(); };
    // a Web Awesome box once its components are in (13 Dec 2026; a plain box until then, or if they never come), named by
    // its own label (out of sight: the placeholder says it); its .value read as a text box's
    const box = { el: null };
    waLater(h("input", { type: "text", class: "pf-word", "aria-label": "Type DELETE to delete these lines for good", placeholder: "Type DELETE" }),
      () => h("wa-input", { type: "text", size: "s", class: "pf-word", label: "Type DELETE to delete these lines for good", placeholder: "Type DELETE" }), el => { box.el = el; });
    const word = { get value() { return box.el.value; } };
    const go = async () => {
      try {
        const r = await fetch("/api/purchases/purge", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ plan: purge.plan.plan, confirm: word.value.trim() }) });
        const b = await r.json(); if (!r.ok) throw new Error(b.detail || r.statusText);
        if (b.dry_run) throw new Error("Type DELETE to delete them.");
        purge.done = b; purge.plan = null; toast(`${n0(b.deleted.purchase_line || 0)} lines deleted; the backup is kept`); enterFiles();
      } catch (e) { purge.error = e.message; render(); }
    };
    const p_ = purge.plan;
    return h("section", { class: "sec purge" }, secHead("h2", "Series not kept (an admin's action)",
      "Only bulk orders, samples and returns to the supplier are kept. Lines of other series read before that are in no figure; they can be deleted for good, after a backup of every row."),
      purge.error ? h("p", { class: "err", role: "alert" }, purge.error) : null,
      purge.done && purge.done.backup ? h("p", { class: "note" }, `Deleted: ${n0(purge.done.deleted.purchase_line || 0)} lines, ${n0(purge.done.deleted.mill || 0)} mills. `, h("a", { href: purge.done.backup.download, download: "" }, "Download the backup")) : null,
      !p_ ? waBtn("Look at what would be deleted (dry run)", look)
        : !p_.lines ? h("p", { class: "note" }, "No line of another series is held: nothing to delete.")
        : h("div", {}, h("p", {}, `${n0(p_.lines)} lines: ` + p_.by_series.map(([k, n]) => `${k}: ${n0(n)}`).join(", ") + `; ${n0(p_.mills.length)} mills left with no line.`),
            h("div", { class: "uprow" }, box.el, waBtn("Delete these lines for good", go, { appearance: "accent", variant: "danger" }))));
  }
  // FILE BOX: the file box and the words under it are made once and kept across the page's redraws (it redraws every two
  // seconds while a file is read, and redrew on choosing a file: the chosen file was lost, the cold review of 28 Nov), so a
  // chosen file stays chosen; a file too large is said at once, in place, before anything is sent. check_server.py drives
  // these two functions under node.
  function fileBox(files, h, tooBig) {
    if (!files.input) {
      files.input = h("input", { type: "file", accept: ".xlsx,.xlsm", "aria-label": "Purchase-order file" });
      files.note = h("p", { class: "muted" });
      files.input.addEventListener("change", () => { files.serverError = null; sayFile(files, tooBig); });
    }
    sayFile(files, tooBig);
    return [files.input, files.note];
  }
  function sayFile(files, tooBig) {
    const f = files.input.files && files.input.files[0];
    files.uploadError = files.serverError || (f ? tooBig(f.size, files.max, f.name) : null);
    files.note.className = files.uploadError ? "err" : "muted";
    if (files.uploadError) files.note.setAttribute("role", "alert"); else files.note.removeAttribute("role");
    files.note.textContent = files.uploadError || `Up to ${Math.floor(files.max / 1048576)} MB a file: a longer period goes in as several files, by 6 months or by year.`;
  }
  // END FILE BOX
  // TOO BIG: what a file over the limit is told on the screen at once, before it is sent (as rules/purchases.py too_big;
  // check_server.py runs this function and compares the two)
  function tooBig(size, max, name) {
    return size > max ? `${name} is ${(size / 1048576).toFixed(1).replace(/\.0$/, "")} MB: larger than ${Math.floor(max / 1048576)} MB, the most read at once. Split it in SAP by 6 months or by year, and upload each part.` : null;
  }
  // END TOO BIG
  // what the saved date decided (GP, 28 Nov 2026): where what two files cover cannot tell which is newer, the file saved
  // later wins; the upload's page says which won and why, with both saved times
  // the upload of the purchase orders that came with RightPrice is named so (the name kept says "the purchase file that came with the code")
  const fileWords = n => String(n || "").replace(/\s*\(the purchase file that came with the code[^)]*\)/, " (the purchase orders that came with RightPrice)");
  const utc = t => RP.kit.when(t);          // India time, as every time is shown
  // the server's words about a file carry ISO dates ("orders up to 2026-11-25; saved 2026-11-23 05:48 UTC"): said as "25 Nov 26",
  // a time as India time ("23 Nov 26 11:18 AM")
  const isoWords = text => String(text || "").replace(/\b(\d{4}-\d{2}-\d{2})(?:[T ](\d{2}:\d{2}(?::\d{2})?)(?:\.\d+)?(?: UTC)?)?/g, (m, d, t) => t ? RP.kit.when(`${d}T${t}`) : day(d));
  const savedWhen = x => (x.report_used ? `taken on ${day(String(x.report_used).slice(0, 10))} (the report date it carries), ` : "") +
    (x.covers_saved ? `saved ${utc(x.covers_saved)}` : "with no saved date it can be dated by");
  const upName = x => `upload #${x.id}${x.filename ? " (" + x.filename + ")" : ""}`;
  const nLines = k => `${n0(k)} ${k === 1 ? "line" : "lines"}`;
  function savedNote(u) {
    const s = u.summary || {}, won = (s.saved_later_than || []).reduce((a, x) => a + x.lines, 0), lost = (s.saved_earlier_than || []).reduce((a, x) => a + x.lines, 0);
    return won || lost ? [won ? `saved later than another file covering the same orders: its word taken on ${nLines(won)}` : null,
      lost ? `${nLines(lost)} where a file covering the same orders, saved later, stands` : null].filter(Boolean).join("; ") + " (open the upload)" : null;
  }
  function savedView(u) {
    const s = u.summary || {}, later = s.saved_later_than || [], earlier = s.saved_earlier_than || [];
    if (!later.length && !earlier.length) return null;
    return [h("h3", {}, "Decided by when the files were saved"),
      h("p", { class: "muted" }, "What these files cover cannot tell which is newer (each could have been taken before the other), so the file saved later wins, as a newer file does: its figures, and the lines it shows deleted or no longer bulk."),
      later.map(x => h("p", {}, `This file won on ${nLines(x.lines)} over ${upName(x)}, because it was saved later: this file ${savedWhen(u)}; ${upName(x)} ${savedWhen(x)}. This file's word replaced that one's.`)),
      earlier.map(x => h("p", {}, `${upName(x)} won on ${nLines(x.lines)} where this file says otherwise, because it was saved later: ${upName(x)} ${savedWhen(x)}; this file ${savedWhen(u)}. Its word stands there; this file's is not used.`))];
  }
  // what a file and the history disagree on (which is newer could not be told, nor by the saved dates): listed, to keep or to take the file's
  const side = x => x.code ? `${x.code} · ${day(x.date)} · ${x.type} · ${x.mill} · ${n0(x.metres)} m at Rs ${n2(x.price)}` + (x.removed ? ` (not counted: ${x.removed})` : "") : `not counted: ${x.removed || "no figures"}`;
  function disagreeView(u) {
    if (!u.disagree_count) return null;
    const settle = async take => {
      if (!(await confirmBox(take === "file" ? "Take this file's figures?" : "Keep the history's figures?", take === "file" ? `Take this file's figures for the ${u.disagree_open} lines still open? Each line the history still holds as it did then takes this file's word.` : `Keep the history's figures for the ${u.disagree_open} lines still open?`, take === "file" ? "Take this file's" : "Keep the history's"))) return;
      try { const r = await api("/api/purchases/disagreements", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ upload_id: u.id, take }) }); toast(`Settled ${r.settled}: ${r.took} kept` + (r.left_as_they_are ? `; ${r.left_as_they_are} left as they are (decided since)` : "")); files.detail = null; enterFiles(); }
      catch (e) { toast(e.message, false); }
    };
    return [h("h3", {}, `This file and the history disagree on ${n0(u.disagree_count)} ${u.disagree_count === 1 ? "line" : "lines"}`),
      h("p", { class: "muted" }, "Which of the two is newer could not be told: not from what they cover (their latest document dates, a report date), and not from when they were saved, because they were saved at the very same moment, or one of them has no saved date it can be dated by (none, or one after it was uploaded). So nothing was guessed: the history's figures were kept." +
        (u.disagree_open ? " An admin can keep them, or take this file's." : u.disagreements.some(x => x.settled_as === "file") ? " Settled: this file's figures were taken." : " Settled: the history's figures were kept.")),
      u.disagree_open && may("do:upload_purchases") ? h("div", { class: "acts" }, waBtn("Keep the history's figures", () => settle("kept")), waBtn("Take this file's figures", () => settle("file"), { appearance: "accent", variant: "brand" })) : null,
      table(["Order", "Item", "Kept (from)", "This file says", "Settled"], u.disagreements.map(x => [x.po, x.item, wide(side(x.kept) + (x.kept.file ? ` [${x.kept.file}]` : "")), wide(side(x.file)), x.settled_at ? [day(x.settled_at), x.settled_by ? [" by ", RP.kit.byWho(x.settled_by, x.settled_by_name)] : "", `: ${x.settled_as === "file" ? "this file's taken" : "the history's kept"}`] : "open"]), []),
      u.disagree_count > u.disagreements.length ? h("p", { class: "muted" }, `The first ${u.disagreements.length} are shown; settling covers all ${n0(u.disagree_count)}.`) : null];
  }
  function skippedView(u) {
    const s = u.summary || {};
    const fut = (u.skipped || []).filter(x => x.kind === "Dated after the file was saved"), notes = s.dating_notes || [], ch = s.changed_lines || [];
    const brief = x => x.removed ? `not counted: ${x.removed}` : `${day(x.date)} · ${x.type} · ${n0(x.metres)} m at Rs ${n2(x.price)}`;
    const noSpec = (s.not_grouped || []).filter(([k]) => /PLM specification/.test(k)).reduce((a, [, n]) => a + n, 0);
    // an admin's Delete forever (GP, 15-16 Dec 2026): the file and the order lines whose figures came from it, one click
    const del = RP.kit.mayDeleteForever() && u.status !== "queued" && u.status !== "working" ? h("button", { type: "button", class: "btn danger del-forever", "data-del": "purchase_file", onclick: async () => {
      try { await RP.kit.deleteForever("purchase_file", [u.id]); files.open = null; files.detail = null; reloadCosts(); page.group = null; enterFiles(); }
      catch (e) { toast(e.message, false); } } }, "Delete forever") : null;
    return h("div", { class: "updetail" }, h("h3", {}, `Upload #${u.id}: ${fileWords(u.filename)}`, del ? " " : null, del), savedView(u), disagreeView(u),
      u.status === "done" ? h("p", {}, `Already in the history: ${n0(u.rows_same || 0)} order lines, the same in this file (one line each, counted once). Updated by this file: ${n0((u.rows_changed || 0) + (u.rows_removed || 0))}` +
        ((u.rows_changed || 0) + (u.rows_removed || 0) ? ` (${n0(u.rows_changed || 0)} with its newer figures, ${n0(u.rows_removed || 0)} it shows no longer bought)` : "") + ". New: " + n0(u.rows_new || 0) + ".") : null,
      (s.price_checks || []).length ? h("p", { class: "note" }, `${n0(s.price_checks.length)} ${s.price_checks.length === 1 ? "price is" : "prices are"} held apart to check in SAP (counted nowhere until an admin counts ${s.price_checks.length === 1 ? "it" : "them"}, in the price popup of the code): ` +
        s.price_checks.slice(0, 5).map(x => `${x.code} ${x.po}/${x.item} at Rs ${n2(x.price)} (the others' median Rs ${n2(x.reference)})`).join("; ") + (s.price_checks.length > 5 ? `; and ${n0(s.price_checks.length - 5)} more` : "") + ".") : null,
      s.read_again_own ? h("p", { class: "note" }, `Read again from the start after the server restarted: ${n0(s.read_again_own)} of the lines counted as already in had been written by this file's own first reading, before the restart.`) : null,
      ch.length ? table(["Order", "Item", "Was", "Now (this file)"], ch.map(x => [x.po, x.item, wide(brief(x.was)), wide(brief(x.now))]), []) : null,
      ch.length && ch.length < (u.rows_changed || 0) + (u.rows_removed || 0) ? h("p", { class: "muted" }, `The first ${ch.length} are shown.`) : null,
      noSpec ? h("p", { class: "note" }, `${n0(noSpec)} ${noSpec === 1 ? "code has" : "codes have"} no PLM specification, or an incomplete one: ${noSpec === 1 ? "its lines are" : "their lines are"} loaded and counted in ${noSpec === 1 ? "its" : "their"} prices like any other, with the construction blank (not in a Fab group, no should-cost).`) : null,
      notes.filter(t => !/left out \(check them in SAP\)/.test(t)).length ? h("p", { class: "note" }, "Dates not used to put this file in order: " + notes.filter(t => !/left out \(check them in SAP\)/.test(t)).join("; ") + ".") : null,
      (s.series_skipped || []).length ? h("p", { class: "note series-skipped" }, `Not kept: ${n0(s.series_skipped.reduce((a, x) => a + x[1], 0))} rows of other order series (only bulk 331 and M33, and sample 321 and M70, are kept: GP, 1 Dec 2026), not stored: ` + s.series_skipped.map(([k, n]) => `${k}: ${n0(n)}`).join(", ") + ".") : null,
      s.future_count ? h("p", { class: "note" }, `${n0(s.future_count)} ${s.future_count === 1 ? "row is" : "rows are"} dated after the file was saved (a forward-dated order, or a typo), so ${s.future_count === 1 ? "it is" : "they are"} left out and the file keeps its saved date: check ${s.future_count === 1 ? "it" : "them"} in SAP. ` +
        (fut.length ? fut.slice(0, 5).map(x => `row ${x.row} (order ${x.po}/${x.item}): ${x.why}`).join("; ") + (s.future_count > 5 ? `; and ${n0(s.future_count - 5)} more (in the rows left out below)` : "") : "")) : null,
      u.status === "done" ? h("p", {}, `Order lines dated ${day(s.first)} to ${day(s.last)}, from ${n0(s.mills)} ${s.mills === 1 ? "spelling of a mill" : "mill spellings"}, for ${n0(s.fabrics)} fabric codes: ${n0(s.grouped)} in Fab groups, ${n0(s.costed)} costed.` +
        (s.not_grouped && s.not_grouped.length ? ` Not grouped: ${s.not_grouped.map(([k, n]) => `${k}: ${n0(n)}`).join("; ")}.` : "")) : null,
      u.status === "done" && u.rows_stored !== null && u.rows_stored !== undefined ? h("p", {}, `Stored: ${n0(u.rows_stored)} rows. They count in prices, ranges and verdicts: ${n0((u.rows_loaded || 0) - (u.rows_outliers || 0))} (bulk orders BO and BF, in rupees per metre)` +
        `; kept apart: ${n0(u.rows_outliers || 0)} letters of intent; in no figure, shown in the price history by type: ${n0(u.rows_other || 0)}` + ((s.other_by_kind || []).length ? ` (${s.other_by_kind.map(([k, n]) => `${k}: ${n0(n)}`).join("; ")})` : "") + ".") : null,
      u.skipped_count ? [h("p", {}, `Not counted: ${n0(u.skipped_count)} rows, ${n0(u.skipped_count - (u.rows_other || 0))} of them left out, not stored (no order number, repeated, no material or supplier, a date that cannot be read). ` + (s.skipped_by_kind || []).map(([k, n]) => `${k}: ${n0(n)}`).join("; ") + ".",
        " ", h("a", { href: `/api/purchases/skipped/${u.id}`, download: "" }, "Download every row not counted (Excel)")),
      table(["Row", "Order", "Item", "Material", "Why it is not counted", "Stored"], u.skipped.slice(0, files.rows).map(x => [String(x.row), x.po, x.item, x.material, wide(x.why), x.stored ? "stored, in the price history" : "left out"]), [0]),
      u.skipped.length > files.rows ? h("p", {}, waBtn(`Show the first ${u.skipped.length}`, () => { files.rows = u.skipped.length; render(); })) : null,
      u.skipped_count > Math.min(files.rows, u.skipped.length) ? h("p", { class: "muted" }, `The first ${Math.min(files.rows, u.skipped.length)} are shown; the download has ${u.skipped_listed < u.skipped_count ? "the first " + n0(u.skipped_listed) + " (the counts above cover all " + n0(u.skipped_count) + ")" : "all " + n0(u.skipped_count)}.`) : null] : (u.status === "done" ? h("p", { class: "muted" }, "No row was left out.") : null));
  }

  // ---------------------------------------------------------------- what the shell sees
  window.RP_PAGES = Object.assign(window.RP_PAGES || {}, {
    "purchase-files": { enter: enterFiles, render: renderFiles, title: () => "Purchase files", rail: "purchases" },
  });
})();
