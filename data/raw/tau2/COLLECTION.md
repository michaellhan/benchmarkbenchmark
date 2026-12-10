# tau2-bench / tau3 (source id `tau2`)

Fetched 2026-12-10 by `pipeline/collect/tau2.py` (re-runnable, public S3, no quirks).
- `manifest.json`: https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/manifest.json (what
  taubench.com loads). `submissions/<dir>/submission.json` for the 30 current + 16 legacy text submissions.
Each submission: model_name, model_organization, submitting_organization, submission_date, results per domain
(airline, retail, telecom, banking_knowledge) pass_1..pass_4 in %, methodology (evaluation_date, tau2_bench_version,
user_simulator, verification flags, notes), model_release.release_date.

Normalized: metric pass^k (k=1..4; pass^k = all k trials succeed) per domain; benchmark_raw "τ²-bench" for
airline/retail/telecom and "τ³-bench banking_knowledge" for banking. eval_date = methodology.evaluation_date.
vendor_reported = 1 when the submitting org equals the model org (e.g. Anthropic, OpenAI, Qwen submissions).
For 3 models the evaluation_date precedes the model's own release date (e.g. Qwen3-Max "2024-09-23"); their
eval_date is left empty and the original is in notes. Voice submissions (τ-voice) were not parsed.
Banking scores before tau2-bench v1.0.1 are not comparable per the source's notes (kept in notes).
