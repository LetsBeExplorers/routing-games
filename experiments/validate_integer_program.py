"""Check the integer-program solver against the brute-force results on disk.

Regenerates a sample of solved games from their seeds, solves each with routing_games.integer_program,
and compares the optimum, the worst and best equilibrium, the number of equilibrium
outcomes, and the worst equilibrium's slack.

Usage: python3 -m experiments.validate_integer_program --games 500 --workers 16
Output: results/analysis/validate_integer_program.csv (one row per game) and a summary printed at the end.
"""

import argparse
import os
import random
import time
from multiprocessing import Pool

import pandas as pd

from routing_games.generator import random_game
from routing_games.integer_program import solve

EXPERIMENTS = ["size_connectivity", "degree25", "drivers", "road_type", "costs"]
TOL = 1e-6
LIMIT = 50  # equilibrium outcomes counted up to this many


def sample(games_per_experiment, seed=0):
    """Solved, non-trivial games from every experiment, oversampling the largest."""
    parts = []
    for name in EXPERIMENTS:
        d = pd.read_csv(f"results/{name}.csv", low_memory=False)
        d = d[(d.skipped.astype(str) == "False") & (d.trivial.astype(str) == "False")]
        large = d[d.num_profiles >= 10_000]
        n_large = min(len(large), games_per_experiment // 2)
        parts.append(large.sample(n_large, random_state=seed))
        parts.append(d.drop(large.index).sample(games_per_experiment - n_large, random_state=seed))
    return pd.concat(parts)


def regenerate(row):
    return random_game(int(row["num_nodes"]), row["p"], int(row["num_players"]),
                       row["road_mix"], random.Random(int(row["seed"])),
                       trips=row["trips"], costs=row["costs"])


def same(x, y):
    return abs(x - y) < TOL


def check(row):
    """Solve one game with the integer program and compare it with brute force."""
    start = time.perf_counter()
    r = solve(regenerate(row), limit=LIMIT)
    setting = {k: row[k] for k in ["num_nodes", "p", "num_players", "road_mix", "trips",
                                   "costs", "seed"]}
    out = {**setting, "num_profiles": row["num_profiles"],
           "seconds": time.perf_counter() - start, "bf_seconds": row["seconds"],
           "solved": r is not None}
    if r is None:
        return out
    return {**out,
            "opt_ok": same(r["opt_cost"], row["opt_cost"]),
            "worst_ok": same(r["worst_ne_cost"], row["worst_ne_cost"]),
            "best_ok": same(r["best_ne_cost"], row["best_ne_cost"]),
            "outcomes_ok": r["num_ne_outcomes"] == min(int(row["num_ne_outcomes"]), LIMIT),
            # brute force reports the smallest slack among tied worst equilibria
            "slack_ok": same(r["worst_ne_slack"], row["worst_ne_slack"]),
            "slack_at_least": r["worst_ne_slack"] >= row["worst_ne_slack"] - TOL}


def summarize(out):
    print(f"games checked: {len(out)}   solved: {out.solved.sum()}")
    solved = out[out.solved]
    for col in ["opt_ok", "worst_ok", "best_ok", "outcomes_ok", "slack_ok", "slack_at_least"]:
        print(f"{col}: {solved[col].sum()}/{len(solved)}")
    print(f"median seconds: integer program {solved.seconds.median():.3f}, brute force {solved.bf_seconds.median():.3f}")


def main(games, workers):
    rows = sample(games).to_dict("records")
    with Pool(workers) as pool:
        out = pd.DataFrame(pool.map(check, rows, chunksize=4))
    out.to_csv("results/analysis/validate_integer_program.csv", index=False)
    summarize(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=500, help="games per experiment")
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    args = ap.parse_args()
    main(args.games, args.workers)
