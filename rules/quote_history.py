"""Part F2.5, quote history and expiry (GP, 4 Dec 2026).

Every quote a mill gives for a code is kept (db/060_quote_history.sql): Right cost's rows hold the quotes until an admin
clears an upload; the history keeps each as it came in, so a fabric's page still shows what each mill quoted after Clear.
A mill's latest quote of a code is its row added last (by numeric id, as calculator.id_order).

A mill's latest quote is flagged "Re-quote" (ask the mill to quote again) when:
- it is older than the setting calc_requote_days (90 by default; an admin's, on Uploads > Settings), or
- the yarn rates it rests on have moved beyond the band since its date: RightPrice's own dated yarn rates of its warp and
  weft (the What-if's own index for a fabric, an empty basket: whatif._own_value), or a published reference index typed in
  on What-if step 5 (each one with a reading on or before both days). The band is the setting calc_requote_band_pct (3% by
  default, as the index clause's), and the index clause's own rule applies (yarn_claim.index_linked): inside the band
  nothing; beyond it, with the setting calc_index_band "beyond" (GP's default), only the part beyond the band; the rupees a
  metre it is worth on the should-cost are said, from the yarn's own Rs a metre and its line carry.

Each reason is said in plain words. Read only, except keep() (called by the desk's sync, under its lock)."""
import datetime as dt
import json
import threading

import data_quote_history as dqh
import data_yarn_claim as dy
import store
from rules import calculator, common, fab_groups, mill_cards, walkaway, yarn_claim as yc

DAYS_DEFAULT, BAND_DEFAULT = 90, 3.0
_memo = {"key": None, "val": None}
_memo_lock = threading.Lock()
_costed = {"key": None, "val": {}}     # the engine's costing of each (choices, order month), kept while Right cost's figures
                                        # and the dated rates stay: a change of the settings or an index re-flags without it


def _costed_memo():
    from rules import rightcost
    rk = rightcost._costs_memo.get("key")
    if rk is None:
        return {}
    k = (rk, store.get().version("dated"))
    with _memo_lock:
        if _costed["key"] != k:
            _costed.update(key=k, val={})
        return _costed["val"]


def settings():
    s = calculator.settings()
    return {"days": int(s.get("calc_requote_days", DAYS_DEFAULT)), "band_pct": float(s.get("calc_requote_band_pct", BAND_DEFAULT)),
            "mode": s.get("calc_index_band", "beyond")}


def _now():
    return store._now()


def snapshot(r):
    """A quote as it is kept: what it was when it came in."""
    nr = walkaway.left_out(r)
    return {"quote_id": str(r["id"]), "code": str(r.get("code")), "mill_key": walkaway.mill_of(r), "mill": r.get("supplier") or "",
            "items_group": r.get("items_group") or "", "quoted_on": str(r.get("added") or "")[:10], "price": r.get("price"),
            "price_written": r.get("quote_written"), "metres": r.get("metres"), "upload": r.get("upload") or "",
            "owner_email": r.get("owner_email") or "",          # H2: the line's owner, kept with it (db/180)
            "facts": {"terms_words": r.get("terms_words"), "should_delivered": None if nr else r.get("should_delivered"),
                      "sure": calculator.sure(r) and not nr, "left_out": nr}}


def _to_keep(r, have):
    """Whether a quote goes to dqh.add: not kept yet, or kept with no owner while its line now has one (dqh.add fills it)."""
    kept = have.get(str(r["id"]))
    return kept is None or (kept == "" and bool(str(r.get("owner_email") or "").strip()))


def keep(rows, who=""):
    """Every quote of Right cost not kept yet, kept (once each). Called by desk.sync: after an upload is kept, after a quote is
    added, and before Clear. Answers how many were added."""
    qs = [r for r in rows if r.get("price") is not None and r.get("code") not in (None, "", "(no code)") and r.get("id") is not None]
    if not qs:
        return 0
    st = store.get()
    with st.tx() as c:
        have = dqh.kept_owners(c)
    new = [r for r in qs if _to_keep(r, have)]
    if not new:
        return 0
    at = _now()
    with st.tx(write=dqh.KIND) as c:
        for r in new:
            dqh.add(c, snapshot(r), who or "the Calculator", at)
    return len(new)


def keep_in(c, rows, who=""):
    """keep(), inside a transaction of the caller's (Clear's own: the quotes it removes are kept in the history in the same
    transaction, or nothing is cleared). Each quote once (quote_id is unique: a kept quote only takes its line's owner when it had none)."""
    have = dqh.kept_owners(c)
    at, n = _now(), 0
    for r in rows:
        if r.get("price") is not None and r.get("code") not in (None, "", "(no code)") and r.get("id") is not None and _to_keep(r, have):
            dqh.add(c, snapshot(r), who or "the Calculator", at)
            n += 1
    return n


def backfill(who="RightPrice (first start with quote history)"):
    """Every quote in Right cost now, kept once (at start: the quotes from before quote history came in). Idempotent: a quote
    already kept is left as it is. A failure never stops the start: it is in the error log, and the desk's next sync keeps them."""
    try:
        from rules import desk
        return keep(desk._calc_rows(), who)
    except Exception as e:  # noqa: BLE001
        from foundation import errors
        errors.note(e, source="quote history backfill", message=f"The quote history's first keeping failed: {type(e).__name__}: {e}")
        return None


# ------------------------------------------------------------------ the re-quote flag
def _day(v):
    try:
        return dt.date.fromisoformat(str(v)[:10])
    except (TypeError, ValueError):
        return None


def _pct(x):
    return f"{'+' if x > 0 else '−'}{abs(x) * 100:.1f}%"


def _moved_words(what, il, since, band, mode, change):
    part = "only the part beyond the band" if mode == "beyond" else "the whole move"
    return (f"{what} moved {_pct(il['move'])} since it was quoted ({common._day(since)}), beyond the ±{band:g}% band: about "
            f"Rs {common._inr(abs(change))} a metre {'more' if change > 0 else 'less'} on the should-cost ({part}).")


def own_move(mix, dated, since, today):
    """RightPrice's own index of a fabric's yarns on the quote's day and today: (then, now, None), or (None, None, words) when
    a yarn of its mix with a weight has no dated rate on or before one of the two days (whatif._own_value would leave that
    yarn out and weight the rest up: a move with no price changed). Every yarn needs a rate on both days, as a published
    index needs a reading on both. No yarn of the mix with any dated rate: (None, None, None), nothing to say."""
    from rules import whatif
    use = [(k, w) for k, w in ((mix.get("warp_key"), mix.get("warp_yarn") or 0.0), (mix.get("weft_key"), mix.get("weft_yarn") or 0.0)) if k and w > 0]
    if not use or not any(dated.get(k) for k, _ in use):
        return None, None, None
    for k, _ in dict(use).items():
        for day_ in (since, today):
            if whatif._at(dated.get(k, []), day_) is None:
                return None, None, f"Can't tell whether its yarn rates moved: no rate for {k} on {common._day(day_)}."
    return whatif._own_value({}, mix, dated, since), whatif._own_value({}, mix, dated, today), None


def _reasons(rows_, cfg, today):
    """{row key: [reason]} for these quotes (each a mill's latest): its age, its own yarn rates, each published index."""
    from rules import whatif
    import data_dated
    m = common.get_masters()
    with store.get().tx() as c:
        idx = [x for x in dy.indexes(c) if x["kind"] != "own"]
        rd = dy.readings(c)
        dated = {}
        for k, d, v in dy.dated_rates(c):
            dated.setdefault(k, []).append((d, float(v)))
    pts = {x["id"]: [(y["on_date"], float(y["value"])) for y in rd if y["index_id"] == x["id"]] for x in idx}
    table = None
    out = {}
    costed = _costed_memo()     # the engine's costing of each (choices, order month), worked out once
    for r in rows_:
        why, notes = [], []
        since = _day(r.get("added"))
        age = None if since is None else (today - since).days
        if age is not None and age > cfg["days"]:
            why.append({"kind": "age", "days": age, "words": f"Quoted {common._day(since.isoformat())}, {age} days ago: older than {cfg['days']} days."})
        if since is not None and not walkaway.left_out(r) and r.get("should") is not None and (r.get("cost_choices") or r.get("choices")):
            try:
                if r.get("cost_month") and table is None:
                    table = data_dated.table()
                ck = (json.dumps(r.get("cost_choices") or r.get("choices"), sort_keys=True, default=str), r.get("cost_month"), mill_cards.card_key(mill_cards.mill_of_row(r)))
                if ck not in costed:
                    costed[ck] = whatif.costed(r, m, table)
                ch, now = costed[ck]
            except Exception:           # a costing the engine refuses today: only its age is checked
                ch, now = None, None
            if now is not None:
                yarn, cry = yc.bucket(now, "Yarn"), yc.carry(now)
                line = lambda n: sum(x["amount"] for b in now["buckets"] for x in b["lines"] if x["name"].split(": ")[0] == n)   # "Warp yarn: <yarn>" on a side of several yarns
                mix = {"warp_key": ch.get("Warp yarn"), "weft_key": ch.get("Weft yarn"), "warp_yarn": line("Warp yarn"), "weft_yarn": line("Weft yarn")}
                b_, n_, cant = own_move(mix, dated, since.isoformat(), today.isoformat())
                if cant:
                    notes.append({"kind": "yarn unknown", "words": cant})
                if b_ and n_:
                    il = yc.index_linked(yarn, cry, r["should"], b_, n_, cfg["band_pct"], cfg["mode"])
                    if not il["within"]:
                        names = " and ".join(dict.fromkeys(k for k in (mix["warp_key"], mix["weft_key"]) if k))
                        why.append({"kind": "yarn", "move_pct": round(il["move"] * 100, 2), "change": round(il["change"], 2),
                                    "words": _moved_words(f"The yarn rates it rests on ({names})", il, since.isoformat(), cfg["band_pct"], cfg["mode"], il["change"])})
                for x in idx:
                    hb, hn = whatif._at(pts[x["id"]], since.isoformat()), whatif._at(pts[x["id"]], today.isoformat())
                    if not hb or not hn or not hb[1]:
                        continue
                    il = yc.index_linked(yarn, cry, r["should"], hb[1], hn[1], cfg["band_pct"], cfg["mode"])
                    if not il["within"]:
                        why.append({"kind": "index", "index": x["name"], "index_id": x["id"], "move_pct": round(il["move"] * 100, 2),
                                    "change": round(il["change"], 2),
                                    "words": _moved_words(f"The {x['name']}" + ("" if str(x["name"]).lower().endswith("index") else " index"), il, since.isoformat(), cfg["band_pct"], cfg["mode"], il["change"])})
        out[walkaway.key(r)] = {"age": age, "reasons": why, "notes": notes}
    return out


def _current_for_anyone():
    """Every quote line that is a mill's latest quote of its code for anyone (H8): the latest among everyone's lines, and the
    latest among each owner's own lines (a Buyer's line replaced by another person's newer quote is still theirs to re-quote)."""
    from rules import rightcost
    every = walkaway.rows(rightcost.EVERYONE)
    out = {walkaway.key(r): r for r in walkaway.latest(every)}
    for o in sorted({r.get("owner_email") or "" for r in every} - {""}):
        for r in walkaway.latest(viewer=rightcost.Viewer(o, False)):
            out.setdefault(walkaway.key(r), r)
    return list(out.values())


def flags(rows_=None):
    """{key: {age, reasons, requote}} for every mill's latest quote of each code (or of these rows), kept while nothing it
    rests on changes (Right cost's figures, the settings, today, the indexes, the dated yarn rates). Worked out over every line
    that is current for anyone, once for everyone; each reader looks up only the keys of its own rows (H8)."""
    from rules import rightcost
    cfg, today = settings(), fab_groups.today()
    st = store.get()
    memo = None
    if rows_ is None:
        memo = (rightcost._costs_memo.get("key"), tuple(sorted(cfg.items())), today, st.version(dy.KIND), st.version("dated"))
        with _memo_lock:
            if _memo["key"] == memo and memo[0] is not None:
                return _memo["val"]
        rows_ = [r for r in _current_for_anyone() if r.get("price") is not None]
    got = _reasons(rows_, cfg, today)
    for v in got.values():
        v["requote"] = bool(v["reasons"])
    if memo is not None:
        with _memo_lock:
            _memo.update(key=memo, val=got)
    return got


def requote_view(mill="", viewer=None):
    """GET /api/quotes/requote: each mill's latest quote of each code (the viewer's lines, H6), the ones to re-quote first, each
    reason in words."""
    cfg = settings()
    lt = [r for r in walkaway.latest(viewer=viewer) if r.get("price") is not None]
    if mill:
        from rules import mills
        mk = mills.mill_key(mill) or mill
        lt = [r for r in lt if walkaway.mill_of(r) == mk]
    fl = flags()
    out = []
    for r in lt:
        f = fl.get(walkaway.key(r)) or {"age": None, "reasons": [], "requote": False}
        out.append({"key": walkaway.key(r), "code": r.get("code"), "mill": r.get("supplier") or walkaway.mill_of(r), "mill_key": walkaway.mill_of(r),
                    "items_group": r.get("items_group"), "quoted_on": r.get("added"), "quote": r.get("price"), "age": f["age"],
                    "requote": f["requote"], "reasons": f["reasons"], "notes": f.get("notes") or [], "why": " ".join(x["words"] for x in f["reasons"])})
    out.sort(key=lambda x: (not x["requote"], -(x["age"] or 0), str(x["code"]), x["mill"]))
    n = sum(1 for x in out if x["requote"])
    return {"rows": out, "count": n, "quotes": len(out), "days": cfg["days"], "band_pct": cfg["band_pct"], "mode": cfg["mode"],
            "line": (f"{n} of {len(out)} latest {'quote' if len(out) == 1 else 'quotes'} to re-quote: older than {cfg['days']} days, or the yarn "
                     f"rates or a published index they rest on moved beyond ±{cfg['band_pct']:g}% since.")}


# ------------------------------------------------------------------ a fabric's history
def history_view(code, viewer=None):
    """GET /api/quotes/history?code=: every quote of a code, every mill, the newest first; each mill's latest marked, with its
    re-quote flag. A quote cleared from Right cost is still here, as it came in (its figures then). Only the viewer's lines and
    kept quotes (H6: each kept with its line's owner)."""
    from rules import rightcost
    viewer = rightcost.viewer_now() if viewer is None else viewer
    code = str(code or "").strip()
    if not code:
        raise common.Refused(400, "Give the fabric code")
    live = [r for r in walkaway.rows(viewer, shared=True) if str(r.get("code")) == code]     # a shared line's history opens too
    with store.get().tx() as c:
        kept = [k for k in dqh.of_code(c, code) if viewer.sees_line(k.get("owner_email"), k.get("quote_id"))]
    if not live and not kept:
        raise common.Refused(404, f"No quote of {code[:40]} is kept")
    out, seen = [], set()
    for r in live:
        nr = walkaway.left_out(r)
        seen.add(str(r["id"]))
        out.append({"key": walkaway.key(r), "quote_id": str(r["id"]), "mill_key": walkaway.mill_of(r), "mill": r.get("supplier") or walkaway.mill_of(r),
                    "items_group": r.get("items_group"), "quoted_on": r.get("added"), "price": r.get("price"), "price_written": r.get("quote_written"),
                    "metres": r.get("metres"), "upload": r.get("upload"), "terms_words": r.get("terms_words"),
                    "should_delivered": None if nr else r.get("should_delivered"), "gap": None if nr else r.get("gap"),
                    "sure": calculator.sure(r) and not nr, "left_out": nr, "in_right_cost": True})
    for k in kept:
        if k["quote_id"] in seen:
            continue
        f = k["facts"] or {}
        sd = f.get("should_delivered")
        out.append({"key": None, "quote_id": k["quote_id"], "mill_key": k["mill_key"], "mill": k["mill"] or k["mill_key"], "items_group": k["items_group"] or None,
                    "quoted_on": k["quoted_on"] or None, "price": k["price"], "price_written": k["price_written"], "metres": k["metres"],
                    "upload": k["upload"] or None, "terms_words": f.get("terms_words"), "should_delivered": sd,
                    "gap": None if sd is None or k["price"] is None else round(k["price"] - sd, 2), "sure": bool(f.get("sure")),
                    "left_out": bool(f.get("left_out")), "in_right_cost": False})
    order = lambda x: calculator.id_order({"id": x["quote_id"]})
    out.sort(key=lambda x: -order(x))
    latest = {}
    for x in out:
        latest.setdefault(x["mill_key"], x["quote_id"])
    live_latest = [r for r in live if latest.get(walkaway.mill_of(r)) == str(r["id"]) and r.get("price") is not None]
    fl = flags(live_latest) if live_latest else {}
    for x in out:
        x["latest"] = latest.get(x["mill_key"]) == x["quote_id"]
        f = fl.get(x["key"]) if x["key"] else None
        x["requote"] = bool(f and f["requote"])
        x["reasons"] = f["reasons"] if f else []
        x["notes"] = (f.get("notes") or []) if f else []
        x["age"] = f["age"] if f else None
    cfg = settings()
    return {"code": code, "rows": out, "mills": len(latest), "days": cfg["days"], "band_pct": cfg["band_pct"], "mode": cfg["mode"]}
