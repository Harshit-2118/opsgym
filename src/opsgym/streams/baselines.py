"""Baselines for streams that need no model training.

* **Fixed policies** (``random``, ``greedy``, ``oracle``): they have no state, so
  their evaluation matrix has identical rows (``R[i][j]`` does not depend on
  ``i``) and ``BWT = 0`` exactly.
* **A toy learning reference** (:class:`HeuristicBandit`): a tabular epsilon-greedy
  bandit that learns, per task family, which of three fixed heuristics to apply.
  It sees only the family name, not the size or the constraints, so tasks from
  different phases share table entries, and it uses a constant step size, so
  recent phases overwrite older estimates. It can therefore genuinely forget.
  It is a toy: it exists to make the retention metrics show non-trivial values,
  not as a method.

The heuristics ("arms") are the same for every family:

* ``random``: one random construction (``Family.random_solution``);
* ``greedy``: the family's greedy heuristic (``Family.heuristic``);
* ``sample32``: the best of 32 random constructions, ranked by the family's
  checker (feasibility, then objective). It never sees the reference.

Every arm is deterministic given the task, so its reward on a task is computed once.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence

from ..api import gap_of, reward_of, verify
from ..core import DEFAULT_TIME_LIMIT, Reference, Task, derive_seed, get_family, make_rng
from . import seal
from .spec import Stream, TaskSpec

ARMS = ("random", "greedy", "sample32")
SAMPLES = 32


def arm_solution(task: Task, arm: str, salt: str = "") -> Dict:
    fam = get_family(task.family)
    if arm == "greedy":
        return fam.heuristic(task.instance)
    if arm == "random":
        return fam.random_solution(task.instance, make_rng("opsgym-streams-arm", "random", salt, task.id))
    if arm == "sample32":
        best, best_obj, last = None, None, None
        for k in range(SAMPLES):
            sol = fam.random_solution(task.instance, make_rng("opsgym-streams-arm", "sample", salt, task.id, k))
            last = sol
            c = fam.check(task.instance, sol)
            if c.feasible and (best_obj is None or (c.objective < best_obj if task.sense == "min" else c.objective > best_obj)):
                best, best_obj = sol, c.objective
        return best if best is not None else last
    raise ValueError(f"unknown arm {arm!r}; choose one of {ARMS}")


def reward_against(task: Task, solution: Dict, reference: Reference) -> float:
    """The linear verifier reward of ``solution`` against a known reference."""
    c = get_family(task.family).check(task.instance, solution)
    if not c.feasible:
        return 0.0
    return reward_of("linear", True, gap_of(task.sense, c.objective, reference.objective))


def arm_rewards(task: Task, time_limit: float = DEFAULT_TIME_LIMIT) -> Dict[str, float]:
    """Reward of every arm on ``task`` (solves the reference once)."""
    ref = task.solve(time_limit)
    return {a: reward_against(task, arm_solution(task, a), ref) for a in ARMS}


def oracle_reward(task: Task, time_limit: float = DEFAULT_TIME_LIMIT) -> float:
    """The reward of the reference solution, scored by the verifier (1.0 when proven)."""
    ref = task.solve(time_limit)
    return float(verify(task, ref.solution).reward)


def phase_score(stream: Stream, phase: int, rewards: Dict[str, List[float]]) -> float:
    """Weighted mean over components of the mean reward per component."""
    comps = stream.phases[phase].components
    total = sum(c.weight for c in comps)
    return sum(c.weight * sum(rewards[c.key]) / len(rewards[c.key]) for c in comps) / total


class HeuristicBandit:
    """Tabular epsilon-greedy bandit over :data:`ARMS`, keyed by family.

    ``Q[context][arm]`` starts at 0; ties break towards the lowest arm index, so
    the untrained policy plays ``random``. Each update is
    ``Q <- Q + beta * (reward - Q)`` with the unbiased constant step size of
    Sutton and Barto (2018, section 2.7): ``o <- o + alpha * (1 - o)`` (``o``
    starts at 0) and ``beta = alpha / o``. The first update therefore replaces the
    initial 0, and later updates weight recent rewards by ``alpha``: estimates
    track the current phase, which is what lets the bandit forget.
    """

    def __init__(self, alpha: float = 0.1, epsilon: float = 0.2, seed: int = 0, context: str = "family") -> None:
        if context not in ("family", "none"):
            raise ValueError("context must be 'family' or 'none'")
        self.alpha, self.epsilon, self.context = alpha, epsilon, context
        self.q: Dict[str, List[float]] = {}
        self._o: Dict[str, List[float]] = {}
        self._rng = random.Random(derive_seed("opsgym-streams-bandit", seed))

    def key(self, family: str) -> str:
        return family if self.context == "family" else "*"

    def greedy_arm(self, family: str) -> int:
        q = self.q.get(self.key(family), [0.0] * len(ARMS))
        return max(range(len(ARMS)), key=lambda a: (q[a], -a))

    def act(self, family: str, explore: bool = True) -> int:
        if explore and self._rng.random() < self.epsilon:
            return self._rng.randrange(len(ARMS))
        return self.greedy_arm(family)

    def update(self, family: str, arm: int, reward: float) -> None:
        k = self.key(family)
        q = self.q.setdefault(k, [0.0] * len(ARMS))
        o = self._o.setdefault(k, [0.0] * len(ARMS))
        o[arm] += self.alpha * (1.0 - o[arm])
        q[arm] += (self.alpha / o[arm]) * (reward - q[arm])

    def policy(self) -> Dict[str, str]:
        return {k: ARMS[max(range(len(ARMS)), key=lambda a: (q[a], -a))] for k, q in sorted(self.q.items())}


@dataclass
class EvalTable:
    """Arm and oracle rewards on every evaluation task of a stream, by phase."""

    specs: Dict[int, List[TaskSpec]]
    arms: Dict[int, List[Dict[str, float]]]

    def score(self, stream: Stream, phase: int, choose) -> float:
        """Phase score of a policy ``choose(spec) -> arm name``."""
        by_comp: Dict[str, List[float]] = {}
        for spec, rewards in zip(self.specs[phase], self.arms[phase]):
            by_comp.setdefault(spec.component, []).append(rewards[choose(spec)])
        return phase_score(stream, phase, by_comp)


def evaluate_eval_spec(
    spec: TaskSpec, random_salts: Sequence[str] = (), time_limit: float = DEFAULT_TIME_LIMIT
) -> Dict[str, float]:
    """Everything the stream benchmark needs from one evaluation task: each arm's
    reward, the oracle's reward, and the fixed random policy's reward for each salt
    (one salt per stream seed)."""
    task = spec.task()
    out = arm_rewards(task, time_limit)
    out["oracle"] = oracle_reward(task, time_limit)
    ref = task.solve(time_limit)
    fam = get_family(task.family)
    for salt in random_salts:
        sol = fam.random_solution(task.instance, make_rng("opsgym-streams-random-policy", salt, task.id))
        out[f"random@{salt}"] = reward_against(task, sol, ref)
    return out


def run_learner(
    stream: Stream,
    stream_seed: int,
    table: EvalTable,
    sampler: str = "sequential",
    steps_per_phase: int = 150,
    pool: Optional[int] = 32,
    alpha: float = 0.1,
    epsilon: float = 0.2,
    train_cache: Optional[Dict[str, Dict[str, float]]] = None,
    time_limit: float = DEFAULT_TIME_LIMIT,
):
    """Train a :class:`HeuristicBandit` through ``stream`` with ``sampler`` and
    return ``(R, b, trace)``. Training runs under ``seal.sealed()``: any read of an
    evaluation set raises. Evaluation uses the precomputed ``table`` only."""
    from .sampler import StreamFeed

    T = stream.n_phases
    learner = HeuristicBandit(alpha=alpha, epsilon=epsilon, seed=derive_seed(stream.name, stream_seed, sampler) % 2**31)
    cache = {} if train_cache is None else train_cache

    def evaluate() -> List[float]:
        return [table.score(stream, j, lambda s: ARMS[learner.greedy_arm(s.family)]) for j in range(T)]

    b = evaluate()
    feed = StreamFeed(stream, stream_seed, sampler=sampler, pool=pool)
    R: List[List[float]] = []
    trace: List[Dict] = []
    for i in range(T):
        feed.set_phase(i)
        counts: Dict[str, int] = {}
        with seal.sealed():
            for _ in range(steps_per_phase):
                spec = next(feed)
                key = spec.to_json()
                if key not in cache:
                    cache[key] = arm_rewards(spec.task(), time_limit)
                arm = learner.act(spec.family, explore=True)
                r = cache[key][ARMS[arm]]
                learner.update(spec.family, arm, r)
                feed.update(spec, r)
                counts[spec.domain] = counts.get(spec.domain, 0) + 1
        R.append(evaluate())
        trace.append({"phase": i, "domain_counts": counts, "policy": learner.policy()})
    return R, b, trace
