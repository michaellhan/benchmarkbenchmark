# Methodology

I treat each benchmark as a measuring instrument and judge it the way psychometrics and forecasting judge any
instrument. The test I care about most is whether it predicts how models will do on benchmarks that come out later.
After that I check whether it still separates the models it measures and how long it will keep doing so, whether it
gives the same answer twice, whether it adds anything the others miss, and how hard it is to game. Each section below
turns one of those into a number.

Everything is computed separately for three **populations** of models. A test that separates 1B-parameter open
models well can say nothing about the frontier, and correlations over a broad ability range always come out higher
than over a narrow one.

| Population | Members |
|---|---|
| Frontier | Models in the top tier of capability when they were released (see [Data](#data)) |
| Open-weights | Open-weights models released by model developers (no community fine-tunes or merges) |
| All models | Every developer-released model (no community fine-tunes or merges) |

I drop community fine-tunes and merges from the Open LLM Leaderboard everywhere. Many of them were tuned against that
leaderboard, so they make a poor test of the benchmarks it used.

## Data

**Sources.** Most scores come from independent evaluators: the Epoch AI Benchmarking Hub, the Hugging Face Open LLM
Leaderboard v1 and v2, Stanford HELM, LMArena, LiveBench, SWE-bench, LiveCodeBench, Aider, BigCodeBench, EvalPlus,
MathArena, ARC Prize, Scale SEAL, BFCL, AlpacaEval, Arena-Hard, OSWorld, τ²-bench, Terminal-Bench and others. On
top of that sits a separate layer of developer-reported numbers, transcribed from technical reports and model cards
with a source URL for each one. Independent verifier agents spot-checked samples of them against their sources, and
the error rates are on the [Data](../downloads/) page. Each source's collection notes (URLs, dates, licence,
exclusions) ship with the repository.

**Entity resolution.** Model and benchmark names get matched to canonical ids in three passes: alias tables built
from every source, then normalization rules (case, punctuation, date-stamped API snapshots, "-instruct"/"-chat"
suffixes), then a manual map I reviewed. A name I can't match with confidence gets dropped.

**One primary score per (model, benchmark).** When several sources report the same pair, an independent evaluator
beats the developer, the source's canonical setting beats a non-standard one (5-shot MMLU over 0-shot, say), and a
newer evaluation beats an older one of the same setting. The other scores stay in the data for the cross-source
analyses.

**Dates.** A model's release date is its first public availability, and a benchmark's is its first public preprint
or release. A score counts as *visible* from its evaluation date if the source gives one, otherwise from the later
of the model's and the benchmark's release dates. Any as-of analysis hides everything that wasn't visible yet.

**Frontier.** A model counts as frontier if a model registry flags it as top-tier at release, or if its general
ability score (below), fitted on independent scores only, lands in the top 10% of models released in the 12 months
before it. That second rule needs at least 5 benchmarks from at least two independent evaluators, and at least 10
models in the window. When the registry has a judgement either way, the registry wins. Agent scaffolds and other
systems built on a model never count as models.

## A common scale

Benchmarks report accuracy, pass rates, Elo ratings and judge scores. Before fitting the factor model I put them on
a roughly linear latent scale:

$$ y = \operatorname{logit}\!\left(\frac{v - c}{1 - c}\right) \quad \text{for proportions, with chance level } c,$$

$$ y = \frac{v}{400/\ln 10} \quad \text{for Elo ratings.} $$

Other scales get standardized, after flipping lower-is-better measures (perplexity in bits per byte, word error rate,
toxicity rate) and taking \(\operatorname{asinh}\) of quantities that span orders of magnitude (METR time horizons in
minutes, Vending-Bench dollars). The chance correction is there because 25% on four-way multiple choice means no
ability at all. The logit undoes the squeeze near 0 and 1, the same choice item response theory, observational
scaling laws and the Epoch Capabilities Index make. Latent-scale columns share one global centre and scale, so a
benchmark that only recent strong models have run doesn't get re-centred to look average. Only columns on arbitrary
scales are standardized one at a time.

**Sampling error.** For a proportion \(p\) on \(n\) items I use the Agresti–Coull standard error
\( \sqrt{\tilde p(1-\tilde p)/(n+4)} \) with \( \tilde p = (pn+2)/(n+4) \), unless the source reports its own. Treat
it as a floor. It ignores prompt and sampling variation, and studies of evaluation variance find those to be about
as large (see Run-to-run noise below).

## The low-rank ability model

Let \(Z\) be the models × benchmarks matrix of latent scores, which is mostly empty. I fit

$$ Z_{mb} \approx c_b + \mathbf u_m^\top \mathbf v_b, \qquad \min_{U,V,c} \sum_{(m,b)\ \text{observed}} (Z_{mb} - c_b - \mathbf u_m^\top \mathbf v_b)^2 + \lambda\left(\lVert U\rVert^2 + \lVert V\rVert^2 + \lVert c\rVert^2/100\right)$$

by alternating ridge least squares, with a difficulty \(c_b\) per benchmark. Five-fold cross-validation over the
observed entries picks the rank \(k \in \{1,\dots,4\}\) and \(\lambda\). Abilities are centred, and the first axis
is rotated to point along the average loading.

**General ability \(g\)** comes from a separate one-factor fit with every loading forced to be non-negative. Old and
new models were scored on mostly different benchmarks, so an unconstrained one-factor fit can flip its sign inside
each era. On this data it gave MMLU a negative loading and ranked Pythia-70M above GPT-4. With the constraint, each
year's best models come out on top (Codex and Gopher in 2021, GPT-4 in 2023, o1 in 2024). \(g\) drives the frontier
rule, the zero-shot forecasts and each benchmark's *g-loading*, the correlation of its scores with \(g\).

## Properties

### 1. Forward validity (temporal out-of-sample)

This is the one I weight most. It measures whether a benchmark predicts results on benchmarks that didn't exist yet
when it was made. For a predictor benchmark \(B\) and every target \(T\) released at least 90 days after it, I
compute Spearman's \(\rho_{BT}\) over the models scored on both (at least 8), then pool across targets with a
DerSimonian–Laird random-effects meta-analysis on Fisher's \(z\):

$$ \hat\rho_B = \tanh\!\left(\frac{\sum_T w_T z_T}{\sum_T w_T}\right), \quad z_T = \operatorname{artanh}\rho_{BT},\quad w_T = \frac{1}{1/(n_T-3) + \hat\tau^2} .$$

The interval shown is the random-effects 95% CI. I use random effects because the targets differ from each other by
more than sampling noise would explain.

**Release-date partialling.** Newer models are better at almost everything, so any benchmark correlates with any
later one partly through time alone. So the headline number is a partial Spearman correlation. The ranks of
\(B\) and \(T\) are each residualized on the rank of model release date before correlating, and the raw \(\rho\) is
shown next to it.

**I leave range restriction in.** A benchmark that saturated before later benchmarks appeared has almost no variance
among the models scored on both, so its forward validity drops. I think that's the right result. A saturated
benchmark has stopped predicting anything.

**Two sensitivity checks** come with every estimate, outside the score.

* *Pre-exposure.* Only models released before the target benchmark existed. They can't have been trained or tuned
  on the target, so later training-data drift and test-task training (Dominguez-Olmedo et al., 2024) can't explain
  the correlation.
* *Reasoning era.* Only models released on or after 12 September 2024 (o1-preview). If reasoning models changed
  which skills go together, as Krakauer (2026) suggests, pooled estimates mix two regimes. A big gap between this
  estimate and the pooled one would flag a structural break.

The pooled interval treats targets as independent even though they share models, so it's somewhat too narrow. The
origin-at-release analysis below bootstraps over targets instead.

As far as I can tell, nobody has measured this before. BenchBench (Perlitz et al., 2024) and Benchmark² (Qian et
al., 2026) measure *concurrent* agreement between benchmarks that exist side by side, and forecasting work (Ruan et
al., 2024; Owen, 2024; Ho et al., 2025) predicts held-out *models* on existing benchmarks.

### 2. Origin-at-release forecasting

The pairwise analysis looks at one predictor at a time. This one uses every benchmark that existed at a given
moment. For each target \(T\):

1. Freeze time at \(T\)'s release date \(t_T\). The predictors are every benchmark released at least 90 days before
   \(t_T\).
2. Fit the low-rank model on predictor scores *visible before* \(t_T\) only. That fixes the loadings \(V\).
3. For each model scored on \(T\), estimate its ability vector by ridge projection of its predictor scores onto the
   frozen \(V\). A model's scores on those old benchmarks may have been measured later, and that's fine,
   since the instruments themselves all existed before \(T\).
4. **Zero-shot:** rank models by \(g\). **Few-shot:** reveal \(K \in \{5, 10\}\) random models' scores on \(T\), fit
   \(T\)'s loadings by ridge regression on the ability vectors, and predict the rest. Few-shot accuracy is averaged
   over 30 random draws.
5. Accuracy is Spearman \(\rho\) between predicted and actual scores on the models not used for calibration.

Two baselines run on the same models. One ranks models by release date, the other by log training compute where
it's known. A benchmark-based forecast ought to beat both. At the frontier it currently doesn't beat release date
(see [Forecasting](../forecast/)).

**Incremental forward value.** For each predictor \(B\) and target \(T\), I rerun the few-shot forecast without
\(B\). The drop in \(\rho\) is \(B\)'s marginal contribution. I average it over every target that came after \(B\),
with a 95% bootstrap interval from resampling targets, since what I want to generalize to is a new benchmark.

**Novelty at release.** \(1 - \rho_{\text{few-shot}}(T)\) at \(T\)'s own release date. It's how much of \(T\)'s
model ranking the existing benchmarks couldn't foresee, which makes it the temporally honest version of unique
signal.

### 3. Frontier resolution

This checks whether a benchmark can separate the models people actually compare. Take the 10 best-scoring models in
the population released in the 18 months before the as-of date. A pair counts as *separated* when

$$ |p_i - p_j| > 1.96\sqrt{\mathrm{SE}_i^2 + \mathrm{SE}_j^2} .$$

Frontier resolution is the share of the 45 pairs that are separated. I also count statistically distinct *tiers*,
greedily from the top. A new tier starts at the first model that is separated from the current tier's leader.

### 4. Headroom and saturation

Take the record-setting scores (each model whose chance-corrected score beats every earlier model's) and fit a
logistic curve to them,

$$ \operatorname{logit}\!\big(s(t)/L\big) = r\,(t - t_0), $$

where \(L = 1 - \hat e\) is the attainable ceiling given the label-error rate \(\hat e\) estimated in the literature
(MMLU-Redux for MMLU, for example). The *saturation date* is when the fitted frontier reaches \(0.95L\), with a 90%
interval from a bootstrap over record points. A benchmark is **saturated** once the best score is within 5% of
\(L\), and **near saturation** when the projected date is less than a year out. The headroom score is years to
saturation, capped at 5, divided by 5. Elo-type benchmarks are relative, so they can't saturate.

### 5. Reliability

I use one of two estimates, preferring the first.

* **Split-half reliability** from per-item results. Split the items at random 100 times, correlate model scores on
  the two halves, and apply Spearman–Brown, \(\rho_{\text{SB}} = 2r/(1+r)\). I also report KR-20 and *item health*:
  the share of items every model gets right, the share no model gets right, and the share with point-biserial
  discrimination below 0.1 (items that barely tell models apart).
* **Sampling reliability**, when there are no per-item results:

$$ \rho_{\text{samp}} = 1 - \frac{\overline{\mathrm{SE}^2}}{\operatorname{Var}(p)} ,$$

the share of the observed between-model variance that isn't sampling noise.

**Cross-source agreement.** When several independent evaluators score the same models, I report their rank
agreement and mean absolute difference. When a developer reports a number that an independent evaluator also
measured, I report the **developer gap**, the mean of reported minus independent score. Labs' own numbers mostly
hold up. The median gap across benchmarks is small, and its current value is on the front page.

### 6. Unique signal

This measures how much of a benchmark the others can't predict. For benchmark \(b\), split the models scored on it
into five folds. For each fold, hide its \(b\) scores, refit the low-rank model on everything else, and predict
them. The out-of-sample \(R^2_b\) is the predictable share. Measurement noise is unpredictable too, so I correct
with the noise ceiling \(\rho_b\) (the more pessimistic of the latent-scale and raw-scale sampling reliabilities):

$$ U_b = \frac{\max(\rho_b - R^2_b,\, 0)}{\rho_b} .$$

\(U_b\) is the share of a benchmark's *reliable* variance that nothing else captures. I leave it blank when
\(\rho_b < 0.5\), because below that there's no way to split noise from unique signal.

### 7. Contamination resistance

Three kinds of evidence, reported separately and combined only for the composite.

* **Design rubric**, labelled as a rubric: test items not public (0.4), regular refresh with new items (0.4), canary
  string (0.1), authors report a contamination analysis (0.1).
* **Measured inflation from the literature.** Score on original items minus score on clean, rewritten or
  post-cutoff items (GSM8K vs GSM1k, LiveCodeBench release windows, clean-vs-dirty subsets in technical
  reports...). The score is \(1 - \min(\bar g / 0.10,\,1)\) for mean gap \(\bar g\).
* **Post-release overperformance, my own test.** The unique-signal cross-validation gives each model a residual on
  \(b\), its actual score minus what all its other benchmarks predict. I compare models whose training cutoff is
  more than 6 months after \(b\)'s release (*exposed*) with models trained before \(b\) existed (*unexposed*).
  Unknown cutoffs default to release date minus 6 months. A positive difference means exposed models do better on
  \(b\) than their general ability explains. That could be leakage or benchmark-specific optimization (the test
  can't tell which), and either way the score overstates capability. Score: \(1 - \min(\max(\Delta,0)/0.5,\,1)\)
  for difference \(\Delta\) in SDs. It gets half weight in the combination and is only used when at least 20 models
  fall into the two groups.

### 8. External criterion

Spearman correlation with LMArena text Elo on shared models, as one outside reference for what people prefer in
actual use. I report it but don't score it. Human preference is one criterion among several, and it's known to
favour style and length.

## The BB score

Single-number scores like Artificial Analysis's hide their assumptions. Mine are in this table:

| Component | Weight | 0–100 anchor |
|---|---|---|
| Forward validity | 25% | partial \(\hat\rho_B\), clipped to [0, 1] |
| Frontier resolution | 20% | share of separated top-10 pairs |
| Headroom | 15% | years to saturation / 5, capped |
| Reliability | 15% | split-half, else sampling reliability |
| Unique signal | 10% | \(U_b\) |
| Contamination resistance | 15% | combined evidence score |

The BB score is the weighted mean of whichever components are available (weights renormalized), times 100. A
benchmark needs at least four components, one of them frontier resolution, which means at least four models in that
population released in the past 18 months have been run on it (resolution uses the best ten of them). The score is about how useful a benchmark is for
measuring today's models, so one the field has stopped running (ARC-Easy, BoolQ) keeps its profile and metrics but
gets no rank. The anchors are absolute rather than percentiles, so a score means the same thing at every as-of date
and in every population.

**Rank ranges.** Each rank comes with the 90% interval of ranks over 2,000 perturbations. Weights are drawn from a
Dirichlet distribution centred on the defaults (concentration 20), and each component is jittered by its own
uncertainty: the CI width for forward validity and saturation, binomial error for resolution, and small fixed SDs
elsewhere. If you disagree with my weights, the slider on the rankings page lets you use your own.

Forward validity and unique signal pull against each other by construction: the more a benchmark measures the
general factor, the better it predicts the others and the less unique signal it has. So the [map](../map/) plots
them as two axes, and neither gets most of the weight.

## Time travel

Every property except the forecasting analysis (which is already temporal) is recomputed every six months from
January 2021, using only the scores, models and benchmarks visible on that date. The as-of selector on the rankings
page shows how a benchmark looked back then. MMLU in 2022 versus today is a good one to try.

## Run-to-run noise

Binomial standard errors understate run-to-run noise from sampling temperature, prompts and agent scaffolds; on SWE-bench Verified a single run can move 2 to 6 points (Bjarnason et
al., 2026). I didn't run my own repeated evaluations, so no inflation factor is applied, and resolution on agentic
benchmarks should be read as an upper bound. If someone measures an inflation factor, the pipeline takes it from
`data/clean/noise.json`.

## Limitations {#limitations}

* **Selection.** Which models get evaluated on which benchmarks isn't random. Developers report the benchmarks they
  do well on, and evaluators favour popular models. The low-rank model assumes scores are missing at random given
  ability, which is only roughly true.
* **Mixed settings.** Even with a canonical setting per benchmark, shots, prompts, scaffolds and reasoning budgets
  vary across sources. That adds noise the binomial error model misses.
* **Few overlapping models.** Many benchmark pairs share only a handful of models. Nothing is computed below 8
  shared models, and intervals are wide just above that.
* **The frontier is small and moving.** Frontier statistics rest on far fewer models than the full population.
* **Contamination is hard to measure.** The overperformance test can't separate leakage from targeted optimization,
  and literature evidence exists for only a minority of benchmarks.
* **The weights are my choice.** The composite is one defensible weighting. That's why the components are always
  shown, rank ranges include weight uncertainty, and you can change the weights.
* **Agreement can be circular.** Judging a benchmark by how well it predicts other benchmarks rewards consensus, and
  the consensus can be wrong together, for example if they all share a contamination source. Using *later*
  benchmarks as targets helps, since they didn't exist when the predictor was measured, but it doesn't fix it.
* **Pooled versus within-family patterns.** Model families turn compute into capability at different rates, so
  correlations pooled across families can differ from those within one (Simpson's paradox). The population split
  and the release-date partial reduce this but don't eliminate it.
* **Construct validity isn't scored.** Whether a benchmark measures what its name says takes expert judgment about
  its content. Everything here is necessary for a good benchmark, and none of it is sufficient.

## References

* Akhtar, M. et al. (2026). [When AI benchmarks plateau: a systematic study of benchmark saturation](https://arxiv.org/abs/2602.16763).
* Bjarnason, B. H., Silva, A. & Monperrus, M. (2026). [On randomness in agentic evals](https://arxiv.org/abs/2602.07150).
* Dekoninck, J., Müller, M. N. & Vechev, M. (2024). [ConStat: performance-based contamination detection in large language models](https://arxiv.org/abs/2405.16281).
* Dominguez-Olmedo, R., Dorner, F. E. & Hardt, M. (2024). [Training on the test task confounds evaluation and emergence](https://arxiv.org/abs/2407.07890).
* Gema, A. P. et al. (2024). [Are we done with MMLU?](https://arxiv.org/abs/2406.04127)
* Heineman, D. et al. (2025). [Signal and noise: a framework for reducing uncertainty in language model evaluation](https://arxiv.org/abs/2508.13144).
* Ho, A. et al. (2025). [A Rosetta Stone for AI benchmarks](https://arxiv.org/abs/2512.00193).
* Kapoor, S. & Narayanan, A. (2022). [Leakage and the reproducibility crisis in ML-based science](https://arxiv.org/abs/2207.07048).
* Krakauer, D. C. (2026). [The rise and fall of G in AGI](https://arxiv.org/abs/2604.09911).
* Miller, E. (2024). [Adding error bars to evals](https://arxiv.org/abs/2411.00640).
* Owen, D. (2024). [How predictable is language model benchmark performance?](https://arxiv.org/abs/2401.04757)
* Perlitz, Y. et al. (2024). [Do these LLM benchmarks agree? Fixing benchmark evaluation with BenchBench](https://arxiv.org/abs/2407.13696).
* Qian, Q. et al. (2026). [Benchmark²: systematic evaluation of LLM benchmarks](https://arxiv.org/abs/2601.03986).
* Reuel, A. et al. (2024). [BetterBench: assessing AI benchmarks, uncovering issues, and establishing best practices](https://arxiv.org/abs/2411.12990).
* Ruan, Y., Maddison, C. J. & Hashimoto, T. (2024). [Observational scaling laws and the predictability of language model performance](https://arxiv.org/abs/2405.10938).
* Zhang, G. & Hardt, M. (2024). [Inherent trade-offs between diversity and stability in multi-task benchmarks](https://arxiv.org/abs/2405.01719).

The full annotated literature review (113 works) is in the repository at `docs/literature.md`.
