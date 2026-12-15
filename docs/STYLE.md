# How BenchmarkBenchmark is written

Michael's rules for every piece of prose here: the site, the README, docs, the report. `scripts/prose_lint.py` checks
the mechanical ones on every site build.

## Voice

- **Site and README:** a dry, opinionated research blog. First person singular: I built this alone, so "I", never
  "we". State findings flat and stand behind them. A dry aside is fine now and then; jokes for their own sake aren't.
- **Report (PDF):** an academic paper. Formal and mostly impersonal (passive is fine here), with "I" only for a definition
  or judgement that is mine, never "we". Define every quantity, give an interval with every estimate, keep interpretation in
  the Discussion, and claim nothing beyond what the results show. Still no AI tells.
- Short sentences, mixed with the occasional long one when the content needs it. Say what was done, then why, in
  that order. Concrete numbers and names beat adjectives.
- If a sentence would sound odd said out loud to a smart friend, rewrite it.
- **Site: plain words first.** Anything big or bold (card titles, headline numbers, column names, chart titles) has to make
  sense to someone who has never taken statistics. No symbols (ρ, σ, p), no "95% CI", no "partialled", "calibration"
  or "saturated". A big number always carries a few words saying what it counts ("Wins 107 of 150 ranking predictions").
  State the takeaway in a plain sentence, then put the statistics under it in small print. The site calls Spearman
  correlation the "ranking match" and gives the six scores plain names; `docs/METHODOLOGY.md` maps them to the report's.

## The takes (backed by the data; say them plainly)

1. GPQA Diamond and AIME are done. They can't separate frontier models anymore, so stop quoting them for that.
2. A launch date beats dozens of old benchmarks. For frontier models, release date predicts the ranking on a new
   benchmark better than earlier benchmarks do. This only holds when models released after the new benchmark are counted. Among
   models already out, the two are about even, so always say which set is meant.
3. Labs mostly report honestly. Their own numbers sit close to independent ones.
4. Human votes (the LMArena arenas) are the best signal right now.

Numbers that change with the weekly refresh are computed in `pipeline/build_site.py`, never typed into prose. Each
take on the front page only shows while the data still supports it.

## Don't (the tells)

- Rhetorical questions as setup ("Does it predict what we care about?"). Ask a question only if the next sentence
  answers it with a number.
- Colon reveals ("The chance correction matters: 25% on four-way multiple choice is no ability at all"). Use two
  sentences or just state the point.
- "X, not Y" and "not just X but Y" framing ("scores the benchmarks, not the models"). Say what it does.
- Neat closing lines and aphorisms ("That is the correct answer to…", "This fills a gap in the literature").
- Lists of three for rhythm ("reliable, robust and reproducible"). List what's actually there.
- Em dashes. Use a comma, a period or parentheses.
- Signposts and filler: "it's worth noting", "importantly", "crucially", "notably", "in short", "put simply",
  "the key", "the central question", "on purpose", "for real", "here's the thing".
- AI vocabulary: delve, landscape, robust (except the statistical sense), leverage, seamless, nuanced, testament,
  underscore, pivotal, crucial, realm, tapestry, showcase, foster, comprehensive.
- Stacked hedges ("may potentially suggest"). Hedge once, with the reason.
- Passive voice that hides who did it. "I drop community fine-tunes", not "community fine-tunes are excluded".
