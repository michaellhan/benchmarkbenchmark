# Methodology

This page explains, in plain terms, how each benchmark is scored, and I analyze frontier models, open-weights models
and all models separately (I leave out community fine-tunes and merges from Open LLM Leaderboard everywhere). I
compute everything three times, for the three groups of models, because some benchmarks might be really good at
sorting small open models but almost useless at the frontier, so keeping them separate helps clarify that. Also,
correlations will look stronger with a wide ability spread than a narrow one. The exact formulas, estimators and
references are all in the technical report.

| Population | Members |
|---|---|
| Frontier | Models in the top tier of capability when they were released |
| Open-weights | Open-weights models released by model developers (no community fine-tunes or merges) |
| All models | Every developer-released model (no community fine-tunes or merges) |

## Where the data comes from

Most scores come from independent evaluators. These include the Epoch AI Benchmarking Hub, Open LLM Leaderboard,
Stanford HELM, LMArena, LiveBench, SWE-bench, MathArena, ARC Prize, Scale SEAL, and many more. There is also a
separate layer of numbers from labs reporting on their own models. These are copied from technical reports and model
cards, with a link for each. Verifier agents spot checked samples of these against the original pages. Error rates are
described on the [Data page](../downloads/). Model and benchmark names are matched across sources using alias tables
and cleanup rules and a hand checked map. Anything that I couldn't confidently match was dropped.

Two sources of scores, same model and benchmark: I keep one main score, the other stays in the data for comparing
sources. I prefer an independent evaluator's score to the lab's own number, a standard setting's score to an unusual
one (e.g. 5-shot MMLU over 0-shot), a newer run to an older run. I define the release date of a model as when it first
became publicly available. I count the score from the evaluation date, or, if there's no evaluation date, from when
both the model and benchmark were available. Models that a model registry describes as being top-tier at the time of
release count as frontier models, as do models whose general ability score is in the top 10% of all models released in
the 12 months before it. Agent scaffolds built on a model do not count as models.

## One scale, one ability score

For multiple choice tasks, I subtracted the chance rate (25% for a four option test) from the reported accuracy. I
then applied logit to transform the scores so that they aren't squished towards 0 or 100. I rescaled Elo ratings, and
standardized all other benchmark scores, including pass rates and judge scores. I fitted a low-rank model to fill in
this huge, mostly empty models-by-benchmarks grid. The general ability score for each model is obtained from the
one-factor version of this model, where I force each benchmark to load positively on the factor. Without that
constraint, the fit ranked Pythia-70M above GPT-4.

## Predicting later benchmarks

I compare each benchmark with every benchmark that was released at least three months later. I find the Spearman rank
correlation between the rankings of models, restricted to models present in both benchmarks with at least 8 models in
common. The site calls this number the ranking match. A match of 1 is the same order, 0 is unrelated and −1 is the
reverse order. I adjust for release date before comparing the rankings, because newer models are better at almost everything,
so an old benchmark would otherwise look like it predicts a newer one just because both track time. Then I pool all
the correlation scores across all later benchmarks into a single score, with an error bar. The number I report is the
release-date-adjusted correlation score, with the raw score displayed alongside it.

I do not correct for saturation. A maxed-out benchmark doesn't show much difference between models, so I end up making
its score go down. My test was: for each new benchmark I go back to its release day, and forecast model ranking using
only the benchmarks that existed then. I fit the model on scores published before that day, but I place each model using
all its scores on those benchmarks, including later ones. Baselines are ranking by release date and by training compute.
Old benchmarks win for all models. For frontier models they currently lose to release date, but only because of models
released after the new benchmark. Among models that were already out, the two are about even. The
[Forecasting](../forecast/) page has the details.

## Telling the top models apart

I take the 10 best models on the benchmark that came out in the last 18 months, look at all 45 pairs and count how
many pairs are separated (i.e. their score gap is larger than the combined margin of error, which is roughly two
standard errors). The resolution score is the share of pairs separated. I also count how many distinct tiers the top
10 models fall into, going from the top.

## Room at the top

I fit an S-curve to the record of scores over time (with each new model beating all earlier models). The ceiling is
not 100% because some of the benchmark's answers are wrong. I lower the ceiling by the measured label-error rate
(MMLU-Redux for MMLU). A benchmark is maxed out when the best score is within 5% of the adjusted ceiling. A benchmark
is nearly maxed out when the curve says that it will reach the ceiling within a year. The arenas are Elo-based
benchmarks that can't max out, because the scores are relative to one another.

## Noise

With per-question results, I can split the questions in half at random 100 times and then check how well the two
halves agree; this is split-half reliability. If I don't have per-question results, I can estimate how much of the
spread between different models is noise due to sampling. If several independent evaluators have tested the same
models, I can report how well they agree. If a lab's number has also been measured by someone else, I can report the
gap. Labs' own numbers mostly hold up: the median gap is small.

My error bars don't account for things like sampling temperature, prompts and agent scaffolds which can move scores a
lot (e.g. 2 to 6 points on a single SWE-bench Verified run). So read resolution on agent benchmarks as a best case.

## Repeating other benchmarks

I hide scores for a fifth of a benchmark's models at a time. Then I predict the hidden scores from the rest. The
unpredictable part must be either noise or some kind of signal unique to this benchmark. I remove the noise by taking
into account the benchmark's reliability. What's left is the unique signal. If reliability is below 0.5, I leave the
number blank since below 0.5 you can't tell the noise from the unique signal.

## Contamination

I estimate contamination using three kinds of evidence, which I present separately. I use a design rubric asking if
test questions were kept private and refreshed, if a canary string was used, and if authors checked for contamination.
I also look at benchmark inflation papers, which have measured, for example, the drop from GSM8K to fresh GSM1k.
Finally, I run my own test if there are at least 20 models in the two groups. This test compares models whose training
data ends more than six months after benchmark release to models trained before it existed, and adjusts for general
ability of the models. If later models do better than expected from their other scores, something is inflating the
benchmark. The test can't tell whether the inflation is from leakage or targeted training.

## The BB score

The BB score combines six components, each on a scale of 0 to 100, with different weightings. The report and the data
files use the technical names.

| On the site | In the report | Weight |
|---|---|---|
| Predicts later benchmarks | Forward validity | 25% |
| Separates top models | Resolution | 20% |
| Room at the top | Headroom | 15% |
| Low noise | Reliability | 15% |
| Safe from leaks | Contamination resistance | 15% |
| Adds something new | Unique signal | 10% |

Each benchmark must have at least four components, including the one for separating top models, to have a BB score.
That one needs at least four models that came out in the last 18 months. Benchmarks which the field has stopped running, like ARC-Easy
and BoolQ, are still in the benchmark profile but are not given any rank. Each rank comes with a range from doing
2,000 runs, jittering the weights and measurements each time. Predicting later benchmarks and adding something new
work against each other, so they are plotted as two axes on [the map](../map/).

## Looking back in time

Every property except the forecasting test is recomputed every 6 months since January 2021. The rankings page has an
as-of menu where you can see what a benchmark looked like at some point in the past (using only what was public on
each date). MMLU in 2022 is a fun one.

## Limitations {#limitations}

My model assumes the missing scores are roughly random, but which models get tested on which benchmarks is not random.
The various sources do benchmarks in different ways (prompts, shots, scaffolds, reasoning budgets, etc.), which adds
noise my error bars miss, and evaluators tend to focus on popular models. Labs tend to report on benchmarks that they
do well on. Many pairs of benchmarks have only a handful of models in common. I computed nothing below 8 shared
models, and the intervals just above that are wide. The frontier is small and keeps moving; the numbers for the
frontier are based on far fewer models.

Judging by predicting other benchmarks rewards agreement. Benchmarks can be wrong together, e.g. shared contamination
source. Using only later benchmarks as targets helps, but doesn't fix that. Model families vary in
compute-to-capability rates, and so pooled patterns across families may be different from within-family patterns. The
weights are my choice. The components are all shown and the weights can be changed. There's no check that the
benchmarks measure what their name says. Someone who knows the subject should read the questions. Everything here is
needed for a good benchmark, but it's not enough.

## The math

Formulas, estimators, sensitivity checks and references are in the [technical report (PDF)](../report.pdf).
