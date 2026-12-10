# MathArena (source id `matharena`)

Fetched 2026-12-10 by `pipeline/collect/matharena.py` (re-runnable; `--offline` re-parses saved files).

- `index.html` (https://matharena.ai/): competition ids from `data-competition-id` buttons, deprecated flags.
- `competition_tables/<id>.json`: https://matharena.ai/competition_tables/<id> (the JSON the site's own JS loads;
  fields `table` and `problem_table`, both HTML fragments). 56 competitions/sets. ~63 MB in total (gitignore).
- `models.html` (https://matharena.ai/models): model list with release dates (fallback for release_date).
- `github/configs/**.yaml` + `github_tree.json`: github.com/eth-sri/matharena `configs/competitions/*` (competition
  `date`, `n_problems`) and `configs/models/*` (model `date` = release date, `other_params.creator/open/parameters`).

Normalized: `data/normalized/matharena.csv` — accuracy per (model config, competition); stderr = the site's 95% CI
half-width / 1.96. n_items = `n_problems` from the competition config (empty for smallmath/overall sets).
Notes carry the competition date, the site's contamination warning ("model released after competition release"),
deprecated flag and cost per problem.

Left out / caveats
- 25 rows whose accuracy cell is `data-predicted="yes"` (IRT-estimated scores for questions MathArena did not run)
  are excluded: not measured numbers.
- eval_date is empty: the site does not give run dates. A model is evaluated after both its release (models_other.csv)
  and the competition date (notes), so eval date >= max of the two.
- "MathArena Overall (...)" rows are the site's aggregates over a set of competitions (redundant with the parts).
- Competitions in the repo but not on the site (AIME 2024, HMMT Feb 2024, USAMO 2024) have no tables and are absent.
- Per-problem cells in `problem_table` only carry colour classes (green/red/...), not exact fractions, so no
  item-level parquet was produced. Item-level outputs exist on HF (`MathArena/*_outputs`) but were not downloaded
  (HF rate-limited this IP during collection).
- Model names keep the site's effort suffix, e.g. "GPT-5.2 (high)". Licence: site terms; repo is MIT.
