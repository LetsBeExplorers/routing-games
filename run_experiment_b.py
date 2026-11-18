"""Experiment B: how road types affect equilibrium quality."""
import os
from experiment import run, save, summarize
from generator import ROAD_MIXES

OUT = "results/experiment_b.csv"

NODES = [4, 5, 6]
PS = [0.3, 0.5, 0.7]
PLAYERS = [2, 3, 4, 5]
GAMES = 1000

# check if output file already exists. If so, delete it
if os.path.exists(OUT):
    os.remove(OUT)
    print("Reset output file.")

for num_nodes in NODES:
    for p in PS:
        for num_players in PLAYERS:
            for mix in ROAD_MIXES:
                rows, skipped = run(num_nodes, p, num_players, mix, GAMES)
                print(f"nodes={num_nodes}\tp={p}\tplayers={num_players}\troad_mix={mix}")
                summarize(rows, skipped)
                save(rows, OUT, append=True)