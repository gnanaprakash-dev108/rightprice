"""Stage 6: the yarn price data the forecast is trained on, and the settings around it (GP's decision, 29 Nov 2026).

- The sources (yarn_sources.SOURCES): each has an on/off switch in Settings; CAI and the Textile Commissioner are off until
  GP turns them on (the setting says why). A source that is off is not read, and what was kept from it is left out of
  the forecast (kept, not deleted).
- Reading a source (an admin action, on the screen or through the assistant): on the server, in the background, from the
  web (public addresses only) or from the copy saved with the code; the figures go into a review table first, as Bring
  in prices does, and are kept only when a person keeps them (never silently). Keeping them starts a training.
- Where the costing takes a yarn price for the forecast and the budget, per fibre (cotton, polyester, linen, viscose,
  wool, others, and any added later): 1 "RightPrice's combined dataset" (the public sources and the model), 2 "A price
  site's data" (Sootbazar, YarnPriceLive or another: typed, brought in through Bring in prices, or from its API with a key
  typed on the screen for that one call, never stored and never through the chat), 3 "Our mills' prices" (typed in a
  table). Defaults: cotton 1, every other fibre 3 (GP). Today's should-cost is not changed by any of this: the rate
  master's yarn rates stay its source.
Kept in the database only (data_yarn.py).
"""
import datetime as dt
import re
import threading
import traceback

from rules import access, common
from foundation import clock
import data_yarn
import masters
import price_import as pi
import yarn_sources as ys

SCOPES = {
    1: ("RightPrice's combined dataset", "The public sources that are on, and the model trained on them: no input from you"),
    2: ("A price site's data", "Sootbazar, YarnPriceLive or another price site: brought in as PDF or Excel (Bring in prices), "
                               "typed in, or from the site's own API with your key typed on the screen"),
    3: ("Our mills' prices", "The prices your mills give you, typed into the table on the Yarn forecast page"),
}
DEFAULT_SCOPE = {"cotton": 1}               # GP: cotton = scope 1; every other fibre = scope 3
SCOPE_SOURCES = {"mills", "site"}           # a person's own figures (typed or brought in), not a public source
STALE_BEAT = 600                            # seconds without a sign of life: a reading has stopped
_threads = {}



def fibre_of(blend):
    """The fibre of a yarn of the yarn master, from its blend: the first fibre it names (Polyester Cotton: polyester)."""
    b = str(blend or "").lower()
    for word, fibre in (("cotton", "cotton"), ("polyester", "polyester"), ("poly", "polyester"), ("linen", "linen"),
                        ("viscose", "viscose"), ("modal", "viscose"), ("wool", "wool")):
        if b.startswith(word) or b.startswith("organic " + word):
            return fibre
    for word, fibre in (("linen", "linen"), ("viscose", "viscose"), ("wool", "wool"), ("polyester", "polyester"), ("cotton", "cotton")):
        if word in b:
            return fibre
    return "others"


# ------------------------------------------------------------------ settings
def _settings():
    return data_yarn.settings()


def source_on(source, st=None):
    st = _settings() if st is None else st
    v = st.get("source:" + source)
    return ys.SOURCES[source]["on"] if v is None else bool(v)


def fibres(st=None):
    st = _settings() if st is None else st
    return ys.FIBRES + [f for f in (st.get("fibres_added") or []) if f not in ys.FIBRES]


def scope_of(fibre, st=None):
    """(scope 1, 2 or 3, the price site for scope 2)."""
    st = _settings() if st is None else st
    v = st.get("scope:" + fibre) or {}
    return int(v.get("scope") or DEFAULT_SCOPE.get(fibre, 3)), v.get("site") or ""


def sites(st=None):
    st = _settings() if st is None else st
    return st.get("sites") or []


def settings_view():
    """What Settings shows: every source with its switch (and why it is off), the scope of each fibre, the price sites,
    and the record of changes."""
    st = _settings()
    return {"sources": [dict(id=k, name=s["name"], what=s["what"], url=s["url"], terms=s["terms"], on=source_on(k, st), default_on=s["on"],
                             why_off="" if source_on(k, st) else (s["why_off"] or "Turned off in Settings."), local=k in ys.LOCAL,
                             saved_copy=[{"file": f, "taken": d, "from": u} for f, d, u in ys.SAVED.get(k, [])])
                        for k, s in ys.SOURCES.items()],
            "scopes": [{"scope": n, "name": a, "what": b} for n, (a, b) in SCOPES.items()],
            "fibres": [{"fibre": f, "scope": scope_of(f, st)[0], "site": scope_of(f, st)[1], "default": DEFAULT_SCOPE.get(f, 3),
                        "added": f not in ys.FIBRES} for f in fibres(st)],
            "sites": sites(st), "log": access.add_names(data_yarn.setting_log(), "by"),          # who: by name (GP, 13 Dec 2026)
            "cotton_spinner": _cotton_spinner(st),
            "note": ("These choices decide which yarn prices the Yarn forecast and the Budget view rest on, and today's should-cost "
                     "too: " + TODAY_RULE),
            "today": [{"yarn": k, **v} for k, v in sorted(today_rates().items())]}


def _cotton_spinner(st):
    from rules import forecast
    return forecast.cotton_spinner(data_yarn.series_meta(), st)


def _site_entry(s):
    name = re.sub(r"\s+", " ", str(s.get("name") or "")).strip()
    if not name or len(name) > 60:
        raise common.Refused(400, "A price site needs a name of up to 60 characters")
    out = {"name": name}
    for k in ("address", "api_url"):
        v = str(s.get(k) or "").strip()
        if v:
            if not re.match(r"^https?://", v):
                v = "https://" + v
            why = pi.not_public(v) if k == "api_url" else None
            if why:
                raise common.Refused(400, f"{name}'s API address: {why}")
        out[k] = v
    hn = str(s.get("header_name") or "").strip()
    if hn and (not re.fullmatch(r"[A-Za-z0-9-]{1,40}", hn) or hn.lower().startswith("x-ms-") or hn.lower() in ("cookie", "host")):
        raise common.Refused(400, f"{name}: that header name is not sent (letters, digits and hyphens; never sign-in, cookie or host headers)")
    out["header_name"] = hn
    if any(k in s and s[k] for k in ("key", "header_value", "api_key", "token")):
        raise common.Refused(400, "A price site's key is never kept: type it on the screen each time you call the site's API. Nothing was saved.")
    return out


def change_settings(payload: dict, who: str = ""):
    """Change the sources' switches, a fibre's scope, add a fibre, or the price sites. Each change is recorded."""
    st = _settings()
    changed = []
    for k, on in (payload.get("sources") or {}).items():
        if k not in ys.SOURCES:
            raise common.Refused(400, f"There is no source '{k}'")
        if data_yarn.set_setting("source:" + k, bool(on), who):
            changed.append(f"{ys.SOURCES[k]['name']}: {'on' if on else 'off'}")
    add = re.sub(r"\s+", " ", str(payload.get("add_fibre") or "")).strip().lower()
    if add:
        if not re.fullmatch(r"[a-z][a-z /-]{1,29}", add):
            raise common.Refused(400, "A fibre's name: letters, spaces, '/' or '-', 2 to 30 characters")
        if add not in fibres(st):
            data_yarn.set_setting("fibres_added", (st.get("fibres_added") or []) + [add], who)
            changed.append(f"fibre added: {add} (scope 3, our mills' prices, until it is changed)")
    if "sites" in payload:
        entries = [_site_entry(s) for s in payload.get("sites") or []]
        if len({e["name"].lower() for e in entries}) != len(entries):
            raise common.Refused(400, "Two price sites have the same name")
        if data_yarn.set_setting("sites", entries, who):
            changed.append("price sites: " + (", ".join(e["name"] for e in entries) or "none"))
    if "cotton_spinner" in payload:
        from rules import forecast
        cs = forecast.cotton_spinner(data_yarn.series_meta())
        pick = str(payload.get("cotton_spinner") or "").strip()
        if pick not in cs["choices"]:
            raise common.Refused(400, "Choose one of the spinners whose semi-combed cotton series the data holds")
        if data_yarn.set_setting(forecast.SPINNER_SETTING, pick, who):
            changed.append(f"cotton forecasts' spinner: {pick.replace('_', ' ').upper()}")
    known = fibres(_settings())
    site_names = {e["name"] for e in sites(_settings())}
    for f, v in (payload.get("fibres") or {}).items():
        if f not in known:
            raise common.Refused(400, f"There is no fibre '{f}' (add it first)")
        scope = int(v.get("scope") or 0)
        if scope not in SCOPES:
            raise common.Refused(400, "A fibre's scope is 1, 2 or 3")
        site = str(v.get("site") or "").strip()
        if scope == 2 and site not in site_names:
            raise common.Refused(400, f"Choose a price site for {f} (add the site first)")
        if data_yarn.set_setting("scope:" + f, {"scope": scope, "site": site if scope == 2 else ""}, who):
            changed.append(f"{f}: {SCOPES[scope][0]}" + (f" ({site})" if scope == 2 else ""))
    _today_reset()
    started = None
    if any(not c.startswith(("price sites", "fibre added")) for c in changed):
        from rules import forecast
        started = forecast.start("the settings changed", who, quiet=True)
    return {"changed": changed, "training": started}


# ------------------------------------------------------------------ what is held
def month_values(points):
    """{series: {month: value}}: several figures of a series in a month count as their average, those without GST only
    where the month has both (stage 5's rule; our mills' and the sites' prices say whether they include GST)."""
    by = {}
    for p in points:
        by.setdefault(p["series"], {}).setdefault(p["month"], []).append(p)
    out = {}
    for s, ms in by.items():
        for m, ps in ms.items():
            ex = [p for p in ps if not (p.get("detail") or {}).get("gst")] or ps
            out.setdefault(s, {})[m] = sum(p["value"] for p in ex) / len(ex)
    return out


def held():
    """{series: {month: value}} in force, and the series' meta, of the sources that are on and the person's own figures.
    Several figures of a series in one month (our mills' prices) count as their average."""
    st = _settings()
    on = [k for k in ys.SOURCES if source_on(k, st)] + sorted(SCOPE_SOURCES)
    meta = data_yarn.series_meta()
    series = month_values(data_yarn.points(sources=on))
    for s in series:
        if s not in meta:
            meta[s] = {"label": s, "unit": "", "fibre": "others", "kind": "price"}
    return series, meta


def held_summary():
    """Per source: its series, months, first and last month (all kept figures, whether the source is on or not)."""
    out = {}
    meta = data_yarn.series_meta()
    for p in data_yarn.points():
        s = out.setdefault(p["source"], {})
        x = s.setdefault(p["series"], {"series": p["series"], "label": meta.get(p["series"], {}).get("label", p["series"]),
                                       "unit": p["unit"], "months": set()})
        x["months"].add(p["month"])
    return {src: sorted(({"series": x["series"], "label": x["label"], "unit": x["unit"], "months": len(x["months"]),
                          "first": min(x["months"]), "last": max(x["months"])} for x in ss.values()), key=lambda r: r["label"])
            for src, ss in out.items()}


def page():
    """The Data sources tab: each source, what is held from it, the readings lately, and the review of one."""
    v = settings_view()
    summary = held_summary()
    for s in v["sources"]:
        rows = summary.get(s["id"], [])
        s["held"] = {"series": len(rows), "points": sum(r["months"] for r in rows), "first": min((r["first"] for r in rows), default=None),
                     "last": max((r["last"] for r in rows), default=None), "list": rows}
    fl = data_yarn.fetches()
    for f in fl:
        f["stale"] = _stale(f)
        f["source_name"] = ys.SOURCES.get(f["source"], {}).get("name", f["source"])
    return {"sources": v["sources"], "fetches": fl, "own": {k: summary.get(k, []) for k in sorted(SCOPE_SOURCES)}}


def _stale(f):
    if f["status"] != "reading" or not f.get("beat_at"):
        return False
    return (clock.utc_naive() - dt.datetime.fromisoformat(f["beat_at"])).total_seconds() > STALE_BEAT


# ------------------------------------------------------------------ reading a source, in the background
def _getter():
    def get(url, method="GET", form=None):
        r, _ = pi._get(url, timeout=40, method=method, fields=form)
        return r.content
    return get


def _read_local(source):
    from rules import dated
    if source == "market_file":
        import os
        path = dated.market_path()
        if not os.path.exists(path):
            raise ValueError("The market file in hand is not on this server")
        import paths
        refused = paths.made_up_refusal(path)      # the made-up copy the code carries is never kept as data
        if refused:
            raise ValueError(refused)
        pts, meta = ys.read_market_file(path, dated._market_month)
        return pts, meta, {"how": "the server's own data", "files": [{"file": os.path.basename(path)}]}
    pts, meta = ys.read_rate_master_cotton(common.get_masters()["Cotton_Prices"])
    return pts, meta, {"how": "the server's own data", "files": [{"file": "the rate master's Cotton_Prices"}]}


def _work(fid, source, how):
    beat = lambda text: data_yarn.set_fetch(fid, progress=text, beat_at=data_yarn.now())
    try:
        if source in ys.LOCAL:
            pts, meta, about = _read_local(source)
        elif how == "saved copy":
            pts, meta, about = ys.read_saved(source)
        else:
            pts, meta, about = ys.read_web(source, _getter(), progress=lambda d, n: beat(f"{d} of {n} days asked") if d % 10 == 0 else None)
        for p in pts:
            p["unit"] = meta.get(p["series"], {}).get("unit", "")
        data_yarn.set_fetch(fid, status="review", finished_at=data_yarn.now(), progress="read",
                            result={"points": pts, "meta": meta, "about": about})
    except Exception as e:
        data_yarn.set_fetch(fid, status="failed", finished_at=data_yarn.now(), error=f"{type(e).__name__}: {e}"[:600],
                            result={"trace": traceback.format_exc()[-1500:]})


def start_fetch(payload: dict, who: str = ""):
    """Read a source into a review table, in the background (an admin action). how: 'web' or 'saved copy' (the source's
    own data on the server for the market file and the rate master's cotton prices)."""
    source = str(payload.get("source") or "")
    if source not in ys.SOURCES:
        raise common.Refused(400, f"There is no source '{source}'")
    if not source_on(source):
        raise common.Refused(409, f"{ys.SOURCES[source]['name']} is off in Settings: {ys.SOURCES[source]['why_off'] or 'turned off.'} Nothing was read.")
    how = "the server's own data" if source in ys.LOCAL else str(payload.get("how") or "web")
    if how not in ("web", "saved copy", "the server's own data"):
        raise common.Refused(400, "Read from the web or from the saved copy")
    if how == "saved copy" and not ys.SAVED.get(source):
        raise common.Refused(400, "No copy of this source was saved with the code")
    if source == "market_file":
        import paths
        from rules import dated
        refused = paths.made_up_refusal(dated.market_path())      # the made-up copy the code carries is never kept as data
        if refused:
            raise common.Refused(409, refused)
    busy = [f for f in data_yarn.fetches(10) if f["source"] == source and f["status"] == "reading" and not _stale(f)]
    if busy:
        return {"fetch_id": busy[0]["id"], "already": True}
    fid = data_yarn.new_fetch(source, how, who)
    import store
    # on a connection of its own (store.own_connection), so no page queues behind the reading's writes
    t = threading.Thread(target=store.in_own("yarn-read", _work), args=(fid, source, how), daemon=True, name=f"rightprice-yarn-read-{fid}")
    _threads[fid] = t
    t.start()
    return {"fetch_id": fid, "already": False}


def review(fetch_id, limit=400):
    """A reading: its state, and when read, each series it gives set beside what is held (new, changed, the same) and
    its figures."""
    f = data_yarn.fetch(fetch_id)
    if f is None:
        raise common.Refused(404, "There is no such reading")
    f["stale"] = _stale(f)
    f["source_name"] = ys.SOURCES.get(f["source"], {}).get("name", f["source"])
    res = f.pop("result") or {}
    f.pop("trace", None)
    if f["status"] not in ("review", "kept", "discarded"):
        return f
    pts, meta = res.get("points") or [], res.get("meta") or {}
    now = {}
    for p in data_yarn.points(sources=[f["source"]]):
        now[(p["series"], p["month"])] = p["value"]
    per = {}
    rows = []
    for p in pts:
        old = now.get((p["series"], p["month"]))
        state = "new" if old is None else "same" if abs(old - p["value"]) < 1e-9 else "changed"
        s = per.setdefault(p["series"], {"series": p["series"], "label": meta.get(p["series"], {}).get("label", p["series"]),
                                         "unit": meta.get(p["series"], {}).get("unit", ""), "months": 0, "first": p["month"], "last": p["month"],
                                         "new": 0, "changed": 0, "same": 0, "note": meta.get(p["series"], {}).get("note", "")})
        s["months"] += 1
        s["first"], s["last"] = min(s["first"], p["month"]), max(s["last"], p["month"])
        s[state] += 1
        rows.append({"series": p["series"], "label": s["label"], "month": p["month"], "value": p["value"], "unit": s["unit"],
                     "held": old, "state": state})
    rows.sort(key=lambda r: ({"changed": 0, "new": 1, "same": 2}[r["state"]], r["label"], r["month"]))
    f.update(about=res.get("about") or {}, series=sorted(per.values(), key=lambda s: s["label"]), points=len(pts),
             rows=rows[:limit], rows_shown=min(limit, len(rows)),
             counts={k: sum(s[k] for s in per.values()) for k in ("new", "changed", "same")})
    return f


def keep(payload: dict, who: str = ""):
    """Keep a reading's figures (each series and month it gives takes the place of the one held from that source, which
    is kept, marked replaced), then train the forecast again."""
    try:
        fid = int(payload.get("fetch_id") or 0)
    except (TypeError, ValueError):
        raise common.Refused(400, "Say which reading (its id)")
    f = data_yarn.fetch(fid)
    if f is None:
        raise common.Refused(404, "There is no such reading")
    if f["status"] != "review":
        raise common.Refused(409, f"This reading is {f['status']}: only a reading waiting for review can be kept")
    if not source_on(f["source"]):
        raise common.Refused(409, f"{ys.SOURCES[f['source']]['name']} is off in Settings; nothing was kept")
    res = f["result"]
    from rules import forecast
    forecast.pin_cotton_spinner(data_yarn.series_meta(), who)      # the cotton forecasts' spinner stays as it is now
    # marked kept and its figures written in one transaction: a keep that fails leaves the reading waiting for review
    got = data_yarn.keep_points(f["source"], res.get("points") or [], res.get("meta") or {}, who, fetch_id=fid)
    if got is None:
        raise common.Refused(409, "This reading was kept or discarded meanwhile")
    added, replaced, same = got
    forecast.pin_cotton_spinner(data_yarn.series_meta(), who)      # a first market reading: its pick, kept from now on
    started = forecast.start("new data", who, quiet=True) if added else None
    return {"kept": added, "replaced": replaced, "unchanged": same, "training": started}


def discard(payload: dict, who: str = ""):
    try:
        fid = int(payload.get("fetch_id") or 0)
    except (TypeError, ValueError):
        raise common.Refused(400, "Say which reading (its id)")
    if not data_yarn.decide_fetch(fid, "discarded", who):
        raise common.Refused(409, "Only a reading waiting for review can be discarded")
    return {"discarded": fid}


# ------------------------------------------------------------------ today's yarn rate from the scope (GP, 29 Nov 2026)
TODAY_RULE = ("Today's should-cost follows the scope chosen for each fibre: with 'Our mills' prices' a "
              "yarn is costed today on the latest month of our mills' prices for it (the average of its prices without GST), "
              "with 'A price site's data' on the latest month brought in from that site; only when that month is not "
              "earlier than the month of the rate master's own rate for the yarn (the last two months when the rate master "
              "gives no date), so history typed for the forecast never moves today's cost, and only when the month has a "
              "price without GST (the rate master is without GST); otherwise the rate master's rate stands and the costing "
              "says why; with 'RightPrice's combined dataset' (indices and US dollars, no rupees a kilo level) and wherever the "
              "scope holds no price for the yarn, on the rate master's rate. A dated rate of an order's month still comes "
              "first for that order. The rate master itself is never changed; every costing says per yarn which source and "
              "month it used.")
_today = {"key": None, "checked": 0.0, "val": {}, "digest": ""}
_today_lock = threading.Lock()


def _month_or_none(v):
    try:
        return masters.month_of(v) if v is not None and str(v).strip() not in ("", "nan", "NaT", "None") else None
    except ValueError:
        return None


def _add_months(month, k):
    n = int(month[:4]) * 12 + int(month[5:7]) - 1 + k
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


def _today_compute():
    """TODAY_RULE, yarn by yarn. An entry with a rate takes the rate master's place; one with rate None says why the rate
    master's rate stands although the scope holds prices (too old, or only with GST)."""
    st = _settings()
    yr = common.get_masters()["Yarn_Rates"]
    want, rows = {}, {}
    for _, r in yr.iterrows():
        key = str(r["Yarn key"])
        if not masters.priced(r):      # a yarn with no price yet (D14), or at Rs 1 (R3): nothing picks it
            continue
        rows[key] = r
        scope, site = scope_of(fibre_of(r["Blend"]), st)
        if scope == 3:
            want[f"mills.{key}"] = (key, scope, "")
        elif scope == 2 and site:
            want[f"site.{site}.{key}"] = (key, scope, site)
    if not want:
        return {}
    by = {}
    for p in data_yarn.points(series=list(want), sources=sorted(SCOPE_SOURCES)):
        by.setdefault(p["series"], []).append(p)
    this = masters.month_of(clock.today_india())
    out = {}
    for series, pts in by.items():
        key, scope, site = want[series]
        row = rows[key]
        label = "Our mills' prices" if scope == 3 else f"{site}'s prices"
        master_rate = float(row["Rate Rs/kg"])
        rm_month = _month_or_none(row.get("Rate date"))
        floor = rm_month or _add_months(this, -1)
        month = max(p["month"] for p in pts)
        last = [p for p in pts if p["month"] == month]
        ex = [p for p in last if not p["detail"].get("gst")]
        entry = {"rate": None, "scope": scope, "month": month, "source": label, "master_rate": master_rate, "prices": len(last)}
        if month < floor:
            entry["note"] = (f"{label} for it are of {masters.month_label(month)}, older than the rate master's rate of "
                             f"{masters.month_label(rm_month)}: the rate master's rate stands" if rm_month else
                             f"{label} for it are of {masters.month_label(month)}, older than the last two months, and the rate "
                             "master's rate has no date: the rate master's rate stands")
        elif not ex:
            entry["note"] = (f"{label} of {masters.month_label(month)} include GST only, and the rate master is without GST: "
                             "the rate master's rate stands")
        else:
            rate = round(sum(p["value"] for p in ex) / len(ex), 2)
            who = sorted({p["detail"].get("mill") or p["detail"].get("site") or "" for p in ex} - {""})
            entry.update(rate=rate, prices=len(ex),
                         basis=(f"{label} (Settings, scope {scope}): Rs {rate:,.2f}, {masters.month_label(month)}"
                                + (f", the average of {len(ex)}" if len(ex) > 1 else "") + (f" ({', '.join(who)})" if who else "")
                                + (f"; {len(last) - len(ex)} with GST left out" if len(last) > len(ex) else "")))
        out[key] = entry
    return out


def today_rates():
    """{yarn key: {'rate', 'basis', 'scope', 'month', ...}}: the yarns whose fibre's scope holds a price in rupees a kilo
    today (TODAY_RULE). Read again when the yarn data or the rate master has changed (asked at most once a second)."""
    import time
    with _today_lock:
        if time.time() - _today["checked"] < 1.0 and _today["key"] is not None:
            return _today["val"]
    import store
    s = store._store            # never store.get() here: while the store is being made, get() waits on its own making
    if s is None or not getattr(s, "started", True):
        # no store yet, or a database still being made ready (or none named) (the files copied in and checked, costing every
        # list row on the rate master as the files did): no price of a scope can be held, and nothing is asked of it
        return {}
    key = (data_yarn.version("yarndata"), store_rates_version())
    with _today_lock:
        if _today["key"] == key:
            _today["checked"] = time.time()
            return _today["val"]
    val = _today_compute()
    import hashlib
    import json as _json
    with _today_lock:
        _today.update(key=key, checked=time.time(), val=val,
                      digest=hashlib.sha256(_json.dumps(val, sort_keys=True).encode()).hexdigest()[:16] if val else "")
    return val


def store_rates_version():
    import store
    return store.get().version("rates")


def _today_reset():
    """This process's own change (a setting, a price): read again at the next ask, not a second later."""
    with _today_lock:
        _today["checked"] = 0.0


def today_digest():
    """A fingerprint of today_rates() ('' when no scope gives a price: as before stage 6)."""
    today_rates()
    return _today["digest"]


# ------------------------------------------------------------------ our mills' prices, a price site's data
def _yarn_rows():
    return {str(r["Yarn key"]): r for _, r in common.get_masters()["Yarn_Rates"].iterrows()}


def scope_series(scope, yarn_key, site=""):
    return f"mills.{yarn_key}" if scope == "mills" else f"site.{site}.{yarn_key}"


def prices(scope="mills"):
    """Our mills' prices (or the price sites'): every figure in force, newest first."""
    src = "site" if scope == "site" else "mills"
    rows = []
    for p in data_yarn.points(sources=[src]):
        d = p["detail"]
        rows.append({"id": p["id"], "yarn_key": d.get("yarn_key"), "month": p["month"], "rate": p["value"], "mill": d.get("mill", ""),
                     "site": d.get("site", ""), "gst": bool(d.get("gst")), "note": d.get("note", ""), "via": d.get("via", "typed"),
                     "entered_by": p["entered_by"], "entered_at": p["entered_at"]})
    rows.sort(key=lambda r: (r["month"], r["entered_at"]), reverse=True)
    yarns = _yarn_rows()
    return {"scope": src, "rows": rows, "yarns": [{"key": k, "fibre": fibre_of(r["Blend"]), "rate": common.clean(r["Rate Rs/kg"])} for k, r in yarns.items()],
            "sites": [s["name"] for s in sites()]}


def add_prices(payload: dict, who: str = ""):
    """Add figures to our mills' prices (scope 'mills') or a price site's (scope 'site', with its name): each a yarn of
    the yarn master, a month that has begun, rupees a kilo (Rs 50 to 5,000), and for a mill its name. Then trains again."""
    scope = "site" if payload.get("scope") == "site" else "mills"
    site = str(payload.get("site") or "").strip()
    if scope == "site" and site not in {s["name"] for s in sites()}:
        raise common.Refused(400, "Choose one of the price sites (add it in Settings first)")
    yarns = _yarn_rows()
    this = masters.month_of(clock.today_india())
    good = []
    for i, r in enumerate(payload.get("rows") or [], 1):
        key = str(r.get("yarn_key") or "").strip()
        if key not in yarns:
            raise common.Refused(400, f"Row {i}: '{key}' is not a yarn of the yarn master. Nothing was added.")
        month = str(r.get("month") or "")[:7]
        if not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", month) or month > this or month < "2010-01":
            raise common.Refused(400, f"Row {i}: the month must be one that has begun, from 2010 (YYYY-MM). Nothing was added.")
        rate = common._num(r.get("rate")) if hasattr(common, "_num") else None
        try:
            rate = float(r.get("rate"))
        except (TypeError, ValueError):
            rate = None
        if rate is None or not (50 <= rate <= 5000):
            raise common.Refused(400, f"Row {i}: a yarn rate in rupees a kilo, between Rs 50 and Rs 5,000. Nothing was added.")
        mill = re.sub(r"\s+", " ", str(r.get("mill") or "")).strip()[:80]
        if scope == "mills" and not mill:
            raise common.Refused(400, f"Row {i}: name the mill the price is from. Nothing was added.")
        good.append({"series": scope_series(scope, key, site), "month": month, "value": rate, "unit": "Rs/kg", "source": scope,
                     "detail": {"yarn_key": key, "mill": mill, "site": site, "gst": bool(r.get("gst")), "note": str(r.get("note") or "")[:200],
                                "via": str(payload.get("via") or "typed")[:30]},
                     "meta": {"label": (f"Our mills' prices: {key}" if scope == "mills" else f"{site}: {key}"), "unit": "Rs/kg",
                              "fibre": fibre_of(yarns[key]["Blend"]), "kind": "price", "yarn_key": key, "scope": scope, "site": site}})
    if not good:
        raise common.Refused(400, "No rows to add")
    for p in good:
        data_yarn.add_point(p, who)
    _today_reset()
    from rules import forecast
    return {"added": len(good), "training": forecast.start("new data", who, quiet=True)}


def remove_price(payload: dict, who: str = ""):
    try:
        pid = int(payload.get("id"))
    except (TypeError, ValueError):
        raise common.Refused(400, "Say which price to remove (its id)")
    n = data_yarn.remove_point(pid, who, sorted(SCOPE_SOURCES))
    if not n:
        raise common.Refused(404, "That price is not there (removed already, or not one of our mills' or a site's)")
    _today_reset()
    from rules import forecast
    return {"removed": n, "training": forecast.start("new data", who, quiet=True)}
