"""Terminal-Bench collector (official leaderboards for Terminal-Bench 2.0, 2.1, 3.0, 4.0, 4.1).

Source: tbench.ai's leaderboard pages load their data from a public, unauthenticated read endpoint
(POST https://ofhuhcpkvzjlejydnvyd.supabase.co/functions/v1/leaderboard-read {"package","name"}), which is what
the site's own JavaScript calls; the (package, name) pairs below are the ones hard-coded in the site's bundle.
Raw responses are saved as data/raw/terminalbench/leaderboard_tb_<version>.json.

Outputs: data/normalized/terminalbench.csv, data/meta/models_code.csv (rows with source=terminalbench)
Run:  .venv/bin/python -I pipeline/collect/terminalbench.py   (network: 5 POST requests)
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import code_lb_common as C  # noqa: E402

SRC = "terminalbench"
RAWDIR = C.RAW / SRC
ENDPOINT = "https://ofhuhcpkvzjlejydnvyd.supabase.co/functions/v1/leaderboard-read"
BOARDS = [  # (version, package, leaderboard name) as in the tbench.ai JS bundle (HOME_BENCHMARKS)
    ("4.1", "terminal-bench/terminal-bench", "4-1-0"),
    ("4.0", "terminal-bench/terminal-bench", "4-0-0"),
    ("3.0", "terminal-bench/terminal-bench", "3-0-0"),
    ("2.1", "terminal-bench/terminal-bench-2-1", "main"),
    ("2.0", "terminal-bench/terminal-bench-2", "2-0"),
]
PAGE = "https://www.tbench.ai/leaderboard/terminal-bench/{v}"


def label(x):
    if isinstance(x, dict):
        return x.get("label") or ""
    return x or ""


def fetch(version, package, name):
    path = RAWDIR / f"leaderboard_tb_{version}.json"
    req = urllib.request.Request(ENDPOINT, data=json.dumps({"package": package, "name": name}).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": "benchmark-collector"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            path.write_bytes(r.read())
    except Exception as e:  # keep the last good copy
        print("fetch failed", version, e, file=sys.stderr)
    return json.loads(path.read_text())


def main():
    RAWDIR.mkdir(parents=True, exist_ok=True)
    rows, models = [], {}
    for version, package, name in BOARDS:
        d = fetch(version, package, name)
        title = d["leaderboard"]["title"]
        for r in d["rows"]:
            if r.get("status") not in (None, "display"):
                continue
            md, mt = r.get("metadata") or {}, r.get("metrics") or {}
            if mt.get("accuracy") is None:
                continue
            model_names = md.get("model_names") or []
            model_disp = label(md.get("model_display"))
            model_raw = model_disp if model_disp and model_disp != "Multiple" else " + ".join(model_names) or model_disp
            agent = label(md.get("agent_display")) or md.get("agent_name") or ""
            effort = md.get("reasoning_effort") or ""
            stderr = mt.get("accuracy_stderr")
            notes = []
            if mt.get("accuracy_ci95_half_width") is not None:
                notes.append(f"95% CI half-width {mt['accuracy_ci95_half_width']:.2f} pp")
            if r.get("n_trials"):
                notes.append(f"n_trials {r['n_trials']}")
            if mt.get("successes") is not None:
                notes.append(f"successes {mt['successes']}")
            for k in ("pass_at_2", "pass_at_5"):
                if mt.get(k) is not None:
                    notes.append(f"{k} {mt[k]}")
            if mt.get("total_cost_usd") is not None:
                notes.append(f"cost ${mt['total_cost_usd']}")
            if model_names and model_raw != " + ".join(model_names):
                notes.append(f"model_names {'+'.join(model_names)}")
            if label(md.get("model_org")) and label(md.get("model_org")).lower() == label(md.get("agent_org")).lower():
                notes.append("agent made by the model's developer (submitter not recorded; may be run by TB maintainers)")
            if md.get("verified") is not None:
                notes.append(f"verified={md['verified']}")
            if md.get("release_date"):
                notes.append(f"model release_date {md['release_date']}")
            rows.append(dict(
                source=SRC, model_raw=model_raw, model_org=label(md.get("model_org")), benchmark_raw=title,
                subset="", metric="accuracy", value=C.pct_to_frac(mt["accuracy"]), scale="fraction",
                stderr=C.pct_to_frac(stderr) if stderr is not None else None, n_items=None,
                setting="; ".join(x for x in [f"agent={agent}", f"agent_org={label(md.get('agent_org'))}",
                                              f"reasoning_effort={effort}" if effort else "",
                                              f"agent_version={md['agent_version']}" if md.get("agent_version") else "",
                                              f"integration={md['integration_method']}" if md.get("integration_method") else ""] if x),
                eval_date=str(md.get("date") or "")[:10],
                vendor_reported=0,
                source_url=PAGE.format(v=version),
                notes="; ".join(notes)))
            if " + " not in model_raw and model_raw:
                m = models.setdefault(model_raw, dict(model_raw=model_raw, org=label(md.get("model_org")),
                                                      release_date="", url=""))
                if md.get("release_date") and not m["release_date"]:
                    m["release_date"] = str(md["release_date"])[:10]
                if isinstance(md.get("model_display"), dict) and not m["url"]:
                    m["url"] = md["model_display"].get("url") or ""
    rows.sort(key=lambda r: (r["benchmark_raw"], r["eval_date"], r["model_raw"]))
    C.write_csv(C.NORM / f"{SRC}.csv", C.SCORE_COLS, rows)
    C.write_models(SRC, list(models.values()))
    print(f"{SRC}: {len(rows)} score rows, {len(models)} models")


if __name__ == "__main__":
    main()
