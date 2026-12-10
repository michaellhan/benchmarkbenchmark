"""Download the papers behind data/meta/contamination_evidence.csv as HTML (arXiv /html or ar5iv).

arXiv robots.txt allows /abs, /html, /pdf with Crawl-delay 15 and disallows /e-print, so we fetch the HTML
renderings, one every 16 s. Already-downloaded files are skipped (pass --force to refetch).
Usage: .venv/bin/python -I pipeline/collect/contamination_fetch.py [--force] [key ...]
"""
import pathlib
import sys
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "data/raw/contamination/html"

# key -> url. ar5iv for pre-Dec-2023 papers that have no arxiv.org/html rendering.
PAPERS = {
    "gsm1k_2405.00332": "https://arxiv.org/html/2405.00332",
    "mmlucf_2412.15194": "https://arxiv.org/html/2412.15194",
    "evoeval_2403.19114": "https://arxiv.org/html/2403.19114",
    "gpt4_2303.08774": "https://ar5iv.labs.arxiv.org/html/2303.08774",
    "gpt3_2005.14165": "https://ar5iv.labs.arxiv.org/html/2005.14165",
    "palm_2204.02311": "https://ar5iv.labs.arxiv.org/html/2204.02311",
    "llama2_2307.09288": "https://ar5iv.labs.arxiv.org/html/2307.09288",
    "llama3_2407.21783": "https://arxiv.org/html/2407.21783",
    "leakage_2404.18824": "https://arxiv.org/html/2404.18824",
    "tsguessing_2311.09783": "https://arxiv.org/html/2311.09783",
    "constat_2405.16281": "https://arxiv.org/html/2405.16281",
    "swebenchplus_2410.06992": "https://arxiv.org/html/2410.06992",
    "sweillusion_2506.12286": "https://arxiv.org/html/2506.12286",
    "putnamaxiom_2508.08292": "https://arxiv.org/html/2508.08292",
    "gsmsymbolic_2410.05229": "https://arxiv.org/html/2410.05229",
    "matharena_2505.23281": "https://arxiv.org/html/2505.23281",
    "conda_2407.21530": "https://arxiv.org/html/2407.21530",
    "swebenchpro_2509.16941": "https://arxiv.org/html/2509.16941",
    "functional_2402.19450": "https://arxiv.org/html/2402.19450",
    "timetravel_2308.08493": "https://ar5iv.labs.arxiv.org/html/2308.08493",
    "mathperturb_2502.06453": "https://arxiv.org/html/2502.06453",
}

# Non-arXiv machine-readable sources: key (relative path under data/raw/contamination/) -> url.
EXTRA = {
    "evoeval/data.json": "https://evo-eval.github.io/data.json",
    "evoeval/leaderboard.html": "https://evo-eval.github.io/leaderboard.html",
    "seal/swe_bench_pro.html": "https://labs.scale.com/leaderboard/swe_bench_pro",
    "arcagi/evaluations.json": "https://arcprize.org/media/data/evaluations.json",
    "arcagi/models.json": "https://arcprize.org/media/data/models.json",
    # HF Space file (pinned commit); HF rate-limits anonymous IPs, so this may fail (then CONDA rows are skipped).
    "conda/contamination_report.csv": "https://huggingface.co/spaces/CONDA-Workshop/Data-Contamination-Database/"
                                      "resolve/f82f31dab7a74954aecff186a7acbb6ab5b7e3be/contamination_report.csv",
}

UA = {"User-Agent": "benchmarkbenchmark-research-collector/0.1 (academic meta-benchmark; polite, 1 req/16s)"}


def fetch_extra(force):
    base = OUT.parent
    for rel, url in EXTRA.items():
        dest = base / rel
        if dest.exists() and dest.stat().st_size > 0 and not force:
            print("skip", rel)
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            r = requests.get(url, headers=UA, timeout=120)
            print(rel, r.status_code, len(r.content), flush=True)
            if r.status_code == 200:
                dest.write_bytes(r.content)
        except Exception as e:  # noqa: BLE001
            print(rel, "ERR", e, flush=True)
        time.sleep(2)


def main(argv):
    force = "--force" in argv
    fetch_extra(force)
    if "--extra-only" in argv:
        return
    keys = [a for a in argv if not a.startswith("--")] or list(PAPERS)
    OUT.mkdir(parents=True, exist_ok=True)
    for k in keys:
        url = PAPERS[k]
        dest = OUT / f"{k}.html"
        if dest.exists() and not force:
            print("skip", k)
            continue
        try:
            r = requests.get(url, headers=UA, timeout=120)
            print(k, r.status_code, len(r.content), r.url, flush=True)
            if r.status_code == 200:
                dest.write_bytes(r.content)
        except Exception as e:  # noqa: BLE001
            print(k, "ERR", e, flush=True)
        time.sleep(16)


if __name__ == "__main__":
    main(sys.argv[1:])
