"""Humanity's Last Exam headline table (lastexam.ai, CAIS + Scale) -> data/normalized/hle.csv

Small static table: Model | Accuracy (%) | Calibration Error (%). '*' = not multimodal, evaluated on
the text-only subset. The page states the finalized set has 2,500 questions. No per-row dates.
(The much larger, dated HLE leaderboard is Scale's and is collected by seal.py.)

Usage: .venv/bin/python -I pipeline/collect/hle.py [--offline]
"""
import html as H
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from other_common import fetch, raw_dir, write_scores, write_models, fnum, guess_org  # noqa: E402

SRC = "hle"
URL = "https://lastexam.ai/"
OFFLINE = "--offline" in sys.argv


def main():
    rd = raw_dir(SRC)
    if not OFFLINE:
        fetch(URL, rd / "index.html")
    h = (rd / "index.html").read_text()
    rows, models = [], []
    for t in re.findall(r"<table.*?</table>", h, flags=re.S):
        trs = re.findall(r"<tr.*?</tr>", t, flags=re.S)
        for tr in trs[1:]:
            c = [H.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<t[hd].*?</t[hd]>", tr, flags=re.S)]
            if len(c) < 3:
                continue
            name, acc, cal = c[0], fnum(c[1]), fnum(c[2])
            if acc is None:
                continue
            text_only = name.endswith("*")
            name = name.rstrip("*").strip()
            rows.append(dict(model_raw=name, model_org=guess_org(name), benchmark_raw="Humanity's Last Exam",
                             subset="text-only" if text_only else "", metric="accuracy", value=acc / 100,
                             scale="fraction", stderr=None, n_items=None if text_only else 2500, setting="",
                             eval_date="", vendor_reported=0, source_url=URL,
                             notes=f"calibration error {cal}%; lastexam.ai headline table, undated"
                                   + ("; not multimodal, text-only subset" if text_only else "")))
            models.append(dict(model_raw=name, org=guess_org(name), url=URL))
    write_scores(SRC, rows)
    write_models(SRC, models)
    print(SRC, len(rows), "rows")


if __name__ == "__main__":
    main()
