# vendor_microsoft: vendor-reported benchmark numbers from Microsoft

Source id `vendor_microsoft`. Built by `pipeline/collect/vendor_open_fetch.py`, `vendor_open_parse.py`, `vendor_open_meta.py` (shared with the other open-model vendors). Fetched: 2026-12-10 07:51:44 EST (collection run 2026-12-10).

## What is here

- `data/normalized/vendor_microsoft.csv`: 3258 rows, 839 with vendor_reported=1 (63 distinct Microsoft model labels), 205 model labels and 192 benchmark labels in total; eval_date range 2023-09-11 .. 2026-01-23.
- `repos.json`: HF API listing of microsoft (566 repos).
- `pages/`: 28 saved pages (HF READMEs, rendered HF pages, GitHub READMEs, arXiv HTML); 0 kept repos had no README (`*.missing`).
- `parse_log.txt`: every skipped table/row and the dropped column headers.
- Model metadata for this org's open-weight repos is in `data/meta/models_vendor_open.csv`.

## Pages that produced rows

-   479  https://huggingface.co/microsoft/Phi-3.5-mini-instruct/blob/2fe192450127e6a83f7441aef6e3ca586c338b77/README.md
-   403  https://arxiv.org/html/2503.01743
-   268  https://huggingface.co/microsoft/Phi-4-multimodal-instruct/blob/93f923e1a7727d1c4f446756212d9d3e8fcc5d81/README.md
-   204  https://huggingface.co/microsoft/Phi-3.5-MoE-instruct/blob/43688451b462a3351d8580625ebe1931adb3986d/README.md
-   198  https://huggingface.co/microsoft/Phi-3.5-vision-instruct/blob/12b77fb40b63a2c73c68243d3f767aab688a1b2a/README.md
-   191  https://arxiv.org/html/2412.08905
-   188  https://huggingface.co/microsoft/Phi-3-mini-128k-instruct/blob/f3c06aed622e14ca0abf5115094e4fc9a9948f36/README.md
-   182  https://huggingface.co/microsoft/Phi-3-medium-128k-instruct/blob/a088b37c71d441ab6d862bb3fcfe6165b3014702/README.md
-   173  https://huggingface.co/microsoft/Phi-4-mini-instruct/blob/cfbefacb99257ffa30c83adab238a50856ac3083/README.md
-   160  https://huggingface.co/microsoft/Phi-4-reasoning-vision-15B/blob/c3e4fac79ddace21976ced56fbf1564b8bd8c89f/README.md
-   143  https://arxiv.org/html/2309.05463
-   125  https://huggingface.co/microsoft/Phi-3-small-128k-instruct/blob/e95b185a59a58450c9b1dd7347a9dee78f18113e/README.md
-   105  https://huggingface.co/microsoft/Phi-mini-MoE-instruct/blob/f620b32c0d3e8f7e76f57ccdaa88e0df8bc8bfcd/README.md
-    87  https://arxiv.org/html/2504.21318
-    84  https://huggingface.co/microsoft/Phi-4-reasoning/blob/1de18ec97600877ce63dbf60c73b998da99f0195/README.md
-    63  https://huggingface.co/microsoft/Phi-3-vision-128k-instruct/blob/ed2772fabe9dc9acd0caad54b62761d92520cc44/README.md
-    53  https://huggingface.co/microsoft/Phi-3-mini-4k-instruct/blob/f39ac1d28e925b323eae81227eaba4464caced4e/README.md
-    35  https://huggingface.co/microsoft/phi-4/blob/2db69c1c3e91a05d2c64a3185acfbaf36f744e25/README.md
-    32  https://huggingface.co/microsoft/Phi-3-medium-4k-instruct/blob/48d87cd5e0523b430d77e93becd3655cd6897230/README.md
-    28  https://huggingface.co/microsoft/Phi-4-mini-flash-reasoning/blob/1dff8163d28ec880ca2411c474ddc0a927792810/README.md
-    26  https://huggingface.co/microsoft/Phi-3-small-8k-instruct/blob/188b876e997ee4055df01afe46274c14c400fe40/README.md
-    24  https://huggingface.co/microsoft/Phi-4-mini-reasoning/blob/0e3b1e2d02ee478a3743abe3f629e9c0cb722e0a/README.md
-     7  https://huggingface.co/microsoft/Phi-tiny-MoE-instruct/blob/2fe50e88d0e2a5a132563815686ea0dcc8e252b5/README.md

## Skipped tables/rows (counts)

- 6  SKIP no model axis
- 4  SKIP red-team/ablation table
- 2  SKIP no benchmark column

Most frequent dropped column headers (not recognised as models):

    5	
    3	WhisperV3 1.5B
    3	SeamlessM4T-V2 2.3B
    2	Average
    2	OL-MoE
    2	Sample Count
    1	4K
    1	8K
    1	16K
    1	32K
    1	64K
    1	128K
    1	Python
    1	C++
    1	Rust
    1	Java
    1	TypeScript
    1	Intern-VL-2-4B
    1	Intern-VL-2-8B
    1	InternOmni-7B
    1	Intern VL 2.5-4B
    1	Intern VL 2.5-8B
    1	original
    1	Ours - speech full finetune (4 epochs)
    1	LoRA finetune (4 epochs)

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

Sample: 3 rows: 1 wrong (Phi-3.5-MoE Korean table: the HAERAE 1.0 category 'History' recorded as the benchmark).

Fixes:

- Phi-3.5 Korean tables: benchmark HAERAE 1.0 / KMMLU / KMMLU-HARD / CLIcK with the category as subset.
- phi-4 Table 6: benchmark HELMET with the task as subset, '8K'/'16K' moved from the model name to the setting (188 rows changed in total).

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

