"""IA v3 part H's server checks (BE-Uploads, DB-Uploads; GP, 9 Dec 2026): the Uploads page's log and Bulk upload's quote file
costed line by line in the background, on made-up files only. Called by check_server.py's part "uploads" with one line,
after stage 2's and the Fab library's parts (their uploads must each have made a row).

H12: a made-up 120-line quote file goes In Progress and counts to 120 | 120 while another page is asked; a line without PPI
is "Not added: PPI missing", a line without a fabric code "Not added: Fabric code missing"; Summary "2 failed · 118 passed";
part I (GP, 12 Dec 2026): the 118 lines that passed are added at once when the check ends, read "Partly added" (a batch left
Ready to import before part I keeps its Import: only the rows that passed; the failed rows are never written to the fabric
list, and download as an Excel in the file's layout with a Reason column in plain words); Completed; the Qlty-1 line costs 198.48 as Create cost does; a wrong file is Validation Failed and keeps nothing;
a job stopped halfway goes on after a restart to the same counts; a Buyer sees only their own rows; a purchase file and a
Fab library upload each made a row. Paging is proved with a page of 2."""
import io
import os
import time

MILL = "MU Uploads Test Mill"       # a made-up mill name


def _book(rows, columns=None):
    import pandas as pd
    buf = io.BytesIO()
    pd.DataFrame(rows, columns=columns).to_excel(buf, index=False)
    return buf.getvalue()


def quote_rows(n=120, prefix="MUUP", no_ppi=2, no_code=17, supplier=MILL):
    """A made-up quote file in the RightPrice template's layout: every line the example fabric (Qlty-1's construction) with
    its own code and price; line no_ppi has no PPI, line no_code no fabric code."""
    import masters
    rows = []
    for k in range(1, n + 1):
        r = dict(masters.EXAMPLE_ROW, **{"Fabric code": f"{prefix}{k:03d}", "Supplier": supplier, "Quoted price (Rs/m)": 180 + k / 100,
                                         "Order quantity (m)": 1000 + k})
        if k == no_ppi:
            r["PPI"] = None
        if k == no_code:
            r["Fabric code"] = None
        rows.append(r)
    return rows


def wait(c, batch, headers=None, seconds=180, seen=None):
    """The batch once it is no longer Queued or In Progress (seen: each lines_done met on the way)."""
    t0 = time.time()
    while time.time() - t0 < seconds:
        b = c.get(f"/api/uploads/{batch}", headers=headers).json()
        if seen is not None:
            seen.append(b.get("lines_done"))
            c.get("/api/meta")                  # another page asked meanwhile
        if b.get("status") not in ("queued", "working"):
            return b
        time.sleep(0.2)
    return c.get(f"/api/uploads/{batch}", headers=headers).json()


def start(c, data, name="MU quotes.xlsx", headers=None, **form):
    return c.post("/api/uploads/quotes", files={"file": (name, data)}, data={k: str(v) for k, v in form.items()}, headers=headers)


def legacy_ready(c, data, name, headers=None, **form):
    """A batch as the job left it before part I (GP, 12 Dec 2026): every line checked, nothing added, Ready to import with its
    file held. I8: such a batch keeps its Import and Discard until imported, discarded or expired. (r, the batch shown.)"""
    import datetime as dt
    import store
    import data_uploads as du
    from rules import quote_job, uploads
    real = quote_job._add_passed
    quote_job._add_passed = lambda *a, **kw: ({}, {})
    try:
        r = start(c, data, name=name, headers=headers, **form)
        b = wait(c, r.json().get("batch"), headers=headers) if r.status_code == 200 else {}
    finally:
        quote_job._add_passed = real
    if not b.get("batch"):
        return r, b
    i = uploads.id_of(b["batch"])
    with store.get().tx(write=du.WRITE) as cx:
        row, n = du.one(cx, i), du.line_counts(cx, i)
        if n.get("costed", 0):
            held = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=quote_job.HOLD_DAYS)).isoformat(timespec="seconds")
            summ = {k: v for k, v in (row["summary"] or {}).items() if k not in ("added_at_once", "added", "upload_id")}
            du.set(cx, i, status="ready", held_until=held, summary=dict(summ, importable=n["costed"]))
            cx.run("UPDATE upload_log SET file = %s WHERE id = %s", (data, i))
    return r, wait(c, b["batch"], headers=headers)


def _log_rows(c, headers=None, **params):
    return c.get("/api/uploads", params=dict({"limit": 500}, **params), headers=headers).json()


def calculator_mod():
    from rules import calculator
    return calculator


def run(c, check, server):
    """The checks act as the fixed key outside /mcp (check_server.py) and TestClient carries that into the screens' requests:
    here the screens are a person's, as on the site, so the caller is cleared for the part and set only where Claude is meant."""
    from rules import access
    mark = access.assistant_as(None)
    try:
        _run(c, check, server)
    finally:
        access.assistant_reset(mark)


def _run(c, check, server):
    import store
    import data_uploads as du
    from rules import access, common, quote_job, uploads
    k = f"[{store.get().kind}] IA v3 part H, Uploads:"
    gp_h = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}

    # ---------------------------------------------------------------- the 120-line file
    data = _book(quote_rows())
    log_before = len(common.read_log())
    drop = c.post("/api/uploads/quotes/read", files={"file": ("MU quotes.xlsx", data)}).json()
    check(f"{k} read on drop: the RightPrice template, 120 lines, its rows name a mill so Mill and Plant stay hidden; nothing costed or kept",
          drop.get("kind") == "RightPrice template" and drop.get("lines") == 120 and drop.get("names_mill") is True and drop.get("show_mill") is False
          and not drop.get("needs_columns") and len(common.read_log()) == log_before, str({x: drop.get(x) for x in ("kind", "lines", "names_mill", "show_mill")}))
    r = start(c, data)
    got = r.json()
    bid = got.get("batch")
    check(f"{k} Check the file answers at once with the batch (U-...), Queued or In Progress, and says each line is costed in the background",
          r.status_code == 200 and str(bid).startswith("U-") and got.get("status") in ("queued", "working")
          and "background" in str(got.get("message")), str(got)[:300])
    seen = []
    b = wait(c, bid, seen=seen)
    moving = [x for x in seen if x is not None]
    check(f"{k} H12: Records Processed counts the lines while another page is asked, up to 120 | 120 (monotonic)",
          b.get("records_shown") == "120 | 120" and moving == sorted(moving) and b.get("lines_done") == 120, f"{b.get('records_shown')} seen {moving[:5]}...{moving[-3:]}")
    lines = {x["n"]: x for x in c.get(f"/api/uploads/{bid}", params={"limit": 500}).json()["lines"]}
    qlty = c.post("/api/cost", json=__import__("masters").EXAMPLE_ROW).json()["total_per_m"]
    kept0 = common.read_log()
    mine0 = kept0[kept0["Fabric code"].astype(str).str.startswith("MUUP")] if "Fabric code" in kept0.columns else kept0.iloc[0:0]
    # GP, 12 Dec 2026: part I: the lines that pass are added at once when the check ends; no Import, no Ready to import
    check(f"{k} I1/I6: Summary '2 failed · 118 passed'; Completed, read 'Partly added'; the 118 lines that passed added to Right cost at "
          "once (not the line without PPI, not the one without a code); no Import",
          b.get("status") == "completed" and b.get("status_words") == "Partly added" and b.get("summary_shown") == "2 failed · 118 passed"
          and not b.get("importable") and not b.get("import_words") and not b.get("can_import") and len(kept0) == log_before + 118
          and len(mine0) == 118 and "MUUP002" not in set(mine0["Fabric code"].astype(str)),
          str({x: b.get(x) for x in ("status", "status_words", "summary_shown", "importable", "import_words")}) + f" {len(mine0)}")
    check(f"{k} I3/I5: the line without PPI is 'Not added: PPI missing', the one without a fabric code 'Not added: Fabric code missing', "
          "an added line 'Added'; the words over the lines count them", lines[2]["status_words"] == "Not added: PPI missing"
          and lines[17]["status_words"] == "Not added: Fabric code missing" and lines[17]["fabric"] == "" and lines[1]["status_words"] == "Added"
          and b.get("words") == "120 lines · 2 not added · 118 added to Right cost"
          and (b.get("result") or {}).get("added") == 118 and (b.get("result") or {}).get("not_added") == 2,
          f"{lines[2]['status_words']} | {lines[17]['status_words']} | {lines[1]['status_words']} | {b.get('words')} | {b.get('result')}")
    # Create cost's live figure, not a fixed one: earlier parts of the suite change the made-up rates (the cost sheet's Overhead 7 %)
    check(f"{k} H12: each costed line equals Create cost for the same fabric (Qlty-1, Create cost's figure now)",
          all(abs((lines[n]["should"] or 0) - qlty) < 0.011 for n in lines if lines[n]["status"] == "costed") and abs(lines[1]["should"] - qlty) < 0.011
          and lines[1]["line"] == 2, f"line 1 {lines[1]['should']} Create cost {qlty}")
    u1 = str(lines[1].get("understood") or "")
    check(f"{k} GP's Q14 (15 Dec 2026): each line shows what it was understood as: each side's yarn, the width in inches, the route, "
          "weave, finish and pattern as mapped", u1.startswith("Warp ") and " · Weft " in u1 and " in · " in u1
          and str(__import__("masters").EXAMPLE_ROW["Weave"]) in u1, u1)
    shown_ = b.get("imported_on_shown") or ""
    check(f"{k} times come back in UTC and in India time, 12-hour ('09 Dec 26 10:22 PM')",
          str(b.get("imported_on") or "").endswith("+00:00") and shown_[-2:] in ("AM", "PM") and len(shown_.split()) == 5, shown_)

    # ---------------------------------------------------------------- a job stopped halfway: the restart goes on
    class Stop(store.StoreUnavailable):
        pass
    real, kick = quote_job._line_result, quote_job._kick
    count = {"n": 0}

    def halfway(row, m):
        count["n"] += 1
        if count["n"] > 50:
            raise Stop("the server stopped")
        return real(row, m)
    quote_job._kick = lambda: None
    try:
        r2 = start(c, _book(quote_rows(prefix="MURS")), name="MU quotes again.xlsx").json()     # its own codes: not in Right cost yet
        i2 = uploads.id_of(r2["batch"])
        quote_job._line_result = halfway
        quote_job.run(i2)
    finally:
        quote_job._line_result, quote_job._kick = real, kick
    # the page's read tends the jobs (quote_job.tend, at most every 30 s): marked done just now, so this read sees the job as
    # the stop left it, working at line 50, and the restart below is the one that takes it up (a slow runner made the read itself
    # find it stopped and queue it again)
    quote_job._tended["at"] = time.monotonic()
    mid = c.get(f"/api/uploads/{r2['batch']}").json()
    with store.get().tx(write=du.WRITE) as cx:          # as a process that died: its runner gone, no sign of life for long
        du.set(cx, i2, alive_at="2026-01-01T00:00:00+00:00", runner="nowhere:1")
    quote_job.resume()
    b2 = wait(c, r2["batch"])
    lines2 = {x["n"]: x for x in c.get(f"/api/uploads/{r2['batch']}", params={"limit": 500}).json()["lines"]}
    check(f"{k} H12: a job stopped halfway (50 of 120 lines) goes on after a restart from the next line and ends with the same counts and lines",
          mid.get("status") == "working" and mid.get("lines_done") == 50 and b2.get("status") == "completed" and b2.get("records_shown") == "120 | 120"
          and b2.get("summary_shown") == "2 failed · 118 passed" and b2.get("status_words") == "Partly added"
          and all((lines2[n]["status"], lines2[n]["should"]) == (lines[n]["status"], lines[n]["should"]) for n in lines),
          str({"mid": mid.get("lines_done"), "mid_status": mid.get("status"), "end": b2.get("records_shown"), "summary": b2.get("summary_shown"),
               "status": b2.get("status"), "words": b2.get("status_words"),
               "differ": [(n, (lines2.get(n) or {}).get("status"), (lines2.get(n) or {}).get("should"), lines[n]["status"], lines[n]["should"])
                          for n in lines if (lines2.get(n) or {}).get("status") != lines[n]["status"] or (lines2.get(n) or {}).get("should") != lines[n]["should"]][:5]}))

    # ---------------------------------------------------------------- the failed rows: listed, and an Excel to fix
    fl = b.get("failed_lines") or []
    check(f"{k} the failed rows listed with the batch (the line's place in the file, 1..N, as the side panel numbers it; fabric code; why), "
          f"the first {uploads.FAILED_SHOWN} at most",
          [(x["n"], x["fabric"]) for x in fl] == [(2, "MUUP002"), (17, "")] and all(lines[x["n"]]["fabric"] == x["fabric"] for x in fl) and b.get("failed_count") == 2 and b.get("failed_more") == 0
          and fl[0]["status_words"] == "Not added: PPI missing" and fl[1]["status_words"] == "Not added: Fabric code missing"
          and [x.get("reason") for x in fl] == ["PPI missing", "Fabric code missing"]
          and b.get("has_failed_rows") and b.get("failed_rows_url") == f"/api/uploads/{bid}/failed-rows", str(fl)[:300])
    dl = c.get(f"/api/uploads/{bid}/failed-rows")
    import pandas as pd
    got_x = pd.read_excel(io.BytesIO(dl.content)) if dl.status_code == 200 else pd.DataFrame()
    sent_cols = list(pd.read_excel(io.BytesIO(data)).columns)
    again_x = c.post("/api/uploads/quotes/read", files={"file": ("MU fixed.xlsx", dl.content)}).json() if dl.status_code == 200 else {}
    check(f"{k} Download the failed rows: an Excel in the file's own template (its columns, in order) with an Understood as column (GP's "
          "Q14, 15 Dec 2026) and a Reason column in plain words (I7), the 2 failed rows only; dropped on Bulk upload again it reads as the "
          "RightPrice template (both columns set aside)",
          dl.status_code == 200 and "failed rows" in dl.headers.get("content-disposition", "") and list(got_x.columns) == sent_cols + ["Understood as", "Reason"]
          and "Warp " in str(got_x["Understood as"].iloc[0]) and " in" in str(got_x["Understood as"].iloc[0])
          and len(got_x) == 2 and got_x["Fabric code"].iloc[0] == "MUUP002" and pd.isna(got_x["Fabric code"].iloc[1])
          and got_x["Reason"].iloc[0] == "PPI missing" and got_x["Reason"].iloc[1] == "Fabric code missing"
          and again_x.get("kind") == "RightPrice template" and again_x.get("lines") == 2,
          f"{dl.status_code} {list(got_x.columns)[-3:]} {got_x.get('Reason', pd.Series(dtype=str)).tolist()} {again_x.get('kind')} {again_x.get('lines')}")

    # ---------------------------------------------------------------- a ready batch with no costed line: Import refused (409)
    # (I8: a batch left Ready to import before part I keeps Import and Discard: legacy_ready makes one)
    rz, bz = legacy_ready(c, _book(quote_rows(n=2, prefix="MUZC", no_ppi=0)), name="MU zero costed.xlsx")
    rz = rz.json()
    iz = uploads.id_of(rz["batch"])
    with store.get().tx(write=du.WRITE) as cx:          # as if both lines had failed while the batch stayed Ready
        for x in du.lines(cx, iz):
            du.set_line(cx, iz, x["n"], status="not_costed", why="made up for the check", should=None)
    zc = c.post(f"/api/uploads/{rz['batch']}/import")
    check(f"{k} Import on a ready batch with no costed line is refused (409, 'no row passed the check'); nothing is kept",
          bz.get("status") == "ready" and zc.status_code == 409 and "no row passed the check" in zc.text
          and not any(str(x).startswith("MUZC") for x in common.read_log().get("Fabric code", [])), f"{bz.get('status')} {zc.status_code} {zc.text[:160]}")
    c.post(f"/api/uploads/{rz['batch']}/discard")

    # ---------------------------------------------------------------- Import (a batch left Ready to import): only the rows that passed
    lg_r, lg_b = legacy_ready(c, _book(quote_rows(prefix="MULG")), name="MU quotes legacy.xlsx")
    lgid = lg_b.get("batch")
    log_mid = len(common.read_log())
    imp = c.post(f"/api/uploads/{lgid}/import")
    after = c.get(f"/api/uploads/{lgid}", params={"limit": 500}).json()
    kept = common.read_log()
    mine = kept[kept["Fabric code"].astype(str).str.startswith("MULG")] if "Fabric code" in kept.columns else kept.iloc[0:0]
    check(f"{k} I8, H8 (10 Dec 2026): a batch left Ready to import keeps its Import, which keeps only the rows that passed: 118 rows added (not "
          "the line without PPI, not the one without a code); the batch is Completed, 'Imported: 118 added', its file let go",
          lg_b.get("status") == "ready" and lg_b.get("import_words") == "Import 118 rows" and lg_b.get("nothing_kept") == "Nothing is kept until you import."
          and imp.status_code == 200 and imp.json().get("imported") == 118 and after.get("status") == "completed" and after.get("imported_words") == "Imported: 118 added"
          and len(kept) == log_mid + 118 and len(mine) == 118 and "MULG002" not in set(mine["Fabric code"].astype(str)) and not after.get("can_import"),
          f"{lg_b.get('status')} {lg_b.get('import_words')} {imp.status_code} {str(imp.json())[:200]} {after.get('status')} {len(mine)}")
    by_n = {x["n"]: x for x in after.get("lines") or []}
    # GP, 12 Dec 2026: part I6: the side panel's words for any batch whose lines were added (Import or at once)
    check(f"{k} after Import the failed rows stay in the batch, 'Not added: why' in plain words, the others 'Added', and still download",
          by_n.get(2, {}).get("status_words") == "Not added: PPI missing" and by_n.get(17, {}).get("status_words") == "Not added: Fabric code missing"
          and by_n.get(1, {}).get("status_words") == "Added" and [x["status_words"] for x in after.get("failed_lines") or []][1:] == ["Not added: Fabric code missing"]
          and c.get(f"/api/uploads/{lgid}/failed-rows").status_code == 200, str([by_n.get(1), by_n.get(2), by_n.get(17)])[:300])
    again = c.post(f"/api/uploads/{lgid}/import")
    again_new = c.post(f"/api/uploads/{bid}/import")
    check(f"{k} a batch imported once cannot be imported again (409), nor a new batch whose lines were added at once", again.status_code == 409
          and again_new.status_code == 409, str([again.status_code, again_new.status_code]))
    rc = server._ready_costs(c, until=lambda d: any(x.get("code") == "MUUP001" for x in d["rows"]))
    q1 = [x for x in rc.get("rows", []) if x.get("code") == "MUUP001"]
    check(f"{k} Right cost shows the imported rows costed as today (MUUP001 = Qlty-1's should-cost)",
          q1 and abs((q1[0].get("should") or 0) - qlty) < 0.011, str(q1[:1])[:200])
    # a batch left Ready to import: discarded; another, expired
    rd, _ = legacy_ready(c, _book(quote_rows(n=3, prefix="MUDS")), name="MU discard.xlsx")
    log_now = len(common.read_log())
    dis = c.post(f"/api/uploads/{rd.json()['batch']}/discard")
    check(f"{k} Discard: the batch is Discarded, its file let go, nothing kept", dis.status_code == 200 and dis.json().get("status") == "discarded"
          and len(common.read_log()) == log_now and c.get(f"/api/uploads/{rd.json()['batch']}/failed-rows").status_code == 404, str(dis.json())[:200])
    r3, b3 = legacy_ready(c, _book(quote_rows(n=3, prefix="MUEX")), name="MU expiring.xlsx")
    r3 = r3.json()
    with store.get().tx(write=du.WRITE) as cx:
        du.set(cx, uploads.id_of(r3["batch"]), held_until="2026-01-01T00:00:00+00:00")
    shown3 = c.get(f"/api/uploads/{r3['batch']}").json()
    imp3 = c.post(f"/api/uploads/{r3['batch']}/import")
    with store.get().tx() as cx:
        gone = du.file(cx, uploads.id_of(r3["batch"])) is None
    with store.get().tx(write=du.WRITE) as cx:          # the imported 120-line batch, completed long ago
        du.set(cx, uploads.id_of(bid), completed_at="2026-01-01T00:00:00+00:00")
        cx.run("UPDATE upload_log SET imported_at = %s WHERE id = %s", ("2026-01-01T00:00:00+00:00", uploads.id_of(bid)))
    quote_job.expire()
    old_dl = c.get(f"/api/uploads/{bid}/failed-rows").status_code
    check(f"{k} the failed rows' Excel of a batch completed more than 30 days ago is let go (404)", old_dl == 404, str(old_dl))
    check(f"{k} answer 43: a batch not imported in 30 days is Expired: no Import, its file let go",
          b3.get("status") == "ready" and shown3.get("status") == "expired" and not shown3.get("can_import") and imp3.status_code == 409 and gone,
          str([b3.get("status"), shown3.get("status"), imp3.status_code, gone]))

    # ---------------------------------------------------------------- a worker that died: taken up again from a list read
    old_ago = "2026-01-01T00:00:00+00:00"
    quote_job._kick = lambda: None
    try:
        r4 = start(c, _book(quote_rows(n=5, prefix="MUDW")), name="MU died.xlsx").json()
    finally:
        quote_job._kick = kick
    i4 = uploads.id_of(r4["batch"])
    with store.get().tx(write=du.WRITE) as cx:          # claimed by a worker on another machine that then died: no sign of life since
        du.claim(cx, i4, old_ago, "elsewhere:1")
        du.set(cx, i4, alive_at=old_ago)
    stuck = c.get(f"/api/uploads/{r4['batch']}").json()
    quote_job._tended["at"] = None                      # the next read of the list tends (it does so at most every 30 s)
    c.get("/api/uploads", params={"limit": 1})
    b4 = wait(c, r4["batch"])
    check(f"{k} a batch whose worker died (no sign of life) is taken up again from a read of the Uploads list and finishes with the same counts",
          stuck.get("status") == "working" and b4.get("status") == "completed" and b4.get("records_shown") == "5 | 5" and b4.get("summary_shown") == "1 failed · 4 passed",
          str([stuck.get("status"), b4.get("status"), b4.get("records_shown"), b4.get("summary_shown")]))

    # ---------------------------------------------------------------- an Import a restart stopped (a batch left Ready to import)
    r5, _ = legacy_ready(c, _book(quote_rows(n=5, prefix="MUIS")), name="MU import stopped.xlsx")
    i5 = uploads.id_of(r5.json()["batch"])
    with store.get().tx(write=du.WRITE) as cx:          # an Import going on now: Import and Discard wait
        du.set(cx, i5, step="Importing", alive_at=uploads.now())
    busy_i = c.post(f"/api/uploads/{r5.json()['batch']}/import").status_code
    busy_d = c.post(f"/api/uploads/{r5.json()['batch']}/discard").status_code
    with store.get().tx(write=du.WRITE) as cx:          # the server stopped during it, long ago
        du.set(cx, i5, alive_at=old_ago)
    quote_job._tended["at"] = None
    c.get("/api/uploads", params={"limit": 1})
    with store.get().tx() as cx:
        freed = du.one(cx, i5)["step"]
    imp4 = c.post(f"/api/uploads/{r5.json()['batch']}/import")
    check(f"{k} an Import a restart stopped ('Importing' with no sign of it for 5 minutes) is let go: the batch can be imported again; "
          "one going on now makes Import and Discard wait (409)",
          busy_i == 409 and busy_d == 409 and freed == "" and imp4.status_code == 200 and imp4.json().get("imported") == 4,
          str([busy_i, busy_d, freed, imp4.status_code, str(imp4.json())[:120]]))

    # ---------------------------------------------------------------- held files: at most OPEN_CAP waiting per person
    cap = quote_job.OPEN_CAP
    try:
        quote_job.OPEN_CAP = 0                          # as if this person already had their 20 waiting
        capped = start(c, _book(quote_rows(n=2, prefix="MUCP")), name="MU capped.xlsx", headers={"X-MS-CLIENT-PRINCIPAL-NAME": "cap.person@example.com"})
        nobody = start(c, _book(quote_rows(n=2, prefix="MUCN")), name="MU no one signed in.xlsx")
    finally:
        quote_job.OPEN_CAP = cap
    bn0 = wait(c, nobody.json().get("batch")) if nobody.status_code == 200 else {}
    check(f"{k} a person with {cap} batches waiting for Import cannot check another until they import or discard some (409, said); "
          "with no one signed in (permissions off) there is no cap, which would be everyone's",
          capped.status_code == 409 and "waiting for Import" in capped.json().get("detail", "") and cap == 20
          and nobody.status_code == 200 and bn0.get("status") == "completed", f"{capped.status_code} {capped.text[:160]} {nobody.status_code}")

    # ---------------------------------------------------------------- a late runner, a Discard during Import, one timer
    try:
        quote_job._finish(i4)                            # a second runner, late, on the batch already finished
        late = "wrote"
    except quote_job._Lost:
        late = "stopped"
    with store.get().tx() as cx:
        after4 = du.one(cx, i4)["status"]
    r0, _ = legacy_ready(c, _book(quote_rows(n=2, prefix="MUDM")), name="MU discarded meanwhile.xlsx")
    i0 = uploads.id_of(r0.json()["batch"])
    real_accept = calculator_mod().accept

    def discarded_meanwhile(*a, **kw):
        with store.get().tx(write=du.WRITE) as cx:
            du.set(cx, i0, status="discarded")
        return real_accept(*a, **kw)
    calculator_mod().accept = discarded_meanwhile
    try:
        c.post(f"/api/uploads/{r0.json()['batch']}/import")
    finally:
        calculator_mod().accept = real_accept
    with store.get().tx() as cx:
        after0 = du.one(cx, i0)["status"]
    quote_job.resume_at_start()
    t1 = quote_job._timer_handle["t"]
    quote_job.resume_at_start()
    t2 = quote_job._timer_handle["t"]
    quote_job.stop()
    t2.join(1)
    check(f"{k} a late second runner cannot finish a batch again (nothing added twice); Import never writes over a batch discarded meanwhile; "
          "the timer is one (started again, the earlier one cancelled) and stops at shutdown",
          late == "stopped" and after4 == "completed" and after0 == "discarded" and t1 is not t2 and t1.finished.is_set()
          and t2.finished.is_set() and quote_job._timer_handle["t"] is None, str([late, after4, after0, t1 is not t2, t1.finished.is_set(), t2.finished.is_set()]))

    # ---------------------------------------------------------------- read on drop: never another sheet's template
    from rules import calculator as _calc
    _calc._used_template.v = "another sheet's template"
    fresh = c.post("/api/uploads/quotes/read", files={"file": ("MU fresh.xlsx", _book(quote_rows(n=2, prefix="MUFR")))}).json()
    check(f"{k} read on drop says the template it used for this sheet only (none for the RightPrice template), never one an earlier "
          "sheet on the same thread used", fresh.get("template_used") is None and fresh.get("kind") == "RightPrice template", str(fresh)[:200])

    # ---------------------------------------------------------------- nothing to import; Validation Failed
    nothing = start(c, _book([dict(x, **{"Fabric code": None}) for x in quote_rows(n=2, prefix="MUNO")]), name="MU no codes.xlsx").json()
    bn = wait(c, nothing["batch"])
    no_ppi = wait(c, start(c, _book([dict(x, PPI=None) for x in quote_rows(n=2, prefix="MUNP")]), name="MU no ppi.xlsx").json()["batch"])
    forced = c.post(f"/api/uploads/{no_ppi['batch']}/import")
    # GP, 12 Dec 2026: part I6: a file read whose lines all fail reads "Not added" (the stored status stays completed)
    check(f"{k} answer 43, I6: a file with no line that passes goes to Completed with ⚠, read 'Not added', no Import, '2 lines · 2 not added · "
          "Nothing added' (the review of 12 Dec 2026: never '0 added'; a file of rows not costed too: nothing added, Import refused on the server); its failed rows still download",
          bn.get("status") == "completed" and bn.get("status_words") == "Not added" and bn.get("icon") == "warn" and not bn.get("can_import")
          and bn.get("summary_shown") == "2 failed · 0 passed" and bn.get("words") == "2 lines · 2 not added · Nothing added" and not bn.get("import_words")
          and no_ppi.get("status") == "completed" and no_ppi.get("status_words") == "Not added" and forced.status_code == 409
          and not any(str(x).startswith("MUNP") for x in common.read_log().get("Fabric code", []))
          and c.get(f"/api/uploads/{bn['batch']}/failed-rows").status_code == 200,
          str({x: bn.get(x) for x in ("status", "status_words", "icon", "summary_shown", "words")}) + f" {no_ppi.get('status')} {forced.status_code}")
    log_n = len(common.read_log())
    bad = start(c, b"this is not a workbook", name="MU not excel.xlsx").json()
    bb = wait(c, bad["batch"])
    wrong = _book([{"Colour": "Blue", "Remark": "none"}])
    dropped = c.post("/api/uploads/quotes/read", files={"file": ("MU wrong.xlsx", wrong)}).json()
    bw = wait(c, start(c, wrong, name="MU wrong.xlsx").json()["batch"])
    check(f"{k} H9/answer 45: a file that is not a workbook, and one with wrong columns checked without choosing them, are Validation Failed "
          "with the reason, keeping nothing; dropped, the wrong one asks for its columns (answer 42)",
          bb.get("status") == "failed" and bb.get("status_words") == "Validation Failed" and "Excel" in str(bb.get("error"))
          and bw.get("status") == "failed" and "columns" in str(bw.get("error")) and dropped.get("needs_columns") is True
          and "Colour" in (dropped.get("headings") or []) and len(common.read_log()) == log_n, str([bb.get("error"), bw.get("error"), dropped.get("needs_columns")])[:300])

    # ---------------------------------------------------------------- answer 49: each row keeps its Supplier; the Mill box
    rows49 = quote_rows(n=3, prefix="MUQ49")
    rows49[2]["Supplier"] = None
    b49 = wait(c, start(c, _book(rows49), name="MU q49.xlsx", mill="MU Box Mill").json()["batch"])
    l49 = {x["n"]: x["status_words"] for x in c.get(f"/api/uploads/{b49['batch']}").json()["lines"]}
    nomill = [dict(x, Supplier=None) for x in quote_rows(n=2, prefix="MUNM", no_ppi=0)]
    drop_nm = c.post("/api/uploads/quotes/read", files={"file": ("MU no mill.xlsx", _book(nomill))}).json()
    bnm = wait(c, start(c, _book(nomill), name="MU no mill.xlsx", mill="MU Box Mill", plant="F011", freight_included=1).json()["batch"])
    kept = common.read_log()
    nm = kept[kept["Fabric code"].astype(str).str.startswith("MUNM")]
    import data_calculator as dc
    with store.get().tx() as cx:
        ups = dc.uploads(cx)
    lane = [u for u in ups if u["filename"] == "MU no mill.xlsx"]
    check(f"{k} answer 49, I2-I3: in a file that names mills a row with no Supplier is 'Not added: Supplier missing'; a file naming none is "
          "filled from the Mill box (read on drop shows Mill) and its lines added at once; with Freight included ticked the upload's Mill and "
          "Plant give the lane",
          l49.get(3) == "Not added: Supplier missing" and l49.get(1) == "Added" and bnm.get("status_words") == "Added" and drop_nm.get("show_mill") is True and drop_nm.get("names_mill") is False
          and len(nm) == 2 and set(nm["Supplier"]) == {"MU Box Mill"} and lane and lane[-1]["lane_from_upload"] and lane[-1]["plant"] == "F011"
          and lane[-1]["freight_included"], str([l49, drop_nm.get("show_mill"), list(nm.get("Supplier", [])), lane[-1:]])[:300])
    tpl = c.get("/api/calculator/template")
    from openpyxl import load_workbook
    words = " ".join(str(x) for x in load_workbook(io.BytesIO(tpl.content))["Read me"].iter_rows(values_only=True) for x in x if x)
    check(f"{k} H2: the template's Read me says prices are taken without freight and GST unless ticked; Bulk upload's ticks start unticked "
          "(a form without them reads unticked) while TERMS_DEFAULT is unchanged",
          "without freight and without GST unless" in words and quote_job.form_payload({})["freight_included"] == "0"
          and __import__("rules.calculator", fromlist=["x"]).TERMS_DEFAULT["freight_included"] is True, words[-200:])

    # ---------------------------------------------------------------- every other upload point makes its row
    rows_ = _log_rows(c)["rows"]
    objs = {}
    for x in rows_:
        objs.setdefault(x["object"], []).append(x)
    for _ in range(300):        # the purchase file's and the library's jobs (stage 2's and the library's parts) finished
        if all(x["status"] not in ("queued", "working") for o in ("Purchase file", "Fab library") for x in objs.get(o, [])):
            break
        time.sleep(1)
        objs = {}
        for x in _log_rows(c)["rows"]:
            objs.setdefault(x["object"], []).append(x)
    pf, fl = objs.get("Purchase file") or [], objs.get("Fab library") or []
    check(f"{k} H12: a purchase file and a Fab library upload each made a row, followed from their own jobs (Completed, lines counted)",
          pf and fl and any(x["status"] == "completed" and (x["lines_total"] or 0) > 0 and x["passed"] is not None for x in pf)
          and any(x["status"] == "completed" and (x["lines_total"] or 0) > 0 for x in fl), str([(x["batch"], x["status"], x["records_shown"]) for x in pf + fl][:6]))
    n0 = len(_log_rows(c)["rows"])
    fab = c.post("/api/list/upload", files={"file": ("MU list.xlsx", _book(quote_rows(n=2, prefix="MUFL")))})
    tmpl = c.post("/api/bulk", files={"file": ("MU template.xlsx", c.get("/api/template").content)})
    fx = c.post("/api/fx-rates/import", files={"file": ("MU rates.csv", b"month,currency\n2026-01,USD\n")})
    fr = c.post("/api/freight-rates/upload", files={"file": ("MU freight.xlsx", _book([{"Nothing": 1}]))})
    new = {x["filename"]: x for x in _log_rows(c)["rows"][:8]}
    check(f"{k} each other upload point makes one row: the Fabric list's upload one (not a second for the quotes it keeps through), Cost "
          "template (keeps nothing), and Validation Failed rows for a wrong exchange-rate table and freight template, with the reason",
          fab.status_code == 200 and tmpl.status_code == 200 and fx.status_code == 400 and fr.status_code == 400
          and len(_log_rows(c)["rows"]) == n0 + 4 and new.get("MU list.xlsx", {}).get("object") == "Fabric list"
          and new["MU list.xlsx"]["status"] == "completed" and new.get("MU template.xlsx", {}).get("object") == "Cost template"
          and new.get("MU rates.csv", {}).get("status") == "failed" and new.get("MU freight.xlsx", {}).get("status") == "failed"
          and "missing" in str(new.get("MU freight.xlsx", {}).get("error")), str({f: (x["object"], x["status"]) for f, x in new.items()}))

    # ---------------------------------------------------------------- Claude: the person's, the fixed key's admins only
    from rules import calculator
    person = {"kind": "person", "name": "Bea Upload via Claude", "email": "bea.upload@example.com", "role": "Buyer",
              "allowed": frozenset(access.DEFAULTS["Buyer"]), "shown": "Bea Upload"}
    mark = access.assistant_as(person)
    try:
        calculator.accept("MU claude.xlsx", _book(quote_rows(n=2, prefix="MUCL", no_ppi=0)), {}, who="Bea Upload via Claude")
    finally:
        access.assistant_reset(mark)
    mark = access.assistant_as(access.TOKEN_CALLER)
    try:
        calculator.accept("MU token.xlsx", _book(quote_rows(n=2, prefix="MUTK", no_ppi=0)), {}, who="AI assistant")
    finally:
        access.assistant_reset(mark)
    with store.get().tx() as cx:
        rows_now = du.rows(cx)
    allr = {r["filename"]: r for r in rows_now}
    cl, tk = allr.get("MU claude.xlsx"), allr.get("MU token.xlsx")
    mark = access.assistant_as(access.TOKEN_CALLER)
    try:
        calculator.accept("MU claude none.xlsx", _book(quote_rows(n=2, prefix="MUCZ", no_ppi=0, no_code=1)), {}, who="AI assistant")
        quote_job.keep_passed("MU claude passed.xlsx", _book(quote_rows(n=2, prefix="MUCK", no_code=0)), {}, who="AI assistant")
    finally:
        access.assistant_reset(mark)
    with store.get().tx() as cx:
        rows_now = du.rows(cx)                          # (the H10 check below counts every row there is now)
        logged = {r["filename"]: r for r in rows_now}
    one_cl = uploads.batch(cl["id"]) if cl else {}
    one_cz = uploads.batch(logged["MU claude none.xlsx"]["id"]) if "MU claude none.xlsx" in logged else {}
    one_ck = uploads.batch(logged["MU claude passed.xlsx"]["id"]) if "MU claude passed.xlsx" in logged else {}
    ck_words = [x["status_words"] for x in one_ck.get("lines") or []]
    # GP, 12 Dec 2026: part I3: a line not added says why in plain words, as Bulk upload's
    check(f"{k} a batch Claude's quote upload logged (kept at once) never says 'No row passed the check' or 'Nothing new to import'; a row it "
          "did not keep reads 'Not added: why' in plain words, as Bulk upload's",
          one_cl.get("no_import_words") is None and one_cz.get("no_import_words") is None and one_ck.get("no_import_words") is None
          and [x["status_words"] for x in one_cz.get("lines") or []] == ["Not added: Fabric code missing"]
          and ck_words == ["Not added: PPI missing"], str([one_cl.get("no_import_words"), one_cz.get("lines"), ck_words])[:300])
    check(f"{k} answer 47: Claude's quote upload goes straight to Completed; through Claude's sign-in it is the person's, through the fixed key "
          "nobody's (admins only)", cl and cl["status"] == "completed" and cl["owner_email"] == "bea.upload@example.com"
          and cl["uploaded_by"] == "Bea Upload via Claude" and cl["passed"] == 2 and tk and tk["owner_email"] == "" and tk["uploaded_by"] == "AI assistant",
          str([(x or {}).get(f) for x in (cl, tk) for f in ("status", "owner_email", "uploaded_by", "passed")]))

    # ---------------------------------------------------------------- H10: each person their own, an admin everyone's
    os.environ["RIGHTPRICE_ADMINS"] = "gp@example.com"
    try:
        c.post("/api/users/add", json={"email": "bea.upload@example.com", "name": "Bea Upload", "role": "Buyer"}, headers=gp_h)
        bh = {"X-MS-CLIENT-PRINCIPAL-NAME": "bea.upload@example.com"}
        rb, bb_ = legacy_ready(c, _book(quote_rows(n=2, prefix="MUBB")), name="MU bea.xlsx", headers=bh)       # I8: left Ready to import
        bea = _log_rows(c, headers=bh)
        gp = _log_rows(c, headers=gp_h)
        other = c.get(f"/api/uploads/{bid}", headers=bh)
        ring = c.get("/api/uploads/working", headers=bh).json()
        imp_b = c.post(f"/api/uploads/{bb_.get('batch')}/import", headers=bh)
        rb2, bb2 = legacy_ready(c, _book(quote_rows(n=2, prefix="MUBA")), name="MU bea admin.xlsx", headers=bh)
        from rules import calculator as _calc
        real_accept, seen_accept = _calc.accept, {}

        def watching(*a, **kw):
            seen_accept.update(who=a[3] if len(a) > 3 else kw.get("who"), template_by=kw.get("template_by"))
            return real_accept(*a, **kw)
        _calc.accept = watching
        try:
            imp_gp = c.post(f"/api/uploads/{bb2.get('batch')}/import", headers=gp_h)
        finally:
            _calc.accept = real_accept
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
    check(f"{k} H10: a Buyer sees only their own rows (their screen upload and their upload through Claude); an admin sees everyone's, the "
          "fixed key's too; another's batch is not found for the Buyer; the Buyer imports their own",
          rb.status_code == 200 and {x["filename"] for x in bea["rows"]} == {"MU bea.xlsx", "MU claude.xlsx"} and bea["all"] == 2 and not bea["sees_all"]
          and gp["sees_all"] and gp["all"] == len(rows_now) + 1 and other.status_code == 404 and ring == {"working": False, "count": 0}
          and imp_b.status_code == 200, str([rb.status_code, sorted(x["filename"] for x in bea["rows"]), gp.get("all"), len(rows_now), other.status_code, imp_b.status_code]))
    import data_calculator as _dc
    with store.get().tx() as cx:
        own_ba = {q: o for q, o in _dc.owners(cx).items()}
    ba_ids = [str(i) for i, code in zip(common.read_log()["Id"], common.read_log()["Fabric code"]) if str(code).startswith("MUBA")]
    check(f"{k} an admin importing a Buyer's batch: kept as the admin's Import, read with (and its columns kept under) the Buyer's template; "
          "Q6a: its lines are the Buyer's own",
          imp_gp.status_code == 200 and seen_accept.get("template_by") == "bea.upload@example.com" and seen_accept.get("who") == "gp@example.com"
          and ba_ids and all(own_ba.get(i) == "bea.upload@example.com" for i in ba_ids), str([imp_gp.status_code, seen_accept, [own_ba.get(i) for i in ba_ids]]))

    # ---------------------------------------------------------------- the list: search, filters, sort, paging
    every = _log_rows(c)
    p1 = c.get("/api/uploads", params={"limit": 2, "offset": 0}).json()
    p2 = c.get("/api/uploads", params={"limit": 2, "offset": 2}).json()
    last = c.get("/api/uploads", params={"limit": 2, "offset": every["all"] - 1}).json()
    ids = [x["id"] for x in every["rows"]]
    check(f"{k} paging with a page of 2: each page the next rows of the same order (Imported On, newest first), 'Showing X of Y' counts",
          [x["id"] for x in p1["rows"]] == ids[:2] and [x["id"] for x in p2["rows"]] == ids[2:4] and len(last["rows"]) == 1
          and p1["total"] == every["all"] and ids == sorted(ids, reverse=True), str([ids[:4], [x["id"] for x in p1["rows"] + p2["rows"]]]))
    like = c.get("/api/uploads", params={"q": "MU q49"}).json()
    exact = c.get("/api/uploads", params={"q": bid, "match": "exact"}).json()
    byobj = c.get("/api/uploads", params={"object": "Fabric list"}).json()
    bystat = c.get("/api/uploads", params={"status": "Validation Failed\nDiscarded"}).json()
    asc = c.get("/api/uploads", params={"sort": "batch", "dir": "asc", "limit": 3}).json()
    check(f"{k} search by ID or name (like as typed, exact on Enter), filters Object and Status (several values), sort",
          [x["filename"] for x in like["rows"]] == ["MU q49.xlsx"] and [x["batch"] for x in exact["rows"]] == [bid]
          and byobj["rows"] and all(x["object"] == "Fabric list" for x in byobj["rows"])
          and bystat["rows"] and {x["status"] for x in bystat["rows"]} <= {"failed", "discarded"} and {x["status"] for x in bystat["rows"]} == {"failed", "discarded"}
          and [x["id"] for x in asc["rows"]] == sorted(ids)[:3] and c.get("/api/uploads", params={"sort": "nope"}).status_code == 400,
          str([len(like["rows"]), len(exact["rows"]), len(byobj["rows"]), len(bystat["rows"])]))
    check(f"{k} no rate changed: Qlty-1 is still Rs {qlty:.2f}, as Create cost gave it before", abs(c.post("/api/cost", json=__import__("masters").EXAMPLE_ROW).json()["total_per_m"] - qlty) < 0.001)


def assistant(call, check, tag):
    """The AI assistant's read-only tools for the Uploads page: uploads_log and upload_batch (the fixed key sees every row)."""
    from rules import uploads
    if not (call("uploads_log", limit=1).get("rows") or []):
        uploads.finished("Cost template", "MU check template.xlsx", "check", total=0, saved=True)
    got = call("uploads_log", limit=3)
    rows = got.get("rows") or []
    one = call("upload_batch", batch=rows[0]["batch"]) if rows else {}
    check(tag + "uploads_log lists the batches (the fixed key sees everyone's) and upload_batch gives one line by line",
          "all" in got and got.get("sees_all") is True and rows and one.get("batch") == rows[0]["batch"], str(got)[:200])
    import base64
    from rules import common
    two = base64.b64encode(_book(quote_rows(n=2, prefix="MUAIP", no_code=0))).decode()
    cu = call("calculator_upload", file_base64=two, file_name="MU ai passed only.xlsx")
    kept = {str(x) for x in common.read_log().get("Fabric code", [])}
    ni = cu.get("not_imported") or []
    check(tag + "calculator_upload keeps only the rows that pass, as Bulk upload (10 Dec 2026; part I): the row without PPI is not added and "
                "is named with why in plain words", cu.get("added") == 1 and "MUAIP001" in kept and "MUAIP002" not in kept
          and [x.get("code") for x in ni] == ["MUAIP002"] and ni[0].get("why") == "Not added: PPI missing", str(cu)[:300])
    from rules import calculator
    import pandas as pd
    mill_reason = _book([dict(r, Reason="their own note") for r in quote_rows(n=1, prefix="MURS", no_code=0)],
                        columns=["Reason"] + list(quote_rows(n=1)[0].keys()))
    ours = _book([dict(r, Reason="Not costed: x") for r in quote_rows(n=1, prefix="MURO", no_code=0)])
    calculator.forget_book()
    kept_mill = list(calculator.open_book(mill_reason).values())[0].columns
    calculator.forget_book()
    kept_ours = list(calculator.open_book(ours).values())[0].columns
    calculator.forget_book()
    check(tag + "a Reason column is set aside on reading only when it is the sheet's last column (the failed rows' download); a mill's own "
                "Reason column elsewhere stays", "Reason" in list(kept_mill) and "Reason" not in list(kept_ours) and isinstance(kept_ours, pd.Index),
          f"{list(kept_mill)[:3]} {list(kept_ours)[-3:]}")
    return rows[0]["batch"] if rows else "U-0001"
