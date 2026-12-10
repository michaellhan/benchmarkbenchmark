"""Core for vendor_google.py / vendor_meta.py / vendor_xai.py: turn extracted tables into schema rows.

A table spec (dict) says how to read one table:
  file      page file name under data/raw/<source>/pages/
  table     index from vendor_gmx_tables.extract (int), or a predicate on the table
  orient    "cols"  : models are columns, benchmarks are rows (default)
            "rows"  : models are rows, benchmarks are columns
  hdr       number of header rows (default 1)
  lab       number of leading label columns (default: auto = columns whose header is not a model)
  roles     {col_index: role} for label columns; roles: category, bench, shots, metric, notes, subset, setting,
            size, model, skip.  Auto-detected from header words when missing.
  models    {header_text_or_index: model_raw} rename/whitelist map (optional); value None drops the column/row
  unit      "pct" (default: numbers are percent -> fraction), "frac", "auto"
  setting   extra setting text for every row
  base_or_chat / model_suffix  used to make model names unique (e.g. " (base)")
  skip_bench  regex of benchmark labels to drop
  notes     extra notes for every row
  eval_date YYYY-MM-DD (publication date of the source)
"""
import csv
import html as htmllib
import pathlib
import re

from vendor_gmx_tables import extract

ROOT = pathlib.Path(__file__).resolve().parents[2]
COLUMNS = ["source", "model_raw", "model_org", "benchmark_raw", "subset", "metric", "value", "scale", "stderr",
           "n_items", "setting", "eval_date", "vendor_reported", "source_url", "notes"]
META_COLUMNS = ["model_raw", "org", "release_date", "open_weights", "params_b", "active_params_b",
                "training_compute_flop", "training_cutoff", "is_reasoning", "base_or_chat", "is_merge_or_finetune",
                "url"]

ORG_PATTERNS = [
    ("EleutherAI", r"gpt-neox|gpt-j\b|pythia"),
    ("Anthropic", r"claude|\bopus\b|\bsonnet\b|\bhaiku\b|\bfable\b|\bmythos\b|anthropic"),
    ("OpenAI", r"\bgpt|\bo1\b|\bo1-|\bo3\b|\bo3-|\bo4-mini|chatgpt|codex|openai|davinci|instructgpt|whisper|"
               r"polaris alpha|horizon alpha|\bo1 |\bo3 "),
    ("Google", r"gemini|gemma|palm|\bbard\b|flan|chinchilla|gopher|lamda|minerva|alphacode|\bu-palm|\bt5\b|"
               r"\bglam\b|deepmind|flamingo|\bgemini deep|\bmedlm|\bgoogle"),
    ("Meta", r"llama|\bmuse\b|\bopt\b|\bopt-|galactica|seamless|\bmeta\b|\bmeta-"),
    ("xAI", r"\bgrok"),
    ("DeepSeek", r"deepseek"),
    ("Alibaba", r"qwen"),
    ("Moonshot AI", r"\bkimi"),
    ("Mistral AI", r"mistral|mixtral|magistral|devstral|codestral"),
    ("Zhipu AI", r"\bglm"),
    ("MiniMax", r"minimax"),
    ("Cohere", r"cohere|command[- ]?r"),
    ("Amazon", r"\bnova\b"),
    ("Microsoft", r"\bphi-|\bphi \d|megatron|\bmt-nlg"),
    ("NVIDIA", r"nemotron"),
    ("Inflection", r"inflection"),
    ("AI21", r"jurassic|jamba"),
    ("BigScience", r"bloom"),
    ("TII", r"falcon"),
    ("MosaicML", r"\bmpt\b|\bmpt-"),
    ("01.AI", r"\byi-|\byi \d"),
    ("Perplexity", r"\bppl-|sonar"),
    ("StepFun", r"\bstep-"),
    ("Reka", r"\breka\b"),
    ("Nexusflow", r"\bathene\b|\bathene-"),
    ("Diffbot", r"diffbot"),
    ("UNC Chapel Hill", r"\bsevila\b"),
]

VENDOR_ORG = {"vendor_google": "Google", "vendor_meta": "Meta", "vendor_xai": "xAI"}
VENDOR_NAME = {"vendor_google": "Google", "vendor_meta": "Meta", "vendor_xai": "xAI"}


def model_org(label: str) -> str:
    s = label.lower()
    # "Gemini Deep Research" etc. still Google; "o3 w/ Python" OpenAI
    for org, pat in ORG_PATTERNS:
        if re.search(pat, s):
            return org
    return ""


FOOT = "*†‡§¶#"


def clean_label(s: str) -> str:
    s = htmllib.unescape(s or "")
    s = re.sub(r"⁅[^⁆]*⁆", "", s)     # <sup> footnote markers
    s = s.replace("⁅", "").replace("⁆", "")
    s = s.replace("\\_", "_").replace("\\#", "#").replace("\\-", "-").replace("\\+", "+").replace("\\*", "*")
    s = s.replace("\u2016", " ")
    s = s.replace("\\pm", "±")
    s = re.sub(r"\s*\\times\s*", "x", s)
    s = re.sub(r"\\rotate\b", "", s)
    s = re.sub(r"[¹²³⁴⁵⁶⁷⁸⁹⁰†‡§¶]+", "", s)
    s = re.sub(r"\*+", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def footnote_marks(s: str) -> str:
    m = re.findall(r"⁅([^⁆]*)⁆", s or "")
    m += re.findall(r"[†‡§¶]|\*+", re.sub(r"⁅[^⁆]*⁆", "", s or ""))
    return "".join(x.replace("\u2016", "").strip() for x in m if x.replace("\u2016", "").strip())


NUM_RE = re.compile(r"(?<![\w.])-?\d+(?:,\d{3})*(?:\.\d+)?")
MISSING = {"", "-", "—", "–", "n/a", "na", "x", "?", "*", "--", "-*", "—*", "tbd", "n.a.", "/"}


def parse_value(cell: str):
    """Return dict(value, pct, extra, ci, n_numbers, raw) or None.

    value is the first number in the cell; pct True if it is followed by %; ci is a ± half-width (or interval
    given as "(a to b)" / "[a, b]") in the same units; extra is leftover non-numeric text.
    """
    raw = cell
    c = clean_label(cell)
    if c.lower() in MISSING:
        return None
    c = c.replace("−", "-")
    m = NUM_RE.search(c)
    if not m:
        return None
    pre = c[:m.start()].strip()
    # leading text like "~" or "<" makes the number approximate; skip those
    if pre and not re.fullmatch(r"[(\[]?", pre):
        if pre in ("$",):
            return {"value": float(m.group(0).replace(",", "")), "pct": False, "usd": True, "extra": c,
                    "ci": None, "n_numbers": len(NUM_RE.findall(c)), "raw": raw}
        return {"value": None, "pre": pre, "raw": raw, "extra": c, "n_numbers": len(NUM_RE.findall(c))}
    v = float(m.group(0).replace(",", ""))
    rest = c[m.end():]
    pct = rest.lstrip().startswith("%")
    if pct:
        rest = rest.lstrip()[1:]
    ci = None
    mci = re.match(r"\s*(?:±|\+/-|\+-)\s*(\d+(?:\.\d+)?)\s*%?", rest)
    if mci:
        ci = float(mci.group(1))
        rest = rest[mci.end():]
    nums = NUM_RE.findall(rest)
    extra = rest.strip()
    return {"value": v, "pct": pct, "extra": extra, "ci": ci, "n_numbers": 1 + len(nums), "raw": raw}


def load_tables(source: str, fname: str):
    p = ROOT / "data" / "raw" / source / "pages" / fname
    txt = p.read_text(encoding="utf-8", errors="replace")
    return extract(txt, fname.endswith(".md"))


_FETCH_LOG = {}


def page_url(source: str, fname: str) -> str:
    if source not in _FETCH_LOG:
        d = {}
        p = ROOT / "data" / "raw" / source / "pages" / "fetch_log.csv"
        if p.exists():
            with open(p, newline="") as f:
                for r in csv.DictReader(f):
                    d[r["file"]] = r
        _FETCH_LOG[source] = d
    r = _FETCH_LOG[source].get(fname)
    if not r:
        return ""
    return r.get("final_url") or r["url"]


ROLE_WORDS = [
    ("category", r"^(category|capability|domain|area|task type|modality|type|categories)$"),
    ("bench", r"^(benchmark|benchmarks|evaluation|eval|task|dataset|test|name|benchmark \(shots\)|benchmark \(metric\))$"),
    ("shots", r"^(#? ?shots|n-shot|shots|# shot|\\# shots|n shot)$"),
    ("metric", r"^(metric|metrics|scoring|measure)$"),
    ("notes", r"^(notes|description|details|setting|settings|comment|harness|mode)$"),
    ("subset", r"^(language|split|subset)$"),
]


def guess_role(h: str):
    hl = clean_label(h).lower().replace("\\", "")
    for role, pat in ROLE_WORDS:
        if re.match(pat, hl):
            return role
    return None


SKIP_ROW = re.compile(r"\$|price|cost|tokens? ?/|tokens per|per million|latency|speed|throughput|tps\b|"
                      r"time-to-first|ttft|context window|input tokens|output tokens|knowledge cutoff|"
                      r"release date|parameters|model size|license", re.I)
ELO_ROW = re.compile(r"elo|arena|rating|codeforces|gdpval|briefcase|eq-bench|creative writing|"
                     r"\bwebdev\b|vending|sci-bench|ladder|lmsys|chatbot", re.I)


def make_rows(source, spec, tables_cache, log):
    fname = spec["file"]
    if not spec.get("eval_date"):
        spec = dict(spec, eval_date=page_date(source, fname))
    if fname not in tables_cache:
        tables_cache[fname] = load_tables(source, fname)
    tables = tables_cache[fname]
    ti = spec["table"]
    if callable(ti):
        cands = [i for i, t in enumerate(tables) if ti(t)]
        if not cands:
            log.append(f"NO TABLE match {fname} {spec.get('name','')}")
            return []
        ti = cands[0]
    if ti >= len(tables):
        log.append(f"NO TABLE {fname} #{ti}")
        return []
    t = tables[ti]
    grid = [list(r) for r in t["grid"]]
    cell_notes = {}
    if spec.get("grid_fn"):
        grid, cell_notes = spec["grid_fn"](grid)
    if spec.get("drop_rows"):
        grid = [r for i, r in enumerate(grid) if i not in spec["drop_rows"]]
    if spec.get("transpose"):
        grid = [list(x) for x in zip(*grid)]
    hdr = spec.get("hdr", 1)
    orient = spec.get("orient", "cols")
    url = spec.get("url") or page_url(source, fname)
    vendor_org = VENDOR_ORG[source]
    rows = []
    width = max(len(r) for r in grid)
    grid = [r + [""] * (width - len(r)) for r in grid]

    def header_text(ci):
        parts = []
        for r in range(hdr):
            x = grid[r][ci]
            if x and (not parts or parts[-1] != x):
                parts.append(x)
        return " ".join(parts)

    if orient == "cols":
        heads = [header_text(ci) for ci in range(width)]
        roles = dict(spec.get("roles", {}))
        lab = spec.get("lab")
        if lab is None:
            lab = 0
            for ci in range(width):
                h = clean_label(heads[ci])
                if spec.get("models") and (heads[ci] in spec["models"] or ci in spec["models"]):
                    break
                if h and model_org(h) and guess_role(h) is None:
                    break
                lab += 1
        for ci in range(lab):
            if ci not in roles:
                roles[ci] = guess_role(heads[ci]) or ("bench" if "bench" not in roles.values() else "category")
        if "bench" not in roles.values():
            # first unlabeled column after categories
            for ci in range(lab):
                if roles[ci] == "category" and ci == lab - 1:
                    roles[ci] = "bench"
        model_cols = []
        for ci in range(lab, width):
            h = heads[ci]
            mname = None
            if spec.get("models") is not None:
                mm = spec["models"]
                if ci in mm:
                    mname = mm[ci]
                elif h in mm:
                    mname = mm[h]
                elif clean_label(h) in mm:
                    mname = mm[clean_label(h)]
                elif spec.get("models_strict"):
                    mname = None
                else:
                    mname = clean_label(h)
            else:
                mname = clean_label(h)
            hset = ""
            if mname and spec.get("hdr_fn"):
                mname, hset = spec["hdr_fn"](h)
            elif mname and spec.get("hdr_split") and "\u2016" in h:
                hp = [x for x in h.split("\u2016") if clean_label(x)]
                if hp:
                    if spec.get("models") is None or mname == clean_label(h):
                        mname = clean_label(hp[0])
                    hset = " ".join(clean_label(x) for x in hp[1:])
            if mname:
                model_cols.append((ci, mname, h, hset))
        last_lab = {}
        fill = set(spec.get("fill_down", ()))
        for ci in range(lab):
            if roles.get(ci) == "category":
                fill.add(ci)
        for r in range(hdr, len(grid)):
            row = grid[r]
            if spec.get("skip_rows_re") and re.search(spec["skip_rows_re"], " ".join(row[:lab])):
                continue
            if all(not clean_label(x) for x in row[lab:]):
                # section/separator row (e.g. a category title spanning the table)
                for ci in range(lab):
                    if row[ci]:
                        last_lab[ci] = row[ci]
                continue
            lab_vals = {}
            for ci in range(lab):
                role = roles.get(ci)
                if ci in fill:
                    if clean_label(row[ci]):
                        last_lab[ci] = row[ci]
                    else:
                        row[ci] = last_lab.get(ci, "")
                if role and role != "skip":
                    v = row[ci]
                    if role in lab_vals:
                        if v and v != lab_vals[role]:
                            lab_vals[role] = (lab_vals[role] + " " + v).strip()
                    else:
                        lab_vals[role] = v
            bench_cell = lab_vals.get("bench", "")
            if not clean_label(bench_cell):
                # rows that continue a benchmark (e.g. a second harness) carry text in notes only
                if spec.get("carry_bench") and rows:
                    bench_cell = rows[-1]["_bench_cell"]
                else:
                    continue
            for ci, mname, h, hset in model_cols:
                lv = dict(lab_vals, hdr_setting=hset) if hset else lab_vals
                if (r, ci) in cell_notes:
                    lv = dict(lv, cell_note=cell_notes[(r, ci)])
                emit(rows, spec, source, vendor_org, url, mname, h, bench_cell, lv, row[ci], log, t)
    else:  # models in rows
        lab = spec.get("lab", 1)
        heads = [header_text(ci) for ci in range(width)]
        for r in range(hdr, len(grid)):
            row = grid[r]
            parts = []
            for ci in range(lab):
                x = row[ci]
                if x and (not parts or parts[-1] != x):
                    parts.append(x)
            mlabel = " ".join(parts)
            mname = clean_label(mlabel)
            if spec.get("models") is not None:
                mm = spec["models"]
                if mlabel in mm:
                    mname = mm[mlabel]
                elif mname in mm:
                    mname = mm[mname]
                elif spec.get("models_strict"):
                    mname = None
            if not mname:
                continue
            for ci in range(lab, width):
                if ci in spec.get("skip_cols", ()):
                    continue
                bench_cell = heads[ci]
                lab_vals = {"bench": bench_cell}
                if spec.get("col_setting") and ci in spec["col_setting"]:
                    lab_vals["notes"] = spec["col_setting"][ci]
                if spec.get("col_subset") and ci in spec["col_subset"]:
                    lab_vals["subset"] = spec["col_subset"][ci]
                if spec.get("col_bench") and ci in spec["col_bench"]:
                    lab_vals["bench"] = spec["col_bench"][ci]
                    bench_cell = spec["col_bench"][ci]
                emit(rows, spec, source, vendor_org, url, mname, mlabel, bench_cell, lab_vals, row[ci], log, t)
    for x in rows:
        x["_table"] = f"{fname}#T{ti}"
    return rows


def pick_bench_part(parts):
    """Index of the part of a 'Benchmark‖description' (or 'description‖Benchmark') cell that names the
    benchmark: fewest lowercase-initial words, then most capitals/digits."""
    best, key = 0, None
    for i, p in enumerate(parts):
        c = clean_label(p)
        lc = sum(1 for w in c.split() if len(w) > 2 and w[0].islower() and w[0].isascii())
        if re.match(r"(?i)(as of|updated)\b|\(", c):
            lc += 10
        k = (lc, -len(re.findall(r"[A-Z0-9]", c)), i)
        if key is None or k < key:
            best, key = i, k
    return best


def emit(rows, spec, source, vendor_org, url, mname, mhead, bench_cell, lab_vals, cell, log, t):
    bench = clean_label(bench_cell)
    if spec.get("bench_part") is not None and "\u2016" in bench_cell:
        bp = [x for x in bench_cell.split("\u2016") if clean_label(x)]
        i = spec["bench_part"]
        if i == "auto":
            i = pick_bench_part(bp)
        if bp and -len(bp) <= i < len(bp):
            bench = clean_label(bp[i])
            rest = " ".join(clean_label(x) for j, x in enumerate(bp) if j != (i % len(bp)))
            if rest:
                lab_vals = dict(lab_vals, desc=rest)
    if spec.get("bench_map") and bench in spec["bench_map"]:
        bench = spec["bench_map"][bench]
        if bench is None:
            return
    if spec.get("skip_bench") and re.search(spec["skip_bench"], bench, re.I):
        return
    if SKIP_ROW.search(bench) and not spec.get("no_skip_row"):
        return
    if spec.get("skip_cells") and (mname, bench) in spec["skip_cells"]:
        log.append(f"SKIP (spec) {spec['file']} [{mname} | {bench}] = {cell!r}")
        return
    if spec.get("split_multi"):
        for pat, subs in spec["split_multi"]:
            if re.search(pat, bench, re.I):
                parts = [x.strip() for x in re.split(r"\s*/\s*", clean_label(cell))]
                if len(parts) == len(subs):
                    for sub, part in zip(subs, parts):
                        lv = dict(lab_vals)
                        lv["subset"] = sub
                        sp = dict(spec)
                        sp.pop("split_multi")
                        emit(rows, sp, source, vendor_org, url, mname, mhead, bench_cell, lv, part, log, t)
                    return
    pv = parse_value(cell)
    if pv is None:
        return
    if pv.get("usd") and pv.get("value") is not None and spec.get("usd_ok") and \
            re.search(spec["usd_ok"], bench, re.I):
        return _push(rows, spec, source, vendor_org, url, mname, mhead, bench, bench_cell, lab_vals, pv["value"],
                     "other", "usd", "", cell, dict(pv, extra=""), ["US dollars (raw), not a fraction"])
    if pv.get("value") is None or pv.get("usd"):
        log.append(f"SKIP cell {spec['file']} [{mname} | {bench}] = {cell!r}")
        return
    ex_stripped = re.sub(r"\d+\s*-?\s*shots?|\b[a-z]+@\d+|\d+k\b|\(.*?\)|\[.*?\]", "", pv.get("extra", ""),
                         flags=re.I)
    if pv["n_numbers"] > 1 and NUM_RE.search(ex_stripped) and not spec.get("multi_ok"):
        # e.g. "56.0 / 61.2" or "93.3 (cons@64)"; keep first number only if the rest is a clearly labelled
        # secondary number in parentheses
        if not re.fullmatch(r"\(.*\)|\[.*\]", pv["extra"].strip()) and not spec.get("first_number"):
            log.append(f"MULTI cell {spec['file']} [{mname} | {bench}] = {clean_label(cell)!r}")
            return
    unit = spec.get("unit", "pct")
    if spec.get("unit_by_bench"):
        for pat, u in spec["unit_by_bench"]:
            if re.search(pat, bench, re.I):
                unit = u
                break
    v = pv["value"]
    stderr = ""
    scale = "fraction"
    metric = lab_vals.get("metric", "") and clean_label(lab_vals.get("metric", ""))
    notes = []
    if unit == "elo" or (unit in ("pct", "auto") and not pv["pct"] and v > 100):
        scale = "elo" if (ELO_ROW.search(bench) or unit == "elo" or
                          re.search(r"\belo\b", clean_label(lab_vals.get("notes", "")), re.I)) else "other"
        if not metric:
            metric = "elo" if scale == "elo" else "score"
        if scale == "other":
            notes.append("value > 100 without %, kept raw")
        if pv["ci"] is not None:
            stderr = round(pv["ci"] / 1.96, 4)
            notes.append(f"stderr = ±{pv['ci']} 95% CI / 1.96")
        return _push(rows, spec, source, vendor_org, url, mname, mhead, bench, bench_cell, lab_vals, v,
                     scale, metric, stderr, cell, pv, notes)
    if unit == "other":
        scale = "other"
        value = v
        notes.append(spec.get("other_note", "raw value, not a percentage"))
    elif unit == "frac":
        value = v
        if pv["pct"]:
            value = v / 100
    elif unit == "frac_or_pct":  # fraction if printed <= 1 without %, else percent
        value = v
        if pv["pct"] or v > 1:
            value = round(v / 100, 6)
            if not pv["pct"]:
                notes.append("printed without % sign; read as percent")
    else:  # pct
        if v > 100 + 1e-9:
            log.append(f"PCT>100 {spec['file']} [{mname} | {bench}] = {cell!r}")
            return
        value = round(v / 100, 6)
    if pv["ci"] is not None and scale == "fraction":
        div = 100 if unit == "pct" else 1
        stderr = round(pv["ci"] / div / 1.96, 6)
        notes.append(f"stderr = ±{pv['ci']} 95% CI / 1.96")
    _push(rows, spec, source, vendor_org, url, mname, mhead, bench, bench_cell, lab_vals, value, scale, metric,
          stderr, cell, pv, notes)


def _push(rows, spec, source, vendor_org, url, mname, mhead, bench, bench_cell, lab_vals, value, scale, metric,
          stderr, cell, pv, notes):
    settings = []
    if spec.get("setting"):
        settings.append(spec["setting"])
    if spec.get("effort_split"):
        me = re.match(r"^(.*?)\s*\(?\b(xHigh|High|Max|Medium|Low|Minimal|Agent Tools API|No Reasoning|"
                      r"Non[- ]Reasoning|Thinking \(High\)|Thinking \(Max\)|Thinking|Extended thinking|"
                      r"Dynamic)\)?$", mname, re.I)
        if me and me.group(1):
            settings.append(me.group(2))
            mname = me.group(1).strip()
    sh = clean_label(lab_vals.get("shots", ""))
    if sh in ("-", "—", "–", "n/a", "N/A"):
        sh = ""
    for par in re.findall(r"\(([^()]*)\)", bench):
        if re.search(r"shot|cot|chain|maj@|pass@|no tools|with tools|tools|thinking|f1\b|\bem\b|greedy", par, re.I):
            settings.append(par)
    if sh:
        settings.append(sh if re.search(r"shot", sh, re.I) else f"{sh}-shot")
    nt = clean_label(lab_vals.get("notes", ""))
    if nt:
        settings.append(nt)
    if lab_vals.get("desc") and spec.get("desc_setting"):
        settings.append(lab_vals["desc"].strip("() "))
    if lab_vals.get("hdr_setting"):
        settings.append(lab_vals["hdr_setting"])
    if spec.get("model_setting") and mname in spec["model_setting"]:
        settings.append(spec["model_setting"][mname])
    extra = clean_label(pv.get("extra", ""))
    if extra:
        settings.append(extra)
    org = spec.get("org_map", {}).get(mname) or model_org(mname)
    is_vendor = org == vendor_org
    if spec.get("vendor_models") is not None:
        is_vendor = mname in spec["vendor_models"]
        if is_vendor:
            org = vendor_org
    n = list(notes)
    fm = footnote_marks(mhead) + footnote_marks(bench_cell) + footnote_marks(cell)
    if fm:
        n.append(f"footnote marks in source: {fm}")
    if spec.get("notes"):
        n.append(spec["notes"])
    if scale == "fraction" and re.search(r"intelligence index|aa index|vals index", bench, re.I):
        n.append("index points (0-100) divided by 100")
    if spec.get("model_suffix") and not re.search(r"instruct|chat|\bit\b|\bpt\b|base", mname, re.I):
        n.append(f"suffix '{spec['model_suffix'].strip()}' added from table heading")
    if spec.get("model_notes") and mname in spec["model_notes"]:
        n.append(spec["model_notes"][mname])
    if not is_vendor:
        n.append(f"reported by {VENDOR_NAME[source]} about competitor")
    if lab_vals.get("cell_note"):
        n.append(lab_vals["cell_note"])
    if lab_vals.get("desc") and spec.get("desc_note", True) and not spec.get("desc_setting"):
        n.append(f"benchmark label in source: {clean_label(bench_cell)}")
    if spec.get("source_note"):
        n.append(spec["source_note"])
    sub = clean_label(lab_vals.get("subset", ""))
    if spec.get("subset"):
        sub = spec["subset"]
    cat = clean_label(lab_vals.get("category", ""))
    if cat and spec.get("category_note", True):
        n.append(f"category: {cat}")
    rows.append({
        "source": source,
        "model_raw": mname + ("" if re.search(r"instruct|chat|\bit\b|\bpt\b|base", mname, re.I)
                              else spec.get("model_suffix", "")),
        "model_org": org,
        "benchmark_raw": bench,
        "subset": sub,
        "metric": metric or spec.get("metric") or infer_metric(bench, scale),
        "value": value,
        "scale": scale,
        "stderr": stderr,
        "n_items": "",
        "setting": "; ".join(dict.fromkeys(s for s in settings if s)),
        "eval_date": spec.get("eval_date", ""),
        "vendor_reported": 1 if is_vendor else 0,
        "source_url": url,
        "notes": "; ".join(n),
        "_bench_cell": bench_cell,
        "_cell": cell,
    })


def infer_metric(bench, scale):
    if scale != "fraction":
        return "score"
    b = bench.lower()
    if re.search(r"intelligence index|aa index|vals index|capability index", b):
        return "index_score"
    if re.search(r"swe[- ]?bench|swe-lancer|terminal[- ]?bench|swe marathon|deepswe", b):
        return "resolved_rate"
    if re.search(r"humaneval|mbpp|livecodebench|\blcb\b|natural2code|codecontests|bigcodebench|aider|multipl-e|ds-1000", b):
        return "pass@1"
    if re.search(r"\bf1\b", b):
        return "f1"
    if re.search(r"\bem\b|exact match", b):
        return "exact_match"
    return "accuracy"


def write_csv(path, rows, columns=COLUMNS):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in columns})


def fmt_value(v):
    if isinstance(v, float):
        s = f"{v:.6f}".rstrip("0").rstrip(".")
        return s if s not in ("", "-0") else "0"
    return v


def finalize(rows):
    """Format values, drop exact duplicates (same model/bench/setting/value from repeated pages)."""
    seen = {}
    out = []
    for r in rows:
        r["value"] = fmt_value(r["value"])
        if isinstance(r.get("stderr"), float):
            r["stderr"] = fmt_value(r["stderr"])
        key = (r["model_raw"], r["benchmark_raw"], r["subset"], r["setting"], str(r["value"]), r["vendor_reported"])
        if key in seen:
            continue
        seen[key] = 1
        out.append(r)
    return out


def page_text(source: str, fname: str) -> str:
    return (ROOT / "data" / "raw" / source / "pages" / fname).read_text(encoding="utf-8", errors="replace")


def page_date(source: str, fname: str) -> str:
    h = page_text(source, fname)
    m = re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', h)
    if m:
        return m.group(1)
    m = re.search(r'<meta[^>]+(?:article:published_time|datePublished)[^>]+content="(\d{4}-\d{2}-\d{2})', h)
    return m.group(1) if m else ""


def chart_strings(source: str, fname: str):
    """aria-labels of role=img charts and figcaptions, in document order (unescaped text)."""
    h = page_text(source, fname)
    h = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", h, flags=re.S)
    out = []
    for m in re.finditer(r'aria-label="([^"]*)"[^>]*role="img"|role="img"[^>]*aria-label="([^"]*)"|'
                         r"<figcaption[^>]*>(.*?)</figcaption>", h, re.S):
        if m.group(3) is not None:
            t = re.sub(r"<[^>]+>", " ", m.group(3))
        else:
            t = m.group(1) or m.group(2)
        out.append(re.sub(r"\s+", " ", htmllib.unescape(t)).strip())
    return out


def split_top(s: str, sep: str = ","):
    parts, depth, cur = [], 0, []
    for ch in s:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch == sep and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur))
    return [p.strip() for p in parts if p.strip()]


ITEM_RE = re.compile(r"^(?P<model>.+?)\s+(?P<val>-?\d[\d,]*(?:\.\d+)?)(?P<pct>%)?(?P<rest>(?:\s*\([^()]*\))*)\s*$")


def parse_chart_items(body: str):
    """'A 12.3%, B 45 (40 to 50), C 77.3 (93.3 cons@64)' -> [(model, value, pct, rest)]"""
    out = []
    for it in split_top(body, ","):
        m = ITEM_RE.match(it)
        if not m:
            out.append((it, None, False, ""))
            continue
        out.append((m.group("model").strip(), float(m.group("val").replace(",", "")), bool(m.group("pct")),
                    m.group("rest").strip()))
    return out
