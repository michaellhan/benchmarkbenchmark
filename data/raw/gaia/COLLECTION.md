# GAIA (source id `gaia`)

Fetched 2026-12-10 by `pipeline/collect/gaia.py` via huggingface_hub (HF rate-limits anonymous IPs; retry later if
429). Dataset: https://huggingface.co/datasets/gaia-benchmark/results_public, files
`2023/test-00000-of-00001.parquet` (4,278 submissions) and `2023/validation-00000-of-00001.parquet` (96).
Columns: model, model_family, system_prompt, url, organisation, score, score_level1..3, date (submission date).

Normalized: overall + level1/2/3 accuracy per submission; eval_date = date. Kept only submissions with score > 0 and at
least one of model_family / organisation / url (2,723 anonymous or zero-score uploads dropped). These are agent
systems; model_family (free text) is in `setting`. Anyone can submit, nothing is verified by the GAIA team.
