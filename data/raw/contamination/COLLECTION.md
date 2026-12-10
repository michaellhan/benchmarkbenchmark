# Contamination evidence (`data/meta/contamination_evidence.csv`)

Fetched 2026-12-10. Scripts:

- `pipeline/collect/contamination_fetch.py` downloads the sources into this folder (skips files already present;
  `--force` refetches, `--extra-only` fetches only the non-arXiv files). arXiv robots.txt allows `/html` and `/abs`
  with Crawl-delay 15 and disallows `/e-print`, so papers are fetched as arXiv HTML (or ar5iv HTML for pre-2024
  papers), one request every 16 s.
- `pipeline/collect/contamination.py` (offline) parses the saved files into the CSV. The table extractor is
  `pipeline/collect/contamination_tables.py` (stdlib only; `python -I contamination_tables.py file.html [filter]`
  dumps every table with its caption, which is handy for checking a number).

Re-running weekly: both scripts re-run cleanly. The paper tables do not change. The live parts are ARC Prize
(`arcagi/*.json`), the SEAL SWE-Bench Pro page (`seal/swe_bench_pro.html`; refetch with `--force` to pick up new
entries) and the rows built from other collectors' normalized files (`data/normalized/matharena.csv`,
`helm_reasoning.csv`, `vendor_*.csv`), which refresh whenever those collectors re-run. The SEAL page embeds its
data in Next.js flight JSON, so a site redesign could break that parser. The CONDA CSV is on a Hugging Face Space
that rate-limited this IP (HTTP 429) on every try today.

## Files here

- `html/<key>_<arxiv id>.html`: the paper renderings (≈17 MB in total).
- `evoeval/data.json`, `evoeval/leaderboard.html`: EvoEval leaderboard data (https://evo-eval.github.io/).
- `seal/swe_bench_pro.html`: https://labs.scale.com/leaderboard/swe_bench_pro (Public and Private tabs embedded).
- `arcagi/evaluations.json`, `arcagi/models.json`: https://arcprize.org/media/data/ (the same files the
  `arcagi` collector uses, fetched again here so this file has its own copy).
- `fetch.log`: HTTP status of each paper download.

## Conventions in the CSV

- Columns as in docs/SCHEMA.md. Values are fractions. `gap = value_original - value_clean`, so a positive gap means
  the possibly contaminated version (public, older or original wording) scores higher.
- Each row's `notes` names the exact table, figure or sentence it came from, plus extra numbers (z-scores,
  p-values, dirty-subset scores, overlap rates).
- Rows that give only an overlap rate or a probe score (GPT-4 Table 11 overlap-only rows, TS-Guessing, SWE-bench
  Illusion verbatim match) put the probe score or full-set score in `value_original` and leave `value_clean` and
  `gap` empty. `notes` begins with `metric=` and gives `overlap_frac=` where there is one.
- Llama 3 Table 15 gives only Meta's estimated performance gain, so those rows have only `gap` filled.
- GPT-4 exam rows (Table 9) keep the exam's own scale where it is not a fraction (LSAT 120-180, SAT/GRE scaled
  scores, AP grades). Their notes say `units=... (raw scale, not a fraction)`, so filter on that text before
  treating `value_*` as fractions. Exams with raw points (AMC, USABO, USNCO, Leetcode, Bar) are converted to
  fractions of points.
- `benchmark_id` uses the registry slugs where they exist (gsm8k, mmlu, mmlu_cf, humaneval, math, aime_2024,
  aime_2025, hmmt_feb_2025, arc_agi_1/2, swe_bench, swe_bench_lite, swe_bench_verified, swe_bench_pro, ...). New
  slugs were made for things the registry lacks (putnam_axiom, the GPT-4 exams such as lsat and ap_*, the GPT-3
  tasks such as race_h, anli_r1 and wsc_superglue).
- Model names are as the source writes them. EvoEval rows also carry the paper's API or HF model id from Table 5.

## Evidence by benchmark (what it says)

Total: 2010 rows, 726 distinct model strings, 83 benchmark ids. By type: private_public_gap 827, other 509
(ConStat estimates and SWE-bench+ audits), rewrite_gap 264, dev_reported_overlap 165, post_cutoff_gap 142,
memorization_probe 103.

- **GSM8K**: the most heavily studied.
  - GSM1k (Zhang et al. 2024, App. Tables 1-2; 63 models × 2 prompts): GSM8k minus GSM1k is +0.018 on average and
    positive for 78% of rows. The largest gaps (up to +0.08) are mid-size open models (Yi-6B-Chat,
    math-shepherd, Xwin-Math, Phi-2, Llama-3-8B). Frontier API models (GPT-4/4o, Claude 3, Gemini 1.5) show
    about 0.
  - GSM-Symbolic (Mirzadeh et al. 2024, App. Table 1; 25 models): GSM8K-100 minus Symbolic averages +0.05.
    It is near 0 for GPT-4o and o1-mini (o1-preview +0.03), and largest for Gemma-7b (+0.24), Phi-2 and Mistral-7b-instruct-v0.1
    (~+0.12).
  - ConStat (Dekoninck et al. 2024, App. Tables 8-23) finds the largest benchmark-specific effects on GSM8k
    (Phi-2 +0.39, InternLM-2-Math-7b +0.39, StableLM-2-Zephyr-3b +0.49; p<1%).
  - Xu et al. 2024 (App. Table 9): test-set 5-gram accuracy is above paraphrased references for 30 of 31 models.
    Very large train-side deltas (Qwen, InternLM2, Aquila2) point to training on the GSM8K train split.
  - Overlap reports: GPT-4 ~1% overlap (Table 11), Llama 3 41% flagged but estimated gain ≤0.013 (Table 15).
- **MATH**: Xu et al. (App. Table 11, 5-gram probe) shows a positive test-minus-paraphrase gap for all 31 models.
  MATH-Perturb (Huang et al. 2025, Table 1) gives Original minus Simple-perturbation ≈ +0.025 on average. The
  same table shows big train-split vs test-split gaps for MATH-tuned models (MetaMath-13B 0.32 vs 0.05).
  Llama 3 estimated gain ≈0.
- **MMLU**: MMLU-CF (Zhao et al. 2024, Table 1). MMLU minus MMLU-CF test is +0.11 on average, but MMLU-CF is
  harder by construction, so that is an upper bound on contamination. MMLU-CF's own open validation vs closed
  test gap is ≈0 (88 rows, mean −0.003), which is the clean private-vs-public check. Other MMLU evidence:
  - Llama 2 (Table 51): the dirty subset scores much higher (MMLU-Overall 70B: 78.2 dirty vs 68.0 clean).
  - TS-Guessing (Deng et al. 2023, Table 3): GPT-4 and ChatGPT reproduce a masked wrong MMLU option 57% and 52% of
    the time.
  - GPT-4 overlap ~0.6%. ConStat MMLU effects are ≈0.
- **HellaSwag**: Llama 3 85% flagged with an estimated +0.15 gain (Table 15). Llama 2 dirty-subset scores are
  ~+0.1 above the mean. GPT-3 and PaLM clean-subset deltas are ≈0. ConStat finds significant sample-specific
  effects for Llama-3-70b, Mistral-7b-v0.1 and Llama-2-Instruct-70b (~+0.03).
- **HumanEval**: EvoEval (51 models): Verbose −0.006 and Concise −0.014 on average. Semantics-preserving rewrites
  barely move scores, while Subtle (small semantic change) drops 0.036. GPT-4 report: 25% overlap, 67.0 → 65.58
  on the clean subset.
- **AIME / HMMT**:
  - AIME 2024 vs AIME 2025 in the same table (HELM Reasoning + 9 vendor/model-card sources, 120 pairs): 2024
    scores are higher in 87% of pairs (mean +0.067). Year difficulty differs, and the gap is only
    contamination-attributable for models trained before Feb 2025.
  - MathArena AIME 2025 vs 2026 for models released between the two: ≈0 (n=7). HMMT Feb 2025 vs 2026: +0.08
    (n=8).
  - The MathArena paper's AIME 2024 comparison (Figure 4: many models 10-20 points above the human-difficulty
    line, QwQ-32B-Preview ~40) is a figure only; no per-model numbers were transcribed.
- **ARC-AGI** (ARC Prize leaderboard JSON): public-eval minus semi-private is +0.057 for ARC-AGI-1 (289 entries,
  positive for 93%) and +0.015 for ARC-AGI-2 (310). Set difficulty is not guaranteed equal.
- **SWE-bench family**:
  - SWE-bench+ (Aleithan et al. 2024): 32.67% of SWE-Agent+GPT-4's passes were solution leaks. Its resolved rate
    falls 12.47% → 3.97% after the audit and to 0.55% on post-cutoff issues (SWE-bench+). Lite falls 18% → 9.33%
    and Verified 22.4% → 10.0%.
  - SWE-bench Illusion (Liang et al. 2025): verbatim-completion rates on Verified of 11.7-31.6% per model
    (Table 3). Context-free buggy-file-path accuracy is up to 76% on Verified vs ≤53% outside SWE-bench.
  - SWE-Bench Pro: the public set beats the private commercial set for every pair (14 pairs from the paper's
    Tables 5/2 plus the SEAL leaderboard; mean +0.095).
- **Putnam-AXIOM** (Table 2, 21 models): Original minus functional Variation is +0.045 on average (o1-preview 0.51
  → 0.43, GPT-4o 0.30 → 0.22).
- **GPT-3** (Table C.1, 36 tasks) and **PaLM** (Table 18, 10 tasks × 2 sizes): clean-subset vs full-set
  differences are mostly within ±0.02. The exceptions are on small clean subsets (QuAC, 38 clean items) or DROP
  (GPT-3: 36.5 all vs 29.5 clean).
- **GPT-4 exams** (Table 9): removing contaminated questions changes scores little and not in one direction
  (LSAT goes up on the clean subset, SAT Math down 10 points).

## Left out and why

- LiveCodeBench pre/post-cutoff: the `livecodebench` collector already wrote `data/meta/contamination_evidence_lcb.csv`
  from the site JSON. I did not duplicate or merge it (it is outside my assigned paths).
- CONDA / LM Contamination Index (Sainz et al. 2024, arXiv 2407.21530): the per-(dataset, model/corpus) percentages
  are in `contamination_report.csv` on the HF Space `CONDA-Workshop/Data-Contamination-Database` (pinned commit in
  the fetch script). Hugging Face returned 429 (anonymous rate limit) on every attempt. The paper's Tables 1-2 only
  list which sets are contaminated, with no percentages, so nothing was added. `conda()` in the builder is a stub
  that logs this. Next step: fetch the CSV when HF allows and add a parser.
- MathArena AIME 2024 per-model scores: not on the site or in its HF datasets (no `aime_2024_outputs`). The paper
  shows them only in Figure 4.
- Functional MATH (Srivastava et al. 2024, arXiv 2402.19450) and Time-Travel / guided-instruction detection
  (Golchin & Surdeanu 2023, arXiv 2308.08493): downloaded, but the reasoning-gap numbers are figures only. The
  time-travel tables are binary flags on datasets outside our scope (IMDB, AG News, ...).
- GPT-3 Table C.1 BLEU (translation) rows: skipped, since the metric is not on our fraction scale.
- SWE-bench Illusion per-model file-path accuracies: in figures only. Only the paper's stated maxima were used.
- GSM1k: the paper also has log-likelihood memorization plots (figures only).
- Gemini 1.0/1.5 contamination sections and PaLM 2: no per-benchmark clean-vs-dirty tables were found, so nothing
  was transcribed. "HumanEval-T" and an "MMLU-Pro vs paraphrase" study were not located. Benchmark Inflation /
  ConStat-style results beyond the papers above were not searched for.
- SEAL "Gemini 3 Pro" private entry (dated 2025-09-19, before the model existed): not paired with the public run.

## Caveats

- Rewrite and next-year comparisons confound contamination with difficulty shifts. MMLU-CF, EvoEval-Subtle,
  MATH-P and new competition years are not difficulty-matched, and notes flag this. The cleanest difficulty-matched
  checks are GSM1k (built to match GSM8k), the MMLU-CF validation/test split, EvoEval Verbose/Concise and
  GSM-Symbolic.
- ConStat rows (`evidence_type=other`) are model-based estimates: `value_clean` = observed score minus the
  estimated effect. Notes give each row's p-value. Most rows are not significant; filter on p.
- The GSM-Symbolic Table 1 as rendered prints identical values for several base/instruct pairs (e.g. Gemma2b vs
  Gemma2b-it). It was kept as printed.
- MMLU-CF Table 1's printed delta column sometimes disagrees in sign with test − validation (e.g. Mixtral-8x7B).
  value_original/value_clean are the printed scores, and the printed delta is in notes.
- SWE-bench+ "clean" values also exclude patches flagged for weak tests, so they are not pure contamination.
- AIME 2024/2025 pairs come from other collectors' normalized vendor/HELM files. `source_url` is the AIME 2025
  number's URL and notes give the AIME 2024 URL (identical for vendor tables, since both come from one table).
