"""Download vendor pages (OpenAI / Anthropic) into data/raw/<source>/pages/ with a fetch log.

Re-runnable: skips files already present unless --refresh. Usage:
  .venv/bin/python -I pipeline/collect/vendor_fetch.py openai|anthropic [--refresh]
"""
import csv
import datetime
import hashlib
import pathlib
import re
import sys
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parents[2]
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/124.0 Safari/537.36 BenchmarkBenchmark-research"}

OPENAI = """
https://openai.com/index/language-models-are-few-shot-learners/
https://openai.com/index/gpt-4-research/
https://openai.com/index/gpt-4/
https://openai.com/index/new-models-and-developer-products-announced-at-devday/
https://openai.com/index/hello-gpt-4o/
https://openai.com/index/gpt-4o-mini-advancing-cost-efficient-intelligence/
https://openai.com/index/gpt-4o-system-card/
https://openai.com/index/learning-to-reason-with-llms/
https://openai.com/index/introducing-openai-o1-preview/
https://openai.com/index/openai-o1-mini-advancing-cost-efficient-reasoning/
https://openai.com/index/openai-o1-system-card/
https://openai.com/index/o1-and-new-tools-for-developers/
https://openai.com/index/introducing-chatgpt-pro/
https://openai.com/index/openai-o3-mini/
https://openai.com/index/o3-mini-system-card/
https://openai.com/index/introducing-gpt-4-5/
https://openai.com/index/gpt-4-5-system-card/
https://openai.com/index/gpt-4-1/
https://openai.com/index/introducing-o3-and-o4-mini/
https://openai.com/index/o3-o4-mini-system-card/
https://openai.com/index/introducing-codex/
https://openai.com/index/introducing-chatgpt-agent/
https://openai.com/index/introducing-gpt-oss/
https://openai.com/index/gpt-oss-model-card/
https://openai.com/index/introducing-gpt-5/
https://openai.com/index/introducing-gpt-5-for-developers/
https://openai.com/index/gpt-5-system-card/
https://openai.com/index/introducing-upgrades-to-codex/
https://openai.com/index/gpt-5-1/
https://openai.com/index/gpt-5-1-for-developers/
https://openai.com/index/gpt-5-1-codex-max/
https://openai.com/index/introducing-gpt-5-2/
https://openai.com/index/introducing-gpt-5-2-codex/
https://openai.com/index/gpt-5-2-for-science-and-math/
https://openai.com/index/introducing-gpt-5-3-codex/
https://openai.com/index/introducing-gpt-5-3-codex-spark/
https://openai.com/index/gpt-5-3-instant/
https://openai.com/index/introducing-gpt-5-4/
https://openai.com/index/introducing-gpt-5-4-mini-and-nano/
https://openai.com/index/gpt-5-4-thinking-system-card/
https://openai.com/index/introducing-gpt-5-5/
https://openai.com/index/gpt-5-5-instant/
https://openai.com/index/gpt-5-5-system-card/
https://openai.com/index/previewing-gpt-5-6-sol/
https://openai.com/index/gpt-5-6/
https://openai.com/index/advancing-the-price-performance-frontier-with-gpt-5-6/
https://openai.com/index/improving-gpt-5-6-sol-in-chatgpt/
https://openai.com/index/introducing-gpt-6-sol-and-luna/
https://openai.com/index/gpt-6-astra/
https://openai.com/index/gpt-6-astra-next-generation-work/
https://openai.com/index/gpt-6-for-everyone/
https://openai.com/index/introducing-gpt-6-1-sol/
https://openai.com/index/introducing-gpt-6-1-terra/
https://openai.com/index/introducing-gpt-6-2-astra-sol/
https://openai.com/index/introducing-gpt-6-cyber/
https://openai.com/index/safety-overview-gpt-6-astra/
https://openai.com/index/introducing-simpleqa/
https://openai.com/index/introducing-swe-bench-verified/
https://openai.com/index/swe-lancer/
https://openai.com/index/gpt-5-new-era-of-work/
https://openai.com/index/introducing-gpt-rosalind/
https://openai.com/index/introducing-gpt-oss-safeguard/
https://openai.com/index/introducing-gpt-live/
"""

ANTHROPIC = """
https://www.anthropic.com/news/introducing-claude
https://www.anthropic.com/news/releasing-claude-instant-1-2
https://www.anthropic.com/news/claude-2
https://www.anthropic.com/news/claude-2-1
https://www.anthropic.com/news/claude-3-family
https://www.anthropic.com/news/claude-3-haiku
https://www.anthropic.com/news/claude-3-5-sonnet
https://www.anthropic.com/news/3-5-models-and-computer-use
https://www.anthropic.com/research/swe-bench-sonnet
https://www.anthropic.com/news/claude-3-7-sonnet
https://www.anthropic.com/news/claude-4
https://www.anthropic.com/news/claude-opus-4-1
https://www.anthropic.com/news/claude-sonnet-4-5
https://www.anthropic.com/news/claude-haiku-4-5
https://www.anthropic.com/news/claude-opus-4-5
https://www.anthropic.com/news/claude-opus-4-6
https://www.anthropic.com/news/claude-sonnet-4-6
https://www.anthropic.com/news/claude-opus-4-7
https://www.anthropic.com/news/claude-opus-4-8
https://www.anthropic.com/news/claude-sonnet-5
https://www.anthropic.com/news/claude-opus-5
https://www.anthropic.com/news/claude-fable-5-mythos-5
https://www.anthropic.com/claude-fable-and-mythos-5-1
https://www.anthropic.com/claude-fable-and-mythos-5-2
https://www.anthropic.com/claude-haiku-5-5
https://www.anthropic.com/claude-opus-5-5
https://www.anthropic.com/claude-sonnet-5-5
https://www.anthropic.com/research/mythos-preview
https://www.anthropic.com/system-cards
https://www.anthropic.com/transparency
https://www.anthropic.com/news/redeploying-fable-5
"""


def slug(url: str) -> str:
    s = re.sub(r"^https?://", "", url).rstrip("/")
    s = re.sub(r"[^A-Za-z0-9._-]+", "_", s)
    return s[:150]


def fetch(urls, outdir: pathlib.Path, refresh=False, ext_default=".html"):
    outdir.mkdir(parents=True, exist_ok=True)
    log = outdir / "fetch_log.csv"
    new = not log.exists()
    with open(log, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["url", "file", "http_status", "bytes", "sha256", "fetched_utc"])
        for u in urls:
            ext = pathlib.Path(u.split("?")[0]).suffix.lower()
            ext = ext if ext in (".pdf", ".png", ".jpg", ".webp", ".md", ".json", ".csv") else ext_default
            fn = outdir / (slug(u) + ("" if slug(u).endswith(ext) else ext))
            if fn.exists() and not refresh:
                continue
            try:
                r = requests.get(u, headers=UA, timeout=60)
            except Exception as e:
                w.writerow([u, "", f"ERR {e}", 0, "", datetime.datetime.now(datetime.UTC).isoformat()])
                continue
            if r.status_code == 200:
                fn.write_bytes(r.content)
            w.writerow([u, fn.name if r.status_code == 200 else "", r.status_code, len(r.content),
                        hashlib.sha256(r.content).hexdigest(), datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")])
            print(r.status_code, len(r.content), u)
            time.sleep(1.0)


if __name__ == "__main__":
    which = sys.argv[1]
    refresh = "--refresh" in sys.argv
    extra = [a for a in sys.argv[2:] if a.startswith("http")]
    if which == "openai":
        urls = extra or OPENAI.split()
        fetch(urls, ROOT / "data/raw/vendor_openai/pages", refresh)
    elif which == "anthropic":
        urls = extra or ANTHROPIC.split()
        fetch(urls, ROOT / "data/raw/vendor_anthropic/pages", refresh)
    else:
        raise SystemExit("openai|anthropic")
