"""WebArena leaderboard (Google Sheet linked from webarena.dev) -> data/normalized/webarena.csv

Sheet 1M801lEpBbKSNwP-vDBkC_pF7LdyGU1f_ufZb_NWNBZQ is shared publicly; exported with
  https://docs.google.com/spreadsheets/d/<id>/export?format=csv
Columns: date (MM/YYYY, header 'a'), Open?, Model Size (billion), Model, Success Rate (%), Result Source,
Work, Traj, Note. Month precision only -> eval_date empty, month in notes.
Most entries are agent systems reported by their authors ("Result Source").

Usage: .venv/bin/python -I pipeline/collect/webarena.py [--offline]
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from other_common import fetch, raw_dir, write_scores, write_models, fnum, guess_org  # noqa: E402

SRC = "webarena"
SHEET = "https://docs.google.com/spreadsheets/d/1M801lEpBbKSNwP-vDBkC_pF7LdyGU1f_ufZb_NWNBZQ"
OFFLINE = "--offline" in sys.argv


def main():
    rd = raw_dir(SRC)
    if not OFFLINE:
        fetch(SHEET + "/export?format=csv", rd / "sheet.csv")
    rows, models = [], {}
    with (rd / "sheet.csv").open(encoding="utf-8") as fh:
        for ri, r in enumerate(csv.DictReader(fh), start=2):
            name = (r.get("Model") or "").strip()
            v = fnum(r.get("Success Rate (%)"))
            if not name or v is None:
                continue
            month = (r.get("a") or "").strip()
            src = (r.get("Result Source") or "").strip()
            rows.append(dict(model_raw=name, model_org=guess_org(name), benchmark_raw="WebArena", subset="",
                             metric="success_rate", value=v / 100, scale="fraction", stderr=None, n_items=None,
                             setting="agent system", eval_date="", vendor_reported=0,
                             source_url=SHEET + "/edit",
                             notes=f"result month {month}; result source {src}; open={r.get('Open?', '')}; "
                                   f"size={r.get('Model Size (billion)', '')}; sheet row {ri}"
                                   + (f"; note: {r['Note'][:200]}" if r.get("Note") else "")))
            op = (r.get("Open?") or "").strip()
            models.setdefault(name, dict(model_raw=name, org=guess_org(name),
                                         open_weights="1" if op == "✔" else ("0" if op == "✗" else ""),
                                         url="https://webarena.dev/"))
    write_scores(SRC, rows)
    write_models(SRC, list(models.values()))
    print(SRC, len(rows), "rows", len(models), "models")


if __name__ == "__main__":
    main()
