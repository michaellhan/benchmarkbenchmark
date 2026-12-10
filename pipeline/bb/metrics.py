"""Per-benchmark properties. Every function takes a View (a population + as-of-date slice of the data)
and returns plain dicts of floats, so results can be bootstrapped and serialized.

Definitions are documented in docs/METHODOLOGY.md; keep the two in sync.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from . import factor, transform

MIN_MODELS = 8          # below this a benchmark gets no metric for the population
FRONTIER_TOP = 10       # "current frontier" = this many best recent models
RECENT_DAYS = 548       # ~18 months


@dataclass
class View:
    ds: object
    rows: np.ndarray            # model indices
    cols: np.ndarray            # benchmark indices
    V: np.ndarray               # raw values (rows x cols), NaN = missing
    SE: np.ndarray              # raw-scale standard errors
    Z: np.ndarray               # latent values
    ZSE: np.ndarray             # latent standard errors
    mask: np.ndarray
    as_of: pd.Timestamp
    pop: str


def make_view(ds, as_of=None, pop="all", min_models=MIN_MODELS):
    as_of = pd.Timestamp(as_of) if as_of is not None else ds.latest
    m = ds.models
    rel = m["release_date"].values
    rows = np.ones(len(m), bool)
    rows &= ~(rel > np.datetime64(as_of))
    rows &= ds.pop_mask(pop)
    b = ds.benches
    cols = ~(b["release_date"].values > np.datetime64(as_of))
    # score visible at as_of if its eval date (or, when unknown, max(model release, bench release)) <= as_of
    vis = ~(ds.D > np.datetime64(as_of))
    V = np.where(vis, ds.V, np.nan)[np.ix_(rows, cols)]
    keep_c = (~np.isnan(V)).sum(0) >= min_models
    ci = np.flatnonzero(cols)[keep_c]
    V = V[:, keep_c]
    keep_r = (~np.isnan(V)).sum(1) >= 1
    ri = np.flatnonzero(rows)[keep_r]
    V = V[keep_r]
    SE = ds.SE[np.ix_(ri, ci)]
    scale = b["scale"].values[ci]
    chance = b["chance"].fillna(0).values[ci]
    S = np.broadcast_to(scale, V.shape)
    C = np.broadcast_to(chance, V.shape)
    Z = transform.latent(np.nan_to_num(V), S, C)
    ZSE = transform.latent_se(np.nan_to_num(V), SE, S, C)
    mask = ~np.isnan(V)
    Z = np.where(mask, Z, np.nan)
    return View(ds, ri, ci, V, SE, Z, ZSE, mask, as_of, pop)


# ---------------------------------------------------------------- resolution / discriminative power

def _sep_frac(p, se, z=1.96):
    i, j = np.triu_indices(len(p), 1)
    if len(i) == 0:
        return np.nan
    d = np.abs(p[i] - p[j])
    s = np.sqrt(se[i] ** 2 + se[j] ** 2)
    return float(np.mean(d > z * s))


def _tiers(p, se, z=1.96):
    """Greedy count of statistically distinct tiers in descending order."""
    o = np.argsort(-p)
    p, se = p[o], se[o]
    tiers, head = 1, 0
    for i in range(1, len(p)):
        if p[head] - p[i] > z * np.sqrt(se[head] ** 2 + se[i] ** 2):
            tiers += 1
            head = i
    return tiers


def resolution(v: View, j: int, noise_inflation=1.0):
    o = v.mask[:, j]
    p = v.V[o, j]
    se = v.SE[o, j] * noise_inflation
    out = {"n_models": int(o.sum())}
    if np.isnan(se).all():
        return out
    se = np.where(np.isnan(se), np.nanmedian(se), se)
    var = float(np.var(p, ddof=1))
    noise = float(np.mean(se ** 2))
    out["snr"] = float(var / noise) if noise > 0 else np.nan
    out["sampling_reliability"] = float(np.clip(1 - noise / var, 0, 1)) if var > 0 else 0.0
    out["separability_all"] = _sep_frac(p, se)
    # current frontier: best FRONTIER_TOP models released in the last RECENT_DAYS
    rel = v.ds.models["release_date"].values[v.rows][o]
    recent = rel >= np.datetime64(v.as_of - pd.Timedelta(days=RECENT_DAYS))
    if recent.sum() >= 4:
        pr, sr = p[recent], se[recent]
        top = np.argsort(-pr)[:FRONTIER_TOP]
        out["separability_frontier"] = _sep_frac(pr[top], sr[top])
        out["tiers_frontier"] = _tiers(pr[top], sr[top])
        out["n_frontier"] = int(len(top))
        out["frontier_spread"] = float(pr[top].max() - pr[top].min())
        out["frontier_median_se"] = float(np.median(sr[top]))
    return out


# ---------------------------------------------------------------- saturation / headroom

LOGIT95 = np.log(0.95 / 0.05)


def frontier_curve(v: View, j: int):
    """Record-setting (state-of-the-art) points: chance-corrected score vs model release date."""
    o = v.mask[:, j]
    rel = v.ds.models["release_date"].values[v.rows][o]
    p = v.V[o, j]
    b = v.ds.benches.iloc[v.cols[j]]
    if b["scale"] != "fraction":
        return None
    cc = transform.chance_corrected(p, b.get("chance", 0) or 0)
    order = np.argsort(rel)
    rel, cc, p = rel[order], cc[order], p[order]
    best, pts = -np.inf, []
    for t, c, raw in zip(rel, cc, p):
        if c > best + 1e-9:
            best = c
            pts.append((t, c, raw))
    return pts


def saturation(v: View, j: int, n_boot=200, seed=0):
    b = v.ds.benches.iloc[v.cols[j]]
    out = {}
    pts = frontier_curve(v, j)
    if not pts:
        return out
    le = b.get("label_error")
    le = 0.0 if le is None or pd.isna(le) else float(le)
    ceiling = 1.0 - le
    ceiling = min(max(ceiling, 0.5), 1.0)
    t = np.array([(pd.Timestamp(x[0]) - pd.Timestamp("2020-01-01")).days / 365.25 for x in pts])
    c = np.array([x[1] for x in pts])
    out["frontier_cc"] = float(c[-1])
    out["frontier_raw"] = float(pts[-1][2])
    out["ceiling"] = ceiling
    out["headroom"] = float(max(ceiling - c[-1], 0) / ceiling)
    now = (v.as_of - pd.Timestamp("2020-01-01")).days / 365.25
    ok = (c > 0.01) & (c < ceiling - 0.005)
    if ok.sum() >= 3 and (t[ok].max() - t[ok].min()) >= 0.5:
        y = np.log((c[ok] / ceiling) / (1 - c[ok] / ceiling))
        tt = t[ok]
        rate, icpt = np.polyfit(tt, y, 1)
        if rate > 0:
            t_sat = (LOGIT95 - icpt) / rate
            rng = np.random.default_rng(seed)
            boots = []
            for _ in range(n_boot):
                idx = rng.integers(0, len(tt), len(tt))
                if len(set(tt[idx])) < 2:
                    continue
                r2, i2 = np.polyfit(tt[idx], y[idx], 1)
                if r2 > 0:
                    boots.append((LOGIT95 - i2) / r2)
            out["logit_rate_per_year"] = float(rate)
            out["saturation_year"] = float(2020 + t_sat)
            if boots:
                out["saturation_year_lo"] = float(2020 + np.percentile(boots, 5))
                out["saturation_year_hi"] = float(2020 + np.percentile(boots, 95))
            out["years_to_saturation"] = float(max(t_sat - now, 0))
    if c[-1] >= 0.95 * ceiling:
        out["status"] = "saturated"
        out["years_to_saturation"] = 0.0
    elif out.get("years_to_saturation", 9) < 1:
        out["status"] = "near-saturation"
    else:
        out["status"] = "active"
    return out


# ---------------------------------------------------------------- redundancy / unique information

def fit_view(v: View, k=None, lam=None):
    if k is None:
        k, lam, _ = factor.cv_select(np.nan_to_num(v.Z), v.mask, ks=(1, 2, 3, 4), lams=(1.0, 3.0, 10.0))
    return factor.fit(np.nan_to_num(v.Z), v.mask, k=k, lam=lam), k, lam


def unique_information(v: View, k, lam, folds=5, seed=0):
    """Out-of-sample R^2 of each benchmark from all the others (models-held-out CV on that column).

    unique = 1 - R2_oos. Because measurement noise is also unpredictable, we disattenuate:
    unique_reliable = max(rel - R2, 0) / rel, where rel = latent-scale sampling reliability.
    """
    Z0 = np.nan_to_num(v.Z)
    res = {}
    rng = np.random.default_rng(seed)
    for j in range(v.mask.shape[1]):
        o = np.flatnonzero(v.mask[:, j])
        if len(o) < MIN_MODELS:
            continue
        # only models with at least one other benchmark can be predicted
        other = v.mask[o].sum(1) - 1 > 0
        o = o[other]
        if len(o) < MIN_MODELS:
            continue
        fold = rng.permutation(len(o)) % folds
        pred = np.empty(len(o))
        for f in range(folds):
            te = o[fold == f]
            m2 = v.mask.copy()
            m2[te, j] = False
            mod = factor.fit(Z0, m2, k=k, lam=lam, seed=seed)
            pred[fold == f] = factor.predict(mod, rows=te, cols=[j])[:, 0]
        y = Z0[o, j]
        ss = ((y - y.mean()) ** 2).sum()
        r2 = float(1 - ((y - pred) ** 2).sum() / ss) if ss > 0 else np.nan
        zse = v.ZSE[o, j]
        var = np.var(y, ddof=1)
        rel = float(np.clip(1 - np.nanmean(zse ** 2) / var, 0.05, 1)) if np.isfinite(zse).any() and var > 0 else np.nan
        # noise ceiling: the more pessimistic of latent- and raw-scale sampling reliability
        raw, rse = v.V[o, j], v.SE[o, j]
        if np.isfinite(rse).any() and np.var(raw) > 0:
            rel = float(np.nanmin([rel, np.clip(1 - np.nanmean(rse ** 2) / np.var(raw, ddof=1), 0.05, 1)]))
        d = {"r2_oos": r2, "rho_oos": float(stats.spearmanr(y, pred).statistic), "n_pred": int(len(o)),
             "_rows": o, "_resid": (y - pred) / (np.std(y) or 1.0)}
        d["unique"] = float(np.clip(1 - r2, 0, 1))
        if np.isfinite(rel):
            d["latent_reliability"] = rel
            # with a low noise ceiling the split between noise and unique signal is not identifiable
            if rel >= 0.5:
                d["unique_reliable"] = float(np.clip((rel - max(r2, 0)) / rel, 0, 1))
        res[j] = d
    return res


def g_loading(v: View, mod=None):
    U = factor.general(np.nan_to_num(v.Z), v.mask)["U"]
    out = {}
    for j in range(v.mask.shape[1]):
        o = v.mask[:, j]
        if o.sum() >= MIN_MODELS and U.shape[1] > 0:
            out[j] = float(np.corrcoef(v.Z[o, j], U[o, 0])[0, 1])
    return out


def pairwise(v: View, min_overlap=MIN_MODELS):
    """Spearman correlation between every pair of benchmarks on overlapping models."""
    p = v.mask.shape[1]
    R = np.full((p, p), np.nan)
    N = np.zeros((p, p), int)
    for a in range(p):
        for b in range(a, p):
            o = v.mask[:, a] & v.mask[:, b]
            N[a, b] = N[b, a] = o.sum()
            if o.sum() >= min_overlap:
                if a == b:
                    R[a, a] = 1.0
                    continue
                r = stats.spearmanr(v.V[o, a], v.V[o, b]).statistic
                R[a, b] = R[b, a] = r
    return R, N


# ---------------------------------------------------------------- reliability from per-item data

def item_reliability(items: pd.DataFrame, n_split=100, seed=0):
    """items: long table model_raw,item_id,correct. Returns split-half (Spearman-Brown) reliability of the
    model scores, KR-20, and item-health fractions."""
    W = items.pivot_table(index="model_raw", columns="item_id", values="correct", aggfunc="mean")
    W = W.dropna(axis=1, thresh=int(0.9 * len(W))).dropna(axis=0, thresh=int(0.9 * W.shape[1]) if W.shape[1] else 0)
    if W.shape[0] < 5 or W.shape[1] < 20:
        return {}
    X = W.fillna(W.mean()).values
    rng = np.random.default_rng(seed)
    rs = []
    for _ in range(n_split):
        perm = rng.permutation(X.shape[1])
        a, b = perm[: len(perm) // 2], perm[len(perm) // 2:]
        r = np.corrcoef(X[:, a].mean(1), X[:, b].mean(1))[0, 1]
        if np.isfinite(r):
            rs.append(2 * r / (1 + r))
    tot = X.sum(1)
    k = X.shape[1]
    pq = (X.mean(0) * (1 - X.mean(0))).sum()
    kr20 = float(k / (k - 1) * (1 - pq / np.var(tot, ddof=1))) if np.var(tot) > 0 else np.nan
    pbis = []
    for c in range(k):
        x = X[:, c]
        if x.std() > 0:
            rest = (tot - x) / (k - 1)
            pbis.append(np.corrcoef(x, rest)[0, 1])
        else:
            pbis.append(np.nan)
    pbis = np.array(pbis)
    pm = X.mean(0)
    return {
        "split_half": float(np.median(rs)) if rs else np.nan,
        "kr20": kr20,
        "items": int(k),
        "item_models": int(X.shape[0]),
        "frac_items_all_correct": float(np.mean(pm >= 0.999)),
        "frac_items_none_correct": float(np.mean(pm <= 0.001)),
        "frac_items_negative_discrimination": float(np.nanmean(pbis < 0)),
        "frac_items_low_discrimination": float(np.nanmean(pbis < 0.1)),
    }


# ---------------------------------------------------------------- cross-source agreement / vendor inflation

def cross_source(long: pd.DataFrame, bench_id: str, min_pairs=5):
    """Agreement between independent sources reporting the same (model, benchmark).

    vendor_gap = mean(vendor-reported - third-party) on matched models (fraction points).
    """
    d = long[long["bench_id"] == bench_id]
    if d.empty:
        return {}
    vend = d[d["vendor_reported"] == 1].groupby("model_id")["value"].median()
    third = d[d["vendor_reported"] == 0]
    out = {}
    tp = third.groupby("model_id")["value"].median()
    both = vend.index.intersection(tp.index)
    if len(both) >= min_pairs and d["scale"].iloc[0] == "fraction":
        g = (vend[both] - tp[both]).values
        out["vendor_gap"] = float(np.mean(g))
        out["vendor_gap_se"] = float(np.std(g, ddof=1) / np.sqrt(len(g)))
        out["vendor_pairs"] = int(len(both))
        out["vendor_rank_agreement"] = float(stats.spearmanr(vend[both], tp[both]).statistic)
    # agreement between distinct third-party sources
    srcs = third.pivot_table(index="model_id", columns="source", values="value", aggfunc="median")
    pairs = []
    cols = list(srcs.columns)
    for a in range(len(cols)):
        for b in range(a + 1, len(cols)):
            x = srcs[[cols[a], cols[b]]].dropna()
            if len(x) >= min_pairs:
                pairs.append((len(x), stats.spearmanr(x.iloc[:, 0], x.iloc[:, 1]).statistic,
                              float((x.iloc[:, 0] - x.iloc[:, 1]).abs().mean())))
    if pairs:
        w = np.array([p[0] for p in pairs], float)
        out["source_rank_agreement"] = float(np.average([p[1] for p in pairs], weights=w))
        out["source_mean_abs_diff"] = float(np.average([p[2] for p in pairs], weights=w))
        out["source_pairs"] = int(w.sum())
    return out


# ---------------------------------------------------------------- external criterion

def external(v: View, j: int, crit_col: int | None):
    if crit_col is None or crit_col == j:
        return {}
    o = v.mask[:, j] & v.mask[:, crit_col]
    if o.sum() < MIN_MODELS:
        return {}
    return {"rho_arena": float(stats.spearmanr(v.V[o, j], v.V[o, crit_col]).statistic), "n_arena": int(o.sum())}
