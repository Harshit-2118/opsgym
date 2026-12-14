"""Property tests over random seeds (cheap families only)."""

import random

from hypothesis import given, settings
from hypothesis import strategies as st

from opsgym import generate, get_family, verify

ALWAYS_FEASIBLE_RANDOM = ["jobshop", "cvrp", "knapsack", "order_batching", "jobshop_repair"]


@settings(max_examples=25, deadline=None)
@given(
    family=st.sampled_from(ALWAYS_FEASIBLE_RANDOM),
    difficulty=st.sampled_from(["easy", "medium"]),
    seed=st.integers(0, 2**31 - 1),
)
def test_random_and_greedy_are_feasible_and_never_beat_the_optimum(family, difficulty, seed):
    F = get_family(family)
    task = generate(family, seed, difficulty)
    ref = task.solve(30)
    for ans in (F.random_solution(task.instance, random.Random(seed)), F.heuristic(task.instance)):
        s = verify(task, ans)
        assert s.feasible
        assert s.gap >= 0
        if ref.proven_optimal:
            assert "beats_reference" not in s.metrics


@settings(max_examples=25, deadline=None)
@given(family=st.sampled_from(["rostering", "roster_repair"]), seed=st.integers(0, 2**31 - 1))
def test_rostering_instances_are_feasible(family, seed):
    task = generate(family, seed, "easy")
    ref = task.solve(30)  # raises if CP-SAT proves infeasibility
    assert verify(task, ref.solution).optimal
