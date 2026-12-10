"""Scale AI SEAL / Scale Labs leaderboards (incl. Humanity's Last Exam) -> data/normalized/seal.csv

Pages are Next.js app-router pages; the leaderboard rows are embedded as JSON in the
self.__next_f RSC payload ("entries":[...] or "variants":[{key,label,entries}]).
Each entry carries model, score, confidenceInterval_upper (95% CI half-width), createdAt
(when Scale added the result) and a contamination message.

Usage: .venv/bin/python -I pipeline/collect/seal.py [--offline]
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from other_common import fetch, raw_dir, write_scores, write_models, fnum  # noqa: E402

SRC = "seal"
BASE = "https://labs.scale.com"
OFFLINE = "--offline" in sys.argv


def rsc_text(html: str) -> str:
    chunks = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)</script>', html, flags=re.S)
    return "".join(json.loads('"' + c + '"') for c in chunks)


def slugs_from_sitemap(rd: Path) -> list[str]:
    p = rd / "sitemap.xml"
    if not OFFLINE:
        fetch(BASE + "/sitemap.xml", p)
    s = p.read_text()
    return sorted(set(re.findall(r"/leaderboard/([A-Za-z0-9_-]+)", s)))


def parse_page(text: str):
    """Yield (variant_label, entries) for each entries array on a page."""
    dec = json.JSONDecoder()
    spans = []
    for m in re.finditer(r'"variants":\[', text):
        arr, end = dec.raw_decode(text, m.end() - 1)
        spans.append((m.start(), end))
        for var in arr:
            if isinstance(var, dict) and isinstance(var.get("entries"), list):
                yield var.get("label") or var.get("key") or "", var.get("key") or "", var["entries"]
    for m in re.finditer(r'"entries":\[', text):
        if any(a <= m.start() < b for a, b in spans):
            continue
        arr, _ = dec.raw_decode(text, m.end() - 1)
        if not arr or not isinstance(arr[0], dict) or "model" not in arr[0]:
            continue
        yield "", "", arr


def main():
    rd = raw_dir(SRC)
    pages = rd / "pages"
    pages.mkdir(exist_ok=True)
    slugs = slugs_from_sitemap(rd)
    idx = rd / "leaderboard_index.html"
    if not OFFLINE:
        fetch(BASE + "/leaderboard", idx)
    names = dict((b, a) for a, b in re.findall(r'"name":"([^"]*)","id":"([^"]*)"', rsc_text(idx.read_text())))
    rows, models = [], {}
    for slug in slugs:
        p = pages / f"{slug}.html"
        url = f"{BASE}/leaderboard/{slug}"
        if not OFFLINE:
            try:
                fetch(url, p, sleep=1.0)
            except Exception as e:  # keep going; note in log
                print("fetch failed", slug, e)
        if not p.exists():
            continue
        html = p.read_text(encoding="utf-8", errors="replace")
        text = rsc_text(html)
        import html as _h
        title = re.search(r"<title>Scale Labs Leaderboard:\s*([^<]*)</title>", html)
        title = names.get(slug) or (_h.unescape(title.group(1)).strip() if title else slug)
        # page-level info
        rev = re.search(r'"reversedScores":(true|false)', text)
        for label, key, entries in parse_page(text):
            vals = [fnum(e.get("score")) for e in entries if fnum(e.get("score")) is not None]
            from collections import Counter as _C
            name_counts = _C((e.get("model") or "").strip() for e in entries)
            pct_like = bool(vals) and min(vals) >= 0 and max(vals) <= 100
            for e in entries:
                v = fnum(e.get("score"))
                if v is None:
                    continue
                ci = fnum(e.get("confidenceInterval_upper"))
                notes = []
                if e.get("contaminationMessage"):
                    notes.append("contamination flag: " + e["contaminationMessage"].strip())
                if e.get("deprecated"):
                    notes.append("deprecated entry")
                if e.get("calibrationError") is not None:
                    notes.append(f"calibration error {e['calibrationError']}%")
                if e.get("version"):
                    notes.append("version " + e["version"])
                if e.get("rank") is not None:
                    notes.append(f"rank {e['rank']}")
                if name_counts[(e.get("model") or "").strip()] > 1:
                    notes.append("source lists this model name more than once on this board (configuration not stated)")
                if pct_like:
                    value, scale = v / 100.0, "fraction"
                    stderr = (ci / 100.0 / 1.96) if ci is not None else None
                    notes.append("SEAL score/100; stderr = 95% CI half-width/1.96")
                else:
                    value, scale, stderr = v, "elo", (ci / 1.96 if ci is not None else None)
                    notes.append("SEAL Elo-style rating (scores outside 0-100); stderr = 95% CI half-width/1.96")
                if rev and rev.group(1) == "true":
                    scale = "other"
                    notes.append("reversedScores: lower is better")
                model = e["model"].strip()
                ed = (e.get("createdAt") or "")[:10]
                if ed == "2025-03-05":
                    # bulk-import date shared by every pre-2025 SEAL board; not an eval date
                    notes.append("createdAt 2025-03-05 is a bulk import date, eval_date left empty")
                    ed = ""
                rows.append(dict(
                    model_raw=model, model_org=(e.get("company") or "").strip().title() if e.get("company") else "",
                    benchmark_raw=title, subset=label, metric=("score" if pct_like else "elo"), value=value, scale=scale,
                    stderr=stderr, n_items=None, setting="", eval_date=ed, vendor_reported=0,
                    source_url=url + (f"?tab={key}" if key else ""), notes="; ".join(notes),
                ))
                models.setdefault(model, dict(model_raw=model, org=(e.get("company") or "").title(), url=url))
    out = write_scores(SRC, rows)
    write_models(SRC, list(models.values()))
    print(out, len(rows), "rows", len(models), "models", len(slugs), "pages")


if __name__ == "__main__":
    main()
