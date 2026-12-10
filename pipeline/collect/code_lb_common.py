"""Shared helpers for the coding-leaderboard collectors (swebench, livecodebench, aider, bigcodebench,
evalplus, terminalbench). Column orders follow docs/SCHEMA.md exactly."""
from __future__ import annotations

import csv
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
NORM = ROOT / "data" / "normalized"
META = ROOT / "data" / "meta"
ITEMS = ROOT / "data" / "items"

SCORE_COLS = [
    "source", "model_raw", "model_org", "benchmark_raw", "subset", "metric", "value", "scale", "stderr",
    "n_items", "setting", "eval_date", "vendor_reported", "source_url", "notes",
]
# models_code.csv: SCHEMA columns in order, plus a trailing `source` column (which collector the row came from).
MODEL_COLS = [
    "model_raw", "org", "release_date", "open_weights", "params_b", "active_params_b", "training_compute_flop",
    "training_cutoff", "is_reasoning", "base_or_chat", "is_merge_or_finetune", "url",
]
MODEL_COLS_OUT = MODEL_COLS + ["source"]
CONTAM_COLS = [
    "benchmark_id", "evidence_type", "model", "value_original", "value_clean", "gap", "n_items_clean",
    "source_url", "notes",
]


def fmt(v, nd=6):
    if v is None:
        return ""
    if isinstance(v, float):
        s = f"{v:.{nd}f}".rstrip("0").rstrip(".")
        return s if s not in ("", "-0") else "0"
    return str(v)


def pct_to_frac(v):
    if v is None or v == "":
        return None
    return round(float(v) / 100.0, 6)


def write_csv(path: Path, cols, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="raise")
        w.writeheader()
        for r in rows:
            w.writerow({c: fmt(r.get(c)) for c in cols})
    os.replace(tmp, path)


def write_models(source: str, rows):
    """Replace this source's rows in data/meta/models_code.csv (other sources' rows are kept)."""
    path = META / "models_code.csv"
    keep = []
    if path.exists():
        with open(path, encoding="utf-8") as f:
            keep = [r for r in csv.DictReader(f) if r.get("source") != source]
    out = keep + [dict(r, source=source) for r in rows]
    out.sort(key=lambda r: (r["source"], r["model_raw"].lower()))
    write_csv(path, MODEL_COLS_OUT, out)


def build_models_code():
    with open(META / "models_code.csv", encoding="utf-8") as f:
        return sum(1 for _ in csv.DictReader(f))


def git(repo: Path, *args, check=True) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=check, capture_output=True, text=True).stdout


def git_bytes(repo: Path, *args) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True).stdout


def ensure_clone(url: str, dest: Path, sparse: list[str] | None = None, depth1=False, branch=None):
    """Blobless clone (or fetch if present). Returns the repo path."""
    if not (dest / ".git").exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        cmd = ["git", "clone", "-q", "--filter=blob:none", "--no-checkout"]
        if depth1:
            cmd += ["--depth", "1"]
        subprocess.run(cmd + [url, str(dest)], check=True)
    else:
        subprocess.run(["git", "-C", str(dest), "fetch", "-q", "origin"] + (["--depth", "1"] if depth1 else []),
                       check=True)
    head = branch or git(dest, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").strip().split("/", 1)[1]
    if sparse is not None:
        subprocess.run(["git", "-C", str(dest), "sparse-checkout", "set", "--no-cone", *sparse], check=True)
        subprocess.run(["git", "-C", str(dest), "checkout", "-q", "-B", head, f"origin/{head}"], check=True)
    return dest, head


def file_history(repo: Path, path: str, ref="HEAD"):
    """[(commit_hash, YYYY-MM-DD commit date)] oldest first, for one path."""
    out = git(repo, "log", ref, "--format=%H %cs", "--", path)
    hist = [tuple(l.split()) for l in out.splitlines() if l.strip()]
    return list(reversed(hist))
