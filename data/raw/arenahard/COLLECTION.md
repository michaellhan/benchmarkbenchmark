# Arena-Hard-Auto (source id `arenahard`)

Fetched 2026-12-10 by `pipeline/collect/arenahard.py` from github.com/lmarena/arena-hard-auto (raw files):
- `leaderboard__arena_hard_leaderboard_20240731.csv`: Arena-Hard-v0.1 (GPT-4-Turbo judge, baseline gpt-4-0314),
  score + 95% interval + date column (2024-07-31). stderr = interval width / 3.92.
- `README.md`: Arena-Hard-v2.0-Preview console tables (hard prompts with Gemini-2.5 judge [official] and with GPT-4.1
  judge; creative writing with ensemble judges). No dates (v2.0 announced 2025-04-23 per README news) -> eval_date empty.
- `misc__past_leaderboards.md`: "Arena-Hard-v0.1 (Style Control)" table, header "(Updated: 11/14)" -> 2024-11-14
  (year from context). Its second, unlabeled table is skipped (configuration not stated).
Scores are win rates vs the configuration's baseline (a 50.0 (-0/+0) row is the baseline itself).
The LMArena HF space also has `arena_hard_auto_leaderboard_v0.1.csv` (lmarena collector's folder); possible overlap.
