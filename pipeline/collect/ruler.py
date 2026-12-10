"""RULER leaderboard (NVIDIA/RULER README table) -> data/normalized/ruler.csv

Table: Models | Claimed Length | Effective Length | 4K | 8K | 16K | 32K | 64K | 128K | Avg. | wAvg...
A trailing '*' on a model name = "results reported by authors" (README notes) -> vendor_reported=1.
eval_date = first commit of README.md in which the model row (link text + size) appears.

Usage: .venv/bin/python -I pipeline/collect/ruler.py [--offline]
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from other_common import fetch, raw_dir, write_scores, write_models, fnum, git_first_seen, guess_org  # noqa: E402

SRC = "ruler"
REPO = "https://github.com/NVIDIA/RULER.git"
RAW = "https://raw.githubusercontent.com/NVIDIA/RULER/main/README.md"
OFFLINE = "--offline" in sys.argv
COLS = ["4K", "8K", "16K", "32K", "64K", "128K", "Avg."]


def parse(md: str):
    lines = md.splitlines()
    try:
        start = next(i for i, l in enumerate(lines) if l.startswith("|Models|"))
    except StopIteration:
        return
    head = [c.strip() for c in lines[start].strip("|").split("|")]
    for l in lines[start + 2:]:
        if not l.strip():
            break
        l = l.strip().strip("|")
        m = re.match(r"\[([^\]]+)\]\([^)]*\)\s*(\([^)]*\))?\s*\|(.*)", l)
        if not m:
            continue
        name = m.group(1).strip()
        size = (m.group(2) or "").strip()
        cells = [re.sub(r"<[^>]+>|\*\*\([^)]*\)\*\*", "", c).strip() for c in m.group(3).split("|")]
        rec = dict(zip(head[1:], cells))
        yield dict(name=name, size=size, key=f"{name.rstrip('*')} {size}".strip(), rec=rec)


def main():
    rd = raw_dir(SRC)
    if not OFFLINE:
        fetch(RAW, rd / "README.md")
        seen, head = git_first_seen(REPO, "README.md", lambda t: [r["key"] for r in parse(t)])
        (rd / "first_seen_dates.json").write_text(json.dumps({"head_commit": head, "first_seen": seen}, indent=1))
    fsj = json.loads((rd / "first_seen_dates.json").read_text())
    fs, head = fsj["first_seen"], fsj["head_commit"]
    url = f"https://github.com/NVIDIA/RULER/blob/{head}/README.md"
    rows, models = [], []
    for r in parse((rd / "README.md").read_text()):
        vend = 1 if r["name"].endswith("*") else 0
        mr = f"{r['name'].rstrip('*')} {r['size']}".strip()
        for c in COLS:
            v = fnum(r["rec"].get(c))
            if v is None:
                continue
            rows.append(dict(model_raw=mr, model_org=guess_org(r["name"]), benchmark_raw="RULER",
                             subset="" if c == "Avg." else c, metric="score", value=v / 100, scale="fraction",
                             stderr=None, n_items=None, setting="RULER synthetic (13 tasks)",
                             eval_date=fs.get(r["key"], ""), vendor_reported=vend, source_url=url,
                             notes=(f"claimed length {r['rec'].get('Claimed Length', '')}; effective length "
                                    f"{r['rec'].get('Effective Length', '')}; "
                                    + ("results reported by model authors (README '*'); " if vend else "")
                                    + "eval_date = first README commit listing the row")))
        models.append(dict(model_raw=mr, org=guess_org(r["name"]), url=url))
    write_scores(SRC, rows)
    write_models(SRC, models)
    print(SRC, len(rows), "rows", len(models), "models")


if __name__ == "__main__":
    main()
