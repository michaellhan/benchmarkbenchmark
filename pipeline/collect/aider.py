"""Aider leaderboards collector (polyglot, original code-editing, refactoring, plus the blog-post experiment files).

Source: github.com/Aider-AI/aider, aider/website/_data/*.yml (sparse, blobless, depth-1 clone).
The website pages are https://aider.chat/docs/leaderboards/ (polyglot + edit) and /docs/leaderboards/refactor.html.

Outputs: data/normalized/aider.csv, data/meta/models_code.csv (rows with source=aider)
Run:  .venv/bin/python -I pipeline/collect/aider.py   (network: git fetch from GitHub)
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import code_lb_common as C  # noqa: E402

SRC = "aider"
RAWDIR = C.RAW / SRC
REPO_URL = "https://github.com/Aider-AI/aider.git"
BLOB = "https://github.com/Aider-AI/aider/blob/{commit}/aider/website/_data/{file}"

# file -> (benchmark_raw, is_main_leaderboard, description). Main leaderboards first: on duplicate dirnames the
# first file wins.
FILES = [
    ("polyglot_leaderboard.yml", "Aider polyglot", True, "main polyglot leaderboard (225 Exercism exercises, 6 languages)"),
    ("edit_leaderboard.yml", "Aider code editing", True, "original code-editing leaderboard (133 Exercism Python exercises)"),
    ("refactor_leaderboard.yml", "Aider refactoring", True, "refactoring leaderboard (89 large-method refactors)"),
    ("o1_polyglot_leaderboard.yml", "Aider polyglot", False, "blog/experiment file o1_polyglot_leaderboard.yml"),
    ("qwen3_leaderboard.yml", "Aider polyglot", False, "blog/experiment file qwen3_leaderboard.yml"),
    ("o1_results.yml", None, False, "blog/experiment file o1_results.yml"),
    ("architect.yml", None, False, "blog/experiment file architect.yml (architect/editor model pairs)"),
    ("r1_architect.yml", None, False, "blog/experiment file r1_architect.yml"),
    ("code-in-json.yml", None, False, "blog/experiment file code-in-json.yml (edit formats incl. JSON)"),
    ("quant.yml", None, False, "blog/experiment file quant.yml (quantised/hosted variants)"),
    ("sonnet-fine.yml", None, False, "blog/experiment file sonnet-fine.yml"),
    ("deepseek-down.yml", None, False, "blog/experiment file deepseek-down.yml (provider comparison)"),
    ("qwq.yml", None, False, "blog/experiment file qwq.yml"),
]
SIZE_TO_BENCH = {225: "Aider polyglot", 133: "Aider code editing", 89: "Aider refactoring"}


def main():
    repo, _ = C.ensure_clone(REPO_URL, RAWDIR / "aider_repo", depth1=True, sparse=["/aider/website/_data/"])
    commit = C.git(repo, "rev-parse", "HEAD").strip()
    data_dir = repo / "aider" / "website" / "_data"
    rows, models, seen = [], {}, set()
    for fname, bench, is_main, desc in FILES:
        p = data_dir / fname
        if not p.exists():
            print("missing", fname, file=sys.stderr)
            continue
        entries = yaml.safe_load(p.read_text()) or []
        for e in entries:
            if not isinstance(e, dict) or "model" not in e:
                continue
            key = e.get("dirname") or (fname, e["model"], e.get("date"))
            if key in seen:
                continue
            seen.add(key)
            b = bench or SIZE_TO_BENCH.get(e.get("total_tests") or 0)
            if b is None:
                # experiment files without total_tests: infer the suite from the test count only when it is exact
                b = SIZE_TO_BENCH.get(e.get("test_cases"))
            if b is None:
                print("skip (unknown suite)", fname, e.get("dirname"), e.get("test_cases"), file=sys.stderr)
                continue
            n_suite = {v: k for k, v in SIZE_TO_BENCH.items()}[b]
            tc = e.get("test_cases")
            date = str(e.get("date") or "")[:10]
            setting = "; ".join(x for x in [
                f"edit_format={e.get('edit_format')}" if e.get("edit_format") else "",
                f"editor_model={e['editor_model']}" if e.get("editor_model") else "",
                f"editor_edit_format={e['editor_edit_format']}" if e.get("editor_edit_format") else "",
                f"reasoning_effort={e['reasoning_effort']}" if e.get("reasoning_effort") else "",
                f"thinking_tokens={e['thinking_tokens']}" if e.get("thinking_tokens") else "",
                f"command={e.get('command')}" if e.get("command") else "",
                f"aider {e.get('versions')}" if e.get("versions") else "",
            ] if x)
            notes = [desc, f"dirname {e.get('dirname')}"]
            if tc and tc < n_suite:
                notes.append(f"only {tc} of {n_suite} test cases run")
            if e.get("percent_cases_well_formed") is not None:
                notes.append(f"well-formed {e['percent_cases_well_formed']}%")
            if e.get("total_cost") is not None:
                notes.append(f"total_cost ${e['total_cost']}")
            for metric, k, expl in [("pass_rate_2", "pass_rate_2", "solved within 2 tries (2nd try sees test errors)"),
                                    ("pass_rate_1", "pass_rate_1", "solved on first try")]:
                if e.get(k) is None:
                    continue
                rows.append(dict(
                    source=SRC, model_raw=e["model"], model_org="", benchmark_raw=b,
                    subset="",
                    metric=metric, value=C.pct_to_frac(e[k]), scale="fraction", stderr=None,
                    n_items=tc, setting=setting, eval_date=date, vendor_reported=0,
                    source_url=BLOB.format(commit=commit, file=fname),
                    notes="; ".join(notes + [expl] + ([] if is_main else ["not on the main leaderboard page"])),
                ))
            rel = e.get("released") or e.get("_released")
            m = models.setdefault(e["model"], dict(model_raw=e["model"], org="", release_date="", url=""))
            if rel and not m["release_date"]:
                m["release_date"] = str(rel)[:10]
    rows.sort(key=lambda r: (r["benchmark_raw"], r["eval_date"], r["model_raw"], r["metric"]))
    C.write_csv(C.NORM / f"{SRC}.csv", C.SCORE_COLS, rows)
    C.write_models(SRC, list(models.values()))
    print(f"{SRC}: {len(rows)} score rows, {len(models)} models (commit {commit[:10]})")


if __name__ == "__main__":
    main()
