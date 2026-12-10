"""Per-table repairs for vendor pages whose HTML the generic table reader cannot interpret.

The Amazon Nova technical report (arXiv:2506.12103) is typeset with LaTeX `tabularray`; arXiv's HTML
rendering of those tables splits multi-line header cells across several rows and shifts them by a
column, so the header labels no longer line up with the values. The data rows (model name + values)
are intact. For those tables the column meaning is given here by hand (benchmark, subset, metric,
setting per column index), transcribed from the printed table headers; every number still comes
from the fetched HTML. Footnote markers (rendered as `\\TblrNoteX`) are stripped from the value and
kept in the notes.

special_records(fname, table) returns a list of records in the format interpret() produces, or None
when the table should go through the generic reader.
"""
import re

from vendor_open_tables import parse_value

NOTE_RE = re.compile(r"\\TblrNote([A-Z∗*](?:,[A-Z∗*])*)")

# col index -> (benchmark, subset, metric, setting, scale)  scale: "pct" = percent -> fraction, "frac", "other"
NOVA = {
    "Table 1:": dict(group_settings=True, cols={
        2: ("MMLU", "", "accuracy", "", "pct"),
        3: ("ARC-C", "", "accuracy", "", "pct"),
        4: ("DROP", "", "f1", "", "pct"),
        5: ("GPQA", "", "accuracy", "", "pct"),
        6: ("MATH", "", "accuracy", "", "pct"),
        7: ("GSM8K", "", "accuracy", "", "pct"),
        8: ("IFEval", "", "instruction_level_loose_accuracy", "", "pct"),
        9: ("BBH", "", "accuracy", "", "pct")}),
    "Table 2:": dict(cols={
        2: ("FLORES-200", "en→Set1", "spbleu", "0-shot", "other"),
        3: ("FLORES-200", "en→Set1", "comet22", "0-shot", "other"),
        4: ("FLORES-200", "Set1→en", "spbleu", "0-shot", "other"),
        5: ("FLORES-200", "Set1→en", "comet22", "0-shot", "other")}),
    "Table 3:": dict(cols={
        2: ("MMMU", "val", "accuracy", "0-shot; CoT", "pct"),
        3: ("ChartQA", "test", "relaxed_accuracy", "0-shot", "pct"),
        4: ("DocVQA", "test", "anls", "0-shot", "pct"),
        5: ("TextVQA", "val", "weighted_accuracy", "0-shot", "pct"),
        6: ("VATEX", "test", "cider", "0-shot", "other"),
        7: ("EgoSchema", "test", "accuracy", "0-shot", "pct")}),
    "Table 4:": dict(cols={
        1: ("BFCL v3", "Overall", "accuracy", "", "pct"),
        3: ("BFCL v3", "Non-Live AST", "accuracy", "", "pct"),
        4: ("BFCL v3", "Non-Live execution", "accuracy", "", "pct"),
        5: ("BFCL v3", "Live overall", "accuracy", "", "pct"),
        6: ("BFCL v3", "Multi-Turn overall", "accuracy", "", "pct"),
        7: ("BFCL v3", "Hallucination relevance", "accuracy", "", "pct"),
        8: ("BFCL v3", "Hallucination irrelevance", "accuracy", "", "pct")}),
    "Table 5:": dict(cols={
        1: ("VisualWebBench", "", "composite", "", "pct"),
        2: ("MM-Mind2Web", "", "step_accuracy", "", "pct"),
        3: ("GroundUI-1K", "", "accuracy", "", "pct")}),
    "Table 6:": dict(cols={
        1: ("SQuALITY", "", "rouge_l", "", "other"),
        2: ("LVBench", "", "accuracy", "", "pct")}),
    "Table 7:": dict(cols={
        2: ("HumanEval", "Python", "pass@1", "0-shot", "pct"),
        3: ("FinQA", "", "accuracy", "0-shot", "pct"),
        4: ("CRAG", "", "accuracy", "", "pct")}),
    "Table 8:": dict(cols={
        1: ("TIFA", "", "score", "", "frac"),
        2: ("ImageReward", "", "score", "", "other")}),
}
NOVA_MODEL_FIX = {"Llama 3.2 90BA": "Llama 3.2 90B", "Llama 3.2 11BA": "Llama 3.2 11B"}
SHOT = re.compile(r"^(\d+-shot( CoT)?|-)$")


def _nova(table):
    cap = table.get("caption") or ""
    spec = next((v for k, v in NOVA.items() if cap.startswith(k)), None)
    if spec is None:
        return [] if cap.startswith(("Table 9:", "Table 10:", "Table 11:")) else None
    rows = table["rows"]
    out, group = [], []

    def flush(settings):
        for rec in group:
            if settings and rec["_col"] < len(settings) and SHOT.match(settings[rec["_col"]].strip()):
                s = settings[rec["_col"]].strip()
                if s != "-":
                    rec["setting"] = "; ".join(x for x in (s, rec["setting"]) if x)
            out.append(rec)
        group.clear()

    for r in rows:
        name = r[0].strip()
        if not name or name in ("sec", "CoT", "(↑)") or not any(parse_value(NOTE_RE.sub("", c)) for c in r[1:]):
            if spec.get("group_settings") and not name and group and any(SHOT.match(c.strip()) for c in r[2:] if c.strip()):
                flush(r)
            continue
        model = NOVA_MODEL_FIX.get(name, name)
        for ci, (bench, subset, metric, setting, sc) in spec["cols"].items():
            if ci >= len(r):
                continue
            cell = r[ci]
            marks = NOTE_RE.findall(cell)
            pv = parse_value(re.sub(r"\s+", " ", NOTE_RE.sub("", cell)).strip())
            if pv is None:
                continue
            v, _, extra = pv
            notes = []
            for m in marks:
                for x in m.split(","):
                    notes.append("measured by Amazon (marker M)" if x == "M" else
                                 f"footnote marker ({x}) in source, explained in the table caption")
            if name != model:
                notes.append(f"printed as {name}: footnote (A), BFCL leaderboard result")
            if sc == "pct":
                val, scale = v / 100.0, "fraction"
            elif sc == "frac":
                val, scale = v, "fraction"
            else:
                val, scale = v, "other"
            out.append(dict(model=model, group="", benchmark=bench, bench_raw=bench, category="", subset=subset,
                            metric=metric, value=val, scale=scale, setting=setting, extra=extra,
                            raw_cell=cell.strip(), row_labels="", note="; ".join(notes), _col=ci))
        if spec.get("group_settings"):
            # move this row's records into the pending group (the settings row follows the group)
            while out and out[-1].get("_col") is not None and out[-1]["model"] == model:
                group.insert(0, out.pop())
    if group:
        flush(None)
    for rec in out:
        rec.pop("_col", None)
        rec["special"] = True
    return out


def special_records(fname, table):
    if fname == "arxiv__2506.12103.html":
        return _nova(table)
    return None
