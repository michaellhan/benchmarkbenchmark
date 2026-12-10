"""Berkeley Function Calling Leaderboard (BFCL) -> data/normalized/bfcl.csv

Every dated leaderboard release is archived in github.com/HuanzhiMao/BFCL-Result (folder name =
date the leaderboard was updated). We sparse-clone only the score CSVs, copy them to
data/raw/bfcl/<date>/, and also keep the live https://gorilla.cs.berkeley.edu/data_overall.csv.

Version label (benchmark_raw) is inferred from the columns each snapshot has:
  no "Live Acc" -> BFCL v1;  "Multi Turn Acc" but no "Web Search Acc" -> BFCL v3;
  "Web Search Acc"/"Memory Acc" (agentic) -> BFCL v4.  (v2-era folders 2024-07-20..2024-08-11
  have only per-model JSON score files and are not parsed.)

Usage: .venv/bin/python -I pipeline/collect/bfcl.py [--offline]
"""
import csv
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from other_common import fetch, raw_dir, write_scores, write_models, fnum  # noqa: E402

SRC = "bfcl"
REPO = "https://github.com/HuanzhiMao/BFCL-Result.git"
OFFLINE = "--offline" in sys.argv


def download(rd: Path):
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", "--depth", "1", REPO, td],
                       check=True)
        subprocess.run(["git", "-C", td, "sparse-checkout", "set", "--no-cone",
                        "/*/score/*.csv", "/*/score-BFCL/*.csv", "/README.md", "/LICENSE"], check=True)
        subprocess.run(["git", "-C", td, "checkout", "-q", "main"], check=True)
        for p in Path(td).glob("*/*/*.csv"):
            dest = rd / "BFCL-Result" / p.relative_to(td)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
        for n in ("README.md", "LICENSE"):
            if (Path(td) / n).exists():
                shutil.copy2(Path(td) / n, rd / "BFCL-Result" / n)
    fetch("https://gorilla.cs.berkeley.edu/data_overall.csv", rd / "site_data_overall.csv")


SKIP_COLS = {"Rank", "Model", "Model Link", "Organization", "License"}


def main():
    rd = raw_dir(SRC)
    if not OFFLINE:
        download(rd)
    rows, models = [], {}
    snaps = sorted(p for p in (rd / "BFCL-Result").iterdir() if p.is_dir())
    for snap in snaps:
        date = snap.name
        f = snap / "score" / "data_overall.csv"
        if not f.exists():
            f = snap / "score-BFCL" / "data.csv"
        if not f.exists():
            continue
        with f.open(newline="", encoding="utf-8") as fh:
            recs = list(csv.DictReader(fh))
        cols = recs[0].keys() if recs else []
        if "Web Search Acc" in cols or "Memory Acc" in cols:
            ver = "v4"
        elif "Multi Turn Acc" in cols:
            ver = "v3"
        elif "Live Acc" in cols:
            ver = "v2"
        else:
            ver = "v1"
        rel = f.relative_to(rd / "BFCL-Result").as_posix()
        url = f"https://github.com/HuanzhiMao/BFCL-Result/blob/main/{rel}"
        for ri, r in enumerate(recs, start=2):
            name = (r.get("Model") or "").strip()
            if not name:
                continue
            setting = "function calling (FC)" if name.endswith("(FC)") else (
                "prompt-based" if name.endswith("(Prompt)") else "")
            for col, val in r.items():
                if col in SKIP_COLS or col is None:
                    continue
                if not isinstance(val, str) or not val.strip().endswith("%"):
                    continue  # cost / latency / format-sensitivity columns
                v = fnum(val)
                if v is None:
                    continue
                rows.append(dict(
                    model_raw=name, model_org=(r.get("Organization") or "").strip(),
                    benchmark_raw=f"BFCL {ver}", subset="" if col == "Overall Acc" else col,
                    metric="accuracy", value=v / 100.0, scale="fraction", stderr=None, n_items=None,
                    setting=setting, eval_date=date, vendor_reported=0, source_url=url,
                    notes=f"leaderboard snapshot {date} (csv line {ri}, rank {r.get('Rank', '')}); version inferred from columns present",
                ))
            if name not in models:
                lic = (r.get("License") or "").strip()
                models[name] = dict(model_raw=name, org=(r.get("Organization") or "").strip(),
                                    open_weights=("0" if lic.lower() == "proprietary" else ("1" if lic else "")),
                                    url=(r.get("Model Link") or "").strip())
    write_scores(SRC, rows)
    write_models(SRC, list(models.values()))
    print(SRC, len(rows), "rows", len(models), "models", len(snaps), "snapshots")


if __name__ == "__main__":
    main()
