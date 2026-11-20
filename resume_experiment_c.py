"""Experiment C: how larger network sizes affect equilibrium quality."""
import os
from experiment import run, save, summarize

OUT = "results/experiment_c.csv"

MAX_PROFILES = 50_000_000
SIZES = {0.3: range(4, 10)}
PLAYERS = [3, 4, 5, 6]
MIXES = ["baseline", "congestion"]
GAMES = 1000

# check if output file already exists. If so, delete it
#if os.path.exists(OUT):
#    os.remove(OUT)
#    print("Reset output file.")

for p, node_range in SIZES.items():
    for num_nodes in node_range:
        for num_players in PLAYERS:
            for mix in MIXES:
                if num_nodes < 9 or (num_players == 5 and mix == "baseline") or num_players < 5:
                    continue
                rows, skipped = run(num_nodes, p, num_players, mix, GAMES, max_profiles=MAX_PROFILES)
                print(f"nodes={num_nodes}\tp={p}\tplayers={num_players}\tmix={mix}")
                summarize(rows, skipped)
                save(rows, OUT, append=True)
