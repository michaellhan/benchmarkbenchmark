"""Prose lint: fails on the hard AI-writing tells listed in docs/STYLE.md.

Checks the hand-written prose (Methodology, Data, README, page templates, report .tex) plus any extra strings the
site build passes in (the front-page finding cards). Data fields and generated tables are not linted.

    .venv/bin/python scripts/prose_lint.py          # hard rules; exit 1 on any hit
    .venv/bin/python scripts/prose_lint.py --vale   # also run Vale's ai-tells package (advisory, needs `vale`)

A line that must keep a flagged phrase (a quoted paper title, say) goes in scripts/prose_lint_allow.txt as an exact
substring of the offending sentence.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prose_chunks import ROOT, from_html, from_md, from_tex  # noqa: E402

SOURCES = {
    "docs/METHODOLOGY.md": from_md,
    "docs/DATA.md": from_md,
    "README.md": from_md,
    **{f"web/templates/{t}.html": from_html for t in ("base", "rank", "forecast", "map", "bench", "prose")},
    **{f"report/{t}.tex": from_tex for t in ("report", "abstract", "methods", "results", "conclusion")},
}

WORDS = lambda *ws: r"\b(?:" + "|".join(ws) + r")\b"  # noqa: E731

RULES: list[tuple[str, re.Pattern, str]] = [
    ("em-dash", re.compile("—"), "use a comma, period or parentheses"),
    ("rhetorical-question", re.compile(r"[A-Za-z)][?](?=\s|$)"), "state the point instead of asking it"),
    ("colon-reveal", re.compile(
        r"(?i)\b(?:matters|here's (?:the|what|why|how)[^:]{0,20}|the (?:answer|result|catch|point|upshot|kicker|twist|"
        r"takeaway|short version|bottom line|key insight|truth|problem|reason|trick|lesson)(?: is| here)?):"),
     "fold the reveal into a normal sentence"),
    ("not-x-but-y", re.compile(r"(?i)\bnot (?:just|only|merely|simply)\b[^.;]{0,80}\bbut\b|"
                               r"\b(?:isn't|is not|aren't|are not) about\b[^.;]{0,60}\bit's about\b"),
     "say what it is, without the contrast setup"),
    ("x-not-y", re.compile(r"\b\w+, not (?:a |an |the )?\w+(?: \w+)?\.(?:\s|$)"), "drop the trailing contrast"),
    ("signpost", re.compile(r"(?i)" + WORDS(
        "importantly", "crucially", "notably", "interestingly", "ultimately", "essentially", "fundamentally",
        "it(?:'s| is) worth noting", "it(?:'s| is) important to note", "the central question", "on purpose",
        "for real", "let's", "in short", "in summary", "in conclusion", "simply put", "at its core", "in essence",
        "the key insight", "here's the thing", "make no mistake", "the short version", "needless to say")),
     "delete the signpost"),
    ("ai-vocabulary", re.compile(r"(?i)" + WORDS(
        "delve[sd]?", "delving", "landscape", "tapestry", "leverag(?:e|es|ed|ing)", "seamless(?:ly)?", "holistic",
        "pivotal", "underscor(?:e|es|ed|ing)", "testament", "realm", "intricate", "multifaceted", "navigat(?:e|es|ing)",
        "embark", "unlock(?:s|ed|ing)?", "harness(?:es|ed|ing)?", "foster(?:s|ed|ing)?", "showcas(?:e|es|ed|ing)",
        "elevat(?:e|es|ed|ing)", "paramount", "nuanced", "vibrant", "meticulous(?:ly)?", "game-changer",
        "cutting-edge", "groundbreaking", "plays? a (?:crucial|key|vital|pivotal) role", "a myriad", "myriad of",
        "ever-evolving", "in today's", "rapidly evolving", "stands? as")),
     "use a plain word"),
]


def allowlist() -> list[str]:
    p = ROOT / "scripts" / "prose_lint_allow.txt"
    if not p.exists():
        return []
    return [l.strip() for l in p.read_text().splitlines() if l.strip() and not l.startswith("#")]


def check_text(text: str, where: str, allow: list[str] | None = None) -> list[str]:
    allow = allowlist() if allow is None else allow
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        if any(a in line for a in allow):
            continue
        for name, rx, fix in RULES:
            for m in rx.finditer(line):
                lo, hi = max(0, m.start() - 40), min(len(line), m.end() + 40)
                hits.append(f"{where}:{n}: {name}: ...{line[lo:hi]}... ({fix})")
    return hits


def lint(extra: dict[str, str] | None = None) -> list[str]:
    allow = allowlist()
    hits: list[str] = []
    for rel, conv in SOURCES.items():
        p = ROOT / rel
        if p.exists():
            raw = re.split(r"(?m)^#+ References\b|\\bibliography\b", p.read_text())[0]  # cited titles are not ours
            hits += check_text(conv(raw), rel, allow)
    for where, text in (extra or {}).items():
        hits += check_text(text, where, allow)
    return hits


def vale() -> int:
    """Advisory run of Vale's ai-tells package over the Markdown sources. Never fails the build."""
    if not shutil.which("vale"):
        print("prose-lint: vale not installed, skipping the advisory ai-tells pass", file=sys.stderr)
        return 0
    subprocess.run(["vale", "sync"], cwd=ROOT, capture_output=True)
    r = subprocess.run(["vale", "--no-exit", "--output=line", "docs/METHODOLOGY.md", "docs/DATA.md", "README.md"],
                       cwd=ROOT, capture_output=True, text=True)
    out = r.stdout.strip()
    if out:
        print(f"prose-lint: Vale ai-tells (advisory, {len(out.splitlines())} notes):")
        print(out)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vale", action="store_true", help="also run Vale's ai-tells package (advisory)")
    a = ap.parse_args()
    hits = lint()
    for h in hits:
        print(h)
    if a.vale:
        vale()
    if hits:
        print(f"prose-lint: {len(hits)} AI-writing tells (rules in docs/STYLE.md)", file=sys.stderr)
        return 1
    print("prose-lint: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
