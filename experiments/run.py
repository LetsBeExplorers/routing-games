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

    # p directly, or from a fixed average out-degree: p = avg_degree / (towns - 1)
    density = [("p", x) for x in g["p"]] if "p" in g else [("avg_degree", x) for x in g["avg_degree"]]
    trips = g.get("trips", ["random"])
    costs = g.get("costs", ["uniform"])

    # same order as the old scripts: towns, density, drivers, mix (then new options)
    settings = list(itertools.product(g["towns"], density, g["drivers"], g["road_mix"], trips, costs))
    games = cfg["games_per_setting"]
    tasks = []
    for i, (n, (kind, x), k, mix, tr, co) in enumerate(settings):
        p = x if kind == "p" else x / (n - 1)
        if p > 1:
            raise ValueError(f"avg_degree {x} is impossible with {n} towns")
        deg = x if kind == "avg_degree" else None
        for j in range(games):
            tasks.append((i, (n, p, k, mix, cfg["seed"] * 1_000_000 + j,
                              cfg["max_profiles"], tr, co, deg)))

    done = {i: [] for i in range(len(settings))}
    next_to_save = 0
    with Pool(workers) as pool:
        for i, row in pool.imap_unordered(solve_task, tasks, chunksize=8):
            done[i].append(row)
            # save finished settings in their original order
            while next_to_save < len(settings) and len(done[next_to_save]) == games:
                rows = sorted(done.pop(next_to_save), key=lambda r: r["seed"])
                n, (kind, x), k, mix, tr, co = settings[next_to_save]
                print(f"towns={n}\t{kind}={x}\tdrivers={k}\tmix={mix}\ttrips={tr}\tcosts={co}")
                summarize(rows, sum(r["skipped"] for r in rows))
                save(rows, out, append=True)
                next_to_save += 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    args = ap.parse_args()
    main(args.config, args.workers)