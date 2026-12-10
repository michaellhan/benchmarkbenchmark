# Data and downloads

Everything on this site is computed from the files below. They are rebuilt every week from public sources by a GitHub Action; the code is in the [public repository](https://github.com/michaellhan/benchmarkbenchmark).

## Files

| File | What it holds |
|---|---|
| [`benchmark_metrics.csv`](../data/benchmark_metrics.csv) | One row per benchmark × population: BB score, rank, every component, and the raw statistics behind them (forward validity with its sensitivity variants, resolution, saturation fit, unique signal) |
| [`scores.csv.gz`](../data/scores.csv.gz) | Every score used, one row per (model, benchmark, source): value, scale, standard error, item count, setting, evaluation date, whether the developer reported it, and the URL it came from |
| [`index.json`](../data/index.json) | Rankings for each population, as used by the front page |
| [`history.json`](../data/history.json) | The same rankings recomputed as of every half-year since 2021, using only data visible on that date |
| [`temporal.json`](../data/temporal.json) | Every (predictor, later target) pair with its correlations, and the origin-at-release forecasts |
| [`map.json`](../data/map.json) | Benchmark-by-benchmark correlation matrix and the coordinates of the map |
| `bench/<id>.json` | Everything on one benchmark's profile page |

## Sources

Third-party evaluations form the core. Numbers reported by model developers are kept in a separate, flagged layer: they enter only where no independent number exists for that model and benchmark, and the vendor gap on each profile compares the two where both exist.

{{SOURCES}}

When several sources report the same model on the same benchmark, one primary score is chosen by a fixed rule: official benchmark leaderboards first, then independent aggregators (Epoch AI, HELM, LiveBench, Open LLM Leaderboard and others) in a documented priority order, developer reports last; within a source, the canonical setting and then the latest evaluation date. All other numbers stay in `scores.csv` and feed the cross-source agreement statistic.

## Checking developer-reported numbers

Developer-reported scores were transcribed from technical reports, model cards and launch pages, then checked by
separate verifier agents against the saved source pages, on seeded random samples (value, model, benchmark and
setting each had to match):

| Files | Rows checked | Wrong | Rate |
|---|---|---|---|
| OpenAI + Anthropic | 50 (+6 extra pages) | 3 | 5% |
| Google, Meta, xAI | 50 | 0 | 0% |
| 17 open-weight developers (first sample) | 51 | 9 | 18% |
| Worst file of those (Ai2), second sample | 50 | 5 | 10% |

Errors were mostly systematic (transposed tables, a sub-score recorded as the benchmark, a 0–100 value tagged as a
fraction), so they were fixed at the parser and every corrected row carries a `verification fix` note. The
open-weight layer is the least reliable part of the data, which is one reason developer-reported numbers are kept
out of the frontier rule and out of the default population for most statistics. The per-file reports are in
`data/raw/vendor_*/`.

## Entity resolution

Model names are matched across sources through a registry of aliases (dates, version suffixes, provider prefixes and capitalisation are normalised). Community fine-tunes and merges from the Open LLM Leaderboard are kept out of every population, because thousands of near-identical models would swamp the correlations. Benchmarks are matched through registry aliases and a hand-checked mapping file; differently scored variants of one benchmark (for example SWE-bench Full and SWE-bench Verified) are separate benchmarks linked by `version_of`.

## Known gaps

- **Missing not at random.** Which models are scored on which benchmarks is not random: developers report benchmarks on which they look good, and new hard benchmarks are run almost only on frontier models. Every correlation is computed only on models actually scored on both benchmarks, and the population is always stated.
- **Release dates.** A model's release date is its first public availability; a benchmark's is its first preprint or public release. Rows without dates are kept for the cross-sectional statistics but cannot enter the temporal analysis.
- **Settings.** Shots, chain of thought, tool use and reasoning effort change scores. The primary score uses each source's canonical setting; differences between sources are reported, not corrected.

## Licence and citation

Code is MIT-licensed. Derived data are released under CC BY 4.0; the underlying scores remain under their sources' terms, and every row links to its source.

```
@misc{benchmarkbenchmark,
  title  = {BenchmarkBenchmark: ranking AI benchmarks by forward validity, resolution and reliability},
  author = {Han, Michael},
  year   = {2026},
  url    = {https://michael-han.com/bb/}
}
```
