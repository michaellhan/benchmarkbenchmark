"""BigCodeBench collector (full 1,140 tasks and Hard 148 tasks; Complete and Instruct splits).

Source: the leaderboard site repo github.com/bigcode-bench/bigcode-bench.github.io (results.json,
results-hard.json). Every historical version of both files is read from git history (blobless clone) so models
later dropped from the site are kept, and eval_date = the first site version that lists the model.

Outputs: data/normalized/bigcodebench.csv, data/meta/models_code.csv (rows with source=bigcodebench)
Run:  .venv/bin/python -I pipeline/collect/bigcodebench.py   (network: git fetch from GitHub)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import code_lb_common as C  # noqa: E402

SRC = "bigcodebench"
RAWDIR = C.RAW / SRC
REPO_URL = "https://github.com/bigcode-bench/bigcode-bench.github.io.git"
BLOB = "https://github.com/bigcode-bench/bigcode-bench.github.io/blob/{commit}/{path}"
FILES = {"results.json": ("BigCodeBench", 1140), "results-hard.json": ("BigCodeBench-Hard", 148)}


def main():
    repo, _ = C.ensure_clone(REPO_URL, RAWDIR / "site_repo")
    rows, models = [], {}
    for path, (bench, n) in FILES.items():
        latest, first_seen = {}, {}
        for commit, date in C.file_history(repo, path, ref="origin/HEAD"):
            try:
                d = json.loads(C.git_bytes(repo, "show", f"{commit}:{path}"))
            except Exception as e:
                print("skip", commit, path, e, file=sys.stderr)
                continue
            if not isinstance(d, dict):
                continue
            for model, e in d.items():
                if not isinstance(e, dict):
                    continue
                p1 = e.get("pass@1") or {}
                for split in ("complete", "instruct"):
                    v = p1.get(split) if isinstance(p1, dict) else None
                    if v is None:
                        continue
                    first_seen.setdefault((model, split), date)
                    latest[(model, split)] = (date, commit, v, e)
        # keep current file contents as raw provenance
        (RAWDIR / path).write_bytes(C.git_bytes(repo, "show", f"origin/HEAD:{path}"))
        for (model, split), (date, commit, v, e) in sorted(latest.items()):
            setting = "; ".join(x for x in [
                "greedy pass@1", f"split={split}",
                "prompted (chat template)" if e.get("prompted") else ("not prompted" if "prompted" in e else ""),
                f"prefill={e['prefill']}" if "prefill" in e else "",
            ] if x)
            notes = [f"value from site version {date}", f"eval_date = first site version listing this model/split"]
            if e.get("date"):
                notes.append(f"BigCodeBench 'date' field (model release) = {e['date']}")
            rows.append(dict(
                source=SRC, model_raw=model, model_org="", benchmark_raw=f"{bench}-{split.capitalize()}", subset="",
                metric="pass@1", value=C.pct_to_frac(v), scale="fraction", stderr=None, n_items=n, setting=setting,
                eval_date=first_seen[(model, split)], vendor_reported=0,
                source_url=BLOB.format(commit=commit, path=path), notes="; ".join(notes)))
            m = models.setdefault(model, dict(model_raw=model, org="", release_date="", url=""))
            link = e.get("link") or ""
            if e.get("date") and not m["release_date"]:
                m["release_date"] = str(e["date"])[:10]
            if link and not m["url"]:
                m["url"] = link
            if isinstance(e.get("size"), (int, float)):
                m["params_b"] = float(e["size"])
            if isinstance(e.get("act_param"), (int, float)):
                m["active_params_b"] = float(e["act_param"])
            if "huggingface.co/" in link:
                m["open_weights"] = 1
            if "prompted" in e:
                m["base_or_chat"] = "chat" if e["prompted"] else "base"
    rows.sort(key=lambda r: (r["benchmark_raw"], r["model_raw"]))
    C.write_csv(C.NORM / f"{SRC}.csv", C.SCORE_COLS, rows)
    C.write_models(SRC, list(models.values()))
    print(f"{SRC}: {len(rows)} score rows, {len(models)} models")


if __name__ == "__main__":
    main()
