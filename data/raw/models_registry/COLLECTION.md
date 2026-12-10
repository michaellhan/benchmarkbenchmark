# Model registry: collection notes

Output: `data/meta/models_registry.csv`, 1,256 rows (one per model or per dated API snapshot). It covers 112
developer orgs, with release dates from 2019-02-14 to 2026-12-04. Built 2026-12-10 by
`pipeline/collect/models_registry.py`.

## Re-running (weekly)

```
.venv/bin/python -I pipeline/collect/models_registry.py            # re-download everything, rebuild
.venv/bin/python -I pipeline/collect/models_registry.py --offline  # rebuild from data/raw/models_registry only
```

The script runs in about 5 s and peaks around 0.5 GB of memory, so it does not need `heavy`. It is safe to re-run
without network quirks. The Epoch files are two plain GETs. The LMArena files are pinned Hugging Face downloads,
and the dataset and Space revision shas are written to `fetch_log.json`. Hugging Face returned HTTP 429 a few
times today because many collectors were downloading at once. `huggingface_hub` waits and retries on its own. If
the download still fails, the script logs `lmarena_error` in `fetch_log.json` and builds from the cached copy.

The alias pass also reads other collectors' outputs (`data/normalized/*.csv` and `data/meta/models_*.csv`). The
registry can therefore change slightly when those files change, so run this script after the other collectors.

## Sources (all public, no login or key)

| what | URL | licence | used for |
|---|---|---|---|
| Epoch AI, "Data on AI models": `all_ai_models.csv` (3,735 models) | https://epoch.ai/data/ai_models.zip (page: https://epoch.ai/data/ai-models) | CC-BY 4.0 | model list, publication date, org, params, active params, training compute, accessibility, link, base model, Epoch "Frontier model" flag |
| Epoch AI Benchmarking Hub: `model_metadata.csv` (1,284 model versions in 606 groups) and `epoch_capabilities_index/eci_scores.csv` (264 models) | https://epoch.ai/data/benchmark_data.zip (page: https://epoch.ai/benchmarks) | CC-BY 4.0 | per-version release dates, API snapshot ids, version and display names (aliases), reasoning-effort variants, ECI |
| LMArena leaderboard dataset: `text/full` and `text_style_control/full` parquet, every snapshot from 2023-05-08 to 2026-12-09 | https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset (rev `ffe031f9e47e…`) | CC-BY 4.0 | aliases (arena keys and display names), first appearance on the arena, licence (fills `open_weights`), position at first appearance (`is_frontier_at_release` fallback) |
| LMArena Space table `leaderboard_table_20250804.csv` (the last table the Space published; 341 keys) | https://huggingface.co/spaces/lmarena-ai/chatbot-arena-leaderboard (rev `6f2eeeba09bf…`) | none stated | key → display name (aliases), `Knowledge cutoff date` → `training_cutoff` |

Raw files are in `epoch/` (zips and extracted folders), `lmarena/text/`, `lmarena/text_style_control/` and
`lmarena/space/`. The parquet and zip files are gitignored. The build also writes these files here:
`build_log.json` (every rename, merge, dropped alias collision, date conflict and non-exact name match, so each
one can be audited), `unmatched_lmarena.csv` (223 arena names that matched no registry row) and `fetch_log.json`.

## Which models are in

1. **Every Epoch Benchmarking Hub model group** (the models Epoch scored), minus four placeholder groups named
   `test*`. A hub group is linked to the Epoch models database (a) by exact name, (b) by the same `merge.mkey`
   key when only one database row has it, or (c) when the hub name is "X (Mon YYYY)", the database row is
   "X" and the two dates are within 10 days of each other. For example, hub `GPT-4o (May 2024)` is database
   `GPT-4o`.
2. **Epoch database rows not in the hub**, if all of the following hold:
   - domain includes Language
   - published 2019 or later
   - the row is notable (Epoch's notability criteria) **or** frontier (Epoch flag) **or** comes from one of the
     orgs the task names (OpenAI, Anthropic, Google/DeepMind, Meta, xAI, DeepSeek, Alibaba/Qwen, Mistral,
     Moonshot, Zhipu, MiniMax, Microsoft, NVIDIA, Amazon, Cohere, AI2, 01.AI), plus ByteDance, Baidu, Tencent,
     IBM, AI21, StepFun, Xiaomi, Reka and a few more listed in `TARGET_ORG`
   - the task list contains a generation-type task, which drops embedding, OCR, ASR, robotics and image
     models
   - if published before 2022, the model has 1B or more parameters or is Epoch-frontier, which drops the
     BERT/Transformer-XL-era research models
   - the model is not "Unreleased" unless it is notable or frontier. Unreleased notable models such as PaLM,
     Gopher and Chinchilla stay, because developers report their scores. Their `access` is `Unreleased` and
     their date is the announcement date.
3. LMArena-only models are **not** added as rows: the arena gives no release date. They are listed in
   `unmatched_lmarena.csv` for future curation.

Release-year counts: 2019: 12, 2020: 13, 2021: 36, 2022: 78, 2023: 205, 2024: 357, 2025: 345, 2026: 202.
Rows by target org: Alibaba 128, Google 122, OpenAI 101, Meta 69, Microsoft 49, Mistral 48, NVIDIA 47,
DeepSeek 46, Anthropic 36, AI2 23, Zhipu 23, xAI 21, Moonshot 15, Amazon 14, Cohere 14, MiniMax 12, 01.AI 9.

## Columns

The first 12 columns follow the SCHEMA.md model-metadata order. Then come the four columns the task asked for,
then provenance columns.

| column | rule |
|---|---|
| `model_raw` | Canonical name: the Epoch hub group name, else the Epoch database name. It is **unique under `pipeline/merge.py:mkey`**. `mkey` drops parentheticals, "-preview", "." and "+", so 82 colliding names were rewritten. "X (Mon YYYY)" became "X Mon YYYY" (for example `GPT-4o Aug 2024`, `Gemini 2.5 Pro Mar 2025`). A name ending in "preview" got its release date appended (`o1-preview 2024-09-12`, `QwQ-32B-Preview 2024-11-28`). Two cases were renamed with a date because `mkey` conflates them with another model: `Command R 2024-03-11` (vs Command R+) and `opt-13b 2022-05-11` (vs OPT-1.3B). Five true duplicates were merged; see `build_log.json`. |
| `org` | Developer, normalized for the main labs: Google DeepMind/Google/DeepMind → Google, Meta AI → Meta, Z.ai → Zhipu AI, Nvidia → NVIDIA, Allen Institute for AI → AI2. For multi-org rows it is the first org that maps; the raw Epoch string is in `org_epoch`. |
| `release_date` | The Epoch hub version date when the row is a hub group, else the Epoch database publication date. When the two differ by more than 7 days (43 rows), the database date is in `release_date_epoch_db`. Neither is always right. Hub dates are per version (Grok 3 = 2025-04-09, its API date, while the database has 2025-02-17), but some look off (Qwen2-7B 2024-11-28 against the database's 2024-06-07). Unreleased models carry their announcement date. 8 rows have no date (T5/Switch small variants, three hub groups with no date). |
| `open_weights` | 1 if Epoch accessibility starts with "Open weights", 0 for API/hosted/limited/unreleased. Otherwise taken from the LMArena licence (Proprietary → 0). |
| `params_b`, `active_params_b`, `training_compute_flop` | Copied from the Epoch database (parameters ÷ 1e9). Compute falls back to the hub value. None are estimated here. |
| `training_cutoff` | Only from the LMArena Space table "Knowledge cutoff date" (85 rows), as YYYY-MM. Empty elsewhere: no other source used here publishes it. |
| `is_reasoning` | 1 if Epoch evaluated the model at reasoning-effort or thinking-budget settings (hub version suffixes `_low/_high/_xhigh/_max/_minimal/_none/_NK`), or if a name contains thinking/reasoner/R1/QwQ/Magistral/o-series. Hybrid models count as 1. 0 if released before 2024-09-12 (o1-preview, the first public reasoning model) with no such sign. Otherwise empty. |
| `base_or_chat` | Heuristic. "base" if the name says base, or for API models from before 2022 (davinci era). "chat" for instruct/chat/-it names, API/hosted models and reasoning models. Otherwise "unknown". Epoch database rows for open families often cover both base and instruct checkpoints, so many are "unknown". |
| `is_merge_or_finetune` | 1 if the Epoch database "Base model" belongs to another org, 0 if the database has the row and no base model from another org, empty for hub-only rows. |
| `url` | The first link in the Epoch database `Link` field (the developer announcement or paper). |
| `aliases` | `\|`-separated name variants (2,278 strings over 575 rows). They come from: hub version ids with and without effort suffixes, hub display names, the Epoch database name, LMArena keys and display names, and 579 names written by other collectors that need a rule to resolve. See "Aliases" below. |
| `family` | Heuristic: brand plus generation from the name (`GPT-4o`, `Claude 3.5`, `Gemini 2.5`, `Llama 3.1`, `Qwen3`, `DeepSeek-V3`, `Grok 3`, ...). Empty for 489 niche names that no rule covers. |
| `is_frontier_at_release` | See below. |
| `api_snapshot_id` | For hub groups with API access, the dated provider model id (for example `gpt-4o-2024-05-13`, `claude-3-5-sonnet-20240620`). Preference order: an id containing the group's release date, then any dated id, then the longest shared prefix with the group name. Moving pointers are never used. Filled for 245 rows. |
| `frontier_basis` | How `is_frontier_at_release` was decided. |
| `eci` | Epoch Capabilities Index of the row's hub group (264 rows). |
| `aliases_conflicting` | True name variants left out of `aliases` because `merge.mkey` maps them to another row's key. Example: `GPT-4o (2024-08-06)` → key `gpt4o`, which belongs to row `GPT-4o` (May 2024). Kept so a stricter matcher can use them. |
| `access` | Epoch accessibility string. |
| `release_date_source` | `epoch_hub` or `epoch_db`. |
| `first_seen_lmarena` | Earliest LMArena snapshot listing any of the row's arena names (300 rows). This is an upper bound on public availability. 8 rows were on the arena more than 14 days before their recorded release date (anonymous pre-release testing, or a hub date that is the later API date); they are listed in `build_log.json`. |
| `sources` | Which sources contributed to the row. |

### is_frontier_at_release

The rule is "within the top ~5 models by capability at its release date". The first rule that applies decides:

1. **ECI rank.** Take all ECI-scored models released on or before the row's date, provided there are at least
   30 of them (the pool reaches 30 in Sep 2023). The flag is 1 if the row ranks in the top 5 of that pool and 0
   otherwise. This applies to 235 rows. With a smaller pool, sparse 2023 coverage put LLaMA-7B-class models in
   the "top 5".
2. **LMArena position at first appearance.** This only counts when the first appearance is in a Bradley-Terry
   snapshot (2024-01-09 or later) with at least 50 models. From 2024-08-28 the style-control board is used,
   which is LMArena's default view since 2025-05-16. The flag is 1 if the position by rating is 5 or better.
   This applies to 110 rows. Several 2023 snapshots list only a subset of models (the 2023-10-02 table is open
   models only), so they are not used.
3. **Epoch "Frontier model" flag** (Epoch's own compute-based frontier list) → 1. This applies to 40 rows,
   mostly 2019–2023, before ECI coverage.
4. **Not on Epoch's frontier list and training compute known** → 0. This applies to 329 rows.
5. Otherwise empty (542 rows; the frontier status is unknown).

Result: 113 rows are 1, 601 are 0 and 542 are empty. The 1s include GPT-4o, Claude 3.5 Sonnet, o1, DeepSeek-R1,
Gemini 2.5 Pro and the late-2026 GPT-6.x / Claude Fable 5.x / Gemini 4.x rows. Because the ECI pool includes
every model released before the row's date, an open model ranked 9th (Qwen3-235B-A22B) is 0.

## Aliases: policy and limits

- **Granularity.** One row per Epoch hub group. Reasoning-effort and thinking-budget variants of one model are
  aliases of that row: `o3-2025-04-16_high`, `claude-sonnet-4-5-20250929_32K`, LMArena
  `claude-opus-4-1-20250805-thinking-16k`, LiveBench `claude-opus-5-max-effort`, SEAL `GPT 5 max`, ARC
  `GPT-6 Sol - Provider Adapter (Max)`. The merge therefore sees one model and picks one primary score by
  setting. Separately dated snapshots stay separate rows (GPT-4o May/Aug/Nov 2024; Gemini 1.5 Pro Feb/May/Sep
  2024).
- **Moving pointers are never aliases**: `deepseek-chat`, `deepseek-reasoner`, `chatgpt-4o-latest`,
  `gpt-4-turbo`, `gpt-3.5-turbo`, `claude-2`, `claude-instant-1`, `*-latest`. The task's example lists
  `chatgpt-4o-latest` as an alias of gpt-4o-2024-05-13, but that endpoint launched in Aug 2024 and moves
  between snapshots, so it was left out on purpose. Dated forms such as `chatgpt-4o-latest-20250326` are fixed
  snapshots and are kept.
- **Bare names go to the earliest snapshot.** When no row owns a bare key and several snapshot rows claim it,
  the earliest-released row gets it. So "GPT-4o" → May 2024, "Gemini 2.5 Pro" → the Mar 2025 row, and
  "Gemini 2.5 Flash" → Apr 2025. This matches Epoch's database, where "GPT-4o" means the May 2024 release. Size
  parentheticals such as "GPT-2 (355M)" are never resolved this way.
- **Matching rules** for LMArena names and other collectors' names, in order:
  - exact `mkey`
  - a parenthetical turned into a suffix (`GPT-4o (2024-08-06)` → `gpt-4o-2024-08-06`)
  - provider/developer prefix stripped (whitelist only: openrouter/, together/, meta/, qwen/ ...). A user prefix
    such as `GradientAI/` marks a fine-tune and is not stripped.
  - effort or thinking words stripped
  - instruct/chat/-it/bf16/fp8 stripped, only when the source's `model_org` agrees with the row's org
  - 32 hand-checked LMArena keys (`CURATED_ARENA` in the script)

  Deliberately not done: matching with the date stripped (it maps `qwen-max-0919` onto Qwen2.5-Max and
  `reka-core-20240904` onto Reka Core of Apr 2024, which would date later snapshots too early); stripping a bare
  `-200K` (Yi-6B-200K is a separate checkpoint); stripping `-Reasoning` (Nemotron-H-8B-Reasoning and
  Phi-4-reasoning are separate models). Every non-exact match is in `build_log.json` (`lmarena_nonexact_matches`,
  `leaderboard_alias_matches`).
- **Coverage check.** These are the names the merge would resolve against this registry, using `merge.py`'s
  exact and date-stripped lookup. Across all non-OpenLLM `data/normalized` files, 61% of distinct model names
  resolve, and 78% of names whose `model_org` is a target lab. Most of the rest are fine-tunes, agent scaffolds
  around a model ("R-MCTS w/ GPT-4o"), reward or ASR models, or tokens like "LLaMA-I 65B" that no rule can map
  safely.

## Known problems

1. **`pipeline/merge.py:mkey` conflates distinct models.** This registry works around it, but the merge will
   still mis-resolve some leaderboard names:
   - It strips `-preview`/`-latest` at the end. A leaderboard's `o1-preview` resolves to **o1** (Dec 2024)
     instead of row `o1-preview 2024-09-12`, and the same happens for `QwQ-32B-Preview` → QwQ-32B and
     `Mistral Large 4 Preview` → Mistral Large 4.
   - It drops parentheticals. SEAL's `Gemini 1.5 Pro (May 2024)` resolves to the Feb 2024 row, and LMArena's
     `GPT-4o (2024-08-06)` to the May row.
   - It drops `+` and `.`. `command-r` resolves to Command R+, and `OPT-1.3B` collides with `opt-13b`.

   Suggested fix: try an exact case-insensitive string match against `aliases` + `aliases_conflicting` before
   `mkey`, and make `mkey` keep "+" and turn parentheticals into suffixes. The 119 dropped collisions are listed
   in `build_log.json`.
2. **Release dates.** The Epoch hub and the Epoch database disagree by more than a week for 43 rows. The hub
   date is used and the other is kept in `release_date_epoch_db`. Some hub groups mix two versions under one
   date (24 groups have several dates; the earliest is used). For example, "GPT-4 Turbo (Nov 2023)" holds both
   gpt-4-1106-preview and gpt-4-0125-preview, and "Command R+" (hub date 2024-08-30) also carries the Apr 2024
   database row.
3. **Base and instruct checkpoints of open families** often share one row (Epoch database granularity: "Llama
   2-7B" covers -hf and -chat-hf). Separate Instruct/Thinking checkpoints (Qwen3-VL, Qwen3-Next) map to one row
   unless Epoch has a separate row.
4. **`training_cutoff`** is sparse (85 rows, LMArena table only).
5. **Coverage gaps.** Some notable models exist only on leaderboards (`unmatched_lmarena.csv`). Examples:
   `qwen2.5-plus-1127`, `amazon-nova-experimental-chat-*`, the `grok-4.20` betas, `mai-1-preview`,
   `minimax-m1` (ambiguous between M1-40k and M1-80k), and Gemma 3n E4B. They have no source release date, so
   they were not added.
6. `family`, `base_or_chat` and `is_reasoning` are rule-based labels, not source data. The rules are in the
   script.
