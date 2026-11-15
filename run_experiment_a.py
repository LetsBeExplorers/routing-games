"""Experiment A: how network size, density, and number of players affect equilibrium quality."""
import os
from experiment import run, save, summarize

OUT = "results/experiment_a.csv"

NODES = [4, 5, 6]
PS = [0.3, 0.5, 0.7]
PLAYERS = [2, 3, 4, 5]
GAMES = 20  # test run; change to 1000 for the real experiment

# check if output file already exists. If so, delete it
if os.path.exists(OUT):
    os.remove(OUT)
    print("Reset output file.")

for num_nodes in NODES:
    for p in PS:
        for num_players in PLAYERS:
            rows, skipped = run(num_nodes, p, num_players, "baseline", GAMES)
            print(f"nodes={num_nodes}\tp={p}\tplayers={num_players}")
            summarize(rows, skipped)
            save(rows, OUT, append=True)