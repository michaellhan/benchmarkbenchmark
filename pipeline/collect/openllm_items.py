"""Item-level (per-question) results from the Open LLM Leaderboard v1 "details" datasets.

Writes data/items/openllm_v1/<benchmark_id>.parquet with columns model_raw, item_id, correct
for a curated set of official-lab models (2019-2024, 0.1B-180B) that appear in the v1 leaderboard.

Why v1 and not v2: every v2 details repo (open-llm-leaderboard/<org>__<model>-details) is gated (needs a
logged-in HF account that accepts terms); the v1 repos (open-llm-leaderboard-old/details_<org>__<model>) are
public. For each model and task the newest run's parquet is downloaded, reduced to (item_id, correct), and the
parquet is deleted again to stay inside the disk budget (file names + repo revision go to the manifest).

Run under heavy (pandas on ~60 MB HellaSwag parquets):
  heavy .venv/bin/python -I pipeline/collect/openllm_items.py
Resumable: models already present in data/raw/openllm/v1_details/manifest.jsonl are skipped.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import time
from collections import defaultdict

import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RAWD = os.path.join(ROOT, "data", "raw", "openllm", "v1_details")
OUT = os.path.join(ROOT, "data", "items", "openllm_v1")
MANIFEST = os.path.join(RAWD, "manifest.jsonl")

MODELS = [
    # 2019-2022 pre-LLaMA open models
    "gpt2", "gpt2-xl", "EleutherAI/gpt-neo-2.7B", "EleutherAI/gpt-j-6b", "EleutherAI/gpt-neox-20b",
    "EleutherAI/pythia-160m", "EleutherAI/pythia-1.4b", "EleutherAI/pythia-6.9b", "EleutherAI/pythia-12b",
    "facebook/opt-1.3b", "facebook/opt-13b", "facebook/opt-66b", "bigscience/bloom-7b1",
    # 2023
    "huggyllama/llama-7b", "huggyllama/llama-13b", "huggyllama/llama-30b", "huggyllama/llama-65b",
    "meta-llama/Llama-2-7b-hf", "meta-llama/Llama-2-13b-hf", "meta-llama/Llama-2-70b-hf",
    "meta-llama/Llama-2-7b-chat-hf", "meta-llama/Llama-2-13b-chat-hf", "meta-llama/Llama-2-70b-chat-hf",
    "tiiuae/falcon-7b", "tiiuae/falcon-40b", "tiiuae/falcon-180B", "tiiuae/falcon-7b-instruct",
    "mosaicml/mpt-7b", "mosaicml/mpt-30b", "mistralai/Mistral-7B-v0.1", "mistralai/Mistral-7B-Instruct-v0.1",
    "mistralai/Mistral-7B-Instruct-v0.2", "mistralai/Mixtral-8x7B-v0.1", "mistralai/Mixtral-8x7B-Instruct-v0.1",
    "Qwen/Qwen-7B", "Qwen/Qwen-14B", "Qwen/Qwen-72B", "01-ai/Yi-6B", "01-ai/Yi-34B",
    "deepseek-ai/deepseek-llm-7b-base", "deepseek-ai/deepseek-llm-67b-base", "microsoft/phi-1_5", "microsoft/phi-2",
    "HuggingFaceH4/zephyr-7b-beta", "lmsys/vicuna-7b-v1.5", "lmsys/vicuna-13b-v1.5", "upstage/SOLAR-10.7B-v1.0",
    "stabilityai/stablelm-3b-4e1t", "TinyLlama/TinyLlama-1.1B-intermediate-step-1431k-3T",
    "baichuan-inc/Baichuan2-7B-Base", "internlm/internlm2-7b", "allenai/OLMo-7B",
    # 2024
    "google/gemma-2b", "google/gemma-7b", "google/gemma-7b-it", "Qwen/Qwen1.5-0.5B", "Qwen/Qwen1.5-1.8B",
    "Qwen/Qwen1.5-4B", "Qwen/Qwen1.5-7B", "Qwen/Qwen1.5-14B", "Qwen/Qwen1.5-32B", "Qwen/Qwen1.5-72B",
    "Qwen/Qwen1.5-110B", "Qwen/Qwen1.5-7B-Chat", "meta-llama/Meta-Llama-3-8B", "meta-llama/Meta-Llama-3-8B-Instruct",
    "meta-llama/Meta-Llama-3-70B", "meta-llama/Meta-Llama-3-70B-Instruct", "microsoft/Phi-3-mini-4k-instruct",
    "microsoft/Phi-3-medium-4k-instruct", "CohereForAI/c4ai-command-r-v01", "mistralai/Mixtral-8x22B-v0.1",
    "01-ai/Yi-1.5-34B", "databricks/dbrx-base",
]

# benchmark_id -> regex on the task part of the details file name
TASKS = {
    "arc_challenge": r"harness\|arc:challenge\|25",
    "hellaswag": r"harness\|hellaswag\|10",
    "truthfulqa_mc2": r"harness\|truthfulqa:mc\|0",
    "winogrande": r"harness\|winogrande\|5",
    "gsm8k": r"harness\|gsm8k\|5",
    "mmlu": r"harness\|hendrycksTest-[a-z_]+\|5",
}
# metric inside the per-row "metrics" dict used for correct (matches the leaderboard's metric)
METRIC = {"arc_challenge": "acc_norm", "hellaswag": "acc_norm", "truthfulqa_mc2": "mc2", "winogrande": "acc",
          "gsm8k": "acc", "mmlu": "acc"}

FNAME = re.compile(r"^(?P<ts>[^/]+)/details_(?P<task>.+)_(?P<ts2>\d{4}-\d{2}-\d{2}T[\d\-\.:]+)\.parquet$")
V1_RESULTS = os.path.join(ROOT, "data", "raw", "openllm", "v1_results")
V1_CONTENTS = os.path.join(ROOT, "data", "raw", "openllm", "v1_contents", "data")
LB_COL = {"arc_challenge": "ARC", "hellaswag": "HellaSwag", "truthfulqa_mc2": "TruthfulQA",
          "winogrande": "Winogrande", "gsm8k": "GSM8K", "mmlu": "MMLU"}
PREC_RANK = {"float16": 0, "bfloat16": 0, "float32": 1, "8bit": 2, "4bit": 3, "GPTQ": 4}


def norm_ts(ts):
    return ts.replace(":", "-")


def run_dtypes(model):
    """{normalized timestamp: dtype} from the local copy of open-llm-leaderboard-old/results."""
    out = {}
    d = os.path.join(V1_RESULTS, model)
    if not os.path.isdir(d):
        return out
    for f in os.listdir(d):
        m = re.match(r"results_(.+)\.json$", f)
        if not m:
            continue
        try:
            with open(os.path.join(d, f)) as fh:
                j = json.load(fh)
            out[norm_ts(m.group(1))] = str((j.get("config_general") or {}).get("model_dtype") or "").replace(
                "torch.", "")
        except Exception:
            pass
    return out


def leaderboard_rows(model):
    """The model's v1 leaderboard rows, full precision first."""
    import glob
    df = pd.read_parquet(sorted(glob.glob(os.path.join(V1_CONTENTS, "*.parquet")))[0])
    r = df[df.fullname == model]
    if r.empty:
        return []
    r = r.assign(_rk=r.Precision.map(lambda x: PREC_RANK.get(str(x), 5))).sort_values("_rk")
    return [row for _, row in r.iterrows()]


def pick_runs(cands, dts, prec):
    picked = {}
    for key, lst in cands.items():
        mx = max(sz for _, sz, _ in lst)
        full = sorted((t for t in lst if t[1] >= 0.5 * mx), reverse=True)
        exact = [t for t in full if dts.get(norm_ts(t[0])) == prec]
        unknown = [t for t in full if norm_ts(t[0]) not in dts]
        if exact:
            picked[key] = exact[0]
        elif unknown:
            picked[key] = unknown[0]
    return picked


def repo_of(model):
    return "open-llm-leaderboard-old/details_" + model.replace("/", "__")


def item_key(task_name, row):
    """Stable id from the question text only: the gold field changed format between lighteval versions (an int
    in 2023 files, empty in 2024 files). Repeated questions get -2, -3 by row order, which is the dataset
    order in both formats."""
    ex = row.get("example")
    q = row.get("query")
    # July-2023 ARC files put the dataset id ("Mercury_SC_410971") in example and the text in query
    if (not isinstance(ex, str) or not re.search(r"\s", ex.strip())) and isinstance(q, str):
        ex = q
    if not isinstance(ex, str):
        ex = json.dumps(ex, default=str)
    return hashlib.sha1(ex.strip().encode("utf-8")).hexdigest()[:16]


def dedupe_manifest():
    if not os.path.exists(MANIFEST):
        return
    last = {}
    for line in open(MANIFEST):
        try:
            r = json.loads(line)
            last[r["model"]] = line if line.endswith("\n") else line + "\n"
        except Exception:
            pass
    with open(MANIFEST, "w") as f:
        f.writelines(last.values())


def done_models():
    s = set()
    if os.path.exists(MANIFEST):
        for line in open(MANIFEST):
            try:
                s.add(json.loads(line)["model"])
            except Exception:
                pass
    return s


def process_model(api, hf_hub_download, model):
    import pyarrow.parquet as pq
    repo = repo_of(model)
    try:
        info = api.dataset_info(repo, files_metadata=True)
        sizes = {s.rfilename: (s.size or 0) for s in info.siblings}
        sha = info.sha
    except Exception as e:
        return {"model": model, "status": f"no details repo ({type(e).__name__})"}
    cands = defaultdict(list)
    for f, size in sizes.items():
        m = FNAME.match(f)
        if not m:
            continue
        task = m.group("task")
        for bid, rx in TASKS.items():
            if re.fullmatch(rx, task):
                cands[(bid, task)].append((m.group("ts2"), size, f))
    # newest full-size run in the leaderboard row's precision (repos also hold 4bit/8bit re-runs and
    # 10-sample debug runs); runs whose dtype is unknown locally are a fallback, checked against the table below
    rows = leaderboard_rows(model)
    if not rows:
        return {"model": model, "status": "not in v1 leaderboard table"}
    dts = run_dtypes(model)
    # use the leaderboard row (precision) whose runs cover the most tasks; full precision wins ties
    best = None
    for lbr in rows:
        pk = pick_runs(cands, dts, str(lbr["Precision"]))
        if best is None or len(pk) > len(best[1]):
            best = (lbr, pk)
    lb, picked = best
    prec = str(lb["Precision"])
    out_rows = {b: [] for b in TASKS}
    used = []
    tmpdir = os.path.join(RAWD, "tmp", model.replace("/", "__"))
    for (bid, task), (ts, size, f) in sorted(picked.items()):
        for attempt in range(6):
            try:
                p = hf_hub_download(repo, f, repo_type="dataset", revision=sha, local_dir=tmpdir)
                break
            except Exception as e:
                if attempt == 5:
                    return {"model": model, "status": f"download failed {f}: {e}"[:300]}
                time.sleep(90)
        mname = METRIC[bid]
        have = set(pq.read_schema(p).names)
        cols = [c for c in ("example", "query", "metrics", mname) if c in have]
        df = pd.read_parquet(p, columns=cols)
        sub = task.split("hendrycksTest-")[1].split("|")[0] if bid == "mmlu" else ""
        seen = {}
        nrow = 0
        for row in df.to_dict("records"):
            if mname in row and row[mname] is not None:
                val = row[mname]
            else:
                met = row.get("metrics")
                if isinstance(met, str):
                    met = json.loads(met)
                if not isinstance(met, dict) or mname not in met:
                    continue
                val = met[mname]
            k = item_key(task, row)
            seen[k] = seen.get(k, 0) + 1
            if seen[k] > 1:
                k = f"{k}-{seen[k]}"
            iid = f"{sub}:{k}" if sub else k
            if isinstance(val, str):
                val = {"true": 1.0, "false": 0.0}.get(val.strip().lower(), val)
            out_rows[bid].append((model, iid, float(val)))
            nrow += 1
        used.append({"file": f, "rows": int(len(df)), "kept": nrow})
        del df
        os.remove(p)
    shutil.rmtree(tmpdir, ignore_errors=True)
    # verify against the leaderboard table; drop a task whose item mean does not reproduce it
    means = {}
    for bid, rows in out_rows.items():
        if rows:
            if bid == "mmlu":  # leaderboard MMLU = unweighted mean over subjects
                by = defaultdict(list)
                for _, iid, c in rows:
                    by[iid.split(":")[0]].append(c)
                means[bid] = round(sum(sum(v) / len(v) for v in by.values()) / len(by), 6) if len(by) == 57 else -1
            else:
                means[bid] = round(sum(c for _, _, c in rows) / len(rows), 6)
    check = {}
    for bid in list(out_rows):
        lbv = lb[LB_COL[bid]]
        if not out_rows[bid]:
            continue
        lbv = None if lbv is None or lbv != lbv else float(lbv) / 100
        ok = lbv is not None and abs(means[bid] - lbv) <= 0.002
        check[bid] = {"item_mean": means[bid], "leaderboard": lbv, "ok": ok}
        if not ok:
            out_rows[bid] = []
    for bid, rows in out_rows.items():
        if not rows:
            continue
        part = os.path.join(RAWD, "parts", bid)
        os.makedirs(part, exist_ok=True)
        pd.DataFrame(rows, columns=["model_raw", "item_id", "correct"]).to_parquet(
            os.path.join(part, model.replace("/", "__") + ".parquet"), index=False)
    return {"model": model, "status": "ok", "repo": repo, "revision": sha, "files": used,
            "precision": prec, "n_items": {b: len(r) for b, r in out_rows.items()}, "check": check}


def combine():
    os.makedirs(OUT, exist_ok=True)
    for bid in TASKS:
        part = os.path.join(RAWD, "parts", bid)
        if not os.path.isdir(part):
            continue
        dfs = [pd.read_parquet(os.path.join(part, f)) for f in sorted(os.listdir(part)) if f.endswith(".parquet")]
        if dfs:
            d = pd.concat(dfs, ignore_index=True)
            d.to_parquet(os.path.join(OUT, f"{bid}.parquet"), index=False)
            print(bid, len(d), d.model_raw.nunique(), "models", d.item_id.nunique(), "items")


def main():
    from huggingface_hub import HfApi, hf_hub_download
    os.makedirs(RAWD, exist_ok=True)
    api = HfApi()
    only = sys.argv[1:]
    done = done_models()
    for model in (only or MODELS):
        if model in done and not only:
            continue
        t = time.time()
        try:
            r = process_model(api, hf_hub_download, model)
        except Exception as e:  # keep going; the model is retried on the next run (not written to manifest)
            print(model, "ERROR", repr(e)[:300], flush=True)
            continue
        r["fetched_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        with open(MANIFEST, "a") as f:
            f.write(json.dumps(r) + "\n")
        print(model, r["status"], r.get("n_items"), f"{time.time() - t:.0f}s", flush=True)
    dedupe_manifest()
    combine()


if __name__ == "__main__":
    main()
