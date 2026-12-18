"""The brain (part F1, GP's decision of 1 Dec 2026): every purchase costed.

Purchases, Prices and Rates are the brain: real data, and what is learned from it. Every fabric code bought on a line that
counts in prices (a domestic bulk order in rupees per metre, priced and live; letters of intent (ZLOI), stock transfers,
imports and per-kg lines stay apart, as everywhere) in the last 12 months ending today is costed once, on the yarn rates
of its order month (stage 5: a dated rate where there is one, today's otherwise) and today's other rates, from its costing
choices (worked out from its PLM specification in the Fab library by pilot.py's rules, printing included: rules/purchases.py
recost). Codes of one construction costed on the same month share one costing. The results are kept in the database
(db/011_po_costing.sql, data_po_costing.py): Right cost's verdicts, the supplier pages, Purchases > Supplier, the
Dashboard and the fit by fabric type (the ranges every verdict rests on) are read from them. Before 1 Dec 2026 all of
these rested on the 1,696 fabrics of the first test (pilot/Pilot_Results.xlsx, now retired).

The work is done by a background job on a connection of its own (store.in_own), never by a page:
  1. what the costings rest on is read (the purchases of the period, each code's choices, the rates, the dated yarn rates);
  2. each distinct costing not held yet is costed and written, a few hundred to a transaction, with its progress, so a
     restart carries on where it stopped (a costing held is never costed twice: the job is resumable and incremental);
  3. the fit by fabric type is worked out from every costing with a price paid (dashboard.fit_stats);
  4. the verdict on each code's price paid (the negotiation brief's, costing.brief) is worked out where what it rests on
     moved, and the run ends: the pages then read the new figures, all at once (the version of 'costings' moves once).
A run starts after any change of what it rests on (a purchase file read, a Fab library upload, a rate or setting changed, a
dated yarn rate, the 12 months moving on), DEBOUNCE seconds after the last change, so a burst of edits is one run."""
import datetime as dt
import hashlib
import json
import os
import socket
import sys
import threading
import time
import traceback

import blends
import cost_table
import data_dated
import data_po_costing as dpc
import data_purchases as dp
import masters
import store
from foundation import clock
from rules import common, mills, rate_month  # rate_month: the rate card of a costing's month, By month (GP, 18 Dec 2026)

RUNNER = f"{socket.gethostname()}:{os.getpid()}"
DEBOUNCE = 5.0          # seconds of quiet after a change before a run starts
WATCH = 20.0            # seconds between looks at whether what the costings rest on has moved (a change made elsewhere)
CHUNK = 250             # costings (or codes) written per transaction
BEAT = 10.0             # seconds between a run's notes of its progress
RETRY = (2, 120)        # seconds before a failed run is tried again: the first wait, doubled up to the second
# the choices that do not change a costing (a code, its words, its mill, its price and metres): left out of its basis, so
# codes of one construction share one costing
NOT_COSTED_ON = ("Fabric code", "Description", "Supplier", "Quoted price (Rs/m)", "Order quantity (m)")
# the rate master's sheets no costing reads: a change to them (a cotton price added) costs nothing again
NOT_RATES = ("Cotton_Prices", "Market_Yarn", "Supplier_Benchmarks", "Change_Log", "README")
VENDOR_NO = mills.VENDOR_NO      # SAP's vendor number in front: the one rule (rules/mills.py, part P1)


def _now():
    return store._now()


def _sha(v):
    return hashlib.sha256(json.dumps(v, sort_keys=True, default=str).encode()).hexdigest()


def costed_on(sel):
    """The choices a costing rests on (no code, words, mill, price or metres)."""
    return {k: v for k, v in (sel or {}).items() if k not in NOT_COSTED_ON and v not in (None, "")}


def _plain(v):
    """A choice's value as two copies of one costing compare it: a number as a number (162 = 162.0 = "162"), a word stripped."""
    if isinstance(v, bool):
        return v
    try:
        return float(v)
    except (TypeError, ValueError):
        return str(v).strip()


def same_costing(a, b):
    """Whether two sets of choices give one costing (GP, 16 Dec 2026, Stage 1): what each rests on (costed_on), an old shade
    word read as its new name, numbers equal however they are written."""
    pa, pb = (costed_on(cost_table.shades_on_table(dict(x or {}))) for x in (a, b))
    return pa.keys() == pb.keys() and all(_plain(pa[k]) == _plain(pb[k]) for k in pa)


def mill_name(supplier):
    """A supplier as written in SAP ('1290201 MU ARC LTD'), as the rows show it ('MU Arc Ltd')."""
    return mills.plain_name(supplier).title()


# ------------------------------------------------------------------ what the costings rest on
_fp = {}            # id(rates) -> (the rates, their fingerprint): Standard's and each mill card's (IA v3 F)


def rates_fp(m=None):
    """A fingerprint of today's rates as a costing reads them: every sheet of the rate master but the ones no costing reads,
    and today's yarn prices from the Settings' scope (stage 6). Kept for the rate master object it was worked out on (a mill's
    card read into the rates, rules/mill_cards.py, is an object of its own: its fingerprint differs only where its figures do)."""
    m = m if m is not None else common.get_masters()
    hit = _fp.get(id(m))
    if hit is None or hit[0] is not m:
        h = hashlib.sha256()
        for name in sorted(m):
            if name in NOT_RATES:
                continue
            h.update(name.encode())
            h.update(m[name].to_csv(index=False).encode())
        if len(_fp) > 32:
            _fp.clear()
        hit = _fp[id(m)] = (m, h.hexdigest())
    from rules import yarn_data
    return _sha([hit[1], yarn_data.today_digest()])


def dated_fp(table):
    """{month: a fingerprint of that month's dated yarn rates} (a costing on a month reads only that month's)."""
    by = {}
    for yarn, months in table.items():
        for month, r in months.items():
            by.setdefault(month, []).append((yarn, r.get("rate"), r.get("basis"), r.get("id")))
    return {month: _sha(sorted(v)) for month, v in by.items()}


def inputs():
    """What the costings rest on now, cheaply (versions and fingerprints only): the purchase history (lines, choices,
    groups), today's rates, the dated yarn rates, the rate master's lists and the period (the last 12 months)."""
    from rules import fab_groups, purchases
    st = store.get()
    from rules import freight
    import engine
    return json.dumps([st.version(dp.KIND), common.rates_key(), data_dated.version(), purchases.lists_fingerprint(),
                       fab_groups.default_period(), freight.version(), engine.ARITHMETIC], default=str)


# ------------------------------------------------------------------ the purchases of the period, by code
_lines_memo = {"key": None, "val": None}


def lines():
    """(key, {code: [(po, item, date, supplier, qty, price, plant)]}): every line that counts in prices the history holds, by fabric
    code (each code bought is costed; its price paid and verdict rest on the last 12 months: window()). Kept while the
    purchase history is unchanged."""
    from rules import fab_groups
    st = store.get()
    win = fab_groups.default_period()
    key = (st.version(dp.KIND), win)
    if _lines_memo["key"] != key:
        with st.tx() as c:
            got = dp.counted_lines(c, "0001-01-01", "9999-12-31")
        by = {}
        for code, po, item, day, sup, qty, price, plant in got:
            by.setdefault(str(code), []).append((po, item, day, sup, float(qty), float(price), plant))
        _lines_memo.update(key=key, val=(_sha([win, len(got), key[0]]), by))
    return _lines_memo["val"]


def window(ls, win):
    """A code's lines dated in the period (GP's 12-month rule, 28 Nov 2026: what was paid rests on the last 12 months)."""
    return [x for x in ls if x[2] is not None and win[0] <= x[2] <= win[1]]


def by_mill_lines(ls, top=None, have=None, memo=None):
    """A code's lines by mill (IA v3 F5, GP's answer 26: each mill's lines on that mill's card): [(mill key, metres, card key
    or None, mill as named)], the mill named on the row (`top`, bought()'s) first, then by metres. `have`: the cards read once
    for the run (none: one group on Standard, no mill looked up); `memo`: {supplier as written: (mill key, card key)}."""
    from rules import mill_cards
    if not have:
        return [(None, sum(float(x[4]) for x in ls), None, top)]
    memo = {} if memo is None else memo
    out = {}
    for x in ls:
        if x[3] not in memo:
            memo[x[3]] = (mills.mill_key(str(x[3] or "")), mill_cards.card_key(x[3], have))
        mk, ck = memo[x[3]]
        g = out.setdefault(mk, [0.0, ck, x[3]])
        g[0] += float(x[4])
    first = memo.get(top, (None,))[0] if top is not None else None
    return [(mk, g[0], g[1], g[2]) for mk, g in sorted(out.items(), key=lambda kv: (kv[0] != first, -kv[1][0], kv[0] or ""))]


def by_mill(parts):
    """One code bought from mills on different cards (GP's answer 26): each card's costing weighed by its metres into one
    costing, as a row shows it and as the brief reads it. parts: [(card label, metres, shown, res)], most metres first.
    (shown, res, None), or (None, None, why) when a part could not be costed."""
    total = sum(p[1] for p in parts)
    if not total:
        return None, None, "no metres"
    for label, _, sh, res, err in parts:
        if sh is None or res is None:
            return None, None, f"{label}: {err or 'not costed'}"
    w = [(p[1] / total) for p in parts]
    wsum = lambda vals: sum(a * b for a, b in zip(w, vals))
    big_sh, big_res = parts[0][2], parts[0][3]
    names = list(dict.fromkeys(n for p in parts for n in p[2]["buckets"]))
    shown_ = dict(big_sh, should=round(wsum([p[3]["total_per_m"] for p in parts]), 2), per_kg=round(wsum([p[3]["per_kg"] for p in parts]), 1),
                  gsm=round(wsum([p[3]["gsm"] for p in parts]), 1), kg_per_m=wsum([p[2].get("kg_per_m") or 0.0 for p in parts]) or big_sh.get("kg_per_m"),
                  buckets={n: round(wsum([p[2]["buckets"].get(n) or 0.0 for p in parts]), 2) for n in names},
                  placeholders=list(dict.fromkeys(x for p in parts for x in p[2]["placeholders"])),
                  mills=[{"card": p[0], "metres": round(p[1], 2), "share": round(p[1] / total, 4), "should": p[2]["should"],
                          "buckets": p[2]["buckets"]} for p in parts])
    bnames = list(dict.fromkeys(b["name"] for p in parts for b in p[3]["buckets"]))

    def bucket(name):
        got = [next((b for b in p[3]["buckets"] if b["name"] == name), None) for p in parts]
        lines = list(dict.fromkeys(ln["name"] for b in got if b for ln in b["lines"]))
        amt = lambda b, ln: next((x["amount"] for x in (b or {}).get("lines", []) if x["name"] == ln), 0.0)
        return {"name": name, "amount": wsum([(b or {}).get("amount", 0.0) for b in got]),
                "lines": [{"name": ln, "amount": wsum([amt(b, ln) for b in got])} for ln in lines]}
    res_ = dict(big_res, total_per_m=wsum([p[3]["total_per_m"] for p in parts]), per_kg=wsum([p[3]["per_kg"] for p in parts]),
                gsm=wsum([p[3]["gsm"] for p in parts]), warp_kg=wsum([p[3]["warp_kg"] for p in parts]), weft_kg=wsum([p[3]["weft_kg"] for p in parts]),
                buckets=[bucket(n) for n in bnames], placeholders=list(shown_["placeholders"]))
    return shown_, res_, None


def bought(ls):
    """One code's purchases of the period: (metres, price paid a metre (their value over their metres), lines, the mill
    most of its metres came from as written)."""
    metres = sum(x[4] for x in ls)
    value = sum(x[4] * x[5] for x in ls)
    top = {}
    for x in ls:
        top[x[3]] = top.get(x[3], 0.0) + x[4]
    sup = max(top, key=lambda s: (top[s], s or "")) if top else None
    return metres, (round(value / metres, 2) if metres else None), len(ls), sup


# ------------------------------------------------------------------ a costing, as kept
def shown(res):
    """What a row shows of a costing."""
    from rules import app_settings
    return {"should": round(res["total_per_m"], 2), "per_kg": round(res["per_kg"], 1), "gsm": round(res["gsm"], 1),
            # its weight a metre (GSM x finished width): its freight in a price paid is this times the freight a kg (GP, 1 Dec 2026)
            "kg_per_m": app_settings.kg_per_m(res["gsm"], (res.get("inputs") or {}).get("width_in")),
            "buckets": {b["name"]: round(b["amount"], 2) for b in res["buckets"]}, "placeholders": list(res["placeholders"]),
            "rates_of": res.get("rates_of"), "fibres": (res.get("fibres") or {}).get("summary")}


def compact(res):
    """What the negotiation brief reads of a costing (costing.brief, quantity_check, _placeholder_share)."""
    return {"total_per_m": res["total_per_m"], "per_kg": res["per_kg"], "gsm": res["gsm"], "warp_kg": res["warp_kg"],
            "weft_kg": res["weft_kg"], "inputs": {k: v for k, v in res["inputs"].items() if isinstance(v, (int, float, str, bool)) or v is None},
            "rates_used": [{"Item": u.get("Item"), "Choice": u.get("Choice"), "Basis": u.get("Basis")} for u in res["rates_used"]],
            "buckets": [{"name": b["name"], "amount": b["amount"], "lines": [{"name": l["name"], "amount": l["amount"]} for l in b["lines"]]}
                        for b in res["buckets"]],
            "placeholders": list(res["placeholders"]), "rates_of": res.get("rates_of"), "fibres": (res.get("fibres") or {}).get("summary")}


def verdict_of(b):
    """What a row keeps of the brief: the stance, the range against should-cost, why the tool is unsure."""
    if b is None:
        return None
    return {"stance": b["stance"], "implausible": b["implausible"], "lo": b["band"]["lo"] * 100, "hi": b["band"]["hi"] * 100,
            "weak": b["weak"], "ask_first": b["ask_first"]}


# ------------------------------------------------------------------ the job
_job = {"thread": None, "seen": None, "since": 0.0, "done": None, "error": None, "run": None, "watch": None, "reason": None}
_lock = threading.Lock()


def ensure(reason=None):
    """Make sure a run is coming when what the costings rest on has moved since the last run of this process (cheap: a few
    versions). Called by the pages that read the costings, by the watch, and after a change (an upload read, a rate saved)."""
    try:
        key = inputs()
    except store.StoreUnavailable:
        return
    with _lock:
        if reason:
            _job["reason"] = reason
        if key == _job["done"] and not reason:
            return
        t = _job["thread"]
        if t is None or not t.is_alive():
            t = threading.Thread(target=store.in_own("brain", _worker), daemon=True, name="rightprice-brain")
            _job["thread"] = t
            t.start()


def stop_stale_runs():
    """At start: runs a restart cut short (no sign of life for a minute) say so, 'stopped', not 'working' for ever; the next
    run carries on from their work. How many."""
    try:
        with store.get().tx(write=dpc.STATUS) as c:
            return dpc.stop_stale(c, (clock.utc_naive() - dt.timedelta(seconds=max(4 * BEAT, 60))).isoformat(timespec="seconds"), _now())
    except Exception:
        return 0


def watch():
    """At start: a run now (it carries on where a restart left it), and a look every WATCH seconds for a change made
    elsewhere (another process, the 12 months moving on at midnight). The look is on a connection of its own, never the
    pages' (each time: before the database is in use, own_connection gives the store as it is)."""
    def loop():
        while True:
            try:
                with store.own_connection("brain-watch"):
                    ensure()
            except Exception:
                pass
            time.sleep(WATCH)
    with _lock:
        if _job["watch"] is not None:
            return
        stop_stale_runs()
        _job["watch"] = threading.Thread(target=loop, daemon=True, name="rightprice-brain-watch")
        _job["watch"].start()


def _worker():
    wait = RETRY[0]
    while True:
        try:
            key = inputs()
        except Exception:
            time.sleep(wait)
            continue
        with _lock:
            if key == _job["done"]:
                _job["thread"] = None
                return
            if key != _job["seen"]:
                _job["seen"], _job["since"] = key, time.monotonic()
            quiet = time.monotonic() - _job["since"]
            first = _job["done"] is None
        if not first and quiet < DEBOUNCE:      # a change just made: wait for the burst to end (the first run at start goes at once)
            time.sleep(min(DEBOUNCE - quiet, 1.0) + 0.05)
            continue
        try:
            done = _run(_job["reason"] or ("start" if first else "a change"))
            with _lock:
                _job["done"], _job["error"], _job["reason"] = done, None, None
            wait = RETRY[0]
        except Exception as e:
            print(f"RightPrice: the brain's costings could not be worked out; tried again in {wait} s:\n" + traceback.format_exc(limit=8),
                  file=sys.stderr, flush=True)
            try:                        # part F0: in the error log too, so it is seen without Azure
                from foundation import errors
                errors.note(e, source="background: the brain", request_id="", who="")
            except Exception:
                pass
            with _lock:
                _job["error"] = f"{type(e).__name__}: {e}"
            time.sleep(wait)
            wait = min(wait * 2, RETRY[1])


class _Progress:
    """A run's notes of how far it got (no lock, no version: written whatever else holds the store)."""

    def __init__(self, st, run_id):
        self.st, self.id, self.last = st, run_id, 0.0

    def __call__(self, force=False, **fields):
        now = time.monotonic()
        if not force and now - self.last < BEAT:
            return
        self.last = now
        with self.st.tx(write=dpc.STATUS) as c:
            dpc.set_run(c, self.id, alive_at=_now(), **fields)


def _run(reason):
    """One run (the module's note says what it does). Returns the inputs it ran on."""
    from rules import costing, dashboard, dated, fab_groups, purchases
    import pilot
    st = store.get()
    t0 = time.time()
    purchases.refresh_choices(wait=True)            # costing choices left stale (a restart, the 12 months moving on) first
    key = inputs()
    m = common.get_masters()
    table = data_dated.table()
    rfp, dfp = rates_fp(m), dated_fp(table)
    _, by = lines()
    codes = sorted(by)
    with st.tx() as c:
        fabs = dp.costing_inputs(c, codes)
        held, have = dpc.index(c), dpc.cost_bases(c)
    with st.tx(write=dpc.STATUS) as c:
        run_id = dpc.start_run(c, reason, _now(), RUNNER, key)
    note = _Progress(st, run_id)
    _job["run"] = run_id
    try:
        from rules import calculator as _calc
        _calc.start_placing("brain run")            # part F2: a start-up placing that failed, tried again (never stops the run)
    except Exception:
        pass
    try:
        with masters.costing_run():         # the purchase and PLM lines costed: a yarn no name finds added at Rs 1 (R4)
            return _work(st, note, run_id, t0, key, m, table, rfp, dfp, by, codes, fabs, held, have, costing, dashboard, dated, fab_groups,
                         purchases, pilot)
    except Exception as e:
        with st.tx(write=dpc.STATUS) as c:
            dpc.set_run(c, run_id, status="failed", error=f"{type(e).__name__}: {e}", finished_at=_now(), seconds=round(time.time() - t0, 1))
        raise
    finally:
        _job["run"] = None
        from rules import yarn_prices        # R4 (14 Dec 2026): yarns a background costing named that were not on the list
        yarn_prices.flush_quietly()


def _work(st, note, run_id, t0, key, m, table, rfp, dfp, by, codes, fabs, held, have, costing, dashboard, dated, fab_groups, purchases, pilot):
    # 1. what each code is costed on
    from rules import freight, mill_cards
    want, todo, combos = {}, {}, {}
    win = fab_groups.default_period()
    fh = freight.held()
    rated = {}
    have_cards, mill_memo = mill_cards.cards(), {}          # read once for the run (none: every code on Standard, as before)

    by_month = rate_month.on(m)     # rate card by month (GP, 18 Dec 2026): read once for the run

    def _by_month(month, ck):       # the month's versions a costing reads, when switched on (nothing when off)
        fp = rate_month.fingerprint(month, ck, m) if by_month else None
        return [] if fp is None else [fp]

    def card_rates(ck):             # (the rates a card's costings use, their fingerprint): Standard's for None (IA v3 F5)
        if ck not in rated:
            mm = mill_cards.masters_for_key(ck, m)
            rated[ck] = (mm, rfp if mm is m else rates_fp(mm))
        return rated[ck]
    for code in codes:
        f = fabs.get(code) or {}
        sel = json.loads(f["choices"]) if f.get("choices") else None
        problems = json.loads(f["problems"]) if f.get("problems") else ([] if f else ["not among the purchase history's fabrics"])
        inside = window(by[code], win)
        metres, price, n, sup = bought(inside)
        if sup is None:             # bought only before the last 12 months: named by the mill of its older purchases
            sup = bought(by[code])[3]
        om = dated.month_of([(x[2], x[4]) for x in inside])
        month = om["month"] if om else None
        on = costed_on(sel) if sel else None
        # IA v3 F5 (GP's answer 26): each mill's lines on that mill's card (Standard rates for a mill without one); a code bought
        # from mills on different cards is costed per card and weighed by metres into one costing. With no mill card, one group
        # on Standard: the basis is exactly as before
        groups = by_mill_lines(inside or by[code], sup, have_cards, mill_memo)
        card = None
        if not on:
            basis = None
        elif len({g[2] for g in groups}) <= 1:      # every mill on one card (Standard for all, without a card): as before
            ck = groups[0][2] if groups else None
            basis = _sha([on, month, card_rates(ck)[1], dfp.get(month)] + _by_month(month, ck))
            if basis not in have:
                todo[basis] = (on, month, ck)
            if ck is not None:
                card = {"key": ck, "label": mill_cards.label_of(ck)}
        else:       # mills on different cards: each mill's costing, the row's own mill first (its card is the brief's)
            parts = [(ck, met, _sha([on, month, card_rates(ck)[1], dfp.get(month)] + _by_month(month, ck)), mill_name(name)) for _, met, ck, name in groups]
            basis = _sha(["by mill", [(b, round(met, 4), name) for _, met, b, name in parts]])
            if basis not in have:
                combos[basis] = (on, month, parts)
                for ck, _, b, _ in parts:
                    if b not in have:
                        todo[b] = (on, month, ck)
            tot = sum(p[1] for p in parts) or 1.0
            card = {"key": parts[0][0], "label": "By mill: " + ", ".join(f"{name} ({mill_cards.label_of(ck)}) {met / tot:.0%}" for ck, met, _, name in parts),
                    "mills": [{"key": ck, "mill": name, "label": mill_cards.label_of(ck), "metres": round(met, 2)} for ck, met, _, name in parts]}
        row = {"code": code, "description": f.get("description") or "", "supplier": sup, "price": price, "metres": metres, "po_lines": n,
               "basis": basis, "problems": [] if on else (problems or ["no costing choices"]), "sel": sel, "om": om, "card": card}
        row["older"] = len(by[code]) - len(inside)
        # its freight a kilo (GP, 1 Dec 2026): each line's lane (supplier code and location, or mill group, to its plant) on its date
        # (a line before its lane's first rate takes that first rate: freight_from says from when, GP 2 Dec 2026)
        row["freight_kg"], row["freight_from"] = freight.per_kg_detail([(x[4], x[3], x[6], x[2]) for x in inside], fh) if inside else (None, None)
        row["code_basis"] = _sha([basis, f.get("spec_sha"), price, metres, n, sup, row["description"], row["problems"], om, row["older"], win,
                                  row["freight_kg"], row["freight_from"]] + ([card] if card else []))
        want[code] = row
    note(force=True, codes=len(codes), costs_total=len({r["basis"] for r in want.values() if r["basis"]}), costs_new=len(todo), costs_done=0,
         step=f"Costing {common.inr(len(todo))} constructions (of {common.inr(len(codes))} fabric codes bought)")
    # 2. each costing not held yet, costed once; written a few hundred to a transaction (a restart carries on from there)
    done, part, give_way = 0, [], common.GiveWay()
    for b, (on, month, ck) in todo.items():
        give_way()
        try:
            res = masters.cost(on, card_rates(ck)[0], on=month, dated=table)
            part.append({"basis": b, "month": month, "choices": on, "shown": shown(res), "res": compact(res), "error": None})
        except Exception as e:          # a choice no longer on today's lists
            part.append({"basis": b, "month": month, "choices": on, "shown": None, "res": None, "error": str(e)})
        if len(part) >= CHUNK:
            with st.tx(write=dpc.WORK) as c:
                dpc.add_costs(c, part, _now())
            done += len(part)
            part = []
            note(costs_done=done, step=f"Costing: {common.inr(done)} of {common.inr(len(todo))} constructions")
    if part:
        with st.tx(write=dpc.WORK) as c:
            dpc.add_costs(c, part, _now())
        done += len(part)
    if combos:          # a code bought from mills on different cards: its mills' costings weighed by metres (GP's answer 26)
        with st.tx() as c:
            got = dpc.costs_full(c, {p[2] for _, _, parts in combos.values() for p in parts})
        part = []
        for cb, (on, month, parts) in combos.items():
            sh, res, err = by_mill([(f"{name} ({mill_cards.label_of(ck)})", met, (got.get(b) or {}).get("shown"), (got.get(b) or {}).get("res"),
                                     (got.get(b) or {}).get("error")) for ck, met, b, name in parts])
            part.append({"basis": cb, "month": month, "choices": on, "shown": sh, "res": res, "error": err})
        for chunk in [part[i:i + CHUNK] for i in range(0, len(part), CHUNK)]:
            with st.tx(write=dpc.WORK) as c:
                dpc.add_costs(c, chunk, _now())
    note(force=True, costs_done=done, step="Writing each fabric code's costing")
    # 3. each code whose costing, specification or purchases moved: written again (its verdict too)
    moved = [code for code in codes if (held.get(code) or (None, None, None))[1] != want[code]["code_basis"]]
    for chunk in [moved[i:i + CHUNK] for i in range(0, len(moved), CHUNK)]:
        with st.tx() as c:
            specs = dp.specs_of_codes(c, chunk)
        rows = []
        for code in chunk:
            r = want[code]
            spec = json.loads(specs[code]) if specs.get(code) else None
            s = fab_groups.short_spec(spec) if spec else {}
            extra = {"om": r["om"], "older": r["older"], **({"card": r["card"]} if r["card"] else {}), "period": fab_groups.period()["label"], "freight_kg": r["freight_kg"], "freight_from": r["freight_from"], "plm_pattern": (s.get("pattern_name") or "").strip() or None,
                     "route_note": pilot.route_note(s, r["sel"]) if spec and r["sel"] else None,
                     "spec_columns": purchases._spec_columns(spec) if r["basis"] is None else None}
            rows.append(dict(r, extra=extra))
        with st.tx(write=dpc.WORK) as c:
            dpc.set_codes(c, rows, _now())
    gone = sorted(set(held) - set(codes))
    with st.tx(write=dpc.WORK) as c:
        if gone:
            dpc.drop_codes(c, gone)
        dpc.drop_unused_costs(c)
    # 4. the fit by fabric type, from every costing with a price paid
    note(force=True, step="Working out the fit by fabric type")
    with st.tx() as c:
        now_codes, costs = dpc.codes(c), dpc.costs_shown(c)
    # GP, 1 Dec 2026: a price paid includes freight and excludes GST, so it is set against should-cost plus its lanes' freight
    lite = stats_rows(now_codes, costs, m)
    fit = dashboard.fit_stats(lite, fab_groups.period())
    digest = _sha(fit)
    # 5. the verdicts whose costing, price, metres or fit moved
    todo_v = []
    for code, r in now_codes.items():
        cs = costs.get(r["basis"]) if r["basis"] else None
        if cs is None or cs["shown"] is None or r["price"] is None:
            vb = None
        else:
            vb = _sha([r["basis"], r["price"], r["metres"], digest, (r["extra"] or {}).get("freight_kg")])
        if vb != r["verdict_basis"] or (vb is not None and r["verdict"] is None):
            todo_v.append((code, vb))
    note(force=True, step=f"Working out {common.inr(len(todo_v))} verdicts")
    memo = {}

    def alt_cost(sel, mm, on=None, dated=None):         # the brief's other quantity band, costed once a run (on the code's card)
        k = (json.dumps(sel, sort_keys=True, default=str), on, getattr(mm, "card_key", None))
        if k not in memo:
            memo[k] = masters.cost(sel, mm, on=on, dated=table)
        return memo[k]
    nv = 0
    for chunk in [todo_v[i:i + CHUNK] for i in range(0, len(todo_v), CHUNK)]:
        need = {now_codes[code]["basis"] for code, vb in chunk if vb is not None}
        with st.tx() as c:
            got = dpc.costs_res(c, need)
        out = []
        for code, vb in chunk:
            give_way()
            r = now_codes[code]
            if vb is None:
                out.append((None, None, code))
                continue
            month, on, res = got[r["basis"]]
            res = dict(res, quote=r["price"] if r["price"] and r["price"] > 0 else None, total_per_m=res["total_per_m"] + freight_m(r, costs))
            try:
                mm = card_rates(((r.get("extra") or {}).get("card") or {}).get("key"))[0]
                b = costing.brief(res, mm, r["metres"] or None, (), dict(on), fit=fit, cost=alt_cost)
                out.append((verdict_of(b), vb, code))
            except Exception as e:
                out.append(({"stance": "error", "weak": [str(e)]}, vb, code))
        with st.tx(write=dpc.WORK) as c:
            dpc.set_verdicts(c, out)
        nv += len(out)
        note(verdicts_new=nv, step=f"Verdicts: {common.inr(nv)} of {common.inr(len(todo_v))}")
    # the run ends: the version moves once, and every page reads the new figures
    with st.tx(write=dpc.KIND) as c:
        dpc.set_run(c, run_id, status="done", step="", finished_at=_now(), alive_at=_now(), seconds=round(time.time() - t0, 1),
                    costs_done=done, verdicts_new=nv, fit=json.dumps(fit, default=str))
    return key


def freight_m(code_row, costs):
    """A code's freight a metre in its price paid: its kilos a metre times its lanes' freight a kilo (0 while not set)."""
    kg_m = ((costs.get(code_row["basis"]) or {}).get("shown") or {}).get("kg_per_m") or 0.0
    fk = (code_row.get("extra") or {}).get("freight_kg")
    return round(kg_m * fk, 2) if fk is not None else 0.0


def stats_rows(now_codes, costs, m):
    """The rows the fit by fabric type is worked out from: each code with a costing and a price paid (route, weave group,
    mill, metres, price, should-cost plus freight: what a price paid is set against, cost groups)."""
    group_of = dict(zip(m["Weaves"]["Weave"], m["Weaves"]["Weave group"]))
    out = []
    for code, r in now_codes.items():
        cs = costs.get(r["basis"]) if r["basis"] else None
        if cs is None or cs["shown"] is None or r["price"] is None or not r["metres"]:
            continue
        if (r.get("extra") or {}).get("route_note"):        # costed on another route than its PLM's: unreliable, in no fit (recheck 2)
            continue
        sh, ch = cs["shown"], cs["choices"]
        if blends.unconfirmed(ch, sh):                       # a blend on rates not confirmed yet: in no fit (blends.py)
            continue
        should = round(sh["should"] + freight_m(r, costs), 2)
        out.append({"code": code, "route": ch.get("Route"), "weave_group": group_of.get(ch.get("Weave"), ch.get("Weave")),
                    "supplier": r["supplier"], "metres": r["metres"], "price": r["price"], "should": should,
                    "gap_pct": round((r["price"] / should - 1) * 100, 1) if should else None, "buckets": sh["buckets"]})
    return out


# ------------------------------------------------------------------ what the pages read
def version():
    """Where the costings are at: moves once at the end of each run."""
    return store.get().version(dpc.KIND)


def status():
    """How far the job is: {working, pending, error, run (the one going or the last), last_done, counts}."""
    st = store.get()
    with st.tx() as c:
        runs, counts = dpc.runs(c, 5), dpc.counts(c)
    last = next((r for r in runs if r["status"] == "done"), None)
    going = next((r for r in runs if r["status"] == "working"), None)
    try:
        pending = inputs() != _job["done"]
    except store.StoreUnavailable:
        pending = False
    working = _job["run"] is not None
    for r in runs:
        r.pop("inputs", None)
    return {"working": working, "pending": pending and not working, "error": _job["error"], "run": going if working else None,
            "last_done": last, "runs": runs, "counts": counts}


def busy():
    """Whether the costings are being brought up to date (a run going, or one coming after a change)."""
    try:
        return _job["run"] is not None or inputs() != _job["done"]
    except store.StoreUnavailable:
        return False


_rows_memo = {"key": None, "val": None}
_rows_lock = threading.Lock()


def held():
    """(key, {code: as po_costing holds it}, {basis: as po_cost shows it}): the costings of the last run, read once each
    run (the version moves once a run). Asks for a run when what they rest on moved."""
    ensure()
    st = store.get()
    key = st.version(dpc.KIND)
    with _rows_lock:
        if _rows_memo["key"] == key:
            return _rows_memo["val"]
    with st.tx() as c:
        codes, costs = dpc.codes(c), dpc.costs_shown(c)
    val = (key, codes, costs)
    with _rows_lock:
        _rows_memo.update(key=key, val=val)
    return val


def fit():
    """The fit by fabric type of the last run (dashboard.fit_stats on every costing with a price paid), or None before any."""
    st = store.get()
    key = st.version(dpc.KIND)
    hit = _fit_memo.get("hit")
    if hit and hit[0] == key:
        return hit[1]
    with st.tx() as c:
        val = dpc.last_fit(c)
    _fit_memo["hit"] = (key, val)
    return val


_fit_memo = {}


_zloi_memo = {"key": None, "val": None}


def zloi():
    """{code: [its ZLOI lines of the last 12 months]}: letters of intent count in no figure (GP, 27 Nov 2026); a row lists
    them apart, and the supplier pages count the mills that sold on them."""
    from rules import fab_groups
    st = store.get()
    win = fab_groups.default_period()
    key = (st.version(dp.KIND), win)
    if _zloi_memo["key"] != key:
        with st.tx() as c:
            got = dp.outlier_lines(c)
        by = {}
        for code, po, item, day, typ, sup, qty, price in got:
            if day is not None and win[0] <= day <= win[1]:
                by.setdefault(str(code), []).append({"code": code, "date": day, "po": po, "item": item, "mill": mill_name(sup),
                                                     "metres": round(float(qty), 2), "price": round(float(price), 2)})
        _zloi_memo.update(key=key, val=by)
    return _zloi_memo["val"]


def freight_for(codes):
    """The freight a metre in a price paid for these fabric codes (GP, 1 Dec 2026: each code's kilos a metre times its lanes'
    freight a kilo): the median over those whose freight is set, or 0.0 where none is."""
    import statistics
    try:
        _, held_codes, costs = held()
    except Exception:
        return 0.0
    got = [freight_m(held_codes[x], costs) for x in codes if x in held_codes and (held_codes[x]["extra"] or {}).get("freight_kg") is not None]
    return round(statistics.median(got), 2) if got else 0.0


# ------------------------------------------------------------------ a quote costed as the brain costs (part F2, the Calculator)
def quote_costings(items, m=None):
    """The Calculator's rows costed by the brain (part F2, GP 3 Dec 2026: no second costing path). items: {key: (fabric code,
    costing choices or None[, the mill named on it[, own]])}. A row is costed on its mill's card, else Standard rates (IA v3 F5,
    rules/mill_cards.py); "card" says which. Returns {key: costing}, each:
      - for a fabric code the brain holds a costing of (bought in the last 12 months): that costing as it is kept, on the yarn
        rates of its order month (the same figures as the purchase's own row; "brain");
      - for such a code quoted by a mill on another card than its purchases' costing: the brain's choices and order month
        costed on the quote's card ("card");
      - else the row's own choices costed by the function the brain costs with (masters.cost on what a costing rests on,
        costed_on), on today's rates ("today"); so too a row marked own (a line changed and saved again in New cost:
        rules/calculator.py price_items) of a code the brain holds whose choices are not that costing's (same_costing): it shows
        the cost of its own saved choices, the figure New cost gave (GP, 16 Dec 2026, Stage 1). An uploaded quote of a code
        the brain holds stays on the brain's costing (part F2).
    Each: {"source", "shown" (shown()), "res" (compact(): what costing.brief reads), "full" (masters.cost's whole answer,
    "today" only), "choices" (what it was costed on), "month" (the order month, "brain" only), "route_note" (the brain's data
    conflict: no figure may be shown for it), "freight_kg" (the freight a kilo of that code's own lanes, or None), "error"}."""
    from rules import mill_cards
    m = m if m is not None else common.get_masters()
    try:
        _, held_codes, costs_ = held()
    except Exception:
        held_codes, costs_ = {}, {}
    out, want, recost = {}, {}, {}
    for key, item in items.items():
        code, sel = item[0], item[1]
        ck = mill_cards.card_key(item[2]) if len(item) > 2 else None
        mm = mill_cards.masters_for_key(ck, m)
        card = mill_cards.label_of_masters(mm)
        x = held_codes.get(str(code or "").strip()) if code else None
        cs = costs_.get(x["basis"]) if x and x.get("basis") else None
        own = bool(item[3]) if len(item) > 3 else False
        fkg = None
        if cs is not None and own and sel and not same_costing(sel, cs.get("choices")):
            # a line saved again in New cost on other choices than its code's purchases: on its own, its code's lanes' freight
            cs, fkg = None, (x.get("extra") or {}).get("freight_kg")
        if cs is not None and cs.get("shown") is not None:
            bcard = (x.get("extra") or {}).get("card") or {}
            if bcard.get("mills") or bcard.get("key") != ck:
                recost[key] = (x, cs, mm, card)         # the purchases were costed on another card: this mill's, on their month
            else:
                want[key] = (x, cs, card)
            continue
        if not sel:
            out[key] = {"source": "today", "shown": None, "res": None, "full": None, "choices": None, "month": None, "route_note": None,
                        "freight_kg": None, "error": "no costing choices", "card": card}
            continue
        on = costed_on(sel)
        try:
            res = masters.cost(on, mm)
            out[key] = {"source": "today", "shown": shown(res), "res": compact(res), "full": res, "choices": on, "month": None,
                        "route_note": None, "freight_kg": fkg, "error": None, "card": card}
        except Exception as e:
            out[key] = {"source": "today", "shown": None, "res": None, "full": None, "choices": on, "month": None, "route_note": None,
                        "freight_kg": None, "error": str(e), "card": card}
    if recost:
        table, memo = data_dated.table(), {}
        for key, (x, cs, mm, card) in recost.items():
            on, month, ext = cs.get("choices") or {}, cs.get("month"), x.get("extra") or {}
            k = (x["basis"], getattr(mm, "card_key", None))
            if k not in memo:
                try:
                    memo[k] = (masters.cost(dict(on), mm, on=month, dated=table), None)
                except Exception as e:
                    memo[k] = (None, str(e))
            res, err = memo[k]
            out[key] = {"source": "card", "shown": shown(res) if res else None, "res": compact(res) if res else None, "full": res,
                        "choices": on, "month": month, "route_note": ext.get("route_note"), "freight_kg": ext.get("freight_kg"),
                        "error": err, "card": card}
    if want:
        with store.get().tx() as c:
            got = dpc.costs_res(c, {x["basis"] for x, _, _ in want.values()})
        for key, (x, cs, card) in want.items():
            month, on, res = got.get(x["basis"], (cs.get("month"), cs.get("choices"), None))
            ext = x.get("extra") or {}
            out[key] = {"source": "brain", "shown": cs["shown"], "res": res, "full": None, "choices": on, "month": month,
                        "route_note": ext.get("route_note"), "freight_kg": ext.get("freight_kg"),
                        "error": None if res else "its costing is being worked out", "card": card}
    for key, item in items.items():         # the card's key beside its words: a page costing the row again uses the same rates
        if key in out:
            out[key]["card_key"] = mill_cards.card_key(item[2]) if len(item) > 2 else None
    return out
