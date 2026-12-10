"""MathArena (matharena.ai, ETH SRI) -> data/normalized/matharena.csv

Sources:
  https://matharena.ai/                         competition ids (data-competition-id)
  https://matharena.ai/competition_tables/<id>  JSON {table, problem_table} (HTML fragments)
  https://matharena.ai/models                   model list with release dates
  github.com/eth-sri/matharena configs/competitions/**.yaml (competition date, n_problems)
  github.com/eth-sri/matharena configs/models/**.yaml       (model date, creator, open, params)

Rows whose accuracy cell is marked data-predicted="yes" (IRT-estimated scores for questions
MathArena did not run) are left out: they are not measured numbers.

Usage: .venv/bin/python -I pipeline/collect/matharena.py [--offline]
"""
import html as H
import json
import re
import sys
from pathlib import Path

import requests
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from other_common import UA, fetch, raw_dir, write_scores, write_models, fnum  # noqa: E402

SRC = "matharena"
SITE = "https://matharena.ai"
GH_RAW = "https://raw.githubusercontent.com/eth-sri/matharena/main/"
OFFLINE = "--offline" in sys.argv


def clean(s):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def download(rd: Path):
    fetch(SITE + "/", rd / "index.html")
    fetch(SITE + "/models", rd / "models.html")
    ids = sorted(set(re.findall(r'data-competition-id="([^"$]+)"', (rd / "index.html").read_text())))
    for c in ids:
        try:
            fetch(f"{SITE}/competition_tables/{c}", rd / "competition_tables" / f"{c}.json", sleep=0.5)
        except Exception as e:
            print("failed", c, e)
    tree = requests.get("https://api.github.com/repos/eth-sri/matharena/git/trees/main?recursive=1",
                        headers=UA, timeout=60).json()
    (rd / "github_tree.json").write_text(json.dumps(tree))
    for t in tree.get("tree", []):
        p = t["path"]
        if p.endswith(".yaml") and (p.startswith("configs/competitions/") or p.startswith("configs/models/")):
            fetch(GH_RAW + p, rd / "github" / p, sleep=0.05)


def load_yaml_dir(d: Path):
    out = {}
    for p in d.rglob("*.yaml"):
        try:
            out[str(p.relative_to(d))[:-5]] = yaml.safe_load(p.read_text()) or {}
        except Exception:
            pass
    return out


def parse_table(t: str):
    heads = [clean(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", t, flags=re.S)]
    for row in re.findall(r'(<tr class="model-row".*?</tr>)', t, flags=re.S):
        cfg = re.search(r'data-config="([^"]*)"', row)
        cells = re.findall(r"<td([^>]*)>(.*?)</td>", row, flags=re.S)
        if len(cells) < 4:
            continue
        rec = {"config": cfg.group(1) if cfg else ""}
        name_html = cells[1][1]
        rec["contam_warning"] = "contamination-warning" in name_html
        rec["name"] = clean(re.sub(r'<span class="contamination-warning".*?</span>', "", name_html, flags=re.S))
        rec["provider"] = clean(cells[2][1])
        acc_attr, acc_html = cells[3]
        rec["predicted"] = 'data-predicted="yes"' in acc_attr
        vals = re.findall(r"(-?[\d.]+)\s*%", clean(acc_html))
        rec["acc"] = float(vals[0]) if vals else fnum(clean(acc_html))
        ci = re.search(r'class="small-ci"[^>]*>\s*±\s*([\d.]+)\s*%', acc_html)
        rec["ci"] = float(ci.group(1)) if ci else None
        rec["acc_head"] = heads[3] if len(heads) > 3 else ""
        for h, (_, c) in zip(heads, cells):
            if h == "Cost":
                rec["cost"] = clean(c)
            elif h == "Parameters":
                rec["params"] = fnum(clean(c))
            elif h == "Active Parameters":
                rec["active"] = fnum(clean(c))
            elif h == "Open":
                oc = clean(c)
                rec["open"] = 1 if "✔" in oc else (0 if "❌" in oc else None)
        yield rec


def main():
    rd = raw_dir(SRC)
    if not OFFLINE:
        download(rd)
    comps = load_yaml_dir(rd / "github" / "configs" / "competitions")
    mcfg = load_yaml_dir(rd / "github" / "configs" / "models")
    # display names per competition id from the homepage buttons
    idx = (rd / "index.html").read_text()
    labels, deprecated = {}, set()
    for m in re.finditer(r'<button class="([^"]*)"[^>]*data-competition-id="([^"$]+)"[^>]*>(.*?)</button>', idx, flags=re.S):
        labels.setdefault(m.group(2), clean(m.group(3)))
        if "is-deprecated" in m.group(1):
            deprecated.add(m.group(2))
    # model release dates from /models
    mh = (rd / "models.html").read_text()
    site_dates = {}
    for row in re.findall(r'(<tr class="model-row".*?</tr>)', mh, flags=re.S):
        nm = re.search(r'class="model-link"[^>]*>(.*?)</a>', row, flags=re.S)
        dt = re.search(r">\s*(20\d\d-\d\d-\d\d)\s*<", row)
        if nm and dt:
            site_dates[clean(nm.group(1))] = dt.group(1)

    rows, models, skipped_pred = [], {}, 0
    for f in sorted((rd / "competition_tables").glob("*.json")):
        cid = f.stem
        group, _, name = cid.partition("--")
        cc = comps.get(f"{group}/{name}", {})
        if not cc and group == "leanlean":
            cc = comps.get("leanlean/october-2026", {})
        d = json.loads(f.read_text())
        bench = labels.get(cid, cid)
        if group in ("overall",):
            bench_raw = f"MathArena {bench} ({name})"
        elif group == "leanlean":
            bench_raw = f"LeanLean {name}"
        elif group in ("arxiv", "arxiv_false", "arxivlean") and cc.get("date"):
            bench_raw = f"{group} {str(cc['date'])[:7]} ({name})"
        elif group in ("arxiv", "arxiv_false", "arxivlean", "smallmath", "kangaroo"):
            bench_raw = f"{group} {name}"
        else:
            bench_raw = bench
        for r in parse_table(d.get("table", "")):
            if r["acc"] is None:
                continue
            if r["predicted"]:
                skipped_pred += 1
                continue
            notes = [f"competition_id={cid}", f"config={r['config']}"]
            if r["contam_warning"]:
                notes.append("MathArena contamination warning: model released after competition release")
            if group == "overall":
                notes.append("aggregate over the competitions in this set")
            if cid in deprecated:
                notes.append("competition marked deprecated on site")
            if cc.get("date"):
                notes.append(f"competition date {cc['date']}")
            if r.get("cost"):
                notes.append(f"cost/problem {r['cost']}")
            if r["acc_head"] and not r["acc_head"].startswith("Accuracy"):
                notes.append(f"column '{r['acc_head']}'")
            mc = mcfg.get(r["config"], {})
            other = (mc.get("other_params") or {}) if isinstance(mc, dict) else {}
            rows.append(dict(
                model_raw=r["name"], model_org=other.get("creator") or r["provider"],
                benchmark_raw=bench_raw, subset="", metric="accuracy", value=r["acc"] / 100.0,
                scale="fraction", stderr=(r["ci"] / 100.0 / 1.96) if r["ci"] is not None else None,
                n_items=cc.get("n_problems"), setting="MathArena standard prompt; avg over runs (usually 4)",
                eval_date="", vendor_reported=0,
                source_url=f"{SITE}/competition_tables/{cid}", notes="; ".join(notes) + "; stderr = 95% CI half-width/1.96",
            ))
            if r["name"] not in models:
                rel = (str(mc.get("date")) if isinstance(mc, dict) and mc.get("date") else "") or site_dates.get(r["name"], "")
                op = other.get("open") if other.get("open") is not None else r.get("open")
                models[r["name"]] = dict(
                    model_raw=r["name"], org=other.get("creator") or r["provider"], release_date=rel[:10],
                    open_weights=("" if op is None else int(bool(op))),
                    params_b=r.get("params") if r.get("params") is not None else fnum(other.get("parameters")),
                    active_params_b=r.get("active") if r.get("active") is not None else fnum(other.get("active_parameters")),
                    url=f"{SITE}/models",
                )
    write_scores(SRC, rows)
    write_models(SRC, list(models.values()))
    print(SRC, len(rows), "rows", len(models), "models; skipped IRT-predicted:", skipped_pred)


if __name__ == "__main__":
    main()
