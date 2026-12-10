"""Mill cost sheets: a mill's own figures for its fabrics, set beside the rate master, and the drafts that follow.
Nothing changes a rate until GP ticks a draft and applies it."""
import datetime as dt
import io
import pandas as pd
from rules import common
from rules import uploads as upload_log      # IA v3 part H: each file brought in gets its row on the Uploads page
import costsheet
import masters
import store
from foundation import clock


def _sheets():
    return store.get().read_sheets()


def _save_sheets(rows):
    store.get().write_sheets(rows)


def costsheet_template():
    rows, about, lists = costsheet.template()
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        rows.to_excel(xw, sheet_name="Cost sheet", index=False)
        about.to_excel(xw, sheet_name="Columns", index=False)
        lists.to_excel(xw, sheet_name="Lists", index=False)
    return common.Download(buf.getvalue(), "RightPrice mill cost sheet.xlsx")


def _analysed(rows, m=None):
    """The rows set beside the rates and the drafts that follow (answer 28): a row from a mill with a rate card is set beside
    that card, and its drafts are that card's (only that mill's figures behind them); the other mills' rows beside Standard
    rates, as before. A yarn rate is Standard's for every mill: its draft is every mill's middle, as before. With no card,
    exactly as before."""
    from rules import mill_cards
    m = m if m is not None else common.get_masters()
    if not rows:
        return {"rows": [], "drafts": []}
    if not mill_cards.cards():
        return costsheet.analyse(rows, m)
    by = {}
    for n, r in enumerate(rows):
        by.setdefault(mill_cards.card_key(r.get("Mill")), []).append(n)
    if list(by) == [None]:
        return costsheet.analyse(rows, m)
    items, drafts = [None] * len(rows), []
    for key, idx in by.items():
        mm = mill_cards.masters_for_key(key, m)
        a = costsheet.analyse([rows[n] for n in idx], mm)
        label = mill_cards.label_of_masters(mm)
        for n, item in zip(idx, a["rows"]):
            items[n] = dict(item, n=n, rates_card=label)
        if key is None:
            drafts += [dict(d, card=None) for d in a["drafts"] if d["table"] != "Yarn_Rates"]
        else:
            drafts += [dict(d, id=f"card:{key}|{d['id']}", card={"key": key, "label": label}, label=f"{d['label']} ({label})")
                       for d in a["drafts"] if mill_cards.card_drafts_ok(d)]
    drafts += [dict(d, card=None) for d in costsheet.analyse(rows, m)["drafts"] if d["table"] == "Yarn_Rates"]
    return {"rows": items, "drafts": sorted(drafts, key=lambda d: ((d["card"] or {}).get("label") or "", d["table"], d["label"]))}


def costsheet_view():
    """Every mill cost sheet row brought in, each set beside the rate master (or its mill's card), and the drafts that follow."""
    rows = _sheets()
    a = _analysed(rows)
    for item, r in zip(a["rows"], rows):
        item["id"], item["added"], item["upload"] = r.get("_id"), r.get("_added"), r.get("_upload")
        item["by"] = r.get("_by") or ""         # who brought it in: the signed-in person, or "AI assistant"
    return a          # numbers read from the rate master are numpy types: the web layer writes them as plain ones


@upload_log.logs("Mill cost sheet", counts=upload_log.costsheet_counts)
@common.one_at_a_time
def costsheet_upload(filename, data, who=""):
    try:
        book = pd.read_excel(io.BytesIO(data), sheet_name=None)
    except Exception:
        raise common.Refused(400, "This file is not an Excel workbook (.xlsx). Save the mill's sheet as Excel and upload it again")
    sheet = next((df for df in book.values() if costsheet.is_cost_sheet(df)), None)
    if sheet is None:
        raise common.Refused(400, "No sheet in this file has the cost sheet headings (Mill, Route, Weave, EPI, PPI, Overhead %, Margin %). "
                                 "Download the template and fill it in")
    new = [r for r in costsheet.read(sheet) if str(r.get("Mill") or "").strip() != "Example mill"]   # the template's example is not a mill
    if not new:
        raise common.Refused(400, "The sheet has the right headings but no rows (the template's example row is not counted)")
    now = clock.now_india().replace(tzinfo=None)            # its day ("_added") is a day in India
    upload = f"{filename or 'sheet'}, {clock.utc_naive():%d %b %H:%M}"          # stored with the rows: its form as before
    key = lambda r: (str(r.get("Mill") or "").strip().lower(), str(r.get("Fabric code") or "").strip().lower())
    fresh = {key(r) for r in new if str(r.get("Fabric code") or "").strip()}
    rows = _sheets()
    keep = [r for r in rows if key(r) not in fresh]      # a mill's sheet sent again takes the place of its earlier rows
    for n, r in enumerate(new):
        r["_id"], r["_added"], r["_upload"] = f"{now:%Y%m%d%H%M%S%f}{n:04d}", now.date().isoformat(), upload
        r["_by"] = who or ""
    _save_sheets(keep + new)
    a = _analysed(new)
    return {"added": len(new), "replaced": len(rows) - len(keep), "not_read": sum(1 for x in a["rows"] if x["problems"])}


@common.one_at_a_time
def costsheet_remove(payload: dict):
    ids, upload = {str(i) for i in payload.get("ids") or []}, payload.get("upload")
    rows = _sheets()
    keep = [r for r in rows if str(r.get("_id")) not in ids and not (upload and r.get("_upload") == upload)]
    _save_sheets(keep)
    return {"removed": len(rows) - len(keep)}


@common.one_at_a_time
def costsheet_apply(payload: dict, who: str = ""):
    """Write the drafts GP ticked into the rate master, after a dated copy of it. Nothing else changes."""
    chosen = {str(i) for i in payload.get("ids") or []}
    if not chosen:
        raise common.Refused(400, "Tick the drafts to apply")
    rows = _sheets()
    from rules import rates
    seen = rates.base_seen(payload)        # optional: the page's own guard is the figures it showed (expect, below)
    at, m = common.get_masters_at()
    rates.check_base(seen, at)
    drafts = _analysed(rows, m)["drafts"]
    picked = [d for d in drafts if d["id"] in chosen]
    if not picked:
        raise common.Refused(400, "Those drafts are no longer there; reload the page")
    # the figures the person was shown (expect: {draft id: {now, proposed}}): a draft that moved since (more sheets came
    # in, or a rate was changed) is not applied on the strength of figures nobody saw
    expect = payload.get("expect") if isinstance(payload.get("expect"), dict) else {}
    show = lambda d, v: f"{float(v) * 100:.1f}%" if d["pct"] else f"Rs {float(v):g}"
    moved = []
    unseen = [d["label"] for d in picked if d["id"] not in expect]
    if unseen:      # a page from before this check (an older copy of the screen) sends no figures: it is not trusted to
        raise common.Refused(409, "The figures shown for " + "; ".join(unseen) + " did not come with the request, so nothing was "
                                  "applied. Reload the page (it may be an older copy) and apply again.")
    for d in picked:
        e = expect[d["id"]]
        try:
            same = abs(float(e["now"]) - d["now"]) <= 1e-6 and abs(float(e["proposed"]) - d["proposed"]) <= 1e-6
        except (KeyError, TypeError, ValueError):
            same = False
        if not same:
            moved.append(f"{d['label']} is now {show(d, d['now'])} to {show(d, d['proposed'])}" + (
                f", not {show(d, e['now'])} to {show(d, e['proposed'])}" if isinstance(e, dict) and "now" in e and "proposed" in e else ""))
    if moved:
        raise common.Refused(409, "A draft has changed since it was shown (more sheets came in, or a rate was changed): " + "; ".join(moved)
                                  + ". Look at the drafts again; nothing was applied.")
    std = [d for d in picked if not d.get("card")]
    on_cards = {}
    for d in picked:
        if d.get("card"):
            on_cards.setdefault(d["card"]["key"], []).append(d)
    # every target checked first (Standard's and each card's), then all written: a refusal leaves nothing half applied
    log, kept = [], None
    m2 = {k: v.copy() for k, v in m.items()}
    if std:
        try:
            log = costsheet.apply(m2, std, chosen)
            masters.cost(dict(masters.EXAMPLE_ROW), m2)        # the rate master must still cost a fabric
        except Exception as e:
            raise common.Refused(400, f"Not applied, nothing changed: {e}")
    # answer 28: a draft from a mill with a card goes into that card (one version per card), never into Standard rates
    from rules import mill_cards

    def plans():
        out = []
        for key, ds in on_cards.items():
            try:
                plan = mill_cards.plan_drafts(key, ds)
            except common.Refused:
                raise
            except Exception as e:
                raise common.Refused(400, f"Not applied to {ds[0]['card']['label']}, nothing changed: {e}")
            out.append(dict(plan, reason="Mill cost sheet drafts applied: " + "; ".join(d["label"] for d in ds)))
        return out
    plans()                 # checked before anything is written
    if std:
        # Standard first: the cards are then checked again on the new Standard rates and written on it
        # the copy is taken only once the change is known to be good, and to the second, so none is overwritten
        # written only if the rates are still the version the drafts were checked on (a save since: 409, nothing applied)
        if store.missing():
            kept = masters.save(m2, reason="Mill cost sheet drafts applied: " + "; ".join(map(str, log))[:500], who=who,
                                backup=f" before mill cost sheet {dt.datetime.now():%Y%m%d-%H%M%S}")
        else:
            rates.save_masters(m2, reason="Mill cost sheet drafts applied: " + "; ".join(map(str, log))[:500], who=who,
                               base=seen if seen is not None else at, seen=seen)
            kept = f"rate version {at}, kept in the database" if at is not None else None
        common._cache.pop("#rates", None)
        from rules import brain
        brain.ensure("rates")           # every purchase costed again on the new rates, in the background (part F1)
    if on_cards:
        try:
            log += mill_cards.write_drafts(plans(), who=who)
        except common.Refused as e:
            if not std:
                raise
            raise common.Refused(e.status_code, f"Standard rates' drafts were saved ({'; '.join(map(str, log))}); the mill cards' "
                                                f"drafts were not: {e.detail}")
    return {"applied": log, "backup": kept}
