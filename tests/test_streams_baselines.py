"""The no-training baselines and the toy learning reference."""

import pytest

from opsgym.streams import ARMS, HeuristicBandit, get_stream, retention_metrics
from opsgym.streams.baselines import EvalTable, arm_rewards, arm_solution, evaluate_eval_spec, run_learner


def test_arms_are_deterministic_and_scored_exactly():
    task = get_stream("ScaleDrift").train_spec(0, 0, 0, component="rostering/easy").task()
    for arm in ARMS:
        assert arm_solution(task, arm) == arm_solution(task, arm)
    r = arm_rewards(task)
    assert set(r) == set(ARMS) and all(0.0 <= v <= 1.0 for v in r.values())
    assert r["sample32"] >= r["random"] - 1e-12 or r["random"] == 0.0


def test_eval_spec_record_has_oracle_and_random_salts():
    spec = get_stream("Recurring").eval_specs(0, 1)[0]
    out = evaluate_eval_spec(spec, ["0", "1"])
    assert out["oracle"] == 1.0 and "random@0" in out and "random@1" in out


def test_bandit_learns_and_forgets():
    b = HeuristicBandit(alpha=0.2, epsilon=0.0, seed=0)
    assert b.greedy_arm("jobshop") == 0  # untrained: ties go to the first arm (random)
    for _ in range(30):  # phase 1: sample32 is best
        for arm, r in enumerate((0.3, 0.6, 0.9)):
            b.update("jobshop", arm, r)
    assert ARMS[b.greedy_arm("jobshop")] == "sample32"
    for _ in range(30):  # phase 2: greedy is best; constant step size overwrites phase 1
        for arm, r in enumerate((0.3, 0.9, 0.5)):
            b.update("jobshop", arm, r)
    assert ARMS[b.greedy_arm("jobshop")] == "greedy"
    assert b.greedy_arm("cvrp") == 0  # other contexts are untouched


def test_unbiased_step_size_replaces_initial_value():
    b = HeuristicBandit(alpha=0.1, epsilon=0.0)
    b.update("knapsack", 2, 0.7)
    assert b.q["knapsack"][2] == pytest.approx(0.7)


def test_fixed_policies_are_flat_and_learner_is_not():
    st = get_stream("Recurring")
    specs = {j: st.eval_specs(j, 3) for j in range(st.n_phases)}
    table = EvalTable(specs, {j: [evaluate_eval_spec(s) for s in specs[j]] for j in specs})
    row = [table.score(st, j, lambda s: "greedy") for j in range(st.n_phases)]
    m = retention_metrics([row] * st.n_phases, row)
    assert m.bwt == 0.0 and m.fwt == 0.0 and m.forgetting == 0.0
    R, b, trace = run_learner(st, 0, table, sampler="sequential", steps_per_phase=40, pool=8)
    assert len(R) == 4 and len(b) == 4 and len(trace) == 4
    assert R != [b] * 4  # training changed the policy
    assert R[0][0] == R[0][2] and R[1][1] == R[1][3]  # returning phases share their evaluation set
