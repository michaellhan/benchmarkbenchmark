"""SWE-bench collector (official leaderboards: Full/test, Lite, Verified, Multimodal, Multilingual).

Sources
  github.com/SWE-bench/experiments            evaluation/<split>/<submission>/metadata.yaml + results/results.json
                                              (sparse, blobless clone: only those files are downloaded)
  github.com/SWE-bench/swe-bench.github.io    data/leaderboards.json (what the website shows; resolved %)

Outputs
  data/normalized/swebench.csv
  data/items/swebench/swe_bench_<split>.parquet   per-instance resolved (0/1) for submissions with results.json
  data/meta/models_code.csv (rows with source=swebench)

Run:  .venv/bin/python -I pipeline/collect/swebench.py   (network: git fetch + one raw GitHub file)
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import code_lb_common as C  # noqa: E402

SRC = "swebench"
RAWDIR = C.RAW / SRC
EXP_URL = "https://github.com/SWE-bench/experiments.git"
LB_URL = "https://raw.githubusercontent.com/SWE-bench/swe-bench.github.io/master/data/leaderboards.json"
TREE = "https://github.com/SWE-bench/experiments/tree/main/evaluation/{split}/{folder}"
BENCH = {
    "test": "SWE-bench (full test)",
    "lite": "SWE-bench Lite",
    "verified": "SWE-bench Verified",
    "multimodal": "SWE-bench Multimodal",
    "multilingual": "SWE-bench Multilingual",
}
# official test-set sizes (SWE-bench README / swebench.com); used only for n_items and for computing a rate from
# results.json when neither the website nor metadata gives the percentage.
N_ITEMS = {"test": 2294, "lite": 300, "verified": 500, "multilingual": 300}


def release_date(v):
    if v in (None, "", "null"):
        return ""
    s = str(v)
    if len(s) == 8 and s.isdigit():
        return f"{s[:4]}-{s[4:6]}-{s[6:]}"
    return s[:10]


def main():
    repo, _ = C.ensure_clone(
        EXP_URL, RAWDIR / "experiments", depth1=True,
        sparse=["/evaluation/*/*/metadata.yaml", "/evaluation/*/*/results/results.json",
                "/evaluation/*/*/README.md", "/README.md", "/checklist.md"])
    lb_path = RAWDIR / "leaderboards.json"
    with urllib.request.urlopen(LB_URL, timeout=60) as r:
        lb_path.write_bytes(r.read())
    lb = json.loads(lb_path.read_text())
    site = {}
    for board in lb["leaderboards"]:
        split = board["name"].lower()
        for e in board["results"]:
            site[(split, e["folder"])] = e

    rows, items, models = [], {}, {}
    seen = set()
    evaldir = repo / "evaluation"
    for split_dir in sorted(p for p in evaldir.iterdir() if p.is_dir()):
        split = split_dir.name
        for sub in sorted(p for p in split_dir.iterdir() if p.is_dir()):
            folder = sub.name
            meta = yaml.safe_load((sub / "metadata.yaml").read_text()) if (sub / "metadata.yaml").exists() else {}
            meta = meta or {}
            info, tags = meta.get("info") or {}, meta.get("tags") or {}
            s = site.get((split, folder), {})
            res_path = sub / "results" / "results.json"
            res = json.loads(res_path.read_text()) if res_path.exists() else None
            seen.add((split, folder))
            rows.append(make_row(split, folder, info, tags, s, res, TREE.format(split=split, folder=folder)))
            if res and split in ("verified", "lite", "test"):
                items.setdefault(split, []).append((rows[-1]["model_raw"], folder, set(res.get("resolved", []))))
            add_model(models, rows[-1], tags, s, info)
    # website-only entries (no folder in experiments any more)
    for (split, folder), s in sorted(site.items()):
        if (split, folder) in seen:
            continue
        rows.append(make_row(split, folder, {}, {}, s, None, "https://www.swebench.com/"))
        rows[-1]["notes"] += "; listed in swe-bench.github.io data/leaderboards.json but no folder in experiments"
        add_model(models, rows[-1], {}, s, {})
    rows = [r for r in rows if r["value"] is not None]
    rows.sort(key=lambda r: (r["benchmark_raw"], r["eval_date"], r["setting"]))
    C.write_csv(C.NORM / f"{SRC}.csv", C.SCORE_COLS, rows)
    C.write_models(SRC, list(models.values()))

    import pandas as pd
    (C.ITEMS / SRC).mkdir(parents=True, exist_ok=True)
    for split, subs in items.items():
        universe = set()
        for p in (repo / "evaluation" / split).glob("*/results/results.json"):
            for v in json.loads(p.read_text()).values():
                if isinstance(v, list):
                    universe.update(v)
        recs = [(m, iid, int(iid in resolved), folder) for m, folder, resolved in subs for iid in sorted(universe)]
        df = pd.DataFrame(recs, columns=["model_raw", "item_id", "correct", "submission"])
        df.to_parquet(C.ITEMS / SRC / f"swe_bench_{split}.parquet", index=False)
        print(f"  items {split}: {len(subs)} submissions x {len(universe)} instances")
    print(f"{SRC}: {len(rows)} score rows, {len(models)} model ids")


def make_row(split, folder, info, tags, s, res, url):
    model_list = tags.get("model") or []
    if isinstance(model_list, str):
        model_list = [model_list]
    if not model_list:
        model_list = [t.split("Model: ", 1)[1] for t in (s.get("tags") or []) if t.startswith("Model: ")]
    model_display = tags.get("model_display") or s.get("model_display") or ""
    model_raw = " + ".join(model_list) if model_list else (model_display or info.get("name") or s.get("name") or folder)
    org = tags.get("model_org") or s.get("model_org") or ""
    name = info.get("name") or s.get("name") or folder
    agent = tags.get("agent") or s.get("agent") or ""
    agent_org = tags.get("agent_org") or s.get("agent_org") or tags.get("org") or ""
    attempts = (tags.get("system") or {}).get("attempts")
    if attempts is None:
        attempts = next((t.split("Attempts - ", 1)[1] for t in (s.get("tags") or []) if "Attempts - " in t), "")
    effort = tags.get("reasoning_effort") or s.get("reasoning_effort") or ""
    checked = tags.get("checked", s.get("checked"))
    os_system = tags.get("os_system", s.get("os_system"))
    mini_v = info.get("mini-swe-agent_version") or s.get("mini-swe-agent_version") or ""

    value, how, n = None, "", N_ITEMS.get(split)
    if s.get("resolved") is not None:
        value, how = C.pct_to_frac(s["resolved"]), "swe-bench.github.io leaderboards.json"
    elif info.get("resolved") is not None:
        value, how = C.pct_to_frac(info["resolved"]), "metadata.yaml info.resolved"
    elif res is not None and n:
        value, how = round(len(res.get("resolved", [])) / n, 6), f"len(results.json resolved)/{n}"
    notes = [f"submission {folder}", f"system name: {name}", f"value from {how}"]
    if model_display:
        notes.append(f"model_display: {model_display}")
    if len(model_list) > 1:
        notes.append("multi-model system")
    if s.get("warning"):
        notes.append(f"site warning: {s['warning']}")
    setting = "; ".join(x for x in [
        f"scaffold={agent or name}", f"system={name}",
        f"attempts={attempts}" if attempts not in ("", None) else "",
        f"reasoning_effort={effort}" if effort else "",
        f"mini-swe-agent={mini_v}" if mini_v else "",
        f"os_system={int(bool(os_system))}" if os_system is not None else "",
        f"checked={int(bool(checked))}" if checked is not None else "",
    ] if x)
    date = s.get("date") or (f"{folder[:4]}-{folder[4:6]}-{folder[6:8]}" if folder[:8].isdigit() else "")
    return dict(source=SRC, model_raw=model_raw, model_org=org, benchmark_raw=BENCH.get(split, split), subset="",
                metric="resolved_rate", value=value, scale="fraction", stderr=None, n_items=n, setting=setting,
                eval_date=date, vendor_reported=int(bool(org) and org.lower() == agent_org.lower()), source_url=url,
                notes="; ".join(notes))


def add_model(models, row, tags, s, info):
    m = row["model_raw"]
    if " + " in m:
        return
    rd = release_date(info.get("model_release_date") or s.get("model_release_date"))
    os_model = tags.get("os_model", s.get("os_model"))
    cur = models.get(m)
    if cur is None:
        models[m] = dict(model_raw=m, org=row["model_org"], release_date=rd,
                         open_weights="" if os_model is None else int(bool(os_model)),
                         is_reasoning="", base_or_chat="chat", url="")
    else:
        if not cur["release_date"] and rd:
            cur["release_date"] = rd
        if not cur["org"] and row["model_org"]:
            cur["org"] = row["model_org"]


if __name__ == "__main__":
    main()
