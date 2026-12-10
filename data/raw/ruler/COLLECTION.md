# RULER (source id `ruler`)

Fetched 2026-12-10 by `pipeline/collect/ruler.py` from github.com/NVIDIA/RULER `README.md` (Apache-2.0) and its git
history (`first_seen_dates.json`: first README commit listing each model row -> eval_date; upper bound if the row
label changed over time).
Columns parsed: 4K..128K scores and Avg. (subset empty); weighted averages skipped. Claimed and effective length in
notes. Names ending in `*` are "results reported by authors" (README notes) -> vendor_reported = 1 (Jamba-1.5-large,
Qwen2.5-1M, Qwen3, EXAONE 4.0, FILM-7B). model_raw = link text + size, e.g. "Llama3.1 (70B)".
The Llama2 baseline row (4K only) is kept for 4K.
