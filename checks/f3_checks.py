"""check_server.py's part "f3" (part F3, one table tool on every big list, GP 4 Dec 2026): the lists' addresses as the shared
table asks them (a page: offset and limit; the search; sorted on the server; the page's filter), and every download "as
shown": the rows as filtered and sorted (all of them, not the page loaded), the columns chosen in their order, CSV and
Excel; a text starting like a formula never run; each download refused for a role without its page. Run inside
check_server.py's suite (TAGS.unit("f3")) on the made-up purchases stage 2 loads, through its TestClient `c`.

Every mill and fabric here is made up (checks/fixtures/made_up.py, and the quote added and taken out again here)."""
import csv
import io
import os
import time

GP = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}
VIEWER = {"X-MS-CLIENT-PRINCIPAL-NAME": "f3-viewer@example.com"}      # a made-up Viewer, its role's pages unticked for a moment
EVIL = "=HYPERLINK(\"http://example.com\",\"Made Up Mill\")"            # a made-up mill name written like a formula


def _roles_on(fn):
    keep = os.environ.get("RIGHTPRICE_ADMINS")
    os.environ["RIGHTPRICE_ADMINS"] = "gp@example.com"
    try:
        return fn()
    finally:
        if keep is None:
            os.environ.pop("RIGHTPRICE_ADMINS", None)
        else:
            os.environ["RIGHTPRICE_ADMINS"] = keep


def _csv(resp):
    return list(csv.reader(io.StringIO(resp.content.decode("utf-8-sig"))))


def _xlsx(resp):
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    ws = wb.worksheets[0]
    return [[c.value for c in row] for row in ws.iter_rows()], ws


def _num(v):
    return None if v in (None, "") else float(v)


def run(c, check, server):
    from rules import fab_groups, supplier, table_tool
    k = "F3 table tool:"

    # ---------------------------------------------------------------- the Supplier list
    whole = c.get("/api/suppliers").json()
    listed = [x for x in whole["suppliers"] if x.get("bought") or x.get("quoted")]
    by_name = c.get("/api/suppliers", params={"sort": "name", "dir": "asc", "limit": 2}).json()
    rest = c.get("/api/suppliers", params={"sort": "name", "dir": "asc", "offset": 2, "limit": 500}).json()
    names = [x["name"] for x in by_name["suppliers"] + rest["suppliers"]]
    check(f"{k} GET /api/suppliers without the table's words is as before; with them a page sorted on the server (by name, "
          "a page of 2 then the rest), with the count of every mill listed",
          whole == supplier.suppliers() and by_name["total"] == len(listed) == rest["total"] and len(by_name["suppliers"]) == min(2, len(listed))
          and names == [x["name"] for x in table_tool.ordered(listed, table_tool.SUPPLIER_COLS["name"], False)] and len(listed) >= 3,
          f"{by_name.get('total')} of {len(listed)}: {names[:5]}")
    gap_desc = c.get("/api/suppliers", params={"sort": "gap", "dir": "desc", "limit": 500}).json()["suppliers"]
    gaps = [x["gap"] for x in gap_desc]
    have = [g for g in gaps if g is not None]
    check(f"{k} the Supplier list sorted by the average gap, largest first, a mill with no gap last",
          have == sorted(have, reverse=True) and gaps == have + [None] * (len(gaps) - len(have)), str(gaps[:8]))
    against = {a: c.get("/api/suppliers", params={"against": a, "limit": 500}).json() for a in table_tool.AGAINST}
    check(f"{k} the Supplier list's filter: where the gap sits against the mill's own band (above, inside, below), each mill once",
          all(all(x["against"] == a for x in d["suppliers"]) and d["total"] == sum(1 for x in listed if x.get("against") == a) for a, d in against.items())
          and sum(d["total"] for d in against.values()) == sum(1 for x in listed if x.get("against") in table_tool.AGAINST)
          and c.get("/api/suppliers", params={"against": "sideways"}).status_code == 400 and c.get("/api/suppliers", params={"sort": "nonsense"}).status_code == 400,
          str({a: d["total"] for a, d in against.items()}))
    word = listed[0]["name"].split()[-1]
    p = {"q": word, "sort": "paid", "dir": "asc", "cols": "name,paid,gap,bought"}
    shown = c.get("/api/suppliers", params=dict(p, limit=500)).json()
    got = _csv(c.get("/api/suppliers/download", params=dict(p, fmt="csv")))
    rows_x, _ = _xlsx(c.get("/api/suppliers/download", params=dict(p, fmt="xlsx")))
    want = [[x["name"], x["paid"], x["gap"], x["bought"]] for x in shown["suppliers"]]
    check(f"{k} the Supplier list's download is the list as shown: searched ({word!r}) and sorted (paid, lowest first) as on the page, "
          "every matching mill, the four columns chosen in their order; CSV and Excel alike",
          got[0] == ["Supplier (opens its page)", "Paid Rs/m, on those metres", "Average gap %", "Fabrics bought"] and rows_x[0] == got[0]
          and [[r[0], _num(r[1]), _num(r[2]), int(r[3])] for r in got[1:]] == [[a, _num(b), _num(c_), d] for a, b, c_, d in want]
          and [[r[0], r[1], r[2], r[3]] for r in rows_x[1:]] == want and shown["total"] == len(want) >= 1, f"{got[:3]} {want[:2]}")

    # ---------------------------------------------------------------- the Fab groups
    groups = fab_groups.listing()["groups"]
    page1 = c.get("/api/groups", params={"limit": 3}).json()
    every = c.get("/api/groups", params={"limit": 500}).json()["groups"]
    check(f"{k} GET /api/groups as the table asks: a page of 3, the most bought first, then by code (as the list was), with the count",
          page1["total"] == len(groups) and [g["code"] for g in page1["groups"]] == [g["code"] for g in every[:3]]
          and [g["purchases"] for g in every] == sorted((g["purchases"] for g in groups), reverse=True) and c.get("/api/groups").json()["groups"] == groups,
          str([(g["code"], g["purchases"]) for g in page1["groups"]]))
    q = groups[0]["name"].split(" · ")[-1].split()[0] if groups else "x"
    found = c.get("/api/groups", params={"q": q, "sort": "median", "dir": "asc", "limit": 500}).json()
    want_codes = [g["code"] for g in table_tool.ordered([g for g in groups if table_tool.group_matches(g, q)], table_tool.GROUP_COLS["median"], False)]
    recent = c.get("/api/groups", params={"recent": "no", "limit": 500}).json()
    check(f"{k} the Fab groups searched ({q!r}, every word anywhere in the code or the construction, as the page's own search) and sorted by "
          "the median on the server; the filter \"bought in the last 12 months\": no keeps only those without a median",
          [g["code"] for g in found["groups"]] == want_codes and found["total"] == len(want_codes) >= 1
          and all(g["median"] is None for g in recent["groups"]) and recent["total"] == sum(1 for g in groups if g["median"] is None),
          f"{[g['code'] for g in found['groups']][:5]} {want_codes[:5]}")
    gp = {"q": q, "sort": "median", "dir": "asc", "cols": "median,code,name"}
    gx, ws = _xlsx(c.get("/api/groups/download", params=dict(gp, fmt="xlsx")))
    gc = _csv(c.get("/api/groups/download", params=dict(gp, fmt="csv")))
    check(f"{k} the Fab groups' download as shown: the columns in the order chosen (Median first), the groups searched and sorted as on the page, "
          "all of them; CSV and Excel alike",
          gx[0] == ["Median Rs/m, last 12 months", "Fab group", "Construction"] == gc[0] and [r[1] for r in gx[1:]] == want_codes == [r[1] for r in gc[1:]]
          and ws.max_row == len(want_codes) + 1, f"{gx[:2]}")

    # ---------------------------------------------------------------- the Fab library
    lib = c.get("/api/fab-library/search", params={"limit": 4}).json()
    lib2 = c.get("/api/fab-library/search", params={"limit": 4, "offset": 4}).json()
    by_code = c.get("/api/fab-library/search", params={"limit": 500, "sort": "code", "dir": "asc"}).json()
    codes = [r["code"] for r in by_code["results"]]
    bought = c.get("/api/fab-library/search", params={"limit": 500, "bought": "yes"}).json()
    check(f"{k} the Fab library lists every code with nothing typed, in pages (offset), the bought codes first; sorted by code on the "
          "server; the filter Bought keeps the codes bought",
          lib["total"] == lib["codes"] == by_code["total"] and len(lib["results"]) == 4 and not {r["code"] for r in lib["results"]} & {r["code"] for r in lib2["results"]}
          and codes == sorted(codes) and all(r["bought"] for r in bought["results"]) and 0 < bought["total"] < lib["total"]
          and all(r["bought"] for r in lib["results"]), f"{lib.get('total')} {codes[:4]} bought {bought.get('total')}")
    # whether a code is bought is asked afresh (never kept): a code's lines moved to another code, or removed by a newer
    # file, show in the Bought filter at once; put back, at once again (the second cold review of F3-A)
    import data_purchases as dp
    from rules import fab_groups
    st = fab_groups.need_db()
    in_bought = lambda code: code in {r["code"] for r in c.get("/api/fab-library/search", params={"limit": 500, "bought": "yes", "sort": "code"}).json()["results"]}
    with st.tx() as cur:
        a_code, a_fid = cur.one("SELECT f.code, f.id FROM fabric f JOIN fab_code x ON x.code = f.code WHERE EXISTS (SELECT 1 FROM purchase_line l WHERE l.fabric_id = f.id "
                                "AND l.removed_upload_id IS NULL) ORDER BY f.code LIMIT 1")
        b_row = cur.one("SELECT f.code, f.id FROM fabric f JOIN fab_code x ON x.code = f.code WHERE NOT EXISTS (SELECT 1 FROM purchase_line l WHERE l.fabric_id = f.id "
                        "AND l.removed_upload_id IS NULL) ORDER BY f.code LIMIT 1")
        live = [r[0] for r in cur.all("SELECT id FROM purchase_line WHERE fabric_id = %s AND removed_upload_id IS NULL", [a_fid])]
        upload = cur.one("SELECT max(id) FROM upload")[0]
    before = [in_bought(a_code), in_bought(b_row[0]) if b_row else None]
    try:
        with st.tx(write=dp.KIND) as cur:          # the purchases' writer lock and version, as any change of them
            cur.run(f"UPDATE purchase_line SET removed_upload_id = %s WHERE id IN ({','.join(['%s'] * len(live))})", [upload] + live)
        removed = in_bought(a_code)
        moved = None
        with st.tx(write=dp.KIND) as cur:          # the purchases' writer lock and version, as any change of them
            cur.run(f"UPDATE purchase_line SET removed_upload_id = NULL WHERE id IN ({','.join(['%s'] * len(live))})", live)
            if b_row:
                cur.run(f"UPDATE purchase_line SET fabric_id = %s WHERE id IN ({','.join(['%s'] * len(live))})", [b_row[1]] + live)
        if b_row:
            moved = [in_bought(a_code), in_bought(b_row[0])]
    finally:
        with st.tx(write=dp.KIND) as cur:          # the purchases' writer lock and version, as any change of them
            cur.run(f"UPDATE purchase_line SET fabric_id = %s, removed_upload_id = NULL WHERE id IN ({','.join(['%s'] * len(live))})", [a_fid] + live)
    after = in_bought(a_code)
    check(f"{k} the Fab library's Bought filter follows the purchase lines at once: a code's lines removed by a newer file, it is not bought; "
          "its lines moved to another code, that code is bought and it is not; put back, bought again",
          live and before[0] and removed is False and after and (moved is None or (before[1] is False and moved == [False, True])),
          f"{a_code} before {before} removed {removed} moved {moved} after {after}")
    one = by_code["results"][0]["code"]
    hit = c.get("/api/fab-library/search", params={"q": one.lower(), "limit": 50}).json()
    check(f"{k} the Fab library's search still puts the code typed first (in small letters too)",
          hit["results"] and hit["results"][0]["code"] == one and hit["total"] >= 1, str([r["code"] for r in hit["results"][:3]]))
    lp = {"sort": "code", "dir": "desc", "bought": "yes", "cols": "code,group,lines"}
    lc = _csv(c.get("/api/fab-library/download", params=dict(lp, fmt="csv")))
    lx, _ = _xlsx(c.get("/api/fab-library/download", params=dict(lp, fmt="xlsx")))
    want_l = c.get("/api/fab-library/search", params={"sort": "code", "dir": "desc", "bought": "yes", "limit": 500}).json()
    check(f"{k} the Fab library's download as shown: every code bought (not the page loaded), by code from Z to A, the columns chosen",
          lc[0] == ["Fabric code", "Fab group", "Lines bought"] == lx[0] and [r[0] for r in lc[1:]] == [r["code"] for r in want_l["results"]] == [r[0] for r in lx[1:]]
          and len(lc) - 1 == want_l["total"] and all(int(r[2]) >= 1 for r in lc[1:]), f"{lc[:3]}")

    # ---------------------------------------------------------------- Purchase lines
    base = {"counts": "counts"}
    pg = c.get("/api/purchases/lines", params=dict(base, sort="qty", dir="asc", offset=0, limit=50)).json()
    pg2 = c.get("/api/purchases/lines", params=dict(base, sort="qty", dir="asc", offset=50, limit=50)).json()
    qty = [r["qty"] for r in pg["rows"] + pg2["rows"]]
    old = c.get("/api/purchases/lines", params=dict(base, page=1)).json()
    check(f"{k} Purchase lines as the table asks: offset and limit, sorted on the server (quantity, smallest first, across pages); "
          "page and size as before",
          pg["total"] == old["total"] and qty == sorted(q_ for q_ in qty if q_ is not None) and len(pg["rows"]) == min(50, pg["total"])
          and len(old["rows"]) == min(100, old["total"]) and c.get("/api/purchases/lines", params={"sort": "price_rs"}).status_code == 400,
          f"{pg['total']} {qty[:6]}")
    dp_ = dict(base, sort="mill", dir="desc", cols="code,mill,qty,date")
    lc = _csv(c.get("/api/purchases/lines/download", params=dict(dp_, fmt="csv")))
    every_l = []
    for off in range(0, pg["total"], 500):
        every_l += c.get("/api/purchases/lines", params=dict(base, sort="mill", dir="desc", offset=off, limit=500)).json()["rows"]
    lx, _ = _xlsx(c.get("/api/purchases/lines/download", params=dict(dp_, fmt="xlsx")))
    check(f"{k} the Purchase lines' download as shown: the lines that count, by mill Z to A, every one of them (not the page), the four "
          "columns chosen; CSV and Excel alike; without the table's words, the workbook as before",
          lc[0] == ["Fabric code", "Mill", "Quantity", "Date"] == lx[0] and len(lc) - 1 == pg["total"] == len(lx) - 1
          and [(r[0], r[1]) for r in lc[1:]] == [(r["code"], r["mill"]) for r in every_l] == [(r[0], r[1]) for r in lx[1:]]
          and _xlsx(c.get("/api/purchases/lines/download", params=base))[0][0][0] == "Purchasing Document", f"{lc[:3]}")

    # ---------------------------------------------------------------- part F3-C: Right cost's two searches and the Filters panel's ticks
    # (GP, 7 Dec 2026, "One table: Right cost's"): like (every word; a pasted list: any entry) and exact (the codes typed,
    # exactly, case aside) on each of the three lists; a filter with several values ticked keeps the rows of any of them
    lines_all = []
    for off in range(0, c.get("/api/purchases/lines", params={"limit": 1}).json()["total"], 500):
        lines_all += c.get("/api/purchases/lines", params={"offset": off, "limit": 500}).json()["rows"]
    two = sorted({r["code"] for r in lines_all if r["code"]})[:2]
    ex = c.get("/api/purchases/lines", params={"q": ", ".join(t.lower() for t in two) + ", NOPE-F3C", "match": "exact", "limit": 500}).json()
    part = two[0][:4].lower()
    lk = c.get("/api/purchases/lines", params={"q": part, "limit": 500}).json()
    want_lk = [r for r in lines_all if part in (r["code"] or "").lower() or part in (r["mill"] or "").lower() or part in str(r["po"]).lower()]
    exd = _csv(c.get("/api/purchases/lines/download", params={"q": two[0], "match": "exact", "cols": "code", "fmt": "csv"}))
    mills = sorted({r["mill"] for r in lines_all if r["mill"]})[:2]
    mm = c.get("/api/purchases/lines", params={"mill": "\n".join(mills), "limit": 1}).json()["total"]
    each = sum(c.get("/api/purchases/lines", params={"mill": m, "limit": 1}).json()["total"] for m in mills)
    both = c.get("/api/purchases/lines", params={"counts": "counts\napart", "limit": 1}).json()["total"]
    check(f"{k} F3-C Purchase lines: an exact search finds the lines of the codes typed (in small letters too), and nothing for a code no line has; a like "
          "search finds every line whose code, mill or order holds the words; the download follows the search; two mills ticked keep the lines of "
          "either; both Counts ticked keep every line; a bad match refused (400)",
          len(two) == 2 and {r["code"] for r in ex["rows"]} == set(two) and ex["total"] == sum(1 for r in lines_all if r["code"] in two)
          and lk["total"] == len(want_lk) >= 1 and len(exd) - 1 == sum(1 for r in lines_all if r["code"] == two[0]) and all(r[0] == two[0] for r in exd[1:])
          and len(mills) == 2 and mm == each > 0 and both == len(lines_all)
          and c.get("/api/purchases/lines", params={"q": "x", "match": "nearly"}).status_code == 400,
          f"{two} exact {ex['total']} like {lk['total']}/{len(want_lk)} mills {mm}/{each} both {both}/{len(lines_all)}")
    # the cold review of F3-C: a search is read up to 8 words typed and 200 entries pasted, and says what it left out
    many_words = " ".join([part] * 8 + ["zz-left-out"] * 3)           # the 3 words past the 8th, which no line holds, are not searched
    w8 = c.get("/api/purchases/lines", params={"q": many_words, "limit": 1}).json()
    w4 = c.get("/api/purchases/lines", params={"q": " ".join([part] * 4), "limit": 1}).json()
    pasted = ", ".join([two[0]] + [f"NOPE-{i}" for i in range(250)] + [two[1]])           # the 2nd code is the 252nd entry: left out
    p200 = c.get("/api/purchases/lines", params={"q": pasted, "match": "exact", "limit": 500}).json()
    check(f"{k} F3-C Purchase lines: a like search reads the first 8 words typed and an exact search or a pasted list the first 200 entries, "
          "each saying in words what was left out; a search within the limits says nothing",
          w8["total"] == lk["total"] and "first 8 of the 11 words typed" in (w8.get("search_note") or "")
          and {r["code"] for r in p200["rows"]} == {two[0]} and "first 200 of the 252 entries pasted" in (p200.get("search_note") or "")
          and w4.get("search_note") is None and lk.get("search_note") is None,
          f"{w8['total']}/{lk['total']} {w8.get('search_note')!r}; {sorted({r['code'] for r in p200['rows']})} {p200.get('search_note')!r}; {w4.get('search_note')!r}")
    lib_codes = codes[:2]
    lex = c.get("/api/fab-library/search", params={"q": lib_codes[0].lower() + "\n" + lib_codes[1] + "\nNOPE-F3C", "match": "exact", "limit": 50}).json()
    llist = c.get("/api/fab-library/search", params={"q": ", ".join(lib_codes), "limit": 50}).json()
    lboth = c.get("/api/fab-library/search", params={"bought": "yes\nno", "limit": 1}).json()["total"]
    lexd = _csv(c.get("/api/fab-library/download", params={"q": lib_codes[0], "match": "exact", "cols": "code", "fmt": "csv"}))
    check(f"{k} F3-C the Fab library: an exact search finds exactly the codes typed (a pasted list, small letters too); a like search of a pasted "
          "list finds the codes holding any entry; Bought and Not bought both ticked keep every code; the download follows the exact search",
          sorted(r["code"] for r in lex["results"]) == sorted(lib_codes) and lex["total"] == 2 and set(lib_codes) <= {r["code"] for r in llist["results"]}
          and lboth == lib["total"] and [r[0] for r in lexd[1:]] == [lib_codes[0]], f"{[r['code'] for r in lex['results']]} {lboth}")
    # the Fab groups (7 Dec 2026, on Right cost's table too): exact on the group codes typed (F1 as F0001, small letters too), a pasted
    # list like any entry, both "bought in the last 12 months" ticked every group, the download following the exact search
    gcodes = [g["code"] for g in groups[:2]]
    gex = c.get("/api/groups", params={"q": gcodes[0].lower() + ", F" + gcodes[1][1:].lstrip("0") + ", F9999", "match": "exact", "limit": 500}).json() if len(gcodes) == 2 else {"groups": [], "total": 0}
    gword = c.get("/api/groups", params={"q": q, "match": "exact", "limit": 500}).json()
    glist = c.get("/api/groups", params={"q": ", ".join(gcodes), "limit": 500}).json()
    gboth = c.get("/api/groups", params={"recent": "yes\nno", "limit": 1}).json()["total"]
    gexd = _csv(c.get("/api/groups/download", params={"q": gcodes[0], "match": "exact", "cols": "code", "fmt": "csv"})) if gcodes else []
    check(f"{k} F3-C the Fab groups: an exact search finds exactly the group codes typed (small letters, F1 as F0001), and none on a word of the "
          "construction; a like search of a pasted list finds the groups holding any entry; both \"bought in the last 12 months\" ticked keep every "
          "group; the download follows the exact search; a bad value refused (400)",
          len(gcodes) == 2 and sorted(g["code"] for g in gex["groups"]) == sorted(gcodes) and gex["total"] == 2 and gword["total"] == 0
          and set(gcodes) <= {g["code"] for g in glist["groups"]} and gboth == len(groups) and [r[0] for r in gexd[1:]] == [gcodes[0]]
          and c.get("/api/groups", params={"recent": "yes\nmaybe"}).status_code == 400,
          f"{gcodes} {[g['code'] for g in gex['groups']]} {gword['total']} {gboth}/{len(groups)} {gexd[:3]}")
    # exact_missing (7 Dec 2026, the page's "No Results For"): the entries typed, as typed, that found no row after the list's
    # own reading (F12 as F0012) and its filters; every list doing exact search sends it
    short = "F12" if any(g["code"] == "F0012" for g in groups) else "F" + groups[0]["code"][1:].lstrip("0")
    gm = c.get("/api/groups", params={"q": f"{short} F9999", "match": "exact", "limit": 5}).json()
    # the "bought in the last 12 months" value that leaves out short's own group (a median: bought, so "no" leaves it out)
    short_group = next(g for g in groups if g["code"] == ("F0012" if short == "F12" else groups[0]["code"]))
    gm_none = c.get("/api/groups", params={"q": short, "match": "exact", "recent": "no" if short_group.get("median") is not None else "yes", "limit": 5}).json()
    lm = c.get("/api/fab-library/search", params={"q": f"{lib_codes[0].lower()}, NOPE-F3C", "match": "exact", "limit": 5}).json()
    pm = c.get("/api/purchases/lines", params={"q": f"{two[0].lower()}, NOPE-F3C", "match": "exact", "limit": 5}).json()
    sm = c.get("/api/suppliers", params={"q": listed[0]["name"].upper(), "match": "exact", "limit": 5}).json()
    smiss = c.get("/api/suppliers", params={"q": "No Such Mill F3C", "match": "exact", "limit": 5}).json()
    check(f"{k} F3-C exact_missing: an exact search of {short!r} and F9999 says only F9999 found nothing (Fab groups; {short} read as its group); "
          "the Fab library, Purchase lines and the Supplier list say the same of an entry no row has; a like search sends none",
          gm.get("exact_missing") == ["F9999"] and lm.get("exact_missing") == ["NOPE-F3C"] and pm.get("exact_missing") == ["NOPE-F3C"]
          and sm.get("exact_missing") == [] and smiss.get("exact_missing") == ["No Such Mill F3C"]
          and "exact_missing" not in c.get("/api/groups", params={"q": short, "limit": 1}).json()
          and gm_none["total"] == 0 and gm_none.get("exact_missing") == [short],
          f"{short} {gm.get('exact_missing')} {lm.get('exact_missing')} {pm.get('exact_missing')} {sm.get('exact_missing')} {smiss.get('exact_missing')} "
          f"{gm_none.get('exact_missing')} {gm_none.get('total')}")
    sname = listed[0]["name"]
    sex = c.get("/api/suppliers", params={"q": sname.upper(), "match": "exact", "limit": 500}).json()
    spart = c.get("/api/suppliers", params={"q": sname[:-1], "match": "exact", "limit": 500}).json()
    sag = c.get("/api/suppliers", params={"against": "above\nbelow", "limit": 500}).json()
    check(f"{k} F3-C the Supplier list: an exact search finds the mill named exactly (case aside) and not on part of its name; two places "
          "against the band ticked (above, below) keep the mills of either",
          [x["name"] for x in sex["suppliers"]] == [sname] and spart["total"] == sum(1 for x in listed if x["name"].casefold() == sname[:-1].casefold())
          and sag["total"] == sum(1 for x in listed if x.get("against") in ("above", "below")), f"{sex['total']} {spart['total']} {sag['total']}")

    # ---------------------------------------------------------------- a formula never run, a bad request refused in words
    cells = ["=1+1", "+SUM(A1)", "-2+3", "@cmd", "\tTab", "\rCR", "Plain", 12.5, None, "-3.2% against 1.0% to 4.0%", "-12.5", "-x", "-1+cmd|' /C calc'!A0", "-1,234.5", "-1 -2", "-1 *A1", "-5 / 2", "-3% to -1%"]
    heads = ["F" + str(i) for i in range(len(cells))]
    rc = _csv(c.post("/api/costs/download", json={"shown": {"fmt": "csv", "heads": heads, "rows": [cells]}}))
    rx, ws = _xlsx(c.post("/api/costs/download", json={"shown": {"fmt": "xlsx", "heads": heads, "rows": [cells]}}))
    bad = [c.post("/api/costs/download", json={"shown": s}).status_code for s in
           ({"fmt": "pdf", "heads": ["a"], "rows": []}, {"fmt": "csv", "heads": ["a", "b"], "rows": [["x"]]}, {"fmt": "csv", "heads": ["a"], "rows": [[{"x": 1}]]}, "x")]
    check(f"{k} Right cost's download as shown (its headings and rows from the page): a CSV cell starting with = + @ tab or CR gets a ' before it, "
          "and one starting with - unless a plain number or a number and % then words with no operator (\"-3.2% against ...\" stays; \"-1 -2\" does not), "
          "Excel keeps it as text (never a formula); numbers stay numbers; a wrong format, row or cell is refused (400)",
          rc[1][:7] == ["'=1+1", "'+SUM(A1)", "'-2+3", "'@cmd", "'\tTab", "'\rCR", "Plain"] and rc[1][7] == "12.5" and rc[1][8] == ""
          and rc[1][9:] == ["-3.2% against 1.0% to 4.0%", "-12.5", "'-x", "'-1+cmd|' /C calc'!A0", "-1,234.5", "'-1 -2", "'-1 *A1", "'-5 / 2", "'-3% to -1%"]
          and [str(v).replace("_x000D_", "\r") for v in rx[1][:7]] == cells[:7] and all(ws.cell(row=2, column=j + 1).data_type == "s" for j in range(7)) and rx[1][7] == 12.5
          and bad == [400, 400, 400, 400], f"{rc[1:2]} {rx[1:2]} {bad}")
    # a download's file is gone once sent, whatever the Range header says (none is honoured); one left behind by a send
    # that never finished is removed by the next download once an hour old (the second cold review of F3-A)
    from rules import table_tool
    os.makedirs(table_tool.TEMP_DIR, exist_ok=True)
    stale = os.path.join(table_tool.TEMP_DIR, table_tool.TEMP_PREFIX + "left-behind.csv")
    open(stale, "w").close()
    os.utime(stale, (time.time() - 7200, time.time() - 7200))
    files = lambda: sorted(n for n in os.listdir(table_tool.TEMP_DIR) if n.startswith(table_tool.TEMP_PREFIX))
    had = [n for n in files() if n != os.path.basename(stale)]
    ranged = [c.get("/api/groups/download", params={"fmt": f}, headers={"Range": r}) for f, r in (("csv", "bytes=abc"), ("xlsx", "bytes=999999999-"), ("csv", "bytes=0-10"))]
    shown_r = c.post("/api/costs/download", json={"shown": {"fmt": "xlsx", "heads": ["a"], "rows": [["b"]]}}, headers={"Range": "bytes=-x"})
    left = [n for n in files() if n not in had]
    check(f"{k} a download's file is removed once sent, a Range header (bad, past the end or fine) changing nothing (the whole file, 200), and "
          "a file left behind over an hour ago is removed by the next download",
          [r.status_code for r in ranged] == [200, 200, 200] and shown_r.status_code == 200 and not left and not os.path.exists(stale)
          and ranged[0].content.startswith(b"\xef\xbb\xbf") and ranged[1].content[:2] == b"PK", f"{[r.status_code for r in ranged]} {shown_r.status_code} left {left}")
    # a list sent larger than the address takes: refused before it is read, in words
    big = c.post("/api/costs/download", content=b'{"shown": {"fmt": "csv", "heads": ["a"], "rows": [["' + b"x" * (25 * 1024 * 1024) + b'"]]}}',
                 headers={"Content-Type": "application/json"})
    check(f"{k} Right cost's download as shown: a body larger than the address takes (24 MB) is refused (413) in words, before it is read",
          big.status_code == 413 and "larger than this address takes" in big.json().get("detail", ""), f"{big.status_code} {big.text[:200]}")
    # one Fab group by its code exactly (the merge box's names): F1 is F0001, and only it
    one = c.get("/api/groups", params={"code": "F1", "limit": 1}).json()
    check(f"{k} Fab groups: code= finds one group by its code exactly (F1 as F0001), for the merge box's names",
          [g["code"] for g in one["groups"]] == ["F0001"] and one["total"] == 1, str(one.get("groups"))[:200])
    import masters
    added = c.post("/api/list/add", json=dict(masters.EXAMPLE_ROW, **{"Fabric code": "F3-FORMULA-01", "Supplier": EVIL, "Quoted price (Rs/m)": 200})).json()
    try:
        sc = _csv(c.get("/api/suppliers/download", params={"fmt": "csv", "cols": "name,quoted", "sort": "name", "dir": "asc"}))
        sx, ws = _xlsx(c.get("/api/suppliers/download", params={"fmt": "xlsx", "cols": "name,quoted", "sort": "name", "dir": "asc"}))
        mine_c = [r for r in sc[1:] if "Made Up Mill" in r[0] and "HYPERLINK" in r[0]]
        at = next((i for i, r in enumerate(sx) if isinstance(r[0], str) and "HYPERLINK" in r[0]), None)
        check(f"{k} a mill's name written like a formula: in the Supplier list's CSV with a ' before it, in its Excel as text (not a formula)",
              len(mine_c) == 1 and mine_c[0][0].startswith("'=") and at is not None and ws.cell(row=at + 1, column=1).data_type == "s"
              and sx[at][0].startswith("="), f"{mine_c} {at}")
    finally:
        c.post("/api/list/remove", json={"ids": [added.get("id")]})

    # ---------------------------------------------------------------- each download keeps its page's permission
    def on():
        c.post("/api/users/add", json={"email": VIEWER["X-MS-CLIENT-PRINCIPAL-NAME"], "name": "Made-up viewer", "role": "Viewer"}, headers=GP)
        asks = {"GET /api/suppliers/download": ("page:rightcost", "/api/suppliers/download"), "GET /api/groups/download": ("page:groups", "/api/groups/download"),
                "GET /api/fab-library/download": ("page:fab_library", "/api/fab-library/download"),
                "GET /api/purchases/lines/download": ("page:purchase_lines", "/api/purchases/lines/download")}
        out = {}
        for name, (perm, path) in asks.items():
            yes = c.get(path, params={"fmt": "csv", "cols": "code" if "lines" in path or "library" in path or "groups" in path else "name"}, headers=VIEWER).status_code
            c.post("/api/users/permissions", json={"changes": [{"role": "Viewer", "permission": perm, "allowed": False}]}, headers=GP)
            try:
                no = c.get(path, params={"fmt": "csv"}, headers=VIEWER)
            finally:
                c.post("/api/users/permissions", json={"changes": [{"role": "Viewer", "permission": perm, "allowed": True}]}, headers=GP)
            out[name] = (yes, no.status_code, "detail" in no.json() if no.headers.get("content-type", "").startswith("application/json") else False)
        c.post("/api/users/permissions", json={"changes": [{"role": "Viewer", "permission": "page:rightcost", "allowed": False}]}, headers=GP)
        try:
            out["POST /api/costs/download"] = (None, c.post("/api/costs/download", json={"shown": {"fmt": "csv", "heads": ["a"], "rows": [["b"]]}}, headers=VIEWER).status_code, True)
        finally:
            c.post("/api/users/permissions", json={"changes": [{"role": "Viewer", "permission": "page:rightcost", "allowed": True}]}, headers=GP)
        return out
    from rules import access
    got = _roles_on(on)
    check(f"{k} every download keeps its page's permission: a Viewer downloads; with the page unticked for its role, refused (403, in words)",
          all(v[1] == 403 and v[2] for v in got.values()) and all(v[0] == 200 for n, v in got.items() if v[0] is not None)
          and all(access.ROUTES[n] == p for n, p in [("GET /api/suppliers/download", "page:rightcost"), ("GET /api/groups/download", "page:groups"),
                                                     ("GET /api/fab-library/download", "page:fab_library"), ("GET /api/purchases/lines/download", "page:purchase_lines")]),
          str(got))
