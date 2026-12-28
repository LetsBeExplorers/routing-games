"""Distribution figures from the per-game results of the controlled experiments.

Mirrors the three presentation plots (drivers, road types, how bad) with the
controlled data.

Usage: python3 figures/plot_distributions.py
Input: results/{size_connectivity,degree25,drivers,road_type}.csv
Output: figures/output/
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import OUT, save, style

IN = Path("results")
TOL = 1e-9  # ratio > 1 + TOL counts as inefficient
EXPERIMENTS = ["size_connectivity", "degree25", "drivers", "road_type"]

MIX_NAMES = {
    "with_fixed": "Half fixed-cost",
    "all_types": "All four types",
    "baseline": "Baseline",
    "congestion+free": "Congestion + free",
    "congestion": "Congestion only",
}
DEGREE_COLOR = {1.5: "#9ecae1", 2.0: "#2171b5", 2.5: "#08306b"}


def load(name):
    """Solved, non-trivial games of one experiment."""
    df = pd.read_csv(IN / f"{name}.csv", low_memory=False)
    for col in ["skipped", "trivial"]:
        df[col] = df[col].astype(str) == "True"
    df = df[~df.skipped & ~df.trivial].copy()
    df["inefficient"] = df.ratio > 1 + TOL
    df["experiment"] = name
    return df


def drivers_plot(df):
    """Share of inefficient games by drivers, one line per degree, one panel per road mix."""
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.4), sharey=True)
    for ax, mix in zip(axes, ["baseline", "congestion"]):
        sub = df[df.road_mix == mix]
        table = 100 * sub.groupby(["avg_degree", "num_players"]).inefficient.mean().unstack(0)
        for degree in table.columns:
            ax.plot(table.index, table[degree], marker="o", markersize=4, linewidth=1.2,
                    color=DEGREE_COLOR[degree], label=f"degree {degree}")
        ax.set_title(MIX_NAMES[mix] + " roads")
        ax.set_xlabel("Drivers $k$")
        ax.set_xticks(table.index)
    axes[0].set_ylabel("Games with inefficient NE (%)")
    axes[0].set_ylim(bottom=0)
    axes[0].legend(loc="upper left")
    save(fig, "drivers")


def road_types_plot(df):
    """Share of inefficient games for each road mix."""
    share = 100 * df.groupby("road_mix").inefficient.mean().sort_values()
    fig, ax = plt.subplots(figsize=(3.4, 2.2))
    bars = ax.barh([MIX_NAMES[m] for m in share.index], share.values,
                   color="#2171b5", height=0.6)
    for bar, value in zip(bars, share.values):
        ax.text(value + 0.3, bar.get_y() + bar.get_height() / 2, f"{value:.1f}%",
                va="center", fontsize=8)
    ax.set_xlabel("Games with inefficient NE (%)")
    ax.set_xlim(0, share.max() * 1.2)
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    save(fig, "road_types")


def how_bad_plot(df):
    """Histogram of rho among inefficient games, against the worst-case bound."""
    rho = df.loc[df.inefficient, "ratio"]
    fig, ax = plt.subplots(figsize=(3.4, 2.4))
    ax.hist(rho, bins=np.arange(1, 2.55, 0.05), color="#2171b5", edgecolor="white",
            linewidth=0.5)
    ax.set_yscale("log")
    ax.axvline(2.5, color="0.2", linewidth=1, linestyle="--")
    ax.text(2.47, ax.get_ylim()[1] * 0.6, "bound\n2.5", ha="right", va="top", fontsize=8)
    ax.axvline(rho.max(), color="#d55e00", linewidth=1)
    ax.text(rho.max() + 0.03, ax.get_ylim()[1] * 0.6, f"largest\n{rho.max():.2f}",
            va="top", fontsize=8, color="#d55e00")
    ax.set_xlabel(r"$\rho$ (worst equilibrium / optimum)")
    ax.set_ylabel("Inefficient games (log scale)")
    ax.set_xticks([1.0, 1.5, 2.0, 2.5])
    ax.set_xlim(1, 2.55)
    ax.grid(axis="x", visible=False)
    save(fig, "how_bad")


def headline(df):
    rho = df.loc[df.inefficient, "ratio"]
    print(f"non-trivial games: {len(df):,}")
    print(f"inefficient: {100 * df.inefficient.mean():.1f}%")
    print(f"rho among inefficient: median {rho.median():.3f}, "
          f"90th {rho.quantile(0.9):.3f}, 99th {rho.quantile(0.99):.3f}, max {rho.max():.3f}")
    print(f"share of inefficient games with rho < 1.1: {100 * (rho < 1.1).mean():.1f}%")


def main():
    style()
    games = {name: load(name) for name in EXPERIMENTS}
    drivers_plot(games["drivers"])
    road_types_plot(games["road_type"])
    everything = pd.concat(games.values())  # experiments share no games (separate seeds)
    how_bad_plot(everything)
    headline(everything)
    print(f"Figures written to {OUT}/")


if __name__ == "__main__":
    main()
