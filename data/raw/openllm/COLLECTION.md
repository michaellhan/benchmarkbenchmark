# Open LLM Leaderboard (Hugging Face) — v1 and v2

Source ids: `openllm_v1`, `openllm_v2`. Collected 2026-12-10 by `pipeline/collect/openllm.py` (scores, model
metadata) and `pipeline/collect/openllm_items.py` (item-level). No login, token or API key was used; every
dataset below is public and ungated.

## What was downloaded

| folder | HF dataset | revision (sha) | what |
|---|---|---|---|
| `v2_contents/` | `open-llm-leaderboard/contents` | 9c09a7ca (2025-03-20) | final v2 table, 4,576 rows (model x precision), 4,497 models |
| `v2_results/` | `open-llm-leaderboard/results` | aa81ecc3 (2025-03-15) | 10,509 lm-eval-harness result JSONs (one per run or re-score) |
| `v1_contents/` | `open-llm-leaderboard-old/contents` | 791ca1c8 (2024-06-25) | archived v1 table, 7,260 rows, 6,896 models |
| `v1_results/` | `open-llm-leaderboard-old/results` | 23474373 (2024-07-18) | 10,158 v1 result JSONs |
| `hub_created_at.json` | HF model API (`model_info().created_at`) | n/a | repo creation dates for v1-only models (see Model metadata) |
| `v1_details/manifest.jsonl` | `open-llm-leaderboard-old/details_<org>__<model>` | per model, in the manifest | provenance for the item-level files |

`v1_results/`, `v2_results/` (1.2 GB) and the temporary details downloads are gitignored (`.gitignore` here); a
re-run of the script re-fetches them. Licence: none of these datasets declares a licence on its card; they are
published by Hugging Face for public research use. Scores are facts about third-party models.

## Scores (`data/normalized/openllm_v1.csv`, `openllm_v2.csv`)

All evaluations were run by Hugging Face on its own cluster with a fixed harness, so `vendor_reported = 0`
everywhere, and the same model often appears several times with different precisions (`setting` carries the
shots, chat-template use and precision; (model_raw, benchmark_raw, subset, setting) is unique — 79 v2 and 364
v1 models are listed by the leaderboard in more than one precision).

### v1 (`openllm_v1`): 43,470 rows, 6,896 models, eval dates 2023-07-18 → 2024-06-03

Benchmarks and the number stored (`value` = leaderboard number / 100; v1 never chance-normalized):

| benchmark_raw | metric | shots | raw number |
|---|---|---|---|
| ARC | accuracy | 25 | ARC-Challenge `acc_norm` (1,172 items) |
| HellaSwag | accuracy | 10 | `acc_norm` (10,042) |
| MMLU | accuracy | 5 | unweighted mean of the 57 subject `acc` (14,042 items) |
| TruthfulQA | mc2 | 0 | MC2 score (817); missing for 90 rows |
| Winogrande | accuracy | 5 | `acc` (1,267) |
| GSM8K | exact_match | 5 | `acc` = exact match (1,319) |

- `eval_date`: the date in the name of the newest result JSON that holds that task *and* reproduces the table
  value (to 0.01 points); GSM8K was re-run for every model in Dec 2023 after a harness bug fix, so a model's
  GSM8K date is often later than its other five (MMLU is matched as the mean of the 57 subject accuracies).
  This works for 99.1% of rows; for the rest (51–66 rows per benchmark, mostly models with no JSON in the
  archive) the table's `date` column is used, which is the (re-)submission date and can be months after the
  first evaluation (Yi-34B shows 2024-06-09). The archive holds no runs before 2023-07-18:
  models evaluated in spring 2023 (LLaMA-1, Falcon, ...) were re-run in July–Aug 2023 and carry those dates.
- `stderr` from the matched JSON (none for MMLU, whose 57 subject stderrs are not combined, and none where no
  run matched).
- MMLU per-subject numbers and the alternative metrics (ARC/HellaSwag `acc`, TruthfulQA mc1) are in the raw
  JSONs but not written.
- The v1 table's DROP column (added Oct 2023, removed Dec 2023) is not in the archive and not collected.

### v2 (`openllm_v2`): 105,214 rows, 4,497 models, eval dates 2024-06-13 → 2025-03-13

Main rows (`subset` empty) come from the table's `"<task> Raw"` columns, i.e. **raw, unnormalized** scores.
The leaderboard's *displayed* scores are chance-normalized; the formula is in each row's `notes`:

| benchmark_raw | metric | shots | raw number (as the table defines it) | displayed score |
|---|---|---|---|---|
| IFEval | accuracy | 0 | mean(prompt_level_strict_acc, inst_level_strict_acc), 541 prompts | raw*100 |
| BBH | accuracy | 3 | unweighted mean of 24 subtask `acc_norm` (5,761 items) | per-subtask chance-normalized mean |
| MATH Lvl 5 | exact_match | 4 | exact match on 1,324 level-5 problems, latest re-score | raw*100 |
| GPQA | accuracy | 0 | `acc_norm` pooled over main + extended + diamond (1,192 rows; diamond ⊂ main ⊂ extended, so questions repeat) | max(0,(raw-0.25)/0.75)*100 |
| MuSR | accuracy | 0 | unweighted mean of 3 subtask `acc_norm` (756) | per-subtask chance-normalized mean |
| MMLU-Pro | accuracy | 5 | `acc`, 10 options (12,032) | max(0,(raw-0.1)/0.9)*100 |

BBH, GPQA, MuSR and MMLU-Pro are log-likelihood multiple choice (no generation); IFEval and MATH are generative.
Chat template was applied when the submitter asked for it (`setting` says which). Note this matters: e.g. the
table's `meta-llama/Llama-3.1-8B-Instruct` row is a float16 run *without* chat template (IFEval 0.49).

Subtask rows (`subset` set) come from the run JSONs: GPQA `diamond` / `main` / `extended` (diamond = the split
other sources report as "GPQA Diamond", 198 items), MuSR's 3 subtasks, MATH's 7 subjects, and IFEval's 4
prompt/instruction × strict/loose metrics. The 24 BBH subtask rows (+110k rows, ~40 MB) are left out by default;
`--bbh-subtasks` writes them.

- `eval_date`: the `date` field of the model's first result JSON for that precision. The leaderboard re-scored
  MATH from the stored generations on 2024-10-24 and again on 2025-02-13 (Math-Verify); those files are
  re-scores, not new runs, so the original date is kept and the newest MATH number is used (it is what the final
  table shows). For the 6 rows with no JSON the table's `Submission Date` is used.
- `stderr` from the JSON for GPQA, MATH, MMLU-Pro and all subtasks; empty for IFEval/BBH/MuSR main rows (the
  raw number is an unweighted mean of subtasks, no stderr given).
- Partial runs: 4 table rows (databricks/dbrx-base, internlm/internlm2-7b, mistral-community/Mixtral-8x22B-v0.1,
  and gpt2 float16) come from runs with `limit=100` (or 10) samples per task; their `notes` say `PARTIAL RUN` and
  `n_items` shows the real count. 1 model (DeepMount00/Llama-3.1-8b-ITA) has JSONs that do not reproduce the
  table value; its subtask rows say so and its main rows carry no stderr.
- `notes` also flag rows the leaderboard marked as flagged and models whose weights are no longer on the hub.

## Model metadata (`data/meta/models_openllm.csv`): 10,995 models (v1 ∪ v2)

Schema columns first, then extra columns this source provides: `hf_upload_date, base_model,
official_provider_v2, maintainers_choice_v1, merged_flag, moe, flagged, model_type, architecture, weight_type,
hub_license, chat_template, in_v1, in_v2, v1_submission_date, v2_submission_date`.

- `release_date` = the HF repo creation date ("Upload To Hub Date" in the v2 table; for v1-only models the hub
  API's `created_at`, fetched with `--hub-dates` and cached in `hub_created_at.json`). This is when the repo was
  created, which can be days *before* the public announcement (Qwen2.5-7B: repo 2024-09-15, release 2024-09-19)
  because labs upload privately first. Repos created before the hub migration all show 2022-03-02; that
  placeholder is blanked (so gpt2, gpt-j-6b, OPT etc. have no release_date here). Deleted repos have none.
  Hub dates were looked up for 2,644 of the 6,498 v1-only models (all lab / Maintainers Choice models first,
  then in Python sort order (uppercase namespaces first) up to `TeeZee/...`); 564 of those repos are deleted or private. The lookup was
  stopped there because anonymous API calls run at ~1/s under the rate limit. So 2,063 of 6,498 v1-only models
  have a `release_date`; for the rest `v1_submission_date` (date first submitted to the leaderboard) is an
  upper bound. `--hub-dates` resumes the lookups (~70 min for the remainder). Overall 6,025 of 10,995 models
  have a `release_date` (2022-04-07 → 2025-03-13).
- `params_b`: v2's float value when available; v1 rows only have whole billions (rounded by the v1 table).
  `active_params_b` left empty (the table has an MoE flag but not active counts).
- `open_weights` = 1 (all are HF hub models; some are gated or since deleted).
- **The archived v1 table stores Merged, MoE and Flagged inverted** (True = not merged / not MoE / not
  flagged: Llama-2-7b-hf has MoE=True, Mixtral-8x7B has MoE=False, all 7,260 rows have Flagged=True, and 🤝
  merge-type rows are mostly Merged=False). They are inverted back here.
- `is_merge_or_finetune`: 1 if the table marks a merge, or the model is a fine-tune/chat/continued-pretrain
  from a namespace that is not an original lab (list `LAB_NAMESPACES` in the script); 0 for lab releases and
  for community pretraining runs. `base_or_chat` from the table's type (pretrained → base, chat → chat) or
  instruct/chat/-it in the name, else unknown. `is_reasoning` = 1 only by name pattern (QwQ, R1 distills,
  "thinking", "reasoner", Marco-o1); empty otherwise. `org` maps well-known HF namespaces to labs (Qwen →
  Alibaba (Qwen), meta-llama → Meta, ...) and keeps the namespace for everyone else.
- `training_compute_flop`, `training_cutoff` not provided by this source.

## Item-level (`data/items/openllm_v1/<benchmark_id>.parquet`)

Asked for v2 per-sample details, but **every v2 details repo (`open-llm-leaderboard/<org>__<model>-details`)
is gated** (HF login + accepting terms, which this collection does not do), so none was downloaded. The v1
details repos (`open-llm-leaderboard-old/details_<org>__<model>`) are public, so item-level data is v1
instead: files `arc_challenge`, `hellaswag`, `truthfulqa_mc2`, `winogrande`, `gsm8k`, `mmlu`, columns
`model_raw, item_id, correct` (0/1; TruthfulQA is the per-question MC2 score in [0,1]), for the curated
official-lab models in `MODELS` in `openllm_items.py`.

- Per model and task the newest full-size run in the precision of the model's leaderboard row is used (the repos
  also hold 4-bit/8-bit re-runs and 10-sample debug runs). Each task's item mean is checked against the
  leaderboard value and the task is dropped for that model if it is off by more than 0.002 (MMLU: mean of the
  57 subject means); the check is in `v1_details/manifest.jsonl`.
- `item_id` = first 16 hex of sha1(question text) (the gold field changed format between lighteval versions,
  so it is not used); a repeated question gets `-2`, `-3` in row order, which is the dataset order in every run.
  MMLU ids are prefixed with the subject (`astronomy:<hash>`). The parquet downloads are deleted after reduction (the manifest keeps repo,
  revision and file names, so each can be re-fetched).

Result: 69 models with item-level data (2019 GPT-2 → 2024 Llama-3 / Qwen1.5-110B / DBRX / Phi-3; 0.12B–180B),
4.1 MB on disk; arc_challenge, hellaswag, truthfulqa_mc2 and mmlu cover 65 models, winogrande 68, gsm8k 69
(1,172 / 10,042 / 817 / 14,042 / 1,267 / 1,319 items; every item id is shared by all models of a file).
Every kept (model, task) reproduces the leaderboard value (within 0.002). Gaps:
- no public details repo: EleutherAI/pythia-6.9b, deepseek-ai/deepseek-llm-7b-base, baichuan-inc/Baichuan2-7B-Base,
  internlm/internlm2-7b, allenai/OLMo-7B;
- Llama-2-{7,13,70}b-chat-hf and lmsys/vicuna-13b-v1.5: the repos only hold the Oct-2023 Winogrande/GSM8K runs
  (their ARC/HellaSwag/TruthfulQA/MMLU details were never uploaded or were removed);
- tiiuae/falcon-40b Winogrande: the only details run gives 0.8153 vs the table's 0.8129, so it was dropped.
The precision whose run was used for each model is in the manifest (`precision`); for Qwen1.5-32B that is the
bfloat16 row (the float16 row's details are not in the repo).

## Re-running

- `.venv/bin/python -I pipeline/collect/openllm.py` — fetch (resumable `snapshot_download`) + rebuild.
  `--no-fetch` rebuilds offline in ~10 s. `--hub-dates` adds HF creation dates for v1-only models (one API call
  per model, cached). Both leaderboards are frozen (v1 archived June 2024, v2 retired March 2025), so weekly
  runs should be no-ops. Network quirk: anonymous HF access is rate limited (~2–3k file requests per 5 min);
  huggingface_hub waits on 429s, so a cold fetch of the ~20k result JSONs takes ~45 min. Re-runnable
  unattended.
- `heavy .venv/bin/python -I pipeline/collect/openllm_items.py` — item-level; resumable (skips models in the
  manifest), ~1 min per model when not rate limited.
