"""Structural features of a game, computed before solving."""
from itertools import combinations


def structure_features(game):
    """How much drivers can interfere with each other, from their possible routes."""
    # every road each driver could possibly use
    usable = [set().union(*routes) for routes in game.strategies]

    # how many drivers could use each road
    count = {}
    for roads in usable:
        for e in roads:
            count[e] = count.get(e, 0) + 1
    shared = [e for e, c in count.items() if c >= 2]

    # share of driver pairs that could meet on at least one road
    pairs = list(combinations(usable, 2))
    interacting = sum(1 for x, y in pairs if x & y) / len(pairs) if pairs else 0.0

    # on shared roads: how much of the cost comes from traffic (a) vs fixed (b)
    weights = [(game.a[e], game.b[e]) for e in shared if game.a[e] + game.b[e] > 0]
    traffic_share = (sum(a / (a + b) for a, b in weights) / len(weights)) if weights else None

    return {
        "shared_roads": len(shared),
        "max_contention": max(count.values()) if count else 0,
        "interacting_pairs": interacting,
        "shared_traffic_share": traffic_share,
        "distinct_trips": len(set(game.players)),  # drivers sharing a trip lowers the worst case
    }