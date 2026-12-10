# LMArena (Chatbot Arena) — collection notes

Fetched 2026-12-10 by `pipeline/collect/lmarena.py` (re-runnable, no network quirks: two Hugging Face
snapshot downloads, pinned to the revision sha recorded in `fetch_log.json`). Run it under `heavy` (it loads the
~66 MB text parquet, about 1 GB in pandas).

## Sources

| what | URL | licence |
|---|---|---|
| Every published leaderboard snapshot, all arenas, 2023-05-08 → 2026-12-09 | https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset (`<subset>/full-*.parquet`) | CC-BY-4.0 |
| `leaderboard_table_YYYYMMDD.csv` (MT-Bench, MMLU, knowledge cutoff, licence, link), 2023-06-19 → 2025-08-04; `arena_hard_auto_leaderboard_v0.1.csv` | https://huggingface.co/spaces/lmarena-ai/chatbot-arena-leaderboard | Space has no licence file |

Folder layout: `leaderboard-dataset/` (snapshot of the dataset), `space_chatbot-arena-leaderboard/` (CSV files,
README, app.py of the Space), `fetch_log.json` (fetch time and revision shas).

**Not downloaded:** the Space's `elo_results_YYYYMMDD.pkl` files (2023-05-08 → 2025-08-29). Unpickling a
downloaded pickle executes arbitrary code, and every one of those snapshot dates is also in the parquet dataset
(the text subset has 260 snapshot dates, a superset of the 135 pkl dates). The pkl files also hold battle-level
bootstrap data that we do not need.

## What is in `data/normalized/lmarena.csv` (169,339 rows)

- `benchmark_raw` = one arena: `LMArena Text Arena`, `... Vision Arena`, `... WebDev / Code Arena`,
  `... Search Arena`, `... Document Arena`, `... Text Arena (factuality)`, `... Search Arena (factuality)`,
  `... Agent Arena`, plus the image/video arenas (text-to-image, image edit, text-to-video, image-to-video,
  video edit), kept because they were free to include; downstream can drop them.
- `setting` = `style control` / `no style control` for the arenas that publish both (text, vision, search,
  document). Per the dataset README, style control became the default on 2025-05-16 and the offset was adjusted
  so both are on the same scale. Text style-control history starts 2024-08-28.
- `subset` = category (`coding`, `math`, `hard_prompts`, `hard_prompts_english`, `instruction_following`,
  `creative_writing`, `multi_turn`, `longer_query`, `expert`, `english`, languages, `industry_*`, ... 29 for
  text); empty = `overall`. For the Agent Arena, subset = `<signal>[/<category>]` (e.g. `tool_hallucination`,
  `task_outcome/code`); empty = the aggregate.
- `metric=elo`, `scale=elo` for every Bradley-Terry/Elo arena. `eval_date` = `leaderboard_publish_date`.
- `stderr` = (rating_upper − rating_lower) / 3.92 (the 95% CI width; the CIs are bootstrap quantiles and can
  be asymmetric). The dataset also has a `variance` column, which we do not use; sqrt(variance) is close to but
  not equal to this stderr. The 12 text snapshots of 2023 (online Elo, overall only) have no CI, so stderr is
  empty there (plus one model per snapshot in mid-2024).
- `n_items` = `vote_count` (number of battles the model took part in), not a count of test questions.
- Ratings before 2024-01-09 are online Elo, after that Bradley-Terry (dataset README); these rows are noted
  `online Elo era`. Frequency re-weighting started 2025-07-23 (README). Scores are not comparable across
  arenas, and Elo levels drift over time as the pool changes: compare models within one snapshot.
- Agent Arena (from 2026-06-04): the aggregate and the per-signal subsets publish an IPS score τ̂
  (`metric=ips_score`, `scale=other`, roughly −1..1, 0 = baseline;
  https://arena.ai/blog/agent-arena-methodology/), `n_items` = observation_count. The
  `agent_capability`, `agent_task_outcome`, `agent_tool_efficiency` subsets (from 2026-11-18) publish
  `index_score` (Elo-like scale) and sometimes `raw_score`; neither is described in the dataset README, so they
  are `scale=other`.
- From the Space CSVs: `MT-Bench` (`metric=score`, 1–10, `scale=other`; and `win_rate` for the 2023-06-19 table),
  `MMLU` (`accuracy`, fraction), one row per (model, benchmark, value) dated at the first table showing that
  value. The MMLU column mixes LMSYS's own runs and numbers taken from developers; the source does not say
  which, so `vendor_reported=0` may be wrong for some. `Arena-Hard-Auto v0.1` (win rate vs gpt-4-0314,
  fraction, stderr from the bootstrap CI, dated 2024-07-31, 60 models).
- Model names: the parquet uses keys (`gpt-4o-2024-05-13`); the 2023 leaderboard tables use display names
  (`GPT-4`, `Vicuna-13B`) for MT-Bench/MMLU, and newer arenas (agent, some webdev) use display names such as
  `Claude Fable 5.2 (Max)`. No cross-mapping was attempted.
- 33 rows are marked "model_name appears more than once in this snapshot/category in the source" (WebDev, e.g.
  `GPT-5.3-Codex (Codex Harness)` listed twice with different ratings on 2026-10-16); both rows are kept.

### Snapshot selection (why not all 2.8 M rows)

The dataset has 2,817,818 rows (text alone 1.31 M: 260 snapshots × up to 427 models × 29 categories). To keep
the CSV at 37 MB (GitHub refuses files over 100 MB), the default output keeps:

- category `overall` of every arena at each calendar month's last snapshot, each model's first snapshot in that
  arena (its debut score), every quarter-end snapshot and the latest snapshot;
- every other category at quarter-end snapshots and the latest snapshot.

`BB_LMARENA_ALL=1 heavy .venv/bin/python -I pipeline/collect/lmarena.py --no-download` writes every snapshot
of every category instead (~600 MB). The raw parquet files keep the full history in either case.

## `data/meta/models_lmarena.csv` (1,592 names)

`org` from the dataset's `organization` (lower-case slugs mapped to display names, e.g. `openai` → OpenAI);
`open_weights` = 0 if every licence seen is `Proprietary`, 1 if every licence seen is something else (an open or
community licence), empty if no licence or if snapshots disagree; `training_cutoff` from the leaderboard
tables' "Knowledge cutoff date" (YYYY/M → YYYY-MM); `url` from their `Link`; `base_or_chat` = `chat` for
models in text/vision/webdev/search/document/agent arenas and the leaderboard tables, `unknown` for
image/video-only models. **release_date is left empty**: LMArena does not publish it. Date suffixes in names
are snapshot dates, not release dates, and the first arena appearance can come before or after public release
(models are often tested anonymously first). `is_reasoning`, params and compute are empty (not in the source).

## Not collected / caveats

- The old WebDev Arena leaderboard (web.lmarena.ai, from Dec 2024 to Nov 2025) is not in the dataset: per its
  README, WebDev/Code Arena data starts 2025-11-12 and Search Arena data starts 2025-08-07 on arena.ai. No
  machine-readable history of the older WebDev board was found without scraping.
- Battle-level data (arena-human-preference-55k/100k/140k, VisionArena-Battle, webdev-arena-preference-10k,
  search-arena-24k, arena-expert-5k) could be used to recompute ratings or to build item-level data; not used.
- The `lmarena-ai/arena-hard-auto` dataset (Arena-Hard v2) was not collected here (only the Space's v0.1 CSV).
