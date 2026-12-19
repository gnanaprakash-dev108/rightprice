"""The fabric list: every fabric costed here, added from Cost a fabric or an upload (the RightPrice template or a
mill's own price sheet), each row costed again on today's rates whenever the list is shown."""
import io
import json
import pandas as pd
from rules import common, costing
from rules import uploads as upload_log      # IA v3 part H: each file brought in gets its row on the Uploads page
import cost_table
import masters
import mill_sheet
import own_figures
import store
from foundation import clock


# One list holds every fabric costed here: added one at a time from Cost a fabric, or many at once
# from an upload (the RightPrice template, or a mill's own price sheet). It is kept in a small file
# beside the rate master, and each row is re-costed on today's rates whenever the list is shown.
LIST_COLS = common.LOG_COLS + ["Id", "Inputs", "Result", "Mill", "Problems", "Notes"]


def _then(res):
    return json.dumps({"total_per_m": res["total_per_m"],
                       "buckets": [{"name": b["name"], "amount": b["amount"]} for b in res["buckets"]],
                       "rates": [{"Item": u["Item"], "Choice": str(u["Choice"]),
                                  "Value": u["Value"] if isinstance(u["Value"], str) else common.clean(u["Value"]),
                                  "Unit": u["Unit"]} for u in res["rates_used"]]})


def _list_row(sel, m, mill=None, problems=(), notes=(), n=0):
    """One list row. A fabric that cannot be costed yet is kept, with the reason, and no cost."""
    now = clock.now_india().replace(tzinfo=None)            # "Saved on" is a day in India
    sel = {k: (v if isinstance(v, str) else common.clean(v)) for k, v in sel.items() if v not in ("", None)}
    problems, res = list(problems), None
    if not problems:
        try:
            from rules import mill_cards          # its Supplier's rate card, else Standard rates (IA v3 F)
            res = masters.cost(sel, mill_cards.masters_for(sel.get("Supplier"), m))
        except Exception as e:
            problems.append(str(e))
    return {"Saved on": now.date().isoformat(), "Fabric code": sel.get("Fabric code"), "Description": sel.get("Description"),
            "Supplier": sel.get("Supplier"),
            "Should-cost Rs/m": None if res is None else round(res["total_per_m"], 2),
            "Should-cost Rs/kg": None if res is None else round(res["per_kg"], 1),
            "Quoted Rs/m": sel.get("Quoted price (Rs/m)"),
            "Gap Rs/m": None if res is None or res["gap"] is None else round(res["gap"], 2),
            "Gap %": None if res is None or res["gap_pct"] is None else round(res["gap_pct"] * 100, 1),
            "Id": f"{now:%Y%m%d%H%M%S%f}{n:04d}", "Inputs": json.dumps(sel), "Result": None if res is None else _then(res),
            "Mill": json.dumps(mill) if mill else None, "Problems": json.dumps(problems) if problems else None,
            "Notes": json.dumps(list(notes)) if notes else None}


def list_add(sel: dict, who: str = ""):
    """Add the fabric on Cost a fabric to the list. With '_id' it takes the place of that row (its mill columns stay). The line
    is the signed-in person's (H2: through Claude's sign-in that person's, through the fixed key nobody's); an Update of a
    line keeps that line's owner, and only a line the person sees can be updated (404 otherwise, H9)."""
    sel = masters.mark_on_weight(dict(sel))          # Create cost's Add to list: a costing on weight keeps its mark (Q9)
    replace = str(sel.pop("_id", "") or "")
    via = "Check the inputs" if sel.pop("_via", None) == "Check the inputs" else ""      # the save made there (its Log names it)
    from rules import rightcost
    if replace:
        rightcost.owned_or_404([replace], owner_or_admin=True)       # GP, 17 Dec 2026: only its owner or an Admin saves it
    m = common.get_masters()
    with masters.costing_run():                      # Create cost's Add to list costs it: a yarn no name finds added at Rs 1 (R4)
        costing.cost_or_400(sel, m)                  # a fabric typed on screen must cost before it is listed
        return _list_add(sel, m, replace, who, via)


def _list_add(sel, m, replace, who, via=""):
    from rules import fabric_detail, rightcost                  # part P2: a spec GSM typed is a real number above zero
    fabric_detail.number_or_400(sel.get(fabric_detail.SPEC_GSM), "The GSM on the spec sheet")
    log = common.read_log()
    if replace and "Id" in log.columns and (log["Id"].astype(str) == replace).any():
        old = log[log["Id"].astype(str) == replace].iloc[0]
        return _list_update(replace, old, sel, m, who, via)
    row = _list_row(sel, m)

    def keep():                         # within add_one's transaction (store.tx joins it): the line and its owner at once
        store.get().append_list([row], who=who)
    from rules import calculator        # part F2: the row's upload (the day's rows added one at a time) and Items group
    # one transaction for the line and its owner row: a desk sync in between would record the quote with no owner (review fix)
    calculator.add_one(row["Id"], sel, who=who, owner=rightcost.owner_of(who), keep=keep)
    return {"saved": True, "id": row["Id"]}


# GP, 16 Dec 2026 (Stage 1): a line saved again from New cost is that same line: its Id, owner, upload, Items group, status,
# remarks, tracker steps, mill columns and day added stay; its choices and should-cost change in place, and each choice that
# changed is one entry of the line's Log tab ("PPI 90 → 80", who and when: rules/items.py item_log). OWN marks a line changed
# so: it is costed on its own choices from then on, even for a code the brain holds (rules/calculator.py price_items).
OWN = "Own choices"
SHOULD_FIELD = "Should-cost Rs/m"       # its Log row after each save that moved it (GP, 18 Dec 2026)
LOG_ENTITY = "list_line"                # its entries in the change record (foundation/audit.py), by the line's Id
CHANGED = ("Fabric code", "Description", "Supplier", "Quoted Rs/m", "Should-cost Rs/m", "Should-cost Rs/kg", "Gap Rs/m", "Gap %",
           "Inputs", "Result", "Problems")             # a mill sheet's import Notes stay (cold review)


def _shown(v, k=None):
    """A choice as the Log tab writes it: 90 not 90.0, a blank as (blank); a line's added costs in words (own_figures.py)."""
    if v is None or v == "":
        return "(blank)"
    if k == own_figures.ADDED:
        return own_figures.say_added(v)
    if isinstance(v, float) and v.is_integer():
        return f"{v:g}"
    return str(v)


def input_changes(before, after):
    """[(choice, was, now)] of every costing choice that differs between two saved sets of choices, in the order the second
    names them (then the ones it dropped); numbers equal however written (rules/brain.py same_costing's reading)."""
    from rules import brain
    out = []
    for k in list(after) + [k for k in before if k not in after]:
        a, b = before.get(k), after.get(k)
        if (a in (None, "")) and (b in (None, "")):
            continue
        if a in (None, "") or b in (None, "") or brain._plain(a) != brain._plain(b):
            out.append((k, a, b))
    return out


def _list_update(line_id, old, sel, m, who, via=""):
    """The line updated in place (see OWN above). Answers {"saved", "id" (the same), "before", "after" (should-cost Rs/m),
    "changes": ["PPI 90 → 80", ...]}."""
    was = _should_shown(line_id)                    # the figure the list and the fabric page showed (the brain's, for a code it holds)
    mill = common._loads(old.get("Mill"), None)
    row = _list_row(sel, m, mill=mill)
    before_sel = common._loads(old.get("Inputs"), None) or {}
    after_sel = json.loads(row["Inputs"])
    changes = input_changes(before_sel, after_sel)
    fields = {k: row[k] for k in CHANGED}
    if changes:                                     # a save with no change moves no figure (cold review)
        fields[OWN] = "Yes"
    words = [f"{k} {_shown(a, k)} → {_shown(b, k)}" for k, a, b in changes]
    from rules import calculator
    with store.get().tx(write="list") as c:
        if not store.get().update_list_row(line_id, fields, who=who, c=c):
            raise common.Refused(404, "That line is no longer in Right cost")
        for k, a, b in changes:
            calculator.record(LOG_ENTITY, line_id, f"{k} {_shown(a, k)} → {_shown(b, k)}", before={k: a},
                              after=dict({k: b}, **({"via": via} if via else {})), who=who, c=c)
    try:
        from rules import desk          # the desk's row of the line follows its new figure (as add_one does)
        desk.sync(who)
    except Exception:
        pass
    now = _should_shown(line_id)
    if changes and was != now:          # GP, 18 Dec 2026: the Log shows the should-cost each save moved (WFX's From / To)
        calculator.record(LOG_ENTITY, line_id, f"{SHOULD_FIELD} {_shown(was)} → {_shown(now)}", before={SHOULD_FIELD: was},
                          after=dict({SHOULD_FIELD: now}, **({"via": via} if via else {})), who=who)
    return {"saved": True, "id": line_id, "updated": True, "before": was, "after": now, "changes": words}


def _should_shown(line_id):
    """A line's should-cost Rs/m as the list and the fabric page show it (list_view: kept while nothing it rests on moves, so
    the page's next look reads the same answer), or None."""
    hit = next((i for i in list_view(None)["rows"] if i["id"] == str(line_id)), None)
    return None if hit is None or hit.get("should_cost") is None else round(hit["should_cost"], 2)


@upload_log.logs("Fabric list", counts=upload_log.quote_counts)
def list_upload(filename, data, who=""):
    """Many fabrics at once (the API's and the assistant's way in; no screen calls it now): part I9, only the complete, costed
    lines are added, as the caller's own (rules/quote_job.py keep_passed, as Bulk upload's job); the others are said with
    their reason in plain words."""
    from rules import quote_job
    return quote_job.keep_passed(filename, data, {}, who=who)


_list_memo = {"key": None, "val": None}
# the list costed with yarn moves (What-if's yarn_pct, the pack's, the assistant's): the last few moves asked, each kept while
# what the list rests on (_memo_key) stays, as the list without moves is (track 3: every row was costed again on each ask)
_moved_memo = {}
MOVED_KEEP = 8


def moved_masters(m, moves):
    """A copy of the masters with the yarn moves (% by yarn key, '*' for all) on today's rates."""
    sim = dict(m)
    yr = m["Yarn_Rates"].copy()
    from rules import yarn_data        # stage 6: the move is on today's rate, the scope's where it gives one
    today = {k: v for k, v in yarn_data.today_rates().items() if v.get("rate") is not None}
    # a yarn with no move keeps the rate master's row, so resolve() applies its scope with the scope's own basis; a moved
    # yarn is costed on today's rate (the scope's where it gives one) times the move, and a moved scope price carries the
    # scope's basis, not the rate master's (else its Placeholder flag would be the master's)
    rates, bases = list(yr["Rate Rs/kg"]), list(yr["Basis"])
    for i, k in enumerate(yr["Yarn key"]):
        x = moves.get(k, moves.get("*", 0.0))
        if not x:
            continue
        hit = today.get(k)
        if hit is not None:
            rates[i], bases[i] = float(hit["rate"]) * (1 + x / 100), f"{hit['basis']} (what-if {x:+g}%)"
        elif rates[i] == rates[i] and rates[i] is not None:          # a yarn with no price yet stays blank (D14)
            rates[i] = float(rates[i]) * (1 + x / 100)
    yr["Rate Rs/kg"], yr["Basis"] = rates, bases
    sim["Yarn_Rates"] = yr
    return sim


def _memo_key():
    """What the list's figures rest on: the list (with its uploads), the rates, the brain, the freight lanes, the Fab groups."""
    from rules import fab_groups
    from rules import calculator            # part F2: the price basis and C2FO % (settings) move the gaps
    return (common._state_key(), store.get().version("freight"), fab_groups.version(), calculator.settings_key())


def list_view(options: dict = None, viewer=None):
    """The list, newest first, each row re-costed on today's rates. options.yarn_pct = {yarn key or '*': % change}
    also costs every row with those yarn rates moved, to show what a yarn price move would do. viewer (H6): only the lines
    that viewer sees (rightcost.Viewer); None: every line (the memo, Right cost's own costs() and every background path)."""
    val = _list_view(options)
    if viewer is None or viewer.all:
        return val
    rows = [i for i in val["rows"] if viewer.sees_line(i.get("owner"), i.get("id"))]      # with the lines shared with them (GP, 17 Dec 2026)
    # a line shared to look at goes without its owner's address (as costs_for's OWNER_FIELDS): copies, the memo never changed
    rows = [i if viewer.sees(i.get("owner")) else {k: v for k, v in i.items() if k != "owner"} for i in rows]
    return dict(val, rows=rows, yarns_in_use=sorted({i["inputs"][k] for i in rows if i["inputs"] for k in ("Warp yarn", "Weft yarn")
                                                     if i["inputs"].get(k)}))


def _list_view(options: dict = None):
    options = options or {}
    m = common.get_masters()
    moves = {k: float(v) for k, v in (options.get("yarn_pct") or {}).items() if v not in ("", None) and float(v) != 0}
    if any(abs(v) > 50 for v in moves.values()):
        raise common.Refused(400, "A yarn move is limited to 50% either way")
    memo = None if moves else _memo_key()
    if memo is not None and _list_memo["key"] == memo:
        return _list_memo["val"]
    moved_key = (_memo_key(), tuple(sorted(moves.items()))) if moves else None
    if moved_key is not None and moved_key in _moved_memo:
        return _moved_memo[moved_key]
    sim = None
    if moves:
        sim = moved_masters(m, moves)
    out = []
    log = common.read_log().iloc[::-1]
    from rules import mill_cards
    have_cards = mill_cards.cards()             # read once for the list (IA v3 F)
    for _, r in log.iterrows():
        inputs, problems = common._loads(r.get("Inputs"), None), common._loads(r.get("Problems"), [])
        inputs = cost_table.shades_on_table(inputs)       # a line saved with an old shade word opens on its new name
        mill = common._loads(r.get("Mill"), None)
        mm = mill_cards.masters_for(common.clean(r.get("Supplier")), m, have_cards)     # the mill sheet's terms on its mill's card (IA v3 F)
        item = {"id": None if pd.isna(r.get("Id")) else str(r.get("Id")).split(".")[0], "added": common.clean(r.get("Saved on")),
                "inputs": inputs, "then": common._loads(r.get("Result"), None), "notes": common._loads(r.get("Notes"), []),
                "from_mill": mill is not None, "mill": mill or (mill_sheet.from_choices(inputs) if inputs else {}),
                "sums": mill_sheet.check_sums(mill, mm) if mill else None, "problems": problems,
                "sheet_terms": None if not mill else (mill_sheet.terms_for(mill, mm) or {}).get("mill"),
                "should_cost": None, "gap": None, "gap_pct": None, "placeholders": [], "simulated": None, "sim_gap": None,
                "sim_gap_pct": None, "quantity": None, "at_stake": None, "brief": None,
                "supplier": common.clean(r.get("Supplier")), "description": common.clean(r.get("Description")), "upload": common.clean(r.get("Upload")),
                "own_choices": str(r.get(OWN) or "") == "Yes"}
        if mill and item["sheet_terms"] is None:
            item["notes"] = list(item["notes"]) + ["no per-end and per-pick figures for this mill in the rate master (Mill sheet terms), so those upcharges were not checked"]
        if inputs is None:                   # a costing saved before choices were kept: shown, not re-costed
            item["should_cost"], item["mill"] = common.clean(r.get("Should-cost Rs/m")), {"Fab Code": common.clean(r.get("Fabric code")), "Ex mill price": common.clean(r.get("Quoted Rs/m"))}
            item["problems"] = ["saved before choices were kept; it cannot be re-costed or opened"]
        out.append(item)
    # part F2: each row costed by the brain (its costing of a code it holds, else its costing function on today's rates), its
    # quote put on GP's terms (delivered, ex-GST) and set against should-cost + freight (rules/calculator.py)
    from rules import calculator
    calculator.price_items(out, m, sim)
    val = {"columns": mill_sheet.columns(m), "groups": mill_sheet.groups(m), "rows": out,
           "yarns_in_use": sorted({i["inputs"][k] for i in out if i["inputs"] for k in ("Warp yarn", "Weft yarn") if i["inputs"].get(k)})}
    if memo is not None:
        _list_memo.update(key=memo, val=val)
    if moved_key is not None:
        if len(_moved_memo) >= MOVED_KEEP:
            _moved_memo.clear()
        _moved_memo[moved_key] = val
    return val


def list_remove(payload: dict, who: str = ""):
    """Remove lines: only lines the person sees (their own; anyone's for whoever sees everyone): another's is not found (H9)."""
    ids = {str(i) for i in payload.get("ids", [])}
    log = common.read_log()
    if "Id" not in log.columns or not ids:
        raise common.Refused(400, "Choose the rows to remove")
    from rules import rightcost
    rightcost.owned_or_404(ids)
    return {"removed": store.get().remove_list(ids, who=who)}


def list_download(options: dict = None, viewer=None):
    from rules import rightcost
    v = list_view(options or {}, rightcost.viewer_now() if viewer is None else viewer)
    rows = []
    for i in v["rows"]:
        row = {c: i["mill"].get(c) for c in v["columns"]}
        row.update({"Should-cost Rs/m": None if i["should_cost"] is None else round(i["should_cost"], 2),
                    "Mill price above should-cost Rs/m": None if i["gap"] is None else round(i["gap"], 2),
                    "Mill price above should-cost %": None if i["gap_pct"] is None else round(i["gap_pct"] * 100, 1),
                    "Should-cost with yarn moved Rs/m": None if i["simulated"] is None else round(i["simulated"], 2),
                    "Mill's sums": "" if i["sums"] is None else ("add up" if not i["sums"] else "; ".join(i["sums"])),
                    "Not costed because": "; ".join(i["problems"]), "Notes": "; ".join(i["notes"]),
                    "Placeholder rates used": ", ".join(i["placeholders"]), "Added on": i["added"]})
        rows.append(row)
    buf = io.BytesIO()
    pd.DataFrame(rows).to_excel(buf, index=False)
    return common.Download(buf.getvalue(), "RightPrice_fabric_list.xlsx")


def delete_saved(saved_id: str, who: str = ""):
    if list_remove({"ids": [saved_id]}, who=who)["removed"] == 0:
        raise common.Refused(404, "That row is no longer in the list")
    return {"deleted": True}
