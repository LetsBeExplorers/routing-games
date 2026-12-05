"""Re-solve a sample of saved games from their seeds; results must match the CSV."""
import os
import numpy as np
import pandas as pd
import pytest
from routing_games.experiment import play_one

DATA = "results/a_baseline.csv"
NUMBERS = ["ratio", "worst_ne_cost", "best_ne_cost", "opt_cost", "num_ne"]


@pytest.mark.skipif(not os.path.exists(DATA), reason="saved results not available")
def test_saved_games_reproduce():
    df = pd.read_csv(DATA, low_memory=False)
    sample = df.sample(200, random_state=0)  # same 200 games every run
    for _, row in sample.iterrows():
        new = play_one(int(row.num_nodes), float(row.p), int(row.num_players),
                       row.road_mix, int(row.seed))
        assert str(new["skipped"]) == str(row.skipped), f"seed {row.seed}"
        if new["skipped"]:
            continue
        for c in NUMBERS:
            assert np.isclose(new[c], row[c], rtol=1e-12), f"{c} differs for seed {row.seed}"