"""Run every setting in an experiment config."""
import itertools, os, sys, tomllib
from routing_games.experiment import run, save, summarize

def main(config_path):
    with open(config_path, "rb") as f:
        cfg = tomllib.load(f)
    g = cfg["grid"]
    out = f"results/{cfg['name']}.csv"
    if os.path.exists(out):
        os.remove(out)

    # same order as the old scripts: towns, p, drivers, mix
    for n, p, k, mix in itertools.product(g["towns"], g["p"], g["drivers"], g["road_mix"]):
        rows, skipped = run(n, p, k, mix, cfg["games_per_setting"],
                            seed=cfg["seed"], max_profiles=cfg["max_profiles"])
        print(f"towns={n}\tp={p}\tdrivers={k}\tmix={mix}")
        summarize(rows, skipped)
        save(rows, out, append=True)

if __name__ == "__main__":
    main(sys.argv[1])