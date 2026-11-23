"""
Make the result plots for the presentation from the experiment CSVs.

Reads:  results/experiment_a.csv, results/experiment_b.csv, results/experiment_c.csv
Writes: figures/size_and_drivers.png, figures/road_types.png, figures/how_bad.png
Prints: headline numbers for the slides
"""
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# UCCS colors
GOLD = "#cfb87c"
DARK_GOLD = "#9c8441"
GRAY = "#6b6b6b"
INK = "#111111"
plt.rcParams.update({
    "font.family": "Liberation Sans",
    "font.size": 19,
    "axes.edgecolor": INK,
    "axes.labelcolor": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
})
TOL = 1e-9  # ratio > 1 + TOL counts as inefficient


def load(path):
    """Read a results CSV and turn the True/False columns into real booleans."""
    df = pd.read_csv(path, low_memory=False)
    for col in ["skipped", "trivial", "unique_ne", "all_ne_optimal"]:
        df[col] = df[col].astype(str) == "True"
    return df


def pct_inefficient(ratios):
    """Percent of games whose worst equilibrium is worse than the best plan."""
    return 100 * (ratios > 1 + TOL).mean()


os.makedirs("figures", exist_ok=True)
a = load("results/experiment_a.csv")
b = load("results/experiment_b.csv")
c = load("results/experiment_c.csv")


# ---------- Plot 1: size and drivers (Experiment C) ----------
solved_c = c[~c.skipped]
fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
driver_colors = {3: GOLD, 4: DARK_GOLD, 5: GRAY, 6: INK}
for ax, mix, title in zip(axes, ["baseline", "congestion"], ["Baseline roads", "Congestion-only roads"]):
    sub = solved_c[solved_c.road_mix == mix]
    table = sub.groupby(["num_players", "num_nodes"]).ratio.apply(pct_inefficient).unstack(0)
    # label each line at its right end instead of using a legend,
    # nudging labels apart so they never overlap
    label_y = {}
    for drivers in sorted(driver_colors, key=lambda d: table[d].iloc[-1]):
        y = table[drivers].iloc[-1]
        if label_y:
            y = max(y, max(label_y.values()) + 5.5)
        label_y[drivers] = y
    for drivers, color in driver_colors.items():
        ax.plot(table.index, table[drivers], marker="o", lw=3, ms=7, color=color)
        ax.text(table.index[-1] + 0.15, label_y[drivers], f"{drivers} drivers",
                color=color, va="center", fontsize=17, fontweight="bold")
    ax.set_title(title, fontsize=21, fontweight="bold", color=INK)
    ax.set_xlabel("Towns in the network")
    ax.set_xticks(table.index)
    ax.set_xlim(table.index[0] - 0.3, table.index[-1] + 2.1)
    ax.grid(axis="y", color="#dddddd")
axes[0].set_ylabel("% of games with an\ninefficient equilibrium")
axes[0].set_ylim(0, 50)
fig.tight_layout()
fig.savefig("figures/size_and_drivers.png", dpi=300, facecolor="white")
plt.close(fig)


# ---------- Plot 2: road types (Experiment B) ----------
solved_b = b[~b.skipped]
names = {
    "with_fixed": "Half fixed-cost",
    "all_types": "All four types",
    "baseline": "Baseline",
    "congestion+free": "Congestion + free",
    "congestion": "Congestion only",
}
road = solved_b.groupby("road_mix").ratio.apply(pct_inefficient).sort_values()
fig, ax = plt.subplots(figsize=(5.8, 4.7))
colors = [INK if m == "congestion" else GOLD for m in road.index]
bars = ax.barh([names[m] for m in road.index], road.values, color=colors, height=0.6)
for bar, value in zip(bars, road.values):
    ax.text(value + 0.3, bar.get_y() + bar.get_height() / 2, f"{value:.1f}%", va="center", fontsize=19, color=INK)
ax.set_xlabel("% of games with an\ninefficient equilibrium")
ax.set_xlim(0, road.max() * 1.25)
ax.set_xticks([0, 5, 10, 15])
ax.spines["left"].set_visible(False)
ax.tick_params(axis="y", length=0)
fig.tight_layout()
fig.savefig("figures/road_types.png", dpi=300, facecolor="white")
plt.close(fig)


# ---------- Plot 3: how bad, when it's bad (all experiments) ----------
# Experiment A's games are exactly B's baseline games (same seeds), so leave A out here
# to avoid counting those 36,000 games twice.
everything = pd.concat([b, c])
solved = everything[~everything.skipped]
inefficient = solved[solved.ratio > 1 + TOL].ratio
fig, ax = plt.subplots(figsize=(5.8, 4.7))
ax.hist(inefficient, bins=[1 + 0.05 * i for i in range(31)], color=GOLD, edgecolor="white")
ax.set_yscale("log")
ax.axvline(2.5, color=INK, lw=2, ls="--")
ax.text(2.46, ax.get_ylim()[1] * 0.5, "bound\n2.5", ha="right", va="top", fontsize=17, color=INK)
ax.axvline(inefficient.max(), color=DARK_GOLD, lw=2)
ax.text(inefficient.max() + 0.04, 30, f"worst\nfound\n{inefficient.max():.2f}", va="center", fontsize=17, color=DARK_GOLD)
ax.set_xlabel("Ratio (worst equilibrium / best plan)")
ax.set_ylabel("Games (log scale)")
ax.set_xticks([1.0, 1.5, 2.0, 2.5])
ax.set_xlim(1, 2.55)
fig.tight_layout()
fig.savefig("figures/how_bad.png", dpi=300, facecolor="white")
plt.close(fig)


# ---------- Headline numbers ----------
print(f"games solved: {len(solved):,}   skipped: {everything.skipped.sum():,}")
print(f"ratio exactly 1: {100 * (solved.ratio <= 1 + TOL).mean():.1f}%")
print(f"unique equilibrium: {100 * solved.unique_ne.mean():.1f}%")
print(f"every equilibrium optimal: {100 * solved.all_ne_optimal.mean():.1f}%")
print(f"average ratio: {solved.ratio.mean():.4f}")
print(f"average ratio when inefficient: {inefficient.mean():.3f}   median: {inefficient.median():.3f}")
print(f"worst ratio found: {inefficient.max():.3f}")
print("saved figures/size_and_drivers.png, figures/road_types.png, figures/how_bad.png")