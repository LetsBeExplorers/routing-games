# Analysis plan

This plan was written before any of these experiments were run. Changes made afterward are listed in Section 11.

## 1. Experiments

| Experiment | Config | Seed | Design | Used for |
|---|---|---|---|---|
| Size and connectivity | `size_connectivity` | 10 | n = 4–12; d ∈ {1.5, 2.0}; k ∈ {3, 4}; baseline, congestion | H1, H2, H5, H6 |
| Degree 2.5 | `degree25` | 11 | n = 4–10; d = 2.5; k ∈ {3, 4}; baseline, congestion | H2 |
| Drivers | `drivers` | 20 | n = 4–8; d ∈ {1.5, 2.0}; k = 3–6; baseline, congestion | H3 |
| Road type | `road_type` | 30 | n = 4–8; d = 2.0; k = 3–6; all five road mixes | H4 |
| Cost distributions | `costs` | 40 | n = 5–10; d = 2.0; k ∈ {3, 4}; baseline, congestion; uniform, exponential, lognormal costs | H7, robustness |

Here n is the number of towns, d the target mean out-degree, and k the number of drivers. Every experiment is a full factorial over its listed factors, with 1,300 games per setting, reachable-pair trips (Section 2), and an enumeration limit of 5 × 10⁷ strategy profiles. Costs are uniform except in the cost-distribution experiment.

Each experiment uses a distinct seed, so no game appears in more than one experiment. This allows the size-and-connectivity and degree-2.5 experiments to be combined for H2, and ensures that no hypothesis is tested on the data that motivated it.

The factor ranges were chosen from two feasibility pilots (seeds 98 and 99), which measured skip rates and solve times. Pilot data are not used in any test.

## 2. Game model and sampling

Each game is generated in three stages.

(i) Network. Given n towns and a target mean out-degree d, each of the n(n − 1) ordered pairs (u, v) with u ≠ v is included as a directed edge independently with probability p = d / (n − 1).

(ii) Costs. Each edge e is assigned a type according to the road mix, and its coefficients a_e and b_e are drawn from the specified cost distribution (set to zero where the type requires it). The cost of edge e with load x is c_e(x) = a_e x + b_e.

(iii) Trips. Let R be the set of ordered pairs (s, t), s ≠ t, such that t is reachable from s. Each of the k drivers independently draws a trip uniformly from R, with replacement. If R is empty, the network is redrawn; the number of redraws is recorded.

Analysis population. The main tests are restricted to non-trivial games, in which at least one driver has two or more simple paths. Trivial games, and games exceeding the enumeration limit, are reported for each setting but excluded from the tests. Settings in which more than 5% of games exceed the limit are excluded from the tests entirely.

## 3. Outcomes and measures

For each solved game, let C(·) denote total cost, OPT the minimum total cost over all strategy profiles, and NE_max and NE_min the highest and lowest total costs among pure Nash equilibria.

- Ratio: ρ = NE_max / OPT.
- Inefficiency indicator: Y = 1 if ρ > 1 + 10⁻⁹, and Y = 0 otherwise.
- Severity: S = log(ρ − 1), defined only for ρ > 1.001, so that ratios within floating-point error of 1 do not dominate it.
- Slack: in the worst equilibrium, the smallest increase in cost any single driver would incur by deviating unilaterally. Relative slack σ is the slack divided by NE_max / k.
- Near tie: σ < 0.01.
- Equilibrium outcomes: equilibria are counted as distinct assignments of routes to trips, so profiles that differ only by exchanging drivers with the same trip are counted once.
- Structural features, computed before solving: the number of edges usable by two or more drivers (shared edges); the largest number of drivers able to use a single edge (maximum contention); the fraction of driver pairs whose usable edge sets intersect (interacting pairs); the mean of a_e / (a_e + b_e) over shared edges (shared traffic share); the standard deviation of out-degrees (degree spread); and the number of distinct trips.

## 4. Statistical analysis

### 4.1 Models and tests

Y is modeled with logistic regression, with every factor treated as categorical. For each experiment, the full model includes all main effects and all two-way interactions.

A factor (H1–H4, H7) is tested by comparing the full model with the same model after removing every term involving that factor, using a likelihood-ratio test. Because the interactions are included, the test also picks up effects that appear only at some levels of the other factors.

If the full model fails to converge, or gives non-finite estimates because some cells contain very few inefficient games, the test falls back to a model with all main effects plus the tested factor's interactions only, and this is recorded in Section 11.

### 4.2 Multiple testing

The significance level is α = 0.05, with a Holm correction within each of two families: the primary hypotheses H1–H4 and the secondary hypotheses H5–H7. Keeping the families separate means the primary results do not depend on finishing the secondary analyses.

### 4.3 Effect sizes

Each factor is summarized by a comparison between two levels chosen in advance, rather than whichever pair of levels happens to differ most.

| Hypothesis | Contrast |
|---|---|
| H1 Size | n = 4 vs n = 12 |
| H2 Connectivity | d = 1.5 vs d = 2.5 |
| H3 Drivers | k = 3 vs k = 6 |
| H4 Road type | congestion only vs half fixed-cost |
| H7 Cost distribution | uniform vs lognormal |

The effect is the difference in the proportion of inefficient games between those two levels. It is first computed within each stratum (each combination of the other factors) from the counts, with a Newcombe 95% confidence interval. The within-stratum differences are then averaged with equal weight per stratum, and the standard error of the average comes from the stratum standard errors.

Whether the effect changes across strata is checked by testing the interactions between the factor and the other factors (likelihood-ratio test, α = 0.05). This test is used to interpret the result, so it is not part of the Holm correction.

Each experiment is analyzed separately, except for the combination described under H2.

### 4.4 Decision rule

The smallest effect worth reporting is Δ = 3 percentage points. Inefficient games typically make up 5–25% of a setting, and a change smaller than 3 points is unlikely to matter in practice. As a check, each conclusion is also restated with a relative margin, an odds ratio within [0.8, 1.25].

| Conclusion | Criteria |
|---|---|
| Consistent effect | Main test significant after Holm; 95% CI of the averaged effect outside (−Δ, Δ); interaction test not significant |
| Effect depends on the other factors | Main test significant after Holm; interaction test significant. Reported stratum by stratum |
| No meaningful effect | 90% CI of the averaged effect inside (−Δ, Δ); interaction test not significant |
| Inconclusive | None of the above |

### 4.5 Power

With about 1,000 non-trivial games per setting and a base rate of 15%, the difference within a single stratum has a standard error of about 1.6 percentage points, enough to detect differences of around 4 points. Averaged over eight strata, the standard error falls to about 0.6, so averaged effects of around 2 points are detectable, and the 90% confidence interval (about ±1 point) is narrow enough to show equivalence when the true effect is near zero.

## 5. Hypotheses

H1. Size.
Null: for fixed d, k and road mix, P(Y = 1) does not depend on n.
Data: size and connectivity (n = 4–12).
Test: all terms involving n, with the decision rule of Section 4.4.
Also reported: P(Y = 1) by n with 95% CIs for each d × road mix. A linear trend in n is reported as a summary only if these curves are approximately monotone.

H2. Connectivity.
Null: for fixed n, k and road mix, P(Y = 1) does not depend on d.
Data: n = 4–10 from size and connectivity, combined with degree 2.5, giving d ∈ {1.5, 2.0, 2.5}.
Test: all terms involving d, with the decision rule.
Sensitivity: the test is repeated with the number of distinct trips as a covariate. Sparse networks produce more repeated trips, and games in which all drivers share a trip have a provably lower worst-case ratio, so this measures how much of any connectivity effect is due to trip sharing.

H3. Drivers.
Null: for fixed n, d and road mix, P(Y = 1) does not depend on k.
Data: drivers.
Test: all terms involving k, with the decision rule.

H4. Road type.
Null: for fixed n and k, P(Y = 1) does not depend on the road mix.
Data: road type.
Test: all terms involving road mix, with the decision rule.
Also reported: whether the five mixes are ordered by the share of cost that depends on load.

H5. Fragility.
Null: among inefficient games, the probability that the worst equilibrium is a near tie does not depend on severity.
Alternative: more severe inefficiency is associated with near ties.
Data: size and connectivity, games with ρ > 1.001.
Model: logistic regression of the near-tie indicator on S and all factors (main effects and two-way interactions). Conditioning on the factors excludes associations induced only by the design.
Test: likelihood-ratio test for S (1 df). Effect: the odds ratio per unit of S, and the near-tie proportion in the top decile of ρ compared with the remainder.
Sensitivity: near-tie thresholds σ < 0.001 and σ < 0.05.
Also reported: the Spearman correlation between ρ and σ.

H6. Structure.
Null: the structural features do not improve prediction of Y beyond the design factors.
Data: size and connectivity, games with at least one shared edge. (With no shared edge, no driver's cost depends on any other driver, so ρ = 1.)
Models: the full factor model, and the same model with the six structural features added.
Primary result: the difference in AUC between the two models, computed from out-of-fold predictions under 5-fold cross-validation stratified by Y with a fixed seed, and tested with DeLong's test for correlated AUCs, which gives the 95% CI and the p-value used for the Holm correction. The improvement is meaningful if it is at least 0.02 and its CI excludes 0.
Also reported: the likelihood-ratio test for the features (6 df) and each feature's odds ratio.

H7. Cost distribution.
Null: for fixed n, k and road mix, P(Y = 1) does not depend on the cost distribution.
Data: cost distributions.
Test: all terms involving the cost distribution, with the decision rule.
Also reported: the near-tie proportion under each distribution, since more dispersed costs may make ties, and therefore inefficiency, less frequent.

## 6. Secondary analyses

These are reported as estimates with confidence intervals and are not corrected for multiplicity.

- Severity: a linear model of S on the design factors, with its ANOVA table.
- Unique and optimal: the proportion of games with exactly one equilibrium outcome that is also optimal, by setting.
- Price of stability: NE_min / OPT.
- Proportions of trivial games, skipped games and repeated trips, by setting.

## 7. Robustness

- Practical threshold: H1–H7 are repeated with Y = 1 only when ρ > 1.001.
- Skipped games: H1–H4 are repeated treating every skipped game as inefficient, and then as efficient.
- Trivial games: H1–H4 are repeated with trivial games included.
- Skipped and solved games are compared on their structural features.
- Cost distributions: using the cost-distribution experiment, the size contrast (n = 5 vs n = 10) and the road-mix contrast (baseline vs congestion) are recomputed under each distribution. A result is robust if, under exponential and lognormal costs, it falls in the same decision category with the same sign as under uniform costs. Results that change are reported as dependent on the cost distribution.

## 8. Reproducibility

- Each results file is accompanied by a metadata file recording the configuration, the git commit of the code, and the start time. The runner refuses to start if the code or configurations have uncommitted changes.
- The analysis script is written and tested on a small dry run before any results are examined, and is then run unchanged. Later changes are deviations.
- No results are examined until an experiment has finished.
- An interrupted experiment is rerun in full with the same seeds, which reproduces the same games.
- The versions of Python and of the statistical packages used are recorded.
- The final version of this plan is tagged `preregistration` in the repository before the experiments are run.

## 9. Limitations

- At fixed d, larger networks also have longer trips and more paths. H1 measures the combined effect of size; the structural features are used afterward to separate its components.
- Each conclusion applies only within its experiment's ranges: H1 to k ∈ {3, 4}, H3 to n ≤ 8, H4 to d = 2.0.
- Excluding trivial games removes about 20% of games at d = 1.5 and fewer at higher degrees, so H2 compares non-trivial populations.
- The averaged effect weights the strata of each design equally, so it depends on which strata were run; the strata are listed in Section 1.
- An effect of 3–4 points confined to a single stratum may not be detected by the heterogeneity test.
- Sample sizes were set by feasibility rather than by a formal power analysis; Section 4.5 reports the resulting sensitivity.
- The pilots informed the hypotheses, in particular the possibility that connectivity matters more than size. They used separate seeds and are not used in any test.
- Results describe this random model: Erdős–Rényi-type directed networks, mostly uniform costs and the chosen road mixes.

## 10. Phases

Phase 1 (this semester): all five experiments are run and H1–H4 are analyzed. H5–H7 and the robustness checks are analyzed as time allows, in that order.

Phase 2:
- Remaining secondary analyses and robustness checks.
- Solver exploration, to reach games beyond the reach of enumeration. Candidates include exact methods (mixed-integer programming, constraint programming such as OR-Tools CP-SAT, and enumeration with pruning) and heuristic search methods that provide lower bounds on the worst equilibrium, such as local search. Exact methods must agree with enumeration on every game where both run; heuristics are evaluated by the quality of their bounds. Candidates are compared by how solve time scales with game size.
- Experiments on larger games with the selected solver, possibly using space-filling designs such as Latin hypercube sampling.
- Grid and hub-and-spoke network models.

## 11. Deviations

1. December 11, 2026. The check for whether an effect differs across strata (Section 4.3) now uses Cochran's Q test on the within-stratum differences instead of a likelihood-ratio test of interaction terms. A test run on simulated data showed that the interaction test, which works on a different scale from the effect, wrongly flagged effects that were the same in every stratum. Cochran's Q uses the same scale as the effect. The change was made before any results were examined.