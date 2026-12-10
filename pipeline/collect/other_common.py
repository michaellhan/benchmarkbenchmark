"""Shared helpers for the "other third-party leaderboards" collectors
(matharena, arcagi, seal, hle, bfcl, alpacaeval, arenahard, mtbench, ...).

Every collector in this family imports this module, writes data/normalized/<id>.csv
in the SCHEMA.md column order, and contributes rows to data/meta/models_other.csv.
"""
from __future__ import annotations

import csv
import os
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
NORM = ROOT / "data" / "normalized"
META = ROOT / "data" / "meta"

SCORE_COLS = [
    "source", "model_raw", "model_org", "benchmark_raw", "subset", "metric", "value", "scale",
    "stderr", "n_items", "setting", "eval_date", "vendor_reported", "source_url", "notes",
]
MODEL_COLS = [
    "model_raw", "org", "release_date", "open_weights", "params_b", "active_params_b",
    "training_compute_flop", "training_cutoff", "is_reasoning", "base_or_chat",
    "is_merge_or_finetune", "url",
]
# models_other.csv carries an extra leading column so rows from different leaderboards
# can be told apart (the same model_raw string may mean different things per source).
MODELS_OTHER_COLS = ["source"] + MODEL_COLS

UA = {"User-Agent": "benchmarkbenchmark-collector/0.1 (research; public leaderboard data)"}


def raw_dir(source: str) -> Path:
    d = RAW / source
    d.mkdir(parents=True, exist_ok=True)
    return d


def fetch(url: str, dest: Path, *, refresh: bool = True, sleep: float = 0.3, timeout: int = 90) -> Path:
    """Download url to dest (overwrites when refresh=True)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and not refresh:
        return dest
    r = requests.get(url, headers=UA, timeout=timeout)
    r.raise_for_status()
    dest.write_bytes(r.content)
    time.sleep(sleep)
    return dest


def fnum(x):
    """Parse a number like '87.3%', '87.3', '—', 'N/A' -> float or None (no rescaling)."""
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).strip().replace(",", "")
    s = s.rstrip("%").strip()
    if s in ("", "-", "—", "N/A", "NA", "nan", "None", "null"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def fmt(v):
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:.6g}"
    return str(v)


def write_scores(source: str, rows: list[dict]) -> Path:
    NORM.mkdir(parents=True, exist_ok=True)
    out = NORM / f"{source}.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=SCORE_COLS, extrasaction="raise")
        w.writeheader()
        for r in rows:
            r = {k: fmt(r.get(k)) for k in SCORE_COLS}
            r["source"] = source
            w.writerow(r)
    return out


def write_models(source: str, rows: list[dict]) -> Path:
    """Replace this source's rows in data/meta/models_other.csv (other sources' rows are kept)."""
    META.mkdir(parents=True, exist_ok=True)
    out = META / "models_other.csv"
    keep = []
    if out.exists():
        with out.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("source") != source:
                    keep.append(r)
    seen = set()
    new = []
    for r in rows:
        k = r.get("model_raw")
        if not k or k in seen:
            continue
        seen.add(k)
        rr = {c: fmt(r.get(c)) for c in MODELS_OTHER_COLS}
        rr["source"] = source
        new.append(rr)
    allrows = sorted(keep + new, key=lambda r: (r["source"], r["model_raw"]))
    tmp = out.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=MODELS_OTHER_COLS)
        w.writeheader()
        w.writerows(allrows)
    os.replace(tmp, out)
    return out


ORG_HINTS = [
    ("gpt", "OpenAI"), ("o1", "OpenAI"), ("o3", "OpenAI"), ("o4", "OpenAI"), ("chatgpt", "OpenAI"),
    ("davinci", "OpenAI"), ("openai", "OpenAI"),
    ("claude", "Anthropic"), ("anthropic", "Anthropic"),
    ("gemini", "Google"), ("gemma", "Google"), ("palm", "Google"), ("bard", "Google"),
    ("llama", "Meta"), ("meta-", "Meta"),
    ("mistral", "Mistral"), ("mixtral", "Mistral"), ("codestral", "Mistral"), ("magistral", "Mistral"),
    ("ministral", "Mistral"), ("devstral", "Mistral"),
    ("qwen", "Alibaba"), ("qwq", "Alibaba"), ("deepseek", "DeepSeek"), ("grok", "xAI"),
    ("glm", "Zhipu AI"), ("chatglm", "Zhipu AI"), ("kimi", "Moonshot AI"), ("moonshot", "Moonshot AI"),
    ("yi-", "01.AI"), ("phi-", "Microsoft"), ("command", "Cohere"), ("cohere", "Cohere"),
    ("nemotron", "NVIDIA"), ("minimax", "MiniMax"), ("hunyuan", "Tencent"), ("ernie", "Baidu"),
    ("doubao", "ByteDance"), ("internlm", "Shanghai AI Lab"),
    ("amazon", "Amazon"), ("nova-", "Amazon"), ("granite", "IBM"), ("jamba", "AI21"),
    ("reka", "Reka"), ("step-", "StepFun"), ("vicuna", "LMSYS"), ("starling", "Nexusflow"),
]


def guess_org(name: str) -> str:
    """Org only from unambiguous name prefixes; empty if unsure."""
    n = (name or "").lower()
    for k, org in ORG_HINTS:
        if n.startswith(k) or f"/{k}" in n or f" {k}" in n:
            return org
    return ""


def read_xlsx(path) -> dict:
    """Minimal .xlsx reader (no openpyxl): {sheet_name: [[cell, ...], ...]} with shared strings
    resolved; numbers returned as float, everything else as str."""
    import re as _re
    import zipfile
    import xml.etree.ElementTree as ET
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
          "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
    z = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in root.findall("m:si", ns):
            shared.append("".join(t.text or "" for t in si.iter(f"{{{ns['m']}}}t")))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    rmap = {r.get("Id"): r.get("Target") for r in rels}
    out = {}
    for sh in wb.find("m:sheets", ns):
        rid = sh.get(f"{{{ns['r']}}}id")
        target = rmap[rid].lstrip("/")
        if not target.startswith("xl/"):
            target = "xl/" + target
        root = ET.fromstring(z.read(target))
        rows = []
        for row in root.iter(f"{{{ns['m']}}}row"):
            cells = {}
            for c in row.findall("m:c", ns):
                ref = c.get("r")
                col = 0
                for ch in _re.match(r"[A-Z]+", ref).group(0):
                    col = col * 26 + (ord(ch) - 64)
                t = c.get("t")
                v = c.find("m:v", ns)
                if t == "s" and v is not None:
                    val = shared[int(v.text)]
                elif t == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter(f"{{{ns['m']}}}t"))
                elif v is not None:
                    try:
                        val = float(v.text)
                    except (TypeError, ValueError):
                        val = v.text
                else:
                    val = None
                cells[col - 1] = val
            if cells:
                rows.append([cells.get(i) for i in range(max(cells) + 1)])
        out[sh.get("name")] = rows
    return out


def excel_date(v) -> str:
    """Excel serial number or date-like string -> YYYY-MM-DD ('' if unknown)."""
    import datetime as _dt
    import re as _re
    if v is None:
        return ""
    if isinstance(v, float) and 20000 < v < 80000:
        return (_dt.date(1899, 12, 30) + _dt.timedelta(days=int(v))).isoformat()
    s = str(v).strip()
    m = _re.match(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    return ""


def git_first_seen(repo_url: str, path: str, extract, branch: str = "HEAD") -> tuple[dict, str]:
    """Blobless-clone repo_url to a temp dir and walk the history of `path` oldest->newest.
    extract(text) -> iterable of keys found in that version. Returns ({key: first commit date
    YYYY-MM-DD}, head_commit). Only the versions of `path` are downloaded."""
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", repo_url, td], check=True)

        def g(*a):
            return subprocess.run(["git", "-C", td, *a], check=True, capture_output=True, text=True).stdout
        head = g("rev-parse", branch).strip()
        seen = {}
        for line in g("log", "--reverse", "--format=%H %ad", "--date=short", branch, "--", path).splitlines():
            if not line.strip():
                continue
            h, d = line.split()
            try:
                txt = g("show", f"{h}:{path}")
            except subprocess.CalledProcessError:
                continue
            try:
                keys = list(extract(txt))
            except Exception:
                continue
            for k in keys:
                seen.setdefault(k, d)
        return seen, head
