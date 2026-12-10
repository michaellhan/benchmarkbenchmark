# swebench — official SWE-bench leaderboards

Fetched 2026-12-10 by `pipeline/collect/swebench.py` (re-runnable, no network quirks: one git fetch + one raw file).

## Sources
- `experiments/` — sparse, blobless, depth-1 clone of https://github.com/SWE-bench/experiments (commit 40f164d,
  last upstream commit 2026-09-03). Only `evaluation/<split>/<submission>/metadata.yaml`,
  `results/results.json` and `README.md` are checked out (trajectories/logs are not downloaded).
  Splits: lite (84 submissions), verified (182), test = full SWE-bench (24), multimodal (22), multilingual (14).
- `leaderboards.json` — https://raw.githubusercontent.com/SWE-bench/swe-bench.github.io/master/data/leaderboards.json,
  the file the swebench.com site renders (resolved %, submission date, agent, model, org, checked flag).
- Licence: both repos MIT.

## Normalization (`data/normalized/swebench.csv`, 326 rows)
- One row per submission folder. `value` = resolved fraction. Priority: website `leaderboards.json` resolved % (323
  rows) → `metadata.yaml info.resolved` (2 rows, recent submissions not yet on the site JSON) →
  `len(results.json["resolved"]) / N` (1 row). Which one is stated in `notes`.
- `model_raw` = the submission's `tags.model` list exactly as written (joined with " + " for multi-model systems;
  36 rows are multi-model). Some submissions write a HF URL as the model tag (e.g. GLM-4.5) — kept verbatim.
  `model_display` from the site is in notes.
- `setting` holds scaffold (agent), system name, attempts (1 vs 2+ = pass@1 vs multi-attempt/ensembles),
  reasoning effort, mini-SWE-agent version, `os_system`, and `checked` (SWE-bench team verified the run).
- `eval_date` = the site's `date` (= submission date, also the folder prefix).
- `n_items`: 2294 full / 300 Lite / 500 Verified / 300 Multilingual (official sizes); empty for Multimodal (the
  site does not state it and the results.json files do not list the full instance universe).
- `vendor_reported = 1` when the submission's agent org equals the model org (e.g. Anthropic "Tools", Qwen, Z.ai,
  ByteDance) — 8 rows.
- Item-level: `data/items/swebench/swe_bench_{verified,lite,test}.parquet` — per-instance resolved 0/1 for every
  submission that has a results.json (135 Verified × 500, 84 Lite × 300, 24 full × 2294); extra column
  `submission` = folder name. Instance universe = union of all ids listed in that split's results.json files
  (equals the official sizes).

## Caveats
- Leaderboard numbers are system (scaffold + model) scores, not model scores; the same model appears many times.
- The site dropped its separate "bash-only" (mini-SWE-agent) board on 2026-09-01; those runs remain as
  `scaffold=mini-SWE-agent` rows in Verified/Multilingual.
- Model release dates in `models_code.csv` come only from the site's/metadata's `model_release_date` field (47 models).
- Submissions removed from the experiments repo in the past are not recovered (git history not walked; depth-1 clone).
