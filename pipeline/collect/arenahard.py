"""Arena-Hard-Auto leaderboards (lmarena/arena-hard-auto GitHub) -> data/normalized/arenahard.csv

  leaderboard/arena_hard_leaderboard_20240731.csv  Arena-Hard-v0.1 (GPT-4-Turbo judge, baseline
                                                    gpt-4-0314), has its own date column
  README.md  "Arena-Hard-v2.0-Preview" console tables (3 judge/category configs)
  misc/past_leaderboards.md  "Arena-Hard-v0.1 (Style Control)" table, "(Updated: 11/14)" = 2024-11-14
     (its second, unlabeled table is skipped because its configuration is not stated)

Scores are win rates (%) against the stated baseline -> fractions.

Usage: .venv/bin/python -I pipeline/collect/arenahard.py [--offline]
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from other_common import fetch, raw_dir, write_scores, write_models, fnum, guess_org  # noqa: E402

SRC = "arenahard"
GH = "https://raw.githubusercontent.com/lmarena/arena-hard-auto/main/"
BLOB = "https://github.com/lmarena/arena-hard-auto/blob/main/"
OFFLINE = "--offline" in sys.argv


def main():
    rd = raw_dir(SRC)
    files = ["leaderboard/arena_hard_leaderboard_20240731.csv", "README.md", "misc/past_leaderboards.md"]
    if not OFFLINE:
        for f in files:
            fetch(GH + f, rd / f.replace("/", "__"))
    rows, models = [], set()

    # 1) dated v0.1 CSV
    f = rd / "leaderboard__arena_hard_leaderboard_20240731.csv"
    with f.open(newline="") as fh:
        for r in csv.DictReader(fh):
            v = fnum(r["score"])
            lo, hi = fnum(r.get("rating_q025")), fnum(r.get("rating_q975"))
            se = ((hi - lo) / 2 / 1.96 / 100) if lo is not None and hi is not None else None
            d = r.get("date", "")
            rows.append(dict(model_raw=r["model"], model_org=guess_org(r["model"]), benchmark_raw="Arena-Hard-v0.1",
                             subset="", metric="win_rate", value=v / 100, scale="fraction", stderr=se,
                             n_items=None, setting="GPT-4-Turbo judge vs gpt-4-0314 baseline, no style control",
                             eval_date=(f"{d[:4]}-{d[4:6]}-{d[6:]}" if re.fullmatch(r"\d{8}", d) else d),
                             vendor_reported=0, source_url=BLOB + files[0],
                             notes=f"avg_tokens={r.get('avg_tokens', '')}; stderr from 95% interval width/3.92"))
            models.add(r["model"])

    # 2) README v2.0-Preview console tables
    txt = (rd / "README.md").read_text()
    for m in re.finditer(r"\n([^\n]*?)\s*\n```console\n(.*?)```", txt, flags=re.S):
        label = re.sub(r"[*:]", "", m.group(1)).strip()
        body = m.group(2)
        if "Scores (%)" not in body or "Judge" not in label:
            continue
        sub = "creative writing" if "Creative" in label else "hard prompts"
        for line in body.splitlines():
            mm = re.match(r"\s*\d+\s+(\S.*?)\s+([\d.]+)\s+\(-([\d.]+) / \+([\d.]+)", line)
            if not mm:
                continue
            name, v, lo, hi = mm.group(1), float(mm.group(2)), float(mm.group(3)), float(mm.group(4))
            rows.append(dict(model_raw=name, model_org=guess_org(name), benchmark_raw="Arena-Hard-v2.0-Preview",
                             subset=sub, metric="win_rate", value=v / 100, scale="fraction",
                             stderr=(lo + hi) / 2 / 1.96 / 100, n_items=None, setting=label,
                             eval_date="", vendor_reported=0, source_url=BLOB + "README.md#leaderboard",
                             notes="README; Arena-Hard-v2.0 announced 2025-04-23 in README news; "
                                   "a 50.0 (-0.0/+0.0) row is the baseline model"))
            models.add(name)

    # 3) past leaderboards: first (labelled) table only
    past = (rd / "misc__past_leaderboards.md").read_text()
    m = re.search(r"\*\*Arena-Hard-v0.1 \(Style Control\)\*\*\s*```console\n(.*?)```", past, flags=re.S)
    if m:
        for line in m.group(1).splitlines():
            mm = re.match(r"\s*(\S+)\s*\|\s*score:\s*([\d.]+)\s*\|\s*95% CI: \(-([\d.]+), \+?([\d.]+)\)", line)
            if not mm:
                continue
            name, v, lo, hi = mm.group(1), float(mm.group(2)), float(mm.group(3)), float(mm.group(4))
            rows.append(dict(model_raw=name, model_org=guess_org(name), benchmark_raw="Arena-Hard-v0.1",
                             subset="style control", metric="win_rate", value=v / 100, scale="fraction",
                             stderr=(lo + hi) / 2 / 1.96 / 100, n_items=None,
                             setting="style control (markdown+length)", eval_date="2024-11-14",
                             vendor_reported=0, source_url=BLOB + "misc/past_leaderboards.md",
                             notes="page says 'Updated: 11/14' (year 2024 from context: style control added Oct 2024)"))
            models.add(name)
    write_scores(SRC, rows)
    write_models(SRC, [dict(model_raw=n, org=guess_org(n), url=BLOB + "README.md") for n in sorted(models)])
    print(SRC, len(rows), "rows", len(models), "models")


if __name__ == "__main__":
    main()
