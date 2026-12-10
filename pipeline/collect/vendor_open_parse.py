"""Parse fetched READMEs into data/normalized/vendor_<org>.csv for open-model vendors.

Run: .venv/bin/python -I pipeline/collect/vendor_open_parse.py [org ...]
Needs data/raw/vendor_<org>/pages/ from vendor_open_fetch.py. Offline and deterministic.
Also merges hand-transcribed rows from pipeline/collect/vendor_manual/vendor_<org>_manual.csv if present.
"""
import csv
import json
import pathlib
import re
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_open_common import EXCLUDE, ORGS, RAW, ROOT  # noqa: E402
from vendor_open_fix import special_records
from vendor_open_verify import apply as verify_apply  # corrections from the 2026-12-10 manual check
from vendor_open_tables import PAGE_ALIAS, Log, all_tables, interpret, model_org, set_page_alias  # noqa: E402


def PAGE_ALIAS_SELF(name):  # noqa: N802
    PAGE_ALIAS["self"] = name

COLUMNS = ["source", "model_raw", "model_org", "benchmark_raw", "subset", "metric", "value", "scale", "stderr",
           "n_items", "setting", "eval_date", "vendor_reported", "source_url", "notes"]

LOWER_BETTER = re.compile(r"hallucination|error rate|\bwer\b|\bcer\b|edit distance|toxic|refusal rate|↓|lower is better|"
                          r"omnidocbench|latency|perplexity|\bppl\b|attack success|\basr\b", re.I)


BASE_CTX = re.compile(r"\bbase[- ]?models?\b|\bbase model evaluation|pre-?trained models?|\bpretrain(ing)? eval|"
                      r"\bbase\b(?! on)", re.I)
CHAT_CTX = re.compile(r"\b(chat|instruct(ion)?(-tuned)?|post-?train(ed|ing)|aligned|sft|rl|reasoning|thinking)\b", re.I)
CHATTY = re.compile(r"\bbase\b|instruct|\bchat\b|chatgpt|gpt-?3\.5|-it\b|\binst\b|inst\.|thinking|reasoning|\bsft\b|\brl\b|"
                    r"\bo1|\bo3|\bo4|gpt-4|gpt-5|claude|gemini|\br1\b|qwq|-r1", re.I)


GROUP_SETTING = re.compile(r"chain[- ]of[- ]thought|\bcot\b|tool-integrated|w/ ?tools|with tools|no tools|w/o tools|\btir\b|program[- ]of|\bpot\b|thinking|"
                           r"reasoning mode|few-?shot|zero-?shot|\d+-shot|w/o|with |without |greedy|maj@|pass@|"
                           r"scaffold|budget", re.I)


# labels that are model specs, costs or speeds rather than benchmarks (rows/columns dropped)
NOT_BENCH = re.compile(r"\bflops?\b|flop×|\bheads?\b|gradient clipping|weight decay|\bepochs?\b|carbon|co₂|co2|"
                       r"hidden dim|\blayers\b|batch size|learning rate|warmup|training steps|^steps$|^counts?$|"
                       r"eval overlap|contamination|tok(ens)?/s|tok/sec|^tok/$|tokens? per second|throughput|latency|"
                       r"\bcost\b|\bprice\b|^in/m$|^out/m$|\$/|^%? ?↓$|^value$|^params?$|#params|vocab|"
                       r"context (length|window)|^seq(uence)? len|^(total )?tokens$|total samples|gpu hours|"
                       r"kwh|power consumption|memory \(gb\)|^size$|^(Δ|∆)\s*\d*$|\[a100s?\]|\[h100s?\]|\bgpus?\b|\[tokens\]|pretraining tokens|^max_|_frames$|^num_|^l_?(test|train|ref)$", re.I)


def page_meta(key):
    d = RAW / f"vendor_{key}"
    repos = {}
    p = d / "repos.json"
    if p.exists():
        for r in json.loads(p.read_text()):
            repos[r["id"]] = r
    return repos


def page_url(fname, repos, pages):
    stem = fname[:-3]
    if fname.startswith("hfpage__"):
        stem = "hf__" + fname[len("hfpage__"):-5]
    if stem.startswith("hf__"):
        rid = None
        for r in repos:
            if "hf__" + re.sub(r"[^A-Za-z0-9._-]+", "_", r) == stem:
                rid = r
                break
        if rid is None:
            return None, None, None
        sha = repos[rid].get("sha")
        url = f"https://huggingface.co/{rid}/blob/{sha or 'main'}/README.md"
        date = (repos[rid].get("createdAt") or "")[:10]
        return url, date, rid
    if fname.startswith("blog__"):
        stem = fname[:-3]
        uf = pages / (stem + ".url")
        url = uf.read_text().split("\n")[0].strip() if uf.exists() else ""
        txt = (pages / fname).read_text(errors="replace")[:3000]
        m = re.search(r"^date:\s*['\"]?(\d{4}-\d{2}-\d{2})", txt, re.M)
        return url or None, (m.group(1) if m else ""), "blog:" + stem[6:]
    if fname.startswith("arxiv__"):
        stem = fname[:-5]
        aid = stem[7:]
        uf, df = pages / (stem + ".url"), pages / (stem + ".date")
        url = uf.read_text().strip() if uf.exists() else f"https://arxiv.org/html/{aid}"
        date = df.read_text().split("\n")[0].strip() if df.exists() else ""
        return url, date, f"arXiv:{aid}"
    if stem.startswith("gh__"):
        g = stem[4:]
        owner, _, name = g.partition("_")
        br_f = pages / (stem + ".branch")
        br = br_f.read_text().strip() if br_f.exists() else "main"
        mf = pages / (stem + ".ghmeta")
        if mf.exists():
            first, sha = (mf.read_text().split("\n") + ["", ""])[:2]
            # pinned to the README commit that was fetched; date = README's first commit (publication proxy)
            return f"https://github.com/{owner}/{name}/blob/{sha}/README.md", first, f"{owner}/{name}"
        return f"https://github.com/{owner}/{name}/blob/{br}/README.md", "", f"{owner}/{name}"
    return None, None, None


def is_quant_or_derivative_title(model):
    return bool(re.search(r"\b(gguf|awq|gptq|int4|int8|fp8|w4a16|nvfp4)\b", model, re.I))


def parse_org(key):
    cfg = ORGS[key]
    vendor = cfg["org"]
    src = f"vendor_{key}"
    d = RAW / src
    pages = d / "pages"
    repos = page_meta(key)
    log = Log()
    set_page_alias(cfg.get("alias"), vendor)
    rows = []
    files = sorted(list(pages.glob("*.md")) + list(pages.glob("*.html")))
    # order: GitHub READMEs first (canonical), then HF cards by repo creation date (earliest first)

    def order(f):
        url, date, rid = page_url(f.name, repos, pages)
        return ({"gh": 0, "bl": 1, "hf": 2, "ar": 3}[f.name[:2]], date or "9999", f.name.replace("hfpage__", "hf__"))

    files.sort(key=order)
    for f in files:
        text = f.read_text(errors="replace")
        url, date, rid = page_url(f.name, repos, pages)
        if url is None:
            log.add("SKIP unknown page", f.name)
            continue
        if f.name.startswith("hf") and rid:
            nm = rid.split("/")[-1]
            if not re.search(cfg["include"], nm, re.I) or EXCLUDE.search(nm) or \
                    (cfg.get("exclude") and re.search(cfg["exclude"], nm, re.I)):
                log.add("SKIP excluded repo", f.name)
                continue
        tables = all_tables(text, rendered=f.name.startswith("hfpage__"))
        PAGE_ALIAS_SELF(rid.split("/")[-1] if f.name.startswith("hf") and rid else None)
        for t in tables:
            try:
                recs = special_records(f.name, t)
                if recs is None:
                    recs = interpret(t, vendor, log, f.name)
            except Exception as e:  # noqa: BLE001
                log.add("ERROR", f.name, t["start_line"], repr(e))
                continue
            for rec in recs:
                if NOT_BENCH.search(rec["benchmark"]) or NOT_BENCH.search(rec.get("bench_raw", "")) or \
                        NOT_BENCH.search(rec.get("subset", "") or ""):
                    log.add("SKIP not a benchmark", f.name, t["start_line"], rec["bench_raw"])
                    continue
                morg = model_org(rec["model"])
                if is_quant_or_derivative_title(rec["model"]):
                    continue
                vr = 1 if morg == vendor else 0
                notes = []
                ctx = t.get("context") or ""
                if BASE_CTX.search(ctx) and not CHATTY.search(rec["model"]) and not CHAT_CTX.search(ctx):
                    rec["model"] = rec["model"] + " (base)"
                    notes.append("suffix '(base)' added: table sits under a base/pretrained-model heading")
                if rec.get("category"):
                    notes.append(f"table category: {rec['category']}")
                    if GROUP_SETTING.search(rec["category"]):
                        rec["setting"] = "; ".join(x for x in [rec["setting"], rec["category"]] if x)
                if t.get("context"):
                    notes.append(f"table context: {t['context'][-300:]}")
                if rec.get("group"):
                    notes.append(f"column group: {rec['group']}")
                    if GROUP_SETTING.search(rec["group"]):
                        rec["setting"] = "; ".join(x for x in [rec["setting"], rec["group"]] if x)
                if rec.get("row_labels"):
                    notes.append(f"row labels: {rec['row_labels']}")
                stderr = ""
                if rec.get("extra", "").startswith("±"):
                    notes.append(f"cell shows {rec['raw_cell']} (± value in source; not converted to stderr "
                                 f"because it may be a std or CI)")
                elif rec.get("extra"):
                    notes.append(f"cell also shows ({rec['extra']})")
                if rec.get("note"):
                    notes.append(rec["note"])
                if rec.get("special"):
                    notes.append("column meaning transcribed by hand from the printed header (arXiv HTML "
                                 "misaligns this table's header cells); value from the HTML data row")
                elif rec.get("subset"):
                    notes.append("benchmark name taken from table caption/category; column/row label is the subset")
                if rec["bench_raw"] != rec["benchmark"]:
                    notes.append(f"benchmark label as printed: {rec['bench_raw']}")
                if rec["scale"] == "other":
                    notes.append("raw value as printed (not converted to a 0-1 fraction: non-percent unit, or every "
                                 "value in the row/column <= 10 so % vs 0-10 score is ambiguous)")
                if not vr:
                    notes.append(f"reported by {vendor} about competitor")
                where = {"gh": "GitHub README", "hf": "HF model card", "ar": "arXiv HTML",
                         "bl": "Vendor blog (markdown source on GitHub)"}[f.name[:2]]
                if f.name.startswith("hfpage__"):
                    where = "HF model card (rendered page)"
                notes.append(f"{where} {rid}, {t['kind']} table at line "
                             f"{t['start_line']}")
                scale = rec["scale"]
                text_dir = f"{rec['benchmark']} {rec.get('category','')} {rec['bench_raw']}"
                if scale == "fraction" and LOWER_BETTER.search(text_dir):
                    scale = "other"
                    notes.append("lower is better; kept as fraction 0-1 but scale=other")
                rows.append(dict(
                    source=src, model_raw=rec["model"], model_org=morg, benchmark_raw=rec["benchmark"],
                    subset=rec.get("subset", ""), metric=rec["metric"] or ("elo" if scale == "elo" else "score"),
                    value=(f"{rec['value']:.6f}".rstrip("0").rstrip(".") or "0") if isinstance(rec["value"], float)
                    else rec["value"],
                    scale=scale, stderr="", n_items="", setting=rec["setting"],
                    eval_date=date if vr else date, vendor_reported=vr, source_url=url,
                    notes="; ".join(notes)))
    # manual rows
    man = ROOT / "pipeline" / "collect" / "vendor_manual" / f"{src}_manual.csv"
    if man.exists():
        with open(man, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                rows.append({k: r.get(k, "") for k in COLUMNS})
    # dedupe identical numbers for the same model/benchmark/setting (same README mirrored on several repos)
    seen = set()
    out = []
    for r in rows:
        k = (r["model_raw"].lower(), r["benchmark_raw"].lower(), r["setting"].lower(), r["value"], r["subset"].lower())
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    out = verify_apply(src, out)
    norm = ROOT / "data" / "normalized" / f"{src}.csv"
    with open(norm, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        for r in out:
            w.writerow({k: r.get(k, "") for k in COLUMNS})
    with open(d / "parse_log.txt", "w") as fh:
        fh.write("\n".join(log.lines) + "\n\nUNKNOWN MODEL HEADERS (dropped):\n")
        for h, n in Counter(log.unknown_models).most_common():
            fh.write(f"{n}\t{h}\n")
    print(f"{src}: {len(out)} rows ({sum(1 for r in out if r['vendor_reported'] == 1)} vendor), "
          f"{len(set(r['model_raw'] for r in out))} models, {len(set(r['benchmark_raw'] for r in out))} benchmarks")
    return out


if __name__ == "__main__":
    keys = sys.argv[1:] or list(ORGS)
    for k in keys:
        if (RAW / f"vendor_{k}" / "pages").exists():
            parse_org(k)
