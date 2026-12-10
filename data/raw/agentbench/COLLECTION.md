# AgentBench, function-calling leaderboard (source id `agentbench`)

Fetched 2026-12-10 by `pipeline/collect/agentbench.py`. The AgentBench README links a published Google Sheet;
`sheet_gid0.csv` = its CSV export (`.../pub?output=csv`), `pubhtml.html` = the published page.
Columns: Model, Model Organization, Result Source, Release Date (MM/YYYY), pass@1 % and ± for ALFWorld, DB, KG, OS,
WebShop, and AVG. The date has month precision only, so eval_date is empty and the month is in notes.
Most rows come from the AgentRL paper by the same group (Z.ai/THUDM) that maintains AgentBench; AgentRL/AgentLM
models are Z.ai's own, so treat those as developer-reported even though vendor_reported is 0.
The original 2023 AgentBench (v0.2) table is only an image in the README and was not collected.
