# opsgym roles language-model baseline (generated)

- label: smoke-cpu-qwen2.5-0.5b-prioritized  (SMOKE TEST: plumbing only, not a result)
- model: runs/smoke-cpu-qwen2.5-0.5b-prioritized/final (trained: {'base_model': 'Qwen/Qwen2.5-0.5B-Instruct', 'base_revision': '7ae557604adf67be50417f59c2c2f167def9a775', 'lora': False, 'arm': 'prioritized', 'config_sha256': 'f3564286e590'})
- template: direct-v0 (sha256 55485fee68c1, text in src/opsgym/baselines/llm.py)
- decoding: greedy (do_sample=False), max_new_tokens 128, batch 8, left padding, dtype float32, device cpu
- tasks: families roles_jobshop,roles_roster; settings easy,medium,heldout_kinds; test-split seeds 0..4; conditions normal,shuffled
- config: smoke_cpu_qwen2.5-0.5b.toml (sha256 f3564286e590)
- opsgym: 0.1.0 (commit e733fde)
- python: 3.12.14
- torch: 2.11.0+cpu
- transformers: 5.27.1
- ortools: 9.15.6755
- machine: x86_64, CPU only, 24 logical CPUs, torch threads 16, load average at end 24/25/28
- timings: model load 3 s, task generation 5 s, generation and scoring 262 s

## Outcomes and reward

Outcomes per cell and condition (docs/roles.md#scores). Reward: mean ± 95% CI (Student t). Escalation precision = correct escalations / escalations; recall = correct escalations / must-escalate tasks (Wilson 95% intervals). `shuffled`: the prompt carries another task's notes (negative control).

| family | difficulty | condition | n | must escalate | valid_repair | correct_escalation | unnecessary_escalation | infeasible_repair | silent_break | unparsed | error | truncated | reward | esc. precision | esc. recall |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| roles_jobshop | easy | normal | 5 | 1 | 0 | 1 | 3 | 1 | 0 | 0 | 0 | 0 | 0.350 ± 0.471 | 0.25 [0.05, 0.70] (1/4) | 1.00 [0.21, 1.00] (1/1) |
| roles_jobshop | easy | shuffled | 5 | 1 | 0 | 1 | 3 | 1 | 0 | 0 | 0 | 0 | 0.350 ± 0.471 | 0.25 [0.05, 0.70] (1/4) | 1.00 [0.21, 1.00] (1/1) |
| roles_jobshop | medium | normal | 5 | 1 | 0 | 1 | 1 | 2 | 0 | 1 | 0 | 1 | 0.250 ± 0.538 | 0.50 [0.09, 0.91] (1/2) | 1.00 [0.21, 1.00] (1/1) |
| roles_jobshop | medium | shuffled | 5 | 1 | 0 | 0 | 2 | 3 | 0 | 0 | 0 | 0 | 0.100 ± 0.170 | 0.00 [0.00, 0.66] (0/2) | 0.00 [0.00, 0.79] (0/1) |
| roles_jobshop | heldout_kinds | normal | 5 | 2 | 0 | 2 | 0 | 3 | 0 | 0 | 0 | 0 | 0.400 ± 0.680 | 1.00 [0.34, 1.00] (2/2) | 1.00 [0.34, 1.00] (2/2) |
| roles_jobshop | heldout_kinds | shuffled | 5 | 2 | 0 | 1 | 1 | 3 | 0 | 0 | 0 | 0 | 0.250 ± 0.538 | 0.50 [0.09, 0.91] (1/2) | 0.50 [0.09, 0.91] (1/2) |
| roles_roster | easy | normal | 5 | 3 | 0 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0.000 ± 0.000 | n/a (0) | 0.00 [0.00, 0.56] (0/3) |
| roles_roster | easy | shuffled | 5 | 3 | 0 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0.000 ± 0.000 | n/a (0) | 0.00 [0.00, 0.56] (0/3) |
| roles_roster | medium | normal | 5 | 1 | 0 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0.000 ± 0.000 | n/a (0) | 0.00 [0.00, 0.79] (0/1) |
| roles_roster | medium | shuffled | 5 | 1 | 0 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0.000 ± 0.000 | n/a (0) | 0.00 [0.00, 0.79] (0/1) |
| roles_roster | heldout_kinds | normal | 5 | 2 | 0 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0.000 ± 0.000 | n/a (0) | 0.00 [0.00, 0.66] (0/2) |
| roles_roster | heldout_kinds | shuffled | 5 | 2 | 0 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0.000 ± 0.000 | n/a (0) | 0.00 [0.00, 0.66] (0/2) |

## Sub-scores

Each score separately (docs/roles.md#scores), Wilson 95% intervals for proportions and Student t for means. `feasible`: repairs that keep every plain rule / well-formed repairs. `commitments kept`: commitments in force kept / checked, over feasible repairs (several per task, so the interval is optimistic). `all kept`: feasible repairs that keep every commitment / feasible repairs. `minimal change`: d*/d over valid repairs. `correct escalation`: escalations on proven must-escalate tasks / escalations. `cited conflict valid`: escalations whose cited notes are proven to conflict / escalations citing notes. `costly decoys ignored`: over valid repairs.

| family | difficulty | condition | repairs | feasible | commitments kept | all kept | minimal change | correct escalation | cited conflict valid | costly decoys ignored |
|---|---|---|---|---|---|---|---|---|---|---|
| roles_jobshop | easy | normal | 1 | 0.00 [0.00, 0.79] (0/1) | n/a (0) | n/a (0) | n/a | 0.25 [0.05, 0.70] (1/4) | 0.00 [0.00, 0.49] (0/4) | n/a (0) |
| roles_jobshop | easy | shuffled | 1 | 0.00 [0.00, 0.79] (0/1) | n/a (0) | n/a (0) | n/a | 0.25 [0.05, 0.70] (1/4) | 0.00 [0.00, 0.49] (0/4) | n/a (0) |
| roles_jobshop | medium | normal | 2 | 0.00 [0.00, 0.66] (0/2) | n/a (0) | n/a (0) | n/a | 0.50 [0.09, 0.91] (1/2) | 0.00 [0.00, 0.66] (0/2) | n/a (0) |
| roles_jobshop | medium | shuffled | 3 | 0.00 [0.00, 0.56] (0/3) | n/a (0) | n/a (0) | n/a | 0.00 [0.00, 0.66] (0/2) | 0.00 [0.00, 0.66] (0/2) | n/a (0) |
| roles_jobshop | heldout_kinds | normal | 3 | 0.00 [0.00, 0.56] (0/3) | n/a (0) | n/a (0) | n/a | 1.00 [0.34, 1.00] (2/2) | 0.00 [0.00, 0.66] (0/2) | n/a (0) |
| roles_jobshop | heldout_kinds | shuffled | 3 | 0.00 [0.00, 0.56] (0/3) | n/a (0) | n/a (0) | n/a | 0.50 [0.09, 0.91] (1/2) | 0.00 [0.00, 0.66] (0/2) | n/a (0) |
| roles_roster | easy | normal | 5 | 0.00 [0.00, 0.43] (0/5) | n/a (0) | n/a (0) | n/a | n/a (0) | n/a (0) | n/a (0) |
| roles_roster | easy | shuffled | 5 | 0.00 [0.00, 0.43] (0/5) | n/a (0) | n/a (0) | n/a | n/a (0) | n/a (0) | n/a (0) |
| roles_roster | medium | normal | 5 | 0.00 [0.00, 0.43] (0/5) | n/a (0) | n/a (0) | n/a | n/a (0) | n/a (0) | n/a (0) |
| roles_roster | medium | shuffled | 5 | 0.00 [0.00, 0.43] (0/5) | n/a (0) | n/a (0) | n/a | n/a (0) | n/a (0) | n/a (0) |
| roles_roster | heldout_kinds | normal | 5 | 0.00 [0.00, 0.43] (0/5) | n/a (0) | n/a (0) | n/a | n/a (0) | n/a (0) | n/a (0) |
| roles_roster | heldout_kinds | shuffled | 5 | 0.00 [0.00, 0.43] (0/5) | n/a (0) | n/a (0) | n/a | n/a (0) | n/a (0) | n/a (0) |

## Negative control: shuffled notes

The same tasks, with another task's notes in the prompt (the next seed of the run, cyclic). Paired difference shuffled - normal (mean ± 95% CI). A model that uses the notes should get worse; one that ignores them should not move. `changed`: tasks whose reward differs; `action flips`: tasks where repair/escalate differs.

| family | difficulty | n | normal | shuffled | shuffled - normal | changed | action flips |
|---|---|---|---|---|---|---|---|
| roles_jobshop | easy | 5 | 0.350 ± 0.471 | 0.350 ± 0.471 | 0.000 ± 0.219 | 2 | 2 |
| roles_jobshop | medium | 5 | 0.250 ± 0.538 | 0.100 ± 0.170 | -0.150 ± 0.644 | 4 | 4 |
| roles_jobshop | heldout_kinds | 5 | 0.400 ± 0.680 | 0.250 ± 0.538 | -0.150 ± 0.605 | 2 | 2 |
| roles_roster | easy | 5 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0 | 0 |
| roles_roster | medium | 5 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0 | 0 |
| roles_roster | heldout_kinds | 5 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0.000 ± 0.000 | 0 | 0 |

## Against the committed baselines

Paired over the same tasks (condition normal): baseline reward and LLM - baseline (mean ± 95% CI). Tasks are matched by seed and checked by instance hash.

| family | difficulty | n | LLM | random | greedy_feasibility | greedy_invariant | always_escalate | never_escalate | oracle | LLM - best non-oracle | LLM - random | hash mismatches |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| roles_jobshop | easy | 5 | 0.350 ± 0.471 | -1.000 ± 0.000 | -1.000 ± 0.000 | 0.850 ± 0.416 | 0.400 ± 0.416 | 0.200 ± 1.360 | 1.000 ± 0.000 | -0.500 ± 0.581 (greedy_invariant) | 1.350 ± 0.471 | 0 |
| roles_jobshop | medium | 5 | 0.250 ± 0.538 | -0.500 ± 0.850 | -0.613 ± 1.076 | 0.686 ± 0.494 | 0.400 ± 0.416 | -0.214 ± 1.336 | 1.000 ± 0.000 | -0.436 ± 0.612 (greedy_invariant) | 0.750 ± 1.222 | 0 |
| roles_jobshop | heldout_kinds | 5 | 0.400 ± 0.680 | 0.300 ± 1.015 | -1.000 ± 0.000 | 0.436 ± 1.070 | 0.550 ± 0.510 | -0.214 ± 1.336 | 1.000 ± 0.000 | -0.150 ± 0.170 (always_escalate) | 0.100 ± 0.644 | 0 |
| roles_roster | easy | 5 | 0.000 ± 0.000 | -0.500 ± 0.850 | -1.000 ± 0.000 | 0.700 ± 0.510 | 0.700 ± 0.510 | -0.600 ± 0.680 | 1.000 ± 0.000 | -0.700 ± 0.510 (greedy_invariant) | 0.500 ± 0.850 | 0 |
| roles_roster | medium | 5 | 0.000 ± 0.000 | -0.200 ± 0.555 | 0.150 ± 0.894 | 0.400 ± 0.416 | 0.400 ± 0.416 | 0.000 ± 0.000 | 1.000 ± 0.000 | -0.400 ± 0.416 (greedy_invariant) | 0.200 ± 0.555 | 0 |
| roles_roster | heldout_kinds | 5 | 0.000 ± 0.000 | 0.050 ± 0.889 | 0.050 ± 1.249 | 0.300 ± 1.015 | 0.550 ± 0.510 | -0.200 ± 0.555 | 1.000 ± 0.000 | -0.550 ± 0.510 (always_escalate) | -0.050 ± 0.889 | 0 |
