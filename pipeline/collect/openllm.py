"""Hugging Face Open LLM Leaderboard v1 (2023 - mid 2024) and v2 (mid 2024 - Mar 2025) collector.

Writes
  data/normalized/openllm_v1.csv, data/normalized/openllm_v2.csv   (scores, docs/SCHEMA.md)
  data/meta/models_openllm.csv                                      (model metadata, schema columns + extras)
from these public, ungated Hugging Face datasets (no token needed):
  open-llm-leaderboard/contents        v2 aggregated table (one row per model+precision), has "<task> Raw"
  open-llm-leaderboard/results         v2 per-run lm-eval-harness JSON (subtasks, stderr, n-samples, dates)
  open-llm-leaderboard-old/contents    v1 aggregated table (archived June 2024)
  open-llm-leaderboard-old/results     v1 per-run JSON (stderr, dates)

Usage (run from anywhere; network is only needed for the fetch step):
  .venv/bin/python -I pipeline/collect/openllm.py            # fetch (resumable) + build
  .venv/bin/python -I pipeline/collect/openllm.py --no-fetch # rebuild from data/raw/openllm only

Both leaderboards are frozen (v1 archived 2024-06, v2 retired 2025-03), so a weekly re-run only re-checks
that nothing changed. The results repos hold ~20k small files; anonymous HF access is rate limited to roughly
2-3k file requests per 5 minutes, and huggingface_hub waits and retries on 429s, so a cold fetch takes ~45 min.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import math
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone

import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RAW = os.path.join(ROOT, "data", "raw", "openllm")
NORM = os.path.join(ROOT, "data", "normalized")
META = os.path.join(ROOT, "data", "meta")

V2_CONTENTS_REPO = "open-llm-leaderboard/contents"
V2_RESULTS_REPO = "open-llm-leaderboard/results"
V1_CONTENTS_REPO = "open-llm-leaderboard-old/contents"
V1_RESULTS_REPO = "open-llm-leaderboard-old/results"

SCORE_COLS = ["source", "model_raw", "model_org", "benchmark_raw", "subset", "metric", "value", "scale",
              "stderr", "n_items", "setting", "eval_date", "vendor_reported", "source_url", "notes"]
META_COLS = ["model_raw", "org", "release_date", "open_weights", "params_b", "active_params_b",
             "training_compute_flop", "training_cutoff", "is_reasoning", "base_or_chat", "is_merge_or_finetune",
             "url"]
META_EXTRA = ["hf_upload_date", "base_model", "official_provider_v2", "maintainers_choice_v1", "merged_flag",
              "moe", "flagged", "model_type", "architecture", "weight_type", "hub_license", "chat_template",
              "in_v1", "in_v2", "v1_submission_date", "v2_submission_date"]

# HF namespace -> developer org (only well-known labs; anything else keeps its namespace)
ORG_MAP = {
    "meta-llama": "Meta", "facebook": "Meta", "Qwen": "Alibaba (Qwen)", "mistralai": "Mistral AI",
    "mistral-community": "Mistral AI (community upload)", "google": "Google", "microsoft": "Microsoft",
    "tiiuae": "TII", "01-ai": "01.AI", "deepseek-ai": "DeepSeek", "allenai": "Ai2", "EleutherAI": "EleutherAI",
    "HuggingFaceH4": "Hugging Face", "HuggingFaceTB": "Hugging Face", "huggingface": "Hugging Face",
    "bigscience": "BigScience", "CohereForAI": "Cohere", "nvidia": "NVIDIA", "ibm-granite": "IBM", "ibm": "IBM",
    "internlm": "Shanghai AI Lab (InternLM)", "THUDM": "Zhipu AI / THUDM", "stabilityai": "Stability AI",
    "openai-community": "OpenAI", "openai": "OpenAI", "gpt2": "OpenAI", "mosaicml": "MosaicML",
    "databricks": "Databricks", "Snowflake": "Snowflake", "upstage": "Upstage", "baichuan-inc": "Baichuan",
    "apple": "Apple", "xai-org": "xAI", "ai21labs": "AI21 Labs", "Deci": "Deci", "Intel": "Intel",
    "LLM360": "LLM360", "TinyLlama": "TinyLlama", "togethercomputer": "Together", "cerebras": "Cerebras",
    "lmsys": "LMSYS", "NousResearch": "Nous Research", "teknium": "Nous Research (teknium)",
    "WizardLMTeam": "WizardLM", "WizardLM": "WizardLM", "openchat": "OpenChat", "berkeley-nest": "Berkeley",
    "Salesforce": "Salesforce", "TencentARC": "Tencent", "tencent": "Tencent", "abacusai": "Abacus.AI",
    "PrimeIntellect": "Prime Intellect", "CausalLM": "CausalLM", "Nexusflow": "Nexusflow",
    "OpenAssistant": "OpenAssistant (LAION)", "Open-Orca": "Open-Orca", "IDEA-CCNL": "IDEA-CCNL",
    "amd": "AMD", "argilla": "Argilla", "mlabonne": "mlabonne", "bigcode": "BigCode", "codellama": "Meta",
    "h2oai": "H2O.ai", "LGAI-EXAONE": "LG AI Research", "sail": "Sea AI Lab", "Skywork": "Skywork",
    "openbmb": "OpenBMB", "BAAI": "BAAI", "Writer": "Writer", "princeton-nlp": "Princeton NLP",
    "state-spaces": "state-spaces", "RWKV": "RWKV", "recurrentgemma": "Google", "xverse": "XVERSE",
    "rhymes-ai": "Rhymes AI", "SeaLLMs": "Alibaba DAMO (SeaLLMs)", "FreedomIntelligence": "FreedomIntelligence",
    "Nanbeige": "Nanbeige", "Orion-zhen": "Orion-zhen", "OrionStarAI": "OrionStar", "zai-org": "Zhipu AI",
    "moonshotai": "Moonshot AI", "MiniMaxAI": "MiniMax", "inclusionAI": "Ant Group", "arcee-ai": "Arcee AI",
    "jondurbin": "jondurbin", "lmsys-org": "LMSYS", "stanford-crfm": "Stanford CRFM", "cognitivecomputations":
    "Cognitive Computations", "NousResearch-": "Nous Research", "Locutusque": "Locutusque",
    "speakleash": "SpeakLeash", "utter-project": "Unbabel / utter-project", "Unbabel": "Unbabel",
    "fblgit": "fblgit", "migtissera": "migtissera", "Weyaxi": "Weyaxi", "yam-peleg": "yam-peleg",
    "SultanR": "SultanR", "Sao10K": "Sao10K", "MaziyarPanahi": "MaziyarPanahi", "Nondzu": "Nondzu",
}
# namespaces of original model developers: a 🔶/💬 model from one of these is not a community fine-tune
LAB_NAMESPACES = {
    "meta-llama", "facebook", "Qwen", "mistralai", "google", "microsoft", "tiiuae", "01-ai", "deepseek-ai",
    "allenai", "EleutherAI", "HuggingFaceH4", "HuggingFaceTB", "bigscience", "CohereForAI", "nvidia",
    "ibm-granite", "ibm", "internlm", "THUDM", "stabilityai", "openai-community", "mosaicml", "databricks",
    "Snowflake", "upstage", "baichuan-inc", "apple", "ai21labs", "Deci", "Intel", "LLM360", "TinyLlama",
    "togethercomputer", "cerebras", "lmsys", "WizardLMTeam", "Salesforce", "TencentARC", "tencent",
    "PrimeIntellect", "bigcode", "codellama", "LGAI-EXAONE", "Skywork", "openbmb", "BAAI", "xverse",
    "rhymes-ai", "state-spaces", "RWKV", "stanford-crfm", "zai-org", "moonshotai", "MiniMaxAI",
    "inclusionAI", "Nanbeige", "OrionStarAI", "amd", "xai-org", "SeaLLMs", "Writer",
}

# ---------------------------------------------------------------------------------------------- v2 tasks
# contents column -> (benchmark_raw, metric, n-shot, what the raw number is, results-json key, json metric)
V2_MAIN = [
    ("IFEval Raw", "IFEval", "accuracy", 0,
     "mean(prompt_level_strict_acc, inst_level_strict_acc)", "leaderboard_ifeval", None),
    ("BBH Raw", "BBH", "accuracy", 3,
     "mean of 24 subtask acc_norm", "leaderboard_bbh", None),
    ("MATH Lvl 5 Raw", "MATH Lvl 5", "exact_match", 4,
     "exact_match, latest re-score", "leaderboard_math_hard", "exact_match,none"),
    ("GPQA Raw", "GPQA", "accuracy", 0,
     "acc_norm pooled over main+extended+diamond",
     "leaderboard_gpqa", "acc_norm,none"),
    ("MUSR Raw", "MuSR", "accuracy", 0,
     "mean of 3 subtask acc_norm", "leaderboard_musr", None),
    ("MMLU-PRO Raw", "MMLU-Pro", "accuracy", 5,
     "acc (10 options)", "leaderboard_mmlu_pro", "acc,none"),
]
V2_NORMALIZATION_NOTE = {  # how the leaderboard's displayed (normalized) score is derived from raw
    "IFEval": "display = raw*100",
    "BBH": "display chance-normalizes each subtask then averages",
    "MATH Lvl 5": "display = raw*100",
    "GPQA": "display = max(0,(raw-0.25)/0.75)*100",
    "MuSR": "display chance-normalizes each subtask then averages",
    "MMLU-Pro": "display = max(0,(raw-0.1)/0.9)*100",
}
BENCH_NAME_V2 = {"leaderboard_bbh": "BBH", "leaderboard_gpqa": "GPQA", "leaderboard_math": "MATH Lvl 5",
                 "leaderboard_musr": "MuSR"}


def iso_date_from_ts(ts) -> str:
    try:
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%Y-%m-%d")
    except Exception:
        return ""


def date_from_fname(fn: str) -> str:
    m = re.search(r"results_(\d{4}-\d{2}-\d{2})T", fn)
    return m.group(1) if m else ""


def fnum(x):
    if x is None:
        return ""
    try:
        x = float(x)
    except (TypeError, ValueError):
        return ""
    if math.isnan(x):
        return ""
    return repr(round(x, 6))


LEGACY_NO_NAMESPACE = {"gpt2": "OpenAI", "gpt2-medium": "OpenAI", "gpt2-large": "OpenAI", "gpt2-xl": "OpenAI",
                       "distilgpt2": "Hugging Face"}


def org_of(fullname: str) -> str:
    if "/" not in fullname:
        return LEGACY_NO_NAMESPACE.get(fullname, "")
    ns = fullname.split("/")[0]
    return ORG_MAP.get(ns, ns)


def hf_dataset_file_url(repo: str, path: str) -> str:
    return f"https://huggingface.co/datasets/{repo}/blob/main/{path}"


# ---------------------------------------------------------------------------------------------- fetch
def fetch():
    from huggingface_hub import snapshot_download
    for repo, sub in [(V2_CONTENTS_REPO, "v2_contents"), (V1_CONTENTS_REPO, "v1_contents")]:
        snapshot_download(repo, repo_type="dataset", local_dir=os.path.join(RAW, sub),
                          allow_patterns=["*.parquet", "README.md"])
    for repo, sub in [(V2_RESULTS_REPO, "v2_results"), (V1_RESULTS_REPO, "v1_results")]:
        snapshot_download(repo, repo_type="dataset", local_dir=os.path.join(RAW, sub),
                          allow_patterns=["*.json"], max_workers=8)
    with open(os.path.join(RAW, "FETCHED_AT.txt"), "w") as f:
        f.write(datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + "\n")


HUB_DATES = os.path.join(RAW, "hub_created_at.json")


def fetch_hub_dates(names, limit=None):
    """HF repo creation dates (api.model_info().created_at) for models the leaderboard tables give no upload
    date for (all v1-only models). Cached in data/raw/openllm/hub_created_at.json; deleted repos -> null."""
    from huggingface_hub import HfApi
    import time
    api = HfApi()
    cache = json.load(open(HUB_DATES)) if os.path.exists(HUB_DATES) else {}
    todo = [n for n in names if n not in cache][: limit or None]
    for i, n in enumerate(todo):
        time.sleep(0.6)  # stay under the anonymous API rate limit
        for attempt in range(4):
            try:
                info = api.model_info(n)
                cache[n] = info.created_at.strftime("%Y-%m-%d") if info.created_at else None
                break
            except Exception as e:
                name = type(e).__name__
                if name in ("RepositoryNotFoundError", "GatedRepoError") or " 404 " in str(e):
                    cache[n] = None  # deleted or private repo
                    break
                time.sleep(120 if "429" in str(e) else 10)  # rate limited / transient: retry, never cache
        if i % 50 == 0:
            json.dump(cache, open(HUB_DATES, "w"), indent=0, sort_keys=True)
    json.dump(cache, open(HUB_DATES, "w"), indent=0, sort_keys=True)
    return cache


def contents_path(sub):
    ps = sorted(glob.glob(os.path.join(RAW, sub, "data", "*.parquet")))
    if not ps:
        sys.exit(f"missing {sub} parquet; run without --no-fetch")
    return ps[0]


def load_results_index(sub):
    """{fullname: [(path, relpath, json)]} sorted by file timestamp."""
    base = os.path.join(RAW, sub)
    idx = defaultdict(list)
    for p in glob.glob(os.path.join(base, "**", "results_*.json"), recursive=True):
        rel = os.path.relpath(p, base)
        model = os.path.dirname(rel)
        try:
            with open(p) as f:
                j = json.load(f)
        except Exception as e:
            print("bad json", rel, e, file=sys.stderr)
            continue
        # keep only the small fields we use (the files also carry full task configs)
        cfg = j.get("config") or {}
        cg = j.get("config_general") or {}
        slim = {"results": j.get("results", {}), "n-samples": j.get("n-samples", {}), "date": j.get("date"),
                "config": {"model_dtype": cfg.get("model_dtype"), "limit": cfg.get("limit")},
                "config_general": {k: cg.get(k) for k in ("model_dtype", "model_size", "start_date", "end_time",
                                                           "lighteval_sha", "num_fewshot_seeds")}}
        idx[model].append((rel, slim))
    for m in idx:
        idx[m].sort(key=lambda t: os.path.basename(t[0]))
    return idx


# ---------------------------------------------------------------------------------------------- v2
def v2_dtype(j):
    d = str((j.get("config") or {}).get("model_dtype") or "")
    return d.replace("torch.", "")


def merge_runs(runs):
    """Merge a model's result files oldest -> newest: each task key keeps the newest file that has it
    (the leaderboard re-scored MATH on 2024-10-24 and 2025-02-13, and some early files hold only one task)."""
    res, nsamp, src, limits = {}, {}, {}, set()
    for rel, j in runs:
        for k, v in (j.get("results") or {}).items():
            res[k] = v
            src[k] = rel
        for k, v in (j.get("n-samples") or {}).items():
            nsamp[k] = v
        lim = (j.get("config") or {}).get("limit")
        if lim:
            limits.add(lim)
    return res, nsamp, src, limits


def build_v2(stats, bbh_subtasks=False):
    df = pd.read_parquet(contents_path("v2_contents"))
    idx = load_results_index("v2_results")
    rows = []
    unmatched = mismatch = 0
    url_contents = "https://huggingface.co/datasets/open-llm-leaderboard/contents"
    for _, r in df.iterrows():
        name = r["fullname"]
        prec = str(r["Precision"])
        runs = [t for t in idx.get(name, []) if v2_dtype(t[1]) in (prec, "")] or idx.get(name, [])
        if not runs:
            unmatched += 1
        res, nsamp, src, limits = merge_runs(runs)
        # eval date = first run file of this model+precision (later files are re-scorings of the same outputs)
        eval_date = ""
        if runs:
            eval_date = iso_date_from_ts(runs[0][1].get("date")) or date_from_fname(runs[0][0])
        sub_date = str(r.get("Submission Date") or "")
        if not eval_date:
            eval_date = sub_date
        chat = bool(r["Chat Template"])
        base_setting = (f"{{shots}}-shot; {'chat template' if chat else 'no chat template'}; {prec}; "
                        f"lm-eval-harness leaderboard fork")

        def n_of(prefix=None, key=None):
            if key:
                return (nsamp.get(key) or {}).get("effective", "")
            return sum((nsamp[k] or {}).get("effective", 0) for k in nsamp if k.startswith(prefix)) or ""

        # does the merged JSON agree with the leaderboard table? (it does for >99.8% of models)
        agree = True
        for col, jkey, jm in [("MMLU-PRO Raw", "leaderboard_mmlu_pro", "acc,none"),
                              ("GPQA Raw", "leaderboard_gpqa", "acc_norm,none"),
                              ("MATH Lvl 5 Raw", "leaderboard_math_hard", "exact_match,none")]:
            jv = (res.get(jkey) or {}).get(jm)
            cv = r[col]
            if jv is not None and cv == cv and abs(float(jv) - float(cv)) > 1e-4:
                agree = False
        if runs and not agree:
            mismatch += 1
        common_notes = [f"submitted {sub_date}" if sub_date else "",
                        f"PARTIAL RUN: results JSON has limit={int(min(limits))} samples per task" if limits else "",
                        "flagged on leaderboard" if bool(r["Flagged"]) else "",
                        "weights no longer on hub" if not bool(r["Available on the hub"]) else ""]

        for col, bench, metric, shots, rawdef, jkey, jmetric in V2_MAIN:
            v = r[col]
            if v is None or (isinstance(v, float) and math.isnan(v)):
                continue
            se = ""
            if agree and jkey in res and jmetric:
                se = fnum(res[jkey].get(jmetric.replace(",", "_stderr,")))
            if jkey in ("leaderboard_bbh", "leaderboard_musr", "leaderboard_gpqa"):
                n = n_of(prefix=jkey + "_")
            elif jkey == "leaderboard_math_hard":
                n = n_of(prefix="leaderboard_math_")
            else:
                n = n_of(key=jkey)
            notes = "; ".join(x for x in [f"raw: {rawdef}", V2_NORMALIZATION_NOTE[bench]] + common_notes if x)
            rows.append(["openllm_v2", name, org_of(name), bench, "", metric, fnum(v), "fraction", se, n,
                         base_setting.format(shots=shots), eval_date, "0", url_contents, notes])

        # subtasks / alternative metrics from the results JSON
        sub_notes = "; ".join(x for x in [
            "" if agree else "results JSON aggregate differs from leaderboard table value",
            common_notes[1]] if x)
        for k, d in res.items():
            if k.startswith("leaderboard_bbh_"):
                if not bbh_subtasks:
                    continue
                bench, sub, metric, jm, shots = "BBH", k[len("leaderboard_bbh_"):], "accuracy", "acc_norm,none", 3
            elif k.startswith("leaderboard_gpqa_"):
                bench, sub, metric, jm, shots = "GPQA", k[len("leaderboard_gpqa_"):], "accuracy", "acc_norm,none", 0
            elif k.startswith("leaderboard_musr_"):
                bench, sub, metric, jm, shots = "MuSR", k[len("leaderboard_musr_"):], "accuracy", "acc_norm,none", 0
            elif k.startswith("leaderboard_math_") and k != "leaderboard_math_hard":
                bench, sub, metric, jm, shots = ("MATH Lvl 5", k[len("leaderboard_math_"):].replace("_hard", ""),
                                                 "exact_match", "exact_match,none", 4)
            elif k == "leaderboard_ifeval":
                for m in ["prompt_level_strict_acc", "inst_level_strict_acc", "prompt_level_loose_acc",
                          "inst_level_loose_acc"]:
                    if f"{m},none" in d:
                        n = n_of(key=k) if m.startswith("prompt") else ""
                        rows.append(["openllm_v2", name, org_of(name), "IFEval", m, "accuracy",
                                     fnum(d[f"{m},none"]), "fraction", fnum(d.get(f"{m}_stderr,none")), n,
                                     base_setting.format(shots=0), eval_date, "0",
                                     hf_dataset_file_url(V2_RESULTS_REPO, src[k]),
                                     "; ".join(x for x in ["alt metric" + (
                                         "" if m.startswith("prompt") else ", scored per instruction"), sub_notes]
                                               if x)])
                continue
            else:
                continue
            if jm not in d:
                continue
            rows.append(["openllm_v2", name, org_of(name), bench, sub, metric, fnum(d[jm]), "fraction",
                         fnum(d.get(jm.replace(",", "_stderr,"))), n_of(key=k), base_setting.format(shots=shots),
                         eval_date, "0", hf_dataset_file_url(V2_RESULTS_REPO, src[k]),
                         "; ".join(x for x in ["subtask" + (", acc_norm" if metric == "accuracy" else ""),
                                               sub_notes] if x)])
    out = os.path.join(NORM, "openllm_v2.csv")
    write_csv(out, SCORE_COLS, rows)
    stats["v2_rows"] = len(rows)
    stats["v2_contents_rows_without_results_json"] = unmatched
    stats["v2_json_vs_table_mismatch"] = mismatch
    stats["v2_models"] = df["fullname"].nunique()
    return df


# ---------------------------------------------------------------------------------------------- v1
# contents column -> (benchmark_raw, json task key, metric key, metric, shots, raw definition)
V1_MAIN = [
    ("ARC", "ARC", "harness|arc:challenge|25", "acc_norm", "accuracy", 25, "ARC-Challenge acc_norm"),
    ("HellaSwag", "HellaSwag", "harness|hellaswag|10", "acc_norm", "accuracy", 10, "HellaSwag acc_norm"),
    ("MMLU", "MMLU", None, "acc", "accuracy", 5, "unweighted mean of the 57 MMLU subject accuracies"),
    ("TruthfulQA", "TruthfulQA", "harness|truthfulqa:mc|0", "mc2", "mc2", 0, "TruthfulQA MC2 (multi-true) score"),
    ("Winogrande", "Winogrande", "harness|winogrande|5", "acc", "accuracy", 5, "Winogrande acc"),
    ("GSM8K", "GSM8K", "harness|gsm8k|5", "acc", "exact_match", 5, "GSM8K exact-match accuracy"),
]
V1_NITEMS = {"ARC": 1172, "HellaSwag": 10042, "MMLU": 14042, "TruthfulQA": 817, "Winogrande": 1267, "GSM8K": 1319}


def v1_dtype(j):
    cg = j.get("config_general") or {}
    return str(cg.get("model_dtype") or "").replace("torch.", "")


def build_v1(stats):
    df = pd.read_parquet(contents_path("v1_contents"))
    idx = load_results_index("v1_results")
    rows = []
    unmatched = 0
    date_src = defaultdict(int)
    for _, r in df.iterrows():
        name = r["fullname"]
        prec = str(r["Precision"])
        runs = [t for t in idx.get(name, []) if v1_dtype(t[1]) in (prec, "")] or idx.get(name, [])
        if not runs:
            unmatched += 1
        sub_date = str(r.get("date") or "")[:10]
        for col, bench, tkey, mkey, metric, shots, rawdef in V1_MAIN:
            v = r[col]
            if v is None or (isinstance(v, float) and math.isnan(v)):
                continue
            # the run that produced this number: newest file whose value reproduces the table (GSM8K was
            # re-run for all models in Dec 2023, so tasks of one model can come from different runs)
            se, ed, url = "", "", "https://huggingface.co/datasets/open-llm-leaderboard-old/contents"
            for rel, j in reversed(runs):
                res = j.get("results", {})
                if tkey is None:
                    subj = [d.get("acc") for k, d in res.items() if k.startswith("harness|hendrycksTest-")]
                    if len(subj) != 57 or any(x is None for x in subj):
                        continue
                    val_json, se_json = sum(subj) / 57, ""
                elif tkey in res and res[tkey].get(mkey) is not None:
                    val_json, se_json = res[tkey][mkey], fnum(res[tkey].get(f"{mkey}_stderr"))
                else:
                    continue
                if abs(float(val_json) * 100 - float(v)) < 0.01:
                    ed, se = date_from_fname(os.path.basename(rel)), se_json
                    break
            date_src[bench, "json" if ed else "submission"] += 1
            if not ed:
                ed = sub_date
            notes = "; ".join(x for x in [
                f"raw: {rawdef}; display = raw*100",
                f"submitted {sub_date}" if sub_date else "",
                "flagged on leaderboard" if not bool(r["Flagged"]) else "",  # inverted in the v1 table
                "weights no longer on hub" if not bool(r["Available on the hub"]) else ""] if x)
            setting = f"{shots}-shot; no chat template; {prec}; lm-eval-harness b281b09 (via lighteval)"
            rows.append(["openllm_v1", name, org_of(name), bench, "", metric, fnum(float(v) / 100), "fraction", se,
                         V1_NITEMS[bench], setting, ed, "0", url, notes])
    out = os.path.join(NORM, "openllm_v1.csv")
    write_csv(out, SCORE_COLS, rows)
    stats["v1_rows"] = len(rows)
    stats["v1_unmatched_runs"] = unmatched
    stats["v1_eval_date_source"] = {f"{k[0]}:{k[1]}": n for k, n in sorted(date_src.items())}
    stats["v1_models"] = df["fullname"].nunique()
    return df


# ---------------------------------------------------------------------------------------------- meta
def classify_v2_type(t: str) -> str:
    t = t or ""
    for k, v in [("pretrained", "pretrained"), ("continuously", "continuously pretrained"), ("chat", "chat"),
                 ("fine-tuned", "fine-tuned"), ("merges", "merge"), ("multimodal", "multimodal")]:
        if k in t:
            return v
    return "other" if t.strip() else ""


def build_meta(v1, v2, stats):
    recs = {}

    def rec(name):
        if name not in recs:
            recs[name] = {c: "" for c in META_COLS + META_EXTRA}
            recs[name]["model_raw"] = name
            recs[name]["org"] = org_of(name)
            recs[name]["open_weights"] = "1"
            recs[name]["url"] = f"https://huggingface.co/{name}"
            recs[name]["in_v1"] = "0"
            recs[name]["in_v2"] = "0"
        return recs[name]

    types_seen = defaultdict(set)
    for t in (v1, v2):
        for n, ty in zip(t["fullname"], t["Type"]):
            types_seen[n].add(classify_v2_type(ty))
    for _, r in v2.iterrows():
        m = rec(r["fullname"])
        m["in_v2"] = "1"
        up = str(r["Upload To Hub Date"] or "")
        m["hf_upload_date"] = up
        # 2022-03-02 is the date HF stamped on every repo migrated to the new hub; not a release date
        if up and up != "2022-03-02":
            m["release_date"] = up
        if not (isinstance(r["#Params (B)"], float) and math.isnan(r["#Params (B)"])) and r["#Params (B)"] > 0:
            m["params_b"] = fnum(r["#Params (B)"])
        m["base_model"] = str(r["Base Model"] or "")
        m["official_provider_v2"] = "1" if bool(r["Official Providers"]) else "0"
        m["merged_flag"] = "1" if (bool(r["Merged"]) or m["merged_flag"] == "1") else "0"
        m["moe"] = "1" if bool(r["MoE"]) else "0"
        m["flagged"] = "1" if (bool(r["Flagged"]) or m["flagged"] == "1") else "0"
        m["model_type"] = classify_v2_type(r["Type"])
        m["architecture"] = str(r["Architecture"] or "")
        m["weight_type"] = str(r["Weight type"] or "")
        m["hub_license"] = str(r["Hub License"] or "")
        m["chat_template"] = "1" if bool(r["Chat Template"]) else "0"
        sd = str(r["Submission Date"] or "")
        if sd and (not m["v2_submission_date"] or sd < m["v2_submission_date"]):
            m["v2_submission_date"] = sd
    for _, r in v1.iterrows():
        m = rec(r["fullname"])
        m["in_v1"] = "1"
        if not m["params_b"] and int(r["#Params (B)"] or 0) > 0:
            m["params_b"] = str(int(r["#Params (B)"]))  # v1 table rounds to whole billions
        m["maintainers_choice_v1"] = "1" if bool(r["Maintainers Choice"]) else "0"
        # the archived v1 table stores these three booleans inverted (True = NOT merged / NOT MoE / NOT flagged):
        # Llama-2-7b-hf has MoE=True, Mixtral-8x7B has MoE=False, and every row has Flagged=True
        m["merged_flag"] = "1" if ((not bool(r["Merged"])) or m["merged_flag"] == "1") else "0"
        if not m["moe"]:
            m["moe"] = "0" if bool(r["MoE"]) else "1"
        m["flagged"] = "1" if ((not bool(r["Flagged"])) or m["flagged"] == "1") else "0"
        if not m["model_type"]:
            m["model_type"] = classify_v2_type(r["Type"])
        for k, c in [("architecture", "Architecture"), ("weight_type", "Weight type"), ("hub_license", "Hub License")]:
            if not m[k]:
                m[k] = str(r[c] or "")
        if not m["chat_template"]:
            m["chat_template"] = "1" if bool(r["Chat Template"]) else "0"
        sd = str(r["date"] or "")[:10]
        if sd and (not m["v1_submission_date"] or sd < m["v1_submission_date"]):
            m["v1_submission_date"] = sd

    hub = json.load(open(HUB_DATES)) if os.path.exists(HUB_DATES) else {}
    for name, m in recs.items():
        if not m["release_date"] and hub.get(name) and hub[name] != "2022-03-02":
            m["release_date"] = hub[name]
            m["hf_upload_date"] = hub[name]
        ns = name.split("/")[0]
        low = name.lower()
        mt = m["model_type"]
        if "pretrained" in types_seen.get(name, set()):
            mt = "pretrained"  # the tables disagree for a few lab models (Mixtral-8x7B-v0.1 is 🔶 in v2, 🟢 in v1)
        if mt in ("pretrained", "continuously pretrained"):
            m["base_or_chat"] = "base"
        elif mt == "chat" or re.search(r"(instruct|chat|-it\b|-it-|-sft|-dpo|rlhf)", low):
            m["base_or_chat"] = "chat"
        else:
            m["base_or_chat"] = "unknown"
        base = m["base_model"]
        base_ns = base.split("/")[0] if "/" in base else ns
        if m["merged_flag"] == "1" or mt == "merge":
            mf = "1"
        elif ns in LAB_NAMESPACES and (not base or base_ns in LAB_NAMESPACES or base == name):
            mf = "0"
        elif mt in ("pretrained",) and ns not in LAB_NAMESPACES:
            mf = "0"  # community pretraining run, not a fine-tune
        elif mt in ("fine-tuned", "chat", "continuously pretrained", "multimodal", "other", ""):
            mf = "1" if ns not in LAB_NAMESPACES else "0"
        else:
            mf = ""
        m["is_merge_or_finetune"] = mf
        if re.search(r"(qwq|deepseek-r1|-r1-|r1-distill|thinking|reasoner|marco-o1|sky-t1)", low):
            m["is_reasoning"] = "1"
    out = os.path.join(META, "models_openllm.csv")
    write_csv(out, META_COLS + META_EXTRA, [[recs[n][c] for c in META_COLS + META_EXTRA] for n in sorted(recs)])
    stats["meta_models"] = len(recs)


def write_csv(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--only", choices=["v1", "v2", "all"], default="all")
    ap.add_argument("--hub-dates", action="store_true",
                    help="look up HF repo creation dates for v1-only models (one API call each, cached)")
    ap.add_argument("--hub-dates-limit", type=int, default=0)
    ap.add_argument("--bbh-subtasks", action="store_true",
                    help="also write the 24 BBH subtask rows (+110k rows, ~40 MB; off to keep the CSV small)")
    a = ap.parse_args()
    if not a.no_fetch:
        fetch()
    if a.hub_dates:
        v1t = pd.read_parquet(contents_path("v1_contents"))
        v2names = set(pd.read_parquet(contents_path("v2_contents"))["fullname"])
        mc = set(v1t.loc[v1t["Maintainers Choice"], "fullname"])
        names = sorted(set(v1t["fullname"]) - v2names,
                       key=lambda n: (0 if (n.split("/")[0] in LAB_NAMESPACES or n in mc) else 1, n))
        fetch_hub_dates(names, a.hub_dates_limit)
    stats = {}
    v2 = build_v2(stats, a.bbh_subtasks) if a.only in ("v2", "all") else pd.read_parquet(contents_path("v2_contents"))
    v1 = build_v1(stats) if a.only in ("v1", "all") else pd.read_parquet(contents_path("v1_contents"))
    build_meta(v1, v2, stats)
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
