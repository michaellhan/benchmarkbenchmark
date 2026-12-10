# vendor_internlm: vendor-reported benchmark numbers from Shanghai AI Lab

Source id `vendor_internlm`. Built by `pipeline/collect/vendor_open_fetch.py`, `vendor_open_parse.py`, `vendor_open_meta.py` (shared with the other open-model vendors). Fetched: 2026-12-10 08:24:12 EST (collection run 2026-12-10).

## What is here

- `data/normalized/vendor_internlm.csv`: 1681 rows, 529 with vendor_reported=1 (39 distinct Shanghai AI Lab model labels), 127 model labels and 112 benchmark labels in total; eval_date range 2023-07-06 .. 2025-08-18.
- `repos.json`: HF API listing of internlm (142 repos).
- `pages/`: 35 saved pages (HF READMEs, rendered HF pages, GitHub READMEs, arXiv HTML); 0 kept repos had no README (`*.missing`).
- `parse_log.txt`: every skipped table/row and the dropped column headers.
- Model metadata for this org's open-weight repos is in `data/meta/models_vendor_open.csv`.

## Pages that produced rows

-   833  https://arxiv.org/html/2403.17297
-   196  https://huggingface.co/internlm/internlm-20b/blob/80729bcf52fbc4553d965926b27304ac5e156d98/README.md
-   101  https://huggingface.co/internlm/Intern-S1/blob/4ecad381e28293c4825793f113327cc016cdcbda/README.md
-    83  https://huggingface.co/internlm/internlm3-8b-instruct/blob/28c99415adaf61767bd1c619f4f99f308fdfd223/README.md
-    70  https://huggingface.co/internlm/internlm-7b/blob/96e127d08d851a88cac736a9b091dd953ae1b873/README.md
-    67  https://github.com/InternLM/InternLM/blob/fb14f9b60a4cd9e59e0ad3d29ed64ba375fcdf0e/README.md
-    63  https://huggingface.co/internlm/Intern-S1-mini/blob/0f25c8f60f4190a18dd6620c94bdccedbebc208d/README.md
-    53  https://huggingface.co/internlm/internlm2-math-20b/blob/e0d5d9e2a02fffd222e757a5fc70a55ad241ad4f/README.md
-    42  https://huggingface.co/internlm/internlm2-chat-20b/blob/d606d418463ca058a8338e6ce4ba0f200aab15c1/README.md
-    36  https://huggingface.co/internlm/internlm2_5-7b-chat/blob/eb72b541689b0432dade0435feb339b89fdd39ff/README.md
-    35  https://huggingface.co/internlm/internlm2-step-prover/blob/9e24972976836edf59be9eb14050437c60f50a6c/README.md
-    20  https://huggingface.co/internlm/internlm2_5-7b/blob/0481d88c24f938d97226eb8556cf1de89ba60772/README.md
-    18  https://huggingface.co/internlm/internlm2_5-1_8b/blob/d5dd991c55b98edda3eda58fedd14eb34244c752/README.md
-    15  https://huggingface.co/internlm/internlm2_5-1_8b-chat/blob/57dcbc5455bf050d27a80f0ebd7808387caa714d/README.md
-    14  https://huggingface.co/internlm/internlm2-base-20b/blob/e8731302f49d87d0ff4bcd3037e227b089d7efed/README.md
-    14  https://huggingface.co/internlm/internlm2-1_8b/blob/d753f1de0510e2551779f30e6a147fdbadb4a6ee/README.md
-    12  https://huggingface.co/internlm/internlm2_5-20b/blob/dc786ab20a7fd882ccef61df28e13a940edca24f/README.md
-     9  https://huggingface.co/internlm/internlm2_5-step-prover-critic/blob/4235e3eca6a0e39870a38f8d77a59c410faa0893/README.md

## Skipped tables/rows (counts)

- 68  SKIP not a benchmark
- 4  SKIP no model axis
- 1  SKIP red-team/ablation table

Most frequent dropped column headers (not recognised as models):

    6	DSP(Isabelle)
    3	Proof Artifact Co-Training
    3	Curriculum Learning
    3	Hypertree Proof Search
    3	Lean-STaR
    1	
    1	Docs (M rows)
    1	Bytes (GB)
    1	Bytes-percent
    1	High Bytes (GB)
    1	High Percentage
    1	Moderate Bytes (GB)
    1	Moderate Percentage
    1	Low Bytes (GB)
    1	Low Percentage
    1	nlayers
    1	ndim
    1	nkv_heads
    1	nq_per_head
    1	Tokens(B)
    1	Ratio(%)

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

Sample: 3 rows: 1 wrong (InternLM2 base README: 'ChatGPT (base)', but ChatGPT is not a base model).

Fixes:

- ' (base)' no longer added to ChatGPT / GPT-3.5 names; the resulting duplicates were merged (7 rows).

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

