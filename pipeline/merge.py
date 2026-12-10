"""Merge every collector's normalized scores into the analysis-ready tables in data/clean/.

    .venv/bin/python pipeline/merge.py

Steps: load data/normalized/*.csv -> map benchmark names to registry ids -> map model names to canonical
model ids -> pick one primary score per (model, benchmark) -> compute standard errors and visibility dates ->
flag the frontier -> write models / benchmarks / primary / scores parquet + reports of what did not match.
"""
from __future__ import annotations

import glob
import os
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bb import factor, metrics, transform  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NORM = ROOT / "data" / "normalized"
META = ROOT / "data" / "meta"
CLEAN = Path(os.environ.get("BB_CLEAN", ROOT / "data" / "clean"))
# direction and transform for "other"-scale benchmarks (see transform.latent)
LOWER_BETTER = {"the_pile", "toxigen", "fleurs", "voxpopuli"}   # bits per byte, % toxic, word error rate
PCT_LOWER = {"toxigen", "fleurs"}                              # reported both as fractions and as percents
LOG_SCALE = {"metr_time_horizon", "vending_bench_2"}            # minutes / dollars spanning orders of magnitude
MIXED_METRIC = {"omnidocbench"}                                  # edit distance and overall score under one name
MIN_MODELS_BENCH = 8

# Independent evaluators first; within them, the benchmark's own official leaderboard wins (see OFFICIAL).
SOURCE_PRIORITY = ["epoch", "helm_lite", "helm_classic", "helm_mmlu", "helm_capabilities", "openllm_v2", "openllm_v1",
                   "livebench", "lmarena", "swebench", "livecodebench", "aider", "bigcodebench", "evalplus", "matharena",
                   "arcagi", "seal", "bfcl", "alpacaeval", "arenahard", "osworld", "tau2", "terminalbench", "epoch_external"]
OFFICIAL = {  # bench_id prefix -> source that runs the official leaderboard
    "swe_bench": "swebench", "livecodebench": "livecodebench", "aider": "aider", "bigcodebench": "bigcodebench",
    "arc_agi": "arcagi", "bfcl": "bfcl", "alpacaeval": "alpacaeval", "arena_hard": "arenahard", "osworld": "osworld",
    "tau": "tau2", "terminal_bench": "terminalbench", "livebench": "livebench", "lmarena": "lmarena", "humaneval_plus": "evalplus",
    "mbpp_plus": "evalplus", "aime": "matharena", "hmmt": "matharena",
}


# ------------------------------------------------------------------ name normalization

SHOT = re.compile(r"\b(\d+|zero|few)[\s-]*shots?\b|\bcot\b|\bchain[- ]of[- ]thought\b|\bmaj@\d+\b|\bpass@\d+\b", re.I)
PAREN = re.compile(r"\(.*?\)")
DROP = "__drop__"  # manual-map sentinel ("drop" is also the id of the DROP benchmark)


def bkey(s, keep_paren=False):
    """Benchmark-name key. keep_paren keeps parenthesised words ("HLE (text only)") so distinct variants can match
    their own alias first; callers fall back to the key without them."""
    s = str(s or "").lower()
    s = SHOT.sub(" ", s)
    s = PAREN.sub(" ", s) if not keep_paren else s
    s = s.replace("&", "and")
    return re.sub(r"[^a-z0-9]+", "", s)


def mkey(s, keep_date=True):
    s = str(s or "").strip().lower()
    s = re.sub(r"^[a-z0-9._-]+/", "", s)  # any "org/" prefix (HF repo ids, HELM ids, OpenRouter slugs)
    s = s.replace("_", "-").replace(" ", "-").replace(".", "-")
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"-inst-?$|-inst-(?=\w)", "-instruct-", s).strip("-")
    s = re.sub(r"-it$", "-instruct", s)
    # "claude-4-5-opus" and "claude-opus-4-5" are the same model: put the tier first
    m = re.match(r"^claude-(\d+(?:-\d)?)-(opus|sonnet|haiku)(.*)$", s)
    if m:
        s = f"claude-{m.group(2)}-{m.group(1)}{m.group(3)}"
    s = re.sub(r"-latest$", "", s)
    if not keep_date:
        s = re.sub(r"-preview$", "", s)
        s = re.sub(r"-?(20\d\d-?\d\d-?\d\d|\d{4}$|\d{2}-\d{2}$)", "", s)
    return re.sub(r"[^a-z0-9]+", "", s)


def read_csvs(pattern):
    out = []
    for f in sorted(glob.glob(str(pattern))):
        try:
            d = pd.read_csv(f, low_memory=False)
        except Exception as e:
            print("skip", f, e)
            continue
        d["_file"] = Path(f).stem
        out.append(d)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def yesno(v):
    if pd.isna(v):
        return np.nan
    s = str(v).strip().lower()
    if s in ("1", "1.0", "true", "yes", "y"):
        return 1.0
    if s in ("0", "0.0", "false", "no", "n"):
        return 0.0
    return np.nan


# ------------------------------------------------------------------ benchmarks

def load_registry():
    reg = pd.read_csv(META / "benchmarks_registry.csv")
    reg["benchmark_id"] = reg["benchmark_id"].str.strip().str.lower()
    reg = reg.drop_duplicates("benchmark_id")
    q = META / "benchmark_quality.csv"
    if q.exists():
        qq = pd.read_csv(q).drop_duplicates("benchmark_id")
        qq["benchmark_id"] = qq["benchmark_id"].str.strip().str.lower()
        reg = reg.merge(qq, on="benchmark_id", how="left", suffixes=("", "_q"))
        for c in ("label_error_rate", "label_error_source", "human_baseline"):
            if c + "_q" in reg:
                reg[c] = reg[c].where(reg[c].notna(), reg[c + "_q"])
    r = META / "benchmark_design_rubric.csv"
    if r.exists():
        rr = pd.read_csv(r).drop_duplicates("benchmark_id")
        rr["benchmark_id"] = rr["benchmark_id"].str.strip().str.lower()
        keep = [c for c in rr.columns if c == "benchmark_id" or "contamination" in c or c in ("canary_string", "private_holdout", "dynamic_refresh", "test_set_public")]
        reg = reg.merge(rr[keep], on="benchmark_id", how="left", suffixes=("", "_r"))
        for c in ("canary_string", "private_holdout", "dynamic_refresh", "test_set_public"):
            if c + "_r" in reg:
                reg[c] = reg[c].where(reg[c].notna(), reg[c + "_r"])
    return reg


def bench_mapper(reg):
    alias = {}
    for _, r in reg.iterrows():
        names = [r["benchmark_id"], r.get("name")] + str(r.get("aliases") or "").split("|")
        for n in names:
            for k in (bkey(n, True), bkey(n)):
                if k and k not in alias:
                    alias[k] = r["benchmark_id"]
    manual = {}
    mp = META / "benchmark_map.csv"
    if mp.exists():
        m = pd.read_csv(mp).fillna("")
        for _, r in m.iterrows():
            v = str(r["bench_id"]).strip()
            v = DROP if v.lower() in ("drop", "") else v  # in this file "drop" means discard; registry id drop matches by alias
            for kb_ in {bkey(r["benchmark_raw"], True), bkey(r["benchmark_raw"])}:
                manual.setdefault((str(r["source"]), kb_, bkey(r.get("subset", ""))), v)
    return alias, manual


def map_benchmarks(sc, alias, manual):
    src = sc["source"].astype(str)
    b = sc["benchmark_raw"].astype(str)
    sub = sc["subset"].fillna("").astype(str)
    kb, ks, kf = b.map(bkey), sub.map(bkey), b.map(lambda x: bkey(x, True))
    out = []
    for s, b0, s0, kb0, ks0, kf0 in zip(src, b, sub, kb, ks, kf):
        m = manual.get((s, kf0, ks0)) or manual.get((s, kb0, ks0)) or manual.get(("*", kf0, ks0)) or manual.get(("*", kb0, ks0))
        if m is None and not ks0:
            m = alias.get(kf0) or alias.get(kb0)
        if m is None and ks0:
            # a sub-score: only used if "<benchmark> <subset>" or the subset itself is a registered benchmark
            m = alias.get(kb0 + ks0) or (alias.get(ks0) if s.startswith(("helm", "epoch_external", "seal", "vendor")) else None)
        out.append(m if m not in ("", DROP) else None)
    return pd.Series(out, index=sc.index)


# ------------------------------------------------------------------ models

KNOWN_DEV = ["openai", "anthropic", "google", "deepmind", "meta", "mistral", "deepseek", "alibaba", "qwen", "xai", "x.ai",
             "microsoft", "nvidia", "cohere", "amazon", "01.ai", "01-ai", "ai2", "allen", "moonshot", "zhipu", "z.ai", "minimax",
             "tii", "falcon", "baichuan", "internlm", "shanghai ai", "stepfun", "bytedance", "ibm", "apple", "databricks",
             "snowflake", "reka", "ai21", "inflection", "tencent", "baidu", "huggingface", "stability", "eleutherai", "bigscience",
             "together", "lg", "upstage", "nous", "liquid", "perplexity", "xiaomi", "meituan", "sarvam", "salesforce"]


def load_model_meta():
    frames = []
    for f in sorted(glob.glob(str(META / "models_*.csv"))):
        d = pd.read_csv(f, low_memory=False)
        d["_mfile"] = Path(f).stem
        frames.append(d)
    mm = pd.concat(frames, ignore_index=True)
    mm["model_raw"] = mm["model_raw"].astype(str)
    return mm


def build_model_index(mm):
    """Canonical model ids: registry rows define them; aliases and every other metadata row point at them."""
    reg = mm[mm["_mfile"] == "models_registry"].copy()
    canon = {}
    meta = {}
    alias_exact, alias_nodate = {}, {}

    def add(cid, name, exact_only=False):
        k = mkey(name)
        if k and k not in alias_exact:
            alias_exact[k] = cid
        if not exact_only:
            k2 = mkey(name, keep_date=False)
            if k2:
                alias_nodate.setdefault(k2, set()).add(cid)

    for _, r in reg.iterrows():
        cid = mkey(r["model_raw"])
        if not cid:
            continue
        canon[cid] = r["model_raw"]
        meta[cid] = r.to_dict()
        add(cid, r["model_raw"])
        for a in str(r.get("aliases") or "").split("|"):
            if a.strip():
                add(cid, a)
        if isinstance(r.get("api_snapshot_id"), str):
            add(cid, r["api_snapshot_id"])
    return canon, meta, alias_exact, alias_nodate


def resolve_model(name, alias_exact, alias_nodate):
    k = mkey(name)
    if k in alias_exact:
        return alias_exact[k]
    c = alias_nodate.get(mkey(name, keep_date=False))
    if c and len(c) == 1:
        return next(iter(c))
    return None


# ------------------------------------------------------------------ main

def main():
    CLEAN.mkdir(parents=True, exist_ok=True)
    sc = read_csvs(NORM / "*.csv")
    print("rows loaded", len(sc))
    for c in ("subset", "setting", "eval_date", "stderr", "n_items", "model_org", "notes", "source_url"):
        if c not in sc:
            sc[c] = np.nan
    sc["value"] = pd.to_numeric(sc["value"], errors="coerce")
    sc = sc.dropna(subset=["value", "model_raw", "benchmark_raw"])
    sc["vendor_reported"] = sc["vendor_reported"].map(yesno).fillna(0).astype(int)
    # developer-published numbers are the vendor layer whoever they describe ("reported by X about competitor" too)
    sc["vendor_self"] = sc["vendor_reported"]
    sc.loc[sc["source"].astype(str).str.startswith("vendor"), "vendor_reported"] = 1
    sc["scale"] = sc["scale"].fillna("fraction").astype(str).str.lower().str.strip()
    # percentages that slipped through
    pct = (sc["scale"] == "fraction") & (sc["value"] > 1.0) & (sc["value"] <= 100)
    sc.loc[pct, "value"] = sc.loc[pct, "value"] / 100
    sc = sc[~((sc["scale"] == "fraction") & ((sc["value"] < 0) | (sc["value"] > 1)))]
    for c in ("stderr", "n_items"):
        sc[c] = pd.to_numeric(sc[c], errors="coerce")
    sc.loc[pct, "stderr"] = sc.loc[pct, "stderr"] / 100

    reg = load_registry()
    alias, manual = bench_mapper(reg)
    sc["bench_id"] = map_benchmarks(sc, alias, manual)
    um = sc[sc["bench_id"].isna()].groupby(["source", "benchmark_raw", sc["subset"].fillna("")]).agg(
        rows=("value", "size"), models=("model_raw", "nunique")).reset_index().sort_values("models", ascending=False)
    um.to_csv(CLEAN / "unmatched_benchmarks.csv", index=False)
    print("benchmark rows matched", sc["bench_id"].notna().mean().round(3), "; unmatched groups", len(um))
    sc = sc[sc["bench_id"].notna()].copy()

    mm = load_model_meta()
    canon, cmeta, alias_exact, alias_nodate = build_model_index(mm)
    # Metadata rows from other files that resolve to a canonical model add aliases; unresolved ones with a known
    # developer become their own canonical models (e.g. open models only on one leaderboard).
    mm["cid"] = [resolve_model(n, alias_exact, alias_nodate) for n in mm["model_raw"]]
    # reviewed map (data/meta/model_map.csv: model_raw, model_id, kind): kind model -> canonical id (a registry name or a
    # new canonical name), system -> an agent scaffold / product (kept for saturation, out of every population),
    # drop -> not a model (removed)
    mmap, kinds = {}, {}
    mp = META / "model_map.csv"
    if mp.exists():
        mf = pd.read_csv(mp).fillna("")
        for _, r in mf.iterrows():
            k = mkey(r["model_raw"])
            kinds[k] = (r.get("kind") or "model").strip().lower()
            tgt = str(r.get("model_id") or "").strip()
            if tgt:
                mmap[k] = resolve_model(tgt, alias_exact, alias_nodate) or mkey(tgt)
    sc["_k"] = [mkey(n) for n in sc["model_raw"]]
    sc = sc[sc["_k"].map(kinds).fillna("model") != "drop"].copy()
    sc["model_id"] = [mmap.get(k) or resolve_model(n, alias_exact, alias_nodate) for k, n in zip(sc["_k"], sc["model_raw"])]
    system_ids = {mmap.get(k, k) for k, v in kinds.items() if v == "system"}
    # second pass: unresolved models that have metadata somewhere get their own id
    meta_by_key = {}
    for _, r in mm[mm["cid"].isna()].iterrows():
        meta_by_key.setdefault(mkey(r["model_raw"]), r.to_dict())
    # mapped targets that are not registry models become canonical models of their own
    if mp.exists():
        for _, r in mf.iterrows():
            tgt = str(r.get("model_id") or "").strip()
            if tgt and not resolve_model(tgt, alias_exact, alias_nodate):
                tk = mkey(tgt)
                if tk and tk not in canon:
                    canon[tk] = tgt
                    cmeta[tk] = meta_by_key.get(tk) or meta_by_key.get(mkey(r["model_raw"])) or {"model_raw": tgt}
                    alias_exact[tk] = tk
    newc = 0
    for i in np.flatnonzero(sc["model_id"].isna().values):
        name = sc["model_raw"].iat[i]
        k = mkey(name)
        if not k:
            continue
        if k not in canon:
            canon[k] = name
            cmeta[k] = meta_by_key.get(k, {"model_raw": name, "org": sc["model_org"].iat[i]})
            alias_exact[k] = k
            newc += 1
        sc.iat[i, sc.columns.get_loc("model_id")] = k
    print("canonical models", len(canon), "(new from leaderboards:", newc, ")")
    # fill metadata of registry models from other metadata files (registry wins)
    for _, r in mm[mm["cid"].notna()].iterrows():
        d = cmeta.setdefault(r["cid"], {})
        for c in ("release_date", "org", "open_weights", "params_b", "active_params_b", "training_compute_flop",
                  "training_cutoff", "is_reasoning", "base_or_chat", "is_merge_or_finetune", "url"):
            if (c not in d or pd.isna(d.get(c)) or d.get(c) == "") and c in r and not pd.isna(r[c]):
                d[c] = r[c]

    models = pd.DataFrame([{"model_id": k, "display_name": canon[k], **{c: v for c, v in cmeta.get(k, {}).items()
                            if c in ("org", "family", "release_date", "open_weights", "params_b", "active_params_b",
                                     "training_compute_flop", "training_cutoff", "is_reasoning", "base_or_chat",
                                     "is_merge_or_finetune", "is_frontier_at_release", "url")}} for k in canon])
    models["release_date"] = pd.to_datetime(models["release_date"], errors="coerce", format="mixed")
    models["training_cutoff"] = pd.to_datetime(models.get("training_cutoff"), errors="coerce", format="mixed")
    models["open_weights"] = models["open_weights"].map(yesno)
    for c in ("params_b", "training_compute_flop"):
        models[c] = pd.to_numeric(models.get(c), errors="coerce")
    models["org"] = models["org"].fillna("").astype(str)
    # community fine-tunes / merges (Open LLM Leaderboard): flagged by the collector, or no recognised developer
    ft = models["is_merge_or_finetune"].map(yesno) == 1
    known = models["org"].str.lower().apply(lambda o: any(k in o for k in KNOWN_DEV))
    only_openllm = models["model_id"].isin(set(sc.groupby("model_id")["source"].agg(lambda s: set(s) <= {"openllm_v1", "openllm_v2"})
                                               .pipe(lambda x: x[x].index)))
    models["community"] = ft | (only_openllm & ~known)
    models["is_system"] = models["model_id"].isin(system_ids)
    # resolution report: every id not defined by the registry, with where it appears (feeds model_map.csv review)
    regids = {mkey(x) for x in mm.loc[mm["_mfile"] == "models_registry", "model_raw"]}
    g = sc.groupby("model_id").agg(raw=("model_raw", lambda s: " | ".join(sorted(set(map(str, s)))[:6])),
                                   sources=("source", lambda s: " ".join(sorted(set(s)))),
                                   n_bench=("bench_id", "nunique"), rows=("value", "size")).reset_index()
    g = g.merge(models[["model_id", "community", "org"]], on="model_id", how="left")
    g["in_registry"] = g["model_id"].isin(regids)
    g.sort_values(["in_registry", "n_bench"], ascending=[True, False]).to_csv(CLEAN / "model_resolution.csv", index=False)
    # release date fallback: earliest score date we see for the model (upper bound; flagged)
    sc["eval_date"] = pd.to_datetime(sc["eval_date"], errors="coerce", format="mixed")
    first = sc.groupby("model_id")["eval_date"].min()
    miss = models["release_date"].isna()
    models.loc[miss, "release_date"] = models.loc[miss, "model_id"].map(first)
    models["release_date_imputed"] = miss & models["release_date"].notna()
    models = models[models["release_date"].notna()].reset_index(drop=True)
    sc = sc[sc["model_id"].isin(set(models["model_id"]))]

    # ---------------- benchmarks table
    reg = reg.rename(columns={"benchmark_id": "bench_id", "n_items_test": "n_items", "chance_level": "chance",
                              "label_error_rate": "label_error"})
    reg["release_date"] = pd.to_datetime(reg["release_date"], errors="coerce", format="mixed")
    for c in ("n_items", "chance", "label_error"):
        reg[c] = pd.to_numeric(reg.get(c), errors="coerce")
    reg.loc[reg["label_error"] > 1, "label_error"] /= 100
    reg.loc[reg["chance"] > 1, "chance"] /= 100
    # majority scale per benchmark; drop minority-scale rows
    maj = sc.groupby("bench_id")["scale"].agg(lambda s: s.value_counts().index[0])
    sc = sc[sc["scale"] == sc["bench_id"].map(maj)]
    # "other"-scale benchmarks whose raw number is not higher-is-better on a sensible scale. Lower-is-better
    # error rates reported in mixed units (fraction and percent) are put on one unit first.
    other = sc["scale"] == "other"
    for b in PCT_LOWER:
        m = other & (sc["bench_id"] == b) & (sc["value"] > 1)
        sc.loc[m, "value"] /= 100
    sc = sc[~(other & sc["bench_id"].isin(MIXED_METRIC))]
    maj = maj.copy()
    for b in LOWER_BETTER:
        if maj.get(b) == "other":
            maj[b] = "lower"
    for b in LOG_SCALE:
        if maj.get(b) == "other":
            maj[b] = "log"
    sc.loc[sc["scale"] == "other", "scale"] = sc["bench_id"].map(maj)
    reg = reg[reg["bench_id"].isin(set(sc["bench_id"]))].copy()
    reg["scale"] = reg["bench_id"].map(maj)

    # ---------------- primary score per (model, benchmark)
    sc["setting_key"] = sc["setting"].fillna("").astype(str).str.lower().str.replace(r"[^a-z0-9@]+", " ", regex=True).str.strip()
    canon_setting = sc[sc["vendor_reported"] == 0].groupby("bench_id")["setting_key"].agg(lambda s: s.value_counts().index[0])
    prio = {s: i for i, s in enumerate(SOURCE_PRIORITY)}

    def src_rank(row_src, bid):
        for pre, s in OFFICIAL.items():
            if bid.startswith(pre) and row_src == s:
                return -1
        if row_src.startswith("vendor"):
            return 100
        return prio.get(row_src, 50)

    sc["src_rank"] = [src_rank(s, b) for s, b in zip(sc["source"], sc["bench_id"])]
    sc["nonstd"] = (sc["setting_key"] != sc["bench_id"].map(canon_setting).fillna("")).astype(int)
    sc["_ed"] = sc["eval_date"].fillna(pd.Timestamp("1900-01-01"))
    sc = sc.sort_values(["model_id", "bench_id", "vendor_reported", "src_rank", "nonstd", "_ed"],
                        ascending=[True, True, True, True, True, False])
    prim = sc.drop_duplicates(["model_id", "bench_id"]).copy()

    # standard errors (Agresti-Coull when only the item count is known)
    n = prim["n_items"].where(prim["n_items"] > 0, prim["bench_id"].map(reg.set_index("bench_id")["n_items"]))
    frac = prim["scale"] == "fraction"
    pt = (prim["value"] * n + 2) / (n + 4)
    ac = np.sqrt(pt * (1 - pt) / (n + 4))
    prim["se"] = prim["stderr"].where(prim["stderr"] > 0, np.where(frac, ac, np.nan))
    noise = CLEAN / "noise.json"
    infl = json.loads(noise.read_text()).get("median_inflation") if noise.exists() else None
    if infl and np.isfinite(infl):
        prim.loc[frac & prim["stderr"].isna(), "se"] *= float(infl)
        print("noise inflation applied", infl)
    rel_m = prim["model_id"].map(models.set_index("model_id")["release_date"])
    rel_b = prim["bench_id"].map(reg.set_index("bench_id")["release_date"])
    vis = pd.concat([rel_m, rel_b], axis=1).max(axis=1)
    # first public number for the pair from any source: a dated row is visible from its eval date (leaderboards
    # re-publish every snapshot, so the primary row is usually the latest one); an undated row (paper tables, model
    # cards) from when both the model and the benchmark existed. Never before that.
    srm = sc["model_id"].map(models.set_index("model_id")["release_date"])
    srb = sc["bench_id"].map(reg.set_index("bench_id")["release_date"])
    floor_ = pd.concat([pd.to_datetime(srm), pd.to_datetime(srb)], axis=1).max(axis=1)
    rv = pd.to_datetime(sc["eval_date"]).where(sc["eval_date"].notna(), floor_)
    # a value re-published from a later suite run counts from when the run was first published (HELM classic notes)
    fp = pd.to_datetime(sc["notes"].astype(str).str.extract(r"first published[^()]*\((\d{4}-\d{2}-\d{2})\)")[0], errors="coerce")
    rv = pd.concat([rv, fp], axis=1).min(axis=1)
    rv = pd.concat([rv, floor_], axis=1).max(axis=1)
    first = rv.groupby([sc["model_id"], sc["bench_id"]]).min()
    fe = pd.to_datetime(pd.Series(list(zip(prim["model_id"], prim["bench_id"])), index=prim.index).map(first))
    prim["visible_date"] = fe.where(fe.notna(), vis)

    # keep benchmarks with enough models
    cnt = prim.groupby("bench_id")["model_id"].nunique()
    keep_b = set(cnt[cnt >= MIN_MODELS_BENCH].index)
    prim = prim[prim["bench_id"].isin(keep_b)]
    reg = reg[reg["bench_id"].isin(keep_b)]
    models = models[models["model_id"].isin(set(prim["model_id"]))].reset_index(drop=True)

    # ---------------- frontier: registry flag, else top-10% general ability (independent scores) among models of the prior 12 months
    models["is_frontier"] = models.get("is_frontier_at_release").map(yesno).fillna(0) if "is_frontier_at_release" in models else 0.0
    pop = models[~(models["community"] | models["is_system"])].reset_index(drop=True)
    mid = {m: i for i, m in enumerate(pop["model_id"])}
    bids = sorted(keep_b)
    bix = {b: j for j, b in enumerate(bids)}
    V = np.full((len(pop), len(bids)), np.nan)
    # independent scores only: developer tables report the benchmarks a model does well on, which inflates g
    pp = prim[prim["model_id"].isin(mid) & (prim["vendor_reported"] == 0)]
    V[pp["model_id"].map(mid).values, pp["bench_id"].map(bix).values] = pp["value"].values
    regi = reg.set_index("bench_id")
    S = np.broadcast_to(regi.loc[bids, "scale"].values, V.shape)
    C = np.broadcast_to(regi.loc[bids, "chance"].fillna(0).values, V.shape)
    mask = ~np.isnan(V)
    Z = np.where(mask, transform.latent(np.nan_to_num(V), S, C), 0)
    fit = factor.general(Z, mask)
    g = fit["U"][:, 0]
    rel = pop["release_date"].values
    nobs = mask.sum(1)
    # scores from at least two independent evaluators, so one leaderboard a fine-tune was tuned on can't decide it
    nsrc = pop["model_id"].map(pp.groupby("model_id")["source"].nunique()).fillna(0).values
    flag = np.zeros(len(pop), bool)
    for i in range(len(pop)):
        if nobs[i] < 5 or nsrc[i] < 2:
            continue
        win = (rel <= rel[i]) & (rel >= rel[i] - np.timedelta64(365, "D")) & (nobs >= 5)
        if win.sum() >= 10:
            flag[i] = g[i] >= np.quantile(g[win], 0.90)
    # only models from established developers can be frontier by the g rule (third-party fine-tunes of strong
    # open models score well but are not what "frontier" means)
    flag &= pop["org"].str.lower().apply(lambda o: any(k in o for k in KNOWN_DEV) and "community" not in o).values
    fr = dict(zip(pop["model_id"], flag))
    models["g_score"] = models["model_id"].map(dict(zip(pop["model_id"], g)))
    # the registry's judgement wins in both directions; the g rule only decides models it has no flag for
    regflag = models["is_frontier_at_release"].map(yesno) if "is_frontier_at_release" in models else pd.Series(np.nan, index=models.index)
    models["is_frontier"] = regflag.where(regflag.notna(), models["model_id"].map(fr).fillna(False).astype(float)).fillna(0).astype(int)
    models.loc[models["community"] | models["is_system"], "is_frontier"] = 0

    # ---------------- write
    cols_b = [c for c in ["bench_id", "name", "aliases", "category", "release_date", "paper_url", "n_items", "answer_format",
                          "chance", "human_baseline", "label_error", "label_error_source", "test_set_public", "private_holdout",
                          "dynamic_refresh", "canary_string", "version_of", "license", "notes", "scale", "known_flaws",
                          "known_flaws_source", "contamination_checks"] if c in reg]
    reg = reg[cols_b].copy()
    for c in ("test_set_public", "private_holdout", "dynamic_refresh", "canary_string", "contamination_checks"):
        if c in reg:
            reg[c] = reg[c].map(yesno)
    for c in reg.columns:
        if reg[c].dtype == object:
            reg[c] = reg[c].astype(str).replace({"nan": None, "": None})
    reg.to_parquet(CLEAN / "benchmarks.parquet", index=False)
    for c in models.columns:
        if models[c].dtype == object:
            models[c] = models[c].astype(str).replace({"nan": None, "": None, "None": None})
    models.to_parquet(CLEAN / "models.parquet", index=False)
    prim[["model_id", "bench_id", "value", "se", "visible_date", "source", "setting", "vendor_reported", "scale"]].to_parquet(
        CLEAN / "primary.parquet", index=False)
    long = sc[sc["bench_id"].isin(keep_b)][["model_id", "bench_id", "model_raw", "benchmark_raw", "subset", "source", "value",
                                            "scale", "setting", "vendor_reported", "eval_date", "source_url", "stderr"]].copy()
    for c in ("subset", "setting", "source_url", "model_raw", "benchmark_raw"):
        long[c] = long[c].astype(str).replace({"nan": None})
    long.to_parquet(CLEAN / "scores.parquet", index=False)

    # contamination evidence
    ce = read_csvs(META / "contamination_evidence*.csv")
    if len(ce):
        ce["benchmark_id"] = ce["benchmark_id"].astype(str).str.lower().str.strip()
        ce["benchmark_id"] = [b if b in set(reg["bench_id"]) else alias.get(bkey(b), b) for b in ce["benchmark_id"]]
        for c in ce.columns:
            if ce[c].dtype == object:
                ce[c] = ce[c].astype(str).replace({"nan": None})
        ce.drop(columns=["_file"]).to_parquet(CLEAN / "contamination_evidence.parquet", index=False)

    # item-level reliability
    rel_out = {}
    for f in sorted(glob.glob(str(ROOT / "data" / "items" / "*" / "*.parquet"))):
        stem = Path(f).stem
        bid = stem if stem in keep_b else alias.get(bkey(stem))
        if not bid or bid not in keep_b:
            continue
        try:
            it = pd.read_parquet(f, columns=["model_raw", "item_id", "correct"])
        except Exception as e:
            print("items skip", f, e)
            continue
        r = metrics.item_reliability(it)
        if r and (bid not in rel_out or r["item_models"] > rel_out[bid]["item_models"]):
            r["source"] = Path(f).parent.name
            rel_out[bid] = r
    (CLEAN / "item_reliability.json").write_text(json.dumps(rel_out, indent=1))

    # unmatched models report (by how many scores they would add)
    print(f"final: {len(models)} models ({int((~models['community']).sum())} non-community, {int(models['is_frontier'].sum())} frontier), "
          f"{len(reg)} benchmarks, {len(prim)} primary scores, {len(long)} scores, item reliability for {len(rel_out)}")


if __name__ == "__main__":
    main()
