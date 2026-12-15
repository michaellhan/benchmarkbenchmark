"""Render the static site into build/site from web/templates + the JSON written by run.py.

    .venv/bin/python pipeline/build_site.py [--data build/site/data] [--out build/site]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

import markdown
from jinja2 import Environment, FileSystemLoader

ROOT = Path(__file__).resolve().parents[1]


def md_with_math(text):
    """Markdown -> HTML while protecting $$...$$ and \\(...\\) math from the markdown parser."""
    keep = []

    def stash(m):
        keep.append(m.group(0))
        return f"@@MATH{len(keep) - 1}@@"

    text = re.sub(r"\$\$.+?\$\$", stash, text, flags=re.S)
    text = re.sub(r"\\\(.+?\\\)", stash, text, flags=re.S)
    md = markdown.Markdown(extensions=["tables", "toc", "fenced_code", "footnotes", "attr_list"],
                           extension_configs={"toc": {"toc_depth": "2-2"}})
    html = md.convert(text)
    for i, m in enumerate(keep):
        html = html.replace(f"@@MATH{i}@@", m.replace("<", "&lt;").replace(">", "&gt;"))
    return html, md.toc


def findings(data: Path):
    """Headline numbers for the front page, computed from the analysis output (never hand-written)."""
    idx = json.loads((data / "index.json").read_text())
    tj = json.loads((data / "temporal.json").read_text())
    cards = []
    import statistics as st

    def med(pop, key):
        v = [t[key] for t in tj.get(pop, {}).get("targets", []) if t.get(key) is not None]
        return (st.median(v), len(v)) if v else (None, 0)
    fz, n = med("frontier", "zero_shot")
    fd, _ = med("frontier", "baseline_release_date")
    # Each card states one of the takes in docs/STYLE.md, and only while the data still supports it.
    if fz is not None and fd is not None:
        k, _ = med("frontier", "n_predictors")
        # the same forecasts, ranking only models that were out before the new benchmark (pipeline/report_robustness.py)
        rb = ROOT / "report" / "robustness.json"
        pr = json.loads(rb.read_text())["frontier"]["prior_models"] if rb.exists() else []
        pz, pd_ = (st.median(t[c] for t in pr if t.get(c) is not None) if pr else None for c in ("zero_shot", "baseline_release_date"))
        cards.append({"title": f"A launch date beats {k:.0f} old benchmarks" if fd > fz else "Old benchmarks vs the calendar",
                      "value": f"ρ {fd:.2f} vs {fz:.2f}",
                      "text": f"I ranked frontier models on {n} new benchmarks. Sorting them by release date alone got a median ρ of {fd:.2f}. "
                              f"Using their scores on all the earlier benchmarks (typically {k:.0f} of them) got {fz:.2f}. "
                              + (f"The date wins because of models that came out after the new benchmark. With only the models already out, it's too close to call ({pd_:.2f} vs {pz:.2f}). "
                                 if fd > fz and pr and pz > pd_ else "")
                              + "<a href='forecast/'>Details</a>"})
    pop = "frontier"
    fp = lambda b: b["pops"].get(pop) or {}
    sat = [b for b in idx["benchmarks"] if fp(b).get("status") == "saturated"]
    scored = [b for b in idx["benchmarks"] if fp(b).get("status")]
    fr = [b for b in idx["benchmarks"] if fp(b).get("tiers") is not None]
    two = [b for b in fr if fp(b)["tiers"] <= 2]
    if scored:
        sat_ids = {b["bench_id"] for b in sat}
        done = "gpqa_diamond" in sat_ids and any(i.startswith("aime_") for i in sat_ids)
        cards.append({"title": "GPQA Diamond and AIME are done" if done else "Saturated benchmarks", "value": f"{len(sat)} of {len(scored)}",
                      "text": "benchmarks are within 5% of their ceiling for frontier models, after allowing for label errors. "
                              + ("GPQA Diamond and AIME are among them, so they can't tell frontier models apart anymore. " if done else "")
                              + (f"And {len(two)} of {len(fr)} can't split the 10 best recent models into more than two tiers." if fr else "")})
    gaps = [g for g in (fp(b).get("vendor_gap") for b in idx["benchmarks"]) if g is not None]
    if gaps:
        med = st.median(gaps)
        title = "Labs mostly report honestly" if abs(med) < 0.02 else ("Labs inflate their own numbers" if med > 0 else "Developer-reported vs independent")
        cards.append({"title": title, "value": f"{'+' if med >= 0 else '−'}{abs(100 * med):.1f} pts",
                      "text": f"Median gap between a lab's own score and an independent evaluation of the same model, across {len(gaps)} benchmarks with enough matched pairs."
                              + (" Small enough that a lab's own number is usually a fair first read." if abs(med) < 0.02 else "")})
    ranked = sorted((b for b in idx["benchmarks"] if fp(b).get("rank")), key=lambda b: fp(b)["rank"])
    top = ranked[:5]
    arenas = [b for b in top if b["bench_id"].startswith("lmarena_") or b["bench_id"] == "chatbot_arena"]
    if len(arenas) >= 2:
        cards.append({"title": "Arenas are the best signal right now", "value": f"{len(arenas)} of the top {len(top)}",
                      "text": "spots go to LMArena's human-preference arenas. Elo ratings can't saturate, and the arenas still separate the newest models well."})
    elif fr:
        cards.append({"title": "Can't tell the leaders apart", "value": f"{len(two)} of {len(fr)}",
                      "text": "benchmarks split the 10 best recent frontier models into at most two statistically distinct tiers."})
    return {"cards": cards[:4]}


def lint_prose(cards):
    """Fail the build on AI-writing tells in the hand-written prose or the finding cards (docs/STYLE.md)."""
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from prose_lint import lint
    extra = {f"findings card {i + 1}": "\n".join(str(c.get(k, "")) for k in ("title", "value", "text"))
             for i, c in enumerate(cards["cards"])}
    hits = lint(extra)
    if hits:
        raise SystemExit("prose lint failed (rules in docs/STYLE.md):\n" + "\n".join(hits))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "build" / "site" / "data"))
    ap.add_argument("--out", default=str(ROOT / "build" / "site"))
    a = ap.parse_args()
    data, out = Path(a.data), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if data.resolve() != (out / "data").resolve():
        if (out / "data").exists():
            shutil.rmtree(out / "data")
        shutil.copytree(data, out / "data")
    raw = out / "data" / "scores.csv"
    if raw.exists():  # ship the full score table gzipped (38 MB raw, ~3 MB compressed)
        import gzip
        with open(raw, "rb") as f, open(str(raw) + ".gz", "wb") as gf, gzip.GzipFile(fileobj=gf, mode="wb", compresslevel=9, mtime=0, filename="scores.csv") as g:
            shutil.copyfileobj(f, g)
        raw.unlink()  # keep the deployed site small; pipeline/run.py --write-only regenerates it
    if (out / "assets").exists():
        shutil.rmtree(out / "assets")
    shutil.copytree(ROOT / "web" / "assets", out / "assets")
    try:
        ver = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        ver = "dev"
    import time
    ver = f"{ver}-{int(time.time()) % 100000}"
    idx = json.loads((out / "data" / "index.json").read_text())
    cards = findings(out / "data")
    lint_prose(cards)
    (out / "data" / "findings.json").write_text(json.dumps(cards))
    env = Environment(loader=FileSystemLoader(str(ROOT / "web" / "templates")), autoescape=True)
    common = {"ver": ver, "data_through": idx["data_through"]}
    desc = ("A ranking of AI benchmarks by how much to trust them: whether they predict later benchmarks, separate "
            "frontier models, have headroom left, give stable results, add something new and resist contamination.")

    def page(tpl, path, **kw):
        p = out / path
        p.parent.mkdir(parents=True, exist_ok=True)
        depth = len(Path(path).parts) - 1
        base = "../" * depth if depth else "./"
        p.write_text(env.get_template(tpl).render(base=base, **common, **kw))

    page("rank.html", "index.html", title="BenchmarkBenchmark: which AI benchmarks to trust", description=desc, page="rank")
    page("map.html", "map/index.html", title="Benchmark map · BenchmarkBenchmark", description=desc, page="map")
    page("forecast.html", "forecast/index.html", title="Forecasting · BenchmarkBenchmark", description=desc, page="forecast")
    for b in idx["benchmarks"]:
        bid = b["bench_id"]
        page("bench.html", f"b/{bid}/index.html", title=f"{b['name']} · BenchmarkBenchmark",
             description=f"{b['name']} on BenchmarkBenchmark: forward validity, saturation, reliability, redundancy and contamination evidence.",
             page="bench", bench=bid, b=b)
    meth = ROOT / "docs" / "METHODOLOGY.md"
    if meth.exists():
        txt = meth.read_text()
        html, toc = md_with_math(txt)
        page("prose.html", "methodology/index.html", title="Methodology · BenchmarkBenchmark", description=desc, page="method",
             body=html, toc=toc, katex="$$" in txt or "\\(" in txt)
    dl = ROOT / "docs" / "DATA.md"
    if dl.exists():
        txt = dl.read_text()
        src = "".join(f'<li><code title="{k}">{k}</code><b>{v:,}</b></li>' for k, v in idx["sources"].items())
        html, toc = md_with_math(txt.replace("{{SOURCES}}", f'<ul class="srcs">{src}</ul>'))
        page("prose.html", "downloads/index.html", title="Data · BenchmarkBenchmark", description=desc, page="downloads", body=html, toc=toc)
    pdf = ROOT / "report" / "report.pdf"
    if pdf.exists():
        shutil.copy(pdf, out / "report.pdf")
    print(f"built {out} ({len(idx['benchmarks'])} benchmark pages), ver {ver}")


if __name__ == "__main__":
    main()
