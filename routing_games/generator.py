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


def random_cost(kind, rng):
    """Random (a, b) cost coefficients for a road of the given type."""
    if kind == "general":
        return (rng.random(), rng.random())
    if kind == "congestion":
        return (rng.random(), 0.0)  # cost only from traffic
    if kind == "fixed":
        return (0.0, rng.random())  # constant cost, never congested
    if kind == "free":
        return (0.0, 0.0)
    # unknown road type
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


def random_game(num_nodes, p, num_players, road_mix="baseline", rng=None, max_tries=1000):
    """
    Build a random game. Graphs where some player has no path are discarded and redrawn.
    Returns a RoutingGame.
    """
    # seeded rng = reproducible games
    rng = rng or random.Random()

    # road mix: a name from ROAD_MIXES or a custom dict
    mix = ROAD_MIXES[road_mix] if isinstance(road_mix, str) else road_mix
    kinds, weights = list(mix.keys()), list(mix.values())

    for _ in range(max_tries):
        # build the map: each road exists with probability p
        edges = {}
        for u in range(num_nodes):
            for v in range(num_nodes):
                if u != v and rng.random() < p:
                    # pick road type, then its cost
                    kind = rng.choices(kinds, weights)[0]
                    edges[(u, v)] = random_cost(kind, rng)

        # neighbors of each node, for the reachability check
        out = {v: [] for v in range(num_nodes)}
        for (u, v) in edges:
            out[u].append(v)

        # pick each player's trip (start != destination)
        players = []
        for _ in range(num_players):
            s, t = rng.sample(range(num_nodes), 2)
            players.append((s, t))

        # keep the game only if every player can reach their destination
        if all(reachable(out, s, t) for (s, t) in players):
            return RoutingGame(num_nodes, edges, players)

    # p too small: no valid game found
    raise RuntimeError("Could not generate a connected game; try a larger p.")
