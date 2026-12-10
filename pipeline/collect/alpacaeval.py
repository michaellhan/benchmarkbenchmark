"""AlpacaEval 1 & 2 leaderboards (tatsu-lab/alpaca_eval GitHub CSVs) -> data/normalized/alpacaeval.csv

The leaderboard CSVs carry no dates, so eval_date = date of the first git commit in which the
model's row appears in that CSV (i.e. when the number was published on the leaderboard).
Values come from the current (HEAD) version of each CSV.

Files used:
  data_AlpacaEval_2/weighted_alpaca_eval_gpt4_turbo_leaderboard.csv  (AlpacaEval 2.0, LC + raw win rate)
  data_AlpacaEval/alpaca_eval_gpt4_leaderboard.csv                    (AlpacaEval 1.0, GPT-4 judge)

Usage: .venv/bin/python -I pipeline/collect/alpacaeval.py [--offline]
"""
import csv
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from other_common import raw_dir, write_scores, write_models, fnum, guess_org  # noqa: E402

SRC = "alpacaeval"
REPO = "https://github.com/tatsu-lab/alpaca_eval.git"
LB = "src/alpaca_eval/leaderboards/"
FILES = {
    "AlpacaEval 2.0": LB + "data_AlpacaEval_2/weighted_alpaca_eval_gpt4_turbo_leaderboard.csv",
    "AlpacaEval 1.0": LB + "data_AlpacaEval/alpaca_eval_gpt4_leaderboard.csv",
}
# AlpacaEval 2 rows also appeared, before LC was introduced, in this older file
AE2_OLD = LB + "data_AlpacaEval_2/alpaca_eval_gpt4_turbo_fn_leaderboard.csv"
OFFLINE = "--offline" in sys.argv


def git(td, *a):
    return subprocess.run(["git", "-C", td, *a], check=True, capture_output=True, text=True).stdout


def first_seen(td, path):
    seen = {}
    log = git(td, "log", "--reverse", "--format=%H %ad", "--date=short", "--", path).split("\n")
    for line in log:
        if not line.strip():
            continue
        h, d = line.split()
        try:
            txt = git(td, "show", f"{h}:{path}")
        except subprocess.CalledProcessError:
            continue
        for r in csv.DictReader(io.StringIO(txt)):
            name = r.get("") or r.get("name") or r.get("Unnamed: 0")
            if name and name not in seen:
                seen[name] = d
    return seen


def download(rd: Path):
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", REPO, td], check=True)
        head = git(td, "rev-parse", "HEAD").strip()
        hist = {"head_commit": head}
        for bench, path in FILES.items():
            (rd / Path(path).name).write_text(git(td, "show", f"HEAD:{path}"))
            hist[bench] = first_seen(td, path)
        old = first_seen(td, AE2_OLD)
        for k, d in old.items():  # earlier publication of the same AE2 result under the old file
            if k in hist["AlpacaEval 2.0"] and d < hist["AlpacaEval 2.0"][k]:
                hist["AlpacaEval 2.0"][k] = d
        (rd / "first_seen_dates.json").write_text(json.dumps(hist, indent=1, sort_keys=True))


def main():
    rd = raw_dir(SRC)
    if not OFFLINE:
        download(rd)
    hist = json.loads((rd / "first_seen_dates.json").read_text())
    head = hist["head_commit"]
    rows, models = [], {}
    for bench, path in FILES.items():
        url = f"https://github.com/tatsu-lab/alpaca_eval/blob/{head}/{path}"
        with (rd / Path(path).name).open(newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                name = r.get("") or r.get("name")
                if not name:
                    continue
                mode = r.get("mode", "")
                n = fnum(r.get("n_total"))
                date = hist.get(bench, {}).get(name, "")
                base = dict(model_raw=name, model_org=guess_org(name), benchmark_raw=bench,
                            n_items=int(n) if n else None, eval_date=date, vendor_reported=0,
                            source_url=url)
                notes = f"mode={mode}; avg_length={r.get('avg_length', '')}; eval_date = first git commit showing this row"
                judge = "GPT-4 Turbo judge, baseline GPT-4 Turbo" if bench.endswith("2.0") else "GPT-4 judge, baseline text-davinci-003"
                lc = fnum(r.get("length_controlled_winrate"))
                if lc is not None:
                    se = fnum(r.get("lc_standard_error"))
                    rows.append(dict(base, subset="length-controlled", metric="win_rate", value=lc / 100,
                                     scale="fraction", stderr=se / 100 if se is not None else None,
                                     setting=judge + "; length-controlled win rate", notes=notes))
                wr = fnum(r.get("win_rate"))
                if wr is not None:
                    se = fnum(r.get("standard_error"))
                    rows.append(dict(base, subset="", metric="win_rate", value=wr / 100, scale="fraction",
                                     stderr=se / 100 if se is not None else None, setting=judge, notes=notes))
                models.setdefault(name, dict(model_raw=name, org=guess_org(name),
                                             is_merge_or_finetune="" ,
                                             url="https://tatsu-lab.github.io/alpaca_eval/"))
    write_scores(SRC, rows)
    write_models(SRC, list(models.values()))
    print(SRC, len(rows), "rows", len(models), "models")


if __name__ == "__main__":
    main()
