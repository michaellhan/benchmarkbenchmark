"""data/meta/models_vendor_open.csv: metadata for the open-weight repos of the open-model vendors.

Inputs: data/raw/vendor_<org>/repos.json (HF API listing) and the fetched README files.
Run: .venv/bin/python -I pipeline/collect/vendor_open_meta.py   (offline)

release_date = HF repo createdAt (UTC date). Proxy for first public availability: a repo can be created
privately before launch, so this can be earlier than the announcement (rarely by more than days).
params_b = HF safetensors total parameter count / 1e9 (includes FP8 scale tensors / MTP heads when shipped).
active_params_b = from the repo name (e.g. 'A22B') or an explicit 'N B activated/active parameters' sentence in
the README; training_cutoff only when the README states a knowledge/data cutoff explicitly.
"""
import csv
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_open_common import EXCLUDE, ORGS, RAW, ROOT, safe_name  # noqa: E402

META_COLUMNS = ["model_raw", "org", "release_date", "open_weights", "params_b", "active_params_b",
                "training_compute_flop", "training_cutoff", "is_reasoning", "base_or_chat", "is_merge_or_finetune",
                "url"]
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December|" \
         "Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
MNUM = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}

ACTIVE_RES = [
    re.compile(r"(\d+(?:\.\d+)?)\s*B\s+(?:activated|active|activation)\s+param", re.I),
    re.compile(r"(?:activated|active)\s+param(?:eter)?s?\s*(?:\*\*)?\s*[:|]?\s*(?:\*\*)?\s*(\d+(?:\.\d+)?)\s*B\b", re.I),
    re.compile(r"(\d+(?:\.\d+)?)\s*billion\s+(?:activated|active)\s+param", re.I),
    re.compile(r"of which (\d+(?:\.\d+)?)\s*B (?:are|is) activated", re.I),
    re.compile(r"total param(?:eter)?s?,? (?:with|and) (\d+(?:\.\d+)?)\s*B (?:activated|active)", re.I),
]
CUTOFF_RE = re.compile(r"(?:knowledge|training[- ]data|pretraining[- ]data|data)\s+cut-?off(?:\s+date)?"
                       r"[^\n]{0,30}?(?:is|of|:|\|)?\s*\**\s*((?:" + MONTHS + r")\.?\s+\d{4}|\d{4}[-/]\d{1,2}|"
                       r"(?:" + MONTHS + r")\.?,?\s+\d{1,2},?\s+\d{4})", re.I)


def norm_cutoff(s):
    s = s.strip()
    m = re.match(r"(\d{4})[-/](\d{1,2})$", s)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}"
    m = re.match(r"([A-Za-z]+)\.?,?\s+(?:\d{1,2},?\s+)?(\d{4})$", s)
    if m and m.group(1)[:3].lower() in MNUM:
        return f"{m.group(2)}-{MNUM[m.group(1)[:3].lower()]:02d}"
    return ""


def readme_text(pages, rid):
    for name in ("hf__" + safe_name(rid) + ".md", "hfpage__" + safe_name(rid) + ".html"):
        f = pages / name
        if f.exists():
            return f.read_text(errors="replace")
    return ""


# API-only models with no HF repo, dated from the vendor's own announcement page (checked 2026-12-10)
_NOVA = "https://aws.amazon.com/about-aws/whats-new/2024/12/amazon-nova-foundation-models-bedrock/"
EXTRA = [dict(model_raw=m, org="Amazon", release_date="2024-12-03", open_weights=0, params_b="", active_params_b="",
              training_compute_flop="", training_cutoff="", is_reasoning=0, base_or_chat=boc, is_merge_or_finetune=0,
              url=_NOVA) for m, boc in [("Nova Micro", "chat"), ("Nova Lite", "chat"), ("Nova Pro", "chat"),
                                        ("Nova Canvas", "unknown")]]


def main():
    rows = []
    for key, cfg in ORGS.items():
        d = RAW / f"vendor_{key}"
        p = d / "repos.json"
        if not p.exists():
            continue
        pages = d / "pages"
        for r in json.loads(p.read_text()):
            name = r["id"].split("/")[1]
            if not re.search(cfg["include"], name, re.I) or EXCLUDE.search(name):
                continue
            if cfg.get("exclude") and re.search(cfg["exclude"], name, re.I):
                continue
            if r.get("private"):
                continue
            txt = readme_text(pages, r["id"])
            total = (r.get("safetensors") or {}).get("total")
            params_b = f"{total / 1e9:.3g}" if total else ""
            active = ""
            m = re.search(r"-A(\d+(?:\.\d+)?)B\b", name)
            if m:
                active = m.group(1)
            elif txt:
                for rx in ACTIVE_RES:
                    m = rx.search(txt[:20000])
                    if m:
                        active = m.group(1)
                        break
            cutoff = ""
            if txt:
                m = CUTOFF_RE.search(txt)
                if m:
                    cutoff = norm_cutoff(m.group(1))
            low = name.lower()
            is_reason = 1 if re.search(r"think|reason|\br1\b|-r1|qwq|magistral|\bqvq|k1\.5|-zero\b|prover", low) else 0
            if re.search(r"base|-pt\b|pretrain", low) and not re.search(r"instruct|chat", low):
                boc = "base"
            elif re.search(r"instruct|chat|-it\b|-sft|-dpo|-rl\b|think|reason|r1|qwq|magistral|tulu|"
                           r"command|-v2\.5|-v3-0324|-terminus|nemotron.*(instruct|v1)", low):
                boc = "chat"
            else:
                boc = "unknown"
            ft = 0  # vendor releases (incl. their own distills) are not community fine-tunes
            rows.append(dict(model_raw=name, org=cfg["org"], release_date=(r.get("createdAt") or "")[:10],
                             open_weights=1, params_b=params_b, active_params_b=active, training_compute_flop="",
                             training_cutoff=cutoff, is_reasoning=is_reason, base_or_chat=boc,
                             is_merge_or_finetune=ft, url=f"https://huggingface.co/{r['id']}"))
    rows += EXTRA
    rows.sort(key=lambda x: (x["org"], x["release_date"], x["model_raw"]))
    out = ROOT / "data" / "meta" / "models_vendor_open.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=META_COLUMNS)
        w.writeheader()
        w.writerows(rows)
    print(f"{out}: {len(rows)} models")


if __name__ == "__main__":
    main()
