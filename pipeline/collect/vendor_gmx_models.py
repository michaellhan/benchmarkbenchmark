"""Model metadata for the vendor_google / vendor_meta / vendor_xai collections.

Writes data/meta/models_vendor_goog_meta_xai.csv with one row per model_raw that the vendor itself reported
(vendor_reported=1). Every filled field comes from a fetched vendor page (model card, release-notes page, news post,
paper table) or from the model name itself (sizes such as '8B', dated versions such as 'Preview (05-06)').
Fields the sources do not state stay empty. Run after the three collectors:
    .venv/bin/python -I pipeline/collect/vendor_gmx_models.py
"""
import csv
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_gmx_core import META_COLUMNS, ROOT, write_csv

GH = "https://github.com/meta-llama/llama-models/blob/main/models/"
REL = "https://ai.google.dev/gemma/docs/releases"
CARD = "https://deepmind.google/models/model-cards/"
XAI = "https://spacexsi.com/news/"  # x.ai/news/* redirects here
PALM_T21 = "https://ar5iv.labs.arxiv.org/html/2204.02311"

# (regex on model_raw, release_date, url of the page stating it); first match wins
RELEASE = [
    # ---- Meta
    (r"^LLaMA(-I)? \d+B$|^Llama 1 \d+B", "2023-02-27", "https://ar5iv.labs.arxiv.org/html/2302.13971"),
    (r"^Llama 2(-Chat)? 34B", "", ""),  # the Llama 2 paper says the 34B model was not released
    (r"^Llama[- ]?2", "2023-07-18", GH + "llama2/MODEL_CARD.md"),
    (r"^Llama 3-V", "", ""),  # vision adapters described in the herd paper; not released under that name
    (r"^Llama 3 (8|70|405)B$", "2024-07-23", GH + "llama3_1/MODEL_CARD.md"),  # herd paper: results are 3.1
    (r"^Llama 3 ", "2024-04-18", GH + "llama3/MODEL_CARD.md"),
    (r"^Llama 3\.1 ", "2024-07-23", GH + "llama3_1/MODEL_CARD.md"),
    (r"^Llama 3\.2 \d+B Vanilla PTQ", "", ""),  # card footnote: for comparison only, not released
    (r"^Llama 3\.2 \d+B (QLoRA|Spin Quant)", "2024-10-24", GH + "llama3_2/MODEL_CARD.md"),
    (r"^Llama 3\.2 ", "2024-09-25", GH + "llama3_2/MODEL_CARD_VISION.md"),
    (r"^Llama[- ]?3\.3 ", "2024-12-06", GH + "llama3_3/MODEL_CARD.md"),
    (r"^Llama 4 ", "2025-04-05", GH + "llama4/MODEL_CARD.md"),
    # ---- Google: Gemma (releases page)
    (r"^Gemma (PT|1\.0 IT) ", "2024-02-21", REL),
    (r"^Gemma 1\.1 ", "2024-04-05", REL),
    (r"^RecurrentGemma 2B", "2024-04-09", REL),
    (r"^RecurrentGemma 9B", "2024-06-11", REL),
    (r"^Gemma 2 (IT|PT) 2B", "2024-07-31", REL),
    (r"^Gemma 2 ", "2024-06-27", REL),
    (r"^Gemma 3 (IT|PT) 270M", "2025-08-14", REL),
    (r"^Gemma 3n ", "2025-06-26", REL),
    (r"^Gemma 3 ", "2025-03-10", REL),
    (r"^Gemma 4 12B Unified", "2026-06-03", REL),
    (r"^Gemma 4 ", "2026-03-31", REL),
    # ---- Google: Gemini
    (r"^Gemini (1\.0 )?Pro$", "2023-12-06",
     "https://web.archive.org/web/20231206150727/https://deepmind.google/technologies/gemini/"),
    (r"^Gemini 3\.1 Pro$", "2026-02-19", CARD + "gemini-3-1-pro/"),
    (r"^Gemini 3\.1 Flash-Lite$", "2026-03-03", CARD + "gemini-3-1-flash-lite/"),
    (r"^Gemini 3\.5 Flash$", "2026-05-19", CARD + "gemini-3-5-flash/"),
    (r"^Gemini 3\.5 Flash-Lite$", "2026-07-21", CARD + "gemini-3-5-flash-lite/"),
    (r"^Gemini 3\.6 Flash$", "2026-07-21", CARD + "gemini-3-6-flash/"),
    (r"^Gemini 3\.7 Flash$", "2026-08-13", CARD + "gemini-3-7-flash/"),
    (r"^Gemini 3\.8 Flash$", "2026-09-02", CARD + "gemini-3-8-flash/"),
    (r"^Gemini 4 Argon$", "2026-10-13", CARD + "gemini-4-argon/"),
    (r"^Gemini 4 Carbon$", "2026-11-10", CARD + "gemini-4-carbon/"),
    (r"^Gemini 4 Hydrogen$", "2026-11-12", CARD + "gemini-4-hydrogen/"),
    (r"^Gemini 4 Neon$", "2026-11-18", CARD + "gemini-4-neon/"),
    # ---- xAI (date of the news post announcing the model)
    (r"^Grok-1$", "2023-11-03", XAI + "grok"),
    (r"^Grok-1\.5$", "2024-03-28", XAI + "grok-1.5"),
    (r"^Grok-2( mini)?$", "2024-08-13", XAI + "grok-2"),
    (r"^Grok 3( Beta| Mini| mini Beta)?$", "2025-02-19", XAI + "grok-3"),
    (r"^(Grok 4|Grok 4 Heavy|grok-4-0709|grok-4-search)$", "2025-07-09", XAI + "grok-4"),
    (r"^(Grok 4 Fast|grok-4-fast|grok-4-fast-search)$", "2025-09-19", XAI + "grok-4-fast"),
    (r"^grok-code-fast-1$", "2025-08-28", XAI + "grok-code-fast-1"),
    (r"^(Grok 4\.1|Grok 4\.1 Thinking|grok-4\.1|grok-4\.1-thinking)$", "2025-11-17", XAI + "grok-4-1"),
    (r"^Grok 4\.1 Fast( Reasoning)?$", "2025-11-19", XAI + "grok-4-1-fast"),
    (r"^Grok 4\.5$", "2026-07-16", XAI + "grok-4-5"),
    (r"^Grok 4\.6$", "2026-08-12", XAI + "grok-4-6"),
    (r"^Grok 4\.7$", "2026-09-21", XAI + "grok-4-7"),
]
# dated Gemini previews: the MM-DD in the name is the version date; year from the capture that shows it
DATED = re.compile(r"^Gemini 2\.5 .*?\(?(\d\d)-(\d\d)\)?$")

CUTOFF = [
    (r"^Llama[- ]?2|^Llama 2", "2022-09", GH + "llama2/MODEL_CARD.md"),
    (r"^Llama 3 8B \(|^Llama 3 8B Instruct$", "2023-03", GH + "llama3/MODEL_CARD.md"),
    (r"^Llama 3 70B \(|^Llama 3 70B Instruct$", "2023-12", GH + "llama3/MODEL_CARD.md"),
    (r"^Llama 3 (8|70|405)B$|^Llama 3\.1 ", "2023-12", GH + "llama3_1/MODEL_CARD.md"),
    (r"^Llama 3\.2 ", "2023-12", GH + "llama3_2/MODEL_CARD.md"),
    (r"^Llama[- ]?3\.3 ", "2023-12", GH + "llama3_3/MODEL_CARD.md"),
    (r"^Llama 4 ", "2024-08", GH + "llama4/MODEL_CARD.md"),
    (r"^Gemma 3n ", "2024-06", "https://ai.google.dev/gemma/docs/gemma-3n/model_card"),
    (r"^Gemma 3 ", "2024-08", "https://ai.google.dev/gemma/docs/core/model_card_3"),
    (r"^Gemma 4 ", "2025-01", "https://ai.google.dev/gemma/docs/core/model_card_4"),
    (r"^Gemini 3\.(5 Flash-Lite|6 Flash|7 Flash|8 Flash)$", "2026-03", None),
    (r"^Gemini 4 ", "2026-03", None),
]
# params stated in a vendor table rather than in the name: model -> (total_b, active_b, flop, url)
PARAMS = {
    "Llama 4 Scout": (109, 17, "", GH + "llama4/MODEL_CARD.md"),
    "Llama 4 Maverick": (400, 17, "", GH + "llama4/MODEL_CARD.md"),
    "Grok-1": (314, "", "", XAI + "grok-os"),
    # PaLM paper Table 21: model size (B) and training FLOP count (x 10^21)
    "PaLM 8B": (8, "", 37.4e21, PALM_T21),
    "PaLM 62B": (62, "", 295.7e21, PALM_T21),
    "PaLM 540B": (540, "", 2527.2e21, PALM_T21),
    "Chinchilla": (70, "", 588.0e21, PALM_T21),
    "Chinchilla 70B": (70, "", 588.0e21, PALM_T21),
    "Gopher": (280, "", 504.0e21, PALM_T21),
}
OPEN = [(r"^LLaMA-I", ""), (r"^Llama 2(-Chat)? 34B|^Llama 3-V|Vanilla PTQ", ""), (r"^(LLaMA|Llama|Gemma|RecurrentGemma)", "1"),
        (r"^Grok-1$", "1"), (r"^Gemini", "0")]


def first(rules, name):
    for pat, *rest in rules:
        if re.search(pat, name):
            return rest
    return None


def base_or_chat(n):
    if re.search(r"^Grok-[01]\b", n):
        return "unknown"
    if re.search(r"\(base\)|\bPT\b|^LLaMA \d|^Llama 1 \d|^Llama 2 \d+B$|^Gemma 4 (E2B|E4B|26B A4B|31B)$|"
                 r"^RecurrentGemma \d+B$|^Chinchilla|^Gopher|^PaLM \d+B|^OPT \d", n):
        if re.search(r"^Gemma 4 ", n):
            return "unknown"
        return "base"
    if re.search(r"instruct|Instruct|Chat|\bIT\b|LLaMA-I|OPT-IML|^Gemini|^Grok|^grok|no think", n):
        return "chat"
    return "unknown"


def reasoning(n):
    if re.search(r"no think|Non-?Reasoning", n, re.I):
        return "0"
    if re.search(r"thinking|reasoning", n, re.I):
        return "1"
    return ""


def params(n):
    if n in PARAMS:
        return PARAMS[n]
    for k, v in PARAMS.items():
        if n.startswith(k + " ") and k.startswith("Llama 4"):
            return v
    m = re.search(r"\((\d+)B\)", n)  # 'Grok-0 (33B)'
    if m:
        return int(m.group(1)), "", "", ""
    tot = re.search(r"(?<![EA\w])(\d+(?:\.\d+)?)\s?([BM])\b", n)
    act = re.search(r"\bA(\d+(?:\.\d+)?)B\b", n)
    if not tot or not re.search(r"^(LLaMA|Llama|Gemma|RecurrentGemma|OPT|PaLM|Gemini Nano)", n):
        return "", "", "", ""
    v = float(tot.group(1)) / (1000 if tot.group(2) == "M" else 1)
    return (int(v) if v == int(v) else v), (int(act.group(1)) if act else ""), "", ""


def main():
    models = {}
    for s in ("google", "meta", "xai"):
        with open(ROOT / "data" / "normalized" / f"vendor_{s}.csv", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["vendor_reported"] != "1":
                    continue
                models.setdefault(r["model_raw"], {"org": r["model_org"], "url": r["source_url"],
                                                   "dates": set()})["dates"].add(r["source_url"])
    out = []
    for n in sorted(models):
        info = models[n]
        rel = first(RELEASE, n)
        date, url = (rel[0], rel[1]) if rel else ("", "")
        m = DATED.match(n)
        if not date and m:
            caps = sorted(u for u in info["dates"] if "web.archive.org/web/" in u)
            yr = re.search(r"/web/(\d{4})", caps[0]).group(1) if caps else ""
            if yr:
                date, url = f"{yr}-{m.group(1)}-{m.group(2)}", caps[0]
        cut = first(CUTOFF, n)
        tot, act, flop, purl = params(n)
        ow = first(OPEN, n)
        out.append({
            "model_raw": n, "org": info["org"], "release_date": date, "open_weights": ow[0] if ow else "",
            "params_b": tot, "active_params_b": act, "training_compute_flop": f"{flop:.4g}" if flop else "",
            "training_cutoff": cut[0] if cut else "", "is_reasoning": reasoning(n), "base_or_chat": base_or_chat(n),
            "is_merge_or_finetune": "0", "url": url or purl or info["url"],
        })
    write_csv(ROOT / "data" / "meta" / "models_vendor_goog_meta_xai.csv", out, META_COLUMNS)
    print(len(out), "models")


if __name__ == "__main__":
    main()
