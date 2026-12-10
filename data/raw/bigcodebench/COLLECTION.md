# bigcodebench — BigCodeBench leaderboard

Fetched 2026-12-10 by `pipeline/collect/bigcodebench.py` (re-runnable, git fetch only).

## Source
- `site_repo/` — blobless clone of https://github.com/bigcode-bench/bigcode-bench.github.io (last commit 81f5635,
  2025-04-17; the leaderboard has not been updated since). `results.json` (full, 1,140 tasks) has 66 historical
  versions from 2024-06-04, `results-hard.json` (Hard, 148 tasks) 49 versions from 2024-07-18.
  `results.json` / `results-hard.json` in this folder are copies of the current versions. Licence Apache-2.0.

## Normalization (`data/normalized/bigcodebench.csv`, 754 rows)
- Benchmarks: BigCodeBench-Complete, BigCodeBench-Instruct, BigCodeBench-Hard-Complete, BigCodeBench-Hard-Instruct;
  metric greedy pass@1.
- Each (model, split) value comes from the latest site version listing it (models later dropped are kept);
  `eval_date` = first site version listing it; `source_url` = that commit's file.
- The source's per-model `date` field is the model release date (used by the site's contamination filter); it is
  copied to notes and to `models_code.csv` release_date (206 models). One visible oddity: Magicoder-S-DS-6.7B is
  dated 2024-12-04 although the model came out in Dec 2023 — kept as written.
- `models_code.csv`: params_b = `size`, active_params_b = `act_param`, base_or_chat from `prompted`,
  open_weights = 1 when the model link is a huggingface.co page (else empty).
- `n_items` = 1140 / 148 (BigCodeBench paper / site sizes).

## Not collected
- HF datasets `bigcode/bigcodebench-*-perf` and `*-solve-rate` (per-task results) — Hugging Face rate-limited this IP
  during the run; worth adding later as item-level data.
