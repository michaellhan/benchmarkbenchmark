"""Write data/raw/vendor_<org>/COLLECTION.md for the open-model vendor sources (stats + provenance + caveats).

Run after vendor_open_parse.py: .venv/bin/python -I pipeline/collect/vendor_open_report.py [org ...]
"""
import csv
import json
import pathlib
import re
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_open_common import ORGS, RAW, ROOT  # noqa: E402

COMMON = """
## Method (shared by all vendor_<org> sources built by `vendor_open_*.py`)

1. `pipeline/collect/vendor_open_fetch.py <org>` lists every Hugging Face repo of the org through the public HF API
   (`/api/models?author=...`, saved as `repos.json`), keeps the repos matching the org's include/exclude filters in
   `vendor_open_common.py` (no quantized/GGUF/AWQ/FP8 copies, no embeddings/rerankers/reward models), and downloads
   each kept repo's `README.md` (`pages/hf__<org>_<repo>.md`). When the `raw/` endpoint is rate-limited it saves the
   rendered model page instead (`pages/hfpage__*.html`, same README rendered to HTML). It also downloads the GitHub
   README of the org's main repos (`pages/gh__*.md`) and the arXiv HTML of the org's tech reports
   (`pages/arxiv__<id>.html`, with `.date` = arXiv first-submission date from the arXiv API and `.url` = the exact
   versioned HTML URL that was read).
2. `vendor_open_parse.py <org>` extracts every markdown pipe table and HTML `<table>` (rowspan/colspan expanded),
   finds which axis holds model names (column headers or first column) by matching known model families, and emits
   one row per numeric cell. Benchmark labels are kept as printed except that metric/shot/tool parentheticals and
   trailing `5-shot`/`pass@1`/`CoT` tokens move to `metric`/`setting` (the printed label is kept in `notes` when it
   changed). Table category rows, the heading path and the table caption go into `notes`; a category such as
   "Thinking Mode" or "Chain-of-Thought" also goes into `setting`.
3. Values: a number printed as `87.3` or `87.3%` becomes 0.873. Rows whose numbers are all <= 1 with 2+ decimals are
   already fractions and are kept as is. Kept raw with `scale=other` (never divided): Elo/ratings (Codeforces
   rating; `scale=elo` for arena-style Elo), MT-Bench/AlignBench and other 0-10 scores, perplexity/BPB, any row or
   column whose values are all <= 10 (unit ambiguous between % and a 0-10 score; known low-score % benchmarks such as
   HLE/AIME/ARC-AGI/SWE are exempt), and WER/CER/ASR or other "lower is better" tables. Cells like `88.5 (90.1)`
   keep the first number and record the parenthetical in notes; `a ± b` keeps `a` and records the ± in notes
   (not copied to `stderr`, since papers mix std, stderr and CIs).
4. `vendor_reported=1` when the column/row model belongs to the org that published the page; numbers about other
   labs' models are kept with `vendor_reported=0` and the note "reported by <vendor> about competitor".
   Identical (model, benchmark, setting, value) rows mirrored across several READMEs are kept once, preferring
   GitHub README, then the earliest HF repo, then arXiv.
5. When a table sits under a "Base model"/"pretrained" heading and the model label does not already say
   base/instruct/chat, the suffix ` (base)` is appended to `model_raw` (noted per row), so base and chat columns that
   share a printed name stay distinct.
6. Dropped on purpose (logged in `parse_log.txt`): columns whose header is not a recognisable model (e.g.
   "Score", "Ours", agent scaffolds such as "Claude Code"/"OpenHands" used as columns, human baselines), Δ/gain
   columns, contamination-analysis tables, red-team/jailbreak and ablation tables, average/overall rows, spec rows
   (params, context length, architecture), cells that are not a single clean number (`53.3 / 63.0`, `1.0/0.0`),
   rows whose benchmark is only a category or language name ("STEM", "Python") unless the caption names the
   benchmark ("Results on MMLU" -> benchmark MMLU, subset STEM).

`eval_date` = the publication date of the page: HF repo creation date for model cards, arXiv first-submission date
for papers, the README's first commit date for GitHub READMEs (GitHub commits API), and the post date for Qwen
blog posts. Model cards and READMEs are edited after release (new rows get added), so for HF and GitHub rows the
true publication date of a given number can be later than `eval_date`.

`source_url` points at the exact file: HF READMEs are pinned to the repo commit sha that was current when listed
(`/blob/<sha>/README.md`), GitHub READMEs to the README's latest commit sha (`.ghmeta`; the branch when that
lookup fails), Qwen blog rows to the blog post URL (the markdown read is its source file in
QwenLM/qwenlm.github.io), arXiv to the versioned HTML. `notes` gives the table's
line number in the saved copy under `pages/`, so every number can be traced.

Re-running: all three scripts are re-runnable weekly. The fetch step is network-bound and Hugging Face rate-limits
anonymous clients per IP (the script honours Retry-After and falls back to rendered pages, but a run shared with
other heavy HF users can take an hour); parse/meta/report are offline and deterministic. The table parser is
generic, so a new README layout can produce rows that need a look: re-run `vendor_open_check.py <org> 30` and read
the printed source rows next to the parsed values.

Known limitations: numbers that exist only as images (bar charts, table screenshots; common in Qwen2.5/Qwen3 blogs,
GLM-4.5/4.6, Kimi k1.5, Mistral launch blogs, DeepSeek-Coder/Math READMEs) are not captured; vendor blogs other
than GitHub/HF/arXiv and the Qwen blog were not scraped. Repos dropped by the include/exclude filters
(vision-language, audio, image/video generation, OCR, guard and reward models) are skipped at parse time too, so the
data is text-LLM centred. Tables that are only PDFs (no arXiv HTML) are not read. A few hard tables get a per-table
column map in `vendor_open_fix.py` (currently the Amazon Nova report, whose arXiv HTML misaligns header cells).
Labels that are specs, costs or speeds rather than benchmarks (FLOPs, heads, tokens/sec, latency, price, GPUs)
are dropped. Model names are as printed, so the same model appears under several
spellings ("DeepSeek-V3", "DeepSeek V3", "DS-V3"); joining them is left to the alias step. Competitor numbers are
often copied from other reports and are not independent evaluations.
"""

LICENSE = """
## Licence / terms

Model cards and READMEs are published by the vendors on Hugging Face/GitHub (each repo's own licence; numbers are
facts reported by the vendor). arXiv HTML is the arXiv-rendered version of the authors' paper (arXiv licence per
paper). Only public pages were read; no logins, keys or CAPTCHAs; HF rate limits were respected.
"""


def main(keys):
    for key in keys:
        cfg = ORGS[key]
        d = RAW / f"vendor_{key}"
        norm = ROOT / "data" / "normalized" / f"vendor_{key}.csv"
        if not norm.exists():
            continue
        rows = list(csv.DictReader(open(norm, encoding="utf-8")))
        pages = sorted(p.name for p in (d / "pages").glob("*") if p.suffix in (".md", ".html"))
        missing = sorted(p.name for p in (d / "pages").glob("*.missing"))
        repos = json.loads((d / "repos.json").read_text()) if (d / "repos.json").exists() else []
        fetched = (d / "fetched_at.txt").read_text().strip() if (d / "fetched_at.txt").exists() else "?"
        by_url = Counter(r["source_url"] for r in rows)
        vr = sum(1 for r in rows if r["vendor_reported"] == "1")
        dates = sorted(r["eval_date"] for r in rows if r["eval_date"])
        vmodels = sorted({r["model_raw"] for r in rows if r["vendor_reported"] == "1"})
        log = (d / "parse_log.txt").read_text() if (d / "parse_log.txt").exists() else ""
        skips = Counter(re.match(r"(SKIP [^\n]*?|ERROR)(?= \S+\.(?:md|html)| arxiv| hf| gh|$)", ln).group(1)
                        if re.match(r"(SKIP|ERROR)", ln) else None for ln in log.split("\n"))
        skips.pop(None, None)
        unknown = log.split("UNKNOWN MODEL HEADERS (dropped):")[-1].strip().split("\n")[:25] if log else []
        out = [f"# vendor_{key}: vendor-reported benchmark numbers from {cfg['org']}", "",
               f"Source id `vendor_{key}`. Built by `pipeline/collect/vendor_open_fetch.py`, `vendor_open_parse.py`, "
               f"`vendor_open_meta.py` (shared with the other open-model vendors). Fetched: {fetched} "
               f"(collection run 2026-12-10).", "",
               "## What is here", "",
               f"- `data/normalized/vendor_{key}.csv`: {len(rows)} rows, {vr} with vendor_reported=1 "
               f"({len(vmodels)} distinct {cfg['org']} model labels), "
               f"{len({r['model_raw'] for r in rows})} model labels and "
               f"{len({r['benchmark_raw'] for r in rows})} benchmark labels in total; eval_date range "
               f"{dates[0] if dates else '?'} .. {dates[-1] if dates else '?'}.",
               f"- `repos.json`: HF API listing of {', '.join(cfg['authors'])} ({len(repos)} repos).",
               f"- `pages/`: {len(pages)} saved pages (HF READMEs, rendered HF pages, GitHub READMEs, arXiv HTML); "
               f"{len(missing)} kept repos had no README (`*.missing`).",
               "- `parse_log.txt`: every skipped table/row and the dropped column headers.",
               "- Model metadata for this org's open-weight repos is in `data/meta/models_vendor_open.csv`.", "",
               "## Pages that produced rows", ""]
        for u, n in by_url.most_common():
            out.append(f"- {n:5d}  {u}")
        out += ["", "## Skipped tables/rows (counts)", ""]
        for k, n in skips.most_common():
            out.append(f"- {n}  {k}")
        out += ["", "Most frequent dropped column headers (not recognised as models):", ""]
        out += [f"    {u}" for u in unknown if u.strip()]
        extra = d / "COLLECTION_extra.md"
        if extra.exists():
            out += ["", extra.read_text().strip()]
        ver = d / "COLLECTION_verification.md"  # manual spot-check results (vendor_open_verify.py)
        if ver.exists():
            out += ["", ver.read_text().strip()]
        out += [COMMON, LICENSE]
        (d / "COLLECTION.md").write_text("\n".join(out) + "\n")
        print("wrote", d / "COLLECTION.md")


if __name__ == "__main__":
    main(sys.argv[1:] or list(ORGS))
