"""Shared helpers for vendor_openai.py / vendor_anthropic.py: schema, model-org detection, cell parsing."""
import csv
import re

COLUMNS = ["source", "model_raw", "model_org", "benchmark_raw", "subset", "metric", "value", "scale", "stderr",
           "n_items", "setting", "eval_date", "vendor_reported", "source_url", "notes"]
META_COLUMNS = ["model_raw", "org", "release_date", "open_weights", "params_b", "active_params_b",
                "training_compute_flop", "training_cutoff", "is_reasoning", "base_or_chat", "is_merge_or_finetune", "url"]

ORG_PATTERNS = [
    ("Anthropic", r"claude|\bopus\b|\bsonnet\b|\bhaiku\b|\bfable\b|\bmythos\b"),
    ("OpenAI", r"\bgpt|\bo1\b|\bo1-|\bo3\b|\bo3-|\bo4-mini|chatgpt|codex|openai|deep ?research|davinci|"
               r"\b4o\b|instructgpt|\bada\b|\bbabbage\b|\bcurie\b"),
    ("Google", r"gemini|gemma|palm|\bbard\b|flan|chinchilla|gopher"),
    ("Meta", r"llama"),
    ("xAI", r"\bgrok"),
    ("DeepSeek", r"deepseek"),
    ("Alibaba", r"qwen"),
    ("Moonshot AI", r"\bkimi"),
    ("Mistral AI", r"mistral|mixtral|magistral|devstral"),
    ("Zhipu AI", r"\bglm"),
    ("MiniMax", r"minimax"),
    ("Cohere", r"cohere|command[- ]r"),
    ("Amazon", r"\bnova\b"),
    ("Microsoft", r"\bphi-"),
    ("Inflection", r"inflection"),
    ("AI21", r"jurassic|jamba"),
]


def model_org(label: str):
    s = label.lower()
    for org, pat in ORG_PATTERNS:
        if re.search(pat, s):
            return org
    return ""


BENCH_NOT_MODEL = re.compile(r"\bMRCR|needles?\b|Proof Q&A|Graphwalks|SWE-Lancer|\bPRs\b", re.I)


def looks_like_model(label: str) -> bool:
    if BENCH_NOT_MODEL.search(label):   # vendor-branded benchmarks such as "OpenAI MRCR v2"
        return False
    return bool(model_org(label)) or bool(re.search(r"\b(human|expert|sota|state of the art|prior)\b", label.lower()))


PCT = re.compile(r"(-?\d+(?:\.\d+)?)\s*%")
NUM = re.compile(r"(?<![\w.])(-?\d+(?:,\d{3})*(?:\.\d+)?)(?![\w.])")
MISSING = {"", "-", "—", "–", "n/a", "N/A", "na", "NA", "x", "?"}


def parse_cell(cell: str):
    """Return dict(value, scale, metric_hint, extra) or None.

    Percentages become fractions. "$176K (35.1%)" -> fraction of payout 0.351. "$112K" -> usd 112000 (scale other).
    """
    c = cell.strip()
    if c in MISSING:
        return None
    m_usd = re.match(r"^\$\s*([\d.,]+)\s*([KkMm]?)\b", c)
    pcts = PCT.findall(c)
    if m_usd and pcts:
        return {"value": round(float(pcts[0]) / 100, 6), "scale": "fraction", "metric": "fraction_of_payout_earned",
                "extra": c}
    if m_usd:
        v = float(m_usd.group(1).replace(",", ""))
        mult = {"k": 1e3, "m": 1e6}.get(m_usd.group(2).lower(), 1)
        return {"value": v * mult, "scale": "other", "metric": "usd_earned", "extra": c}
    if pcts:
        rest = c[c.find("%") + 1:].strip()
        return {"value": round(float(pcts[0]) / 100, 6), "scale": "fraction", "metric": None, "extra": rest}
    m = NUM.search(c)
    if m and m.start() == 0:
        v = float(m.group(1).replace(",", ""))
        rest = c[m.end():].strip()
        return {"value": v, "scale": None, "metric": None, "extra": rest}
    return None


def clean_label(s: str) -> str:
    s = s.replace("‑", "-").replace("‐", "-").replace(" ", " ").replace(" ", " ")
    s = re.sub(r"\[\^[^\]]*\]", "", s)          # footnote markers from rsc dump
    s = re.sub(r"[¹²³⁴⁵⁶⁷⁸⁹⁰†‡§]+", "", s)
    s = re.sub(r"\*+", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


SETTING_KW = re.compile(r"no tools|\btools?\b|python|w/ ?search|with search|\+ ?search|search with|browsing|browser|"
                        r"terminal|thinking|reasoning effort|\beffort\b|pass ?@|\bshot\b|-shot|\bcot\b|"
                        r"chain[- ]of[- ]thought|maj@|cons@|consensus|grader|no reasoning", re.I)


def split_setting(label: str):
    """Move setting-like parentheticals out of a label. Returns (label_without, [settings])."""
    settings = []

    def repl(m):
        inner = m.group(1).strip()
        if SETTING_KW.search(inner) or inner.lower() in {"high", "medium", "low", "xhigh", "minimal", "max"}:
            settings.append(inner)
            return " "
        return m.group(0)

    out = re.sub(r"\(([^()]*)\)", repl, label)
    out = re.sub(r"\s+", " ", out).strip()
    return out, settings


def write_csv(path, rows, columns=COLUMNS):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in columns})


LOWER_BETTER = re.compile(r"lower is better|hallucination rate|error rate|edit distance|omnidocbench|"
                          r"hallucinations\b|incorrect_refusal|over-?refusal|deception|honeypot|circumvention|bypass|\bned\b", re.I)
# Higher-is-better labels that LOWER_BETTER would otherwise catch: compliance on "not over-refusal" sets,
# "1 - NED" style scores. (Before the \b fix, "ned\b" also matched "fraction_of_payout_earned".)
HIGHER_BETTER = re.compile(r"not over-?refusal|\b1\s*-\s*[\w-]*ned\b", re.I)


def fix_direction(row):
    """Schema: scale=fraction means 0-1 higher-better. Lower-is-better rates become scale=other with a note."""
    text = f"{row.get('benchmark_raw','')} {row.get('subset','')} {row.get('metric','')}"
    if LOWER_BETTER.search(text) and not HIGHER_BETTER.search(text) and row.get("scale") == "fraction":
        row["scale"] = "other"
        row["notes"] = (row.get("notes") or "") + "; lower is better (fraction of items, 0-1)"
    return row
