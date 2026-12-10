# vendor_moonshot: vendor-reported benchmark numbers from Moonshot AI

Source id `vendor_moonshot`. Built by `pipeline/collect/vendor_open_fetch.py`, `vendor_open_parse.py`, `vendor_open_meta.py` (shared with the other open-model vendors). Fetched: 2026-12-10 07:51:07 EST (collection run 2026-12-10).

## What is here

- `data/normalized/vendor_moonshot.csv`: 2108 rows, 510 with vendor_reported=1 (22 distinct Moonshot AI model labels), 96 model labels and 257 benchmark labels in total; eval_date range 2025-01-22 .. 2026-11-02.
- `repos.json`: HF API listing of moonshotai (20 repos).
- `pages/`: 28 saved pages (HF READMEs, rendered HF pages, GitHub READMEs, arXiv HTML); 0 kept repos had no README (`*.missing`).
- `parse_log.txt`: every skipped table/row and the dropped column headers.
- Model metadata for this org's open-weight repos is in `data/meta/models_vendor_open.csv`.

## Pages that produced rows

-   425  https://arxiv.org/html/2507.20534
-   264  https://github.com/MoonshotAI/Kimi-K2/blob/1b4022bbb7187cf4011a8bdf0b4cd10e2daa26c4/README.md
-   242  https://huggingface.co/moonshotai/Kimi-K3.1-Pro/blob/80aff651e9b2d2f5b9f70f92a0a7a77054418e16/README.md
-   222  https://huggingface.co/moonshotai/Kimi-K3/blob/0352df43ab9ad7b90c37b473adbcdda2d4a7a66b/README.md
-   195  https://huggingface.co/moonshotai/Kimi-K2.5/blob/94b44e57fb4797fde1c1872bed70aef3c93a07f6/README.md
-   157  https://huggingface.co/moonshotai/Kimi-K2.6/blob/7eb5002f6aadc958aed6a9177b7ed26bb94011bb/README.md
-   151  https://huggingface.co/moonshotai/Kimi-VL-A3B-Instruct/blob/398eede0903cd983a2bfa0cc634e9ac1d843f375/README.md
-   137  https://huggingface.co/moonshotai/Kimi-K2-Thinking/blob/a51ccc050d73dab088bf7b0e2dd9b30ae85a4e55/README.md
-   106  https://huggingface.co/moonshotai/Kimi-VL-A3B-Thinking-2506/blob/aa1730989e7558695b44ee493623e03bd325a994/README.md
-    84  https://arxiv.org/html/2501.12599
-    41  https://github.com/MoonshotAI/Moonlight/blob/3481541a9edf1ff13c53f4928292ab4bfb858ea6/README.md
-    32  https://huggingface.co/moonshotai/Kimi-K2-Instruct-0905/blob/ac6c49f04883bd0a0598b790693a72061c676629/README.md
-    28  https://huggingface.co/moonshotai/Kimi-VL-A3B-Thinking/blob/7d99e220af610d8624fcba22b2c076c7ed528f14/README.md
-    24  https://huggingface.co/moonshotai/Kimi-K2.7-Code/blob/74797c9c62378b951a1f6fcf5c4631024e9b8bef/README.md

## Skipped tables/rows (counts)

- 10  SKIP no model axis
- 6  SKIP not a benchmark

Most frequent dropped column headers (not recognised as models):

    5	
    2	Mixture-of-Experts (MoE)
    1	Time (s)
    1	Containers/sec
    1	# Rephrasings
    1	# Epochs
    1	SimpleQA Accuracy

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

Sample: 3 rows: 0 wrong.

Fixes:

- No corrections were needed in this file.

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

