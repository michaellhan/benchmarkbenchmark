"""Put heterogeneous benchmark scores on a common latent scale.

fraction scores:  y = logit( clip( (v - c) / (1 - c), eps, 1 - eps ) ), c = chance level
elo scores:       y = v / (400 / ln 10)          (Elo differences are logits of win probability)
other scores:     y = v                          (standardized per column later)

The chance correction matters: 25% on 4-way multiple choice is zero ability, not 25%.
"""
from __future__ import annotations

import numpy as np

EPS = 0.005
ELO_SCALE = 400.0 / np.log(10.0)


def chance_corrected(v, chance):
    c = np.nan_to_num(np.asarray(chance, dtype=float), nan=0.0)
    return (np.asarray(v, dtype=float) - c) / (1.0 - c)


def latent(v, scale, chance):
    v = np.asarray(v, dtype=float)
    scale = np.asarray(scale)
    out = np.array(v, dtype=float)
    frac = scale == "fraction"
    if frac.any():
        cc = chance_corrected(v[frac], np.broadcast_to(chance, v.shape)[frac])
        cc = np.clip(cc, EPS, 1 - EPS)
        out[frac] = np.log(cc / (1 - cc))
    elo = scale == "elo"
    out[elo] = v[elo] / ELO_SCALE
    low = scale == "lower"
    out[low] = -v[low]
    lg = scale == "log"
    out[lg] = np.arcsinh(v[lg])  # log-like for large values, defined for zero and negative ones
    return out


def binomial_se(p, n):
    p = np.asarray(p, dtype=float)
    n = np.asarray(n, dtype=float)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.sqrt(np.clip(p * (1 - p), 1e-6, None) / n)


def latent_se(p, se, scale, chance):
    """Delta-method SE on the latent scale."""
    p = np.asarray(p, dtype=float)
    se = np.asarray(se, dtype=float)
    scale = np.asarray(scale)
    out = np.array(se, dtype=float)
    frac = scale == "fraction"
    c = np.nan_to_num(np.broadcast_to(np.asarray(chance, dtype=float), p.shape), nan=0.0)
    cc = np.clip((p - c) / (1 - c), EPS, 1 - EPS)
    deriv = 1.0 / (cc * (1 - cc) * (1 - c))
    out[frac] = (se * deriv)[frac]
    elo = scale == "elo"
    out[elo] = se[elo] / ELO_SCALE
    lg = scale == "log"
    out[lg] = (se / np.sqrt(1 + p * p))[lg]
    return out
