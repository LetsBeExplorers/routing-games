"""Secondary analyses (docs/analysis_plan.md, Section 6). Estimates only, no tests.

Usage: python3 analysis/secondary.py
Output: results/analysis/
"""
import os
import warnings

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm

from primary import (OUT, TOL, analysis_rows, drop_high_skip_settings, read_experiments,
                     term, varying_factors)

EXPERIMENTS = ["size_connectivity", "degree25", "drivers", "road_type"]
SEVERITY_FLOOR = 1.001  # severity only for ratio > 1.001 (Section 3)


def load(name):
    df = read_experiments([name])
    design = varying_factors(df)
    kept, _ = drop_high_skip_settings(df, design)
    return df, kept, design


def shares(df, design):
    """Trivial and skipped games per setting (all generated games)."""
    return df.groupby(design).agg(games=("seed", "size"),
                                  trivial=("trivial", "mean"),
                                  skipped=("skipped", "mean")).reset_index()


def per_game(rows):
    """Add the per-game quantities used below."""
    rows = rows.copy()
    rows["ratio"] = rows.ratio.astype(float)
    rows["unique_optimal"] = (rows.num_ne_outcomes.astype(float) == 1) & (rows.ratio <= 1 + TOL)
    rows["pos"] = rows.best_ne_cost.astype(float) / rows.opt_cost.astype(float)
    rows.loc[rows.opt_cost.astype(float) <= TOL, "pos"] = 1.0
    return rows


def summary(rows, by):
    """Per-setting estimates (Section 6)."""
    bad = rows[rows.Y == 1]
    g = rows.groupby(by)
    out = pd.DataFrame({
        "games": g.size(),
        "share_inefficient": g.Y.mean(),
        "share_unique_optimal": g.unique_optimal.mean(),
        "mean_price_of_stability": g.pos.mean(),
    })
    sev = bad.groupby(by).ratio
    out["median_ratio_if_inefficient"] = sev.median()
    out["p90_ratio_if_inefficient"] = sev.quantile(0.9)
    out["max_ratio"] = sev.max()
    return out.reset_index()


def overall(rows):
    """One line per experiment."""
    bad = rows[rows.Y == 1].ratio
    return {"games": len(rows), "share_inefficient": rows.Y.mean(),
            "share_unique_optimal": rows.unique_optimal.mean(),
            "mean_price_of_stability": rows.pos.mean(),
            "median_ratio_if_inefficient": bad.median(),
            "p90_ratio_if_inefficient": bad.quantile(0.9),
            "p99_ratio_if_inefficient": bad.quantile(0.99),
            "max_ratio": bad.max()}


def severity_anova(rows, design):
    """Linear model of log(ratio - 1) for ratio > 1.001, with its ANOVA table."""
    sev = rows[rows.ratio > SEVERITY_FLOOR].copy()
    sev["S"] = np.log(sev.ratio - 1)
    mains = " + ".join(term(f) for f in design)
    pairs = " + ".join(f"{term(a)}:{term(b)}" for i, a in enumerate(design) for b in design[i + 1:])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = smf.ols("S ~ " + " + ".join(x for x in [mains, pairs] if x), sev).fit()
        table = anova_lm(model, typ=2)
    table["share_of_variance"] = table.sum_sq / table.sum_sq.sum()
    return table.reset_index().rename(columns={"index": "term"}), len(sev)


def main():
    os.makedirs(OUT, exist_ok=True)
    lines = []
    for name in EXPERIMENTS:
        df, kept, design = load(name)
        rows = per_game(analysis_rows(kept))

        shares(df, design).to_csv(os.path.join(OUT, f"secondary_{name}_shares.csv"), index=False)
        summary(rows, design).to_csv(os.path.join(OUT, f"secondary_{name}_settings.csv"), index=False)
        table, n_sev = severity_anova(rows, design)
        table.to_csv(os.path.join(OUT, f"secondary_{name}_severity_anova.csv"), index=False)

        lines.append({"experiment": name, **overall(rows),
                      "trivial_share": df.trivial.mean(), "skipped_share": df.skipped.mean(),
                      "severity_games": n_sev})

    s = pd.DataFrame(lines)
    s.to_csv(os.path.join(OUT, "secondary_summary.csv"), index=False)
    with pd.option_context("display.width", 220, "display.float_format", "{:.4f}".format):
        print(s.to_string(index=False))


if __name__ == "__main__":
    main()