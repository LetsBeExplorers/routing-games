# How Bad Are Nash Equilibria in Random Routing Games?

Course project for CS 5730 Algorithmic Game Theory.

In routing games, every player picks the route that's best for themselves.
With linear road costs, the worst equilibrium is never more than 2.5 times
worse than the best possible outcome, but the examples that reach 2.5 are
carefully built. This project generates hundreds of thousands of random
routing games and solves each one exactly to see how bad equilibria are
*typically*.

## Findings
- Most games are efficient: in about 80% of them, the only equilibrium is optimal.
- When an equilibrium is inefficient, it is usually mild (median about 5% above optimal).
  The worst ratio found in over 300,000 games was 1.97.
- Network size has no meaningful effect once connectivity is held fixed.
- More roads between towns, more drivers, and traffic-dependent costs each make
  inefficiency more common, and each strengthens the others.

## Layout
- `routing_games/` — game model, random game generator, exact solver
- `experiments/` — experiment runner and configuration files
- `analysis/` — statistical analysis (`primary.py` for the hypothesis tests, `secondary.py` for severity)
- `figures/` — figure scripts
- `docs/analysis_plan.md` — the analysis plan, written before the results were examined
- `tests/` — known-answer and regression tests

## Usage
Run the tests:

    pytest

Run an experiment (writes to
