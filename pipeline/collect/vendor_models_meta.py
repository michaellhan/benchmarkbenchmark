"""Model metadata for OpenAI and Anthropic models -> data/meta/models_vendor_oa_anth.csv.

Re-runnable, offline. Every value is a literal read from a vendor page or paper fetched into
data/raw/vendor_openai/ or data/raw/vendor_anthropic/ (URL in the `url` column and in the comments):
  release_date   = publication date of the vendor launch post (OpenAI: the page's publicationDateText;
                   Anthropic: the post's date). Announcement date, not always the API availability date.
  training_cutoff = only where the vendor states a knowledge/training-data cutoff (see CUTOFF_NOTES).
  params          = only where the vendor publishes them (GPT-3 paper, InstructGPT paper, gpt-oss model card).
  is_reasoning    = 1 for models sold with a thinking/reasoning mode (o-series, GPT-5 onward except the
                   'Instant' chat models, gpt-oss, Claude 3.7 Sonnet onward with extended/adaptive thinking).
Empty = not stated in the sources read.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_common import META_COLUMNS, write_csv  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
OA = "https://openai.com/index/"
AN = "https://www.anthropic.com/news/"

# (model_raw, release_date, training_cutoff, is_reasoning, base_or_chat, url, extra)
OPENAI = [
    ("GPT-3 175B", "2020-05-28", "", 0, "base", "https://arxiv.org/abs/2005.14165", dict(params_b=175)),
    ("GPT-3.5", "", "", 0, "chat", OA + "gpt-4-research/", {}),
    # GPT-4 research post: "the vast majority of its data cuts off (September 2021)"
    ("GPT-4", "2023-03-14", "2021-09", 0, "chat", OA + "gpt-4-research/", {}),
    # DevDay post: "GPT-4 Turbo ... has knowledge of world events up to April 2023"
    ("GPT-4 Turbo", "2023-11-06", "2023-04", 0, "chat", OA + "new-models-and-developer-products-announced-at-devday/", {}),
    ("GPT-4o", "2024-05-13", "", 0, "chat", OA + "hello-gpt-4o/", {}),
    ("GPT-4o mini", "2024-07-18", "", 0, "chat", OA + "gpt-4o-mini-advancing-cost-efficient-intelligence/", {}),
    ("o1-preview", "2024-09-12", "", 1, "chat", OA + "introducing-openai-o1-preview/", {}),
    ("o1-mini", "2024-09-12", "", 1, "chat", OA + "openai-o1-mini-advancing-cost-efficient-reasoning/", {}),
    ("o1", "2024-12-05", "", 1, "chat", OA + "openai-o1-system-card/", {}),
    ("o1-pro", "2024-12-05", "", 1, "chat", OA + "introducing-chatgpt-pro/", {}),
    ("o3-mini", "2025-01-31", "", 1, "chat", OA + "openai-o3-mini/", {}),
    ("GPT-4.5", "2025-02-27", "", 0, "chat", OA + "introducing-gpt-4-5/", {}),
    # GPT-4.1 post: "They feature a refreshed knowledge cutoff of June 2024."
    ("GPT-4.1", "2025-04-14", "2024-06", 0, "chat", OA + "gpt-4-1/", {}),
    ("GPT-4.1 mini", "2025-04-14", "2024-06", 0, "chat", OA + "gpt-4-1/", {}),
    ("GPT-4.1 nano", "2025-04-14", "2024-06", 0, "chat", OA + "gpt-4-1/", {}),
    ("o3", "2025-04-16", "", 1, "chat", OA + "introducing-o3-and-o4-mini/", {}),
    ("o4-mini", "2025-04-16", "", 1, "chat", OA + "introducing-o3-and-o4-mini/", {}),
    ("codex-1", "2025-05-16", "", 1, "chat", OA + "introducing-codex/", {}),
    # gpt-oss model card (arXiv 2508.10925): 116.83B total / 5.13B active; 20.91B / 3.61B; "knowledge cutoff of June 2024"
    ("gpt-oss-120b", "2025-08-05", "2024-06", 1, "chat", OA + "introducing-gpt-oss/",
     dict(open_weights=1, params_b=116.83, active_params_b=5.13)),
    ("gpt-oss-20b", "2025-08-05", "2024-06", 1, "chat", OA + "introducing-gpt-oss/",
     dict(open_weights=1, params_b=20.91, active_params_b=3.61)),
    ("GPT-5", "2025-08-07", "", 1, "chat", OA + "introducing-gpt-5/", {}),
    ("GPT-5 mini", "2025-08-07", "", 1, "chat", OA + "introducing-gpt-5-for-developers/", {}),
    ("GPT-5 nano", "2025-08-07", "", 1, "chat", OA + "introducing-gpt-5-for-developers/", {}),
    ("GPT-5 pro", "2025-08-07", "", 1, "chat", OA + "introducing-gpt-5/", {}),
    ("GPT-5-Codex", "2025-09-15", "", 1, "chat", OA + "introducing-upgrades-to-codex/", {}),
    ("GPT-5.1 Instant", "2025-11-12", "", 0, "chat", OA + "gpt-5-1/", {}),
    ("GPT-5.1 Thinking", "2025-11-12", "", 1, "chat", OA + "gpt-5-1/", {}),
    ("GPT-5.1", "2025-11-13", "", 1, "chat", OA + "gpt-5-1-for-developers/", {}),
    ("GPT-5.1-Codex-Max", "2025-11-19", "", 1, "chat", OA + "gpt-5-1-codex-max/", {}),
    ("GPT-5.2 Instant", "2025-12-11", "", 0, "chat", OA + "introducing-gpt-5-2/", {}),
    ("GPT-5.2 Thinking", "2025-12-11", "", 1, "chat", OA + "introducing-gpt-5-2/", {}),
    ("GPT-5.2 Pro", "2025-12-11", "", 1, "chat", OA + "introducing-gpt-5-2/", {}),
    ("GPT-5.2-Codex", "2025-12-18", "", 1, "chat", OA + "introducing-gpt-5-2-codex/", {}),
    ("GPT-5.3-Codex", "2026-02-05", "", 1, "chat", OA + "introducing-gpt-5-3-codex/", {}),
    ("GPT-5.3-Codex-Spark", "2026-02-12", "", 1, "chat", OA + "introducing-gpt-5-3-codex-spark/", {}),
    ("GPT-5.3 Instant", "2026-03-03", "", 0, "chat", OA + "gpt-5-3-instant/", {}),
    ("GPT-5.4", "2026-03-05", "", 1, "chat", OA + "introducing-gpt-5-4/", {}),
    ("GPT-5.4 Pro", "2026-03-05", "", 1, "chat", OA + "introducing-gpt-5-4/", {}),
    ("GPT-5.4 mini", "2026-03-17", "", 1, "chat", OA + "introducing-gpt-5-4-mini-and-nano/", {}),
    ("GPT-5.4 nano", "2026-03-17", "", 1, "chat", OA + "introducing-gpt-5-4-mini-and-nano/", {}),
    ("GPT-5.5", "2026-04-23", "", 1, "chat", OA + "introducing-gpt-5-5/", {}),
    ("GPT-5.5 Pro", "2026-04-23", "", 1, "chat", OA + "introducing-gpt-5-5/", {}),
    ("GPT-5.5 Instant", "2026-05-05", "", 0, "chat", OA + "gpt-5-5-instant/", {}),
    ("GPT-5.6 Sol", "2026-07-09", "", 1, "chat", OA + "gpt-5-6/", {}),
    ("GPT-5.6 Sol Ultra", "2026-07-09", "", 1, "chat", OA + "gpt-5-6/", {}),
    ("GPT-5.6 Terra", "2026-07-09", "", 1, "chat", OA + "gpt-5-6/", {}),
    ("GPT-5.6 Luna", "2026-07-09", "", 1, "chat", OA + "gpt-5-6/", {}),
    ("gpt-live-1", "2026-07-08", "", "", "chat", OA + "introducing-gpt-live/", {}),
    ("gpt-live-1-mini", "2026-07-08", "", "", "chat", OA + "introducing-gpt-live/", {}),
    ("GPT-6 Astra", "2026-09-03", "", 1, "chat", OA + "gpt-6-astra/", {}),
    ("GPT-6 Sol", "2026-09-22", "", 1, "chat", OA + "introducing-gpt-6-sol-and-luna/", {}),
    ("GPT-6 Luna", "2026-09-22", "", 1, "chat", OA + "introducing-gpt-6-sol-and-luna/", {}),
    ("GPT-6.1 Sol", "2026-09-29", "", 1, "chat", OA + "introducing-gpt-6-1-sol/", {}),
    ("GPT-6.1 Terra", "2026-10-26", "", "", "chat", OA + "introducing-gpt-6-1-terra/", {}),
    ("GPT-6 Cyber", "2026-11-05", "", 1, "chat", OA + "introducing-gpt-6-cyber/", {}),
    ("GPT-6.2 Astra", "2026-11-17", "", 1, "chat", OA + "introducing-gpt-6-2-astra-sol/", {}),
    ("GPT-6.2 Sol", "2026-11-17", "", 1, "chat", OA + "introducing-gpt-6-2-astra-sol/", {}),
]

ANTHROPIC = [
    ("Claude Instant 1.1", "2023-03-14", "", 0, "chat", AN + "introducing-claude", {}),
    ("Claude 1.3", "", "", 0, "chat", AN + "claude-2", {}),
    # Claude 2 model card: "training data cuts off in early 2023" (no month; left empty)
    ("Claude 2", "2023-07-11", "", 0, "chat", AN + "claude-2", {}),
    ("Claude Instant 1.2", "2023-08-09", "", 0, "chat", AN + "releasing-claude-instant-1-2", {}),
    ("Claude 2.1", "2023-11-21", "", 0, "chat", AN + "claude-2-1", {}),
    # Claude 3 model card: "The knowledge cutoff for the Claude 3 models is August 2023."
    ("Claude 3 Opus", "2024-03-04", "2023-08", 0, "chat", AN + "claude-3-family", {}),
    ("Claude 3 Sonnet", "2024-03-04", "2023-08", 0, "chat", AN + "claude-3-family", {}),
    ("Claude 3 Haiku", "2024-03-13", "2023-08", 0, "chat", AN + "claude-3-haiku", {}),
    # October 2024 addendum: 3.5 Sonnet (both) April 2024; 3.5 Haiku July 2024
    ("Claude 3.5 Sonnet", "2024-06-21", "2024-04", 0, "chat", AN + "claude-3-5-sonnet", {}),
    ("Claude 3.5 Sonnet (New)", "2024-10-22", "2024-04", 0, "chat", AN + "3-5-models-and-computer-use", {}),
    ("Claude 3.5 Haiku", "2024-10-22", "2024-07", 0, "chat", AN + "3-5-models-and-computer-use", {}),
    # 3.7 system card: "knowledge cut-off date is the end of October 2024" (trained on public web data through Nov 2024)
    ("Claude 3.7 Sonnet", "2025-02-24", "2024-10", 1, "chat", AN + "claude-3-7-sonnet", {}),
    # Claude 4 system card: public Internet data "as of March 2025"
    ("Claude Opus 4", "2025-05-22", "2025-03", 1, "chat", AN + "claude-4", {}),
    ("Claude Sonnet 4", "2025-05-22", "2025-03", 1, "chat", AN + "claude-4", {}),
    ("Claude Opus 4.1", "2025-08-05", "", 1, "chat", AN + "claude-opus-4-1", {}),
    # Sonnet 4.5 card: "as of July 2025"; Haiku 4.5 card: "up to February 2025"; Opus 4.5 / 4.6 / Sonnet 4.6: "up to May 2025"
    ("Claude Sonnet 4.5", "2025-09-29", "2025-07", 1, "chat", AN + "claude-sonnet-4-5", {}),
    ("Claude Haiku 4.5", "2025-10-15", "2025-02", 1, "chat", AN + "claude-haiku-4-5", {}),
    ("Claude Opus 4.5", "2025-11-24", "2025-05", 1, "chat", AN + "claude-opus-4-5", {}),
    ("Claude Opus 4.6", "2026-02-05", "2025-05", 1, "chat", AN + "claude-opus-4-6", {}),
    ("Claude Sonnet 4.6", "2026-02-17", "2025-05", 1, "chat", AN + "claude-sonnet-4-6", {}),
    ("Claude Mythos Preview", "2026-04-07", "", 1, "chat", "https://www.anthropic.com/research/mythos-preview", {}),
    ("Claude Opus 4.7", "2026-04-16", "", 1, "chat", AN + "claude-opus-4-7", {}),
    ("Claude Opus 4.8", "2026-05-28", "", 1, "chat", AN + "claude-opus-4-8", {}),
    ("Claude Fable 5", "2026-06-09", "", 1, "chat", AN + "claude-fable-5-mythos-5", {}),
    ("Claude Mythos 5", "2026-06-09", "", 1, "chat", AN + "claude-fable-5-mythos-5", {}),
    ("Claude Sonnet 5", "2026-06-30", "", 1, "chat", AN + "claude-sonnet-5", {}),
    # Opus 5 card: "knowledge cutoff date is May 2026"; later cards: June 2026
    ("Claude Opus 5", "2026-07-24", "2026-05", 1, "chat", AN + "claude-opus-5", {}),
    ("Claude Fable 5.1", "2026-08-02", "2026-06", 1, "chat", "https://www.anthropic.com/claude-fable-and-mythos-5-1", {}),
    ("Claude Mythos 5.1", "2026-08-02", "2026-06", 1, "chat", "https://www.anthropic.com/claude-fable-and-mythos-5-1", {}),
    ("Claude Opus 5.5", "2026-09-22", "2026-06", 1, "chat", "https://www.anthropic.com/claude-opus-5-5", {}),
    ("Claude Sonnet 5.5", "2026-09-28", "2026-06", 1, "chat", "https://www.anthropic.com/claude-sonnet-5-5", {}),
    ("Claude Haiku 5.5", "2026-10-07", "2026-06", 1, "chat", "https://www.anthropic.com/claude-haiku-5-5", {}),
    ("Claude Fable 5.2", "2026-11-09", "2026-06", 1, "chat", "https://www.anthropic.com/claude-fable-and-mythos-5-2", {}),
    ("Claude Mythos 5.2", "2026-11-09", "2026-06", 1, "chat", "https://www.anthropic.com/claude-fable-and-mythos-5-2", {}),
]


def rows():
    out = []
    for org, table in (("OpenAI", OPENAI), ("Anthropic", ANTHROPIC)):
        for name, rel, cut, reason, boc, url, extra in table:
            out.append(dict(model_raw=name, org=org, release_date=rel, open_weights=extra.get("open_weights", 0),
                            params_b=extra.get("params_b", ""), active_params_b=extra.get("active_params_b", ""),
                            training_compute_flop="", training_cutoff=cut, is_reasoning=reason, base_or_chat=boc,
                            is_merge_or_finetune=0, url=url))
    return out


def main():
    r = rows()
    names = [x["model_raw"] for x in r]
    assert len(names) == len(set(names)), "duplicate model_raw"
    out = ROOT / "data/meta/models_vendor_oa_anth.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    write_csv(out, r, META_COLUMNS)
    print(f"wrote {len(r)} rows -> {out}")


if __name__ == "__main__":
    main()
