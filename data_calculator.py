"""The Calculator's tables (db/020_calculator.sql, part F2): the uploads kept until an admin clears them, each row's upload and
Items group, the Negotiation desk with every change, and Plan purchases. Only SQL: what they mean is rules/calculator.py and
rules/desk.py. Every function takes the cursor of a transaction opened with store.get().tx()."""
import json

import store

KIND = "desk"               # store.KINDS: the Negotiation desk and Plan purchases
LIST = "list"               # an upload's rows are the fabric list's: its version moves with them
GROUPS = "calc_groups"      # a new Items group: under the purchase history's lock, its version left as it is (store.LOCKS_WITH)
UPLOAD = ("id, label, filename, kind, mill, plant, freight_included, gst_included, gst_pct, per_kg, sha256, rows_total, rows_kept, "
          "uploaded_by, uploaded_at, lane_from_upload")
DESK = ("id, items_group, mill_key, mill, step, status, remarks, facts, agreed_price, created_at, created_by, updated_at, updated_by")
PLAN = "id, fabric_code, mill_key, mill, items_group, price, metres, desk_id, added_at, added_by, updated_at, updated_by"


def _dicts(c, sql, params=()):
    cur = c.run(sql, params).cur
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def _chunks(items, n=500):
    items = list(items)
    for i in range(0, len(items), n):
        yield items[i:i + n]


# ------------------------------------------------------------------ uploads and their rows
def uploads(c):
    """Every upload kept, oldest first, with its terms (no file)."""
    out = _dicts(c, f"SELECT {UPLOAD} FROM calc_upload ORDER BY id")
    for u in out:
        u["freight_included"], u["gst_included"], u["per_kg"] = bool(u["freight_included"]), bool(u["gst_included"]), bool(u.get("per_kg"))
        u["lane_from_upload"] = bool(u.get("lane_from_upload"))
    return out


def upload_file(c, upload_id):
    """(filename, the workbook as uploaded) or None."""
    r = c.one("SELECT filename, file FROM calc_upload WHERE id = %s", (upload_id,))
    return None if r is None or r[1] is None else (r[0], bytes(r[1]))


def upload_by_label(c, label):
    r = c.one("SELECT id FROM calc_upload WHERE label = %s", (label,))
    return r[0] if r else None


def add_upload(c, u, at):
    """u: label, filename, kind, mill, plant, freight_included, gst_included, gst_pct, file, sha256, rows_total, rows_kept,
    uploaded_by. Returns its id (the one held already under that label: a label is added once). A label held already is not
    inserted again, so no id is used up (upload ids come out the same when the rows are placed again in a new database)."""
    held = upload_by_label(c, u["label"])
    if held is not None:
        return held
    c.run("INSERT INTO calc_upload (label, filename, kind, mill, plant, freight_included, gst_included, gst_pct, per_kg, file, sha256, rows_total, "
          "rows_kept, uploaded_by, uploaded_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (label) DO NOTHING",
          (u["label"], u.get("filename") or "", u["kind"], u.get("mill") or "", u.get("plant") or "", int(bool(u.get("freight_included", True))),
           int(bool(u.get("gst_included", False))), float(u.get("gst_pct") or 5), int(bool(u.get("per_kg", False))), u.get("file"), u.get("sha256"), int(u.get("rows_total") or 0),
           int(u.get("rows_kept") or 0), u.get("uploaded_by") or "", at))
    return upload_by_label(c, u["label"])


def set_lane_from_upload(c, upload_id):
    """Bulk upload with Freight included ticked (GP's answer 49, db/101): the upload's Mill and Plant give each row's lane."""
    c.run("UPDATE calc_upload SET lane_from_upload = 1 WHERE id = %s", (upload_id,))


def add_rows(c, rows):
    """rows: (quote_id, upload_id, items_group, group_how, plant[, owner_email]); a row placed already keeps its place (and its
    owner). owner_email (db/180, Right cost per person): the e-mail of the person who added the line, lower case; '' nobody's."""
    c.many("INSERT INTO calc_row (quote_id, upload_id, items_group, group_how, plant, owner_email) VALUES (%s, %s, %s, %s, %s, %s) "
           "ON CONFLICT (quote_id) DO NOTHING", [tuple(r[:5]) + (str((r[5] if len(r) > 5 else "") or "").strip().lower(),) for r in rows])


def set_kept(c, upload_id):
    c.run("UPDATE calc_upload SET rows_kept = (SELECT count(*) FROM calc_row WHERE upload_id = %s) WHERE id = %s", (upload_id, upload_id))


def rows(c):
    """{quote_id: {upload_id, items_group, group_how, plant, info, owner_email}} (info: the sheet's notes on the row, db/021;
    owner_email: whose line it is, db/180)."""
    return {q: {"upload_id": u, "items_group": g, "group_how": how, "plant": p, "info": json.loads(i) if i else {}, "owner_email": o or ""}
            for q, u, g, how, p, i, o in c.all("SELECT quote_id, upload_id, items_group, group_how, plant, info, owner_email FROM calc_row")}


def owners(c):
    """{quote_id: owner_email} of every line placed (db/180)."""
    return {q: (o or "") for q, o in c.all("SELECT quote_id, owner_email FROM calc_row")}


def set_info(c, pairs):
    """pairs: (quote_id, {heading: text}) for rows kept: the mill sheet's notes on each (db/021)."""
    c.many("UPDATE calc_row SET info = %s WHERE quote_id = %s", [(json.dumps(i, default=str, sort_keys=True), q) for q, i in pairs if i])


# ------------------------------------------------------------------ Items groups of new constructions (N0001 ..., db/021)
def new_groups(c):
    """{code: {signature, name, fields}} of every Items group made for a construction no purchase has."""
    return {r["code"]: dict(r, fields=json.loads(r["fields"] or "{}"))
            for r in _dicts(c, "SELECT code, signature, name, fields, made_at FROM calc_new_group ORDER BY code")}


def add_new_groups(c, rows, at):
    """rows: (signature, name, fields). Each signature given one code, N0001 onward (a signature held already keeps its own).
    Returns {signature: code}."""
    have = dict(c.all("SELECT signature, code FROM calc_new_group"))
    n = max((int(code[1:]) for code in have.values() if code[1:].isdigit()), default=0)
    for sig, name, fields in sorted(rows, key=lambda r: r[0]):
        if sig in have:
            continue
        n += 1
        c.run("INSERT INTO calc_new_group (signature, code, name, fields, made_at) VALUES (%s, %s, %s, %s, %s) ON CONFLICT (signature) DO NOTHING",
              (sig, f"N{n:04d}", name or "", json.dumps(fields, default=str, sort_keys=True), at))
        have[sig] = f"N{n:04d}"
    return {sig: have[sig] for sig, _, _ in rows}


def unplaced_list_rows(c):
    """The fabric list's rows (live) with no upload yet, in the order they were added: (Id, its Upload label, added_at,
    added_by)."""
    return c.all("SELECT q.legacy_id, COALESCE(q.upload, ''), q.added_at, q.added_by FROM quote q LEFT JOIN calc_row r ON r.quote_id = q.legacy_id "
                 "WHERE q.removed_at IS NULL AND q.legacy_id IS NOT NULL AND r.quote_id IS NULL ORDER BY q.id")


def clear_counts(c, upload_ids):
    """{upload id: rows} that a clear of these uploads would remove (the dry run)."""
    ids = sorted({int(i) for i in upload_ids})
    if not ids:
        return {}
    got = dict(c.all(f"SELECT upload_id, COUNT(*) FROM calc_row WHERE upload_id IN {store._in(len(ids))} GROUP BY upload_id", ids))
    return {i: int(got.get(i, 0)) for i in ids}


def clear_backup_tables(c, upload_ids):
    """[(table, columns, rows)] of everything a clear of these uploads removes: the uploads (their file apart: it is kept as
    a file of its own in the backup), their calc_row rows and the fabric list's rows (quote), every column."""
    ids = sorted({int(i) for i in upload_ids})
    out = []
    qids = [q for (q,) in c.all(f"SELECT quote_id FROM calc_row WHERE upload_id IN {store._in(len(ids))}", ids)]
    for table, sql, args in (("calc_upload", f"SELECT {UPLOAD} FROM calc_upload WHERE id IN {store._in(len(ids))} ORDER BY id", ids),
                             ("calc_row", f"SELECT * FROM calc_row WHERE upload_id IN {store._in(len(ids))}", ids)):
        cur = c.run(sql, args).cur
        out.append((table, [d[0] for d in cur.description], cur.fetchall()))
    cols, rows = None, []
    for part in _chunks(qids):
        cur = c.run(f"SELECT * FROM quote WHERE legacy_id IN {store._in(len(part))} ORDER BY id", part).cur
        cols = [d[0] for d in cur.description]
        rows += cur.fetchall()
    out.append(("quote", cols or [], rows))
    files = [(r[0], r[1], bytes(r[2])) for r in c.all(f"SELECT id, filename, file FROM calc_upload WHERE id IN {store._in(len(ids))} AND file IS NOT NULL", ids)]
    return out, files


def add_clear_backup(c, at, who, filename, uploads_, rows, data):
    return c.one("INSERT INTO calc_clear_backup (at, by_whom, filename, uploads, rows_kept, file) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
                 (at, who or "", filename, json.dumps(uploads_, default=str), rows, data))[0]


def clear_backups(c):
    return [dict(r, uploads=json.loads(r["uploads"])) for r in _dicts(c, "SELECT id, at, by_whom, filename, uploads, rows_kept FROM calc_clear_backup ORDER BY id DESC")]


def clear_backup_file(c, backup_id):
    r = c.one("SELECT filename, file FROM calc_clear_backup WHERE id = %s", (backup_id,))
    return None if r is None else (r[0], bytes(r[1]))


def clear(c, upload_ids):
    """Every row of these uploads removed for good (the fabric list's rows too, removed or not), and the uploads. Returns
    (uploads, rows) removed."""
    ids = sorted({int(i) for i in upload_ids})
    if not ids:
        return 0, 0
    qids = [q for (q,) in c.all(f"SELECT quote_id FROM calc_row WHERE upload_id IN {store._in(len(ids))}", ids)]
    n = 0
    for part in _chunks(qids):
        c.run(f"DELETE FROM alert_seen WHERE quote_id IN {store._in(len(part))}", part)
        n += c.run(f"DELETE FROM quote WHERE legacy_id IN {store._in(len(part))}", part).cur.rowcount
    c.run(f"DELETE FROM calc_row WHERE upload_id IN {store._in(len(ids))}", ids)
    u = c.run(f"DELETE FROM calc_upload WHERE id IN {store._in(len(ids))}", ids).cur.rowcount
    return u, n


# ------------------------------------------------------------------ the Negotiation desk
def desk(c):
    out = _dicts(c, f"SELECT {DESK} FROM nego_desk ORDER BY id")
    for d in out:
        d["facts"] = json.loads(d["facts"] or "{}")
    return out


def desk_row(c, desk_id):
    got = _dicts(c, f"SELECT {DESK} FROM nego_desk WHERE id = %s", (desk_id,))
    if not got:
        return None
    got[0]["facts"] = json.loads(got[0]["facts"] or "{}")
    return got[0]


def add_desk(c, group, mill_key, mill, facts, who, at):
    """A desk row for this Items group and mill (one only, ever): its id, and whether it is new."""
    r = c.one("SELECT id FROM nego_desk WHERE items_group = %s AND mill_key = %s", (group, mill_key))
    if r:
        return r[0], False
    c.run("INSERT INTO nego_desk (items_group, mill_key, mill, facts, created_at, created_by, updated_at, updated_by) VALUES "
          "(%s, %s, %s, %s, %s, %s, %s, %s)", (group, mill_key, mill, json.dumps(facts, default=str), at, who or "", at, who or ""))
    return c.one("SELECT id FROM nego_desk WHERE items_group = %s AND mill_key = %s", (group, mill_key))[0], True


def set_desk(c, desk_id, fields, who, at):
    """fields: any of step, status, remarks, facts, agreed_price, mill."""
    if not fields:
        return
    cols = sorted(fields)
    vals = [json.dumps(fields[k], default=str) if k == "facts" else fields[k] for k in cols]
    c.run(f"UPDATE nego_desk SET {', '.join(k + ' = %s' for k in cols)}, updated_at = %s, updated_by = %s WHERE id = %s",
          vals + [at, who or "", desk_id])


def add_desk_change(c, desk_id, what, old, new, who, at):
    c.run("INSERT INTO nego_desk_change (desk_id, at, by_whom, what, old, new) VALUES (%s, %s, %s, %s, %s, %s)",
          (desk_id, at, who or "", what, "" if old is None else str(old), "" if new is None else str(new)))


def desk_changes(c, desk_id=None):
    if desk_id is None:
        return _dicts(c, "SELECT id, desk_id, at, by_whom, what, old, new FROM nego_desk_change ORDER BY id")
    return _dicts(c, "SELECT id, desk_id, at, by_whom, what, old, new FROM nego_desk_change WHERE desk_id = %s ORDER BY id", (desk_id,))


# ------------------------------------------------------------------ Plan purchases
def plan(c):
    return _dicts(c, f"SELECT {PLAN} FROM plan_purchase ORDER BY id")


def plan_row(c, code, mill_key):
    got = _dicts(c, f"SELECT {PLAN} FROM plan_purchase WHERE fabric_code = %s AND mill_key = %s", (code, mill_key))
    return got[0] if got else None


def add_plan(c, r, who, at):
    c.run("INSERT INTO plan_purchase (fabric_code, mill_key, mill, items_group, price, metres, desk_id, added_at, added_by, updated_at, updated_by) "
          "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
          (r["fabric_code"], r["mill_key"], r["mill"], r.get("items_group") or "", r.get("price"), r.get("metres"), r.get("desk_id"), at, who or "", at, who or ""))
    return c.one("SELECT id FROM plan_purchase WHERE fabric_code = %s AND mill_key = %s", (r["fabric_code"], r["mill_key"]))[0]


def set_plan(c, plan_id, fields, who, at):
    cols = sorted(fields)
    c.run(f"UPDATE plan_purchase SET {', '.join(k + ' = %s' for k in cols)}, updated_at = %s, updated_by = %s WHERE id = %s",
          [fields[k] for k in cols] + [at, who or "", plan_id])


def add_plan_change(c, plan_id, what, old, new, who, at):
    c.run("INSERT INTO plan_purchase_change (plan_id, at, by_whom, what, old, new) VALUES (%s, %s, %s, %s, %s, %s)",
          (plan_id, at, who or "", what, "" if old is None else str(old), "" if new is None else str(new)))


def plan_changes(c):
    return _dicts(c, "SELECT id, plan_id, at, by_whom, what, old, new FROM plan_purchase_change ORDER BY id")


# ------------------------------------------------------------------ each mill's column mapping (any layout of sheet)
def mapping(c, mill_key):
    r = c.one("SELECT mapping FROM calc_mapping WHERE mill_key = %s", (mill_key,))
    return json.loads(r[0]) if r else None


def mappings(c):
    """Every template (a mill's, or an uploader's: mill_key 'by:<who>'), with its name and the headings it was made on."""
    out = _dicts(c, "SELECT mill_key, mill, name, headings, mapping, saved_by, saved_at FROM calc_mapping ORDER BY mill, mill_key")
    for r in out:
        r["headings"] = json.loads(r["headings"]) if r["headings"] else []
    return out


def set_mapping(c, mill_key, mill, value, who, at, name="", headings=()):
    c.run("INSERT INTO calc_mapping (mill_key, mill, mapping, saved_by, saved_at, name, headings) VALUES (%s, %s, %s, %s, %s, %s, %s) "
          "ON CONFLICT (mill_key) DO UPDATE SET mill = EXCLUDED.mill, mapping = EXCLUDED.mapping, saved_by = EXCLUDED.saved_by, "
          "saved_at = EXCLUDED.saved_at, name = EXCLUDED.name, headings = EXCLUDED.headings",
          (mill_key, mill, json.dumps(value, sort_keys=True), who or "", at, name or "", json.dumps(list(headings))))


# ------------------------------------------------------------------ each mill's rate card, worked back from its sheets (db/021)
CARD = "id, mill_key, mill, upload_id, upload, base, std_epi, std_ppi, per_end, per_pick, per_pick90, rows_used, rows_off, at, by_whom"


def add_card(c, r, who, at):
    c.run("INSERT INTO mill_rate_card (mill_key, mill, upload_id, upload, base, std_epi, std_ppi, per_end, per_pick, per_pick90, rows_used, "
          "rows_off, at, by_whom) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
          (r["mill_key"], r["mill"], r.get("upload_id"), r.get("upload") or "", r.get("base"), r.get("std_epi"), r.get("std_ppi"),
           r.get("per_end"), r.get("per_pick"), r.get("per_pick90"), int(r.get("rows") or 0), int(r.get("rows_off") or 0), at, who or ""))


def cards(c, mill_key=None):
    """The rate cards kept, oldest first (one mill's, or every mill's)."""
    if mill_key is None:
        return _dicts(c, f"SELECT {CARD} FROM mill_rate_card ORDER BY id")
    return _dicts(c, f"SELECT {CARD} FROM mill_rate_card WHERE mill_key = %s ORDER BY id", (mill_key,))
