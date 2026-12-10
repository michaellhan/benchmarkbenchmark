# BenchmarkBenchmark data schema

Every collector writes into its own folders only:

- `data/raw/<source>/` — untouched downloads (keep them; they are the provenance). Gitignored if > 20 MB.
- `data/normalized/<source>.csv` — scores in the schema below.
- `data/meta/models_<source>.csv` — model metadata the source provides.
- `data/items/<source>/<benchmark>.parquet` — optional per-question results (see "Item-level").
- `data/raw/<source>/COLLECTION.md` — how the data was obtained: URLs, dates fetched, licence, caveats, what was
  left out and why, known problems.

Python: use `~/projects/ai/benchmarkbenchmark/.venv/bin/python` (numpy, scipy, pandas, pyarrow, requests,
huggingface_hub, datasets installed). Run Python that reads downloaded files with `-I`. Keep your own scripts in
`pipeline/collect/<source>.py` (re-runnable: a weekly job will call them to refresh), never inside data/raw.
Anything that loads a big file into memory (> ~1 GB) runs under `heavy`.

## Scores: `data/normalized/<source>.csv`

One row per (model, benchmark, setting) number. UTF-8, comma-separated, header row, these columns in this order:

| column | meaning |
|---|---|
| `source` | source id, e.g. `epoch`, `openllm_v2`, `helm_lite`, `vendor_openai` |
| `model_raw` | model name exactly as the source writes it |
| `model_org` | developer org if known (OpenAI, Anthropic, Google, Meta, ...) |
| `benchmark_raw` | benchmark name as the source writes it |
| `subset` | sub-split or category if the number is not the overall score (else empty) |
| `metric` | `accuracy`, `pass@1`, `exact_match`, `f1`, `elo`, `win_rate`, `score`, `resolved_rate`, ... |
| `value` | the number. **Percentages become fractions (87.3% → 0.873).** Elo stays raw. |
| `scale` | `fraction` (0–1, higher better), `elo`, or `other` (explain in notes) |
| `stderr` | standard error if the source gives one (same units as value), else empty |
| `n_items` | number of test items behind this number if known |
| `setting` | free text: shots, CoT, tools, agent scaffold, pass@k, "with thinking", reasoning effort |
| `eval_date` | YYYY-MM-DD the evaluation was run/published, if known |
| `vendor_reported` | `1` if the model's own developer reported it, else `0` |
| `source_url` | URL where this specific number can be checked (the table/page/file) |
| `notes` | anything odd |

## Model metadata: `data/meta/models_<source>.csv`

`model_raw, org, release_date (YYYY-MM-DD, first public availability), open_weights (1/0/empty),
params_b (billions, total), active_params_b, training_compute_flop, training_cutoff (YYYY-MM or YYYY-MM-DD),
is_reasoning (1 if a thinking/reasoning model), base_or_chat (base/chat/unknown), is_merge_or_finetune
(1 for community fine-tunes/merges), url`

## Benchmark metadata: `data/meta/benchmarks_registry.csv`

`benchmark_id` (lowercase slug, e.g. `mmlu`, `gpqa_diamond`, `swe_bench_verified`), `name`, `aliases`
(`|`-separated spellings seen in the wild), `category` (knowledge, reasoning, math, code, agentic, long_context,
multimodal, safety, instruction_following, preference, multilingual, other), `release_date` (first public
paper/preprint/release, YYYY-MM-DD), `paper_url`, `n_items_test`, `answer_format` (mc2/mc4/mc10/exact/
numeric/code_exec/llm_judge/human_pref/agentic_env/other), `chance_level` (fraction, 0 if none),
`human_baseline` (fraction and who, e.g. "0.898 expert"), `label_error_rate` (fraction estimate), 
`label_error_source` (URL), `test_set_public` (1/0), `private_holdout` (1/0), `dynamic_refresh` (1/0),
`canary_string` (1/0), `version_of` (parent benchmark id for variants, e.g. mmlu_pro → mmlu), `license`, `notes`.

## Contamination evidence: `data/meta/contamination_evidence.csv`

`benchmark_id, evidence_type (rewrite_gap | post_cutoff_gap | private_public_gap | memorization_probe |
dev_reported_overlap | other), model, value_original, value_clean, gap, n_items_clean, source_url, notes`

## Item-level: `data/items/<source>/<benchmark_id>.parquet`

Long format, columns `model_raw, item_id, correct` (0/1, or float score in [0,1]), optionally `run` (repeat index).
Total item-level data across all sources must stay under **15 GB on disk** (the disk has ~50 GB free):
prefer a representative subset of models over everything.
