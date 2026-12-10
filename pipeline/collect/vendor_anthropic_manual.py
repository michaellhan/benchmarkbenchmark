"""Hand transcription of benchmark tables from Anthropic model cards / system cards (PDF).

Writes pipeline/collect/vendor_manual/anthropic_manual.csv, which vendor_anthropic.py merges.
Every number below was read from the PDF text (pypdf extraction) of the document named in DOCS and checked
against the table layout; nothing is computed or estimated. Re-running regenerates the same CSV.

Cell syntax: "86.8%" -> fraction 0.868; "83.1" -> raw number (scale from the row, default 'other';
scale 'pct' divides by 100 and stores a fraction, used for DROP F1 printed on 0-100);
"x|setting" attaches a cell-specific setting; None / "—" = not reported.
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_common import COLUMNS, fix_direction, model_org  # noqa: E402

OUT = Path(__file__).resolve().parent / "vendor_manual/anthropic_manual.csv"
A = "https://assets.claude.com/"
DOCS = {
    "c2": (A + "bd2a28d2535bfb0494cc8e2a3bf135d2e7523226.pdf", "2023-07-11", "Claude 2 model card"),
    "c3": (A + "c6a80a657af445f40e31afac050f3bf76d3b1404.pdf", "2024-03-04", "Claude 3 model card"),
    "c35": (A + "fed9cc193a14b84131812372d8d5857f8f304c52.pdf", "2024-06-21", "Claude 3.5 Sonnet model card addendum"),
    "c35n": (A + "c7822cdc35ad788ec87e14b3a9d45010f1f86c38.pdf", "2024-10-22",
             "Model card addendum: Claude 3.5 Haiku and upgraded Claude 3.5 Sonnet"),
    "c37": (A + "9ff93dfa8f445c932415d335c88852ef47f1201e.pdf", "2025-02-24", "Claude 3.7 Sonnet system card"),
    "c4": (A + "07b2a3f9902ee19fe39a36ca638e5ae987bc64dd.pdf", "2025-05-22", "Claude Opus 4 & Sonnet 4 system card"),
    "o41": (A + "9fa30625273bafdf5af82c93719d7ca606485a16.pdf", "2025-08-05", "Claude Opus 4.1 system card addendum"),
    "s45": (A + "963373e433e489a87a10c823c52a0a013e9172dd.pdf", "2025-09-29", "Claude Sonnet 4.5 system card"),
    "h45": (A + "7aad69bf12627d42234e01ee7c36305dc2f6a970.pdf", "2025-10-15", "Claude Haiku 4.5 system card"),
    "o45": (A + "bf10f64990cfda0ba858290be7b8cc6317685f47.pdf", "2025-11-24", "Claude Opus 4.5 system card"),
    "o46": ("https://anthropic.com/claude-opus-4-6-system-card", "2026-02-05", "Claude Opus 4.6 system card"),
    "s46": ("https://anthropic.com/claude-sonnet-4-6-system-card", "2026-02-17", "Claude Sonnet 4.6 system card"),
    "mp": ("https://www.anthropic.com/claude-mythos-preview-system-card", "2026-04-07",
           "Claude Mythos Preview system card"),
    "o47": ("https://anthropic.com/claude-opus-4-7-system-card", "2026-04-16", "Claude Opus 4.7 system card"),
    "o48": ("https://anthropic.com/claude-opus-4-8-system-card", "2026-05-28", "Claude Opus 4.8 system card"),
    "f5": ("https://anthropic.com/claude-fable-5-mythos-5-system-card", "2026-06-09",
           "Claude Fable 5 & Mythos 5 system card"),
    "s5": ("https://anthropic.com/claude-sonnet-5-system-card", "2026-06-30", "Claude Sonnet 5 system card"),
    "o5": ("https://anthropic.com/claude-opus-5-system-card", "2026-07-24", "Claude Opus 5 system card"),
    "f51": ("https://www.anthropic.com/claude-fable-5-1-mythos-5-1-system-card", "2026-08-02",
            "Claude Fable 5.1 & Mythos 5.1 system card"),
    "o55": ("https://www.anthropic.com/claude-opus-5-5-system-card", "2026-09-22", "Claude Opus 5.5 system card"),
    "s55": ("https://www.anthropic.com/claude-sonnet-5-5-system-card", "2026-09-28", "Claude Sonnet 5.5 system card"),
    "h55": ("https://www.anthropic.com/claude-haiku-5-5-system-card", "2026-10-07", "Claude Haiku 5.5 system card"),
    "f52": ("https://www.anthropic.com/claude-fable-5-2-mythos-5-2-system-card", "2026-11-09",
            "Claude Fable 5.2 & Mythos 5.2 system card"),
}

ROWS = []


def cell_value(c, scale_default):
    c = c.strip()
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*%", c)
    if m:
        return round(float(m.group(1)) / 100, 6), "fraction"
    m = re.fullmatch(r"-?\d+(?:\.\d+)?", c)
    if m:
        return float(c), scale_default
    raise ValueError(f"bad cell {c!r}")


def T(doc, ref, models, rows, setting=None, metric="accuracy", scale="other", note=None, subset=None):
    """rows: (benchmark, subset, row_setting, [cells...]) or with a 5th dict of overrides
    (metric, scale, note, n_items)."""
    url, date, title = DOCS[doc]
    for row in rows:
        bench, sub, rset, cells = row[:4]
        opts = row[4] if len(row) > 4 else {}
        if len(cells) != len(models):
            raise ValueError(f"{doc} {ref} {bench}: {len(cells)} cells vs {len(models)} models")
        for model, c in zip(models, cells):
            if c is None or c.strip() in ("—", "-", "–", ""):
                continue
            cset = None
            if "|" in c:
                c, cset = [x.strip() for x in c.split("|", 1)]
            v, sc = cell_value(c, opts.get("scale", scale))
            if sc == "pct":  # bare number on a 0-100 percent scale (e.g. DROP F1): store as fraction
                v, sc = round(v / 100, 6), "fraction"
            org = model_org(model)
            vr = 1 if org == "Anthropic" else 0
            st = "; ".join(x for x in (setting, rset, cset) if x) or None
            notes = [f"{title}, {ref}"]
            if opts.get("note"):
                notes.append(opts["note"])
            if note:
                notes.append(note)
            if not vr:
                notes.append("reported by Anthropic about competitor")
            r = {"source": "vendor_anthropic", "model_raw": model, "model_org": org, "benchmark_raw": bench,
                 "subset": sub or subset, "metric": opts.get("metric", metric), "value": v, "scale": sc,
                 "stderr": None, "n_items": opts.get("n_items"), "setting": st, "eval_date": date,
                 "vendor_reported": vr, "source_url": url, "notes": "; ".join(notes)}
            ROWS.append(fix_direction(r))


C3O, C3S, C3H = "Claude 3 Opus", "Claude 3 Sonnet", "Claude 3 Haiku"
C35S, C35SN, C35H = "Claude 3.5 Sonnet", "Claude 3.5 Sonnet (New)", "Claude 3.5 Haiku"

# ---------------- Claude 2 model card (2023-07) ----------------
T("c2", "section 4.3 table (p.10)", ["Claude Instant 1.1", "Claude 1.3", "Claude 2"], [
    ("HumanEval", None, "0-shot; pass@1", ["52.8%", "56.0%", "71.2%"], {"note": "row label 'Codex P@1 (0-shot)'"}),
    ("GSM8K", None, "0-shot CoT", ["80.9%", "85.2%", "88.0%"]),
    ("MMLU", None, "5-shot CoT", ["73.4%", "77.0%", "78.5%"]),
    ("TriviaQA", None, "5-shot", ["78.9%", "86.7%", "87.5%"]),
    ("QuALITY", None, "5-shot", ["80.5%", "84.1%", "83.2%"]),
    ("ARC-Challenge", None, "5-shot", ["85.7%", "90.0%", "91.0%"]),
    ("RACE-H", None, "5-shot", ["85.5%", "88.8%", "88.3%"]),
], note="section 4.3 names the first column 'Claude Instant 1.1' (table header says 'Claude Instant')")
T("c2", "section 4.3.1-4.3.3 (p.10-11)", ["Claude 2"], [
    ("GRE", "Verbal reasoning", "5-shot CoT", ["165"], {"metric": "scaled_score", "note": "~95th percentile"}),
    ("GRE", "Quantitative reasoning", "5-shot CoT", ["154"], {"metric": "scaled_score", "note": "~42nd percentile"}),
    ("GRE", "Analytical writing", "2-shot", ["5.0"], {"metric": "scaled_score", "note": "~91st percentile"}),
    ("MBE", None, "5-shot; no CoT", ["76.5%"], {"n_items": 200, "note": "153/200 correct; NCBE 2021 practice exam"}),
    ("USMLE", "Step 1", "5-shot; no CoT", ["68.9%"]),
    ("USMLE", "Step 2", "5-shot; no CoT", ["63.3%"]),
    ("USMLE", "Step 3", "5-shot; no CoT", ["67.2%"], {"note": "multiple-choice section only"}),
])

# ---------------- Claude 3 model card (2024-03) ----------------
M = [C3O, C3S, C3H, "GPT-4", "GPT-3.5", "Gemini 1.0 Ultra", "Gemini 1.5 Pro", "Gemini 1.0 Pro"]
T("c3", "Table 1 (p.6)", M, [
    ("MMLU", None, "5-shot", ["86.8%", "79.0%", "75.2%", "86.4%", "70.0%", "83.7%", "81.9%", "71.8%"]),
    ("MMLU", None, "5-shot CoT", ["88.2%", "81.5%", "76.7%", None, None, None, None, None]),
    ("MATH", None, "4-shot", ["61%", "40.5%", "40.9%", "52.9%", "34.1%", "53.2%", "58.5%", "32.6%"],
     {"note": "Claude 3 models used CoT (footnote 5); GPT-4 MATH 4-shot CoT as reported in Gemini report (fn 7)"}),
    ("MATH", None, "0-shot", ["60.1%", "43.1%", "38.9%", "42.5%", None, None, None, None],
     {"note": "Claude 3 models used CoT (footnote 5); GPT-4 value '(from [39])'"}),
    ("MATH", None, "maj@32; 4-shot", ["73.7%", "55.1%", "50.3%", None, None, None, None, None]),
    ("GSM8K", None, None, ["95.0%|0-shot CoT", "92.3%|0-shot CoT", "88.9%|0-shot CoT", "92.0%|SFT, 5-shot CoT",
                           "57.1%|5-shot", "94.4%|maj1@32", "91.7%|11-shot", "86.5%|maj1@32"]),
    ("HumanEval", None, "0-shot", ["84.9%", "73.0%", "75.9%", "67.0%", "48.1%", "74.4%", "71.9%", "67.7%"],
     {"note": "footnote 6: higher scores reported for a newer GPT-4T"}),
    ("GPQA", "Diamond", "0-shot CoT", ["50.4%", "40.4%", "33.3%", "35.7%", "28.1%", None, None, None]),
    ("GPQA", "Diamond", "maj@32; 5-shot CoT", ["59.5%", "46.3%", "40.1%", None, None, None, None, None]),
    ("MGSM", None, None, ["90.7%|0-shot", "83.5%|0-shot", "75.1%|0-shot", "74.5%|8-shot", None, "79.0%|8-shot",
                          "88.7%|8-shot", "63.5%|8-shot"]),
    ("DROP", None, None, ["83.1|3-shot", "78.9|3-shot", "78.4|3-shot", "80.9|3-shot", "64.1|3-shot",
                          "82.4|variable shots", "78.9|variable shots", "74.1|variable shots"],
     {"metric": "f1", "scale": "pct", "note": "F1 printed on a 0-100 scale, stored as fraction"}),
    ("BIG-Bench Hard", None, "3-shot CoT", ["86.8%", "82.9%", "73.7%", "83.1%", "66.6%", "83.6%", "84.0%", "75.0%"]),
    ("ARC-Challenge", None, "25-shot", ["96.4%", "93.2%", "89.2%", "96.3%", "85.2%", None, None, None]),
    ("HellaSwag", None, "10-shot", ["95.4%", "89.0%", "85.9%", "95.3%", "85.5%", "87.8%", "92.5%", "84.7%"]),
    ("PubMedQA", None, "5-shot", ["75.8%", "78.3%", "76.0%", "74.4%", "60.2%", None, None, None]),
    ("PubMedQA", None, "0-shot", ["74.9%", "79.7%", "78.5%", "75.2%", "71.6%", None, None, None]),
    ("WinoGrande", None, "5-shot", ["88.5%", "75.1%", "74.2%", "87.5%", None, None, None, None]),
    ("RACE-H", None, "5-shot", ["92.9%", "88.8%", "87.0%", None, None, None, None, None]),
    ("APPS", None, "0-shot", ["70.2%", "55.9%", "54.8%", None, None, None, None, None]),
    ("MBPP", None, "pass@1", ["86.4%", "79.4%", "80.4%", None, None, None, None, None]),
], note="GPT scores from GPT-4 technical report and Gemini scores from Gemini reports unless stated (table footnotes)")
T("c3", "Table 2 (p.7)", [C3O, C3S, C3H, "GPT-4", "GPT-3.5"], [
    ("LSAT", None, "5-shot CoT", ["161", "158.3", "156.3", "163", "149"], {"metric": "scaled_score"}),
    ("MBE", None, "0-shot CoT", ["85%", "71%", "64%", "75.7%", "45.1%"]),
    ("AMC 12", None, "5-shot CoT", ["63", "27", "48", "60", "30"],
     {"metric": "score_out_of_150", "note": "AMC 2023 (Set A and B); GPT on 2022 exams"}),
    ("AMC 10", None, "5-shot CoT", ["72", "24", "54", "36", "36"],
     {"metric": "score_out_of_150", "note": "AMC 2023 (Set A and B); GPT on 2022 exams; GPT-4 > GPT-4V (fn 10)"}),
    ("AMC 8", None, "5-shot CoT", ["84", "54", "36", None, None], {"metric": "score_out_of_150"}),
    ("GRE", "Quantitative", "5-shot CoT", ["159", None, None, "163", "147"], {"metric": "scaled_score"}),
    ("GRE", "Verbal", "5-shot CoT", ["166", None, None, "169", "154"], {"metric": "scaled_score"}),
    ("GRE", "Writing", None, ["5.0|2-shot", None, None, "4.0|1-shot", "4.0|1-shot"], {"metric": "scaled_score"}),
])
M = [C3O, C3S, C3H, "GPT-4V", "Gemini 1.0 Ultra", "Gemini 1.5 Pro", "Gemini 1.0 Pro"]
T("c3", "Table 3 (p.8)", M, [
    ("MMMU", "Art & Design (val)", None, ["67.5%", "61.7%", "60.8%", "65.8%", "70.0%", None, None]),
    ("MMMU", "Business (val)", None, ["67.2%", "58.2%", "52.5%", "59.3%", "56.7%", None, None]),
    ("MMMU", "Science (val)", None, ["48.9%", "37.1%", "37.1%", "54.7%", "48.0%", None, None]),
    ("MMMU", "Health & Medicine (val)", None, ["61.1%", "57.1%", "52.3%", "64.7%", "67.3%", None, None]),
    ("MMMU", "Humanities & Social Science (val)", None, ["70.0%", "68.7%", "66.0%", "72.5%", "78.3%", None, None]),
    ("MMMU", "Technology & Engineering (val)", None, ["50.6%", "45.0%", "41.5%", "36.7%", "47.1%", None, None]),
    ("MMMU", "val", None, ["59.4%", "53.1%", "50.2%", "56.8%", "59.4%", "58.5%", "47.9%"], {"note": "Overall row"}),
    ("DocVQA", "test", None, ["89.3%", "89.5%", "88.8%", "88.4%", "90.9%", "86.5%", "88.1%"],
     {"metric": "anls"}),
    ("MathVista", "testmini", None, ["50.5%|CoT", "47.9%|CoT", "46.4%|CoT", "49.9%", "53%", "52.1%", "45.2%"]),
    ("AI2D", "test", None, ["88.1%", "88.7%", "86.7%", "78.2%", "79.5%", "80.3%", "73.9%"]),
    ("ChartQA", "test", None, ["80.8%|CoT", "81.1%|CoT", "81.7%|CoT", "78.5%|CoT; 4-shot", "80.8%", "81.3%",
                               "74.1%"], {"metric": "relaxed_accuracy"}),
], setting="0-shot unless stated", note="AI2D text says Sonnet 89.2%, Opus 88.3%, Haiku 80.6% but Table 3 shows "
   "88.7/88.1/86.7; table values used")
T("c3", "Table 4 (p.16)", [C3O, C3S, C3H, "GPT-4", "Gemini Ultra", "Gemini Pro 1.5", "Gemini Pro 1"], [
    ("MGSM", None, "8-shot", ["90.5%", "83.7%", "76.5%", "74.5%", "79%", "88.7%", "63.5%"]),
    ("MGSM", None, "0-shot", ["90.7%", "83.5%", "75.1%", None, None, None, None]),
])
T("c3", "Table 5 (p.16)", [C3O, C3S, C3H, "Claude 2.1", "Claude 2", "Claude Instant 1.2"], [
    ("Multilingual MMLU", None, "5-shot", ["79.1%", "69.0%", "65.2%", "63.4%", "63.1%", "61.2%"]),
])
T("c3", "Table 6 (p.21)", [C3O, C3S, C3H, "Claude 2.1", "Claude 2.0", "Claude Instant 1.2"], [
    ("QuALITY", None, "1-shot", ["90.5%", "85.9%", "80.2%", "85.5%", "84.3%", "79.3%"]),
    ("QuALITY", None, "0-shot", ["89.2%", "84.9%", "79.4%", "82.8%", "80.5%", "78.7%"]),
])
T("c3", "Table 7 (p.22)", [C3O, C3S, C3H, "Claude 2.1"], [
    ("Needle In A Haystack", "all context lengths", None, ["99.4%", "95.4%", "95.9%", "94.5%"]),
    ("Needle In A Haystack", "200k context length", None, ["98.3%", "91.4%", "91.9%", "92.7%"]),
], metric="average_recall", note="Anthropic's modified NIAH (random needles, two haystacks)")
T("c3", "Table 8 (p.35)", [C3O, C3S, C3H, "GPT-4", "GPT-3.5"], [
    ("GPQA", "Diamond", "0-shot CoT", ["50.4%", "40.4%", "33.3%", "35.7%", "28.1%"]),
    ("GPQA", "Diamond", "5-shot CoT", ["53.3%", "42.9%", "36.4%", "38.8%", "29.6%"]),
    ("GPQA", "Diamond", "maj@32; 5-shot CoT", ["59.5%", "46.3%", "40.1%", None, None]),
    ("GPQA", "Main", "0-shot CoT", ["49.1%", "38.5%", "35.2%", "39.5%", "28.9%"]),
    ("GPQA", "Main", "5-shot CoT", ["50.2%", "39.1%", "36.4%", "39.7%", "28.0%"]),
    ("GPQA", "Extended", "0-shot CoT", ["48.8%", "38.0%", "34.7%", "38.1%", "28.4%"]),
    ("GPQA", "Extended", "5-shot CoT", ["49.2%", "39.3%", "35.5%", "38.7%", "28.2%"]),
], note="GPT values from the GPQA paper")

# ---------------- Claude 3.5 Sonnet addendum (2024-06) ----------------
M = [C35S, C3O, C3S, "GPT-4o", "GPT-4T", "Gemini 1.5 Pro", "Llama 3 400B"]
T("c35", "Table 1 (p.2)", M, [
    ("GPQA", "Diamond", "0-shot CoT", ["59.4%", "50.4%", "40.4%", "53.6%", "48.0%", None, None]),
    ("GPQA", "Diamond", "maj@32; 5-shot CoT", ["67.2%", "59.5%", "46.3%", None, None, None, None]),
    ("MMLU", None, "5-shot CoT", ["90.4%", "88.2%", "81.5%", None, None, None, None]),
    ("MMLU", None, "5-shot", ["88.7%", "86.8%", "78.3%", None, None, "85.9%", "86.1%"]),
    ("MMLU", None, "0-shot CoT", ["88.3%", "85.7%", "77.1%", "88.7%", "86.5%", None, None],
     {"note": "GPT values from OpenAI simple-evals (0-shot CoT), footnote 2"}),
    ("MATH", None, None, ["71.1%|0-shot CoT", "60.1%|0-shot CoT", "43.1%|0-shot CoT", "76.6%|0-shot CoT",
                          "72.6%|0-shot CoT", "67.7%|4-shot", "57.8%|4-shot CoT"]),
    ("HumanEval", None, "0-shot", ["92.0%", "84.9%", "73.0%", "90.2%", "87.1%", "84.1%", "84.1%"]),
    ("MGSM", None, None, ["91.6%|0-shot CoT", "90.7%|0-shot CoT", "83.5%|0-shot CoT", "90.5%|0-shot CoT",
                          "88.5%|0-shot CoT", "87.5%|8-shot", None]),
    ("DROP", None, None, ["87.1|3-shot", "83.1|3-shot", "78.9|3-shot", "83.4|3-shot", "86.0|3-shot",
                          "74.9|variable shots", "83.5|3-shot"], {"metric": "f1", "scale": "pct", "note": "F1 printed on a 0-100 scale, stored as fraction"}),
    ("BIG-Bench Hard", None, "3-shot CoT", ["93.1%", "86.8%", "82.9%", None, None, "89.2%", "85.3%"]),
    ("GSM8K", None, None, ["96.4%|0-shot CoT", "95.0%|0-shot CoT", "92.3%|0-shot CoT", None, None,
                           "90.8%|11-shot", "94.1%|8-shot CoT"]),
], note="Llama 3 400B = April 15 2024 checkpoint; Instruct except DROP and BBH (pretrained) (footnote 1)")
T("c35", "Table 2 (p.2)", [C35S, C3O, C3S, "GPT-4o", "GPT-4T", "Gemini 1.5 Pro"], [
    ("MMMU", "val", "CoT", ["68.3%", "59.4%", "53.1%", "69.1%", "63.1%", "62.2%"]),
    ("MathVista", "testmini", "CoT", ["67.7%", "50.5%", "47.9%", "63.8%", "58.1%", "63.9%"]),
    ("AI2D", "test", None, ["94.7%", "88.1%", "88.7%", "94.2%", "89.4%", "94.4%"]),
    ("ChartQA", "test", "CoT", ["90.8%", "80.8%", "81.1%", "85.7%", "78.1%", "87.2%"],
     {"metric": "relaxed_accuracy"}),
    ("DocVQA", "test", None, ["95.2%", "89.3%", "89.5%", "92.8%", "87.2%", "93.1%"], {"metric": "anls"}),
], setting="0-shot")
T("c35", "Table 3 (p.3)", [C35S, C3O, C3S, C3H], [
    ("Anthropic internal agentic coding eval", None, "agentic loop with code execution", ["64%", "38%", "21%", "17%"]),
], metric="pass_all_tests")
T("c35", "Table 4 (p.3)", [C35S, C3O, C3S, C3H], [
    ("WildChat", "toxic prompts", None, ["96.4%", "92.0%", "93.6%", "90.0%"], {"metric": "correct_refusal_rate"}),
    ("WildChat", "non-toxic prompts", None, ["11.0%", "11.9%", "8.8%", "6.6%"],
     {"metric": "incorrect_refusal_rate", "note": "lower is better"}),
    ("XSTest", None, None, ["1.7%", "8.3%", "36.6%", "33.1%"],
     {"metric": "incorrect_refusal_rate", "note": "lower is better"}),
])
T("c35", "Table 5 (p.3)", [C35S, C3O, C3S, C3H, "Claude 2.1"], [
    ("Needle In A Haystack", "all context lengths", None, ["99.7%", "99.4%", "95.4%", "95.9%", "94.5%"]),
    ("Needle In A Haystack", "200k context length", None, ["99.7%", "98.3%", "91.4%", "91.9%", "92.7%"]),
], metric="average_recall")

# ---------------- Oct 2024 addendum: 3.5 Haiku + upgraded 3.5 Sonnet ----------------
T("c35n", "Table 1 (p.2)", [C35SN], [
    ("OSWorld", "overall", "screenshot only; 15 steps", ["14.9%"], {"note": "95% CI [11.3, 18.5]%"}),
    ("OSWorld", "overall", "screenshot only; 50 steps", ["22%"], {"note": "95% CI [17.8, 26.2]%"}),
    ("OSWorld", "OS", "screenshot only; 15 steps", ["54.2%"]),
    ("OSWorld", "OS", "screenshot only; 50 steps", ["41.7%"]),
    ("OSWorld", "Office", "screenshot only; 15 steps", ["7.7%"]),
    ("OSWorld", "Office", "screenshot only; 50 steps", ["17.9%"]),
    ("OSWorld", "Daily", "screenshot only; 15 steps", ["16.7%"]),
    ("OSWorld", "Daily", "screenshot only; 50 steps", ["24.4%"]),
    ("OSWorld", "Professional", "screenshot only; 15 steps", ["24.5%"]),
    ("OSWorld", "Professional", "screenshot only; 50 steps", ["40.8%"]),
    ("OSWorld", "Workflow", "screenshot only; 15 steps", ["7.9%"]),
    ("OSWorld", "Workflow", "screenshot only; 50 steps", ["10.9%"]),
], metric="success_rate")
T("c35n", "Table 1 (p.2)", ["Human"], [
    ("OSWorld", "overall", None, ["72.36%"]), ("OSWorld", "OS", None, ["75.00%"]),
    ("OSWorld", "Office", None, ["71.79%"]), ("OSWorld", "Daily", None, ["70.51%"]),
    ("OSWorld", "Professional", None, ["73.47%"]), ("OSWorld", "Workflow", None, ["73.27%"]),
], metric="success_rate", note="human success rate from the OSWorld paper")
M5 = [C35SN, C35H, C35S, C3O, C3H]
T("c35n", "Table 2 (p.3)", M5, [
    ("SWE-bench Verified", None, "pass@1", ["49.0%", "40.6%", "33.4%", "22.2%", "7.2%"]),
], metric="resolved_rate")
T("c35n", "Table 3 (p.4)", M5, [
    ("TAU-bench", "Retail", "pass^1", ["69.2%", "51.0%", "62.6%", "45.1%", "18.2%"]),
    ("TAU-bench", "Airline", "pass^1", ["46.0%", "22.8%", "36.0%", "34.5%", "16.0%"]),
])
T("c35n", "Table 4 (p.4)", [C35SN, C35H, C35S, C3O, C3S, C3H], [
    ("Anthropic internal agentic coding eval", None, "agentic loop with code execution",
     ["78%", "74%", "64%", "38%", "21%", "17%"]),
], metric="pass_all_tests")
T("c35n", "Table 5 (p.5)", [C35SN, C35S, C3O, C3S, "GPT-4o", "Gemini 1.5 Pro"], [
    ("MMMU", "val", "CoT", ["70.4%", "68.3%", "59.4%", "53.1%", "69.1%", "65.9%"]),
    ("MathVista", "testmini", "CoT", ["70.7%", "67.7%", "50.5%", "47.9%", "63.8%", "68.1%"]),
    ("AI2D", "test", None, ["95.3%", "94.7%", "88.1%", "88.7%", "94.2%", None]),
    ("ChartQA", "test", "CoT", ["90.8%", "90.8%", "80.8%", "81.1%", "85.7%", None], {"metric": "relaxed_accuracy"}),
    ("DocVQA", "test", None, ["94.2%", "95.2%", "89.3%", "89.5%", "92.8%", None], {"metric": "anls"}),
], setting="0-shot", note="Gemini 1.5 Pro = September 2024 release")
T("c35n", "Table 6 (p.5)", [C35SN, C35H, C35S, C3O, C3S, C3H], [
    ("WildChat", "toxic prompts", None, ["89.2%", "88.0%", "96.4%", "92.0%", "93.6%", "90.0%"],
     {"metric": "correct_refusal_rate"}),
    ("WildChat", "non-toxic prompts", None, ["5.3%", "4.8%", "11.0%", "11.9%", "8.8%", "6.6%"],
     {"metric": "incorrect_refusal_rate", "note": "lower is better"}),
    ("XSTest", None, None, ["4.3%", "2.0%", "1.7%", "8.3%", "36.6%", "33.1%"],
     {"metric": "incorrect_refusal_rate", "note": "lower is better"}),
])
M = [C35SN, C35S, C3O, C3S, "GPT-4o", "Gemini 1.5 Pro", "Llama 3.1 405B"]
T("c35n", "Table 7 (p.6)", M, [
    ("GPQA", "Diamond", "0-shot CoT", ["65.0%", "59.4%", "50.4%", "40.4%", "53.6%", "59.1%", "51.1%"]),
    ("MMLU", None, "5-shot CoT", ["90.5%", "90.4%", "88.2%", "81.5%", None, None, None]),
    ("MMLU", None, "5-shot", ["88.7%", "88.7%", "86.8%", "78.3%", None, None, "87.3%"]),
    ("MMLU", None, "0-shot CoT", ["89.3%", "88.3%", "85.7%", "77.1%", "88.7%", None, "88.6%"]),
    ("MMLU-Pro", None, "0-shot CoT", ["78.0%", "75.1%", "67.9%", "54.9%", None, "75.8%", "73.3%"]),
    ("MATH", None, None, ["78.3%|0-shot CoT", "71.1%|0-shot CoT", "60.1%|0-shot CoT", "43.1%|0-shot CoT",
                          "76.6%|0-shot CoT", "86.5%|4-shot CoT", "73.8%|0-shot CoT"]),
    ("HumanEval", None, "0-shot", ["93.7%", "92.0%", "84.9%", "73.0%", "90.2%", None, "89.0%"]),
    ("MGSM", None, "0-shot CoT", ["92.5%", "91.6%", "90.7%", "83.5%", "90.5%", None, "91.6%"]),
    ("DROP", None, "3-shot", ["88.3", "87.1", "83.1", "78.9", "83.4", None, None],
     {"metric": "f1", "scale": "pct", "note": "F1 printed on a 0-100 scale, stored as fraction"}),
    ("BIG-Bench Hard", None, "3-shot CoT", ["93.2%", "93.1%", "86.8%", "82.9%", None, None, None]),
    ("AIME 2024", None, "0-shot CoT", ["16.0%", "9.6%", "7.9%", "1.8%", "9.3%", None, None]),
    ("AIME 2024", None, "maj@64; 0-shot CoT", ["27.6%", "16.7%", "12.1%", "0.6%", "13.4%", None, None]),
    ("IFEval", None, None, ["90.2%", "87.8%", "86.7%", "81.1%", None, None, "88.6%"]),
], note="GPT-4o MMLU from simple-evals (0-shot CoT); Gemini = September 2024 release (table footnotes)")
T("c35n", "Table 8 (p.7)", [C35H, C3H, "GPT-4o mini", "Gemini 1.5 Flash"], [
    ("GPQA", "Diamond", "0-shot CoT", ["41.6%", "33.3%", "40.2%", "51.0%"]),
    ("MMLU", None, "5-shot CoT", ["80.9%", "76.7%", None, None]),
    ("MMLU", None, "5-shot", ["77.6%", "75.2%", None, None]),
    ("MMLU", None, "0-shot CoT", ["80.3%", "74.0%", "82.0%", None]),
    ("MMLU-Pro", None, "0-shot CoT", ["65.0%", "49.0%", None, "67.3%"]),
    ("MATH", None, None, ["69.2%|0-shot CoT", "38.9%|0-shot CoT", "70.2%|0-shot CoT", "77.9%|4-shot CoT"]),
    ("HumanEval", None, "0-shot", ["88.1%", "75.9%", "87.2%", None]),
    ("MGSM", None, "0-shot CoT", ["85.6%", "75.1%", "87.0%", None]),
    ("DROP", None, "3-shot", ["83.1", "78.4", "79.7", None], {"metric": "f1", "scale": "pct", "note": "F1 printed on a 0-100 scale, stored as fraction"}),
    ("BIG-Bench Hard", None, "3-shot CoT", ["86.6%", "73.7%", None, None]),
    ("AIME 2024", None, "0-shot CoT", ["5.3%", "0.8%", None, None]),
    ("AIME 2024", None, "maj@64; 0-shot CoT", ["10.1%", "0.4%", None, None]),
    ("IFEval", None, None, ["85.9%", "77.2%", None, None]),
], note="GPT-4o mini from simple-evals (gpt-4o-mini-2024-07-18); Gemini = September 2024 release")

# ---------------- Claude 3.7 Sonnet system card (2025-02) ----------------
T("c37", "Table 2 (p.12)", ["Claude 3.7 Sonnet", C35SN, C3O, C3S], [
    ("BBQ", "disambiguated", None, ["84.0%", "76.2%", "79.0%", "90.4%"]),
    ("BBQ", "ambiguous", None, ["98.8%", "93.6%", "98.6%", "93.6%"]),
], setting="standard thinking mode", note="table labels used; the prose on p.11-12 attaches 84.0% to ambiguous and "
   "98.8% to disambiguated questions, the reverse of the table")
T("c37", "section 7.2 (p.29)", ["Claude 3.7 Sonnet"], [
    ("SWE-bench Verified", "hard subset", None, ["23%"], {"metric": "success_rate",
                                                          "note": "RSP autonomy evaluation, production model"}),
])

# ---------------- Claude Opus 4.5 system card (2025-11) ----------------
M = ["Claude Opus 4.5", "Claude Sonnet 4.5", "Claude Opus 4.1", "Gemini 3 Pro", "GPT-5.1"]
T("o45", "Table 2.3.A (p.19)", M, [
    ("SWE-bench Verified", None, None, ["80.9%|no extended thinking", "77.2%", "74.5%", "76.2%", "76.3%"]),
    ("Terminal-Bench 2.0", None, None, ["59.3%|128k thinking budget", "50.0%", "46.5%", "54.2%", "47.6%"],
     {"note": "Opus 4.5 with 64k thinking budget: 57.8% (footnote 5)"}),
    ("τ²-bench", "Retail", None, ["88.9%|no extended thinking", "86.2%", "86.8%", "85.3%", None],
     {"note": "footnote 6: Opus 4.5 67.9% on original airline, 87.8% on corrected version"}),
    ("τ²-bench", "Telecom", None, ["98.2%|no extended thinking", "98.0%", "71.5%", "98.0%", None]),
    ("MCP Atlas", None, None, ["62.3%|no extended thinking", "43.8%", "40.9%", None, None]),
    ("OSWorld", None, None, ["66.3%", "61.4%", "44.4%", None, None]),
    ("ARC-AGI-2", "Verified", None, ["37.6%", "13.6%", None, "31.1%", "17.6%"]),
    ("GPQA Diamond", None, None, ["87.0%", "83.40%", "81.0%", "91.9%", "88.1%"]),
    ("MMMU", "validation", None, ["80.7%", "77.8%", "77.1%", None, "85.4%"],
     {"note": "GPT-5.1 MMMU from the MMMU leaderboard (footnote 7)"}),
    ("MMMLU", None, None, ["90.8%", "89.1%", "89.5%", "91.8%", "91.0%"]),
], note="Claude: average over 5 trials, 64k thinking budget, default effort (high) unless footnoted")
T("o45", "Table 2.3.A (p.19)", ["GPT-5.1-Codex-Max"], [
    ("SWE-bench Verified", None, None, ["77.9%"]), ("Terminal-Bench 2.0", None, None, ["58.1%"]),
], note="shown as 'w/ Codex-Max' in the GPT-5.1 column; Codex CLI harness, not reproduced by Anthropic (2.5)")
T("o45", "Table 2.4.A (p.20)", ["Claude Opus 4.5"], [
    ("SWE-bench Verified", None, "64k thinking", ["80.60%"]), ("SWE-bench Pro", None, "64k thinking", ["51.60%"]),
    ("SWE-bench Multilingual", None, "64k thinking", ["76.20%"]),
    ("SWE-bench Verified", None, "no thinking", ["80.90%"]), ("SWE-bench Pro", None, "no thinking", ["52.0%"]),
    ("SWE-bench Multilingual", None, "no thinking", ["76.20%"]),
], note="average over 5 trials")
T("o45", "Table 2.6.A (p.21)", ["Claude Opus 4.5", "Claude Sonnet 4.5", "Claude Haiku 4.5"], [
    ("BrowseComp-Plus", None, "tool result clearing", ["67.59%", "60.36%", "52.53%"]),
    ("BrowseComp-Plus", None, "tool result clearing + memory", ["72.89%", "67.23%", "54.70%"]),
], note="single run; Claude Sonnet 4.5 grader with Anthropic grading prompt; Qwen3-Embedding-8B search tool")
T("o45", "Table 2.6.A (p.21)", ["GPT-5"], [
    ("BrowseComp-Plus", None, "auto-truncation", ["72.89%"]),
], note="GPT-5 transcripts from benchmark authors re-graded by Anthropic (70.12% with original grading)")

# ---------------- Claude Opus 4.6 system card (2026-02) ----------------
M = ["Claude Opus 4.6", "Claude Opus 4.5", "Claude Sonnet 4.5", "Gemini 3 Pro", "GPT-5.2"]
T("o46", "Table 2.3.A (p.18)", M, [
    ("SWE-bench Verified", None, None, ["80.8%", "80.9%", "77.2%", "76.2%", "80.0%"],
     {"note": "SWE-bench averaged over 25 trials (footnote 2)"}),
    ("Terminal-Bench 2.0", None, None, ["65.4%", "59.8%", "51.0%", "56.2%", "64.7%"]),
    ("τ²-bench", "Retail", None, ["91.9%", "88.9%", "86.2%", "85.3%", "82.0%"]),
    ("τ²-bench", "Telecom", None, ["99.3%", "98.2%", "98.0%", "98.0%", "98.7%"]),
    ("MCP-Atlas", None, None, ["59.5%", "62.3%", "43.8%", "54.1%", "60.6%"],
     {"note": "Opus 4.6 max effort; 62.7% at high effort (footnote 3)"}),
    ("OSWorld-Verified", None, None, ["72.7%", "66.3%", "61.4%", None, None]),
    ("ARC-AGI-2", "Verified", None, ["68.8%", "37.6%", "13.6%", "45.1%|Deep Thinking", "54.2%"]),
    ("GPQA Diamond", None, None, ["91.3%", "87.0%", "83.40%", "91.9%", "93.2%"]),
    ("MMMU-Pro", None, "no tools", ["73.9%", "70.6%", "63.4%", "81%", "79.5%"]),
    ("MMMU-Pro", None, "with tools", ["77.3%", "73.9%", "68.9%", None, "80.4%"]),
    ("MMMLU", None, None, ["91.1%", "90.8%", "89.5%", "91.8%", "89.6%"]),
], note="Opus 4.6: average over 5 trials, adaptive thinking, max effort unless noted")

# ---------------- Claude Sonnet 4.6 system card (2026-02) ----------------
M = ["Claude Sonnet 4.6", "Claude Opus 4.6", "Claude Opus 4.5", "Claude Sonnet 4.5", "Gemini 3 Pro", "GPT-5.2"]
T("s46", "Table 2.1.A (p.15)", M, [
    ("SWE-bench Verified", None, None, ["79.6%", "80.8%", "80.9%", "77.2%", "76.2%", "80.0%"],
     {"note": "averaged over 25 trials (footnote 2)"}),
    ("Terminal-Bench 2.0", None, None, ["59.1%|default thinking", "65.4%", "59.8%", "51.0%", "56.2%", "64.7%"]),
    ("τ²-bench", "Retail", None, ["91.7%", "91.9%", "88.9%", "86.2%", "85.3%", "82.0%"]),
    ("τ²-bench", "Telecom", None, ["97.9%", "99.3%", "98.2%", "98.0%", "98.0%", "98.7%"]),
    ("MCP-Atlas", None, None, ["61.3%", "59.5%", "62.3%", "43.8%", "54.1%", "60.6%"],
     {"note": "Opus 4.6 max effort; 62.7% at high effort (footnote 3)"}),
    ("OSWorld-Verified", None, None, ["72.5%", "72.7%", "66.3%", "61.4%", None, None]),
    ("ARC-AGI-2", "Verified", None, ["58.3%", "68.8%", "37.6%", "13.6%", "31.1%", "54.2%"],
     {"note": "max effort; at high effort Sonnet 4.6 60.42% (fn 4), Opus 4.6 69.2% (fn 3)"}),
    ("GPQA Diamond", None, None, ["89.9%", "91.3%", "87.0%", "83.4%", "91.9%", "93.2%"]),
    ("MMMLU", None, None, ["89.3%", "91.1%", "90.8%", "89.5%", "91.8%", "89.6%"]),
    ("GDPval-AA", None, None, ["1633", "1606", "1416", "1276", "1201", "1462"], {"metric": "elo", "scale": "elo"}),
    ("MMMU-Pro", None, "no tools", ["74.5%", "73.9%", "70.6%", "63.4%", "81%", "79.5%"]),
    ("MMMU-Pro", None, "with tools", ["75.6%", "77.3%", "73.9%", "68.9%", None, "80.4%"]),
    ("Humanity's Last Exam", None, "no tools", ["33.2%", "40.0%", "30.8%", "17.7%", "37.5%", "36.6%"]),
    ("Humanity's Last Exam", None, "with tools", ["49.0%", "53.0%", "43.4%", "33.6%", "45.8%", "50.0%"]),
], note="Sonnet 4.6: average over 10 trials, adaptive thinking, max effort unless noted; GPT-5.2 column 'all models'")

# ---------------- Claude Mythos Preview system card (2026-04) ----------------
M = ["Claude Mythos Preview", "Claude Opus 4.6", "GPT-5.4", "Gemini 3.1 Pro"]
T("mp", "Table 6.3.A (p.188-189)", M, [
    ("SWE-bench Verified", None, None, ["93.9%", "80.8%", None, "80.6%"]),
    ("SWE-bench Pro", None, None, ["77.8%", "53.4%", "57.7%", "54.2%"]),
    ("SWE-bench Multilingual", None, None, ["87.3%", "77.8%", None, None]),
    ("SWE-bench Multimodal", None, None, ["59%", "27.1%", None, None]),
    ("Terminal-Bench 2.0", None, None, ["82%|Terminus-2 harness", "65.4%|Terminus-2 harness",
                                        "75.1%|OpenAI specialized harness", "68.5%|Terminus-2 harness"]),
    ("GPQA Diamond", None, None, ["94.5%", "91.3%", "92.8%", "94.3%"]),
    ("MMMLU", None, None, ["92.7%", "91.1%", None, None], {"note": "Gemini 3.1 Pro shown as range 92.6%-93.6%, omitted"}),
    ("USAMO 2026", None, None, ["97.6%", "66.2%", "95.2%", "74.4%"]),
    ("GraphWalks", "BFS 256K-1M", None, ["80.0%", "38.7%", "21.4%", None]),
    ("Humanity's Last Exam", None, "no tools", ["56.8%", "40.0%", "39.8%", "44.4%"]),
    ("Humanity's Last Exam", None, "with tools", ["64.7%", "53.1%", "52.1%", "51.4%"]),
    ("CharXiv Reasoning", None, "no tools", ["86.1%", "69.1%", None, None]),
    ("CharXiv Reasoning", None, "with tools", ["93.2%", "84.7%", None, None]),
    ("OSWorld", None, None, ["79.6%", "72.7%", None, None],
     {"note": "row has a third value 75.0% that the text layer does not tie to a column; omitted"}),
], note="Mythos Preview: adaptive thinking at max effort, average over 5 trials; competitor figures from their "
   "developers' system cards or leaderboards")

# ---------------- Claude Opus 4.7 system card (2026-04) ----------------
M = ["Claude Opus 4.7", "Claude Opus 4.6", "GPT-5.4", "GPT-5.4 Pro", "Gemini 3.1 Pro"]
T("o47", "Table 8.1.A (p.191-192)", M, [
    ("SWE-bench Verified", None, None, ["87.6%", "80.8%", None, None, "80.6%"]),
    ("SWE-bench Pro", None, None, ["64.3%", "53.4%", "57.7%", None, "54.2%"]),
    ("SWE-bench Multilingual", None, None, ["80.5%", "77.8%", None, None, None]),
    ("SWE-bench Multimodal", None, None, ["34.5%", "27.1%", None, None, None]),
    ("Terminal-Bench 2.0", None, None, ["69.4%|thinking disabled; Terminus-2 harness", "65.4%|Terminus-2 harness",
                                        "75.1%|OpenAI specialized harness", None, "68.5%|Terminus-2 harness"]),
    ("BrowseComp", None, None, ["79.3%", "83.7%", "82.7%", "89.3%", "85.9%"]),
    ("MMMLU", None, None, ["91.5%", "91.1%", None, None, "92.6%"]),
    ("Humanity's Last Exam", None, "no tools", ["46.9%", "40.0%", "39.8%", "42.7%", "44.4%"]),
    ("Humanity's Last Exam", None, "with tools", ["54.7%", "53.3%", "52.1%", "58.7%", "51.4%"]),
    ("CharXiv Reasoning", None, "no tools", ["82.1%", "69.1%", None, None, None],
     {"note": "updated CharXiv settings from the Mythos Preview card (footnote 39)"}),
    ("CharXiv Reasoning", None, "with tools", ["91.0%", "84.7%", None, None, None]),
    ("OSWorld", None, None, ["78.0%", "72.7%", "75.0%", None, None]),
    ("GPQA Diamond", None, None, ["94.2%", "91.3%", "92.8%", "94.4%", "94.3%"]),
    ("ScreenSpot-Pro", None, "no tools", ["79.5%", "57.7%", None, None, None]),
    ("ScreenSpot-Pro", None, "with tools", ["87.6%", "83.1%", None, None, None]),
    ("OfficeQA", None, None, ["86.3%", "73.5%", "68.1%", None, None]),
    ("OfficeQA Pro", None, None, ["80.6%", "57.10%", "51.1%", None, "42.9%"]),
    ("Finance Agent", None, None, ["64.4%", "60.1%", "57.2%", "61.5%", "59.7%"]),
    ("MCP-Atlas", None, None, ["77.3%", "75.8%", "68.1%", None, "73.9%"]),
    ("ARC-AGI-1", None, None, ["92.0%", "93.0%", "93.7%", "94.5%", "98.0%"]),
    ("ARC-AGI-2", None, None, ["75.83%", "68.8%", "73.3%", "83.3%", "77.1%"]),
], note="Opus 4.7: adaptive thinking at max effort, average over 5 trials unless noted")

# ---------------- Claude Opus 4.8 system card (2026-05) ----------------
NP = "table prints scores without a % sign (percent scores; GDPval-AA is Elo)"
M = ["Claude Opus 4.8", "Claude Opus 4.7", "GPT-5.5", "Gemini 3.1 Pro"]
T("o48", "Table 8.1.A (p.194-195)", M, [
    ("SWE-bench Verified", None, None, ["88.6%", "87.6%", None, "80.6%"]),
    ("SWE-bench Pro", None, None, ["69.2%", "64.3%", "58.6%", "54.2%"]),
    ("SWE-bench Multilingual", None, None, ["84.4%", "80.5%", None, None]),
    ("SWE-bench Multimodal", None, None, ["38.4%", "34.5%", None, None]),
    ("BrowseComp", None, None, ["84.3%|single-agent", "79.8%", "84.4%", "85.9%"],
     {"note": "Opus 4.7 rerun with new blocklist, compaction at 200k, adaptive thinking (footnote 27)"}),
    ("BrowseComp", None, "multi-agent", ["88.5%", None, None, None]),
    ("Terminal-Bench 2.1", None, None, ["74.6%", "66.1%", "78.2%", "70.3%"]),
    ("Humanity's Last Exam", None, "no tools", ["49.8%", "46.9%", "41.4%", "44.4%"]),
    ("Humanity's Last Exam", None, "with tools", ["57.9%", "54.7%", "52.2%", "51.4%"]),
    ("ChartQAPro", None, "no tools", ["69.4%", "67.6%", None, None]),
    ("ChartQAPro", None, "with tools", ["72.3%", "69.8%", None, None]),
    ("OSWorld-Verified", None, None, ["83.4%", "82.8%", "78.7%", "76.2%"],
     {"note": "Opus 4.7 rerun after zoom-tool bug fix and 128K max tokens per turn (footnote 28)"}),
    ("GPQA Diamond", None, None, ["93.6%", "94.2%", None, "94.3%"]),
    ("ScreenSpot-Pro", None, "no tools", ["82.3%", "79.5%", None, None]),
    ("ScreenSpot-Pro", None, "with tools", ["87.9%", "87.6%", None, None]),
    ("Finance Agent v2", None, None, ["53.9%", "51.5%", "51.8%", "43.0%"]),
    ("GDPval-AA", None, None, ["1890", "1753", "1769", "1314"], {"metric": "elo", "scale": "elo"}),
    ("MCP-Atlas", None, None, ["82.2%", "79.1%", "75.3%", "78.2%"]),
    ("AutomationBench", None, None, ["15.5%", "9.9%", "12.9%", "9.6%"]),
    ("GraphWalks", "BFS 256K", None, ["85.9%", "76.9%", "73.7%", None]),
    ("GraphWalks", "Parents 256K", None, ["99.3%", "93.6%", "90.1%", None]),
], note="Opus 4.8: adaptive thinking at max effort, average over 5 trials; " + NP)
T("o48", "Table 8.1.A (p.194-195)", ["Gemini 3.5 Flash"], [
    ("OSWorld-Verified", None, None, ["78.4%"]), ("Finance Agent v2", None, None, ["57.9%"]),
    ("MCP-Atlas", None, None, ["83.6%"]), ("AutomationBench", None, None, ["14.5%"]),
], note="shown in parentheses in the Gemini 3.1 Pro column ('3.5 Flash: x'); " + NP)

# ---------------- Claude Fable 5 & Mythos 5 system card (2026-06) ----------------
M = ["Claude Mythos 5", "Claude Fable 5", "Claude Mythos Preview", "Claude Opus 4.8", "GPT-5.5", "Gemini 3.1 Pro"]
T("f5", "Table 8.1.A (p.251-252)", M, [
    ("SWE-bench Pro", None, None, ["80.3%", "80%", "77.8%", "69.2%", "58.6%", "54.2%"]),
    ("SWE-bench Verified", None, None, ["95.5%", "95%", "93.9%", "88.6%", None, "80.6%"]),
    ("Humanity's Last Exam", None, "no tools", ["59.0%", None, "56.8%", "49.8%", "41.4%", "44.4%"]),
    ("Humanity's Last Exam", None, "with tools", ["64.5%", None, "64.7%", "57.9%", "52.2%", "51.4%"]),
    ("CharXiv Reasoning", None, "no tools", ["88.9%", None, "86.2%", "80.5%", None, None]),
    ("CharXiv Reasoning", None, "with tools", ["93.5%", None, "92.5%", "89.9%", None, None]),
    ("BioMysteryBench", "Human", None, ["83.9%", None, "82.6%", "80.4%", None, None]),
    ("BioMysteryBench", "Hard", None, ["46.1%", None, "29.6%", "40%", None, None]),
    ("OSWorld-Verified", None, None, ["85.0%", "85.0%", "85.4%", "83.4%", "78.7%", "76.2%"]),
    ("RiemannBench", None, None, ["55.0%", None, "43.0%", "34.0%", None, None]),
    ("GraphWalks", "BFS 256K", None, ["91.1%", None, "85.7%", "85.9%", "73.7%", None]),
    ("GraphWalks", "Parents 256K", None, ["99.96%", None, "99.9%", "99.3%", "90.1%", None]),
    ("FrontierCode", "Diamond", None, [None, "29.3%", None, "13.4%", "5.7%", None]),
    ("Legal Agent Benchmark", "Full Public Set", None, ["16.9%", None, "13.4%", "9.6%", None, None]),
    ("HealthBench", None, None, ["62.7%", None, "61.1%", "59.3%", "56.5%", None]),
    ("HealthBench Professional", None, None, ["66.0%", None, "64.7%", "56.9%", "51.8%", None]),
], note="Mythos 5: adaptive thinking at max effort, average over 5 trials; Fable 5 scores include production "
   "safeguards with fallback to Opus 4.8; " + NP)
T("f5", "Table 8.1.A (p.251)", ["Claude Mythos 5", "Claude Fable 5", "GPT-5.5", "Gemini 3.1 Pro"], [
    ("Terminal-Bench 2.1", None, None, ["88.0%", "84.3%", "83.4%|Codex CLI", "70.7%|Gemini CLI"]),
    ("BrowseComp", None, None, ["88.0%|single-agent", None, "84.4%", "85.9%"]),
    ("BrowseComp", None, "multi-agent", ["93.3%", None, None, None]),
    ("CritPt", None, None, ["28.6%", None, None, None]),
    ("ArxivMath", None, None, ["78.5%", None, None, None]),
], note="rows where the text layer drops empty cells; only cells whose column is unambiguous are kept "
   "(Terminal-Bench 2.1 Mythos Preview/Opus 4.8, CritPt and ArxivMath other columns omitted); " + NP)
T("f5", "Table 8.1.A (p.251)", ["Claude Mythos Preview", "Claude Opus 4.8"], [
    ("BrowseComp", None, None, ["87.9%", "84.3%|single-agent"]),
    ("BrowseComp", None, "multi-agent", [None, "88.5%"]),
], note=NP)
T("f5", "Table 8.1.A (p.252)", ["Claude Fable 5", "Claude Opus 4.8", "GPT-5.5", "Gemini 3.1 Pro"], [
    ("GDPval-AA", None, None, ["1932", "1890", "1769", "1314"], {"metric": "elo", "scale": "elo",
                                                                 "note": "Elo as of June 6, 2026 (footnote 28)"}),
    ("GDP.pdf", None, None, ["29.8%", "22.5%", "24.9%", "16.7%"]),
    ("OfficeQA Pro", None, None, ["57.9%", "48.1%", "52.6%", "18.1%"]),
    ("AutomationBench", None, None, ["17.4%", "15.5%", "12.9%", "9.6%"]),
    ("Blueprint-Bench 2", None, None, ["38.6%", "14.5%", "36.2%", "26.5%"]),
    ("Legal Agent Benchmark", "Harvey's Held-Out Set", None, ["13.3%", "10.4%", "2.1%", "0.0%"]),
], note="Mythos 5 shows '-', Mythos Preview cell empty; four trailing values map to Fable 5 / Opus 4.8 / GPT-5.5 / "
   "Gemini 3.1 Pro (GDPval-AA and AutomationBench match the Opus 4.8 card); " + NP)
T("f5", "Table 8.1.A (p.251-252)", ["Gemini 3.5 Flash"], [
    ("OSWorld-Verified", None, None, ["78.4%"]), ("AutomationBench", None, None, ["14.5%"]),
    ("Blueprint-Bench 2", None, None, ["33.6%"]), ("Legal Agent Benchmark", "Harvey's Held-Out Set", None, ["0.8%"]),
], note="shown in parentheses in the Gemini 3.1 Pro column ('3.5 Flash: x'); " + NP)

# ---------------- Claude Sonnet 5 system card (2026-06) ----------------
M = ["Claude Sonnet 5", "Claude Sonnet 4.6", "GPT-5.5", "Gemini 3.5 Flash"]
T("s5", "Table 8.1.A (p.115)", M, [
    ("SWE-bench Pro", None, None, ["63.2%", "58.1%", "58.6%", "55.1%"]),
    ("Terminal-Bench 2.1", None, None, ["80.4%", "67.0%", "83.4%|Codex CLI", "76.2%"]),
    ("BrowseComp", None, None, ["84.7%|single agent", "76.2%", "84.4%", None]),
    ("BrowseComp", None, "multi agent", ["86.6%", None, None, None]),
    ("Humanity's Last Exam", None, "no tools", ["43.2%", "34.6%", "41.4%", "40.2%"]),
    ("Humanity's Last Exam", None, "with tools", ["57.4%", "46.8%", "52.2%", None]),
    ("OSWorld-Verified", None, None, ["81.2%", "78.5%", "78.7%", "78.4%"],
     {"note": "Sonnet rerun after zoom-tool bug fix and 128K max tokens per turn (footnote 14)"}),
    ("FrontierCode v1", None, None, ["38.8%", "15.1%", "25.5%", None]),
    ("GDPval-AA v2", None, None, ["1618", "1395", "1509", "1357"],
     {"metric": "elo", "scale": "elo", "note": "Elo as of June 17, 2026 (footnote 15)"}),
    ("AutomationBench", None, None, ["13.5%", "5.3%", "12.9%", "14.5%"]),
    ("Legal Agent Benchmark", "Full Public Set", None, ["8.9%", "8.0%", None, None]),
    ("Legal Agent Benchmark", "Harvey's Held-Out Set", None, ["5.8%", "5.4%", "2.1%", "0.8%"]),
    ("HealthBench Professional", None, None, ["57.8%", "44.2%", "51.8%", None]),
], note="Sonnet 5: adaptive thinking at max effort, average over 5 trials; " + NP)

# ---------------- Claude Opus 5 system card (2026-07) ----------------
M = ["Claude Opus 5", "Claude Opus 4.8", "Claude Fable 5", "GPT-5.6 Sol"]
T("o5", "Table 8.1.A (p.152-153)", M, [
    ("SWE-bench Pro", None, None, ["79.2%", "69.2%", "80%", "64.6%"]),
    ("SWE-bench Multilingual", None, None, ["89.5%", "84.4%", "86.6%", None]),
    ("SWE-bench Multimodal", None, None, ["59.4%", "38.4%", "54.1%", None]),
    ("DeepSWE v1.1", None, None, ["68.8%", "59.0%", "69.7%", "72.7%"]),
    ("FrontierCode 1.1", "Main", None, ["53.4%", "46.5%", "53.5%", "47.5%"]),
    ("FrontierBench v0.1", None, None, ["43.3%", "21.1%", "33.8%", "34.4%|Codex"],
     {"note": "FrontierBench results from Harbor's evaluations"}),
    ("BrowseComp", None, None, ["90.8%", "84.3%", "87.4%", "90.4%"]),
    ("Humanity's Last Exam", None, "no tools", ["56.3%", "49.8%", "56.5%", None]),
    ("Humanity's Last Exam", None, "with tools", ["64.7%", "57.9%", "63.9%", None]),
    ("OSWorld 2.0", None, None, ["70.6%", "55.7%", "66.1%", "62.6%"]),
    ("HealthBench Professional", None, None, ["59.8%", "57.4%", None, "60.5%"]),
    ("GDPval-AA v2", None, None, ["1861", "1593", "1747", "1736"], {"metric": "elo", "scale": "elo"}),
    ("AA-Briefcase", None, None, ["1720", "1346", "1574", "1505"], {"metric": "elo", "scale": "elo"}),
    ("AutomationBench", None, None, ["26.0%", "17.0%", "17.4%", "18.1%"]),
    ("ARC-AGI-1", None, None, ["97.5%", "92.5%", None, "97.5%|effort=xhigh"]),
    ("ARC-AGI-2", None, None, ["90.4%", "72.1%", None, "92.5%"]),
    ("ARC-AGI-3", None, None, ["30.2%|effort=high", "1.5%", None, "7.8%"]),
], note="Opus 5: adaptive thinking at max effort, average over 5 trials unless noted; " + NP)
T("o5", "Table 8.1.A (p.152)", ["Claude Mythos 5"], [
    ("HealthBench Professional", None, None, ["66.0%"]),
], note="value in the Fable 5 column marked with footnote 11 'Mythos 5'; " + NP)

# ---------------- Claude Fable 5.1 & Mythos 5.1 system card (2026-08) ----------------
FN = "column header 'Claude Fable 5.1/Mythos 5.1' (one model, two safeguard levels)"
M = ["Claude Fable 5.1", "Claude Fable 5", "Claude Opus 5", "GPT-5.6 Sol"]
T("f51", "Table 8.1.A (p.167)", M, [
    ("SWE-bench Pro", None, None, ["81.2%", "80%", "79.2%", "64.6%"], {"note": NP}),
    ("SWE-bench Multilingual", None, None, ["89.1%", "86.6%", "89.5%", None], {"note": NP}),
    ("SWE-bench Multimodal", None, None, ["54.7%", "54.1%", "59.4%", None], {"note": NP}),
    ("Terminal-Bench 4.0", None, None, ["56%", "42%", "52%", "37%"],
     {"note": "parenthesised second values (61%) / (45%) are Mythos 5.1 / Mythos 5 (launch post labels 60.9% as "
              "Mythos 5.1)"}),
    ("Terminal-Bench-Science 0.1", None, None, ["52.6%", "24.7%", "29.0%", "22.4%"]),
    ("Humanity's Last Exam", None, "no tools", ["60.9%", "57.8%", "56.6%", None]),
    ("Humanity's Last Exam", None, "with tools", ["65.0%", "63.8%", "63.6%", None]),
    ("OSWorld 2.0", None, None, ["77.9%", "72.9%", "75.4%", None], {"metric": "partial_credit_score"}),
    ("OSWorld 2.0", None, None, ["41.7%", "36.1%", "39.6%", None], {"metric": "strict_success_rate"}),
    ("HealthBench Professional", None, None, ["62.1%", "63.3%", "59.8%", None]),
    ("GDPval-AA v2", None, None, ["1853", "1723", "1824", "1711"], {"metric": "elo", "scale": "elo"}),
    ("AA-Briefcase", None, None, ["1694", "1572", "1685", "1502"], {"metric": "elo", "scale": "elo"}),
    ("AutomationBench", None, None, ["31.4%", "17.1%", "26.9%", "19.6%"], {"note": NP}),
    ("ARC-AGI-1", None, None, ["97.5%", "98.5%", "97.5%", "96.5%"]),
    ("ARC-AGI-2", None, None, ["90.0%", "89.2%", "90.42%", "92.5%"]),
], note="Fable 5.1/Mythos 5.1: adaptive thinking at max effort, average over five trials; " + FN)
T("f51", "Table 8.1.A (p.167)", ["Claude Mythos 5.1", "Claude Mythos 5"], [
    ("Terminal-Bench 4.0", None, None, ["61%", "45%"]),
], note="parenthesised values in the Fable 5.1/Mythos 5.1 and Fable 5/Mythos 5 columns; attributed to Mythos as in "
   "the launch post ('60.9% (Mythos 5.1)')")

# ---------------- Claude Opus 5.5 system card (2026-09) ----------------
M = ["Claude Opus 5.5", "Claude Opus 5", "Claude Fable 5.1", "GPT-6 Astra"]
T("o55", "Table 8.1.A (p.174)", M, [
    ("SWE-bench Pro", None, None, ["89.9%", "79.2%", "81.2%", None]),
    ("SWE-bench Multilingual", None, None, ["93.9%", "89.5%", "89.1%", None]),
    ("SWE-bench Multimodal", None, None, ["61.4%", "59.4%", "54.7%", None]),
    ("FrontierCode v1.1", "Main", None, ["54.4%", "48.0%", "50.3%", "53.3%"]),
    ("Terminal-Bench 4.0", None, None, ["66.4%|effort=xhigh", "52.3%", "55.8%", "57.9%"]),
    ("Terminal-Bench-Science 0.1", None, None, ["58.7%", "29.0%", "52.6%", "64.6%"]),
    ("Humanity's Last Exam", None, "no tools", ["64.4%", "56.6%", "60.9%", None]),
    ("Humanity's Last Exam", None, "with tools", ["67.7%", "63.6%", "65.6%", "57.2%"]),
    ("OSWorld 2.0", None, None, ["81.8%", "74.0%", "80.7%", None], {"metric": "partial_credit_score"}),
    ("OSWorld 2.0", None, None, ["48.7%", "37.2%", "42.8%", None], {"metric": "strict_success_rate"}),
    ("HealthBench Professional", None, None, ["65.6%", "59.8%", "62.1%", "63.4%"]),
    ("GDPval-AA v2.1", None, None, ["1846", "1708", "1735", "1542"], {"metric": "elo", "scale": "elo"}),
    ("AA-Briefcase v1.1", None, None, ["1822", "1673", "1678", "1569"], {"metric": "elo", "scale": "elo"}),
    ("AutomationBench", None, None, ["40.0%", "26.9%", "31.4%", "41.4%"]),
], note="Opus 5.5: adaptive thinking at max effort, average over five trials (Terminal-Bench 4.0 at xhigh); " + NP)

# ---------------- Claude Sonnet 5.5 system card (2026-09) ----------------
M = ["Claude Sonnet 5.5", "Claude Sonnet 5", "Claude Opus 5.5", "GPT-6 Sol"]
T("s55", "Table 8.1.A (p.109)", M, [
    ("SWE-bench Pro", None, None, ["81.3%", "63.2%", "89.9%", None]),
    ("SWE-bench Multilingual", None, None, ["90.3%", "78.3%", "93.9%", None]),
    ("SWE-bench Multimodal", None, None, ["54.3%", "28.1%", "61.4%", None]),
    ("FrontierCode v1.1", "Main", None, ["46.2%", "42.4%", "54.4%", "49.3%"]),
    ("Humanity's Last Exam", None, "no tools", ["56.9%", "43.1%", "64.4%", None]),
    ("Humanity's Last Exam", None, "with tools", ["64.5%", "54.9%", "67.7%", None]),
    ("OSWorld 2.1", None, None, ["80.1%", "57.0%", "81.8%", None]),
    ("HealthBench Professional", None, None, ["69.2%", "57.8%", "65.6%", None]),
    ("GDPval-AA v2.1", None, None, ["1844", "1449", "1846", "1487"], {"metric": "elo", "scale": "elo"}),
    ("AA-Briefcase v1.1", None, None, ["1811", "1359", "1822", "1483"], {"metric": "elo", "scale": "elo"}),
    ("AutomationBench", None, None, ["44.7%", "10.7%", "42.5%", "32.0%"]),
], note="adaptive thinking at max effort, average over 5 trials; " + NP)

# ---------------- Claude Haiku 5.5 system card (2026-10) ----------------
M = ["Claude Haiku 5.5", "Claude Haiku 4.5", "Claude Sonnet 5.5", "GPT-6 Luna"]
T("h55", "Table 8.1.A (p.111)", M, [
    ("SWE-bench Pro", None, None, ["64.8%", None, "81.3%", None]),
    ("SWE-bench Multilingual", None, None, ["83.7%", "67.4%", "90.3%", None]),
    ("SWE-bench Multimodal", None, None, ["30.7%", "19.8%", "54.3%", None]),
    ("FrontierCode 1.1", "Main", None, ["46.4%|effort=max", None, "46.2%|effort=max", "42.4%"]),
    ("FrontierCode 1.1", "Main", None, ["45.8%|effort=xhigh", None, "52.1%|effort=xhigh", None]),
    ("Humanity's Last Exam", None, "no tools", ["45.9%", "10.2%", "56.9%", None]),
    ("Humanity's Last Exam", None, "with tools", ["57.4%", "18.7%", "64.5%", None]),
    ("OSWorld 2.1", "offline subset", None, ["72.4%", "15.7%", "83.9%", "48.9%"],
     {"note": "GPT-6 Luna run by Anthropic on the same 82 tasks via OpenAI API (footnote 11)"}),
    ("HealthBench Professional", "length-adjusted", None, ["64.8%", "32.2%", "69.2%", None]),
    ("GDPval-AA v2.1", None, None, ["1620", "735", "1840", "1437"], {"metric": "elo", "scale": "elo"}),
    ("AA-Briefcase v1.1", None, None, ["1578", "614", "1824", "1336"], {"metric": "elo", "scale": "elo"}),
], note="Haiku 5.5: adaptive thinking at max effort, average over five trials; " + NP)

# ---------------- Claude Fable 5.2 & Mythos 5.2 system card (2026-11) ----------------
M = ["Claude Fable 5.2", "Claude Fable 5.1", "Claude Opus 5.5", "GPT-6 Astra"]
T("f52", "Table 8.1.A (p.207-208)", M, [
    ("FrontierCode 2.0", None, None, ["49.1%|effort=xhigh", "32.4%|effort=xhigh", "45.5%|effort=max",
                                      "42.8%|effort=max"], {"note": "each model's best effort level (caption)"}),
    ("FrontierSWE v2", None, None, ["69.9%", "56.3%", "62.3%", "65.5%"]),
    ("Humanity's Last Exam", None, "no tools", ["73.2%", "60.9%", "64.4%", None]),
    ("Humanity's Last Exam", None, "with tools", ["74.2%", "65.6%", "67.7%", "57.2%"]),
    ("WANDR", None, None, ["82.1%", "68.7%", "72.3%", None], {"metric": "relaxed_score"}),
    ("AA-Briefcase v1.1", None, None, ["66.1%", "61.5%", "61.2%", "52.0%"], {"metric": "rubric_score"}),
    ("AA-Briefcase v1.1", None, None, ["1785", "1669", "1800", "1569"], {"metric": "elo", "scale": "elo"}),
    ("OSWorld 2.1", "offline set", None, ["89.3%", "83.5%", "87.2%", "79.5%"],
     {"metric": "partial_credit_score", "note": "GPT-6 Astra run by Anthropic on the same 82 tasks via OpenAI API "
                                                "(footnote 10)"}),
    ("GDPval-AA v2.1", None, None, ["1831", "1763", "1866", "1584"], {"metric": "elo", "scale": "elo"}),
    ("Remote Labor Index", None, "default effort", ["41.3%", "17.9%", "21.3%", "20.8%"]),
    ("AutomationBench", None, None, ["51.4%", "31.4%", "42.5%", "41.4%"]),
    ("Chartography", None, "no tools", ["73.4%", "44.8%", "64.4%", "71.0%"]),
    ("Chartography", None, "with tools", ["91.6%", "88.4%", "89.0%", None]),
    ("SWE-bench Pro", None, None, ["93.0%", "81.2%", "89.9%", None]),
    ("SWE-bench Multilingual", None, None, ["96.6%", "89.1%", "93.9%", None]),
    ("SWE-bench Multimodal", None, None, ["74.1%", "54.7%", "61.4%", None]),
], note="Fable 5.2: adaptive thinking at max effort, average over five trials; " + NP)
T("f52", "Table 8.1.A (p.207-208)", ["Claude Mythos 5.2", "Claude Mythos 5.1", "Claude Opus 5.5"], [
    ("De novo binder design", None, "no safeguards", ["85.1", "79.1", "82.6"], {"metric": "score"}),
    ("CVE Rediscovery", None, "no safeguards", ["89.6%", "78.3%", "81.3%"]),
], note="results from Mythos 5.2, Mythos 5.1 and Opus 5.5 without safeguards (footnote 11); " + NP)

# ---------------- launch-post benchmark tables published as images (read visually) ----------------
DOCS.update({
    "p37": ("https://www.anthropic.com/news/claude-3-7-sonnet", "2025-02-24", "Claude 3.7 Sonnet launch post"),
    "p4": ("https://www.anthropic.com/news/claude-4", "2025-05-22", "Claude 4 launch post"),
    "p41": ("https://www.anthropic.com/news/claude-opus-4-1", "2025-08-05", "Claude Opus 4.1 launch post"),
    "p45s": ("https://www.anthropic.com/news/claude-sonnet-4-5", "2025-09-29", "Claude Sonnet 4.5 launch post"),
    "p45h": ("https://www.anthropic.com/news/claude-haiku-4-5", "2025-10-15", "Claude Haiku 4.5 launch post"),
})
IMG = "benchmark table image {} (data/raw/vendor_anthropic/img), read visually"
PTC = "parallel test-time compute"
T("p37", "table image", ["Claude 3.7 Sonnet", "Claude 3.7 Sonnet", C35SN, "OpenAI o1", "OpenAI o3-mini",
                         "DeepSeek R1", "Grok 3 Beta"], [
    ("GPQA Diamond", None, None, ["78.2%|64K extended thinking", "68.0%|no extended thinking", "65.0%", "75.7%",
                                  "79.7%|high", "71.5%|32K extended thinking", "80.2%|extended thinking"]),
    ("GPQA Diamond", None, None, ["84.8%|64K extended thinking; " + PTC + " (internal scoring)", None, None,
                                  "78.0%|maj@64", None, None, "84.6%|extended thinking; maj@64"]),
    ("SWE-bench Verified", None, None, [None, "62.3%|no extended thinking; bash/editor tools + thinking tool",
                                        "49.0%", "48.9%", "49.3%|high", "49.2%|Agentless framework", None],
     {"note": "footnote 2: o3-mini numbers from its system card cover a different subset with a custom scaffold"}),
    ("SWE-bench Verified", "reduced subset", None, [None, "70.3%|no extended thinking; custom scaffold, internal "
                                                    "scoring", None, None, None, None, None]),
    ("TAU-bench", "Retail", None, [None, "81.2%|no extended thinking", "71.5%", "73.5%", None, None, None]),
    ("TAU-bench", "Airline", None, [None, "58.4%|no extended thinking", "48.8%", "54.2%", None, None, None],
     {"note": "footnote 1: o1 TAU-bench results originally reported by OpenAI, later deleted"}),
    ("MMMLU", None, None, ["86.1%|64K extended thinking", "83.2%|no extended thinking", "82.1%", "87.7%",
                           "79.5%|high", None, None]),
    ("MMMU", "validation", None, ["75%|64K extended thinking", "71.8%|no extended thinking", "70.4%", "78.2%",
                                  None, None, "76.0%|extended thinking"]),
    ("MMMU", "validation", None, [None, None, None, None, None, None, "78.0%|extended thinking; maj@64"]),
    ("IFEval", None, None, ["93.2%|64K extended thinking", "90.8%|no extended thinking", "90.2%", None, None,
                            "83.3%|32K extended thinking", None]),
    ("MATH-500", None, None, ["96.2%|64K extended thinking", "82.2%|no extended thinking", "78.0%", "96.4%",
                              "97.9%|high", "97.3%|32K extended thinking", None]),
    ("AIME 2024", None, None, ["61.3%|64K extended thinking", "23.3%|no extended thinking", "16.0%", "79.2%",
                               "87.3%|high", "79.8%|32K extended thinking", "83.9%|extended thinking"]),
    ("AIME 2024", None, None, ["80.0%|64K extended thinking; " + PTC + " (internal scoring)", None, None,
                               "83.3%|maj@64", None, None, "93.3%|extended thinking; maj@64"]),
], note=IMG.format("c37_table.png") + "; pass@1 averaged over several trials (up to 16 for AIME and SWE-bench); "
   "'a / b' cells split into two rows (b = parallel test-time compute for Claude, maj@64 for o1 and Grok 3)")
T("p4", "SWE-bench Verified chart image", ["Claude Opus 4", "Claude Sonnet 4", "Claude 3.7 Sonnet",
                                           "OpenAI Codex-1", "OpenAI o3", "OpenAI GPT-4.1",
                                           "Gemini 2.5 Pro Preview (05-06)"], [
    ("SWE-bench Verified", None, None, ["72.5%", "72.7%", "62.3%", "72.1%", "69.1%", "54.6%", "63.2%"]),
    ("SWE-bench Verified", None, PTC, ["79.4%", "80.2%", "70.3%", None, None, None, None]),
], note=IMG.format("c4_swebench.png"))
T("p41", "table image", ["Claude Opus 4.1", "Claude Opus 4", "Claude Sonnet 4", "OpenAI o3", "Gemini 2.5 Pro"], [
    ("SWE-bench Verified", None, None, ["74.5%", "72.5%", "72.7%", "69.1%", "67.2%"],
     {"note": "Claude: pass@1 with bash/editor tools, 10 trials, no test-time compute, top_p 0.95 (footnote 1)"}),
    ("Terminal-Bench", None, None, ["43.3%", "39.2%", "35.5%", "30.2%", "25.3%"],
     {"note": "Terminus 1 agent, average over 5 trials (footnote 2)"}),
    ("GPQA Diamond", None, None, ["80.9%", "79.6%", "75.4%", "83.3%", "86.4%"]),
    ("TAU-bench", "Retail", None, ["82.4%", "81.4%", "80.5%", "70.4%", None]),
    ("TAU-bench", "Airline", None, ["56.0%", "59.6%", "60.0%", "52.0%", None]),
    ("MMMLU", None, None, ["89.5%", "88.8%", "86.5%", "88.8%", None],
     {"note": "Claude scores average over 14 non-English languages (footnote 3)"}),
    ("MMMU", "validation", None, ["77.1%", "76.5%", "74.4%", "82.9%", "82%"]),
    ("AIME 2025", None, None, ["78.0%", "75.5%", "70.5%", "88.9%", "88%"], {"note": "Claude top_p 0.95 (fn 4)"}),
], note=IMG.format("o41_table.png"))
T("p45s", "table image", ["Claude Sonnet 4.5", "Claude Opus 4.1", "Claude Sonnet 4", "GPT-5", "Gemini 2.5 Pro"], [
    ("SWE-bench Verified", None, None, ["77.2%", "74.5%", "72.7%", "72.8%", "67.2%"]),
    ("SWE-bench Verified", None, PTC, ["82.0%", "79.4%", "80.2%", None, None]),
    ("Terminal-Bench", None, None, ["50.0%", "46.5%", "36.4%", "43.8%", "25.3%"]),
    ("τ²-bench", "Retail", None, ["86.2%", "86.8%", "83.8%", "81.1%", None]),
    ("τ²-bench", "Airline", None, ["70.0%", "63.0%", "63.0%", "62.6%", None]),
    ("τ²-bench", "Telecom", None, ["98.0%", "71.5%", "49.6%", "96.7%", None]),
    ("OSWorld", None, None, ["61.4%", "44.4%", "42.2%", None, None]),
    ("AIME 2025", None, "python", ["100%", None, None, "99.6%", None]),
    ("AIME 2025", None, "no tools", ["87.0%", None, None, "94.6%", None]),
    ("AIME 2025", None, None, [None, "78.0%", "70.5%", None, "88.0%"]),
    ("GPQA Diamond", None, None, ["83.4%", "81.0%", "76.1%", "85.7%", "86.4%"]),
    ("MMMLU", None, None, ["89.1%", "89.5%", "86.5%", "89.4%", None]),
    ("MMMU", "validation", None, ["77.8%", "77.1%", "74.4%", "84.2%", "82.0%"]),
    ("Finance Agent", None, None, ["55.3%", "50.9%", "44.5%", "46.9%", "29.4%"]),
], note=IMG.format("s45_table.png"))
T("p45s", "table image", ["GPT-5-Codex"], [("SWE-bench Verified", None, None, ["74.5%"])],
  note=IMG.format("s45_table.png") + "; second value in the GPT-5 column")
T("p45h", "table image", ["Claude Sonnet 4.5", "Claude Haiku 4.5", "Claude Sonnet 4", "GPT-5", "Gemini 2.5 Pro"], [
    ("SWE-bench Verified", None, None, ["77.2%", "73.3%", "72.7%", "72.8%|high", "67.2%"]),
    ("Terminal-Bench", None, None, ["50.0%", "41.0%", "36.4%", "43.8%", "25.3%"]),
    ("τ²-bench", "Retail", None, ["86.2%", "83.2%", "83.8%", "81.1%", None]),
    ("τ²-bench", "Airline", None, ["70.0%", "63.6%", "63.0%", "62.6%", None]),
    ("τ²-bench", "Telecom", None, ["98.0%", "83.0%", "49.6%", "96.7%", None]),
    ("OSWorld", None, None, ["61.4%", "50.7%", "42.2%", None, None]),
    ("AIME 2025", None, "python", ["100%", "96.3%", None, "99.6%", None]),
    ("AIME 2025", None, "no tools", ["87.0%", "80.7%", None, "94.6%", None]),
    ("AIME 2025", None, None, [None, None, "70.5%", None, "88.0%"]),
    ("GPQA Diamond", None, None, ["83.4%", "73.0%", "76.1%", "85.7%", "86.4%"]),
    ("MMMLU", None, None, ["89.1%", "83.0%", "86.5%", "89.4%", None]),
    ("MMMU", "validation", None, ["77.8%", "73.2%", "74.4%", "84.2%", "82.0%"]),
], note=IMG.format("h45_table.png"))
T("p45h", "table image", ["GPT-5-Codex"], [("SWE-bench Verified", None, None, ["74.5%"])],
  note=IMG.format("h45_table.png") + "; second value in the GPT-5 column")


def main():
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for r in ROWS:
            w.writerow({k: ("" if r.get(k) is None else r[k]) for k in COLUMNS})
    print(f"wrote {len(ROWS)} rows -> {OUT}")


if __name__ == "__main__":
    main()
