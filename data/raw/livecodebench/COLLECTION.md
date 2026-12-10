# livecodebench — LiveCodeBench leaderboard (time-windowed)

Fetched 2026-12-10 by `pipeline/collect/livecodebench.py` (re-runnable; git fetch of the site repo, then reads cached
versions — about a minute of CPU, run under `heavy`).

## Sources
- `site_repo/` — blobless clone of https://github.com/LiveCodeBench/livecodebench.github.io (HEAD f186ab5, last
  update 2025-08-01). The leaderboard's JSON files hold, per model and per problem, pass@1 plus the problem's
  contest date, platform (LeetCode/AtCoder/Codeforces) and difficulty.
- `versions/<scenario>/<commit-date>_<commit>_<file>.json.gz` — every historical version of those files, extracted
  from git history: code generation 73 versions (2024-02-26 → 2025-08-01: `src/mocks/performances_generation.json`,
  `build/performances_generation.json`, `build/v5.json`, `src/mocks/2024_02_26.json`), code execution 20, test output
  prediction 25, self-repair 20 (those three stop in Oct 2024). Older versions contain models later dropped from the
  site (the current file lists only 28 models; the union has 186).
- Licence: site repo MIT; LCB problems are scraped from public contests.

## Normalization (`data/normalized/livecodebench.csv`, 1872 rows)
- A model's results are taken from the latest file version that lists it; `eval_date` = first version listing it
  (i.e. when it was published on the leaderboard); `source_url` = that exact commit's file on GitHub.
- `value` = mean of per-problem pass@1 over the problems whose contest date falls in the window in `subset` —
  the same plain mean the leaderboard UI computes for a date range. **These are computed aggregates of source
  numbers, not numbers printed on the site.** A window is emitted only if the model has results for >= 95% of the
  problems in it and the window has >= 20 problems. Windows: calendar quarters of contest date (2023Q2 … 2025Q2),
  plus "all problems 2023-05-01..2025-04-30", "2024-08-01..2025-01-31" (what vendors cite as LCB v5 24.08–25.02) and
  "2025-02-01..2025-04-30" (problems added in v6). No row has an empty `subset`: there is no single overall number
  that is comparable across models, since models were evaluated on different problem sets.
- Code execution reports two variants (direct `Pass@1` and `Pass@1-COT`) → `setting` "direct"/"CoT"; `-1` in the
  source means "not evaluated" and is dropped.
- Item-level: `data/items/livecodebench/livecodebench_{generation,execution_direct,execution_cot,testgen,repair}.parquet`
  (float pass@1 in [0,1]; code-execution items are `question_id:sample_id`).

## Contamination evidence (`data/meta/contamination_evidence_lcb.csv`, 70 rows)
- `post_cutoff_gap` per model, using the cutoff date LCB itself stores per model (`models[].release_date` in the site
  JSON; the site greys out problems before it). Models carrying LCB's placeholder 2023-04-30 (used for most closed
  models, i.e. "count every problem") are skipped. Requires >= 30 problems on each side.
- value_original = pass@1 on problems dated <= cutoff, reweighted to the post-cutoff platform × difficulty mix;
  value_clean = pass@1 on post-cutoff problems (shared cells only); gap = original − clean. Unweighted means and
  counts are in notes.
- Result: 67/70 models do better on pre-cutoff problems (median gap 0.113; largest DeepSeek-V3 0.27,
  DSCoder-33b-Base 0.20, Qwen3-235B-A22B 0.20). Caveat: the gap mixes contamination with any drift in problem
  hardness within a difficulty label over time; no clean (pre-2023-05 cutoff) reference model exists in the data
  to subtract that drift.
- The LCB-stored dates are training cutoffs/release markers chosen by the LCB team; they are copied into
  `models_code.csv` `training_cutoff` (release_date left empty).

## Caveats
- Kimi-k1.5-IOI and Kimi-k1.6-IOI have identical per-problem results in the source (likely a site data error).
- Problem difficulty labels are the platforms' own labels; LeetCode/AtCoder/Codeforces mix shifts over time.
