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

Sample: 3 rows: 2 wrong (Nemotron-4 340B report: a TFEval precision recorded with benchmark 'Precision'; an MBPP score recorded with benchmark '0-shot').

Fixes:

- Nemotron-4 340B (arXiv 2406.11704) Table 5: benchmark taken from the row group, shot count moved to setting; Table 9 TFEval precision/recall/F1 put under one benchmark with subsets; footnote text stripped from two model names (72 rows changed in total, including OpenCodeReasoning LiveCodeBench and the Nano-VL MMMU row).
- Output 'Length' and 'Dataset Size' rows deleted (50).
