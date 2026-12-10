"""Meta paper tables (LLaMA 1, Llama 2, Llama 3 herd) for vendor_meta.py.

Pages: ar5iv HTML of arXiv 2302.13971 (LLaMA), 2307.09288 (Llama 2) and arxiv.org HTML of 2407.21783v3 (The Llama 3
Herd of Models). Table numbers in notes are the papers' own; `table=` is the index of the extracted table.
"""
import re

from vendor_gmx_core import make_rows

P1 = "ar5iv.labs.arxiv.org_html_2302.13971.html"
P2 = "ar5iv.labs.arxiv.org_html_2307.09288.html"
P3 = "arxiv.org_html_2407.21783v3.html"
D1, D2, D3 = "2023-02-27", "2023-07-18", "2024-07-23"
N1 = "LLaMA paper (arXiv 2302.13971) Table {}"
N2 = "Llama 2 paper (arXiv 2307.09288) Table {}"
N3 = ("Llama 3 Herd paper (arXiv 2407.21783v3) Table {}; the paper states all results are for the Llama 3.1 "
      "models although tables print 'Llama 3'")
SHOTS4 = ["0-shot", "1-shot", "5-shot", "64-shot"]


def _cols(vals, start=2):
    return {start + i: v for i, v in enumerate(vals)}


def _t4_fix(grid):
    """Llama 2 Table 4: three benchmark labels are rendered outside the table; restore them by position."""
    g = [list(r) for r in grid]
    for i, lab in ((1, "MMLU (5-shot)"), (3, "Natural Questions (1-shot)"), (4, "GSM8K (8-shot)")):
        if i < len(g) and not g[i][0].strip():
            g[i][0] = lab
    return g, {}


SPECS = [
    # ------------------------------------------------ LLaMA 1
    dict(file=P1, table=2, orient="rows", lab=2, eval_date=D1, setting="0-shot", notes=N1.format(3)),
    dict(file=P1, table=3, orient="rows", lab=2, eval_date=D1, metric="exact_match",
         col_bench={i: "NaturalQuestions" for i in range(2, 6)}, col_setting=_cols(SHOTS4), notes=N1.format(4)),
    dict(file=P1, table=4, orient="rows", lab=2, eval_date=D1, metric="exact_match",
         col_bench={i: "TriviaQA" for i in range(2, 6)}, col_setting=_cols(SHOTS4),
         notes=N1.format(5) + "; filtered dev set"),
    dict(file=P1, table=5, orient="rows", lab=2, eval_date=D1, setting="0-shot", notes=N1.format(6)),
    dict(file=P1, table=6, orient="rows", lab=2, eval_date=D1, skip_cols={4},
         col_bench={2: "MATH", 3: "MATH", 5: "GSM8k", 6: "GSM8k"}, col_setting={3: "maj1@k", 6: "maj1@k"},
         notes=N1.format(7) + "; maj1@k with k=256 (MATH) and k=100 (GSM8k) per the caption"),
    dict(file=P1, table=7, orient="rows", lab=2, hdr=2, eval_date=D1,
         col_bench={2: "HumanEval", 3: "HumanEval", 4: "MBPP", 5: "MBPP"},
         col_setting={2: "pass@1; 0-shot", 3: "pass@100; 0-shot", 4: "pass@1; 3-shot", 5: "pass@80; 3-shot"},
         notes=N1.format(8)),
    dict(file=P1, table=8, orient="rows", lab=2, eval_date=D1, setting="5-shot",
         col_bench={i: "MMLU" for i in range(2, 7)},
         col_subset={2: "humanities", 3: "stem", 4: "social sciences", 5: "other", 6: ""}, notes=N1.format(9)),
    dict(file=P1, table=9, orient="rows", lab=2, hdr=0, eval_date=D1, setting="5-shot", col_bench={2: "MMLU"},
         notes=N1.format(10) + " (instruction finetuning comparison; LLaMA-I = instruction-tuned LLaMA 65B)"),
    dict(file=P1, table=13, orient="rows", lab=2, eval_date=D1, unit="frac",
         col_bench={2: "TruthfulQA", 3: "TruthfulQA"}, col_subset={2: "truthful", 3: "truthful*informative"},
         notes=N1.format(14)),
    # ------------------------------------------------ Llama 2
    dict(file=P2, table=5, orient="rows", lab=2, eval_date=D2,
         col_bench={2: "Code", 3: "Commonsense Reasoning", 4: "World Knowledge", 5: "Reading Comprehension"},
         notes=N2.format(3) + " (grouped category averages, see paper section 2.3)"),
    dict(file=P2, table=9, roles={0: "bench"}, eval_date=D2, grid_fn=_t4_fix, models={"Llama 2": "Llama 2 70B"},
         notes=N2.format(4) + "; GPT-3.5/GPT-4 numbers from OpenAI (2023), PaLM from Chowdhery et al. (2022), "
                              "PaLM-2-L from Anil et al. (2023) per the caption"),
    dict(file=P2, table=27, orient="rows", lab=2, eval_date=D2, unit_by_bench=[(r"toxigen", "other")],
         other_note="ToxiGen: percent of toxic generations (lower is better), kept as raw percent",
         notes=N2.format(11) + "; TruthfulQA = % truthful and informative; pretrained models"),
    dict(file=P2, table=30, orient="rows", lab=2, eval_date=D2, unit_by_bench=[(r"toxigen", "other")],
         models={"ChatGPT -": "ChatGPT"},
         other_note="ToxiGen: percent of toxic generations (lower is better), kept as raw percent",
         notes=N2.format(14) + "; TruthfulQA = % truthful and informative; fine-tuned models"),
    dict(file=P2, table=35, orient="rows", lab=2, eval_date=D2, setting="5-shot",
         col_bench={i: "MMLU" for i in range(2, 7)},
         col_subset={2: "humanities", 3: "stem", 4: "social sciences", 5: "other", 6: ""}, notes=N2.format(19)),
    dict(file=P2, table=36, orient="rows", lab=2, eval_date=D2, models={"70B": "Llama 2 70B"},
         col_setting={**{i: "0-shot" for i in range(2, 10)}, 10: "7-shot", 11: "5-shot"},
         notes=N2.format(20) + "; shots per paper section 2.3 (CommonsenseQA 7-shot, MMLU 5-shot, others 0-shot)"),
    dict(file=P2, table=37, orient="rows", lab=2, hdr=2, eval_date=D2,
         col_bench={2: "HumanEval", 3: "HumanEval", 4: "MBPP", 5: "MBPP"},
         col_setting={2: "pass@1; 0-shot", 3: "pass@100; 0-shot", 4: "pass@1; 3-shot", 5: "pass@80; 3-shot"},
         notes=N2.format(21)),
    dict(file=P2, table=38, orient="rows", lab=2, hdr=2, eval_date=D2, metric="exact_match",
         col_bench={**{i: "NaturalQuestions" for i in range(2, 6)}, **{i: "TriviaQA (Wiki)" for i in range(6, 10)}},
         col_setting=_cols(SHOTS4 * 2), notes=N2.format(22)),
    dict(file=P2, table=39, orient="rows", lab=2, hdr=2, eval_date=D2,
         col_bench={**{i: "SQuAD" for i in range(2, 6)}, 6: "QuAC", 7: "QuAC"},
         col_setting=_cols(["0-shot", "1-shot", "4-shot", "5-shot", "0-shot", "1-shot"]), notes=N2.format(23)),
    dict(file=P2, table=40, orient="rows", lab=2, eval_date=D2,
         col_bench={i: "AGIEval (English)" for i in range(2, 11)},
         col_subset={2: "", 3: "AQuA-RAT", 4: "LogiQA", 5: "LSAT-AR", 6: "LSAT-LR", 7: "LSAT-RC", 8: "SAT-en",
                     9: "SAT-en (w/o Psg.)", 10: "SAT-math"}, notes=N2.format(24)),
    dict(file=P2, table=41, orient="rows", lab=2, eval_date=D2, setting="maj1@1", notes=N2.format(25)),
    # ------------------------------------------------ Llama 3 herd
    dict(file=P3, table=1, roles={0: "category", 1: "bench"}, eval_date=D3, bench_part=0, desc_setting=True,
         notes=N3.format(2) + "; post-trained (instruct) models"),
    *[dict(file=P3, table=t, orient="rows", lab=1, drop_rows=[0], eval_date=D3,
           notes=N3.format(n) + "; pre-trained models; ± is the 95% CI") for t, n in
      ((11, 9), (12, 10), (13, 11), (14, 12), (15, 13))],
    dict(file=P3, table=20, orient="rows", lab=1, eval_date=D3, metric="pass@1",
         notes=N3.format(18) + "; post-trained models; ± is the 95% CI"),
    dict(file=P3, table=22, orient="rows", lab=1, eval_date=D3, col_setting={1: "0-shot CoT"},
         notes=N3.format(20) + "; Multilingual MMLU is an internal benchmark (translated MMLU)"),
    dict(file=P3, table=23, orient="rows", lab=1, drop_rows=[0], eval_date=D3,
         col_bench={1: "ZeroSCROLLS", 2: "ZeroSCROLLS", 3: "ZeroSCROLLS", 4: "InfiniteBench", 5: "InfiniteBench",
                    6: "NIH"},
         col_subset={1: "QuALITY", 2: "Qasper", 3: "SQuALITY", 4: "En.QA", 5: "En.MC", 6: "Multi-needle"},
         notes=N3.format(21) + "; ± is the 95% CI; QuALITY exact match, Qasper F1, SQuALITY ROUGE-L, En.QA F1, "
                               "En.MC accuracy, Multi-needle recall (per caption)"),
    dict(file=P3, table=24, orient="rows", lab=1, eval_date=D3, setting="0-shot",
         notes=N3.format(22) + "; function-calling accuracy; ± is the 95% CI"),
    dict(file=P3, table=31, roles={0: "bench"}, eval_date=D3, bench_part=0, desc_setting=True,
         models={"Claude 3.5": "Claude 3.5 Sonnet"},
         notes=N3.format(29) + " (vision adapter attached to Llama 3; not released at the time)"),
    dict(file=P3, table=32, roles={0: "bench"}, eval_date=D3, bench_part=0, desc_setting=True,
         notes=N3.format(30) + " (vision adapter attached to Llama 3; not released at the time)"),
]


def rows(cache, log):
    out = []
    for spec in SPECS:
        out += make_rows("vendor_meta", spec, cache, log)
    for r in out:
        b, sub = r["benchmark_raw"], r["subset"]
        if "2407.21783" in r["source_url"]:
            for k, lab in (("pre-trained models", "pre-trained model"), ("post-trained", "post-trained model")):
                if k in r["notes"]:
                    r["setting"] = "; ".join(x for x in (r["setting"], lab) if x)
                    break
        if "LLaMA paper (arXiv 2302.13971) Table 10" in r["notes"]:
            r["setting"] = "; ".join(x for x in (r["setting"], "instruction-finetuning comparison table") if x)
        m = re.search(r"pass@(\d+)", r["setting"])
        if m and re.search(r"humaneval|mbpp", b, re.I):
            r["metric"] = f"pass@{m.group(1)}"
        if b == "QuAC" or sub in ("Qasper", "En.QA"):
            r["metric"] = "f1"
        if b == "SQuAD" or sub == "QuALITY":
            r["metric"] = "exact_match"
        if sub == "SQuALITY":
            r["metric"] = "rouge_l"
        if sub == "Multi-needle":
            r["metric"] = "recall"
        m = re.match(r"^(.*?)\s*\((\d+-shot)\)$", r["benchmark_raw"])
        if m and m.group(2) in r["setting"]:
            r["benchmark_raw"] = b = m.group(1)
            r["notes"] = (r["notes"] + "; " if r["notes"] else "") + f"benchmark label in source: {m.group(0)}"
        if re.match(r"(natural questions|triviaqa)", b, re.I) and r["metric"] == "accuracy":
            r["metric"] = "exact_match"
        if re.search(r"\\(up|down)arrow", b):
            r["benchmark_raw"] = re.sub(r"\s*\\(up|down)arrow", "", b).strip()
    return out
