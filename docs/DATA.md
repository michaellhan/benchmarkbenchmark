# Data and downloads

Numbers on this site all come from the files shown below. A GitHub Action rebuilds them from public sources every
week, and you can also build them yourself from the [public code](https://github.com/michaellhan/benchmarkbenchmark).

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

Most data is from third party evaluations. The lab reported numbers are kept in a separate, flagged layer and I only
use the lab numbers when I do not have an independent number for that model/benchmark. If I do have both, in the
profile of each benchmark I show the gap.

{{SOURCES}}

When several sources have the same model on the same benchmark, the main score comes from the first of these:

1. the official leaderboard
2. an independent aggregator (Epoch AI, HELM, LiveBench, the Open LLM Leaderboard)
3. the lab's own report

Inside one source it's the standard setting, then the newest run. The other scores stay in `scores.csv` and go into the cross-source agreement numbers.

## Checking lab-reported numbers

I transcribed the lab-reported scores from their technical reports, model cards, and/or launch pages, then had
separate verifier agents check a sample of randomly selected rows against the saved pages. A row passes if the row
value, model, benchmark and setting all match what was written on the page. The table below shows how many rows I
checked and how many were wrong.

| Files | Rows checked | Wrong | Rate |
|---|---|---|---|
| OpenAI + Anthropic | 50 (+6 extra pages) | 3 | 5% |
| Google, Meta, xAI | 50 | 0 | 0% |
| 17 open-weight developers (first sample) | 51 | 9 | 18% |
| Worst file of those (Ai2), second sample | 50 | 5 | 10% |

Most of the mistakes are systematic: transposed tables, a sub-score recorded as a whole benchmark, a value of 0 to 100
tagged as a fraction, etc. I went through and fixed the errors in the parser, then marked every corrected row with a
`verification fix` note. The open-weight labs' numbers are the shakiest part of the data. I kept the lab-reported
numbers out of the frontier rule and the default population for most statistics. The per-file reports are in
`data/raw/vendor_*/`.

## Matching names

Model names are matched across sources by maintaining a registry of aliases. Benchmarks are matched by a registry of
aliases and a hand-checked mapping file. I clean the model names by removing dates, version suffixes, provider
prefixes, and by ignoring capitalization. I don't include community fine-tunes of models, including merges, from the
Open LLM Leaderboard in any population. Versions of a benchmark that are scored differently are considered different
benchmarks (e.g., SWE-bench Full and SWE-bench Verified).

## Known gaps

Labs report benchmarks they look good on. New hard benchmarks mostly get run only on frontier models. Missing scores
are not randomly distributed. For correlations I only use models scored on both benchmarks. I always specify the
population covered by each correlation. Rows without release dates are included in snapshot statistics, but cannot be
used in over-time analysis. Shots, chain of thought, tool use, and reasoning effort can all change scores, and in the
main score I use the standard setting for each source. Differences between sources are reported without any
correction.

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
