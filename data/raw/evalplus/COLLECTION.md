# evalplus — EvalPlus leaderboard (HumanEval, HumanEval+, MBPP, MBPP+)

Fetched 2026-12-10 by `pipeline/collect/evalplus.py` (re-runnable, git fetch only).

## Source
- `site_repo/` — blobless clone of https://github.com/evalplus/evalplus.github.io (last commit 8741845,
  2024-12-26; not updated since). Current numbers: `results.json` (40 versions since 2024-03-23); before that the
  site used `humaneval.csv` and `mbpp.csv` (2023-07-20 → 2024-03-22). `results.json` here is the current copy.
  Licence Apache-2.0.

## Normalization (`data/normalized/evalplus.csv`, 506 rows)
- Greedy pass@1 for HumanEval (base tests), HumanEval+, MBPP, MBPP+. Each (model, dataset) takes the value from the
  latest site version listing it; `eval_date` = first site version listing that exact model name;
  `source_url` = the commit's file.
- The earliest CSV format (2023: `Model,Size,pass@1*,pass@1,pass@10,pass@100`) has ambiguous columns, so it is
  used only for first-seen dates, not values; the later CSV format (`pass@1_base,pass@1_plus`) and both
  results.json formats are used for values.
- `n_items` left empty: HumanEval+ / MBPP+ test sets changed versions over time (MBPP+ v0.2 trimmed problems) and the
  site does not record which version each number used. Values from different site versions are therefore not
  strictly comparable (noted per row).
- No model dates in the source; release_date empty in `models_code.csv`.
