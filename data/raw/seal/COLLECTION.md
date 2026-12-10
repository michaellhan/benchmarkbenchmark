# Scale AI SEAL / Scale Labs leaderboards (source id `seal`)

Fetched 2026-12-10 by `pipeline/collect/seal.py` (re-runnable; depends on the Next.js RSC page format, so check after
site redesigns). robots.txt allows /leaderboard (disallows /api/, which we do not touch).

- `sitemap.xml` (https://labs.scale.com/sitemap.xml) -> 43 leaderboard slugs; `pages/<slug>.html` =
  https://labs.scale.com/leaderboard/<slug>; `leaderboard_index.html` = /leaderboard (gives each slug's display name).
- Each page embeds its rows as JSON inside `self.__next_f.push` (`"entries":[...]` or `"variants":[{key,label,entries}]`).
  Entry fields: model, version, rank, score, confidenceInterval_upper (95% CI half-width), createdAt, company,
  contaminationMessage, deprecated, calibrationError (HLE).

Normalized: includes Humanity's Last Exam (full, text-only, diamond, preview), MultiChallenge, MASK, Fortress,
EnigmaEval, VISTA, MCP Atlas, SWE-Bench Pro (public/private, v2 full/hard), SWE Atlas, RLI, PRBench, TutorBench,
HiL-Bench, AudioMultiChallenge, VTB, MultiNRC, PropensityBench, SciPredict, the 2024-era Coding/Math/Instruction
Following/Tool Use/Adversarial Robustness/language boards, and new 2026 boards.
- Boards whose scores all lie in 0-100 -> value = score/100 (scale fraction), stderr = CI half-width/100/1.96.
- Arabic, Chinese, Coding, Japanese, Spanish boards are Elo-style ratings (scores ~600-1250) -> scale `elo`.
- eval_date = createdAt (when Scale added the row). 248 rows have createdAt 2025-03-05, a bulk-import timestamp
  shared by every pre-2025 board; for those eval_date is left empty (noted).
- vendor_reported = 0 (Scale runs the evals; some boards are on private held-out sets).
- `subset` = tab label (e.g. Large/Small, Finance/Legal, Public/Private, Full/HARD).

Caveats
- Some boards list the same model name twice with different scores and no configuration label (noted per row).
- SWE Atlas appears both as one page with tabs and as three older standalone pages (sweatlas-qna/-refactoring/-tw)
  with different numbers/dates; both are kept with their own source_url.
- Model names are Scale's display names (often with effort level), org = Scale's `company` field title-cased.
