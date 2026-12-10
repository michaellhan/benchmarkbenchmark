"""Google / DeepMind paper tables for vendor_google.py.

Pages (ar5iv / arxiv.org HTML, fetched by vendor_gmx_fetch.py):
  * PaLM            arXiv 2204.02311  (v1 2022-04-05)
  * PaLM 2          arXiv 2305.10403  (v1 2023-05-17)
  * Chinchilla      arXiv 2203.15556  (v1 2022-03-29; tables also report Gopher)
  * Gemini 1.0      arXiv 2312.11805v4 (v1 2023-12-19)
Table numbers in notes are the papers' own; `ti` below is the index of the extracted table. eval_date is the
arXiv v1 date. Each table is parsed by a small explicit loop because paper tables pack several numbers and
settings into one cell.
"""
import re

from vendor_gmx_core import clean_label, emit, load_tables, page_url

SRC = "vendor_google"
PALM = "ar5iv.labs.arxiv.org_html_2204.02311.html"
PALM2 = "ar5iv.labs.arxiv.org_html_2305.10403.html"
CHIN = "ar5iv.labs.arxiv.org_html_2203.15556.html"
GEM1 = "arxiv.org_html_2312.11805v4.html"
DATES = {PALM: "2022-04-05", PALM2: "2023-05-17", CHIN: "2022-03-29", GEM1: "2023-12-19"}
NAMES = {PALM: "PaLM paper (arXiv 2204.02311)", PALM2: "PaLM 2 technical report (arXiv 2305.10403)",
         CHIN: "Chinchilla paper (arXiv 2203.15556)", GEM1: "Gemini 1.0 report (arXiv 2312.11805v4)"}
SEP = "‖"
VAL = re.compile(r"^-?\d+(?:\.\d+)?\s*%?$")
ORG = {"Whisper": "OpenAI", "USM": "Google", "Inflection-2": "Inflection", "MT-NLG 530B": "Microsoft/NVIDIA",
       "Grok 1": "xAI", "LLAMA-2": "Meta", "Claude 2": "Anthropic"}


class Ctx:
    def __init__(self, cache, log):
        self.cache, self.log, self.rows = cache, log, []

    def table(self, fname, ti):
        if fname not in self.cache:
            self.cache[fname] = load_tables(SRC, fname)
        return self.cache[fname][ti]

    def put(self, fname, ti, model, bench, cell, setting="", subset="", metric="", unit="pct", note="",
            other_note="", vendor_models=None):
        t = self.table(fname, ti)
        m = re.search(r"Table (\w+)", t.get("caption") or "")
        tnum = m.group(1) if m else f"#{ti}"
        notes = [f"{NAMES[fname]} Table {tnum}; eval_date = arXiv v1 date"]
        if note:
            notes.append(note)
        spec = dict(file=fname, eval_date=DATES[fname], unit=unit, notes="; ".join(notes),
                    other_note=other_note or "raw value, not a percentage", org_map=ORG)
        if vendor_models is not None:
            spec["vendor_models"] = vendor_models
        lv = {"bench": bench, "notes": setting, "subset": subset, "metric": metric}
        n0 = len(self.rows)
        emit(self.rows, spec, SRC, "Google", page_url(SRC, fname), model, model, bench, lv, cell, self.log, t)
        for r in self.rows[n0:]:
            r["_table"] = f"{fname}#T{ti}"


def strip_marks(c):
    marks = [clean_label(x) for x in re.findall(r"⁅(.*?)⁆", c)]
    return re.sub(r"⁅.*?⁆", "", c), [m for m in marks if m]


def entries(cell):
    """'90.04%‖CoT@32⁅∗⁆‖83.7%‖5-shot' -> [('90.04%', 'CoT@32', ['∗'], ''), ('83.7%', '5-shot', [], '')]."""
    out = []
    for part in cell.split(SEP):
        marks = [clean_label(x) for x in re.findall(r"⁅(.*?)⁆", part) if clean_label(x)]
        p = re.sub(r"⁅.*?⁆", "", part)
        p = re.sub(r"\s+", " ", p.replace("\\%", "%")).strip()
        p = re.sub(r"\s*@\s*", "@", p)
        if re.fullmatch(r"[()\s]*", p):
            p = ""
        if not p and not marks:
            continue
        if VAL.match(p):
            out.append([p, [], marks, []])
        elif out:
            out[-1][2] += marks
            if not p:
                continue
            if re.search(r"et al\.|\d{4}\)", p):
                out[-1][3].append(p.strip("() "))
            else:
                out[-1][1].append(p)
    return [(v, " ".join(s).replace("( ", "(").strip(), m, " ".join(c)) for v, s, m, c in out]


def cell_note(marks, cite):
    n = []
    if marks:
        n.append("footnote marks in source: " + " ".join(marks))
    if cite:
        n.append(f"value cited in source from {cite}")
    return "; ".join(n)


def bench_parts(c):
    parts = [clean_label(x) for x in strip_marks(c)[0].split(SEP) if clean_label(x)]
    return (parts[0], " ".join(parts[1:])) if parts else ("", "")


# ------------------------------------------------------------------ PaLM 2
def palm2(x):
    f = PALM2
    g = x.table(f, 1)["grid"]
    models = [clean_label(h) for h in g[0]]
    for row in g[2:]:
        b = clean_label(row[0])
        if not b or b == "Average":
            continue
        m = re.match(r"^(.*?)\s*\((EM|F1)\)$", b)
        bench, metric = (m.group(1), {"EM": "exact_match", "F1": "f1"}[m.group(2)]) if m else (b, "accuracy")
        for ci in range(1, 5):
            x.put(f, 1, models[ci], bench, row[ci], setting="1-shot", metric=metric,
                  note=(f"benchmark label in source: {b}" if m else "") +
                       ("; 'PaLM' is PaLM 540B" if models[ci] == "PaLM" else ""))
    g = x.table(f, 2)["grid"]
    for row in g[2:]:
        lang = clean_label(row[0])
        if not lang or lang == "Average":
            continue
        for ci in range(1, 9):
            ctx = clean_label(g[0][ci])
            x.put(f, 2, clean_label(g[1][ci]), "TyDi QA", row[ci], setting=f"1-shot; {ctx}", subset=lang,
                  metric="f1")
    g = x.table(f, 4)["grid"]
    for row in g[1:]:
        bench = clean_label(row[0])
        for ci in (2, 3, 4):
            model = clean_label(g[0][ci])
            for v, s, marks, cite in entries(row[ci]):
                shots = re.fullmatch(r"\((\d+)\)", s)
                x.put(f, 4, model, bench, v, setting=f"{shots.group(1)}-shot" if shots else s,
                      note="; ".join(y for y in (cell_note(marks, cite),
                                                 "PaLM 2 = instruction-tuned variant per caption" if model == "PaLM 2"
                                                 else "letter footnotes give the cited source of the number")
                                     if y))
    g = x.table(f, 6)["grid"]
    for row in g[1:]:
        bench = clean_label(row[0])
        for ci in range(2, 7):
            model = clean_label(g[0][ci])
            vs = [p.strip() for p in clean_label(row[ci]).split("/")]
            if len(vs) == 2:
                pairs = [(vs[0], "chain-of-thought"), (vs[1], "chain-of-thought + self-consistency")]
            else:
                pairs = [(vs[0], "chain-of-thought")]
            for v, s in pairs:
                x.put(f, 6, model, bench, v, setting=s,
                      note="'A / B' cells read as CoT / self-consistency per caption")
    g = x.table(f, 7)["grid"]
    for row in g[2:]:
        model = "PaLM 2-S*" if clean_label(row[0]).startswith("PaLM 2-S") else clean_label(row[0])
        for ci in range(1, 7):
            k = clean_label(g[1][ci])
            x.put(f, 7, model, clean_label(g[0][ci]), strip_marks(row[ci])[0], setting=k, metric=k,
                  note="PaLM 2-S* = PaLM 2-S with extra code tokens" if "S*" in model else
                  ("ARCADE value from this report; HumanEval/MBPP cited from PaLM paper" if "Coder" in model else ""))


# ------------------------------------------------------------------ PaLM
def palm(x):
    f = PALM
    g = x.table(f, 7)["grid"]
    for row in g[1:]:
        m = clean_label(row[0])
        note = ""
        if "Prior SOTA" in m:
            m, note = "Chinchilla 70B", "row label in source: 'Chinchilla 70 B (Prior SOTA)'"
        m = re.sub(r"(\d+) B\b", r"\1B", m)
        for ci in range(1, 6):
            sub = "" if ci == 1 else clean_label(g[0][ci]).lower()
            x.put(f, 7, m, "MMLU", row[ci], setting="5-shot", subset=sub, note=note)
    g = x.table(f, 11)["grid"]
    for row in g[1:]:
        lab = clean_label(row[0])
        mm = re.match(r"^(PaLM \d+B|GPT-3)\s*(.*)$", lab)
        if not mm:
            continue
        model, tech = mm.group(1), mm.group(2).lstrip("+ ").replace("+", " + ")
        x.put(f, 11, model, "GSM8K", row[1], setting=("8-shot; " + tech).strip("; "),
              note=f"row label in source: '{lab}'")
    g = x.table(f, 22)["grid"]
    for row in g[4:]:
        lab = clean_label(row[0])
        mm = re.match(r"^(.*?)\s+(0-shot|few-shot)$", lab)
        if not mm:
            continue
        bench = mm.group(1)
        metric = "exact_match" if re.search(r"natural q|trivia", bench, re.I) else "accuracy"
        for ci in range(1, 6):
            x.put(f, 22, clean_label(g[0][ci]), bench, row[ci], setting=mm.group(2), metric=metric)


# ------------------------------------------------------------------ Chinchilla (DeepMind) incl. Gopher
def chinchilla(x):
    f = CHIN
    for row in x.table(f, 8)["grid"]:
        lab = clean_label(row[0])
        mm = re.match(r"^(GPT-3|Gopher|Chinchilla)\s+(5-shot)$", lab)
        if mm:
            x.put(f, 8, mm.group(1), "MMLU", row[1], setting="5-shot",
                  note="GPT-3 number taken from Hendrycks et al. (2020) per caption" if mm.group(1) == "GPT-3" else "")
    g = x.table(f, 9)["grid"]
    for row in g[1:]:
        mm = re.match(r"^(.*?)\s+(Zero-Shot|Few-Shot)$", clean_label(row[0]))
        for ci in range(1, 5):
            x.put(f, 9, clean_label(g[0][ci]), mm.group(1), row[ci], setting={"Zero-Shot": "0-shot"}.get(mm.group(2), mm.group(2).lower()),
                  note="caption: GPT-3 and MT-NLG use a different prompt format on RACE, not comparable"
                  if "RACE" in mm.group(1) and ci > 2 else "")
    g = x.table(f, 10)["grid"]
    for row in g[1:]:
        for ci in range(1, 5):
            x.put(f, 10, clean_label(g[0][ci]), clean_label(row[0]), row[ci], setting="0-shot")
    g = x.table(f, 11)["grid"]
    for row in g[1:]:
        bl = clean_label(row[0])
        mm = re.match(r"^(.*?)\s*\((.*)\)$", bl)
        bench, sub = (mm.group(1), mm.group(2)) if mm else (bl, "")
        for ci in range(2, 5):
            x.put(f, 11, clean_label(g[0][ci]), bench, row[ci], setting=clean_label(row[1]), subset=sub,
                  metric="exact_match")
    g = x.table(f, 26)["grid"]
    for row in g[1:]:
        for c0 in (0, 3):
            task = clean_label(row[c0])
            if not task:
                continue
            for ci, model in ((c0 + 1, "Chinchilla"), (c0 + 2, "Gopher")):
                x.put(f, 26, model, "MMLU", row[ci], setting="5-shot", subset=task)


# ------------------------------------------------------------------ Gemini 1.0 report
def gemini1(x):
    f = GEM1
    g = x.table(f, 1)["grid"]
    heads = [clean_label(h).replace("Inflect- ion-2", "Inflection-2") for h in g[0]]
    for row in g[1:]:
        bench, desc = bench_parts(row[0])
        unit = "other" if bench == "WMT23" else "pct"
        metric = "bleurt" if bench == "WMT23" else ("f1" if bench == "DROP" else "")
        for ci in range(1, len(heads)):
            for v, s, marks, cite in entries(row[ci]):
                x.put(f, 1, heads[ci], bench, v, setting=s, metric=metric, unit=unit,
                      other_note="BLEURT score as printed (0-100 scale), kept raw",
                      note="; ".join(y for y in (cell_note(marks, cite), f"benchmark description in source: {desc}"
                                                 if desc else "") if y))
    g = x.table(f, 2)["grid"]
    for row in g[2:]:
        bench, desc = bench_parts(row[0])
        sh = re.fullmatch(r"\((\d+-shot)\)", desc)
        for ci in (1, 3):
            x.put(f, 2, clean_label(g[0][ci]), bench, row[ci], setting=sh.group(1) if sh else "",
                  subset="" if sh else desc.strip("()"),
                  note="'normalized by Pro' columns not collected")
    g = x.table(f, 3)["grid"]
    for row in g[1:]:
        sub = clean_label(row[0])
        for ci in range(1, 7):
            x.put(f, 3, clean_label(g[0][ci]), "WMT23", row[ci], setting="1-shot", subset=sub, metric="bleurt",
                  unit="other", other_note="average BLEURT as printed (0-100 scale), kept raw")
    g = x.table(f, 6)["grid"]
    for row in g[1:]:
        bench, desc = bench_parts(row[0])
        mm = re.match(r"^(.*?)\s*\((.*)\)$", bench)
        bname, split = (mm.group(1), mm.group(2)) if mm else (bench, "")
        for ci in range(1, 6):
            hp = [clean_label(p) for p in g[0][ci].split(SEP) if clean_label(p)]
            model = " ".join(hp[:2]) if hp[0] == "Gemini" else hp[0]
            hset = " ".join(hp[2:]).strip("()")
            for v, s, marks, cite in entries(row[ci]):
                setting = "; ".join(y for y in (split, hset, s.strip("()")) if y)
                x.put(f, 6, model, bname, v, setting=setting, note=cell_note(marks, cite))
    g = x.table(f, 7)["grid"]
    for row in g[2:]:
        sub = clean_label(row[0])
        for ci in range(1, 4):
            k = clean_label(g[1][ci])
            mm = re.match(r"^(.*?)\s*\((.*)\)$", clean_label(g[0][ci]))
            x.put(f, 7, mm.group(1), "MMMU", row[ci], setting=f"val; {mm.group(2)}; {k}",
                  subset="" if sub == "Overall" else sub)
    g = x.table(f, 10)["grid"]
    for row in g[1:]:
        bench, desc = bench_parts(row[1])
        metric = "wer" if "WER" in row[2] else "bleu"
        for ci in range(3, 7):
            hp = [clean_label(p) for p in g[0][ci].split(SEP) if clean_label(p)]
            model = hp[0]
            for v, s, marks, cite in entries(row[ci]):
                v2 = v.replace(" %", "%")
                if metric == "wer":
                    x.put(f, 10, model, bench, v2, setting=s.strip("()"), subset=desc.strip("()"), metric="wer",
                          unit="pct", note="word error rate, lower is better")
                else:
                    x.put(f, 10, model, bench, v2, setting=s.strip("()"), subset=desc.strip("()"), metric="bleu",
                          unit="other", other_note="BLEU as printed (0-100 scale), kept raw")


def rows(cache, log):
    x = Ctx(cache, log)
    for fn in (palm, palm2, chinchilla, gemini1):
        try:
            fn(x)
        except Exception as e:  # keep the rest of the collector running; reported in parse_log
            log.append(f"PAPER ERROR {fn.__name__}: {e!r}")
    return x.rows
