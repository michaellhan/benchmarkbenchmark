"""EvalPlus collector (HumanEval, HumanEval+, MBPP, MBPP+; greedy pass@1).

Source: the leaderboard site repo github.com/evalplus/evalplus.github.io. Current numbers live in results.json
(since 2024-03); before that the site used humaneval.csv / mbpp.csv. Every historical version of all three is read
from git history (blobless clone): a model keeps the value from the latest version that lists it, and eval_date is
the first version that lists it under that exact name.

Outputs: data/normalized/evalplus.csv, data/meta/models_code.csv (rows with source=evalplus)
Run:  .venv/bin/python -I pipeline/collect/evalplus.py   (network: git fetch from GitHub)
"""
from __future__ import annotations

import csv
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import code_lb_common as C  # noqa: E402

SRC = "evalplus"
RAWDIR = C.RAW / SRC
REPO_URL = "https://github.com/evalplus/evalplus.github.io.git"
BLOB = "https://github.com/evalplus/evalplus.github.io/blob/{commit}/{path}"
BENCH = {"humaneval": "HumanEval", "humaneval+": "HumanEval+", "mbpp": "MBPP", "mbpp+": "MBPP+"}


def parse_results_json(raw: bytes):
    d = json.loads(raw)
    out = {}
    for model, e in d.items():
        if not isinstance(e, dict):
            continue
        vals = {}
        p1 = e.get("pass@1")
        if isinstance(p1, dict):
            vals.update({k: v for k, v in p1.items() if k in BENCH})
        for key, suffix in (("pass@1_base", ""), ("pass@1_plus", "+")):
            if isinstance(e.get(key), dict):
                for ds, v in e[key].items():
                    vals[f"{ds}{suffix}"] = v
        out[model] = (vals, e)
    return out


def parse_csv(raw: bytes, ds: str):
    """Only the later CSV format (Model,pass@1_base,pass@1_plus,...) carries unambiguous numbers; the 2023 format
    (Model,Size,pass@1*,pass@1,...) is used for first-seen dates only."""
    rdr = csv.DictReader(io.StringIO(raw.decode("utf-8", "replace")))
    out = {}
    for r in rdr:
        model = (r.get("Model") or "").strip()
        if not model:
            continue
        vals = {}
        for key, suffix in (("pass@1_base", ""), ("pass@1_plus", "+")):
            v = (r.get(key) or "").strip()
            try:
                vals[f"{ds}{suffix}"] = float(v)
            except ValueError:
                pass
        e = {"link": r.get("link"), "prompted": (r.get("prompted") or "").strip() == "True"} if "prompted" in r else {}
        out[model] = (vals, e)
    return out


def main():
    repo, _ = C.ensure_clone(REPO_URL, RAWDIR / "site_repo")
    versions = []
    for path in ("humaneval.csv", "mbpp.csv", "results.json"):
        for commit, date in C.file_history(repo, path, ref="origin/HEAD"):
            versions.append((date, path, commit))
    versions.sort()
    latest, first_seen, extra = {}, {}, {}
    for date, path, commit in versions:
        try:
            raw = C.git_bytes(repo, "show", f"{commit}:{path}")
            parsed = parse_results_json(raw) if path.endswith(".json") else parse_csv(raw, path.split(".")[0])
        except Exception as e:
            print("skip", commit, path, e, file=sys.stderr)
            continue
        for model, (vals, e) in parsed.items():
            first_seen.setdefault(model, date)
            if e:
                extra[model] = e
            for ds, v in vals.items():
                if v is None:
                    continue
                latest[(model, ds)] = (date, path, commit, v)
    (RAWDIR / "results.json").write_bytes(C.git_bytes(repo, "show", "origin/HEAD:results.json"))

    rows, models = [], {}
    for (model, ds), (date, path, commit, v) in sorted(latest.items()):
        e = extra.get(model, {})
        prompted = e.get("prompted")
        rows.append(dict(
            source=SRC, model_raw=model, model_org="", benchmark_raw=BENCH[ds], subset="", metric="pass@1",
            value=C.pct_to_frac(v), scale="fraction", stderr=None, n_items=None,
            setting="greedy pass@1" + ("; prompted (chat/instruction)" if prompted else ("; base completion" if prompted is False else "")),
            eval_date=first_seen[model], vendor_reported=0, source_url=BLOB.format(commit=commit, path=path),
            notes=(f"value from site file {path} version {date}; eval_date = first site version listing this model "
                   f"name; EvalPlus test sets were revised over time (e.g. MBPP+ v0.2 trimmed problems), so values "
                   f"from different site versions are not strictly comparable")))
        m = models.setdefault(model, dict(model_raw=model, org="", release_date="", url=""))
        link = e.get("link") or ""
        if link:
            m["url"] = link
            if "huggingface.co/" in link:
                m["open_weights"] = 1
        if isinstance(e.get("size"), (int, float)):
            m["params_b"] = float(e["size"])
        if prompted is not None:
            m["base_or_chat"] = "chat" if prompted else "base"
    rows.sort(key=lambda r: (r["benchmark_raw"], r["model_raw"]))
    C.write_csv(C.NORM / f"{SRC}.csv", C.SCORE_COLS, rows)
    C.write_models(SRC, list(models.values()))
    print(f"{SRC}: {len(rows)} score rows, {len(models)} models from {len(versions)} file versions")


if __name__ == "__main__":
    main()
