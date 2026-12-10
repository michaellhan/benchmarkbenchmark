"""The analysis-ready dataset: one primary score per (model, benchmark) plus every alternative score."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CLEAN = ROOT / "data" / "clean"

POPULATIONS = {
    "frontier": "Frontier models: within the top tier of capability when released",
    "open": "Open-weights models from model developers (no community fine-tunes or merges)",
    "all": "All developer-released models (no community fine-tunes or merges)",
}


class Dataset:
    def __init__(self, models: pd.DataFrame, benches: pd.DataFrame, primary: pd.DataFrame, long: pd.DataFrame):
        self.models = models.reset_index(drop=True)
        self.benches = benches.reset_index(drop=True)
        self.long = long
        self.mid = {m: i for i, m in enumerate(self.models["model_id"])}
        self.bid = {b: i for i, b in enumerate(self.benches["bench_id"])}
        n, p = len(self.models), len(self.benches)
        self.V = np.full((n, p), np.nan)
        self.SE = np.full((n, p), np.nan)
        self.D = np.full((n, p), np.datetime64("NaT"), dtype="datetime64[ns]")
        pr = primary[primary["model_id"].isin(self.mid) & primary["bench_id"].isin(self.bid)]
        r = pr["model_id"].map(self.mid).values
        c = pr["bench_id"].map(self.bid).values
        self.V[r, c] = pr["value"].values
        self.SE[r, c] = pr["se"].values
        self.D[r, c] = pd.to_datetime(pr["visible_date"]).values
        self.latest = pd.Timestamp(np.nanmax(self.D.astype("datetime64[D]").astype("float")).astype("datetime64[D]")) \
            if np.isfinite(self.D.astype("datetime64[D]").astype("float")).any() else pd.Timestamp.today()
        if "log_compute" not in self.models:
            comp = pd.to_numeric(self.models.get("training_compute_flop"), errors="coerce")
            self.models["log_compute"] = np.log10(comp) if comp is not None else np.nan

    def pop_mask(self, pop):
        m = self.models
        community = m.get("community", pd.Series(False, index=m.index)).fillna(False).astype(bool).values
        # agent scaffolds and products are not models: out of every population (they still count for records)
        community = community | m.get("is_system", pd.Series(False, index=m.index)).fillna(False).astype(bool).values
        if pop == "all":
            return ~community
        if pop == "open":
            return (~community) & (m["open_weights"].fillna(0).astype(float).values == 1)
        if pop == "frontier":
            return (~community) & (m["is_frontier"].fillna(0).astype(float).values == 1)
        if pop == "community":
            return community
        raise ValueError(pop)

    @classmethod
    def load(cls, path=CLEAN):
        path = Path(path)
        models = pd.read_parquet(path / "models.parquet")
        benches = pd.read_parquet(path / "benchmarks.parquet")
        primary = pd.read_parquet(path / "primary.parquet")
        long = pd.read_parquet(path / "scores.parquet")
        for d in (models, benches):
            d["release_date"] = pd.to_datetime(d["release_date"], errors="coerce")
        return cls(models, benches, primary, long)


def synthetic(n_models=300, n_bench=40, seed=0):
    """Synthetic data with a known 2-factor structure, staggered model/benchmark release dates, saturation
    and a few deliberately noisy / redundant / contaminated benchmarks. Used for tests only."""
    rng = np.random.default_rng(seed)
    start = pd.Timestamp("2020-01-01")
    mrel = start + pd.to_timedelta(np.sort(rng.uniform(0, 6 * 365, n_models)), unit="D")
    yrs = (mrel - start).days.values / 365.25
    g = 0.8 * yrs + rng.normal(0, 1, n_models)          # capability grows over time
    s = rng.normal(0, 1, n_models)                        # a second, specialized skill (e.g. coding)
    brel = start + pd.to_timedelta(np.sort(rng.uniform(-365, 5.5 * 365, n_bench)), unit="D")
    diff = np.linspace(-2, 6, n_bench) + rng.normal(0, 0.5, n_bench)  # later benchmarks harder
    a_g = rng.uniform(0.5, 1.5, n_bench)
    a_s = np.where(np.arange(n_bench) % 4 == 0, rng.uniform(0.8, 1.5, n_bench), rng.uniform(0, 0.2, n_bench))
    n_items = rng.choice([100, 200, 500, 1000, 5000], n_bench)
    n_items[3] = 30                                        # a tiny, noisy benchmark
    chance = rng.choice([0.0, 0.25], n_bench)
    rows = []
    for j in range(n_bench):
        for i in range(n_models):
            if rng.random() > 0.35:
                continue
            ev = max(mrel[i], brel[j]) + pd.Timedelta(days=int(rng.integers(0, 60)))
            lat = a_g[j] * g[i] + a_s[j] * s[i] - diff[j]
            p = chance[j] + (1 - chance[j]) / (1 + np.exp(-lat))
            v = rng.binomial(n_items[j], p) / n_items[j]
            rows.append((f"m{i}", f"b{j}", v, np.sqrt(max(v * (1 - v), 1e-4) / n_items[j]), ev))
    primary = pd.DataFrame(rows, columns=["model_id", "bench_id", "value", "se", "visible_date"])
    models = pd.DataFrame({"model_id": [f"m{i}" for i in range(n_models)], "release_date": mrel,
                           "open_weights": rng.integers(0, 2, n_models), "is_frontier": (g > np.percentile(g, 70)).astype(int),
                           "org": rng.choice(list("ABCDEFG"), n_models), "family": rng.choice(list("abcdefghij"), n_models),
                           "community": False})
    benches = pd.DataFrame({"bench_id": [f"b{j}" for j in range(n_bench)], "name": [f"Bench {j}" for j in range(n_bench)],
                            "release_date": brel, "n_items": n_items, "chance": chance, "scale": "fraction",
                            "category": np.where(a_s > 0.5, "code", "knowledge"), "label_error": 0.0})
    long = primary.assign(source="synth", vendor_reported=0, scale="fraction", setting="", source_url="")
    return Dataset(models, benches, primary, long), {"a_g": a_g, "a_s": a_s, "diff": diff}


def at(ds: Dataset, as_of) -> Dataset:
    """Shallow copy of ds as it would have looked at as_of: later scores, models and benchmarks hidden."""
    import copy
    as_of = np.datetime64(pd.Timestamp(as_of))
    d = copy.copy(ds)
    vis = ~(ds.D > as_of)
    vis &= ~(ds.models["release_date"].values[:, None] > as_of)
    vis &= ~(ds.benches["release_date"].values[None, :] > as_of)
    d.V = np.where(vis, ds.V, np.nan)
    d.SE = np.where(vis, ds.SE, np.nan)
    d.latest = pd.Timestamp(as_of)
    return d
