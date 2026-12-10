# vendor_falcon: vendor-reported benchmark numbers from TII

Source id `vendor_falcon`. Built by `pipeline/collect/vendor_open_fetch.py`, `vendor_open_parse.py`, `vendor_open_meta.py` (shared with the other open-model vendors). Fetched: 2026-12-10 08:25:43 EST (collection run 2026-12-10).

## What is here

- `data/normalized/vendor_falcon.csv`: 4620 rows, 1521 with vendor_reported=1 (51 distinct TII model labels), 142 model labels and 102 benchmark labels in total; eval_date range 2023-04-25 .. 2025-10-29.
- `repos.json`: HF API listing of tiiuae (137 repos).
- `pages/`: 38 saved pages (HF READMEs, rendered HF pages, GitHub READMEs, arXiv HTML); 0 kept repos had no README (`*.missing`).
- `parse_log.txt`: every skipped table/row and the dropped column headers.
- Model metadata for this org's open-weight repos is in `data/meta/models_vendor_open.csv`.

## Pages that produced rows

-  2562  https://arxiv.org/html/2507.22448
-   168  https://huggingface.co/tiiuae/Falcon-H1-34B-Instruct/blob/6e6890e26cba1f58b1e6ee70d654ddf054f9fce8/README.md
-   168  https://huggingface.co/tiiuae/Falcon-H1-7B-Instruct/blob/41e72f27effbab80cd45b6e884688452253a3686/README.md
-   144  https://huggingface.co/tiiuae/Falcon-H1-0.5B-Instruct/blob/8f2587ca06bff78d8fa1adfccbe8c24d5f86b368/README.md
-   144  https://huggingface.co/tiiuae/Falcon-H1-3B-Instruct/blob/01087ec4c132d7f186908716b3530ea187f062a1/README.md
-   114  https://huggingface.co/tiiuae/Falcon-E-1B-Base/blob/f4001b8b1c26d28a717d79a8ece14901816d92e8/README.md
-   106  https://huggingface.co/tiiuae/Falcon-H1R-7B/blob/a6f74bf181389908efd6970878d7ee2b42f5d417/README.md
-    98  https://huggingface.co/tiiuae/Falcon-H1-7B-Base/blob/c9a4cbb95c01b1ede39f69eda083d03d8903b8f0/README.md
-    96  https://huggingface.co/tiiuae/falcon-mamba-7b/blob/080ad94b3619e2c2d0afa59bafdc6113465b7006/README.md
-    84  https://huggingface.co/tiiuae/Falcon-H1-0.5B-Base/blob/59fb76e8c5d3fc7441b062be638e1ba0afd5c687/README.md
-    84  https://huggingface.co/tiiuae/Falcon-H1-34B-Base/blob/db4eb5f380b8a94f2842ba5cc1b49095a244509d/README.md
-    84  https://huggingface.co/tiiuae/Falcon-H1-3B-Base/blob/c096902c69be0eed2e5369d3420a8bb960d293e1/README.md
-    81  https://huggingface.co/tiiuae/Falcon3-10B-Instruct/blob/8799bc6aec0152757221dc6b272d824642db6202/README.md
-    77  https://huggingface.co/tiiuae/Falcon3-3B-Instruct/blob/411bb94318f94f7a5735b77109f456b1e74b42a1/README.md
-    74  https://huggingface.co/tiiuae/Falcon-H1-1.5B-Deep-Instruct/blob/b6648636ddc906688974282de6e7a243395f5423/README.md
-    69  https://huggingface.co/tiiuae/Falcon3-7B-Instruct/blob/1e57a0ecd176c7c139f289c60a74e57f887c3dfb/README.md
-    65  https://huggingface.co/tiiuae/Falcon3-1B-Instruct/blob/28ba2251970a01dd1edc7ba7dad2eb71216ccfdf/README.md
-    52  https://huggingface.co/tiiuae/Falcon3-7B-Base/blob/bf3d7ed586cb22a921520e2d681a9d3d7642cde8/README.md
-    52  https://huggingface.co/tiiuae/Falcon3-10B-Base/blob/34bb99a889fe0426412da3dd2b46e6f64c8fd003/README.md
-    52  https://huggingface.co/tiiuae/Falcon3-1B-Base/blob/cb37ef3559b157b5c9d9226296ba01a5162da1f7/README.md
-    52  https://huggingface.co/tiiuae/Falcon3-3B-Base/blob/092c29e3114ff551bd06b93b85424cdb525d227c/README.md
-    45  https://arxiv.org/html/2311.16867
-    42  https://huggingface.co/tiiuae/Falcon-H1-1.5B-Base/blob/06d7330266253c20784f58b0a846dc09a9d12cee/README.md
-    36  https://huggingface.co/tiiuae/Falcon3-Mamba-7B-Base/blob/89b36f48111b7fa85858189eb5fdd8e9c9d1ed79/README.md
-    31  https://huggingface.co/tiiuae/Falcon3-Mamba-7B-Instruct/blob/79268d5c8e650ec0ec24aad2729bfc906f569580/README.md
-    24  https://huggingface.co/tiiuae/Falcon-H1-1.5B-Instruct/blob/80ebc50d7799a440b96c93bb6686a3924a09b0cb/README.md
-    14  https://huggingface.co/tiiuae/Falcon-H1-1.5B-Deep-Base/blob/e975d35c1283500d7cd844c0cd9e2c58e30a8db8/README.md
-     2  https://huggingface.co/tiiuae/falcon-7b-instruct/blob/8782b5c5d8c9290412416618f36a133653e85285/README.md

## Skipped tables/rows (counts)

- 29  SKIP no model axis
- 11  SKIP not a benchmark
- 1  SKIP red-team/ablation table

Most frequent dropped column headers (not recognised as models):

    13	Value
    4	TRI-ML/mamba-7b-rw
    4	Zyphra/Zamba-7B-v1
    4	Hymba-1.5B-Base
    4	Hymba-1.5B-Instruct
    3	Fraction
    3	#
    2	Fraction of multilingual data
    2	RWKV-v6-Finch-7B
    2	RWKV-v6-Finch-14B
    2	Fertility Score ↓
    2	Bytes per Token ↑
    1	Bai ze
    1	RefinedWeb-English
    1	Context length
    1	Zamba2-7B
    1	Zamba2-7B-instruct
    1	Apriel-1.5-15b-Thinker
    1	The Pile
    1	MT-NLG
    1	Gopher
    1	LaMDA
    1	Chinchilla
    1	Massive web datasets OSCAR-21.09
    1	Massive web datasets OSCAR-22.01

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

Sample: 3 rows: 1 wrong (Falcon series paper Table 16: a pipeline-parallel hyperparameter 'PP' kept as a score).

Fixes:

- Falcon paper (arXiv 2311.16867) Table 16 model-shape/hyperparameter rows deleted (30).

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

