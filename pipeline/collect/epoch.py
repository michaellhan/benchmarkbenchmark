"""Collect Epoch AI Benchmarking Hub + AI Models data into BenchmarkBenchmark schema.

Usage:
    .venv/bin/python -I pipeline/collect/epoch.py            # download fresh copies, then normalize
    .venv/bin/python -I pipeline/collect/epoch.py --offline  # re-normalize from data/raw/epoch only

Outputs (see docs/SCHEMA.md):
    data/normalized/epoch.csv           Epoch-run evaluations (+ Epoch Capabilities Index), vendor_reported=0
    data/normalized/epoch_external.csv  external results aggregated in the hub
    data/meta/models_epoch.csv          model metadata (hub model versions + Epoch AI Models database)
Licence of the source data: CC-BY 4.0, Epoch AI.
"""
import csv
import io
import math
import os
import re
import sys
import zipfile

import pandas as pd
import requests

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RAW = os.path.join(ROOT, "data", "raw", "epoch")
HUB = os.path.join(RAW, "benchmark_data")
MODELS = os.path.join(RAW, "ai_models")
OUT_RUN = os.path.join(ROOT, "data", "normalized", "epoch.csv")
OUT_EXT = os.path.join(ROOT, "data", "normalized", "epoch_external.csv")
OUT_META = os.path.join(ROOT, "data", "meta", "models_epoch.csv")

UA = {"User-Agent": "Mozilla/5.0 (research data collector; BenchmarkBenchmark)"}
DOWNLOADS = {
    "benchmark_data.zip": "https://epoch.ai/data/benchmark_data.zip",
    "ai_models.zip": "https://epoch.ai/data/ai_models.zip",
    "sitemap_benchmarks.xml": "https://epoch.ai/sitemap-capabilities-and-benchmarking-0.xml",
}
HUB_URL = "https://epoch.ai/benchmarks/"

COLS = ["source", "model_raw", "model_org", "benchmark_raw", "subset", "metric", "value", "scale", "stderr",
        "n_items", "setting", "eval_date", "vendor_reported", "source_url", "notes"]
META_COLS = ["model_raw", "org", "release_date", "open_weights", "params_b", "active_params_b",
             "training_compute_flop", "training_cutoff", "is_reasoning", "base_or_chat",
             "is_merge_or_finetune", "url"]


# --------------------------------------------------------------------------- download
def safe_extract(zpath, dest):
    os.makedirs(dest, exist_ok=True)
    with zipfile.ZipFile(zpath) as z:
        for m in z.infolist():
            target = os.path.abspath(os.path.join(dest, m.filename))
            if not target.startswith(os.path.abspath(dest) + os.sep):
                raise RuntimeError(f"unsafe path in zip: {m.filename}")
        z.extractall(dest)


def download():
    os.makedirs(RAW, exist_ok=True)
    for name, url in DOWNLOADS.items():
        r = requests.get(url, headers=UA, timeout=120)
        r.raise_for_status()
        with open(os.path.join(RAW, name), "wb") as f:
            f.write(r.content)
        print(f"downloaded {url} ({len(r.content)} bytes)")
    safe_extract(os.path.join(RAW, "benchmark_data.zip"), HUB)
    safe_extract(os.path.join(RAW, "ai_models.zip"), MODELS)


# --------------------------------------------------------------------------- helpers
def isnum(x):
    try:
        return x is not None and not (isinstance(x, float) and math.isnan(x)) and not pd.isna(x) and \
            math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def clean(x):
    if x is None or (isinstance(x, float) and math.isnan(x)) or pd.isna(x):
        return ""
    return re.sub(r"\s+", " ", str(x)).strip()


def fmt(v):
    if not isnum(v):
        return ""
    v = float(v)
    return f"{v:.10g}"


def date10(x):
    s = clean(x)
    m = re.match(r"(\d{4}-\d{2}-\d{2})", s)
    return m.group(1) if m else ""


SUFFIX_RE = re.compile(r"_(none|minimal|low|medium|high|xhigh|max|thinking|\d+[Kk])$")


def effort_suffix(model_version):
    """Epoch encodes the reasoning setting as a model-version suffix (_high, _max, _32K thinking budget, ...)."""
    m = SUFFIX_RE.search(clean(model_version))
    return m.group(1) if m else ""


def effort_setting(model_version):
    eff = effort_suffix(model_version)
    if not eff:
        return ""
    if eff[0].isdigit():
        return f"thinking budget: {eff.upper()} tokens"
    if eff == "thinking":
        return "thinking enabled"
    return f"reasoning effort: {eff}"


def shots(x):
    s = clean(x)
    if not s:
        return ""
    try:
        return f"{int(float(s))}-shot"
    except ValueError:
        return s if "shot" in s else f"{s}-shot"


# --------------------------------------------------------------------------- Epoch-run benchmarks
# file -> (benchmark name as in benchmark_metadata.csv, hub slug, metric)
RUN_FILES = {
    "gpqa_diamond.csv": ("GPQA diamond", "gpqa-diamond", "accuracy"),
    "frontiermath.csv": ("FrontierMath-2025-02-28-Private", "frontiermath-tiers-1-3-v1", "accuracy"),
    "frontiermath_tier_4.csv": ("FrontierMath-Tier-4-2025-07-01-Private", "frontiermath-tier-4-v1", "accuracy"),
    "frontiermath_tiers_1_3_v2.csv": ("FrontierMath-Tiers-1-3-v2-Private", "frontiermath-tiers-1-3-v2", "accuracy"),
    "frontiermath_tier_4_v2.csv": ("FrontierMath-Tier-4-v2-Private", "frontiermath-tier-4-v2", "accuracy"),
    "frontiermath_erdos.csv": ("FrontierMath-Erdos", "frontiermath-erdos", "accuracy"),
    "math_level_5.csv": ("MATH level 5", "math-level-5", "accuracy"),
    "otis_mock_aime_2024_2025.csv": ("OTIS Mock AIME 2024-2025", "otis-mock-aime-2024-2025", "accuracy"),
    "swe_bench_verified.csv": ("SWE-Bench verified", "swe-bench-verified", "resolved_rate"),
    "simpleqa_verified.csv": ("SimpleQA Verified", "simple-qa-verified", "accuracy"),
    "chess_puzzles.csv": ("Chess Puzzles", "chess-puzzles", "accuracy"),
    "ebr_bench.csv": ("EBR-bench", "ebr-bench", "score"),
    "mystery_game_puzzles.csv": ("Mystery Game Puzzles", "mystery-game-puzzles", "accuracy"),
    "mirrorcode.csv": ("MirrorCode", "mirrorcode", "score"),
    "furniture_assembly.csv": ("Furniture Assembly", "furniture-assembly", "score"),
    "spireclimb.csv": ("SpireClimb", "spireclimb", "score"),
    "spireclimb_sts1_a20_heart.csv": ("SpireClimb (Slay the Spire 1, Ascension 20 Heart)", "spireclimb", "score"),
    "spireclimb_sts2_a10.csv": ("SpireClimb (Slay the Spire 2, Ascension 10)", "spireclimb", "score"),
}


def collect_runs():
    rows = []
    for fname, (bench, slug, metric) in RUN_FILES.items():
        path = os.path.join(HUB, fname)
        if not os.path.exists(path):
            print("missing", fname, file=sys.stderr)
            continue
        d = pd.read_csv(path)
        for _, r in d.iterrows():
            val = r.get("Best score (across scorers)")
            if not isnum(val):
                val = r.get("mean_score")
            if not isnum(val):
                continue
            mv = clean(r["Model version"])
            notes = [f"epoch_file={fname}", f"run_id={clean(r.get('id'))}"]
            if isnum(r.get("mean_score")) and abs(float(r["mean_score"]) - float(val)) > 1e-9:
                notes.append(f"mean_score={fmt(r['mean_score'])} (value is best score across scorers)")
            eff = effort_setting(mv)
            url = clean(r.get("Log viewer")) or HUB_URL + slug
            rows.append({
                "source": "epoch", "model_raw": mv, "model_org": clean(r.get("Organization")),
                "benchmark_raw": bench, "subset": "", "metric": metric, "value": fmt(val), "scale": "fraction",
                "stderr": fmt(r.get("stderr")), "n_items": "",
                "setting": eff,
                "eval_date": date10(r.get("Started at")), "vendor_reported": "0", "source_url": url,
                "notes": "; ".join(notes),
            })
    # Epoch Capabilities Index
    eci_path = os.path.join(HUB, "epoch_capabilities_index", "eci_scores.csv")
    if os.path.exists(eci_path):
        e = pd.read_csv(eci_path)
        for _, r in e.iterrows():
            if not isnum(r.get("eci")):
                continue
            notes = [f"90% CI [{fmt(r.get('eci_ci_low'))}, {fmt(r.get('eci_ci_high'))}]",
                     "IRT-style index anchored Claude 3.5 Sonnet=130, GPT-5=150 (eci_bootstraps.json)",
                     f"model release date {date10(r.get('date'))}"]
            if clean(r.get("model_versions")):
                notes.append(f"model_versions={clean(r.get('model_versions'))}")
            rows.append({
                "source": "epoch", "model_raw": clean(r["Model"]), "model_org": clean(r.get("Organization")),
                "benchmark_raw": "Epoch Capabilities Index", "subset": "", "metric": "eci",
                "value": fmt(r["eci"]), "scale": "other", "stderr": "", "n_items": "", "setting": "",
                "eval_date": "", "vendor_reported": "0", "source_url": "https://epoch.ai/eci",
                "notes": "; ".join(notes),
            })
    return rows


# --------------------------------------------------------------------------- external benchmarks
def X(bench, slug, main, mult=1.0, metric="accuracy", scale="fraction", extras=(), stderr=None, stderr_mult=1.0,
      setting=(), date=None, n_items=None, main_note=""):
    return dict(bench=bench, slug=slug, main=main, mult=mult, metric=metric, scale=scale, extras=extras,
                stderr=stderr, stderr_mult=stderr_mult, setting=setting, date=date, n_items=n_items,
                main_note=main_note)


# extra = (column, subset, mult, metric, scale, setting_extra, stderr_col, stderr_mult)
def E(col, subset="", mult=1.0, metric=None, scale=None, setting_extra="", se=None, se_mult=1.0):
    return (col, subset, mult, metric, scale, setting_extra, se, se_mult)


EXTERNAL = {
    "adversarial_nli_external.csv": X("ANLI", "adversarial-nli", "Score", setting=("Shots",)),
    "aider_polyglot_external.csv": X("Aider polyglot", "aider-polyglot", "Percent correct", 0.01, "pass_rate",
                                     setting=("Edit format",), date="Date of evaluation"),
    "ale_bench_external.csv": X("ALE-Bench", "ale-bench", "Performance", metric="performance_rating", scale="other",
                                main_note="AtCoder-style performance rating (raw)"),
    "algotune_external.csv": X("AlgoTune", "algotune", "Score", metric="speedup", scale="other",
                               main_note="AlgoTune score = mean speedup over reference (raw)"),
    "apex_agents_external.csv": X("APEX-Agents", "apex-agents", "Pass@1 score", metric="pass@1",
                                  stderr="Pass@1 Standard Error", stderr_mult=0.01,
                                  extras=(E("Mean score", "", metric="mean_score", se="Mean Standard Error",
                                            se_mult=0.01, setting_extra="mean score"),)),
    "arc_agi_2_external.csv": X("ARC-AGI-2", "arc-agi-2", "Score", metric="score"),
    "arc_agi_external.csv": X("ARC-AGI", "arc-agi", "Score", metric="score"),
    "arc_ai2_external.csv": X("ARC AI2", "arc-ai2", "Challenge score", setting=("Shots",),
                              main_note="headline = ARC-Challenge score",
                              extras=(E("Easy score", "Easy"),)),
    "balrog_external.csv": X("Balrog", "balrog", "Average progress", metric="progress",
                             stderr="Average Standard error", date="Date added",
                             extras=tuple(E(f"{env} progress", env, metric="progress", se=f"{env} Standard error")
                                          for env in ["BabyAI", "Crafter", "TextWorld", "BabaIsAI", "MiniHack",
                                                      "NetHack"])),
    "bbh_external.csv": X("BBH", "bbh", "Average", setting=("Shots",)),
    "blueprint_bench_2_external.csv": X("Blueprint-Bench 2", "blueprint-bench-2", "Score", metric="score",
                                        extras=(E("Raw score", "raw score", metric="score", se="Raw score standard error"),)),
    "bool_q_external.csv": X("BoolQ", "bool-q", "Score", setting=("Shots",)),
    "btf3_external.csv": X("BTF-3", "btf-3", "Pooled score", metric="brier_pooled", scale="other", setting=("Harness",),
                           main_note="Brier-type error, lower is better",
                           extras=(E("Binary Brier", "binary", metric="brier", scale="other"),
                                   E("Numeric RPS", "numeric", metric="rps", scale="other"))),
    "cad_eval_external.csv": X("CadEval", "cad-eval", "Overall pass (%)", metric="pass_rate", setting=("Prompt",),
                               n_items="Total tasks", main_note="column labelled (%) but stored as fraction"),
    "chess_puzzles.csv": None,
    "cl_bench_external.csv": X("CL-bench", "cl-bench", "Overall", metric="score",
                               extras=tuple(E(f"{c} score", c, metric="score") for c in
                                            ["Domain knowledge reasoning", "Rule system application",
                                             "Procedural task execution", "Empirical discovery & simulation"])),
    "cl_bench_life_external.csv": X("CL-bench Life", "cl-bench-life", "Overall", metric="score",
                                    extras=tuple(E(f"{c} score", c, metric="score") for c in
                                                 ["Communication & social interactions",
                                                  "Fragmented information & revisions",
                                                  "Behavioral records & activity trails"])),
    "common_sense_qa_2_external.csv": X("CSQA2", "common-sense-qa-2", "Score", setting=("Shots",)),
    "critpt_external.csv": X("CritPt", "critpt", "Accuracy"),
    "cursorbench_external.csv": X("CursorBench", "cursorbench", "Score", metric="score", setting=("Reasoning level",)),
    "cybench_external.csv": X("Cybench", "cybench", "Unguided % Solved", metric="solve_rate",
                              main_note="unguided; column labelled % but stored as fraction",
                              extras=(E("Subtask-Guided % Solved", "subtask-guided", metric="solve_rate"),
                                      E("Subtasks % Solved", "subtasks", metric="solve_rate"))),
    "deepresearchbench_external.csv": X("DeepResearch Bench", "deepresearchbench", "Average score", metric="score"),
    "deepswe_external.csv": X("DeepSWE", "deepswe", "Pass@1", metric="pass@1", setting=("Harness", "Reasoning effort"),
                              extras=(E("Pass@4", "", metric="pass@4", setting_extra="pass@4"),)),
    "dtbench_external.csv": X("DTBench", "dtbench", "Accuracy",
                              extras=(E("CRI-rescaled score", "CRI-rescaled", metric="score", scale="other"),)),
    "enigma_eval_external.csv": X("EnigmaEval", "enigmaeval", "Accuracy", stderr="Accuracy Standard Error"),
    "exploitbench_external.csv": X("ExploitBench", "exploitbench", "Mean capability", metric="score",
                                   setting=("Harness",)),
    "fictionlivebench_external.csv": X("Fiction.LiveBench", "fictionlivebench", "16k token score", metric="score",
                                       main_note="headline per Epoch = 16k-token score",
                                       extras=tuple(E(f"{k} token score", f"{k} tokens", metric="score") for k in
                                                    ["0", "400", "1k", "2k", "4k", "8k", "32k", "60k", "120k",
                                                     "192k"])),
    "forecastbench_external.csv": X("ForecastBench", "forecastbench", "Overall score", metric="score", scale="other",
                                    main_note="ForecastBench overall score as published (0-100 index, not a percent of items)",
                                    extras=(E("Dataset score", "dataset", metric="score", scale="other"),
                                            E("Market score", "market", metric="score", scale="other"))),
    "frontiercode_external.csv": X("FrontierCode", "frontiercode", "Main score", metric="score",
                                   setting=("Harness", "Reasoning effort", "Aggregation")),
    "frontierswe_external.csv": X("FrontierSWE", "frontierswe", "Score", metric="score",
                                  setting=("Harness", "Aggregation"),
                                  extras=(E("Best@5", "", metric="best@5", setting_extra="best@5"),
                                          E("Worst@5", "", metric="worst@5", setting_extra="worst@5"),
                                          E("Implementation", "Implementation", metric="score"),
                                          E("Performance", "Performance", metric="score"),
                                          E("Research", "Research", metric="score"))),
    "gbaeval_external.csv": X("GBAEval", "gbaeval", "Overall score", metric="score", date="Graded at",
                              extras=(E("Replay score", "Replay", metric="score"),
                                      E("Procedural score", "Procedural", metric="score"),
                                      E("Audio score", "Audio", metric="score"))),
    "gdp_pdf_external.csv": X("GDP.pdf", "gdp-pdf", "GDP.pdf score", metric="score"),
    "gdpval_external.csv": X("GDPval", "gdpval", "Win Rate (%)", metric="win_rate",
                             main_note="column labelled (%) but stored as fraction",
                             extras=(E("Win + tie rate (%)", "", metric="win_or_tie_rate", setting_extra="wins+ties"),)),
    "geobench_external.csv": X("GeoBench", "geobench", "ACW Country %", setting=("Tools",),
                               main_note="headline = ACW country accuracy",
                               extras=(E("ACW Avg Score", "ACW avg points", metric="points", scale="other"),
                                       E("AVW Country %", "AVW"), E("Rural Country %", "Rural"),
                                       E("Urban Country %", "Urban"), E("Photos Country %", "Photos"))),
    "gsm8k_external.csv": X("GSM8K", "gsm8k", "EM", metric="exact_match", setting=("Shots",)),
    "gso_external.csv": X("GSO-Bench", "gso", "Score OPT@1", metric="opt@1", setting=("Scaffold",),
                          date="Evaluation date",
                          extras=(E("Score OPT@10", "", metric="opt@10", setting_extra="opt@10"),
                                  E("OPT@1 (hack-adjusted)", "", metric="opt@1", setting_extra="hack-adjusted"),
                                  E("OPT@10 (hack-adjusted)", "", metric="opt@10",
                                    setting_extra="opt@10, hack-adjusted"))),
    "hella_swag_external.csv": X("HellaSwag", "hella-swag", "Overall accuracy", setting=("Shots",)),
    "hle_external.csv": X("HLE", "hle", "Accuracy", stderr="Accuracy Standard Error"),
    "lambada_external.csv": X("LAMBADA", "lambada", "Score", setting=("Shots",)),
    "lech_mazur_writing_external.csv": X("Lech Mazur Writing", "lech-mazur-writing", "Mean score", metric="score",
                                         scale="other", main_note="1-10 rating (Epoch rescales x0.1)"),
    "live_bench_external.csv": X("LiveBench", "live-bench", "Global average", 0.01, "score",
                                 setting=("LiveBench Version",),
                                 extras=tuple(E(c, c.replace(" average", "").replace(" Average", ""), 0.01, "score")
                                              for c in ["Reasoning average", "Coding average", "Mathematics average",
                                                        "Data analysis average", "Language average",
                                                        "IF Average"])),
    "lmca_external.csv": X("LMCA", "lmca", "Score", 0.01, "score"),
    "metr_time_horizons_external.csv": X("METR Time Horizons", "metr-time-horizons", "average_score", metric="score",
                                         setting=("METR version",),
                                         main_note="headline per Epoch = average task success",
                                         extras=(E("Time horizon", "", metric="time_horizon_50pct_minutes",
                                                   scale="other", setting_extra="50% time horizon (minutes)"),
                                                 E("Time Horizon (80%)", "", metric="time_horizon_80pct_minutes",
                                                   scale="other", setting_extra="80% time horizon (minutes)"))),
    "mindcube_external.csv": X("MindCube", "mindcube", "Overall score", metric="score",
                               extras=(E("Rotation score", "Rotation", metric="score"),
                                       E("Among score", "Among", metric="score"),
                                       E("Around score", "Around", metric="score"))),
    "mmlu_external.csv": X("MMLU", "mmlu", "EM", metric="exact_match", setting=("Shots",)),
    "open_book_qa_external.csv": X("OpenBookQA", "open-book-qa", "Accuracy", setting=("Shots",)),
    "os_world_external.csv": X("OSWorld", "os-world", "Score", 0.01, "success_rate", setting=("Agent",),
                               date="Date added"),
    "osworld_2_external.csv": X("OSWorld 2.0", "osworld-2", "Binary accuracy",
                                setting=("Reasoning", "Tool setting", "Step budget"),
                                extras=(E("Partial score", "", metric="partial_score", setting_extra="partial credit"),)),
    "piqa_external.csv": X("PIQA", "piqa", "Score", setting=("Shots",)),
    "posttrainbench_external.csv": X("PostTrainBench", "post-train-bench", "Average (%)", metric="score",
                                     setting=("Scaffold",), main_note="column labelled (%) but stored as fraction"),
    "proofbench_external.csv": X("ProofBench", "proofbench", "Accuracy", stderr="Accuracy Standard Error",
                                 setting=("Reasoning effort",)),
    "rli_external.csv": X("Remote Labor Index", "rli", "Score", metric="automation_rate"),
    "scicode_external.csv": X("SciCode", "scicode", "Score", metric="score"),
    "science_qa_external.csv": X("ScienceQA", "science-qa", "Score", setting=("Shots",)),
    "simplebench_external.csv": X("SimpleBench", "simplebench", "Score (AVG@5)", setting=(),
                                  main_note="AVG@5"),
    "spatialviz_bench_external.csv": X("SpatialViz-Bench", "spatialviz-bench", "Overall score",
                                       setting=("Prompting",),
                                       extras=tuple(E(f"{c} score", c) for c in
                                                    ["Mental Rotation", "Mental Folding", "Visual Penetration",
                                                     "Mental Animation"])),
    "superglue_external.csv": X("SuperGLUE", "superglue", "Score", metric="score"),
    "surface_evolver_bench_external.csv": X("Surface Evolver Bench", "surface-evolver-bench", "Mean score",
                                            metric="score",
                                            extras=(E("Pass rate", "", metric="pass_rate", setting_extra="pass rate"),)),
    "terminalbench_external.csv": X("Terminal Bench", "terminal-bench", "Accuracy mean", stderr="Accuracy SE",
                                    setting=("Agent",), date="Run date"),
    "the_agent_company_external.csv": X("The Agent Company", "the-agent-company", "% Resolved", metric="resolved_rate",
                                        date="Date", setting=("Environment model",),
                                        main_note="column labelled % but stored as fraction",
                                        extras=(E("% Score", "", metric="partial_score",
                                                  setting_extra="partial-credit score"),)),
    "trivia_qa_external.csv": X("TriviaQA", "trivia-qa", "EM", metric="exact_match", setting=("Shots",)),
    "vending_bench_2_external.csv": X("Vending-Bench 2", "vending-bench-2", "Score", metric="money_balance_usd",
                                      scale="other", main_note="final money balance in USD (raw)"),
    "video_mme_external.csv": X("VideoMME", "video-mme", "Overall (no subtitles)", setting=("Frames",),
                                main_note="no subtitles",
                                extras=(E("Overall (with subtitles)", "", setting_extra="with subtitles"),
                                        E("Short videos (no subtitles)", "short"),
                                        E("Medium videos (no subtitles)", "medium"),
                                        E("Long videos (no subtitles)", "long"))),
    "vpct_external.csv": X("VPCT", "vpct", "Correct"),
    "webdev_arena_external.csv": X("WebDev Arena", "webdev-arena", "Arena Score", metric="elo", scale="elo",
                                   date="Last updated"),
    "weirdml_external.csv": X("WeirdML", "weirdml", "Accuracy", stderr="Accuracy SE"),
    "weirdml_v3_external.csv": X("WeirdML v3", "weirdml-v3", "Max performance", metric="score",
                                 setting=("Agent", "Reasoning effort"),
                                 main_note="headline per Epoch = max performance",
                                 extras=(E("Score", "", metric="mean_score", setting_extra="mean score"),)),
    "wino_grande_external.csv": X("Winogrande", "wino-grande", "Accuracy", setting=("Shots",)),
}
EXTERNAL = {k: v for k, v in EXTERNAL.items() if v}

# Source (paper/report) -> developer orgs + model-name keywords; used to decide vendor_reported.
VENDOR_SOURCES = [
    (r"^Qwen", ["Alibaba"], ["qwen"]),
    (r"Llama 2|LLaMA: Open|Llama 3 Herd", ["Meta AI", "Meta"], ["llama"]),
    (r"^GLaM|^PaLM|Exploring the Limits of Transfer Learning|Switch Transformers",
     ["Google", "Google Research", "Google DeepMind", "Google Brain"], ["glam", "palm", "t5", "switch"]),
    (r"^Gemma|^Gemini", ["Google DeepMind", "Google"], ["gemma", "gemini"]),
    (r"^Phi-3|^Phi-4|Textbooks Are All You Need", ["Microsoft", "Microsoft Research"], ["phi-"]),
    (r"^XGen", ["Salesforce", "Salesforce Research"], ["xgen"]),
    (r"^Yi:", ["01.AI"], ["yi-"]),
    (r"Falcon", ["Technology Innovation Institute"], ["falcon"]),
    (r"^Baichuan", ["Baichuan"], ["baichuan"]),
    (r"Megatron-Turing|DeepSpeed and Megatron", ["Microsoft", "Nvidia"], ["megatron"]),
    (r"^Nemotron", ["Nvidia"], ["nemotron"]),
    (r"^DeepSeek", ["DeepSeek"], ["deepseek"]),
    (r"^Mixtral", ["Mistral AI"], ["mistral", "mixtral"]),
    (r"Language Models are Few-Shot Learners|^GPT-4 [Tt]echnical", ["OpenAI"], ["gpt"]),
    (r"Claude|^Opus \d|Anthropic", ["Anthropic"], ["claude"]),
    (r"^Grok", ["xAI"], ["grok"]),
    (r"Training Compute-Optimal|Training Gopher", ["DeepMind", "Google DeepMind"], ["chinchilla", "gopher"]),
    (r"^INTELLECT", ["Prime Intellect"], ["intellect"]),
    (r"^Inflection", ["Inflection AI"], ["inflection"]),
    (r"^InternLM", ["Shanghai AI Lab", "Shanghai AI Laboratory"], ["internlm"]),
    (r"^VisionLLM", [], ["visionllm"]),
    (r"^UNICORN on RAINBOW", [], ["unicorn"]),
]


def vendor_flag(source, org, model):
    s = clean(source)
    if not s or s.startswith("http"):
        return "0"
    orgs = {o.strip().lower() for o in clean(org).split(",") if o.strip()}
    m = clean(model).lower()
    for pat, devs, kws in VENDOR_SOURCES:
        if re.search(pat, s):
            if orgs & {d.lower() for d in devs}:
                return "1"
            if any(k in m for k in kws):
                return "1"
            return "0"
    return "0"


def collect_external():
    rows = []
    unknown = []
    for fname, cfg in EXTERNAL.items():
        path = os.path.join(HUB, fname)
        if not os.path.exists(path):
            print("missing", fname, file=sys.stderr)
            continue
        d = pd.read_csv(path)
        link_col = next((c for c in d.columns if c.lower().startswith("source link")), None)
        for _, r in d.iterrows():
            mv = clean(r.get("Model version"))
            name_fallback = ""
            if not mv:
                for c in ("Name", "Agent"):
                    if clean(r.get(c)):
                        mv = clean(r.get(c))
                        name_fallback = c
                        break
            if not mv:
                continue
            src = clean(r.get("Source"))
            link = clean(r.get(link_col)) if link_col else ""
            if link.startswith("http"):
                url = link
            elif src.startswith("http"):
                url = src
            else:
                url = HUB_URL + cfg["slug"]
            vend = vendor_flag(src, r.get("Organization"), " ".join([mv, clean(r.get("Name"))]))
            base_setting = []
            for c in cfg["setting"]:
                v = clean(r.get(c))
                if not v:
                    continue
                base_setting.append(shots(v) if c == "Shots" else f"{c.lower()}: {v}")
            eff = effort_setting(mv)
            if eff and not any("reasoning" in s for s in base_setting):
                base_setting.append(eff)
            edate = date10(r.get(cfg["date"])) if cfg["date"] else ""
            n_items = ""
            if cfg["n_items"] and isnum(r.get(cfg["n_items"])):
                n_items = str(int(float(r[cfg["n_items"]])))
            base_notes = [f"epoch_file={fname}"]
            if name_fallback:
                base_notes.append(f"model_raw from '{name_fallback}' column (Model version empty)")
            elif clean(r.get("Name")) and clean(r.get("Name")) != mv:
                base_notes.append(f"name={clean(r.get('Name'))}")
            if src and not src.startswith("http"):
                base_notes.append(f"source={src[:120]}")
            if url == HUB_URL + cfg["slug"] and not src:
                base_notes.append("no original source given; checkable on Epoch hub page")
            if clean(r.get("Notes")):
                base_notes.append(f"epoch_note={clean(r.get('Notes'))[:200]}")
            if cfg["date"] and edate and cfg["date"] in ("Date added", "Last updated"):
                base_notes.append(f"eval_date from '{cfg['date']}'")

            specs = [(cfg["main"], "", cfg["mult"], cfg["metric"], cfg["scale"], "", cfg["stderr"],
                      cfg["stderr_mult"], cfg["main_note"])]
            for (col, subset, mult, metric, scale, sx, se, sem) in cfg["extras"]:
                specs.append((col, subset, mult, metric or cfg["metric"], scale or cfg["scale"], sx, se, sem, ""))
            for (col, subset, mult, metric, scale, sx, se, sem, mnote) in specs:
                if col not in d.columns:
                    unknown.append((fname, col))
                    continue
                v = r.get(col)
                if not isnum(v):
                    continue
                val = float(v) * mult
                se_val = ""
                if se and se in d.columns and isnum(r.get(se)) and float(r.get(se)) > 0:
                    se_val = fmt(float(r.get(se)) * sem)
                setting = list(base_setting) + ([sx] if sx else [])
                notes = list(base_notes) + [f"column={col}"] + ([mnote] if mnote else [])
                if col == "Arena Score" and isnum(r.get("95% CI Low")):
                    notes.append(f"95% CI [{fmt(r.get('95% CI Low'))}, {fmt(r.get('95% CI High'))}]; "
                                 f"votes={fmt(r.get('Votes'))}")
                if col == "Time horizon" and isnum(r.get("CI_low")):
                    notes.append(f"CI [{fmt(r.get('CI_low'))}, {fmt(r.get('CI_high'))}] minutes")
                if col == "Score" and fname == "lmca_external.csv" and isnum(r.get("Score 95% CI (±)")):
                    notes.append(f"95% CI ±{fmt(float(r.get('Score 95% CI (±)')) * 0.01)}")
                if col == "Pass@1" and isnum(r.get("95% CI half-width")):
                    notes.append(f"95% CI half-width {fmt(r.get('95% CI half-width'))}")
                if col == "Overall" and isnum(r.get("Overall std dev")):
                    notes.append(f"std dev across runs {fmt(r.get('Overall std dev'))}")
                if col == "Average (%)" and isnum(r.get("Average SD (%)")):
                    notes.append(f"SD {fmt(r.get('Average SD (%)'))}")
                if col == "Accuracy" and fname == "weirdml_external.csv" and isnum(r.get("Accuracy SE")) \
                        and float(r.get("Accuracy SE")) == 0:
                    notes.append("source SE=0 (omitted)")
                rows.append({
                    "source": "epoch", "model_raw": mv, "model_org": clean(r.get("Organization")),
                    "benchmark_raw": cfg["bench"], "subset": subset, "metric": metric, "value": fmt(val),
                    "scale": scale, "stderr": se_val, "n_items": n_items, "setting": "; ".join(setting),
                    "eval_date": edate, "vendor_reported": vend, "source_url": url, "notes": "; ".join(notes),
                })
    if unknown:
        print("WARNING missing columns:", sorted(set(unknown)), file=sys.stderr)
    return rows


# --------------------------------------------------------------------------- model metadata
def open_flag(acc):
    a = clean(acc).lower()
    if not a:
        return ""
    if a.startswith("open weights"):
        return "1"
    if a in ("api access", "hosted access (no api)", "unreleased", "limited access", "closed weights"):
        return "0"
    return ""


def billions(x):
    return fmt(float(x) / 1e9) if isnum(x) else ""


def reasoning_from_version(mv):
    eff = effort_suffix(mv)
    if eff == "none":
        return "0"
    if eff:
        return "1"
    if "thinking" in clean(mv).lower():
        return "1"
    return ""


def collect_models():
    meta = {}

    def put(rec):
        k = rec["model_raw"]
        if not k:
            return
        if k not in meta:
            meta[k] = {c: rec.get(c, "") for c in META_COLS}
        else:
            for c in META_COLS:
                if not meta[k][c] and rec.get(c, ""):
                    meta[k][c] = rec[c]

    # Epoch AI models database (all models; notable/frontier/large-scale are subsets)
    db = []
    for f in ["all_ai_models.csv", "notable_ai_models.csv", "large_scale_ai_models.csv", "frontier_ai_models.csv"]:
        p = os.path.join(MODELS, f)
        if os.path.exists(p):
            db.append(pd.read_csv(p, low_memory=False))
    a = pd.concat(db, ignore_index=True).drop_duplicates(subset=["Model"], keep="first") if db else pd.DataFrame()
    org_of = {clean(m): clean(o) for m, o in zip(a.get("Model", []), a.get("Organization", []))}
    by_name = {clean(r["Model"]): r for _, r in a.iterrows()} if len(a) else {}

    def db_fields(r):
        ow = ""
        v = clean(r.get("Open model weights?")).lower()
        if v in ("yes", "no"):
            ow = "1" if v == "yes" else "0"
        else:
            ow = open_flag(r.get("Model accessibility"))
        base = clean(r.get("Base model"))
        fin = ""
        if base:
            bo = {o.strip() for o in org_of.get(base, "").split(",") if o.strip()}
            mo = {o.strip() for o in clean(r.get("Organization")).split(",") if o.strip()}
            if bo and mo:
                fin = "0" if bo & mo else "1"
        link = clean(r.get("Link")).split(",")[0].strip()
        return {"org": clean(r.get("Organization")), "release_date": date10(r.get("Publication date")),
                "open_weights": ow, "params_b": billions(r.get("Parameters")),
                "active_params_b": billions(r.get("Active parameters")),
                "training_compute_flop": fmt(r.get("Training compute (FLOP)")),
                "base_or_chat": "unknown", "is_merge_or_finetune": fin,
                "url": link if link.startswith("http") else "https://epoch.ai/data/ai-models"}

    # 1) hub model versions (these are the names used in epoch.csv / epoch_external.csv)
    mm = pd.read_csv(os.path.join(HUB, "model_metadata.csv")).dropna(how="all")
    for _, r in mm.iterrows():
        mv = clean(r.get("model_version"))
        if not mv:
            continue
        rec = {"model_raw": mv, "org": clean(r.get("organization")), "release_date": date10(r.get("date")),
               "open_weights": open_flag(r.get("accessibility")),
               "training_compute_flop": fmt(r.get("training_compute_flop")),
               "is_reasoning": reasoning_from_version(mv), "base_or_chat": "unknown",
               "url": "https://epoch.ai/benchmarks"}
        g = by_name.get(clean(r.get("model_group")))
        if g is not None:
            f = db_fields(g)
            rec["params_b"] = f["params_b"]
            rec["active_params_b"] = f["active_params_b"]
            if not rec["open_weights"]:
                rec["open_weights"] = f["open_weights"]
        put(rec)
    # 2) model versions that only appear in score files
    for fname in list(RUN_FILES) + list(EXTERNAL):
        p = os.path.join(HUB, fname)
        if not os.path.exists(p):
            continue
        d = pd.read_csv(p)
        for _, r in d.iterrows():
            mv = clean(r.get("Model version"))
            if not mv:
                continue
            put({"model_raw": mv, "org": clean(r.get("Organization")), "release_date": date10(r.get("Release date")),
                 "training_compute_flop": fmt(r.get("Training compute (FLOP)")),
                 "is_reasoning": reasoning_from_version(mv), "base_or_chat": "unknown",
                 "url": "https://epoch.ai/benchmarks"})
    # 3) ECI model groups (normally present in the models database too)
    eci_path = os.path.join(HUB, "epoch_capabilities_index", "eci_scores.csv")
    eci = pd.read_csv(eci_path) if os.path.exists(eci_path) else pd.DataFrame()
    for _, r in eci.iterrows():
        name = clean(r.get("Model"))
        rec = {"model_raw": name, "org": clean(r.get("Organization")), "release_date": date10(r.get("date")),
               "open_weights": open_flag(r.get("Model accessibility")) or open_flag(r.get("Accessibility group")),
               "base_or_chat": "unknown", "url": "https://epoch.ai/eci"}
        g = by_name.get(name)
        if g is not None:
            f = db_fields(g)
            f.update({k: v for k, v in rec.items() if v and k in ("org", "release_date")})
            f["model_raw"] = name
            put(f)
        put(rec)
    # 4) the full models database
    for name, r in by_name.items():
        f = db_fields(r)
        f["model_raw"] = name
        put(f)
    return list(meta.values())


# --------------------------------------------------------------------------- main
def write(path, cols, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, quoting=csv.QUOTE_MINIMAL)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})
    print(f"wrote {path}: {len(rows)} rows")


def main():
    if "--offline" not in sys.argv:
        download()
    runs = collect_runs()
    ext = collect_external()
    models = collect_models()
    key = lambda r: (r["benchmark_raw"], r["subset"], r["model_raw"], r["setting"], r["metric"])
    write(OUT_RUN, COLS, sorted(runs, key=key))
    write(OUT_EXT, COLS, sorted(ext, key=key))
    write(OUT_META, META_COLS, sorted(models, key=lambda r: r["model_raw"].lower()))


if __name__ == "__main__":
    main()
