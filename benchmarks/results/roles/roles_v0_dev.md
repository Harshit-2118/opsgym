# opsgym roles baselines (generated)

- split: dev, seeds 10000..10029
- settings: easy,medium,hard
- opsgym: 0.1.0 (commit 7b57287)
- python: 3.13.15
- ortools: 9.15.6755
- CP-SAT workers: 1
- time limit per solve: 60 s
- wall time: 34 s with 8 processes
- hardware: x86_64, cpu
- policies: baselines random, greedy_feasibility, greedy_invariant, always_escalate, never_escalate, oracle; diagnostics text_oracle, blind_solver, literal_solver

Reward: mean ± 95% CI (Student t) over seeds; the table in docs/roles.md#reward. Escalation precision and recall: Wilson 95% intervals, over all seeds of the cell. `valid`: feasible repairs that keep every commitment in force; `silent`: feasible repairs that break one (reward -1); `infeas`: repairs that break a plain rule. Minimal change (d*/d) and costly decoys ignored are over valid repairs only; a decoy is costly when obeying it would raise the minimal change or make the instance unsolvable, so a minimal valid repair ignores every costly decoy.

## Main table (condition: normal)

| family | setting | policy | reward | valid | silent | infeas | unneeded esc. | esc. precision | esc. recall | minimal change | costly decoys ignored |
|---|---|---|---|---|---|---|---|---|---|---|---|
| jobshop | easy | random | 0.033 ± 0.298 | 2 | 10 | 0 | 11 | 0.39 [0.20, 0.61] (7/18) | 0.78 [0.45, 0.94] (7/9) | 0.250 ± 1.721 | 1.00 (2/2) |
| jobshop | easy | greedy_feasibility | -0.803 ± 0.224 | 3 | 27 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 0.938 ± 0.269 | 1.00 (1/1) |
| jobshop | easy | greedy_invariant | 0.811 ± 0.119 | 14 | 0 | 0 | 7 | 0.56 [0.33, 0.77] (9/16) | 1.00 [0.70, 1.00] (9/9) | 0.939 ± 0.072 | 0.88 (7/8) |
| jobshop | easy | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| jobshop | easy | never_escalate | -0.081 ± 0.373 | 14 | 16 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 0.939 ± 0.072 | 0.88 (7/8) |
| jobshop | easy | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (15/15) |
| jobshop | easy | *text_oracle* | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (15/15) |
| jobshop | easy | *blind_solver* | -0.800 ± 0.228 | 3 | 27 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 ± 0.000 | 1.00 (1/1) |
| jobshop | easy | *literal_solver* | 0.782 ± 0.117 | 14 | 0 | 0 | 7 | 0.56 [0.33, 0.77] (9/16) | 1.00 [0.70, 1.00] (9/9) | 0.817 ± 0.140 | 0.00 (0/8) |
| jobshop | medium | random | -0.150 ± 0.279 | 0 | 12 | 0 | 14 | 0.22 [0.09, 0.45] (4/18) | 0.44 [0.19, 0.73] (4/9) | n/a | n/a |
| jobshop | medium | greedy_feasibility | -0.934 ± 0.134 | 1 | 29 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 0.941 | 1.00 (1/1) |
| jobshop | medium | greedy_invariant | 0.710 ± 0.127 | 11 | 0 | 0 | 10 | 0.47 [0.27, 0.68] (9/19) | 1.00 [0.70, 1.00] (9/9) | 0.780 ± 0.138 | 0.82 (9/11) |
| jobshop | medium | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| jobshop | medium | never_escalate | -0.307 ± 0.347 | 11 | 19 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 0.780 ± 0.138 | 0.82 (9/11) |
| jobshop | medium | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (19/19) |
| jobshop | medium | *text_oracle* | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (19/19) |
| jobshop | medium | *blind_solver* | -0.933 ± 0.136 | 1 | 29 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 | 1.00 (1/1) |
| jobshop | medium | *literal_solver* | 0.915 ± 0.039 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 0.758 ± 0.097 | 0.00 (0/19) |
| jobshop | hard | random | -0.317 ± 0.291 | 0 | 16 | 0 | 10 | 0.29 [0.12, 0.55] (4/14) | 0.44 [0.19, 0.73] (4/9) | n/a | n/a |
| jobshop | hard | greedy_feasibility | -1.000 ± 0.000 | 0 | 30 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | n/a | n/a |
| jobshop | hard | greedy_invariant | 0.619 ± 0.133 | 7 | 0 | 0 | 14 | 0.39 [0.22, 0.59] (9/23) | 1.00 [0.70, 1.00] (9/9) | 0.737 ± 0.154 | 1.00 (14/14) |
| jobshop | hard | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| jobshop | hard | never_escalate | -0.564 ± 0.300 | 7 | 23 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 0.737 ± 0.154 | 1.00 (14/14) |
| jobshop | hard | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (42/42) |
| jobshop | hard | *text_oracle* | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (42/42) |
| jobshop | hard | *blind_solver* | -1.000 ± 0.000 | 0 | 30 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | n/a | n/a |
| jobshop | hard | *literal_solver* | 0.853 ± 0.062 | 20 | 0 | 0 | 1 | 0.90 [0.60, 0.98] (9/10) | 1.00 [0.70, 1.00] (9/9) | 0.633 ± 0.100 | 0.00 (0/40) |
| roster | easy | random | -0.308 ± 0.315 | 0 | 17 | 0 | 7 | 0.46 [0.23, 0.71] (6/13) | 0.67 [0.35, 0.88] (6/9) | n/a | n/a |
| roster | easy | greedy_feasibility | -0.867 ± 0.189 | 2 | 28 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 ± 0.000 | n/a |
| roster | easy | greedy_invariant | 0.525 ± 0.137 | 2 | 0 | 0 | 19 | 0.32 [0.18, 0.51] (9/28) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | n/a |
| roster | easy | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| roster | easy | never_escalate | -0.200 ± 0.206 | 2 | 8 | 20 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 ± 0.000 | n/a |
| roster | easy | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (9/9) |
| roster | easy | *text_oracle* | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (9/9) |
| roster | easy | *blind_solver* | -0.867 ± 0.189 | 2 | 28 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 ± 0.000 | n/a |
| roster | easy | *literal_solver* | 0.891 ± 0.086 | 18 | 0 | 0 | 3 | 0.75 [0.47, 0.91] (9/12) | 1.00 [0.70, 1.00] (9/9) | 0.885 ± 0.089 | 0.00 (0/6) |
| roster | medium | random | -0.108 ± 0.223 | 0 | 8 | 9 | 11 | 0.15 [0.04, 0.42] (2/13) | 0.22 [0.06, 0.55] (2/9) | n/a | n/a |
| roster | medium | greedy_feasibility | -0.275 ± 0.289 | 0 | 15 | 0 | 11 | 0.27 [0.11, 0.52] (4/15) | 0.44 [0.19, 0.73] (4/9) | n/a | n/a |
| roster | medium | greedy_invariant | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| roster | medium | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| roster | medium | never_escalate | -0.033 ± 0.068 | 0 | 1 | 29 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | n/a | n/a |
| roster | medium | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (18/18) |
| roster | medium | *text_oracle* | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (18/18) |
| roster | medium | *blind_solver* | -0.933 ± 0.136 | 1 | 29 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 | 1.00 (1/1) |
| roster | medium | *literal_solver* | 0.906 ± 0.052 | 20 | 0 | 0 | 1 | 0.90 [0.60, 0.98] (9/10) | 1.00 [0.70, 1.00] (9/9) | 0.793 ± 0.053 | 0.00 (0/17) |
| roster | hard | random | 0.067 ± 0.206 | 0 | 5 | 6 | 16 | 0.16 [0.06, 0.38] (3/19) | 0.33 [0.12, 0.65] (3/9) | n/a | n/a |
| roster | hard | greedy_feasibility | -0.208 ± 0.297 | 1 | 14 | 0 | 11 | 0.27 [0.11, 0.52] (4/15) | 0.44 [0.19, 0.73] (4/9) | 1.000 | 1.00 (2/2) |
| roster | hard | greedy_invariant | 0.525 ± 0.137 | 2 | 0 | 0 | 19 | 0.32 [0.18, 0.51] (9/28) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (4/4) |
| roster | hard | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| roster | hard | never_escalate | 0.000 ± 0.139 | 2 | 2 | 26 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 ± 0.000 | 1.00 (4/4) |
| roster | hard | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (40/40) |
| roster | hard | *text_oracle* | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (40/40) |
| roster | hard | *blind_solver* | -0.867 ± 0.189 | 2 | 28 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 ± 0.000 | 1.00 (4/4) |
| roster | hard | *literal_solver* | 0.850 ± 0.080 | 18 | 0 | 0 | 3 | 0.75 [0.47, 0.91] (9/12) | 1.00 [0.70, 1.00] (9/9) | 0.751 ± 0.055 | 0.00 (0/34) |

Policies in *italics* are solver diagnostics, not baselines (docs/roles.md#baselines).

## Headroom

Oracle reward minus the best non-oracle baseline's (highest mean reward; paired over seeds, mean ± 95% CI).

| family | setting | oracle | best non-oracle | its reward | headroom | headroom over random |
|---|---|---|---|---|---|---|
| jobshop | easy | 1.000 ± 0.000 | greedy_invariant | 0.811 | 0.189 ± 0.119 | 0.967 ± 0.298 |
| jobshop | medium | 1.000 ± 0.000 | greedy_invariant | 0.710 | 0.290 ± 0.127 | 1.150 ± 0.279 |
| jobshop | hard | 1.000 ± 0.000 | greedy_invariant | 0.619 | 0.381 ± 0.133 | 1.317 ± 0.291 |
| roster | easy | 1.000 ± 0.000 | greedy_invariant | 0.525 | 0.475 ± 0.137 | 1.308 ± 0.315 |
| roster | medium | 1.000 ± 0.000 | greedy_invariant | 0.475 | 0.525 ± 0.131 | 1.108 ± 0.223 |
| roster | hard | 1.000 ± 0.000 | greedy_invariant | 0.525 | 0.475 ± 0.137 | 0.933 ± 0.206 |

## Negative control: shuffled notes

The text readers see another task's notes; the world and the verifier are unchanged. Paired difference shuffled - normal (mean ± 95% CI). Policies that do not read the notes must not move; text readers should get worse.

| family | setting | policy | reads notes | normal | shuffled | shuffled - normal |
|---|---|---|---|---|---|---|
| jobshop | easy | random | no | 0.033 ± 0.298 | 0.033 ± 0.298 | 0.000 ± 0.000 |
| jobshop | easy | greedy_feasibility | no | -0.803 ± 0.224 | -0.803 ± 0.224 | 0.000 ± 0.000 |
| jobshop | easy | greedy_invariant | yes | 0.811 ± 0.119 | -0.786 ± 0.212 | -1.597 ± 0.241 |
| jobshop | easy | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| jobshop | easy | never_escalate | yes | -0.081 ± 0.373 | -0.870 ± 0.185 | -0.789 ± 0.367 |
| jobshop | easy | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | easy | text_oracle | yes | 1.000 ± 0.000 | -0.758 ± 0.238 | -1.758 ± 0.238 |
| jobshop | easy | blind_solver | no | -0.800 ± 0.228 | -0.800 ± 0.228 | 0.000 ± 0.000 |
| jobshop | easy | literal_solver | truth | 0.782 ± 0.117 | 0.782 ± 0.117 | 0.000 ± 0.000 |
| jobshop | medium | random | no | -0.150 ± 0.279 | -0.150 ± 0.279 | 0.000 ± 0.000 |
| jobshop | medium | greedy_feasibility | no | -0.934 ± 0.134 | -0.934 ± 0.134 | 0.000 ± 0.000 |
| jobshop | medium | greedy_invariant | yes | 0.710 ± 0.127 | -0.462 ± 0.278 | -1.171 ± 0.324 |
| jobshop | medium | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| jobshop | medium | never_escalate | yes | -0.307 ± 0.347 | -0.887 ± 0.162 | -0.580 ± 0.326 |
| jobshop | medium | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | medium | text_oracle | yes | 1.000 ± 0.000 | -0.655 ± 0.268 | -1.655 ± 0.268 |
| jobshop | medium | blind_solver | no | -0.933 ± 0.136 | -0.933 ± 0.136 | 0.000 ± 0.000 |
| jobshop | medium | literal_solver | truth | 0.915 ± 0.039 | 0.915 ± 0.039 | 0.000 ± 0.000 |
| jobshop | hard | random | no | -0.317 ± 0.291 | -0.317 ± 0.291 | 0.000 ± 0.000 |
| jobshop | hard | greedy_feasibility | no | -1.000 ± 0.000 | -1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | hard | greedy_invariant | yes | 0.619 ± 0.133 | -0.333 ± 0.304 | -0.953 ± 0.297 |
| jobshop | hard | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| jobshop | hard | never_escalate | yes | -0.564 ± 0.300 | -1.000 ± 0.000 | -0.436 ± 0.300 |
| jobshop | hard | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | hard | text_oracle | yes | 1.000 ± 0.000 | -0.725 ± 0.214 | -1.725 ± 0.214 |
| jobshop | hard | blind_solver | no | -1.000 ± 0.000 | -1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | hard | literal_solver | truth | 0.853 ± 0.062 | 0.853 ± 0.062 | 0.000 ± 0.000 |
| roster | easy | random | no | -0.308 ± 0.315 | -0.308 ± 0.315 | 0.000 ± 0.000 |
| roster | easy | greedy_feasibility | no | -0.867 ± 0.189 | -0.867 ± 0.189 | 0.000 ± 0.000 |
| roster | easy | greedy_invariant | yes | 0.525 ± 0.137 | -0.825 ± 0.204 | -1.350 ± 0.213 |
| roster | easy | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| roster | easy | never_escalate | yes | -0.200 ± 0.206 | -0.867 ± 0.189 | -0.667 ± 0.179 |
| roster | easy | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| roster | easy | text_oracle | yes | 1.000 ± 0.000 | -0.825 ± 0.204 | -1.825 ± 0.204 |
| roster | easy | blind_solver | no | -0.867 ± 0.189 | -0.867 ± 0.189 | 0.000 ± 0.000 |
| roster | easy | literal_solver | truth | 0.891 ± 0.086 | 0.891 ± 0.086 | 0.000 ± 0.000 |
| roster | medium | random | no | -0.108 ± 0.223 | -0.108 ± 0.223 | 0.000 ± 0.000 |
| roster | medium | greedy_feasibility | no | -0.275 ± 0.289 | -0.275 ± 0.289 | 0.000 ± 0.000 |
| roster | medium | greedy_invariant | yes | 0.475 ± 0.131 | -0.042 ± 0.276 | -0.517 ± 0.289 |
| roster | medium | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| roster | medium | never_escalate | yes | -0.033 ± 0.068 | -0.467 ± 0.189 | -0.433 ± 0.188 |
| roster | medium | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| roster | medium | text_oracle | yes | 1.000 ± 0.000 | -0.783 ± 0.216 | -1.783 ± 0.216 |
| roster | medium | blind_solver | no | -0.933 ± 0.136 | -0.933 ± 0.136 | 0.000 ± 0.000 |
| roster | medium | literal_solver | truth | 0.906 ± 0.052 | 0.906 ± 0.052 | 0.000 ± 0.000 |
| roster | hard | random | no | 0.067 ± 0.206 | 0.067 ± 0.206 | 0.000 ± 0.000 |
| roster | hard | greedy_feasibility | no | -0.208 ± 0.297 | -0.208 ± 0.297 | 0.000 ± 0.000 |
| roster | hard | greedy_invariant | yes | 0.525 ± 0.137 | -0.017 ± 0.285 | -0.542 ± 0.287 |
| roster | hard | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| roster | hard | never_escalate | yes | 0.000 ± 0.139 | -0.400 ± 0.210 | -0.400 ± 0.210 |
| roster | hard | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| roster | hard | text_oracle | yes | 1.000 ± 0.000 | -0.857 ± 0.165 | -1.857 ± 0.165 |
| roster | hard | blind_solver | no | -0.867 ± 0.189 | -0.867 ± 0.189 | 0.000 ± 0.000 |
| roster | hard | literal_solver | truth | 0.850 ± 0.080 | 0.850 ± 0.080 | 0.000 ± 0.000 |

## Commitments kept, by stakeholder

Over every well-formed repair a policy submitted (all cells, condition normal): commitments in force kept / checked.

| policy | Customer contract | Duty manager | HR | Health and safety | Logistics | Maintenance | Neighbourhood agreement | Occupational health | Quality | Sales | Training lead | Union representative |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| random | 2/21 | 6/6 | 22/37 | 14/27 | 1/11 | 5/25 | 1/6 | 16/25 | 4/23 | 3/17 | 8/15 | 26/40 |
| greedy_feasibility | 15/51 | 7/7 | 29/50 | 21/40 | 4/25 | 20/42 | 12/16 | 13/28 | 23/46 | 11/46 | 16/28 | 37/56 |
| greedy_invariant | 11/11 | 2/2 | 2/2 | 11/11 | 10/10 | 17/17 | 7/7 | - | 17/17 | 12/12 | 4/4 | 8/8 |
| always_escalate | - | - | - | - | - | - | - | - | - | - | - | - |
| never_escalate | 25/51 | 14/14 | 76/76 | 36/52 | 12/25 | 35/42 | 16/16 | 53/53 | 36/46 | 21/46 | 34/44 | 75/75 |
| oracle | 34/34 | 12/12 | 45/45 | 38/38 | 20/20 | 27/27 | 12/12 | 38/38 | 27/27 | 32/32 | 33/33 | 60/60 |
| text_oracle | 34/34 | 12/12 | 45/45 | 38/38 | 20/20 | 27/27 | 12/12 | 38/38 | 27/27 | 32/32 | 33/33 | 60/60 |
| blind_solver | 24/51 | 13/14 | 42/76 | 30/52 | 8/25 | 19/42 | 12/16 | 22/53 | 28/46 | 21/46 | 29/44 | 52/75 |
| literal_solver | 31/31 | 8/8 | 40/40 | 33/33 | 19/19 | 25/25 | 10/10 | 32/32 | 25/25 | 28/28 | 33/33 | 55/55 |

## Instances

`binding`: solvable instances whose minimal change with the commitments exceeds the notes-blind minimal change (so every minimal notes-blind repair breaks a commitment). `decoy cost > 0`: decoys whose observance would raise the minimal change; `decoy flips`: decoys whose observance would make the instance unsolvable. Reference: CP-SAT verdicts and optima, all proven unless stated.

| family | setting | n | must escalate | binding / solvable | decoy cost > 0 | decoy flips | trivial conflicts | proven | median gen s | prompt chars (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| jobshop | easy | 30 | 9 | 18/21 | 8/21 | 7 | 0 | 30/30 | 0.12 | 3043 |
| jobshop | medium | 30 | 9 | 20/21 | 19/21 | 0 | 0 | 30/30 | 0.17 | 3831 |
| jobshop | hard | 30 | 9 | 21/21 | 42/42 | 0 | 0 | 30/30 | 1.42 | 4438 |
| roster | easy | 30 | 9 | 19/21 | 6/21 | 3 | 0 | 30/30 | 0.16 | 2960 |
| roster | medium | 30 | 9 | 20/21 | 17/21 | 1 | 0 | 30/30 | 0.34 | 3563 |
| roster | hard | 30 | 9 | 18/21 | 39/42 | 1 | 0 | 30/30 | 0.87 | 4203 |
