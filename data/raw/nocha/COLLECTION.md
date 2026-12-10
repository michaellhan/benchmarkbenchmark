# NoCha (source id `nocha`)

Fetched 2026-12-10 by `pipeline/collect/nocha.py` (re-runnable; git history walk is quick).
- `data.json`, `script.js`, `index.html` from https://novelchallenge.github.io/. data.json has per claim-pair results
  per model (correct / incorrect / no_prediction); script.js has `modelMetadata` (display name, developer, checkpoint,
  context size, notes).
- `first_seen_dates.json`: first commit of data.json (github.com/novelchallenge/novelchallenge.github.io) containing
  each model key -> eval_date. The file history starts 2024-06-22, so models present at creation get that date.

Normalized: pair-level accuracy = correct / attempted (no_prediction excluded), exactly the site's formula; n_items =
attempted pairs; binomial stderr. Item level: `data/items/nocha/nocha.parquet` (model_raw, item_id = pair id, correct).
The hidden "bm25-gpt4o-top25" retrieval baseline is excluded. Many models attempted fewer pairs (books longer than
their context); compare with care. The dataset itself is private (copyrighted novels).
