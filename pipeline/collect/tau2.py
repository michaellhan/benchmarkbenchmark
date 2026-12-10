"""tau2-bench / tau3 leaderboard (taubench.com, Sierra) -> data/normalized/tau2.csv

The site reads a public S3 bucket:
  https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/manifest.json
  .../submissions/<dir>/submission.json  (model, orgs, submission_date, results per domain
                                          pass_1..pass_4 in %, methodology.evaluation_date,
                                          model_release.release_date)
Text submissions ("submissions" + "legacy_submissions") are parsed; voice submissions are kept
raw only when listed in the manifest (not parsed).

Usage: .venv/bin/python -I pipeline/collect/tau2.py [--offline]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from other_common import fetch, raw_dir, write_scores, write_models, fnum  # noqa: E402

SRC = "tau2"
S3 = "https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions"
OFFLINE = "--offline" in sys.argv
BENCH = {"airline": "τ²-bench", "retail": "τ²-bench", "telecom": "τ²-bench",
         "banking_knowledge": "τ³-bench banking_knowledge"}


def main():
    rd = raw_dir(SRC)
    if not OFFLINE:
        fetch(S3 + "/manifest.json", rd / "manifest.json")
    man = json.loads((rd / "manifest.json").read_text())
    dirs = [(d, False) for d in man.get("submissions", [])] + [(d, True) for d in man.get("legacy_submissions", [])]
    rows, models = [], {}
    for d, legacy in dirs:
        p = rd / "submissions" / d / "submission.json"
        if not OFFLINE:
            try:
                fetch(f"{S3}/{d}/submission.json", p, sleep=0.2)
            except Exception as e:
                print("failed", d, e)
        if not p.exists():
            continue
        s = json.loads(p.read_text())
        name = s.get("model_name", d)
        morg = s.get("model_organization", "")
        sub_org = s.get("submitting_organization", "")
        meth = s.get("methodology", {}) or {}
        ver = (meth.get("verification") or {})
        edate = meth.get("evaluation_date") or s.get("submission_date") or ""
        effort = s.get("reasoning_effort")
        setting = "; ".join(x for x in [
            f"reasoning_effort={effort}" if effort else "",
            f"user_simulator={meth.get('user_simulator')}" if meth.get("user_simulator") else "",
            f"tau2_bench_version={meth.get('tau2_bench_version')}" if meth.get("tau2_bench_version") else "",
            f"submission_type={s.get('submission_type')}" if s.get("submission_type") else "",
        ] if x)
        vend = 1 if (morg and sub_org and morg.strip().lower() == sub_org.strip().lower()) else 0
        notes_base = [f"submission={d}", f"submitted by {sub_org}", f"submission_date={s.get('submission_date', '')}"]
        if legacy:
            notes_base.append("legacy submission")
        rdate = ((s.get("model_release") or {}).get("release_date") or "")[:10]
        if rdate and edate and edate[:10] < rdate:
            notes_base.append(f"evaluation_date {edate[:10]} precedes model release {rdate}: date in source looks wrong, eval_date left empty")
            edate = ""
        if ver.get("modified_prompts"):
            notes_base.append("modified prompts")
        if ver.get("omitted_questions"):
            notes_base.append("omitted questions")
        if meth.get("notes"):
            notes_base.append("method notes: " + meth["notes"].replace("\n", " ")[:400])
        for dom, res in (s.get("results") or {}).items():
            if not isinstance(res, dict):
                continue
            for k in (1, 2, 3, 4):
                v = fnum(res.get(f"pass_{k}"))
                if v is None:
                    continue
                n = list(notes_base)
                if res.get("retrieval_config"):
                    n.append(f"retrieval_config={res['retrieval_config']}")
                rows.append(dict(
                    model_raw=name, model_org=morg, benchmark_raw=BENCH.get(dom, f"tau-bench {dom}"),
                    subset=dom, metric=f"pass^{k}", value=v / 100, scale="fraction", stderr=None,
                    n_items=None, setting=setting, eval_date=edate[:10], vendor_reported=vend,
                    source_url=f"{S3}/{d}/submission.json", notes="; ".join(n),
                ))
        rel = (s.get("model_release") or {})
        models.setdefault(name, dict(model_raw=name, org=morg, release_date=(rel.get("release_date") or "")[:10],
                                     url=rel.get("announcement_url") or "https://taubench.com/"))
    write_scores(SRC, rows)
    write_models(SRC, list(models.values()))
    print(SRC, len(rows), "rows", len(models), "models", len(dirs), "submissions")


if __name__ == "__main__":
    main()
