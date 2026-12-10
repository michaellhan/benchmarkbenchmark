# vendor_nvidia: vendor-reported benchmark numbers from NVIDIA

Source id `vendor_nvidia`. Built by `pipeline/collect/vendor_open_fetch.py`, `vendor_open_parse.py`, `vendor_open_meta.py` (shared with the other open-model vendors). Fetched: 2026-12-10 08:25:42 EST (collection run 2026-12-10).

## What is here

- `data/normalized/vendor_nvidia.csv`: 2568 rows, 1083 with vendor_reported=1 (90 distinct NVIDIA model labels), 191 model labels and 351 benchmark labels in total; eval_date range 2024-06-17 .. 2026-11-18.
- `repos.json`: HF API listing of nvidia (1089 repos).
- `pages/`: 109 saved pages (HF READMEs, rendered HF pages, GitHub READMEs, arXiv HTML); 0 kept repos had no README (`*.missing`).
- `parse_log.txt`: every skipped table/row and the dropped column headers.
- Model metadata for this org's open-weight repos is in `data/meta/models_vendor_open.csv`.

## Pages that produced rows

-   225  https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16/blob/fb0ee0bc6b3f70342afd8d84cb80dbadbaa8a1fe/README.md
-   195  https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16/blob/77df655d5e9f8362164ed14dd8b48f8bce657498/README.md
-   168  https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB/blob/f42033d1f1cbbb6c01610ee05d33644e7a611f49/README.md
-   145  https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-Base-BF16/blob/434456c9a6753f29d24e23c95d622aaf17111b3b/README.md
-   126  https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E2B-2GB/blob/2d9e14bfc11f514814d65fd3c1f7126ded6cc524/README.md
-   115  https://huggingface.co/nvidia/NVIDIA-Nemotron-Nano-12B-v2-Base/blob/78dc93a79e2533922ac8ad2c16f79b7fb747970d/README.md
-   103  https://huggingface.co/nvidia/Nemotron-Cascade-2-30B-A3B/blob/6327cdbcf907e1c7cec9cb29fb6e6cebdf8feaf7/README.md
-    94  https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-Base-BF16/blob/9f5b80e4845884eb8da03353b0b176503631e034/README.md
-    82  https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-BF16/blob/2dc98e2afe4face0e4ce40972a915c45368bd34a/README.md
-    81  https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16/blob/a9904d24bcc1d289a1950fa9d2b978c47cf903b9/README.md
-    79  https://huggingface.co/nvidia/Nemotron-Research-Reasoning-Qwen-1.5B/blob/c62ac5e70bd578a9235aa9d8e11fff2f1f63d4a0/README.md
-    79  https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16/blob/bf77c3174f68ad409e1c2aa60daeb46e32d1c606/README.md
-    77  https://huggingface.co/nvidia/Llama-3_3-Nemotron-Super-49B-GenRM-Multilingual/blob/334fda42b57f89f4e3299ee044070b5a27817f0d/README.md
-    76  https://huggingface.co/nvidia/Nemotron-Research-GooseReason-4B-Instruct/blob/82197937b873740604d04f3df7bab0decefe5ab5/README.md
-    74  https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-Base-BF16/blob/e0ac9ee3dfd02be21b5479edfc2f671ed269d0a2/README.md
-    67  https://arxiv.org/html/2508.14444
-    65  https://arxiv.org/html/2406.11704
-    60  https://huggingface.co/nvidia/OpenMath-Nemotron-1.5B/blob/59280da0e5508b98f4ae90e8886442f28ed561cb/README.md
-    57  https://huggingface.co/nvidia/Nemotron-Cascade-8B-Thinking/blob/922c4fe0b33248fa02d2ed450046755f6442e638/README.md
-    55  https://huggingface.co/nvidia/Nemotron-Cascade-14B-Thinking/blob/8aa18a07ea16c52261675f766ed2ea3ec80ea841/README.md
-    51  https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-74B-A9B-24GB/blob/e0590ed2f3a564fd99725d9d891cb09deb7cc201/README.md
-    40  https://huggingface.co/nvidia/Qwen3-Nemotron-32B-RLBFF/blob/9e794640bdb13ee1424f418b317fd10ac93683e4/README.md
-    39  https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-Base-BF16/blob/b4cc202094ea3644bc4461c9fe58ec8b6a3695eb/README.md
-    39  https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-74B-A9B-BF16/blob/e09a4cedb1787db1760375ee5539f222cae0c672/README.md
-    34  https://huggingface.co/nvidia/OpenCodeReasoning-Nemotron-14B/blob/7719d4f9edf310676aa7d628bbfe301c2c8b985e/README.md
-    34  https://huggingface.co/nvidia/AceReason-Nemotron-14B/blob/b244ed5578b03df25c49c7d1e7bc30fbcf8a63b5/README.md
-    33  https://huggingface.co/nvidia/Qwen3-Nemotron-32B-GenRM-Principle/blob/9fd58dd68f50bfd03fc1cd95f1413a8457eda5ab/README.md
-    27  https://huggingface.co/nvidia/AceMath-RL-Nemotron-7B/blob/2099899a83b3b984ea20e410d76909b3f123e431/README.md
-    26  https://huggingface.co/nvidia/AceReason-Nemotron-1.1-7B/blob/2be9ed2fe532f39332ee47fd21899cab5fd6ec15/README.md
-    26  https://huggingface.co/nvidia/NVIDIA-Nemotron-Nano-9B-v2-Japanese/blob/3979dd16634988c34cc3bd911583c51e6a731d10/README.md
-    21  https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-4B-BF16/blob/dfaf35de3e30f1867dd8dbc38a7fc9fb52d3914f/README.md
-    20  https://huggingface.co/nvidia/Llama-3.1-Nemotron-70B-Instruct/blob/a83af1f4968437064635f6726fb745e5b615e863/README.md
-    20  https://huggingface.co/nvidia/Nemotron-H-47B-Reasoning-128K/blob/18c2a0e52e2d028dd96c3b4252af2a4f8fa54a43/README.md
-    18  https://huggingface.co/nvidia/Nemotron-H-8B-Reasoning-128K/blob/2dcbcfd95b103843b6ad8e79690f34480ce5a5ae/README.md
-    18  https://huggingface.co/nvidia/OpenCodeReasoning-Nemotron-1.1-14B/blob/28dbeb48ad3865215d520248a59c1b35b75964ad/README.md
-    18  https://huggingface.co/nvidia/Nemotron-3-Nano-Omni-30B-A3B-Reasoning-BF16/blob/e5e9932441de940c9a62185c870ea5bcd4cd24e2/README.md
-    16  https://huggingface.co/nvidia/NVIDIA-Nemotron-Nano-9B-v2/blob/6533e8de2c68e4536bf7c411d7a3ce5734111476/README.md
-    12  https://huggingface.co/nvidia/OpenCodeReasoning-Nemotron-32B-IOI/blob/4bcc9d018e660eef1a0e1c32378159c66fcc67a6/README.md
-    12  https://huggingface.co/nvidia/AceReason-Nemotron-7B/blob/7d385d309648ef2fc78eaab944d41dfa204da8d8/README.md
-    12  https://huggingface.co/nvidia/DLER-Llama-Nemotron-8B-Merge-Research/blob/029e004369fc75271ff88b5b09ef9db414aaabdf/README.md
-     8  https://huggingface.co/nvidia/Mistral-NeMo-Minitron-8B-Instruct/blob/64261e01bfabab557842e5803a7ea96cc09489a5/README.md
-     7  https://huggingface.co/nvidia/NVIDIA-Nemotron-Nano-12B-v2/blob/f428df0ec725fed457b89cfca54dc26500fb88c1/README.md
-     6  https://huggingface.co/nvidia/Qwen3-Nemotron-8B-BRRM/blob/00ddfb6911af0effda047a72202054acade78133/README.md
-     6  https://huggingface.co/nvidia/Nemotron-Terminal-14B/blob/fa6f29a51305285c6a396049f5bb359ae505ef6c/README.md
-     1  https://huggingface.co/nvidia/Llama-3.1-Nemotron-Nano-VL-8B-V1/blob/437f4e28b989cc2d9a16b6767cc930cdf48797ff/README.md
-     1  https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-Base-BF16/blob/5d80455a9bf1305b898a1088f8824b02ba451c93/README.md

## Skipped tables/rows (counts)

- 132  SKIP no model axis
- 18  SKIP not a benchmark
- 3  SKIP red-team/ablation table

Most frequent dropped column headers (not recognised as models):

    29	
    20	+ Self GenSelect
    16	pass@1
    15	+ 32B GenSelect
    13	Score
    10	Synthetic SWE Unverified
    8	+ voting@32
    7	HellaSwag
    7	GSM8K
    6	Winogrande
    5	ARC-Challenge
    5	XLSum
    5	Strict:Instruction
    5	MBPP+ 0-shot
    5	HumanEval 0-shot
    5	HumanEval+ 0-shot
    5	GPQA
    4	AritificalAnalysisIndex
    4	MMLU-PRO
    4	HLE
    4	LiveCodeBench
    4	SciCode
    4	AIME24
    4	AIME25
    4	HMMT FEB 25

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

## Method (shared by all vendor_<org> sources built by `vendor_open_*.py`)

1. `pipeline/collect/vendor_open_fetch.py <org>` lists every Hugging Face repo of the org through the public HF API
   (`/api/models?author=...`, saved as `repos.json`), keeps the repos matching the org's include/exclude filters in
   `vendor_open_common.py` (no quantized/GGUF/AWQ/FP8 copies, no embeddings/rerankers/reward models), and downloads
   each kept repo's `README.md` (`pages/hf__<org>_<repo>.md`). When the `raw/` endpoint is rate-limited it saves the
   rendered model page instead (`pages/hfpage__*.html`, same README rendered to HTML). It also downloads the GitHub
   README of the org's main repos (`pages/gh__*.md`) and the arXiv HTML of the org's tech reports
   (`pages/arxiv__<id>.html`, with `.date` = arXiv first-submission date from the arXiv API and `.url` = the exact
   versioned HTML URL that was read).
2. `vendor_open_parse.py <org>` extracts every markdown pipe table and HTML `<table>` (rowspan/colspan expanded),
   finds which axis holds model names (column headers or first column) by matching known model families, and emits
   one row per numeric cell. Benchmark labels are kept as printed except that metric/shot/tool parentheticals and
   trailing `5-shot`/`pass@1`/`CoT` tokens move to `metric`/`setting` (the printed label is kept in `notes` when it
   changed). Table category rows, the heading path and the table caption go into `notes`; a category such as
   "Thinking Mode" or "Chain-of-Thought" also goes into `setting`.
3. Values: a number printed as `87.3` or `87.3%` becomes 0.873. Rows whose numbers are all <= 1 with 2+ decimals are
   already fractions and are kept as is. Kept raw with `scale=other` (never divided): Elo/ratings (Codeforces
   rating; `scale=elo` for arena-style Elo), MT-Bench/AlignBench and other 0-10 scores, perplexity/BPB, any row or
   column whose values are all <= 10 (unit ambiguous between % and a 0-10 score; known low-score % benchmarks such as
   HLE/AIME/ARC-AGI/SWE are exempt), and WER/CER/ASR or other "lower is better" tables. Cells like `88.5 (90.1)`
   keep the first number and record the parenthetical in notes; `a ± b` keeps `a` and records the ± in notes
   (not copied to `stderr`, since papers mix std, stderr and CIs).
4. `vendor_reported=1` when the column/row model belongs to the org that published the page; numbers about other
   labs' models are kept with `vendor_reported=0` and the note "reported by <vendor> about competitor".
   Identical (model, benchmark, setting, value) rows mirrored across several READMEs are kept once, preferring
   GitHub README, then the earliest HF repo, then arXiv.
5. When a table sits under a "Base model"/"pretrained" heading and the model label does not already say
   base/instruct/chat, the suffix ` (base)` is appended to `model_raw` (noted per row), so base and chat columns that
   share a printed name stay distinct.
6. Dropped on purpose (logged in `parse_log.txt`): columns whose header is not a recognisable model (e.g.
   "Score", "Ours", agent scaffolds such as "Claude Code"/"OpenHands" used as columns, human baselines), Δ/gain
   columns, contamination-analysis tables, red-team/jailbreak and ablation tables, average/overall rows, spec rows
   (params, context length, architecture), cells that are not a single clean number (`53.3 / 63.0`, `1.0/0.0`),
   rows whose benchmark is only a category or language name ("STEM", "Python") unless the caption names the
   benchmark ("Results on MMLU" -> benchmark MMLU, subset STEM).

`eval_date` = the publication date of the page: HF repo creation date for model cards, arXiv first-submission date
for papers, the README's first commit date for GitHub READMEs (GitHub commits API), and the post date for Qwen
blog posts. Model cards and READMEs are edited after release (new rows get added), so for HF and GitHub rows the
true publication date of a given number can be later than `eval_date`.

`source_url` points at the exact file: HF READMEs are pinned to the repo commit sha that was current when listed
(`/blob/<sha>/README.md`), GitHub READMEs to the README's latest commit sha (`.ghmeta`; the branch when that
lookup fails), Qwen blog rows to the blog post URL (the markdown read is its source file in
QwenLM/qwenlm.github.io), arXiv to the versioned HTML. `notes` gives the table's
line number in the saved copy under `pages/`, so every number can be traced.

Re-running: all three scripts are re-runnable weekly. The fetch step is network-bound and Hugging Face rate-limits
anonymous clients per IP (the script honours Retry-After and falls back to rendered pages, but a run shared with
other heavy HF users can take an hour); parse/meta/report are offline and deterministic. The table parser is
generic, so a new README layout can produce rows that need a look: re-run `vendor_open_check.py <org> 30` and read
the printed source rows next to the parsed values.

Known limitations: numbers that exist only as images (bar charts, table screenshots; common in Qwen2.5/Qwen3 blogs,
GLM-4.5/4.6, Kimi k1.5, Mistral launch blogs, DeepSeek-Coder/Math READMEs) are not captured; vendor blogs other
than GitHub/HF/arXiv and the Qwen blog were not scraped. Repos dropped by the include/exclude filters
(vision-language, audio, image/video generation, OCR, guard and reward models) are skipped at parse time too, so the
data is text-LLM centred. Tables that are only PDFs (no arXiv HTML) are not read. A few hard tables get a per-table
column map in `vendor_open_fix.py` (currently the Amazon Nova report, whose arXiv HTML misaligns header cells).
Labels that are specs, costs or speeds rather than benchmarks (FLOPs, heads, tokens/sec, latency, price, GPUs)
are dropped. Model names are as printed, so the same model appears under several
spellings ("DeepSeek-V3", "DeepSeek V3", "DS-V3"); joining them is left to the alias step. Competitor numbers are
often copied from other reports and are not independent evaluations.


## Licence / terms

Model cards and READMEs are published by the vendors on Hugging Face/GitHub (each repo's own licence; numbers are
facts reported by the vendor). arXiv HTML is the arXiv-rendered version of the authors' paper (arXiv licence per
paper). Only public pages were read; no logins, keys or CAPTCHAs; HF rate limits were respected.

