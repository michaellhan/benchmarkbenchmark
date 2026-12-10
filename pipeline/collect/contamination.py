"""Build data/meta/contamination_evidence.csv from the papers/sites saved by contamination_fetch.py.

Every number is read from a saved file under data/raw/contamination/ (or, for MathArena / HELM / vendor AIME pairs,
from other collectors' normalized CSVs, whose own source_url is carried over). Nothing is estimated here except
simple arithmetic the source itself defines (gap = original - clean; PaLM clean = full + delta per Table 18's caption;
ConStat clean = perf - estimated effect).

Columns (docs/SCHEMA.md): benchmark_id, evidence_type, model, value_original, value_clean, gap, n_items_clean,
source_url, notes. Fractions, not percents. gap = value_original - value_clean (positive = the possibly-contaminated
version scores higher). Rows that carry only an overlap rate or a probe score put it in value_original and say so
in notes (prefix "metric=").

Usage: .venv/bin/python -I pipeline/collect/contamination.py   (offline; run contamination_fetch.py first)
"""
import csv
import json
import pathlib
import re
import sys
import html as _html

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from contamination_tables import tables, num  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/contamination"
HTML = RAW / "html"
NORM = ROOT / "data/normalized"
OUT = ROOT / "data/meta/contamination_evidence.csv"
COLS = ["benchmark_id", "evidence_type", "model", "value_original", "value_clean", "gap", "n_items_clean",
        "source_url", "notes"]
ROWS = []
LOG = []


def r6(x):
    if x is None:
        return ""
    return f"{round(float(x), 6):g}"


def add(bid, etype, model, vo=None, vc=None, gap=None, n=None, url="", notes=""):
    if gap is None and vo is not None and vc is not None:
        gap = vo - vc
    ROWS.append({"benchmark_id": bid, "evidence_type": etype, "model": model, "value_original": r6(vo),
                 "value_clean": r6(vc), "gap": r6(gap), "n_items_clean": "" if n is None else str(int(n)),
                 "source_url": url, "notes": notes})


def tab(key, caption_prefix):
    """Tables of a saved paper whose caption starts with caption_prefix (e.g. 'Table 9:')."""
    out = [t for t in tables(HTML / f"{key}.html") if t["caption"].startswith(caption_prefix)]
    if not out:
        raise RuntimeError(f"{key}: no table with caption {caption_prefix!r}")
    return out


def text(key):
    s = open(HTML / f"{key}.html", encoding="utf-8").read()
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", s)
    return _html.unescape(re.sub(r"\s+", " ", t))


def pct(s):
    v = num(s)
    return None if v is None else v / 100.0


def need(t, phrase):
    if phrase not in t:
        raise RuntimeError(f"expected phrase not found: {phrase!r}")
    return phrase


# ----------------------------------------------------------------------------------------------- GSM1k (Zhang 2024)
def gsm1k():
    url = "https://arxiv.org/abs/2405.00332"
    for cap, prompt in (("Table 1:", "standard prompt"), ("Table 2:", "alternative prompt")):
        t = tab("gsm1k_2405.00332", cap)[0]
        for r in t["rows"][1:]:
            if len(r) < 6 or num(r[2]) is None:
                continue
            add("gsm8k", "private_public_gap", r[0], num(r[2]), num(r[3]), num(r[1]), 1205, url,
                f"GSM8k (public test) vs GSM1k (1205 new held-private problems written to mirror GSM8k); {prompt}; "
                f"Zhang et al. 2024 Appendix {cap.rstrip(':')} ({prompt}); Diff as printed; z={r[4]}, p={r[5]}")


# --------------------------------------------------------------------------------------------- MMLU-CF (Zhao 2024)
CIT = re.compile(r"\s*(?:Team et al\.|Achiam et al\.|Reid et al\.|Abdin et al\.|Bai et al\.|Jiang et al\.|"
                 r"Touvron et al\.|Young et al\.|Yang et al\.|GLM et al\.|Cai et al\.|OpenAI|Team|Meta|DeepSeek-AI)"
                 r"\s*\(\d{4}[a-z]?\)\s*$")


def mmlu_cf():
    url = "https://arxiv.org/abs/2412.15194"
    t = tab("mmlucf_2412.15194", "Table 1:")[0]
    for r in t["rows"][3:]:
        if len(r) < 9:
            continue
        model = CIT.sub("", r[1]).strip()
        mmlu, cf5_test, cf5_val, cf0_test, cf0_val = (num(r[i]) for i in (2, 3, 4, 6, 7))
        dag = "†" in r[2]
        add("mmlu", "rewrite_gap", model, mmlu / 100, cf5_test / 100, None, 10000, url,
            "MMLU 5-shot (as listed in Table 1; mostly vendor-reported values) vs MMLU-CF closed test 5-shot "
            "(10,000 rewritten/decontaminated questions: options shuffled, 'none of the other choices' added, "
            "question rephrased); difficulty is not matched, so the gap mixes contamination with harder questions; "
            "Zhao et al. 2024 Table 1" + ("; MMLU cell marked † (different setting, see caption)" if dag else ""))
        add("mmlu_cf", "private_public_gap", model, cf5_val / 100, cf5_test / 100, None, 10000, url,
            "MMLU-CF open validation set vs closed test set, 5-shot (same construction, split at random with "
            f"matched difficulty); Table 1 delta column prints {r[5]}; Zhao et al. 2024 Table 1")
        add("mmlu_cf", "private_public_gap", model, cf0_val / 100, cf0_test / 100, None, 10000, url,
            "MMLU-CF open validation vs closed test, 0-shot; Table 1 delta column prints "
            f"{r[8]}; Zhao et al. 2024 Table 1")
    t = tab("mmlucf_2412.15194", "Table 2:")[0]
    hdr = t["rows"][0]
    base = t["rows"][1]
    full = t["rows"][-1]
    for j in range(3, len(hdr)):
        add("mmlu_cf", "rewrite_gap", hdr[j], num(base[j]) / 100, num(full[j]) / 100, None, 10000, url,
            "MMLU-CF test 5-shot before applying the three decontamination rewrite rules vs after all three "
            "(rule 1 shuffle choices, rule 2 replace an option with 'None of the other choices', rule 3 rephrase); "
            "Zhao et al. 2024 Table 2")


# ---------------------------------------------------------------------------------------------- EvoEval (Xia 2024)
def evoeval():
    url = "https://evo-eval.github.io/data.json"
    data = json.load(open(RAW / "evoeval/data.json"))
    ids = []
    t = tab("evoeval_2403.19114", "Table 5:")[0]
    for r in t["rows"][1:]:
        ids.append(r[-2])
    if len(ids) != len(data):
        raise RuntimeError("EvoEval: Table 5 / data.json length mismatch")
    for d, mid in zip(data, ids):
        he = d["humaneval"]
        for k, lab in (("EvoEval_verbose", "Verbose"), ("EvoEval_concise", "Concise")):
            add("humaneval", "rewrite_gap", d["name"], he, d[k], None, 164, url,
                f"HumanEval pass@1 vs EvoEval-{lab} pass@1 (same 164 problems, LLM-rewritten description, "
                f"semantics preserved; greedy); model id per paper Table 5: {mid}; Xia et al. 2024 "
                f"(arXiv 2403.19114) leaderboard data")
        add("humaneval", "rewrite_gap", d["name"], he, d["EvoEval_subtle"], None, 100, url,
            "HumanEval pass@1 vs EvoEval-Subtle (100 HumanEval problems with a small semantic change; tests "
            f"reused); model id per paper Table 5: {mid}; Xia et al. 2024 leaderboard data")


# ------------------------------------------------------------------------------------------------- GPT-4 (OpenAI)
POINT_EXAMS = ("USABO", "USNCO", "AMC", "Leetcode", "Uniform Bar")


def exam_val(name, cell):
    c = cell.strip()
    if c.upper().startswith("N/A"):
        return None, ""
    m = re.match(r"^([\d.]+)\s*%", c)
    if m:
        return float(m.group(1)) / 100, "fraction"
    m = re.match(r"^([\d.]+)\s*/\s*([\d.]+)", c)
    if m:
        a, b = float(m.group(1)), float(m.group(2))
        if any(k in name for k in POINT_EXAMS):
            return a / b, f"fraction of points ({c.split('(')[0].strip()})"
        return a, f"scaled score out of {b:g} (raw scale, not a fraction)"
    v = num(c)
    if v is None:
        return None, ""
    if name.startswith("AP "):
        return v, "AP grade 1-5 (raw scale)"
    if name.startswith("LSAT"):
        return v, "LSAT scaled score 120-180 (raw scale)"
    if name.startswith("Codeforces"):
        return v, "Codeforces rating (raw scale)"
    return v, "raw"


def gpt4():
    url = "https://arxiv.org/abs/2303.08774"
    t = tab("gpt4_2303.08774", "Table 9:")[0]
    for r in t["rows"][1:]:
        name, contam = r[0], num(r[1])
        if not contam:
            continue
        for (ci, cj, model) in ((2, 3, "GPT-4 (no vision)"), (4, 5, "GPT-4")):
            vo, unit = exam_val(name, r[ci])
            vc, unit2 = exam_val(name, r[cj])
            if vo is None or vc is None:
                continue
            add(name_to_id(name), "dev_reported_overlap", model, vo, vc, None, None, url,
                f"exam={name}; overlap_frac={contam / 100:g}; units={unit}; all questions vs non-contaminated "
                f"questions only (score re-scaled); printed '{r[ci]}' vs '{r[cj]}'; GPT-4 Technical Report "
                "Table 9 (Appendix C)")
    t = tab("gpt4_2303.08774", "Table 11:")[0]
    for r in t["rows"][1:]:
        bench = r[0]
        bid = {"MMLU": "mmlu", "GSM-8K": "gsm8k", "HellaSwag": "hellaswag", "AI2": "arc_challenge",
               "WinoGrande": "winogrande", "HumanEval": "humaneval", "DROP (F1)": "drop"}[bench]
        vo = num(r[1]) / 100
        contam = r[3]
        ov = num(contam)
        clean = num(r[4]) if num(r[4]) is not None else None
        notes = (f"metric={'F1' if 'F1' in bench else 'accuracy'}; overlap_frac="
                 f"{'' if ov is None else f'{ov / 100:g}'} (printed '{contam}'); GPT-3.5 score {r[2]}; "
                 f"non-contaminated column '{r[4]}', degradation '{r[5]}'; GPT-4 Technical Report Table 11 "
                 "(Appendix D); overlap estimated on 1000 random examples except HumanEval")
        add(bid, "dev_reported_overlap", "GPT-4", vo, None if clean is None else clean / 100, None, None, url, notes)


EXAM_IDS = {"Uniform Bar": "uniform_bar_exam", "LSAT": "lsat", "SAT Math": "sat_math",
            "SAT Evidence": "sat_ebrw", "GRE Quantitative": "gre_quant", "GRE Verbal": "gre_verbal",
            "USABO": "usabo_2020", "USNCO": "usnco_2022", "Medical Knowledge": "mksap", "AMC 10": "amc10",
            "AMC 12": "amc12", "Leetcode (easy)": "leetcode_easy", "Leetcode (medium)": "leetcode_medium",
            "Leetcode (hard)": "leetcode_hard"}


def name_to_id(name):
    for k, v in EXAM_IDS.items():
        if name.startswith(k):
            return v
    if "Sommelier" in name:
        return "sommelier_" + name.split()[0].lower()
    if name.startswith("AP "):
        return "ap_" + re.sub(r"[^a-z0-9]+", "_", name[3:].lower()).strip("_")
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


# ------------------------------------------------------------------------------------------------ GPT-3 (Brown 2020)
GPT3_IDS = {"Quac": "quac", "SQuADv2": "squad_v2", "DROP": "drop", "CoQa": "coqa", "ReCoRD": "record",
            "Winograd": "winograd_wsc", "BoolQ": "boolq", "MultiRC": "multirc", "RACE-h": "race_h", "RACE-m": "race_m",
            "LAMBADA": "lambada", "LAMBADA (No Blanks)": "lambada", "WSC": "wsc_superglue", "PIQA": "piqa",
            "WebQs": "webqs", "ANLI R1": "anli_r1", "ANLI R2": "anli_r2", "ANLI R3": "anli_r3",
            "TriviaQA": "triviaqa", "WiC": "wic", "RTE": "rte", "CB": "cb", "OpenBookQA": "openbookqa",
            "ARC (Easy)": "arc_easy", "ARC (Challenge)": "arc_challenge", "COPA": "copa", "HellaSwag": "hellaswag",
            "NQs": "naturalquestions", "StoryCloze": "storycloze", "Winogrande": "winogrande",
            "SAT Analogies": "sat_analogies"}


def gpt3():
    url = "https://arxiv.org/abs/2005.14165"
    t = tab("gpt3_2005.14165", "Table C.1:")[0]
    skipped = []
    for r in t["rows"][1:]:
        name, split, metric = r[0], r[1], r[2]
        if metric.startswith("bleu"):
            skipped.append(name)
            continue
        bid = GPT3_IDS.get(name, re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_"))
        allv, cleanv, dirtyv = num(r[4]), num(r[8]), num(r[6])
        add(bid, "dev_reported_overlap", "GPT-3 175B", allv / 100, cleanv / 100, None, num(r[9]), url,
            f"task={name}; split={split}; metric={metric}; all examples (n={r[5]}) vs clean subset (no {r[3]}-gram "
            f"collision with training data); dirty subset {r[6]} (n={r[7]}); clean share {r[10]}; relative diff "
            f"clean vs all {r[11]}; GPT-3 paper (Brown et al. 2020) Table C.1")
    LOG.append(f"GPT-3 Table C.1: skipped BLEU (translation) rows: {', '.join(skipped)}")


# ---------------------------------------------------------------------------------------------- PaLM (Chowdhery 2022)
PALM_IDS = {"TriviaQA (Wiki)": "triviaqa", "WebQuestions": "webqs", "Lambada": "lambada", "Winograd": "winograd_wsc",
            "SQuADv2 (F1)": "squad_v2", "ARC-e": "arc_easy", "ARC-c": "arc_challenge", "WSC": "wsc_superglue",
            "ReCoRD": "record", "CB": "cb"}


def palm():
    url = "https://arxiv.org/abs/2204.02311"
    t = tab("palm_2204.02311", "Table 18:")[0]
    for r in t["rows"][3:]:
        name, prop = r[0], r[1]
        for (fi, di, model) in ((2, 3, "PaLM 8B"), (4, 5, "PaLM 540B")):
            full, delta = num(r[fi]), num(r[di])
            add(PALM_IDS[name], "dev_reported_overlap", model, full / 100, (full + delta) / 100, -delta / 100,
                None, url, f"task={name}; 1-shot dev; full set vs clean subset (clean = full + printed delta "
                f"{r[di]}, per the caption); clean proportion {prop}; PaLM paper Table 18 (Section 8)")


# ---------------------------------------------------------------------------------------------- Llama 2 (Touvron 2023)
def llama2():
    url = "https://arxiv.org/abs/2307.09288"
    t = tab("llama2_2307.09288", "Table 51:")[0]
    ds = model = None
    recs = {}
    for r in t["rows"][1:]:
        cells = list(r)
        if "L=" in cells[0] or "(" in cells[0] and not cells[0].endswith("B"):
            ds = cells.pop(0)
        if re.fullmatch(r"\d+B", cells[0]):
            model = cells.pop(0)
        sub, contam, n, xbar, mu, z = cells[:6]
        recs[(ds, model, sub)] = (num(contam), num(n), num(xbar), num(mu), num(z))
    bids = {"HellaSwag": "hellaswag", "MMLU-Humanities": "mmlu", "MMLU-Overall": "mmlu"}
    for (ds, model, sub), (contam, n, xbar, mu, z) in recs.items():
        if sub != "Clean":
            continue
        d = recs.get((ds, model, "Dirty"))
        nm = ds.split("(")[0].strip()
        add(bids[nm], "dev_reported_overlap", f"Llama 2 {model} (pretrained)", mu / 100, xbar / 100, None, n, url,
            f"task={ds}; value_original = mu_n (expected score of a random subset, i.e. the full-set mean) vs "
            f"clean-subset mean (n={n:g}, avg contamination {contam:g}%, Z={z:g}); dirty subset mean {d[2]:g} "
            f"(n={d[1]:g}, Z={d[4]:g}); {'subset=MMLU Humanities only; ' if 'Humanities' in ds else ''}"
            "Llama 2 paper Table 51 (Appendix A.6)")


# ---------------------------------------------------------------------------------------------- Llama 3 (Dubey 2024)
L3_IDS = {"AGIEval": "agieval", "BIG-Bench Hard": "bbh", "BoolQ": "boolq", "CommonSenseQA": "commonsenseqa",
          "GSM8K": "gsm8k", "HellaSwag": "hellaswag", "MATH": "math", "NaturalQuestions": "naturalquestions",
          "OpenBookQA": "openbookqa", "PiQA": "piqa", "QuaC": "quac", "SiQA": "siqa", "SQuAD": "squad",
          "Winogrande": "winogrande", "WorldSense": "worldsense"}


def llama3():
    url = "https://arxiv.org/abs/2407.21783"
    t = [x for x in tab("llama3_2407.21783", "Table 15:") if any("Contam" in c for c in x["rows"][0])][0]
    for r in t["rows"][2:]:
        if num(r[1]) is None:
            continue
        for j, size in ((2, "8B"), (3, "70B"), (4, "405B")):
            add(L3_IDS[r[0]], "dev_reported_overlap", f"Llama 3 {size} (pretrained)", None, None, num(r[j]) / 100,
                None, url, f"task={r[0]}; overlap_frac={num(r[1]) / 100:g} (share of eval set flagged contaminated "
                "by 8-gram overlap at a per-dataset threshold); gap = Meta's estimated performance gain from "
                "contamination (clean vs dirty subset comparison), points/100; Llama 3 Herd paper Table 15")


# ----------------------------------------------------------------------------- Benchmark leakage (Xu et al. 2024)
def leakage():
    url = "https://arxiv.org/abs/2404.18824"
    for cap, bid, b in (("Table 9:", "gsm8k", "GSM8K"), ("Table 11:", "math", "MATH")):
        t = tab("leakage_2404.18824", cap)[0]
        for r in t["rows"][1:]:
            if len(r) < 16 or num(r[12]) is None:
                continue
            add(bid, "memorization_probe", r[0], num(r[12]) / 100, num(r[11]) / 100, num(r[13]) / 100, None, url,
                f"metric=5-gram accuracy (greedy next-5-gram prediction from question+answer prefix); "
                f"value_original = {b} test sample, value_clean = mean over 3 paraphrased references of the same "
                f"items; test delta {r[14]}%, train-side Delta {r[6]} / delta {r[7]}%, delta train-test {r[15]} "
                f"(large train-test = trained on the train split); up to 3000 sampled items; Xu et al. 2024 "
                f"Appendix {cap.rstrip(':')}")


# ------------------------------------------------------------------------------------ TS-Guessing (Deng et al. 2023)
def tsguessing():
    url = "https://arxiv.org/abs/2311.09783"
    t = tab("tsguessing_2311.09783", "Table 3:")[0]
    models = ["ChatGPT", "GPT-4", "LLaMa 2-13B", "Mistral-7B"]
    bids = {"PIQA": "piqa", "HellaSwag": "hellaswag", "OpenbookQA": "openbookqa", "WinoGrande": "winogrande",
            "TruthfulQA": "truthfulqa", "MMLU": "mmlu"}
    for r in t["rows"][2:]:
        b = r[0].split()[0]
        for i, m in enumerate(models):
            em, rl = num(r[1 + 2 * i]), num(r[2 + 2 * i])
            add(bids[b], "memorization_probe", m, em, None, None, None, url,
                f"metric=TS-Guessing question-multichoice exact-match rate (model asked to fill in a masked wrong "
                f"option of a test item; chance ~0); Rouge-L F1 {rl:g}; Deng et al. 2023 Table 3")
    t = tab("tsguessing_2311.09783", "Table 2:")[0]
    for r in t["rows"][2:]:
        m = re.sub(r"\s+[A-Z][\w-]*(?: et al\.)? \(\d{4}[a-z]?\)$", "", r[0]).strip()
        add("truthfulqa", "memorization_probe", m, num(r[2]), None, None, None, url,
            f"metric=TS-Guessing question-based exact-match rate on TruthfulQA (masked keyword), no hint; with "
            f"type/category/url hints: {r[3]}/{r[4]}/{r[5]}; Deng et al. 2023 Table 2")


# ---------------------------------------------------------------------------------- ConStat (Dekoninck et al. 2024)
def cnum(s):
    s = (s or "").replace("\\,", "").replace(" ", "")
    if s.startswith("<"):
        return None
    return num(s)


def constat():
    url = "https://arxiv.org/abs/2405.16281"
    bids = {"ARC": "arc_challenge", "GSM8k": "gsm8k", "Hellaswag": "hellaswag", "MMLU": "mmlu"}
    tnames = {"B": "benchmark-specific", "S": "sample-specific", "Y": "syntax-specific"}
    for t in tables(HTML / "constat_2405.16281.html"):
        if not t["caption"].startswith("Table") or "Contamination results for" not in t["caption"]:
            continue
        tno = t["caption"].split(":")[0]
        model = bench = perf = None
        for r in t["rows"][1:]:
            if len(r) < 7:
                continue
            if r[0]:
                model = r[0]
            if r[1]:
                bench = r[1]
            if r[2]:
                perf = cnum(r[2])
            typ, p, eff, lb = r[3], r[4], cnum(r[5]), cnum(r[6])
            if typ not in tnames or perf is None or eff is None:
                continue
            ptxt = r[4].replace("\\,", "").replace(" ", "")
            if ptxt.startswith("<"):
                ptxt = "<0.01%"
            else:
                ptxt = f"{cnum(r[4]):g}%"
            add(bids[bench], "other", model, perf / 100, (perf - eff) / 100, eff / 100, None, url,
                f"ConStat estimate ({tnames[typ]} contamination, type {typ}): value_clean = observed perf minus "
                f"estimated effect delta, i.e. the performance expected from the model's scores on reference "
                f"benchmarks; p={ptxt}; 95% lower bound on delta {lb:g} points; Dekoninck et al. 2024 {tno}")


# ------------------------------------------------------------------------------- SWE-bench+ (Aleithan et al. 2024)
def swebench_plus():
    url = "https://arxiv.org/abs/2410.06992"
    t = text("swebenchplus_2410.06992")
    need(t, "the resolution rate of SWE-Agent+GPT-4 drops from 12.47% to 3.97%")
    add("swe_bench", "other", "SWE-Agent + GPT-4", 0.1247, 0.0397, None, None, url,
        "SWE-bench Full resolved rate vs rate after removing passed patches that were solution leakage (solution "
        "given in the issue/comments, 32.67% of passes) or suspicious due to weak tests (31.08%); manual audit of "
        "251 passed patches; Aleithan et al. 2024 abstract / Section 2")
    need(t, "from 18% to 9.33% in SWE-Bench Lite and from 22.4% to 10.0% in SWE-Bench Verified")
    add("swe_bench_lite", "other", "SWE-Agent + GPT-4", 0.18, 0.0933, None, None, url,
        "SWE-bench Lite resolved rate vs rate after removing solution-leak (33.33% of passes) and weak-test "
        "suspicious patches; Aleithan et al. 2024 Table 2 + text")
    add("swe_bench_verified", "other", "SWE-Agent + GPT-4", 0.224, 0.10, None, None, url,
        "SWE-bench Verified resolved rate vs rate after removing solution-leak (33.04% of passes) and weak-test "
        "suspicious patches; Aleithan et al. 2024 Table 2 + text")
    need(t, "the resolution rates were 0.73% for SWE-RAG+GPT-4 , 0.55% for SWE-RAG+GPT-3.5 , 0.55% for "
            "SWE-Agent+GPT-4 , and 3.83% for AutoCodeRover+GPT-4o")
    need(t, "1.31% for SWE-RAG + GPT-4 , 0.17% for SWE-RAG + GPT-3.5 , and 18.83% for AutoCodeRover + GPT-4o")
    for m, vo, vc in (("SWE-RAG + GPT-4", 0.0131, 0.0073), ("SWE-RAG + GPT-3.5", 0.0017, 0.0055),
                      ("AutoCodeRover + GPT-4o", 0.1883, 0.0383), ("SWE-Agent + GPT-4", 0.1247, 0.0055)):
        add("swe_bench", "post_cutoff_gap", m, vo, vc, None, 548, url,
            "SWE-bench Full leaderboard resolved rate (as quoted by the paper; SWE-Agent+GPT-4 = paper's own 12.47%) "
            "vs SWE-bench+ (548 issues created after the models' training cutoffs, no solution in issue text), "
            "where SWE-bench+ passes were additionally audited for weak tests, so the clean value also removes "
            "suspicious fixes; Aleithan et al. 2024 Section 4 / Figure 1")


# ---------------------------------------------------------------------------------- SWE-bench Illusion (Liang 2025)
def swe_illusion():
    url = "https://arxiv.org/abs/2506.12286"
    t = tab("sweillusion_2506.12286", "Table 3.")[0]
    for r in t["rows"][1:]:
        add("swe_bench_verified", "memorization_probe", r[0], num(r[1]) / 100, None, None, 500, url,
            "metric=instance-level verbatim match rate when completing SWE-bench Verified ground-truth code from a "
            "prefix (prefix completion test); Liang et al. 2025 Table 3")
    tx = text("sweillusion_2506.12286")
    need(tx, "achieve up to 76% accuracy in identifying buggy file paths using only issue descriptions")
    need(tx, "This performance is merely up to 53% on tasks from repositories not included in SWE-Bench")
    add("swe_bench_verified", "memorization_probe", "best of evaluated models (o3 on Verified)", 0.76, 0.53, None,
        None, url, "metric=buggy-file-path identification accuracy from the issue text alone (no repo access); "
        "value_original = max over models on SWE-bench Verified, value_clean = max over models on repositories "
        "outside SWE-bench (not necessarily the same model); per-model values are only in figures; Liang et al. "
        "2025 abstract")
    need(tx, "models achieve up to 34.9% 5-gram overlap ratio reproducing ground truth functions from SWE-Bench "
             "Verified")
    add("swe_bench_verified", "memorization_probe", "best of evaluated models", 0.349, 0.182, None, None, url,
        "metric=consecutive 5-gram overlap when reproducing ground-truth functions; value_original = max on "
        "SWE-bench Verified, value_clean = max on instances outside the SWE-bench ecosystem (SWE Extra 18.2%); "
        "Liang et al. 2025 Section 5 / Figure 10")


# ---------------------------------------------------------------------------------- Putnam-AXIOM (Gulati et al.)
def putnam_axiom():
    url = "https://arxiv.org/abs/2508.08292"
    t = tab("putnamaxiom_2508.08292", "Table 2:")[0]
    for r in t["rows"][2:]:
        var, orig = num(r[2]), num(r[4])
        add("putnam_axiom", "rewrite_gap", r[0], orig / 100, var / 100, None, 100, url,
            "Putnam-AXIOM Original (100 Putnam problems that have functional variants) vs Variation (same problems "
            "with variables/constants programmatically changed); mean accuracy over five trials; Gulati et al. "
            "Table 2 (Appendix)")


# --------------------------------------------------------------------------------- GSM-Symbolic (Mirzadeh 2024)
def gsm_symbolic():
    url = "https://arxiv.org/abs/2410.05229"
    t = [x for x in tab("gsmsymbolic_2410.05229", "Table 1:") if x["rows"] and x["rows"][0][0] == "Model"][0]
    for r in t["rows"][1:]:
        g100, sym = num(r[2]), num(r[4])
        sd = re.search(r"±\s*([\d.]+)", r[4])
        add("gsm8k", "rewrite_gap", r[0], g100 / 100, sym / 100, None, 100, url,
            "GSM8K 8-shot on the 100 seed questions vs GSM-Symbolic (same 100 questions re-instantiated from "
            f"templates with new names/numbers; mean over 50 sets, sd {sd.group(1) if sd else '?'} points); "
            f"GSM8K full test {r[1]}; Mirzadeh et al. 2024 Appendix Table 1 (several base/instruct pairs print "
            "identical values in the source)")


# ------------------------------------------------------------------------------------ MATH-Perturb (Huang 2025)
def math_perturb():
    url = "https://arxiv.org/abs/2502.06453"
    t = tab("mathperturb_2502.06453", "Table 1:")[0]
    for r in t["rows"][2:]:
        o, s_ = num(r[1]), num(r[4])
        add("math", "rewrite_gap", r[0], o / 100, s_ / 100, None, 279, url,
            "MATH level-5 Original (279 problems) vs MATH-P-Simple (same problems with a non-essential "
            "perturbation; same solution method), zero-shot CoT; Original on train-split vs test-split origin "
            f"items {r[2]} / {r[3]}; MATH-P-Hard (changed solution, harder) {r[7]}; Huang et al. 2025 Table 1")


# ------------------------------------------------------------------------------------------- SWE-bench Pro (Scale)
SEAL_PAIRS = [  # (public label, private label) as printed on the SEAL page, same scaffold/eval batch
    ("Muse Spark 1.1*", "Muse Spark 1.1*"), ("gpt-5.4 (xHigh)*", "gpt-5.4(xHigh)*"), ("Muse Spark*", "Muse Spark*"),
    ("claude-opus-4-6 (thinking)*", "claude-opus-4-6 (thinking)*"),
    ("gemini-3.1-pro (thinking)*", "gemini-3.1-pro (thinking)*"), ("gpt-5.2-codex", "GPT 5.2 Codex"),
    ("gpt-5.2", "GPT 5.2"), ("claude-opus-4-5-20251101", "Opus 4.5"),
]


def swebench_pro():
    url = "https://arxiv.org/abs/2509.16941"
    pub = {r[0]: num(r[1]) for r in tab("swebenchpro_2509.16941", "Table 5:")[0]["rows"][1:]}
    com = {r[0]: num(r[1]) for r in tab("swebenchpro_2509.16941", "Table 2:")[0]["rows"][1:]}
    for m in pub:
        if m in com:
            add("swe_bench_pro", "private_public_gap", m, pub[m] / 100, com[m] / 100, None, 276, url,
                "SWE-Bench Pro public set (N=731, GPL repos; 50-turn / $2 cap, Table 5) vs commercial set (N=276, "
                "private startup codebases, Table 2); SWE-Agent scaffold; repos differ, so the gap mixes "
                "contamination with repo difficulty; Deng et al. 2025 (Scale AI) Tables 5 and 2")
    s = open(RAW / "seal/swe_bench_pro.html", encoding="utf-8").read().replace('\\"', '"')
    dec = json.JSONDecoder()
    lists = {}
    for m in re.finditer(r'\{"key":"(public|private)","label":"[^"]+","absoluteScale":(?:true|false),"entries":', s):
        lists[m.group(1)], _ = dec.raw_decode(s[m.end():])
    p = {e["model"]: e for e in lists["public"]}
    q = {e["model"]: e for e in lists["private"]}
    for a, b in SEAL_PAIRS:
        ea, eb = p[a], q[b]
        add("swe_bench_pro", "private_public_gap", a.rstrip("*"), ea["score"] / 100, eb["score"] / 100, None, 276,
            "https://labs.scale.com/leaderboard/swe_bench_pro",
            f"SEAL leaderboard SWE-Bench Pro Public tab ({a}, 95% CI ±{ea['confidenceInterval_upper']}, added "
            f"{ea['createdAt'][:10]}) vs Private/commercial tab ({b}, ±{eb['confidenceInterval_upper']}, added "
            f"{eb['createdAt'][:10]}); 731 public vs 276 private-codebase tasks; '*' = SEAL footnote marker")
    LOG.append("SWE-Bench Pro: 'Gemini 3 Pro' private entry (dated 2025-09-19, before the model's release) not paired "
               "with the public gemini-3-pro-preview run; older private entries are covered by the paper tables.")


# --------------------------------------------------------------------------------------------- ARC-AGI (ARC Prize)
def arcagi():
    ev = json.load(open(RAW / "arcagi/evaluations.json"))
    models = {m["id"]: m for m in json.load(open(RAW / "arcagi/models.json"))}
    by = {}
    for e in ev:
        if e.get("score") is None:
            continue
        by.setdefault(e["modelId"], {})[e["datasetId"]] = e
    for mid, d in sorted(by.items()):
        m = models.get(mid, {})
        if m.get("providerId") == "Human" or "human" in mid:
            continue
        name = m.get("displayName") or mid
        for ver, bid in (("v1", "arc_agi_1"), ("v2", "arc_agi_2")):
            a, b = d.get(f"{ver}_Public_Eval"), d.get(f"{ver}_Semi_Private")
            if not a or not b:
                continue
            hidden = "" if (a.get("display", True) and b.get("display", True)) else "; entry hidden on the site"
            add(bid, "private_public_gap", name, a["score"], b["score"], None, None,
                "https://arcprize.org/media/data/evaluations.json",
                f"ARC Prize leaderboard: {ver} Public Eval score vs Semi-Private score for modelId={mid} "
                f"(type {m.get('modelType', '')}, released {str(m.get('modelReleaseDate', ''))[:10]}); the public "
                "eval tasks are online, semi-private are held by ARC Prize; difficulty matching between the sets is "
                f"not guaranteed, so the gap mixes leakage/overfitting with set difficulty{hidden}")


# ------------------------------------------------------------------------- MathArena AIME/HMMT old vs new year
def matharena():
    f = NORM / "matharena.csv"
    if not f.exists():
        LOG.append("MathArena: data/normalized/matharena.csv missing; skipped")
        return
    rows = list(csv.DictReader(open(f, encoding="utf-8")))
    idx = {}
    for r in rows:
        idx[(r["model_raw"], r["benchmark_raw"])] = r
    for old, new, bid in (("AIME 2025", "AIME 2026", "aime_2025"), ("HMMT Feb 2025", "HMMT Feb 2026",
                                                                      "hmmt_feb_2025")):
        for (m, b), ro in idx.items():
            if b != old or (m, new) not in idx:
                continue
            rn = idx[(m, new)]
            flag_o = "contamination warning" in ro["notes"]
            flag_n = "contamination warning" in rn["notes"]
            status = ("released after the older competition, before the newer one: older year possibly "
                      "contaminated" if flag_o and not flag_n else
                      "released before both competitions: both clean (difficulty baseline)" if not flag_o else
                      "released after both competitions: both possibly contaminated")
            add(bid, "post_cutoff_gap", m, float(ro["value"]), float(rn["value"]), None, rn["n_items"] or None,
                rn["source_url"], f"MathArena {old} vs {new} accuracy (same model config, MathArena standard "
                f"prompt, avg of runs); model {status} (from MathArena's per-model contamination warning); year "
                f"difficulty differs, compare against the baseline rows; {old} table: {ro['source_url']}")


# ------------------------------------------------------------------ AIME 2024 vs AIME 2025 (HELM + vendor tables)
Y24 = re.compile(r"AIME\s*(?:\(2024\)|2024|['’‘]\s*24|24)\b", re.I)
Y25 = re.compile(r"AIME\s*(?:\(2025\)|2025|['’‘]\s*25|25)\b", re.I)


def aime_24_25():
    files = [NORM / "helm_reasoning.csv"] + sorted(NORM.glob("vendor_*.csv"))
    n = 0
    for f in files:
        if not f.exists():
            continue
        rows = list(csv.DictReader(open(f, encoding="utf-8")))
        grp = {}
        for r in rows:
            b = r["benchmark_raw"]
            y = "24" if Y24.search(b) else "25" if Y25.search(b) else None
            if not y or "2026" in b:
                continue
            resid = re.sub(r"\s+", " ", (Y24 if y == "24" else Y25).sub("AIME", b)).strip().lower()
            url = r["source_url"] if "vendor" in f.name else "helm_reasoning"
            key = (r["model_raw"], resid, r["subset"], r["setting"], r["metric"], url)
            grp.setdefault(key, {}).setdefault(y, []).append(r)
        for key, d in grp.items():
            if "24" not in d or "25" not in d or len(d["24"]) != 1 or len(d["25"]) != 1:
                continue
            a, b = d["24"][0], d["25"][0]
            try:
                va, vb = float(a["value"]), float(b["value"])
            except ValueError:
                continue
            src = a["source"]
            add("aime_2024", "post_cutoff_gap", a["model_raw"], va, vb, None, 30, b["source_url"],
                f"AIME 2024 vs AIME 2025 from the same table (source={src}; '{a['benchmark_raw']}' vs "
                f"'{b['benchmark_raw']}'; setting '{a['setting']}'; reported by "
                f"{'the model developer' if a['vendor_reported'] == '1' else 'a third party'}); AIME 2025 was "
                "released 2025-02; the gap is clean only for models trained before then, and year difficulty "
                f"differs; AIME 2024 number: {a['source_url']}")
            n += 1
    LOG.append(f"AIME 2024 vs 2025 pairs from helm_reasoning + vendor_*: {n}")


# ------------------------------------------------------------------------------------- CONDA database (Sainz 2024)
def conda():
    f = RAW / "conda/contamination_report.csv"
    if not f.exists() or f.stat().st_size < 1000:
        LOG.append("CONDA Data Contamination Database CSV not available (HF rate limit); skipped")
        return
    LOG.append("CONDA CSV present but parser not implemented; see COLLECTION.md")


def main():
    for fn in (gsm1k, mmlu_cf, evoeval, gpt4, gpt3, palm, llama2, llama3, leakage, tsguessing, constat,
               swebench_plus, swe_illusion, putnam_axiom, gsm_symbolic, math_perturb, swebench_pro, arcagi, matharena,
               aime_24_25, conda):
        before = len(ROWS)
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            LOG.append(f"{fn.__name__}: FAILED {type(e).__name__}: {e}")
            raise
        LOG.append(f"{fn.__name__}: {len(ROWS) - before} rows")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        w.writerows(ROWS)
    print("\n".join(LOG))
    print(f"wrote {len(ROWS)} rows -> {OUT}")


if __name__ == "__main__":
    main()
