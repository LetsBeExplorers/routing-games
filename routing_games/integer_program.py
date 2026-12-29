"""
Integer-programming solver for games too large to brute-force.

Each question about a game (the cheapest combination of routes, the worst or best
equilibrium) is solved as an integer program with HiGHS, which comes with SciPy:
  - variables: which route each driver takes, and the resulting road loads
  - equilibrium rules: each driver's route costs no more than any route they could switch to

Gives the same results as game.solve(), except num_ne (only equilibrium outcomes are
counted, not profiles).
"""

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

TIE = 1e-9  # same tolerance as the brute-force solver


class Model:
    """The variables and rules of one integer program for one game."""

    def __init__(self, game):
        self.game = game
        self.lower, self.upper, self.is_integer = [], [], []  # one entry per variable
        self.rows, self.cols, self.coefs = [], [], []        # nonzero rule coefficients
        self.rule_min, self.rule_max = [], []                 # one entry per rule

        # how many drivers could possibly use each road
        self.usable = [set().union(*routes) for routes in game.strategies]
        self.max_users = [sum(road in roads for roads in self.usable)
                          for road in range(len(game.edge_list))]

        # takes[driver, r] = 1 if the driver takes their route number r
        self.takes = {(d, r): self.new_var(0, 1)
                      for d, routes in enumerate(game.strategies) for r in range(len(routes))}
        # load[road] = number of drivers on the road
        self.load = {road: self.new_var(0, n) for road, n in enumerate(self.max_users) if n}
        # exactly[road, n] = 1 if exactly n drivers use the road (makes total cost linear)
        self.exactly = {(road, n): self.new_var(0, 1)
                        for road in self.load for n in range(self.max_users[road] + 1)}

        self.one_route_each()
        self.count_loads()

    def new_var(self, lo, hi, integer=True):
        """Add a variable with bounds lo..hi; returns its column number."""
        self.lower.append(lo)
        self.upper.append(hi)
        self.is_integer.append(1 if integer else 0)
        return len(self.lower) - 1

    def add_rule(self, terms, lo, hi):
        """Add the rule lo <= sum of coef * variable <= hi; terms maps variable -> coef."""
        row = len(self.rule_min)
        for var, coef in terms.items():
            self.rows.append(row)
            self.cols.append(var)
            self.coefs.append(coef)
        self.rule_min.append(lo)
        self.rule_max.append(hi)

    def total_cost(self):
        """Coefficients of the total cost: a road with n drivers adds n * c(n)."""
        g = self.game
        c = np.zeros(len(self.lower))
        for (road, n), var in self.exactly.items():
            c[var] = n * (g.a[road] * n + g.b[road])
        return c

    def one_route_each(self):
        """Each driver takes exactly one route."""
        for d, routes in enumerate(self.game.strategies):
            self.add_rule({self.takes[d, r]: 1 for r in range(len(routes))}, 1, 1)

    def count_loads(self):
        """Each road's load is the number of chosen routes through it, and exactly one
        of its exactly[road, n] variables is 1, the one with n equal to that load."""
        on_road = {road: [] for road in self.load}
        for (d, r), var in self.takes.items():
            for road in self.game.strategies[d][r]:
                on_road[road].append(var)
        for road, vars_ in on_road.items():
            # load = sum of chosen routes through the road
            self.add_rule({**{v: 1 for v in vars_}, self.load[road]: -1}, 0, 0)
            # exactly one count is selected, and it matches the load
            counts = range(self.max_users[road] + 1)
            self.add_rule({self.exactly[road, n]: 1 for n in counts}, 1, 1)
            self.add_rule({**{self.exactly[road, n]: n for n in counts},
                           self.load[road]: -1}, 0, 0)

    def require_equilibrium(self):
        """Only combinations where no driver can lower their cost by switching alone.

        For each driver, best_switch is at most the cost of every other route they could
        move to, and the route they actually take may cost no more than best_switch."""
        g = self.game
        uses = self.road_use()
        for d, routes in enumerate(g.strategies):
            best_switch = self.new_var(-np.inf, np.inf, integer=False)
            for r, route in enumerate(routes):
                # best_switch <= cost of moving to this route, unless it is the chosen route
                # (including the chosen route would force an exact equality, which some
                # HiGHS versions handle badly)
                terms, const = self.cost_if_moved(d, route, uses)
                off = sum(g.a[road] * self.max_users[road] + g.b[road] for road in route) + 1
                self.add_rule({**{v: -c for v, c in terms.items()}, best_switch: 1,
                               self.takes[d, r]: -off}, -np.inf, const)
            for r, route in enumerate(routes):
                # if the driver takes this route: its cost <= best_switch (+ tie tolerance)
                terms, const = self.route_cost(route)
                # a number larger than any route cost turns the rule off for unchosen routes
                off = sum(g.a[road] * self.max_users[road] + g.b[road] for road in route) + 1
                self.add_rule({**terms, best_switch: -1, self.takes[d, r]: off},
                              -np.inf, TIE + off - const)

    def road_use(self):
        """uses[driver, road] = 1 if the driver's chosen route includes the road."""
        uses = {}
        for d, routes in enumerate(self.game.strategies):
            for road in self.usable[d]:
                uses[d, road] = self.new_var(0, 1, integer=False)
                through = {self.takes[d, r]: 1 for r, route in enumerate(routes) if road in route}
                self.add_rule({**through, uses[d, road]: -1}, 0, 0)
        return uses

    def route_cost(self, route):
        """A route's cost at the current loads, as (terms, constant)."""
        g = self.game
        terms = {self.load[road]: g.a[road] for road in route}
        return terms, sum(g.b[road] for road in route)

    def cost_if_moved(self, d, route, uses):
        """What driver d would pay on this route after moving there, as (terms, constant).
        Roads the driver already uses keep their load; every other road gains one driver,
        so each road costs a * (load + 1 - uses) + b."""
        g = self.game
        terms, const = self.route_cost(route)
        for road in route:
            terms[uses[d, road]] = -g.a[road]
            const += g.a[road]
        return terms, const

    def one_order_per_outcome(self):
        """Drivers with the same trip take their routes in order, so swapping two of them
        is not found as a second equilibrium (matches num_ne_outcomes in brute force)."""
        g = self.game
        for d in range(len(g.players)):
            later = [e for e in range(d + 1, len(g.players)) if g.players[e] == g.players[d]]
            if later:
                nxt = later[0]  # chaining each driver to the next keeps the whole group in order
                terms = {self.takes[d, r]: r for r in range(len(g.strategies[d]))}
                for r in range(len(g.strategies[nxt])):
                    terms[self.takes[nxt, r]] = terms.get(self.takes[nxt, r], 0) - r
                self.add_rule(terms, -np.inf, 0)

    def forbid(self, routes):
        """Rule out exactly this combination of routes."""
        g = self.game
        chosen = {self.takes[d, g.strategies[d].index(route)]: 1
                  for d, route in enumerate(routes)}
        self.add_rule(chosen, -np.inf, len(routes) - 1)

    def cost_at_least(self, bound):
        """Only combinations whose total cost is at least bound."""
        c = self.total_cost()
        self.add_rule({var: c[var] for var in self.exactly.values() if c[var]}, bound, np.inf)

    def solve(self, maximize, time_limit):
        """Cheapest (or most expensive) combination that follows every rule.
        Returns (total cost, routes), or None if no combination does.
        Raises TimeoutError if the solver runs out of time."""
        res = self.run_solver(maximize, time_limit, presolve=True)
        if res.status == 0 and not self.follows_rules(res.x):
            # older HiGHS versions (e.g. SciPy 1.11) can return an invalid answer from
            # their presolve step when no combination is left; ask again without it
            res = self.run_solver(maximize, time_limit, presolve=False)
        if res.status == 2:  # infeasible: nothing follows the rules
            return None
        if res.status != 0:
            raise TimeoutError
        return self.routes_from(res.x)

    def rule_matrix(self):
        return coo_matrix((self.coefs, (self.rows, self.cols)),
                          shape=(len(self.rule_min), len(self.lower)))

    def run_solver(self, maximize, time_limit, presolve):
        c = self.total_cost()
        return milp(-c if maximize else c, integrality=np.array(self.is_integer),
                    bounds=Bounds(self.lower, self.upper),
                    constraints=LinearConstraint(self.rule_matrix(), self.rule_min,
                                                 self.rule_max),
                    options={"time_limit": time_limit, "mip_rel_gap": 1e-9,
                             "presolve": presolve})

    def follows_rules(self, x, tol=1e-6):
        """True if the solver's answer actually satisfies every rule and bound."""
        values = self.rule_matrix() @ x
        return (np.all(values >= np.array(self.rule_min) - tol)
                and np.all(values <= np.array(self.rule_max) + tol)
                and np.all(x >= np.array(self.lower) - tol)
                and np.all(x <= np.array(self.upper) + tol))

    def routes_from(self, solution):
        """The routes the solution picks, and their exact total cost (recomputed directly
        so solver rounding never leaks into the answer)."""
        g = self.game
        routes = []
        for d, options in enumerate(g.strategies):
            # read each driver separately: their route is the one switched on most clearly
            values = [solution[self.takes[d, r]] for r in range(len(options))]
            r = int(np.argmax(values))
            if values[r] < 0.5:
                raise ValueError(f"solver gave no clear route for driver {d}: {values}")
            routes.append(options[r])
        load = g.loads(routes)
        return sum(g.player_costs(routes, load)), routes


def optimum(game, time_limit=60):
    """(cost, routes) of the cheapest combination."""
    return Model(game).solve(maximize=False, time_limit=time_limit)


def extreme_equilibrium(game, worst, time_limit=60):
    """(cost, routes) of the most (worst=True) or least expensive equilibrium."""
    m = Model(game)
    m.require_equilibrium()
    return m.solve(maximize=worst, time_limit=time_limit)


def list_equilibria(game, limit, at_least=None, time_limit=60):
    """Every equilibrium outcome, up to limit, found one at a time: find one, forbid it,
    look again. Optionally only those costing at least at_least.
    Returns a list of (cost, routes)."""
    m = Model(game)
    m.require_equilibrium()
    m.one_order_per_outcome()
    if at_least is not None:
        m.cost_at_least(at_least)
    found = []
    while len(found) < limit:
        result = m.solve(maximize=False, time_limit=time_limit)
        if result is None:  # no equilibria left
            break
        cost, routes = result
        if is_equilibrium(game, routes):  # double-check at the brute-force tolerance
            found.append(result)
        m.forbid(routes)
    return found


def is_equilibrium(game, routes):
    load = game.loads(routes)
    return game.is_equilibrium(routes, load, game.player_costs(routes, load))


def slack(game, routes):
    load = game.loads(routes)
    return game.slack(routes, load, game.player_costs(routes, load))


def solve(game, limit=50, time_limit=60):
    """The same results as the brute-force solver, except the profile count num_ne.
    Equilibrium outcomes are counted up to limit. Returns None if the solver runs
    out of time or gives an answer too unclear to read."""
    try:
        opt_cost, _ = optimum(game, time_limit)
        equilibria = list_equilibria(game, limit, time_limit=time_limit)
        if len(equilibria) == limit:
            # too many to list them all: find the worst and best directly instead,
            # then list only the ones tied for worst
            worst_cost, _ = extreme_equilibrium(game, worst=True, time_limit=time_limit)
            best_cost, _ = extreme_equilibrium(game, worst=False, time_limit=time_limit)
            equilibria = list_equilibria(game, limit, at_least=worst_cost - TIE,
                                         time_limit=time_limit)
            count = limit  # means "limit or more"
        else:
            count = len(equilibria)
    except (TimeoutError, ValueError):  # out of time, or an answer too unclear to read
        return None
    if not equilibria:
        return None  # every candidate failed the double-check; treat as unsolved

    costs = [cost for cost, _ in equilibria]
    worst_cost = max(costs)
    best_cost = min(costs) if count < limit else best_cost
    # if several equilibria tie for worst, report the smallest slack, as brute force does
    tied = [routes for cost, routes in equilibria if cost >= worst_cost - TIE]
    return {"opt_cost": opt_cost, "worst_ne_cost": worst_cost, "best_ne_cost": best_cost,
            "ratio": 1.0 if opt_cost <= TIE else worst_cost / opt_cost,
            "num_ne_outcomes": count,
            "all_ne_optimal": worst_cost <= opt_cost + TIE,
            "worst_ne_slack": min(slack(game, routes) for routes in tied)}