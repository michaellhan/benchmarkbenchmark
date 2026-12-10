# Methodology

BenchmarkBenchmark treats each AI benchmark as a measuring instrument and asks what psychometrics and
forecasting ask of any instrument. Does it predict what we care about? Can it tell the things it measures
apart? Will it keep doing so? Does it give the same answer twice? Does it measure anything the other
instruments don't? Can the thing being measured cheat?

Every property below is computed separately for three **populations** of models, because the answers depend
on who is being measured. A benchmark that separates 1B-parameter open models well can be useless at the
frontier, and correlations computed over a wide range of ability are always higher than correlations over a
narrow one.

| Population | Members |
|---|---|
| Frontier | Models in the top tier of capability when they were released (see [Data](#data)) |
| Open-weights | Open-weights models released by model developers (no community fine-tunes or merges) |
| All models | Every developer-released model (no community fine-tunes or merges) |

Community fine-tunes and merges from the Open LLM Leaderboard are excluded from all three populations. They
were often optimized against the leaderboard itself, which makes them a poor test of the benchmarks the
leaderboard used.

## Data

**Sources.** Scores come from independent evaluators, which form the core: the Epoch AI Benchmarking Hub,
the Hugging Face Open LLM Leaderboard v1 and v2, Stanford HELM, LMArena, LiveBench, SWE-bench, LiveCodeBench,
Aider, BigCodeBench, EvalPlus, MathArena, ARC Prize, Scale SEAL, BFCL, AlpacaEval, Arena-Hard, OSWorld,
τ²-bench, Terminal-Bench and others. A separate layer of developer-reported numbers is transcribed from
technical reports and model cards, with a source URL for every number. Developer-reported numbers were
spot-checked against their sources by independent verifier agents; the sample error rates are on the
[Data](../downloads/) page. Each source's collection notes (URLs, dates, licence, exclusions) ship with the
repository.

**Entity resolution.** Model and benchmark names are matched to canonical ids through alias tables built
from all sources, then normalized rules (case, punctuation, date-stamped API snapshots, "-instruct"/"-chat"
suffixes), then a reviewed manual map. A name that cannot be matched with confidence is dropped, not guessed.

**One primary score per (model, benchmark).** When several sources report the same pair, the primary score
is taken from an independent evaluator over the developer, from the source's canonical setting over a
non-standard one (e.g. 5-shot MMLU over 0-shot), and from the most recent evaluation of the same setting.
Every alternative score is kept and used for the cross-source analyses.

**Dates.** A model's release date is its first public availability. A benchmark's release date is its first
public preprint or release. A score is treated as *visible* from its evaluation date when the source gives
one, and otherwise from the later of the model's and the benchmark's release dates. All as-of analyses hide
everything not visible at the as-of date.

**Frontier.** A model is frontier if a model registry flags it as top-tier at release, or if its general
ability score (below), fitted on independent scores only, ranks in the top 10% of models released in the 12
months before it (with at least 5 benchmarks from at least two independent evaluators, and at least 10 models
in the window). A registry
judgement, either way, overrides the score rule. Agent scaffolds and other systems built on a model are never
counted as models.

## A common scale

Benchmarks report accuracy, pass rates, Elo ratings and judge scores. For the factor model, scores are put on
an approximately linear latent scale:

$$ y = \operatorname{logit}\!\left(\frac{v - c}{1 - c}\right) \quad \text{for proportions, with chance level } c,$$

$$ y = \frac{v}{400/\ln 10} \quad \text{for Elo ratings,} $$

and other scales are standardized, after flipping lower-is-better measures (perplexity in bits per byte, word
error rate, toxicity rate) and taking \(\operatorname{asinh}\) of quantities that span orders of magnitude
(METR time horizons in minutes, Vending-Bench dollars). The chance correction matters: 25% on four-way multiple choice is no
ability at all. The logit undoes the compression near 0 and 1, the same choice made by item response theory,
by observational scaling laws and by the Epoch Capabilities Index. Latent-scale columns share one global
centre and scale, so that a benchmark run only on recent strong models is not re-centred to look average;
only columns on arbitrary scales are standardized one by one.

**Sampling error.** For a proportion \(p\) on \(n\) items the standard error is the Agresti–Coull
\( \sqrt{\tilde p(1-\tilde p)/(n+4)} \) with \( \tilde p = (pn+2)/(n+4) \), unless the source reports its own.
This is a lower bound on real error: it ignores prompt and sampling variation, which studies of evaluation
variance find to be comparable in size (see Run-to-run noise below).

## The low-rank ability model

Let \(Z\) be the models × benchmarks matrix of latent scores, mostly missing. We fit

$$ Z_{mb} \approx c_b + \mathbf u_m^\top \mathbf v_b, \qquad \min_{U,V,c} \sum_{(m,b)\ \text{observed}} (Z_{mb} - c_b - \mathbf u_m^\top \mathbf v_b)^2 + \lambda\left(\lVert U\rVert^2 + \lVert V\rVert^2 + \lVert c\rVert^2/100\right)$$

by alternating ridge least squares, with a difficulty \(c_b\) per benchmark, choosing the rank
\(k \in \{1,\dots,4\}\) and \(\lambda\) by five-fold cross-validation over observed entries. Abilities are centred
and the first axis is rotated to point along the average loading.

**General ability \(g\)** is a separate one-factor fit with every loading constrained to be non-negative. Old and
new models are scored on largely different benchmarks, and an unconstrained one-factor fit can flip its sign
inside each era block: in our data it gave MMLU a negative loading and ranked Pythia-70M above GPT-4. With the
constraint, the best models of each year come out on top (Codex and Gopher in 2021, GPT-4 in 2023, o1 in 2024).
\(g\) drives the frontier rule, zero-shot forecasts and each benchmark's *g-loading*, the correlation of its
scores with \(g\).

## Properties

### 1. Forward validity (temporal out-of-sample)

The central question is whether a benchmark predicts performance on benchmarks that did not exist when it
was made. For predictor benchmark \(B\) and every target \(T\) released at least 90 days after \(B\), we
compute Spearman's \(\rho_{BT}\) over the models scored on both (at least 8). Correlations are pooled across
targets with a DerSimonian–Laird random-effects meta-analysis on Fisher's \(z\):

$$ \hat\rho_B = \tanh\!\left(\frac{\sum_T w_T z_T}{\sum_T w_T}\right), \quad z_T = \operatorname{artanh}\rho_{BT},\quad w_T = \frac{1}{1/(n_T-3) + \hat\tau^2} .$$

The reported interval is the random-effects 95% CI. Random effects are used because targets differ for real,
not just by sampling noise.

**Release-date partialling.** Newer models are better at almost everything, so any benchmark correlates with
any later benchmark partly through time alone. The headline forward validity is therefore a *partial*
Spearman correlation: ranks of \(B\) and \(T\) are each residualized on the rank of model release date before
correlating. The raw \(\rho\) is shown alongside.

**Range restriction is kept on purpose.** A benchmark that has saturated by the time later benchmarks
appear has almost no variance among the models scored on both, so its forward validity falls. That is the
correct answer to "does it still predict?"

**Two sensitivity checks** are reported with every forward-validity estimate. Neither enters the score.

* *Pre-exposure.* Only models released before the target benchmark existed. These models cannot have been
  trained on the target or tuned for it, so the correlation cannot come from later training-data drift or
  test-task training (Dominguez-Olmedo et al., 2024).
* *Reasoning era.* Only models released on or after 12 September 2024 (o1-preview). If reasoning models
  changed which skills go together, as Krakauer (2026) suggests, pooled estimates would mix two regimes; a
  large gap between this and the pooled estimate flags a structural break.

The pooled interval treats targets as independent, but targets share models, so it is somewhat too narrow.
The origin-at-release analysis below uses a bootstrap over targets instead.

This analysis fills a gap in the literature. BenchBench (Perlitz et al., 2024) and Benchmark² (Qian et al.,
2026) measure *concurrent* agreement between benchmarks that exist side by side. Forecasting work (Ruan et
al., 2024; Owen, 2024; Ho et al., 2025) predicts held-out *models* on existing benchmarks. None asks which
benchmarks, measured before a date, best predicted how models would rank on benchmarks made after it.

### 2. Origin-at-release forecasting

The pairwise analysis asks about one predictor at a time. The forecasting analysis asks about the whole set
of benchmarks that existed at a moment. For every target \(T\):

1. Freeze time at \(T\)'s release date \(t_T\). The predictor set is every benchmark released at least 90
   days before \(t_T\).
2. Fit the low-rank model on predictor scores *visible before* \(t_T\) only. This fixes the loadings \(V\).
3. For each model scored on \(T\), estimate its ability vector by ridge projection of its predictor scores
   onto the frozen \(V\). The benchmark set is frozen, but a model's scores on old benchmarks may have been
   measured later. That is legitimate: the question is whether instruments that already existed would have
   foreseen the new one.
4. **Zero-shot:** rank models by \(g\). **Few-shot:** reveal \(K \in \{5, 10\}\) random models' scores on \(T\),
   fit \(T\)'s loadings by ridge regression on the ability vectors, and predict the remaining models.
   Few-shot accuracy is averaged over 30 random draws.
5. Accuracy is Spearman \(\rho\) between predicted and actual scores on the models not used for calibration.

Two baselines are scored on the same models. One ranks models by release date. The other ranks them by log
training compute, where known. Benchmark-based forecasts should beat both.

**Incremental forward value.** For each predictor \(B\) and target \(T\), we rerun the few-shot forecast
without \(B\). The drop in \(\rho\) is \(B\)'s marginal contribution. Contributions are averaged over all
targets that came after \(B\), with a 95% bootstrap interval from resampling targets: the unit of
generalization is "a new benchmark".

**Novelty at release.** \(1 - \rho_{\text{few-shot}}(T)\) at \(T\)'s own release date: how much of \(T\)'s
model ranking the existing benchmarks could *not* foresee. It is the temporally honest version of unique
signal.

### 3. Frontier resolution

Can the benchmark separate the models people actually compare? Take the 10 best-scoring models in the
population released in the 18 months before the as-of date. A pair is *separated* when

$$ |p_i - p_j| > 1.96\sqrt{\mathrm{SE}_i^2 + \mathrm{SE}_j^2} .$$

Frontier resolution is the share of the 45 pairs that are separated. We also report the number of
statistically distinct *tiers*, counted greedily from the top: a new tier starts at the first model that is
separated from the current tier's leader.

### 4. Headroom and saturation

Take the record-setting scores: each model whose chance-corrected score beats every earlier model's. Fit
a logistic curve to them,

$$ \operatorname{logit}\!\big(s(t)/L\big) = r\,(t - t_0), $$

where \(L = 1 - \hat e\) is the attainable ceiling given the estimated label-error rate \(\hat e\) from the
literature (e.g. MMLU-Redux for MMLU). The *saturation date* is when the fitted frontier reaches \(0.95L\).
Its 90% interval comes from a bootstrap over record points. A benchmark is **saturated** once the best score
is within 5% of \(L\), and **near saturation** when the projected date is less than a year away. The
headroom score is years to saturation, capped at 5 and divided by 5. Elo-type benchmarks are relative and
cannot saturate.

### 5. Reliability

Two estimates, in order of preference:

* **Split-half reliability** from per-item results: randomly split the items 100 times, correlate model
  scores on the halves and apply Spearman–Brown, \(\rho_{\text{SB}} = 2r/(1+r)\). We also report KR-20 and
  *item health*: the share of items every model gets right, the share no model gets right, and the share
  with point-biserial discrimination below 0.1 (items that barely tell models apart).
* **Sampling reliability**, when there are no per-item results:

$$ \rho_{\text{samp}} = 1 - \frac{\overline{\mathrm{SE}^2}}{\operatorname{Var}(p)} ,$$

the share of observed between-model variance that is not sampling noise.

**Cross-source agreement.** When several independent evaluators score the same models, we report their rank
agreement and mean absolute difference. When developers report a number that independent evaluators also
measured, we report the **developer gap**: the mean of reported minus independent score.

### 6. Unique signal

How much of what a benchmark measures can the other benchmarks not predict? For benchmark \(b\), split the
models scored on it into five folds. For each fold, hide its \(b\) scores, refit the low-rank model on
everything else, and predict them. The out-of-sample \(R^2_b\) is the predictable share. Measurement noise is
also unpredictable, so we correct for it with the noise ceiling \(\rho_b\) (the more pessimistic of the
latent-scale and raw-scale sampling reliabilities):

$$ U_b = \frac{\max(\rho_b - R^2_b,\, 0)}{\rho_b} .$$

\(U_b\) is the share of a benchmark's *reliable* variance that nothing else captures. It is left blank when
\(\rho_b < 0.5\), because the split between noise and unique signal is then not identifiable.

### 7. Contamination resistance

Three strands of evidence are reported separately and combined only for the composite.

* **Design rubric**, clearly labelled as a rubric: test items not public (0.4), regular refresh with new
  items (0.4), canary string (0.1), authors report a contamination analysis (0.1).
* **Measured inflation from the literature:** score on original items minus score on clean, rewritten or
  post-cutoff items (GSM8K vs GSM1k, LiveCodeBench release windows, clean-vs-dirty subsets in technical
  reports...). The score is \(1 - \min(\bar g / 0.10,\,1)\) for mean gap \(\bar g\).
* **Post-release overperformance, our own test.** From the unique-signal cross-validation, each model has a
  residual on \(b\): its actual score minus what all its other benchmarks predict. Compare models whose
  training cutoff is more than 6 months after \(b\)'s release (*exposed*) with models trained before \(b\)
  existed (*unexposed*). Unknown cutoffs are taken as release date minus 6 months. A positive difference
  means exposed models do better on \(b\) than their general ability explains. That is what leakage or
  benchmark-specific optimization would produce, and the test cannot tell the two apart; either way, the
  score overstates capability. Score: \(1 - \min(\max(\Delta,0)/0.5,\,1)\) for difference \(\Delta\) in SDs.
  It is weighted half in the combination, and only used when at least 20 models fall into the two groups.

### 8. External criterion

Spearman correlation with LMArena text Elo on shared models, as one external reference for what people
prefer in use. It is reported, not scored: human preference is one criterion among several, with known
biases toward style and length.

## The BB score

Artificial-Analysis-style single scores hide their assumptions, so ours are exposed:

| Component | Weight | 0–100 anchor |
|---|---|---|
| Forward validity | 25% | partial \(\hat\rho_B\), clipped to [0, 1] |
| Frontier resolution | 20% | share of separated top-10 pairs |
| Headroom | 15% | years to saturation / 5, capped |
| Reliability | 15% | split-half, else sampling reliability |
| Unique signal | 10% | \(U_b\) |
| Contamination resistance | 15% | combined evidence score |

The BB score is the weighted mean of the available components (weights renormalized), times 100. It requires
at least four components, one of which must be frontier resolution: a benchmark is ranked only if enough of the
current leading models (at least four models in that population released in the past 18 months; resolution is measured on the best ten of them) have been run on it. The score
rates a benchmark's usefulness for measuring today's models, so a benchmark the field has stopped running (ARC-Easy,
BoolQ) keeps its profile and metrics but no rank. The anchors are absolute, not
percentiles, so a score means the same thing at every as-of date and in every population.

**Rank ranges.** Each rank comes with the 90% interval of ranks over 2,000 perturbations. Weights are drawn
from a Dirichlet distribution centred on the defaults (concentration 20). Each component is jittered by its
own uncertainty: the CI width for forward validity and saturation, binomial error for resolution, and fixed
small SDs elsewhere. The weights slider on the rankings page lets readers apply their own priorities.

Forward validity and unique signal pull in opposite directions by construction: the more a benchmark
measures the general factor, the better it predicts other benchmarks and the less unique signal it has.
That is why the [map](../map/) shows them as two axes, and why neither carries most of the weight.

## Time travel

Every property except the forecasting analysis (which is temporal by construction) is recomputed every six
months from January 2021, using only scores, models and benchmarks visible at that date. The as-of selector
on the rankings page shows how a benchmark looked at the time, e.g. MMLU in 2022 versus today.

## Run-to-run noise

Standard errors assume binomial sampling over items, which understates run-to-run noise from sampling
temperature, prompts and agent scaffolds; on SWE-bench Verified a single run can move 2 to 6 points
(Bjarnason et al., 2026). We did not run our own repeated evaluations, so no inflation factor is applied, and
resolution for agentic benchmarks should be read as an upper bound. The pipeline accepts a measured inflation
factor (`data/clean/noise.json`) if one becomes available.

## Limitations {#limitations}

* **Selection.** Which models get evaluated on which benchmarks is not random. Developers report the
  benchmarks they do well on, and evaluators favour popular models. The low-rank model assumes scores are
  missing at random given ability, which is only approximately true.
* **Heterogeneous settings.** Even after choosing a canonical setting per benchmark, shots, prompts,
  scaffolds and reasoning budgets vary across sources. This adds noise that the binomial error model does
  not capture.
* **Few overlapping models.** Many benchmark pairs share only a handful of models. Nothing is computed below
  8 shared models, and intervals are wide just above that.
* **The frontier is a moving, small population.** Frontier-population statistics rest on tens of models, not
  hundreds.
* **Contamination is hard to measure.** The overperformance test cannot separate leakage from targeted
  optimization, and literature evidence exists for only a minority of benchmarks.
* **Weights are a choice.** The composite is one defensible weighting, not a fact. That is why the components
  are always shown, rank ranges include weight uncertainty, and the weights can be changed.
* **Agreement can be circular.** Judging a benchmark by how well it predicts other benchmarks rewards the
  consensus, and the consensus can be wrong together, for example if all share a contamination source.
  Using *later* benchmarks as targets reduces this, because they did not exist when the predictor was
  measured, but it does not remove it.
* **Pooled versus within-family patterns.** Model families turn compute into capability at different rates,
  so correlations pooled across families can differ from those within one family (Simpson's paradox). The
  population split and the release-date partial reduce, but do not eliminate, this.
* **Construct validity is not scored.** Whether a benchmark measures what its name claims needs expert
  judgment about content. The properties here are necessary for a good benchmark, not sufficient.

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
