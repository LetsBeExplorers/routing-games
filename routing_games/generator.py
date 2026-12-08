"""
Random routing game generator.

Parameters:
  num_nodes  - number of nodes in the graph
  p          - probability that each possible directed edge (u, v), u != v, exists
  num_players
  road_mix   - probabilities for each kind of road (must sum to 1):
                 "general":    a ~ U[0,1], b ~ U[0,1]
                 "congestion": a ~ U[0,1], b = 0       (cost only from traffic)
                 "fixed":      a = 0,      b ~ U[0,1]  (constant cost, never congested)
                 "free":       a = 0,      b = 0
  trips: "random" (each player gets their own start/destination, map redrawn if unreachable),
         "same" (all share one), or "reachable" (trips chosen among connected pairs).
"""
import random
from routing_games.game import RoutingGame

ROAD_MIXES = {
    # every road has a random congestion cost and a random fixed cost
    "baseline":   {"general": 1.0},
    # every road's cost comes only from traffic (no fixed cost)
    "congestion": {"congestion": 1.0},
    # mostly traffic-only roads, plus some completely free roads
    "congestion+free": {"congestion": 0.75, "free": 0.25},
    # half general roads, half fixed-cost roads that never get congested
    "with_fixed": {"general": 0.5, "fixed": 0.5},
    # an even mix of all four road types
    "all_types": {"general": 0.25, "congestion": 0.25, "fixed": 0.25, "free": 0.25},
}


def draw(dist, rng):
    """One random cost coefficient from the chosen distribution."""
    if dist == "uniform":
        return rng.random()
    if dist == "exponential":
        return rng.expovariate(1.0)
    if dist == "lognormal":
        return rng.lognormvariate(0.0, 1.0)
    raise ValueError(dist)


def random_cost(kind, rng, dist="uniform"):
    """Random (a, b) cost coefficients for a road of the given type."""
    if kind == "general":
        return (draw(dist, rng), draw(dist, rng))
    if kind == "congestion":
        return (draw(dist, rng), 0.0)  # cost only from traffic
    if kind == "fixed":
        return (0.0, draw(dist, rng))  # constant cost, never congested
    if kind == "free":
        return (0.0, 0.0)
    raise ValueError(kind)


def reachable(out, s, t):
    """True if there is a route from s to t."""
    # depth-first search: explore outward from s, never revisiting a node
    stack, seen = [s], {s}
    while stack:
        u = stack.pop()
        if u == t:
            return True
        # add unvisited neighbors to explore later
        for v in out[u]:
            if v not in seen:
                seen.add(v)
                stack.append(v)
    # explored everything reachable from s without finding t
    return False


def random_game(num_nodes, p, num_players, road_mix="baseline", rng=None,
                max_tries=1000, trips="random", costs="uniform"):
    """
    Build a random game.
    trips: "random" (each player gets their own start/destination; maps where someone
           has no route are redrawn), "same" (all share one), or "reachable" (the map is
           kept and trips are chosen among connected pairs).
    Returns a RoutingGame; game.redraws says how many maps were discarded first.
    """
    rng = rng or random.Random()
    mix = ROAD_MIXES[road_mix] if isinstance(road_mix, str) else road_mix
    kinds, weights = list(mix.keys()), list(mix.values())

    for attempt in range(max_tries):
        # build the map: each road exists with probability p
        edges = {}
        for u in range(num_nodes):
            for v in range(num_nodes):
                if u != v and rng.random() < p:
                    kind = rng.choices(kinds, weights)[0]
                    edges[(u, v)] = random_cost(kind, rng, costs)

        out = {v: [] for v in range(num_nodes)}
        for (u, v) in edges:
            out[u].append(v)

        if trips == "reachable":
            # choose trips only among start/destination pairs that are connected,
            # so the map itself is never thrown away for being sparse
            pairs = [(s, t) for s in range(num_nodes) for t in range(num_nodes)
                     if s != t and reachable(out, s, t)]
            if not pairs:
                continue  # no roads connect anything at all; redraw (rare)
            players = [rng.choice(pairs) for _ in range(num_players)]
            game = RoutingGame(num_nodes, edges, players)
            game.redraws = attempt
            return game

        # pick trips (start != destination)
        if trips == "random":
            players = [tuple(rng.sample(range(num_nodes), 2)) for _ in range(num_players)]
        elif trips == "same":
            players = [tuple(rng.sample(range(num_nodes), 2))] * num_players
        else:
            raise ValueError(trips)

        # keep the game only if every player can reach their destination
        if all(reachable(out, s, t) for (s, t) in players):
            game = RoutingGame(num_nodes, edges, players)
            game.redraws = attempt
            return game

    raise RuntimeError("Could not generate a connected game; try a larger p.")
