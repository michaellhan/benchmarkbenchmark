# aider — Aider LLM leaderboards

Fetched 2026-12-10 by `pipeline/collect/aider.py` (re-runnable, git fetch only).

## Source
- `aider_repo/` — sparse depth-1 clone of https://github.com/Aider-AI/aider (commit 5dc9490bb3, 2026-05-22),
  only `aider/website/_data/*.yml`. These YAML files are the data behind https://aider.chat/docs/leaderboards/
  (polyglot + legacy code editing) and /docs/leaderboards/refactor.html. Licence Apache-2.0.

## Normalization (`data/normalized/aider.csv`, 524 rows)
- Benchmarks: "Aider polyglot" (225 Exercism exercises in C++/Go/Java/JS/Python/Rust; Dec 2024 →),
  "Aider code editing" (133 Exercism Python exercises; the original leaderboard, 2023-11 → 2024-12),
  "Aider refactoring" (89 refactors).
- Metrics: `pass_rate_2` (solved within two tries; the 2nd try sees the failing tests — the leaderboard's headline)
  and `pass_rate_1` (first try). Refactoring has only `pass_rate_1`.
- `eval_date` = the entry's `date`; `n_items` = `test_cases` actually run (notes flag partial runs);
  `setting` = edit format, editor model (architect mode), reasoning effort / thinking tokens, the exact aider
  command, and aider version. `model_raw` = the YAML `model` string (often includes the effort/think setting).
- Besides the three main files, the blog-experiment files (o1_polyglot_leaderboard, qwen3_leaderboard, o1_results,
  architect, r1_architect, code-in-json, quant, sonnet-fine, deepseek-down, qwq) are included when their suite is
  identifiable (total_tests or test_cases exactly 225/133/89); notes say "not on the main leaderboard page".
  Duplicate `dirname`s are kept once (main leaderboard wins). 4 experiment runs with 132 or 94 test cases were
  skipped (suite ambiguous). Repeated runs of the same model/setting remain as separate rows (distinct dirname).
- Model release dates: only where the YAML has `released`/`_released` (40 models).

## Caveats
- Entries removed from the YAML files in the past are not recovered (git history not walked).
