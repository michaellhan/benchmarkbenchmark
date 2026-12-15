"""Default composite ('BB score'), with documented weights and fixed absolute anchors (not percentiles, so a
score means the same thing at every date and in every population). Uncertainty is shown as the 90% range of
each benchmark's rank when the weights are perturbed (Dirichlet, concentration 20) and component values are
jittered by their own uncertainty."""
from __future__ import annotations

import numpy as np

COMPONENTS = [
    # key, label, weight, description. Labels and descriptions are the plain ones shown on the site (docs/STYLE.md).
    ("predictive", "Predicts later benchmarks", 0.25,
     "How closely its ranking of models matches the benchmarks that came out after it, adjusted for release date"),
    ("resolution", "Separates top models", 0.20,
     "How many pairs among its 10 best recent models have scores too far apart to be luck"),
    ("headroom", "Room at the top", 0.15, "How long until the best models max it out (5 years or more gets full marks)"),
    ("reliability", "Low noise", 0.15, "How little the scores depend on which questions happened to be picked"),
    ("unique", "Adds something new", 0.10,
     "How much it measures that the other benchmarks don't already tell you"),
    ("contamination", "Safe from leaks", 0.15, "How unlikely it is that models saw the questions in training"),
]
WEIGHTS = {k: w for k, _, w, _ in COMPONENTS}
MIN_COMPONENTS = 4


def components(m: dict):
    """Map a benchmark's metric dict to [0,1] component scores (None = not available)."""
    c = {}
    pv = m.get("predictive", {}).get("partial") or m.get("predictive", {}).get("all")
    c["predictive"] = float(np.clip(pv["rho"], 0, 1)) if pv and "rho" in pv else None
    r = m.get("resolution", {})
    c["resolution"] = r.get("separability_frontier")
    s = m.get("saturation", {})
    if "years_to_saturation" in s:
        c["headroom"] = float(np.clip(s["years_to_saturation"] / 5.0, 0, 1))
    elif "headroom" in s:
        c["headroom"] = float(np.clip(s["headroom"], 0, 1))
    elif m.get("scale") == "elo":
        c["headroom"] = 1.0  # relative ratings cannot saturate
    else:
        c["headroom"] = None
    it = m.get("items", {})
    c["reliability"] = it.get("split_half") if it.get("split_half") is not None else r.get("sampling_reliability")
    c["unique"] = m.get("unique", {}).get("unique_reliable")
    c["contamination"] = m.get("contamination", {}).get("score")
    return {k: (None if v is None or (isinstance(v, float) and np.isnan(v)) else float(v)) for k, v in c.items()}


def score(comp: dict, weights=WEIGHTS):
    have = {k: v for k, v in comp.items() if v is not None}
    # A benchmark is ranked only if today's leading models have been run on it (frontier resolution is
    # measurable): the score rates usefulness for measuring current models, not historical interest.
    if len(have) < MIN_COMPONENTS or "resolution" not in have:
        return None
    w = sum(weights[k] for k in have)
    return 100.0 * sum(weights[k] * v for k, v in have.items()) / w


def rank_ranges(comps: dict, sds: dict, n=2000, seed=0):
    """comps: id -> component dict; sds: id -> component sd dict. Returns id -> (rank5, rank95)."""
    ids = [i for i in comps if score(comps[i]) is not None]
    if not ids:
        return {}
    keys = [k for k, *_ in COMPONENTS]
    base_w = np.array([WEIGHTS[k] for k in keys])
    rng = np.random.default_rng(seed)
    X = np.array([[comps[i].get(k) if comps[i].get(k) is not None else np.nan for k in keys] for i in ids])
    S = np.array([[sds.get(i, {}).get(k, 0.0) or 0.0 for k in keys] for i in ids])
    ranks = np.zeros((n, len(ids)), int)
    for t in range(n):
        w = rng.dirichlet(base_w * 20)
        Xj = np.clip(X + rng.normal(size=X.shape) * S, 0, 1)
        W = np.where(np.isnan(Xj), 0, w)
        sc = np.nansum(np.nan_to_num(Xj) * W, 1) / W.sum(1)
        ranks[t] = (-sc).argsort().argsort() + 1
    lo, hi = np.percentile(ranks, 5, axis=0), np.percentile(ranks, 95, axis=0)
    return {i: (int(lo[a]), int(hi[a])) for a, i in enumerate(ids)}
