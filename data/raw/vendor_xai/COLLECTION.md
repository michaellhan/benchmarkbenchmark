# vendor_xai: benchmark numbers reported by xAI

Output: `data/normalized/vendor_xai.csv` (581 rows). 221 rows have `vendor_reported=1` (Grok-0 through Grok 4.7,
including dated API names such as grok-4-0709 and anonymous arena checkpoints such as "sus-column-r (Early
Grok-2)"). The other 360 are competitor numbers that xAI printed, with `vendor_reported=0` and the note "reported
by xAI about competitor". Model metadata is in `data/meta/models_vendor_goog_meta_xai.csv`.

## Sources

The x.ai news posts for each Grok launch, fetched on 2026-12-10 (UTC):
`x.ai/news/{grok, grok-os, grok-1.5, grok-1.5v, grok-2, grok-3, grok-4, grok-4-fast, grok-code-fast-1,
grok-4-1, grok-4-1-fast, grok-4-5, grok-4-6, grok-4-7}`.
**Every x.ai URL now redirects to `spacexsi.com/news/<slug>`**, which serves the same post. Rows cite the final
spacexsi.com URL, and `pages/fetch_log.csv` records both the requested URL and the final URL. No logins, keys or
CAPTCHAs.

Rows per post: grok 35, grok-1.5 24, grok-1.5v 33, grok-2 93, grok-3 100, grok-4 39, grok-4-fast 95,
grok-code-fast-1 1, grok-4-1 35, grok-4-1-fast 29, grok-4-5 25, grok-4-6 40, grok-4-7 32. grok-os (the Grok-1
open-weights post) has no benchmark table. It is used only for Grok-1's metadata (314B MoE, open weights).

## How values were read

* HTML tables and div grids are parsed directly.
* Charts on these pages are images or SVG. xAI puts each chart's exact values in `aria-label` / figcaption
  strings (for example "AIME'25: Grok 3 (Think) 93.3%, ..."). Values come from those strings, never from
  reading pixels. Multi-metric charts (the Grok 4 Fast "intelligence density" charts, where the label gives both
  score and thinking tokens) contribute only the score.
* Percentages become fractions. Arena, LMArena, EQ-Bench, Creative Writing and GDPval ratings stay raw with
  `scale=elo`. The quoted 95% interval becomes `stderr = half-width / 1.96`, with the interval kept in notes.
* Lower-is-better charts (Grok 4.1 hallucination rate, FActScore error rate) use `metric=error_rate` and
  `scale=other`.
* The Artificial Analysis Intelligence Index (0-100) is divided by 100 (`metric=index_score`), as noted.
* Settings: "Think" / "Thinking", reasoning-effort labels, "no tools" / "with tools", pass@1, cons@64 and similar
  labels are put into `setting` when the source attaches them to a model or benchmark.
* `eval_date` is the post's publication date.

## Known problems and judgement calls

* Grok 4.5 numbers appear in its own post and again in the Grok 4.6 post. Both are kept with their own URLs.
  Exact duplicates are dropped.
* Competitor numbers are often drawn from the competitors' own model cards or from public leaderboards (the
  posts say so). Footnotes are kept in notes. Grok-2 mini MMLU/MMLU-Pro/MMMU/MathVista were run 0-shot CoT
  (footnote).
* "X Browse" (Grok 4.1 Fast post) is an internal xAI benchmark, as noted.
* Arena snapshots are as quoted by xAI on the post date. They are not live leaderboard values.
* Grok-0 and Grok-1.5V were never generally released, and "chocolate" and "sus-column-r" are anonymous arena
  names. Their release dates in the metadata file are left empty.
* `parse_log.txt` is empty: no cell was skipped.

## Terms

Benchmark numbers are facts reported by xAI. The pages are subject to xAI's (now spacexsi.com) site terms. Only
numbers and short labels are redistributed; `pages/` is a local cache.

## Re-running

```
.venv/bin/python -I pipeline/collect/vendor_gmx_fetch.py xai
.venv/bin/python -I pipeline/collect/vendor_xai.py
.venv/bin/python -I pipeline/collect/vendor_gmx_models.py    # after all three vendor collectors
```

## Verification (independent check, 2026-12-10)

Joint check of `vendor_google`, `vendor_meta` and `vendor_xai` with one sample of 50 rows drawn with
`numpy.random.default_rng(20261210)`, including 13 xAI rows (one random row from each of the 13 posts with rows).
Each row's model, benchmark, setting, value, scale and `vendor_reported` flag were checked against the post at
`source_url` (the copy cached in `pages/` on 2026-12-10). For charts, the check used the aria-label string. For
tables, it used the column header. The Grok 4.5 post was also re-fetched live from spacexsi.com and matched.

xAI sample: 13 rows, **0 errors (0%)**. Rows checked: Fable 5 / AA-Briefcase 1574 (Grok 4.6); Gemini 2.5 Pro /
AA Intelligence Index 59.6 to 0.596 (Grok 4 Fast); Grok 3 Beta / AIME 2025 Think 77.3, not the cons@64 value (Grok
3); Yi-Large / LMSYS Arena 1212 with CI (Grok-2); Claude Opus 4 / EQ-Bench 1304 (Grok 4.1); GPT 5 / BFCL v4 61.6%
(Grok 4.1 Fast); Mistral Large / GSM8K 81% 5-shot (Grok-1.5); Opus 4.8 / DeepSWE 1.0 55.75% (Grok 4.5);
grok-code-fast-1 / SWE-Bench Verified 70.8% (post text); Fable 5.1 / CursorBench 4.0 Max 51.8% (Grok 4.7); Grok-1 /
GSM8k 62.9% 8-shot (Announcing Grok); Grok 4 Heavy / HLE 44.4 with tools (Grok 4); Grok-1.5V / MathVista 52.8%.
Also spot-checked: the Grok-1.5 table cells without a % sign, "62.98-shot" and "86.85-shot", are correctly read as
62.9 (8-shot) and 86.8 (5-shot).

Fixes: none needed. The combined error rate was 0/50, so no second sample was drawn.
