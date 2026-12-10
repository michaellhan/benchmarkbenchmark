"""Fetch HF repo listings + README.md files (and GitHub READMEs) for open-model vendors.

Run: .venv/bin/python -I pipeline/collect/vendor_open_fetch.py [org ...]
Writes data/raw/vendor_<org>/repos.json and data/raw/vendor_<org>/pages/*.md (cached; --refresh to refetch).
Handles HF 429 by honouring Retry-After.
"""
import json
import pathlib
import re
import sys
import time

import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_open_common import EXCLUDE, ORGS, RAW, safe_name

UA = {"User-Agent": "benchmarkbenchmark-collector/0.1 (research)"}
S = requests.Session()
S.headers.update(UA)


def get(url, tries=8):
    for i in range(tries):
        try:
            r = S.get(url, timeout=60)
        except requests.RequestException as e:
            print("  err", e, file=sys.stderr)
            time.sleep(10)
            continue
        if r.status_code == 429:
            wait = int(r.headers.get("retry-after", "60")) + 3
            print(f"  429, sleeping {wait}s", file=sys.stderr)
            time.sleep(wait)
            continue
        return r
    return None


def gh_readme_meta(g, br):
    """(first commit date of README.md, sha of its latest commit) via the GitHub REST API (unauthenticated,
    60 requests/hour). The first date stands in for when the README's numbers were published; the latest
    sha pins the source URL to the version that was fetched."""
    base = f"https://api.github.com/repos/{g}/commits?path=README.md&sha={br}&per_page=100"
    r = get(base, tries=2)
    if r is None or r.status_code != 200 or not isinstance(r.json(), list) or not r.json():
        return None
    commits = r.json()
    latest = commits[0]["sha"]
    m = re.search(r'<([^>]+)>;\s*rel="last"', r.headers.get("link", ""))
    if m:
        r2 = get(m.group(1), tries=2)
        if r2 is not None and r2.status_code == 200 and r2.json():
            commits = r2.json()
    first = commits[-1]["commit"]["committer"]["date"][:10]
    return first, latest


def get_card(rid):
    """README via the raw endpoint; if that bucket is rate-limited, fall back to the rendered model page
    (separate 'pages' bucket). Returns (kind, text) or (None, status)."""
    for attempt in range(12):
        try:
            r = S.get(f"https://huggingface.co/{rid}/raw/main/README.md", timeout=60)
        except requests.RequestException:
            time.sleep(10)
            continue
        if r.status_code == 200:
            return "md", r.text
        if r.status_code == 404:
            return None, r.status_code
        if r.status_code in (401, 403, 429):
            # gated repos (401/403) still show their model card on the public page; 429 = raw bucket exhausted
            try:
                r2 = S.get(f"https://huggingface.co/{rid}", timeout=60)
            except requests.RequestException:
                time.sleep(10)
                continue
            if r2.status_code == 200:
                return "html", r2.text
            if r2.status_code in (401, 403, 404):
                return None, r2.status_code
            wait = min(int(r.headers.get("retry-after", "60")), int(r2.headers.get("retry-after", "60"))) + 3
            print(f"  both buckets 429, sleeping {wait}s", file=sys.stderr)
            time.sleep(wait)
            continue
        time.sleep(5)
    return None, "gave up"


def list_repos(author):
    out = []
    url = (f"https://huggingface.co/api/models?author={author}&limit=1000&sort=createdAt&direction=-1"
           "&expand[]=createdAt&expand[]=safetensors&expand[]=cardData&expand[]=tags&expand[]=lastModified"
           "&expand[]=gated&expand[]=private&expand[]=sha")
    while url:
        r = get(url)
        if r is None or r.status_code != 200:
            print("  listing failed", author, r and r.status_code, file=sys.stderr)
            break
        out += r.json()
        m = re.search(r'<([^>]+)>;\s*rel="next"', r.headers.get("link", ""))
        url = m.group(1) if m else None
    return out


def main(argv):
    refresh = "--refresh" in argv
    gh_only = "--gh-only" in argv
    keys = [a for a in argv if not a.startswith("--")] or list(ORGS)
    for key in keys:
        cfg = ORGS[key]
        d = RAW / f"vendor_{key}"
        pages = d / "pages"
        pages.mkdir(parents=True, exist_ok=True)
        repos = []
        if gh_only:
            cfg = dict(cfg)
            cfg["include"] = r"^$"
        else:
            for a in cfg["authors"]:
                repos += list_repos(a)
            (d / "repos.json").write_text(json.dumps(repos, indent=1))
        keep = [r for r in repos if re.search(cfg["include"], r["id"].split("/")[1], re.I)
                and not EXCLUDE.search(r["id"].split("/")[1])
                and not (cfg.get("exclude") and re.search(cfg["exclude"], r["id"].split("/")[1], re.I))]
        print(f"{key}: {len(repos)} repos, {len(keep)} kept", file=sys.stderr)
        for r in keep:
            f = pages / ("hf__" + safe_name(r["id"]) + ".md")
            fh = pages / ("hfpage__" + safe_name(r["id"]) + ".html")
            miss = pages / ("hf__" + safe_name(r["id"]) + ".missing")
            if (f.exists() or fh.exists() or miss.exists()) and not refresh:
                continue
            kind, text = get_card(r["id"])
            if kind == "md":
                f.write_text(text)
            elif kind == "html":
                fh.write_text(text)
            else:
                miss.write_text(str(text))
                print("  no README", r["id"], text, file=sys.stderr)
            time.sleep(0.3)
        for g in cfg["github"]:
            f = pages / ("gh__" + safe_name(g) + ".md")
            fm = pages / ("gh__" + safe_name(g) + ".ghmeta")
            if f.exists() and fm.exists() and not refresh:
                continue
            if f.exists() and not refresh:
                br_f = pages / ("gh__" + safe_name(g) + ".branch")
                meta = gh_readme_meta(g, br_f.read_text().strip() if br_f.exists() else "main")
                if meta:
                    fm.write_text("\n".join(meta))
                continue
            ok = False
            for br in ("main", "master"):
                resp = get(f"https://raw.githubusercontent.com/{g}/{br}/README.md")
                if resp is not None and resp.status_code == 200:
                    f.write_text(resp.text)
                    (pages / ("gh__" + safe_name(g) + ".branch")).write_text(br)
                    meta = gh_readme_meta(g, br)
                    if meta:
                        fm.write_text("\n".join(meta))
                    ok = True
                    break
            if not ok:
                print("  no GitHub README", g, file=sys.stderr)
        for b in cfg.get("blogs", []):
            f = pages / ("blog__" + safe_name(b["name"]) + ".md")
            if f.exists() and not refresh:
                continue
            resp = get(b["raw"])
            if resp is not None and resp.status_code == 200:
                f.write_text(resp.text)
                (pages / ("blog__" + safe_name(b["name"]) + ".url")).write_text(b["url"] + "\n" + b["raw"])
            else:
                print("  no blog source", b["raw"], resp and resp.status_code, file=sys.stderr)
        for aid in cfg.get("arxiv", []):
            f = pages / ("arxiv__" + aid + ".html")
            fd = pages / ("arxiv__" + aid + ".date")
            have_date = fd.exists() and fd.read_text()[:2] == "20"
            if f.exists() and have_date and not refresh:
                continue
            if not f.exists() or refresh:
                resp = get(f"https://arxiv.org/html/{aid}")
                if resp is not None and resp.status_code == 200 and "ltx_" in resp.text:
                    f.write_text(resp.text)
                    (pages / ("arxiv__" + aid + ".url")).write_text(resp.url)
                else:
                    print("  no arXiv HTML", aid, resp and resp.status_code, file=sys.stderr)
            if have_date and not refresh:
                continue
            meta = get(f"http://export.arxiv.org/api/query?id_list={aid}", tries=2)
            if meta is None or meta.status_code != 200 or "<entry>" not in meta.text:
                # fallback: the abstract page carries the v1 submission date and the title
                ab = get(f"https://arxiv.org/abs/{aid}")
                if ab is not None and ab.status_code == 200:
                    dm = re.search(r"\[Submitted on (\d{1,2} \w{3} \d{4})", ab.text)
                    tm = re.search(r"<title>\[[^\]]*\]\s*(.*?)</title>", ab.text, re.S)
                    d0 = time.strftime("%Y-%m-%d", time.strptime(dm.group(1), "%d %b %Y")) if dm else ""
                    (pages / ("arxiv__" + aid + ".date")).write_text(d0 + "\n" + (tm.group(1).strip() if tm else ""))
                meta = None
            if meta is not None and meta.status_code == 200:
                m = re.search(r"<entry>.*?<published>(\d{4}-\d\d-\d\d)", meta.text, re.S)
                t = re.search(r"<entry>.*?<title>(.*?)</title>", meta.text, re.S)
                (pages / ("arxiv__" + aid + ".date")).write_text((m.group(1) if m else "") + "\n" +
                                                                 (re.sub(r"\s+", " ", t.group(1)) if t else ""))
            time.sleep(3)
        if not gh_only:
            (d / "fetched_at.txt").write_text(time.strftime("%Y-%m-%d %H:%M:%S %Z"))


if __name__ == "__main__":
    main(sys.argv[1:])
