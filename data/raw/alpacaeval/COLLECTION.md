# AlpacaEval 1.0 / 2.0 (source id `alpacaeval`)

Fetched 2026-12-10 by `pipeline/collect/alpacaeval.py` (re-runnable; needs git; ~1-2 min). Apache-2.0.

- `weighted_alpaca_eval_gpt4_turbo_leaderboard.csv` (AlpacaEval 2.0: win_rate, standard_error, length_controlled_winrate,
  lc_standard_error, n_total, mode, avg_length) and `alpaca_eval_gpt4_leaderboard.csv` (AlpacaEval 1.0), both from
  github.com/tatsu-lab/alpaca_eval `src/alpaca_eval/leaderboards/` at the HEAD commit in `first_seen_dates.json`.
- `first_seen_dates.json`: for each model, the date of the first commit in which its row appears in that CSV
  (blobless clone, walking the file history). Used as eval_date (= publication date on the leaderboard).

Normalized: win rate (subset empty) and length-controlled win rate (subset `length-controlled`) as fractions with
their standard errors; n_items = n_total. `mode` (verified/community/minimal) in notes.
Caveats: the AE2 files were created 2024-01-03; rows first seen then (and many on 2024-01-10) may have been published
earlier (Nov-Dec 2023) under an older path, so those dates are upper bounds. Community entries include fine-tunes
and "NullModel"-style adversarial entries; mode in notes lets you filter. MT-Bench is not collected here (the lmarena
collector already takes it from the LMSYS leaderboard tables).
