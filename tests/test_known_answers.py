"""Games solved by hand: the solver must match these exactly."""
import pytest, random
from routing_games.game import RoutingGame, TooBigError
from routing_games.generator import random_game
from routing_games.features import structure_features
from routing_games import integer_program

def test_features_worst_case_example():
    U, L, R = 0, 1, 2
    edges = {
        (U, L): (1, 0), (U, R): (1, 0), (L, R): (1, 0), (R, L): (1, 0),
        (L, U): (0, 0), (R, U): (0, 0),
    }
    f = structure_features(RoutingGame(3, edges, [(U, L), (U, R), (L, R), (R, L)]))
    assert f["shared_roads"] == 4             # U-L, U-R, L-R, R-L
    assert f["max_contention"] == 3           # U-L and U-R are each usable by 3 drivers
    assert f["interacting_pairs"] == pytest.approx(5 / 6)  # drivers 3 and 4 never meet
    assert f["shared_traffic_share"] == pytest.approx(1.0) # shared roads are all a*x
    assert f["distinct_trips"] == 4

def test_reachable_trips_always_have_routes():
    for seed in range(200):
        g = random_game(8, 1.5 / 7, 4, "baseline", random.Random(seed), trips="reachable")
        assert all(len(routes) > 0 for routes in g.strategies)
        assert g.redraws == 0 or g.redraws < 5

def two_roads(fixed_cost):
    # two drivers go 0 -> 3: road A via town 1 costs x, road B via town 2 costs fixed_cost
    edges = {
        (0, 1): (1, 0), (1, 3): (0, 0),           # A
        (0, 2): (0, fixed_cost), (2, 3): (0, 0),  # B
    }
    return RoutingGame(4, edges, [(0, 3), (0, 3)])


def test_worst_case_example():
    # Christodoulou & Koutsoupias (2005): best plan 4, worst equilibrium 10
    U, L, R = 0, 1, 2
    edges = {
        (U, L): (1, 0), (U, R): (1, 0), (L, R): (1, 0), (R, L): (1, 0),
        (L, U): (0, 0), (R, U): (0, 0),
    }
    r = RoutingGame(3, edges, [(U, L), (U, R), (L, R), (R, L)]).solve()
    assert r.opt_cost == pytest.approx(4)
    assert r.worst_ne_cost == pytest.approx(10)
    assert r.ratio == pytest.approx(2.5)


def test_two_roads_unique_bad_equilibrium():
    # best plan splits (1 + 2.5); the B driver defects to A, so both end up on A (2 + 2)
    r = two_roads(2.5).solve()
    assert r.opt_cost == pytest.approx(3.5)
    assert r.worst_ne_cost == pytest.approx(4)
    assert r.num_ne == 1
    assert not r.all_ne_optimal


def test_two_roads_ties_count_as_stable():
    # with B = 2, switching is never strictly better, so (A,A), (A,B), (B,A) are all stable
    r = two_roads(2).solve()
    assert r.opt_cost == pytest.approx(3)
    assert r.best_ne_cost == pytest.approx(3)
    assert r.worst_ne_cost == pytest.approx(4)
    assert r.num_ne == 3


def test_one_route_each_is_trivial():
    r = RoutingGame(2, {(0, 1): (1, 0.5)}, [(0, 1), (0, 1)]).solve()
    assert r.num_ne == 1
    assert r.ratio == pytest.approx(1)


def test_no_route_raises():
    with pytest.raises(ValueError):
        RoutingGame(2, {(0, 1): (1, 0)}, [(1, 0)]).solve()


def test_too_big_raises():
    with pytest.raises(TooBigError):
        two_roads(2).solve(max_profiles=3)


def test_integer_program_worst_case_example():
    U, L, R = 0, 1, 2
    edges = {
        (U, L): (1, 0), (U, R): (1, 0), (L, R): (1, 0), (R, L): (1, 0),
        (L, U): (0, 0), (R, U): (0, 0),
    }
    r = integer_program.solve(RoutingGame(3, edges, [(U, L), (U, R), (L, R), (R, L)]))
    assert r["opt_cost"] == pytest.approx(4)
    assert r["worst_ne_cost"] == pytest.approx(10)
    assert r["worst_ne_slack"] == pytest.approx(0)  # the bad equilibrium is a tie
    assert r["num_ne_outcomes"] == 2


def test_integer_program_two_roads_with_tie():
    r = integer_program.solve(two_roads(2))
    assert r["opt_cost"] == pytest.approx(3)
    assert r["best_ne_cost"] == pytest.approx(3)
    assert r["worst_ne_cost"] == pytest.approx(4)
    assert r["num_ne_outcomes"] == 2


def test_integer_program_two_roads_without_tie():
    r = integer_program.solve(two_roads(2.5))
    assert r["opt_cost"] == pytest.approx(3.5)
    assert r["worst_ne_cost"] == pytest.approx(4)
    assert r["worst_ne_slack"] == pytest.approx(0.5)
    assert r["num_ne_outcomes"] == 1


def test_integer_program_one_route_each():
    r = integer_program.solve(RoutingGame(2, {(0, 1): (1, 0.5)}, [(0, 1), (0, 1)]))
    assert r["num_ne_outcomes"] == 1
    assert r["ratio"] == pytest.approx(1)