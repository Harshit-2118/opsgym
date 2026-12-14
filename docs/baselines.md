# Baselines

Non-learned reference results for every opsgym family and difficulty: a random
baseline, a greedy heuristic, and the exact solver optimum. They are measured on the
first 30 seeds of the test split. Every number on this page comes from
[`benchmarks/results/baselines_v0.csv`](../benchmarks/results/baselines_v0.csv)
(one row per family, difficulty, seed and policy), produced by
[`benchmarks/benchmark.py`](../benchmarks/benchmark.py). The generated summary is
[`baselines_v0.md`](../benchmarks/results/baselines_v0.md). The tasks, baselines
and reward are specified in [`tasks.md`](tasks.md).

## Summary

**Every reference is a proven optimum.** CP-SAT or exact dynamic programming proved
optimality on all 630 instances (7 families × 3 difficulties × 30 seeds). The
optimum row therefore has gap 0 and reward 1 by construction, and every gap below is
measured against a certified optimum.

Feasibility count, gap to the optimum in % (mean ± 95% CI, over feasible answers
only) and greedy reward (mean ± 95% CI over all 30 seeds, infeasible = 0):

| family | difficulty | random: feasible | random: gap % | greedy: feasible | greedy: gap % | greedy: reward |
|---|---|---|---|---|---|---|
| jobshop | easy | 30/30 | 38.0 ± 10.5 | 30/30 | 6.7 ± 2.7 | 0.933 ± 0.027 |
| jobshop | medium | 30/30 | 55.1 ± 10.7 | 30/30 | 11.4 ± 2.9 | 0.886 ± 0.029 |
| jobshop | hard | 30/30 | 68.0 ± 8.8 | 30/30 | 14.5 ± 3.0 | 0.855 ± 0.030 |
| cvrp | easy | 30/30 | 27.9 ± 6.8 | 30/30 | 12.9 ± 4.6 | 0.871 ± 0.046 |
| cvrp | medium | 30/30 | 45.7 ± 5.2 | 30/30 | 19.7 ± 3.4 | 0.803 ± 0.034 |
| cvrp | hard | 30/30 | 53.9 ± 5.6 | 30/30 | 26.0 ± 4.5 | 0.740 ± 0.045 |
| knapsack | easy | 30/30 | 29.1 ± 6.7 | 30/30 | 1.6 ± 1.1 | 0.984 ± 0.011 |
| knapsack | medium | 30/30 | 17.6 ± 2.1 | 30/30 | 2.9 ± 1.1 | 0.971 ± 0.011 |
| knapsack | hard | 30/30 | 19.7 ± 2.9 | 30/30 | 3.5 ± 1.7 | 0.965 ± 0.017 |
| rostering | easy | 30/30 | 39.6 ± 12.8 | 28/30 | 5.3 ± 2.6 | 0.884 ± 0.093 |
| rostering | medium | 29/30 | 66.6 ± 11.0 | 25/30 | 6.0 ± 2.2 | 0.783 ± 0.134 |
| rostering | hard | 30/30 | 78.8 ± 12.0 | 21/30 | 12.6 ± 3.6 | 0.612 ± 0.154 |
| order_batching | easy | 30/30 | 18.3 ± 5.6 | 30/30 | 13.1 ± 4.2 | 0.869 ± 0.042 |
| order_batching | medium | 30/30 | 22.2 ± 4.0 | 30/30 | 13.1 ± 4.0 | 0.869 ± 0.040 |
| order_batching | hard | 30/30 | 29.2 ± 4.4 | 30/30 | 11.4 ± 2.4 | 0.886 ± 0.024 |
| jobshop_repair | easy | 30/30 | 35.2 ± 8.9 | 30/30 | 0.7 ± 0.7 | 0.993 ± 0.007 |
| jobshop_repair | medium | 30/30 | 51.7 ± 11.2 | 30/30 | 9.0 ± 3.1 | 0.910 ± 0.031 |
| jobshop_repair | hard | 30/30 | 78.5 ± 8.1 | 30/30 | 20.8 ± 4.0 | 0.792 ± 0.040 |
| roster_repair | easy | 29/30 | 0.2 ± 0.3 | 29/30 | 0.0 ± 0.0 | 0.967 ± 0.068 |
| roster_repair | medium | 17/30 | 1.0 ± 1.0 | 17/30 | 0.2 ± 0.4 | 0.566 ± 0.188 |
| roster_repair | hard | 6/30 | 2.4 ± 4.2 | 7/30 | 0.0 ± 0.0 | 0.233 ± 0.161 |

What the numbers say:

- **Greedy has a higher mean reward than random in every cell.** The paired
  difference is significant (its 95% CI excludes zero) everywhere except
  `order_batching` easy (0.052 ± 0.063) and the three `roster_repair` cells, where
  both baselines use the same direct-substitution repair
  ([paired comparisons](#paired-comparisons-and-headroom)). Gaps widen with
  difficulty in `jobshop`, `cvrp`, `rostering` and `jobshop_repair`.
- **Headroom over the best baseline is largest** in `roster_repair` hard (0.77 reward),
  `roster_repair` medium (0.43), `rostering` hard (0.39), `cvrp` hard (0.26) and
  `jobshop_repair` hard (0.21). These are the cells where a learner has the most to
  gain over simple constructions.
- **Feasibility is the hard part in rostering and roster repair.**
  - The greedy rostering construction gets stuck on 2, 5 and 9 of 30 instances
    (easy, medium, hard). The randomised construction with up to 100 restarts
    finds a feasible roster on 89 of 90, but at a 40–79% gap.
  - In `roster_repair`, the greedy and random repairs both use direct substitution
    only. They succeed on 29, 17 and 7 of 30 instances (greedy) and 29, 17 and 6
    (random), and when they succeed they are near-optimal (mean gap 0.0–2.4%).
  - The failures are the instances whose absences need a swap chain, which medium
    and hard deliberately prefer ([`tasks.md#roster_repair`](tasks.md#roster_repair)).
- **Flagged as near-saturated by the greedy heuristic**, so these cells
  discriminate only weak policies:
  - `knapsack`, every difficulty: greedy gap 1.6–3.5%, headroom ≤ 0.035;
  - `jobshop_repair` easy: right-shift repair has gap 0.7%, headroom 0.007;
  - `roster_repair` easy: greedy is optimal on all 29 instances where it is
    feasible.

  They remain useful as easy curriculum stages and as tests of whether a model
  follows the rules at all. They are not evidence of reasoning ability on their own.
- **The no-op repair is infeasible on all 180 repair instances**. This confirms that
  every injected disruption breaks the plan it is applied to.
- **No language model has been evaluated yet.** An optional run with a small local
  open model was skipped because the shared benchmark machine was heavily loaded
  (load average around 60 on 24 cores). Model results will be added from committed
  runs only.

## Paired comparisons and headroom

The same tasks for every policy, paired by seed. Values are reward differences,
mean ± 95% CI. `greedy - random` is the paired difference. `headroom` is the optimum's
reward (1) minus the better baseline's reward: what a learner can still gain over
the best non-learned constructions measured here. It is an upper bound on
improvement, because the optimum is certified.

| family | difficulty | greedy - random (reward) | headroom over best baseline (reward) | best baseline |
|---|---|---|---|---|
| jobshop | easy | 0.314 ± 0.110 | 0.067 ± 0.027 | greedy |
| jobshop | medium | 0.423 ± 0.099 | 0.114 ± 0.029 | greedy |
| jobshop | hard | 0.524 ± 0.081 | 0.145 ± 0.030 | greedy |
| cvrp | easy | 0.150 ± 0.062 | 0.129 ± 0.046 | greedy |
| cvrp | medium | 0.261 ± 0.060 | 0.197 ± 0.034 | greedy |
| cvrp | hard | 0.279 ± 0.054 | 0.260 ± 0.045 | greedy |
| knapsack | easy | 0.275 ± 0.066 | 0.016 ± 0.011 | greedy |
| knapsack | medium | 0.147 ± 0.022 | 0.029 ± 0.011 | greedy |
| knapsack | hard | 0.162 ± 0.033 | 0.035 ± 0.017 | greedy |
| rostering | easy | 0.255 ± 0.148 | 0.116 ± 0.093 | greedy |
| rostering | medium | 0.441 ± 0.151 | 0.217 ± 0.134 | greedy |
| rostering | hard | 0.343 ± 0.165 | 0.388 ± 0.154 | greedy |
| order_batching | easy | 0.052 ± 0.063 | 0.131 ± 0.042 | greedy |
| order_batching | medium | 0.091 ± 0.053 | 0.131 ± 0.040 | greedy |
| order_batching | hard | 0.177 ± 0.045 | 0.114 ± 0.024 | greedy |
| jobshop_repair | easy | 0.345 ± 0.090 | 0.007 ± 0.007 | greedy |
| jobshop_repair | medium | 0.420 ± 0.115 | 0.090 ± 0.031 | greedy |
| jobshop_repair | hard | 0.559 ± 0.079 | 0.208 ± 0.040 | greedy |
| roster_repair | easy | 0.002 ± 0.003 | 0.033 ± 0.068 | greedy |
| roster_repair | medium | 0.005 ± 0.006 | 0.434 ± 0.188 | greedy |
| roster_repair | hard | 0.038 ± 0.068 | 0.767 ± 0.161 | greedy |

## Reference solves

| | |
|---|---|
| solver | CP-SAT (`jobshop`, `rostering`, both repair families) or exact DP (`cvrp`, `knapsack`, `order_batching`) |
| CP-SAT settings | 1 worker, `random_seed = 0`, `linearization_level = 2`, 60 s wall-clock limit |

Solve times were measured on a shared machine under heavy load, with 6 benchmark
processes in parallel, so treat them as indicative only:

| family | difficulty | proven optimal | median s | max s |
|---|---|---|---|---|
| jobshop | easy | 30/30 | 0.00 | 0.22 |
| jobshop | medium | 30/30 | 0.02 | 0.47 |
| jobshop | hard | 30/30 | 0.22 | 8.85 |
| cvrp | easy | 30/30 | 0.00 | 0.02 |
| cvrp | medium | 30/30 | 0.01 | 0.01 |
| cvrp | hard | 30/30 | 0.10 | 0.65 |
| knapsack | easy | 30/30 | 0.00 | 0.00 |
| knapsack | medium | 30/30 | 0.00 | 0.00 |
| knapsack | hard | 30/30 | 0.06 | 2.93 |
| rostering | easy | 30/30 | 0.00 | 0.16 |
| rostering | medium | 30/30 | 0.01 | 0.38 |
| rostering | hard | 30/30 | 0.02 | 2.46 |
| order_batching | easy | 30/30 | 0.00 | 0.00 |
| order_batching | medium | 30/30 | 0.00 | 0.28 |
| order_batching | hard | 30/30 | 0.12 | 11.66 |
| jobshop_repair | easy | 30/30 | 0.00 | 0.66 |
| jobshop_repair | medium | 30/30 | 0.01 | 0.03 |
| jobshop_repair | hard | 30/30 | 0.13 | 6.81 |
| roster_repair | easy | 30/30 | 0.00 | 0.05 |
| roster_repair | medium | 30/30 | 0.01 | 1.65 |
| roster_repair | hard | 30/30 | 0.03 | 1.92 |

## Method

- **Tasks.** `opsgym.generate(family, seed, difficulty)` for all 7 families, the 3
  difficulty presets, and seeds 0–29 (the first 30 test-split seeds). That gives
  n = 30 per cell, and every policy sees the same 30 tasks.
- **Policies** (defined in [`tasks.md`](tasks.md)):
  - `random`: the family's random baseline. Its RNG is seeded with
    `sha256("benchmark-random:<family>:<difficulty>:<seed>")`, so it is reproducible.
  - `greedy`: the family's greedy heuristic.
  - `noop`: repair families only; resubmit the broken plan.
  - `optimum`: the reference solution.
- **Scoring.** Every answer goes through `opsgym.verify` with the default `linear`
  reward: 0 if infeasible, else `max(0, 1 − gap)`.
- **Statistics.** Mean ± 95% confidence interval, Student t with n − 1 degrees of
  freedom. Gaps are averaged over feasible answers only, so the feasible count is
  reported beside them. Rewards are averaged over all seeds. Paired differences are
  taken per seed.
- **Code version.** The generated summary records the commit (`226a232`), Python
  3.13.15 and OR-Tools 9.15.6755. All columns except `solve_seconds` are
  deterministic. CI recomputes seeds 0–1 for every family and difficulty on a fresh
  runner and checks that they match the committed CSV exactly
  (`--check-committed`).

Reproduce:

```bash
pip install -e .
python benchmarks/benchmark.py --seeds 30 --jobs 6            # about 40 s here with 6 processes
python benchmarks/benchmark.py --seeds 2 --check-committed    # what CI runs
```
