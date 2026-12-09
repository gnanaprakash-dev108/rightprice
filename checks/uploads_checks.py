"""IA v3 part H's server checks (BE-Uploads, DB-Uploads; GP, 9 Dec 2026): the Uploads page's log and Bulk upload's quote file
costed line by line in the background, on made-up files only. Called by check_server.py's part "uploads" with one line,
after stage 2's and the Fab library's parts (their uploads must each have made a row).

H12: a made-up 120-line quote file goes In Progress and counts to 120 | 120 while another page is asked; a line without PPI
is "Not costed: why", a line without a fabric code "Left out: no fabric code"; Summary 2 | 118; Ready to import; Import
119 rows; Completed; the Qlty-1 line costs 177.16 as Create cost does; a wrong file is Validation Failed and keeps nothing;
a job stopped halfway goes on after a restart to the same counts; a Buyer sees only their own rows; a purchase file and a
Fab library upload each made a row. Paging is proved with a page of 2."""
import io
import os
import time

QLTY1 = 177.16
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


def _log_rows(c, headers=None, **params):
    return c.get("/api/uploads", params=dict({"limit": 500}, **params), headers=headers).json()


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
    check(f"{k} H12: Summary 2 | 118; Ready to import; Import 119 rows; nothing is kept until Import",
          b.get("status") == "ready" and b.get("summary_shown") == "2 | 118" and b.get("importable") == 119 and b.get("import_words") == "Import 119 rows"
          and b.get("nothing_kept") == "Nothing is kept until you import." and b.get("icon") == "waiting" and len(common.read_log()) == log_before,
          str({x: b.get(x) for x in ("status", "summary_shown", "importable", "import_words")}))
    check(f"{k} H12: the line without PPI is 'Not costed: <why>', the one without a fabric code 'Left out: no fabric code'; the words "
          "over the lines count them", lines[2]["status_words"].startswith("Not costed: ") and len(lines[2]["status_words"]) > len("Not costed: ")
          and lines[17]["status_words"] == "Left out: no fabric code" and lines[17]["fabric"] == ""
          and b.get("words") == "120 of 120 lines · 118 costed · 1 not costed · 1 left out", f"{lines[2]['status_words']} | {lines[17]['status_words']} | {b.get('words')}")
    check(f"{k} H12: each costed line equals Create cost for the same fabric (Qlty-1 = {QLTY1} on the made-up master)",
          all(abs((lines[n]["should"] or 0) - qlty) < 0.011 for n in lines if lines[n]["status"] == "costed") and abs(lines[1]["should"] - qlty) < 0.011
          and abs(qlty - QLTY1) < 0.011 and lines[1]["line"] == 2, f"line 1 {lines[1]['should']} Create cost {qlty}")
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
        r2 = start(c, data, name="MU quotes again.xlsx").json()
        i2 = uploads.id_of(r2["batch"])
        quote_job._line_result = halfway
        quote_job.run(i2)
    finally:
        quote_job._line_result, quote_job._kick = real, kick
    mid = c.get(f"/api/uploads/{r2['batch']}").json()
    with store.get().tx(write=du.WRITE) as cx:          # as a process that died: its runner gone, no sign of life for long
        du.set(cx, i2, alive_at="2026-01-01T00:00:00+00:00", runner="nowhere:1")
    quote_job.resume()
    b2 = wait(c, r2["batch"])
    lines2 = {x["n"]: x for x in c.get(f"/api/uploads/{r2['batch']}", params={"limit": 500}).json()["lines"]}
    check(f"{k} H12: a job stopped halfway (50 of 120 lines) goes on after a restart from the next line and ends with the same counts and lines",
          mid.get("status") == "working" and mid.get("lines_done") == 50 and b2.get("status") == "ready" and b2.get("records_shown") == "120 | 120"
          and b2.get("summary_shown") == "2 | 118" and b2.get("importable") == 119
          and all((lines2[n]["status"], lines2[n]["should"]) == (lines[n]["status"], lines[n]["should"]) for n in lines),
          str({"mid": mid.get("lines_done"), "end": b2.get("records_shown"), "summary": b2.get("summary_shown")}))

    # ---------------------------------------------------------------- Import
    imp = c.post(f"/api/uploads/{bid}/import")
    after = c.get(f"/api/uploads/{bid}").json()
    kept = common.read_log()
    mine = kept[kept["Fabric code"].astype(str).str.startswith("MUUP")] if "Fabric code" in kept.columns else kept.iloc[0:0]
    check(f"{k} H8: Import is today's upload of the held file: 119 rows added; the batch is Completed, 'Imported: 119 added', its file let go",
          imp.status_code == 200 and imp.json().get("imported") == 119 and after.get("status") == "completed" and after.get("imported_words") == "Imported: 119 added"
          and len(kept) == log_before + 119 and len(mine) == 119 and not after.get("can_import"), f"{imp.status_code} {str(imp.json())[:200]} {after.get('status')}")
    again = c.post(f"/api/uploads/{bid}/import")
    check(f"{k} a batch imported once cannot be imported again (409)", again.status_code == 409, str(again.status_code))
    rc = server._ready_costs(c, until=lambda d: any(x.get("code") == "MUUP001" for x in d["rows"]))
    q1 = [x for x in rc.get("rows", []) if x.get("code") == "MUUP001"]
    check(f"{k} Right cost shows the imported rows costed as today (MUUP001 = Qlty-1's should-cost)",
          q1 and abs((q1[0].get("should") or 0) - qlty) < 0.011, str(q1[:1])[:200])
    # the restarted batch: discarded; another, expired
    dis = c.post(f"/api/uploads/{r2['batch']}/discard")
    check(f"{k} Discard: the batch is Discarded, its file let go, nothing kept", dis.status_code == 200 and dis.json().get("status") == "discarded"
          and len(common.read_log()) == log_before + 119, str(dis.json())[:200])
    r3 = start(c, _book(quote_rows(n=3, prefix="MUEX")), name="MU expiring.xlsx").json()
    b3 = wait(c, r3["batch"])
    with store.get().tx(write=du.WRITE) as cx:
        du.set(cx, uploads.id_of(r3["batch"]), held_until="2026-01-01T00:00:00+00:00")
    shown3 = c.get(f"/api/uploads/{r3['batch']}").json()
    imp3 = c.post(f"/api/uploads/{r3['batch']}/import")
    with store.get().tx() as cx:
        gone = du.file(cx, uploads.id_of(r3["batch"])) is None
    check(f"{k} answer 43: a batch not imported in 30 days is Expired: no Import, its file let go",
          b3.get("status") == "ready" and shown3.get("status") == "expired" and not shown3.get("can_import") and imp3.status_code == 409 and gone,
          str([b3.get("status"), shown3.get("status"), imp3.status_code, gone]))

    # ---------------------------------------------------------------- nothing to import; Validation Failed
    nothing = start(c, _book([dict(x, **{"Fabric code": None}) for x in quote_rows(n=2, prefix="MUNO")]), name="MU no codes.xlsx").json()
    bn = wait(c, nothing["batch"])
    check(f"{k} answer 43: a file with nothing to import goes to Completed with ⚠, no Import",
          bn.get("status") == "completed" and bn.get("icon") == "warn" and not bn.get("can_import") and bn.get("summary_shown") == "2 | 0",
          str({x: bn.get(x) for x in ("status", "icon", "summary_shown")}))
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
    nomill = [dict(x, Supplier=None) for x in quote_rows(n=2, prefix="MUNM")]
    drop_nm = c.post("/api/uploads/quotes/read", files={"file": ("MU no mill.xlsx", _book(nomill))}).json()
    bnm = wait(c, start(c, _book(nomill), name="MU no mill.xlsx", mill="MU Box Mill", plant="F011", freight_included=1).json()["batch"])
    c.post(f"/api/uploads/{bnm['batch']}/import")
    kept = common.read_log()
    nm = kept[kept["Fabric code"].astype(str).str.startswith("MUNM")]
    import data_calculator as dc
    with store.get().tx() as cx:
        ups = dc.uploads(cx)
    lane = [u for u in ups if u["filename"] == "MU no mill.xlsx"]
    check(f"{k} answer 49: in a file that names mills a row with no Supplier is 'Left out: no mill'; a file naming none is filled from the Mill "
          "box (read on drop shows Mill); with Freight included ticked the upload's Mill and Plant give the lane",
          l49.get(3) == "Left out: no mill" and l49.get(1) == "Costed" and drop_nm.get("show_mill") is True and drop_nm.get("names_mill") is False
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
    check(f"{k} answer 47: Claude's quote upload goes straight to Completed; through Claude's sign-in it is the person's, through the fixed key "
          "nobody's (admins only)", cl and cl["status"] == "completed" and cl["owner_email"] == "bea.upload@example.com"
          and cl["uploaded_by"] == "Bea Upload via Claude" and cl["passed"] == 2 and tk and tk["owner_email"] == "" and tk["uploaded_by"] == "AI assistant",
          str([(x or {}).get(f) for x in (cl, tk) for f in ("status", "owner_email", "uploaded_by", "passed")]))

    # ---------------------------------------------------------------- H10: each person their own, an admin everyone's
    os.environ["RIGHTPRICE_ADMINS"] = "gp@example.com"
    try:
        c.post("/api/users/add", json={"email": "bea.upload@example.com", "name": "Bea Upload", "role": "Buyer"}, headers=gp_h)
        bh = {"X-MS-CLIENT-PRINCIPAL-NAME": "bea.upload@example.com"}
        rb = start(c, _book(quote_rows(n=2, prefix="MUBB")), name="MU bea.xlsx", headers=bh)
        bb_ = wait(c, rb.json().get("batch"), headers=bh) if rb.status_code == 200 else {}
        bea = _log_rows(c, headers=bh)
        gp = _log_rows(c, headers=gp_h)
        other = c.get(f"/api/uploads/{bid}", headers=bh)
        ring = c.get("/api/uploads/working", headers=bh).json()
        imp_b = c.post(f"/api/uploads/{bb_.get('batch')}/import", headers=bh)
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
    check(f"{k} H10: a Buyer sees only their own rows (their screen upload and their upload through Claude); an admin sees everyone's, the "
          "fixed key's too; another's batch is not found for the Buyer; the Buyer imports their own",
          rb.status_code == 200 and {x["filename"] for x in bea["rows"]} == {"MU bea.xlsx", "MU claude.xlsx"} and bea["all"] == 2 and not bea["sees_all"]
          and gp["sees_all"] and gp["all"] == len(rows_now) + 1 and other.status_code == 404 and ring == {"working": False, "count": 0}
          and imp_b.status_code == 200, str([rb.status_code, sorted(x["filename"] for x in bea["rows"]), gp.get("all"), len(rows_now), other.status_code, imp_b.status_code]))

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
    check(f"{k} no rate changed: Qlty-1 is still {QLTY1} on the made-up master", abs(c.post("/api/cost", json=__import__("masters").EXAMPLE_ROW).json()["total_per_m"] - qlty) < 0.001)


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
    return rows[0]["batch"] if rows else "U-0001"
