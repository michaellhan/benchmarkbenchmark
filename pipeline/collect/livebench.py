"""Collect LiveBench leaderboard scores per question release.

Sources (all public, no login):
  * https://livebench.ai/ (LiveBench 2.0 site). Its JS bundle lists the releases:
      v1 (one-shot questions, ICLR 2025): ./v1/table_<YYYY_MM_DD>.csv + categories_<date>.json (+ cost_<date>.csv)
      v2 (LiveBench 2.0, agentic, since 2026-12): ./data/<YYYYMMDD>/table.csv, categories.json, cost.csv,
      breakdown.json, notes.json
  * GitHub LiveBench/livebench.github.io (the v1 site, history 2024-06-03 .. 2026-07-06): the git history of each
    table file gives the date each model's scores were first published (eval_date).
  * Wayback Machine captures of livebench.ai table files made after the repo's last commit (to date models
    added to the v1 tables between 2026-07 and 2026-11).

Each v1 table holds scores on that release's question set (the questions of that release plus earlier ones
still active; see the LiveBench changelog). The release is recorded in `setting`.

Writes data/raw/livebench/{live_site,site_repo,wayback,fetch_log.json,derived_model_links.csv} and
data/normalized/livebench.csv.

Run: .venv/bin/python -I pipeline/collect/livebench.py [--no-download]
"""
import csv
import datetime as dt
import glob
import io
import json
import os
import re
import subprocess
import sys
import time

import pandas as pd
import requests

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW = os.path.join(ROOT, "data", "raw", "livebench")
LIVE = os.path.join(RAW, "live_site")
REPO = os.path.join(RAW, "site_repo")
WB = os.path.join(RAW, "wayback")
OUT = os.path.join(ROOT, "data", "normalized", "livebench.csv")
BASE = "https://livebench.ai"
UA = {"User-Agent": "benchmark-data-collector/0.1 (research; contact via repo)"}
COLS = ["source", "model_raw", "model_org", "benchmark_raw", "subset", "metric", "value", "scale", "stderr",
        "n_items", "setting", "eval_date", "vendor_reported", "source_url", "notes"]
REPO_RAW = "https://github.com/LiveBench/livebench.github.io/blob/{sha}/public/{f}"

V1_FALLBACK = ["2024-06-24", "2024-07-26", "2024-08-31", "2024-11-25", "2025-04-02", "2025-04-25", "2025-05-30",
               "2025-11-25", "2025-12-23", "2026-01-08", "2026-06-25"]
V2_FALLBACK = ["20261014", "20261025", "20261106"]


def get(url, **kw):
    for i in range(4):
        try:
            r = requests.get(url, headers=UA, timeout=60, **kw)
            if r.status_code in (200, 404):
                return r
        except requests.RequestException:
            pass
        time.sleep(3 * (i + 1))
    return None


def save(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(content)


# ---------------------------------------------------------------- download
def find_bundle():
    r = get(BASE + "/")
    m = re.search(r'src="\./(static/js/main\.[0-9a-f]+\.js)"', r.text)
    js = get(BASE + "/" + m.group(1)).text
    save(os.path.join(LIVE, "index.html"), r.content)
    save(os.path.join(LIVE, "main.js"), js.encode())
    return js


def releases_from_bundle(js):
    v1, v2 = V1_FALLBACK, V2_FALLBACK
    m = re.search(r'\[((?:"\d{4}-\d{2}-\d{2}",?)+)\]\.map\(e=>\(\{id:e,label:e,gen:"v1"', js)
    if m:
        v1 = re.findall(r'"(\d{4}-\d{2}-\d{2})"', m.group(1))
    m = re.search(r'=\[((?:"\d{8}",?)+)\],\w+="undefined"!==typeof window', js)
    if m:
        v2 = re.findall(r'"(\d{8})"', m.group(1))
    return v1, v2


def download():
    js = find_bundle()
    v1, v2 = releases_from_bundle(js)
    for d in v1:
        u = d.replace("-", "_")
        for f in (f"table_{u}.csv", f"categories_{u}.json", f"cost_{u}.csv"):
            r = get(f"{BASE}/v1/{f}")
            if r is not None and r.status_code == 200 and not r.text.lstrip().startswith("<"):
                save(os.path.join(LIVE, "v1", f), r.content)
    for rel in v2:
        for f in ("table.csv", "categories.json", "cost.csv", "breakdown.json", "notes.json", "llm_time.csv"):
            r = get(f"{BASE}/data/{rel}/{f}")
            if r is not None and r.status_code == 200 and not r.text.lstrip().startswith("<"):
                save(os.path.join(LIVE, "data", rel, f), r.content)
    # v1 site repo (history = publication dates)
    if os.path.isdir(os.path.join(REPO, ".git")):
        subprocess.run(["git", "-C", REPO, "pull", "-q", "--ff-only"], check=False)
    else:
        subprocess.run(["git", "clone", "-q", "https://github.com/LiveBench/livebench.github.io.git", REPO],
                       check=True)
    # Wayback captures of v1 tables made after the repo's last commit
    last = subprocess.run(["git", "-C", REPO, "log", "-1", "--format=%cd", "--date=format:%Y%m%d"],
                          capture_output=True, text=True).stdout.strip()
    os.makedirs(WB, exist_ok=True)
    for d in v1:
        u = d.replace("-", "_")
        for pat in (f"livebench.ai/table_{u}.csv*", f"livebench.ai/v1/table_{u}.csv*"):
            r = get("http://web.archive.org/cdx/search/cdx", params={
                "url": pat, "output": "json", "fl": "timestamp,original,digest", "filter": "statuscode:200",
                "collapse": "digest", "from": last})
            if r is None or r.status_code != 200 or not r.text.strip().startswith("["):
                continue
            for ts, orig, dig in r.json()[1:]:
                fn = os.path.join(WB, f"table_{u}__{ts}.csv")
                if os.path.exists(fn):
                    continue
                rr = get(f"http://web.archive.org/web/{ts}id_/{orig}")
                time.sleep(1.5)
                if rr is not None and rr.status_code == 200 and rr.text.startswith("model,"):
                    save(fn, rr.content)
    with open(os.path.join(RAW, "fetch_log.json"), "w") as f:
        json.dump({"fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                   "v1_releases": v1, "v2_releases": v2,
                   "site_repo_head": subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True,
                                                    text=True).stdout.strip()}, f, indent=1)


# ---------------------------------------------------------------- model metadata from the site bundle
def parse_model_links(js):
    out = {}
    for m in re.finditer(r'"([^"]{2,120})":\{(?=(?:url|organization|displayName|version)\b)', js):
        i = m.end()
        depth, j = 1, i
        while depth and j < len(js):
            c = js[j]
            if c == '"':
                j += 1
                while js[j] != '"':
                    j += 2 if js[j] == "\\" else 1
            elif c in "{[":
                depth += 1
            elif c in "}]":
                depth -= 1
            j += 1
        body = js[i:j - 1]
        if "organization:" not in body:
            continue
        top = re.sub(r"variants:\[.*\]", "", body, flags=re.S)
        fields = dict(re.findall(r'(\w+):("(?:[^"\\]|\\.)*"|!0|!1)', top))
        rec = {k: (v[1:-1] if v.startswith('"') else ("1" if v == "!0" else "0")) for k, v in fields.items()}
        out.setdefault(m.group(1), rec)
        for vm in re.finditer(r'rawName:"([^"]+)",displayName:"([^"]*)"', body):
            out.setdefault(vm.group(1), {**rec, "displayName": vm.group(2), "variant_of": m.group(1)})
    return out


# ---------------------------------------------------------------- history (publication dates)
def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True).stdout


def repo_history(fname):
    """[(date, ref, DataFrame, url)] oldest first, following renames (table.csv -> table_2024_06_24.csv)."""
    log = git("log", "--follow", "--format=@%H %cd", "--date=short", "--name-only", "--", f"public/{fname}")
    hist, cur = [], None
    for line in log.splitlines():
        if line.startswith("@"):
            sha, date = line[1:].split()
            cur = [sha, date]
        elif line.strip() and cur:
            path = line.strip()
            txt = git("show", f"{cur[0]}:{path}")
            if txt.startswith("model,"):
                hist.append((cur[1], cur[0], pd.read_csv(io.StringIO(txt), dtype=str, keep_default_na=False),
                             f"https://github.com/LiveBench/livebench.github.io/blob/{cur[0]}/{path}"))
            cur = None
    return hist[::-1]


def wayback_history(u):
    out = []
    for fn in sorted(glob.glob(os.path.join(WB, f"table_{u}__*.csv"))):
        ts = re.search(r"__(\d{14})", fn).group(1)
        out.append((f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}", "wayback:" + ts,
                    pd.read_csv(fn, dtype=str, keep_default_na=False),
                    f"https://web.archive.org/web/{ts}/https://livebench.ai/table_{u}.csv"))
    return out


def fnum(s):
    try:
        v = float(str(s).strip())
        return v
    except ValueError:
        return None


def snap_cells(t):
    out = {}
    for r in t.to_dict("records"):
        cells = {}
        for c, v in r.items():
            x = fnum(v) if c != "model" else None
            if x is not None:
                cells[c.strip()] = round(x, 6)
        out[r["model"].strip()] = cells
    return out


def cell_history(snaps):
    """Returns (h, canon). h: {(canonical model, col): [first_date, first_value, first_ref, last_value,
    last_change_date]}. canon: {name: canonical name}; a model that vanishes from one snapshot to the next while
    a new name appears with exactly the same (>= 3) cell values is treated as a rename."""
    h, canon, prev = {}, {}, None
    for date, ref, t, _url in snaps:
        cur = snap_cells(t)
        if prev is not None:
            gone = [m for m in prev if m not in cur]
            for b in [m for m in cur if m not in prev]:
                cand = [a for a in gone if len(prev[a]) >= 3 and prev[a] == cur[b]]
                if len(cand) == 1:
                    canon[b] = canon.get(cand[0], cand[0])
        prev = cur
        for r in t.to_dict("records"):
            mdl = r["model"].strip()
            mdl = canon.get(mdl, mdl)
            for c, v in r.items():
                if c == "model":
                    continue
                x = fnum(v)
                if x is None:
                    continue
                k = (mdl, c.strip())
                if k not in h:
                    h[k] = [date, x, ref, x, date]
                elif abs(x - h[k][3]) > 1e-9:
                    h[k][3], h[k][4] = x, date  # last change
    return h, canon


# ---------------------------------------------------------------- normalize
def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def fmt(x):
    return f"{x:.5f}".rstrip("0").rstrip(".") if x is not None else ""


def main():
    if "--no-download" not in sys.argv:
        download()
    js = open(os.path.join(LIVE, "main.js"), encoding="utf-8").read()
    v1, v2 = releases_from_bundle(js)
    links = parse_model_links(js)
    # also the repo's (older) modelLinks.js
    p = os.path.join(REPO, "src", "Table", "modelLinks.js")
    if os.path.exists(p):
        for k, v in parse_model_links(open(p, encoding="utf-8").read().replace("\n", " ")).items():
            links.setdefault(k, v)
    with open(os.path.join(RAW, "derived_model_links.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        keys = ["model_raw", "displayName", "organization", "version", "openweight", "reasoner", "effort", "url",
                "variant_of"]
        w.writerow(keys)
        for k in sorted(links):
            w.writerow([k] + [links[k].get(x, "") for x in keys[1:]])

    head = git("rev-parse", "HEAD").strip()
    rows = []
    removed_log = []
    for d in v1:
        u = d.replace("-", "_")
        fname = f"table_{u}.csv"
        live_p = os.path.join(LIVE, "v1", fname)
        if not os.path.exists(live_p):
            continue
        live = pd.read_csv(live_p, dtype=str, keep_default_na=False)
        cats = json.load(open(os.path.join(LIVE, "v1", f"categories_{u}.json")))
        weights = cats.pop("_overall_weights", {})
        nq = {}
        cp = os.path.join(LIVE, "v1", f"cost_{u}.csv")
        if os.path.exists(cp):
            ct = pd.read_csv(cp, dtype=str, keep_default_na=False)
            for r in ct.to_dict("records"):
                for c, v in r.items():
                    if c.startswith("nq_") and fnum(v) is not None:
                        nq[(r["model"], c[3:])] = int(float(v))
        snaps = repo_history(fname) + wayback_history(u)
        hist, canon = cell_history(snaps)
        live_canon = {canon.get(x.strip(), x.strip()) for x in live["model"]}
        url = f"{BASE}/v1/{fname}"
        entries = [(r["model"].strip(), r, url, "") for r in live.to_dict("records")]
        # models published in this release's table at some point but no longer on the live table
        last_seen = {}
        for date, ref, t, surl in snaps:
            for r in t.to_dict("records"):
                cm = canon.get(r["model"].strip(), r["model"].strip())
                if cm not in live_canon:
                    last_seen[cm] = (r["model"].strip(), r, surl, date)
        for cm, (name, r, surl, date) in sorted(last_seen.items()):
            removed_log.append((d, name, date, surl))
            entries.append((name, r, surl, f"removed from the live table later; last present {date} (source_url)"))
        setting = f"LiveBench-{d} release (question set active at that release)"
        task2cat = {t: c for c, ts in cats.items() for t in ts}
        for mdl, r, url, rnote in entries:
            org = links.get(mdl, {}).get("organization", "")
            task_vals, task_dates = {}, {}
            for c, v in r.items():
                c = c.strip()
                if c == "model":
                    continue
                x = fnum(v)
                if x is None:
                    continue
                notes = [rnote] if rnote else []
                hh = hist.get((canon.get(mdl, mdl), c))
                if hh:
                    date = hh[0]
                    if hh[2].startswith("wayback:"):
                        notes.append("eval_date = first Wayback capture showing it (upper bound)")
                    if hh[0] < d:
                        notes.append("first published before this release date in the site's earlier table file")
                    if abs(hh[1] - x) > 1e-6:
                        notes.append(f"first published value {fmt(hh[1] / 100)} on {hh[0]}; revised later")
                else:
                    date = ""
                    notes.append("not in repo history or Wayback captures; publication date unknown "
                                 f"(present on livebench.ai at fetch {dt.date.today().isoformat()})")
                if d == "2025-05-30" and c in ("javascript", "typescript", "python"):
                    notes.append("agentic coding rerun with mini-SWE-agent 250 steps on 2025-10-03 (changelog)")
                task_vals[c], task_dates[c] = x, date
                cat = task2cat.get(c, "")
                rows.append(["livebench", mdl, org, "LiveBench", f"{cat}/{c}" if cat else c, "score",
                             fmt(x / 100), "fraction", "", nq.get((mdl, c), ""), setting, date, "0", url,
                             "; ".join(notes)])
            # category averages and overall exactly as the site computes them (mean of tasks; mean of categories)
            cat_avgs = {}
            for cat, ts in cats.items():
                present = [t for t in ts if t in task_vals]
                a = mean([task_vals[t] for t in present])
                cat_avgs[cat] = a
                if a is None:
                    continue
                ds = [task_dates[t] for t in present if task_dates[t]]
                note = "mean of task scores (site's formula, computed here)" + ("; " + rnote if rnote else "")
                if len(present) < len(ts):
                    note += f"; only {len(present)}/{len(ts)} tasks present"
                rows.append(["livebench", mdl, org, "LiveBench", cat, "score", fmt(a / 100), "fraction", "", "",
                             setting, max(ds) if len(ds) == len(present) else "", "0", url, note])
            if mdl == "grok-3-thinking":
                ov, ovnote = 72.0, "overall hard-coded to 72 by the site"
            elif mdl == "grok-3":
                ov, ovnote = 58.0, "overall hard-coded to 58 by the site"
            elif all(v is not None for v in cat_avgs.values()) and cat_avgs:
                ov = mean(list(cat_avgs.values()))
                ovnote = "mean of category averages (site's formula, computed here)" + ("; " + rnote if rnote else "")
            else:
                ov = None
            if ov is not None:
                ds = list(task_dates.values())
                rows.append(["livebench", mdl, org, "LiveBench", "", "score", fmt(ov / 100), "fraction", "", "",
                             setting, max(ds) if all(ds) else "", "0", url, ovnote])
    # v2
    for rel in v2:
        p = os.path.join(LIVE, "data", rel, "table.csv")
        if not os.path.exists(p):
            continue
        t = pd.read_csv(p, dtype=str, keep_default_na=False)
        cats = json.load(open(os.path.join(LIVE, "data", rel, "categories.json")))
        weights = cats.pop("_overall_weights", {})
        nq = {}
        cp = os.path.join(LIVE, "data", rel, "cost.csv")
        if os.path.exists(cp):
            for r in pd.read_csv(cp, dtype=str, keep_default_na=False).to_dict("records"):
                for c, v in r.items():
                    if c.startswith("nq_") and fnum(v) is not None:
                        nq[(r["model"], c[3:])] = int(float(v))
        rd = f"{rel[:4]}-{rel[4:6]}-{rel[6:]}"
        url = f"{BASE}/data/{rel}/table.csv"
        setting = f"LiveBench 2.0 release {rd} (agentic; private task set)"
        col2cat = {c: k for k, cs in cats.items() for c in cs}
        dnote = "eval_date = release id date (exact publication date not published)"
        for r in t.to_dict("records"):
            mdl = r["model"].strip()
            org = links.get(mdl, {}).get("organization", "")
            num, den = 0.0, 0.0
            for c, v in r.items():
                c = c.strip()
                x = fnum(v) if c != "model" else None
                if x is None:
                    continue
                cat = col2cat.get(c, c)
                rows.append(["livebench", mdl, org, "LiveBench 2.0", cat, "score", fmt(x / 100), "fraction", "",
                             nq.get((mdl, c), ""), setting, rd, "0", url,
                             dnote + "; single run; unmeasurable tasks score 0"])
                wgt = float(weights.get(cat, 1.0))
                num += wgt * x
                den += wgt
            if den:
                wn = ("weighted mean of suites (" + ", ".join(f"{k} {v}x" for k, v in weights.items())
                      + ", others 1x)") if weights else "unweighted mean of suites"
                rows.append(["livebench", mdl, org, "LiveBench 2.0", "", "score", fmt(num / den / 100), "fraction",
                             "", "", setting, rd, "0", url, dnote + "; overall = " + wn
                             + " as the site computes it (computed here)"])
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        w.writerows(rows)
    with open(os.path.join(RAW, "removed_from_live.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["release", "model_raw", "last_present", "source_url"])
        w.writerows(removed_log)
    print("rows", len(rows), "removed", len(removed_log))


if __name__ == "__main__":
    main()
