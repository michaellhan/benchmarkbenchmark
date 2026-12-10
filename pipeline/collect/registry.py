"""Build data/meta/benchmarks_registry.csv from the curated seed (registry_seed.py) plus fetched metadata.

Fetches (cached under data/raw/registry/; pass --refresh to re-download):
  arXiv API            -> v1 publication date, title, abstract   (data/raw/registry/arxiv/*.xml)
  HF Hub API           -> dataset licence, createdAt               (data/raw/registry/hf_api/*.json)
  HF datasets-server   -> rows per split (n_items_test)            (data/raw/registry/hf_size/*.json)
  GitHub API           -> repo created_at for repo-only benchmarks (data/raw/registry/github/*.json)
Reads local files written by other collectors:
  data/raw/epoch/benchmark_data/benchmark_metadata.csv  (release_date, random_baseline)
  data/raw/matharena/github/configs/competitions/**.yaml (competition date, n_problems)
Writes:
  data/meta/benchmarks_registry.csv
  data/raw/registry/arxiv_titles.tsv              (seed id -> fetched title, for checking arXiv ids)
  data/raw/registry/unmatched_benchmark_names.csv (benchmark_raw strings in data/normalized/ with no registry match)

Usage: .venv/bin/python -I pipeline/collect/registry.py [--refresh] [--offline]
"""
from __future__ import annotations

import csv
import json
import re
import runpy
import sys
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "registry"
OUT = ROOT / "data" / "meta" / "benchmarks_registry.csv"
EPOCH_META = ROOT / "data" / "raw" / "epoch" / "benchmark_data" / "benchmark_metadata.csv"
MA_CONF = ROOT / "data" / "raw" / "matharena" / "github" / "configs" / "competitions"
MA_URL = "https://github.com/eth-sri/matharena/blob/main/configs/competitions/"
EPOCH_URL = "https://epoch.ai/data/benchmark_data.zip"
UA = {"User-Agent": "benchmarkbenchmark-collector/0.1 (research; public metadata)"}

COLS = ["benchmark_id", "name", "aliases", "category", "release_date", "paper_url", "n_items_test",
        "answer_format", "chance_level", "human_baseline", "label_error_rate", "label_error_source",
        "test_set_public", "private_holdout", "dynamic_refresh", "canary_string", "version_of", "license", "notes"]
CATS = {"knowledge", "reasoning", "math", "code", "agentic", "long_context", "multimodal", "safety",
        "instruction_following", "preference", "multilingual", "other"}

REFRESH = "--refresh" in sys.argv
OFFLINE = "--offline" in sys.argv
ATOM = "{http://www.w3.org/2005/Atom}"


def get(url, tries=6, sleep=5.0):
    last = None
    for i in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=60)
            if r.status_code == 200 and "Rate exceeded" not in r.text[:200]:
                return r
            last = f"{r.status_code} {r.text[:120]!r}"
            if r.status_code in (401, 403, 404):
                return r
        except requests.RequestException as e:
            last = repr(e)
        time.sleep(sleep * (i + 1))
    print("  giving up:", url, last, file=sys.stderr)
    return None


# ---------------------------------------------------------------- arXiv
def fetch_arxiv(ids):
    d = RAW / "arxiv"
    d.mkdir(parents=True, exist_ok=True)
    meta = {}
    for f in sorted(d.glob("batch_*.xml")):
        meta.update(parse_arxiv(f.read_text()))
    todo = sorted(i for i in ids if i not in meta) if not REFRESH else sorted(ids)
    if OFFLINE:
        todo = []
    n0 = len(list(d.glob("batch_*.xml")))
    for k in range(0, len(todo), 20):
        chunk = todo[k:k + 20]
        url = "https://export.arxiv.org/api/query?max_results=100&id_list=" + ",".join(chunk)
        r = get(url, tries=8, sleep=6.0)
        if r is None:
            continue
        got = parse_arxiv(r.text)
        if not got:
            print("  arXiv returned no entries for", chunk[:3], "...", file=sys.stderr)
            continue
        (d / f"batch_{chunk[0]}_{len(chunk)}.xml").write_text(r.text)
        meta.update(got)
        time.sleep(8)
    # fallback for ids the API would not serve (429s): the arxiv.org abstract page
    for i in sorted(ids):
        if i in meta:
            continue
        f = d / f"abs_{i}.html"
        if not f.exists() or REFRESH:
            if OFFLINE:
                continue
            r = get(f"https://arxiv.org/abs/{i}", tries=3, sleep=5.0)
            if r is None or r.status_code != 200:
                continue
            f.write_text(r.text)
            time.sleep(3)
        got = parse_abs(f.read_text())
        if got:
            meta[i] = got
    return meta


def parse_abs(html):
    import html as H
    t = re.search(r'<meta name="citation_title" content="([^"]*)"', html)
    v1 = re.search(r"\[v1\]</strong>\s*\w{3}, (\d{1,2} \w{3} \d{4})", html) or \
        re.search(r"Submitted on (\d{1,2} \w{3} \d{4})", html)
    ab = re.search(r'<meta name="citation_abstract" content="([^"]*)"', html, re.S)
    if not (t and v1):
        return None
    from datetime import datetime
    return {"published": datetime.strptime(v1.group(1), "%d %b %Y").strftime("%Y-%m-%d"),
            "title": " ".join(H.unescape(t.group(1)).split()),
            "summary": " ".join(H.unescape(ab.group(1)).split()) if ab else ""}


def parse_arxiv(text):
    out = {}
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return out
    for e in root.findall(ATOM + "entry"):
        eid = (e.findtext(ATOM + "id") or "").strip()
        m = re.search(r"abs/([^v]+)(v\d+)?$", eid)
        if not m:
            continue
        title = " ".join((e.findtext(ATOM + "title") or "").split())
        if title.lower() == "error":
            continue
        out[m.group(1)] = {
            "published": (e.findtext(ATOM + "published") or "")[:10],
            "title": title,
            "summary": " ".join((e.findtext(ATOM + "summary") or "").split()),
        }
    return out


# ---------------------------------------------------------------- HF
def cache_json(sub, key, url):
    d = RAW / sub
    d.mkdir(parents=True, exist_ok=True)
    f = d / (re.sub(r"[^A-Za-z0-9._-]+", "__", key) + ".json")
    if f.exists() and not REFRESH:
        return json.loads(f.read_text())
    if OFFLINE:
        return None
    r = get(url, tries=3, sleep=2.0)
    if r is None:
        return None
    try:
        js = r.json()
    except ValueError:
        js = {"_error": r.status_code}
    if r.status_code != 200:
        js = {"_error": r.status_code, "_body": r.text[:300]}
    f.write_text(json.dumps(js, indent=1))
    time.sleep(0.5)
    return js


def hf_info(ds):
    return cache_json("hf_api", ds, f"https://huggingface.co/api/datasets/{ds}")


def hf_rows(ds, config, split):
    js = cache_json("hf_size", ds, f"https://datasets-server.huggingface.co/size?dataset={ds}")
    if not js or "size" not in js:
        return None
    tot, hit = 0, False
    for s in js["size"].get("splits", []):
        if config not in ("*", s.get("config")):
            continue
        if split not in ("*", s.get("split")):
            continue
        tot += int(s.get("num_rows") or 0)
        hit = True
    return tot if hit else None


def hf_license(info):
    if not info or "_error" in info:
        return ""
    lic = (info.get("cardData") or {}).get("license")
    if isinstance(lic, list):
        lic = "|".join(lic)
    if not lic:
        tags = [t[8:] for t in info.get("tags", []) if t.startswith("license:")]
        lic = "|".join(tags)
    return lic or ""


# ---------------------------------------------------------------- local sources
def epoch_meta():
    out = {}
    if not EPOCH_META.exists():
        return out
    with open(EPOCH_META, newline="") as fh:
        for r in csv.DictReader(fh):
            out[r["benchmark"]] = r
    return out


def matharena_conf(rel):
    f = MA_CONF / rel
    if not f.exists():
        return {}
    t = f.read_text()
    d = re.search(r"^date:\s*['\"]?(\d{4}-\d{2}-\d{2})", t, re.M)
    n = re.search(r"^n_problems:\s*(\d+)", t, re.M)
    return {"date": d.group(1) if d else "", "n": int(n.group(1)) if n else None}


# ---------------------------------------------------------------- aliases
def norm(s):
    s = s.lower().replace("’", "'").replace("‘", "'").replace("–", "-").replace("—", "-")
    return re.sub(r"[^a-z0-9τ²∞+]+", "", s)


def shot_aliases(name, shots):
    out = []
    for k in shots or []:
        out += [f"{name} ({k}-shot)", f"{name} {k}-shot", f"{name} ({k}-shot, CoT)", f"{name} {k}-shot CoT"]
    if shots:
        out += [f"{name} (CoT)", f"{name} CoT"]
    return out


def fmt_chance(fmt):
    m = re.fullmatch(r"mc(\d+)", fmt or "")
    if m:
        return round(1 / int(m.group(1)), 4)
    if fmt in ("exact", "numeric", "code_exec", "agentic_env", "llm_judge", "human_pref"):
        return 0.0
    return None


def main():
    seed = runpy.run_path(str(Path(__file__).with_name("registry_seed.py")))["S"]
    ids = [e["benchmark_id"] for e in seed]
    dup = {i for i in ids if ids.count(i) > 1}
    assert not dup, f"duplicate ids {dup}"

    arx = fetch_arxiv({e["arxiv"] for e in seed if e.get("arxiv")})
    print(f"arXiv metadata for {len(arx)} papers")
    em = epoch_meta()
    gh_meta = {}
    for e in seed:
        if e.get("gh"):
            gh_meta[e["gh"]] = cache_json("github", e["gh"], f"https://api.github.com/repos/{e['gh']}")

    rows, titles, problems = [], [], []
    for e in seed:
        bid = e["benchmark_id"]
        assert e["category"] in CATS, (bid, e["category"])
        notes = [e["notes"]] if e.get("notes") else []
        # --- paper + dates
        a = arx.get(e.get("arxiv") or "")
        paper_url = f"https://arxiv.org/abs/{e['arxiv']}" if e.get("arxiv") else e.get("url", "")
        if e.get("arxiv"):
            titles.append((bid, e["arxiv"], a["title"] if a else "NOT FETCHED", a["published"] if a else ""))
            if not a:
                problems.append(f"{bid}: arXiv {e['arxiv']} not fetched")
        cands = []  # (date, label)
        if a:
            cands.append((a["published"], f"arXiv v1 {e['arxiv']}"))
        ep = em.get(e.get("epoch") or "")
        if e.get("epoch") and not ep:
            problems.append(f"{bid}: Epoch name {e['epoch']!r} not in benchmark_metadata.csv")
        if ep and ep.get("release_date"):
            cands.append((ep["release_date"], f"Epoch benchmark_metadata ({EPOCH_URL})"))
        if e.get("date"):
            cands.append((e["date"], e.get("date_src", "")))
        ma = matharena_conf(e["ma"]) if e.get("ma") else {}
        if e.get("ma") and not ma:
            problems.append(f"{bid}: MathArena config {e['ma']} missing")
        if ma.get("date"):
            cands.append((ma["date"], f"MathArena config {MA_URL}{e['ma']}"))
        gh = gh_meta.get(e.get("gh") or "")
        if gh and gh.get("created_at"):
            cands.append((gh["created_at"][:10], f"GitHub repo created_at (https://github.com/{e['gh']})"))
        hfds = e.get("hf", "").split("|")[0] if e.get("hf") else e.get("hf_info", "")
        info = hf_info(hfds) if hfds else None
        hf_created = (info or {}).get("createdAt", "")[:10] if info and "_error" not in info else ""
        if e.get("prefer_epoch_date") and ep and ep.get("release_date"):
            rel, rel_src = ep["release_date"], f"Epoch benchmark_metadata ({EPOCH_URL})"
        elif e.get("hf_date") and hf_created:
            rel, rel_src = hf_created, f"HF dataset createdAt (https://huggingface.co/datasets/{hfds})"
        elif cands:
            rel, rel_src = min(cands, key=lambda c: (c[0], not c[1].startswith("arXiv")))  # ties -> cite arXiv
            ds = sorted({c[0] for c in cands})
            if len(ds) > 1:
                from datetime import date
                d0, d1 = date.fromisoformat(ds[0]), date.fromisoformat(ds[-1])
                if (d1 - d0).days > 31:
                    notes.append("dates differ: " + "; ".join(f"{d} {lab.split(' (')[0]}" for d, lab in sorted(cands)))
        elif hf_created:
            rel, rel_src = hf_created, f"HF dataset createdAt (https://huggingface.co/datasets/{hfds})"
        else:
            rel, rel_src = "", ""
        if rel_src:
            notes.append(f"release_date: {rel_src}")
        if not paper_url and rel_src:
            paper_url = rel_src
        # --- items
        n, n_src = "", ""
        if e.get("hf"):
            ds, cfg, split = (e["hf"].split("|") + ["*", "test"])[:3]
            v = hf_rows(ds, cfg, split)
            if v:
                n, n_src = v, f"HF datasets-server {ds} config={cfg} split={split}"
            else:
                problems.append(f"{bid}: no HF row count for {e['hf']}")
        if n == "" and e.get("n"):
            n, n_src = e["n"], e.get("n_src", "")
        if n == "" and ma.get("n"):
            n, n_src = ma["n"], "MathArena config n_problems"
        if n_src:
            notes.append(f"n_items: {n_src}")
        # --- chance
        if "chance" in e:
            ch = e["chance"]
        elif ep and ep.get("random_baseline") not in (None, ""):
            ch = round(float(ep["random_baseline"]), 4)
        else:
            ch = fmt_chance(e.get("fmt"))
        # --- licence
        lic = e.get("lic") or hf_license(info)
        # --- aliases
        al, seen = [], {e["name"].lower()}
        for s in [bid] + list(e.get("aliases", [])) + shot_aliases(e["name"], e.get("shots")):
            k = s.strip()
            if k and k.lower() not in seen:  # keep spelling variants; drop exact (case-insensitive) repeats
                al.append(k)
                seen.add(k.lower())
        f01 = lambda v: "" if v is None else int(v)
        rows.append({
            "benchmark_id": bid, "name": e["name"], "aliases": "|".join(al), "category": e["category"],
            "release_date": rel, "paper_url": paper_url, "n_items_test": n, "answer_format": e.get("fmt", ""),
            "chance_level": "" if ch is None else ch, "human_baseline": e.get("human", ""),
            "label_error_rate": e.get("lerr", ""), "label_error_source": e.get("lerr_src", ""),
            "test_set_public": f01(e.get("pub")), "private_holdout": f01(e.get("priv")),
            "dynamic_refresh": f01(e.get("dyn")), "canary_string": f01(e.get("canary")),
            "version_of": e.get("ver", ""), "license": lic, "notes": " ".join(x.rstrip(".") + "." for x in notes),
        })

    # --- alias collisions (case/punctuation-insensitive)
    owner = defaultdict(set)
    for r in rows:
        for s in [r["benchmark_id"], r["name"]] + r["aliases"].split("|"):
            if s:
                owner[norm(s)].add(r["benchmark_id"])
    coll = {k: v for k, v in owner.items() if len(v) > 1}
    for k, v in sorted(coll.items()):
        problems.append(f"alias collision {k!r}: {sorted(v)}")
    ver_ok = {r["benchmark_id"] for r in rows}
    for r in rows:
        if r["version_of"] and r["version_of"] not in ver_ok:
            problems.append(f"{r['benchmark_id']}: version_of {r['version_of']} unknown")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["benchmark_id"]))
    with open(RAW / "arxiv_titles.tsv", "w", encoding="utf-8") as fh:
        fh.write("benchmark_id\tarxiv\tpublished\ttitle\n")
        for t in titles:
            fh.write(f"{t[0]}\t{t[1]}\t{t[3]}\t{t[2]}\n")

    # --- unmatched names across data/normalized
    unmatched = defaultdict(int)
    for f in sorted((ROOT / "data" / "normalized").glob("*.csv")):
        try:
            with open(f, newline="", encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    b = r.get("benchmark_raw") or ""
                    # a name counts as matched if it matches exactly or once "(...)" settings are dropped
                    if b and norm(b) not in owner and norm(re.sub(r"\(.*?\)", "", b)) not in owner:
                        unmatched[(r.get("source", f.stem), b)] += 1
        except Exception as ex:  # noqa: BLE001
            problems.append(f"could not scan {f.name}: {ex}")
    with open(RAW / "unmatched_benchmark_names.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["source", "benchmark_raw", "n_rows"])
        for (s, b), c in sorted(unmatched.items()):
            w.writerow([s, b, c])
    with open(RAW / "problems.txt", "w", encoding="utf-8") as fh:
        fh.write("\n".join(problems) + "\n")
    print(f"wrote {len(rows)} benchmarks -> {OUT}")
    print(f"{len(problems)} problems (data/raw/registry/problems.txt); "
          f"{len(unmatched)} unmatched (source, benchmark_raw) pairs")


if __name__ == "__main__":
    main()
