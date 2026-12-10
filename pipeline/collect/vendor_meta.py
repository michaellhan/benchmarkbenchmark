"""Vendor-reported benchmark numbers from Meta (LLaMA 1 -> Llama 4; no Muse benchmark pages could be fetched).

Inputs: data/raw/vendor_meta/pages/ (fetch with vendor_gmx_fetch.py meta).
Outputs: data/normalized/vendor_meta.csv (+ rows for data/meta/models_vendor_goog_meta_xai.csv via vendor_gmx_models.py)

Run: .venv/bin/python -I pipeline/collect/vendor_meta.py
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_gmx_core import ROOT, finalize, make_rows, write_csv

SRC = "vendor_meta"
GH = "raw.githubusercontent.com_meta-llama_llama-models_main_models_"
L2 = GH + "llama2_MODEL_CARD.md"
L3 = GH + "llama3_MODEL_CARD.md"
L31 = GH + "llama3_1_MODEL_CARD.md"
L32 = GH + "llama3_2_MODEL_CARD.md"
L32V = GH + "llama3_2_MODEL_CARD_VISION.md"
L33 = GH + "llama3_3_MODEL_CARD.md"
L4 = GH + "llama4_MODEL_CARD.md"
P1 = "ar5iv.labs.arxiv.org_html_2302.13971.html"
P2 = "ar5iv.labs.arxiv.org_html_2307.09288.html"
P3 = "arxiv.org_html_2407.21783v3.html"


def gh_url(f):
    return "https://github.com/meta-llama/llama-models/blob/main/models/" + \
        f.replace(GH, "").replace("_MODEL_CARD", "/MODEL_CARD").replace("3_1/", "3_1/") + ""


def card_url(sub):
    return f"https://github.com/meta-llama/llama-models/blob/main/models/{sub}"


SPECS = [
    # ---------------- Llama 2 model card (also lists LLaMA 1)
    dict(file=L2, table=2, orient="rows", lab=2, eval_date="2023-07-18", url=card_url("llama2/MODEL_CARD.md"),
         model_suffix=" (base)",
         notes="grouped category averages as defined in the Llama 2 paper (Code = avg pass@1 HumanEval+MBPP; "
               "Commonsense = avg of 7 tasks; World Knowledge = NQ+TriviaQA 5-shot; Reading Comprehension = "
               "SQuAD/QuAC/BoolQ 0-shot; Math = GSM8K 8-shot + MATH 4-shot); MMLU 5-shot, BBH 3-shot, AGIEval 3-5 shot"),
    dict(file=L2, table=3, orient="rows", lab=2, eval_date="2023-07-18", url=card_url("llama2/MODEL_CARD.md"),
         model_suffix=" (base)", unit_by_bench=[(r"toxigen", "other")],
         other_note="ToxiGen: percent of toxic generations (lower is better), kept as raw percent",
         notes="TruthfulQA = % truthful and informative"),
    dict(file=L2, table=4, orient="rows", lab=2, eval_date="2023-07-18", url=card_url("llama2/MODEL_CARD.md"),
         unit_by_bench=[(r"toxigen", "other")],
         other_note="ToxiGen: percent of toxic generations (lower is better), kept as raw percent",
         notes="TruthfulQA = % truthful and informative"),
    # ---------------- Llama 3 model card
    dict(file=L3, table=2, eval_date="2024-04-18", url=card_url("llama3/MODEL_CARD.md"), model_suffix=" (base)"),
    dict(file=L3, table=3, eval_date="2024-04-18", url=card_url("llama3/MODEL_CARD.md"),
         model_suffix=" (instruct)"),
    # ---------------- Llama 3.1
    dict(file=L31, table=2, eval_date="2024-07-23", url=card_url("llama3_1/MODEL_CARD.md"),
         model_suffix=" (base)"),
    dict(file=L31, table=3, eval_date="2024-07-23", url=card_url("llama3_1/MODEL_CARD.md")),
    dict(file=L31, table=4, eval_date="2024-07-23", url=card_url("llama3_1/MODEL_CARD.md")),
    # ---------------- Llama 3.2 text
    dict(file=L32, table=2, eval_date="2024-09-25", url=card_url("llama3_2/MODEL_CARD.md"),
         model_suffix=" (base)", fill_down=[1],
         skip_cells={("Llama 3.2 3B", "Needle in Haystack"), ("Llama 3.1 8B", "Needle in Haystack")},
         notes=""),
    dict(file=L32, table=3, eval_date="2024-09-25", url=card_url("llama3_2/MODEL_CARD.md"),
         model_suffix=" (instruct)", roles={0: "category", 1: "skip", 2: "bench", 3: "shots", 4: "metric"},
         fill_down=[2],
         model_notes={"Llama 3.2 1B Vanilla PTQ": "source footnote **: for comparison purposes only, model not released",
                      "Llama 3.2 3B Vanilla PTQ": "source footnote **: for comparison purposes only, model not released"}),
    dict(file=L32, table=4, eval_date="2024-09-25", url=card_url("llama3_2/MODEL_CARD.md"),
         model_suffix=" (instruct)", fill_down=[1],
         model_notes={"Llama 3.2 1B Vanilla PTQ": "source footnote **: for comparison purposes only, model not released",
                      "Llama 3.2 3B Vanilla PTQ": "source footnote **: for comparison purposes only, model not released"}),
    # ---------------- Llama 3.2 vision
    dict(file=L32V, table=2, eval_date="2024-09-25", url=card_url("llama3_2/MODEL_CARD_VISION.md"),
         model_suffix=" (base)", models={"Llama 3.2 11B": "Llama 3.2 11B Vision", "Llama 3.2 90B": "Llama 3.2 90B Vision"}),
    dict(file=L32V, table=3, eval_date="2024-09-25", url=card_url("llama3_2/MODEL_CARD_VISION.md"),
         model_suffix=" (instruct)", roles={0: "category", 1: "category", 2: "bench", 3: "shots", 4: "metric"},
         models={"Llama 3.2 11B": "Llama 3.2 11B Vision", "Llama 3.2 90B": "Llama 3.2 90B Vision"}),
    # ---------------- Llama 3.3
    dict(file=L33, table=2, eval_date="2024-12-06", url=card_url("llama3_3/MODEL_CARD.md")),
    # ---------------- Llama 4
    dict(file=L4, table=2, eval_date="2025-04-05", url=card_url("llama4/MODEL_CARD.md"), model_suffix=" (base)"),
    dict(file=L4, table=3, eval_date="2025-04-05", url=card_url("llama4/MODEL_CARD.md"),
         model_suffix=" (instruct)", split_multi=[(r"MTOB", ["eng->kgv", "kgv->eng"])],
         bench_map={"MTOB (half book) eng->kgv/kgv->eng": "MTOB (half book)",
                    "MTOB (full book) eng->kgv/kgv->eng": "MTOB (full book)"},
         notes="chrF for MTOB is on a 0-100 scale, divided by 100"),
]


METRIC_MAP = {
    "accuracy": ["acc", "macro_avg/acc", "acc_char", "average/acc_char", "macro_avg/acc_char",
                 "micro average accuracy", "longbook_choice/acc", "relaxed accuracy", "relaxed_accuracy",
                 "avg(prompt/instruction acc loose/strict)", "overall_ast_summary/macro_avg/valid",
                 "sympy_intersection_score"],
    "exact_match": ["em", "final_em", "average/em", "macro_avg/em", "em_maj1@1"],
    "f1": ["average/f1", "longbook_qa/f1"],
    "rouge_l": ["rougel", "micro_avg/rougel"],
    "anls": ["anls"],
    "chrf": ["chrf"],
}
METRIC_LOOKUP = {raw: canon for canon, raws in METRIC_MAP.items() for raw in raws}


def norm_metrics(rows):
    """Map the model cards' metric labels (acc_char, macro_avg/acc, em, ...) to schema metrics; keep the card's
    label in notes."""
    for r in rows:
        m = r["metric"]
        canon = METRIC_LOOKUP.get(m.lower())
        if canon is None and m.lower() == "accuracy":
            canon = "accuracy"
        if canon and canon != m:
            r["notes"] = "; ".join(x for x in (r["notes"], f"metric in source: {m}") if x)
            r["metric"] = canon
    return rows


def main():
    cache, log, rows = {}, [], []
    for sp in SPECS:
        rows.extend(make_rows(SRC, sp, cache, log))
    import vendor_meta_papers as papers  # noqa: E402
    rows.extend(papers.rows(cache, log))
    rows = norm_metrics(rows)
    rows = finalize(rows)
    write_csv(ROOT / "data" / "normalized" / f"{SRC}.csv", rows)
    (ROOT / "data" / "raw" / SRC / "parse_log.txt").write_text("\n".join(log) + "\n")
    print(len(rows), "rows;", len(log), "log lines")
    return rows


if __name__ == "__main__":
    main()
