"""
Run many random games at one parameter setting and save one row per game to a CSV.

Example:
  python3 experiment.py --nodes 6 --p 0.5 --players 3 --mix baseline --games 1000 --out results/baseline.csv
"""
import argparse
import csv
import os
import random
import time
import statistics

from routing_games.generator import random_game
from routing_games.game import TooBigError
from routing_games.features import structure_features

# columns of the output CSV, one row per game
FIELDS = ["num_nodes", "p", "avg_degree", "num_players", "road_mix", "trips", "costs",
          "seed", "redraws", "degree_sd", "degree_max", "shared_roads", "max_contention", 
          "interacting_pairs", "shared_traffic_share", "distinct_trips", "ratio", 
          "worst_ne_cost", "best_ne_cost", "opt_cost", "num_ne", "num_ne_outcomes", 
          "worst_ne_slack", "unique_ne", "all_ne_optimal", "num_profiles", "seconds", 
          "paths_per_player", "trivial", "skipped"]


def play_one(num_nodes, p, num_players, road_mix, game_seed, max_profiles=500_000,
             trips="random", costs="uniform", avg_degree=None):
    """Build and solve one game from its seed. Returns its CSV row."""
    rng = random.Random(game_seed)
    game = random_game(num_nodes, p, num_players, road_mix, rng, trips=trips, costs=costs)
    out_degrees = [len(game.out[v]) for v in range(num_nodes)]  # roads leaving each town
    settings = {"num_nodes": num_nodes, "p": p, "avg_degree": avg_degree,
                "num_players": num_players, "road_mix": road_mix, "trips": trips,
                "costs": costs, "seed": game_seed, "redraws": game.redraws,
                "degree_sd": statistics.pstdev(out_degrees), "degree_max": max(out_degrees),
                **structure_features(game)}

    # solve and time it; skip games with too many path combinations
    start = time.perf_counter()
    try:
        r = game.solve(max_profiles=max_profiles)
    except TooBigError:
        return {**settings, "paths_per_player": [len(S) for S in game.strategies],
                "skipped": True}

    return {**settings, "ratio": r.ratio, "worst_ne_cost": r.worst_ne_cost,
            "best_ne_cost": r.best_ne_cost, "opt_cost": r.opt_cost, "num_ne": r.num_ne,
            "num_ne_outcomes": r.num_ne_outcomes, "worst_ne_slack": r.worst_ne_slack,
            "unique_ne": r.num_ne == 1, "all_ne_optimal": r.all_ne_optimal,
            "num_profiles": r.num_profiles, "seconds": time.perf_counter() - start,
            "paths_per_player": r.paths_per_player,
            "trivial": max(r.paths_per_player) == 1, "skipped": False}


def run(num_nodes, p, num_players, road_mix, num_games, seed=0, max_profiles=500_000):
    """Returns (rows, num_skipped) for one setting, one game at a time."""
    rows = [play_one(num_nodes, p, num_players, road_mix, seed * 1_000_000 + g, max_profiles)
            for g in range(num_games)]
    return rows, sum(r["skipped"] for r in rows)


def save(rows, path, append=False):
    """Write rows to a CSV. Overwrites the file unless append=True."""
    # create the results folder if needed
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    # header needed if overwriting, or if appending to a file that doesn't exist yet
    write_header = not append or not os.path.exists(path)
    mode = "a" if append else "w"
    with open(path, mode, newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if write_header:
            w.writeheader()
        w.writerows(rows)


def summarize(rows, skipped):
    """Print summary statistics for a batch of games."""
    solved = [r for r in rows if not r["skipped"]]
    n = len(solved)
    ratios = sorted(r["ratio"] for r in solved)
    print(f"games solved: {n}   skipped (too big): {skipped}")
    # nothing to summarize if every game was skipped
    if n == 0:
        return
    print(f"average ratio: {sum(ratios)/n:.4f}   median: {ratios[n//2]:.4f}   max: {ratios[-1]:.4f}")
    # 1e-9 tolerance for floating-point error
    print(f"ratio exactly 1: {sum(r['ratio'] <= 1 + 1e-9 for r in solved)/n:.1%}")
    print(f"unique equilibrium: {sum(r['unique_ne'] for r in solved)/n:.1%}   "
          f"every equilibrium optimal: {sum(r['all_ne_optimal'] for r in solved)/n:.1%}")
    print(f"average seconds per game: {sum(r['seconds'] for r in solved)/n:.4f}")


# runs only when this file is run directly, not when imported
if __name__ == "__main__":
    # command-line settings, e.g. --nodes 8 --players 4
    ap = argparse.ArgumentParser()
    ap.add_argument("--nodes", type=int, default=6)
    ap.add_argument("--p", type=float, default=0.5)
    ap.add_argument("--players", type=int, default=3)
    ap.add_argument("--mix", default="baseline")
    ap.add_argument("--games", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--append", action="store_true")
    args = ap.parse_args()

    rows, skipped = run(args.nodes, args.p, args.players, args.mix, args.games, args.seed)
    summarize(rows, skipped)
    # save to CSV only if --out was given
    if args.out:
        save(rows, args.out, append=args.append)
        print("saved to", args.out)