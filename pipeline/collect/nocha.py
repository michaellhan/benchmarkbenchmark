"""NoCha (novelchallenge.github.io) -> data/normalized/nocha.csv + data/items/nocha/nocha.parquet

The leaderboard page loads data.json: {"pairs": [{"id", "results": {model: correct|incorrect|
no_prediction}, genre, length, year...}]}. The page's accuracy = correct / attempted pairs
(no_prediction excluded); we compute exactly that. Model metadata (developer, checkpoint, context,
notes) comes from modelMetadata in script.js.

eval_date = date of the first commit of data.json (github.com/novelchallenge/novelchallenge.github.io)
in which the model key appears (= when the result was published).

Usage: .venv/bin/python -I pipeline/collect/nocha.py [--offline]
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from other_common import ROOT, fetch, raw_dir, write_scores, write_models, git_first_seen  # noqa: E402

SRC = "nocha"
SITE = "https://novelchallenge.github.io/"
REPO = "https://github.com/novelchallenge/novelchallenge.github.io.git"
OFFLINE = "--offline" in sys.argv


def keys_in(txt):
    d = json.loads(txt)
    ks = set()
    for p in d.get("pairs", []):
        ks.update((p.get("results") or {}).keys())
    return ks


def meta_from_js(js: str) -> dict:
    out = {}
    for m in re.finditer(r"\n\s*'((?:[^'\\]|\\.)+)':\s*\{(.*?)\n\s*\},", js, flags=re.S):
        key, body = m.group(1).replace("\\'", "'"), m.group(2)
        rec = {}
        for f in ["displayName", "category", "modelDeveloper", "contextSize", "modelSize", "modelCheckpoints", "url",
                  "testedEnvironment"]:
            mm = re.search(rf"{f}:\s*'((?:[^'\\]|\\.)*)'", body)
            if mm:
                rec[f] = mm.group(1).replace("\\'", "'")
        mm = re.search(r"testedOnNewClaims:\s*(true|false)", body)
        if mm:
            rec["testedOnNewClaims"] = mm.group(1) == "true"
        out[key] = rec
    return out


def main():
    rd = raw_dir(SRC)
    if not OFFLINE:
        for f in ["data.json", "script.js", "index.html"]:
            fetch(SITE + f, rd / f)
        seen, head = git_first_seen(REPO, "data.json", keys_in)
        (rd / "first_seen_dates.json").write_text(json.dumps({"head_commit": head, "first_seen": seen}, indent=1))
    fs = json.loads((rd / "first_seen_dates.json").read_text())["first_seen"] if (rd / "first_seen_dates.json").exists() else {}
    data = json.loads((rd / "data.json").read_text())
    meta = meta_from_js((rd / "script.js").read_text())
    pairs = data["pairs"]
    models = sorted({k for p in pairs for k in (p.get("results") or {})})
    rows, items, mrows = [], [], []
    for m in models:
        if m == "bm25-gpt4o-top25":
            continue  # hidden on the site (retrieval baseline)
        corr = att = 0
        for p in pairs:
            r = (p.get("results") or {}).get(m)
            if r is None or r == "no_prediction":
                continue
            att += 1
            corr += r == "correct"
            items.append((m, str(p.get("id")), int(r == "correct")))
        if not att:
            continue
        md = meta.get(m, {})
        name = md.get("displayName", m)
        setting = "simple prompt" if "(simple)" in m else ""
        rows.append(dict(model_raw=name, model_org=md.get("modelDeveloper", ""), benchmark_raw="NoCha", subset="",
                         metric="accuracy", value=corr / att, scale="fraction",
                         stderr=((corr / att) * (1 - corr / att) / att) ** 0.5, n_items=att, setting=setting,
                         eval_date=fs.get(m, ""), vendor_reported=0, source_url=SITE + "data.json",
                         notes=f"pair-level accuracy = correct/attempted pairs from data.json (as on the site); "
                               f"key='{m}'; checkpoint={md.get('modelCheckpoints', '')}; "
                               f"testedOnNewClaims={md.get('testedOnNewClaims', '')}; stderr = binomial; "
                               f"eval_date = first commit of data.json containing the model"))
        mrows.append(dict(model_raw=name, org=md.get("modelDeveloper", ""),
                          open_weights=("1" if md.get("category") == "open-weight" else ("0" if md.get("category") == "closed-source" else "")),
                          url=md.get("url", "")))
    write_scores(SRC, rows)
    write_models(SRC, mrows)
    try:
        import pandas as pd
        out = ROOT / "data" / "items" / SRC
        out.mkdir(parents=True, exist_ok=True)
        disp = {m: meta.get(m, {}).get("displayName", m) for m in models}
        pd.DataFrame([(disp[a], b, c) for a, b, c in items], columns=["model_raw", "item_id", "correct"]).to_parquet(
            out / "nocha.parquet", index=False)
    except Exception as e:
        print("item parquet failed", e)
    print(SRC, len(rows), "rows", len(items), "item rows")


if __name__ == "__main__":
    main()
