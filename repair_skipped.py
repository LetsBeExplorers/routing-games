"""Repair paths_per_player on skipped rows by regenerating each game from its seed."""
import random
import sys
import pandas as pd
from generator import random_game

path = sys.argv[1]
df = pd.read_csv(path, low_memory=False)
skipped = df["skipped"].astype(str) == "True"

for i in df.index[skipped]:
    row = df.loc[i]
    rng = random.Random(int(row["seed"]))
    game = random_game(int(row["num_nodes"]), float(row["p"]), int(row["num_players"]), row["road_mix"], rng)
    df.at[i, "paths_per_player"] = str([len(S) for S in game.strategies])

df.to_csv(path, index=False)
print(f"repaired {skipped.sum()} skipped rows in {path}")