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
    pop = "all"
    T = [t for t in tj.get(pop, {}).get("targets", []) if t.get("few_shot_5") is not None]
    if T:
        import statistics as st
        fs = st.mean(t["few_shot_5"] for t in T)
        base = [t["baseline_release_date"] for t in T if t.get("baseline_release_date") is not None]
        cards.append({"title": "Old benchmarks predict new ones", "value": f"ρ = {fs:.2f}",
                      "text": f"Average rank correlation when forecasting {len(T)} benchmarks from the ones that existed before them (5 calibration models). "
                              + (f"Ranking models by release date alone gives ρ = {st.mean(base):.2f}." if base else "")
                              + " <a href='forecast/'>Details</a>"})
    sat = [b for b in idx["benchmarks"] if (b["pops"].get(pop) or {}).get("status") == "saturated"]
    scored = [b for b in idx["benchmarks"] if (b["pops"].get(pop) or {}).get("status")]
    if scored:
        cards.append({"title": "Saturated benchmarks", "value": f"{len(sat)} of {len(scored)}",
                      "text": "have a best score within 5% of their ceiling (after accounting for estimated label errors), so they can no longer separate the best models."})
    gaps = [(b["pops"].get(pop) or {}).get("vendor_gap") for b in idx["benchmarks"]]
    gaps = [g for g in gaps if g is not None]
    if gaps:
        import statistics as st
        med = st.median(gaps)
        cards.append({"title": "Developer-reported vs independent", "value": f"{'+' if med >= 0 else '−'}{abs(100 * med):.1f} pts",
                      "text": f"Median gap between a lab's own reported score and an independent evaluation of the same model, across {len(gaps)} benchmarks with enough matched pairs."})
    fr = [b for b in idx["benchmarks"] if (b["pops"].get("frontier") or {}).get("tiers") is not None]
    if fr:
        one = [b for b in fr if b["pops"]["frontier"]["tiers"] <= 2]
        cards.append({"title": "Can't tell the leaders apart", "value": f"{len(one)} of {len(fr)}",
                      "text": "benchmarks split the 10 best recent frontier models into at most two statistically distinct tiers."})
    return {"cards": cards[:4]}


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
    (out / "data" / "findings.json").write_text(json.dumps(findings(out / "data")))
    env = Environment(loader=FileSystemLoader(str(ROOT / "web" / "templates")), autoescape=True)
    common = {"ver": ver, "data_through": idx["data_through"]}
    desc = ("BenchmarkBenchmark ranks AI benchmarks, not models: temporal out-of-sample predictive validity, "
            "frontier resolution, saturation, reliability, redundancy and contamination resistance, with uncertainty.")

    def page(tpl, path, **kw):
        p = out / path
        p.parent.mkdir(parents=True, exist_ok=True)
        depth = len(Path(path).parts) - 1
        base = "../" * depth if depth else "./"
        p.write_text(env.get_template(tpl).render(base=base, **common, **kw))

    page("rank.html", "index.html", title="BenchmarkBenchmark: which AI benchmarks are worth trusting?", description=desc, page="rank")
    page("map.html", "map/index.html", title="Benchmark map · BenchmarkBenchmark", description=desc, page="map")
    page("forecast.html", "forecast/index.html", title="Do benchmarks predict the future? · BenchmarkBenchmark", description=desc, page="forecast")
    for b in idx["benchmarks"]:
        bid = b["bench_id"]
        page("bench.html", f"b/{bid}/index.html", title=f"{b['name']} · BenchmarkBenchmark",
             description=f"How good a benchmark is {b['name']}? Predictive validity, saturation, reliability, redundancy and contamination evidence.",
             page="bench", bench=bid, b=b)
    meth = ROOT / "docs" / "METHODOLOGY.md"
    if meth.exists():
        html, toc = md_with_math(meth.read_text())
        page("prose.html", "methodology/index.html", title="Methodology · BenchmarkBenchmark", description=desc, page="method",
             body=html, toc=toc, katex=True)
    dl = ROOT / "docs" / "DATA.md"
    if dl.exists():
        txt = dl.read_text()
        src = "\n".join(f"| `{k}` | {v:,} |" for k, v in idx["sources"].items())
        txt = txt.replace("{{SOURCES}}", "| Source | Scores |\n|---|---|\n" + src)
        html, _ = md_with_math(txt)
        page("prose.html", "downloads/index.html", title="Data · BenchmarkBenchmark", description=desc, page="downloads", body=html, toc=None)
    pdf = ROOT / "report" / "report.pdf"
    if pdf.exists():
        shutil.copy(pdf, out / "report.pdf")
    print(f"built {out} ({len(idx['benchmarks'])} benchmark pages), ver {ver}")


if __name__ == "__main__":
    main()
