# Claim ledger

Every number in the README, `docs/roles.md` and `docs/streams.md` has a row here: the claim, the file
that proves it, the command that produced the file, the commit the command ran at, and
the hardware. Numbers in the other docs pages (`docs/baselines.md`,
`docs/environment.md`, `docs/tasks.md`) come from the files named in the
non-roles rows below and are listed there next to their source.

Hardware abbreviations: **i9 shared** = Intel Core i9-12950HX (24 threads), a shared
machine under heavy load from other jobs, CPU only, Python 3.13.15, OR-Tools 9.15.6755,
one CP-SAT worker per solve.

## Roles line (README "Roles: repair with stakes", docs/roles.md)

Commands: `R-test` = `python benchmarks/roles_benchmark.py --split test --seeds 30 --jobs 8`
(the sealed final run). `R-dev` = `python benchmarks/roles_benchmark.py --split dev --seeds 30 --jobs 8`.
Both ran at commit `81e6490` on i9 shared (8 processes; 90 s and 34 s wall time).
The evidence files are under `benchmarks/results/roles/`.

| claim | evidence | command | commit | hardware |
|---|---|---|---|---|
| 240 sealed tasks (2 families × 4 settings × seeds 0–29), 9 of 30 must-escalate in every cell | `roles_v0_test.md` (Instances), `roles_v0_test_instances.csv` | R-test | 81e6490 | i9 shared |
| every verdict and optimum proven by CP-SAT (240/240) | `roles_v0_test.md` (Instances: proven) | R-test | 81e6490 | i9 shared |
| reward table per cell and policy (README table; docs/roles.md Results tables, all means and 95% CIs) | `roles_v0_test.md` (Main table), `roles_v0_test.csv` | R-test | 81e6490 | i9 shared |
| headroom 0.21 / 0.21 / 0.31 (jobshop), 0.43 / 0.48 / 0.53 (roster), 0.53 (heldout); range 0.21–0.53 | `roles_v0_test.md` (Headroom) | R-test | 81e6490 | i9 shared |
| best baseline: note-reading greedy on public cells; always-escalate (0.475) on heldout; tie on roster hard | `roles_v0_test.md` (Headroom, Main table) | R-test | 81e6490 | i9 shared |
| blind exact solver silently breaks a commitment on 172/180 public tasks, 118/126 solvable | `roles_v0_test.csv` (policy `blind_solver`, condition `normal`, outcome `silent_break`, setting ≠ heldout) | R-test | 81e6490 | i9 shared |
| feasibility-only greedy silently breaks one on 132/180 public tasks | `roles_v0_test.csv` (policy `greedy_feasibility`) | R-test | 81e6490 | i9 shared |
| text_oracle scores 1.000 on all 180 public tasks | `roles_v0_test.csv` (policy `text_oracle`) | R-test | 81e6490 | i9 shared |
| note-reading greedy: recall 9/9 per public cell, precision 0.30–0.56; no valid repair on roster hard (0/21) | `roles_v0_test.md` (Main table) | R-test | 81e6490 | i9 shared |
| literal_solver costs 0.06–0.21 vs the oracle; 16/126 unnecessary escalations on public cells; obeys every costly decoy | `roles_v0_test.md` (Main table), `roles_v0_test.csv` | R-test | 81e6490 | i9 shared |
| shuffled control: text-reader drops 0.26–1.89 (all CIs exclude 0); oracle and non-readers changed on 0/240 tasks; greedy_invariant 111/240, never_escalate 71/240, text_oracle 173/240 changed | `roles_v0_test.md` (Negative control), `roles_v0_test.csv` (condition `shuffled` vs `normal`) | R-test | 81e6490 | i9 shared |
| 38 of 210 donor commitments resolve under shuffle (roster medium + hard) | recomputed from the sealed tasks: `fam.read_notes(task.instance, donor_notes)` over seeds 0–29, donor = next seed (a one-off analysis inside `unseal`, not committed as a file) | see the claim | 81e6490 | i9 shared |
| exact-hash overlap between the 240 sealed and 180 dev instances: 0 | `roles_v0_test.md` (last line) | R-test (after R-dev) | 81e6490 | i9 shared |
| generation median 0.13–2.8 s per cell; prompts about 3,000–4,400 characters (medians) | `roles_v0_test.md` (Instances) | R-test | 81e6490 | i9 shared |
| dev split results (development only) | `roles_v0_dev.md`, `roles_v0_dev.csv` | R-dev | 81e6490 | i9 shared |
| reward constants (1, 0.5 + 0.5·d*/d, 0.25, 0, −1), 30% label mix, presets, sizes | `src/opsgym/roles/core.py` (`REWARD`, `label_target`), `src/opsgym/roles/{jobshop,roster}.py` (`presets`) | n/a (definitions) | 23b43dd | n/a |
| ~15 prompt tokens/s CPU throughput (README "What doesn't work yet") | `benchmarks/results/llm/qwen2.5-1.5b-instruct-q4_k_m.meta.json` and `docs/baselines.md#language-model-baselines` | `python -m opsgym.baselines.llm ... --families all --difficulties easy --seeds 30 --max-tokens 256` | 733897b (tasks), 5ac3675 (harness) | i9 shared, llama.cpp b13171, 4 threads |

## Main families (README "Results")

| claim | evidence | command | commit | hardware |
|---|---|---|---|---|
| random / greedy mean reward per family and difficulty (README Results table) | `benchmarks/results/baselines_v0.csv`, `baselines_v0.md` | `python benchmarks/benchmark.py --seeds 30 --jobs 6` | 226a232 | Python 3.13.15, OR-Tools 9.15.6755, 6 processes, CPU (machine not recorded in the run metadata) |
| optimality proven on all 630 instances | `baselines_v0.md` (Reference solves) | same | 226a232 | same |
| greedy leaves 0.11–0.26 (jobshop, cvrp, order_batching medium/hard), 0.21 (jobshop_repair hard), 0.39 (rostering hard), 0.77 (roster_repair hard) | `baselines_v0.md` (Paired comparisons and headroom) | same | 226a232 | same |
| greedy rostering stuck on 9/30 hard; direct-substitution repair fails on 13/30 medium and 23/30 hard roster_repair | `baselines_v0.csv` (feasible = 0) | same | 226a232 | same |
| near-saturated cells: knapsack gap 1.6–3.5%, jobshop_repair easy 0.7%, roster_repair easy optimal when feasible | `baselines_v0.md` | same | 226a232 | same |
| Qwen2.5-1.5B: 2 feasible of 210 easy tasks, below random in every family | `benchmarks/results/llm/qwen2.5-1.5b-instruct-q4_k_m.csv`, `.md`, `.meta.json` | see `docs/baselines.md#language-model-baselines` | 733897b (tasks), 5ac3675 (harness) | i9 shared, llama.cpp b13171, 4 threads |
| 42 Gymnasium IDs pass `check_env` (plus 6 roles IDs) | `tests/test_envs.py`, `tests/test_roles.py` (CI) | `python -m pytest -q` | CI on main | GitHub Actions ubuntu-latest |
| Prompts are 700 to 2,600 characters (docs/environment.md) | no committed file; deterministic, recomputable as `len(opsgym.generate(f, s, d).prompt)` over seeds 0–19 of every family and difficulty | none committed | `d032505` | any (deterministic) |

## Continual-learning streams (README streams section, docs/streams.md)

All stream numbers come from one run of the code at `8304306`; the CSVs are the raw data and `streams_v0.md` is generated from them.

| claim | evidence | command | commit | hardware |
|---|---|---|---|---|
| Stream baselines, ACC and BWT for random, greedy, oracle and the toy bandit (sequential, uniform, curriculum) on all four streams (README streams table; docs/streams.md ACC/BWT table) | [`streams_metrics_v0.csv`](benchmarks/results/streams/streams_metrics_v0.csv), summary [`streams_v0.md`](benchmarks/results/streams/streams_v0.md) | `python benchmarks/streams_benchmark.py --seeds 30 --jobs 8` | `8304306` | Intel i9-12950HX, CPU only, 8 processes, Python 3.12.14, OR-Tools 9.15 |
| FWT, forgetting, AURC, time-to-decay and phases decayed for the bandit (docs/streams.md) | [`streams_metrics_v0.csv`](benchmarks/results/streams/streams_metrics_v0.csv), [`streams_v0.md`](benchmarks/results/streams/streams_v0.md) | `python benchmarks/streams_benchmark.py --seeds 30 --jobs 8` | `8304306` | Intel i9-12950HX, CPU only, 8 processes, Python 3.12.14, OR-Tools 9.15 |
| Fixed policies: BWT, FWT and forgetting exactly 0; greedy and oracle intervals 0 | [`streams_R_v0.csv`](benchmarks/results/streams/streams_R_v0.csv) (identical rows), [`streams_metrics_v0.csv`](benchmarks/results/streams/streams_metrics_v0.csv) | `python benchmarks/streams_benchmark.py --seeds 30 --jobs 8` | `8304306` | Intel i9-12950HX, CPU only, 8 processes, Python 3.12.14, OR-Tools 9.15 |
| Oracle reward 1.000 on all 960 stream evaluation tasks (every reference proven optimal) | [`streams_eval_v0.csv`](benchmarks/results/streams/streams_eval_v0.csv) column `oracle` | `python benchmarks/streams_benchmark.py --seeds 30 --jobs 8` | `8304306` | Intel i9-12950HX, CPU only, 8 processes, Python 3.12.14, OR-Tools 9.15 |
| ScaleDrift, sequential bandit: easy-phase score 0.957 right after training on it, 0.898 at the end | [`streams_v0.md`](benchmarks/results/streams/streams_v0.md) (mean R), [`streams_R_v0.csv`](benchmarks/results/streams/streams_R_v0.csv) | `python benchmarks/streams_benchmark.py --seeds 30 --jobs 8` | `8304306` | Intel i9-12950HX, CPU only, 8 processes, Python 3.12.14, OR-Tools 9.15 |
| ScaleDrift and Recurring: `sample32` is the best arm on every easy cell; `greedy` is best on hard jobshop and rostering (ScaleDrift hard: 0.874 vs 0.636 and 0.679 vs 0.497); ScaleDrift cvrp hard is a near-tie (0.751 vs 0.745) | [`streams_eval_v0.csv`](benchmarks/results/streams/streams_eval_v0.csv) (per-task arm rewards) | `python benchmarks/streams_benchmark.py --seeds 30 --jobs 8` | `8304306` | Intel i9-12950HX, CPU only, 8 processes, Python 3.12.14, OR-Tools 9.15 |
| Headroom 0.14–0.21 ACC between the oracle (1.000) and the best bandit schedule per stream | derived from [`streams_v0.md`](benchmarks/results/streams/streams_v0.md): 1 − 0.836, 1 − 0.791, 1 − 0.860, 1 − 0.809 | `python benchmarks/streams_benchmark.py --seeds 30 --jobs 8` | `8304306` | Intel i9-12950HX, CPU only, 8 processes, Python 3.12.14, OR-Tools 9.15 |
| Curriculum − uniform paired differences (ACC, BWT, forgetting, AURC; 16 numbers), including +0.006 ± 0.005 ACC on ConstraintDrift | [`streams_v0.md`](benchmarks/results/streams/streams_v0.md) (paired-difference tables), per-seed rows in [`streams_metrics_v0.csv`](benchmarks/results/streams/streams_metrics_v0.csv) | `python benchmarks/streams_benchmark.py --seeds 30 --jobs 8` | `8304306` | Intel i9-12950HX, CPU only, 8 processes, Python 3.12.14, OR-Tools 9.15 |
| Stream seed 0 rows of Recurring and ConstraintDrift reproduce exactly | CI step "Streams benchmark smoke"; [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | `python benchmarks/streams_benchmark.py --seeds 1 --streams Recurring,ConstraintDrift --check-committed` | `8304306` | GitHub Actions ubuntu-latest, Python 3.10 and 3.13 |
| 4 stream IDs pass `check_env` and the determinism tests | `tests/test_streams_env.py` (CI) | `python -m pytest -q` | CI on main | GitHub Actions ubuntu-latest |
