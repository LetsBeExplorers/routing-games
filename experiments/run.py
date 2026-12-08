"""Run every setting in an experiment config, in parallel."""
import argparse, itertools, os, tomllib, datetime, json, platform, subprocess
from multiprocessing import Pool
from routing_games.experiment import play_one, save, summarize
from routing_games.generator import ROAD_MIXES

def solve_task(task):
    # workers need a top-level function; returns which setting the row belongs to
    i, args = task
    return i, play_one(*args)


def check_road_mixes(grid):
    """Stop before any work starts if the config names a road mix that doesn't exist."""
    unknown = [m for m in grid["road_mix"] if m not in ROAD_MIXES]
    if unknown:
        raise ValueError(f"unknown road mix {unknown}; choose from {list(ROAD_MIXES)}")


def code_version():
    """Current git commit, and whether the code differs from it (including new files)."""
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True)
    commit = git("rev-parse", "HEAD").stdout.strip()
    # only code and configs count; results files are elsewhere
    changed = bool(git("status", "--porcelain", "--", "routing_games", "experiments").stdout.strip())
    return commit, changed


def write_metadata(cfg, out, workers, commit):
    """Save what produced this results file, next to it."""
    meta = {"config": cfg, "git_commit": commit,
            "started": datetime.datetime.now().isoformat(timespec="seconds"),
            "python": platform.python_version(), "workers": workers}
    with open(out.replace(".csv", ".meta.json"), "w") as f:
        json.dump(meta, f, indent=2)


def build_settings(grid):
    """Every combination of the grid's values, in a fixed order."""
    # density is given either as p directly or as average out-degree
    if "p" in grid:
        density = [("p", x) for x in grid["p"]]
    else:
        density = [("avg_degree", x) for x in grid["avg_degree"]]

    trips = grid.get("trips", ["random"])    # optional; defaults keep old configs working
    costs = grid.get("costs", ["uniform"])

    # order matches the old scripts: towns, density, drivers, mix, then the new options
    return list(itertools.product(grid["towns"], density, grid["drivers"],
                                  grid["road_mix"], trips, costs))


def build_tasks(settings, cfg):
    """One task per game: (setting number, arguments for play_one)."""
    tasks = []
    for i, (n, (kind, x), k, mix, tr, co) in enumerate(settings):
        # turn average degree into p for this number of towns
        p = x if kind == "p" else x / (n - 1)
        if p > 1:
            raise ValueError(f"avg_degree {x} is impossible with {n} towns")
        deg = x if kind == "avg_degree" else None

        for j in range(cfg["games_per_setting"]):
            seed = cfg["seed"] * 1_000_000 + j  # same seeds as before, so games reproduce
            tasks.append((i, (n, p, k, mix, seed, cfg["max_profiles"], tr, co, deg)))
    return tasks


def run_and_save(settings, tasks, games, out, workers):
    """Solve every task in parallel; save each setting once all its games are done."""
    done = {i: [] for i in range(len(settings))}  # finished rows, grouped by setting
    next_to_save = 0                              # settings are saved strictly in order

    with Pool(workers) as pool:
        # results arrive in whatever order workers finish them
        for i, row in pool.imap_unordered(solve_task, tasks, chunksize=8):
            done[i].append(row)

            # save every setting that's now complete, in order
            while next_to_save < len(settings) and len(done[next_to_save]) == games:
                rows = sorted(done.pop(next_to_save), key=lambda r: r["seed"])
                n, (kind, x), k, mix, tr, co = settings[next_to_save]
                print(f"towns={n}\t{kind}={x}\tdrivers={k}\tmix={mix}\ttrips={tr}\tcosts={co}")
                summarize(rows, sum(r["skipped"] for r in rows))
                save(rows, out, append=True)
                next_to_save += 1


def main(config_path, workers, allow_changed):
    with open(config_path, "rb") as f:
        cfg = tomllib.load(f)
    check_road_mixes(cfg["grid"])

    out = f"results/{cfg['name']}.csv"

    commit, changed = code_version()
    if changed and not allow_changed:
        raise SystemExit("Code has uncommitted changes. Commit first, or pass --allow-changed.")

    if os.path.exists(out):
        os.remove(out)
    write_metadata(cfg, out, workers, commit)

    settings = build_settings(cfg["grid"])
    tasks = build_tasks(settings, cfg)
    run_and_save(settings, tasks, cfg["games_per_setting"], out, workers)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--allow-changed", action="store_true",
                    help="run even if the code has uncommitted changes (for testing only)")
    args = ap.parse_args()
    main(args.config, args.workers, args.allow_changed)