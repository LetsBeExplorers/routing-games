"""Figures for the final report, built from the analysis outputs.

Usage: python3 figures/report_figures.py
Input: results/analysis/ (run analysis/primary.py and analysis/secondary.py first)
Output: figures/report/
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

IN = Path("results/analysis")
OUT = Path("figures/report")
DELTA = 3.0  # equivalence margin, percentage points

MIX_COLOR = {"baseline": "#0072B2", "congestion": "#D55E00"}
DRIVER_STYLE = {3: ("o", "-"), 4: ("s", "--")}
DEGREE_STYLE = {1.5: ("o", "-"), 2.0: ("s", "--")}
DRIVER_SHADES = {3: "#9ecae1", 4: "#6baed6", 5: "#2171b5", 6: "#08306b"}


def style():
    plt.rcParams.update({
        "font.family": "serif",
        "font.size": 9,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": "0.9",
        "grid.linewidth": 0.6,
        "legend.frameon": False,
        "savefig.bbox": "tight",
    })


def wilson(share, n, z=1.96):
    """Wilson 95% interval for a proportion, returned in percent."""
    centre = (share + z**2 / (2 * n)) / (1 + z**2 / n)
    half = z * np.sqrt(share * (1 - share) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return 100 * (centre - half), 100 * (centre + half)


def with_ci(df):
    """Add percent share and its Wilson interval to a settings table."""
    df = df.copy()
    df["pct"] = 100 * df.share_inefficient
    df["lo"], df["hi"] = wilson(df.share_inefficient, df.games)
    return df


def errorline(ax, x, y, lo, hi, color, marker, line, label):
    ax.errorbar(x, y, yerr=[y - lo, hi - y], color=color, marker=marker,
                linestyle=line, linewidth=1.2, markersize=4, capsize=2,
                elinewidth=0.8, label=label)


def below_legend(fig, ax, ncol):
    """One shared legend under the panels."""
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, -0.06),
               ncol=ncol, fontsize=7)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.pdf")
    fig.savefig(OUT / f"{name}.png", dpi=200)
    plt.close(fig)


def size_curve():
    """H1: share of games with an inefficient equilibrium by network size."""
    df = with_ci(pd.read_csv(IN / "secondary_size_connectivity_settings.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.6), sharey=True)
    for ax, (degree, panel) in zip(axes, df.groupby("avg_degree")):
        for i, ((k, mix), g) in enumerate(panel.groupby(["num_players", "road_mix"])):
            marker, line = DRIVER_STYLE[k]
            x = g.num_nodes + (i - 1.5) * 0.08
            errorline(ax, x, g.pct, g.lo, g.hi, MIX_COLOR[mix], marker, line,
                      f"{mix}, {k} drivers")
        ax.set_title(f"average degree {degree}")
        ax.set_xlabel("towns $n$")
        ax.set_xticks(range(4, 13))
    axes[0].set_ylabel("games with inefficient NE (%)")
    axes[0].set_ylim(bottom=0)
    below_legend(fig, axes[0], ncol=4)
    save(fig, "h1_size")


def effect_panel(ax, df, group_cols, styler, title):
    """Within-stratum risk differences with 95% CIs, by network size."""
    groups = list(df.groupby(group_cols))
    for i, (key, g) in enumerate(groups):
        color, marker, line, label = styler(key)
        x = g.num_nodes + (i - (len(groups) - 1) / 2) * 0.08
        errorline(ax, x, 100 * g.effect, 100 * g.ci95_lo, 100 * g.ci95_hi,
                  color, marker, line, label)
    ax.axhspan(-DELTA, DELTA, color="0.93", zorder=0)
    ax.axhline(0, color="0.4", linewidth=0.8)
    ax.set_title(title, fontsize=9)
    ax.set_xlabel("towns $n$")
    ax.set_xticks(sorted(df.num_nodes.unique()))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), fontsize=6.5)


def by_players_mix(key):
    k, mix = key
    marker, line = DRIVER_STYLE[int(k)]
    return MIX_COLOR[mix], marker, line, f"{mix}, {int(k)} drivers"


def by_degree_mix(key):
    degree, mix = key
    marker, line = DEGREE_STYLE[degree]
    return MIX_COLOR[mix], marker, line, f"{mix}, degree {degree}"


def by_players(key):
    k = int(key[0]) if isinstance(key, tuple) else int(key)
    return DRIVER_SHADES[k], "o", "-", f"{k} drivers"


def effects():
    """H2-H4: effect of each factor within every stratum."""
    strata = pd.read_csv(IN / "primary_strata.csv")
    fig, axes = plt.subplots(1, 3, figsize=(6.5, 2.8), sharey=True,
                             gridspec_kw={"wspace": 0.12})
    effect_panel(axes[0], strata[strata.hypothesis == "H2"],
                 ["num_players", "road_mix"], by_players_mix,
                 "(a) degree 2.5 vs 1.5")
    effect_panel(axes[1], strata[strata.hypothesis == "H3"],
                 ["avg_degree", "road_mix"], by_degree_mix,
                 "(b) 6 vs 3 drivers")
    effect_panel(axes[2], strata[strata.hypothesis == "H4"],
                 ["num_players"], by_players,
                 "(c) congestion vs with fixed")
    axes[0].set_ylabel("difference in games with\ninefficient NE (points)")
    save(fig, "h2_h4_effects")


def frequency_severity():
    """How often vs how badly, as the number of drivers grows."""
    df = pd.read_csv(IN / "secondary_drivers_settings.csv")
    df["count"] = df.share_inefficient * df.games
    df["excess"] = 100 * (df.median_ratio_if_inefficient - 1)
    # Pool over network size (no size effect, H1).
    pooled = df.groupby(["avg_degree", "road_mix", "num_players"]).agg(
        count=("count", "sum"), games=("games", "sum"), excess=("excess", "mean"))
    pooled = pooled.reset_index()
    pooled["share_inefficient"] = pooled["count"] / pooled.games
    pooled = with_ci(pooled)
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.6),
                             gridspec_kw={"wspace": 0.35})
    for (degree, mix), g in pooled.groupby(["avg_degree", "road_mix"]):
        color, marker, line, label = by_degree_mix((degree, mix))
        errorline(axes[0], g.num_players, g.pct, g.lo, g.hi, color, marker, line, label)
        axes[1].plot(g.num_players, g.excess, color=color, marker=marker,
                     linestyle=line, linewidth=1.2, markersize=4, label=label)
    axes[0].set_ylabel("games with inefficient NE (%)")
    axes[1].set_ylabel("median excess cost of\nworst NE (%)")
    for ax in axes:
        ax.set_xlabel("drivers $k$")
        ax.set_xticks([3, 4, 5, 6])
        ax.set_ylim(bottom=0)
    below_legend(fig, axes[0], ncol=4)
    save(fig, "frequency_severity")


def main():
    style()
    size_curve()
    effects()
    frequency_severity()
    print(f"Figures written to {OUT}/")


if __name__ == "__main__":
    main()
