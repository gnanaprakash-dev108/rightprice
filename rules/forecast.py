"""Stage 6: the yarn forecast and the budget view (GP's decision, 29 Nov 2026).

- Training runs in the background as a job of its own (a separate process, forecast_job.py, so no page waits for it):
  on demand, and when new data is kept or a setting changes. Each training is stored (yarn_forecast_run) with when it
  ran, on data through which month, every series' backtest (each model against the baseline) and its forecast.
- Each yarn of the yarn master takes its movement from one series (its reference): in the fibre's scope (Settings),
  the closest series that is on, has 24 months or more and runs to within 6 months of the newest such series (REF_RULE).
  A yarn's rate for a month ahead is today's rate (the rate master) times the reference's forecast for that month over
  its figure for this month, so the current cost stays today's should-cost and the budget moves only with the forecast.
- The budget view costs a set of fabrics (Right cost rows, a Fab group, fabric-list rows) on a previous month, today and
  a chosen month ahead, and with the latest mill cost sheets' inputs; every figure says which yarn prices it rests on.
Nothing here changes a rate, a verdict or a costing anyone else sees: it is a view. (Rule 2; a forecast is never a rate.)
"""
import datetime as dt
import io
import math
import os
import re
import subprocess
import sys
import threading

import pandas as pd

from rules import access, common, mill_cards, yarn_data
from foundation import clock
import data_dated
import data_yarn
import forecast as fc
import masters
import yarn_sources as ys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STALE_BEAT = 900                     # seconds with no sign of life: a training has stopped (the machine restarted)
REF_RULE = ("Each yarn takes its movement from one series: the closest to it (its count and kind, then its fibre) among "
            "the series of its fibre's scope that are on, have 24 months or more, and run to within 6 months of the newest "
            "of them. Its rate for a month ahead is today's rate (the rate master) times that series' forecast for the "
            "month over its figure for this month, so today's cost stays today's should-cost and the budget moves only "
            "with the forecast.")
RAW_COTTON = "Raw cotton (Shankar-6)"
_job = {"lock": threading.Lock(), "again": None, "proc": None}



def _this_month():
    return masters.month_of(clock.today_india())


def _add(month, k):
    n = fc.mi(month) + k
    return fc.mo(n)


def _stale(r):
    if r["status"] != "training" or not r.get("beat_at"):
        return False
    return (clock.utc_naive() - dt.datetime.fromisoformat(r["beat_at"])).total_seconds() > STALE_BEAT


def _settings_snapshot():
    st = data_yarn.settings()
    return {"sources_on": [k for k in ys.SOURCES if yarn_data.source_on(k, st)],
            "scopes": {f: list(yarn_data.scope_of(f, st)) for f in yarn_data.fibres(st)}}


def data_key():
    return f"{data_yarn.version('yarndata')}"


# ------------------------------------------------------------------ training, in the background
def start(why="asked for", who="", quiet=False, queued=False):
    """Start a training (one at a time: asked while one runs, it runs again once that one ends). Returns its state."""
    with _job["lock"]:
        running = [r for r in data_yarn.runs(5) if r["status"] == "training" and not _stale(r)]
        if running:
            _job["again"] = (why, who)
            return {"run_id": running[0]["id"], "already": True, "again": True}
        rid = data_yarn.new_run(why, who, data_key(), _settings_snapshot())
        if queued:
            _job["again"] = None
        env = dict(os.environ, OMP_NUM_THREADS="1", PYTHONUNBUFFERED="1")
        try:
            p = subprocess.Popen([sys.executable, os.path.join(HERE, "forecast_job.py"), str(rid)], cwd=HERE, env=env,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        except OSError as e:
            data_yarn.set_run(rid, done=True, status="failed", finished_at=data_yarn.now(), error=f"Could not start the training: {e}")
            raise common.Refused(500, f"The training could not be started: {e}")
        _job["proc"] = p
        import store
        threading.Thread(target=store.in_own("forecast-watch", _watch), args=(rid, p), daemon=True, name=f"rightprice-forecast-{rid}").start()
    return {"run_id": rid, "already": False}


def _watch(rid, p):
    """Wait for a training's process; one that ended without saying so is marked failed, with what it printed."""
    _, err = p.communicate()
    try:
        r = data_yarn.run(rid, full=False)
        if r and r["status"] == "training":
            data_yarn.set_run(rid, done=True, status="failed", finished_at=data_yarn.now(),
                              error=("The training stopped" + (f": {err.strip().splitlines()[-1]}" if err and err.strip() else "")
                                     )[:600])
    except Exception:
        pass
    with _job["lock"]:
        again = _job["again"]
    if again:
        try:
            start(*again, quiet=True, queued=True)     # it stays asked for (status says training) until the next one has begun
        except Exception:
            with _job["lock"]:
                _job["again"] = None


def train(rid):
    """The training itself (forecast_job.py runs it in its own process)."""
    series, meta = yarn_data.held()
    beat = {"t": 0}

    def progress(share, what):
        import time
        if time.time() - beat["t"] > 3:
            beat["t"] = time.time()
            data_yarn.set_run(rid, progress=f"{share * 100:.0f}%: {what}", beat_at=data_yarn.now())
    try:
        if not series:
            raise ValueError("No yarn price data is kept yet: read a source on the Data sources tab and keep it")
        res = fc.run(series, meta, progress=progress)
        res["sources"] = {s: meta.get(s, {}).get("source", "") for s in series}
        data_yarn.set_run(rid, done=True, status="done", finished_at=data_yarn.now(), data_through=res["data_through"], result=res,
                          progress="done")
    except Exception as e:
        data_yarn.set_run(rid, done=True, status="failed", finished_at=data_yarn.now(), error=f"{type(e).__name__}: {e}"[:600])
        raise


def status():
    """The latest trainings, and whether one is running now."""
    rs = data_yarn.runs(10)
    for r in rs:
        r["stale"] = _stale(r)
    last = data_yarn.run(None, full=False)
    proc = _job["proc"]
    busy = _job["again"] is not None or (proc is not None and proc.poll() is None)      # between one training and the next
    return {"runs": rs, "training": busy or any(r["status"] == "training" and not r["stale"] for r in rs),
            "latest": last and {k: last[k] for k in ("id", "finished_at", "data_through", "why", "asked_by")},
            "out_of_date": bool(last and last["data_key"] != data_key()), "rule": fc.RULE}


# ------------------------------------------------------------------ each yarn and its reference series
def _count(text):
    """The singles count of a yarn's count ('40S' 40, '60/2' 60, '2/100' 100, '82/2 Siro' 82, '75D' 75, '40 Lea' 40)."""
    nums = [int(n) for n in re.findall(r"\d+", str(text or ""))]
    if not nums:
        return None
    return max(nums) if "/" in str(text) and min(nums) <= 3 else nums[0]


def _nearest(c, options):
    return min(options, key=lambda o: (abs(o - c), o)) if c is not None and options else None



_SEMI = re.compile(r"^mkt\.cotton_yarn_cotton_\d+_s_semi_combed_([a-z0-9_]+)$")


def _semi_combed_spinner(meta):
    """The spinner whose semi-combed cotton series in the market file a cotton yarn rests on: the one with the most counts,
    the first by name on a tie (no spinner is named in the code: GP, 4 Dec 2026, "Repo clean-up"). None without such series."""
    counts = {}
    for s, m in meta.items():
        hit = _SEMI.match(s)
        if hit:
            counts.setdefault(hit.group(1), set()).add(_count(m.get("count")))
    return min(counts, key=lambda k: (-len(counts[k]), k)) if counts else None


SPINNER_SETTING = "cotton_spinner"      # a yarn setting (data_yarn): the spinner the cotton forecasts rest on, kept as chosen


def _spinners(meta):
    return sorted({hit.group(1) for hit in (_SEMI.match(s) for s in meta) if hit})


def cotton_spinner(meta, st=None):
    """The semi-combed spinner the cotton yarns' forecasts rest on, and whether the data would now pick another.
    Kept as data (the yarn setting cotton_spinner): first set to the data's pick before a reading is kept, so a later market
    load never moves every cotton forecast by itself; only an admin changes it (Yarn forecast > Settings). Until it is set
    (a server whose data has not changed since) the data's pick is used, which is the same. {chosen, data_pick, held,
    choices, differs, missing, words}."""
    st = data_yarn.settings() if st is None else st
    pick, held, choices = _semi_combed_spinner(meta), st.get(SPINNER_SETTING), _spinners(meta)
    chosen = held or pick
    differs = bool(held and pick and held != pick)
    missing = bool(held and held not in choices)
    name = lambda x: str(x).replace("_", " ").upper()
    words = None
    if missing:
        words = (f"The cotton forecasts rest on {name(held)}'s semi-combed series, which the data no longer holds: they use the "
                 "other cotton series until an admin chooses a spinner in Settings.")
    elif differs:
        words = (f"The cotton forecasts rest on {name(held)} (as chosen); the data now has more counts from {name(pick)}. "
                 "Nothing was switched: an admin can choose it in Settings.")
    return {"chosen": chosen, "data_pick": pick, "held": held, "choices": choices, "differs": differs, "missing": missing,
            "words": words}


def pin_cotton_spinner(meta, who):
    """Keep the spinner in use as data before new data is kept (once: never over an admin's choice). True when written."""
    if SPINNER_SETTING in data_yarn.settings():
        return False
    pick = _semi_combed_spinner(meta)
    return bool(pick) and data_yarn.set_setting(SPINNER_SETTING, pick, (who or "") + " (kept as in use before new data)")


def candidates(key, blend, count, fibre, scope, site, meta, st=None):
    """The series a yarn may take its movement from, closest first: [(series, why it is close)]."""
    if scope == 3:
        return [(f"mills.{key}", "our mills' prices for this yarn")]
    if scope == 2:
        return [(f"site.{site}.{key}", f"{site}'s prices for this yarn")]
    b = str(blend or "").lower()
    c = _count(count)
    out = []
    if fibre == "cotton" and "poly" not in b:
        for centre in ("coimbatore", "ahmedabad", "amritsar"):
            have = sorted({m.get("count") for s, m in meta.items() if s.startswith(f"txc.cone.{centre}.") and m.get("count")})
            n = _nearest(c, have)
            if n:
                out.append((f"txc.cone.{centre}.{n}s", f"cone combed cotton yarn {n}s, {centre.title()}, the nearest count to {count}"))
        spinner = cotton_spinner(meta, st)["chosen"]
        counts = sorted({_count(m.get("count")) for s, m in meta.items() if s.startswith("mkt.cotton_yarn_cotton_") and s.endswith("_semi_combed_" + spinner)}) if spinner else []
        n = _nearest(c, [k for k in counts if k])
        if n and c and c <= 50:
            out.append((f"mkt.cotton_yarn_cotton_{n}_s_semi_combed_{spinner}",
                        f"{spinner.replace('_', ' ').upper()} semi-combed {n}s (market file), the nearest count to {count}"))
        out.append(("wpi.cotton_yarn", "the wholesale price index of cotton yarn (every count)"))
    elif "poly" in b and "cotton" in b:
        out += [("wpi.pc_yarn", "the wholesale price index of polyester cotton blended yarn"),
                ("wpi.cotton_yarn", "the wholesale price index of cotton yarn")]
    elif fibre == "polyester":
        den = {}
        for s, m in meta.items():
            if s.startswith("mkt.polyester_yarn_") and "_sd_" in s:
                d = _count(m.get("count"))
                if d:
                    den.setdefault(d, s)
        n = _nearest(c, sorted(den))
        if n:
            out.append((den[n], f"polyester filament {n} denier, semi-dull (market file), the nearest to {count}"))
        out += [("wpi.texturised_yarn", "the wholesale price index of texturised and twisted yarn"),
                ("wpi.synthetic_yarn", "the wholesale price index of synthetic (polyester) yarn")]
    elif fibre == "viscose":
        out.append(("wpi.viscose_yarn", "the wholesale price index of viscose yarn"))
    elif fibre == "wool":
        out.append(("wpi.woollen_yarn", "the wholesale price index of woollen yarn"))
    return out


def raw_cotton_candidates():
    return [("cai.s6", "CAI's Shankar-6 spot rate"), ("rm.s6", "the rate master's Shankar-6 history"),
            ("mkt.raw_cotton_cotton_29_3_8_76_spot_shankar_6_29mm/3_8mic", "Shankar-6 in the market file"),
            ("txc.lint.s_6", "the Textile Commissioner's lint cotton S-6"), ("wpi.raw_cotton", "the wholesale price index of raw cotton")]


def choose(cands, res):
    """The reference among the candidates: forecast in this training (24 months or more), and running to within 6 months
    of the newest candidate that is. (series or None, why, the candidates with what became of each)."""
    got = res.get("series") or {}
    ok = [(s, w) for s, w in cands if s in got]
    newest = max((got[s]["last"] for s, _ in ok), default=None)
    said = []
    for s, w in cands:
        if s not in got:
            said.append({"series": s, "why": w, "used": False, "note": "not held, off, or fewer than 24 months"})
        elif fc.mi(newest) - fc.mi(got[s]["last"]) > 6:
            said.append({"series": s, "why": w, "used": False, "note": f"its data ends {masters.month_label(got[s]['last'])}, more than 6 months before the newest"})
        else:
            said.append({"series": s, "why": w, "used": False, "note": ""})
    pick = next((x for x in said if not x["note"]), None)
    if pick:
        pick["used"] = True
        return pick["series"], pick["why"], said
    return None, None, said


def _value_at(res_s, history, month):
    """The series' figure for a month: the month's own, else the latest before it (within the history), else its forecast
    (within the 12 months ahead). (value, 'actual'|'forecast', lo, hi) or None."""
    if res_s is None:
        return None
    if month <= res_s["last"]:
        past = [m for m in history if m <= month]
        if not past:
            return None
        return history[max(past)], "actual", None, None
    for f in res_s["forecast"]:
        if f["month"] == month:
            return f["value"], "forecast", f["lo"], f["hi"]
    return None


def _history(series_keys):
    """The months held of these series, as the training reads them (yarn_data.month_values: without GST where a month has both)."""
    return yarn_data.month_values(data_yarn.points(series=series_keys))


# what the page and the budget say where there is no prediction to show (UI review, 30 Nov 2026)
NO_FORECAST = "No forecast yet: the forecast has not been worked out"
FLAT_LABEL = "No better than today's price: shown flat"


def yarn_view(run=None):
    """Each yarn of the yarn master (and raw cotton): its fibre and scope, the series it rests on and why, the model used
    (or 'price stays as today', with why), its backtest against the baseline, and its rate for each of the 12 months
    ahead (today's rate times the series' movement), with the interval."""
    run = run if run is not None else data_yarn.run(None)
    res = (run or {}).get("result") or {}
    st = data_yarn.settings()
    meta = data_yarn.series_meta()
    now = _this_month()
    yr = common.get_masters()["Yarn_Rates"]
    rows = []
    pairs = []
    scoped = yarn_data.today_rates()        # today's rate: the scope's price in rupees a kilo where it holds one
    for _, r in yr.iterrows():
        if pd.isna(pd.to_numeric(r["Rate Rs/kg"], errors="coerce")):      # a yarn with no price yet (D14): left out
            continue
        key, fibre = str(r["Yarn key"]), yarn_data.fibre_of(r["Blend"])
        scope, site = yarn_data.scope_of(fibre, st)
        cands = candidates(key, r["Blend"], r["Count"], fibre, scope, site, meta, st)
        hit = scoped.get(key) if (scoped.get(key) or {}).get("rate") is not None else None
        pairs.append((key, hit["rate"] if hit else float(r["Rate Rs/kg"]), hit["basis"] if hit else str(r["Basis"]), fibre, scope, site, cands))
    pairs.append((RAW_COTTON, None, "", "cotton", yarn_data.scope_of("cotton", st)[0], "", raw_cotton_candidates()))
    hist = _history({s for p in pairs for s, _ in p[6]})
    for key, rate, basis, fibre, scope, site, cands in pairs:
        if key == RAW_COTTON and scope != 1:
            cands = raw_cotton_candidates()          # raw cotton has no mills' price: the public series
        ref, why, said = choose(cands, res)
        rs = (res.get("series") or {}).get(ref) if ref else None
        item = {"yarn": key, "fibre": fibre, "scope": scope, "scope_name": yarn_data.SCOPES[scope][0], "site": site, "today": rate,
                "basis": basis, "reference": ref, "reference_why": why, "candidates": said, "unit": "Rs/kg" if rate is not None else None}
        if rs is None:
            # no training yet: no figure ahead at all (a flat line shown as a prediction misled: the UI review of 30 Nov
            # 2026); after a training, a yarn with no series of its own is shown flat, and says so (flat_label)
            item.update(model="naive", model_label=fc.MODEL_LABEL["naive"],
                        why=("Price stays as today: " + ("no series of its own in this scope holds 24 months or more"
                                                         if cands else "no public series follows this yarn (no free monthly history was found)")
                             + ("" if run else "; and no training has been done yet")),
                        forecast=([{"month": _add(now, k), "rate": rate, "lo": None, "hi": None, "ratio": 1.0} for k in range(1, 13)] if run else
                                  [{"month": _add(now, k), "rate": None, "lo": None, "hi": None, "ratio": None, "why": NO_FORECAST} for k in range(1, 13)]) if rate else [],
                        backtest=None, data_through=None, ref_label=None, ref_unit=None, ref_source=None,
                        trained=bool(run), flat=bool(run), flat_label=FLAT_LABEL if run else None)
            rows.append(item)
            continue
        h = hist.get(ref, {})
        base = _value_at(rs, h, now)
        item.update(model=rs["chosen"], model_label=rs["chosen_label"], why=rs["why"], backtest=rs["models"], data_through=rs["last"],
                    ref_label=rs["label"], ref_unit=rs["unit"], ref_source=ys.SOURCES.get(meta.get(ref, {}).get("source"), {}).get("name")
                    or {"mills": "Our mills' prices", "site": "A price site's data"}.get(meta.get(ref, {}).get("source"), ""))
        fcs = []
        for k in range(1, 13):
            m = _add(now, k)
            v = _value_at(rs, h, m)
            if base is None or v is None:
                fcs.append({"month": m, "rate": None, "lo": None, "hi": None, "ratio": None,
                            "why": f"beyond the forecast's reach (data through {masters.month_label(rs['last'])}, 12 months ahead)"})
                continue
            ratio = v[0] / base[0]
            anchor = rate if rate is not None else v[0]
            mult = (rate / base[0]) if rate is not None else 1.0
            fcs.append({"month": m, "ratio": round(ratio, 5), "rate": round(anchor * ratio, 2) if rate is not None else round(v[0], 2),
                        "lo": None if v[2] is None else round(v[2] * mult, 2), "hi": None if v[3] is None else round(v[3] * mult, 2),
                        "series_value": v[0], "kind": v[1]})
        item["forecast"] = fcs
        item["now_value"] = base and base[0]
        item.update(trained=True, flat=rs["chosen"] == "naive", flat_label=FLAT_LABEL if rs["chosen"] == "naive" else None)
        rows.append(item)
    return rows


def page():
    """The Yarn forecast page: the training it shows, each yarn, every series' backtest, the rule."""
    run = data_yarn.run(None)
    res = (run or {}).get("result") or {}
    st = status()
    series = [{k: v for k, v in s.items() if k != "forecast"} for s in (res.get("series") or {}).values()]
    shown = run and {k: run[k] for k in ("id", "finished_at", "started_at", "data_through", "why", "asked_by", "settings")}
    access.add_names([shown], "asked_by")          # who asked for it: by name, the address in its hover (GP, 13 Dec 2026)
    return {"run": shown,
            "status": st, "rule": fc.RULE, "ref_rule": REF_RULE, "models": fc.MODEL_LABEL, "this_month": _this_month(),
            "trained": bool(run), "no_forecast": None if run else NO_FORECAST, "flat_label": FLAT_LABEL,
            "cotton_spinner": cotton_spinner(data_yarn.series_meta()),
            "yarns": yarn_view(run) if run else yarn_view({}), "series": sorted(series, key=lambda s: s["label"]),
            "too_short": res.get("too_short") or [], "origins": res.get("origins"), "backtest_from": res.get("backtest_from"),
            "drivers": res.get("drivers"), "features": res.get("features"), "seconds": res.get("seconds"),
            "caveats": ("Two limits of the test on past prices, said plainly: the wholesale price index's recent months are provisional "
                        "and revised later, and the test uses the index as revised now, not as it was first published; and the rule "
                        "picks a forecasting method from the same test that measures it (with four methods the chance of one passing "
                        "by luck is small)."),
            "note": ("A forecast never changes a rate or a verdict: it shows only on this page and the Budget view. Today's "
                     "should-cost follows each fibre's scope where the scope holds a price in rupees a kilo (our mills' prices, "
                     "a price site's), else the rate master's rate; the rate master itself is never changed.")}


def series_detail(key):
    """One series: its history (each month with its source), its forecast with the interval, and every model's backtest."""
    run = data_yarn.run(None)
    res = ((run or {}).get("result") or {}).get("series", {}).get(key)
    meta = data_yarn.series_meta().get(key)
    pts = data_yarn.points(series=[key])
    if not pts and not res:
        raise common.Refused(404, "There is no such series")
    by = {}
    for p in pts:
        by.setdefault(p["month"], []).append(p["value"])
    return {"series": key, "label": (meta or {}).get("label", key), "unit": (meta or {}).get("unit", ""), "note": (meta or {}).get("note", ""),
            "source": ys.SOURCES.get((meta or {}).get("source"), {}).get("name", (meta or {}).get("source", "")),
            "history": [[m, round(sum(v) / len(v), 4)] for m, v in sorted(by.items())], "result": res,
            "on": yarn_data.source_on((meta or {}).get("source")) if (meta or {}).get("source") in ys.SOURCES else True}


# ------------------------------------------------------------------ the budget view
def _fabrics(payload):
    """The fabrics asked for: Right cost rows by code, a Fab group's, or fabric-list rows by id."""
    from rules import rightcost
    v = rightcost.viewer_now()              # H6: the person's own quote lines (purchases are everyone's)
    rows = [r for r in rightcost.costs()["rows"] if v.sees_row(r)]
    codes = {str(c).strip() for c in (payload.get("codes") or []) if str(c).strip()}
    from rules import fab_groups
    group = fab_groups.norm(payload.get("group")) if str(payload.get("group") or "").strip() else ""
    ids = {str(i) for i in payload.get("list_ids") or []}
    pick = [r for r in rows if (codes and str(r["code"]) in codes) or (group and r.get("fab_group") == group)
            or (ids and r["source"] == "Fabric list" and str(r.get("id")) in ids)]
    if not (codes or group or ids):
        raise common.Refused(400, "Choose the fabrics: fabric codes, a Fab group, or rows of the fabric list")
    if not pick:
        raise common.Refused(404, "No Right cost row matches those fabrics")
    return pick[:500]


def _sheet_masters(m):
    """The rate master with the latest mill cost sheets' inputs (their drafts, yarn rates left out: the yarn comes from
    the forecast), in memory only. (masters or None, what changed, the drafts)."""
    import costsheet
    import store
    rows = store.get().read_sheets() or []
    if not rows:
        return None, [], []
    drafts = [d for d in costsheet.analyse(rows, m)["drafts"] if d["table"] != "Yarn_Rates"]
    if not drafts:
        return None, [], []
    m2 = {k: v.copy() for k, v in m.items()}
    log = costsheet.apply(m2, drafts, {d["id"] for d in drafts})
    return m2, [str(x) for x in log], drafts


def budget(payload: dict):
    """A set of fabrics on a previous month's yarn prices, today's, and a month ahead's (and with the latest mill cost
    sheets' inputs): each cost, the change and how much of it is yarn, and the yarn prices each figure rests on."""
    now = _this_month()
    month = str(payload.get("month") or _add(now, 6))[:7]
    prev = str(payload.get("previous") or _add(now, -12))[:7]
    if not re.fullmatch(r"\d{4}-\d{2}", month) or not (now < month <= _add(now, 12)):
        raise common.Refused(400, f"Choose a month from {masters.month_label(_add(now, 1))} to {masters.month_label(_add(now, 12))}")
    if not re.fullmatch(r"\d{4}-\d{2}", prev) or not ("2010-01" <= prev < now):
        raise common.Refused(400, "The previous month must be before this month, from 2010")
    fabs = _fabrics(payload)
    run = data_yarn.run(None)
    yarns = {y["yarn"]: y for y in yarn_view(run or {})}
    m = common.get_masters()
    dated = data_dated.table()
    hist = _history({y["reference"] for y in yarns.values() if y["reference"]})
    res = ((run or {}).get("result") or {}).get("series") or {}

    def rate_of(key, at):
        """(rate, basis words) of a yarn for a month: ahead from the forecast; before, a dated rate of that month, else
        today's rate moved by its series' own history."""
        y = yarns.get(key)
        today = y["today"]
        if at == now:
            return today, f"{key}: today's rate Rs {today:,.2f} ({y['basis']})", "today"
        if at > now:
            f = next((x for x in y["forecast"] if x["month"] == at), None)
            if not f or f.get("rate") is None:
                return today, f"{key}: today's rate Rs {today:,.2f}; " + ((f or {}).get("why") or "no forecast for that month"), "none"
            ref = f"{y['ref_label']} (data through {masters.month_label(y['data_through'])})" if y["reference"] else "no series"
            iv = f", 95% interval Rs {f['lo']:,.2f} to {f['hi']:,.2f}" if f.get("lo") is not None else ""
            return f["rate"], (f"{key}: Rs {f['rate']:,.2f} = today's Rs {today:,.2f} x {f['ratio']:.4f}, the movement of {ref}, "
                               f"{y['model_label'].lower()}; {y['scope_name']}{iv}" if y["reference"] else
                               f"{key}: Rs {today:,.2f}, {y['why']}"), "flat" if y.get("flat") else "forecast"
        hit = (dated.get(key) or {}).get(at)
        if hit:
            return float(hit["rate"]), f"{key}: dated rate of {masters.month_label(at)} Rs {float(hit['rate']):,.2f} ({hit['basis']})", "dated"
        rs = res.get(y["reference"]) if y["reference"] else None
        h = hist.get(y["reference"], {})
        a, b = _value_at(rs, h, at), _value_at(rs, h, now)
        if rs and a and b and min(h) <= at:
            r = today * a[0] / b[0]
            return r, (f"{key}: Rs {r:,.2f} = today's Rs {today:,.2f} x {a[0] / b[0]:.4f}, the movement of {y['ref_label']} from "
                       f"{masters.month_label(at)} to this month (no dated rate of that month)"), "series"
        return today, f"{key}: today's rate Rs {today:,.2f} (no dated rate of {masters.month_label(at)} and no series reaching back to it)", "today"

    def cost_on(f, at, mm):
        ch = dict(f["choices"] or {})
        keys = [k for k in (ch.get("Warp yarn"), ch.get("Weft yarn")) if k in yarns]
        table, words, kinds = {}, [], set()
        for k in dict.fromkeys(keys):
            r, w, kind = rate_of(k, at)
            table[k] = {at: {"rate": r, "basis": w}}
            words.append(w)
            kinds.add(kind)
        for side in ("Warp", "Weft"):
            if ch.get(f"{side} yarn price override"):
                words.append(f"{side} yarn: a typed price of Rs {ch[f'{side} yarn price override']} (kept as typed)")
        return masters.cost(ch, mm, on=at + "-01", dated=table)["total_per_m"], words, kinds

    m_sheet, sheet_log, sheet_drafts = _sheet_masters(m)
    on_card = {}

    def sheet_rates(mm):            # the sheets' drafts over the rates a row is costed on: its mill's card (IA v3 F), else Standard
        ck = getattr(mm, "card_key", None)
        if m_sheet is None or ck is None:
            return m_sheet
        if ck not in on_card:
            import costsheet
            m3 = {k: v.copy() for k, v in mm.items()}
            costsheet.apply(m3, sheet_drafts, {d["id"] for d in sheet_drafts})
            on_card[ck] = m3
        return on_card[ck]
    out, skipped = [], []
    for f in fabs:
        if not f.get("choices"):
            skipped.append({"code": f["code"], "why": "not costed (no construction)"})
            continue
        mm = mill_cards.masters_for(f.get("supplier"), m)     # the mill's rate card when the row names one (IA v3 F)
        try:
            p_cost, p_words, p_kinds = cost_on(f, prev, mm)
            c_cost, c_words, _ = cost_on(f, now, mm)
            n_cost, n_words, n_kinds = cost_on(f, month, mm)
            s_cost = cost_on(f, month, sheet_rates(mm))[0] if m_sheet is not None else None
        except Exception as e:
            skipped.append({"code": f["code"], "why": f"not costed on today's lists: {e}"})
            continue
        row = {"code": f["code"], "source": f["source"], "description": f.get("description"), "supplier": f.get("supplier"),
               "fab_group": f.get("fab_group"), "metres": f.get("metres"), "rates_card": mill_cards.label_of_masters(mm), "warp": (f["choices"] or {}).get("Warp yarn"),
               "weft": (f["choices"] or {}).get("Weft yarn"), "previous": round(p_cost, 2), "current": round(c_cost, 2),
               "predicted": round(n_cost, 2), "change_pct": round((n_cost / c_cost - 1) * 100, 2),
               "from_previous_pct": round((c_cost / p_cost - 1) * 100, 2), "yarn_part": round(n_cost - c_cost, 2),
               "rests_on": {"previous": p_words, "current": c_words, "predicted": n_words},
               # said in the main text (UI review, 30 Nov 2026): a figure that is today's only because nothing else exists
               "previous_is_today": p_kinds <= {"today"}, "flat": bool(n_kinds) and n_kinds <= {"flat", "today"}}
        if run is None:         # no training: no figure ahead (the month ahead would only repeat today's)
            row.update(predicted=None, change_pct=None, yarn_part=None, rests_on=dict(row["rests_on"], predicted=[NO_FORECAST]), flat=False)
        if s_cost is not None and run is not None:
            row.update(with_sheets=round(s_cost, 2), with_sheets_pct=round((s_cost / c_cost - 1) * 100, 2),
                       sheets_part=round(s_cost - n_cost, 2))
        out.append(row)

    def total(col):
        w = [(r[col], r["metres"] or 0) for r in out if r.get(col) is not None]
        mt = sum(x for _, x in w)
        return round(sum(v * x for v, x in w) / mt, 2) if mt else (round(sum(v for v, _ in w) / len(w), 2) if w else None)
    tot = {c: total(c) for c in ("previous", "current", "predicted", "with_sheets")}
    tot["previous_is_today"] = bool(out) and all(r["previous_is_today"] for r in out)
    tot["flat"] = sum(1 for r in out if r["flat"])
    if tot["current"]:
        if tot["predicted"] is not None:
            tot["change_pct"] = round((tot["predicted"] / tot["current"] - 1) * 100, 2)
        tot["from_previous_pct"] = round((tot["current"] / tot["previous"] - 1) * 100, 2) if tot["previous"] else None
        tot["with_sheets_pct"] = round((tot["with_sheets"] / tot["current"] - 1) * 100, 2) if tot["with_sheets"] else None
    return {"month": month, "month_label": masters.month_label(month), "previous": prev, "previous_label": masters.month_label(prev),
            "this_month": now, "rows": out, "skipped": skipped, "total": tot, "no_forecast": None if run else NO_FORECAST,
            "flat_label": FLAT_LABEL,
            "previous_note": (f"The same as today's: there is no dated yarn rate of {masters.month_label(prev)} and no price series "
                              "reaching back to it, so the previous month is costed on today's rates" if tot["previous_is_today"] else None),
            "weighted": "by metres" if any(r["metres"] for r in out) else "a plain average (no metres)",
            "sheets": sheet_log, "sheets_note": ("With the latest mill cost sheets' inputs: their drafts (the middle of the mills' "
                                                 "figures where they differ from the rate master), yarn rates left out, applied "
                                                 "in memory only: " + "; ".join(sheet_log)[:600]) if sheet_log else
            "No mill cost sheet changes a mill cost input (none brought in, or none differs from the rate master).",
            "run": run and {"id": run["id"], "finished_at": run["finished_at"], "data_through": run["data_through"]},
            "note": ("Every other rate (weaving, dyeing, finishing, wastage, overhead, margin) is today's; only the yarn moves, "
                     "so all of the change from today's cost to the month ahead comes from yarn, unless the mill cost sheets' "
                     "column says otherwise. Nothing here changes a rate or a verdict.")}


def budget_choices():
    """What the budget view offers: the months, the Fab groups, the fabric list's rows (codes only)."""
    from rules import rightcost
    now = _this_month()
    v = rightcost.viewer_now()              # H6
    rows = [r for r in rightcost.costs()["rows"] if v.sees_row(r)]
    groups = {}
    for r in rows:
        if r.get("fab_group"):
            g = groups.setdefault(r["fab_group"], {"code": r["fab_group"], "name": r.get("fab_group_name") or "", "fabrics": 0})
            g["fabrics"] += 1
    return {"months": [{"month": _add(now, k), "label": masters.month_label(_add(now, k))} for k in range(1, 13)],
            "previous": [{"month": _add(now, -k), "label": masters.month_label(_add(now, -k))} for k in range(1, 25)],
            "groups": sorted(groups.values(), key=lambda g: -g["fabrics"])[:300],
            "list_rows": [{"id": r["id"], "code": r["code"], "supplier": r["supplier"]} for r in rows if r["source"] == "Fabric list"][:300],
            "codes": len({r["code"] for r in rows})}


# ------------------------------------------------------------------ the disagreement / backtest report
def report():
    """The first disagreement and backtest report: every series, each model against the baseline; which pass GP's rule;
    where a model and the baseline disagree about the year ahead; what each yarn of the yarn master rests on."""
    run = data_yarn.run(None)
    if not run:
        return {"run": None, "rule": fc.RULE, "series": [], "passing": [], "disagree": [], "yarns": yarn_view({}), "origins": None,
                "backtest_from": None, "summary": "No training has been done yet: read and keep a source on Data sources (a training "
                                                  "starts by itself), or train the forecast."}
    res = run["result"] or {}
    series = list((res.get("series") or {}).values())
    passing = [s for s in series if s["chosen"] != "naive"]
    disagree = []
    for s in series:
        ch = s.get("change_12m") or {}
        for mname in ("seasonal_naive", "ar", "gbm"):
            v = ch.get(mname)
            if v is not None and abs(v) >= 5:
                disagree.append({"series": s["series"], "label": s["label"], "model": mname, "model_label": fc.MODEL_LABEL[mname],
                                 "change_12m": v, "used": s["chosen"] == mname, "gain": s["models"][mname]["gain"], "ci": s["models"][mname]["ci"]})
    disagree.sort(key=lambda d: -abs(d["change_12m"]))
    return {"run": {k: run[k] for k in ("id", "finished_at", "data_through", "settings")}, "rule": fc.RULE, "series": series,
            "passing": [{"series": s["series"], "label": s["label"], "model": s["chosen_label"], "gain": s["models"][s["chosen"]]["gain"],
                         "ci": s["models"][s["chosen"]]["ci"]} for s in passing],
            "disagree": disagree, "yarns": yarn_view(run), "origins": res.get("origins"), "backtest_from": res.get("backtest_from"),
            "summary": (f"{len(series)} series backtested on {res.get('origins')} monthly origins from "
                        f"{masters.month_label(res.get('backtest_from'))} (data through {masters.month_label(run['data_through'])}). "
                        f"{len(passing)} pass the rule for using a model" + (": " + ", ".join(s['label'] for s in passing) if passing else
                                                             "; every other series' forecast is 'price stays as today'") + ".")}


def report_xlsx():
    r = report()
    if not r["run"]:
        raise common.Refused(404, r["summary"])
    rows = []
    for s in r["series"]:
        m = s["models"]
        row = {"Series": s["label"], "Unit": s["unit"], "Fibre": s["fibre"], "Months held": s["months"], "From": s["first"], "Through": s["last"],
               "Origins tested": m["naive"]["origins"], "Baseline MAPE %": m["naive"]["mape"]}
        for k in ("seasonal_naive", "ar", "gbm"):
            row[f"{fc.MODEL_LABEL[k]}: MAPE %"] = m[k]["mape"]
            row[f"{fc.MODEL_LABEL[k]}: gain (points)"] = m[k]["gain"]
            row[f"{fc.MODEL_LABEL[k]}: 95% interval"] = f"{m[k]['ci'][0]:+.2f} to {m[k]['ci'][1]:+.2f}" if m[k]["ci"] else ""
        row.update({"Used": s["chosen_label"], "Why": s["why"], "12 months ahead, used (%)": s["change_12m"]["chosen"]})
        rows.append(row)
    yarns = [{"Yarn": y["yarn"], "Fibre": y["fibre"], "Scope": y["scope_name"], "Today Rs/kg": y["today"], "Rests on": y["ref_label"] or "",
              "Why that series": y["reference_why"] or "", "Data through": y["data_through"] or "", "Model": y["model_label"], "Why": y["why"],
              **{f"{masters.month_label(f['month'])} Rs/kg": f.get("rate") for f in y["forecast"]}} for y in r["yarns"]]
    buf = io.BytesIO()
    # every text is written as text: a series' or a site's name that starts with '=' is never taken for a formula
    with pd.ExcelWriter(buf, engine="xlsxwriter", engine_kwargs={"options": {"strings_to_formulas": False, "strings_to_urls": False}}) as xw:
        pd.DataFrame([{"": r["summary"]}, {"": r["rule"]}, {"": REF_RULE}]).to_excel(xw, sheet_name="About", index=False)
        pd.DataFrame(rows).to_excel(xw, sheet_name="Backtest", index=False)
        pd.DataFrame(r["disagree"] or [{"label": "No model disagrees with the baseline by 5% or more a year ahead"}]).to_excel(xw, sheet_name="Disagreements", index=False)
        pd.DataFrame(yarns).to_excel(xw, sheet_name="Yarns", index=False)
    return common.Download(buf.getvalue(), f"RightPrice yarn forecast backtest {clock.today_iso()}.xlsx")
