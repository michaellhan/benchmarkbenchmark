# BenchmarkBenchmark

A meta-benchmark that ranks AI **benchmarks**, not models: which benchmarks predict how models will do on benchmarks
that did not exist yet, separate the models people actually compare, have headroom left, give the same answer
twice, measure something the others don't, and resist contamination.

Site: **https://michael-han.com/bb/** · Report: [report/report.pdf](report/report.pdf) · Methodology: [docs/METHODOLOGY.md](docs/METHODOLOGY.md)

## What's here

| Path | What |
|---|---|
| `pipeline/collect/` | One collector per source (Epoch AI, HELM, Open LLM Leaderboard, LMArena, LiveBench, SWE-bench, ...); each writes `data/normalized/<source>.csv` in the schema of `docs/SCHEMA.md` and documents itself in `data/raw/<source>/COLLECTION.md` |
| `data/meta/` | Benchmark registry (release dates, item counts, chance levels, label-error rates, design flags), model registry, reviewed name maps, contamination evidence |
| `pipeline/merge.py` | Entity resolution, one primary score per (model, benchmark), standard errors, visibility dates, frontier flags → `data/clean/` |
| `pipeline/bb/` | The statistics: latent scale, low-rank model, forward validity, origin-at-release forecasting, resolution, saturation, reliability, unique signal, contamination, composite |
| `pipeline/run.py` | Runs every analysis for every population and half-year snapshot → JSON for the site |
| `pipeline/build_site.py`, `web/` | Static site (D3, no framework) |
| `report/` | LaTeX technical report (`tectonic report/report.tex`) |

## Reproduce

```bash
uv venv -p 3.12 .venv && uv pip install -p .venv -r requirements.txt
.venv/bin/python pipeline/merge.py          # data/normalized + data/meta -> data/clean
.venv/bin/python pipeline/run.py            # -> build/site/data (about an hour on a laptop)
.venv/bin/python pipeline/build_site.py     # -> build/site
```

Collectors re-download from their sources (`.venv/bin/python -I pipeline/collect/<source>.py`; most take `--offline`
to re-parse saved raw files). Large raw downloads are not committed.

## Licence

Code: MIT. Derived data: CC BY 4.0. Underlying scores remain under their sources' terms; every row of
`scores.csv` links to its source.
