"""ARC Prize leaderboard (ARC-AGI-1, -2, -3) -> data/normalized/arcagi.csv

The arcprize.org/leaderboard page loads plain JSON files:
  /media/data/evaluations.json  (datasetId, modelId, score, costPerTask, resultsUrl, display...)
  /media/data/models.json       (id, displayName, modelReleaseDate, providerId, modelType, ...)
  /media/data/datasets.json, providers.json, leaderboard/v{1,2,3}.json (pre-joined copies)

Usage: .venv/bin/python -I pipeline/collect/arcagi.py [--offline]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from other_common import fetch, raw_dir, write_scores, write_models  # noqa: E402

SRC = "arcagi"
BASE = "https://arcprize.org/media/data/"
OFFLINE = "--offline" in sys.argv

# number of test tasks per dataset (ARC Prize docs: v1 semi-private 100, public eval 400;
# v2 public eval 120, semi-private 120, private 120). Left empty where not sure.
N_ITEMS = {"v1_Semi_Private": 100, "v1_Public_Eval": 400, "v2_Public_Eval": 120,
           "v2_Semi_Private": 120, "v2_Private_Eval": 120}


def main():
    rd = raw_dir(SRC)
    files = ["datasets", "models", "providers", "evaluations",
             "leaderboard/v1", "leaderboard/v2", "leaderboard/v3"]
    if not OFFLINE:
        for f in files:
            fetch(BASE + f + ".json", rd / (f.replace("/", "_") + ".json"))
        fetch("https://arcprize.org/scripts/leaderboard/data.js", rd / "data.js")
    datasets = {d["id"]: d["displayName"] for d in json.load(open(rd / "datasets.json"))}
    models = {m["id"]: m for m in json.load(open(rd / "models.json"))}
    providers = {p["id"]: p["displayName"] for p in json.load(open(rd / "providers.json"))}
    evals = json.load(open(rd / "evaluations.json"))

    rows = []
    used = set()
    for e in evals:
        m = models.get(e["modelId"], {})
        if e.get("score") is None:
            continue
        ds = e["datasetId"]
        name = m.get("displayName") or e["modelId"]
        notes = [f"modelId={e['modelId']}"]
        if m.get("modelType"):
            notes.append(f"modelType={m['modelType']}")
        if not e.get("display", True):
            notes.append("hidden on site (display=false)")
        if e.get("costPerTask") is not None:
            notes.append(f"costPerTask=${e['costPerTask']}")
        if e.get("cost") is not None:
            notes.append(f"cost=${e['cost']}")
        if e.get("tooltipNote"):
            notes.append(e["tooltipNote"].replace("\n", " "))
        if m.get("modelGroup") == "Kaggle" or (m.get("providerId") or "").startswith("ARC Prize"):
            notes.append("Kaggle competition entry")
        prov = providers.get(m.get("providerId"), m.get("providerId") or "")
        is_human = prov == "Human"
        if is_human:
            notes.append("human baseline")
        res = e.get("resultsUrl") or ""
        if res.startswith("/"):
            res = "https://arcprize.org" + res
        rows.append(dict(
            model_raw=name, model_org=prov, benchmark_raw=datasets.get(ds, ds), subset=ds,
            metric="score", value=float(e["score"]), scale="fraction", stderr=None,
            n_items=None, setting=m.get("modelType") or "", eval_date="",
            vendor_reported=0, source_url=res or "https://arcprize.org/leaderboard",
            notes="; ".join(notes) + "; numbers from https://arcprize.org/media/data/evaluations.json",
        ))
        used.add(e["modelId"])

    mrows = []
    for mid in used:
        m = models[mid] if mid in models else {"id": mid}
        mt = (m.get("modelType") or "")
        name = m.get("displayName") or mid
        lowered = (name + " " + mid).lower()
        reasoning = ""  # ARC's modelType (CoT / Base LLM / ...) is kept in `setting` instead
        mrows.append(dict(
            model_raw=name, org=providers.get(m.get("providerId"), m.get("providerId") or ""),
            release_date=(m.get("modelReleaseDate") or "")[:10], is_reasoning=reasoning,
            url=m.get("modelCardUrl") or m.get("paperUrl") or m.get("codeUrl") or "",
        ))
    write_scores(SRC, rows)
    write_models(SRC, mrows)
    print(SRC, len(rows), "rows", len(used), "models")


if __name__ == "__main__":
    main()
