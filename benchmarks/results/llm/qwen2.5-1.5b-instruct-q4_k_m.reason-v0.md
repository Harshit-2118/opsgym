# opsgym language-model baseline (generated)

- model: qwen2.5-1.5b-instruct-q4_k_m
- template: reason-v0 (sha256 46fd60051ee8, text in src/opsgym/baselines/llm.py)
- decoding: temperature 0, top_p 1, max_tokens 1024, seed 0
- tasks: families knapsack; difficulties easy; test-split seeds 0..9
- opsgym: 0.1.0; tasks and verifiers as at commit 733897b (unchanged since); harness as in the commit that adds this file
- python: 3.13.15
- ortools: 9.15.6755
- reference: CP-SAT / exact DP, 60 s limit, 1 CP-SAT worker
- model file: Qwen/Qwen2.5-1.5B-Instruct-GGUF qwen2.5-1.5b-instruct-q4_k_m.gguf (sha256 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e)
- runtime: llama.cpp llama-server b13171 (commit 88405c1af), official ubuntu-x64 CPU build, -t 4 -c 4096 --parallel 1, CPU only (Intel i9-12950HX, shared, load average 40-90)
- server command: llama-server -m qwen2.5-1.5b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 18731 -t 4 -tb 4 -c 4096 --parallel 1 --no-webui --seed 0 (the same server process as the direct-v0 run)
- wall time: 579 s (10 requests, one at a time)
- purpose: diagnostic only: does the reasoning-permitting template change the outcome on knapsack easy?

Outcomes per cell: feasible / infeasible / bad_format / no_json / error (see `opsgym.baselines.llm`). `truncated`: replies cut off at `max_tokens`. Gap is in % of the proven optimum, over feasible answers only; reward is over all seeds (every non-feasible outcome scores 0). Mean ± 95% CI (Student t). `- random` and `- greedy` are paired reward differences against the committed baselines on the same seeds.

| family | difficulty | n | feasible | infeasible | bad_format | no_json | error | truncated | optimal | gap % (feasible) | reward | random reward | greedy reward | LLM - random | LLM - greedy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| knapsack | easy | 10 | 0 | 9 | 0 | 1 | 0 | 1 | 0 | n/a | 0.000 ± 0.000 | 0.715 ± 0.138 | 0.977 ± 0.030 | -0.715 ± 0.138 | -0.977 ± 0.030 |

Totals over 10 tasks: feasible 0, infeasible 9, bad_format 0, no_json 1, error 0; truncated 1.
Reference objectives that differ from the committed baseline CSV: 0.
