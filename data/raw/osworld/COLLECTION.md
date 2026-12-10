# OSWorld (source id `osworld`)

Fetched 2026-12-10 by `pipeline/collect/osworld.py` (re-runnable). Files the os-world.github.io page loads:
- `osworld_verified_results.xlsx` (static/data/): OSWorld-Verified runs checked by the OSWorld team. Columns: Model,
  Institution, Approach type, Max steps, a11y tree, coding action, multiple rollout, Date, Success rate,
  Success/Total, per-app "x/n" (chrome, gimp, libreoffice_*, multi_apps, os, thunderbird, vlc, vs_code).
- `self_reported_results.xlsx`: the original/self-reported board, one sheet per observation type (Screenshot,
  A11y_tree, Screenshot_A11y_tree, Set-of-Mark), with free-text dates ("Oct 26–Nov 4, 2026" -> end date).
Parsed with a small built-in xlsx reader (no openpyxl in the venv).

Normalized: benchmark "OSWorld-Verified" (overall rows subset empty, per-app rows subset = app, value = x/n) and
"OSWorld" (subset = observation sheet). n_items from Success/Total. Several verified rows share model+settings+date
(separate runs); the sheet row is in notes. Entries are mostly agent systems wrapping a model.
