# vendor_google: benchmark numbers reported by Google / Google DeepMind

Output: `data/normalized/vendor_google.csv` (2,781 rows; 2,064 with `vendor_reported=1` for Google's own models and
717 with `vendor_reported=0` for competitor numbers that Google printed, each noted "reported by Google about
competitor"). Model metadata for the vendor models is in `data/meta/models_vendor_goog_meta_xai.csv`, shared with
vendor_meta and vendor_xai.

All pages were fetched on 2026-12-10 (UTC). `pages/fetch_log.csv` lists each file with its URL, final URL, HTTP
status, fetch time and size. Fetching needed no logins, keys or CAPTCHAs.

## Sources and what was parsed

| Source | Rows | Notes |
|---|---|---|
| Gemini model cards, `deepmind.google/models/model-cards/<model>/` (3.1 Pro, 3.1 Flash-Lite, 3.5 Flash, 3.5 Flash-Lite, 3.6/3.7/3.8 Flash, Gemini 4 Argon/Carbon/Hydrogen/Neon) | 677 | first (evaluation) table of each card; competitor columns kept with `vendor_reported=0` |
| Wayback Machine captures of `deepmind.google/technologies/gemini/{,pro,flash,flash-lite,ultra,nano}/` and `deepmind.google/models/gemini/{,pro,flash,flash-lite}/` | 852 | 116 monthly captures fetched; 20 distinct captures (2024-01-22 to 2026-01-01) contribute rows after de-duplication |
| Gemma model cards on ai.google.dev (Gemma 1, 2, 3 incl. 270M, 3n, 4, RecurrentGemma) | 585 | benchmark and safety tables |
| `deepmind.google/models/gemma/gemma-4/` and `deepmind.google/models/gemini/` | 34 | current pages |
| PaLM paper, arXiv 2204.02311 (ar5iv HTML) | 71 | Tables 6 (MMLU), 10 (GSM8K), 21 (PaLM vs Chinchilla vs Gopher) |
| PaLM 2 report, arXiv 2305.10403 (ar5iv HTML) | 218 | Tables 2, 3 (TyDi QA), 5, 7, 8 |
| Chinchilla paper, arXiv 2203.15556 (ar5iv HTML) | 160 | Tables 6, 7, 8, 9 and A6 (57 MMLU subjects); also covers Gopher |
| Gemini 1.0 report, arXiv 2312.11805v4 | 184 | Tables 2, 3, 4, 7, 8, 11 |
| `ai.google.dev/gemma/docs/releases` | 0 | used only for Gemma release dates |

Fetched but **not parsed** (left for a later pass; the numbers are real but were not extracted in this run): the
Gopher paper (2112.11446; its headline numbers appear through the Chinchilla and PaLM tables), the Gemini 1.5
report (2403.05530v5), the Gemini 2.5 report (2507.06261v6), the Gemma 1/2/3 technical reports (2403.08295v4,
2408.00118v3, 2503.19786v1), the CodeGemma card and page, and the deepmind.google Gemma 3, 3n and RecurrentGemma
pages, which repeat the model-card numbers. PaLM's 29-benchmark tables (Tables 4 and 40), BIG-bench tables and
the PaLM 2 BIG-Bench Hard per-task table were also skipped.

## Conventions

* Percentages become fractions. Values printed without % in a percent column (FLEURS in the May 2024 captures,
  "6.4") are read as percents; those rows are noted "printed without % sign; read as percent".
* `scale=other` (raw value, explained in notes) for BLEU, BLEURT, chrF, CIDEr, US-dollar results (Vending-Bench
  net worth, metric `usd`) and for lower-is-better metrics: WER (as a fraction) and normalized edit distance
  (OmniDocBench). Elo-style ratings (LMArena / "Arena AI", Codeforces) use `scale=elo`.
* `±` values are treated as 95% confidence intervals: `stderr = CI / 1.96`, noted per row.
* Settings: the shot count, CoT, "no tools", thinking mode, majority voting (Maj1@32, CoT@32) and similar
  qualifiers printed in the header, benchmark cell or value cell go into `setting`.
* Model names are the source's. Where a column header splits the model name over lines, the parts are joined:
  "(Mon YYYY)" version tags (Sept becomes Sep), leading "Experimental" / "Preview" with an optional "(MM-DD)", and
  bare "MM-DD" dates are kept as part of the model name, since they identify different checkpoints. "View 2.5 Pro"
  link text is dropped. Gemma 3n card tables name models only by size; the "Gemma 3n" prefix was added from the
  card title (noted per row).
* `eval_date`:
  * Model cards: the card's release date.
  * Wayback pages: the date of the first capture that shows the table. This is an upper bound on the publication
    date, not the launch date.
  * Papers: the arXiv v1 date (PaLM 2022-04-05, PaLM 2 2023-05-17, Chinchilla 2022-03-29, Gemini 1.0 2023-12-19).
  * Gemini 1.0 launch tables: 2023-12-06.
* Each row's `source_url` is the page where its number can be checked. Wayback rows cite the public
  `https://web.archive.org/web/<timestamp>/<url>` address of the exact capture.

## Known problems and judgement calls

* **Pages overwritten in place.** Google rewrites the deepmind.google Gemini pages at every launch, so the
  Wayback captures are the only record of older tables. Unversioned names such as "Gemini 1.5 Flash" or "Gemini
  2.5 Pro" refer to different checkpoints in different captures. They are kept exactly as printed; use
  `source_url` and `eval_date` to tell them apart.
* **Typos in the source.** One capture labels a cell "Gemini 1.5 Flash (May 2004)". In the Sep 2024 column some
  cells say "Gemini 1.5 Pro (May 2024)" or "Gemini 1.5 Pro". Values are attributed to the column they sit in,
  noted "value cell in source is labelled 'X' but sits in the 'Y' column".
* **Gemini 1.0 launch table, Dec 2023.** The 2023-12-06 capture labels the text-table comparison column "GPT-4V".
  By January 2024 the label was corrected to "GPT-4". The rows cite the 2024-01-22 capture, with
  `eval_date=2023-12-06`.
* **Gemma 4 conflict.** The deepmind.google Gemma 4 page labels the values 85.2 / ... as "MMMLU". The Gemma 4
  model card lists the same values as "MMLU Pro". Both are kept as printed.
* **Same numbers, different pages.** The Gemini 1.0 report and the Gemini 1.0 launch page repeat many numbers.
  Both are kept with different URLs. Exact duplicates of one number across Wayback captures are dropped; the
  earliest capture is kept.
* **Competitor numbers cited from elsewhere.** Many competitor numbers in the papers are cited from other
  papers, shown by letter footnotes or "(reported)". Footnote marks are kept in notes. Paper rows sourced from
  another publication (for example "Zheng et al., 2023") say so in notes.
* Two Wayback captures could not be fetched (web.archive.org refused the connection twice):
  `technologies/gemini/ultra/` 20240515070903 and 20250120035330. Captures on either side contain the same
  tables.
* `parse_log.txt` is empty for this run: no table cell was skipped as unparsable. Rows deliberately skipped are
  "Average" rows, prices per token, latency and throughput, the PaLM 2 "Absolute/Percent Gain" columns, the
  "normalized by Pro" columns of Gemini report Table 3, and the "SOTA" / "Prior SOTA" columns. These are not
  model scores, or their model is not identified.

## Terms

Benchmark numbers are facts reported by Google. Pages on ai.google.dev are published under CC BY 4.0 (code under
Apache 2.0) unless noted. deepmind.google pages are subject to Google's terms. arXiv papers are distributed under
arXiv's licence. Wayback captures are served by the Internet Archive. Only the numbers and short labels are
redistributed here; the raw HTML in `pages/` is a local cache for re-parsing.

## Re-running

```
.venv/bin/python -I pipeline/collect/vendor_gmx_fetch.py google        # add --refresh to re-download
.venv/bin/python -I pipeline/collect/vendor_google.py                   # also runs vendor_google_papers.py
.venv/bin/python -I pipeline/collect/vendor_gmx_models.py               # after all three vendor collectors
```

Shared code: `vendor_gmx_tables.py` extracts tables from HTML and Markdown (spans inside cells are joined with
U+2016, sup footnotes are wrapped in U+2045/U+2046), and `vendor_gmx_core.py` handles value parsing, unit rules,
competitor tagging and de-duplication. The Wayback list is built from the CDX API: the first capture of each
month, collapsed by content digest.

## Verification (independent check, 2026-12-10)

Joint check of `vendor_google`, `vendor_meta` and `vendor_xai` with one sample of 50 rows drawn with
`numpy.random.default_rng(20261210)`: 20 Google, 17 Meta and 13 xAI rows. Within each vendor, source pages were
drawn with weight proportional to the square root of their row count, then one random row per page. That spreads
the sample over papers, Gemma cards, Wayback captures and current model cards, 2022 to 2026, and own-model and
competitor rows. Each row's model, benchmark, setting, value, unit conversion and `vendor_reported` flag were
checked against the table cell in the page at `source_url` (the copy cached in `pages/` on 2026-12-10, with
column headers read to confirm the attribution). The Gemini 4 Argon card was also re-fetched live and matched.

Google sample: 20 rows, **0 errors (0%)**. Rows checked: Grok 4.1 Fast / MMMU-Pro (3.1 Flash-Lite card);
RecurrentGemma 2B / ARC-e; Chinchilla / MMLU high_school_computer_science (Table A6); Gemma 3n E4B IT / Include;
Claude Opus 5 / Harvey's Legal Agent Benchmark (3.8 Flash card); PaLM 62B / TriviaQA few-shot (PaLM Table 21);
Gemini 3.7 Flash / CharXiv Reasoning with tools; Claude Opus 5.5 / LVBench (4 Argon card); Gemini 1.5 Pro (May
2024) / FLEURS WER (Oct 2024 capture); Gemini 3.5 Flash-Lite / MLE-Bench; Claude Sonnet 5 / MLE-Bench (3.6 Flash
card); Gemini 2.5 Pro / MMMLU (Dec 2025 capture); GPT-6.1 Terra / MKA (4 Hydrogen card); Gemini Nano 2 / ChartQA
(Gemini 1.0 Table 7); Gemini 2.0 Flash Experimental / MATH (Jan 2025 capture); GPT-6 Astra / Agents' Last Exam
v1.1 (4 Carbon card); Gemini 3 Pro / SWE-Bench Pro (3.1 Pro card); Gemma 3 PT 4B / ARC-e; Gemini 1.5 Pro (Sep 2024)
/ MMMU (Oct 2024 capture); PaLM / MultiRC F1 (PaLM 2 Table 2). The "May 2024 label in the Sep 2024 column" fix
for FLEURS was confirmed correct.

Fixes: none needed. The combined error rate was 0/50, so no second sample was drawn.

Observation (documentation, not a data error): `finalize()` in `vendor_gmx_core.py` drops a row when the same
(model, benchmark, subset, setting, value, vendor_reported) was already emitted from **any** earlier page, not only
from an earlier Wayback capture as "Same numbers, different pages" above says. For example, Claude Sonnet 5 and
Gemini 3.6 Flash CharXiv Reasoning (0.77 / 0.883 / 0.852 / 0.894), printed on both the Gemini 3.6 Flash and 3.7
Flash cards, appear only once, citing the 3.6 Flash card. The values kept are correct. Only the second citation is
lost.
