"""Vendor-reported benchmark numbers from xAI (Grok-0/1 -> Grok 4.7).

Inputs: data/raw/vendor_xai/pages/ (x.ai/news/* pages; x.ai now redirects to spacexsi.com/news/*).
Tables are HTML tables or div grids; charts carry their exact values in aria-labels / figcaptions.
Run: .venv/bin/python -I pipeline/collect/vendor_xai.py
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_gmx_core import (ROOT, _push, chart_strings, finalize, make_rows, page_date,  # noqa: E402
                             page_url, parse_chart_items, write_csv, load_tables, clean_label, parse_value)

SRC = "vendor_xai"


def F(slug):
    return f"x.ai_news_{slug}.html"


SPECS = [
    dict(file=F("grok"), table=0, roles={0: "bench"},
         notes="from 'Announcing Grok' (Grok-1 launch); shot counts are given per cell"),
    dict(file=F("grok"), table=1, roles={0: "bench"},
         notes="human-graded; Hungarian national high school finals in mathematics (May 2023), graded by the authors"),
    dict(file=F("grok-1.5"), table=0, roles={0: "bench"}),
    dict(file=F("grok-1.5v"), table=0, roles={0: "bench"},
         bench_map={"MMMU Multi-discipline": "MMMU", "Mathvista Math": "MathVista", "AI2D Diagrams": "AI2D",
                    "TextVQA Text reading": "TextVQA", "ChartQA Charts": "ChartQA", "DocVQA Documents": "DocVQA",
                    "RealWorldQA Real-world understanding": "RealWorldQA"},
         notes="AI2D footnote: for samples missing annotations such as A, B, C the source applies its own handling "
               "(see page)"),
    dict(file=F("grok-2"), table=0, roles={0: "bench"},
         model_notes={"Grok-2 mini": "source footnote ‡: Grok-2 MMLU, MMLU-Pro, MMMU and MathVista evaluated 0-shot CoT",
                      "Grok-2": "source footnote ‡: Grok-2 MMLU, MMLU-Pro, MMMU and MathVista evaluated 0-shot CoT",
                      "GPT-4 Turbo": "source footnote *: GPT-4-Turbo and GPT-4o scores are from the May 2024 release",
                      "GPT-4o": "source footnote *: GPT-4-Turbo and GPT-4o scores are from the May 2024 release",
                      "Claude 3 Opus": "source footnote †: Claude 3 Opus / 3.5 Sonnet scores from the June 2024 release",
                      "Claude 3.5 Sonnet": "source footnote †: Claude 3 Opus / 3.5 Sonnet scores from the June 2024 release"},
         bench_map={"MATH": "MATH"},
         notes="MATH is maj@1, HumanEval is pass@1 (source footnotes § ¶)"),
    dict(file=F("grok-3"), table=0, roles={0: "bench"}, setting="non-reasoning (no Think)",
         notes="table compares against other non-reasoning models"),
    dict(file=F("grok-4-fast"), table=0, roles={0: "bench"}, effort_split=True, setting="pass@1"),
    dict(file=F("grok-4-fast"), table=1, roles={0: "bench"}, effort_split=True, setting="pass@1; native tool use / search",
         notes="X Browse is an internal xAI benchmark (multihop search and browsing on X)"),
    dict(file=F("grok-4-1-fast"), table=0, roles={0: "bench"}, effort_split=True,
         bench_map={"Research-Eval Reka Score": "Research-Eval Reka", "FRAMES Score": "FRAMES",
                    "X Browse Score": "X Browse"},
         notes="X Browse is an internal xAI benchmark; Grok 4.1 Fast run with the Agent Tools API"),
    dict(file=F("grok-4-6"), table=0, roles={0: "bench"}, effort_split=True,
         unit_by_bench=[(r"AA Intelligence Index", "pct")],
         notes="competitor figures drawn from the respective developers' published system cards or leaderboards "
               "(per source)"),
    dict(file=F("grok-4-7"), table=0, roles={0: "bench"}, effort_split=True,
         bench_map={"Software engineering CursorBench 4.0": "CursorBench 4.0",
                    "Software engineering DeepSWE v1.1": "DeepSWE v1.1",
                    "Electrical engineering EEBench": "EEBench",
                    "Multi-hour office work AA Briefcase v1.1": "AA Briefcase v1.1",
                    "Multi-hour terminal work Terminal-Bench 4.0": "Terminal-Bench 4.0",
                    "Legal work Harvey Legal Agent Benchmark": "Harvey Legal Agent Benchmark",
                    "Clinical reasoning HealthBench Professional": "HealthBench Professional"}),
]

# Charts: (file, prefix of the chart string, benchmark, setting, unit, notes)
CHARTS = [
    (F("grok-2"), "Overall Elo scores on Chatbot Arena:", "Chatbot Arena (LMSYS) Overall Elo", "", "elo",
     "LMSYS leaderboard snapshot quoted by xAI; interval = 95% CI"),
    (F("grok-3"), "AIME’25:", "AIME 2025", "", "pct", ""),
    (F("grok-3"), "AIME’24:", "AIME 2024", "", "pct", ""),
    (F("grok-3"), "GPQA:", "GPQA Diamond", "", "pct", "chart title: Graduate-Level Google-Proof Q&A (Diamond)"),
    (F("grok-3"), "LCB:", "LiveCodeBench (10/1/2024 - 2/1/2025)", "code generation", "pct", ""),
    (F("grok-3"), "MMMU:", "MMMU", "", "pct", ""),
    (F("grok-3"), "Elo scores on Chatbot Arena:", "Chatbot Arena (LMSYS) Elo", "", "elo",
     "leaderboard snapshot quoted by xAI; interval = 95% CI"),
    (F("grok-4"), "State of the art:", "Humanity's Last Exam", "full set (April 3, 2025)", "pct", ""),
    (F("grok-4"), "GPQA:", "GPQA", "", "pct", ""),
    (F("grok-4"), "LiveCodeBench (Jan - May):", "LiveCodeBench (Jan - May)", "", "pct", ""),
    (F("grok-4"), "USAMO 2025:", "USAMO 2025", "", "pct", ""),
    (F("grok-4"), "HMMT 2025:", "HMMT 2025", "", "pct", ""),
    (F("grok-4"), "AIME’25:", "AIME 2025", "", "pct", ""),
    (F("grok-4"), "ARC-AGI-2:", "ARC-AGI-2", "", "pct", ""),
    (F("grok-4-1"), "LMArena Text Leaderboard:", "LMArena Text (style control)", "", "elo",
     "LMArena snapshot quoted by xAI; interval = 95% CI"),
    (F("grok-4-1"), "EQ-Bench:", "EQ-Bench (Elo, normalized)", "", "elo", ""),
    (F("grok-4-1"), "Creative Writing v3:", "Creative Writing v3 (Elo, normalized)", "", "elo", ""),
    (F("grok-4-1"), "Hallucination Rate:", "Hallucination Rate", "non-reasoning, with web search tools", "lower",
     "xAI internal: macro-average % of atomic claims with major/minor errors; lower is better"),
    (F("grok-4-1"), "FActScore:", "FActScore (error rate)", "non-reasoning, with web search tools", "lower",
     "as charted by xAI: lower is better"),
    (F("grok-4-1-fast"), "Multi Turn Acc:", "Berkeley Function Calling v4", "", "pct", "subset=Multi Turn Acc"),
    (F("grok-4-1-fast"), "Multi Turn Long Context:", "Berkeley Function Calling v4", "", "pct",
     "subset=Multi Turn Long Context"),
    (F("grok-4-5"), "Benchmark bar charts of model scores.", None, "", "pct",
     "competitor figures drawn from the respective developers' published system cards or leaderboards (per source)"),
    (F("grok-4-6"), "AA Intelligence scores by model. AA Intelligence Index:", "AA Intelligence Index", "", "pct",
     "Artificial Analysis Intelligence Index points / 100"),
    (F("grok-4-7"), "Professional knowledge work scores by model. Elo score:", "GDPval (professional knowledge work)", "",
     "elo", "chart captioned 'GDPval, AA Briefcase, and EEBench scores'; this panel is the GDPval Elo"),
]

# Multi-metric charts "Model: Score (%) 95%, Thinking tokens 5.7k; ..." -> (file, caption, benchmark, metric key)
MULTI = [
    (F("grok-4-fast"), 0, "AIME 2024", "no tools; intelligence-density chart", "Score (%)"),
    (F("grok-4-fast"), 1, "AIME 2025", "no tools; intelligence-density chart", "Score (%)"),
    (F("grok-4-fast"), 2, "HMMT 2025", "no tools; intelligence-density chart", "Score (%)"),
    (F("grok-4-fast"), 3, "GPQA Diamond", "intelligence-density chart", "Score (%)"),
    (F("grok-4-fast"), 4, "Artificial Analysis Intelligence Index", "", "Artificial Analysis Intelligence Index"),
    (F("grok-4-1-fast"), 0, "τ²-bench Telecom", "", "Score (%)"),
    (F("grok-4-1-fast"), 1, "Berkeley Function Calling v4", "overall accuracy", "Overall Accuracy (%)"),
]

SETTING_PAT = re.compile(r"^(?P<m>.*?)\s+(?P<s>w/ .*)$")
PAREN_SETTING = re.compile(r"^(?P<m>.*?)\s*\((?P<s>think|high|medium|low|max|xhigh|non-reasoning|"
                           r"non reasoning|no reasoning|thinking|minimal|reasoning)\)$", re.I)


def split_model(label):
    s = []
    m = SETTING_PAT.match(label)
    if m:
        label, s0 = m.group("m"), m.group("s")
        s.append(s0)
    m = PAREN_SETTING.match(label)
    if m:
        label = m.group("m")
        s.insert(0, m.group("s"))
    return label.strip(), s


def chart_rows(log):
    rows = []
    for fname, prefix, bench, setting, unit, notes in CHARTS:
        strs = [x for x in chart_strings(SRC, fname) if x.startswith(prefix)]
        if not strs:
            log.append(f"NO CHART {fname} {prefix}")
            continue
        body = strs[0][len(prefix):].strip()
        url, date = page_url(SRC, fname), page_date(SRC, fname)
        if bench is None:
            # grok-4-5 combined caption: "Name (desc): items. Name2: items. ..."
            body = re.sub(r"\s*Competitor figures are drawn.*$", "", body)
            for seg in re.split(r"(?<=%)\.\s+", body):
                if ":" not in seg:
                    continue
                name, items = seg.split(":", 1)
                bname = re.sub(r"\s*\(.*\)$", "", name).strip()
                desc = re.findall(r"\((.*)\)$", name.strip())
                emit_items(rows, fname, url, date, bname, "; ".join(desc), unit, notes, items.rstrip("."), log)
            continue
        subset = ""
        n2 = notes
        if notes.startswith("subset="):
            subset, n2 = notes[len("subset="):], ""
        emit_items(rows, fname, url, date, bench, setting, unit, n2, body, log, subset=subset)
    for fname, idx, bench, setting, key in MULTI:
        strs = [x for x in chart_strings(SRC, fname) if re.match(r"^[^:;]+: [^;]*\(", x) and ";" in x]
        if idx >= len(strs):
            log.append(f"NO MULTI {fname} {idx}")
            continue
        url, date = page_url(SRC, fname), page_date(SRC, fname)
        for part in strs[idx].split(";"):
            if ":" not in part:
                continue
            mlabel, rest = part.split(":", 1)
            m = re.search(re.escape(key) + r"\s+(-?\d[\d,]*(?:\.\d+)?)(%?)", rest)
            if not m:
                log.append(f"MULTI parse fail {fname} {part!r}")
                continue
            v = float(m.group(1).replace(",", ""))
            emit_one(rows, fname, url, date, bench, setting, "pct", "", mlabel.strip(), v, bool(m.group(2)), "",
                     log)
    return rows


def emit_items(rows, fname, url, date, bench, setting, unit, notes, body, log, subset=""):
    for model, v, pct, rest in parse_chart_items(body):
        if v is None:
            log.append(f"CHART item unparsed {fname} {bench}: {model!r}")
            continue
        emit_one(rows, fname, url, date, bench, setting, unit, notes, model, v, pct, rest, log, subset)


FOOTNOTES = {
    (F("grok-4-1-fast"), "Gemini 3 Pro"): "source footnote *: Gemini 3 Pro's score is an estimate provided by an "
                                          "independent evaluator, pending official results",
}


def emit_one(rows, fname, url, date, bench, setting, unit, notes, model, v, pct, rest, log, subset=""):
    mname, msets = split_model(clean_label(model))
    if "*" in model and (fname, mname) in FOOTNOTES:
        notes = "; ".join(x for x in [notes, FOOTNOTES[(fname, mname)]] if x)
    sets = [x for x in [setting] + msets if x]
    stderr = ""
    n = [notes] if notes else []
    secondary = None
    if rest:
        mci = re.match(r"\((-?\d+(?:\.\d+)?) to (-?\d+(?:\.\d+)?)\)", rest)
        mcons = re.match(r"\((-?\d+(?:\.\d+)?) (cons@\d+)\)", rest)
        if mci:
            lo, hi = float(mci.group(1)), float(mci.group(2))
            stderr = round((hi - lo) / 2 / 1.96, 4)
            n.append(f"95% CI {lo:g} to {hi:g}; stderr = half-width / 1.96")
        elif mcons:
            secondary = (float(mcons.group(1)), mcons.group(2))
        else:
            sets.append(rest.strip("()"))
    if unit == "elo":
        value, scale, metric = v, "elo", "elo"
    elif unit == "lower":
        value, scale, metric = round(v / 100, 6), "other", "error_rate"
        n.append("fraction, lower is better")
    else:
        if v > 100:
            log.append(f"CHART >100 {fname} {bench} {model} {v}")
            return
        value, scale, metric = round(v / 100, 6), "fraction", ""
        if not pct:
            n.append("chart value read as percent")
    spec = {"file": fname, "eval_date": date, "notes": "; ".join(n), "metric": metric, "subset": subset}
    pv = {"extra": "", "value": v}
    _push(rows, spec, SRC, "xAI", url, mname, model, bench, bench, {"notes": "; ".join(sets)}, value, scale,
          metric, stderr, "", pv, [])
    if secondary:
        sv, k = secondary
        spec2 = dict(spec)
        _push(rows, spec2, SRC, "xAI", url, mname, model, bench, bench, {"notes": "; ".join(sets + [k])},
              round(sv / 100, 6), "fraction", metric, "", "", pv, [])


def leaderboard_rows(log):
    """LMArena leaderboard tables embedded in the Grok 4 Fast post."""
    rows = []
    fname = F("grok-4-fast")
    tables = load_tables(SRC, fname)
    url, date = page_url(SRC, fname), page_date(SRC, fname)
    for ti, bench in ((2, "LMArena Search Arena"), (3, "LMArena Text Arena")):
        g = tables[ti]["grid"]
        h = [clean_label(x) for x in g[0]]
        mi, si, ci = h.index("Model"), h.index("Score"), h.index("95% CI")
        for r in g[1:]:
            pv = parse_value(r[si])
            if not pv or pv.get("value") is None:
                continue
            ciw = re.findall(r"\d+(?:\.\d+)?", r[ci])
            stderr = round(float(ciw[0]) / 1.96, 4) if ciw else ""
            n = ["LMArena snapshot quoted by xAI"]
            if ciw:
                n.append(f"stderr = ±{ciw[0]} 95% CI / 1.96")
            if "Preliminary" in r[si]:
                n.append("marked Preliminary")
            spec = {"file": fname, "eval_date": date, "notes": "; ".join(n), "metric": "elo"}
            _push(rows, spec, SRC, "xAI", url, clean_label(r[mi]), r[mi], bench, bench, {}, pv["value"], "elo",
                  "elo", stderr, "", {"extra": ""}, [])
    return rows


TEXT_CLAIMS = [
    # exact sentences on the page; value is read from the sentence by regex below
    (F("grok-code-fast-1"), r"On the full subset of SWE-Bench-Verified, grok-code-fast-1 scored (\d+(?:\.\d+)?)% using our own internal harness",
     "grok-code-fast-1", "SWE-Bench Verified", "full subset; xAI internal harness", "resolved_rate"),
]


def text_rows(log):
    rows = []
    for fname, pat, model, bench, setting, metric in TEXT_CLAIMS:
        h = re.sub(r"<[^>]+>", "", page_text_raw(fname))
        h = re.sub(r"\s+", " ", h)
        m = re.search(pat, h)
        if not m:
            log.append(f"NO TEXT CLAIM {fname} {bench}")
            continue
        v = float(m.group(1))
        spec = {"file": fname, "eval_date": page_date(SRC, fname), "notes": "stated in post text", "metric": metric}
        _push(rows, spec, SRC, "xAI", page_url(SRC, fname), model, model, bench, bench, {"notes": setting},
              round(v / 100, 6), "fraction", metric, "", "", {"extra": ""}, [])
    return rows


def page_text_raw(fname):
    return (ROOT / "data" / "raw" / SRC / "pages" / fname).read_text(encoding="utf-8", errors="replace")


def main():
    cache, log, rows = {}, [], []
    for sp in SPECS:
        rows.extend(make_rows(SRC, sp, cache, log))
    rows.extend(chart_rows(log))
    rows.extend(leaderboard_rows(log))
    rows.extend(text_rows(log))
    rows = finalize(rows)
    write_csv(ROOT / "data" / "normalized" / f"{SRC}.csv", rows)
    (ROOT / "data" / "raw" / SRC / "parse_log.txt").write_text("\n".join(log) + "\n")
    print(len(rows), "rows;", len(log), "log lines")


if __name__ == "__main__":
    main()
