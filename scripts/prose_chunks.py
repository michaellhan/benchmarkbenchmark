"""Plain-text chunks of every piece of human-facing prose (site pages, README, report), read from a git ref or the
working tree, for detector checks (scripts/pangram_check.py) and the prose lint.

    .venv/bin/python scripts/prose_chunks.py [--ref HEAD] > chunks.json
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str, ref: str | None) -> str:
    if ref:
        return subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{path}"], capture_output=True, text=True).stdout
    p = ROOT / path
    return p.read_text() if p.exists() else ""


def from_html(s: str) -> str:
    s = re.sub(r"(?s)\{%.*?%\}|\{\{.*?\}\}", " ", s)
    s = re.sub(r"(?s)<(script|style|svg)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?s)<(select|input|button|table)[^>]*>.*?</\1>|<input[^>]*>", " ", s)
    s = re.sub(r"<(p|li|h\d|div|tr|br)[^>]*>", "\n", s)
    return clean(html.unescape(re.sub(r"<[^>]+>", " ", s)))


def from_md(s: str) -> str:
    s = re.sub(r"(?s)\$\$.+?\$\$", " ", s)
    s = re.sub(r"\\\(.+?\\\)", "x", s)
    s = re.sub(r"(?s)```.*?```", " ", s)
    s = re.sub(r"^\|.*\|$", " ", s, flags=re.M)  # tables
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"[*_`#>]+", "", s)
    return clean(s)


def from_tex(s: str) -> str:
    s = re.sub(r"(?m)(?<!\\)%.*$", "", s)
    s = re.sub(r"(?s)\\begin\{(equation|align|table|figure|tabular)\*?\}.*?\\end\{\1\*?\}", " ", s)
    s = re.sub(r"(?s)\$\$.+?\$\$|\\\[.+?\\\]", " ", s)
    s = re.sub(r"\$[^$]+\$", "x", s)
    s = re.sub(r"\\(cite[pt]?|ref|label|eqref|input|include|url)\{[^}]*\}", "", s)
    s = re.sub(r"\\(textbf|emph|textit|texttt|section|subsection|paragraph|caption|href\{[^}]*\})\*?\{([^}]*)\}", r"\2", s)
    s = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", " ", s)
    s = s.replace("~", " ").replace("``", '"').replace("''", '"').replace("--", "–")
    return clean(re.sub(r"[{}]", "", s))


def clean(s: str) -> str:
    s = re.sub(r"[ \t]+", " ", s)
    return "\n".join(l.strip() for l in s.splitlines() if len(l.strip().split()) >= 3)


def chunks(ref: str | None) -> list[dict]:
    out = []
    site = "\n".join(from_html(read(f"web/templates/{t}.html", ref)) for t in ("rank", "forecast", "map", "bench"))
    out.append({"id": "site-pages", "text": site})
    meth = read("docs/METHODOLOGY.md", ref)
    parts = re.split(r"(?m)^## ", meth)
    intro = parts[0]
    for p in parts[1:]:
        title = p.splitlines()[0].strip()
        out.append({"id": "methodology:" + title[:30], "text": from_md(p)})
    out.insert(1, {"id": "methodology:intro", "text": from_md(intro)})
    out.append({"id": "data-page", "text": from_md(read("docs/DATA.md", ref))})
    out.append({"id": "readme", "text": from_md(read("README.md", ref))})
    for t in ("abstract", "report", "methods", "results", "conclusion"):
        out.append({"id": f"report:{t}", "text": from_tex(read(f"report/{t}.tex", ref))})
    for c in out:
        c["words"] = len(c["text"].split())
    return [c for c in out if c["words"] >= 40]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default=None, help="git ref to read (default: working tree)")
    a = ap.parse_args()
    print(json.dumps(chunks(a.ref), indent=1, ensure_ascii=False))
