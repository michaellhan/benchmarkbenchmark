# vendor_ai2: vendor-reported benchmark numbers from AI2

Source id `vendor_ai2`. Built by `pipeline/collect/vendor_open_fetch.py`, `vendor_open_parse.py`, `vendor_open_meta.py` (shared with the other open-model vendors). Fetched: 2026-12-10 08:13:25 EST (collection run 2026-12-10).

## What is here

- `data/normalized/vendor_ai2.csv`: 3418 rows, 1508 with vendor_reported=1 (139 distinct AI2 model labels), 331 model labels and 182 benchmark labels in total; eval_date range 2023-11-13 .. 2026-12-02.
- `repos.json`: HF API listing of allenai (1012 repos).
- `pages/`: 150 saved pages (HF READMEs, rendered HF pages, GitHub READMEs, arXiv HTML); 1 kept repos had no README (`*.missing`).
- `parse_log.txt`: every skipped table/row and the dropped column headers.
- Model metadata for this org's open-weight repos is in `data/meta/models_vendor_open.csv`.

## Pages that produced rows

-   622  https://arxiv.org/html/2501.00656
-   394  https://arxiv.org/html/2411.15124
-   252  https://huggingface.co/allenai/Llama-3.1-Tulu-3-70B-SFT/blob/f8ef34145946e0ea66e820cad8ad11356ed3fb4f/README.md
-   170  https://huggingface.co/allenai/Olmo-3-32B-Think-DPO/blob/97604023f2602a7dfe6d31b1fc229985e0002022/README.md
-   160  https://huggingface.co/allenai/OLMo-2-1124-13B-Instruct-preview/blob/76aeaf0a2fa7cd789ab577653a1540af1a7fda4c/README.md
-   154  https://huggingface.co/allenai/Olmo-3-7B-Instruct-SFT/blob/e1452fc572d51966ff4aaeb25118b891eb93e549/README.md
-   153  https://huggingface.co/allenai/Olmo-3-7B-Think-SFT/blob/6ff857587e040d6d523a3d5f3a56e918f5401d66/README.md
-   137  https://huggingface.co/allenai/Olmo-3.1-32B-Instruct-DPO/blob/fc84a4f699916fcf585aa54371f47897fa934d5c/README.md
-   130  https://huggingface.co/allenai/OLMo-2-1124-7B/blob/7df9a82518afdecae4e8c026b27adccc8c1f0032/README.md
-   110  https://huggingface.co/allenai/OLMo-2-0325-32B-DPO/blob/2c8ee0bce3f5af06c7c5be2aed89aa430ceb2a08/README.md
-   106  https://huggingface.co/allenai/OLMo-7B/blob/0f605aa2bf7f9585bcedfa9b419326f15b453ddd/README.md
-    91  https://huggingface.co/allenai/OLMo-7B-0424/blob/e355fc27a90971676462d358c22619cfd68f9504/README.md
-    84  https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B/blob/666943798adbde0b1aff34626007e26986a3c107/README.md
-    78  https://huggingface.co/allenai/OLMoE-1B-7B-0924/blob/6d84c48581ece794365f2b8e9cfb043c68ade9c5/README.md
-    74  https://huggingface.co/allenai/OLMo-2-0425-1B/blob/a1847dff35000b4271fa70afc5db10fd29fedbdf/README.md
-    66  https://huggingface.co/allenai/Olmo-3-1025-7B/blob/a81bae42db3975be1671e27b9c9a56da1a9f980f/README.md
-    62  https://huggingface.co/allenai/Molmo3-4B/blob/652d8f8166420a34bab1cde0a841290eb1c43f4d/README.md
-    60  https://huggingface.co/allenai/OLMoE-1B-7B-0125-DPO/blob/0f2e2e1bd78f146685c346ac0f797ae146ffa8f9/README.md
-    60  https://huggingface.co/allenai/Olmo-3-1125-32B/blob/c2b61dae89a1ad10e4ad5653d0e46b590902607b/README.md
-    56  https://huggingface.co/allenai/OLMo-2-1124-13B-DPO/blob/97a7f33fc8b419808db4ff92795244021e5cf5c2/README.md
-    51  https://arxiv.org/html/2402.00838
-    44  https://huggingface.co/allenai/MolmoE-1B-0924/blob/69e3445d130507eadaa9123e3c411ce17aeb8afa/README.md
-    44  https://huggingface.co/allenai/OLMo-2-0425-1B-SFT/blob/0d85a3d037876ce6ac7d4311d994400fc66ac27f/README.md
-    40  https://huggingface.co/allenai/OLMo-2-0325-32B/blob/cc9d3cf9c7230b86ee6b84607b37db1c01e3f1ed/README.md
-    36  https://huggingface.co/allenai/DR-Tulu2-4B/blob/bde87918a2252548660c1ed7cdb46bc87fc341d9/README.md
-    30  https://huggingface.co/allenai/OLMo-7B-Instruct/blob/5e3ff29c568c175562a78d726c1bd027a0bc6166/README.md
-    30  https://huggingface.co/allenai/OLMoE-1B-7B-0924-Instruct/blob/7f1c97f440f06ce36705e4f2b843edb5925f4498/README.md
-    24  https://huggingface.co/allenai/Molmo2-VideoPoint-4B/blob/7deb981c9a8ac97ef3d18fa72f894cfc33b64030/README.md
-    17  https://huggingface.co/allenai/Olmo-3.1-32B-Think/blob/97ade57a9cc55ed48bcd76be4b7a3b6fee61b80d/README.md
-    16  https://huggingface.co/allenai/Molmo2-4B/blob/042abfa7a38879a376cec03d949eff0aefaa0600/README.md
-    14  https://huggingface.co/allenai/Llama-3.1-Tulu-3.1-8B/blob/46239c2d07db76b412e1f1b0b4542f65b81fe01f/README.md
-    12  https://huggingface.co/allenai/tulu-2-13b/blob/9c8375d9f28252b499f0f14fd1e76dcbf763f9d1/README.md
-    12  https://huggingface.co/allenai/OLMoE-1B-7B-0125/blob/9b0c1aa87e34a20052389dce1f0cf01da783f654/README.md
-    12  https://huggingface.co/allenai/Molmo3-8B/blob/b00d957bc9516a4483c7ee83d63718c25a53c108/README.md
-     6  https://huggingface.co/allenai/Olmo-Hybrid-7B/blob/4f1cc566f9fdf3ce68da2ab6a788a83d89896dcf/README.md
-     4  https://huggingface.co/allenai/Molmo-72B-0924/blob/ab586dd9640de059566975b8e5bcd0c6fdc73956/README.md
-     2  https://huggingface.co/allenai/Molmo-7B-D-0924/blob/cab33fb7f1a40091911f81165f8481920621948f/README.md
-     2  https://huggingface.co/allenai/Molmo-7B-O-0924/blob/7a8c4bf80c839c243a6908c6ebbb0f1ee576d7ca/README.md
-     2  https://huggingface.co/allenai/Molmo2-8B/blob/e28fa28597e5ec5e0cca2201dd8ab33d48bc4a1b/README.md
-     1  https://huggingface.co/allenai/Molmo2-O-7B/blob/784410650d12be9bc086118fdefa32d2c3bced86/README.md

## Skipped tables/rows (counts)

- 104  SKIP not a benchmark
- 51  SKIP no model axis
- 4  SKIP no benchmark column
- 1  SKIP red-team/ablation table

Most frequent dropped column headers (not recognised as models):

    15	Batch Size
    14	Hidden Dim.
    14	Heads
    14	Layers
    14	Training steps
    10	Magpie 8B
    10	MAP-Neo-7B-Instruct
    5	Weight Decay
    5	DCLM-7B
    5	BBH
    4	Epochs
    4	+SFT
    4	Intern VL2 8B
    4	Cambrian-1 34B
    4	Cambrian-1 8B
    4	Value
    4	Pretraining
    4	Pretraining & mid-training
    3	random
    3	JetMoE-2B-9B
    3	+DPO
    3	Zamba-2-7B
    3	MAP-Neo-7B
    3	Avg.
    3	BigCodeBench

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

