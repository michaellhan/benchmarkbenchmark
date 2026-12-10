# vendor_openai — collection notes

Source id: `vendor_openai`. Output: `data/normalized/vendor_openai.csv` (2773 rows). Model metadata shared with
Anthropic: `data/meta/models_vendor_oa_anth.csv`.

Fetched 2026-12-10 (UTC). No logins, no API keys. openai.com robots.txt allows `/` (it disallows only `/microsoft-for-startups/`). arXiv PDFs are public.

## What is here

| Path | Contents |
|---|---|
| `pages/` | 63 openai.com `/index/<slug>/` pages as served. `pages/fetch_log.csv` holds the URL, HTTP status, bytes, sha256 and fetch time. |
| `pdf/` | arXiv PDFs: GPT-3 (2005.14165v4), InstructGPT (2203.02155v1), GPT-4 technical report (2303.08774v6) and the gpt-oss model card (2508.10925v1). Also the o1 system card (2024-12-05) and the o3-mini system card (Feb 10). |
| `pdf_text/` | pypdf text layer of each PDF (`pipeline/collect/vendor_pdf2txt.py`). |
| `simple-evals_README.md`, `simple-evals_commit.txt` | The openai/simple-evals README at commit 652c89d0ca9df547706735883097e9537d40dc47. Its results table is the source for 214 rows. |

## Scripts (all in `pipeline/collect/`, run with `.venv/bin/python -I`)

| Script | Re-runnable | What it does |
|---|---|---|
| `vendor_fetch.py` | yes (network) | Downloads the pages and PDFs and writes `fetch_log.csv`. |
| `vendor_rsc.py` | library | Parses Next.js RSC payloads into text, table and chart items. openai.com tables and Vega-Lite charts live in the RSC stream, not in plain HTML. |
| `vendor_openai.py` | yes (offline) | Main converter. The `PAGES` dict says, per page, which tables and charts are read, with what setting, and the page date (`publicationDateText`). It parses the simple-evals README, merges `vendor_manual/openai_manual.csv`, and applies `fix_direction` and dedupe. `--page <slug>` prints one page's rows. |
| `vendor_openai_manual.py` | yes (offline) | Hand transcriptions of PDF tables and inline numbers, written to `vendor_manual/openai_manual.csv`. Covers GPT-3 paper tables, GPT-4 report Tables 1–2, the o1 / o3-mini system card tables, the gpt-oss model card (read from `pdf_text/`) and the GPT-4o mini launch-post text. |
| `vendor_common.py` | library | Shared column list, cell parser, org detection and `LOWER_BETTER` direction fix. |
| `vendor_models_meta.py` | yes (offline) | Writes the model metadata CSV (literal values, each with its source URL). |

## Conventions

- `vendor_reported=1` only for OpenAI models. Numbers OpenAI printed for other labs' models are `0`, with notes "reported by OpenAI about competitor".
- Percentages become fractions.
- Lower-is-better rates are set to `scale=other`, with the note "lower is better (fraction of items, 0-1)". This covers hallucination rate, error rate, deception, bypass and similar.
- Elo-type numbers (Codeforces, GDPval-AA) are set to `scale=elo`. Dollar amounts (SWE-Lancer) are set to `scale=other`, `metric=usd_earned`.
- `setting` carries reasoning effort, tools, shots and scaffold as the page labels them.
- Effort-sweep points use `reasoning effort=<level>`.
- `model_raw` keeps the page's spelling, including parentheticals like "(high)" or "(python)". The setting is also split out where it can be.
- `eval_date` is the page or paper publication date.
- Chart rows give the value carried in the chart data and say "plotted value" in notes. Some charts hold rounded values.
- Where a page has a full appendix table, the table is used and duplicate charts are skipped.

## Known source problems (kept as published or left out)

- **GPT-5.4 launch post:** GPT-5.2 Toolathlon appears as 46.3% in table 0 and 45.7% in table 5. Both rows are kept; this is the only duplicate key in the file.
- **GPT-4o system card, Translated ARC-Easy:** the prose says Hausa went 6.1→71.4, but the table puts 6.1 and 71.4 under Amharic. The table is kept as printed.
- **GPT-4o system card, Uhura-Eval:** one cell reads "41..9" (GPT-4, Yoruba). It is skipped and not guessed.
- **GPT-3 paper, PIQA zero-shot:** the table shows 80.5 and the body text says 81.0. The table value is kept, with a note.
- **Page dates:** for `gpt-6-astra` and `introducing-gpt-6-sol-and-luna`, the first date in the page is a later "Update on November 17, 2026" banner. The articles' `publicationDateText` gives 2026-09-03 and 2026-09-22, and those are used.
- **Long-context tables (MRCR v2, Graphwalks):** "OpenAI MRCR …" row labels were first mistaken for model names. `vendor_common.BENCH_NOT_MODEL` fixes this.

## Not collected (and why)

- **InstructGPT:** the paper reports results only as figures. Reading numbers off plots would be estimating, so nothing is collected. The GPT-3 and GPT-3.5 baselines come from tables.
- **Image-only charts:** the o3-mini launch post and hello-gpt-4o are images. Those models are covered by simple-evals and by the GPT-4.1 / GPT-4.5 tables.
- **Charts with no benchmark name in the chart data:** gpt-oss-safeguard, GPT Rosalind, GPT-6 Cyber (charts carry only a metric label; the benchmark is named in the prose), GPT-6.2 Astra/Sol (rate charts with prompt/slot breakdowns), GPT-6 for everyone (latency percentiles), and the GPT-5.6 price-performance chart (Artificial Analysis index vs. cost).
- **Effort/cost scatter charts:**
  - Skipped on the GPT-5.6 and GPT-6 Astra pages, which carry full tables instead.
  - On `introducing-gpt-6-sol-and-luna`, the six effort-sweep charts are read, one row per (model, effort) point. Its AutomationBench 1.0.6 table repeats chart 0, so it is not read separately.
- **ChatGPT agent page:** the SpreadsheetBench table is skipped because its layout does not map cleanly to model columns.
- **Pages fetched but holding no numeric benchmark data:** GPT-5.1 (one token-percentile chart), GPT-5.3 Instant, GPT-6.1 Terra, and improving-gpt-5-6-sol.
- **System cards:** safety and preparedness tables beyond those configured in `PAGES` are not transcribed.

## Verification done

- No empty URLs and no NaN values.
- All `scale=fraction` values are in [0, 1]. Column order matches docs/SCHEMA.md.
- Spot-checked pages against their rendered tables:
  - gpt-4-1, gpt-5-2, gpt-5-4, gpt-5-5 (MRCR / Graphwalks orientation)
  - the o1 and GPT-4o system cards
  - gpt-6-sol-and-luna sweeps (values equal the chart data)

## Verification (independent check, 2026-12-10)

**Sample.** 50 rows drawn with `pipeline/collect/vendor_verify_sample.py` (numpy seed 20261210): 25 from this
file and 25 from vendor_anthropic, stratified by year (2020, 2023, 2024, 2025, 2026 and the undated simple-evals rows),
with distinct benchmarks inside each year. The list is in `pipeline/collect/vendor_manual/verification_sample_2026-12-10.csv`.
Each row's value, model, benchmark and setting were checked against the saved source: the RSC tables and charts
of the openai.com pages, the PDF text layers and the simple-evals README. A second check of 6 rows, one from each
of 6 openai.com pages the sample missed, was also run.

**Result.** All 25 sampled values match their source. 1 of 25 rows was wrong (4%), plus one naming problem:
- simple-evals `Llama 3.1 8b` DROP 0.595: the value is right, but the setting said "simple-evals: zero-shot
  chain-of-thought". Rows in the README's "Other Models (Reported)" block are the developers' own numbers
  (the README prompt column says "unknown"); they were not run with simple-evals.
- o1 launch post `↳ Exploitative sexual content` (o1-preview 0.949): the value is right, but the benchmark name lost its
  parent row.
- In the second check, 1 of 6 rows was wrong: o1-mini "% Compliance on benign edge cases ('not over-refusal')" 0.923 was marked
  lower-is-better (`scale=other`), but compliance is higher-is-better.

The error rate is under 10%, so no second 50-row sample was drawn. The errors were systematic, so they were fixed at
the root in the scripts and the CSV was regenerated. Before the fixes, the scripts reproduced the CSV byte for byte.
The row count is unchanged (2773).
- **simple-evals "Other Models (Reported)" (62 rows):** the setting now reads "as reported by the model's developer
  (not run with simple-evals); prompt unknown". DROP adds "3-shot". For SimpleQA, the README does not say where the
  number came from, and the setting says so.
- **o1 launch post (22 rows):** the results table's bare "Biology / Chemistry / Physics" rows are GPQA Diamond subject
  splits (the pass@1 splits weight back to o1's 77.3). They are now `benchmark_raw=GPQA Diamond`, with
  `subset=Biology|Chemistry|Physics`. The 10 "↳ ..." safety sub-rows now carry the parent benchmark ("% Safe
  completions on harmful prompts Challenging: jailbreaks & edge cases") and the category in `subset`.
  This is done in `vendor_openai.fix_o1_post`.
- **Direction flags (24 rows):** in `vendor_common.LOWER_BETTER`, `ned\b` matched "fraction_of_payout_earned", and
  `over-?refusal` matched "not over-refusal". The SWE-Lancer payout fractions (16 rows), the "% Compliance ... not
  over-refusal" rows (6) and "OpenScore String Quartets (1 - OMR-NED)" (2) were wrongly marked lower-is-better. They are back to
  `scale=fraction`. The regex now uses `\bned\b`, and a `HIGHER_BETTER` override handles these cases.
- Unverifiable rows in the sample: 0.
