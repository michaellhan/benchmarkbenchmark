"""Run every coding-leaderboard collector, then merge their model metadata into data/meta/models_code.csv.

    .venv/bin/python -I pipeline/collect/code_leaderboards_all.py [source ...]

Sources: swebench livecodebench aider bigcodebench evalplus terminalbench (default: all). Each collector is
independent; a failure in one is reported and the others still run. livecodebench reads ~140 cached file versions
(about a minute of CPU); run the whole thing under `heavy` on this Mac.
"""
from __future__ import annotations

import importlib
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import code_lb_common as C  # noqa: E402

ALL = ["swebench", "livecodebench", "aider", "bigcodebench", "evalplus", "terminalbench"]


def main(argv):
    failed = []
    for name in argv or ALL:
        try:
            importlib.import_module(name).main()
        except Exception:
            traceback.print_exc()
            failed.append(name)
    n = C.build_models_code()
    print(f"models_code.csv: {n} rows; failed: {failed or 'none'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
