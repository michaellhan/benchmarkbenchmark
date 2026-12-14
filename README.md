# BenchmarkBenchmark

BenchmarkBenchmark ranks AI benchmarks by how much you should trust them. I score each one on whether it predicted
results on benchmarks that came out later, whether it can still separate the models people actually compare, how much
room is left at the top, whether it gives the same answer twice, whether it measures anything the others don't, and
how exposed it is to contamination.

So far, GPQA Diamond and AIME are done, old benchmarks predict the frontier worse than a model's
release date does, labs' own numbers mostly hold up, and the human-preference arenas are the most useful signal right
now. The site has the current numbers behind each of those.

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

Collectors re-download from their sources (`.venv/bin/python -I pipeline/collect/<source>.py`). Most take `--offline`
to re-parse saved raw files instead. Large raw downloads aren't committed.

## Licence

Code is MIT and derived data is CC BY 4.0. The underlying scores stay under their sources' terms, and every row of
`scores.csv` links to its source.

Writing rules for the site, docs and report are in [docs/STYLE.md](docs/STYLE.md).
