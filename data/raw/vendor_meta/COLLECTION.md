# vendor_meta: benchmark numbers reported by Meta

Output: `data/normalized/vendor_meta.csv` (2,050 rows). Of these, 1,377 have `vendor_reported=1` (Meta's own
models: LLaMA, Llama 2/3/3.1/3.2/3.3/4 and OPT). The other 673 are competitor numbers that Meta printed, with
`vendor_reported=0` and the note "reported by Meta about competitor". Model metadata is in
`data/meta/models_vendor_goog_meta_xai.csv`.

All pages were fetched on 2026-12-10 (UTC); see `pages/fetch_log.csv`. No logins, keys or CAPTCHAs.

## Sources

| Source | Rows | Notes |
|---|---|---|
| `meta-llama/llama-models` model cards on GitHub: llama2, llama3, llama3_1, llama3_2 (text and vision), llama3_3, llama4 `MODEL_CARD.md` | 625 | Markdown/HTML tables. Fetched from raw.githubusercontent.com and cited by the github.com/.../blob/main/... URL. |
| LLaMA paper, arXiv 2302.13971 (ar5iv HTML) | 287 | Tables 3-10 and 14 (common sense, NQ, TriviaQA, reading comprehension, math, code, MMLU incl. subject groups, instruction tuning, TruthfulQA) |
| Llama 2 paper, arXiv 2307.09288 (ar5iv HTML) | 664 | Tables 3, 4, 11, 14 and appendix Tables 19-25 (MMLU groups, standard benchmarks, code, QA, reading comprehension, AGIEval, math) |
| The Llama 3 Herd of Models, arXiv 2407.21783v3 (arxiv.org HTML) | 474 | Table 2 (overview), pre-trained benchmark tables with 95% CIs, post-trained tables, MGSM, long-context, tool use, vision (image and video) |

Also fetched but not parsed: the older `meta-llama/llama` and `meta-llama/llama3` repo cards. They duplicate the
llama-models cards.

## Not covered

* **Llama 4 Behemoth and later Meta models (the "Muse" family: Spark, Glimmer, Wonder).** No machine-readable
  primary page with benchmark tables could be fetched: ai.meta.com returned HTTP 400 to scripted requests, and
  Hugging Face model pages returned 429. Nothing was filled in for these models.
* Llama 3.2 "Needle in Haystack" cells that print only "1" (2 cells), and the two Llama 4 card cells that read
  "Context window is 128K" instead of a score. Both are listed in `parse_log.txt`.

## Conventions

* Percentages become fractions. ToxiGen (percent of toxic generations, lower is better) is kept raw with
  `scale=other`. chrF for MTOB (0-100) is divided by 100, as noted.
* Metric labels from the cards (`acc_char`, `macro_avg/acc`, `em`, `em_maj1@1`, `final_em`, `micro_avg/rougeL`,
  `Avg(Prompt/Instruction acc Loose/Strict)`, ...) are mapped to schema metrics (`accuracy`, `exact_match`,
  `f1`, `rouge_l`, `anls`, `chrf`). The card's own label is kept in notes ("metric in source: ...").
* Shots, CoT and similar qualifiers go into `setting`. Card tables with separate pre-trained and
  instruction-tuned sections get a " (base)" or " (instruct)" suffix on the model name, noted per row. In the
  Llama 3 Herd paper, "pre-trained model" or "post-trained model" is added to `setting`, because both kinds
  appear under the same name.
* `±` in the Herd paper is a 95% CI: `stderr = CI / 1.96`.
* `eval_date` is the release date stated on each card (Llama 2 2023-07-18, Llama 3 2024-04-18, 3.1 2024-07-23,
  3.2 2024-09-25, 3.3 2024-12-06, 4 2025-04-05), or the arXiv v1 date for papers (2023-02-27, 2023-07-18,
  2024-07-23).

## Known problems and judgement calls

* **"Llama 3" in the Herd paper means Llama 3.1.** The tables print "Llama 3 8B/70B/405B", but the paper states
  the results are for the Llama 3.1 models. Names are kept as printed, and every Herd row says so in notes. In
  the metadata file these names carry the 3.1 release date.
* The same models appear under different names in different documents: "LLaMA 7B" (LLaMA paper), "Llama 1 7B"
  (Llama 2 paper), "Llama 1 7B (base)" (Llama 2 card), and "Llama2 7B (base)" (Llama 3 card). Names were not
  merged.
* Llama 2 paper Table 4 renders three benchmark labels outside the table (MMLU, Natural Questions, GSM8K). They
  are restored by row position, and the "(N-shot)" suffix is moved to `setting`.
* Llama 2 card Table 3 values are category averages ("Code", "Commonsense Reasoning", "World Knowledge", ...).
  Notes give the paper's definition of each average.
* Llama 3.2 "Vanilla PTQ" rows are comparison-only models that Meta never released (card footnote, noted per
  row).
* LLaMA paper Table 10 repeats some base-model MMLU numbers from other sources, for example PaLM 62B = 55.1
  where Table 9 says 53.7. Its rows carry the setting "instruction-finetuning comparison table".
* Many competitor numbers in the papers are cited from other papers. Footnote marks are kept in notes.

## Terms

Benchmark numbers are facts reported by Meta. The model cards are part of the meta-llama GitHub repositories,
under the Llama community licences. arXiv papers are distributed under arXiv's licence. Only numbers and short
labels are redistributed; `pages/` is a local cache.

## Re-running

```
.venv/bin/python -I pipeline/collect/vendor_gmx_fetch.py meta
.venv/bin/python -I pipeline/collect/vendor_meta.py          # also runs vendor_meta_papers.py
.venv/bin/python -I pipeline/collect/vendor_gmx_models.py    # after all three vendor collectors
```

## Verification (independent check, 2026-12-10)

Joint check of `vendor_google`, `vendor_meta` and `vendor_xai` with one sample of 50 rows drawn with
`numpy.random.default_rng(20261210)`, including 17 Meta rows (source pages weighted by the square root of their
row count, one random row per page). Each row's model, benchmark, subset, setting, value, stderr and
`vendor_reported` flag were checked against the table cell at `source_url` (the copy cached in `pages/` on
2026-12-10, column headers read to confirm the attribution). The Llama 3.3 card was also re-fetched live and
matched.

Meta sample: 17 rows, **0 errors (0%)**. Rows checked: Llama 3.1 70B Instruct / API-Bank; Falcon 40B, Llama 1
33B and Llama 2 70B / AGIEval LSAT-LR and LSAT-RC (Llama 2 Table 24); Llama2 7B (base) / MMLU (Llama 3 card);
Llama 4 Maverick (instruct) / DocVQA test; LLaMA 7B / GSM8k without maj1@k (LLaMA Table 7); Llama 3 70B /
HumanEval+ post-trained, including stderr = 6.7 / 1.96 (Herd Table 18); Llama 2 7B (base) / Code group average;
Llama 3.2 11B Vision (base) / VQAv2 val; Llama 3.2 1B bf16 (instruct) / TLDR9+; Llama-3.3 70B Instruct / MBPP
EvalPlus; Llama 1 33B / NaturalQuestions 64-shot (Llama 2 Table 22); GPT-4o / ZeroSCROLLS SQuALITY (Herd Table
21); Chinchilla 70B / HellaSwag (LLaMA Table 3); GPT-4 (0125) / MGSM (Herd Table 2); Llama 3-V 405B / ChartQA
(Herd Table 29).

Fixes: none needed. The combined error rate was 0/50, so no second sample was drawn.
