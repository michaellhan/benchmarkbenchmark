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

Sample: 3 rows: 2 wrong (Baichuan 2 paper Table 12: C-Eval subject 'Operating System' recorded as the benchmark and left as a percent; Chinese-Alpaca-Plus-13B given org Stanford instead of HFL).

Fixes:

- Baichuan 2 paper Tables 12/13: benchmark C-Eval / MMLU with the subject as subset; the 'Operating System' column converted to a fraction.
- Baichuan2 README Flores-101 tables: benchmark Flores-101 with the language pair as subset, 8-shot; README C-Eval/MMLU/CMMLU tables given their 5-shot setting.
- Chinese-Alpaca/Chinese-LLaMA models now get org HFL; GPU memory rows deleted (6). About 431 rows changed.
