# Epoch AI: collection notes

Fetched 2026-12-10 by `pipeline/collect/epoch.py`. Licence: CC-BY 4.0. Credit "Epoch AI, 'Capabilities &
benchmarking' (https://epoch.ai/benchmarks)" and "Epoch AI, 'Data on AI models' (https://epoch.ai/data/ai-models)".

## Re-running

```
.venv/bin/python -I pipeline/collect/epoch.py            # downloads fresh zips, re-extracts, re-normalizes
.venv/bin/python -I pipeline/collect/epoch.py --offline  # re-normalizes from what is already in data/raw/epoch
```

You can re-run it weekly with no special handling. It makes three plain GETs to static files (no login, key,
JS rendering or pagination), and robots.txt allows `/data/`. It takes a few seconds and very little memory.
Two things can break it. If Epoch adds a benchmark file, it is skipped until someone adds it to `RUN_FILES` or
`EXTERNAL` in the script. If Epoch renames a score column, the script prints `WARNING missing columns`.

## What was downloaded (untouched)

| file | URL | contents |
|---|---|---|
| `benchmark_data.zip` → `benchmark_data/` | https://epoch.ai/data/benchmark_data.zip | Benchmarking Hub: 18 Epoch-run CSVs, 70 `*_external.csv`, `benchmark_metadata.csv`, `model_metadata.csv`, `epoch_capabilities_index/` |
| `ai_models.zip` → `ai_models/` | https://epoch.ai/data/ai_models.zip | `all_ai_models.csv` (3,735 models, 1950–2026-12-04), plus its subsets `notable_`, `large_scale_` and `frontier_ai_models.csv` |
| `sitemap_benchmarks.xml` | https://epoch.ai/sitemap-capabilities-and-benchmarking-0.xml | list of hub page slugs, used to build `source_url` fallbacks |

`epoch_capabilities_index/` holds `eci_scores.csv` (ECI per model group, 264 models, with a 90% CI) and
`edi_scores.csv` (Epoch Difficulty Index per benchmark). It also holds `eci_bootstraps.json` (500 bootstrap
samples; anchors: Claude 3.5 Sonnet = 130, GPT-5 = 150) and `processed_data_for_eci.csv`, the per-model-group
input to the ECI. That last file is also published on its own as https://epoch.ai/data/eci_benchmarks.csv, and
the two are byte-identical.

## Outputs

### `data/normalized/epoch.csv`: Epoch's own runs (2,146 rows, 701 model_raw, 19 benchmark_raw)

- These are Epoch's own evaluations (Inspect logs), so `vendor_reported=0` on every row. They cover GPQA
  diamond, MATH level 5, OTIS Mock AIME 2024-2025, and FrontierMath (the v1 2025-02-28 private set, Tier 4 v1,
  Tiers 1-3 v2, Tier 4 v2, Erdős). They also cover SWE-Bench verified, SimpleQA Verified, Chess Puzzles,
  EBR-bench, Mystery Game Puzzles, MirrorCode, Furniture Assembly, and SpireClimb with its two sub-variants.
- `value` is `Best score (across scorers)`, which `benchmark_metadata.csv` names as the headline column. When
  `mean_score` differs (6 rows), it is kept in `notes`. `stderr` comes from the file. `eval_date` is the date
  part of `Started at`, filled for 1,878 of the 2,146 rows; dates run 2025-01-27 to 2026-12-08.
- `source_url` is the per-run Inspect log viewer URL when there is one. Otherwise it is the hub page
  (`https://epoch.ai/benchmarks/<slug>`). `notes` carries `run_id`.
- `model_raw` is Epoch's *model version* string. The reasoning setting is encoded as a suffix (`_high`, `_max`,
  `_xhigh`, `_none`, `_32K` thinking budget, ...), and the script copies it into `setting`. The suffix `_unknown`
  means Epoch did not record the setting, so it is left out of `setting`.
- **Epoch Capabilities Index:** 264 rows with `benchmark_raw="Epoch Capabilities Index"`, `metric=eci`,
  `scale=other`. Here `model_raw` is the model *group* name (e.g. "Claude Fable 5.2"), not a version string. The
  90% CI goes in `notes`. `stderr` is left empty because Epoch gives a CI, not an SE. `eval_date` is empty: the
  `date` column in that file is the model's release date, which is recorded in `notes`.
- SWE-Bench verified has two runs each for `claude-opus-4-6` and `gpt-5.1-2025-11-13_high`. Both runs are kept
  and told apart by `run_id`.

### `data/normalized/epoch_external.csv`: results Epoch aggregates (8,599 rows, 1,232 model_raw, 67 benchmark_raw)

- There is one headline row per source row. The headline is the column `benchmark_metadata.csv` names; for
  benchmarks without a metadata entry it was chosen by hand. Some files also have sub-scores (per-environment,
  per-category, per-context-length, OPT@10, pass@4, mean versus max, ...), and these become extra rows with
  `subset`, or a different `metric`/`setting`. The `column=` part of `notes` names the source column for every
  row.
- **Units:** values stored as percents become fractions. That covers Aider polyglot, OSWorld, LiveBench and its
  categories, LMCA, and APEX-Agents standard errors (all ×0.01). Several columns are *labelled* "%" but are
  already stored as fractions: CadEval, Cybench, GDPval, PostTrainBench, The Agent Company. Those were not
  rescaled, and `notes` says so. The following non-fraction measures are kept raw with `scale=other` and
  explained in `notes`: ALE-Bench performance rating, AlgoTune speedup, Vending-Bench 2 USD balance, Lech Mazur
  Writing 1–10 rating (Epoch rescales it ×0.1; we do not), BTF-3 Brier/RPS (lower is better), ForecastBench
  0–100 scores, DTBench CRI-rescaled score, GeoBench average points, and METR 50%/80% time horizons in minutes.
  WebDev Arena is `scale=elo`, with its 95% CI and vote count in `notes`.
- **`vendor_reported`** is decided from the `Source` column. Leaderboards, benchmark-author sites, HELM,
  Artificial Analysis and third-party papers give `0`. Rows with no Source column also give `0`; those files
  come from benchmark leaderboards: ARC-AGI-2, APEX-Agents, CritPt, HLE, GDPval, RLI, Vending-Bench 2, AlgoTune,
  ALE-Bench, PostTrainBench, ExploitBench, CL-bench and ForecastBench. A row gets `1` when its source is a
  developer's own paper, report, model card or announcement *and* the model belongs to that developer. That is
  judged by an overlap between the row's Organization and the paper's developer orgs, or failing that, a
  model-family keyword in the name (`VENDOR_SOURCES` in the script). Example: in the Qwen Technical Report, Qwen
  rows get 1 and the Llama and Baichuan baselines get 0. Result: 695 rows with 1, 7,904 with 0. The rule is a
  heuristic. Orgs that changed names (DeepMind versus Google DeepMind) are matched only when they are listed
  together.
- `eval_date` is filled only where Epoch gives a date column: Aider "Date of evaluation", GSO "Evaluation
  date", Terminal-Bench "Run date", GBAEval "Graded at", The Agent Company "Date", Balrog/OSWorld "Date added",
  and WebDev Arena "Last updated". The last two are leaderboard dates, which `notes` flags. That is 849 rows
  dated 2024-11-11 to 2026-11-14. Results from papers have no eval date. Use the model release date from
  `models_epoch.csv`, or the paper date, as a lower bound.
- `source_url` is the original source link when Epoch gives a URL. Otherwise it is the Epoch hub page for that
  benchmark, which lists the same number. Paper titles go in `notes` as `source=`.
- In 426 source rows `Model version` is empty, mostly older models taken from papers or HELM. For those,
  `model_raw` comes from the `Name` (or `Agent`) column, as `notes` records. These names do not link to Epoch's
  model database. 223 distinct names have no row in `models_epoch.csv`, and therefore no release date.
- **Duplicates are intentional.** The same (model, benchmark, setting) can appear several times because Epoch
  collected it from several papers. For example, Baichuan-2-13B on BBH comes from the Baichuan 2, Qwen and
  Nemotron-4 reports. `notes` tells them apart. One pair of LAMBADA rows (Baichuan-2-13B-Base, Qwen report) is
  an exact duplicate in Epoch's own file.

### `data/meta/models_epoch.csv` (4,987 models)

The table is a union of four sources, with the earlier ones taking precedence:
1. `model_metadata.csv` model versions (about 1,287): the exact `model_raw` strings used in both score files,
   with org, release date, accessibility and compute. Params come from Epoch's own link (`model_group`) to the
   AI-models database.
2. Model versions that appear only in score files, with the release date, org and compute given in those files.
3. ECI model groups.
4. All of `all_ai_models.csv`, plus the one model found only in `large_scale_ai_models.csv`. This covers every
   domain (language, vision, biology, ...), not just LLMs, and older models back to 1950.

Other columns:
- `open_weights` comes from "Open model weights?" or "Model accessibility": any "Open weights (...)" gives 1;
  API access, hosted, unreleased and limited access give 0.
- `params_b` and `active_params_b` are Epoch's Parameters / Active parameters divided by 1e9.
- `is_reasoning` is filled only for hub model versions whose suffix shows a reasoning setting: 1 for an effort
  level, a thinking budget or `thinking`, and 0 for `_none`, which means reasoning was off for that
  configuration. The models database has no reasoning flag.
- `is_merge_or_finetune` is set only when Epoch lists a Base model. It is 1 when the base model's org differs
  from the model's org, and 0 when they share an org.
- `training_cutoff` is empty, because Epoch does not publish it. `base_or_chat` is `unknown`, because it is not
  published.
- `url` is the model's paper or announcement link from the database, or an Epoch page.

Coverage: 4,959 rows have a release date, 3,995 have open_weights, 2,807 have params, and 1,781 have training
compute. 1,330 of the 1,553 distinct `model_raw` in the two score files have a metadata row. 99.8% of
`epoch.csv` rows and 95% of `epoch_external.csv` rows can be joined to a release date.

## Left out, and why

- Benchmarks listed in `benchmark_metadata.csv` with no data file in the zip: TextQuests, SWE-bench Pro,
  GraphWalks, Berkeley Function Calling Leaderboard, HealthBench Professional, EBR-bench (before practice), and
  the bare "METR" entry (the data is in METR Time Horizons). The hub shows some of these as `/review` pages
  only.
- Columns not converted to scores: cost, tokens, latency, steps, ranks, HLE calibration error, GeoBench medians
  and distances, ExploitBench tier counts and its raw "Mean", Video-MME with-subtitle splits by length, and
  ForecastBench CIs and prediction counts. All of them remain in the raw files.
- `processed_data_for_eci.csv` is not normalized. It is Epoch's own aggregation of the per-benchmark files into
  model groups, so it duplicates them. `edi_scores.csv` (benchmark difficulty) and the ECI bootstraps are left
  in raw for whoever builds the benchmark registry.
- The item-level Inspect `.eval` logs (S3 links in the run files) were not downloaded. They hold per-question
  results for the Epoch-run benchmarks and could feed `data/items/epoch/` later. Some are in private buckets.

## Known problems / caveats for the temporal analysis

- Epoch-run evals are often retroactive. Older models (e.g. Mistral-7B, Llama 2) were evaluated in 2025–2026,
  so `eval_date` is not the time the result first became public. Use the model release date for "when was this
  capability available".
- Benchmark versions change. FrontierMath v1 is superseded by v2, Tier 4 v1 by Tier 4 v2, and WeirdML by
  WeirdML v3. They are kept as separate `benchmark_raw` with the names Epoch uses.
- External rows inherit whatever setting the original source used: shots, CoT, scaffold. Shots and scaffold
  are carried in `setting` where Epoch records them, but older paper numbers are often not comparable across
  sources.
- Model names in this snapshot include models released up to 2026-12 (e.g. Claude Fable 5.2, GPT-6.2 Astra,
  Gemini 4 Neon). They were recorded exactly as Epoch writes them.
