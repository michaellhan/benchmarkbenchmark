# Benchmark registry — collection notes

Output: `data/meta/benchmarks_registry.csv` (330 benchmarks, columns as in docs/SCHEMA.md).
Built on 2026-12-10 by `pipeline/collect/registry.py` from the hand-curated seed `pipeline/collect/registry_seed.py`.

## How it is built

The seed lists each benchmark's id, name, aliases, category, answer format, flags and *where* each fact comes
from. The script then fetches or reads the facts and records the source of each in `notes`
(`release_date: ...`, `n_items: ...`).

| fact | source (priority) |
|---|---|
| `release_date` | earliest of: arXiv v1 date (arXiv API `published`, or the `[v1]`/"Submitted on" line of the arxiv.org abstract page when the API returns 429), Epoch AI `benchmark_metadata.csv` `release_date` (from `data/raw/epoch/`, CC-BY 4.0), MathArena competition config `date` (from `data/raw/matharena/`), a launch page read for this registry (`data/raw/registry/pages/`), GitHub repo `created_at`. Ties cite arXiv. Exceptions: `hf_date` entries (SWE-bench Lite, AlpacaEval 1, RealWorldQA) use the HF dataset `createdAt`, because the linked paper predates the dataset; FrontierMath v2 / Tier 4 snapshots use Epoch's snapshot date. MMMLU and GraphWalks have no paper: HF `createdAt` / Epoch. When sources disagree by more than 31 days the notes say "dates differ: ..." (ARC-AGI-2, Chatbot Arena, FrontierMath). |
| `paper_url` | `https://arxiv.org/abs/<id>` when there is an arXiv paper, else the launch page / ACL Anthology page. Every fetched arXiv title was checked against the benchmark (`arxiv_titles.tsv`, all 234 match). |
| `n_items_test` | HF datasets-server `/size` row count of the named split (cached in `hf_size/`), else a count stated in the paper abstract (read from the cached abstract) or launch page, else MathArena `n_problems`. A few counts are from paper bodies (GPQA Diamond 198 / Extended 546, MT-Bench 80, WebArena 812, XSTest 450, MMMU-Pro 1730, TheAgentCompany 175, GSM1k 1250, Arena-Hard 500); each row's notes name the source. Splits used are the ones reported in practice (e.g. HellaSwag/WinoGrande/CommonsenseQA validation, MMMU validation, MathVista testmini). |
| `chance_level` | explicit in seed > Epoch `random_baseline` > derived from `answer_format` (mcN → 1/N; exact/numeric/code_exec/agentic_env/llm_judge/human_pref → 0). Left empty for mixed/variable formats (`other`) with no Epoch baseline. |
| `license` | HF dataset card `license` (from `hf_api/`) only; empty elsewhere. |
| `human_baseline` | only values read from the paper abstract or launch page (GPQA, TruthfulQA, WinoGrande, PIQA, HellaSwag, GAIA, WebArena, OSWorld, SimpleBench 83.7% from simple-bench.com) plus MMLU's 89.8% expert estimate from the MMLU paper. |
| `label_error_rate` | MMLU 0.0649 (MMLU-Redux abstract); SWE-bench full 0.683 (share of 1,699 annotated samples OpenAI filtered out as underspecified/unfair tests, from the SWE-bench Verified post, page cached in `pages/`). Nothing else filled: the HLE FutureHouse audit (~29% of sampled chem/bio answers) is a subset estimate and is only mentioned in notes. |
| flags | `test_set_public` / `private_holdout` / `dynamic_refresh` / `canary_string` are curated from the papers/launch pages. Empty means unknown, not 0. `canary_string` is 1 only where known (BIG-bench, BBH, GPQA, HLE, BrowseComp, Terminal-Bench, AgentHarm) and 0 only for well-known old datasets without one. |

`answer_format` uses `mcN` for N-way multiple choice (mc2, mc3, mc4, mc5, mc6, mc10), extending SCHEMA.md's
mc2/mc4/mc10 list so that `chance_level` = 1/N is self-describing.

`aliases` (~1,100 in total, `|`-separated) include the id, spelling variants, the vendor/leaderboard spellings
found in `data/normalized/*.csv` at build time (including odd ones such as `SWE-bench Verified]`), and generated
shot variants (`MMLU (5-shot)`, `MMLU 5-shot`, `MMLU (5-shot, CoT)`, `MMLU (CoT)`) for the classic few-shot
benchmarks. The script checks that no alias maps to two ids after case/punctuation normalisation (lowercase, keep
only `a-z0-9+τ²∞`); there are no collisions.

Generic names are mapped to their parent: `GPQA` → `gpqa` (most 2024+ vendor tables mean Diamond; map to
`gpqa_diamond` when the source says so), `MATH` → `math` (2024+ vendors often mean MATH-500), `HMMT` alone is
not an alias (it is ambiguous across years), `tau-bench` retail/airline and `tau2-bench` domains → use `subset`.

## Files here

- `arxiv/` — arXiv API responses (`batch_*.xml`) and arxiv.org abstract pages (`abs_*.html`) used when the API
  rate-limited (429) during this run.
- `hf_api/`, `hf_size/` — HF Hub dataset metadata and datasets-server split sizes.
- `hf_files/alpaca_eval.json` — the AlpacaEval eval set (805 rows), counted because the dataset uses a loading
  script that datasets-server no longer reads.
- `github/` — GitHub API repo metadata (NIAH repo creation date).
- `pages/` — launch pages read for non-arXiv facts (SWE-bench Verified post, Aider polyglot/edit/refactor pages,
  simple-bench.com, Google NQ post, LMSYS arena and multimodal-arena posts, xlang OSWorld-Verified post,
  tbench.ai and arcprize.org pages that gave no usable date).
- `arxiv_titles.tsv` — seed id → fetched arXiv title and v1 date (for checking ids).
- `unmatched_benchmark_names.csv` — `(source, benchmark_raw)` pairs in `data/normalized/` that match no
  registry name/alias even after dropping parenthesised settings (2,201 pairs at build time; most are HELM
  sub-scenarios/MMLU subjects, vendor category rows like "Coding"/"Reasoning", and 2026 vendor-internal evals).
  Use it to pick the next benchmarks to add.
- `problems.txt` — build warnings (empty at the end of this run).

## Re-running (weekly)

`.venv/bin/python -I pipeline/collect/registry.py` — uses the caches and only fetches what is missing, so it
re-runs quickly and without network trouble once the caches exist; `--offline` skips all network calls;
`--refresh` re-downloads everything (slow: arXiv rate-limits hard, the first run needed retries and the
abstract-page fallback). Epoch and MathArena facts come from those collectors' raw folders, so run them first.
New benchmarks are added by appending `B(...)` lines to `registry_seed.py`.

## Left out / known problems

- No `release_date` for 17 entries where no date was read from a source: Aider code editing and refactoring,
  AMC 2023, ARC-AGI-3 (preview vs full launch unclear), Arena-Hard v2.0, MCP Atlas, Nexus, Terminal-Bench
  2.0/3.0/4.0, LMArena Agent and Document arenas, and pre-arXiv classics (IMDB, PTB, WebQuestions, Winograd WSC,
  WMT14). Fill them from a launch page when one is checked.
- Competition benchmarks (AIME, HMMT, USAMO, ...) use MathArena's config `date`, which is the last day of the
  competition for AIME (both 2024 sittings share 2024-02-07). SMT 2025's config date (2025-12-05) is later than
  the competition itself; kept as written and flagged in notes.
- `n_items_test` is filled for 96 benchmarks; the rest were left empty rather than taken from memory. Notable
  gaps: TruthfulQA MC chance level, BBQ/ToxiGen sizes, CMMLU (HF loading script), Terminal-Bench 2.0 (89 tasks is
  widely quoted but was not confirmed on the fetched page).
- `license` only comes from HF dataset cards (29 rows).
- Codeforces Elo is one id for all vendor-reported Codeforces ratings (first LLM use: AlphaCode, Feb 2022);
  vendor contest sets differ, so values are not comparable across reports.
- Epoch-only 2026 benchmarks (CursorBench, FrontierCode, SpireClimb, ...) carry Epoch's release date and
  `paper_url` = the Epoch data zip; their formats/flags are mostly unknown.
- Arena-style entries (`human_pref`) have `chance_level` 0 by convention; scores are Elo (scale `elo`).
