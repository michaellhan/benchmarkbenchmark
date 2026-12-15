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

from bb.composite import COMPONENTS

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
    """Headline numbers for the front page, computed from the analysis output (never hand-written).

    Title, value and unit are what people read first, so they use plain words and no symbols (docs/STYLE.md)."""
    idx = json.loads((data / "index.json").read_text())
    tj = json.loads((data / "temporal.json").read_text())
    cards = []
    import statistics as st

    def duel(targets):
        """(benchmarks where release date guessed the ranking better, benchmarks compared)"""
        v = [(t["baseline_release_date"], t["zero_shot"]) for t in targets
             if t.get("baseline_release_date") is not None and t.get("zero_shot") is not None]
        return sum(d > z for d, z in v), len(v)
    # Each card states one of the takes in docs/STYLE.md, and only while the data still supports it.
    targets = tj.get("frontier", {}).get("targets", [])
    won, n = duel(targets)
    if n:
        k = st.median(t["n_predictors"] for t in targets)
        # the same forecasts, ranking only models that were out before the new benchmark (pipeline/report_robustness.py)
        rb = ROOT / "report" / "robustness.json"
        pwon, pn = duel(json.loads(rb.read_text())["frontier"]["prior_models"]) if rb.exists() else (0, 0)
        ahead = won > n / 2
        cards.append({"title": f"A launch date beats {k:.0f} old benchmarks" if ahead else "Old benchmarks beat the launch date",
                      "value": f"Wins {won if ahead else n - won} of {n}", "unit": "ranking predictions",
                      "text": f"I tried to guess how the top models would rank on {n} new benchmarks. "
                              + (f"Putting the newest model first usually beat using their scores on all the earlier benchmarks (typically {k:.0f}). " if ahead
                                 else "Scores on the earlier benchmarks usually worked better than putting the newest model first. ")
                              + (f"The date wins because of models that came out after the new benchmark. With only the models already out, old benchmarks did better on {pn - pwon} of {pn}, too few to be sure. "
                                 if ahead and pn and pwon < pn / 2 else "")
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
        cards.append({"title": "GPQA Diamond and AIME are done" if done else "A lot of benchmarks are done",
                      "value": f"{len(sat)} of {len(scored)}", "unit": "benchmarks are maxed out",
                      "text": "The best model is within 5% of the highest possible score, allowing for mistakes in the answer key. "
                              + ("That includes GPQA Diamond (PhD-level science questions) and AIME (a high school math contest), so they can't tell the top models apart anymore." if done
                                 else "Once that happens, a benchmark can't tell the top models apart anymore.")})
    gaps = [g for g in (fp(b).get("vendor_gap") for b in idx["benchmarks"]) if g is not None]
    if gaps:
        med = st.median(gaps)
        small = abs(med) < 0.02
        title = "Labs mostly report honestly" if small else ("Labs inflate their own numbers" if med > 0 else "Labs score themselves low")
        side = "higher" if med >= 0 else "lower"
        cards.append({"title": title, "value": f"{abs(100 * med):.1f} points", "unit": f"{side} than outside testers",
                      "text": f"When a lab and an outside tester both score the same model, the lab's number is typically {abs(100 * med):.1f} points {side} on a 100-point scale. "
                              f"That's across {len(gaps)} benchmarks."
                              + (" It's small enough that a lab's own number is usually a fair first read." if small else "")})
    ranked = sorted((b for b in idx["benchmarks"] if fp(b).get("rank")), key=lambda b: fp(b)["rank"])
    top = ranked[:5]
    arenas = [b for b in top if b["bench_id"].startswith("lmarena_") or b["bench_id"] == "chatbot_arena"]
    if len(arenas) >= 2:
        cards.append({"title": "Human votes are the best signal right now", "value": f"{len(arenas)} of the top {len(top)}",
                      "unit": "are human votes",
                      "text": "Those are from LMArena, where people see two models' answers and vote for the better one. There's no perfect score to hit, and the votes still separate the newest models well."})
    elif fr:
        cards.append({"title": "Most benchmarks can't separate the leaders" if len(two) > len(fr) / 2 else "Some benchmarks can't separate the leaders",
                      "value": f"{len(two)} of {len(fr)}", "unit": "benchmarks",
                      "text": "put the 10 best recent models into one or two groups, with everyone inside a group too close to call."})
    return {"cards": cards[:4]}


def lint_prose(cards):
    """Fail the build on AI-writing tells in the hand-written prose or the finding cards (docs/STYLE.md)."""
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from prose_lint import lint
    extra = {f"findings card {i + 1}": "\n".join(str(c.get(k, "")) for k in ("title", "value", "unit", "text"))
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
    idx["components"] = [{"key": k, "label": l, "weight": w, "desc": d} for k, l, w, d in COMPONENTS]  # wording changes need no rerun
    (out / "data" / "index.json").write_text(json.dumps(idx, separators=(",", ":")))
    cards = findings(out / "data")
    lint_prose(cards)
    (out / "data" / "findings.json").write_text(json.dumps(cards))
    env = Environment(loader=FileSystemLoader(str(ROOT / "web" / "templates")), autoescape=True)
    common = {"ver": ver, "data_through": idx["data_through"]}
    desc = ("A ranking of AI benchmarks by how much to trust them: whether they predict later benchmarks, separate "
            "the top models, have room left at the top, give stable results, add something new and are safe from leaks.")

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
             description=f"{b['name']} on BenchmarkBenchmark: whether it predicts later benchmarks, how much room is left, how noisy it is, what it adds and whether it leaked.",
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
