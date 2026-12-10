# ARC Prize leaderboard (source id `arcagi`)

Fetched 2026-12-10 by `pipeline/collect/arcagi.py` (re-runnable, plain JSON, no quirks).

Files are the JSON the https://arcprize.org/leaderboard page loads (see `data.js`):
`https://arcprize.org/media/data/{evaluations,models,datasets,providers}.json` and
`/media/data/leaderboard/v{1,2,3}.json` (pre-joined copies, kept for provenance).

Normalized: one row per (model entry, dataset): datasets v1_Semi_Private (ARC-AGI-1), v1_Public_Eval, v2_Semi_Private
(ARC-AGI-2), v2_Public_Eval, v2_Private_Eval, v3_Semi_Private (ARC-AGI-3). `subset` = ARC dataset id, value = score
(fraction). setting = ARC modelType (CoT, Base LLM, CoT + Synthesis, Refinement, Custom, ...). Notes: modelId, cost
per task, hidden-on-site flag, Kaggle-competition entries, human baselines (provider "Human"), tooltip notes.
source_url = the entry's resultsUrl when given (else the leaderboard page).

Caveats
- No eval dates in the data; eval_date empty. models_other.csv has `modelReleaseDate` as release_date (for Kaggle and
  custom systems this is the competition/system date, not a base-model release).
- One display name can map to several ARC model ids (e.g. "Grok 4 (Refinement)" from two different authors);
  modelId in notes tells them apart.
- n_items left empty (task counts per dataset are not in these files).
- ARC-AGI-3 scores are ARC's own aggregate (game-level), kept as given in 0-1.
