# Berkeley Function Calling Leaderboard (source id `bfcl`)

Fetched 2026-12-10 by `pipeline/collect/bfcl.py` (re-runnable; needs git). Apache-2.0.

- `BFCL-Result/<date>/score/data_*.csv` (and `2024-07-06/score-BFCL/data.csv`): sparse checkout of only the score CSVs
  of github.com/HuanzhiMao/BFCL-Result, where each top-level folder is a dated leaderboard release.
- `site_data_overall.csv`: https://gorilla.cs.berkeley.edu/data_overall.csv (identical to the 2025-12-16 snapshot
  on the fetch date, so not parsed separately).

Normalized: every percentage column of each snapshot's data_overall.csv: `subset` empty = "Overall Acc", otherwise the
column name (Non-Live AST Acc, Live Acc, Multi Turn Acc, Web Search Acc, Memory Acc, Relevance/Irrelevance
Detection, and their sub-columns). eval_date = snapshot (leaderboard update) date, so the same model appears once per
snapshot it was listed in. setting = FC vs Prompt from the model name suffix.
benchmark_raw = "BFCL v1/v3/v4", inferred from the columns present (no Live -> v1; Multi Turn -> v3; Web Search /
Memory -> v4). Snapshots 2024-07-20..2024-08-11 (v2 era) only have per-model JSON score files and were not parsed.
Cost/latency/format-sensitivity columns skipped. A few snapshots list the same model twice (csv line in notes).
