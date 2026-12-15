"""Temporal out-of-sample validity: do benchmarks predict performance on benchmarks released LATER?

Two complementary analyses, both strictly respecting time:

1. Standalone forward validity (pairwise). For predictor B and every target T released at least GAP_DAYS
   after B, Spearman rho between B and T over models scored on both (>= MIN_N). Aggregated over targets with
   a DerSimonian-Laird random-effects meta-analysis on Fisher z. A release-date-partialled variant removes the
   'newer models are better at everything' trend.

2. Origin-at-release forecasting. For every target T, freeze the world at T's release date: the predictor set
   is every benchmark released >= GAP_DAYS before T, and the latent-factor loadings are fit only on scores
   dated before T's release. Every model scored on T gets an ability vector by projecting its predictor
   scores onto the frozen loadings. We then predict T:
     zero-shot  : rank models by the general factor (no information about T at all)
     few-shot   : learn T's loadings from K random calibration models (K=5, 10), predict the rest
   Accuracy = Spearman rho on non-calibration models. Leave-one-benchmark-out deltas give each predictor's
   incremental forward value, and 1 - few-shot rho at release is the target's 'novelty at release'.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from . import factor, transform

GAP_DAYS = 90
REASONING_ERA = np.datetime64("2024-09-12")
MIN_N = 8
K_SHOTS = (5, 10)
REPEATS = 30


def _fisher(rs, ns):
    rs = np.clip(np.asarray(rs, float), -0.999, 0.999)
    ns = np.asarray(ns, float)
    z = np.arctanh(rs)
    v = 1.0 / np.maximum(ns - 3, 1)
    return z, v


def random_effects(rs, ns):
    """DerSimonian-Laird pooled correlation with 95% CI and tau^2."""
    if len(rs) == 0:
        return {}
    z, v = _fisher(rs, ns)
    w = 1 / v
    zf = (w * z).sum() / w.sum()
    q = (w * (z - zf) ** 2).sum()
    df = len(z) - 1
    c = w.sum() - (w ** 2).sum() / w.sum()
    tau2 = max(0.0, (q - df) / c) if df > 0 and c > 0 else 0.0
    ws = 1 / (v + tau2)
    zr = (ws * z).sum() / ws.sum()
    se = np.sqrt(1 / ws.sum())
    return {"rho": float(np.tanh(zr)), "lo": float(np.tanh(zr - 1.96 * se)), "hi": float(np.tanh(zr + 1.96 * se)),
            "tau2": float(tau2), "k": int(len(z)), "n_total": int(np.sum(ns))}


def partial_spearman(x, y, t):
    rx, ry, rt = (stats.rankdata(a) for a in (x, y, t))
    def resid(a, b):
        b1 = np.c_[np.ones_like(b), b]
        return a - b1 @ np.linalg.lstsq(b1, a, rcond=None)[0]
    ex, ey = resid(rx, rt), resid(ry, rt)
    if ex.std() == 0 or ey.std() == 0:
        return np.nan
    return float(np.corrcoef(ex, ey)[0, 1])


def standalone(ds, pop_rows, gap_days=GAP_DAYS, min_n=MIN_N):
    """Pairwise forward validity for every (predictor, later target) pair in a population."""
    b = ds.benches
    rel_b = b["release_date"].values
    rel_m = ds.models["release_date"].values
    V = ds.V[pop_rows]
    tm = rel_m[pop_rows].astype("datetime64[D]").astype(float)
    obs = ~np.isnan(V)
    pairs = []
    for i in range(V.shape[1]):
        if obs[:, i].sum() < min_n or pd.isna(rel_b[i]):
            continue
        for j in range(V.shape[1]):
            if i == j or pd.isna(rel_b[j]):
                continue
            if rel_b[j] < rel_b[i] + np.timedelta64(gap_days, "D"):
                continue
            o = obs[:, i] & obs[:, j]
            n = int(o.sum())
            if n < min_n:
                continue
            x, y = V[o, i], V[o, j]
            if np.ptp(x) == 0 or np.ptp(y) == 0:
                continue
            r = stats.spearmanr(x, y).statistic
            ok = np.isfinite(tm[o])
            rp = partial_spearman(x[ok], y[ok], tm[o][ok]) if ok.sum() >= min_n else np.nan
            # sensitivity: only models released before the target existed (no possible exposure to it)
            pre = o & (rel_m[pop_rows] < rel_b[j])
            rpre = float(stats.spearmanr(V[pre, i], V[pre, j]).statistic) if pre.sum() >= min_n and np.ptp(V[pre, i]) > 0 and np.ptp(V[pre, j]) > 0 else np.nan
            # sensitivity: reasoning era only (models released on/after o1-preview), checks for a structural break
            era = o & (rel_m[pop_rows] >= REASONING_ERA)
            rera = float(stats.spearmanr(V[era, i], V[era, j]).statistic) if era.sum() >= min_n and np.ptp(V[era, i]) > 0 and np.ptp(V[era, j]) > 0 else np.nan
            pairs.append({"pred": int(i), "target": int(j), "n": n, "rho": float(r), "rho_partial": rp, "rho_pre": rpre, "n_pre": int(pre.sum()),
                          "rho_era": rera, "n_era": int(era.sum()),
                          "lag_days": int((rel_b[j] - rel_b[i]) / np.timedelta64(1, "D"))})
    return pd.DataFrame(pairs)


def aggregate_standalone(pairs: pd.DataFrame):
    out = {}
    if pairs.empty:
        return out
    for i, g in pairs.groupby("pred"):
        d = {"all": random_effects(g["rho"].values, g["n"].values)}
        gp = g.dropna(subset=["rho_partial"])
        if len(gp):
            d["partial"] = random_effects(gp["rho_partial"].values, gp["n"].values)
        gq = g.dropna(subset=["rho_pre"])
        if len(gq):
            d["pre_exposure"] = random_effects(gq["rho_pre"].values, gq["n_pre"].values)
        ge = g.dropna(subset=["rho_era"])
        if len(ge):
            d["reasoning_era"] = random_effects(ge["rho_era"].values, ge["n_era"].values)
        d["n_targets"] = int(g["target"].nunique())
        out[int(i)] = d
    return out


def baseline_release_date(ds, pop_rows, min_n=MIN_N):
    """How well does 'newer model = better' alone rank models on each benchmark? (the trivial predictor)"""
    V = ds.V[pop_rows]
    tm = ds.models["release_date"].values[pop_rows].astype("datetime64[D]").astype(float)
    out = {}
    for j in range(V.shape[1]):
        o = ~np.isnan(V[:, j]) & np.isfinite(tm)
        if o.sum() >= min_n and np.ptp(V[o, j]) > 0:
            out[j] = (float(stats.spearmanr(tm[o], V[o, j]).statistic), int(o.sum()))
    return out


# ------------------------------------------------------------------------ origin-at-release forecasting

def _latent_matrix(ds, rows, cols):
    b = ds.benches
    V = ds.V[np.ix_(rows, cols)]
    S = np.broadcast_to(b["scale"].values[cols], V.shape)
    C = np.broadcast_to(b["chance"].fillna(0).values[cols], V.shape)
    mask = ~np.isnan(V)
    Z = np.where(mask, transform.latent(np.nan_to_num(V), S, C), 0.0)
    return Z, mask


def _project(Zs, mask, V, lam):
    """Ability of each row given frozen loadings V (ridge least squares on observed entries)."""
    n, k = Zs.shape[0], V.shape[1]
    M = mask.astype(float)
    G = (M @ np.einsum("pi,pj->pij", V, V).reshape(-1, k * k)).reshape(n, k, k) + lam * np.eye(k)
    return np.linalg.solve(G, ((Zs * M) @ V)[..., None])[..., 0]


def forecast_target(ds, pop_rows, t, k=2, lam=3.0, drop=None, gap_days=GAP_DAYS, seed=0, min_n=MIN_N,
                    with_baselines=False, info="any"):
    """Forecast target benchmark t frozen at its release date. Returns dict of accuracies or None.

    The benchmark set and the fitted loadings are always frozen at t's release. `info` sets which models are ranked
    and which of their scores place them: "any" (the published forecasts) uses scores measured at any time, so
    models released after t are ranked too; "prior_models" keeps only models released before t; "strict" uses only
    scores visible before t's release, which is what a forecaster had on the day."""
    b = ds.benches
    t_rel = b["release_date"].values[t]
    if pd.isna(t_rel):
        return None
    preds = [j for j in range(len(b)) if j != t and not pd.isna(b["release_date"].values[j])
             and b["release_date"].values[j] <= t_rel - np.timedelta64(gap_days, "D")]
    if drop is not None:
        preds = [j for j in preds if j != drop]
    preds = np.array(preds, int)
    if len(preds) < 2:
        return None
    rows = np.asarray(pop_rows)
    Z, mask = _latent_matrix(ds, rows, preds)
    # loadings frozen at release: only scores dated before t_rel
    dated = ~(ds.D[np.ix_(rows, preds)] >= t_rel)
    fit_mask = mask & dated
    keep = fit_mask.sum(0) >= min_n
    if keep.sum() < 2:
        return None
    preds, Z, mask, fit_mask = preds[keep], Z[:, keep], mask[:, keep], fit_mask[:, keep]
    if info == "strict":
        mask = fit_mask
    elif info == "prior_models":
        mask = mask & (ds.models["release_date"].values[rows] < t_rel)[:, None]
    Zs, mu, sd = factor.standardize(Z, fit_mask)
    Zs_all = np.where(mask, (Z - mu) / sd, 0.0)
    kk = min(k, max(1, int(keep.sum()) - 1))
    U, Vl, cb = factor.als(Zs, fit_mask, k=kk, lam=lam, seed=seed)
    # targets: models scored on t with >= 2 predictor scores (measured any time; benchmark set is frozen)
    yt = ds.V[rows, t]
    has = ~np.isnan(yt) & (mask.sum(1) >= 2)
    if has.sum() < min_n:
        return None
    theta = _project(Zs_all[has] - cb, mask[has], Vl, lam)
    y = yt[has]
    St = np.broadcast_to(b["scale"].values[t], y.shape)
    yl = transform.latent(y, St, np.broadcast_to(b["chance"].fillna(0).values[t], y.shape))
    res = {"n": int(has.sum()), "n_predictors": int(len(preds)), "k": kk}
    gf = factor.general(Z, fit_mask, lam=lam)  # same standardization as Zs (same inputs)
    g = _project(Zs_all[has] - gf["c"], mask[has], gf["V"], lam)[:, 0]
    res["zero_shot"] = float(stats.spearmanr(g, y).statistic)
    rng = np.random.default_rng(seed + t)
    for K in K_SHOTS:
        if has.sum() < K + 5:
            continue
        rs = []
        for _ in range(REPEATS):
            cal = rng.choice(has.sum(), K, replace=False)
            te = np.setdiff1d(np.arange(has.sum()), cal)
            X = np.c_[np.ones(K), theta[cal]]
            w = np.linalg.solve(X.T @ X + 1.0 * np.diag([0] + [1] * kk), X.T @ yl[cal])
            ph = np.c_[np.ones(len(te)), theta[te]] @ w
            if np.ptp(y[te]) > 0:
                rs.append(stats.spearmanr(ph, y[te]).statistic)
        if rs:
            res[f"few_shot_{K}"] = float(np.nanmean(rs))
    if with_baselines:
        tm = ds.models["release_date"].values[rows][has].astype("datetime64[D]").astype(float)
        ok = np.isfinite(tm)
        if ok.sum() >= min_n:
            res["baseline_release_date"] = float(stats.spearmanr(tm[ok], y[ok]).statistic)
            # what the benchmark profile adds once release date is known
            res["zero_shot_partial"] = partial_spearman(g[ok], y[ok], tm[ok])
        comp = ds.models.get("log_compute")
        if comp is not None:
            c = comp.values[rows][has]
            ok = np.isfinite(c)
            if ok.sum() >= min_n:
                res["baseline_log_compute"] = float(stats.spearmanr(c[ok], y[ok]).statistic)
        res["predictors"] = [int(p) for p in preds]
    return res


_W = {}


def _init_worker(ds, pop_rows, k, lam, importance):
    _W.update(ds=ds, pop_rows=pop_rows, k=k, lam=lam, importance=importance)


def _one_target(t):
    ds, pop_rows, k, lam = _W["ds"], _W["pop_rows"], _W["k"], _W["lam"]
    base = forecast_target(ds, pop_rows, t, k=k, lam=lam, with_baselines=True)
    if base is None:
        return t, None, []
    imp = []
    if _W["importance"]:
        key = "few_shot_5" if "few_shot_5" in base else "zero_shot"
        for p in base["predictors"]:
            r = forecast_target(ds, pop_rows, t, k=k, lam=lam, drop=p)
            if r is None or key not in r:
                continue
            imp.append({"pred": p, "target": t, "n": base["n"],
                        "delta": base[key] - r[key], "delta_zero": base["zero_shot"] - r["zero_shot"]})
    return t, base, imp


def forecast_all(ds, pop_rows, k=2, lam=3.0, importance=True, log=print, workers=None):
    """Run origin-at-release forecasts for every target; optionally leave-one-predictor-out importance.

    Targets are independent, so they run in a process pool (BB_WORKERS, default 4; keep it at half the cores)."""
    import os
    from concurrent.futures import ProcessPoolExecutor
    workers = int(os.environ.get("BB_WORKERS", 4)) if workers is None else workers
    targets = range(len(ds.benches))
    if workers <= 1:
        _init_worker(ds, pop_rows, k, lam, importance)
        res = [_one_target(t) for t in targets]
    else:
        import multiprocessing as mp
        with ProcessPoolExecutor(workers, mp_context=mp.get_context("spawn"), initializer=_init_worker,
                                 initargs=(ds, pop_rows, k, lam, importance)) as ex:
            res = list(ex.map(_one_target, targets, chunksize=1))
    out, imp = {}, []
    for t, base, im in res:
        if base is not None:
            out[t] = base
            imp.extend(im)
    return out, pd.DataFrame(imp)


def aggregate_importance(imp: pd.DataFrame, n_boot=500, seed=0):
    """Mean incremental forward value per predictor, with a bootstrap over targets."""
    out = {}
    if imp.empty:
        return out
    rng = np.random.default_rng(seed)
    for p, g in imp.groupby("pred"):
        d = g["delta"].values
        if len(d) < 2:
            out[int(p)] = {"delta": float(d.mean()), "k": int(len(d))}
            continue
        bs = [rng.choice(d, len(d)).mean() for _ in range(n_boot)]
        out[int(p)] = {"delta": float(d.mean()), "lo": float(np.percentile(bs, 2.5)),
                       "hi": float(np.percentile(bs, 97.5)), "k": int(len(d)),
                       "delta_zero": float(g["delta_zero"].mean())}
    return out
