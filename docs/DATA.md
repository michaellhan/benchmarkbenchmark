# Data and downloads

Every number on this site comes from the files below. A GitHub Action rebuilds them from public sources every week, and the code is in the [public repository](https://github.com/michaellhan/benchmarkbenchmark).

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

Most of the data is third-party evaluations. Numbers that model developers report about their own models live in a separate, flagged layer. They're used only where no independent number exists for that model and benchmark, and where both exist, the vendor gap on each profile compares them.

{{SOURCES}}

When several sources report the same model on the same benchmark, I pick one primary score with a fixed rule. Official benchmark leaderboards come first, then independent aggregators (Epoch AI, HELM, LiveBench, Open LLM Leaderboard and others) in a documented order, then developer reports. Within a source I take the canonical setting first, then the latest evaluation date. Everything else stays in `scores.csv` and feeds the cross-source agreement numbers.

## Checking developer-reported numbers

I transcribed developer-reported scores from technical reports, model cards and launch pages. Separate verifier
agents then checked seeded random samples against the saved source pages, and a row only passed if the value, model,
benchmark and setting all matched:

| Files | Rows checked | Wrong | Rate |
|---|---|---|---|
| OpenAI + Anthropic | 50 (+6 extra pages) | 3 | 5% |
| Google, Meta, xAI | 50 | 0 | 0% |
| 17 open-weight developers (first sample) | 51 | 9 | 18% |
| Worst file of those (Ai2), second sample | 50 | 5 | 10% |

Most errors were systematic (transposed tables, a sub-score recorded as the whole benchmark, a 0–100 value tagged
as a fraction), so I fixed them in the parser, and every corrected row carries a `verification fix` note. The
open-weight layer is the shakiest part of the data. That's one reason developer-reported numbers stay out of the
frontier rule and out of the default population for most statistics. The per-file reports are in
`data/raw/vendor_*/`.

## Entity resolution

Model names are matched across sources through a registry of aliases, after normalizing dates, version suffixes, provider prefixes and capitalisation. Community fine-tunes and merges from the Open LLM Leaderboard stay out of every population, because thousands of near-identical models would swamp the correlations. Benchmarks are matched through registry aliases and a hand-checked mapping file. Variants of one benchmark that are scored differently (SWE-bench Full and SWE-bench Verified, for example) count as separate benchmarks, linked by `version_of`.

## Known gaps

- **Missing not at random.** Developers report the benchmarks they look good on, and new hard benchmarks get run almost only on frontier models. Every correlation uses only models actually scored on both benchmarks, and the population is always stated.
- **Release dates.** A model's release date is its first public availability, and a benchmark's is its first preprint or public release. Rows without dates still count for the cross-sectional statistics but can't enter the temporal analysis.
- **Settings.** Shots, chain of thought, tool use and reasoning effort all change scores. The primary score uses each source's canonical setting. I report differences between sources but don't correct for them.

## Licence and citation

Code is MIT-licensed and derived data is CC BY 4.0. The underlying scores stay under their sources' terms, and every row links to its source.

```
@misc{benchmarkbenchmark,
  title  = {BenchmarkBenchmark: ranking AI benchmarks by forward validity, resolution and reliability},
  author = {Han, Michael},
  year   = {2026},
  url    = {https://michael-han.com/bb/}
}
```
