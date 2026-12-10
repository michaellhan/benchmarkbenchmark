# vendor_anthropic — collection notes

Source id: `vendor_anthropic`. Output: `data/normalized/vendor_anthropic.csv` (2249 rows). Model metadata shared with
OpenAI: `data/meta/models_vendor_oa_anth.csv`.

Fetched 2026-12-10 (UTC). No logins, no API keys. www.anthropic.com robots.txt allows `/`. The PDFs are public links
on anthropic.com/system-cards and the model pages.

## What is here

| Path | Contents |
|---|---|
| `pages/` | 31 anthropic.com pages: launch posts from introducing-claude through the 5.x model pages, plus research/mythos-preview, system-cards and transparency. `pages/fetch_log.csv` holds the URL, status, bytes, sha256 and time. The 13 system-card URLs on anthropic.com/&lt;slug&gt; return PDFs; their log entries point to `../pdf/`. |
| `pdf/` | 23 system/model cards. `pdf/pdf_sources.csv` maps each URL to its file. Ten come from assets.claude.com (Claude 2; Claude 3, a combined card that also contains the 3.5 Sonnet and October 2024 addenda; the two addenda as separate files; 3.7 Sonnet; Claude 4; Opus 4.1; Sonnet 4.5; Haiku 4.5; Opus 4.5). Thirteen are slug PDFs (Opus 4.6 through Fable/Mythos 5.2). |
| `pdf_text/` | pypdf text layer of each PDF (`pipeline/collect/vendor_pdf2txt.py`). |
| `img/` | 10 benchmark images from the 3.7 / 4 / 4.1 / Sonnet 4.5 / Haiku 4.5 launch posts. `img/img_sources.csv` gives the page, image URL and file. |

## Scripts (all in `pipeline/collect/`, run with `.venv/bin/python -I`)

| Script | Re-runnable | What it does |
|---|---|---|
| `vendor_fetch.py` | yes (network) | Downloads the pages and PDFs and writes the fetch logs. |
| `vendor_anthropic.py` | yes (offline) | Main converter. Covers the HTML benchmark tables on the five 5.x model pages (Fable/Mythos 5.1, Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable/Mythos 5.2) and the effort-sweep "Accuracy vs. cost" charts read from their aria-labels. It also reads the RoboDojo bar chart, merges `vendor_manual/anthropic_manual.csv`, and applies `fix_direction` and dedupe. `--page <substr>` prints one page's rows. |
| `vendor_anthropic_manual.py` | yes (offline) | Literal hand transcriptions of PDF tables and launch-post images, written to `vendor_manual/anthropic_manual.csv` (1644 rows). Each block cites the doc and table number. |
| `vendor_models_meta.py` | yes (offline) | Writes the model metadata CSV. |

The PDF tables are transcribed by hand because the pypdf text layer drops empty cells, so column alignment cannot
be recovered automatically. pypdf is not in the project venv; the extracts were made with another local
interpreter that has it.

## Coverage

- **Claude 2 model card:**
  - section 4.3 table
  - GRE / MBE / USMLE numbers
- **Claude 3 model card:** Tables 1–8.
- **Claude 3.5 Sonnet addendum:** Tables 1–5.
- **October 2024 addendum (3.5 Sonnet new, 3.5 Haiku):** Tables 1–8.
- **Claude 3.7 Sonnet:**
  - launch-post table image and SWE-bench / TAU-bench charts
  - system card: BBQ Table 2, and the SWE-bench Verified hard-subset number
- **Claude 4:** launch-post SWE-bench chart image. The post has no table image.
- **Opus 4.1, Sonnet 4.5, Haiku 4.5:** launch-post table images.
- **Opus 4.5 system card:** Tables 2.3.A, 2.4.A and 2.6.A.
- **Capability summary tables:**
  - Opus 4.6: 2.3.A
  - Sonnet 4.6: 2.1.A
  - Mythos Preview: 6.3.A
  - Opus 4.7, Opus 4.8, Fable 5 / Mythos 5, Sonnet 5, Opus 5, Fable/Mythos 5.1, Opus 5.5, Sonnet 5.5, Haiku 5.5 and Fable/Mythos 5.2: 8.1.A
- **5.x model pages:** HTML tables and effort-sweep charts.

## Conventions

- `vendor_reported=1` only for Anthropic models. Competitor numbers in Anthropic tables are `0`, with notes "reported by Anthropic about competitor".
- Percentages become fractions.
- Cells printed as "a / b" become two rows. In the 3.7 table, b is parallel test-time compute for Claude and maj@64 for o1 and Grok 3.
- A cell such as "75.3% (Mythos 5.2)" becomes a row for the model named in parentheses.
- GDPval-AA / AA-Briefcase plain numbers above 100 are set to `scale=elo`.
- Lower-is-better rates are set to `scale=other`, with a note.
- `setting` holds the effort level (`effort=low…max`), thinking mode, tools, and qualifiers like "without safeguards".
  - Strict and partial scores are separate metrics: `strict_success_rate` and `partial_credit_score`.
  - On the Sonnet 5.5 cost charts, the two cache-read pricing variants share the same scores and differ only in plotted cost. They are kept as settings ("cost priced at $0.10 cache reads").
- `eval_date` is the launch post or system card date.
- Image-derived rows say "read visually" in notes, with the image file name.

## Known source discrepancies (kept as published)

- **Claude 3 model card, AI2D:** the prose and the table differ. The table is used.
- **Claude 3.7 system card, BBQ:** the prose describes ambiguous and disambiguated results the opposite way round from the table labels. The table labels are kept.
- **Opus 5.5:** the system card calls the 81.8% benchmark OSWorld 2.0; the launch page calls it OSWorld 2.1. Each row keeps its own source's name.
- **GDPval-AA Elo:**
  - The Fable 5.2 card gives 1831 / 1763 / 1866 / 1584; the Opus 5.5 card gives 1846 / 1735 / 1542 for overlapping models.
  - These are probably snapshots taken at different times. Both are kept, each with its own URL.
- **Claude 3.7 launch table:** the o1 TAU-bench numbers are footnoted as originally reported by OpenAI and later deleted.

## Left out (and why)

- **Ambiguous PDF cells** (an empty neighbouring cell makes the column uncertain) are omitted rather than guessed:
  - Mythos Preview OSWorld third value, and the Gemini MMMLU range cell
  - Fable 5 card: Terminal-Bench 2.1 for Mythos Preview and Opus 4.8; CritPt and ArxivMath rows
- **Claude 4, Opus 4.1, Sonnet 4.5 and Haiku 4.5 system cards:** no capability summary table. Their benchmark numbers come from the launch-post images instead.
- **Safety tables** (BBQ, refusal rates, prompt injection, agentic safety) in the 4.x and 5.x cards are not transcribed, except the 3.7 BBQ table. Neither are the detailed per-benchmark tables in section 2/8 beyond the summary tables.
- **Image launch posts** for Claude 3 family, 3.5 Sonnet, 3.5 models, Opus 4.5 through Opus 5, Fable/Mythos 5 and Mythos Preview are not transcribed. Their numbers are covered by the model and system cards above.
  - The remaining 3.7 / 4.1 / 4.5 chart images (SWE-bench, TAU-bench bars) duplicate the transcribed tables.
- **introducing-claude, claude-instant-1-2 and claude-2-1 posts:** no tables. They supply release dates only.
- **Charts not read:** the Fermat completion chart and the behavioural-audit chart on the 5.x pages (no per-benchmark scores).
- **Training cutoff:** recorded only where a card states it. Claude 2's "early 2023" has no month and is left empty. Opus 4.1, 4.7, 4.8, Mythos Preview, Fable 5 / Mythos 5 and Sonnet 5 state none.

## Verification done

- No empty URLs and no NaN values.
- All `scale=fraction` values are in [0, 1].
- No duplicate (model, benchmark, subset, metric, setting, url) keys. Column order matches docs/SCHEMA.md.
- Spot-checked rows against the pages, PDFs and images:
  - Fable 5.2 FrontierCode 2.0 0.491 at effort=xhigh
  - Mythos 5.2 CyScenarioBench 0.763 with the † note
  - Claude 3.7 launch table
  - Opus 4.1 / Sonnet 4.5 / Haiku 4.5 image tables

## Verification (independent check, 2026-12-10)

**Sample.** This file supplied 25 of a 50-row sample drawn with `pipeline/collect/vendor_verify_sample.py`
(numpy seed 20261210, stratified by year: 2023 1, 2024 6, 2025 4, 2026 14; distinct benchmarks within each year).
The list is in `pipeline/collect/vendor_manual/verification_sample_2026-12-10.csv`. The sample covers:
- launch-page tables and effort-sweep chart labels (Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable/Mythos 5.1)
- the Claude 2 and Claude 3 model cards and both 3.5 addenda
- the Opus 4.5, 4.6, 4.8, Opus 5 and Fable 5 system cards
- the Opus 4.1 and Sonnet 4.5 table images

Each row was checked against the saved HTML, the PDF text layers and the images (read visually). A second check of
6 rows, one from each of 6 sources the sample missed, was also run. It covered:
- the Claude 4 and 3.7 images
- the Sonnet 5, Fable 5.2, Opus 4.7 and Sonnet 4.6 cards

**Result.** All 25 sampled values, models, benchmarks, settings and competitor flags match the source. 1 of 25 rows
was wrong (4%): Claude 3 Sonnet DROP was stored as `78.9` with `scale=other` ("F1 score (0-100)"). Under
docs/SCHEMA.md, percent-scale numbers become fractions, and vendor_openai already stores DROP F1 as a fraction. All 6
rows in the second check were correct.

**Fix (systematic, 23 rows).** Every DROP F1 row was converted to a fraction: Claude 3 card Table 1, the 3.5 Sonnet
addendum Table 1, and the October addendum Tables 7–8. Each now has `scale=fraction`, `value/100`, and the note "F1 printed on
a 0-100 scale, stored as fraction". This is done in `vendor_anthropic_manual.py` with a new cell scale `pct`. Then
`vendor_anthropic_manual.py` and `vendor_anthropic.py` were re-run. Before the fix they reproduced the CSV byte for
byte. The row count is unchanged (2249). The fix to the shared `vendor_common.LOWER_BETTER` (see
vendor_openai COLLECTION.md) changed no rows here. Left as `scale=other` on purpose:
- BenchCAD 2.1 ("Score (0–100)", not a stated percentage)
- de novo binder design (unitless)
- LSAT/GRE scaled scores and AMC points

Unverifiable rows in the sample: 0.
