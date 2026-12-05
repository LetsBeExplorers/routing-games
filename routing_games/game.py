"""
Core model for linear network routing games.

A game has:
  - a directed graph (nodes 0..num_nodes-1, edges given as (u, v) pairs)
  - a linear cost c_e(x) = a_e * x + b_e on each edge, where x = number of players on e
  - n players, each with a source s_i and destination t_i

Each player's actions are the simple paths from s_i to t_i.
We brute-force every combination of paths ("profile") to find:
  - all pure Nash equilibria
  - the optimal (minimum total cost) profile
and then compute ratio = (worst equilibrium total cost) / (optimal total cost).
"""

import itertools
from dataclasses import dataclass

TOL = 1e-9  # floating-point tolerance: a deviation must improve cost by more than this


class TooBigError(Exception):
    """Raised when a game has more path combinations than we're willing to check."""


@dataclass
class GameResult:
    ratio: float            # worst NE cost / optimal cost (1.0 = equilibria are as good as optimal)
    worst_ne_cost: float
    best_ne_cost: float
    opt_cost: float
    num_ne: int             # number of pure Nash equilibria
    all_ne_optimal: bool    # True if every equilibrium achieves the optimal total cost
    num_profiles: int       # how many path combinations were checked
    paths_per_player: list  # how many path choices each player had
    num_ne_outcomes: int    # equilibria counted as outcomes (who takes which route, by trip)
    worst_ne_slack: float   # in the worst equilibrium: smallest gain any player is from switching (0 = tie)


class RoutingGame:
    def __init__(self, num_nodes, edges, players):
        """
        num_nodes: number of nodes in the graph
        edges: dict mapping (u, v) -> (a, b) for cost c(x) = a*x + b
        players: list of (source, destination) pairs
        """
        self.num_nodes = num_nodes
        self.edge_list = list(edges.keys())
        self.edge_index = {e: k for k, e in enumerate(self.edge_list)}
        self.a = [edges[e][0] for e in self.edge_list]
        self.b = [edges[e][1] for e in self.edge_list]
        self.players = players

        # adjacency list for path search
        self.out = {v: [] for v in range(num_nodes)}
        for (u, v) in self.edge_list:
            self.out[u].append(v)

        # each player's strategies: list of paths, each path = tuple of edge indices
        self.strategies = [self.simple_paths(s, t) for (s, t) in players]

    def simple_paths(self, s, t):
        """All simple paths from s to t, each returned as a tuple of edge indices."""
        paths = []

        def dfs(node, visited, edges_so_far):
            if node == t:
                paths.append(tuple(edges_so_far))
                return
            for nxt in self.out[node]:
                if nxt not in visited:
                    visited.add(nxt)
                    edges_so_far.append(self.edge_index[(node, nxt)])
                    dfs(nxt, visited, edges_so_far)
                    edges_so_far.pop()
                    visited.remove(nxt)

        dfs(s, {s}, [])
        return paths

    def edge_cost(self, e, load):
        """Cost of edge e when `load` players are using it: a*load + b."""
        return self.a[e] * load + self.b[e]

    def chosen_paths(self, profile):
        """Turn a profile (each player's path number) into the actual paths."""
        return [self.strategies[i][profile[i]] for i in range(len(profile))]

    def loads(self, paths):
        """Count how many players use each edge."""
        load = [0] * len(self.edge_list)
        for path in paths:
            for e in path:
                load[e] += 1
        return load

    def player_costs(self, paths, load):
        """Each player's total cost: the sum of the edge costs along their path."""
        costs = []
        for path in paths:
            total = 0
            for e in path:
                total += self.edge_cost(e, load[e])
            costs.append(total)
        return costs

    def is_equilibrium(self, paths, load, costs):
        """True if no single player can lower their cost by switching paths."""
        for i in range(len(paths)):
            current = set(paths[i])
            for alt in self.strategies[i]:
                # cost of alt if player i moves there: edges already on i's path keep
                # the same load; new edges get one extra player
                alt_cost = sum(self.edge_cost(e, load[e] if e in current else load[e] + 1) for e in alt)
                if alt_cost < costs[i] - TOL:
                    return False
        return True

    def slack(self, paths, load, costs):
        """Smallest extra cost any player would pay by switching (0 means some player is tied)."""
        best = float("inf")
        for i in range(len(paths)):
            current = set(paths[i])
            for alt in self.strategies[i]:
                if alt == paths[i]:
                    continue
                alt_cost = sum(self.edge_cost(e, load[e] if e in current else load[e] + 1) for e in alt)
                best = min(best, alt_cost - costs[i])
        return best

    def profile_checks(self, max_profiles):
        """Make sure every player has a path and the game is small enough to brute-force.
        Returns each player's number of paths and the total number of profiles."""

        # checks whether there are no valid paths
        counts = [len(S) for S in self.strategies]
        if any(c == 0 for c in counts):
            raise ValueError("Some player has no path from source to destination.")

        # checks to make sure we don't try to run a path that will take forever
        num_profiles = 1
        for c in counts:
            num_profiles *= c
        if num_profiles > max_profiles:
            raise TooBigError(f"{num_profiles} profiles exceeds limit of {max_profiles}")
        return counts, num_profiles

    def build_result(self, ne, opt_cost, counts, num_profiles):
        """Turn the collected equilibria and optimum into a GameResult.
        ne: list of (total cost, outcome, slack), one per equilibrium."""
        ne_costs = [c for c, _, _ in ne]
        worst = max(ne_costs)
        best = min(ne_costs)
        # If the optimum costs 0, every player has a completely free path available,
        # so every equilibrium also costs 0; define the ratio as 1 in that case.
        if opt_cost <= TOL:
            ratio = 1.0
        else:
            ratio = worst / opt_cost

        return GameResult(
            ratio=ratio,
            worst_ne_cost=worst,
            best_ne_cost=best,
            opt_cost=opt_cost,
            num_ne=len(ne_costs),
            all_ne_optimal=all(c <= opt_cost + TOL for c in ne_costs),
            num_profiles=num_profiles,
            paths_per_player=counts,
            num_ne_outcomes=len({o for _, o, _ in ne}),
            # slack of the worst equilibrium (the most fragile one if several tie for worst)
            worst_ne_slack=min(s for c, _, s in ne if c >= worst - TOL),
        )

    def solve(self, max_profiles=500_000):
        """Check every combination of paths. Returns a GameResult."""
        counts, num_profiles = self.profile_checks(max_profiles)

        ne_costs = []
        opt_cost = float("inf")
        ne = []  # (total cost, outcome, slack) per equilibrium

        # find all the paths, calculate cost, and check if they are NE
        for profile in itertools.product(*[range(c) for c in counts]):
            paths = self.chosen_paths(profile)
            load = self.loads(paths)

            player_cost = self.player_costs(paths, load)
            total = sum(player_cost)
            opt_cost = min(opt_cost, total)

            if self.is_equilibrium(paths, load, player_cost):
                outcome = tuple(sorted(zip(self.players, paths)))
                ne.append((total, outcome, self.slack(paths, load, player_cost)))

        return self.build_result(ne, opt_cost, counts, num_profiles)