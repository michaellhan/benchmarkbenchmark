"""Collect LMArena (Chatbot Arena) leaderboard history.

Sources (no login, no API key):
  * HF dataset lmarena-ai/leaderboard-dataset (CC-BY-4.0): every published leaderboard snapshot since
    2023-05-08 for every arena (text, vision, webdev/Code Arena, search, document, image/video, agent).
  * HF space lmarena-ai/chatbot-arena-leaderboard: leaderboard_table_YYYYMMDD.csv (MT-bench score, MMLU,
    knowledge cutoff, licence, link) and arena_hard_auto_leaderboard_v0.1.csv.
    The space's elo_results_*.pkl files are NOT downloaded or unpickled: unpickling a downloaded file runs
    arbitrary code, and the parquet dataset already covers the same snapshots.

Writes:
  data/raw/lmarena/...                 downloads + fetch_log.json
  data/normalized/lmarena.csv          scores (docs/SCHEMA.md)
  data/meta/models_lmarena.csv         model metadata

Row selection (keeps the CSV well under GitHub's 100 MB file limit): category "overall" of every arena at
each calendar month's last snapshot, each model's first snapshot, every quarter-end and the latest snapshot;
other categories at quarter-end snapshots and the latest snapshot. Set BB_LMARENA_ALL=1 to write every snapshot
of every category (about 2.8 M rows, ~600 MB). The raw parquet files keep the full history either way.

Run: heavy .venv/bin/python -I pipeline/collect/lmarena.py   [--no-download]
"""
import csv
import datetime as dt
import glob
import json
import os
import re
import sys

import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW = os.path.join(ROOT, "data", "raw", "lmarena")
DS_DIR = os.path.join(RAW, "leaderboard-dataset")
SPACE_DIR = os.path.join(RAW, "space_chatbot-arena-leaderboard")
OUT = os.path.join(ROOT, "data", "normalized", "lmarena.csv")
META = os.path.join(ROOT, "data", "meta", "models_lmarena.csv")

COLS = ["source", "model_raw", "model_org", "benchmark_raw", "subset", "metric", "value", "scale", "stderr",
        "n_items", "setting", "eval_date", "vendor_reported", "source_url", "notes"]
META_COLS = ["model_raw", "org", "release_date", "open_weights", "params_b", "active_params_b",
             "training_compute_flop", "training_cutoff", "is_reasoning", "base_or_chat", "is_merge_or_finetune",
             "url"]

ORG = {"openai": "OpenAI", "google": "Google", "alibaba": "Alibaba", "aliaba": "Alibaba", "anthropic": "Anthropic",
       "meta": "Meta", "mistral": "Mistral", "deepseek": "DeepSeek", "xai": "xAI", "zai": "Zhipu AI",
       "zhipu": "Zhipu AI", "microsoft": "Microsoft", "nvidia": "NVIDIA", "tencent": "Tencent", "amazon": "Amazon",
       "cohere": "Cohere", "moonshot": "Moonshot AI", "ibm": "IBM", "minimax": "MiniMax", "xiaomi": "Xiaomi",
       "stepfun": "StepFun", "baidu": "Baidu", "ai2": "Ai2", "allenai": "Ai2", "bytedance": "ByteDance",
       "upstage": "Upstage AI", "nexusflow": "Nexusflow", "perplexity": "Perplexity", "pruna": "Pruna",
       "kwaikat": "KwaiKAT", "opengvlab": "OpenGVLab", "llava": "LLaVA", "openbmb": "OpenBMB", "pixverse": "Pixverse",
       "arcee-ai": "Arcee AI", "stability-ai": "Stability AI", "zeroone-ai": "01 AI"}

# subset -> (benchmark_raw, setting)
def bench_of(subset):
    if subset.startswith("agent"):
        sig = subset[len("agent_"):] if subset != "agent" else ""
        return "LMArena Agent Arena", sig
    base, sc = (subset[: -len("_style_control")], "style control") if subset.endswith("_style_control") \
        else (subset, "")
    names = {"text": "LMArena Text Arena", "text_factuality": "LMArena Text Arena (factuality)",
             "vision": "LMArena Vision Arena", "webdev": "LMArena WebDev / Code Arena",
             "search": "LMArena Search Arena", "search_factuality": "LMArena Search Arena (factuality)",
             "document": "LMArena Document Arena", "text_to_image": "LMArena Text-to-Image Arena",
             "image_edit": "LMArena Image Edit Arena", "text_to_video": "LMArena Text-to-Video Arena",
             "image_to_video": "LMArena Image-to-Video Arena", "video_edit": "LMArena Video Edit Arena"}
    if sc:
        setting = "style control"
    elif base in ("text", "vision", "search", "document"):
        setting = "no style control"
    else:
        setting = ""
    return names.get(base, "LMArena " + base), setting


def org_of(o):
    if o is None or (isinstance(o, float) and pd.isna(o)):
        return ""
    o = str(o).strip()
    return ORG.get(o.lower(), o)


def fmt(x, nd=4):
    if x is None or (isinstance(x, float) and (pd.isna(x))):
        return ""
    if isinstance(x, float):
        s = f"{x:.{nd}f}".rstrip("0").rstrip(".")
        return s if s not in ("-0", "") else "0"
    return str(x)


def download():
    from huggingface_hub import HfApi, snapshot_download
    api = HfApi()
    info_ds = api.dataset_info("lmarena-ai/leaderboard-dataset")
    info_sp = api.space_info("lmarena-ai/chatbot-arena-leaderboard")
    snapshot_download("lmarena-ai/leaderboard-dataset", repo_type="dataset", local_dir=DS_DIR,
                      revision=info_ds.sha)
    snapshot_download("lmarena-ai/chatbot-arena-leaderboard", repo_type="space", local_dir=SPACE_DIR,
                      revision=info_sp.sha, allow_patterns=["*.csv", "README.md", "app.py"])
    log = {"fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "leaderboard-dataset_sha": info_ds.sha, "chatbot-arena-leaderboard_space_sha": info_sp.sha}
    with open(os.path.join(RAW, "fetch_log.json"), "w") as f:
        json.dump(log, f, indent=1)


def select_rows(d, keep_all):
    if keep_all:
        return d
    date = d["leaderboard_publish_date"]
    q = date.str[:4] + "Q" + ((date.str[5:7].astype(int) - 1) // 3).astype(str)
    qend = set(d.groupby(q)["leaderboard_publish_date"].max())
    mend = set(d.groupby(date.str[:7])["leaderboard_publish_date"].max())
    last = date.max()
    ov = d["category"] == "overall"
    first_idx = d[ov].sort_values("leaderboard_publish_date").drop_duplicates(["model_name"]).index
    first = d.index.isin(first_idx)
    keep = (ov & (date.isin(mend) | first)) | date.isin(qend) | (date == last)
    return d[keep]


def arena_rows(w, meta):
    keep_all = os.environ.get("BB_LMARENA_ALL") == "1"
    n = 0
    for f in sorted(glob.glob(os.path.join(DS_DIR, "*", "full-*.parquet"))):
        subset = os.path.basename(os.path.dirname(f))
        d = pd.read_parquet(f)
        d = d[d["rating" if "rating" in d.columns else ("score" if "score" in d.columns else "index_score")].notna()]
        # model metadata from every row (not only the selected ones)
        for r in d.drop_duplicates("model_name")[["model_name", "organization", "license"]].itertuples(index=False):
            m = meta.setdefault(r.model_name, {"org": "", "license": set()})
            if subset.split("_")[0] in ("text", "vision", "webdev", "search", "document", "agent"):
                m["llm"] = True
            if not m["org"] and org_of(r.organization):
                m["org"] = org_of(r.organization)
            if isinstance(r.license, str) and r.license.strip() not in ("", "-"):
                m["license"].add(r.license.strip())
        dupkey = d.duplicated(["model_name", "category", "leaderboard_publish_date"], keep=False)
        d = d.assign(dupflag=dupkey)
        d = select_rows(d, keep_all)
        bench, setting = bench_of(subset)
        url = f"https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset/viewer/{subset}/full"
        is_agent = subset.startswith("agent")
        for r in d.itertuples(index=False):
            cat = r.category
            if is_agent:
                sig = setting
                sub = "/".join(x for x in (sig, "" if cat == "overall" else cat) if x)
                st = ""
            else:
                sub = "" if cat == "overall" else cat
                st = setting
            notes = []
            if r.dupflag:
                notes.append("model_name appears more than once in this snapshot/category in the source")
            date = r.leaderboard_publish_date
            if "rating" in d.columns:
                lo, hi = r.rating_lower, r.rating_upper
                se = (hi - lo) / 3.92 if pd.notna(lo) and pd.notna(hi) else None
                if subset.startswith("text") and date < "2024-01-09":
                    notes.append("online Elo era")
                vals = [("elo", r.rating, se, "elo", r.vote_count, "")]
            elif "score" in d.columns:
                lo, hi = r.score_ci_lower, r.score_ci_upper
                se = (hi - lo) / 3.92 if pd.notna(lo) and pd.notna(hi) else None
                vals = [("ips_score", r.score, se, "other", r.observation_count,
                         "IPS score tau-hat (arena.ai/blog/agent-arena-methodology), ~[-1,1], 0=baseline; "
                         "n_items=observation_count")]
            else:
                lo, hi = r.index_score_ci_lower, r.index_score_ci_upper
                se = (hi - lo) / 3.92 if pd.notna(lo) and pd.notna(hi) else None
                vals = [("index_score", r.index_score, se, "other", r.session_count,
                         "Agent Arena index score (Elo-like scale, undocumented in dataset README); "
                         "n_items=session_count")]
                if pd.notna(r.raw_score):
                    lo2, hi2 = r.raw_score_ci_lower, r.raw_score_ci_upper
                    se2 = (hi2 - lo2) / 3.92 if pd.notna(lo2) and pd.notna(hi2) else None
                    vals.append(("raw_score", r.raw_score, se2, "other", r.session_count,
                                 "Agent Arena raw signal score (undocumented); n_items=session_count"))
            for metric, v, se, scale, nitems, note in vals:
                w.writerow(["lmarena", r.model_name, meta[r.model_name]["org"] or org_of(r.organization), bench,
                            sub, metric, fmt(float(v)), scale, fmt(se), fmt(nitems if pd.isna(nitems) else
                                                                          int(round(nitems))),
                            st, date, "0", url, "; ".join(notes + ([note] if note else []))])
                n += 1
        print(subset, len(d), "rows selected", flush=True)
        del d
    return n


def num(s):
    s = str(s).strip()
    if s in ("", "-", "nan", "N/A"):
        return None
    try:
        return float(s.rstrip("%"))
    except ValueError:
        return None


def space_rows(w, meta):
    """MT-bench / MMLU columns from leaderboard_table_*.csv: one row per (model, benchmark, value), dated at the
    first snapshot where that value appeared. Plus Arena-Hard-Auto v0.1."""
    n = 0
    seen = {}
    files = sorted(glob.glob(os.path.join(SPACE_DIR, "leaderboard_table_*.csv")))
    for f in files:
        date = re.search(r"(\d{8})", f).group(1)
        date = f"{date[:4]}-{date[4:6]}-{date[6:]}"
        url = ("https://huggingface.co/spaces/lmarena-ai/chatbot-arena-leaderboard/blob/main/"
               + os.path.basename(f))
        t = pd.read_csv(f, dtype=str, keep_default_na=False)
        t.columns = [c.strip() for c in t.columns]
        for _, r in t.iterrows():
            name = (r.get("key") or r.get("Model") or "").strip()
            if not name:
                continue
            m = meta.setdefault(name, {"org": "", "license": set()})
            m["llm"] = True
            if r.get("Organization", "").strip() and not m["org"]:
                m["org"] = org_of(r["Organization"])
            if r.get("License", "").strip() not in ("", "-"):
                m["license"].add(r["License"].strip())
            kc = r.get("Knowledge cutoff date", "").strip()
            if kc and kc not in ("-", "Unknown"):
                mm = re.fullmatch(r"(\d{4})/(\d{1,2})", kc)
                m.setdefault("cutoff", f"{mm.group(1)}-{int(mm.group(2)):02d}" if mm else kc)
            if r.get("Link", "").strip().startswith("http"):
                m.setdefault("url", r["Link"].strip())
            for col, bench, metric, scale, conv, note in [
                ("MT-bench (score)", "MT-Bench", "score", "other", lambda x: x,
                 "MT-Bench score, 1-10 scale (as listed on the LMSYS/LMArena leaderboard table)"),
                ("MT-bench (win rate %)", "MT-Bench", "win_rate", "fraction", lambda x: x / 100,
                 "MT-Bench win rate as listed on the 2023-06-19 leaderboard table"),
                ("MMLU", "MMLU", "accuracy", "fraction", lambda x: x if x <= 1 else x / 100,
                 "MMLU as listed on the LMArena leaderboard table (provenance mixed: LMSYS runs and "
                 "developer-reported numbers, not distinguished in the source)"),
            ]:
                if col not in t.columns:
                    continue
                v = num(r[col])
                if v is None:
                    continue
                v = conv(v)
                k = (name, bench, metric, round(v, 6))
                if k in seen:
                    continue
                seen[k] = 1
                w.writerow(["lmarena", name, meta[name]["org"], bench, "", metric, fmt(v), scale, "", "", "",
                            date, "0", url, note + "; eval_date = first leaderboard snapshot showing this value"])
                n += 1
    f = os.path.join(SPACE_DIR, "arena_hard_auto_leaderboard_v0.1.csv")
    if os.path.exists(f):
        t = pd.read_csv(f)
        url = ("https://huggingface.co/spaces/lmarena-ai/chatbot-arena-leaderboard/blob/main/"
               "arena_hard_auto_leaderboard_v0.1.csv")
        for _, r in t.iterrows():
            se = (r["rating_q975"] - r["rating_q025"]) / 3.92 / 100
            meta.setdefault(r["model"], {"org": "", "license": set()})["llm"] = True
            w.writerow(["lmarena", r["model"], meta[r["model"]]["org"], "Arena-Hard-Auto v0.1", "", "win_rate",
                        fmt(r["score"] / 100), "fraction", fmt(se, 5), "", "",
                        str(r["date"])[:10], "0", url,
                        "win rate vs gpt-4-0314; stderr = bootstrap 95% CI width / 3.92"])
            n += 1
    return n


OPEN_NO = {"proprietary"}


def write_meta(meta):
    with open(META, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(META_COLS)
        for name in sorted(meta):
            m = meta[name]
            lic = {x.lower() for x in m["license"]}
            if not lic:
                ow = ""
            elif lic <= OPEN_NO:
                ow = "0"
            elif lic & OPEN_NO:
                ow = ""  # conflicting licences across snapshots
            else:
                ow = "1"
            w.writerow([name, m["org"], "", ow, "", "", "", m.get("cutoff", ""), "",
                        "chat" if m.get("llm") else "unknown", "", m.get("url", "")])


def main():
    os.makedirs(RAW, exist_ok=True)
    if "--no-download" not in sys.argv:
        download()
    meta = {}
    tmp = OUT + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(COLS)
        n = arena_rows(w, meta)
        n += space_rows(w, meta)
    os.replace(tmp, OUT)
    write_meta(meta)
    print("rows", n, "models", len(meta))


if __name__ == "__main__":
    main()
