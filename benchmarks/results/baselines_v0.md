# opsgym v0 baselines (generated)

- seeds: test split, 0..29
- opsgym: 0.1.0 (commit 226a232)
- python: 3.13.15
- ortools: 9.15.6755
- CP-SAT workers: 1
- time limit per solve: 60 s
- wall time: 39 s with 6 processes

Gap is in % of the optimum, over feasible answers only (n = feasible count); reward is over all seeds (infeasible = 0). Mean ± 95% CI (Student t).

| family | difficulty | policy | feasible | gap % (feasible) | reward |
|---|---|---|---|---|---|
| jobshop | easy | random | 30/30 | 38.0 ± 10.5 | 0.620 ± 0.105 |
| jobshop | easy | greedy | 30/30 | 6.7 ± 2.7 | 0.933 ± 0.027 |
| jobshop | easy | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| jobshop | medium | random | 30/30 | 55.1 ± 10.7 | 0.463 ± 0.096 |
| jobshop | medium | greedy | 30/30 | 11.4 ± 2.9 | 0.886 ± 0.029 |
| jobshop | medium | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| jobshop | hard | random | 30/30 | 68.0 ± 8.8 | 0.331 ± 0.081 |
| jobshop | hard | greedy | 30/30 | 14.5 ± 3.0 | 0.855 ± 0.030 |
| jobshop | hard | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| cvrp | easy | random | 30/30 | 27.9 ± 6.8 | 0.721 ± 0.068 |
| cvrp | easy | greedy | 30/30 | 12.9 ± 4.6 | 0.871 ± 0.046 |
| cvrp | easy | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| cvrp | medium | random | 30/30 | 45.7 ± 5.2 | 0.543 ± 0.052 |
| cvrp | medium | greedy | 30/30 | 19.7 ± 3.4 | 0.803 ± 0.034 |
| cvrp | medium | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| cvrp | hard | random | 30/30 | 53.9 ± 5.6 | 0.461 ± 0.056 |
| cvrp | hard | greedy | 30/30 | 26.0 ± 4.5 | 0.740 ± 0.045 |
| cvrp | hard | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| knapsack | easy | random | 30/30 | 29.1 ± 6.7 | 0.709 ± 0.067 |
| knapsack | easy | greedy | 30/30 | 1.6 ± 1.1 | 0.984 ± 0.011 |
| knapsack | easy | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| knapsack | medium | random | 30/30 | 17.6 ± 2.1 | 0.824 ± 0.021 |
| knapsack | medium | greedy | 30/30 | 2.9 ± 1.1 | 0.971 ± 0.011 |
| knapsack | medium | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| knapsack | hard | random | 30/30 | 19.7 ± 2.9 | 0.803 ± 0.029 |
| knapsack | hard | greedy | 30/30 | 3.5 ± 1.7 | 0.965 ± 0.017 |
| knapsack | hard | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| rostering | easy | random | 30/30 | 39.6 ± 12.8 | 0.629 ± 0.102 |
| rostering | easy | greedy | 28/30 | 5.3 ± 2.6 | 0.884 ± 0.093 |
| rostering | easy | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| rostering | medium | random | 29/30 | 66.6 ± 11.0 | 0.343 ± 0.092 |
| rostering | medium | greedy | 25/30 | 6.0 ± 2.2 | 0.783 ± 0.134 |
| rostering | medium | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| rostering | hard | random | 30/30 | 78.8 ± 12.0 | 0.268 ± 0.078 |
| rostering | hard | greedy | 21/30 | 12.6 ± 3.6 | 0.612 ± 0.154 |
| rostering | hard | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| order_batching | easy | random | 30/30 | 18.3 ± 5.6 | 0.817 ± 0.056 |
| order_batching | easy | greedy | 30/30 | 13.1 ± 4.2 | 0.869 ± 0.042 |
| order_batching | easy | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| order_batching | medium | random | 30/30 | 22.2 ± 4.0 | 0.778 ± 0.040 |
| order_batching | medium | greedy | 30/30 | 13.1 ± 4.0 | 0.869 ± 0.040 |
| order_batching | medium | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| order_batching | hard | random | 30/30 | 29.2 ± 4.4 | 0.708 ± 0.044 |
| order_batching | hard | greedy | 30/30 | 11.4 ± 2.4 | 0.886 ± 0.024 |
| order_batching | hard | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| jobshop_repair | easy | random | 30/30 | 35.2 ± 8.9 | 0.648 ± 0.089 |
| jobshop_repair | easy | greedy | 30/30 | 0.7 ± 0.7 | 0.993 ± 0.007 |
| jobshop_repair | easy | noop | 0/30 | n/a | 0.000 ± 0.000 |
| jobshop_repair | easy | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| jobshop_repair | medium | random | 30/30 | 51.7 ± 11.2 | 0.489 ± 0.107 |
| jobshop_repair | medium | greedy | 30/30 | 9.0 ± 3.1 | 0.910 ± 0.031 |
| jobshop_repair | medium | noop | 0/30 | n/a | 0.000 ± 0.000 |
| jobshop_repair | medium | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| jobshop_repair | hard | random | 30/30 | 78.5 ± 8.1 | 0.233 ± 0.071 |
| jobshop_repair | hard | greedy | 30/30 | 20.8 ± 4.0 | 0.792 ± 0.040 |
| jobshop_repair | hard | noop | 0/30 | n/a | 0.000 ± 0.000 |
| jobshop_repair | hard | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| roster_repair | easy | random | 29/30 | 0.2 ± 0.3 | 0.965 ± 0.068 |
| roster_repair | easy | greedy | 29/30 | 0.0 ± 0.0 | 0.967 ± 0.068 |
| roster_repair | easy | noop | 0/30 | n/a | 0.000 ± 0.000 |
| roster_repair | easy | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| roster_repair | medium | random | 17/30 | 1.0 ± 1.0 | 0.561 ± 0.186 |
| roster_repair | medium | greedy | 17/30 | 0.2 ± 0.4 | 0.566 ± 0.188 |
| roster_repair | medium | noop | 0/30 | n/a | 0.000 ± 0.000 |
| roster_repair | medium | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |
| roster_repair | hard | random | 6/30 | 2.4 ± 4.2 | 0.195 ± 0.148 |
| roster_repair | hard | greedy | 7/30 | 0.0 ± 0.0 | 0.233 ± 0.161 |
| roster_repair | hard | noop | 0/30 | n/a | 0.000 ± 0.000 |
| roster_repair | hard | optimum | 30/30 | 0.0 ± 0.0 | 1.000 ± 0.000 |

## Paired comparisons and headroom

Per seed, same task. `greedy - random`: reward difference. `headroom`: optimum reward (1) minus the best non-learned baseline's reward, i.e. what a learner could still gain over greedy or random.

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
