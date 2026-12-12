"""Primary analysis for H1-H4 (docs/analysis_plan.md, plus deviation 1).

Usage: python3 analysis/primary.py
Output: results/analysis/
"""
import json
import os
import platform
import warnings
from itertools import combinations

import numpy as np
import pandas as pd
import scipy
import statsmodels
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.contingency_tables import StratifiedTable
from statsmodels.stats.multitest import multipletests

DELTA = 0.03          # smallest effect of interest (Section 4.4)
OR_MARGIN = (0.8, 1.25)
TOL = 1e-9            # ratio > 1 + TOL counts as inefficient
SKIP_LIMIT = 0.05     # settings with more skips are left out (Section 2)
ALPHA = 0.05
RESULTS = "results"
OUT = os.path.join(RESULTS, "analysis")

# every factor that can appear in a design
FACTORS = ["num_nodes", "avg_degree", "num_players", "road_mix", "costs"]

# H1-H4: data, tested factor, and the contrast fixed in advance (Section 4.3)
HYPOTHESES = [
    {"id": "H1", "name": "Size", "files": ["size_connectivity"],
     "factor": "num_nodes", "contrast": (4, 12)},
    {"id": "H2", "name": "Connectivity", "files": ["size_connectivity", "degree25"],
     "factor": "avg_degree", "contrast": (1.5, 2.5), "max_towns": 10},
    {"id": "H3", "name": "Drivers", "files": ["drivers"],
     "factor": "num_players", "contrast": (3, 6)},
    {"id": "H4", "name": "Road type", "files": ["road_type"],
     "factor": "road_mix", "contrast": ("with_fixed", "congestion")},
]


def read_experiments(files, max_towns=None):
    """Read and combine experiment CSVs; turn True/False columns into booleans."""
    df = pd.concat([pd.read_csv(os.path.join(RESULTS, f + ".csv"), low_memory=False)
                    for f in files], ignore_index=True)
    if max_towns is not None:
        df = df[df.num_nodes <= max_towns]
    df["skipped"] = df.skipped.astype(str) == "True"
    df["trivial"] = df.trivial.astype(str) == "True"
    return df


def varying_factors(df):
    """The factors that take more than one value in this design."""
    return [f for f in FACTORS if f in df and df[f].nunique() > 1]


def drop_high_skip_settings(df, design):
    """Leave out whole settings with more than SKIP_LIMIT skipped games (Section 2)."""
    skip_share = df.groupby(design).skipped.transform("mean")
    excluded = df.loc[skip_share > SKIP_LIMIT, design].drop_duplicates()
    return df[skip_share <= SKIP_LIMIT], excluded


def analysis_rows(df):
    """Solved, non-trivial games, with Y = 1 for an inefficient equilibrium."""
    df = df[~df.skipped & ~df.trivial].copy()
    df["Y"] = (df.ratio.astype(float) > 1 + TOL).astype(int)
    return df


def load(files, max_towns=None):
    """Everything the main tests need from one hypothesis's data."""
    df = read_experiments(files, max_towns)
    design = varying_factors(df)
    df, excluded = drop_high_skip_settings(df, design)
    return analysis_rows(df), design, excluded


def term(f):
    return f"C({f})"


def formula(factors, extra=""):
    """Main effects and all two-way interactions of the given factors."""
    mains = " + ".join(term(f) for f in factors)
    pairs = " + ".join(f"{term(a)}:{term(b)}" for a, b in combinations(factors, 2))
    return "Y ~ " + " + ".join(x for x in [mains, pairs, extra] if x)


def fit(f, df):
    """Fit a logistic model; report whether the fit can be trusted."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # convergence is checked below instead
            m = smf.logit(f, df).fit(disp=0, maxiter=200)
        ok = bool(m.mle_retvals.get("converged", False)) and np.all(np.isfinite(m.params))
        return m, ok
    except Exception:
        return None, False


def lr_test(full, reduced):
    stat = 2 * (full.llf - reduced.llf)
    df_diff = full.df_model - reduced.df_model
    return stat, int(df_diff), stats.chi2.sf(stat, df_diff)


def model_tests(df, factor, design):
    """Main test: does the factor matter at all (all terms involving it)."""
    others = [f for f in design if f != factor]
    full, ok = fit(formula(design), df)
    no_factor, ok2 = fit(formula(others), df)
    fallback = not (ok and ok2)

    if fallback:
        # Section 4.1: main effects plus the tested factor's interactions only
        mains = " + ".join(term(f) for f in design)
        inter = " + ".join(f"{term(factor)}:{term(o)}" for o in others)
        full, _ = fit(f"Y ~ {mains}" + (f" + {inter}" if inter else ""), df)
        no_factor, _ = fit("Y ~ " + (" + ".join(term(o) for o in others) or "1"), df)

    return lr_test(full, no_factor), fallback


def wilson(x, n, z):
    p = x / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half


def newcombe(x1, n1, x2, n2, conf=0.95):
    """CI for p2 - p1 (Newcombe's hybrid score method)."""
    z = stats.norm.ppf(1 - (1 - conf) / 2)
    p1, p2 = x1 / n1, x2 / n2
    l1, u1 = wilson(x1, n1, z)
    l2, u2 = wilson(x2, n2, z)
    d = p2 - p1
    return d - np.sqrt((p2 - l2) ** 2 + (u1 - p1) ** 2), d + np.sqrt((u2 - p2) ** 2 + (p1 - l1) ** 2)


def strata_effects(df, factor, design, contrast):
    """Contrast within each stratum, straight from the counts."""
    a, b = contrast
    others = [f for f in design if f != factor]
    rows, tables = [], []
    groups = df.groupby(others) if others else [((), df)]
    for key, g in groups:
        ga, gb = g[g[factor] == a], g[g[factor] == b]
        if len(ga) == 0 or len(gb) == 0:
            continue
        xa, na, xb, nb = ga.Y.sum(), len(ga), gb.Y.sum(), len(gb)
        pa, pb = xa / na, xb / nb
        lo, hi = newcombe(xa, na, xb, nb)
        levels = key if isinstance(key, tuple) else (key,)
        rows.append({**dict(zip(others, levels)), "n_a": na, "p_a": pa, "n_b": nb, "p_b": pb,
                     "effect": pb - pa, "ci95_lo": lo, "ci95_hi": hi,
                     "se": np.sqrt(pa * (1 - pa) / na + pb * (1 - pb) / nb)})
        tables.append(np.array([[xb, nb - xb], [xa, na - xa]]))
    return pd.DataFrame(rows), tables


def cochran_q(strata):
    """Do the within-stratum effects differ more than chance allows? (same scale as the effect)"""
    if len(strata) < 2:
        return 0.0, 0, 1.0
    w = 1 / np.maximum(strata.se ** 2, 1e-12)
    pooled = (w * strata.effect).sum() / w.sum()
    q = (w * (strata.effect - pooled) ** 2).sum()
    df_q = len(strata) - 1
    return q, df_q, stats.chi2.sf(q, df_q)


def normal_ci(est, se, conf):
    z = stats.norm.ppf(1 - (1 - conf) / 2)
    return est - z * se, est + z * se


def averaged(strata):
    """Equal-weight mean of the within-stratum effects (Section 4.3)."""
    est = strata.effect.mean()
    se = np.sqrt((strata.se ** 2).sum()) / len(strata)
    return est, se, normal_ci(est, se, 0.95), normal_ci(est, se, 0.90)


def decide(sig, het_sig, ci95, ci90, delta):
    """Section 4.4 decision rule."""
    beyond = ci95[0] > delta or ci95[1] < -delta
    within = ci90[0] > -delta and ci90[1] < delta
    if sig and het_sig:
        return "Effect depends on the other factors"
    if sig and beyond and not het_sig:
        return "Consistent effect"
    if within and not het_sig:
        return "No meaningful effect"
    return "Inconclusive"


def relative_check(tables):
    """Mantel-Haenszel odds ratio across strata, against the relative margin."""
    # add 0.5 only to tables with an empty cell, so the others are left unbiased
    st = StratifiedTable([t + 0.5 if (t == 0).any() else t.astype(float) for t in tables])
    lo95, hi95 = st.oddsratio_pooled_confint(alpha=0.05)
    lo90, hi90 = st.oddsratio_pooled_confint(alpha=0.10)
    lo, hi = OR_MARGIN
    if lo90 > lo and hi90 < hi:
        verdict = "within margin"
    elif lo95 > hi or hi95 < lo:
        verdict = "beyond margin"
    else:
        verdict = "inconclusive"
    return st.oddsratio_pooled, (lo95, hi95), verdict


def analyze(h):
    """Run one hypothesis: main test, strata, averaged effect, agreement, relative check."""
    df, design, excluded = load(h["files"], h.get("max_towns"))
    factor = h["factor"]
    (lr, lr_df, p), fallback = model_tests(df, factor, design)
    strata, tables = strata_effects(df, factor, design, h["contrast"])
    het, het_df, het_p = cochran_q(strata)
    est, se, ci95, ci90 = averaged(strata)
    orr, or_ci, or_verdict = relative_check(tables)

    strata.insert(0, "hypothesis", h["id"])
    summary = {"hypothesis": h["id"], "name": h["name"],
               "contrast": f"{h['contrast'][1]} vs {h['contrast'][0]}",
               "games": len(df), "lr_stat": lr, "lr_df": lr_df, "p": p,
               "het_stat": het, "het_df": het_df, "het_p": het_p,
               "avg_effect": est, "avg_se": se,
               "ci95_lo": ci95[0], "ci95_hi": ci95[1], "ci90_lo": ci90[0], "ci90_hi": ci90[1],
               "mh_odds_ratio": orr, "mh_ci95_lo": or_ci[0], "mh_ci95_hi": or_ci[1],
               "relative_check": or_verdict, "fallback_model": fallback,
               "settings_excluded_for_skips": len(excluded)}
    details = {"design": design, "excluded_settings": excluded.to_dict("records")}
    return summary, strata, details


def add_conclusions(s):
    """Holm correction across H1-H4, then the Section 4.4 decision for each."""
    s["p_holm"] = multipletests(s.p, method="holm")[1]
    s["conclusion"] = [decide(r.p_holm < ALPHA, r.het_p < ALPHA,
                              (r.ci95_lo, r.ci95_hi), (r.ci90_lo, r.ci90_hi), DELTA)
                       for r in s.itertuples()]
    return s


def versions():
    return {"python": platform.python_version(), "pandas": pd.__version__,
            "numpy": np.__version__, "scipy": scipy.__version__,
            "statsmodels": statsmodels.__version__}


def write_outputs(s, strata, details):
    os.makedirs(OUT, exist_ok=True)
    s.to_csv(os.path.join(OUT, "primary_summary.csv"), index=False)
    strata.to_csv(os.path.join(OUT, "primary_strata.csv"), index=False)
    with open(os.path.join(OUT, "primary_results.json"), "w") as f:
        json.dump({"summary": s.to_dict("records"), "details": details, "versions": versions()},
                  f, indent=2, default=str)


def print_summary(s):
    cols = ["hypothesis", "name", "contrast", "avg_effect", "ci95_lo", "ci95_hi",
            "p_holm", "het_p", "conclusion", "relative_check", "fallback_model"]
    with pd.option_context("display.width", 200, "display.float_format", "{:.4f}".format):
        print(s[cols].to_string(index=False))


def main():
    results = [analyze(h) for h in HYPOTHESES]
    s = add_conclusions(pd.DataFrame([r[0] for r in results]))
    strata = pd.concat([r[1] for r in results])
    details = {h["id"]: r[2] for h, r in zip(HYPOTHESES, results)}
    write_outputs(s, strata, details)
    print_summary(s)


if __name__ == "__main__":
    main()