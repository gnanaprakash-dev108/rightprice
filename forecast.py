"""Stage 6: yarn price prediction, twelve months ahead, for budgeting (GP's decision, 29 Nov 2026).

Numbers in, numbers out, like engine.py: monthly price series in, a comparison of models on months they never saw (a
backtest on rolling origins) and each series' forecast with an interval out. Nothing here reads or writes the store, and
nothing here changes a rate or a verdict: the forecast is a separate view (rules/forecast.py).

The models compared, for every series:
- naive: the price stays as it is at the last month known (the baseline of GP's rule);
- seasonal naive: the price of the same month a year earlier;
- AR: an ARIMA(2,1,0) on the log price with a drift, fitted by least squares on the series' own months (a statistical model);
- GBM: gradient boosting (scikit-learn's HistGradientBoostingRegressor), one model across every series, on the series'
  own changes over 1, 3, 6 and 12 months, its distance from its 12-month average, and the drivers' changes over 1, 3
  and 12 months a month earlier (the Cotton A Index, Brent crude, Shankar-6 and the wholesale price index of the
  series' fibre), the calendar month and the horizon. It predicts the change in the log price h months ahead.

The backtest: at each origin month T (every month from BACKTEST_FROM), each model is given only what was known at T (the
gradient boosting is trained afresh on the changes that had ended by T) and forecasts the next 12 months; its error is
the mean absolute percentage error (MAPE) over the horizons whose price is known (at least 6 of the 12). GP's rule
(RULE): a model is used for a series only where its MAPE is at least 2 points smaller than the naive baseline's on the
same origins and the 95% interval of the gain (a moving-block bootstrap over the origins, blocks of 12 months) is above
zero; otherwise the series' forecast is "price stays as today", and says so. Each forecast has a 95% interval: the
2.5% and 97.5% points of the backtest's errors at that horizon (that series' own where it has 12 or more, else those of
every series for that model).
"""
import math
import os
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")     # before scikit-learn is first loaded: see run()
import numpy as np

HORIZON = 12
MIN_MONTHS = 24             # a series with fewer months of prices is shown, not forecast
MIN_ORIGINS = 12            # fewer origins than this and nothing can be told: price stays as today
GAIN_POINTS = 2.0           # GP's rule: at least 2 points of MAPE better than the naive baseline
BACKTEST_FROM = "2014-01"   # the first origin month (the drivers and the WPI start in 2010 and 2012)
MIN_KNOWN = 6               # an origin counts where at least 6 of its 12 months ahead are known
MODELS = ["naive", "seasonal_naive", "ar", "gbm"]
MODEL_LABEL = {"naive": "Price stays as today (naive)", "seasonal_naive": "Same month last year (seasonal naive)",
               "ar": "ARIMA(2,1,0) on the log price (statistical)", "gbm": "Gradient boosting with drivers (machine learning)"}
RULE = ("A forecasting method is used for a yarn only where it is clearly better than 'price stays as today': its typical "
        "error over the 12 months ahead (on months it never saw) at least 2 points smaller, with the 95% interval of the "
        "gain above zero. Otherwise that yarn's forecast is 'price stays as today', and says so.")
DRIVERS = ["wb.cotton_a", "wb.brent"]
SHANKAR = ["cai.s6", "rm.s6", "mkt.raw_cotton_cotton_29_3_8_76_spot_shankar_6_29mm/3_8mic", "txc.lint.s_6"]
FIBRE_WPI = {"cotton": "wpi.cotton_yarn", "polyester": "wpi.synthetic_yarn", "viscose": "wpi.viscose_yarn",
             "wool": "wpi.woollen_yarn", "linen": "wpi.cotton_yarn", "others": "wpi.cotton_yarn"}
FIBRE_CODE = {"cotton": 0, "polyester": 1, "viscose": 2, "wool": 3, "linen": 4, "others": 5}


def mi(month):
    """'YYYY-MM' -> a month number (months since year 0)."""
    return int(month[:4]) * 12 + int(month[5:7]) - 1


def mo(n):
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


class _Grid:
    def __init__(self, first, last):
        self.a, self.b = mi(first), mi(last)
        self.n = self.b - self.a + 1

    def arr(self, points):
        x = np.full(self.n, np.nan)
        for m, v in points.items():
            k = mi(m) - self.a
            if 0 <= k < self.n and v and v > 0:
                x[k] = math.log(v)
        return x


def _change(x, k):
    """The change in x over k months, at each month (NaN where either end is missing)."""
    out = np.full_like(x, np.nan)
    out[k:] = x[k:] - x[:-k]
    return out


def _mean12(x):
    out = np.full_like(x, np.nan)
    for t in range(len(x)):
        w = x[max(0, t - 11):t + 1]
        w = w[~np.isnan(w)]
        if len(w) >= 6:
            out[t] = math.log(np.mean(np.exp(w)))
    return out


def _shift(x, k=1):
    out = np.full_like(x, np.nan)
    out[k:] = x[:-k]
    return out


def _features(g, logs, meta, targets):
    """{series: feature matrix (months x features)} and the feature names."""
    shankar = next((s for s in SHANKAR if s in logs), None)
    drivers = [d for d in DRIVERS if d in logs] + ([shankar] if shankar else [])
    dfeat = {}
    for d in set(drivers) | {w for w in FIBRE_WPI.values() if w in logs}:
        x = _shift(logs[d])           # a driver is taken a month late: what was published by the origin month
        dfeat[d] = [_change(x, 1), _change(x, 3), _change(x, 12)]
    nan3 = [np.full(g.n, np.nan)] * 3
    names = ["own_1", "own_3", "own_6", "own_12", "own_vs_12m_avg"]
    for d in ["cotton_a", "brent", "shankar6"]:
        names += [f"{d}_1", f"{d}_3", f"{d}_12"]
    names += ["wpi_1", "wpi_3", "wpi_12", "fibre"]
    out = {}
    for s in targets:
        x = logs[s]
        cols = [_change(x, 1), _change(x, 3), _change(x, 6), _change(x, 12), x - _mean12(x)]
        for d in ("wb.cotton_a", "wb.brent", shankar):
            cols += dfeat.get(d, nan3) if d and d != s else nan3
        w = FIBRE_WPI.get(meta[s].get("fibre", "others"))
        cols += dfeat.get(w, nan3) if w != s else nan3
        cols.append(np.full(g.n, FIBRE_CODE.get(meta[s].get("fibre", "others"), 5), dtype=float))
        out[s] = np.column_stack(cols)
    return out, names, {"drivers": [d for d in DRIVERS if d in logs], "shankar6": shankar}


def _rows(g, logs, feats, targets, horizon=HORIZON):
    """Every (series, origin t, horizon h) with a known price at t: features, target (log change), target month."""
    X, y, tm, sid, org = [], [], [], [], []
    for si, s in enumerate(targets):
        x, F = logs[s], feats[s]
        have = np.where(~np.isnan(x))[0]
        for t in have:
            for h in range(1, horizon + 1):
                if t + h >= g.n:
                    break
                cal = (g.a + t + h) % 12
                X.append(np.concatenate([F[t], [h, math.sin(2 * math.pi * cal / 12), math.cos(2 * math.pi * cal / 12)]]))
                y.append(x[t + h] - x[t] if not np.isnan(x[t + h]) else np.nan)
                tm.append(t + h)
                sid.append(si)
                org.append(t)
    return np.array(X), np.array(y), np.array(tm), np.array(sid), np.array(org)


class _GBM:
    """The gradient boosting, with a feature not known at all in its training months (a driver that starts later) left
    blank (0) both when it learns and when it predicts."""

    def fit(self, X, y):
        from sklearn.ensemble import HistGradientBoostingRegressor
        self.empty = np.all(np.isnan(X), axis=0)
        self.m = HistGradientBoostingRegressor(loss="absolute_error", learning_rate=0.06, max_iter=150, max_leaf_nodes=15,
                                               min_samples_leaf=40, l2_regularization=1.0, random_state=6)
        self.m.fit(self._x(X), y)
        return self

    def _x(self, X):
        X = np.array(X, dtype=float)
        X[:, self.empty] = 0.0
        return X

    def predict(self, X):
        return self.m.predict(self._x(X))


def _gbm():
    return _GBM()


def _ar_forecast(x, t, horizon=HORIZON):
    """ARIMA(2,1,0) with a drift on the log price up to month t, by least squares; None where too few months."""
    d = np.diff(x[:t + 1])
    rows = [(d[i], d[i - 1], d[i - 2]) for i in range(2, len(d)) if not np.isnan(d[i]) and not np.isnan(d[i - 1]) and not np.isnan(d[i - 2])]
    if len(rows) < 18 or np.isnan(x[t]):
        return None
    Y = np.array([r[0] for r in rows])
    A = np.column_stack([np.ones(len(rows)), [r[1] for r in rows], [r[2] for r in rows]])
    coef, *_ = np.linalg.lstsq(A, Y, rcond=None)
    c, a1, a2 = coef
    if abs(a1) + abs(a2) >= 0.98:            # an explosive fit: shrunk to stay stationary
        s = 0.98 / (abs(a1) + abs(a2))
        a1, a2 = a1 * s, a2 * s
    d1 = d[-1] if len(d) and not np.isnan(d[-1]) else 0.0
    d2 = d[-2] if len(d) > 1 and not np.isnan(d[-2]) else 0.0
    level, out = x[t], []
    for _ in range(horizon):
        nd = c + a1 * d1 + a2 * d2
        level += nd
        out.append(level - x[t])
        d2, d1 = d1, nd
    return np.array(out)


def _snaive(x, t, horizon=HORIZON):
    out = []
    for h in range(1, horizon + 1):
        k = t + h - 12 * math.ceil(h / 12)
        out.append(x[k] - x[t] if k >= 0 and not np.isnan(x[k]) else 0.0)
    return np.array(out)


def _bootstrap(g, reps=2000, block=12, seed=6):
    g = np.asarray(g, dtype=float)
    n = len(g)
    if n == 0:
        return (math.nan, math.nan)
    block = max(1, min(block, n // 3 or 1))
    rng = np.random.default_rng(seed)
    starts = np.arange(n - block + 1)
    k = math.ceil(n / block)
    means = np.empty(reps)
    for r in range(reps):
        idx = np.concatenate([np.arange(s, s + block) for s in rng.choice(starts, k)])[:n]
        means[r] = g[idx].mean()
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def run(series, meta, **kw):
    """See _run. One thread for the gradient boosting: on a shared machine its own threads fight each other (a fit of a
    second took minutes on the build machine with four)."""
    from threadpoolctl import threadpool_limits
    with threadpool_limits(1):
        return _run(series, meta, **kw)


def _run(series, meta, horizon=HORIZON, backtest_from=BACKTEST_FROM, stride=1, progress=lambda share, what: None):
    """series: {key: {'YYYY-MM': value}}; meta: {key: {label, unit, fibre, kind}} (kind 'driver' is not forecast).
    Returns the backtest of every model and the forecast of every series with MIN_MONTHS or more."""
    t0 = time.time()
    months = sorted({m for p in series.values() for m in p})
    if not months:
        return {"series": {}, "data_through": None, "rule": RULE}
    first = max(months[0], "2010-01")
    g = _Grid(first, months[-1])
    logs = {s: g.arr(p) for s, p in series.items()}
    targets = [s for s in sorted(series) if meta.get(s, {}).get("kind") != "driver" and np.sum(~np.isnan(logs[s])) >= MIN_MONTHS]
    feats, names, used = _features(g, logs, meta, targets)
    X, Y, TM, SID, ORG = _rows(g, logs, feats, targets, horizon)
    # ------------------------------------------------ the backtest on rolling origins
    errs = {m: {s: {} for s in targets} for m in MODELS}         # model -> series -> origin -> [(h, log error, ape)]
    fitted = {m: {s: 0 for s in targets} for m in MODELS}        # the origins where the model itself was fitted
    start = max(mi(backtest_from) - g.a, 12)
    origins = list(range(start, g.n - 1, stride))
    known = ~np.isnan(Y)
    for n_o, T in enumerate(origins):
        progress(0.05 + 0.85 * n_o / max(1, len(origins)), f"backtest origin {mo(g.a + T)}")
        here = [si for si, s in enumerate(targets) if not np.isnan(logs[s][T]) and
                sum(1 for h in range(1, horizon + 1) if T + h < g.n and not np.isnan(logs[s][T + h])) >= MIN_KNOWN]
        if not here:
            continue
        train = known & (TM <= T)
        model = None
        if train.sum() >= 500:
            model = _gbm().fit(X[train], Y[train])
        for si in here:
            s = targets[si]
            x = logs[s]
            hs = [h for h in range(1, horizon + 1) if T + h < g.n and not np.isnan(x[T + h])]
            # a model that cannot be fitted at this origin (too few months in a row for the AR, too few changes known for
            # the gradient boosting) says what the baseline says: it is judged on every origin, never only where it fits
            ar = _ar_forecast(x, T, horizon)
            fc = {"naive": np.zeros(horizon), "seasonal_naive": _snaive(x, T, horizon), "ar": np.zeros(horizon) if ar is None else ar}
            fitted["naive"][s] += 1
            fitted["seasonal_naive"][s] += 1
            fitted["ar"][s] += ar is not None
            fitted["gbm"][s] += model is not None
            if model is not None:
                pick = (SID == si) & (ORG == T)
                hh = (np.rint(X[pick][:, -3])).astype(int)
                p = model.predict(X[pick])
                g_fc = np.zeros(horizon)
                g_fc[hh - 1] = p
                fc["gbm"] = g_fc
            else:
                fc["gbm"] = np.zeros(horizon)
            for m, f in fc.items():
                if f is None:
                    continue
                errs[m][s][T] = [(h, x[T + h] - (x[T] + f[h - 1]), abs(math.exp(x[T] + f[h - 1]) / math.exp(x[T + h]) - 1) * 100) for h in hs]
    # ------------------------------------------------ the final fit, and each series' forecast from its last month
    progress(0.92, "the final model")
    final = _gbm().fit(X[known], Y[known]) if known.sum() >= 500 else None
    out = {}
    pooled = {m: {h: [] for h in range(1, horizon + 1)} for m in MODELS}
    for m in MODELS:
        for s in targets:
            for T, lst in errs[m][s].items():
                for h, le, _ in lst:
                    pooled[m][h].append(le)
    for si, s in enumerate(targets):
        x = logs[s]
        last = int(np.where(~np.isnan(x))[0][-1])
        common = None
        for m in MODELS:
            have = set(errs[m][s])
            common = have if common is None else common & have
        common = sorted(common or [])
        base = {T: np.mean([a for _, _, a in errs["naive"][s][T]]) for T in common}
        models = {}
        for m in MODELS:
            if not common:
                models[m] = {"mape": None, "gain": None, "ci": None, "origins": 0}
                continue
            mp = {T: np.mean([a for _, _, a in errs[m][s][T]]) for T in common}
            gains = [base[T] - mp[T] for T in common]
            ci = _bootstrap(gains) if m != "naive" else (0.0, 0.0)
            models[m] = {"mape": round(float(np.mean(list(mp.values()))), 2), "gain": round(float(np.mean(gains)), 2),
                         "ci": [round(ci[0], 2), round(ci[1], 2)], "origins": len(common), "fitted": fitted[m][s]}
        passing = [m for m in MODELS[1:] if models[m]["gain"] is not None and len(common) >= MIN_ORIGINS and models[m].get("fitted")
                   and models[m]["gain"] >= GAIN_POINTS and models[m]["ci"][0] > 0]
        chosen = max(passing, key=lambda m: models[m]["gain"]) if passing else "naive"
        if chosen != "naive":
            why = (f"{MODEL_LABEL[chosen]} is clearly better than the price staying as today: a typical error of {models[chosen]['mape']:.1f}% against "
                   f"{models['naive']['mape']:.1f}%, a gain of {models[chosen]['gain']:.1f} points (95% interval {models[chosen]['ci'][0]:+.1f} "
                   f"to {models[chosen]['ci'][1]:+.1f}) over {len(common)} origins")
        elif len(common) < MIN_ORIGINS:
            why = (f"Price stays as today: only {len(common)} months could be tested (at least {MIN_ORIGINS} are needed to tell a "
                   "model is better)")
        else:
            tried = [m for m in MODELS[1:] if models[m].get("fitted")]
            best = max(tried, key=lambda m: models[m]["gain"] if models[m]["gain"] is not None else -1e9)
            b = models[best]
            unfit = [MODEL_LABEL[m] for m in MODELS[1:] if not models[m].get("fitted")]
            why = (f"Price stays as today: no model is clearly better (the best, {MODEL_LABEL[best]}, gains {b['gain']:+.1f} "
                   f"points, 95% interval {b['ci'][0]:+.1f} to {b['ci'][1]:+.1f}, over {len(common)} origins)"
                   + (f"; {', '.join(unfit)} could not be fitted (too few months in a row)" if unfit else ""))
        # the forecast from the series' last month
        if chosen == "naive":
            f = np.zeros(horizon)
        elif chosen == "seasonal_naive":
            f = _snaive(x, last, horizon)
        elif chosen == "ar":
            f = _ar_forecast(x, last, horizon)
            f = np.zeros(horizon) if f is None else f
        else:
            F = feats[s]
            rows = []
            for h in range(1, horizon + 1):
                cal = (g.a + last + h) % 12
                rows.append(np.concatenate([F[last], [h, math.sin(2 * math.pi * cal / 12), math.cos(2 * math.pi * cal / 12)]]))
            f = final.predict(np.array(rows)) if final is not None else np.zeros(horizon)
        fc = []
        for h in range(1, horizon + 1):
            own = [le for T in common for hh, le, _ in errs[chosen][s].get(T, []) if hh == h]
            src = own if len(own) >= 12 else pooled[chosen][h]
            lo, hi = (np.percentile(src, 2.5), np.percentile(src, 97.5)) if len(src) >= 12 else (math.nan, math.nan)
            v = x[last] + f[h - 1]
            fc.append({"month": mo(g.a + last + h), "value": round(math.exp(v), 4),
                       "lo": None if math.isnan(lo) else round(math.exp(v + lo), 4), "hi": None if math.isnan(hi) else round(math.exp(v + hi), 4),
                       "interval": "own" if len(own) >= 12 else "pooled"})
        alt = {}
        for m in MODELS[1:]:            # what each other model would say a year ahead (the disagreement report)
            if m == "seasonal_naive":
                ff = _snaive(x, last, horizon)
            elif m == "ar":
                ff = _ar_forecast(x, last, horizon)
            elif final is not None:
                F = feats[s]
                ff = final.predict(np.array([np.concatenate([F[last], [h, math.sin(2 * math.pi * ((g.a + last + h) % 12) / 12),
                                                                       math.cos(2 * math.pi * ((g.a + last + h) % 12) / 12)]]) for h in range(1, horizon + 1)]))
            else:
                ff = None
            alt[m] = None if ff is None else round((math.exp(ff[-1]) - 1) * 100, 2)
        out[s] = {"series": s, "label": meta[s].get("label", s), "unit": meta[s].get("unit", ""), "fibre": meta[s].get("fibre", "others"),
                  "first": mo(g.a + int(np.where(~np.isnan(x))[0][0])), "last": mo(g.a + last), "months": int(np.sum(~np.isnan(x))),
                  "models": models, "chosen": chosen, "chosen_label": MODEL_LABEL[chosen], "why": why, "forecast": fc,
                  "change_12m": {"chosen": round((math.exp(f[-1]) - 1) * 100, 2), **alt}}
    return {"series": out, "data_through": months[-1], "first_month": first, "rule": RULE, "models": MODEL_LABEL,
            "features": names, "drivers": used, "origins": len(origins), "backtest_from": mo(g.a + start),
            "seconds": round(time.time() - t0, 1), "targets": len(targets),
            "too_short": sorted(s for s in series if meta.get(s, {}).get("kind") != "driver" and s not in out)}
