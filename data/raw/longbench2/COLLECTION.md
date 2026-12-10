# LongBench v2 (source id `longbench2`)

Fetched 2026-12-10 by `pipeline/collect/longbench2.py` from https://longbench2.github.io/ (`index.html`, static table)
plus `first_seen_dates.json` (first commit of index.html in github.com/longbench2/longbench2.github.io listing each
model+date row -> eval_date).
Columns: Model (🧠 = reasoning -> is_reasoning), org, Params, Context, Date (model version date -> release_date),
Overall/Easy/Hard/Short/Medium/Long accuracy %, each without and with CoT (setting "no CoT" / "w/ CoT").
Rows "Human" (53.7) and "Random" (25.0) are excluded. Two GPT-4o versions share a name, so their model_raw gets the
date appended. n_items not stated in the table.
