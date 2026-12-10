"""Low-rank latent-ability model for an incomplete models x benchmarks score matrix.

Scores are first put on a common, roughly linear scale (see transform.py): accuracy-type scores are
chance-corrected and logit-transformed, Elo-type scores are divided by the logistic scale (400/ln 10).
Columns share one scale (see standardize), and we fit

    Z[m, b] ~= U[m] . V[b] + c[b]        (rank k plus a per-benchmark intercept, ridge ALS)

on observed entries only. This is the factor-analytic view used by Burnell et al. (2023), Ruan et al.
(2024, observational scaling laws) and the Epoch Capabilities Index, written so that every function can be
re-fit on any subset of the data (needed for leave-one-out and temporal out-of-sample evaluation).
"""
from __future__ import annotations

import numpy as np


def standardize(Z, mask, percol=None):
    """Put Z on one shared scale. Returns (Zs, mu, sd), with mu and sd per column.

    Latent-scale columns (chance-corrected logits, Elo / logistic scale) are already comparable across
    benchmarks, so they share one global centre and scale: per-benchmark difficulty and discrimination are
    then learned by the model (intercept b and loadings V), as in item response theory. Standardizing each
    column over the models that happened to take it would make abilities incomparable across eras (a frontier
    model on frontier-only benchmarks would look "average"). Columns on arbitrary scales (raw minutes, ratings,
    BLEU) are standardized per column; by default these are detected as columns with |Z| > 12, which no
    logit (clipped at +-5.3) or Elo/173.7 value reaches.
    """
    Zm = np.where(mask, Z, np.nan)
    with np.errstate(all="ignore"):
        cmax = np.nanmax(np.abs(Zm), axis=0)
    if percol is None:
        percol = np.isfinite(cmax) & (cmax > 12)
    percol = np.asarray(percol, bool)
    mu = np.zeros(Z.shape[1])
    sd = np.ones(Z.shape[1])
    with np.errstate(all="ignore"):
        cm, cs = np.nanmean(Zm, axis=0), np.nanstd(Zm, axis=0)
        g = Zm[:, ~percol]
        gm, gs = (np.nanmean(g), np.nanstd(g)) if np.isfinite(g).any() else (0.0, 1.0)
    gm = gm if np.isfinite(gm) else 0.0
    gs = gs if np.isfinite(gs) and gs > 1e-9 else 1.0
    mu[~percol], sd[~percol] = gm, gs
    mu[percol] = np.where(np.isfinite(cm[percol]), cm[percol], 0.0)
    sd[percol] = np.where(np.isfinite(cs[percol]) & (cs[percol] > 1e-9), cs[percol], 1.0)
    Zs = np.where(mask, (Z - mu) / sd, 0.0)
    return Zs, mu, sd


def als(Zs, mask, k=2, lam=1.0, iters=80, seed=0, tol=1e-6):
    """Ridge ALS with a per-benchmark intercept on observed entries: Zs[m,b] ~ U[m].V[b] + c[b].

    Returns U (n_models x k), V (n_bench x k), c (n_bench). Rows/columns with no observations get zero
    factors. Factors are rotated so that column 0 is the principal ('general') direction with positive
    mean loading. The intercept is lightly penalized (lam/100) so it is identified for sparse columns.
    """
    n, p = Zs.shape
    rng = np.random.default_rng(seed)
    U = rng.normal(scale=0.1, size=(n, k))
    V = rng.normal(scale=0.1, size=(p, k))
    M = mask.astype(float)
    cnt = np.maximum(M.sum(0), 1)
    c = (Zs * M).sum(0) / cnt
    Iu = lam * np.eye(k)
    Iv = np.diag([lam] * k + [lam / 100])
    prev = np.inf
    for _ in range(iters):
        R0 = (Zs - c) * M
        G = (M @ np.einsum("pi,pj->pij", V, V).reshape(p, k * k)).reshape(n, k, k) + Iu
        U = np.linalg.solve(G, (R0 @ V)[..., None])[..., 0]
        Ua = np.c_[U, np.ones(n)]
        ka = k + 1
        G = (M.T @ np.einsum("ni,nj->nij", Ua, Ua).reshape(n, ka * ka)).reshape(p, ka, ka) + Iv
        Va = np.linalg.solve(G, ((Zs * M).T @ Ua)[..., None])[..., 0]
        V, c = Va[:, :k], Va[:, k]
        R = (Zs - U @ V.T - c) * M
        loss = (R ** 2).sum() + lam * ((U ** 2).sum() + (V ** 2).sum())
        if abs(prev - loss) < tol * max(1.0, prev):
            break
        prev = loss
    # centre abilities (shift absorbed by the intercept) before rotating
    um = U.mean(0) if n else np.zeros(k)
    c = c + V @ um
    U = U - um
    U, V = _rotate(U, V)
    return U, V, c


def _rotate(U, V):
    """Rotate (U, V) to principal axes of the fitted low-rank matrix; first axis = general factor."""
    k = U.shape[1]
    if k == 0:
        return U, V
    Qu, Ru = np.linalg.qr(U)
    Qv, Rv = np.linalg.qr(V)
    A, s, Bt = np.linalg.svd(Ru @ Rv.T)
    sq = np.sqrt(s)
    U2 = Qu @ A * sq
    V2 = Qv @ Bt.T * sq
    # general factor = the direction of the average benchmark's loading (the "positive manifold"), not the
    # largest principal axis: with era-blocked data the largest axis can be a contrast between old and new
    # benchmarks. An orthogonal rotation within the k-space leaves U V^T unchanged.
    if k > 1:
        w = V2.mean(0)
        if np.linalg.norm(w) > 1e-12:
            Q, _ = np.linalg.qr(np.c_[w / np.linalg.norm(w), np.eye(k)][:, :k])
            if Q[:, 0] @ w < 0:
                Q[:, 0] *= -1
            U2, V2 = U2 @ Q, V2 @ Q
    for c in range(k):
        if V2[:, c].mean() < 0:
            U2[:, c] *= -1
            V2[:, c] *= -1
    return U2, V2


def fit(Z, mask, k=2, lam=1.0, seed=0):
    Zs, mu, sd = standardize(Z, mask)
    U, V, c = als(Zs, mask, k=k, lam=lam, seed=seed)
    return {"U": U, "V": V, "c": c, "mu": mu, "sd": sd, "k": k, "lam": lam}


def general(Z, mask, lam=3.0, iters=200, tol=1e-7, seed=0):
    """General ability g: one-factor model Zs[m,b] ~ c[b] + u[m] v[b] with non-negative loadings v >= 0.

    Kept separate from the k-factor model used for prediction. Old and new models are mostly scored on
    disjoint benchmarks, so an unconstrained one-factor fit can flip the sign of the factor within each
    era block (it then gave MMLU a negative loading and ranked Pythia-70M above GPT-4). Requiring every
    loading to be non-negative (all scales are higher-is-better after transform.latent) pins the sign in
    every block; abilities start from each model's mean residual so no block starts at the wrong sign.
    """
    Zs, mu, sd = standardize(Z, mask)
    n, p = Zs.shape
    M = mask.astype(float)
    cnt = np.maximum(M.sum(0), 1)
    c = (Zs * M).sum(0) / cnt
    rc = np.maximum(M.sum(1), 1)
    u = (((Zs - c) * M).sum(1) / rc)
    u = u - u[M.sum(1) > 0].mean() if (M.sum(1) > 0).any() else u
    v = np.ones(p)
    prev = np.inf
    for _ in range(iters):
        # loadings and intercepts: per-benchmark 2x2 ridge solve, then project v onto v >= 0
        su, suu, s1 = M.T @ u, M.T @ (u * u), M.sum(0)
        zu, z1 = (Zs * M).T @ u, (Zs * M).sum(0)
        a11, a12, a22 = suu + lam, su, s1 + lam / 100
        det = a11 * a22 - a12 * a12
        v = np.where(det > 1e-12, (a22 * zu - a12 * z1) / np.where(det > 1e-12, det, 1), 0.0)
        c = np.where(det > 1e-12, (a11 * z1 - a12 * zu) / np.where(det > 1e-12, det, 1), z1 / np.maximum(a22, 1e-12))
        neg = v < 0
        v[neg] = 0.0
        c[neg] = z1[neg] / a22[neg]
        # abilities
        u = (((Zs - c) * M) @ v) / (M @ (v * v) + lam)
        R = (Zs - np.outer(u, v) - c) * M
        loss = (R ** 2).sum() + lam * ((u ** 2).sum() + (v ** 2).sum())
        if abs(prev - loss) < tol * max(1.0, prev):
            break
        prev = loss
    obs = M.sum(1) > 0
    um = u[obs].mean() if obs.any() else 0.0
    c = c + v * um
    u = u - um
    return {"U": u[:, None], "V": v[:, None], "c": c, "mu": mu, "sd": sd, "k": 1, "lam": lam}


def predict(model, rows=None, cols=None):
    U, V, c, mu, sd = model["U"], model["V"], model["c"], model["mu"], model["sd"]
    if rows is not None:
        U = U[rows]
    if cols is not None:
        V, c, mu, sd = V[cols], c[cols], mu[cols], sd[cols]
    return (U @ V.T + c) * sd + mu


def cv_select(Z, mask, ks=(1, 2, 3, 4, 5), lams=(0.3, 1.0, 3.0, 10.0), folds=5, seed=0):
    """Choose rank and ridge by K-fold CV over observed entries. Returns (best_k, best_lam, table)."""
    rng = np.random.default_rng(seed)
    obs = np.argwhere(mask)
    fold = rng.integers(0, folds, size=len(obs))
    table = []
    for k in ks:
        for lam in lams:
            se, tot = 0.0, 0
            for f in range(folds):
                test = obs[fold == f]
                m2 = mask.copy()
                m2[test[:, 0], test[:, 1]] = False
                mod = fit(Z, m2, k=k, lam=lam, seed=seed)
                P = predict(mod)
                d = (P[test[:, 0], test[:, 1]] - Z[test[:, 0], test[:, 1]]) / mod["sd"][test[:, 1]]
                se += float((d ** 2).sum())
                tot += len(test)
            table.append({"k": k, "lam": lam, "mse": se / max(tot, 1)})
    best = min(table, key=lambda r: r["mse"])
    return best["k"], best["lam"], table
