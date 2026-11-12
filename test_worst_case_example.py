"""
Sanity check: the classic worst-case example for linear routing games
(Christodoulou & Koutsoupias, 2005).

Three nodes U, L, R with four players. The solver should find two equilibria:
the optimal one (total cost 4) and a bad one (total cost 10), for a ratio of 2.5,
which is the highest possible ratio for routing games with linear costs.
"""
from routing_game import RoutingGame

U, L, R = 0, 1, 2
edges = {
    (U, L): (1, 0),  # c(x) = x
    (U, R): (1, 0),
    (L, R): (1, 0),
    (R, L): (1, 0),
    (L, U): (0, 0),  # dashed, free
    (R, U): (0, 0),
}
players = [(U, L), (U, R), (L, R), (R, L)]

game = RoutingGame(3, edges, players)
result = game.solve()
print(result)

assert abs(result.opt_cost - 4) < 1e-9, "optimum should be 4"
assert abs(result.worst_ne_cost - 10) < 1e-9, "worst equilibrium should be 10"
assert abs(result.ratio - 2.5) < 1e-9, "ratio should be 2.5"
print("Worst-case example passed: ratio =", result.ratio)
