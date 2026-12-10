"""Build data/normalized/vendor_anthropic.csv from saved Anthropic pages + curated transcriptions.

Re-runnable offline: reads data/raw/vendor_anthropic/pages/*.html (fetched by vendor_fetch.py anthropic) and
pipeline/collect/vendor_manual/anthropic_manual.csv (hand transcription of system-card / model-card PDF tables).

Automatic parts:
  * The HTML benchmark table on the 5.x launch pages (class *_table with category/benchmark/value/qualifier spans).
  * The "Accuracy vs. cost" effort-sweep charts on the same pages: each point carries an aria-label
    "<model> · <effort>: <score> $<cost>", which is the exact plotted value.

Usage: python -I pipeline/collect/vendor_anthropic.py [--page <slug-substring>]
"""
import csv
import html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_common import COLUMNS, clean_label, fix_direction, model_org, write_csv  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PAGES = ROOT / "data/raw/vendor_anthropic/pages"
MANUAL = ROOT / "pipeline/collect/vendor_manual/anthropic_manual.csv"
OUT = ROOT / "data/normalized/vendor_anthropic.csv"
SRC = "vendor_anthropic"

# page file -> (url, date, page-level note)
LAUNCH = {
    "www.anthropic.com_claude-fable-and-mythos-5-1.html": (
        "https://www.anthropic.com/claude-fable-and-mythos-5-1", "2026-08-02",
        "Fable 5.1 evaluated with production safeguards on; safeguard interventions scored zero on OSWorld 2.0 / "
        "AutomationBench or were completed by fallback models (page caption)"),
    "www.anthropic.com_claude-fable-and-mythos-5-2.html": (
        "https://www.anthropic.com/claude-fable-and-mythos-5-2", "2026-11-09",
        "Fable 5.2/Fable 5.1/Opus 5.5 with safeguards on unless noted; each model's highest-available effort unless "
        "noted (page caption)"),
    "www.anthropic.com_claude-haiku-5-5.html": (
        "https://www.anthropic.com/claude-haiku-5-5", "2026-10-07", ""),
    "www.anthropic.com_claude-opus-5-5.html": (
        "https://www.anthropic.com/claude-opus-5-5", "2026-09-22",
        "Opus 5.5 adaptive thinking at max effort unless noted; production safeguards on, interventions completed by "
        "fallback models (page caption)"),
    "www.anthropic.com_claude-sonnet-5-5.html": (
        "https://www.anthropic.com/claude-sonnet-5-5", "2026-09-28", ""),
}

# settings stated in captions/footnotes for one cell rather than in the cell itself
OVERRIDE_SETTING = {
    ("www.anthropic.com_claude-opus-5-5.html", "Terminal-Bench 4.0", "Opus 5.5"):
        ("effort=xhigh", "caption: Terminal-Bench 4.0 reported for Opus 5.5 at xhigh effort (its highest score)"),
    ("www.anthropic.com_claude-opus-5-5.html", "Terminal-Bench 4.0", "GPT-6 Astra"):
        ("effort=high", "caption: GPT-6 Astra at high effort, as reported by OpenAI"),
    ("www.anthropic.com_claude-sonnet-5-5.html", "Terminal-Bench 4.0", "Opus 5.5"):
        ("effort=xhigh", "footnote: Opus 5.5 Terminal-Bench 4.0 at Xhigh effort"),
}

# page caption: "Unless otherwise noted, all Claude Opus 5.5 results use adaptive thinking at max effort."
DEFAULT_SETTING = {("www.anthropic.com_claude-opus-5-5.html", "Opus 5.5"): "adaptive thinking; effort=max"}

ANTH_FAMILY = re.compile(r"^(Opus|Sonnet|Haiku|Fable|Mythos)\b")


def norm_model(label):
    label = clean_label(label)
    if ANTH_FAMILY.match(label):
        label = "Claude " + label
    return label


class TableParser(HTMLParser):
    """Parse the zKqBAG-style benchmark table: header models, rows with label cell + value/qualifier spans."""

    def __init__(self):
        super().__init__()
        self.tables = []
        self.in_table = 0
        self.cur = None
        self.section = None      # 'thead'/'tbody'
        self.row = None
        self.cell = None
        self.span = None
        self.label_row = False
        self.th_scope = None

    def handle_starttag(self, tag, a):
        a = dict(a)
        cls = a.get("class") or ""
        if tag == "table" and "_table" in cls:
            self.in_table = 1
            self.cur = {"header": [], "rows": []}
            return
        if not self.in_table:
            return
        if tag in ("thead", "tbody"):
            self.section = tag
        elif tag == "tr":
            self.label_row = "label-row" in cls
            self.row = {"label": None, "cells": [], "rowspan": 1}
        elif tag in ("td", "th"):
            self.cell = {"tag": tag, "cls": cls, "scope": a.get("scope"), "values": [], "quals": [], "cat": "",
                         "bench": "", "text": "", "refnote": "", "rowspan": int(a.get("rowspan") or 1)}
        elif tag == "span" and self.cell is not None:
            for k in ("value", "qualifier", "category", "benchmark", "reference-note"):
                if re.search(r"_" + k + r"(\s|$)", cls):
                    self.span = k
                    self.cell["_buf"] = ""
                    return
            self.span = None

    def handle_endtag(self, tag):
        if not self.in_table:
            return
        if tag == "span" and self.cell is not None and self.span:
            txt = " ".join(self.cell.pop("_buf", "").split())
            {"value": self.cell["values"].append, "qualifier": self.cell["quals"].append}.get(
                self.span, lambda t: None)(txt)
            if self.span == "category":
                self.cell["cat"] = txt
            elif self.span == "benchmark":
                self.cell["bench"] = txt
            elif self.span == "reference-note":
                self.cell["refnote"] = txt
            self.span = None
        elif tag in ("td", "th") and self.cell is not None:
            c = self.cell
            self.cell = None
            if self.row is None:
                return
            if self.section == "thead":
                if c["tag"] == "th":
                    name = c["text"]
                    if c["refnote"]:
                        name = name.replace(c["refnote"], "").strip()
                    self.cur["header"].append({"name": " ".join(name.split()), "ref": bool(c["refnote"])})
                elif "gap" in c["cls"]:
                    self.cur["header"].append(None)
            else:
                if c["tag"] == "th" and c["scope"] == "row":
                    self.row["label"] = (c["cat"], c["bench"])
                    self.row["rowspan"] = c["rowspan"]
                elif c["tag"] == "td":
                    if "gap" in c["cls"]:
                        self.row["cells"].append(None)
                    else:
                        self.row["cells"].append(c)
        elif tag == "tr" and self.row is not None:
            if self.section == "tbody" and not self.label_row:
                self.cur["rows"].append(self.row)
            self.row = None
        elif tag == "table":
            self.tables.append(self.cur)
            self.in_table = 0

    def handle_data(self, d):
        if self.cell is not None:
            self.cell["text"] += d
            if self.span:
                self.cell["_buf"] += d


def footnotes(s):
    """Return {marker: text} from the page's 'Footnotes' block (numbered) ."""
    s2 = re.sub(r"<script.*?</script>|<style.*?</style>|<svg.*?</svg>", "", s, flags=re.S)
    i = s2.find(">Footnotes<")
    if i < 0:
        return {}
    t = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s2[i + 11:i + 20000])).split())
    t = re.split(r"\bFurther reading\b|\bResearch Policy\b|\bResearch Policy Commitments\b", t)[0]
    out = {}
    for m in re.finditer(r"(?:^|\s)(\d)\s+(.*?)(?=\s\d\s+[A-Z]|$)", t):
        out[m.group(1)] = m.group(2).strip()
    return out


def caption_notes(s, table_end):
    m = re.search(r"<figcaption.*?</figcaption>", s[table_end:table_end + 20000], re.S)
    if not m:
        return {}
    t = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(0))).split())
    out = {}
    for mk, pat in (("†", r"†\s*(.*?)(?=‡|$)"), ("‡", r"‡\s*(.*?)(?=†|$)")):
        mm = re.search(pat, t)
        if mm:
            out[mk] = mm.group(1).strip()
    for mm in re.finditer(r"(?:^|\s)(\d)\s+([A-Z][^:]{0,60}:.*?)(?=\s\d\s+[A-Z][^:]{0,60}:|$)", t):
        out[mm.group(1)] = mm.group(2).strip()
    return out


MARKS = re.compile(r"\s*(\[\d\]|[¹²³⁴⁵⁶⁷⁸⁹]+|[†‡])")
SUP = {"¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9"}


def marks_of(text):
    ms = []
    for m in MARKS.finditer(text):
        k = m.group(1).strip("[]")
        ms.append(SUP.get(k, k))
    return ms


def interpret_qual(q, bench):
    """Map a qualifier string to (setting, metric, scale, model_override, extra_note)."""
    ql = q.lower().strip()
    if not ql:
        return None, None, None, None, None
    if ql in ("with tools", "no tools", "without tools"):
        return ql, None, None, None, None
    if ql in ("partial", "strict"):
        return None, {"partial": "partial_credit_score", "strict": "strict_success_rate"}[ql], None, None, None
    if ql == "rubric":
        return None, "rubric_score", None, None, None
    if ql == "elo":
        return None, "elo", "elo", None, None
    m = re.match(r"^(low|medium|med|high|xhigh|max)( effort)?$", ql)
    if m:
        return "effort=" + m.group(1).replace("med", "medium").replace("mediumium", "medium"), None, None, None, None
    if ql in ("offline subset", "offline set"):
        return None, None, None, None, "SUBSET:offline subset"
    if ql == "without safeguards":
        return "without safeguards", None, None, None, None
    m = re.match(r"^\(?((?:mythos|fable|opus|sonnet|haiku|gpt)[\w .\-]*?)\)?$", ql)
    if m:
        return None, None, None, q.strip("() "), None
    return None, None, None, None, f"qualifier '{q}'"


def benchmark_split(bench):
    """'OSWorld 2.1 (offline set, partial)' -> benchmark + setting/subset bits."""
    b = clean_label(bench)
    setting, subset, metric = [], None, None
    m = re.match(r"^(.*?),\s*(main set)$", b)
    if m:
        return m.group(1).strip(), m.group(2), setting, metric
    m = re.search(r"\(([^()]*)\)\s*$", b)
    if m:
        inner = m.group(1)
        parts = [p.strip() for p in inner.split(",")]
        keep = []
        for p in parts:
            pl = p.lower()
            if pl in ("with tools", "no tools"):
                setting.append(pl)
            elif pl == "partial":
                metric = "partial_credit_score"
            elif pl == "relaxed score":
                metric = "relaxed_score"
            elif pl in ("offline subset", "offline set"):
                subset = pl
            else:
                keep.append(p)
        if len(keep) != len(parts):
            b = b[:m.start()].strip()
            if keep:
                subset = ", ".join(keep + ([subset] if subset else []))
        elif inner.lower() in ("main",):
            b = b[:m.start()].strip()
            subset = inner
    return b, subset, setting, metric


def parse_value(v):
    v = v.strip()
    if v in ("", "—", "-", "–"):
        return None
    marks = marks_of(v)
    v2 = MARKS.sub("", v).strip()
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)%", v2)
    if m:
        return round(float(m.group(1)) / 100, 6), "fraction", marks, v
    m = re.fullmatch(r"-?\d+(?:\.\d+)?", v2)
    if m:
        return float(v2), None, marks, v
    return None


def launch_rows(fname):
    url, date, page_note = LAUNCH[fname]
    s = (PAGES / fname).read_text(encoding="utf-8", errors="replace")
    p = TableParser()
    p.feed(s)
    rows = []
    fn = footnotes(s)
    fn.update(caption_notes(s, s.find("</table>")))
    for t in p.tables:
        header = t["header"]
        prev_label = None
        for r in t["rows"]:
            label = r["label"] or prev_label
            cont = r["label"] is None
            prev_label = label
            cat, bench_raw = label
            bmarks = marks_of(bench_raw)
            bench, subset, bset, bmetric = benchmark_split(MARKS.sub("", bench_raw))
            if len(r["cells"]) != len(header):
                raise ValueError(f"{fname}: row {bench_raw} has {len(r['cells'])} cells vs {len(header)} header")
            for h, c in zip(header, r["cells"]):
                if h is None or c is None:
                    continue
                if not c["values"]:
                    continue
                pv = parse_value(c["values"][0])
                if pv is None:
                    continue
                value, scale, vmarks, vraw = pv
                model = h["name"]
                setting = list(bset)
                metric = bmetric
                notes = [f"launch-post table, category '{cat}'"]
                if cont:
                    notes.append("second line of a split row")
                if h["ref"]:
                    notes.append("column shown 'For reference'")
                quals = list(c["quals"])
                extra_vals = []
                for q in quals:
                    # "75.3% (Mythos 5.2)" = a second value for another model in the same cell
                    mm = re.fullmatch(r"(-?\d+(?:\.\d+)?)%\s*\(([^)]+)\)", q.strip())
                    if mm:
                        extra_vals.append((round(float(mm.group(1)) / 100, 6), mm.group(2)))
                        continue
                    qm = marks_of(q)
                    vmarks = vmarks + qm
                    st, me, sc, mo, ex = interpret_qual(MARKS.sub("", q), bench)
                    if st:
                        setting.append(st)
                    if me:
                        metric = me
                    if sc:
                        scale = sc
                    if mo:
                        model = mo
                    if ex and ex.startswith("SUBSET:"):
                        subset = ex[7:]
                    elif ex:
                        notes.append(ex)
                ov = OVERRIDE_SETTING.get((fname, bench, model))
                if ov:
                    setting.append(ov[0])
                    notes.append(ov[1])
                dflt = DEFAULT_SETTING.get((fname, model))
                if dflt and not any(x.startswith("effort=") for x in setting):
                    setting.append(dflt)
                if scale is None:
                    if re.search(r"gdpval|aa-briefcase", bench, re.I) and value > 100:
                        scale, metric = "elo", "elo"
                        notes.append("number printed without unit; Artificial Analysis GDPval-AA/AA-Briefcase "
                                     "scores are Elo (the page's charts label this axis Elo)")
                    else:
                        scale = "other"
                        notes.append("unitless number as printed")
                if metric is None:
                    metric = "accuracy" if scale == "fraction" else ("elo" if scale == "elo" else "score")
                for mk in bmarks + vmarks:
                    if mk in fn:
                        notes.append(f"footnote {mk}: {fn[mk][:300]}")
                if page_note:
                    notes.append(page_note)
                mname = norm_model(model)
                org = model_org(mname)
                vr = 1 if org == "Anthropic" else 0
                if not vr:
                    notes.append("reported by Anthropic about competitor")
                base = {"source": SRC, "model_raw": mname, "model_org": org, "benchmark_raw": bench,
                        "subset": subset, "metric": metric, "value": value, "scale": scale,
                        "setting": "; ".join(dict.fromkeys(setting)) or None, "eval_date": date,
                        "vendor_reported": vr, "source_url": url,
                        "notes": "; ".join(notes + [f"cell '{vraw}{(' ' + ' / '.join(quals)) if quals else ''}'"])}
                rows.append(fix_direction(base))
                for ev, emodel in extra_vals:
                    r2 = dict(base)
                    r2.update(model_raw=norm_model(emodel), value=ev, model_org=model_org(norm_model(emodel)))
                    r2["notes"] = base["notes"] + f"; second value in cell, attributed to {emodel}"
                    rows.append(r2)
    return rows


EFFORT = {"low": "low", "med": "medium", "medium": "medium", "high": "high", "xhigh": "xhigh", "max": "max"}


def chart_rows(fname):
    """Effort-sweep 'Accuracy vs. cost' charts: one row per labelled point (score at an effort level)."""
    url, date, page_note = LAUNCH[fname]
    s = (PAGES / fname).read_text(encoding="utf-8", errors="replace")
    rows = []
    seen = set()
    for fig in re.finditer(r'<figure class="_3ia3wq_frame">(.*?)</figure>', s, re.S):
        body = fig.group(1)
        title = re.search(r'_3ia3wq_title">([^<]*)<', body)
        sub = re.search(r'_3ia3wq_subtitle">([^<]*)<', body)
        if not title:
            continue
        title = clean_label(html.unescape(title.group(1)))
        sub = html.unescape(sub.group(1)) if sub else ""
        texts = [html.unescape(x) for x in re.findall(r"<text[^>]*>([^<]*)</text>", body)]
        ylab = next((x for x in texts if re.search(r"score|elo|%|accuracy", x, re.I)), "")
        if "cost" not in sub.lower():
            continue
        for lab in re.findall(r'aria-label="([^"]*·[^"]*)"', body):
            lab = html.unescape(lab)
            m = re.fullmatch(r"(.+?) · ([A-Za-z]+): (-?[\d.,]+)(%?)(?: \$([\d.,]+))?", lab.strip())
            if not m:
                raise ValueError(f"{fname}: unparsed chart label {lab!r}")
            model, eff, val, pct, cost = m.groups()
            if eff.lower() not in EFFORT:
                raise ValueError(f"{fname}: unknown effort {eff!r}")
            v = float(val.replace(",", ""))
            if pct:
                v, scale = round(v / 100, 6), "fraction"
            elif re.search(r"elo", ylab + title, re.I):
                scale = "elo"
            else:
                scale = "other"
            bench, subset, bset, bmetric = benchmark_split(title)
            bset = list(bset)
            mm = re.fullmatch(r"(.+?)\s*\((with tools|no tools)\)", model)
            if mm:
                model = mm.group(1)
                bset.append(mm.group(2))
            mc = re.fullmatch(r"(.+?)\s*\((\$[\d.]+ cache reads)\)", model)
            if mc:  # pricing variant: same scores, different plotted cost
                model = mc.group(1)
                bset.append(f"cost priced at {mc.group(2)}")
            if re.search(r"partial", ylab, re.I):
                bmetric = "partial_credit_score"
            metric = bmetric or ("elo" if scale == "elo" else "accuracy")
            mname = norm_model(model)
            org = model_org(mname)
            vr = 1 if org == "Anthropic" else 0
            key = (mname, bench, subset, EFFORT[eff.lower()], tuple(bset))
            if key in seen:
                continue
            seen.add(key)
            notes = [f"effort-sweep chart '{title} - {sub}' point label '{lab}'"]
            if ylab:
                notes.append(f"y axis '{ylab}'")
            if cost:
                notes.append(f"cost per task ${cost} as plotted")
            if page_note:
                notes.append(page_note)
            if not vr:
                notes.append("reported by Anthropic about competitor")
            rows.append(fix_direction({
                "source": SRC, "model_raw": mname, "model_org": org, "benchmark_raw": bench, "subset": subset,
                "metric": metric, "value": v, "scale": scale,
                "setting": "; ".join(bset + [f"effort={EFFORT[eff.lower()]}"]), "eval_date": date,
                "vendor_reported": vr, "source_url": url, "notes": "; ".join(notes)}))
    return rows


def bar_rows(fname):
    """Single-value bar charts ('<benchmark> / Max score by model'): aria-label '<model>: <value>'."""
    url, date, page_note = LAUNCH[fname]
    s = (PAGES / fname).read_text(encoding="utf-8", errors="replace")
    rows = []
    for fig in re.finditer(r'<figure class="_3ia3wq_frame">(.*?)</figure>', s, re.S):
        body = fig.group(1)
        title = re.search(r'_3ia3wq_title">([^<]*)<', body)
        sub = re.search(r'_3ia3wq_subtitle">([^<]*)<', body)
        if not title or not sub or "max score by model" not in sub.group(1).lower():
            continue
        title = clean_label(html.unescape(title.group(1)))
        texts = [html.unescape(x) for x in re.findall(r"<text[^>]*>([^<]*)</text>", body)]
        ylab = next((x for x in texts if "%" in x), "")
        for lab in re.findall(r'aria-label="([^"]*)"', body):
            lab = html.unescape(lab)
            m = re.fullmatch(r"(.+?): (-?\d+(?:\.\d+)?)", lab)
            if not m:
                continue
            model, val = m.group(1), float(m.group(2))
            # the label under each bar, e.g. '(our run; High effort)'
            note_txt = ""
            if model in texts:
                i = texts.index(model)
                if i + 1 < len(texts) and texts[i + 1].startswith("("):
                    note_txt = texts[i + 1]
            eff = re.search(r"(low|medium|high|xhigh|max) effort", note_txt, re.I)
            mname = norm_model(model)
            org = model_org(mname)
            vr = 1 if org == "Anthropic" else 0
            notes = [f"bar chart '{title} - {sub.group(1)}' label '{lab}' {note_txt}".strip(), f"y axis '{ylab}'"]
            if not vr:
                notes.append("reported by Anthropic about competitor")
            bench, subset, bset, bmetric = benchmark_split(title)
            rows.append({"source": SRC, "model_raw": mname, "model_org": org, "benchmark_raw": bench,
                         "subset": subset, "metric": "average_success_rate" if "success" in ylab.lower() else "score",
                         "value": round(val / 100, 6) if "%" in ylab else val,
                         "scale": "fraction" if "%" in ylab else "other",
                         "setting": f"effort={eff.group(1).lower()}" if eff else None, "eval_date": date,
                         "vendor_reported": vr, "source_url": url, "notes": "; ".join(notes)})
    return rows


def load_manual():
    if not MANUAL.exists():
        return []
    out = []
    with open(MANUAL, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            r = {k: (v if v != "" else None) for k, v in r.items()}
            r["source"] = SRC
            out.append(r)
    return out


def dedupe(rows):
    seen, out = set(), []
    for r in rows:
        k = (r["model_raw"], r["benchmark_raw"], r.get("subset"), r.get("metric"), r.get("setting"),
             r["source_url"], str(r["value"]))
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    return out


def main():
    only = sys.argv[sys.argv.index("--page") + 1] if "--page" in sys.argv else None
    rows = []
    for fname in LAUNCH:
        if only and only not in fname:
            continue
        rows += launch_rows(fname)
        rows += chart_rows(fname)
        rows += bar_rows(fname)
    if only:
        for r in rows:
            print({k: r.get(k) for k in COLUMNS if r.get(k) not in (None, "")})
        return
    rows += load_manual()
    rows = dedupe(rows)
    write_csv(OUT, rows)
    print(f"wrote {len(rows)} rows -> {OUT}")


if __name__ == "__main__":
    main()
