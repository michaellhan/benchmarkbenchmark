"""Robustness checks for the technical report's forecasting experiment, written to report/robustness.json.

For each population, rerun the origin-at-release forecasts under three information sets (see temporal.forecast_target):
"any" is what the site publishes, "prior_models" ranks only models released before the target, and "strict" also
places them using only scores visible before the target's release. Each run records the partial correlation of the
forecast with the outcome given model release date.

It also records how closely release date tracks general ability g within each population ("date_ability_rho").

    heavy .venv/bin/python pipeline/report_robustness.py
    .venv/bin/python pipeline/report_robustness.py --structure   # only refresh date_ability_rho
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bb import dataset, factor, metrics, temporal  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
COLS = ["n", "zero_shot", "zero_shot_partial", "few_shot_5", "few_shot_10", "baseline_release_date"]


def structure(ds):
    """Spearman correlation between model release date and g, over models with at least three scores."""
    out = {}
    for pop in ("frontier", "open", "all"):
        v = metrics.make_view(ds, pop=pop)
        g = factor.general(np.nan_to_num(v.Z), v.mask)["U"][:, 0]
        rel = ds.models["release_date"].values[v.rows]
        ok = (v.mask.sum(1) >= 3) & ~pd.isna(rel)
        out[pop] = {"rho": round(float(stats.spearmanr(rel[ok].astype("datetime64[D]").astype(float), g[ok]).statistic), 4),
                    "n": int(ok.sum())}
    return out


def main():
    path = ROOT / "report" / "robustness.json"
    ds = dataset.Dataset.load()
    if "--structure" in sys.argv:
        path.write_text(json.dumps({**json.loads(path.read_text()), "date_ability_rho": structure(ds)}, separators=(",", ":")))
        return
    out = {"data_through": ds.latest.strftime("%Y-%m-%d"), "date_ability_rho": structure(ds)}
    for pop in ("frontier", "open", "all"):
        rows = np.flatnonzero(ds.pop_mask(pop))
        out[pop] = {}
        for label in ("any", "prior_models", "strict"):
            recs = []
            for t in range(len(ds.benches)):
                r = temporal.forecast_target(ds, rows, t, with_baselines=True, info=label)
                if r is not None:
                    recs.append({"bench_id": ds.benches["bench_id"].iloc[t],
                                 **{c: (None if pd.isna(r.get(c, np.nan)) else round(float(r[c]), 4)) for c in COLS}})
            out[pop][label] = recs
            print(pop, label, len(recs), flush=True)
    path.write_text(json.dumps(out, separators=(",", ":")))


if __name__ == "__main__":
    main()
