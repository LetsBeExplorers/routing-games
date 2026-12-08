# Analysis plan

This plan was written before any of these experiments were run. Changes made afterward are listed at the end.

## 1. Data

| Experiment | Config | Seed | Used for |
|---|---|---|---|
| Size and connectivity | `size_connectivity`: towns 4–12, degree 1.5/2.0, drivers 3–4, baseline/congestion | 10 | H1, H2, H5, H6 |
| Degree 2.5 | `degree25`: towns 4–10, degree 2.5, drivers 3–4, baseline/congestion | 11 | H2 |
| Drivers | `drivers`: towns 4–8, degree 1.5/2.0, drivers 3–6, baseline/congestion | 20 | H3 |
| Road type | `road_type`: towns 5–8, degree 2.0, drivers 3–5, all five mixes | 30 | H4 |
| Cost distributions | `costs`: towns 5–10, degree 2.0, drivers 3–4, baseline/congestion, costs uniform/exponential/lognormal | 40 | H7, robustness |

Every experiment uses reachable trips, 1,300 games per setting, and a limit of 50 million route combinations per game. All use uniform costs except the cost-distribution experiment. Each experiment has its own seed, so no two experiments share a game. That's why the size and degree-2.5 experiments can be combined for H2, and it means no hypothesis is tested on the data that gave me the idea for it.

I chose these ranges from two pilot runs (seeds 98 and 99) that measured how big games could get before too many had to be skipped. The pilot data isn't used in any test.

## 2. Population

Random directed networks in which each road exists independently, at a fixed average out-degree d (so p = d / (towns − 1)). Road types and costs are drawn from the configured mix and distribution. Each driver's trip is drawn uniformly, with replacement, from start–destination pairs that are connected.

**The main tests use non-trivial games only** (at least one driver has more than one route). Trivial and skipped games are counted and reported per setting.

**Settings with more than 5% skipped games** are reported but left out of the main tests (the pilots suggest none will reach this).

## 3. Outcomes and measures

- **Y** = 1 if ratio (worst equilibrium / best plan) > 1 + 10⁻⁹, else 0.
- **Severity** = log(ratio − 1), computed only for ratio > 1.001, so that tiny ratios from floating-point noise do not distort it.
- **Relative slack** = worst-equilibrium slack ÷ (worst-equilibrium cost ÷ drivers).
- **Near tie** = relative slack < 0.01.
- **Structural features** (computed before solving): shared roads, max contention, interacting pairs, shared traffic share, degree spread, distinct trips.

## 4. Common rules

**Models.** Logistic regression for Y, with every setting as a category (no assumed shape). The **full model** for an experiment has all main effects and all two-way interactions of its settings.

**Main test for a factor** (H1–H4 and H7): a likelihood-ratio test comparing the full model with the same model after removing **every term involving that factor**, its main effect and all its interactions. This asks whether the factor matters in any way, including only at some levels of the others.

If the full model fails to converge, or gives non-finite estimates because bad equilibria are too rare in some cells, the test falls back to a model with all main effects plus the interactions of the tested factor only. Any fallback is recorded under Deviations.

**Multiple testing.** Significance level 0.05. The hypotheses form two families, each with its own Holm correction:
- **Primary: H1–H4** (size, connectivity, drivers, road type). These are the core questions.
- **Secondary: H5–H7** (fragility, structure, cost distribution).

Separate families let the primary results be finalized without waiting for the secondary analyses.

**Effect sizes.** Each factor's effect is a **named comparison of its extreme levels**, fixed in advance (choosing the largest observed difference would favor the noisiest pair):

| Hypothesis | Comparison |
|---|---|
| H1 Size | 4 towns vs 12 towns |
| H2 Connectivity | degree 1.5 vs 2.5 |
| H3 Drivers | 3 drivers vs 6 drivers |
| H4 Road type | congestion only vs half fixed-cost (most vs least traffic-dependent) |
| H7 Cost distribution | uniform vs lognormal |

The effect is the difference in the share of bad equilibria between the two levels. It is reported two ways:

1. **Within each stratum** (each combination of the other settings, at least each degree × road mix), computed **directly from the counts**: the difference of two proportions with a Newcombe 95% CI. This needs no model, so it cannot fail when bad equilibria are rare.
2. **Averaged over the design's settings, equally weighted.** This average depends on the chosen grid, so it is a summary, not the primary result.

Results are never pooled across experiments, except as stated for H2.

**Smallest effect of interest: Δ = 3 percentage points.** Rationale: in these models the chance of a bad equilibrium is typically 5–25%, and a change of 3 points is about the smallest a reader would treat as practically different. As a check, every conclusion is also stated with a relative margin, odds ratios between 0.8 and 1.25.

**Decision rule for H1–H4 and H7:**

| Result | Conclusion |
|---|---|
| Holm-adjusted test significant **and** in every stratum the effect's 95% CI lies above Δ | Meaningful effect, consistent across strata |
| Holm-adjusted test significant, but the effect exceeds Δ in some strata only | Meaningful effect **that depends on** the other settings, described stratum by stratum |
| In every stratum the effect's 90% CI lies within (−Δ, Δ) (equivalence test) | **No meaningful effect** |
| Anything else | Inconclusive at this sample size |

The equivalence row is what allows a conclusion like "size does not matter" instead of only failing to reject.

**Power.** With about 1,000 non-trivial games per setting, a difference between two levels within one stratum has a standard error of roughly 1.5 points at a base rate of 15%, so within-stratum differences of about 4 points are reliably detected, and pooled differences of about 1.5–2 points. Strata are therefore read together, through the omnibus test and the consistency requirement, rather than each on its own.

## 5. Hypotheses

**H1. Size.**
Null: at fixed degree, drivers and road mix, the chance of a bad equilibrium is the same at every number of towns.
Alternative: it differs for at least one size, at some combination of the other settings.
- Data: size and connectivity experiment (towns 4–12, degree 1.5 and 2.0, drivers 3–4).
- Test: all terms involving towns (section 4), then the decision rule.
- Also reported: predicted probability by size with 95% CIs, for each degree × road mix. A straight-line trend in towns is reported as a summary only if those curves look steady.

**H2. Connectivity.**
Null: at fixed size, drivers and road mix, the chance is the same at degree 1.5, 2.0 and 2.5.
- Data: towns 4–10 from the size and connectivity experiment **combined with** the degree 2.5 experiment, giving three degrees over a common range of sizes.
- Test: all terms involving degree, then the decision rule.
- Sensitivity: add distinct trips as a control. Sparse maps produce more shared trips, and shared-trip games have provably lower worst cases, so this checks how much of any connectivity effect is really trip sharing.

**H3. Drivers.**
Null: at fixed size, degree and road mix, the chance is the same for 3, 4, 5 and 6 drivers.
- Data: drivers experiment.
- Test: all terms involving drivers, then the decision rule.

**H4. Road type.**
Null: at fixed size and drivers, the chance is the same for all five road mixes.
- Data: road type experiment.
- Test: all terms involving road mix, then the decision rule.
- Secondary: whether the mixes order by the share of cost that depends on traffic.

**H5. Fragility.**
Null: among games with a bad equilibrium, the chance that the worst equilibrium is a near tie does not depend on how bad it is.
Alternative: worse ratios are more often near ties.
- Data: size and connectivity experiment, games with ratio > 1.001.
- Model: near tie ~ severity + all settings (main effects and two-way interactions), logistic. Including the settings rules out a correlation driven only by the settings.
- Test: likelihood ratio for severity (1 df). Effect: the odds ratio for a near tie per unit of severity, and the near-tie share in the top 10% of ratios compared with the rest.
- Sensitivity: near-tie cutoffs of 0.001 and 0.05.
- Also reported: the raw Spearman correlation between ratio and relative slack.

**H6. Structure.**
Null: structural features do not improve prediction of bad equilibria beyond the settings.
- Data: size and connectivity experiment, games with at least one shared road. (With no shared road, no driver can affect another, so the ratio is provably 1.)
- Models: the full settings model compared with the same model plus the structural features (shared roads, max contention, interacting pairs, shared traffic share, degree spread, distinct trips).
- **Main result: the gain in AUC**, using out-of-fold predictions from stratified 5-fold cross-validation (folds stratified by Y, fixed random seed). The gain is tested with DeLong's test for two correlated AUCs, which gives its 95% CI and the p-value used in the Holm correction. Meaningful if the gain is at least 0.02 and its CI excludes 0.
- Secondary: likelihood-ratio test of the features (6 df), and each feature's odds ratio.

**H7. Cost distribution.**
Null: at fixed size, drivers and road mix, the chance of a bad equilibrium is the same under uniform, exponential and lognormal costs.
- Data: cost distributions experiment.
- Test: all terms involving the cost distribution, then the decision rule.
- Also reported: the near-tie share under each distribution, since more spread-out costs may make near ties, and so bad equilibria, rarer.

## 6. Secondary analyses (estimates only, no correction)

- Severity: linear model of severity (ratio > 1.001) on the same factors, with its ANOVA table.
- Unique and optimal: share of games with exactly one equilibrium outcome that is also optimal, per setting.
- Price of stability: best equilibrium ÷ best plan.
- Trivial share, skip share and distinct-trip share, per setting.

## 7. Robustness (exploratory)

- **Practical cutoff:** repeat H1–H6 with Y = 1 only when ratio > 1.001.
- **Skipped games:** count them all as bad, then all as good. Do any H1–H6 conclusions change?
- **Trivial games included:** do any H1–H6 conclusions change?
- **Skipped versus solved games** compared on their structural features.
- **Cost distributions:** using the cost distributions experiment, the size (5 vs 10 towns) and road mix (baseline vs congestion) effects are recomputed under each distribution. They count as robust if, under exponential and lognormal costs, each lands in the same decision category and points in the same direction as under uniform costs. A result that changes is reported as depending on the cost assumption.

## 8. Reproducibility

- Each results file is written with a metadata file next to it: the full config, the git commit of the code that produced it, and the date and time. The runner refuses to start if the code or configs have uncommitted changes.
- **No peeking:** no results are opened until the whole experiment has finished and the analysis script is frozen.
- **Crashes:** if a run is interrupted, the whole experiment is rerun from the start with the same seeds, which reproduces the same games.
- The versions of Python and of the statistics packages used for the analysis are recorded with the results.
- The analysis script is written and tested on a small dry run **before** any main results are opened, then run unchanged on the real data. Any change after that is a deviation.
- Code, configs, this plan and the results are kept in the project repository.

## 9. Caveats, stated in advance

- "Size" includes everything that comes with more towns at fixed degree, such as longer trips and more routes. The structural features are used to separate these afterward.
- H1's conclusions apply to 3–4 drivers; H3's to towns 4–8; H4's to degree 2.0.
- Excluding trivial games removes more games at degree 1.5 (about 20%) than at higher degrees, so H2 compares non-trivial populations.
- Averages over settings depend on the chosen grid; conclusions rest on the within-stratum results.
- The sample size was set by feasibility, not by a power analysis. The power statement above is reported instead.
- The pilots shaped the hypotheses, especially that connectivity may matter more than size. They used different seeds and are not used in any test.
- The results describe this random model: random maps, mostly uniform costs and the chosen road mixes. Grid-shaped and hub networks are future work.

## 10. Phases

**Phase 1 (this semester):** all five experiments are run. H1–H4 are analyzed. H5–H7 and the robustness checks are analyzed if time allows, in that order.

**Phase 2 (after):**
- Any remaining secondary analyses and robustness checks.
- **Solver exploration**, to reach games too large for brute force. Candidates:
  - exact methods: mixed-integer programming, constraint programming (e.g. OR-Tools CP-SAT), and brute force with pruning;
  - search methods that find bad equilibria without guaranteeing the worst, such as local search, useful as lower bounds.

  Every candidate is checked against brute-force results on games where both run: exact methods must match every game, and search methods are scored on how close they get. Candidates are compared on how solve time grows with game size.
- Experiments on larger games with the chosen solver, possibly using space-filling designs (e.g. Latin hypercube sampling) instead of grids.
- Grid-shaped and hub networks.

## 11. Deviations

None yet. Any change to this plan after data collection will be listed here with its reason.