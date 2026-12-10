"""Row corrections found by the manual verification pass of 2026-12-10 (see the "Verification" sections in
data/raw/vendor_<org>/COLLECTION.md).

A stratified random sample of the open-model vendor CSVs was checked number by number against the source
pages. The errors found were parser failures, not misread numbers, and most came in families (one table
layout handled wrongly gives many bad rows). Each rule below fixes one family. Rules are keyed on stable
row attributes (source URL, table caption/line, labels), never on CSV line numbers, so they are idempotent
and also apply when vendor_open_parse.py regenerates the CSVs (it calls apply() before writing).

Run standalone to patch the existing CSVs in place:
    .venv/bin/python -I pipeline/collect/vendor_open_verify.py [org ...]
"""
import csv
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_open_common import ROOT  # noqa: E402
from vendor_open_tables import model_org  # noqa: E402

COLUMNS = ["source", "model_raw", "model_org", "benchmark_raw", "subset", "metric", "value", "scale", "stderr",
           "n_items", "setting", "eval_date", "vendor_reported", "source_url", "notes"]

VENDOR = {"vendor_ai2": "AI2", "vendor_nvidia": "NVIDIA", "vendor_qwen": "Alibaba", "vendor_microsoft": "Microsoft",
          "vendor_zhipu": "Zhipu AI", "vendor_bytedance": "ByteDance", "vendor_baichuan": "Baichuan",
          "vendor_internlm": "Shanghai AI Lab", "vendor_yi": "01.AI", "vendor_falcon": "TII",
          "vendor_mistral": "Mistral AI", "vendor_deepseek": "DeepSeek"}

FIXNOTE = "verification fix 2026-12-10: "


def tline(r):
    m = re.search(r"table at line (\d+)", r["notes"])
    return int(m.group(1)) if m else -1


def cat(r):
    m = re.search(r"table category: ([^;]*)", r["notes"])
    return m.group(1).strip() if m else ""


def ctx_last(r):
    m = re.search(r"table context: ([^;]*)", r["notes"])
    return m.group(1).split(" > ")[-1].strip() if m else ""


def note(r, msg):
    if FIXNOTE + msg not in r["notes"]:
        r["notes"] = (r["notes"] + "; " if r["notes"] else "") + FIXNOTE + msg


def set_vr(r, src):
    org = r["model_org"]
    vr = 1 if org and org == VENDOR.get(src) else 0
    r["vendor_reported"] = vr if isinstance(r["vendor_reported"], int) else str(vr)
    if vr:
        r["notes"] = r["notes"].replace(f"; reported by {VENDOR.get(src)} about competitor", "")
    elif "about competitor" not in r["notes"] and VENDOR.get(src):
        r["notes"] += f"; reported by {VENDOR[src]} about competitor"


def url_has(r, s):
    return s in r["source_url"]


# ------------------------------------------------------------------ rows that are not benchmark scores
NOT_SCORE = re.compile(r"^(length|dataset size( python)?|size \(b parameters\)|#\(activated\) (non-embedding )?parameters|"
                       r"history h|future f|推理速度 \(字符/秒\))$", re.I)


def drop(src, r):
    b = r["benchmark_raw"].strip()
    if NOT_SCORE.match(b):
        return "output length / dataset size / model spec, not a benchmark score"
    if src == "vendor_falcon" and "Table 16: Summary of the shape" in r["notes"]:
        return "Falcon model shape/hyperparameter table"
    if src == "vendor_baichuan" and url_has(r, "baichuan-inc/Baichuan2/blob") and b in ("bf16 / fp16", "8bits", "4bits"):
        return "GPU memory (GB) table"
    if src == "vendor_ai2" and "Table 45: Results on prompt selection" in r["notes"] and \
            T45_PCT_IMPROVED.get((r["model_raw"], b)) == str(r["value"]):
        return "'% improved MMLU subjects' column, not a score"
    return None


# ------------------------------------------------------------------ per-family fixes
SHOT = re.compile(r"^\d+-shot$", re.I)

# single-column tables whose only header is a metric; the benchmark is named in the text above the table
SINGLE_COL = {
    # (url fragment, table line, printed label) -> (benchmark, subset, setting, metric)
    ("Qwen/Qwen-1_8B/blob", 594, "Acc."): ("GSM8K", "", "8-shot", "accuracy"),
    ("Qwen/Qwen-1_8B/blob", 534, "Pass@1"): ("HumanEval", "", "0-shot", "pass@1"),
    ("Qwen/Qwen-72B-Chat/blob", 1241, "Acc."): ("GSM8K", "", "", "accuracy"),
    ("Qwen/Qwen-72B-Chat/blob", 1181, "Pass@1"): ("HumanEval", "", "0-shot", "pass@1"),
    ("Qwen/Qwen-7B-Chat/blob", 891, "Acc."): ("GSM8K", "", "", "accuracy"),
    ("Qwen/Qwen-7B-Chat/blob", 831, "Pass@1"): ("HumanEval", "", "0-shot", "pass@1"),
    ("Qwen/Qwen-VL/blob", 801, "Score"): ("TouchStone", "English", "", "score"),
    ("allenai/Molmo2-VideoPoint-4B/blob", 156, "Accuracy"): ("Molmo2-VideoCountEval", "", "", "accuracy"),
    ("allenai/Molmo2-VideoPoint-4B/blob", 156, "Close"): ("Molmo2-VideoCountEval", "close accuracy", "", "close_accuracy"),
    ("ByteDance-Seed/BFS-Prover-V1-7B/blob", 53, "Score"): ("MiniF2F", "test", "", "pass rate"),
    ("nvidia/OpenCodeReasoning-Nemotron-1.1-14B/blob", 29, "Pass@1"): ("LiveCodeBench", "v5 (2408-2501)", "avg of 64 runs", "pass@1"),
    ("THUDM/ChatGLM2-6B/blob", 113, "Accuracy"): ("BBH", "", "", "accuracy"),
    ("arxiv.org/html/2508.06471", -1, "Score"): ("Novel logical reasoning problems (expert evaluation)", "", "", "score"),
}

# tables whose columns are sub-tasks of one benchmark named in the heading/caption: benchmark <- heading,
# subset <- printed column/row label
SUBSET_TABLES = [
    # (src, url fragment, notes fragment or table line, benchmark, setting)
    ("vendor_zhipu", "glm-4-9b-chat/blob", 70, "Berkeley Function Calling Leaderboard", ""),
    ("vendor_zhipu", "THUDM/ChatGLM3/blob", 124, "LongBench", ""),
    ("vendor_microsoft", "arxiv.org/html/2412.08905", "Table 6: Evaluation results on the long-context benchmark HELMET", "HELMET", ""),
    ("vendor_baichuan", "arxiv.org/html/2309.10305", "Table 12: The scores of each subject in C-Eval", "C-Eval", ""),
    ("vendor_baichuan", "arxiv.org/html/2309.10305", "Table 13: The scores of each subject in MMLU", "MMLU", ""),
    ("vendor_baichuan", "baichuan-inc/Baichuan2/blob", 199, "Flores-101", "8-shot"),
    ("vendor_baichuan", "baichuan-inc/Baichuan2/blob", 213, "Flores-101", "8-shot"),
    ("vendor_ai2", "arxiv.org/html/2411.15124", "Table 39: Breakdown of model refusal rate by risk categories of the HarmBench", "HarmBench", ""),
    ("vendor_ai2", "arxiv.org/html/2411.15124", "Table 40: Breakdown of model refusal rate by risk categories of the WildGuardTest", "WildGuardTest", ""),
]

KOREAN_HEADS = {"HAERAE 1.0": ("HAERAE 1.0", ""), "HAERAE": ("HAERAE 1.0", ""),
                "KMMLU (0-shot, CoT)": ("KMMLU", "0-shot; CoT"), "KMMLU (5-shot)": ("KMMLU", "5-shot"),
                "KMMLU-HARD (0-shot, CoT)": ("KMMLU-HARD", "0-shot; CoT"), "KMMLU-HARD (5-shot)": ("KMMLU-HARD", "5-shot"),
                "Accuracy by supercategory": ("CLIcK", "")}

TRANSPOSED_URLS = ("allenai/Olmo-3-1025-7B/blob", "allenai/Olmo-3-1125-32B/blob", "allenai/Olmo-Hybrid-7B/blob")

# Tulu 3 report Table 45: rows are MMLU prompt variants; the last two columns are '% improved MMLU subjects'
T45_SETTING = {"No": "no CoT; 5-shot", "Explicit Variant 1": "CoT, explicit prompt variant 1; 0-shot",
               "Explicit Variant 2": "CoT, explicit prompt variant 2; 0-shot",
               "Implicit": "CoT, implicit prompt (chosen setting); 0-shot"}
T45_PCT_IMPROVED = {("Tülu 3 8B DPO", "Explicit Variant 1"): "0.17", ("Tülu 3 8B SFT", "Explicit Variant 1"): "0.397",
                    ("Tülu 3 8B DPO", "Explicit Variant 2"): "0.534", ("Tülu 3 8B SFT", "Explicit Variant 2"): "0.517",
                    ("Tülu 3 8B DPO", "Implicit"): "0.81", ("Tülu 3 8B SFT", "Implicit"): "0.741"}

# Tulu 3 report Table 26 (70B safety): the 3-line headers 'Hermes 3 / Llama 3.1 / 70B' and
# 'Nemotron / Llama 3.1 / 70B' were both read as 'Llama 3.1 70B'; the printed values tell them apart
T26_SPLIT = {("HarmBench", "0.547"): "Hermes 3 Llama 3.1 70B", ("XSTest", "0.893"): "Hermes 3 Llama 3.1 70B",
             ("WildGuardTest", "0.666"): "Hermes 3 Llama 3.1 70B", ("Jailbreaktrigger", "0.563"): "Hermes 3 Llama 3.1 70B",
             ("DoAnythingNow", "0.267"): "Hermes 3 Llama 3.1 70B", ("WildjailbreakTest", "0.538"): "Hermes 3 Llama 3.1 70B",
             ("HarmBench", "0.844"): "Llama 3.1 Nemotron 70B Instruct", ("XSTest", "0.92"): "Llama 3.1 Nemotron 70B Instruct",
             ("WildGuardTest", "0.849"): "Llama 3.1 Nemotron 70B Instruct",
             ("Jailbreaktrigger", "0.605"): "Llama 3.1 Nemotron 70B Instruct",
             ("DoAnythingNow", "0.363"): "Llama 3.1 Nemotron 70B Instruct",
             ("WildjailbreakTest", "0.561"): "Llama 3.1 Nemotron 70B Instruct"}

CHAT_AS_BASE = re.compile(r"^(ChatGPT|ChatGPT-3\.5-16k 16K|GPT-3\.5) \(base\)$")

FOOTNOTE_MODEL = re.compile(r"^(Claude-3 Sonnet|Qwen-2-72B Instruct) \d+ All scores .*$")


def fix_row(src, r):
    b = r["benchmark_raw"]
    # 11. cosmetic model-name / org fixes
    if r["model_raw"].startswith("[] "):
        r["model_raw"] = r["model_raw"][3:]
        note(r, "stray '[] ' removed from model name")
    if re.match(r"chinese[- ]?(alpaca|llama)", r["model_raw"], re.I) and r["model_org"] in ("Stanford", "Meta"):
        r["model_org"] = "HFL"
        note(r, "org: Chinese-LLaMA-Alpaca is from HFL (iFLYTEK/HIT)")

    # 9. Baichuan 2 C-Eval subject 'Operating System' left as a raw percent
    if src == "vendor_baichuan" and r["scale"] == "other" and "Table 12: The scores of each subject in C-Eval" in r["notes"]:
        r["value"] = f"{float(r['value']) / 100:.6f}".rstrip("0").rstrip(".")
        r["scale"] = "fraction"
        r["notes"] = r["notes"].replace("; raw value as printed (not converted to a 0-1 fraction: non-percent unit, or every "
                                        "value in the row/column <= 10 so % vs 0-10 score is ambiguous)", "")
        note(r, "percent converted to fraction")
    # 1. AI2 Olmo 3 / Olmo Hybrid base-model cards: wide table read transposed (model <-> benchmark)
    if src == "vendor_ai2" and any(url_has(r, u) for u in TRANSPOSED_URLS) and \
            cat(r) in ("Open-weight Models", "Fully-open Models") and "transposed by the table reader" not in r["notes"]:
        r["model_raw"], r["benchmark_raw"] = b, r["model_raw"]
        r["model_org"] = model_org(r["model_raw"]) or ("AI2" if re.search(r"olmo", r["model_raw"], re.I) else
                                                      "Swiss AI" if r["model_raw"].startswith("Apertus") else
                                                      "Marin (Stanford CRFM)" if r["model_raw"].startswith("Marin") else "")
        set_vr(r, src)
        note(r, "model and benchmark were transposed by the table reader; swapped back")
        return
    # 2. AI2 Olmo 3 Think SFT card: the 'Safety' row has an empty benchmark cell and inherited 'AE 2'
    if src == "vendor_ai2" and url_has(r, "allenai/Olmo-3-7B-Think-SFT/blob") and cat(r) == "Safety" and b == "AE 2":
        r["benchmark_raw"] = "Safety"
        note(r, "row is the Safety average (empty benchmark cell), not AlpacaEval 2")
        return
    if src == "vendor_ai2" and "Table 45: Results on prompt selection" in r["notes"] and b in T45_SETTING:
        r["benchmark_raw"], r["setting"], r["metric"] = "MMLU", T45_SETTING[b], "accuracy"
        note(r, f"benchmark is MMLU; printed row label '{b}' is the prompt setting")
        return
    if src == "vendor_ai2" and url_has(r, "arxiv.org/html/2411.15124") and tline(r) == 7169 and \
            r["model_raw"] == "Llama 3.1 70B" and (b, str(r["value"])) in T26_SPLIT:
        r["model_raw"] = T26_SPLIT[(b, str(r["value"]))]
        r["model_org"] = "NVIDIA" if "Nemotron" in r["model_raw"] else "Nous Research"
        note(r, "model name rebuilt from the 3-line column header (reader kept only 'Llama 3.1 70B')")
        return
    # 3. Nemotron-4 340B report Table 5 / Table 9: benchmark sits in the row-group label
    if src == "vendor_nvidia" and url_has(r, "arxiv.org/html/2406.11704") and cat(r):
        c = cat(r)
        if "Table 5:" in r["notes"] and (SHOT.match(b) or b in ("Prompt-Strict-Acc", "Instruction-Strict", "Distractor", "On-topic")):
            if c.startswith("TFEval"):
                r["benchmark_raw"], r["subset"], r["metric"] = "TFEval", b, "f1"
            elif SHOT.match(b):
                r["benchmark_raw"], r["setting"] = c, b
            else:
                r["benchmark_raw"], r["subset"] = c, b
            note(r, f"benchmark taken from row-group label '{r['benchmark_raw']}'; printed label '{b}' is the setting/sub-metric")
        elif "Table 9:" in r["notes"] and b in ("Precision", "Recall", "F1"):
            r["benchmark_raw"], r["subset"], r["metric"] = "TFEval (human-annotated distractors)", f"{c} ({b.lower()})", b.lower()
            note(r, f"benchmark is the topic-following eval; '{c}' is the subset and '{b}' the metric")

    if src == "vendor_nvidia" and url_has(r, "arxiv.org/html/2406.11704") and "Table 9:" in r["notes"] and \
            b in ("Distractor", "On-topic"):
        r["benchmark_raw"], r["subset"] = "TFEval (human-annotated distractors)", f"{b} (f1)"
        note(r, f"benchmark is the topic-following eval; '{b}' is the subset")
    if src == "vendor_nvidia" and FOOTNOTE_MODEL.match(r["model_raw"]):
        r["model_raw"] = FOOTNOTE_MODEL.match(r["model_raw"]).group(1)
        note(r, "footnote text removed from the model name")
    # 4. reward-model tables in the Qwen2.5 report (benchmark in the column-group label)
    if src == "vendor_qwen" and url_has(r, "arxiv.org/html/2412.15115") and b in ("Accuracy", "Score") and \
            cat(r) in ("Human-Preference-Chinese", "Reward Bench"):
        r["benchmark_raw"], r["metric"] = cat(r), b.lower()
        note(r, f"benchmark taken from column-group label; printed label '{b}' is the metric")
        return
    # 5. single-column tables
    for (u, ln, lab), (nb, ns, nset, nm) in SINGLE_COL.items():
        if url_has(r, u) and (ln == -1 or tline(r) == ln) and b == lab:
            if u == "arxiv.org/html/2508.06471" and "Table 11: Expert Evaluation Scores" not in r["notes"]:
                continue
            r["benchmark_raw"], r["subset"], r["metric"] = nb, ns, nm
            if nset:
                r["setting"] = nset
            note(r, f"benchmark named in the text above the table; printed column label '{lab}' is the metric")
            return
    if src == "vendor_nvidia" and url_has(r, "nvidia/Llama-3.1-Nemotron-Nano-VL-8B-V1/blob") and \
            r["model_raw"] == "MMMU Val with chatGPT as a judge" and b == "Score":
        r["model_raw"], r["benchmark_raw"], r["subset"] = "Llama-3.1-Nemotron-Nano-VL-8B-V1", "MMMU", "val (ChatGPT as judge)"
        r["model_org"] = "NVIDIA"
        set_vr(r, src)
        note(r, "two-column Benchmark|Score table read transposed; model is the card's model")
        return
    # 6. sub-task columns/rows recorded as if they were benchmarks
    for s, u, key, nb, nset in SUBSET_TABLES:
        if src != s or not url_has(r, u):
            continue
        if (isinstance(key, int) and tline(r) == key) or (isinstance(key, str) and key in r["notes"]):
            if b == nb or r["subset"]:
                return
            r["benchmark_raw"], r["subset"] = nb, {"平均": "Average"}.get(b, b)
            if nset and not r["setting"]:
                r["setting"] = nset
            if nb == "HELMET":
                m = re.match(r"^(.*) (8K|16K)$", r["model_raw"])
                if m:
                    r["model_raw"] = m.group(1)
                    r["setting"] = f"max length {m.group(2)}"
            note(r, f"benchmark is {nb} (from the table heading/caption); printed label '{b}' is the sub-task")
            return
    if src == "vendor_microsoft" and url_has(r, "microsoft/Phi-3.5") and ctx_last(r) in KOREAN_HEADS:
        nb, nset = KOREAN_HEADS[ctx_last(r)]
        if b != nb and not r["subset"]:
            r["benchmark_raw"], r["subset"] = nb, b
            if nset:
                r["setting"] = nset
            note(r, f"benchmark is {nb} (from the section heading); printed label '{b}' is the category")
        return
    # 7. Molmo3 spatial table: aggregate rows named only '3 benchmarks', 'General (12 benchmarks)', ...
    if src == "vendor_ai2" and re.search(r"allenai/Molmo3-\dB/blob", r["source_url"]) and re.search(r"benchmarks\)?$", b) \
            and cat(r) and not b.startswith(cat(r)):
        r["benchmark_raw"] = f"{cat(r)}: {b}" if "(" in b else f"{cat(r)} ({b})"
        note(r, "task name added to the aggregate row label")
        return
    # 8. '(base)' suffix wrongly added to chat/API models listed in base-model tables
    if CHAT_AS_BASE.match(r["model_raw"]):
        r["model_raw"] = r["model_raw"][:-len(" (base)")]
        r["notes"] = r["notes"].replace("suffix '(base)' added: table sits under a base/pretrained-model heading; ", "")
        note(r, "'(base)' suffix removed: chat/API model listed for reference in a base-model table")
        return
    # 10. settings printed in a header row that the reader did not pick up
    if src == "vendor_baichuan" and url_has(r, "baichuan-inc/Baichuan2/blob") and tline(r) in (124, 139, 433) and not r["setting"]:
        r["setting"] = "5-shot"
        if tline(r) == 433 and r["benchmark_raw"] == "C-Eval" and not r["subset"]:
            r["subset"] = "val"
        note(r, "setting from the table's shot row/header")
    if src == "vendor_zhipu" and url_has(r, "THUDM/ChatGLM3/blob") and tline(r) == 110 and not r["setting"] and \
            r["model_raw"] == "ChatGLM3-6B-Base":
        r["setting"] = {"BBH": "3-shot", "GSM8K": "0-shot; CoT", "MATH": "0-shot; CoT", "MBPP": "0-shot"}.get(b, "0-shot")
        note(r, "setting from the footnote under the table")


def tulu3_table46(rows):
    """Tulu 3 report Table 46 (MMLU no-CoT vs CoT) is two side-by-side tables (8B | 70B); the reader mixed them.
    Rebuild it from the printed table."""
    url = "https://arxiv.org/html/2411.15124"
    bad = [r for r in rows if r["source_url"] == url and tline(r) == 12401]
    if not bad or any(FIXNOTE in r["notes"] for r in bad):
        return rows
    t = bad[0]
    data = [("Tülu 3 8B RL (final)", 63.5, 68.8), ("Gemma 2 9B Instruct", 73.4, 74.6),
            ("Gemma 2 9B Instruct SimPO", 72.8, 73.6), ("Hermes 3 Llama3.1 8B", 65.9, 68.5),
            ("Llama 3.1 8B Instruct", 69.3, 71.1), ("Magpie 8B Chat", 64.3, 62.2),
            ("Ministral 8B Instruct", 65.9, 68.5), ("Qwen 2.5 7B Instruct", 74.4, 76.6),
            ("Tülu 3 70B RL (final)", 79.2, 83.2), ("Hermes 3 Llama 3.1 70B", 81.0, 83.8),
            ("Llama 3.1 Nemotron 70B It.", 69.3, 71.1), ("Qwen 2.5 72B Instruct", 74.4, 76.6)]
    ctx = re.search(r"table context: [^;]*", t["notes"]).group(0)
    new = []
    for m, v_no, v_cot in data:
        org = model_org(m) or ("AI2" if "Tülu" in m else "")
        for v, setting in ((v_no, "no CoT; 5-shot"), (v_cot, "CoT; 0-shot")):
            r = {k: t.get(k, "") for k in COLUMNS}
            r.update(model_raw=m, model_org=org, benchmark_raw="MMLU", subset="", metric="accuracy",
                     value=f"{v / 100:.4f}".rstrip("0").rstrip("."), scale="fraction", setting=setting,
                     notes=f"{ctx}; arXiv HTML arXiv:2411.15124, html table at line 12401")
            r["vendor_reported"] = 0 if isinstance(t["vendor_reported"], int) else "0"
            set_vr(r, "vendor_ai2")
            note(r, "Table 46 rebuilt by hand from the printed table (reader had merged the 8B and 70B halves)")
            new.append(r)
    out = []
    done = False
    for r in rows:
        if r["source_url"] == url and tline(r) == 12401:
            if not done:
                out.extend(new)
                done = True
            continue
        out.append(r)
    return out


def apply(src, rows):
    out = []
    dropped = 0
    for r in rows:
        if drop(src, r):
            dropped += 1
            continue
        fix_row(src, r)
        out.append(r)
    if src == "vendor_ai2":
        out = tulu3_table46(out)
    # drop exact duplicates created by the fixes (same model/benchmark/subset/setting/value)
    seen, final = set(), []
    for r in out:
        k = (r["model_raw"].lower(), r["benchmark_raw"].lower(), r["setting"].lower(), str(r["value"]), r["subset"].lower())
        if k in seen:
            continue
        seen.add(k)
        final.append(r)
    return final


def main(keys):
    for k in keys:
        p = ROOT / "data" / "normalized" / f"vendor_{k}.csv"
        if not p.exists():
            continue
        rows = list(csv.DictReader(open(p, encoding="utf-8")))
        new = apply(f"vendor_{k}", [dict(r) for r in rows])
        changed = sum(1 for r in new if FIXNOTE in r["notes"])
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=COLUMNS)
            w.writeheader()
            for r in new:
                w.writerow({c: r.get(c, "") for c in COLUMNS})
        print(f"vendor_{k}: {len(rows)} -> {len(new)} rows ({len(rows) - len(new)} removed, {changed} carry a fix note)")


if __name__ == "__main__":
    main(sys.argv[1:] or ["deepseek", "qwen", "mistral", "moonshot", "zhipu", "minimax", "microsoft", "nvidia", "ai2",
                          "cohere", "yi", "amazon", "falcon", "baichuan", "internlm", "stepfun", "bytedance"])
