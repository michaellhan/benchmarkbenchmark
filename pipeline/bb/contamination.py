"""Contamination resistance: three separately reported strands of evidence.

1. Design rubric (labelled as a rubric, not a measurement): secret test set, regular refresh with new items,
   canary string, documented contamination checks.
2. Literature evidence: measured inflation, i.e. score on the original items minus score on clean / rewritten /
   post-cutoff items (GSM8K vs GSM1k, LiveCodeBench pre/post release windows, clean-vs-dirty subsets...).
3. Our own test, post-release overperformance: a model's residual on benchmark B after predicting B from all
   its OTHER benchmarks (cross-validated). If models whose training data post-dates B's release overperform
   their predicted score more than models trained before B existed, B's items or close variants have likely
   leaked into training data, or labs optimize for B specifically. Either way the score overstates capability.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

RUBRIC = [
    ("secret_test", 0.40, "Test items are not public (private or held-out set)"),
    ("dynamic_refresh", 0.40, "New items are added regularly, so recent items post-date training data"),
    ("canary_string", 0.10, "Ships a canary string so trainers can filter it"),
    ("contamination_checks", 0.10, "Authors document a contamination analysis"),
]


def _flag(row, *names):
    for n in names:
        v = row.get(n)
        if v is not None and not (isinstance(v, float) and np.isnan(v)) and str(v).strip() not in ("", "nan"):
            try:
                return float(v) >= 1
            except ValueError:
                return str(v).lower() in ("true", "yes", "y")
    return None


def design_score(b: pd.Series):
    parts = {
        "secret_test": _flag(b, "private_holdout") or (_flag(b, "test_set_public") is False),
        "dynamic_refresh": _flag(b, "dynamic_refresh"),
        "canary_string": _flag(b, "canary_string"),
        "contamination_checks": _flag(b, "contamination_checks"),
    }
    known = [k for k, v in parts.items() if v is not None]
    if not known and _flag(b, "test_set_public") is None:
        return None
    score = sum(w for k, w, _ in RUBRIC if parts.get(k))
    return {"score": float(score), "parts": {k: bool(v) for k, v in parts.items() if v is not None}}


def literature_score(ev: pd.DataFrame, bench_id: str):
    d = ev[ev["benchmark_id"] == bench_id].copy()
    if d.empty:
        return None
    for c in ("value_original", "value_clean", "gap"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    g = d["gap"].where(d["gap"].notna(), d["value_original"] - d["value_clean"])
    # gaps reported in points instead of fractions
    g = np.where(np.abs(g) > 1.0, g / 100.0, g)
    g = pd.Series(g).dropna()
    if g.empty:
        return {"n": int(len(d)), "types": sorted(d["evidence_type"].dropna().unique().tolist())}
    return {"mean_gap": float(g.mean()), "max_gap": float(g.max()), "n": int(len(g)),
            "se": float(g.std(ddof=1) / np.sqrt(len(g))) if len(g) > 1 else None,
            "types": sorted(d["evidence_type"].dropna().unique().tolist()),
            "score": float(np.clip(1 - max(g.mean(), 0) / 0.10, 0, 1))}


def overperformance(ds, view, uniq: dict, j: int, lag_days=180, min_group=6):
    """Mean CV residual of 'exposed' minus 'unexposed' models (in SDs of the benchmark's latent score)."""
    u = uniq.get(j)
    if not u or "_rows" not in u:
        return None
    rows = view.rows[u["_rows"]]
    resid = u["_resid"]
    m = ds.models.iloc[rows]
    b_rel = ds.benches["release_date"].iloc[view.cols[j]]
    if pd.isna(b_rel):
        return None
    cutoff = pd.to_datetime(m["training_cutoff"], errors="coerce") if "training_cutoff" in m else \
        pd.Series(pd.NaT, index=m.index)
    # unknown cutoff: assume release date minus 6 months
    cutoff = cutoff.fillna(pd.to_datetime(m["release_date"]) - pd.Timedelta(days=182))
    exposed = (cutoff > b_rel + pd.Timedelta(days=lag_days)).values
    unexposed = (cutoff < b_rel).values
    if exposed.sum() < min_group or unexposed.sum() < min_group:
        return None
    a, c = resid[exposed], resid[unexposed]
    t = stats.ttest_ind(a, c, equal_var=False)
    diff = float(a.mean() - c.mean())
    se = float(np.sqrt(a.var(ddof=1) / len(a) + c.var(ddof=1) / len(c)))
    return {"diff_sd": diff, "lo": diff - 1.96 * se, "hi": diff + 1.96 * se, "p": float(t.pvalue),
            "n_exposed": int(exposed.sum()), "n_unexposed": int(unexposed.sum()),
            "score": float(np.clip(1 - max(diff, 0) / 0.5, 0, 1))}


def combine(design, lit, over):
    """Contamination-resistance score in [0,1] and a label of what it rests on."""
    parts, basis = [], []
    if design is not None:
        parts.append((design["score"], 1.0)); basis.append("rubric")
    if lit is not None and "score" in lit:
        parts.append((lit["score"], 1.0)); basis.append("literature")
    if over is not None and over["n_exposed"] + over["n_unexposed"] >= 20:
        parts.append((over["score"], 0.5)); basis.append("overperformance")
    if not parts:
        return None, []
    w = sum(p[1] for p in parts)
    return float(sum(p[0] * p[1] for p in parts) / w), basis
