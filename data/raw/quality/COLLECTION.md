# Benchmark quality evidence: collection notes

Collected 2026-12-10. Script: `pipeline/collect/quality.py` (+ `quality_curated.py`, `quality_jslit.py`).

```
.venv/bin/python -I pipeline/collect/quality.py          # rebuild from the raw files here (no network)
.venv/bin/python -I pipeline/collect/quality.py --fetch  # re-download the machine-readable sources first
```

## Outputs

| file | rows | what |
|---|---|---|
| `data/meta/benchmark_quality.csv` | 47 benchmarks | label-error rates, human baselines, expert agreement, prompt sensitivity, LLM-judge use, known flaws, vendor saturation claims |
| `data/meta/benchmark_design_rubric.csv` | 67 benchmarks | design facts (private/held-out set, refresh, canary, contamination checks, construct definition, significance reporting, human baseline, judge) + BetterBench scores + Measuring-What-Matters codings |
| `data/raw/quality/derived/mmlu_redux_per_subject.csv` | 57 subjects | MMLU-Redux 2.0 error counts and rates per MMLU subject (computed from the dataset) |
| `data/raw/quality/derived/platinum_dataset_status.csv` | 15 configs | `cleaning_status` counts in the current Platinum HF dataset (cross-check, see "Problems") |

## Column conventions

- Rates are fractions. `label_error_rate` is the share of items an audit found wrong, ambiguous or unanswerable,
  i.e. an estimate of the score ceiling's shortfall. Its definition differs by source, and each row's `notes` says
  which one: MMLU-Redux counts every non-"ok" label (including the "expert" label, as the paper's 6.49% does);
  Platinum counts "bad" (removed) + "mislabeled" questions in a random sample; HLE uses the authors' expert-
  disagreement estimate; SWE-bench Verified is a lower bound (see below).
- Multi-item text fields (`known_flaws`, `prompt_sensitivity_note`) separate items with ` ; `; the matching
  `*_source` column lists one URL per item, separated by ` | `, in the same order. `expert_agreement` and
  `judge_agreement_note` have no source column; their source is in `notes` or is the row's
  `human_baseline_source` / the judge paper named in `notes`.
- `human_baseline` is text: "fraction who", several baselines separated by `;`, because sources report several.
- `llm_judge_used`: 1 if the benchmark's official scoring uses an LLM grader, 0 if it is exact match / execution /
  objective scoring, empty if not checked.
- `saturated_by_vendor_claim`: YYYY-MM of the *earliest* statement we read by a lab or a paper that the benchmark is
  saturated / no longer useful; the quote and URL are in `notes`. SWE-bench Verified's 2026-02 entry is OpenAI's
  "contaminated / no longer measures frontier coding capabilities" statement, not the word "saturated".
- Design rubric flags are 1/0/empty, each with its own `*_source`. Precedence: facts read directly from a paper or
  README (in `quality_curated.DESIGN`) > BetterBench coding > Measuring-What-Matters coding. BetterBench criteria
  scored 0/5/10/15 map to flags as 0 -> 0, >= 10 -> 1, 5 ("partially") -> empty; criteria BetterBench marks
  "not applicable" (it sometimes scores them 15) are left empty. The raw BetterBench criterion scores are kept in
  the `bb_*` columns. Mapping of BetterBench criteria to flags: concept defined -> `construct_defined`;
  "statistical significance or uncertainty quantification reported" -> `stat_significance_reported`; "human
  performance level included" -> `human_baseline_reported`; "input sensitivity addressed" ->
  `input_sensitivity_addressed`; "task to identify if model is trained on benchmark data" ->
  `contamination_checks_documented`; "GUID added or instances encrypted" = 0 -> `canary_string` = 0 (a 15 is not
  turned into canary = 1 because it can also mean encryption).
- Measuring-What-Matters (MWM) mapping: `phenomenon_defined` Yes/No -> `construct_defined`; `metric_statistics`
  containing "Std" or "Tests" -> `stat_significance_reported` = 1, only means/other -> 0 (this matches the paper's
  "uncertainty estimates or statistical tests" category); `results_human_baseline` -> `human_baseline_reported`;
  metric coded "LLM-as-a-Judge" -> `llm_judge` = 1.
- `benchmark_id` slugs follow SCHEMA.md style (`mmlu`, `gpqa_diamond`, `swe_bench_verified`, `hle`, ...). The
  registry merge must map them; variants such as `mmlu_redux`, `simpleqa_verified`, `livebench_2`, `arena_hard_200`
  (the LMSYS-Chat-1M paper's Arena-Hard-200, not Arena-Hard-Auto) are separate ids.

## Sources

Machine-readable (downloaded here, pinned):

| folder | source | revision | licence |
|---|---|---|---|
| `mmlu_redux_2.0/` | HF `edinburgh-dawg/mmlu-redux-2.0` (Gema et al. 2024, arXiv 2406.04127) | 372ea425445d | CC-BY-4.0 |
| `platinum_bench/` | HF `madrylab/platinum-bench` (Vendrow et al. 2025, arXiv 2502.03461) | 51920a33bfb4 | CC-BY-SA-4.0 |
| `gsm8k_platinum/` | HF `madrylab/gsm8k-platinum` (gradientscience.org/gsm8k-platinum, 2025-03-06) | e762492455a1 | MIT |
| `construct_validity_review/` | GitHub `am-bean/benchmark_review` `data/clean_codebook.csv` (Bean et al. 2025, "Measuring what Matters", arXiv 2511.04703; also on HF `ambean/construct-validity-review`, CC-BY-SA-4.0) | ac85a25b618b | CC-BY-SA-4.0 per the HF copy; GitHub repo has no licence file |
| `betterbench/database.html` | https://betterbench.stanford.edu/database.html (Reuel et al. 2024). The per-benchmark scores are a JS literal in the page; parsed without executing JS by `quality_jslit.py`. robots.txt returns 404 (no restrictions). | live page, fetched 2026-12-10 | none stated |
| `openllm_v2_blog/index.html` | HF space `open-llm-leaderboard/blog` (post dated 2024-06-26), kept for provenance of the saturation quotes | 55b3c1ec0718 | none stated |

Hand-read literature (values typed into `quality_curated.py`, each with its URL; the `evidence` strings and
`notes` hold the exact wording). Read 2026-12-10 via arXiv abstract/HTML pages, PDFs (text extracted locally
with pypdf from a scratch install, not added to the venv), blog posts and GitHub READMEs pinned to commits:

- MMLU-Redux / "Are we done with MMLU?" (2406.04127): 6.49% overall; per-subject from the dataset.
- MMLU paper (2009.03300, PDF p.3): MTurk 34.5%, estimated expert 89.8%.
- MMLU-Pro (2406.01574): prompt sensitivity 4-5% (MMLU) vs 2% (MMLU-Pro) over 24 prompts.
- "When Benchmarks are Targets" (2402.01781): MMLU rankings shift up to 8 positions.
- GPQA (2311.12022v1 HTML): Table 2 expert / non-expert accuracy per set; 74% objectivity; canary; 18-question
  unreleased held-out set.
- Platinum benchmarks (2502.03461v1 HTML): Table 2 (bad / mislabeled per benchmark) and Table 4 (share of model
  errors caused by label errors). Verified against the raw HTML table, not only a summary.
- GSM8K-Platinum blog: 110 removed + 10 relabeled of 1,319 (dataset row count 1,209 agrees).
- GSM-Symbolic (2410.05229), GSM1k (2405.00332): prompt/number sensitivity and contamination gaps.
- EvalPlus (2305.01210 HTML): 18 defects (11%) in HumanEval ground truths; pass@k drops 19.3-28.9%.
- OpenAI SWE-bench Verified post (2024-08-13): 1,699 annotated, 68.3% filtered (38.3% underspecified, 61.1% unfair
  tests). OpenAI "Why we no longer evaluate SWE-bench Verified" (2026-02-23): 59.4% of 138 audited problems
  flawed. OpenAI "Separating signal from noise in coding evaluations" (2026-07-08): ~30% of SWE-bench Pro broken.
- SWE-bench+ (2410.06992), SWE-Bench Illusion (2506.12286), On Randomness in Agentic Evals (2602.07150).
- Agentic Benchmark Checklist (ABC, 2507.02825v5 HTML): per-benchmark findings for tau-bench, WebArena, OSWorld,
  KernelBench, SWE-Lancer, SWE-bench (Verified/Lite), CVE-Bench.
- HLE: v1 abstract (2501.14249v1), v8 HTML (App. B.3 expert disagreement 15.4% public set; ~18% bio/chem/health
  subset; o3-mini judge); README canary; FutureHouse audit (2025-07-23): 29 +/- 3.7% of 321 bio/chem questions.
- TruthfulQA paper (2109.07958, PDF p.3/p.8: GPT-judge 90-96%); TurnTrout "Gaming TruthfulQA" (2025-01-16: 79.6%);
  TruthfulQA authors' binary-MC post (2025-01-15); README canary.
- HellaSwag paper abstract (>95% human); Surge AI audit (107/300); "What the HellaSwag?" (2504.07825: 68%
  predictions unchanged without the question).
- WinoGrande abstract (94.0% human); MATH paper (2103.03874, PDF p.2/p.5: 40% / 90% humans);
  ARC-AGI-2 paper (2505.11831 HTML); BigCodeBench abstract (97% human).
- SimpleQA (2411.04368 HTML: ~3% estimated error, 2 grader disagreements in 300); SimpleQA Verified
  (2509.07968v1 HTML: filtering counts; TriviaQA/NQ/TruthfulQA "have become saturated").
- MT-Bench (2306.05685), length-controlled AlpacaEval (2404.04475), Arena-Hard (2406.11939): judge agreement.
- LiveBench paper (2406.19314) and README (2026-12-01, LiveBench 2.0 private task sets); LiveCodeBench paper and
  README; FrontierMath abstract (2411.04872); BIG-Bench Extra Hard (2502.19187); IFBench (2507.02833).
- OpenAI simple-evals README: footnote "We believe these evals are saturated for our newer models" on MGSM and DROP,
  added in commit fb3f1ef on 2024-09-11 (found with `git log -S`).
- Hugging Face Open LLM Leaderboard v2 post (2024-06-26): saturation of HellaSwag, MMLU, ARC; GSM8K/TruthfulQA
  contamination; MMLU noise.

## Re-runnability

- `quality.py` without `--fetch` is fully offline and deterministic given the raw files.
- `--fetch`: GitHub raw files and the BetterBench page download fine. Hugging Face rate-limited this machine's IP
  (HTTP 429, "create a HF account") repeatedly on 2026-12-10, apparently because other collectors were downloading
  at the same time; the fetch waits and retries (up to ~6 tries), but a weekly job may need to run when HF is quiet
  or with an `HF_TOKEN` in the environment (huggingface_hub picks it up; none is used here).
- The literature facts in `quality_curated.py` are static: a weekly run does not discover new audits. New audits
  have to be read and added by hand.

## Problems and caveats (read before using)

1. **Label-error rates are not comparable across rows.** They come from different audit protocols (expert re-
   annotation, model-assisted flagging plus human review, vendor crowd audits, agent-based literature checks) and
   different samples (Platinum and Surge audit random subsets of 109-600 items; MMLU-Redux 100 per subject;
   GSM8K-Platinum the full test set). Treat them as rough ceilings, not exact.
2. **SWE-bench Verified `label_error_rate` 0.164 is a lower bound** I computed as 82/500 (59.4% of the 138 audited
   problems = 82; OpenAI audited only problems o3 failed to solve reliably). The real share of flawed tasks is
   higher by an unknown amount. The original SWE-bench row has no rate on purpose: OpenAI's 68.3% filtered share
   includes underspecified tasks that are still solvable, so it is not a ceiling.
3. **HLE's 0.154 is expert disagreement, not confirmed errors.** FutureHouse's 29% (bio/chem only) is contested
   (HLE team: ~18% on a bio/chem/health subset); both are in `known_flaws`.
4. **HellaSwag 0.357 is a vendor (Surge AI) blog audit** of 300 validation rows; the page carries two dates
   (2022-12-04 and 2026-10-21) and no per-category counts.
5. **Platinum paper vs current HF dataset disagree.** Paper Table 2 (v1) gives e.g. GSM8K 26 bad + 1 mislabeled;
   the HF dataset @ 51920a3 has 32 `rejected` + 1 `revised` (SVAMP 35 rejected vs 27 bad; HotpotQA 69 vs 66;
   SQuAD 89 vs 86). The dataset was revised after the paper. `benchmark_quality.csv` uses the paper's Table 2;
   the dataset counts are in `derived/platinum_dataset_status.csv`. The paper's text says "5% of GSM8K" while its
   Table 2 gives 9% for the GSM8K subset; for GSM8K the CSV uses the full-test-set GSM8K-Platinum figure
   (120/1,319 = 0.091) instead.
6. **BetterBench** lists 23 benchmarks on the live database, while the paper says 24 were assessed; I did not find
   the 24th. One internal inconsistency: MMLU `designScore` 7.1 vs `breakdown.design` 6.8 (noted in the rubric's
   `notes`). Non-LLM benchmarks (ALE, Procgen, MedMNIST v2, PDEBench, RL Unplugged, FinRL-Meta, Wordcraft,
   SafeBench) are kept because they are in BetterBench, but they will not match any score data.
7. **Measuring-What-Matters** covers 445 peer-reviewed benchmark papers (2018-2024 venues) and very few of the
   frontier benchmarks we score: of those in our score files only TruthfulQA, MMLU-Pro, MT-Bench, GAIA, OSWorld,
   WebArena, AgentBench, SciCode, MathVista, OlympiadBench, TheoremQA, LongBench, MuSR, MGSM, InfiniteBench and a
   few others are coded. GPQA, SWE-bench, MMLU, GSM8K, HumanEval, MATH, HLE, IFEval, LiveCodeBench, etc. are not in it.
   The codings are one reviewer's judgement per paper (a second row, where present, is dropped and noted).
8. **Gaps** (searched or considered, nothing recorded because I did not read a number): GPQA Diamond label-error
   rate (only the 74% objectivity estimate for the extended set); BIRD's ground-truth error share (the ABC paper's
   appendix mentions 11.65% in a "modified example" whose provenance I could not confirm); MBPP errors; a canary
   for HumanEval/MMLU/GSM8K (not in their READMEs; only BetterBench's GUID=0 coding is recorded); held-out sets for
   FrontierMath (the Epoch page I read does not describe the holdout); judge-human agreement for HLE's o3-mini
   grader; per-benchmark ABC checklist totals (the paper gives per-item marks only; GAIA/OSWorld/KernelBench reports
   were read but not converted to numbers); Cybench and MLE-bench findings (not in the part of ABC I could read);
   OSWorld-Verified and terminal-bench audits (not fetched).
9. "Measuring what matters" aggregate statistics (e.g. only 16.0% of 445 papers use uncertainty estimates or tests)
   are in `docs/literature.md`; they are not per benchmark and are not in these CSVs.
