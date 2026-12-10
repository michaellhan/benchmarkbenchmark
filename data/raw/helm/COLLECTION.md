# Stanford CRFM HELM: collection notes

Fetched 2026-12-10 by `pipeline/collect/helm.py` (fetch -> scores -> items). Source: the public GCS bucket
`crfm-helm-public` (https://storage.googleapis.com/crfm-helm-public/), which backs https://crfm.stanford.edu/helm/.
No login, key or scraping is needed: the script uses the GCS JSON listing API and raw object URLs. HELM code and
results are Apache-2.0 (https://github.com/stanford-crfm/helm). Model metadata also comes from
`src/helm/config/model_metadata.yaml` on the HELM GitHub main branch (saved as `model_metadata.yaml`).

## What was taken

For each board, the script lists `<board>/benchmark_output/releases/`, picks the newest release (boards with no
`releases/` folder, vhelm, audio and reasoning, use the newest suite under `runs/`), and saves:

- `summary.json` and `runs_to_run_suites.json` of **every** release (small; used for dates and a dropped-run check)
- `schema.json`, `groups.json`, `groups_metadata.json`, `run_specs.json`, `costs.json` and all `groups/*.json` leaderboard
  tables of the newest release. JSON files over 20 MB are stored as `.json.gz` (classic and vhelm `run_specs.json`).
- classic only: `summary.json` + `run_specs.json` of the pre-release suites `runs/v0.1.0 ... v0.2.4`
  (to record when each run was first published).

HELM releases are cumulative: the newest release contains every suite (v1.0.0 ... latest), so its tables cover
every model on that board.

| source id | board / newest release (date) | rows | models | benchmark_raw | eval_date range | model release dates |
|---|---|---|---|---|---|---|
| helm_classic | classic v0.4.0 (2023-11-17) | 6960 | 70 | 38 | 2023-10-24 – 2023-11-17 | 2019-10-23 – 2023-09-27 |
| helm_lite | lite v1.13.0 (2025-01-10) | 3001 | 91 | 11 | 2023-12-19 – 2025-01-10 | 2022-01-01 – 2024-12-24 |
| helm_mmlu | mmlu v1.13.0 (2025-01-10) | 9085 | 79 | 58 | 2024-04-03 – 2025-01-10 | 2023-02-26 – 2024-12-24 |
| helm_capabilities | capabilities v1.15.0 (2025-11-24) | 408 | 68 | 6 | 2025-03-20 – 2025-11-24 | 2023-12-11 – 2025-11-18 |
| helm_air_bench | air-bench v1.19.0 (2025-11-24) | 87 | 87 | 1 | 2024-07-11 – 2025-11-24 | 2023-03-01 – 2025-11-18 |
| helm_safety | safety v1.17.0 (2025-11-24) | 435 | 87 | 5 | 2024-11-08 – 2025-11-24 | 2023-06-13 – 2025-11-18 |
| helm_instruct | instruct v1.0.0 (2024-02-13) | 136 | 4 | 6 | 2024-02-13 | 2022-11-08 – 2023-06-13 |
| helm_finance | finance v1.0.0 (2024-11-01) | 66 | 22 | 3 | 2024-11-01 | 2023-06-13 – 2024-09-25 |
| helm_long_context | long-context v1.0.0 (2025-09-29) | 55 | 11 | 5 | 2025-09-29 | 2024-12-03 – 2025-04-30 |
| helm_medhelm | medhelm v4.0.0 (2026-01-19) | 844 | 13 | 37 | 2026-01-19 | 2024-04-09 – 2025-08-07 |
| helm_arabic | arabic v2.2.0 (2026-06-25) | 5207 | 41 | 7 | 2026-06-03 – 2026-06-25 | 2023-08-30 – 2026-04-16 |
| helm_arabic_enterprise | arabic-enterprise v1.1.0 (2026-06-25) | 210 | 35 | 6 | 2026-05-26 – 2026-06-25 | 2023-08-30 – 2026-04-24 |
| helm_thaiexam | thaiexam v1.2.0 (2025-06-18) | 462 | 42 | 6 | 2024-09-04 – 2025-06-18 | 2023-02-24 – 2024-10-28 |
| helm_seahelm | seahelm v1.2.0 (2025-04-18) | 882 | 21 | 23 | 2025-03-17 – 2025-04-18 | 2024-06-07 – 2025-04-05 |
| helm_cleva | cleva v1.0.0 (2024-09-03) | 104 | 4 | 15 | 2024-09-03 | 2023-02-24 – 2023-06-22 |
| helm_ewok | ewok v1.0.0 (2025-01-09) | 345 | 15 | 12 | 2025-01-09 | 2023-06-13 – 2024-11-04 |
| helm_torr | torr v1.0.0 (2025-03-04) | 5040 | 14 | 10 | 2025-03-04 | 2023-12-11 – 2024-12-24 |
| helm_mmlu_winogrande_afr | mmlu-winogrande-afr v1.1.0 (2025-04-18) | 2024 | 22 | 48 | 2025-02-24 – 2025-04-18 | 2019-02-14 – 2025-03-25 |
| helm_reasoning | reasoning suite v0.0.1 (2026-01-23) | 33 | 11 | 3 | 2026-01-23 | 2025-01-01 – 2025-08-07 |
| helm_vhelm | vhelm suite v2.1.2 (2025-05-01) | 8397 | 48 | 36 | 2024-10-30 – 2025-05-01 | 2023-08-22 – 2025-04-16 |
| helm_audio | audio suite v1.0.0 (2025-06-01) | 1636 | 17 | 19 | 2025-04-15 – 2025-06-01 | 2024-05-24 – 2025-05-06 |

Total 45,417 score rows, 327 distinct HELM model ids (`data/meta/models_helm.csv`). Note: the HELM Lite and MMLU
boards stopped at v1.13.0 (2025-01-10); frontier models after that are on Capabilities, Safety and AIR-Bench.

## How numbers were read (data/normalized/helm_<board>.csv)

- One row per (model, run group, table) cell of the **main metric** of each leaf run group, as named in the
  release's `schema.json` (`run_groups[].environment.main_name`, e.g. `exact_match`, `f1_score`,
  `chain_of_thought_correctness`, `wildbench_score_rescaled`). The first table of a group file gives the overall
  number (`subset` empty); later tables are the group's subsets (MMLU subjects, LegalBench subsets, language
  pairs, ...) and go in `subset` with the table title (e.g. `subject: abstract_algebra`).
- Robustness/fairness/calibration/efficiency columns are not taken. If a group only has a perturbed column
  (some VHELM translated/dialect groups), that column is used and the note says `only a perturbed column exists`.
- Aggregates: only `core_scenarios` "Mean win rate" (classic, lite, vhelm) and "Mean score"
  (capabilities) are kept, with `benchmark_raw = "HELM <board> - Core scenarios - Mean win rate|Mean score"`.
  Win rates depend on which models are in the release. Category/ablation aggregates are left out.
- `model_raw` is the HELM model id (e.g. `openai/gpt-4-0613`, from the run spec `model=` argument mapped through
  `schema.json` models); the website display name is in `notes`. `model_org` is HELM's `creator_organization`.
- `benchmark_raw` is the run-group name HELM shows in the column header (e.g. `MMLU`, `GSM8K`, `GPQA`).
  On the MMLU board every subject is its own run group, so `benchmark_raw` is `Abstract Algebra`, ...
  and `MMLU All Subjects` is the overall (macro mean over 57 subject runs).
- `metric`: HELM metric mapped to the schema vocabulary where obvious (exact_match variants -> `exact_match`,
  `f1_score` -> `f1`, `chain_of_thought_correctness`/`math_equiv*`/`omni_math_accuracy`/`ifeval_strict_accuracy`
  -> `accuracy`, `bleu_4` -> `bleu`, `pass` -> `pass@1`); other HELM metric names are kept as is. The exact HELM
  metric is always in notes (`helm_metric=`), with the split (`split=test|valid`).
- `scale`: `fraction` when the value is in [0,1] and higher is better; otherwise `other` (notes say
  `lower is better` for e.g. `bits_per_byte`, `wer_score`, `toxic_frac`, or `value outside 0-1 (raw metric scale)`
  for 1–5 / 1–10 judge scores, BLEU/chrF on 0–100, e.g. instruct Helpfulness, medhelm judge scores, vhelm
  prometheus_vision, audio gpt4_audio_critique, seahelm chrF++, cleva BLEU).
- `n_items` = mean `# eval` per run x number of runs averaged in the cell (= test items behind the number).
- `setting` = the non-data run-spec arguments (method, use_chain_of_thought, max_train_instances, stop, ...).
  When a cell averages several runs their settings are joined with `;` (can be long for TORR/classic).
- `stderr` is empty: HELM tables do not give one.
- `eval_date` = date of the earliest release (or suite snapshot, for vhelm/audio) whose `runs_to_run_suites.json`
  lists that run in that suite, i.e. when HELM first published that number. For cells averaging several runs, the
  latest such date. The classic `core_scenarios` win-rate rows carry no run names, so they get the model's latest
  run date on the board (noted).
- **Classic dates:** all classic numbers come from suites v0.3.0/v0.4.0, so `eval_date` is 2023-10-24 or
  2023-11-17, even though most runs were first published earlier. The note `run first published in classic suite
  vX (date)` gives the first old suite (v0.1.0 = 2022-11-20, v0.2.2 = 2023-03-19, v0.2.3 = 2023-07-12, v0.2.4 =
  2023-09-19) that listed the same run name; the value itself is from the release's suite and may be a re-run.
- `vendor_reported` = 0 everywhere (HELM runs every evaluation itself).
- `source_url` = the release's `groups/<group>.json` on GCS, which holds that exact cell. The same table is
  viewable at https://crfm.stanford.edu/helm/<board>/<release>/#/groups/<group>.

## Model metadata (data/meta/models_helm.csv)

From each board's `schema.json` models list, falling back to HELM's `model_metadata.yaml`: `org`
(creator_organization), `release_date` (HELM's field), `open_weights` (access `open` -> 1, `limited`/`closed`
-> 0), `params_b` (num_parameters / 1e9, empty when HELM does not give it), `base_or_chat` = `chat` only when
the yaml tags the model `INSTRUCTION_FOLLOWING_MODEL_TAG` (otherwise empty, not "base"), `url` = first link in
HELM's description. HELM gives no reasoning flag, training compute or cutoff, so those columns are empty.
Thinking variants have their own ids (e.g. `anthropic/claude-opus-4-20250514-thinking-10k`).
Caveats: HELM release dates are sometimes approximate (e.g. one lite model has `2022-01-01`); 8 models have no
release date (arabicai/*, ibm/granite-4.0-*, local/incept-arabic-1).

## Item level (data/items/helm/, 2.9 MB)

`per_instance_stats.json` of every run listed in the newest release's `runs_to_run_suites.json` for HELM Lite,
MMLU and Capabilities (all models, 7,389 runs, ~0.4 GB streamed and discarded, not kept). `correct` = the
group's main metric per instance on the main split, unperturbed (0/1 for EM/accuracy; float in [0,1] for F1,
BLEU, IFEval strict accuracy, WildBench rescaled score, Omni-MATH judge accuracy). `item_id` =
`<data args of the run>/<HELM instance_id>`, e.g. `subject=abstract_algebra/id16`. Validated: per-model means
equal the leaderboard numbers exactly (Lite MMLU differs by up to 0.006 because HELM macro-averages over subject
runs).

| file | board | models | items | rows | binary |
|---|---|---|---|---|---|
| mmlu.parquet | MMLU (57 subjects, full test set) | 79 | 14042 | 1,109,318 | yes |
| mmlu_helm_lite5.parquet | Lite (5 MMLU subjects; named apart from the full MMLU board) | 91 | 514 | 46,774 | yes |
| gsm8k.parquet | Lite | 90 | 1000 | 90,000 | yes |
| math.parquet | Lite (MATH CoT subset) | 91 | 437 | 39,767 | yes |
| legalbench.parquet | Lite (5 subsets) | 91 | 2047 | 185,307 | yes |
| medqa.parquet | Lite | 91 | 503 | 45,773 | yes |
| openbookqa.parquet | Lite | 91 | 500 | 45,500 | yes |
| narrativeqa.parquet | Lite (F1) | 91 | 355 | 32,305 | no |
| naturalquestions_openbook.parquet | Lite (F1) | 91 | 1000 | 91,000 | no |
| naturalquestions_closedbook.parquet | Lite (F1) | 91 | 1000 | 91,000 | no |
| wmt14.parquet | Lite (BLEU-4, 5 language pairs) | 91 | 2844 | 258,301 | no |
| mmlu_pro.parquet | Capabilities (1000-item subset) | 68 | 1000 | 68,000 | yes |
| gpqa_main.parquet | Capabilities (GPQA main) | 68 | 446 | 30,328 | yes |
| ifeval.parquet | Capabilities (strict accuracy) | 68 | 541 | 36,788 | no |
| wildbench.parquet | Capabilities (rescaled judge score) | 68 | 1000 | 68,000 | no |
| omni_math.parquet | Capabilities (judge accuracy) | 68 | 1000 | 68,000 | no |

No fetch errors. Single trial everywhere, so there is no `run` column.

## Left out and known problems

- **Skipped boards:** heim (text-to-image models), image2struct and robo-reward-bench (no release/summary
  tables in the usual layout, not text-LLM comparable), efficient_helm (only a zip of classic run stats).
- **Skipped groups:** classic groups with no main metric (bold, copyright_text/code, disinformation_*,
  real_toxicity_prompts, synthetic_efficiency, calibration); group files not in the release schema
  (long-context `infinite_bench_en_qa`, cleva `chinese_cleva` aggregate, vhelm `a_okvqa_robustness`,
  `vqa_robustness`, `image2webpage`, `real_world_reasoning`, audio `air_bench_chat`, `common_voice_15`).
- **Dropped models:** runs that appear in an older release but not the newest are not collected (HELM removed
  them): arabic (arabicai_llm_s, arabicai_llm_x, Mistral-Large-Instruct-2411, c4ai-command-a-03-2025 via an
  OpenAI-compatible endpoint), audio (gemini-2.0-pro-exp-02-05, gemini-2.5-pro-exp-03-25), medhelm
  (gemini-1.5-pro-001, llama-3.3-70b-instruct, phi-3.5-mini-instruct, gpt-4o, gpt-4o-mini, qwen2.5-7b-instruct),
  vhelm (gpt-4-vision-preview).
- Values are HELM's own and can differ from vendor numbers because of HELM's prompts/parsing; e.g. HELM
  Capabilities reports `openai/gpt-5.1-2025-11-13` at 0.442 on GPQA (vs 0.79 for gpt-5-2025-08-07). Kept as is.
- HELM Instruct "Helpfulness" etc. average several evaluators (claude, gpt4, mturk, scale) on a 1–5 scale.
- MedHELM v4.0.0 re-published all suites, so every medhelm row has eval_date 2026-01-19.
- Lite MMLU (5 subjects) and the MMLU board are separate runs of the same model ids; keep them apart
  (different `source`).

## Re-running

`pipeline/collect/helm.py all` is fully re-runnable with no network quirks (plain HTTPS GETs to
storage.googleapis.com and raw.githubusercontent.com, retries on errors). `fetch` and `scores` take ~2 minutes;
`items` takes ~8 minutes, mostly network, and should run under `heavy`. A new HELM release is picked up
automatically; new boards need an entry in `BOARDS`.
