# opsgym language-model baseline (generated)

- model: qwen2.5-1.5b-instruct-q4_k_m
- template: direct-v0 (sha256 55485fee68c1, text in src/opsgym/baselines/llm.py)
- decoding: temperature 0, top_p 1, max_tokens 256, seed 0
- tasks: families jobshop,cvrp,knapsack,rostering,order_batching,jobshop_repair,roster_repair; difficulties easy; test-split seeds 0..29
- opsgym: 0.1.0; tasks and verifiers as at commit 733897b (unchanged since); harness as committed in 5ac3675; outcomes re-scored from the stored replies with --rescore after bad_format was extended to type/shape errors (no model call)
- python: 3.13.15
- ortools: 9.15.6755
- reference: CP-SAT / exact DP, 60 s limit, 1 CP-SAT worker
- model file: Qwen/Qwen2.5-1.5B-Instruct-GGUF qwen2.5-1.5b-instruct-q4_k_m.gguf (sha256 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e)
- runtime: llama.cpp llama-server b13171 (commit 88405c1af), official ubuntu-x64 CPU build, -t 4 -c 4096 --parallel 1, CPU only (Intel i9-12950HX, shared, load average 40-90)
- server command: llama-server -m qwen2.5-1.5b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 18731 -t 4 -tb 4 -c 4096 --parallel 1 --no-webui --seed 0
- wall time: 7166 s (210 requests, one at a time; model time 1.99 h)

Outcomes per cell: feasible / infeasible / bad_format / no_json / error (see `opsgym.baselines.llm`). `truncated`: replies cut off at `max_tokens`. Gap is in % of the proven optimum, over feasible answers only; reward is over all seeds (every non-feasible outcome scores 0). Mean ± 95% CI (Student t). `- random` and `- greedy` are paired reward differences against the committed baselines on the same seeds.

| family | difficulty | n | feasible | infeasible | bad_format | no_json | error | truncated | optimal | gap % (feasible) | reward | random reward | greedy reward | LLM - random | LLM - greedy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| jobshop | easy | 30 | 0 | 30 | 0 | 0 | 0 | 0 | 0 | n/a | 0.000 ± 0.000 | 0.620 ± 0.105 | 0.933 ± 0.027 | -0.620 ± 0.105 | -0.933 ± 0.027 |
| cvrp | easy | 30 | 0 | 30 | 0 | 0 | 0 | 0 | 0 | n/a | 0.000 ± 0.000 | 0.721 ± 0.068 | 0.871 ± 0.046 | -0.721 ± 0.068 | -0.871 ± 0.046 |
| knapsack | easy | 30 | 0 | 30 | 0 | 0 | 0 | 0 | 0 | n/a | 0.000 ± 0.000 | 0.709 ± 0.067 | 0.984 ± 0.011 | -0.709 ± 0.067 | -0.984 ± 0.011 |
| rostering | easy | 30 | 0 | 0 | 30 | 0 | 0 | 0 | 0 | n/a | 0.000 ± 0.000 | 0.629 ± 0.102 | 0.884 ± 0.093 | -0.629 ± 0.102 | -0.884 ± 0.093 |
| order_batching | easy | 30 | 2 | 28 | 0 | 0 | 0 | 0 | 0 | 24.0 ± 185.5 | 0.051 ± 0.073 | 0.817 ± 0.056 | 0.869 ± 0.042 | -0.767 ± 0.092 | -0.818 ± 0.088 |
| jobshop_repair | easy | 30 | 0 | 30 | 0 | 0 | 0 | 0 | 0 | n/a | 0.000 ± 0.000 | 0.648 ± 0.089 | 0.993 ± 0.007 | -0.648 ± 0.089 | -0.993 ± 0.007 |
| roster_repair | easy | 30 | 0 | 0 | 30 | 0 | 0 | 0 | 0 | n/a | 0.000 ± 0.000 | 0.965 ± 0.068 | 0.967 ± 0.068 | -0.965 ± 0.068 | -0.967 ± 0.068 |

Totals over 210 tasks: feasible 2, infeasible 148, bad_format 60, no_json 0, error 0; truncated 0.
Reference objectives that differ from the committed baseline CSV: 0.
