"""Build data/meta/models_registry.csv: one row per notable/frontier language model, 2019 -> now.

Sources (all public, no login; downloads cached under data/raw/models_registry/):
  Epoch AI "Data on AI models"        https://epoch.ai/data/ai_models.zip       (CC-BY 4.0)
  Epoch AI Benchmarking Hub            https://epoch.ai/data/benchmark_data.zip  (CC-BY 4.0)
      model_metadata.csv (model versions / snapshot ids / release dates), epoch_capabilities_index/eci_scores.csv
  LMArena leaderboard dataset          hf://datasets/lmarena-ai/leaderboard-dataset  text/full-*.parquet (CC-BY 4.0)
  LMArena Space leaderboard table      hf://spaces/lmarena-ai/chatbot-arena-leaderboard  leaderboard_table_20250804.csv
      (key -> display name, knowledge cutoff, licence)

Nothing is estimated: every value is copied from one of these files (see data/raw/models_registry/COLLECTION.md for
the derivation rules of family / is_reasoning / base_or_chat / is_frontier_at_release).

Usage:
    .venv/bin/python -I pipeline/collect/models_registry.py            # download fresh copies, then build
    .venv/bin/python -I pipeline/collect/models_registry.py --offline  # rebuild from data/raw/models_registry only
Peak memory ~0.5 GB (reads 3 columns of the LMArena parquet); runs in ~20 s.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
import shutil
import sys
import time
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "models_registry"
EPOCH = RAW / "epoch"
ARENA = RAW / "lmarena"
OUT = ROOT / "data" / "meta" / "models_registry.csv"
UA = {"User-Agent": "Mozilla/5.0 (research data collector; BenchmarkBenchmark)"}

EPOCH_ZIPS = {"ai_models.zip": "https://epoch.ai/data/ai_models.zip",
              "benchmark_data.zip": "https://epoch.ai/data/benchmark_data.zip"}
ARENA_DS = "lmarena-ai/leaderboard-dataset"
ARENA_DS_FILES = ["text/full-00000-of-00001.parquet", "text_style_control/full-00000-of-00001.parquet", "README.md"]
ARENA_SPACE = "lmarena-ai/chatbot-arena-leaderboard"
ARENA_TABLE = "leaderboard_table_20250804.csv"  # last table the Space published (2025-08-04)

EPOCH_DB_URL = "https://epoch.ai/data/ai-models"
EPOCH_HUB_URL = "https://epoch.ai/benchmarks"

COLS = ["model_raw", "org", "release_date", "open_weights", "params_b", "active_params_b", "training_compute_flop",
        "training_cutoff", "is_reasoning", "base_or_chat", "is_merge_or_finetune", "url",
        "aliases", "family", "is_frontier_at_release", "api_snapshot_id",
        # extra provenance columns (after the required ones)
        "frontier_basis", "eci", "aliases_conflicting", "access", "org_epoch", "release_date_source", "release_date_epoch_db", "first_seen_lmarena", "sources"]

# Orgs the task names explicitly (plus a few other labs with frontier-relevant models). Any Epoch "Language" model
# from these orgs dated 2019+ is included even if Epoch does not mark it notable.
TARGET_ORG = re.compile(
    r"openai|anthropic|google|deepmind|meta ai|facebook|xai|deepseek|alibaba|qwen|mistral|moonshot|zhipu|z\.ai|"
    r"minimax|microsoft|nvidia|amazon|cohere|allen institute|01\.ai|bytedance|baidu|tencent|ibm|ai21|stepfun|xiaomi|"
    r"reka|inflection|perplexity|databricks|mosaicml|snowflake|technology innovation institute|apple|lg ai|upstage|"
    r"baichuan|inception|shanghai ai lab|nous research|ant group|meituan|kuaishou|liquid ai|reflection|"
    r"thinking machines|eleutherai|stability ai|hugging face|salesforce|cerebras|deep cogito|arcee|prime intellect|"
    r"poolside|cursor|cognition|sarvam|huawei|iflytek|sensetime", re.I)

ORG_CANON = [  # first match wins; applied to each comma-separated Epoch org in order
    (r"^(google deepmind|deepmind|google|google research|google brain)$", "Google"),
    (r"^(meta ai|facebook ai research|facebook|meta)$", "Meta"),
    (r"^openai$", "OpenAI"), (r"^anthropic$", "Anthropic"), (r"^xai$", "xAI"), (r"^deepseek$", "DeepSeek"),
    (r"^alibaba", "Alibaba"), (r"^mistral ai$", "Mistral AI"), (r"^moonshot", "Moonshot AI"),
    (r"^z\.ai|zhipu", "Zhipu AI"), (r"^minimax$", "MiniMax"), (r"^microsoft", "Microsoft"),
    (r"^nvidia$", "NVIDIA"), (r"^amazon$", "Amazon"), (r"^cohere", "Cohere"), (r"^allen institute for ai$", "AI2"),
    (r"^01\.ai$", "01.AI"), (r"^bytedance", "ByteDance"), (r"^baidu$", "Baidu"), (r"^tencent$", "Tencent"),
]
PROVIDER_PREFIX = re.compile(
    r"^(openrouter|together|together_ai|fireworks|fireworks_ai|deepinfra|groq|bedrock|vertex_ai|azure|ollama|gemini|"
    r"anthropic|openai|meta|meta-llama|google|qwen|mistralai|mistral|deepseek-ai|deepseek|moonshot|moonshotai|x-ai|"
    r"xai|cohere|cohereforai|coherelabs|ai21|ai21labs|amazon|nvidia|microsoft|allenai|writer|eleutherai|databricks|"
    r"tiiuae|damo|01-ai|zhipuai|thudm|zai-org|chutes|novita|hyperbolic|baidu|tencent|ibm|ibm-granite|minimax|"
    r"minimaxai|stepfun-ai|internlm|upstage|snowflake|lmsys)/", re.I)
GEN_TASK = re.compile(r"Language modeling|Chat|Code generation|Coding|Question answering|Language generation|"
                      r"Mathematical|Quantitative reasoning|Text autocompletion|Agentic|Proof writing|Reasoning", re.I)
# Moving pointers (re-point to new snapshots over time): never used as an alias of a fixed model.
MOVING = re.compile(r"^(deepseek-chat|deepseek-reasoner|chatgpt-4o-latest|gpt-4-turbo|gpt-3\.5-turbo|claude-2|"
                    r"claude-instant-1|.*-latest)$")  # lowercase API pointers only; dated "-latest-YYYYMMDD" are fixed
# Hand-checked LMArena keys whose spelling no rule can map (verified against the registry row's API id, date and
# the LMArena organization). Only names, never numbers. Each target must exist (checked at run time).
CURATED_ARENA = {
    "gemini-pro": "Gemini 1.0 Pro", "gemini-pro-dev-api": "Gemini 1.0 Pro",
    "gemini-1.5-pro-api-0514": "Gemini 1.5 Pro May 2024", "gemini-1.5-flash-api-0514": "Gemini 1.5 Flash",
    "command-r": "Command R 2024-03-11", "command-r-plus": "Command R+", "command-r-plus-08-2024": "Command R+",
    "command-r-08-2024": "c4ai-command-r-08-2024", "command-a-03-2025": "Cohere Command A",
    "c4ai-aya-expanse-32b": "Aya Expanse 32B", "c4ai-aya-expanse-8b": "Aya Expanse 8B",
    "gemma-1.1-7b-it": "Gemma 1.1 7B Instruct", "phi-3-medium-4k-instruct": "phi-3-medium 14B",
    "deepseek-coder-v2": "DeepSeek-Coder-V2 236B", "grok-2-2024-08-13": "Grok-2", "grok-3-preview-02-24": "Grok 3",
    "llama-3.1-tulu-3-70b": "Tulu 3 (Tülu 3) 70B", "llama-3.1-tulu-3-8b": "Tulu 3 8B", "tulu-2-dpo-70b": "Tulu V2 DPO 70B",
    "mistral-small-24b-instruct-2501": "Mistral Small 3", "mistral-small-3.1-24b-instruct-2503": "Mistral Small 3.1",
    "qwen-plus-0125": "Qwen Plus Jan 2025", "olmo-2-0325-32b-instruct": "OLMo 2 32B",
    "llama-3.3-nemotron-49b-super-v1": "Llama Nemotron Super 49B",
    "llama-3.1-nemotron-ultra-253b-v1": "Llama Nemotron Ultra 253B",
    "nvidia-llama-3.3-nemotron-super-49b-v1.5": "Llama Nemotron Super v1.5",
    "nvidia-nemotron-3-nano-30b-a3b-bf16": "Nemotron 3-Nano-30B-A3B",
    "nvidia-nemotron-3-super-120b-a12b": "Nemotron 3 Super",
    "nvidia-nemotron-3-ultra-550b-a55b-nvfp4": "Nemotron 3 Ultra",
    "nvidia-nemotron-3.5-lightning-30b-a3b-nvfp4": "Nemotron 3.5 Lightning",
    "gemma-4-31b": "Gemma 4 31B IT", "chatgpt-4o-latest-20250326": "GPT-4o Mar 2025",
}
EFFORT_SFX = re.compile(r"_(low|medium|high|xhigh|max|minimal|none|unknown|thinking|promax|prounknown|proxhigh|"
                        r"\d+[kK])$")
REASONING_SFX = {"low", "medium", "high", "xhigh", "max", "minimal", "thinking", "promax", "proxhigh", "none"}
EFFORT_PAREN = re.compile(r"\s*\((?:[^()]*\b(?:low|medium|high|xhigh|max|minimal|thinking|unknown|none|\d+k)\b[^()]*)\)\s*$",
                          re.I)
REASONING_NAME = re.compile(r"\b(thinking|reasoner|reasoning|r1|qwq|magistral)\b|^o\d\b|^o\d-|-r1\b|\br1-|deep ?think",
                            re.I)
SNAPSHOT_PAREN = re.compile(r"^(.*?)\s*\(((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]* \d{4})\)$")
DATE_IN_ID = re.compile(r"20\d\d-?\d\d-?\d\d|-\d{4}$|-\d\d-\d\d-20\d\d|-\d{4}-|-(?:0[1-9]|1[0-2])\d\d\b")


# ------------------------------------------------------------------ helpers

def mkey(s, keep_date=True):
    """Identical to pipeline/merge.py:mkey, so alias collisions can be checked exactly as the merge will see them."""
    s = str(s or "").strip().lower()
    s = re.sub(r"^(openai|anthropic|google|meta-llama|meta|mistralai|mistral|deepseek-ai|deepseek|qwen|x-ai|xai|"
               r"microsoft|nvidia|cohere|amazon|01-ai|allenai|moonshotai|zhipuai|thudm|minimax|ai21labs|ai21)/", "", s)
    s = s.replace("_", "-").replace(" ", "-").replace(".", "-")
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"-(latest|preview)$", "", s)
    if not keep_date:
        s = re.sub(r"-?(20\d\d-?\d\d-?\d\d|\d{4}$|\d{2}-\d{2}$)", "", s)
    return re.sub(r"[^a-z0-9]+", "", s)


def isnan(v):
    return v is None or (isinstance(v, float) and v != v) or (isinstance(v, str) and not v.strip())


def first(*vals):
    for v in vals:
        if not isnan(v):
            return v
    return None


def ddate(s):
    if isnan(s):
        return None
    try:
        return pd.Timestamp(str(s)[:10]).date()
    except Exception:
        return None


def canon_org(raw):
    if isnan(raw):
        return ""
    parts = [p.strip() for p in str(raw).split(",") if p.strip()]
    for p in parts:
        for pat, name in ORG_CANON:
            if re.search(pat, p, re.I):
                return name
    return parts[0] if parts else ""


def fnum(v, scale=1.0):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return ""
    if f != f or f <= 0:
        return ""
    x = f / scale
    return f"{x:.6g}"


def first_url(s):
    if isnan(s):
        return ""
    m = re.search(r"https?://\S+", str(s))
    return m.group(0).rstrip(",;") if m else ""


def get(url, dest, tries=4):
    for i in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=120)
            if r.status_code == 200:
                dest.write_bytes(r.content)
                return True
            print("HTTP", r.status_code, url)
        except requests.RequestException as e:
            print("error", url, e)
        time.sleep(15 * (i + 1))
    return False


# ------------------------------------------------------------------ download

def download():
    EPOCH.mkdir(parents=True, exist_ok=True)
    ARENA.mkdir(parents=True, exist_ok=True)
    log = {"fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    for fn, url in EPOCH_ZIPS.items():
        if get(url, EPOCH / fn):
            sub = EPOCH / fn.replace(".zip", "")
            sub.mkdir(exist_ok=True)
            with zipfile.ZipFile(EPOCH / fn) as z:
                for n in z.namelist():  # extract only plain relative paths
                    if n.startswith("/") or ".." in Path(n).parts:
                        continue
                    z.extract(n, sub)
            log[fn] = url
    try:
        from huggingface_hub import HfApi, hf_hub_download
        sha = HfApi().dataset_info(ARENA_DS).sha
        for f in ARENA_DS_FILES:
            hf_hub_download(ARENA_DS, f, repo_type="dataset", revision=sha, local_dir=str(ARENA))
        log["lmarena_dataset_sha"] = sha
        ssha = HfApi().space_info(ARENA_SPACE).sha
        hf_hub_download(ARENA_SPACE, ARENA_TABLE, repo_type="space", revision=ssha, local_dir=str(ARENA / "space"))
        log["lmarena_space_sha"] = ssha
    except Exception as e:  # rate limits (HTTP 429) are common when many collectors run at once
        print("LMArena download failed, keeping cached copy:", e)
        log["lmarena_error"] = str(e)[:300]
    (RAW / "fetch_log.json").write_text(json.dumps(log, indent=1))


# ------------------------------------------------------------------ load sources

def load_hub():
    m = pd.read_csv(EPOCH / "benchmark_data" / "model_metadata.csv")
    m = m.dropna(subset=["model_group"])
    groups = {}
    for g, d in m.groupby("model_group", sort=False):
        vers = [v for v in d["model_version"].dropna().astype(str)]
        suffixes = [EFFORT_SFX.search(v).group(1) for v in vers if EFFORT_SFX.search(v)]
        bases = []
        for v in vers:
            b = EFFORT_SFX.sub("", v)
            if b not in bases:
                bases.append(b)
        disp = []
        for n in d["display_name"].dropna().astype(str):
            n2 = EFFORT_PAREN.sub("", n).strip()
            for x in (n2,):
                if x and x not in disp:
                    disp.append(x)
        dates = sorted(x for x in d["date"].dropna().astype(str))
        groups[g] = dict(
            name=g, versions=vers, bases=bases, suffixes=suffixes, display=disp,
            date=dates[0] if dates else None, n_dates=len(set(dates)),
            org=first(*d["organization"].tolist()), access=first(*d["accessibility"].tolist()),
            compute=first(*d["training_compute_flop"].tolist()))
    # hub housekeeping: placeholder groups ("test", "test2", ...) are dropped; a group whose name carries an effort
    # suffix ("glm-4.7-flash_none") is folded into its base group when that exists
    for g in list(groups):
        if re.match(r"^test\d*$", g, re.I):
            del groups[g]
            continue
        b = EFFORT_SFX.sub("", g)
        if b != g and b in groups:
            src, dst = groups.pop(g), groups[b]
            for key in ("versions", "bases", "suffixes", "display"):
                dst[key] += [x for x in src[key] if x not in dst[key]]
            dst["date"] = dst["date"] or src["date"]
    return groups


def load_db():
    a = pd.read_csv(EPOCH / "ai_models" / "all_ai_models.csv", low_memory=False)
    a["Model"] = a["Model"].astype(str).str.strip()
    a["_date"] = a["Publication date"].map(ddate)
    return a


def load_eci():
    e = pd.read_csv(EPOCH / "benchmark_data" / "epoch_capabilities_index" / "eci_scores.csv")
    e["_date"] = e["date"].map(ddate)
    return e


def load_arena():
    f = ARENA / "text" / "full-00000-of-00001.parquet"
    if not f.exists():
        return None, None
    t = pq.read_table(f, columns=["model_name", "organization", "license", "rating", "category",
                                  "leaderboard_publish_date"]).to_pandas()
    t = t[t["category"] == "overall"].copy()
    t["_date"] = t["leaderboard_publish_date"].map(ddate)
    sc = None
    fs = ARENA / "text_style_control" / "full-00000-of-00001.parquet"
    if fs.exists():
        sc = pq.read_table(fs, columns=["model_name", "rating", "category", "leaderboard_publish_date"]).to_pandas()
        sc = sc[sc["category"] == "overall"].copy()
        sc["_date"] = sc["leaderboard_publish_date"].map(ddate)
    t.attrs["style_control"] = sc
    tab = None
    tf = ARENA / "space" / ARENA_TABLE
    if tf.exists():
        tab = pd.read_csv(tf)
    return t, tab


# ------------------------------------------------------------------ derived fields

FAMILY_RULES = [
    (r"^(o\d)(?:\b|-)", lambda m: m.group(1)),
    (r"^gpt-?(\d(?:\.\d+)?o?)", lambda m: "GPT-" + m.group(1)),
    (r"^chatgpt", lambda m: "GPT-4o"),
    (r"^claude[ -](?:(?:opus|sonnet|haiku|fable|mythos|instant)[ -])?(\d(?:[.-]\d)?)", lambda m: "Claude " + m.group(1).replace("-", ".")),
    (r"^claude[ -](\d(?:\.\d)?)", lambda m: "Claude " + m.group(1)),
    (r"^claude( instant)?$|^claude-(v1|instant-1)", lambda m: "Claude 1"),
    (r"^code ?llama", lambda m: "Code Llama"),
    (r"^(?:cohere )?command(?! ?[ra]\b)", lambda m: "Command"),
    (r"^(?:amazon )?titan", lambda m: "Titan"),
    (r"^(starcoder|wizardlm|wizardcoder|zephyr|llemma|stablelm|stable beluga|idefics|llava|instructblip|codegen|"
     r"xgen|skywork|jais)", lambda m: {"starcoder": "StarCoder", "wizardlm": "WizardLM", "wizardcoder": "WizardCoder",
                                       "zephyr": "Zephyr", "llemma": "Llemma", "stablelm": "StableLM",
                                       "stable beluga": "Stable Beluga", "idefics": "IDEFICS", "llava": "LLaVA",
                                       "instructblip": "InstructBLIP", "codegen": "CodeGen", "xgen": "XGen",
                                       "skywork": "Skywork", "jais": "Jais"}[m.group(1)]),
    (r"^(?:qwen-vl|qwen-\d|tongyi qianwen)", lambda m: "Qwen"),
    (r"^gemini[ -](\d(?:\.\d)?)", lambda m: "Gemini " + m.group(1)),
    (r"^gemma[ -]?(\d(?:\.\d)?n?)", lambda m: "Gemma " + m.group(1)),
    (r"^(?:meta[ -])?llama[ -]?(\d(?:\.\d)?)", lambda m: "Llama " + m.group(1)),
    (r"^llama(?![ -]?\d)", lambda m: "LLaMA"),
    (r"^qwen[ -]?(\d(?:\.\d+)?)", lambda m: "Qwen" + m.group(1)),
    (r"^qwq", lambda m: "QwQ"),
    (r"^deepseek[ -]?(v\d(?:\.\d)?|r\d|coder|llm|math|vl\d?|prover)", lambda m: "DeepSeek-" + {"coder": "Coder", "llm": "LLM", "math": "Math", "prover": "Prover"}.get(m.group(1), m.group(1).upper())),
    (r"^grok[ -]?(\d(?:\.\d)?)", lambda m: "Grok " + m.group(1)),
    (r"^(mistral (?:large|medium|small)|ministral|mixtral|codestral|magistral|devstral|pixtral|mathstral)",
     lambda m: m.group(1).title()),
    (r"^mistral", lambda m: "Mistral"),
    (r"^kimi[ -]?(k\d(?:\.\d)?|\d(?:\.\d)?)?", lambda m: "Kimi " + (m.group(1) or "").upper() if m.group(1) else "Kimi"),
    (r"^(?:chat)?glm[ -]?(\d(?:\.\d)?)", lambda m: "GLM-" + m.group(1)),
    (r"^minimax[ -]?(m\d|text-\d+|abab\d+(?:\.\d)?)?", lambda m: "MiniMax " + (m.group(1) or "").upper() if m.group(1) else "MiniMax"),
    (r"^phi[ -]?(\d(?:\.\d)?)", lambda m: "Phi-" + m.group(1)),
    (r"^(?:llama[ -]?\d?(?:\.\d)?[ -])?nemotron", lambda m: "Nemotron"),
    (r"^(?:amazon )?nova[ -]?(\d(?:\.\d)?)?", lambda m: "Nova " + m.group(1) if m.group(1) else "Nova"),
    (r"^command[ -]?(r|a)?", lambda m: "Command " + m.group(1).upper() if m.group(1) else "Command"),
    (r"^(olmo|tulu|molmo)[ -]?(\d)?", lambda m: m.group(1).upper().replace("TULU", "Tulu").replace("MOLMO", "Molmo") + (" " + m.group(2) if m.group(2) else "")),
    (r"^yi[ -](lightning|large|\d(?:\.\d)?)?", lambda m: "Yi" + (" " + m.group(1) if m.group(1) else "")),
    (r"^(?:doubao[ -])?seed[ -]?(\d(?:\.\d)?)", lambda m: "Seed " + m.group(1)),
    (r"^ernie[ -]?(\d(?:\.\d)?)?", lambda m: "ERNIE " + (m.group(1) or "")),
    (r"^(palm) ?(\d)?", lambda m: "PaLM" + (" " + m.group(2) if m.group(2) else "")),
    (r"^(gopher|chinchilla|lamda|bard|flan|t5|ul2|bloom|opt|falcon|mpt|dbrx|jamba|granite|reka|inflection|"
     r"step|hunyuan|baichuan|internlm|muse|mercury|gpt-?j|gpt-?neox|pythia|vicuna|alpaca)",
     lambda m: {"opt": "OPT", "bloom": "BLOOM", "internlm": "InternLM", "dbrx": "DBRX", "mpt": "MPT", "ul2": "UL2",
                "t5": "T5", "lamda": "LaMDA", "gpt-j": "GPT-J", "gptj": "GPT-J", "gpt-neox": "GPT-NeoX",
                "gptneox": "GPT-NeoX"}.get(m.group(1), m.group(1).title())),
]


def family_of(name):
    s = str(name).strip()
    low = s.lower()
    for pat, fn in FAMILY_RULES:
        m = re.search(pat, low)
        if m:
            try:
                return fn(m).strip()
            except Exception:
                return ""
    return ""


def base_or_chat(name, aliases, access, release_date="", reasoning=False):
    txt = " ".join([name] + aliases).lower()
    if str(access or "").startswith("API") and release_date and release_date < "2022-01-01":
        return "base"  # API models before InstructGPT (Jan 2022) were plain completion models (davinci, Jurassic-1)
    if re.search(r"(^|[-_ ])base($|[-_ ])", txt) and not re.search(r"instruct|chat|-it\b", name.lower()):
        return "base"
    if re.search(r"instruct|chat|-it\b|[-_ ]it[-_ ]|thinking|turbo|assistant|sonnet|opus|haiku|claude|gemini|grok|"
                 r"gpt-?4|gpt-?5|gpt-3\.5|\bo\d\b", txt):
        return "chat"
    if str(access or "").startswith(("API", "Hosted", "Limited")) or reasoning:
        return "chat"
    return "unknown"


# ------------------------------------------------------------------ build

def main():
    if "--offline" not in sys.argv:
        download()
    hub = load_hub()
    db = load_db()
    eci = load_eci()
    arena, table = load_arena()
    log = defaultdict(list)

    # ---- index the Epoch models database
    db_by_name = {}
    for i, r in db.iterrows():
        db_by_name.setdefault(r["Model"], i)
    db_by_key = defaultdict(list)
    for i, r in db.iterrows():
        db_by_key[mkey(r["Model"])].append(i)
    name_to_db = {r["Model"]: i for i, r in db.iterrows()}

    rows = []  # dicts
    used_db = set()

    def db_match(g):
        name = g["name"]
        if name in db_by_name:
            return db_by_name[name], "exact"
        ks = db_by_key.get(mkey(name), [])
        if len(ks) == 1 and "(" not in name:
            return ks[0], "key"
        m = SNAPSHOT_PAREN.match(name)
        if m and m.group(1) in db_by_name and g["date"]:
            i = db_by_name[m.group(1)]
            d0, d1 = db.at[i, "_date"], ddate(g["date"])
            if isinstance(d0, dt.date) and d1 and abs((d0 - d1).days) <= 10:
                return i, "base_name_same_date"
        return None, None

    # ---- 1. Epoch Benchmarking Hub model groups (the models with Epoch-run scores)
    for g in hub.values():
        i, how = db_match(g)
        r = dict(hub=g, db=i, how=how)
        if i is not None:
            used_db.add(i)
        rows.append(r)

    # ---- 2. Epoch AI models database: other Language models 2019+
    for i, r in db.iterrows():
        if i in used_db:
            continue
        d = r["_date"]
        if not isinstance(d, dt.date) or d < dt.date(2019, 1, 1):
            continue
        if "Language" not in str(r["Domain"]):
            continue
        notable = not isnan(r.get("Notability criteria"))
        frontier = str(r.get("Frontier model")) == "True"
        target = bool(TARGET_ORG.search(str(r["Organization"])))
        if not (notable or frontier or target):
            continue
        if str(r.get("Model accessibility")) == "Unreleased" and not (notable or frontier):
            continue
        task = str(r.get("Task") if not isnan(r.get("Task")) else "")
        if task and not GEN_TASK.search(task):
            continue  # embedding, OCR, ASR, robotics, image generation ... (not scored on LLM benchmarks)
        try:
            params = float(r.get("Parameters"))
        except (TypeError, ValueError):
            params = float("nan")
        if d < dt.date(2022, 1, 1) and not frontier and not (params >= 1e9):
            continue  # pre-2022 research LMs under 1B params (or unknown size): BERT/Transformer-XL era
        rows.append(dict(hub=None, db=i, how="db_only"))
        used_db.add(i)

    # ---- assemble basic fields
    out = []
    for r in rows:
        g, i = r["hub"], r["db"]
        d = db.loc[i] if i is not None else None
        o = {c: "" for c in COLS}
        names = []
        if g is not None:
            hub_date = g["date"]
            o["model_raw"] = g["name"]
            if d is not None and r["how"] == "base_name_same_date":
                o["model_raw"] = d["Model"]  # e.g. hub "GPT-4o (May 2024)" == database "GPT-4o"
            names += [g["name"]] + g["display"] + g["bases"] + g["versions"]
            o["org_epoch"] = first(g["org"], d["Organization"] if d is not None else None) or ""
            o["access"] = first(g["access"], d["Model accessibility"] if d is not None else None) or ""
            db_date = d["_date"] if d is not None and isinstance(d["_date"], dt.date) else None
            o["release_date"] = hub_date or (db_date.isoformat() if db_date else "")
            o["release_date_source"] = "epoch_hub" if hub_date else ("epoch_db" if db_date else "")
            if hub_date and db_date and abs((ddate(hub_date) - db_date).days) > 7:
                log["date_conflicts"].append((o["model_raw"], hub_date, db_date.isoformat(), "hub vs database"))
                o["release_date_epoch_db"] = db_date.isoformat()
            if g["n_dates"] > 1:
                log["hub_multi_dates"].append((g["name"], g["date"]))
            o["training_compute_flop"] = fnum(first(d["Training compute (FLOP)"] if d is not None else None, g["compute"]))
            o["sources"] = "epoch_hub" + ("|epoch_db" if d is not None else "")
        else:
            o["model_raw"] = d["Model"]
            o["org_epoch"] = d["Organization"] if not isnan(d["Organization"]) else ""
            o["access"] = d["Model accessibility"] if not isnan(d["Model accessibility"]) else ""
            o["release_date"] = d["_date"].isoformat()
            o["release_date_source"] = "epoch_db"
            o["training_compute_flop"] = fnum(d["Training compute (FLOP)"])
            o["sources"] = "epoch_db"
        if d is not None:
            names.append(d["Model"])
            o["params_b"] = fnum(d["Parameters"], 1e9)
            o["active_params_b"] = fnum(d["Active parameters"], 1e9)
            o["url"] = first_url(d["Link"])
            base = d.get("Base model")
            if not isnan(base):
                bi = name_to_db.get(str(base).strip())
                borg = canon_org(db.at[bi, "Organization"]) if bi is not None else None
                o["is_merge_or_finetune"] = "1" if (borg and borg != canon_org(d["Organization"])) else "0"
            else:
                o["is_merge_or_finetune"] = "0"
            o["_epoch_frontier"] = str(d.get("Frontier model")) == "True"
        else:
            o["_epoch_frontier"] = False
        o["org"] = canon_org(o["org_epoch"])
        acc = o["access"]
        o["open_weights"] = "1" if acc.startswith("Open weights") else ("0" if acc else "")
        o["_names"] = names
        o["_hub"] = g
        out.append(o)

    # ---- canonical names unique under merge.mkey
    keycount = Counter(mkey(o["model_raw"]) for o in out)
    for o in out:
        k = mkey(o["model_raw"])
        if keycount[k] > 1:
            m = SNAPSHOT_PAREN.match(o["model_raw"]) or re.match(r"^(.*?)\s*\((.+)\)$", o["model_raw"])
            if m:
                new = f"{m.group(1)} {m.group(2)}"
                log["renamed"].append((o["model_raw"], new))
                o["model_raw"] = new
    # remaining duplicates. (a) a name that differs only by "preview"/"latest" (merge.mkey drops that suffix):
    # suffix the release date so both rows survive; (b) true duplicates (same model under two spellings, or a
    # database row duplicating a hub group): merge into the first row (hub rows come first).
    groups_k = defaultdict(list)
    for j, o in enumerate(out):
        groups_k[mkey(o["model_raw"])].append(j)
    drop = set()
    for k, js in groups_k.items():
        if len(js) < 2:
            continue
        for j in js:
            o = out[j]
            if re.search(r"[-_ ](preview|latest)$", o["model_raw"], re.I) and o["release_date"]:
                new = f"{o['model_raw']} {o['release_date']}"
                log["renamed"].append((o["model_raw"], new))
                o["model_raw"] = new
        rest = [j for j in js if mkey(out[j]["model_raw"]) == k]
        # distinct models that merge.mkey conflates ("Command R" vs "Command R+", "OPT-1.3B" vs "opt-13b"):
        # give the later ones another of their own names (an API id / version string), else append the date
        strict = lambda x: re.sub(r"[^a-z0-9.+]", "", x.lower())
        if rest:
            s0 = strict(out[rest[0]]["model_raw"])
            for j in list(rest[1:]):
                o = out[j]
                if strict(o["model_raw"]) == s0:
                    continue
                taken = {mkey(x["model_raw"]) for x in out}
                alt = next((n for n in o["_names"] if n and mkey(n) and mkey(n) not in taken and not MOVING.match(n)
                            and not EFFORT_SFX.search(n)), None)
                new = alt or f"{o['model_raw']} {o['release_date']}"
                log["renamed"].append((o["model_raw"], new, "merge.mkey conflates it with " + out[rest[0]]["model_raw"]))
                o["_names"].append(o["model_raw"])
                o["model_raw"] = new
                rest.remove(j)
        keep = rest[0] if rest else None
        for j in rest[1:]:
            a, b = out[keep], out[j]
            log["merged_duplicate_name"].append((b["model_raw"], b["release_date"], b["sources"], "->", a["model_raw"], a["release_date"]))
            a["_names"] += [b["model_raw"]] + b["_names"]
            for c in ("params_b", "active_params_b", "training_compute_flop", "url", "is_merge_or_finetune", "release_date"):
                if not a[c] and b[c]:
                    a[c] = b[c]
            drop.add(j)
    out = [o for j, o in enumerate(out) if j not in drop]
    assert len({mkey(o["model_raw"]) for o in out}) == len(out)

    # ---- api_snapshot_id
    for o in out:
        g = o["_hub"]
        if g is None or not g["bases"]:
            continue
        acc = o["access"]
        cands = [b for b in g["bases"] if not MOVING.match(b) and "/" not in b]
        if not cands:
            continue
        nk = mkey(re.sub(r"\(.*?\)", "", g["name"]))

        def score(b):
            bk = mkey(b, keep_date=False)
            pre = 0
            while pre < min(len(bk), len(nk)) and bk[pre] == nk[pre]:
                pre += 1
            rd = (g["date"] or "").replace("-", "")
            date_hit = bool(rd) and (rd in b.replace("-", "") or rd[4:8] in b.replace("-", "")
                                     or f"{rd[4:6]}-{rd[6:8]}-{rd[:4]}" in b)
            return (date_hit, bool(DATE_IN_ID.search(b)), pre, -len(b))
        best = max(cands, key=score)
        api_like = acc.startswith(("API", "Hosted", "Limited")) or bool(DATE_IN_ID.search(best))
        if api_like and best == best.lower():
            o["api_snapshot_id"] = best

    # ---- LMArena: aliases, first appearance, licence, cutoff
    alias_owner = {}
    for idx, o in enumerate(out):
        for n in [o["model_raw"]] + o["_names"]:
            k = mkey(n)
            if k:
                alias_owner.setdefault(k, set()).add(idx)
    org_of = [o["org"].lower() for o in out]

    canon_key = {mkey(o["model_raw"]): idx for idx, o in enumerate(out)}
    canon_name = {o["model_raw"]: idx for idx, o in enumerate(out)}
    missing = [v for v in CURATED_ARENA.values() if v not in canon_name]
    if missing:
        print("WARNING curated LMArena targets missing from registry:", missing)
        log["curated_target_missing"] = [(m,) for m in missing]
    nodate_idx = defaultdict(set)
    for idx, o in enumerate(out):
        for n in [o["model_raw"]] + o["_names"]:
            k2 = mkey(n, keep_date=False)
            if k2:
                nodate_idx[k2].add(idx)

    def lookup(k):
        if not k:
            return None
        if k in canon_key:
            return canon_key[k]
        cand = alias_owner.get(k)
        if cand and len(cand) == 1:
            return next(iter(cand))
        return None

    ORG_ALIAS = {"zai": "zhipu", "thudm": "zhipu", "zhipuai": "zhipu", "allenai": "ai2", "allenaiuw": "ai2",
                 "microsoftai": "microsoft", "qwen": "alibaba", "googledeepmind": "google", "deepmind": "google",
                 "metaai": "meta", "facebook": "meta", "metallama": "meta", "mistralai": "mistral",
                 "moonshotai": "moonshot", "deepseekai": "deepseek", "nvidiacorporation": "nvidia"}

    def same_org(j, aorg):
        aorg = re.sub(r"[^a-z0-9]", "", str(aorg or "").lower())
        oo = re.sub(r"[^a-z0-9]", "", org_of[j])
        aorg = ORG_ALIAS.get(aorg, aorg)
        oo = ORG_ALIAS.get(oo, oo)
        return bool(aorg and oo and (aorg[:4] in oo or oo[:4] in aorg))

    def org_ok(j, aorg):  # unknown org: accept; known org: must agree
        return isnan(aorg) or same_org(j, aorg)

    # effort / thinking-mode words only; a bare "-200K" is often a different checkpoint (context length), and
    # "-Reasoning" is a separate model for several families (Nemotron-H, Phi-4), so neither is stripped
    EFF = re.compile(r"(?:[-_ ](?:thinking|no-thinking|non-thinking|nothink|think|high|low|medium|xhigh|max|"
                     r"minimal)(?:[-_ ]effort)?(?:[-_ ]?\d+k)?)+$", re.I)
    INSTR = re.compile(r"(?:[-_ ](?:instruct|chat|it|bf16|fp8|hf|v0\.1|v1))+$", re.I)
    PAREN_EFF = re.compile(r"\s*\((?:[^()]*(?:thinking|effort)[^()]*|high|low|medium|xhigh|max|minimal|none)\)$", re.I)

    def plus_ok(name, j):
        a = "+" in re.sub(r"\(.*?\)", "", name)
        b = "+" in out[j]["model_raw"]
        return a == b

    def arena_match(name, aorg):
        name = str(name)
        if name in CURATED_ARENA and CURATED_ARENA[name] in canon_name:
            return canon_name[CURATED_ARENA[name]], "curated"
        j, how = _arena_match(name, aorg)
        if j is not None and not plus_ok(name, j):
            return None, None
        return j, how

    def direct(name):
        if "(" in name:
            j = lookup(mkey(re.sub(r"\s*\(([^()]*)\)", r"-\1", name)))
            if j is not None:
                return j, "paren_as_suffix"
        j = lookup(mkey(name))
        return (j, "exact") if j is not None else (None, None)

    def _arena_match(name, aorg):
        # "GPT-4o (2024-08-06)" -> "GPT-4o-2024-08-06": a parenthetical often carries the snapshot
        j, how = direct(name)
        if j is not None:
            return j, how
        v = re.sub(r"\s+-\s+provider adapter.*$", "", name, flags=re.I)
        had_prefix = bool(PROVIDER_PREFIX.match(v))
        while PROVIDER_PREFIX.match(v):  # inference-provider / developer prefixes only (a user/org prefix such as
            v = PROVIDER_PREFIX.sub("", v, count=1)  # "GradientAI/" marks a fine-tune and is not stripped)
        if MOVING.match(v):
            return None, None
        v = re.sub(r"^(openai|anthropic|google|meta|deepseek|mistral|xai|alibaba|amazon|microsoft|nvidia|cohere)[ -]+(?=\w)",
                   "", v, flags=re.I)
        if v != name:
            j, how = direct(v)
            if j is not None and org_ok(j, aorg):
                return j, "prefix_stripped"
        base = EFF.sub("", PAREN_EFF.sub("", v))
        if base != v:
            j, how = direct(base)
            if j is not None and org_ok(j, aorg):
                return j, "effort_stripped"
        b2 = INSTR.sub("", re.sub(r"-turbo$", "", base, flags=re.I) if had_prefix else base)
        if b2 != base and not isnan(aorg):
            j, how = direct(b2)
            if j is not None and same_org(j, aorg):
                return j, "instruct_stripped_same_org"
        # No date-stripped matching: it maps later snapshots (qwen-max-0919, reka-core-20240904) onto an earlier
        # row, which would date their scores too early in the temporal analysis.
        return None, None

    arena_hits = defaultdict(list)  # row idx -> [(name, how)]
    arena_first = {}
    unmatched = []
    if arena is not None:
        firsts = arena.groupby("model_name")["_date"].min()
        orgs = arena.groupby("model_name")["organization"].agg(lambda s: first(*s.tolist()))
        lic = arena.groupby("model_name")["license"].agg(lambda s: first(*s.tolist()))
        nsnap = arena.groupby("model_name")["_date"].nunique()
        for name in firsts.index:
            idx, how = arena_match(name, orgs[name])
            if idx is None:
                unmatched.append((name, orgs[name], firsts[name], nsnap[name], lic[name]))
                continue
            arena_hits[idx].append((name, how))
            if how not in ("exact", "paren_as_suffix"):
                log["lmarena_nonexact_matches"].append((name, how, out[idx]["model_raw"]))
            fd = firsts[name]
            if idx not in arena_first or fd < arena_first[idx]:
                arena_first[idx] = fd
            if not out[idx]["open_weights"] and isinstance(lic[name], str):
                out[idx]["_arena_license"] = lic[name]

    # leaderboard table: key -> display name + knowledge cutoff
    if table is not None:
        for _, t in table.iterrows():
            key = str(t["key"])
            idx, how = arena_match(key, t.get("Organization"))
            if idx is None:
                continue
            arena_hits[idx].append((key, "table_key"))
            disp = str(t["Model"])
            if mkey(disp) == mkey(key) or mkey(disp) in alias_owner and alias_owner[mkey(disp)] == {idx} \
                    or mkey(disp) not in alias_owner:
                arena_hits[idx].append((disp, "table_display"))
            kc = str(t.get("Knowledge cutoff date") or "")
            mm_ = re.match(r"^(20\d\d)/(\d{1,2})$", kc.strip())
            if mm_ and not out[idx]["training_cutoff"]:
                out[idx]["training_cutoff"] = f"{mm_.group(1)}-{int(mm_.group(2)):02d}"
            lic = str(t.get("License") or "")
            if not out[idx]["open_weights"] and lic:
                out[idx]["_arena_license"] = lic

    # ---- names written by the other collectors (data/normalized/*.csv, data/meta/models_*.csv): add the ones that
    # need a rule to resolve (merge.mkey alone would miss them) as aliases, so the merge maps them to the right row.
    OFFICIAL_HF = re.compile(r"^(meta-llama|mistralai|qwen|google|microsoft|deepseek-ai|01-ai|allenai|nvidia|coherefor"
                             r"ai|coherelabs|thudm|zai-org|moonshotai|minimaxai|xai-org|openai|ibm-granite|tiiuae|"
                             r"internlm|baichuan-inc|stepfun-ai|tencent|apple|ai21labs|databricks|snowflake|upstage)/",
                             re.I)
    other = {}
    for f in sorted((ROOT / "data" / "normalized").glob("*.csv")):
        try:
            d = pd.read_csv(f, usecols=["source", "model_raw", "model_org"], dtype=str).drop_duplicates()
        except Exception:
            continue
        for src, n, org in zip(d["source"], d["model_raw"], d["model_org"]):
            if isnan(n) or (str(src).startswith("openllm") and not OFFICIAL_HF.match(str(n))):
                continue
            other.setdefault(str(n).strip(), (org, src))
    for f in sorted((ROOT / "data" / "meta").glob("models_*.csv")):
        if f.name in ("models_registry.csv",):
            continue
        try:
            d = pd.read_csv(f, usecols=["model_raw", "org"], dtype=str).drop_duplicates()
        except Exception:
            continue
        src = f.stem
        for n, org in zip(d["model_raw"], d["org"]):
            if isnan(n) or (src == "models_openllm" and not OFFICIAL_HF.match(str(n))):
                continue
            other.setdefault(str(n).strip(), (org, src))
    n_other = 0
    for name, (org, src) in other.items():
        if lookup(mkey(name)) is not None or name in canon_name:
            continue  # merge resolves it already
        idx, how = arena_match(name, org)
        if idx is None:
            continue
        out[idx]["_names"].append(name)
        n_other += 1
        log["leaderboard_alias_matches"].append((name, src, how, out[idx]["model_raw"]))
    print("aliases added from other collectors' names:", n_other, "of", len(other), "names scanned")

    for idx, o in enumerate(out):
        if idx in arena_first:
            o["first_seen_lmarena"] = arena_first[idx].isoformat()
            o["sources"] += "|lmarena"
            rd = ddate(o["release_date"])
            if rd and (rd - arena_first[idx]).days > 14:
                log["arena_before_release"].append((o["model_raw"], o["release_date"], o["first_seen_lmarena"]))
        o["_names"] += [n for n, _ in arena_hits.get(idx, [])]
        if not o["open_weights"] and o.get("_arena_license"):
            o["open_weights"] = "0" if o["_arena_license"].strip().lower() == "proprietary" else "1"

    # ---- aliases: dedupe, drop moving pointers, resolve cross-row collisions under mkey
    claims = defaultdict(set)
    for idx, o in enumerate(out):
        for n in o["_names"]:
            n = str(n).strip()
            if n and n != o["model_raw"] and mkey(n):
                claims[mkey(n)].add(idx)
    canon_key = {mkey(o["model_raw"]): idx for idx, o in enumerate(out)}
    forced = {}  # curated names: their key goes to the curated row
    for idx, o in enumerate(out):
        for n, how in arena_hits.get(idx, []):
            if how == "curated":
                forced.setdefault(mkey(n), idx)

    def earliest_claim(k):
        if k in forced:
            return forced[k]
        return min(claims[k], key=lambda j: (out[j]["release_date"] or "9999", j))

    for idx, o in enumerate(out):
        al, conf, seen = [], [], {o["model_raw"]}
        for n in o["_names"]:
            n = str(n).strip()
            if not n or n in seen:
                continue
            seen.add(n)
            if MOVING.match(n):
                log["moving_alias_dropped"].append((o["model_raw"], n))
                continue
            k = mkey(n)
            if not k:
                continue
            owner = canon_key.get(k)
            if owner is not None and owner != idx:
                log["alias_collision_dropped"].append((o["model_raw"], n, out[owner]["model_raw"]))
                conf.append(n.replace("|", "/"))
                continue
            size_paren = bool(re.search(r"\([^()]*\b\d+(?:\.\d+)?\s*[BbMm]\b[^()]*\)", n))
            if owner is None and len(claims[k]) > 1 and (earliest_claim(k) != idx or size_paren):
                log["alias_collision_dropped"].append((o["model_raw"], n, "|".join(out[j]["model_raw"] for j in sorted(claims[k]) if j != idx)))
                conf.append(n.replace("|", "/"))
                continue
            al.append(n.replace("|", "/"))
        o["aliases"] = "|".join(al)
        o["aliases_conflicting"] = "|".join(conf)

    # ---- is_reasoning, base_or_chat, family
    for o in out:
        g = o["_hub"]
        allnames = [o["model_raw"]] + o["aliases"].split("|")
        reasoning = False
        if g is not None and any(s in REASONING_SFX or re.match(r"\d+[kK]$", s) for s in g["suffixes"]):
            reasoning = True
        if any(REASONING_NAME.search(n) for n in allnames if n):
            reasoning = True
        rd = ddate(o["release_date"])
        if reasoning:
            o["is_reasoning"] = "1"
        elif rd and rd < dt.date(2024, 9, 12):  # o1-preview (2024-09-12) was the first public reasoning model
            o["is_reasoning"] = "0"
        o["base_or_chat"] = base_or_chat(o["model_raw"], o["aliases"].split("|"), o["access"], o["release_date"],
                                         o["is_reasoning"] == "1")
        o["family"] = family_of(o["model_raw"]) or next((family_of(a) for a in o["aliases"].split("|") if family_of(a)), "")

    # ---- is_frontier_at_release
    eci_map = dict(zip(eci["Model"], zip(eci["eci"], eci["_date"])))
    eci_list = [(v, d) for v, d in zip(eci["eci"], eci["_date"]) if d is not None and v == v]
    # LMArena position at the model's first appearance. Only Bradley-Terry era snapshots (2024-01-09 on) with at
    # least ARENA_MIN_POOL models count: several 2023 snapshots list only a subset (e.g. open models only).
    # From 2024-08-28 the style-control board (LMArena's default view since 2025-05-16) is used when it exists.
    ARENA_MIN_POOL = 50
    arena_rank = {}
    if arena is not None:
        def ranks(df):
            df = df.dropna(subset=["rating"]).copy()
            n = df.groupby("leaderboard_publish_date")["rating"].transform("size")
            df = df[n >= ARENA_MIN_POOL]
            df = df[df["_date"].map(lambda d: d is not None and d >= dt.date(2024, 1, 9))]
            df["pos"] = df.groupby("leaderboard_publish_date")["rating"].rank(ascending=False, method="min")
            return df
        plain = ranks(arena)
        scdf = arena.attrs.get("style_control")
        scr = ranks(scdf) if scdf is not None else None
        sc_lookup = {}
        if scr is not None:
            sc_lookup = {(m, d): p for m, d, p in zip(scr["model_name"], scr["leaderboard_publish_date"], scr["pos"])}
        firstseen = arena.sort_values("_date").drop_duplicates("model_name")
        fs_map = dict(zip(firstseen["model_name"], firstseen["leaderboard_publish_date"]))
        pl = plain.sort_values("_date").drop_duplicates("model_name")
        for m, d, p, dd in zip(pl["model_name"], pl["leaderboard_publish_date"], pl["pos"], pl["_date"]):
            if fs_map.get(m) != d:
                continue  # model first appeared in an excluded (partial / pre-2024) snapshot
            if (m, d) in sc_lookup:
                arena_rank[m] = (sc_lookup[(m, d)], dd, "style_control")
            else:
                arena_rank[m] = (p, dd, "no_style_control")
    MIN_POOL = 30
    for idx, o in enumerate(out):
        hubname = o["_hub"]["name"] if o["_hub"] is not None else None
        e = eci_map.get(hubname) or eci_map.get(o["model_raw"])
        rd = ddate(o["release_date"])
        if e is not None:
            o["eci"] = f"{e[0]:.2f}"
        if e is not None and rd:
            pool = [v for v, d in eci_list if d <= rd]
            if len(pool) >= MIN_POOL:
                rank = 1 + sum(1 for v in pool if v > e[0])
                o["is_frontier_at_release"] = "1" if rank <= 5 else "0"
                o["frontier_basis"] = f"eci_rank={rank}/{len(pool)}"
                continue
        best = None
        first_any = arena_first.get(idx)
        for n, _ in arena_hits.get(idx, []):
            if n in arena_rank:
                p, d, kind = arena_rank[n]
                if best is None or d < best[1]:
                    best = (p, d, kind)
        if best is not None and first_any is not None and best[1] == first_any:  # the row's first arena appearance
            o["is_frontier_at_release"] = "1" if best[0] <= 5 else "0"
            o["frontier_basis"] = f"lmarena_first_snapshot_pos={int(best[0])}@{best[1].isoformat()}({best[2]})"
            continue
        if o["_epoch_frontier"]:
            o["is_frontier_at_release"] = "1"
            o["frontier_basis"] = "epoch_frontier_flag"
        elif o["training_compute_flop"] and "epoch_db" in o["sources"]:
            o["is_frontier_at_release"] = "0"
            o["frontier_basis"] = "not_in_epoch_frontier_list(compute_known)"

    # ---- write
    out = [o for o in out if not o["release_date"] or o["release_date"] >= "2018-01-01"]
    out.sort(key=lambda o: (o["release_date"] or "9999", o["org"], o["model_raw"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        for o in out:
            w.writerow([re.sub(r"\s*[\r\n]+\s*", " ", str(o[c])).strip() for c in COLS])
    # logs
    with (RAW / "unmatched_lmarena.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["model_name", "organization", "first_seen", "n_snapshots", "license"])
        for u in sorted(unmatched, key=lambda u: str(u[2])):
            w.writerow(u)
    with (RAW / "build_log.json").open("w") as f:
        json.dump({k: [list(map(str, x)) for x in v] for k, v in log.items()}, f, indent=1, ensure_ascii=False)
    print("rows", len(out), "| with release_date", sum(bool(o["release_date"]) for o in out),
          "| frontier=1", sum(o["is_frontier_at_release"] == "1" for o in out),
          "| lmarena matched", len(arena_first), "unmatched lmarena names", len(unmatched))
    for k, v in log.items():
        print(f"  {k}: {len(v)}")


if __name__ == "__main__":
    main()
