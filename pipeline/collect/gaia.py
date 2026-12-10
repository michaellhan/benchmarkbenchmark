"""GAIA leaderboard (HF dataset gaia-benchmark/results_public) -> data/normalized/gaia.csv

Files: 2023/test-00000-of-00001.parquet, 2023/validation-00000-of-00001.parquet with columns
model, model_family, system_prompt, url, organisation, score, score_level1..3, date.
Entries are agent *systems* submitted by anyone; model_family is free text. Kept: score > 0 and at
least one of model_family / organisation / url filled (drops thousands of anonymous test uploads).

Usage: .venv/bin/python -I pipeline/collect/gaia.py [--offline]
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from other_common import raw_dir, write_scores, write_models  # noqa: E402

SRC = "gaia"
REPO = "gaia-benchmark/results_public"
OFFLINE = "--offline" in sys.argv


def main():
    rd = raw_dir(SRC)
    if not OFFLINE:
        from huggingface_hub import hf_hub_download
        for s in ("test", "validation"):
            hf_hub_download(REPO, f"2023/{s}-00000-of-00001.parquet", repo_type="dataset", local_dir=str(rd))
    rows, models = [], {}
    dropped = 0
    for split in ("test", "validation"):
        df = pd.read_parquet(rd / "2023" / f"{split}-00000-of-00001.parquet")
        url = f"https://huggingface.co/datasets/{REPO}/blob/main/2023/{split}-00000-of-00001.parquet"
        for ri, r in enumerate(df.itertuples(index=False)):
            fam = (r.model_family or "").strip()
            org = (r.organisation or "").strip()
            link = (r.url or "").strip()
            if not (r.score and r.score > 0) or not (fam or org or link) or not (r.model or "").strip():
                dropped += 1
                continue
            name = r.model.strip()
            base = dict(model_raw=name, model_org=org, benchmark_raw="GAIA", metric="accuracy", scale="fraction",
                        stderr=None, n_items=None, setting=f"agent system; model_family={fam}" if fam else "agent system",
                        eval_date=(r.date or "")[:10], vendor_reported=0, source_url=url,
                        notes=f"split={split}; parquet row {ri}" + (f"; submission url={link}" if link else ""))
            sub0 = "" if split == "test" else "validation"
            rows.append(dict(base, subset=sub0, value=float(r.score)))
            for lv in (1, 2, 3):
                v = getattr(r, f"score_level{lv}")
                if v is not None and v == v:
                    rows.append(dict(base, subset=(f"{sub0} " if sub0 else "") + f"level{lv}", value=float(v)))
            models.setdefault(name, dict(model_raw=name, org=org, url=link))
    write_scores(SRC, rows)
    write_models(SRC, list(models.values()))
    print(SRC, len(rows), "rows", len(models), "systems; dropped", dropped)


if __name__ == "__main__":
    main()
