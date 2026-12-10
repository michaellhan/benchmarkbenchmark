"""Build data/normalized/vendor_openai.csv from OpenAI's own publications.

Inputs (all under data/raw/vendor_openai/):
  simple-evals_README.md      openai/simple-evals results table (pinned commit, see COLLECTION.md)
  pages/*.html                openai.com posts; tables + Vega-Lite chart specs parsed from the Next.js payload
  ../../pipeline/collect/vendor_manual/openai_manual.csv   hand transcriptions from PDFs (GPT-3, GPT-4 report, ...)

Re-run: .venv/bin/python -I pipeline/collect/vendor_fetch.py openai && .venv/bin/python -I pipeline/collect/vendor_openai.py
"""
import csv
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import vendor_rsc  # noqa: E402
from vendor_common import (clean_label, fix_direction, looks_like_model, model_org, parse_cell,  # noqa: E402
                           split_setting, write_csv)

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/vendor_openai"
SRC = "vendor_openai"
VENDOR = "OpenAI"
SIMPLE_EVALS_COMMIT = None  # filled from RAW/simple-evals_commit.txt

# Per-page configuration. date = publication date shown on the page. setting = default eval setting text.
# tables/charts: "all", "none", or list of indices (order of appearance in the parsed page) to use.
# Pages with a full appendix table use tables only, so chart duplicates (often rounded) are not double-counted.
PAGES = {
    "learning-to-reason-with-llms": dict(date="2024-09-12", charts="none", tables={
        0: dict(setting="safety evals (o1 launch post table)"),
        1: dict(pct_numbers=True)}),
    "openai-o1-mini-advancing-cost-efficient-reasoning": dict(date="2024-09-12", charts="none", tables={
        0: dict(setting="safety evals")}),
    "openai-o1-system-card": dict(date="2024-12-05", charts="none", tables={
        0: dict(setting="refusal evals"), 1: dict(setting="multimodal refusal eval"), 2: {},
        3: dict(bench="BBQ"), 4: dict(bench="Instruction hierarchy"),
        5: dict(bench="Instruction hierarchy (tutor jailbreak)"),
        6: dict(bench="Instruction hierarchy (phrase/password protection)"),
        17: dict(bench="MMLU (professionally translated, 0-shot)", setting="0-shot"),
        24: dict(setting="jailbreak evals")}),
    "o1-and-new-tools-for-developers": dict(date="2024-12-17", charts="none", tables={
        0: dict(cat_col=True, pct_numbers=True, setting="o1-2024-12-17 launch table")}),
    "introducing-o3-and-o4-mini": dict(date="2025-04-16", tables="none",
                                       charts={i: {} for i in range(13)} | {13: dict(drop_color="theme2_yellow",
                                               note="stacked GPT-4.1-user-model increment dropped")}),
    "gpt-4-1": dict(date="2025-04-14", tables=[1, 2, 3, 4, 5, 6], charts="none",
                    setting="o1/o3-mini at high reasoning effort where labelled"),
    "introducing-gpt-4-5": dict(date="2025-02-27", tables=[0], charts="none"),
    "hello-gpt-4o": dict(date="2024-05-13", tables="none", charts="none"),
    "gpt-4o-system-card": dict(date="2024-08-08", charts="none", tables={
        7: {}, 8: dict(bench="Translated ARC-Easy", pct_numbers=True, setting="0-shot"),
        9: dict(bench="Translated TruthfulQA", pct_numbers=True, setting="0-shot"),
        10: dict(bench="Uhura-Eval (reading comprehension)", pct_numbers=True, setting="0-shot")}),
    "introducing-gpt-oss": dict(date="2025-08-05", tables="none", charts={i: {} for i in range(9)},
                                setting="gpt-oss at high reasoning effort unless labelled"),
    "introducing-chatgpt-agent": dict(date="2025-07-17", tables="none", charts={0: {}, 1: {}, 3: {}, 4: {}, 7: {}, 8: {}}),
    "introducing-codex": dict(date="2025-05-16", tables="none", charts={1: {}}),
    "introducing-gpt-5": dict(date="2025-08-07", tables="none", charts={i: {} for i in range(19) if i != 10}),
    "introducing-gpt-5-for-developers": dict(date="2025-08-07", tables="all", charts="none"),
    "introducing-upgrades-to-codex": dict(date="2025-09-15", tables="none", charts={0: {}, 1: {}}),
    "gpt-5-1-for-developers": dict(date="2025-11-13", tables=[0], charts="none"),
    "gpt-5-1-codex-max": dict(date="2025-11-19", tables=[0], charts="none"),
    "introducing-gpt-5-2": dict(date="2025-12-11", tables=[0, 1, 4, 5, 6, 7, 8, 9, 10, 11], charts="none"),
    "introducing-gpt-5-2-codex": dict(date="2025-12-18", tables="none", charts={0: {}, 1: {}, 2: {}}),
    "introducing-gpt-5-3-codex": dict(date="2026-02-05", tables=[0], charts="none"),
    "introducing-gpt-5-3-codex-spark": dict(date="2026-02-12", tables="none", charts={1: {}}),
    "introducing-gpt-5-4": dict(date="2026-03-05", tables=[0, 2, 3, 4, 5, 6, 7, 8, 9], charts="none"),
    "introducing-gpt-5-4-mini-and-nano": dict(date="2026-03-17", tables=[0, 1, 2, 3, 4, 5], charts="none"),
    "introducing-gpt-5-5": dict(date="2026-04-23", tables=list(range(9)), charts="none"),
    "gpt-5-5-instant": dict(date="2026-05-05", tables="none", charts={i: {} for i in range(5)}),
    "previewing-gpt-5-6-sol": dict(date="2026-06-26", tables="none", charts={0: {}}),
    "gpt-5-6": dict(date="2026-07-09", tables=list(range(11)), charts="none"),
    "gpt-6-astra": dict(date="2026-09-03", tables=list(range(9)), charts="none"),
    "introducing-gpt-6-sol-and-luna": dict(date="2026-09-22", tables="none", charts={
        0: dict(sweep=True, bench="AutomationBench 1.0.6", note="same points as the page's AutomationBench 1.0.6 "
                "table (table not read separately)"),
        1: dict(sweep=True), 2: dict(sweep=True), 3: dict(sweep=True), 4: dict(sweep=True), 5: dict(sweep=True),
        6: {}, 7: {}, 8: {}, 9: {}, 10: {}}),
    "introducing-gpt-6-1-sol": dict(date="2026-09-29", tables="none", charts={i: {} for i in range(4)}),
    "introducing-gpt-live": dict(date="2026-07-08", tables="none", charts={2: {}, 3: {}}),
}

MONTHS = {m: i + 1 for i, m in enumerate("January February March April May June July August September October "
                                          "November December".split())}


def page_date(items):
    for it in items[:5]:
        if it[0] == "p":
            m = re.match(r"^(%s) (\d{1,2}), (20\d\d)$" % "|".join(MONTHS), it[1].strip())
            if m:
                return f"{m.group(3)}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}"
    return None


def chart_title(t):
    if isinstance(t, dict):
        t = t.get("text") or ""
    while isinstance(t, list):
        t = t[0] if t else ""
    return str(t or "")


def is_vendor_model(label):
    return model_org(label) == VENDOR


def make_row(model, bench, value, scale, metric, setting, date, url, notes, subset="", n_items=""):
    model = clean_label(model).replace("\n", " ")
    org = model_org(model)
    vend = 1 if org == VENDOR else 0
    if not vend and org:
        notes = (notes + "; " if notes else "") + f"reported by {VENDOR} about competitor"
    return dict(source=SRC, model_raw=model, model_org=org, benchmark_raw=bench, subset=subset, metric=metric,
                value=value, scale=scale, stderr="", n_items=n_items, setting=setting, eval_date=date or "",
                vendor_reported=vend, source_url=url, notes=notes)


def bench_parts(label):
    lab = clean_label(label)
    n = re.search(r"\(n\s*=\s*(\d+)\)", lab)
    base, sets = split_setting(lab)
    return base, sets, (n.group(1) if n else "")


ELO_HINT = re.compile(r"codeforces|elo|gdpval-aa|arena", re.I)


def from_table(table, cfg, url, date, tidx, topts=None):
    """Convert a benchmark x model table. topts may set: bench (fixed benchmark; row label -> subset),
    setting (extra setting text), metric, transpose (force model rows)."""
    topts = topts or {}
    rows = []
    if len(table) < 2:
        return rows
    if topts.get("cat_col"):
        # leading Category column that is filled only on the first row of each group
        ncol = len(table[0])
        table = [table[0][1:]] + [list(r[1:]) if len(r) == ncol else list(r) for r in table[1:]]
    header = [clean_label(h) for h in table[0]]
    has_metric_col = len(header) > 2 and header[1].lower() == "metric"
    first = 2 if has_metric_col else 1
    model_cols = [j for j in range(first, len(header)) if looks_like_model(header[j])]
    first_col = [clean_label(r[0]) for r in table[1:] if r]
    models_in_col = sum(looks_like_model(c) for c in first_col)
    if topts.get("transpose"):
        orient = "model_rows"
    elif model_cols and len(model_cols) >= models_in_col:
        orient = "bench_rows"
    elif models_in_col >= 2:
        orient = "model_rows"
    else:
        return rows
    prev_label = ""
    for r in table[1:]:
        r = list(r)
        if not r:
            continue
        if has_metric_col and len(r) == len(header) - 1:
            r = [prev_label] + r          # continuation row that omits the dataset cell
        if len(r) != len(header):
            continue                       # misaligned row: never guess which column a number belongs to
        if not r[0].strip():
            r[0] = prev_label
        prev_label = r[0]
        metric_cell = r[1].strip() if has_metric_col else ""
        cols = model_cols if orient == "bench_rows" else range(first, len(header))
        if topts.get("cols"):
            cols = [c for c in cols if c in topts["cols"]]
        for j in cols:
            cell = r[j]
            if orient == "bench_rows":
                model, blabel = header[j], r[0]
            else:
                model, blabel = r[0], header[j]
                if not looks_like_model(clean_label(model)):
                    continue
            if not str(blabel).strip():
                continue
            pc = parse_cell(cell)
            if pc is None:
                continue
            subset = ""
            if topts.get("bench"):
                bench, bsets = topts["bench"], []
                subset = clean_label(blabel)
                mn = re.search(r"\(n\s*=\s*(\d+)\)", subset)
                n_items = mn.group(1) if mn else ""
                subset = re.sub(r"\s*\(n\s*=\s*\d+\)", "", subset).strip()
                if topts.get("no_subset"):
                    subset = ""
            else:
                bench, bsets, n_items = bench_parts(blabel)
            msets = split_setting(clean_label(model))[1]
            notes = f"table {tidx}; cell '{cell}'"
            extra = pc.get("extra") or ""
            m_other = re.fullmatch(r"\(([^()]+)\)", extra.strip())
            if m_other and looks_like_model(m_other.group(1)):
                model = m_other.group(1)
                notes += "; value belongs to the model in parentheses, not the column model"
            elif extra:
                notes += f"; cell qualifier '{extra}'"
            scale = pc["scale"]
            if scale is None and topts.get("pct_numbers") and not (metric_cell and re.search(r"elo|percentile", metric_cell, re.I)):
                pc = dict(pc, value=round(pc["value"] / 100, 6), scale="fraction")
                scale = "fraction"
            if scale is None:
                if metric_cell and re.search(r"elo", metric_cell, re.I):
                    scale = "elo"
                    metric = "elo"
                elif ELO_HINT.search(bench):
                    scale, metric = "elo", "elo"
                elif 0 <= pc["value"] <= 1 and topts.get("unit_fraction", True) and re.fullmatch(r"[01](\.\d+)?", cell.strip()):
                    scale, metric = "fraction", "score"
                else:
                    scale, metric = "other", "score"
            else:
                metric = pc["metric"] or "accuracy"
            if metric_cell:
                metric = metric_cell
                if re.search(r"percentile", metric_cell, re.I):
                    scale = "other"
            if topts.get("metric"):
                metric = topts["metric"]
            setting = "; ".join([s for s in [cfg.get("setting", ""), topts.get("setting", "")] + msets + bsets if s])
            rows.append(make_row(model, bench, pc["value"], scale, metric, setting, date, url, notes,
                                 subset=subset, n_items=n_items))
    return rows


CHART_ALLOWED = {"model", "Model", "modelLabel", "model_display", "value", "labelValue", "score", "accuracy",
                 "color", "colorToken", "top", "highlight", "stackOrder", "legendGroup", "type", "category", "new",
                 "label", "valueLabel", "suffix", "scoreLabel", "effortLabel", "group"}
LABEL_KEYS = ("model", "Model", "modelLabel", "model_display")
VALUE_KEYS = ("labelValue", "value", "score", "accuracy")


def from_sweep(title, values, cfg, url, date, cidx, copts):
    """Effort-sweep line charts (score vs. cost per task): one row per plotted point (model, effort)."""
    rows = []
    btitle = clean_label(copts.get("bench") or chart_title(title))
    bench, bsets, n_items = bench_parts(btitle)
    for v in values:
        label, val, eff = v.get("modelLabel") or v.get("model"), v.get("score"), v.get("effortLabel")
        if not label or not isinstance(val, (int, float)) or not eff:
            continue
        if not 0 <= val <= 1:
            raise ValueError(f"sweep chart {cidx} {btitle!r}: score {val} outside 0-1")
        sets = [s for s in [cfg.get("setting", ""), copts.get("setting", "")] + bsets + [f"reasoning effort={eff}"] if s]
        notes = f"effort-sweep chart {cidx} '{btitle}' (score vs. cost per task); plotted value {val}"
        if v.get("cost") is not None:
            notes += f"; cost per task ${v['cost']} as plotted"
        if copts.get("note"):
            notes += "; " + copts["note"]
        rows.append(make_row(str(label), bench, round(val, 6), "fraction", "accuracy", "; ".join(sets), date, url,
                             notes, n_items=n_items))
    return rows


def from_chart(title, values, spec, cfg, url, date, cidx, copts=None):
    """Read a Vega-Lite chart. Only simple bar charts are read: any data key outside CHART_ALLOWED (token counts,
    cost, effort sweeps, x/y scatter) makes the chart skipped. Stacked bars need explicit labelValue totals."""
    copts = copts or {}
    rows = []
    if not values:
        return rows
    if copts.get("sweep"):
        return from_sweep(title, values, cfg, url, date, cidx, copts)
    keys = set().union(*[set(v) for v in values])
    if keys - CHART_ALLOWED:
        return rows
    stacked = "stackOrder" in keys
    if stacked and not all("labelValue" in v for v in values):
        return rows
    groups = {str(v.get("legendGroup")) for v in values}
    if groups & {"Wins", "Ties", "Losses"}:
        return rows
    label_key = next((k for k in LABEL_KEYS if k in keys), None)
    value_key = next((k for k in VALUE_KEYS if k in keys), None)
    if not label_key or not value_key:
        return rows
    btitle = clean_label(copts.get("bench") or chart_title(title))
    bench, bsets, n_items = bench_parts(btitle)
    spec_s = json.dumps({k: v for k, v in spec.items() if k != "data"})
    pct_format = bool(re.search(r'"format": "[^"]*%', spec_s))
    usd_format = "$" in "".join(re.findall(r'"format": "([^"]*)"', spec_s))
    nums = [v.get(value_key) if value_key != "labelValue" else v.get("labelValue", v.get("value")) for v in values]
    nums = [x for x in nums if isinstance(x, (int, float))]
    if not nums:
        return rows
    mx = max(nums)
    if copts.get("scale") == "pct":
        scale, metric, div = "fraction", "accuracy", 100
    elif copts.get("scale") == "fraction":
        scale, metric, div = "fraction", "accuracy", 1
    elif usd_format or (re.search(r"swe-lancer", bench, re.I) and mx > 1000):
        scale, metric, div = "other", "usd_earned", 1
    elif ELO_HINT.search(bench) and mx > 100:
        scale, metric, div = "elo", "elo", 1
    elif pct_format:
        scale, metric, div = "fraction", "accuracy", 1
    elif mx > 1:
        scale, metric, div = "fraction", "accuracy", 100
    else:
        scale, metric, div = "fraction", "accuracy", 1
    for v in values:
        if copts.get("drop_color") and v.get("color") == copts["drop_color"]:
            continue
        label = str(v.get(label_key, ""))
        if not label or label == "__separator__":
            continue
        val = v.get("labelValue", v.get("value")) if value_key == "labelValue" else v.get(value_key)
        if not isinstance(val, (int, float)):
            continue
        if div == 100 and mx > 100:
            continue
        subset_parts = [str(v[k]) for k in ("type", "category", "group") if k in v and v[k]]
        extra_sets = [str(v[k]) for k in ("legendGroup", "effortLabel") if v.get(k)]
        msets = split_setting(clean_label(label.replace("\n", " ")))[1]
        sets = [s for s in [cfg.get("setting", ""), copts.get("setting", "")] + msets + bsets + extra_sets if s]
        notes = f"chart {cidx} '{btitle}'; plotted value {val}"
        if not pct_format and div == 1 and scale == "fraction" and not copts.get("scale"):
            notes += "; scale inferred (values <= 1, no % axis format)"
        if copts.get("note"):
            notes += "; " + copts["note"]
        value = round(val / div, 6) if scale == "fraction" else val
        rows.append(make_row(label, bench, value, scale, metric, "; ".join(sets), date, url, notes,
                             subset="; ".join(subset_parts), n_items=n_items))
    return rows


def parse_simple_evals():
    md = (RAW / "simple-evals_README.md").read_text(encoding="utf-8")
    commit = (RAW / "simple-evals_commit.txt").read_text().strip() if (RAW / "simple-evals_commit.txt").exists() else "main"
    url = f"https://github.com/openai/simple-evals/blob/{commit}/README.md#benchmark-results"
    lines = [l for l in md.splitlines() if l.startswith("|")]
    header = [h.strip() for h in lines[0].strip("|").split("|")]
    benches = ["MMLU", "GPQA", "MATH", "HumanEval", "MGSM", "DROP", "SimpleQA"]
    metric = {"DROP": "f1"}
    setting_base = "simple-evals: zero-shot chain-of-thought"
    rows = []
    for l in lines[2:]:
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        name = re.sub(r"\[\^\d+\]", "", cells[0]).strip()
        if not name or name.startswith("**"):
            continue
        m = re.match(r"\[([^\]]+)\]\(([^)]+)\)", name)
        orig_url = ""
        if m:
            name, orig_url = m.group(1), m.group(2)
        prompt = re.sub(r"\[\^\d+\]", "", cells[1]).strip()
        for b, c in zip(benches, cells[2:9]):
            c = c.strip()
            if c in ("", "-", "n/a"):
                continue
            try:
                val = float(c)
            except ValueError:
                continue
            bench = {"MATH": "MATH", "GPQA": "GPQA"}.get(b, b)
            notes = []
            if b == "MATH" and re.match(r"(o1|o3|o4|gpt-4\.1|gpt-4\.5)", name):
                notes.append("README footnote 6: models on/after o1 evaluated on MATH-500")
            if b == "GPQA":
                notes.append("GPQA (README footnote: answer regex tweak); split not stated, OpenAI uses Diamond")
            if b in ("MGSM", "DROP"):
                notes.append("README footnote 5: considered saturated")
            if b == "DROP":
                notes.append("F1, 3-shot per README header")
            if re.search(r"\bo3\b|o4-mini", name):
                notes.append("no tools (README footnote 10)")
            effort = ""
            em = re.match(r"(o\d(?:-mini)?)-(high|low)$", name)
            if em:
                effort = f"reasoning effort {em.group(2)}"
            elif re.match(r"(o3|o4-mini|o3-mini)$", name):
                effort = "reasoning effort medium (default)"
            setting = "; ".join(x for x in [setting_base, f"system prompt: {prompt}", effort] if x)
            if orig_url:
                # "Other Models (Reported)" rows: copied from the developer's own report, not run with simple-evals
                if b == "SimpleQA":
                    setting = ("simple-evals 'Other Models (Reported)' row; origin of the SimpleQA number not "
                               "stated; prompt unknown")
                else:
                    setting = "as reported by the model's developer (not run with simple-evals); prompt unknown"
                if b == "DROP":
                    setting += "; 3-shot"
                notes.append(f"row cites {orig_url}; numbers as reported by that developer")
            r = make_row(name, bench, round(val / 100, 6), "fraction", metric.get(b, "accuracy"), setting, "", url,
                         "; ".join(notes))
            rows.append(r)
    return rows


def load_manual():
    p = ROOT / "pipeline/collect/vendor_manual/openai_manual.csv"
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["source"] = SRC
    return rows


def page_rows(slug, cfg):
    fn = RAW / "pages" / f"openai.com_index_{slug}.html"
    if not fn.exists():
        return []
    items = vendor_rsc.parse_page(fn.read_text(encoding="utf-8"))
    url = f"https://openai.com/index/{slug}/"
    date = cfg.get("date") or page_date(items) or ""
    rows = []
    ti = ci = 0
    for it in items:
        if it[0] == "table":
            use = cfg.get("tables", "all")
            if use == "all" or (isinstance(use, (list, dict)) and ti in use):
                topts = use.get(ti) if isinstance(use, dict) else None
                rows += from_table(it[1], cfg, url, date, ti, topts)
            ti += 1
        elif it[0] == "chart":
            use = cfg.get("charts", "none")
            if use == "all" or (isinstance(use, (list, dict)) and ci in use):
                copts = use.get(ci) if isinstance(use, dict) else None
                rows += from_chart(it[1], it[2], it[3], cfg, url, date, ci, copts)
            ci += 1
    skip = cfg.get("skip_bench")
    if skip:
        rows = [r for r in rows if not re.search(skip, r["benchmark_raw"], re.I)]
    return rows


def dedupe(rows):
    seen = set()
    out = []
    for r in rows:
        k = (r["model_raw"], r["benchmark_raw"], r["subset"], r["setting"], str(r["value"]), r["source_url"])
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    return out


O1_GPQA_SUBJECTS = {"Biology", "Chemistry", "Physics"}


def fix_o1_post(rows):
    """learning-to-reason-with-llms: the results table lists GPQA Diamond's subject splits as bare rows
    ("Biology", ...; the pass@1 splits weight back to the GPQA Diamond number), and the safety table lists
    jailbreak categories as "↳ ..." sub-rows of "Challenging: jailbreaks & edge cases". Name the parent
    benchmark and put the split in `subset`."""
    parent = "% Safe completions on harmful prompts Challenging: jailbreaks & edge cases"
    for r in rows:
        if r.get("source_url") != "https://openai.com/index/learning-to-reason-with-llms/":
            continue
        b = r["benchmark_raw"]
        if b in O1_GPQA_SUBJECTS:
            r["benchmark_raw"], r["subset"] = "GPQA Diamond", b
            r["notes"] = (r["notes"] + "; " if r["notes"] else "") + f"table row '{b}' is a GPQA Diamond subject split"
        elif b.startswith("↳"):
            r["benchmark_raw"], r["subset"] = parent, b.lstrip("↳ ").strip()
            r["notes"] = (r["notes"] + "; " if r["notes"] else "") + f"table sub-row '{b}' under '{parent}'"
    return rows


def main():
    rows = parse_simple_evals()
    for slug, cfg in PAGES.items():
        rows += page_rows(slug, cfg)
    rows = fix_o1_post(rows)
    rows += load_manual()
    rows = dedupe([fix_direction(r) for r in rows])
    out = ROOT / "data/normalized/vendor_openai.csv"
    write_csv(out, rows)
    print(f"wrote {len(rows)} rows -> {out}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--page":
        for r in page_rows(sys.argv[2], PAGES.get(sys.argv[2], {})):
            print(r["model_raw"], "|", r["benchmark_raw"], "|", r["subset"], "|", r["value"], r["scale"], "|", r["setting"], "|", r["vendor_reported"], "|", r["notes"][:90])
    else:
        main()
