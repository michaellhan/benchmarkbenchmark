#!/usr/bin/env python
"""Collect Stanford CRFM HELM leaderboard results (all public boards) from the crfm-helm-public GCS bucket.

Usage (from repo root):
    .venv/bin/python -I pipeline/collect/helm.py fetch     # download latest release metadata + group tables
    .venv/bin/python -I pipeline/collect/helm.py scores    # write data/normalized/helm_<board>.csv + data/meta/models_helm.csv
    heavy .venv/bin/python -I pipeline/collect/helm.py items   # per-instance correctness (lite, mmlu, capabilities)
    .venv/bin/python -I pipeline/collect/helm.py all

Everything is public, unauthenticated HTTPS (storage.googleapis.com JSON API + raw object URLs).
Re-runnable: fetch re-lists releases each time and picks the newest; scores/items are rebuilt from the raw copy.
"""
import concurrent.futures as cf
import csv
import gzip
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RAW = os.path.join(ROOT, "data", "raw", "helm")
NORM = os.path.join(ROOT, "data", "normalized")
META = os.path.join(ROOT, "data", "meta")
ITEMS = os.path.join(ROOT, "data", "items", "helm")
BUCKET = "crfm-helm-public"
OBJ = f"https://storage.googleapis.com/{BUCKET}/"
LIST = f"https://storage.googleapis.com/storage/v1/b/{BUCKET}/o?"
MODEL_META_YAML = "https://raw.githubusercontent.com/stanford-crfm/helm/main/src/helm/config/model_metadata.yaml"

# board prefix in bucket -> source id. heim (text-to-image), image2struct and robo-reward-bench are skipped
# (not text/LLM-comparable, see COLLECTION.md); efficient_helm has no leaderboard tables.
BOARDS = {
    "classic": "helm_classic",
    "lite": "helm_lite",
    "mmlu": "helm_mmlu",
    "capabilities": "helm_capabilities",
    "air-bench": "helm_air_bench",
    "safety": "helm_safety",
    "instruct": "helm_instruct",
    "finance": "helm_finance",
    "long-context": "helm_long_context",
    "medhelm": "helm_medhelm",
    "arabic": "helm_arabic",
    "arabic-enterprise": "helm_arabic_enterprise",
    "thaiexam": "helm_thaiexam",
    "seahelm": "helm_seahelm",
    "cleva": "helm_cleva",
    "ewok": "helm_ewok",
    "torr": "helm_torr",
    "mmlu-winogrande-afr": "helm_mmlu_winogrande_afr",
    "reasoning": "helm_reasoning",
    "vhelm": "helm_vhelm",
    "audio": "helm_audio",
}
WEB = {  # public website path for each board (for notes only)
    "classic": "classic", "lite": "lite", "mmlu": "mmlu", "capabilities": "capabilities", "air-bench": "air-bench",
    "safety": "safety", "instruct": "instruct", "finance": "finance", "long-context": "long-context",
    "medhelm": "medhelm", "arabic": "arabic", "thaiexam": "thaiexam", "seahelm": "seahelm", "cleva": "cleva",
    "vhelm": "vhelm", "audio": "audio",
}
UA = {"User-Agent": "benchmarkbenchmark-collector/1.0 (research; public data)"}


def http_get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if i == tries - 1:
                raise
        except Exception:
            if i == tries - 1:
                raise
        time.sleep(2 * (i + 1))


def gls(prefix, delimiter=True):
    """List a GCS prefix: returns (prefixes, [(name,size,updated)])."""
    prefixes, items, tok = [], [], None
    while True:
        q = {"prefix": prefix, "maxResults": "1000"}
        if delimiter:
            q["delimiter"] = "/"
        if tok:
            q["pageToken"] = tok
        d = json.loads(http_get(LIST + urllib.parse.urlencode(q)))
        prefixes += d.get("prefixes", [])
        items += [(o["name"], int(o["size"]), o.get("updated", "")) for o in d.get("items", [])]
        tok = d.get("nextPageToken")
        if not tok:
            return prefixes, items


def vkey(v):
    return tuple(int(x) if x.isdigit() else x for x in re.findall(r"\d+|[a-z]+", v))


def save(path, data):
    """Write a raw file; JSON over 20 MB is stored gzipped (repo gitignores *.json.gz under data/raw)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if path.endswith(".json") and len(data) > 20_000_000:
        path += ".gz"
        data = gzip.compress(data)
    with open(path, "wb") as f:
        f.write(data)


def load_json(path):
    if os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    if os.path.exists(path + ".gz"):
        return json.loads(gzip.decompress(open(path + ".gz", "rb").read()))
    return None


# ----------------------------------------------------------------------------------------------- fetch
def fetch_board(board):
    out = os.path.join(RAW, board)
    rel_prefixes, _ = gls(f"{board}/benchmark_output/releases/")
    releases = sorted([p.rstrip("/").split("/")[-1] for p in rel_prefixes], key=vkey)
    kind = "releases"
    if not releases:  # boards published as suites only (vhelm, audio, reasoning)
        suite_prefixes, _ = gls(f"{board}/benchmark_output/runs/")
        releases = sorted([p.rstrip("/").split("/")[-1] for p in suite_prefixes], key=vkey)
        kind = "runs"
    if not releases:
        return {"board": board, "error": "no releases"}
    # summaries + runs_to_run_suites of every release (small; gives suite dates and lets us check nothing was dropped)
    summaries = {}
    for v in releases:
        base = f"{board}/benchmark_output/{kind}/{v}/"
        s = http_get(OBJ + base + "summary.json")
        if s is None:
            continue
        save(os.path.join(out, kind, v, "summary.json"), s)
        summaries[v] = json.loads(s)
        r2s = http_get(OBJ + base + "runs_to_run_suites.json")
        if r2s is not None:
            save(os.path.join(out, kind, v, "runs_to_run_suites.json"), r2s)
    with_summary = [v for v in releases if v in summaries]
    latest = with_summary[-1]
    base = f"{board}/benchmark_output/{kind}/{latest}/"
    for fn in ["schema.json", "groups.json", "groups_metadata.json", "run_specs.json", "costs.json"]:
        b = http_get(OBJ + base + fn)
        if b is not None:
            save(os.path.join(out, kind, latest, fn), b)
    _, gitems = gls(base + "groups/")
    gfiles = [n for n, _, _ in gitems if n.endswith(".json")]

    def dl(n):
        b = http_get(OBJ + n)
        save(os.path.join(out, kind, latest, "groups", n.split("/")[-1]), b)
        return len(b)

    with cf.ThreadPoolExecutor(6) as ex:
        nbytes = sum(ex.map(dl, gfiles))
    if board == "classic":
        # old classic suites (v0.1.0 .. v0.2.4) predate the releases/ layout; their summary + run_specs give the
        # date each run was first published
        suite_prefixes, _ = gls(f"{board}/benchmark_output/runs/")
        for sp in suite_prefixes:
            su = sp.rstrip("/").split("/")[-1]
            s = http_get(OBJ + sp + "summary.json")
            if s is None:
                continue
            save(os.path.join(out, "runs", su, "summary.json"), s)
            b = http_get(OBJ + sp + "run_specs.json")
            if b is not None:
                save(os.path.join(out, "runs", su, "run_specs.json"), b)
    manifest = {"board": board, "kind": kind, "releases": releases, "latest": latest,
                "latest_date": summaries[latest].get("date"), "n_group_files": len(gfiles),
                "group_bytes": nbytes, "fetched": time.strftime("%Y-%m-%d")}
    save(os.path.join(out, "manifest.json"), json.dumps(manifest, indent=1).encode())
    return manifest


def fetch():
    os.makedirs(RAW, exist_ok=True)
    b = http_get(MODEL_META_YAML)
    if b:
        save(os.path.join(RAW, "model_metadata.yaml"), b)
    with cf.ThreadPoolExecutor(4) as ex:
        for m in ex.map(fetch_board, BOARDS):
            print(json.dumps({k: m.get(k) for k in ("board", "latest", "latest_date", "n_group_files", "error")}))


# ----------------------------------------------------------------------------------------------- scores
SCORE_COLS = ["source", "model_raw", "model_org", "benchmark_raw", "subset", "metric", "value", "scale", "stderr",
              "n_items", "setting", "eval_date", "vendor_reported", "source_url", "notes"]
DATA_KEYS = {"subject", "subset", "dataset", "language_pair", "level", "mode", "task", "category", "difficulty",
             "language", "split", "domain", "source", "sub_split", "version", "config", "name", "track"}
METRIC_MAP = {"exact_match": "exact_match", "quasi_exact_match": "exact_match", "prefix_exact_match": "exact_match",
              "quasi_prefix_exact_match": "exact_match", "final_number_exact_match": "exact_match",
              "exact_match_indicator": "exact_match", "f1_score": "f1", "classification_macro_f1": "f1",
              "classification_micro_f1": "f1", "chain_of_thought_correctness": "accuracy",
              "math_equiv": "accuracy", "math_equiv_chain_of_thought": "accuracy", "omni_math_accuracy": "accuracy",
              "ifeval_strict_accuracy": "accuracy", "pass": "pass@1", "bleu_4": "bleu", "rouge_2": "rouge_2",
              "wildbench_score_rescaled": "score", "bits_per_byte": "bits_per_byte"}


def parse_run_name(rn):
    head, _, args = rn.partition(":")
    kv = {}
    for part in re.split(r",(?=[A-Za-z_]+=)", args) if args else []:
        k, _, v = part.partition("=")
        kv[k] = v
    return head, kv


def run_first_seen(board, kind):
    """(run, suite) -> date of the earliest release / suite dir whose runs_to_run_suites lists that run in that suite.
    For release boards this is the release that introduced the suite; for rolling-suite boards (vhelm, audio) it is
    the first suite snapshot that contained the run."""
    first, dates = {}, {}
    base = os.path.join(RAW, board, kind)
    for v in sorted(os.listdir(base), key=vkey):
        s = load_json(os.path.join(base, v, "summary.json"))
        if not s:
            continue
        dates[v] = s.get("date")
        r2s = load_json(os.path.join(base, v, "runs_to_run_suites.json")) or {}
        for rn, su in r2s.items():
            first.setdefault((rn, su), s.get("date"))
    return first, dates


def classic_first_published():
    """run name (without data_augmentation) -> (suite, date) of the first old classic suite that listed it."""
    out = {}
    base = os.path.join(RAW, "classic", "runs")
    if not os.path.isdir(base):
        return out
    for su in sorted(os.listdir(base), key=vkey):
        s = load_json(os.path.join(base, su, "summary.json"))
        specs = load_json(os.path.join(base, su, "run_specs.json"))
        if not s or not specs:
            continue
        for sp in specs:
            out.setdefault(strip_aug(sp["name"]), (su, s.get("date")))
    return out


def strip_aug(rn):
    return re.sub(r",data_augmentation=[^,]*", "", rn)


def num(x):
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    return None


def model_lookup(schema):
    by_id, by_disp = {}, {}
    for m in schema.get("models", []):
        by_id[m["name"].replace("/", "_")] = m
        by_id[m["name"]] = m
        by_disp.setdefault(m.get("display_name"), m)
    return by_id, by_disp


def cell_runs(cell):
    rns = list(cell.get("run_spec_names") or [])
    href = cell.get("href") or ""
    if "runSpecs=" in href:
        q = urllib.parse.parse_qs(href.split("?", 1)[-1])
        for x in q.get("runSpecs", []):
            try:
                rns += json.loads(x)
            except ValueError:
                pass
    return rns


def scores_board(board, yaml_models):
    man = json.load(open(os.path.join(RAW, board, "manifest.json")))
    kind, latest = man["kind"], man["latest"]
    rdir = os.path.join(RAW, board, kind, latest)
    schema = load_json(os.path.join(rdir, "schema.json"))
    r2s = load_json(os.path.join(rdir, "runs_to_run_suites.json")) or {}
    first_seen, rel_dates = run_first_seen(board, kind)
    classic_first = classic_first_published() if board == "classic" else {}
    metrics = {m["name"]: m for m in schema.get("metrics", [])}
    by_id, by_disp = model_lookup(schema)
    groups = {g["name"]: g for g in schema.get("run_groups", [])}
    src = BOARDS[board]
    rows, log, models_seen = [], [], {}

    def model_of(run_names, disp):
        mids = set()
        for rn in run_names or []:
            _, kv = parse_run_name(rn)
            if "model" in kv:
                mids.add(kv["model"])
        m = None
        for mid in sorted(mids):
            m = by_id.get(mid) or m
        if m is None and disp in by_disp:
            m = by_disp[disp]
        if m is None and len(mids) == 1:
            mid = next(iter(mids))
            ym = yaml_models.get(mid) or yaml_models.get(mid.replace("_", "/", 1))
            return ym or {"name": mid, "display_name": disp}
        if m is None and disp:
            m = yaml_models.get(disp)
        return m

    def run_meta(run_names):
        dates, settings, firsts = [], set(), []
        for rn in run_names or []:
            su = r2s.get(rn)
            d = first_seen.get((rn, su)) or rel_dates.get(su)
            if d:
                dates.append(d)
            if classic_first:
                cf_ = classic_first.get(strip_aug(rn))
                if cf_:
                    firsts.append(cf_)
            _, kv = parse_run_name(rn)
            for k, v in kv.items():
                if k not in DATA_KEYS and k not in ("model", "model_deployment", "groups", "eval_split"):
                    settings.add(f"{k}={v}")
        first_note = ""
        if firsts:
            su, d = min(firsts, key=lambda x: x[1] or "9999")
            first_note = f"run first published in classic suite {su} ({d}); value is from suite used by release {latest}"
        return (max(dates) if dates else ""), ";".join(sorted(settings)), first_note

    gdir = os.path.join(rdir, "groups")
    for fn in sorted(os.listdir(gdir)):
        if not fn.endswith(".json"):
            continue
        gname = fn[:-5]
        g = groups.get(gname)
        tables = load_json(os.path.join(gdir, fn))
        url = f"{OBJ}{board}/benchmark_output/{kind}/{latest}/groups/{fn}"
        if g is None:
            log.append(f"{gname}: not in schema run_groups, skipped")
            continue
        env = g.get("environment") or {}
        main = env.get("main_name")
        # display name -> run names, collected over every table of the file (classic keeps them in row hrefs)
        disp_runs = {}
        for t in tables:
            for row in t["rows"]:
                disp_runs.setdefault(row[0].get("value"), set()).update(rn for c in row for rn in cell_runs(c))
        if g.get("subgroups") and not main:
            if gname != "core_scenarios" or not tables:
                continue  # category / ablation aggregates are left out
            t = tables[0]
            hdr = t["header"]
            for ci, h in enumerate(hdr[1:], 1):
                hv = h.get("value", "")
                if hv not in ("Mean win rate", "Mean score"):
                    continue
                for row in t["rows"]:
                    v = num(row[ci].get("value"))
                    if v is None:
                        continue
                    disp = row[0].get("value")
                    rns = sorted(disp_runs.get(disp, ()))
                    m = model_of(rns, disp)
                    if m is None:
                        log.append(f"{gname}: unmapped model {disp}")
                        continue
                    date, _, first_note = run_meta(rns)
                    models_seen[m["name"]] = m
                    win = "win" in hv.lower()
                    rows.append([src, m["name"], m.get("creator_organization", ""),
                                 f"HELM {board} - {g.get('display_name', gname)} - {hv}", "",
                                 "win_rate" if win else "score", f"{v:.6g}", "fraction", "", "",
                                 "", date, 0, url,
                                 "; ".join(x for x in [
                                     f"aggregate over subgroups: {','.join(g['subgroups'])}",
                                     f"table '{t['title']}'", f"display name '{disp}'",
                                     "win rate depends on the set of models in this release" if win else "",
                                     first_note] if x)])
            continue
        if not main or main == "none":
            log.append(f"{gname}: no main metric, skipped")
            continue
        mm = metrics.get(main, {"name": main, "display_name": main})
        want = {mm.get("display_name"), mm.get("short_display_name"), main}
        for ti, t in enumerate(tables):
            hdr = t["header"]
            col, pert = None, None
            for ci, h in enumerate(hdr[1:], 1):
                md = h.get("metadata") or {}
                if md.get("metric") in want and not md.get("perturbation"):
                    col = ci
                    break
            if col is None:  # some VHELM groups only have a perturbed column (e.g. translated A-OKVQA)
                for ci, h in enumerate(hdr[1:], 1):
                    md = h.get("metadata") or {}
                    if md.get("metric") in want:
                        col, pert = ci, md.get("perturbation")
                        break
            if col is None:
                log.append(f"{gname}/{t.get('title')}: main metric {main} column not found")
                continue
            lower = bool(hdr[col].get("lower_is_better"))
            evc = next((ci for ci, h in enumerate(hdr[1:], 1)
                        if (h.get("metadata") or {}).get("metric") == "# eval"), None)
            subset = t.get("title", "") if ti > 0 else ""
            run_group = (hdr[col].get("metadata") or {}).get("run_group") or g.get("short_display_name") \
                or g.get("display_name") or gname
            for row in t["rows"]:
                cell = row[col]
                v = num(cell.get("value"))
                if v is None:
                    continue
                disp = row[0].get("value")
                rns = cell_runs(cell) or cell_runs(row[0])
                if not rns and ti == 0:
                    rns = sorted(disp_runs.get(disp, ()))
                m = model_of(rns, disp)
                if m is None:
                    log.append(f"{gname}: unmapped model {disp}")
                    continue
                date, setting, first_note = run_meta(rns)
                n_items = ""
                if evc is not None:
                    ev = num(row[evc].get("value"))  # mean # eval per run
                    if ev is not None:
                        n_runs = len({strip_aug(r) for r in rns}) or 1
                        n_items = str(int(round(ev * n_runs)))
                scale = "fraction" if (not lower and -1e-9 <= v <= 1 + 1e-9) else "other"
                notes = [f"helm_group={gname}", f"helm_metric={main}", f"split={env.get('main_split', '')}",
                         f"display name '{disp}'"]
                if pert:
                    notes.append(f"only a perturbed column exists: perturbation={pert}")
                if lower:
                    notes.append("lower is better")
                if scale == "other" and not lower:
                    notes.append("value outside 0-1 (raw metric scale)")
                if cell.get("contamination_level"):
                    notes.append(f"contamination_level={cell['contamination_level']}")
                if len(rns) > 1:
                    notes.append(f"mean over {len(rns)} HELM runs")
                if first_note:
                    notes.append(first_note)
                models_seen[m["name"]] = m
                rows.append([src, m["name"], m.get("creator_organization", ""), run_group, subset,
                             METRIC_MAP.get(main, main), f"{v:.6g}", scale, "", n_items, setting, date, 0, url,
                             "; ".join(notes)])
    # aggregate rows whose table carries no run names (classic): date = latest run date of that model on this board
    mdate = {}
    for r in rows:
        if r[11]:
            mdate[r[1]] = max(mdate.get(r[1], ""), r[11])
    for r in rows:
        if not r[11] and r[3].startswith("HELM ") and mdate.get(r[1]):
            r[11] = mdate[r[1]]
            r[14] += "; eval_date = latest run date of this model on this board"
    seen, out = set(), []
    for r in rows:
        k = (r[1], r[3], r[4], r[5], r[10])
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    path = os.path.join(NORM, f"{src}.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(SCORE_COLS)
        w.writerows(out)
    return out, log, models_seen, schema



def load_yaml_models():
    p = os.path.join(RAW, "model_metadata.yaml")
    if not os.path.exists(p):
        return {}
    import yaml
    d = yaml.safe_load(open(p))
    out = {}
    for m in d.get("models", []):
        out[m["name"]] = m
        if m.get("display_name"):
            out.setdefault(m["display_name"], m)
    return out


def scores():
    os.makedirs(NORM, exist_ok=True)
    os.makedirs(META, exist_ok=True)
    yaml_models = load_yaml_models()
    all_models, summary = {}, {}
    for board in BOARDS:
        if not os.path.exists(os.path.join(RAW, board, "manifest.json")):
            continue
        rows, log, seen, schema = scores_board(board, yaml_models)
        for name, m in seen.items():
            all_models.setdefault(name, m)
        dates = sorted(r[11] for r in rows if r[11])
        summary[board] = {"rows": len(rows), "models": len({r[1] for r in rows}),
                          "benchmarks": len({r[3] for r in rows}), "dates": [dates[0], dates[-1]] if dates else None,
                          "log": log[:40], "n_log": len(log)}
        print(board, json.dumps({k: v for k, v in summary[board].items() if k != "log"}))
    # model metadata: schema entry from the boards, falling back to HELM's model_metadata.yaml
    cols = ["model_raw", "org", "release_date", "open_weights", "params_b", "active_params_b",
            "training_compute_flop", "training_cutoff", "is_reasoning", "base_or_chat", "is_merge_or_finetune", "url"]
    with open(os.path.join(META, "models_helm.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for name in sorted(all_models):
            m = dict(yaml_models.get(name, {}))
            m.update({k: v for k, v in all_models[name].items() if v not in (None, "")})
            access = m.get("access")
            ow = {"open": 1, "limited": 0, "closed": 0}.get(access, "")
            npar = m.get("num_parameters")
            params = f"{npar / 1e9:.6g}" if isinstance(npar, (int, float)) and npar > 0 else ""
            urlm = re.search(r"\((https?://[^)\s]+)\)", m.get("description", "") or "")
            tags = m.get("tags") or []
            boc = "chat" if "INSTRUCTION_FOLLOWING_MODEL_TAG" in tags else ""
            w.writerow([name, m.get("creator_organization", "") or m.get("creator_organization_name", ""),
                        str(m.get("release_date") or ""), ow, params, "", "", "", "", boc, "",
                        urlm.group(1) if urlm else ""])
    json.dump(summary, open(os.path.join(RAW, "scores_summary.json"), "w"), indent=1)


# ----------------------------------------------------------------------------------------------- items
ITEM_BOARDS = ["lite", "mmlu", "capabilities"]
ITEM_BENCH_ID = {
    ("lite", "narrative_qa"): "narrativeqa", ("lite", "natural_qa_openbook_longans"): "naturalquestions_openbook",
    ("lite", "natural_qa_closedbook"): "naturalquestions_closedbook", ("lite", "openbookqa"): "openbookqa",
    ("lite", "mmlu"): "mmlu_helm_lite5", ("lite", "math_chain_of_thought"): "math",
    ("lite", "gsm"): "gsm8k", ("lite", "legalbench"): "legalbench", ("lite", "med_qa"): "medqa",
    ("lite", "wmt_14"): "wmt14", ("mmlu", "mmlu"): "mmlu",
    ("capabilities", "mmlu_pro"): "mmlu_pro", ("capabilities", "gpqa"): "gpqa_main",
    ("capabilities", "ifeval"): "ifeval", ("capabilities", "wildbench"): "wildbench",
    ("capabilities", "omni_math"): "omni_math",
}


def items():
    import pandas as pd
    os.makedirs(ITEMS, exist_ok=True)
    report = {}
    for board in ITEM_BOARDS:
        man = json.load(open(os.path.join(RAW, board, "manifest.json")))
        rdir = os.path.join(RAW, board, man["kind"], man["latest"])
        schema = load_json(os.path.join(rdir, "schema.json"))
        groups = {g["name"]: g for g in schema["run_groups"]}
        r2s = load_json(os.path.join(rdir, "runs_to_run_suites.json"))
        specs = load_json(os.path.join(rdir, "run_specs.json"))
        run_groups = {s["name"]: s.get("groups", []) for s in specs}
        by_id, _ = model_lookup(schema)
        jobs = []
        for rn, suite in r2s.items():
            gs = [x for x in run_groups.get(rn, []) if (board, x) in ITEM_BENCH_ID]
            if not gs:
                continue
            gname = gs[0]
            main = (groups.get(gname, {}).get("environment") or {}).get("main_name")
            split = (groups.get(gname, {}).get("environment") or {}).get("main_split")
            if not main:
                continue
            jobs.append((rn, suite, gname, main, split))
        print(board, "runs to fetch:", len(jobs), flush=True)

        def work(job):
            rn, suite, gname, main, split = job
            url = f"{OBJ}{board}/benchmark_output/runs/{suite}/{urllib.parse.quote(rn, safe='')}/per_instance_stats.json"
            b = http_get(url)
            if b is None:
                return job, None, "404"
            data = json.loads(b)
            del b
            _, kv = parse_run_name(rn)
            m = by_id.get(kv.get("model", ""))
            model = m["name"] if m else kv.get("model", "")
            prefix = ",".join(f"{k}={v}" for k, v in kv.items() if k in DATA_KEYS)
            recs = []
            for inst in data:
                if inst.get("perturbation"):
                    continue
                val = None
                for st in inst.get("stats", []):
                    nm = st.get("name", {})
                    if nm.get("name") == main and not nm.get("perturbation") and (
                            split is None or nm.get("split") == split) and st.get("count", 0) > 0:
                        val = st["sum"] / st["count"]
                        break
                if val is None:
                    continue
                iid = (prefix + "/" if prefix else "") + inst["instance_id"]
                recs.append((model, iid, float(val), int(inst.get("train_trial_index", 0))))
            return job, recs, None

        per_bench = {}
        errors = []
        with cf.ThreadPoolExecutor(8) as ex:
            for i, (job, recs, err) in enumerate(ex.map(work, jobs)):
                if err or not recs:
                    errors.append(f"{job[0]}: {err or 'no main-metric stats'}")
                    continue
                per_bench.setdefault(ITEM_BENCH_ID[(board, job[2])], []).extend(recs)
                if i % 500 == 0:
                    print(f"  {board} {i}/{len(jobs)}", flush=True)
        for bid, recs in per_bench.items():
            df = pd.DataFrame(recs, columns=["model_raw", "item_id", "correct", "run"])
            df = df.drop_duplicates(["model_raw", "item_id", "run"])
            if df["run"].nunique() == 1:
                df = df.drop(columns="run")
            df.to_parquet(os.path.join(ITEMS, f"{bid}.parquet"), index=False)
            report[bid] = {"board": board, "rows": len(df), "models": int(df.model_raw.nunique()),
                           "items": int(df.item_id.nunique()),
                           "binary": bool(df["correct"].isin([0.0, 1.0]).all())}
            print(bid, report[bid], flush=True)
        report[f"_{board}_errors"] = errors
    json.dump(report, open(os.path.join(RAW, "items_summary.json"), "w"), indent=1)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd in ("fetch", "all"):
        fetch()
    if cmd in ("scores", "all"):
        scores()
    if cmd in ("items", "all"):
        items()
