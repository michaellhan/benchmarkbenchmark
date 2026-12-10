# terminalbench — Terminal-Bench official leaderboards (2.0, 2.1, 3.0, 4.0, 4.1)

Fetched 2026-12-10 by `pipeline/collect/terminalbench.py` (re-runnable; 5 HTTP POSTs).

## Source
- https://www.tbench.ai/leaderboard/terminal-bench/<version>. The pages are client-rendered; their data comes from a
  public, unauthenticated read endpoint the site's own JavaScript calls:
  `POST https://ofhuhcpkvzjlejydnvyd.supabase.co/functions/v1/leaderboard-read` with `{"package","name"}`
  (pairs hard-coded in the site bundle: terminal-bench/terminal-bench 4-1-0, 4-0-0, 3-0-0;
  terminal-bench/terminal-bench-2-1 main; terminal-bench/terminal-bench-2 2-0). No key or login. Responses saved
  verbatim as `leaderboard_tb_<version>.json`. Network quirk: if the site changes its bundle, the (package, name)
  pairs may need updating — the script keeps the last good copy if a fetch fails.
- No robots.txt on tbench.ai (404).

## Normalization (`data/normalized/terminalbench.csv`, 304 rows)
- One row per leaderboard entry (status "display"). `value` = accuracy (task success rate over trials) as a
  fraction; `stderr` only where the source gives `accuracy_stderr` (3.0/4.x); the 95% CI half-width, n_trials,
  successes, pass@k and cost are in notes.
- `model_raw` = the model display label (for multi-model entries on 2.0: the `model_names` joined with " + ");
  `setting` = agent (scaffold), agent org, reasoning effort, agent version.
- `eval_date` = entry `date`. TB 2.0 was "seeded from tbench.ai" and some of its dates (from 2025-06) predate the
  2.0 release — they look like the original submission/model dates; kept as written.
- `vendor_reported = 0` throughout: the source does not record who submitted a run; rows where the agent comes
  from the model's developer (Claude Code + Claude, Codex + GPT, Gemini CLI + Gemini) are flagged in notes.
- `n_items` empty (the leaderboard gives trials, not task counts).
- Model release dates where the source gives `release_date` (3.0/4.x boards; 12 models).

## Not collected
- Terminal-Bench 1.0 / terminal-bench-core 0.1.1 leaderboard (2025): not reachable through the endpoint
  (404 for the names tried) and no longer linked from the site.
