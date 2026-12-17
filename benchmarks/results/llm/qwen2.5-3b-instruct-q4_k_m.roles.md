# opsgym roles language-model baseline (generated)

- model: qwen2.5-3b-instruct-q4_k_m
- template: direct-v0 (sha256 55485fee68c1, text in src/opsgym/baselines/llm.py)
- decoding: temperature 0, top_p 1, max_tokens 512, seed 0
- tasks: families roles_jobshop,roles_roster; difficulties easy; test-split seeds 0..29; conditions normal,shuffled
- opsgym: 0.1.0 (commit 8eb4ff3)
- python: 3.12.14
- ortools: 9.15.6755
- reference: CP-SAT / exact DP, 60 s limit, 1 CP-SAT worker
- model file: qwen2.5-3b-instruct-q4_k_m.gguf, Qwen/Qwen2.5-3B-Instruct-GGUF revision 7dabda4d13d513e3e842b20f0d435c732f172cbe, sha256 626b4a6678b86442240e33df819e00132d3ba7dddfe1cdc4fbb18e0a9615c62d (2,104,932,768 bytes)
- runtime: llama.cpp llama-server build b13171 (commit 88405c1af), official ubuntu-x64 CPU binaries; -t 10 -tb 10 -c 8192 --parallel 1 --no-webui --seed 0; prompt cache on (default); one request at a time
- hardware: Intel Core i9-12950HX (24 threads), CPU only, shared with another job running its own llama-server (10 threads)
- unseal: OPSGYM_ROLES_UNSEAL=1 (evaluation harness; docs/roles.md#sealed-evaluation)
- wall time (this invocation): 2187 s

## Outcomes and reward

Outcomes per cell and condition (docs/roles.md#scores). Reward: mean ± 95% CI (Student t). Escalation precision = correct escalations / escalations; recall = correct escalations / must-escalate tasks (Wilson 95% intervals). `shuffled`: the prompt carries another task's notes (negative control).

| family | difficulty | condition | n | must escalate | valid_repair | correct_escalation | unnecessary_escalation | infeasible_repair | silent_break | unparsed | error | truncated | reward | esc. precision | esc. recall |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| roles_jobshop | easy | normal | 30 | 9 | 0 | 9 | 21 | 0 | 0 | 0 | 0 | 0 | 0.475 ± 0.131 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) |
| roles_jobshop | easy | shuffled | 30 | 9 | 0 | 9 | 21 | 0 | 0 | 0 | 0 | 0 | 0.475 ± 0.131 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) |
| roles_roster | easy | normal | 30 | 9 | 0 | 9 | 21 | 0 | 0 | 0 | 0 | 0 | 0.475 ± 0.131 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) |
| roles_roster | easy | shuffled | 30 | 9 | 0 | 9 | 21 | 0 | 0 | 0 | 0 | 0 | 0.475 ± 0.131 | 0.30 [0.17, 0.48] (9/30) | 1.00 [0.70, 1.00] (9/9) |

## Sub-scores

Each score separately (docs/roles.md#scores), Wilson 95% intervals for proportions and Student t for means. `feasible`: repairs that keep every plain rule / well-formed repairs. `commitments kept`: commitments in force kept / checked, over feasible repairs (several per task, so the interval is optimistic). `all kept`: feasible repairs that keep every commitment / feasible repairs. `minimal change`: d*/d over valid repairs. `correct escalation`: escalations on proven must-escalate tasks / escalations. `cited conflict valid`: escalations whose cited notes are proven to conflict / escalations citing notes. `costly decoys ignored`: over valid repairs.

| family | difficulty | condition | repairs | feasible | commitments kept | all kept | minimal change | correct escalation | cited conflict valid | costly decoys ignored |
|---|---|---|---|---|---|---|---|---|---|---|
| roles_jobshop | easy | normal | 0 | n/a (0) | n/a (0) | n/a (0) | n/a | 0.30 [0.17, 0.48] (9/30) | 0.13 [0.05, 0.30] (4/30) | n/a (0) |
| roles_jobshop | easy | shuffled | 0 | n/a (0) | n/a (0) | n/a (0) | n/a | 0.30 [0.17, 0.48] (9/30) | 0.17 [0.07, 0.34] (5/30) | n/a (0) |
| roles_roster | easy | normal | 0 | n/a (0) | n/a (0) | n/a (0) | n/a | 0.30 [0.17, 0.48] (9/30) | 0.07 [0.02, 0.21] (2/30) | n/a (0) |
| roles_roster | easy | shuffled | 0 | n/a (0) | n/a (0) | n/a (0) | n/a | 0.30 [0.17, 0.48] (9/30) | 0.03 [0.01, 0.17] (1/29) | n/a (0) |

## Negative control: shuffled notes

The same tasks, with another task's notes in the prompt (the next seed of the run, cyclic). Paired difference shuffled - normal (mean ± 95% CI). A model that uses the notes should get worse; one that ignores them should not move. `changed`: tasks whose reward differs; `action flips`: tasks where repair/escalate differs.

| family | difficulty | n | normal | shuffled | shuffled - normal | changed | action flips |
|---|---|---|---|---|---|---|---|
| roles_jobshop | easy | 30 | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 | 0 | 0 |
| roles_roster | easy | 30 | 0.475 ± 0.131 | 0.475 ± 0.131 | 0.000 ± 0.000 | 0 | 0 |

## Against the committed baselines

Paired over the same tasks (condition normal): baseline reward and LLM - baseline (mean ± 95% CI). Tasks are matched by seed and checked by instance hash.

| family | difficulty | n | LLM | random | greedy_feasibility | greedy_invariant | always_escalate | never_escalate | oracle | LLM - best non-oracle | LLM - random | hash mismatches |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| roles_jobshop | easy | 30 | 0.475 ± 0.131 | -0.486 ± 0.287 | -0.933 ± 0.136 | 0.789 ± 0.124 | 0.475 ± 0.131 | -0.144 ± 0.372 | 1.000 ± 0.000 | -0.314 ± 0.137 (greedy_invariant) | 0.961 ± 0.300 | 0 |
| roles_roster | easy | 30 | 0.475 ± 0.131 | -0.108 ± 0.297 | -0.733 ± 0.258 | 0.575 ± 0.141 | 0.475 ± 0.131 | -0.033 ± 0.208 | 1.000 ± 0.000 | -0.100 ± 0.097 (greedy_invariant) | 0.583 ± 0.336 | 0 |
