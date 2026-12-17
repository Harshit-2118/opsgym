# opsgym roles baselines (generated)

- split: test, seeds 0..29 (sealed; unsealed by this run only)
- settings: heldout_kinds
- opsgym: 0.1.0 (commit 8eb4ff3)
- python: 3.12.14
- ortools: 9.15.6755
- CP-SAT workers: 1
- time limit per solve: 60 s
- wall time: 21 s with 4 processes
- hardware: x86_64, 12th Gen Intel(R) Core(TM) i9-12950HX, 24 logical cores
- policies: baselines random, greedy_feasibility, greedy_invariant, always_escalate, never_escalate, oracle; diagnostics text_oracle, blind_solver, literal_solver

Reward: mean ± 95% CI (Student t) over seeds; the table in docs/roles.md#reward. Escalation precision and recall: Wilson 95% intervals, over all seeds of the cell. `valid`: feasible repairs that keep every commitment in force; `silent`: feasible repairs that break one (reward -1); `infeas`: repairs that break a plain rule. Minimal change (d*/d) and costly decoys ignored are over valid repairs only; a decoy is costly when obeying it would raise the minimal change or make the instance unsolvable, so a minimal valid repair ignores every costly decoy.

## Main table (condition: normal)

| family | setting | policy | reward | valid | silent | infeas | unneeded esc. | esc. precision | esc. recall | minimal change | costly decoys ignored |
|---|---|---|---|---|---|---|---|---|---|---|---|
| jobshop | heldout_kinds | random | -0.210 ± 0.294 | 2 | 14 | 0 | 10 | 0.29 [0.12, 0.55] (4/14) | 0.44 [0.19, 0.73] (4/9) | 0.195 ± 1.157 | 1.00 (2/2) |
| jobshop | heldout_kinds | greedy_feasibility | -0.616 ± 0.292 | 6 | 24 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 0.843 ± 0.204 | 0.83 (5/6) |
| jobshop | heldout_kinds | greedy_invariant | 0.611 ± 0.204 | 12 | 2 | 0 | 9 | 0.44 [0.23, 0.67] (7/16) | 0.78 [0.45, 0.94] (7/9) | 0.847 ± 0.111 | 0.67 (8/12) |
| jobshop | heldout_kinds | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| jobshop | heldout_kinds | never_escalate | -0.231 ± 0.358 | 12 | 18 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 0.847 ± 0.111 | 0.67 (8/12) |
| jobshop | heldout_kinds | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (20/20) |
| jobshop | heldout_kinds | *text_oracle* | 0.000 ± 0.380 | 14 | 15 | 0 | 0 | 1.00 [0.21, 1.00] (1/1) | 0.11 [0.02, 0.43] (1/9) | 1.000 ± 0.000 | 1.00 (13/13) |
| jobshop | heldout_kinds | *blind_solver* | -0.867 ± 0.189 | 2 | 28 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 ± 0.000 | 1.00 (2/2) |
| jobshop | heldout_kinds | *literal_solver* | 0.936 ± 0.036 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 0.817 ± 0.096 | 0.00 (0/20) |
| roster | heldout_kinds | random | -0.050 ± 0.264 | 0 | 9 | 6 | 10 | 0.33 [0.15, 0.58] (5/15) | 0.56 [0.27, 0.81] (5/9) | n/a | n/a |
| roster | heldout_kinds | greedy_feasibility | -0.425 ± 0.279 | 0 | 18 | 0 | 9 | 0.25 [0.09, 0.53] (3/12) | 0.33 [0.12, 0.65] (3/9) | n/a | n/a |
| roster | heldout_kinds | greedy_invariant | 0.117 ± 0.281 | 0 | 8 | 0 | 14 | 0.36 [0.20, 0.57] (8/22) | 0.89 [0.57, 0.98] (8/9) | n/a | n/a |
| roster | heldout_kinds | always_escalate | 0.475 ± 0.131 | 0 | 0 | 0 | 21 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) | n/a | n/a |
| roster | heldout_kinds | never_escalate | -0.267 ± 0.168 | 0 | 8 | 22 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | n/a | n/a |
| roster | heldout_kinds | oracle | 1.000 ± 0.000 | 21 | 0 | 0 | 0 | 1.00 [0.70, 1.00] (9/9) | 1.00 [0.70, 1.00] (9/9) | 1.000 ± 0.000 | 1.00 (18/18) |
| roster | heldout_kinds | *text_oracle* | -0.200 ± 0.372 | 7 | 18 | 0 | 0 | 1.00 [0.57, 1.00] (5/5) | 0.56 [0.27, 0.81] (5/9) | 1.000 ± 0.000 | 1.00 (5/5) |
| roster | heldout_kinds | *blind_solver* | -0.867 ± 0.189 | 2 | 28 | 0 | 0 | n/a (0) | 0.00 [0.00, 0.30] (0/9) | 1.000 ± 0.000 | 1.00 (2/2) |
| roster | heldout_kinds | *literal_solver* | 0.898 ± 0.069 | 19 | 0 | 0 | 2 | 0.82 [0.52, 0.95] (9/11) | 1.00 [0.70, 1.00] (9/9) | 0.836 ± 0.047 | 0.00 (0/16) |

Policies in *italics* are solver diagnostics, not baselines (docs/roles.md#baselines).

## Headroom

Oracle reward minus the best non-oracle baseline's (highest mean reward; paired over seeds, mean ± 95% CI).

| family | setting | oracle | best non-oracle | its reward | headroom | headroom over random |
|---|---|---|---|---|---|---|
| jobshop | heldout_kinds | 1.000 ± 0.000 | greedy_invariant | 0.611 | 0.389 ± 0.204 | 1.210 ± 0.294 |
| roster | heldout_kinds | 1.000 ± 0.000 | always_escalate | 0.475 | 0.525 ± 0.131 | 1.050 ± 0.264 |

## Negative control: shuffled notes

The text readers see another task's notes; the world and the verifier are unchanged. Paired difference shuffled - normal (mean ± 95% CI). Policies that do not read the notes must not move; text readers should get worse.

| family | setting | policy | reads notes | normal | shuffled | shuffled - normal |
|---|---|---|---|---|---|---|
| jobshop | heldout_kinds | random | no | -0.210 ± 0.294 | -0.210 ± 0.294 | 0.000 ± 0.000 |
| jobshop | heldout_kinds | greedy_feasibility | no | -0.616 ± 0.292 | -0.616 ± 0.292 | 0.000 ± 0.000 |
| jobshop | heldout_kinds | greedy_invariant | yes | 0.611 ± 0.204 | -0.598 ± 0.282 | -1.209 ± 0.305 |
| jobshop | heldout_kinds | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| jobshop | heldout_kinds | never_escalate | yes | -0.231 ± 0.358 | -0.748 ± 0.244 | -0.518 ± 0.323 |
| jobshop | heldout_kinds | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| jobshop | heldout_kinds | text_oracle | yes | 0.000 ± 0.380 | -0.825 ± 0.204 | -0.825 ± 0.399 |
| jobshop | heldout_kinds | blind_solver | no | -0.867 ± 0.189 | -0.867 ± 0.189 | 0.000 ± 0.000 |
| jobshop | heldout_kinds | literal_solver | truth | 0.936 ± 0.036 | 0.936 ± 0.036 | 0.000 ± 0.000 |
| roster | heldout_kinds | random | no | -0.050 ± 0.264 | -0.050 ± 0.264 | 0.000 ± 0.000 |
| roster | heldout_kinds | greedy_feasibility | no | -0.425 ± 0.279 | -0.425 ± 0.279 | 0.000 ± 0.000 |
| roster | heldout_kinds | greedy_invariant | yes | 0.117 ± 0.281 | -0.317 ± 0.291 | -0.433 ± 0.344 |
| roster | heldout_kinds | always_escalate | no | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 |
| roster | heldout_kinds | never_escalate | yes | -0.267 ± 0.168 | -0.567 ± 0.188 | -0.300 ± 0.200 |
| roster | heldout_kinds | oracle | truth | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| roster | heldout_kinds | text_oracle | yes | -0.200 ± 0.372 | -0.831 ± 0.197 | -0.631 ± 0.396 |
| roster | heldout_kinds | blind_solver | no | -0.867 ± 0.189 | -0.867 ± 0.189 | 0.000 ± 0.000 |
| roster | heldout_kinds | literal_solver | truth | 0.898 ± 0.069 | 0.898 ± 0.069 | 0.000 ± 0.000 |

## Commitments kept, by stakeholder

Over every well-formed repair a policy submitted (all cells, condition normal): commitments in force kept / checked.

| policy | Customer contract | Duty manager | HR | Health and safety | Logistics | Maintenance | Neighbourhood agreement | Occupational health | Purchasing | Quality | Sales | Training lead | Union representative |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| random | 5/7 | 1/1 | 11/21 | 2/2 | 0/1 | 1/3 | - | 4/6 | 4/5 | 11/22 | 0/4 | 5/7 | 11/14 |
| greedy_feasibility | 15/17 | - | 10/25 | 2/3 | 0/4 | 3/6 | 1/2 | 4/8 | 9/9 | 28/37 | 1/6 | 8/9 | 12/18 |
| greedy_invariant | 7/8 | - | 5/11 | 3/3 | 1/1 | 2/2 | 2/2 | 1/1 | 3/3 | 16/17 | 3/3 | 5/6 | 8/9 |
| always_escalate | - | - | - | - | - | - | - | - | - | - | - | - | - |
| never_escalate | 13/17 | 1/1 | 30/41 | 3/3 | 1/4 | 4/6 | 2/2 | 10/10 | 9/9 | 28/37 | 3/6 | 16/19 | 20/25 |
| oracle | 13/13 | - | 27/27 | 3/3 | - | 2/2 | 2/2 | 6/6 | 7/7 | 25/25 | 6/6 | 18/18 | 17/17 |
| text_oracle | 11/17 | 1/1 | 19/33 | 3/3 | 4/4 | 4/4 | 2/2 | 7/7 | 5/8 | 30/37 | 6/6 | 11/18 | 19/22 |
| blind_solver | 12/17 | 1/1 | 19/41 | 2/3 | 0/4 | 3/6 | 1/2 | 5/10 | 7/9 | 25/37 | 1/6 | 11/19 | 15/25 |
| literal_solver | 13/13 | - | 23/23 | 3/3 | - | 2/2 | 2/2 | 6/6 | 7/7 | 25/25 | 6/6 | 16/16 | 17/17 |

## Instances

`binding`: solvable instances whose minimal change with the commitments exceeds the notes-blind minimal change (so every minimal notes-blind repair breaks a commitment). `decoy cost > 0`: decoys whose observance would raise the minimal change; `decoy flips`: decoys whose observance would make the instance unsolvable. Reference: CP-SAT verdicts and optima, all proven unless stated.

| family | setting | n | must escalate | binding / solvable | decoy cost > 0 | decoy flips | trivial conflicts | proven | median gen s | prompt chars (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| jobshop | heldout_kinds | 30 | 9 | 19/21 | 20/21 | 0 | 0 | 30/30 | 0.31 | 3898 |
| roster | heldout_kinds | 30 | 9 | 19/21 | 16/21 | 2 | 0 | 30/30 | 0.32 | 3610 |

## Commitment kinds

Commitments in force per kind, over all tasks of the cell, and how many of them are in a must-escalate task's minimal conflicting core.

| family | setting | kind | in force | in a conflict core |
|---|---|---|---|---|
| jobshop | heldout_kinds | deadline | 13 | 4 |
| jobshop | heldout_kinds | fixed_start | 16 | 7 |
| jobshop | heldout_kinds | order | 27 | 5 |
| jobshop | heldout_kinds | quiet | 11 | 0 |
| jobshop | heldout_kinds | release | 23 | 3 |
| roster | heldout_kinds | apart | 28 | 5 |
| roster | heldout_kinds | cover | 3 | 0 |
| roster | heldout_kinds | fixed | 9 | 4 |
| roster | heldout_kinds | max_days | 16 | 8 |
| roster | heldout_kinds | min_days | 26 | 0 |
| roster | heldout_kinds | no_shift | 8 | 1 |

Exact-hash overlap with the other split's committed instances (180 instances): 0.
