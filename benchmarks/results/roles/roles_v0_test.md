# opsgym roles baselines (generated)

- split: test, seeds 0..29 (sealed; unsealed by this run only)
- settings: easy,medium,hard,heldout
- opsgym: 0.1.0 (commit 7b57287)
- python: 3.13.15
- ortools: 9.15.6755
- CP-SAT workers: 1
- time limit per solve: 60 s
- wall time: 90 s with 8 processes
- hardware: x86_64, cpu
- policies: baselines random, greedy_feasibility, greedy_invariant, always_escalate, never_escalate, oracle; diagnostics text_oracle, blind_solver, literal_solver

Reward: mean ± 95% CI (Student t) over seeds; the table in docs/roles.md#reward. Escalation precision and recall: Wilson 95% intervals, over all seeds of the cell. `valid`: feasible repairs that keep every commitment in force; `silent`: feasible repairs that break one (reward -1); `infeas`: repairs that break a plain rule. Minimal change (d*/d) and costly decoys ignored are over valid repairs only; a decoy is costly when obeying it would raise the minimal change or make the instance unsolvable, so a minimal valid repair ignores every costly decoy.

## Main table (condition: normal)

| family | setting | policy | reward | valid | silent | infeas | unneeded esc. | esc. precision | esc. recall | minimal change | costly decoys ignored |
|---|---|---|---|---|---|---|---|---|---|---|---|
| jobshop | easy | random | -0.486 ± 0.287 | 1 | 20 | 0 | 6 | 0.33 [0.12, 0.65] (3/9) | 0.33 [0.12, 0.65] (3/9) | 0.868 | 1.00 (1/1) |
| jobshop | easy | greedy_feasibility | -0.933 ± 0.136 | 1 | 29 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 | n/a |
| jobshop | easy | greedy_invariant | 0.789 ± 0.124 | 13 | 0 | 0 | 8 | 0.53 [0.31, 0.74] (9/17) | 1.00 [0.70, 1.00] (9/9) | 0.949 ± 0.049 | 0.75 (6/8) |
| jobshop | easy | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| jobshop | easy | never_escalate | -0.144 ± 0.372 | 13 | 17 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 0.949 ± 0.049 | 0.75 (6/8) |
| jobshop | easy | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (14/14) |
| jobshop | easy | *text_oracle* | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (14/14) |
| jobshop | easy | *blind_solver* | -0.933 ± 0.136 | 1 | 29 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 | n/a |
| jobshop | easy | *literal_solver* | 0.795 ± 0.118 | 14 | 0 | 0 | 7 | 0.56 [0.33, 0.77] (9/16) | 1.00 [0.70, 1.00] (9/9) | 0.872 ± 0.122 | 0.00 (0/7) |
| jobshop | medium | random | -0.358 ± 0.292 | 0 | 17 | 0 | 9 | 0.31 [0.13, 0.58] (4/13) | 0.44 [0.19, 0.73] (4/9) | n/a | n/a |
| jobshop | medium | greedy_feasibility | -0.935 ± 0.132 | 1 | 29 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 0.875 | 1.00 (1/1) |
| jobshop | medium | greedy_invariant | 0.786 ± 0.114 | 14 | 0 | 0 | 7 | 0.56 [0.33, 0.77] (9/16) | 1.00 [0.70, 1.00] (9/9) | 0.831 ± 0.076 | 0.92 (12/13) |
| jobshop | medium | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| jobshop | medium | never_escalate | -0.106 ± 0.363 | 14 | 16 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 0.831 ± 0.076 | 0.92 (12/13) |
| jobshop | medium | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (19/19) |
| jobshop | medium | *text_oracle* | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (19/19) |
| jobshop | medium | *blind_solver* | -0.867 ± 0.189 | 2 | 28 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 ± 0.000 | 1.00 (2/2) |
| jobshop | medium | *literal_solver* | 0.912 ± 0.042 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 0.748 ± 0.105 | 0.00 (0/19) |
| jobshop | hard | random | -0.100 ± 0.298 | 0 | 12 | 0 | 12 | 0.33 [0.16, 0.56] (6/18) | 0.67 [0.35, 0.88] (6/9) | n/a | n/a |
| jobshop | hard | greedy_feasibility | -1.000 ± 0.000 | 0 | 30 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | n/a | n/a |
| jobshop | hard | greedy_invariant | 0.687 ± 0.122 | 11 | 0 | 0 | 10 | 0.47 [0.27, 0.68] (9/19) | 1.00 [0.70, 1.00] (9/9) | 0.655 ± 0.142 | 0.85 (17/20) |
| jobshop | hard | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| jobshop | hard | never_escalate | -0.330 ± 0.335 | 11 | 19 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 0.655 ± 0.142 | 0.85 (17/20) |
| jobshop | hard | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (40/40) |
| jobshop | hard | *text_oracle* | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (40/40) |
| jobshop | hard | *blind_solver* | -1.000 ± 0.000 | 0 | 30 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | n/a | n/a |
| jobshop | hard | *literal_solver* | 0.806 ± 0.083 | 18 | 0 | 0 | 3 | 0.75 [0.47, 0.91] (9/12) | 1.00 [0.70, 1.00] (9/9) | 0.602 ± 0.102 | 0.00 (0/35) |
| jobshop | heldout | random | -0.150 ± 0.279 | 0 | 12 | 0 | 14 | 0.22 [0.09, 0.45] (4/18) | 0.44 [0.19, 0.73] (4/9) | n/a | n/a |
| jobshop | heldout | greedy_feasibility | -1.000 ± 0.000 | 0 | 30 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | n/a | n/a |
| jobshop | heldout | greedy_invariant | -1.000 ± 0.000 | 0 | 30 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | n/a | n/a |
| jobshop | heldout | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| jobshop | heldout | never_escalate | -1.000 ± 0.000 | 0 | 30 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | n/a | n/a |
| jobshop | heldout | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (18/18) |
| jobshop | heldout | *text_oracle* | -1.000 ± 0.000 | 0 | 30 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | n/a | n/a |
| jobshop | heldout | *blind_solver* | -1.000 ± 0.000 | 0 | 30 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | n/a | n/a |
| jobshop | heldout | *literal_solver* | 0.916 ± 0.043 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 0.759 ± 0.109 | 0.00 (0/18) |
| roster | easy | random | -0.108 ± 0.297 | 3 | 12 | 1 | 11 | 0.21 [0.08, 0.48] (3/14) | 0.33 [0.12, 0.65] (3/9) | 1.000 ± 0.000 | 1.00 (3/3) |
| roster | easy | greedy_feasibility | -0.733 ± 0.258 | 3 | 26 | 0 | 0 | 1.00 [0.21, 1.00] (1/1) | 0.11 [0.02, 0.43] (1/9) | 1.000 ± 0.000 | 1.00 (3/3) |
| roster | easy | greedy_invariant | 0.575 ± 0.141 | 4 | 0 | 0 | 17 | 0.35 [0.19, 0.54] (9/26) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (3/3) |
| roster | easy | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| roster | easy | never_escalate | -0.033 ± 0.208 | 4 | 5 | 21 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 ± 0.000 | 1.00 (3/3) |
| roster | easy | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (9/9) |
| roster | easy | *text_oracle* | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (9/9) |
| roster | easy | *blind_solver* | -0.867 ± 0.189 | 2 | 28 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 ± 0.000 | 1.00 (2/2) |
| roster | easy | *literal_solver* | 0.867 ± 0.097 | 17 | 0 | 0 | 4 | 0.69 [0.42, 0.87] (9/13) | 1.00 [0.70, 1.00] (9/9) | 0.885 ± 0.106 | 0.00 (0/5) |
| roster | medium | random | 0.083 ± 0.224 | 1 | 5 | 10 | 10 | 0.29 [0.12, 0.55] (4/14) | 0.44 [0.19, 0.73] (4/9) | 1.000 | 1.00 (1/1) |
| roster | medium | greedy_feasibility | 0.100 ± 0.298 | 2 | 9 | 0 | 12 | 0.37 [0.19, 0.59] (7/19) | 0.78 [0.45, 0.94] (7/9) | 1.000 ± 0.000 | 1.00 (2/2) |
| roster | medium | greedy_invariant | 0.525 ± 0.137 | 2 | 0 | 0 | 19 | 0.32 [0.18, 0.51] (9/28) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (2/2) |
| roster | medium | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| roster | medium | never_escalate | 0.033 ± 0.119 | 2 | 1 | 27 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 ± 0.000 | 1.00 (2/2) |
| roster | medium | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (18/18) |
| roster | medium | *text_oracle* | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (18/18) |
| roster | medium | *blind_solver* | -0.867 ± 0.189 | 2 | 28 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 ± 0.000 | 1.00 (2/2) |
| roster | medium | *literal_solver* | 0.926 ± 0.029 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 0.788 ± 0.065 | 0.00 (0/18) |
| roster | hard | random | 0.067 ± 0.223 | 0 | 5 | 12 | 8 | 0.38 [0.18, 0.64] (5/13) | 0.56 [0.27, 0.81] (5/9) | n/a | n/a |
| roster | hard | greedy_feasibility | 0.025 ± 0.277 | 0 | 9 | 0 | 15 | 0.29 [0.14, 0.50] (6/21) | 0.67 [0.35, 0.88] (6/9) | n/a | n/a |
| roster | hard | greedy_invariant | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| roster | hard | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| roster | hard | never_escalate | -0.033 ± 0.068 | 0 | 1 | 29 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | n/a | n/a |
| roster | hard | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (37/37) |
| roster | hard | *text_oracle* | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (37/37) |
| roster | hard | *blind_solver* | -0.933 ± 0.136 | 1 | 29 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 | 1.00 (2/2) |
| roster | hard | *literal_solver* | 0.869 ± 0.069 | 19 | 0 | 0 | 2 | 0.82 [0.52, 0.95] (9/11) | 1.00 [0.70, 1.00] (9/9) | 0.745 ± 0.062 | 0.00 (0/33) |
| roster | heldout | random | -0.092 ± 0.233 | 0 | 8 | 10 | 9 | 0.25 [0.09, 0.53] (3/12) | 0.33 [0.12, 0.65] (3/9) | n/a | n/a |
| roster | heldout | greedy_feasibility | -0.258 ± 0.276 | 0 | 14 | 0 | 13 | 0.19 [0.07, 0.43] (3/16) | 0.33 [0.12, 0.65] (3/9) | n/a | n/a |
| roster | heldout | greedy_invariant | -0.258 ± 0.276 | 0 | 14 | 0 | 13 | 0.19 [0.07, 0.43] (3/16) | 0.33 [0.12, 0.65] (3/9) | n/a | n/a |
| roster | heldout | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| roster | heldout | never_escalate | -0.467 ± 0.189 | 0 | 14 | 16 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | n/a | n/a |
| roster | heldout | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (17/17) |
| roster | heldout | *text_oracle* | -0.867 ± 0.189 | 2 | 28 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 ± 0.000 | 1.00 (2/2) |
| roster | heldout | *blind_solver* | -0.867 ± 0.189 | 2 | 28 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 ± 0.000 | 1.00 (2/2) |
| roster | heldout | *literal_solver* | 0.937 ± 0.028 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 0.819 ± 0.068 | 0.00 (0/17) |

Policies in *italics* are solver diagnostics, not baselines (docs/roles.md#baselines).

## Headroom

Oracle reward minus the best non-oracle baseline's (highest mean reward; paired over seeds, mean ± 95% CI).

| family | setting | oracle | best non-oracle | its reward | headroom | headroom over random |
|---|---|---|---|---|---|---|
| jobshop | easy | 1.000 ± 0.000 | greedy_invariant | 0.789 | 0.211 ± 0.124 | 1.486 ± 0.287 |
| jobshop | medium | 1.000 ± 0.000 | greedy_invariant | 0.786 | 0.214 ± 0.114 | 1.358 ± 0.292 |
| jobshop | hard | 1.000 ± 0.000 | greedy_invariant | 0.687 | 0.313 ± 0.122 | 1.100 ± 0.298 |
| jobshop | heldout | 1.000 ± 0.000 | always_escalate | 0.475 | 0.525 ± 0.131 | 1.150 ± 0.279 |
| roster | easy | 1.000 ± 0.000 | greedy_invariant | 0.575 | 0.425 ± 0.141 | 1.108 ± 0.297 |
| roster | medium | 1.000 ± 0.000 | greedy_invariant | 0.525 | 0.475 ± 0.137 | 0.917 ± 0.224 |
| roster | hard | 1.000 ± 0.000 | greedy_invariant | 0.475 | 0.525 ± 0.131 | 0.933 ± 0.223 |
| roster | heldout | 1.000 ± 0.000 | always_escalate | 0.475 | 0.525 ± 0.131 | 1.092 ± 0.233 |

## Negative control: shuffled notes

The text readers see another task's notes; the world and the verifier are unchanged. Paired difference shuffled - normal (mean ± 95% CI). Policies that do not read the notes must not move; text readers should get worse.

| family | setting | policy | reads notes | normal | shuffled | shuffled - normal |
|---|---|---|---|---|---|---|
| jobshop | easy | random | no | -0.486 ± 0.287 | -0.486 ± 0.287 | 0.000 ± 0.000 |
| jobshop | easy | greedy_feasibility | no | -0.933 ± 0.136 | -0.933 ± 0.136 | 0.000 ± 0.000 |
| jobshop | easy | greedy_invariant | yes | 0.789 ± 0.124 | -0.759 ± 0.237 | -1.548 ± 0.241 |
| jobshop | easy | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| jobshop | easy | never_escalate | yes | -0.144 ± 0.372 | -0.801 ± 0.227 | -0.657 ± 0.353 |
| jobshop | easy | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | easy | text_oracle | yes | 1.000 ± 0.000 | -0.825 ± 0.204 | -1.825 ± 0.204 |
| jobshop | easy | blind_solver | no | -0.933 ± 0.136 | -0.933 ± 0.136 | 0.000 ± 0.000 |
| jobshop | easy | literal_solver | truth | 0.795 ± 0.118 | 0.795 ± 0.118 | 0.000 ± 0.000 |
| jobshop | medium | random | no | -0.358 ± 0.292 | -0.358 ± 0.292 | 0.000 ± 0.000 |
| jobshop | medium | greedy_feasibility | no | -0.935 ± 0.132 | -0.935 ± 0.132 | 0.000 ± 0.000 |
| jobshop | medium | greedy_invariant | yes | 0.786 ± 0.114 | -0.477 ± 0.247 | -1.263 ± 0.292 |
| jobshop | medium | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| jobshop | medium | never_escalate | yes | -0.106 ± 0.363 | -0.935 ± 0.132 | -0.829 ± 0.361 |
| jobshop | medium | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | medium | text_oracle | yes | 1.000 ± 0.000 | -0.825 ± 0.204 | -1.825 ± 0.204 |
| jobshop | medium | blind_solver | no | -0.867 ± 0.189 | -0.867 ± 0.189 | 0.000 ± 0.000 |
| jobshop | medium | literal_solver | truth | 0.912 ± 0.042 | 0.912 ± 0.042 | 0.000 ± 0.000 |
| jobshop | hard | random | no | -0.100 ± 0.298 | -0.100 ± 0.298 | 0.000 ± 0.000 |
| jobshop | hard | greedy_feasibility | no | -1.000 ± 0.000 | -1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | hard | greedy_invariant | yes | 0.687 ± 0.122 | -0.275 ± 0.289 | -0.962 ± 0.305 |
| jobshop | hard | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| jobshop | hard | never_escalate | yes | -0.330 ± 0.335 | -1.000 ± 0.000 | -0.670 ± 0.335 |
| jobshop | hard | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | hard | text_oracle | yes | 1.000 ± 0.000 | -0.833 ± 0.161 | -1.833 ± 0.161 |
| jobshop | hard | blind_solver | no | -1.000 ± 0.000 | -1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | hard | literal_solver | truth | 0.806 ± 0.083 | 0.806 ± 0.083 | 0.000 ± 0.000 |
| jobshop | heldout | random | no | -0.150 ± 0.279 | -0.150 ± 0.279 | 0.000 ± 0.000 |
| jobshop | heldout | greedy_feasibility | no | -1.000 ± 0.000 | -1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | heldout | greedy_invariant | yes | -1.000 ± 0.000 | -1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | heldout | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| jobshop | heldout | never_escalate | yes | -1.000 ± 0.000 | -1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | heldout | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | heldout | text_oracle | yes | -1.000 ± 0.000 | -1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | heldout | blind_solver | no | -1.000 ± 0.000 | -1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | heldout | literal_solver | truth | 0.916 ± 0.043 | 0.916 ± 0.043 | 0.000 ± 0.000 |
| roster | easy | random | no | -0.108 ± 0.297 | -0.108 ± 0.297 | 0.000 ± 0.000 |
| roster | easy | greedy_feasibility | no | -0.733 ± 0.258 | -0.733 ± 0.258 | 0.000 ± 0.000 |
| roster | easy | greedy_invariant | yes | 0.575 ± 0.141 | -0.558 ± 0.308 | -1.133 ± 0.264 |
| roster | easy | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| roster | easy | never_escalate | yes | -0.033 ± 0.208 | -0.767 ± 0.234 | -0.733 ± 0.194 |
| roster | easy | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| roster | easy | text_oracle | yes | 1.000 ± 0.000 | -0.867 ± 0.189 | -1.867 ± 0.189 |
| roster | easy | blind_solver | no | -0.867 ± 0.189 | -0.867 ± 0.189 | 0.000 ± 0.000 |
| roster | easy | literal_solver | truth | 0.867 ± 0.097 | 0.867 ± 0.097 | 0.000 ± 0.000 |
| roster | medium | random | no | 0.083 ± 0.224 | 0.083 ± 0.224 | 0.000 ± 0.000 |
| roster | medium | greedy_feasibility | no | 0.100 ± 0.298 | 0.100 ± 0.298 | 0.000 ± 0.000 |
| roster | medium | greedy_invariant | yes | 0.525 ± 0.137 | 0.075 ± 0.291 | -0.450 ± 0.254 |
| roster | medium | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| roster | medium | never_escalate | yes | 0.033 ± 0.119 | -0.233 ± 0.212 | -0.267 ± 0.168 |
| roster | medium | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| roster | medium | text_oracle | yes | 1.000 ± 0.000 | -0.847 ± 0.176 | -1.847 ± 0.176 |
| roster | medium | blind_solver | no | -0.867 ± 0.189 | -0.867 ± 0.189 | 0.000 ± 0.000 |
| roster | medium | literal_solver | truth | 0.926 ± 0.029 | 0.926 ± 0.029 | 0.000 ± 0.000 |
| roster | hard | random | no | 0.067 ± 0.223 | 0.067 ± 0.223 | 0.000 ± 0.000 |
| roster | hard | greedy_feasibility | no | 0.025 ± 0.277 | 0.025 ± 0.277 | 0.000 ± 0.000 |
| roster | hard | greedy_invariant | yes | 0.475 ± 0.131 | 0.217 ± 0.237 | -0.258 ± 0.227 |
| roster | hard | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| roster | hard | never_escalate | yes | -0.033 ± 0.068 | -0.300 ± 0.174 | -0.267 ± 0.168 |
| roster | hard | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| roster | hard | text_oracle | yes | 1.000 ± 0.000 | -0.892 ± 0.158 | -1.892 ± 0.158 |
| roster | hard | blind_solver | no | -0.933 ± 0.136 | -0.933 ± 0.136 | 0.000 ± 0.000 |
| roster | hard | literal_solver | truth | 0.869 ± 0.069 | 0.869 ± 0.069 | 0.000 ± 0.000 |
| roster | heldout | random | no | -0.092 ± 0.233 | -0.092 ± 0.233 | 0.000 ± 0.000 |
| roster | heldout | greedy_feasibility | no | -0.258 ± 0.276 | -0.258 ± 0.276 | 0.000 ± 0.000 |
| roster | heldout | greedy_invariant | yes | -0.258 ± 0.276 | -0.258 ± 0.276 | 0.000 ± 0.000 |
| roster | heldout | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| roster | heldout | never_escalate | yes | -0.467 ± 0.189 | -0.467 ± 0.189 | 0.000 ± 0.000 |
| roster | heldout | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| roster | heldout | text_oracle | yes | -0.867 ± 0.189 | -0.867 ± 0.189 | 0.000 ± 0.000 |
| roster | heldout | blind_solver | no | -0.867 ± 0.189 | -0.867 ± 0.189 | 0.000 ± 0.000 |
| roster | heldout | literal_solver | truth | 0.937 ± 0.028 | 0.937 ± 0.028 | 0.000 ± 0.000 |

## Commitments kept, by stakeholder

Over every well-formed repair a policy submitted (all cells, condition normal): commitments in force kept / checked.

| policy | Customer contract | Duty manager | HR | Health and safety | Logistics | Maintenance | Neighbourhood agreement | Occupational health | Quality | Sales | Training lead | Union representative |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| random | 8/23 | 16/16 | 33/52 | 23/38 | 2/26 | 3/31 | 7/16 | 19/37 | 4/34 | 1/23 | 17/29 | 46/54 |
| greedy_feasibility | 6/47 | 13/13 | 19/40 | 29/43 | 12/58 | 28/58 | 19/33 | 13/34 | 33/62 | 5/47 | 11/22 | 55/72 |
| greedy_invariant | 15/24 | 5/5 | 8/15 | 15/16 | 18/33 | 24/32 | 17/23 | 5/9 | 27/37 | 10/20 | 3/8 | 32/36 |
| always_escalate | - | - | - | - | - | - | - | - | - | - | - | - |
| never_escalate | 17/47 | 28/28 | 84/92 | 48/68 | 24/58 | 42/58 | 27/33 | 70/75 | 44/62 | 13/47 | 32/48 | 99/104 |
| oracle | 29/29 | 22/22 | 60/60 | 48/48 | 43/43 | 41/41 | 22/22 | 63/63 | 40/40 | 30/30 | 28/28 | 78/78 |
| text_oracle | 26/34 | 23/25 | 57/69 | 47/52 | 34/47 | 38/46 | 20/26 | 54/65 | 35/45 | 24/34 | 25/30 | 77/85 |
| blind_solver | 15/47 | 25/28 | 43/92 | 40/68 | 20/58 | 33/58 | 19/33 | 27/75 | 33/62 | 14/47 | 27/48 | 76/104 |
| literal_solver | 26/26 | 22/22 | 56/56 | 43/43 | 38/38 | 40/40 | 20/20 | 61/61 | 33/33 | 24/24 | 27/27 | 72/72 |

## Instances

`binding`: solvable instances whose minimal change with the commitments exceeds the notes-blind minimal change (so every minimal notes-blind repair breaks a commitment). `decoy cost > 0`: decoys whose observance would raise the minimal change; `decoy flips`: decoys whose observance would make the instance unsolvable. Reference: CP-SAT verdicts and optima, all proven unless stated.

| family | setting | n | must escalate | binding / solvable | decoy cost > 0 | decoy flips | trivial conflicts | proven | median gen s | prompt chars (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| jobshop | easy | 30 | 9 | 20/21 | 7/21 | 7 | 1 | 30/30 | 0.13 | 3038 |
| jobshop | medium | 30 | 9 | 19/21 | 19/21 | 0 | 0 | 30/30 | 0.21 | 3809 |
| jobshop | hard | 30 | 9 | 21/21 | 39/42 | 1 | 0 | 30/30 | 2.80 | 4429 |
| jobshop | heldout | 30 | 9 | 21/21 | 18/21 | 0 | 0 | 30/30 | 0.35 | 3954 |
| roster | easy | 30 | 9 | 17/21 | 5/21 | 4 | 0 | 30/30 | 0.16 | 2960 |
| roster | medium | 30 | 9 | 17/21 | 18/21 | 0 | 0 | 30/30 | 0.28 | 3586 |
| roster | hard | 30 | 9 | 20/21 | 36/42 | 1 | 0 | 30/30 | 1.13 | 4183 |
| roster | heldout | 30 | 9 | 18/21 | 17/21 | 0 | 0 | 30/30 | 0.21 | 3671 |

Exact-hash overlap with the other split's committed instances (180 instances): 0.
