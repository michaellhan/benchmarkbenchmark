"""Download vendor pages for Google/DeepMind, Meta and xAI into data/raw/vendor_<x>/pages/ with a fetch log.

Re-runnable: skips files already present unless --refresh. Wayback entries are expanded through the CDX API to
the first capture of each month (collapse=digest), which is enough to catch every table revision on the
DeepMind model pages that Google overwrites in place.

Usage:
  .venv/bin/python -I pipeline/collect/vendor_gmx_fetch.py [google|meta|xai ...] [--refresh]
"""
import csv
import datetime
import pathlib
import re
import sys
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parents[2]
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/124.0 Safari/537.36 BenchmarkBenchmark-research"}

GOOGLE = """
# papers (arXiv HTML / ar5iv)
https://ar5iv.labs.arxiv.org/html/2112.11446
https://ar5iv.labs.arxiv.org/html/2203.15556
https://ar5iv.labs.arxiv.org/html/2204.02311
https://ar5iv.labs.arxiv.org/html/2305.10403
https://arxiv.org/html/2312.11805v4
https://arxiv.org/html/2403.05530v5
https://arxiv.org/html/2403.08295v4
https://arxiv.org/html/2408.00118v3
https://arxiv.org/html/2503.19786v1
https://arxiv.org/html/2507.06261v6
# Gemma model cards
https://ai.google.dev/gemma/docs/core/model_card
https://ai.google.dev/gemma/docs/core/model_card_2
https://ai.google.dev/gemma/docs/core/model_card_3
https://ai.google.dev/gemma/docs/core/model_card_4
https://ai.google.dev/gemma/docs/gemma-3n/model_card
https://ai.google.dev/gemma/docs/recurrentgemma/model_card
https://ai.google.dev/gemma/docs/releases
https://ai.google.dev/gemma/docs/codegemma/model_card
# DeepMind current pages
https://deepmind.google/models/gemini/
https://deepmind.google/models/gemma/gemma-3/
https://deepmind.google/models/gemma/gemma-3n/
https://deepmind.google/models/gemma/gemma-4/
https://deepmind.google/models/gemma/codegemma/
https://deepmind.google/models/gemma/recurrentgemma/
https://deepmind.google/models/model-cards/gemini-3-1-pro/
https://deepmind.google/models/model-cards/gemini-3-1-flash-lite/
https://deepmind.google/models/model-cards/gemini-3-5-flash/
https://deepmind.google/models/model-cards/gemini-3-5-flash-lite/
https://deepmind.google/models/model-cards/gemini-3-6-flash/
https://deepmind.google/models/model-cards/gemini-3-7-flash/
https://deepmind.google/models/model-cards/gemini-3-8-flash/
https://deepmind.google/models/model-cards/gemini-4-argon/
https://deepmind.google/models/model-cards/gemini-4-carbon/
https://deepmind.google/models/model-cards/gemini-4-hydrogen/
https://deepmind.google/models/model-cards/gemini-4-neon/
# Wayback (monthly) for pages Google overwrites in place
wayback:deepmind.google/technologies/gemini/
wayback:deepmind.google/technologies/gemini/pro/
wayback:deepmind.google/technologies/gemini/flash/
wayback:deepmind.google/technologies/gemini/flash-lite/
wayback:deepmind.google/technologies/gemini/ultra/
wayback:deepmind.google/technologies/gemini/nano/
wayback:deepmind.google/models/gemini/
wayback:deepmind.google/models/gemini/pro/
wayback:deepmind.google/models/gemini/flash/
wayback:deepmind.google/models/gemini/flash-lite/
"""

META = """
https://raw.githubusercontent.com/meta-llama/llama/main/MODEL_CARD.md
https://raw.githubusercontent.com/meta-llama/llama3/main/MODEL_CARD.md
https://raw.githubusercontent.com/meta-llama/llama-models/main/models/llama2/MODEL_CARD.md
https://raw.githubusercontent.com/meta-llama/llama-models/main/models/llama3/MODEL_CARD.md
https://raw.githubusercontent.com/meta-llama/llama-models/main/models/llama3_1/MODEL_CARD.md
https://raw.githubusercontent.com/meta-llama/llama-models/main/models/llama3_2/MODEL_CARD.md
https://raw.githubusercontent.com/meta-llama/llama-models/main/models/llama3_2/MODEL_CARD_VISION.md
https://raw.githubusercontent.com/meta-llama/llama-models/main/models/llama3_3/MODEL_CARD.md
https://raw.githubusercontent.com/meta-llama/llama-models/main/models/llama4/MODEL_CARD.md
https://ar5iv.labs.arxiv.org/html/2302.13971
https://ar5iv.labs.arxiv.org/html/2307.09288
https://arxiv.org/html/2407.21783v3
"""

XAI = """
https://x.ai/news/grok
https://x.ai/news/grok-os
https://x.ai/news/grok-1.5
https://x.ai/news/grok-1.5v
https://x.ai/news/grok-2
https://x.ai/news/grok-3
https://x.ai/news/grok-4
https://x.ai/news/grok-4-fast
https://x.ai/news/grok-code-fast-1
https://x.ai/news/grok-4-1
https://x.ai/news/grok-4-1-fast
https://x.ai/news/grok-4-5
https://x.ai/news/grok-4-6
https://x.ai/news/grok-4-7
"""

VENDORS = {"google": GOOGLE, "meta": META, "xai": XAI}


def fname(url: str) -> str:
    s = re.sub(r"^https?://", "", url).rstrip("/")
    s = re.sub(r"[^A-Za-z0-9._-]+", "_", s)
    if s.endswith(".md"):
        return s[:180]
    return s[:180] + ".html"


def wayback_snapshots(target: str):
    """First 200-capture per month with a distinct digest."""
    r = requests.get("https://web.archive.org/cdx/search/cdx",
                     params={"url": target, "output": "json", "filter": "statuscode:200",
                             "collapse": "digest", "fl": "timestamp,digest"}, headers=UA, timeout=60)
    r.raise_for_status()
    rows = r.json()[1:]
    out, last = [], None
    for ts, _dg in rows:
        if ts[:6] != last:
            out.append(ts)
            last = ts[:6]
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    refresh = "--refresh" in sys.argv
    vendors = args or list(VENDORS)
    for v in vendors:
        outdir = ROOT / "data" / "raw" / f"vendor_{v}" / "pages"
        outdir.mkdir(parents=True, exist_ok=True)
        logp = outdir / "fetch_log.csv"
        log = {}
        if logp.exists():
            with open(logp, newline="") as f:
                for r in csv.DictReader(f):
                    log[r["file"]] = r
        urls = []
        for line in VENDORS[v].splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("wayback:"):
                tgt = line[len("wayback:"):]
                try:
                    for ts in wayback_snapshots(tgt):
                        urls.append((f"https://web.archive.org/web/{ts}id_/https://{tgt}",
                                     f"https://web.archive.org/web/{ts}/https://{tgt}"))
                except Exception as e:  # noqa: BLE001
                    print("CDX fail", tgt, e)
                time.sleep(1)
            else:
                urls.append((line, line))
        for fetch_url, public_url in urls:
            fn = fname(public_url)
            p = outdir / fn
            if p.exists() and not refresh:
                if fn not in log:
                    log[fn] = {"file": fn, "url": public_url, "final_url": public_url, "status": 200,
                               "fetched": datetime.datetime.fromtimestamp(p.stat().st_mtime, datetime.timezone.utc)
                               .strftime("%Y-%m-%dT%H:%M:%SZ"), "bytes": p.stat().st_size}
                continue
            for attempt in range(4):
                try:
                    r = requests.get(fetch_url, headers=UA, timeout=90)
                    if r.status_code == 429:
                        time.sleep(20 * (attempt + 1))
                        continue
                    break
                except Exception as e:  # noqa: BLE001
                    print("ERR", fetch_url, e, flush=True)
                    time.sleep(60 if "web.archive.org" in fetch_url else 5)
                    r = None
            if r is None:
                continue
            status = r.status_code
            if status == 200:
                p.write_bytes(r.content)
            log[fn] = {"file": fn, "url": public_url, "final_url": r.url if "web.archive.org" not in fetch_url
                       else public_url, "status": status,
                       "fetched": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                       "bytes": len(r.content)}
            print(status, len(r.content), public_url, flush=True)
            write_log(logp, log)
            time.sleep(4.0 if "web.archive.org" in fetch_url else 0.5)
        write_log(logp, log)


def write_log(logp, log):
    with open(logp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["file", "url", "final_url", "status", "fetched", "bytes"])
        w.writeheader()
        for k in sorted(log):
            w.writerow(log[k])


if __name__ == "__main__":
    main()
