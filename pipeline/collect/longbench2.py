"""LongBench v2 leaderboard (longbench2.github.io) -> data/normalized/longbench2.csv

The page's static HTML table: Model (+org, 🧠 = reasoning), Params, Context, Date (model version date),
then Overall/Easy/Hard/Short/Medium/Long, each as (plain, w/ CoT) accuracy %.
eval_date = first commit of index.html (github.com/longbench2/longbench2.github.io) whose table
contains the model+date row.

Usage: .venv/bin/python -I pipeline/collect/longbench2.py [--offline]
"""
import html as H
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from other_common import fetch, raw_dir, write_scores, write_models, fnum, git_first_seen  # noqa: E402

SRC = "longbench2"
SITE = "https://longbench2.github.io/"
REPO = "https://github.com/longbench2/longbench2.github.io.git"
OFFLINE = "--offline" in sys.argv
GROUPS = ["Overall", "Easy", "Hard", "Short", "Medium", "Long"]


def clean(s):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def parse(html: str):
    i = html.find("<tbody")
    for tr in re.findall(r"<tr.*?</tr>", html[i:], flags=re.S):
        tds = re.findall(r"<td.*?</td>", tr, flags=re.S)
        if len(tds) < 17:
            continue
        a = re.search(r"<a[^>]*>(.*?)</a>", tds[1], flags=re.S)
        p = re.search(r"<p[^>]*>(.*?)</p>", tds[1], flags=re.S)
        raw_name = re.sub(r"<p.*?</p>", "", a.group(1) if a else tds[1], flags=re.S)
        reasoning = "🧠" in raw_name
        name = clean(raw_name).replace("🧠", "").strip()
        org = clean(p.group(1)) if p else ""
        cells = [clean(t) for t in tds]
        yield dict(name=name, org=org, reasoning=reasoning, params=cells[2], context=cells[3], date=cells[4],
                   vals=cells[5:17])


def main():
    rd = raw_dir(SRC)
    if not OFFLINE:
        fetch(SITE, rd / "index.html")
        seen, head = git_first_seen(REPO, "index.html", lambda t: [f"{r['name']}|{r['date']}" for r in parse(t)])
        (rd / "first_seen_dates.json").write_text(json.dumps({"head_commit": head, "first_seen": seen}, indent=1))
    fs = json.loads((rd / "first_seen_dates.json").read_text())["first_seen"]
    recs = [r for r in parse((rd / "index.html").read_text()) if r["name"] not in ("Human", "Random")]
    names = [r["name"] for r in recs]
    rows, models = [], []
    for r in recs:
        mr = f"{r['name']} ({r['date']})" if names.count(r["name"]) > 1 else r["name"]
        for gi, g in enumerate(GROUPS):
            for ci, cot in enumerate(("", "w/ CoT")):
                v = fnum(r["vals"][gi * 2 + ci])
                if v is None:
                    continue
                rows.append(dict(model_raw=mr, model_org=r["org"], benchmark_raw="LongBench v2",
                                 subset="" if g == "Overall" else g.lower(), metric="accuracy", value=v / 100,
                                 scale="fraction", stderr=None, n_items=None, setting=cot or "no CoT",
                                 eval_date=fs.get(f"{r['name']}|{r['date']}", ""), vendor_reported=0,
                                 source_url=SITE + "#leaderboard",
                                 notes=f"model date column {r['date']}; context {r['context']}; "
                                       "eval_date = first commit of site index.html listing the row"))
        models.append(dict(model_raw=mr, org=r["org"], release_date=r["date"] if re.match(r"\d{4}-\d\d-\d\d", r["date"]) else "",
                           params_b=(fnum(r["params"][:-1]) * (1000 if r["params"].endswith("T") else 1)
                                     if re.fullmatch(r"[\d.]+[BT]", r["params"]) else None),
                           is_reasoning=1 if r["reasoning"] else "", url=SITE))
    write_scores(SRC, rows)
    write_models(SRC, models)
    print(SRC, len(rows), "rows", len(models), "models")


if __name__ == "__main__":
    main()
