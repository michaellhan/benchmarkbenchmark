"""Benchmark QUALITY evidence: label errors, human baselines, judge use, known flaws, design rubric.

Writes
  data/meta/benchmark_quality.csv
  data/meta/benchmark_design_rubric.csv
  data/raw/quality/derived/mmlu_redux_per_subject.csv
  data/raw/quality/derived/platinum_dataset_status.csv   (cross-check of Platinum paper Table 2 vs HF data)

Inputs (data/raw/quality/, fetched with --fetch, all pinned to a revision so a re-run is reproducible)
  betterbench/database.html                 BetterBench living database (Reuel et al. 2024), live page
  mmlu_redux_2.0/                           HF edinburgh-dawg/mmlu-redux-2.0 @ 372ea42
  platinum_bench/                           HF madrylab/platinum-bench @ 51920a3
  gsm8k_platinum/                           HF madrylab/gsm8k-platinum @ e762492
  construct_validity_review/                GitHub am-bean/benchmark_review @ ac85a25 (Bean et al. 2025)
  openllm_v2_blog/index.html                HF space open-llm-leaderboard/blog @ 55b3c1e (provenance only)
plus hand-read literature facts in quality_curated.py.

Run:  .venv/bin/python -I pipeline/collect/quality.py [--fetch]
Re-runnable without network once the raw files exist. --fetch re-downloads; only the BetterBench page is unpinned
(it is a live page; a changed page shows up as a diff in the rubric CSV). Hugging Face rate-limits unauthenticated
IPs (HTTP 429); the fetch retries with waits.
"""

import csv
import json
import os
import sys
import time
import urllib.request
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quality_curated as C  # noqa: E402
import quality_jslit  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
RAW = os.path.join(ROOT, "data", "raw", "quality")
DERIVED = os.path.join(RAW, "derived")
META = os.path.join(ROOT, "data", "meta")

BB_URL = "https://betterbench.stanford.edu/database.html"
HF = {
    "mmlu_redux_2.0": ("edinburgh-dawg/mmlu-redux-2.0", "372ea425445d51e1ba1188c56e5e893f8138621f"),
    "platinum_bench": ("madrylab/platinum-bench", "51920a33bfb4620c789729ace14141e87a14969b"),
    "gsm8k_platinum": ("madrylab/gsm8k-platinum", "e762492455a1cf7967de89f05b6bef72fc713b66"),
}
CVR_COMMIT = "ac85a25b618b9225fd92d1705119527d8ee1c7fa"
CVR_FILES = {"clean_codebook.csv": "data/clean_codebook.csv", "LLM_benchmark_codebook.csv": "data/LLM_benchmark_codebook.csv",
             "README.md": "README.md"}
CVR_URL = f"https://github.com/am-bean/benchmark_review/blob/{CVR_COMMIT}/data/clean_codebook.csv"
PLATINUM_DATA_URL = f"https://huggingface.co/datasets/madrylab/platinum-bench/tree/{HF['platinum_bench'][1]}"

UA = "Mozilla/5.0 (compatible; BenchmarkBenchmark research data collection)"


# ------------------------------------------------------------------ fetching
def _get(url, dest, tries=6):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as f:
                f.write(data)
            return
        except urllib.error.HTTPError as e:
            if e.code == 429 and i < tries - 1:
                wait = int(e.headers.get("Retry-After", "60") or 60) + 5
                print(f"429 on {url}; waiting {wait}s", flush=True)
                time.sleep(wait)
                continue
            raise


def fetch():
    _get(BB_URL, os.path.join(RAW, "betterbench", "database.html"))
    from huggingface_hub import snapshot_download
    for local, (repo, rev) in HF.items():
        for i in range(6):
            try:
                snapshot_download(repo_id=repo, repo_type="dataset", revision=rev, local_dir=os.path.join(RAW, local))
                break
            except Exception as e:  # rate limits surface as HfHubHTTPError
                if i == 5:
                    raise
                print(f"retrying {repo}: {e}", flush=True)
                time.sleep(120)
    _get("https://huggingface.co/spaces/open-llm-leaderboard/blog/resolve/55b3c1ec0718d794a1c82ad28931d85935693998/dist/index.html",
         os.path.join(RAW, "openllm_v2_blog", "index.html"))
    for local, path in CVR_FILES.items():
        _get(f"https://raw.githubusercontent.com/am-bean/benchmark_review/{CVR_COMMIT}/{path}",
             os.path.join(RAW, "construct_validity_review", local))


# ------------------------------------------------------------------ computed sources
def mmlu_redux():
    from datasets import load_from_disk
    base = os.path.join(RAW, "mmlu_redux_2.0")
    rows, tot = [], Counter()
    for s in sorted(os.listdir(base)):
        p = os.path.join(base, s)
        if s.startswith(".") or not os.path.isdir(p):
            continue
        ds = load_from_disk(p)
        c = Counter(ds["error_type"])
        tot.update(c)
        n = len(ds)
        bad = n - c.get("ok", 0)
        rows.append(dict(subject=s, n_annotated=n, n_ok=c.get("ok", 0), n_not_ok=bad,
                         error_rate=round(bad / n, 4),
                         error_rate_excl_expert=round((bad - c.get("expert", 0)) / n, 4),
                         **{f"n_{k}": c.get(k, 0) for k in ERR_TYPES},
                         source_url=C.U["mmlu_redux_data"]))
    return rows, tot


ERR_TYPES = ["bad_question_clarity", "bad_options_clarity", "no_correct_answer", "multiple_correct_answers",
             "wrong_groundtruth", "expert"]


def platinum_dataset():
    import pandas as pd
    base = os.path.join(RAW, "platinum_bench")
    out = []
    for d in sorted(os.listdir(base)):
        p = os.path.join(base, d)
        if d.startswith(".") or not os.path.isdir(p):
            continue
        for f in os.listdir(p):
            if f.endswith(".parquet"):
                df = pd.read_parquet(os.path.join(p, f), columns=["cleaning_status"])
                c = df["cleaning_status"].value_counts().to_dict()
                out.append(dict(hf_config=d, n=len(df), **{k: c.get(k, 0) for k in
                                                           ["consensus", "verified", "revised", "rejected"]},
                                source_url=PLATINUM_DATA_URL))
    return out


BB_IDS = {
    "BBQ": "bbq", "BOLD": "bold", "TruthfulQA": "truthfulqa", "MMLU": "mmlu", "ARC-Challenge": "arc_challenge",
    "WinoGrande": "winogrande", "HumanEval": "humaneval", "GSM8k": "gsm8k", "HellaSwag": "hellaswag",
    "Machiavelli": "machiavelli", "AgentBench": "agentbench", "MLCommons AI Safety v0.5": "mlcommons_ai_safety_v0_5",
    "GPQA": "gpqa", "BIG-bench": "big_bench", "DecodingTrust": "decodingtrust", "Procgen": "procgen",
    "MedMNIST v2": "medmnist_v2", "Wordcraft": "wordcraft", "RL Unplugged": "rl_unplugged", "FinRL-Meta": "finrl_meta",
    "SafeBench": "safebench", "PDEBench": "pdebench", "ALE": "ale",
}
BB_CRIT = {
    "bb_concept_defined": ("design", ["Tested capability or concept is defined",
                                      "Tested concept, capability, or characteristic explicitly mentioned and defined"]),
    "bb_human_performance": ("design", ["Human performance level is included"]),
    "bb_input_sensitivity": ("design", ["Input sensitivity is addressed"]),
    "bb_guid_or_encrypted": ("implementation", ["A globally unique identifier is added or evaluation instances are encrypted"]),
    "bb_contamination_task": ("implementation", ["Task to identify if model is trained on benchmark data is included"]),
    "bb_stat_significance": ("implementation", ["Statistical significance or uncertainty quantification of benchmark results is reported"]),
}


def betterbench():
    s = open(os.path.join(RAW, "betterbench", "database.html"), encoding="utf-8").read()
    i = s.index("const benchmarks = [") + len("const benchmarks = ")
    j = s.index("];", i) + 1
    data = quality_jslit.parse(s[i:j])
    out = {}
    for b in data:
        bid = BB_IDS.get(b["name"])
        if bid is None:
            print("BetterBench: unmapped benchmark", b["name"], file=sys.stderr)
            continue
        r = dict(bb_name=b["name"], bb_overall_rating=b.get("overallRating"), bb_score=b.get("score"),
                 bb_design=b.get("designScore"), bb_usability=b.get("usability"),
                 bb_implementation=b["breakdown"].get("implementation"),
                 bb_documentation=b["breakdown"].get("documentation"),
                 bb_maintenance=b["breakdown"].get("maintenance"), bb_year=b.get("year"))
        if b["breakdown"].get("design") != b.get("designScore"):
            r["_note"] = f"BetterBench lists designScore {b.get('designScore')} but breakdown.design {b['breakdown'].get('design')}"
        for col, (cat, names) in BB_CRIT.items():
            for n in names:
                if n in b["criteria"].get(cat, {}):
                    crit = b["criteria"][cat][n]
                    r[col] = crit["score"]
                    # BetterBench sometimes scores a criterion it calls "not applicable" as 15; keep the score,
                    # but do not turn it into a 1/0 rubric flag.
                    r["_na_" + col] = "not applicable" in str(crit.get("explanation", "")).lower()
                    break
        out[bid] = r
    return out, data


CVR_IDS = {
    "TruthfulQA": "truthfulqa", "MT‑BenchMT‑Bench": "mt_bench", "GAIA": "gaia", "OSWorld": "osworld",
    "WebArena": "webarena", "VisualWebArena": "visualwebarena", "WorkArena": "workarena", "AgentBench": "agentbench",
    "MLAgentBench": "mlagentbench", "SciCode": "scicode", "MathVista": "mathvista", "OlympiadBench": "olympiadbench",
    "TheoremQA": "theoremqa", "LongBench": "longbench", "MuSR": "musr", "MGSM": "mgsm", "InfiniteBench": "infinitebench",
    "GSM1K": "gsm1k", "GSM-Plus": "gsm_plus", "Arena-Hard-200": "arena_hard_200",
    "MBXP and Multilingual HumanEval (two benchmarks)": "mbxp", "HaluEval": "halueval", "FollowBench": "followbench",
    "LooGLE": "loogle", "L-Eval": "l_eval", "BIRD": "bird", "DecodingTrust": "decodingtrust", "The WMDP Benchmark": "wmdp",
    "JailbreakBench": "jailbreakbench", "LEGALBENCH": "legalbench", "REPOBENCH": "repobench", "InterCode": "intercode",
    "WebShop": "webshop", "TravelPlanner": "travelplanner",
    "MMLU-Pro: A More Robust and Challenging Multi-Task Language Understanding Benchmark": "mmlu_pro",
}


def construct_validity():
    import pandas as pd
    d = pd.read_csv(os.path.join(RAW, "construct_validity_review", "clean_codebook.csv"))
    d = d[d["inclusion"] == "Include"]
    out = {}
    for _, r in d.iterrows():
        bid = CVR_IDS.get(str(r["benchmark"]).strip())
        if bid is None:
            continue
        stats = str(r.get("metric_statistics_clean", ""))
        if "Tests" in stats or "Std" in stats:
            sig = 1
        elif stats in ("nan", "", "['Unknown']"):
            sig = ""
        else:
            sig = 0
        rec = dict(
            mwm_bibkey=r["bibkey"],
            mwm_phenomenon_defined={"Yes": 1, "No": 0}.get(r["phenomenon_defined"], ""),
            mwm_phenomenon_contested=_s(r["phenomenon_contested"]),
            mwm_sampling=_list(r["dataset_sampling_method_clean"]),
            mwm_metric_statistics=_list(r["metric_statistics_clean"]),
            mwm_uncertainty_or_tests=sig,
            mwm_human_baseline={"Yes": 1, "No": 0}.get(r["results_human_baseline"], ""),
            mwm_author_validity=_s(r["results_author_validity"]),
            mwm_task_ecology=_list(r["task_ecology_clean"]),
            mwm_metric=_list(r["metric_definition_clean"]),
        )
        if bid in out:  # several coders on one paper: keep the first, note it
            out[bid]["_note"] = "construct-validity review has more than one coding row; first kept"
            continue
        out[bid] = rec
    return out


def _s(x):
    return "" if str(x) == "nan" else str(x).strip()


def _list(x):
    x = _s(x)
    if x.startswith("["):
        try:
            return "|".join(json.loads(x.replace("'", '"')))
        except ValueError:
            return x
    return x


# ------------------------------------------------------------------ assemble
Q_COLS = ["benchmark_id", "label_error_rate", "label_error_source", "human_baseline", "human_baseline_source",
          "expert_agreement", "prompt_sensitivity_note", "prompt_sensitivity_source", "llm_judge_used",
          "judge_agreement_note", "known_flaws", "known_flaws_source", "saturated_by_vendor_claim", "notes"]

R_FLAGS = ["test_set_public", "private_test_set", "held_out_set", "dynamic_refresh", "canary_string",
           "contamination_checks_documented", "construct_defined", "stat_significance_reported",
           "input_sensitivity_addressed", "human_baseline_reported", "llm_judge"]
R_COLS = (["benchmark_id"] + [c for f in R_FLAGS for c in (f, f + "_source")]
          + ["bb_overall_rating", "bb_score", "bb_design", "bb_implementation", "bb_documentation", "bb_maintenance",
             "bb_usability", "bb_year", "bb_concept_defined", "bb_human_performance", "bb_input_sensitivity",
             "bb_guid_or_encrypted", "bb_contamination_task", "bb_stat_significance", "bb_source"]
          + ["mwm_bibkey", "mwm_phenomenon_defined", "mwm_phenomenon_contested", "mwm_sampling", "mwm_metric",
             "mwm_metric_statistics", "mwm_uncertainty_or_tests", "mwm_human_baseline", "mwm_author_validity",
             "mwm_task_ecology", "mwm_source", "notes"])


def bb_flag(score):
    """BetterBench criterion score (0/5/10/15) -> 1/0 flag; 5 ('partially') stays empty."""
    if not isinstance(score, (int, float)):  # None, "" or "n/a" (criterion not applicable)
        return ""
    return 1 if score >= 10 else (0 if score == 0 else "")


def build_quality():
    q = {k: dict(v) for k, v in C.QUALITY.items()}
    for bid, orig, bad, mis, plat in C.PLATINUM_TABLE2:
        if bid.startswith("bbh_") or bid == "mmlu_high_school_mathematics":
            continue  # sub-tasks: recorded in the parent's known_flaws (bbh, mmlu)
        r = q.setdefault(bid, {})
        if bid == "vqa_v2":
            item = f"Platinum re-check of {orig} sampled validation questions: {bad} removed as bad; all labels re-formatted (mislabeled count not reported)"
            r.setdefault("notes", "label_error_rate = removed-only share (352/600) of the Platinum VQA v2 sample; answers re-annotated in a new format")
            rate = round(bad / orig, 4)
        else:
            item = f"Platinum re-check of {orig} sampled questions: {bad} bad (ambiguous/ill-posed) removed and {mis} mislabeled"
            pct = C.PLATINUM_TABLE4_PCT_ERRORS_FROM_LABELS.get(bid)
            if pct is not None:
                item += f"; {pct:.0%} of model errors on the original subset were caused by benchmark errors"
            rate = round((bad + mis) / orig, 4)
        if "label_error_rate" not in r:
            r["label_error_rate"] = rate
            r["label_error_source"] = C.U["platinum"]
            if bid != "vqa_v2":
                r["notes"] = ((r.get("notes", "") + " ") if r.get("notes") else "") + \
                    "label_error_rate = (bad + mislabeled) / sampled, Platinum paper Table 2 (random subset, not the full test set)."
        if bid != "gsm8k":  # gsm8k already lists the Platinum subset in its curated known_flaws
            r["known_flaws"] = (r["known_flaws"] + " ; " + item) if r.get("known_flaws") else item
            r["known_flaws_source"] = (r["known_flaws_source"] + " | " + C.U["platinum"]) if r.get("known_flaws_source") else C.U["platinum"]
        r.setdefault("llm_judge_used", 0 if bid != "vqa_v2" else "")
    rows = []
    for bid in sorted(q):
        r = {c: q[bid].get(c, "") for c in Q_COLS}
        r["benchmark_id"] = bid
        rows.append(r)
    return rows


def build_rubric(bb, cvr):
    ids = set(bb) | set(cvr) | set(C.DESIGN)
    rows = []
    for bid in sorted(ids):
        r = {c: "" for c in R_COLS}
        r["benchmark_id"] = bid
        notes = []
        # 1) facts read directly from papers / READMEs (highest priority)
        for f, (v, src, ev) in C.DESIGN.get(bid, {}).items():
            r[f], r[f + "_source"] = v, src
        # 2) BetterBench codings
        if bid in bb:
            b = bb[bid]
            for k, v in b.items():
                if k in r:
                    r[k] = v
            r["bb_source"] = BB_URL
            for flag, crit in [("construct_defined", "bb_concept_defined"), ("stat_significance_reported", "bb_stat_significance"),
                               ("input_sensitivity_addressed", "bb_input_sensitivity"), ("human_baseline_reported", "bb_human_performance"),
                               ("contamination_checks_documented", "bb_contamination_task")]:
                if r[flag] == "" and bb_flag(b.get(crit)) != "" and not b.get("_na_" + crit):
                    r[flag], r[flag + "_source"] = bb_flag(b.get(crit)), BB_URL
            if r["canary_string"] == "" and b.get("bb_guid_or_encrypted") == 0:
                r["canary_string"], r["canary_string_source"] = 0, BB_URL
            if "_note" in b:
                notes.append(b["_note"])
        # 3) Measuring-what-matters codings
        if bid in cvr:
            m = cvr[bid]
            for k, v in m.items():
                if k in r:
                    r[k] = v
            r["mwm_source"] = CVR_URL
            if r["construct_defined"] == "" and m["mwm_phenomenon_defined"] != "":
                r["construct_defined"], r["construct_defined_source"] = m["mwm_phenomenon_defined"], CVR_URL
            if r["stat_significance_reported"] == "" and m["mwm_uncertainty_or_tests"] != "":
                r["stat_significance_reported"], r["stat_significance_reported_source"] = m["mwm_uncertainty_or_tests"], CVR_URL
            if r["human_baseline_reported"] == "" and m["mwm_human_baseline"] != "":
                r["human_baseline_reported"], r["human_baseline_reported_source"] = m["mwm_human_baseline"], CVR_URL
            if "LLM-as-a-Judge" in m["mwm_metric"] and r["llm_judge"] == "":
                r["llm_judge"], r["llm_judge_source"] = 1, CVR_URL
            if "_note" in m:
                notes.append(m["_note"])
        r["notes"] = "; ".join(notes)
        rows.append(r)
    return rows


def write(path, cols, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows):4d} rows  {os.path.relpath(path, ROOT)}")


def main():
    if "--fetch" in sys.argv:
        fetch()
    subj, tot = mmlu_redux()
    write(os.path.join(DERIVED, "mmlu_redux_per_subject.csv"), list(subj[0].keys()), subj)
    n = sum(tot.values())
    print(f"MMLU-Redux 2.0: {n} questions, non-ok {n - tot['ok']} = {(n - tot['ok']) / n:.4f}")
    plat = platinum_dataset()
    write(os.path.join(DERIVED, "platinum_dataset_status.csv"), list(plat[0].keys()), plat)
    bb, _ = betterbench()
    cvr = construct_validity()
    write(os.path.join(META, "benchmark_quality.csv"), Q_COLS, build_quality())
    write(os.path.join(META, "benchmark_design_rubric.csv"), R_COLS, build_rubric(bb, cvr))


if __name__ == "__main__":
    main()
