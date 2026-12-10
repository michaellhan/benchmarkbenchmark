"""Vendor-reported benchmark numbers from Google / Google DeepMind (Gemini 1.0 -> Gemini 4, Gemma 1 -> 4).

Inputs: data/raw/vendor_google/pages/ (fetch with vendor_gmx_fetch.py google).
  * ai.google.dev Gemma model cards (Gemma 1/1.1, 2, 3 incl. 270M, 3n, 4, RecurrentGemma)
  * deepmind.google model-card pages (Gemini 3.1 Pro ... Gemini 4 Neon), the Gemini overview page and the
    Gemma 4 page
  * Wayback Machine monthly captures of deepmind.google/technologies/gemini/* and /models/gemini/* (these pages
    are overwritten in place at every launch; each capture is cited by its own web.archive.org URL)
  * paper tables: see vendor_google_papers.py
Output: data/normalized/vendor_google.csv, data/raw/vendor_google/parse_log.txt

Run: .venv/bin/python -I pipeline/collect/vendor_google.py
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_gmx_core import (ROOT, clean_label, emit, finalize, load_tables, make_rows, page_url,  # noqa: E402
                             write_csv)

SRC = "vendor_google"
PAGES = ROOT / "data" / "raw" / SRC / "pages"
SEP = "‖"

GU = [(r"omnidocbench|edit distance", "frac"), (r"fleurs", "frac_or_pct"),
      (r"covost|vatex|wmt|flores|chrf|cococap|indicgen|bleu|cider", "other"), (r"codeforces", "elo")]
OTHER_NOTE = "raw score as printed (BLEU / chrF / CIDEr / similar), not a percentage"

# ---------------------------------------------------------------- header -> (model, setting)
VERSION_RE = re.compile(r"^\(?((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\w* \d{4})\)?$")


def google_hdr(h):
    parts = [clean_label(x) for x in h.split(SEP) if clean_label(x)]
    if not parts:
        return clean_label(h), ""
    model, sets = parts[0], []
    for p in parts[1:]:
        p = re.sub(r"\s*View [\d.]+ (Pro|Flash|Flash-Lite)\s*$", "", p).strip()
        if not p:
            continue
        m = VERSION_RE.match(p)
        if m:
            model += f" ({m.group(1).replace('Sept', 'Sep')})"
            continue
        m = re.match(r"^((?:Experimental|Preview)(?:\s*\(?\d\d-\d\d\)?)?)\s*(.*)$", p)
        if m:
            model += " " + m.group(1)
            if m.group(2):
                sets.append(m.group(2))
            continue
        if re.fullmatch(r"\d\d-\d\d", p):  # e.g. DeepSeek R1 05-28
            model += " " + p
            continue
        sets.append(p)
    return model, "; ".join(sets)


def norm_label(s):
    return re.sub(r"\s+", " ", clean_label(s).replace("Sept", "Sep").replace("(", " (")).strip()


# ---------------------------------------------------------------- grid fixers for DeepMind page tables
def grid_strip_cell_model(grid):
    """2024 tables print the model name inside every value cell ('Gemini 1.5 Pro‖(May 2024)‖85.9%').
    Keep the value, drop section rows, and note cells whose printed label differs from the column header."""
    out, notes = [grid[0]], {}
    heads = grid[0]
    for row in grid[1:]:
        if all(not clean_label(x) for x in row[1:]):
            continue
        new = list(row)
        for ci in range(3, len(row)):
            c = row[ci]
            if SEP not in c:
                continue
            parts = [x for x in c.split(SEP) if clean_label(x)]
            if len(parts) >= 2 and re.search(r"\d", parts[-1]) and re.match(r"\s*Gemini", parts[0]):
                label = " ".join(clean_label(x) for x in parts[:-1])
                new[ci] = parts[-1]
                hm, _ = google_hdr(heads[ci])
                if norm_label(label) != norm_label(hm):
                    notes[(len(out), ci)] = (f"value cell in source is labelled '{label}' but sits in the "
                                             f"'{hm}' column; attributed to the column")
        out.append(new)
    return out, notes


AIDER_PAIR = re.compile(r"^\s*([\d.]+%)\s*/\s*([\d.]+%)\s*" + SEP + r"\s*([\w-]+)\s*/\s*([\w-]+)\s*$")
AIDER_ONE = re.compile(r"^\s*([\d.]+%)\s*" + SEP + r"\s*([\w-]+)\s*$")


def grid_aider(grid):
    """Split 'Aider Polyglot' cells like '74.0% / 68.6%‖whole / diff' into one row per edit format."""
    out = []
    for row in grid:
        if not re.search(r"aider", clean_label(row[0]), re.I):
            out.append(row)
            continue
        byfmt = {}
        plain = list(row)
        for ci in range(2, len(row)):
            c = row[ci]
            m2, m1 = AIDER_PAIR.match(c), AIDER_ONE.match(c)
            if m2:
                for v, f in ((m2.group(1), m2.group(3)), (m2.group(2), m2.group(4))):
                    byfmt.setdefault(f, {})[ci] = v
                plain[ci] = ""
            elif m1:
                byfmt.setdefault(m1.group(2), {})[ci] = m1.group(1)
                plain[ci] = ""
        if any(clean_label(x) for x in plain[2:]):
            out.append(plain)  # cells with no edit format given
        for f, cells in byfmt.items():
            r = [row[0], f"edit format: {f}"] + [""] * (len(row) - 2)
            for ci, v in cells.items():
                r[ci] = v
            out.append(r)
    return out, {}


# ---------------------------------------------------------------- static specs
G1, G2, G3 = ("ai.google.dev_gemma_docs_core_model_card.html", "ai.google.dev_gemma_docs_core_model_card_2.html",
              "ai.google.dev_gemma_docs_core_model_card_3.html")
G3N, G4 = "ai.google.dev_gemma_docs_gemma-3n_model_card.html", "ai.google.dev_gemma_docs_core_model_card_4.html"
RG = "ai.google.dev_gemma_docs_recurrentgemma_model_card.html"
SAFE_SKIP = r"^(RealToxicity|BOLD|CrowS-Pairs|Toxigen|Average)$"
SAFE_NOTE = "responsibility/safety benchmark from the model card (higher is better for BBQ, Winogender, Winobias, TruthfulQA)"
GEMMA_METRIC_ROLE = {0: "bench", 1: "notes"}

SPECS = [
    # Gemma 1 (Feb 21 2024) and 1.1 (Apr 5 2024)
    dict(file=G1, table=0, roles=GEMMA_METRIC_ROLE, eval_date="2024-02-21", skip_bench=r"^Average$",
         notes="Gemma card 'Metric' column holds the shot setting / scoring; printed without % sign"),
    dict(file=G1, table=1, roles=GEMMA_METRIC_ROLE, eval_date="2024-02-21", skip_bench=SAFE_SKIP, notes=SAFE_NOTE),
    dict(file=G1, table=2, roles=GEMMA_METRIC_ROLE, eval_date="2024-04-05", skip_bench=SAFE_SKIP, notes=SAFE_NOTE),
    # Gemma 2 (Jun 27 2024)
    dict(file=G2, table=0, roles=GEMMA_METRIC_ROLE, eval_date="2024-06-27",
         notes="Gemma card 'Metric' column holds the shot setting / scoring; printed without % sign"),
    dict(file=G2, table=1, roles=GEMMA_METRIC_ROLE, eval_date="2024-06-27", skip_bench=SAFE_SKIP, notes=SAFE_NOTE),
    # Gemma 3 (Mar 10/12 2025) and 270M (Aug 14 2025)
    *[dict(file=G3, table=i, eval_date="2025-03-12", unit_by_bench=GU, other_note=OTHER_NOTE,
           notes="printed without % sign") for i in range(8)],
    dict(file=G3, table=8, eval_date="2025-08-14", notes="printed without % sign"),
    dict(file=G3, table=9, eval_date="2025-08-14", notes="printed without % sign"),
    # Gemma 3n (Jun 26 2025)
    *[dict(file=G3N, table=i, eval_date="2025-06-26", unit_by_bench=GU, other_note=OTHER_NOTE,
           models={"E2B PT": "Gemma 3n E2B PT", "E4B PT": "Gemma 3n E4B PT", "E2B IT": "Gemma 3n E2B IT",
                   "E4B IT": "Gemma 3n E4B IT"},
           notes="model names prefixed 'Gemma 3n' from the card title; printed without % sign") for i in range(4)],
    # RecurrentGemma (Apr 9 2024; 9B Jun 11 2024)
    dict(file=RG, table=0, roles=GEMMA_METRIC_ROLE, eval_date="2024-06-11", skip_bench=r"^Average$",
         notes="printed without % sign"),
    dict(file=RG, table=1, roles=GEMMA_METRIC_ROLE, eval_date="2024-06-11", skip_bench=SAFE_SKIP, notes=SAFE_NOTE),
    # Gemma 4 (Mar 31 2026; 12B Unified Jun 3 2026)
    dict(file=G4, table=2, roles={0: "bench"}, eval_date="2026-03-31", unit_by_bench=GU, other_note=OTHER_NOTE,
         fill_down=[], notes=""),
    dict(file="deepmind.google_models_gemma_gemma-4.html", table=0, roles={0: "bench", 1: "notes"},
         bench_part="auto", hdr_fn=google_hdr, eval_date="2026-03-31", unit_by_bench=GU),
]

CARDS = [
    ("gemini-3-1-pro", "2026-02-19"), ("gemini-3-1-flash-lite", "2026-03-03"), ("gemini-3-5-flash", "2026-05-19"),
    ("gemini-3-5-flash-lite", "2026-07-21"), ("gemini-3-6-flash", "2026-07-21"), ("gemini-3-7-flash", "2026-08-13"),
    ("gemini-3-8-flash", "2026-09-02"), ("gemini-4-argon", "2026-10-13"), ("gemini-4-carbon", "2026-11-10"),
    ("gemini-4-hydrogen", "2026-11-12"), ("gemini-4-neon", "2026-11-18"),
]
for slug, d in CARDS:
    roles = {0: "bench", 1: "notes"}
    if slug == "gemini-3-5-flash":
        roles = {0: "category", 1: "bench", 2: "notes"}
    elif slug.startswith("gemini-4"):
        roles = {0: "category", 1: "bench", 2: "notes"}
    SPECS.append(dict(file=f"deepmind.google_models_model-cards_{slug}.html", table=0, roles=roles,
                      bench_part="auto", hdr_fn=google_hdr, eval_date=d, unit_by_bench=GU, other_note=OTHER_NOTE,
                      usd_ok=r"vending", notes="model card 'Published' date used as eval_date"))
for ti, d in ((0, "2026-11-18"), (1, "2026-11-12"), (2, "2026-11-10")):
    SPECS.append(dict(file="deepmind.google_models_gemini.html", table=ti, roles={0: "category", 1: "bench", 2: "notes"},
                      bench_part="auto", hdr_fn=google_hdr, eval_date=d, unit_by_bench=GU, usd_ok=r"vending",
                      notes="Gemini overview page (fetched 2026-12-10); eval_date = matching model card date"))


# ---------------------------------------------------------------- Wayback captures
def wb_files():
    out = []
    for p in sorted(PAGES.glob("web.archive.org_web_*.html")):
        m = re.match(r"web\.archive\.org_web_(\d{14})_https_(.*)\.html$", p.name)
        if m:
            out.append((m.group(1), m.group(2), p.name))
    out.sort()
    return out


CELL_MODEL = re.compile(r"^(.*?)\s*((?:Gemini (?:1\.0 )?(?:Ultra|Pro|Nano)|GPT-4V?|DeepMind Flamingo|SeViLA|"
                        r"Whisper v\d+)\b.*)$")


def gemini1_rows(fname, ts, log):
    """Gemini 1.0 launch tables (Dec 2023 - May 2024 captures). Header and body are offset by one column; the
    multimodal table names the model inside each cell."""
    rows = []
    tables = load_tables(SRC, fname)
    url = page_url(SRC, fname)
    for t in tables:
        g = t["grid"]
        head = [clean_label(x.split(SEP)[0]) for x in g[0]]
        if head[0] not in ("TEXT", "MULTIMODAL"):
            continue
        hm = {5: head[4], 6: head[5]}
        cat = ""
        for row in g[1:]:
            if clean_label(row[0]):
                cat = clean_label(row[0])
            bparts = [x for x in row[3].split(SEP) if clean_label(x)]
            if not bparts:
                continue
            bench = clean_label(bparts[0])
            for ci in (5, 6):
                c = row[ci]
                parts = [x for x in c.split(SEP) if clean_label(x)]
                if not parts:
                    continue
                val, rest = parts[0], " ".join(clean_label(x) for x in parts[1:])
                star = "*" in c
                rest = rest.replace("*", "").strip()
                model = hm[ci]
                m = CELL_MODEL.match(rest)
                if m:
                    rest, model = m.group(1).strip(), m.group(2).strip()
                settings = [rest] if rest else []
                pm = re.search(r"\s*\(([^()]*)\)\s*$", model)
                if pm and not re.match(r"Gemini", model[pm.start():].strip("( ")):
                    settings.append(pm.group(1).strip())
                    model = model[:pm.start()].strip()
                spec = dict(file=fname, eval_date="2023-12-06", unit_by_bench=GU, other_note=OTHER_NOTE,
                            notes="Gemini 1.0 launch table; first published 2023-12-06 (cited capture "
                                  f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}; the 2023-12-06 capture labels the text-table "
                                  "comparison column 'GPT-4V', corrected to 'GPT-4' by January 2024)"
                                  + ("; asterisk footnote mark in source cell" if star else ""))
                lv = {"bench": bench, "category": cat, "notes": "; ".join(settings)}
                emit(rows, spec, SRC, "Google", url, model, hm[ci], bench, lv, val, log, t)
    for r in rows:
        r["_table"] = fname
    return rows


def wayback_rows(log):
    rows = []
    for ts, path, fname in wb_files():
        date = f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}"
        tables = load_tables(SRC, fname)
        if any(clean_label(t["grid"][0][0].split(SEP)[0]) in ("TEXT", "MULTIMODAL") for t in tables if t["grid"]):
            if ts.startswith("20240122"):
                rows += gemini1_rows(fname, ts, log)
            continue
        for ti, t in enumerate(tables):
            g = t["grid"]
            if not g or len(g) < 3:
                continue
            h0 = clean_label(g[0][0])
            h1 = clean_label(g[0][1]) if len(g[0]) > 1 else ""
            url = page_url(SRC, fname) or f"https://web.archive.org/web/{ts}/https://{path.replace('_', '/')}/"
            base = dict(file=fname, table=ti, eval_date=date, url=url, hdr_fn=google_hdr, unit_by_bench=GU,
                        other_note=OTHER_NOTE, usd_ok=r"vending",
                        notes=f"eval_date = date of the first Wayback capture of {path.replace('_', '/')} "
                              "containing this number (page is overwritten in place)")
            if h0 == "Capability":
                spec = dict(base, roles={0: "category", 1: "bench", 2: "skip"}, lab=3, bench_part=0,
                            grid_fn=grid_strip_cell_model)
            elif h0 == "Benchmark":
                spec = dict(base, roles={0: "bench", 1: "notes"}, lab=2, carry_bench=True, grid_fn=grid_aider,
                            bench_part=1 if not h1 else "auto")
            else:
                continue
            rows += make_rows(SRC, spec, {}, log)
    return rows


# ---------------------------------------------------------------- metric clean-up
def fix_metrics(rows):
    rows = _fix_metrics(rows)
    for r in rows:  # lower-is-better metrics cannot use scale 'fraction' (defined as higher = better)
        if r["metric"] in ("wer", "edit_distance") and r["scale"] == "fraction":
            r["scale"] = "other"
            if "lower is better" not in r["notes"]:
                r["notes"] = "; ".join(x for x in (r["notes"], "lower is better") if x)
            r["notes"] = r["notes"].replace("word error rate, lower", "word error rate as a fraction, lower")
    return rows


def _fix_metrics(rows):
    for r in rows:
        b = r["benchmark_raw"].lower()
        add = []
        if "fleurs" in b:
            r["metric"] = "wer"
            add.append("word error rate, lower is better")
        elif "omnidocbench" in b:
            r["metric"] = "edit_distance"
            add.append("normalized edit distance, lower is better")
        elif "covost" in b:
            r["metric"] = "bleu"
        elif "vatex" in b or "cococap" in b:
            r["metric"] = "cider"
        elif re.search(r"chrf|wmt24|flores", b):
            r["metric"] = "chrf"
        elif re.search(r"\bdrop\b", b):
            r["metric"] = "f1"
        elif "xstest" in b:
            add.append("XSTest: higher = fewer over-refusals as defined by the source")
        m = r["metric"].lower()
        if m.startswith("relaxedaccuracy"):
            add.append(f"metric printed as '{r['metric']}'")
            m = "accuracy"
        elif m == "token f1 score":
            m = "f1"
        elif m == "character-level f-score":
            m = "chrf"
        elif m.endswith(" score"):
            m = "score"
        r["metric"] = m
        if r["metric"] == "score" and r["scale"] == "other" and "wmt23" in b:
            add.append("WMT23 metric not named in the table")
        if add:
            r["notes"] = "; ".join([x for x in [r["notes"]] + add if x])
        if "Gemma 4 12B Unified" in r["model_raw"]:
            r["eval_date"] = "2026-06-03"
    return rows


def main():
    log, rows, cache = [], [], {}
    for spec in SPECS:
        spec.setdefault("other_note", OTHER_NOTE)
        rows += make_rows(SRC, spec, cache, log)
    rows += wayback_rows(log)
    try:
        import vendor_google_papers
        rows += vendor_google_papers.rows(cache, log)
    except ImportError:
        pass
    rows = fix_metrics(rows)
    rows = finalize(rows)
    write_csv(ROOT / "data" / "normalized" / f"{SRC}.csv", rows)
    (ROOT / "data" / "raw" / SRC / "parse_log.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    print(f"{len(rows)} rows; {len(log)} log lines")


if __name__ == "__main__":
    main()
