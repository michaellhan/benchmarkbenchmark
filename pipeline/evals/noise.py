"""Measure evaluation noise beyond binomial item sampling: repeated runs and prompt-template variation.

    .venv/bin/python pipeline/evals/noise.py run      # spends money (hard cap BUDGET_USD); resumable
    .venv/bin/python pipeline/evals/noise.py analyze  # writes data/clean/noise.json

Key: ~/.config/benchmarkbenchmark/openrouter_key (one line). Never committed, never logged.
Design: 5 benchmarks x ~250 items x N cheap models x (3 runs of template A + 2 runs of template B),
default sampling temperature. Results append to data/evals/runs.jsonl, so a rerun resumes.
"""
from __future__ import annotations

import json
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests

ROOT = Path(__file__).resolve().parents[2]
KEY = Path.home() / ".config" / "benchmarkbenchmark" / "openrouter_key"
OUT = ROOT / "data" / "evals"
RUNS = OUT / "runs.jsonl"
BUDGET_USD = 40.0
CANDIDATE_MODELS = [
    "meta-llama/llama-3.1-8b-instruct", "mistralai/mistral-small-3.2-24b-instruct", "qwen/qwen-2.5-7b-instruct",
    "google/gemma-3-12b-it", "openai/gpt-4o-mini", "qwen/qwen3-8b", "google/gemini-2.0-flash-lite-001",
    "meta-llama/llama-3.3-70b-instruct", "deepseek/deepseek-chat-v3-0324", "microsoft/phi-4",
]
N_MODELS = 6
MAX_PRICE_PER_M = 1.0  # skip models costing more than this per million tokens (prompt or completion)
PLAN = [("A", 0), ("A", 1), ("A", 2), ("B", 0), ("B", 1)]
SEED = 20261210

TEMPLATES = {
    "mc": {
        "A": "Answer the following multiple choice question. Reply with only the letter of the correct answer.\n\n{q}\n\n{opts}\n\nAnswer:",
        "B": "Question: {q}\nOptions:\n{opts}\nWhich option is correct? Respond with a single letter.",
    },
    "math": {
        "A": "Solve the following problem. Think step by step, then give the final answer on the last line as 'Answer: <number>'.\n\n{q}",
        "B": "{q}\n\nShow your reasoning briefly. End with a line of the form 'Answer: <final answer>'.",
    },
}


def load_items():
    from datasets import load_dataset
    rng = random.Random(SEED)
    items = []
    g = load_dataset("openai/gsm8k", "main", split="test")
    for i in rng.sample(range(len(g)), 250):
        a = g[i]["answer"].split("####")[-1].strip().replace(",", "")
        items.append({"bench": "gsm8k", "id": f"gsm8k/{i}", "kind": "math", "q": g[i]["question"], "gold": a})
    m = load_dataset("HuggingFaceH4/MATH-500", split="test")
    for i in rng.sample(range(len(m)), 200):
        items.append({"bench": "math_500", "id": f"math500/{i}", "kind": "math", "q": m[i]["problem"], "gold": m[i]["answer"]})
    mm = load_dataset("cais/mmlu", "all", split="test")
    for i in rng.sample(range(len(mm)), 300):
        r = mm[i]
        items.append({"bench": "mmlu", "id": f"mmlu/{i}", "kind": "mc", "q": r["question"], "choices": r["choices"], "gold": "ABCD"[r["answer"]]})
    ar = load_dataset("allenai/ai2_arc", "ARC-Challenge", split="test")
    for i in rng.sample(range(len(ar)), 300):
        r = ar[i]
        labels = r["choices"]["label"]
        letters = "ABCDE"[: len(labels)]
        gold = letters[labels.index(r["answerKey"])]
        items.append({"bench": "arc_challenge", "id": f"arc/{i}", "kind": "mc", "q": r["question"], "choices": r["choices"]["text"], "gold": gold})
    hs = load_dataset("Rowan/hellaswag", split="validation")
    for i in rng.sample(range(len(hs)), 300):
        r = hs[i]
        items.append({"bench": "hellaswag", "id": f"hellaswag/{i}", "kind": "mc", "q": "Which ending best completes the passage?\n" + r["ctx"],
                      "choices": r["endings"], "gold": "ABCD"[int(r["label"])]})
    return items


def prompt(it, tpl):
    t = TEMPLATES[it["kind"]][tpl]
    if it["kind"] == "mc":
        opts = "\n".join(f"{'ABCDE'[k]}. {c}" for k, c in enumerate(it["choices"]))
        return t.format(q=it["q"], opts=opts)
    return t.format(q=it["q"])


def norm_num(s):
    s = str(s).strip().strip("$").replace(",", "").replace("\\!", "")
    s = re.sub(r"\\(text|mathrm)\{([^}]*)\}", r"\2", s)
    s = s.replace("\\boxed{", "").rstrip("}").strip().rstrip(".")
    try:
        f = float(s)
        return str(int(f)) if f == int(f) else str(round(f, 6))
    except ValueError:
        return re.sub(r"\s+", "", s)


def grade(it, text):
    if text is None:
        return None
    if it["kind"] == "mc":
        m = re.search(r"\b([A-E])\b", text.strip()[:40]) or re.search(r"\b([A-E])\b", text)
        return int(bool(m) and m.group(1) == it["gold"])
    m = re.findall(r"Answer:\s*(.+)", text)
    ans = m[-1] if m else (re.findall(r"\\boxed\{([^{}]+)\}", text) or [""])[-1]
    return int(norm_num(ans) == norm_num(it["gold"]))


def choose_models(key):
    r = requests.get("https://openrouter.ai/api/v1/models", timeout=30).json()["data"]
    avail = {m["id"]: m for m in r}
    out = []
    for mid in CANDIDATE_MODELS:
        m = avail.get(mid)
        if not m:
            continue
        p = m.get("pricing", {})
        if max(float(p.get("prompt", 1)), float(p.get("completion", 1))) * 1e6 > MAX_PRICE_PER_M:
            continue
        out.append(mid)
        if len(out) >= N_MODELS:
            break
    return out


def run():
    if not KEY.exists():
        print("no key file; skipping"); return 2
    key = KEY.read_text().strip()
    OUT.mkdir(parents=True, exist_ok=True)
    items = load_items()
    models = choose_models(key)
    print("models:", models, "items:", len(items))
    done = set()
    spent = 0.0
    if RUNS.exists():
        for line in RUNS.open():
            r = json.loads(line)
            done.add((r["model"], r["id"], r["tpl"], r["rep"]))
            spent += r.get("cost") or 0
    lock = threading.Lock()
    state = {"spent": spent, "stop": False}
    jobs = [(m, it, tpl, rep) for m in models for (tpl, rep) in PLAN for it in items if (m, it["id"], tpl, rep) not in done]
    print(f"{len(jobs)} calls to make, ${spent:.2f} spent so far")
    sess = requests.Session()

    def call(job):
        m, it, tpl, rep = job
        if state["stop"]:
            return
        body = {"model": m, "messages": [{"role": "user", "content": prompt(it, tpl)}],
                "max_tokens": 16 if it["kind"] == "mc" else 900, "usage": {"include": True}}
        for attempt in range(4):
            try:
                r = sess.post("https://openrouter.ai/api/v1/chat/completions", json=body, timeout=120,
                              headers={"Authorization": f"Bearer {key}", "X-Title": "BenchmarkBenchmark noise study"})
                if r.status_code == 429 or r.status_code >= 500:
                    time.sleep(2 ** attempt * 3); continue
                j = r.json()
                text = j["choices"][0]["message"].get("content") if "choices" in j else None
                cost = float((j.get("usage") or {}).get("cost") or 0)
                rec = {"model": m, "bench": it["bench"], "id": it["id"], "tpl": tpl, "rep": rep, "correct": grade(it, text),
                       "cost": cost, "err": None if text is not None else str(j.get("error"))[:200]}
                with lock:
                    state["spent"] += cost
                    with RUNS.open("a") as f:
                        f.write(json.dumps(rec) + "\n")
                    if state["spent"] > BUDGET_USD:
                        state["stop"] = True
                return
            except Exception as e:  # network hiccup
                time.sleep(2 ** attempt * 3)
                err = str(e)[:200]
        with lock, RUNS.open("a") as f:
            f.write(json.dumps({"model": m, "bench": it["bench"], "id": it["id"], "tpl": tpl, "rep": rep, "correct": None, "cost": 0, "err": "failed"}) + "\n")

    with ThreadPoolExecutor(8) as ex:
        for k, _ in enumerate(ex.map(call, jobs)):
            if k % 500 == 0:
                print(f"{k}/{len(jobs)} ${state['spent']:.2f}", flush=True)
    print(f"done; total spent ${state['spent']:.2f}{' (budget stop)' if state['stop'] else ''}")
    return 0


def analyze():
    """Variance components per (model, benchmark): item sampling (binomial), run-to-run, template.
    inflation = sqrt((var_items + var_run + var_template) / var_items) for the benchmark mean."""
    import pandas as pd
    d = pd.DataFrame([json.loads(l) for l in RUNS.open()])
    d = d.dropna(subset=["correct"])
    rows = []
    for (m, b), g in d.groupby(["model", "bench"]):
        W = g.pivot_table(index="id", columns=["tpl", "rep"], values="correct", aggfunc="mean").dropna()
        if len(W) < 50 or W.shape[1] < 4:
            continue
        n = len(W)
        A = W.xs("A", axis=1, level=0) if "A" in W.columns.get_level_values(0) else None
        Bt = W.xs("B", axis=1, level=0) if "B" in W.columns.get_level_values(0) else None
        p = W.values.mean()
        var_items = p * (1 - p) / n
        run_means = A.mean(0).values
        var_run = float(np.var(run_means, ddof=1)) if len(run_means) > 1 else 0.0
        # template effect on the mean, net of run noise
        var_tpl = 0.0
        if Bt is not None and Bt.shape[1] >= 1:
            diff = float(A.values.mean() - Bt.values.mean())
            var_tpl = max(diff ** 2 / 4 - var_run * (1 / A.shape[1] + 1 / Bt.shape[1]) / 4, 0.0)
        # per-item consistency across the template-A runs
        flips = float(((A.max(1) - A.min(1)) > 0).mean())
        rows.append({"model": m, "bench": b, "n_items": n, "acc": float(p), "sd_items": var_items ** .5, "sd_run": var_run ** .5,
                     "sd_template": var_tpl ** .5, "inflation": float(np.sqrt((var_items + var_run + var_tpl) / var_items)),
                     "item_flip_rate": flips, "template_gap": float(A.values.mean() - Bt.values.mean()) if Bt is not None else None})
    res = pd.DataFrame(rows)
    out = {"per_cell": res.to_dict("records"), "median_inflation": float(res["inflation"].median()) if len(res) else None,
           "median_inflation_by_bench": res.groupby("bench")["inflation"].median().to_dict() if len(res) else {},
           "median_item_flip_rate": float(res["item_flip_rate"].median()) if len(res) else None,
           "models": sorted(d["model"].unique()), "calls": int(len(d)), "cost_usd": float(d["cost"].sum())}
    (ROOT / "data" / "clean").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "clean" / "noise.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "per_cell"}, indent=1))


if __name__ == "__main__":
    sys.exit(run() if sys.argv[1:] == ["run"] else analyze())
