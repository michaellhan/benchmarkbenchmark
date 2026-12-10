"""AgentBench (THUDM) leaderboard -> data/normalized/agentbench.csv

The README links a published Google Sheet (the "new" AgentBench function-calling leaderboard).
Published sheets export as CSV without login:
  https://docs.google.com/spreadsheets/d/e/<id>/pub?output=csv
Columns: Model, Model Organization, Result Source, Release Date (MM/YYYY), then per task
(ALFWorld, DB, KG, OS, WebShop) Success Rate pass@1 and ± (std), and AVG.
The date column has month precision only, so eval_date is left empty and the month is in notes.

Usage: .venv/bin/python -I pipeline/collect/agentbench.py [--offline]
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from other_common import fetch, raw_dir, write_scores, write_models, fnum  # noqa: E402

SRC = "agentbench"
PUB = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRR3Wl7wsCgHpwUw1_eUXW_fptAPLL3FkhnW_rua0O1Ji_GIVrpTjY5LaKAhwO-WeARjnY_KNw0SYNJ/"
OFFLINE = "--offline" in sys.argv


def main():
    rd = raw_dir(SRC)
    if not OFFLINE:
        fetch(PUB + "pub?output=csv", rd / "sheet_gid0.csv")
        fetch(PUB + "pubhtml", rd / "pubhtml.html")
    rows_in = list(csv.reader((rd / "sheet_gid0.csv").open(encoding="utf-8")))
    hi = next(i for i, r in enumerate(rows_in) if r and r[0] == "Model")
    tasks = rows_in[hi + 1]
    rows, models = [], {}
    for r in rows_in[hi + 2:]:
        if not r or not r[0].strip():
            continue
        name, org, src, month = (r + [""] * 4)[:4]
        for ci, t in enumerate(tasks):
            t = t.strip()
            if not t:
                continue
            v = fnum(r[ci]) if ci < len(r) else None
            if v is None:
                continue
            sd = fnum(r[ci + 1].replace("±", "")) if t != "AVG" and ci + 1 < len(r) else None
            rows.append(dict(model_raw=name.strip(), model_org=org.strip(), benchmark_raw="AgentBench (FC)",
                             subset="" if t == "AVG" else t, metric="pass@1", value=v / 100, scale="fraction",
                             stderr=None, n_items=None, setting="function-calling version",
                             eval_date="", vendor_reported=0, source_url=PUB + "pubhtml",
                             notes=f"result month {month}; result source {src}"
                                   + (f"; ±{sd} (spread across runs as listed; not a standard error)" if sd is not None else "")))
        models.setdefault(name.strip(), dict(model_raw=name.strip(), org=org.strip(),
                                             url="https://github.com/THUDM/AgentBench"))
    write_scores(SRC, rows)
    write_models(SRC, list(models.values()))
    print(SRC, len(rows), "rows", len(models), "models")


if __name__ == "__main__":
    main()
