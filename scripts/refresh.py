"""Re-run the collectors for live leaderboards, keeping the old CSV whenever a collector fails or shrinks.

Used by the weekly GitHub Action. Frozen sources (Open LLM Leaderboard, HELM, developer reports) are not re-run.
A collector's output is kept only if it exits 0 and every CSV it owns still has at least 90% of its old rows.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NORM = ROOT / "data" / "normalized"
LIVE = {
    "epoch": ["epoch", "epoch_external"],
    "lmarena": ["lmarena"],
    "livebench": ["livebench"],
    "swebench": ["swebench"],
    "livecodebench": ["livecodebench"],
    "aider": ["aider"],
    "arcagi": ["arcagi"],
    "matharena": ["matharena"],
    "seal": ["seal"],
    "bfcl": ["bfcl"],
    "terminalbench": ["terminalbench"],
    "tau2": ["tau2"],
    "osworld": ["osworld"],
    "hle": ["hle"],
    "evalplus": ["evalplus"],
    "bigcodebench": ["bigcodebench"],
}


def rows(p: Path) -> int:
    return sum(1 for _ in p.open(encoding="utf-8", errors="replace")) - 1 if p.exists() else 0


def main() -> int:
    only = set(sys.argv[1:])
    report = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, outs in LIVE.items():
            if only and name not in only:
                continue
            paths = [NORM / f"{o}.csv" for o in outs]
            before = {p: rows(p) for p in paths}
            for p in paths:
                if p.exists():
                    shutil.copy2(p, Path(tmp) / p.name)
            try:
                r = subprocess.run([sys.executable, "-I", str(ROOT / "pipeline" / "collect" / f"{name}.py")],
                                   cwd=ROOT, timeout=900, capture_output=True, text=True)
                ok, why = r.returncode == 0, f"exit {r.returncode}"
            except subprocess.TimeoutExpired:
                ok, why = False, "timeout"
            after = {p: rows(p) for p in paths}
            shrunk = [p.name for p in paths if after[p] < 0.9 * before[p]]
            if ok and not shrunk:
                report.append(f"{name}: ok ({sum(before.values())} -> {sum(after.values())} rows)")
                continue
            for p in paths:
                b = Path(tmp) / p.name
                if b.exists():
                    shutil.copy2(b, p)
            report.append(f"{name}: kept old data ({why}{', shrank: ' + ', '.join(shrunk) if shrunk else ''})")
    print("\n".join(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
