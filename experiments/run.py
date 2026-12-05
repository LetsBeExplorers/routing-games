"""Run every setting in an experiment config, in parallel."""
import argparse, itertools, os, tomllib
from multiprocessing import Pool
from routing_games.experiment import play_one, save, summarize


def solve_task(task):
    # workers need a top-level function; returns which setting the row belongs to
    i, args = task
    return i, play_one(*args)


def main(config_path, workers):
    with open(config_path, "rb") as f:
        cfg = tomllib.load(f)
    g = cfg["grid"]
    out = f"results/{cfg['name']}.csv"
    if os.path.exists(out):
        os.remove(out)

    # same order as the old scripts: towns, p, drivers, mix
    settings = list(itertools.product(g["towns"], g["p"], g["drivers"], g["road_mix"]))
    games = cfg["games_per_setting"]
    tasks = [(i, (n, p, k, mix, cfg["seed"] * 1_000_000 + j, cfg["max_profiles"]))
             for i, (n, p, k, mix) in enumerate(settings) for j in range(games)]

    done = {i: [] for i in range(len(settings))}
    next_to_save = 0
    with Pool(workers) as pool:
        for i, row in pool.imap_unordered(solve_task, tasks, chunksize=8):
            done[i].append(row)
            # save finished settings in their original order
            while next_to_save < len(settings) and len(done[next_to_save]) == games:
                rows = sorted(done.pop(next_to_save), key=lambda r: r["seed"])
                n, p, k, mix = settings[next_to_save]
                print(f"towns={n}\tp={p}\tdrivers={k}\tmix={mix}")
                summarize(rows, sum(r["skipped"] for r in rows))
                save(rows, out, append=True)
                next_to_save += 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    args = ap.parse_args()
    main(args.config, args.workers)