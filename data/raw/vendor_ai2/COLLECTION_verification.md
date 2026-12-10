## Verification (2026-12-10)

Spot check across the 17 open-weight vendor files (deepseek, qwen, mistral, moonshot, zhipu, minimax, microsoft,
nvidia, ai2, cohere, yi, amazon, falcon, baichuan, internlm, stepfun, bytedance). A seeded random sample stratified
by org (3 rows per org, 51 rows) was checked against the cached source page for value, model, benchmark and
setting. Overall result: 9 of 51 rows wrong (17.6%; 8 substantive errors and 1 wrong model_org), 0 unverifiable.
Because this was over 10%, a second sample of 50 rows was drawn from the worst-affected file (vendor_ai2):
5 of 50 wrong (10%). Combined: 101 checked, 87 correct, 14 wrong.

Corrections are applied by `pipeline/collect/vendor_open_verify.py`, which `vendor_open_parse.py` now runs before
writing each CSV, so a re-parse keeps them. Every corrected row carries a `verification fix 2026-12-10: ...` note.
Known remaining issues (not fully fixed): sub-task or category labels recorded as the benchmark in some other
tables, settings printed only in header rows or footnotes sometimes missing, and a few conflicting duplicate
values within one table.

### This file

Sample: 3 rows in sample 1: 2 wrong (a transposed Olmo Hybrid row with model and benchmark swapped; a Safety average recorded as 'AE 2'). Sample 2, 50 rows: 5 wrong (a transposed row, another Safety-as-'AE 2' row, a MolmoMotion config value 'History H' kept as a score, a Molmo3 aggregate row named only '3 benchmarks', a HarmBench category recorded as the benchmark).

Fixes:

- Transposed tables in the Olmo-3-1025-7B, Olmo-3-1125-32B and Olmo-Hybrid-7B cards: model and benchmark swapped back, org and vendor_reported recomputed (132 rows).
- Olmo-3-7B-Think-SFT Safety column mislabelled 'AE 2': benchmark set to Safety (9 rows).
- Tulu 3 (arXiv 2411.15124) Table 45: benchmark MMLU with the prompt variant as setting; '% improved subjects' rows deleted (6). Table 46 rebuilt from the printed table (12 models x 2 settings). Table 26 'Llama 3.1 70B' column split into Hermes 3 Llama 3.1 70B and Llama 3.1 Nemotron 70B Instruct. Tables 39/40: benchmark HarmBench / WildGuardTest with the category as subset (114 rows).
- Single-column tables (header only 'Acc.'/'Score'): benchmark taken from the caption (Molmo2-VideoCountEval etc., 24 rows); Molmo3 aggregate rows prefixed with their task; '[] ' stripped from 9 model names; MolmoMotion 'History H'/'Future F' config rows deleted.
