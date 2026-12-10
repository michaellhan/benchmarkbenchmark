# LiveBench — collection notes

Fetched 2026-12-10 by `pipeline/collect/livebench.py` (re-runnable; light, no `heavy` needed). Network quirks:
it reads the release list from the livebench.ai JS bundle (falls back to a hard-coded list if the bundle
changes shape), and the Wayback Machine part is flaky (connection refusals; the script retries, skips captures
it already has, and a second run usually fills gaps). `--no-download` rebuilds from the files on disk.

## Sources

| what | URL |
|---|---|
| Live leaderboard files, v1 releases 2024-06-24 → 2026-06-25 | `https://livebench.ai/v1/table_<YYYY_MM_DD>.csv`, `categories_<date>.json`, `cost_2026_06_25.csv` → `live_site/v1/` |
| Live leaderboard files, LiveBench 2.0 releases 20261014, 20261025, 20261106 | `https://livebench.ai/data/<id>/{table.csv,categories.json,cost.csv,breakdown.json,notes.json,llm_time.csv}` → `live_site/data/` |
| JS bundle (release list, model metadata) | `https://livebench.ai/static/js/main.<hash>.js` → `live_site/main.js` |
| v1 site repo with full git history 2024-06-03 → 2026-07-06 | https://github.com/LiveBench/livebench.github.io → `site_repo/` (git clone) |
| Wayback captures of v1 tables made after the repo's last commit | `http://web.archive.org/web/<ts>id_/https://livebench.ai/table_2026_06_25.csv` (+ `/v1/` path) → `wayback/` |

robots.txt allows everything. Licence: the LiveBench code is Apache-2.0; the leaderboard tables carry no
separate licence. The LiveBench HF datasets (`livebench/*`: questions, model answers, judgments up to the
2025-04 releases) were not used; they would allow item-level data (`data/items/`), which was not assigned here.

## What is in `data/normalized/livebench.csv` (25,365 rows, 458 model names)

- `benchmark_raw = LiveBench` (v1, the one-shot question benchmark, ICLR 2025) or `LiveBench 2.0` (agentic,
  launched 2026-12-01 per the repo changelog; task sets are private). These are different benchmarks and should
  not be merged.
- `setting` records the **question release**: `LiveBench-<date> release (question set active at that release)`
  or `LiveBench 2.0 release <date> (...)`. Each v1 release table scores models on the questions of that release
  plus older questions still active (LiveBench README / changelog). Releases: 2024-06-24, 2024-07-26,
  2024-08-31, 2024-11-25, 2025-04-02, 2025-04-25, 2025-05-30, 2025-11-25, 2025-12-23, 2026-01-08, 2026-06-25.
  What changed in each release is in https://github.com/LiveBench/LiveBench/blob/main/changelog.md.
- `subset`: `<Category>/<task>` for a task score (e.g. `Reasoning/zebra_puzzle`), `<Category>` for a category
  average, empty for overall. v2 has one column per suite (`Long Agentic`, `Coding`, `Browser`, `Design`,
  `Research`, `Data Analysis`, `Reasoning`).
- `value` = table value / 100 (`metric=score`, `scale=fraction`). No stderr is published.
- **Category and overall values are computed here, not read**: the tables hold only task scores, and the site
  computes the rest in the browser. We use the site's formula (v1: category = mean of the task scores present,
  overall = mean of the category averages, only when every category has a value; v2: overall = mean of the
  suites, weighted by the release's `_overall_weights`, Long Agentic 2×, Coding and Design 1.5× in 20261025 and
  20261106). Spot-checked against the rendered site on 2026-12-10: 2024-11-25 Claude 3.7 Sonnet Thinking
  76.1 overall (all six categories match), DeepSeek R1 71.6; 2026-11-06 Claude Fable 5.2 84.9. The site
  hard-codes overall 72 / 58 for `grok-3-thinking` / `grok-3`; neither is in the current tables.
- `n_items` = questions per task/suite where the release publishes it (`nq_*` in `cost_2026_06_25.csv` and
  the v2 `cost.csv`); empty otherwise (about 50 questions per v1 task, but not read from a source per model).
- `model_org` from the site's model metadata (`organization`); empty for 9.5% of v1 rows whose model is not
  in that metadata. The parsed metadata (display name, org, version date, open weights, reasoner, effort, URL)
  is in `derived_model_links.csv`; it was not written to `data/meta/` (not in this collector's assigned paths).
  `version` there is the model's version/snapshot date as LiveBench lists it, a useful release-date hint.

### eval_date (publication date)

- v1: the date of the first git commit (livebench.github.io, `--follow` across the 2024-08-02 rename of
  `table.csv` → `table_2024_06_24.csv`) or the first Wayback capture in which that model's score for that task
  appears in that release's table. A model that vanished in one commit while a new name appeared with exactly
  the same ≥3 scores is treated as a rename and keeps its earlier date. Category/overall rows take the latest
  date among their tasks.
  - Wayback-dated rows (1,242, models added to the 2026-06-25 table after 2026-07-06) carry the note
    "first Wayback capture showing it (upper bound)": captures are days to weeks apart.
  - 847 rows note "first published before this release date": mostly models first shown in `table.csv` before
    it became the 2024-06-24 table (the 2024-06-12 launch question set; 2024-06-24 only removed the house
    traversal task).
  - When the live value differs from the first published one (1,163 rows), the note gives the first value and
    date. In particular, the 2025-05-30 agentic coding columns (javascript/typescript/python) were all rerun with
    mini-SWE-agent (250 steps) on 2025-10-03 and the table was overwritten (changelog); those rows say so.
- v2: `eval_date` = the release id date (2026-10-14 / -25 / 11-06). The exact publication date per model is not
  published and there are no Wayback captures of `/data/`. The 2.0 board launched 2026-12-01.

### Models no longer on the live tables

LiveBench prunes older models from release tables. 116 (release, model) pairs that were published in a
release's table and later removed are **included** (`removed_from_live.csv` lists them); their values come from
the last commit/capture that showed them, `source_url` points to that exact commit or capture, and the note
says "removed from the live table later; last present <date>". Why they were removed is not stated; drop
rows with that note if only currently endorsed numbers are wanted.

## Known problems

- v1 task columns change between releases (e.g. `LCB_generation`/`coding_completion` → `code_generation`/
  `code_completion` in 2025-04-25, `web_of_lies_v2` → `web_of_lies_v3` → `theory_of_mind`, `cta` retired), so a
  category is not the same test across releases. Compare within a release.
- Removed models whose last snapshot predates a column rename may have category averages over fewer tasks; such
  rows say "only k/n tasks present".
- Model naming mixes effort/thinking suffixes (`-high-effort`, `-thinking-64k`, `-max`); kept exactly as the
  tables write them.
