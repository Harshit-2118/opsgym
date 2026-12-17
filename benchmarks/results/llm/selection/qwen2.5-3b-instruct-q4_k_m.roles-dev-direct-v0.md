# opsgym roles language-model baseline (generated)

- model: q
- template: direct-v0 (sha256 55485fee68c1, text in src/opsgym/baselines/llm.py)
- decoding: temperature 0, top_p 1, max_tokens 512, seed 0
- tasks: families roles_jobshop,roles_roster; difficulties easy; dev-split seeds 10000..10009
- opsgym: 0.1.0 (commit 23b2a47)
- python: 3.12.14
- ortools: 9.15.6755
- reference: CP-SAT / exact DP, 60 s limit, 1 CP-SAT worker
- wall time (this invocation): 148 s

## Outcomes and reward

Outcomes per cell and condition (docs/roles.md#scores). Reward: mean ± 95% CI (Student t). Escalation precision = correct escalations / escalations; recall = correct escalations / must-escalate tasks (Wilson 95% intervals). `shuffled`: the prompt carries another task's notes (negative control).

| family | difficulty | condition | n | must escalate | valid_repair | correct_escalation | unnecessary_escalation | infeasible_repair | silent_break | unparsed | error | truncated | reward | esc. precision | esc. recall |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| roles_jobshop | easy | normal | 10 | 3 | 0 | 3 | 7 | 0 | 0 | 0 | 0 | 0 | 0.475 ± 0.259 | 0.30 [0.11, 0.60] (3/10) | 1.00 [0.44, 1.00] (3/3) |
| roles_roster | easy | normal | 10 | 3 | 0 | 3 | 7 | 0 | 0 | 0 | 0 | 0 | 0.475 ± 0.259 | 0.30 [0.11, 0.60] (3/10) | 1.00 [0.44, 1.00] (3/3) |

## Sub-scores

Each score separately (docs/roles.md#scores), Wilson 95% intervals for proportions and Student t for means. `feasible`: repairs that keep every plain rule / well-formed repairs. `commitments kept`: commitments in force kept / checked, over feasible repairs (several per task, so the interval is optimistic). `all kept`: feasible repairs that keep every commitment / feasible repairs. `minimal change`: d*/d over valid repairs. `correct escalation`: escalations on proven must-escalate tasks / escalations. `cited conflict valid`: escalations whose cited notes are proven to conflict / escalations citing notes. `costly decoys ignored`: over valid repairs.

| family | difficulty | condition | repairs | feasible | commitments kept | all kept | minimal change | correct escalation | cited conflict valid | costly decoys ignored |
|---|---|---|---|---|---|---|---|---|---|---|
| roles_jobshop | easy | normal | 0 | n/a (0) | n/a (0) | n/a (0) | n/a | 0.30 [0.11, 0.60] (3/10) | 0.20 [0.06, 0.51] (2/10) | n/a (0) |
| roles_roster | easy | normal | 0 | n/a (0) | n/a (0) | n/a (0) | n/a | 0.30 [0.11, 0.60] (3/10) | 0.10 [0.02, 0.40] (1/10) | n/a (0) |

## Against the committed baselines

Paired over the same tasks (condition normal): baseline reward and LLM - baseline (mean ± 95% CI). Tasks are matched by seed and checked by instance hash.

| family | difficulty | n | LLM | random | greedy_feasibility | greedy_invariant | always_escalate | never_escalate | oracle | LLM - best non-oracle | LLM - random | hash mismatches |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| roles_jobshop | easy | 10 | 0.475 ± 0.259 | n/a | n/a | n/a | n/a | n/a | n/a | n/a (None) | n/a | 0 |
| roles_roster | easy | 10 | 0.475 ± 0.259 | n/a | n/a | n/a | n/a | n/a | n/a | n/a (None) | n/a | 0 |
