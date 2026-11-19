"""Experiment C: how larger network sizes affect equilibrium quality (baseline roads)."""
import os
from experiment import run, save, summarize

OUT = "results/experiment_c.csv"

MAX_PROFILES = 50_000_000
SIZES = {0.3: range(4, 13), 0.7: range(4, 8), 0.5: range(4, 10)}
PLAYERS = [2, 3]
GAMES = 20

# check if output file already exists. If so, delete it
if os.path.exists(OUT):
    os.remove(OUT)
    print("Reset output file.")

for p, node_range in SIZES.items():
    for num_nodes in node_range:
        for num_players in PLAYERS:
            rows, skipped = run(num_nodes, p, num_players, "baseline", GAMES, max_profiles=MAX_PROFILES)
            print(f"nodes={num_nodes}\tp={p}\tplayers={num_players}")
            summarize(rows, skipped)
            save(rows, OUT, append=True)