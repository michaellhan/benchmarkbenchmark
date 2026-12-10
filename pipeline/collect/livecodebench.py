"""LiveCodeBench collector.

Source: the leaderboard site repo github.com/LiveCodeBench/livecodebench.github.io, whose JSON files hold
per-problem pass@1 for every model with each problem's contest date. Every historical version of those files is
cached (gzip) under data/raw/livecodebench/versions/ so that models later dropped from the site are kept.

Outputs
  data/normalized/livecodebench.csv          mean pass@1 per model over contest-date windows (computed from the
                                             per-problem file exactly as the leaderboard UI does: plain mean)
  data/meta/contamination_evidence_lcb.csv   pre- vs post-cutoff pass@1 per model (stratified by platform x
                                             difficulty), using the cutoff date LCB itself stores per model
  data/items/livecodebench/livecodebench_<scenario>.parquet   per-problem pass@1 (float in [0,1])
  data/meta/models_code.csv (rows with source=livecodebench)

Run:  .venv/bin/python -I pipeline/collect/livecodebench.py   (network: git fetch from GitHub)
"""
from __future__ import annotations

import collections
import datetime as dt
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import code_lb_common as C  # noqa: E402

SRC = "livecodebench"
RAWDIR = C.RAW / SRC
REPO_URL = "https://github.com/LiveCodeBench/livecodebench.github.io.git"
GH_BLOB = "https://github.com/LiveCodeBench/livecodebench.github.io/blob/{commit}/{path}"

SCENARIOS = {
    "generation": ("LiveCodeBench (code generation)",
                   ["src/mocks/performances_generation.json", "build/performances_generation.json",
                    "build/v5.json", "src/mocks/2024_02_26.json"]),
    "execution": ("LiveCodeBench (code execution)", ["src/mocks/performances_execution.json"]),
    "testgen": ("LiveCodeBench (test output prediction)", ["src/mocks/performances_testgen.json"]),
    "repair": ("LiveCodeBench (self-repair)", ["src/mocks/performances_repair.json"]),
}
DEFAULT_CUTOFF = "2023-04-30"  # LCB's placeholder date for closed models: means "count every problem"
FIXED_WINDOWS = [
    ("2023-05-01", "2025-05-01", "all problems (contest date 2023-05-01..2025-04-30)"),
    ("2024-08-01", "2025-02-01", "contest date 2024-08-01..2025-01-31 (the window vendors call LCB v5 24.08-25.02)"),
    ("2025-02-01", "2025-05-01", "contest date 2025-02-01..2025-04-30 (the problems added in release v6)"),
]
MIN_COVERAGE = 0.95
MIN_WINDOW_ITEMS = 20
# per-record score keys -> variant label (code execution reports a direct and a chain-of-thought pass@1)
VARIANT_KEYS = {"pass@1": "", "Pass@1": "direct", "Pass@1-COT": "CoT"}


def ms_to_date(ms) -> str:
    return dt.datetime.fromtimestamp(ms / 1000, dt.UTC).date().isoformat()


def fetch_versions(repo: Path):
    """Cache every historical version of every scenario file; returns {scenario: [(date, commit, path, file)]}."""
    out = {}
    for scen, (_, paths) in SCENARIOS.items():
        vers = []
        for path in paths:
            for commit, date in C.file_history(repo, path, ref="origin/HEAD"):
                cache = RAWDIR / "versions" / scen / f"{date}_{commit[:10]}_{Path(path).stem}.json.gz"
                if not cache.exists():
                    try:
                        data = C.git_bytes(repo, "show", f"{commit}:{path}")
                    except Exception as e:  # deleted in that commit
                        print("skip", commit, path, e, file=sys.stderr)
                        continue
                    if not data.strip():
                        continue
                    cache.parent.mkdir(parents=True, exist_ok=True)
                    with gzip.open(cache, "wb") as f:
                        f.write(data)
                vers.append((date, commit, path, cache))
        vers.sort(key=lambda v: (v[0], v[1]))
        out[scen] = vers
    return out


def load_version(cache: Path):
    with gzip.open(cache, "rb") as f:
        try:
            d = json.load(f)
        except json.JSONDecodeError:
            return None
    if not isinstance(d, dict) or "performances" not in d:
        return None
    return d


def quarter(date: str) -> str:
    y, m = int(date[:4]), int(date[5:7])
    return f"{y}Q{(m - 1) // 3 + 1}"


def main():
    repo, _ = C.ensure_clone(REPO_URL, RAWDIR / "site_repo")
    versions = fetch_versions(repo)
    rows, contam, models_meta, item_frames = [], [], {}, {}

    for scen, (bench, _) in SCENARIOS.items():
        latest = {}       # model -> (date, commit, path, {qid: pass1})
        first_seen = {}   # model -> date
        model_info = {}   # model -> dict from latest version's models list
        qmeta = {}        # qid -> (contest_date, difficulty, platform)
        for date, commit, path, cache in versions[scen]:
            d = load_version(cache)
            if d is None:
                continue
            per_model = collections.defaultdict(dict)
            for p in d["performances"]:
                if p.get("model") is None:
                    continue
                qid = str(p["question_id"]) + (f":{p['sample_id']}" if p.get("sample_id") is not None else "")
                # -1 is the site's "not evaluated" sentinel (e.g. no CoT run for a model)
                variants = {k: p[k] for k in VARIANT_KEYS if p.get(k) is not None and float(p[k]) >= 0}
                if not variants:
                    continue
                for k, v in variants.items():
                    per_model[(p["model"], VARIANT_KEYS[k])][qid] = float(v) / 100.0
                cd = ms_to_date(p["date"]) if isinstance(p.get("date"), (int, float)) else str(p.get("date"))[:10]
                qmeta[qid] = (cd, p.get("difficulty"), p.get("platform"))
            for m in d.get("models", []):
                rep = m.get("model_repr") or m.get("model_name")
                if any(k[0] == rep for k in per_model):
                    model_info[rep] = m
            for model, res in per_model.items():
                first_seen.setdefault(model, date)
                latest[model] = (date, commit, path, res)

        # universe of problems per window = every problem seen in any version
        all_q = sorted(qmeta)
        windows = []
        for lo, hi, label in FIXED_WINDOWS:
            qs = {q for q in all_q if lo <= qmeta[q][0] < hi}
            windows.append((label, qs))
        by_q = collections.defaultdict(set)
        for q in all_q:
            by_q[quarter(qmeta[q][0])].add(q)
        for qtr in sorted(by_q):
            windows.append((f"contest date {qtr}", by_q[qtr]))

        item_rows = collections.defaultdict(list)
        for (model, variant), (date, commit, path, res) in sorted(latest.items()):
            info = model_info.get(model, {})
            cutoff = ms_to_date(info["release_date"]) if isinstance(info.get("release_date"), (int, float)) else ""
            url = GH_BLOB.format(commit=commit, path=path)
            style = info.get("model_style", "")
            setting = (f"pass@1 (LCB sampling); scenario={scen}" + (f"; {variant}" if variant else "")
                       + (f"; model_style={style}" if style else ""))
            for label, qs in windows:
                if len(qs) < MIN_WINDOW_ITEMS:
                    continue
                have = [q for q in qs if q in res]
                if len(have) < MIN_COVERAGE * len(qs):
                    continue
                val = sum(res[q] for q in have) / len(have)
                rows.append(dict(
                    source=SRC, model_raw=model, model_org="", benchmark_raw=bench, subset=label,
                    metric="pass@1", value=round(val, 6), scale="fraction", stderr=None, n_items=len(have),
                    setting=setting, eval_date=first_seen[(model, variant)], vendor_reported=0, source_url=url,
                    notes=(f"mean of per-problem pass@1 over {len(have)}/{len(qs)} problems in window, computed from "
                           f"the leaderboard's per-problem file (version {date}); eval_date = first leaderboard "
                           f"version listing this model"
                           + (f"; LCB contamination cutoff for this model = {cutoff}" if cutoff else "")),
                ))
            for q, v in res.items():
                item_rows[variant].append((model, q, v))

            # contamination: pre vs post LCB's own cutoff marker, stratified by (platform, difficulty)
            if scen == "generation" and not variant and cutoff and cutoff != DEFAULT_CUTOFF:
                pre = [q for q in res if qmeta[q][0] <= cutoff]
                post = [q for q in res if qmeta[q][0] > cutoff]
                if len(pre) >= 30 and len(post) >= 30:
                    cell = lambda q: (qmeta[q][2], qmeta[q][1])
                    pre_c, post_c = collections.defaultdict(list), collections.defaultdict(list)
                    for q in pre:
                        pre_c[cell(q)].append(res[q])
                    for q in post:
                        post_c[cell(q)].append(res[q])
                    shared = [c for c in post_c if c in pre_c]
                    n_post_shared = sum(len(post_c[c]) for c in shared)
                    if n_post_shared >= 30:
                        w = {c: len(post_c[c]) / n_post_shared for c in shared}
                        orig = sum(w[c] * (sum(pre_c[c]) / len(pre_c[c])) for c in shared)
                        clean = sum(sum(post_c[c]) for c in shared) / n_post_shared
                        raw_pre = sum(res[q] for q in pre) / len(pre)
                        raw_post = sum(res[q] for q in post) / len(post)
                        contam.append(dict(
                            benchmark_id="livecodebench", evidence_type="post_cutoff_gap", model=model,
                            value_original=round(orig, 6), value_clean=round(clean, 6), gap=round(orig - clean, 6),
                            n_items_clean=n_post_shared, source_url=url,
                            notes=(f"code generation pass@1; cutoff {cutoff} is the per-model date LCB stores "
                                   f"(models[].release_date in the site JSON). value_original = pass@1 on "
                                   f"{len(pre)} problems with contest date <= cutoff, reweighted to the "
                                   f"post-cutoff platform x difficulty mix; value_clean = pass@1 on post-cutoff "
                                   f"problems in shared cells. Unweighted: pre {raw_pre:.4f} (n={len(pre)}), "
                                   f"post {raw_post:.4f} (n={len(post)}). Problem dates "
                                   f"{min(qmeta[q][0] for q in res)}..{max(qmeta[q][0] for q in res)}. "
                                   f"Positive gap = better on older problems (contamination or drift in "
                                   f"problem difficulty within a difficulty label)."),
                        ))
            if model not in models_meta:
                link = info.get("link", "")
                reasoning = 1 if any(k in style for k in ("Reason", "Thinking", "R1")) else ""
                models_meta[model] = dict(
                    model_raw=model, org="", release_date="", open_weights=1 if "huggingface.co" in link else "",
                    training_cutoff=cutoff if cutoff and cutoff != DEFAULT_CUTOFF else "",
                    is_reasoning=reasoning, base_or_chat="chat" if style else "unknown", url=link)
        item_frames[scen] = item_rows

    rows.sort(key=lambda r: (r["benchmark_raw"], r["model_raw"], r["subset"]))
    C.write_csv(C.NORM / f"{SRC}.csv", C.SCORE_COLS, rows)
    contam.sort(key=lambda r: r["model"])
    C.write_csv(C.META / "contamination_evidence_lcb.csv", C.CONTAM_COLS, contam)
    C.write_models(SRC, list(models_meta.values()))

    import pandas as pd
    (C.ITEMS / SRC).mkdir(parents=True, exist_ok=True)
    for scen, by_variant in item_frames.items():
        for variant, item_rows in by_variant.items():
            df = pd.DataFrame(item_rows, columns=["model_raw", "item_id", "correct"])
            name = f"livecodebench_{scen}" + (f"_{variant.lower()}" if variant else "")
            df.to_parquet(C.ITEMS / SRC / f"{name}.parquet", index=False)
    print(f"{SRC}: {len(rows)} score rows, {len(contam)} contamination rows, {len(models_meta)} models")
    for scen, v in versions.items():
        print(f"  {scen}: {len(v)} file versions")


if __name__ == "__main__":
    main()
