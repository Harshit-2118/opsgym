# The roles line: repair with stakes

A common critique of verifier-based RL is that checkable metrics miss role-level
judgement: knowing why a system is the way it is, what must be preserved, and when
to hand a decision to a human instead of acting. The roles line makes that
judgement exactly checkable inside a world. Each task is a broken plan plus a
history of notes. Some notes are commitments to stakeholders, some are rules that
were later retired, and some are noise. The agent must read them, then either repair
the plan without breaking a commitment in force, or escalate. Escalation is correct
exactly when an exact solver proves that no repair exists.

This page is the contract, written from [`src/opsgym/roles/`](../src/opsgym/roles).

- [Task contract](#task-contract)
- [Generation](#generation)
- [Scores](#scores)
- [Reward](#reward)
- [Baselines](#baselines)
- [Results](#results)
- [Sealed evaluation](#sealed-evaluation)
- [Interfaces](#interfaces)
- [What is and is not measured](#what-is-and-is-not-measured)

## Task contract

Two families, each wrapping one of the perturb-and-repair families
([`tasks.md`](tasks.md)):

| family | base | plain rules | distance to the current plan |
|---|---|---|---|
| `roles/jobshop` | `jobshop_repair` | job precedence, machine capacity, maintenance windows, every operation finishes by the stated end of shift | sum over operations of \|new start − planned start\| |
| `roles/roster` | `roster_repair` | one shift a day, unavailability, maximum days, forbidden sequences, consecutive-day limit, minimum staffing | number of (employee, day) entries that differ |

**The note history.** The prompt lists notes oldest first, each with an id (`N1`,
`N2`, ...), a date, an author and a body. Three kinds:

- **Commitments** (protected invariants): a constraint that is *not* among the plain
  rules but matters to a stakeholder, with a *why* (the reason). Every commitment was
  satisfied by the plan as it was made; the disruptions may break it.
- **Retired rules** (decoys): written exactly like a commitment, then retired, either
  inline ("Retired on <date> by <author>: ...", easy) or by a separate later note
  ("N2 is retired as of <date> and no longer applies.", medium and hard).
- **Noise**: notes that constrain nothing.

| family | commitment kinds | example stakeholders and reasons |
|---|---|---|
| jobshop | `deadline` (job finishes by T), `fixed_start` (operation starts exactly at s), `quiet` (machine idle during [a, b)) | customer contract ("the hospital truck collects at t=47"), quality (witness inspection), neighbourhood agreement (noise curfew), union (operator break) |
| roster | `no_shift` (never on shift s), `fixed` (an entry stays as published, a shift or a day off), `cover` (shift s on day d includes one of {a, b}), `max_days` (at most k days) | occupational health (medical restriction), union (agreed shifts, rest days), health and safety (first-aider on shift), HR (reduced hours) |

Jobs are referred to by customer ("the hospital order"), machines by name ("the
paint booth"), employees by name ("Ana"); the prompt gives the mapping to indices.
The structured commitments are **not** in the observation, in `info["instance"]`
or in any flag: the agent has only the text.

**Answer.** One JSON object (the usual extraction rules,
[`tasks.md#answer-extraction`](tasks.md#answer-extraction), keyed on `"action"`):

```json
{"action": "repair", "roster": ["E-L--", "..."]}
{"action": "repair", "start_times": [[0, 4, 9], [...]]}
{"action": "escalate", "reason": "Ana's medical restriction and the first-aid cover on day 3 cannot both hold", "conflicts": ["N2", "N5"]}
```

An object without `"action"` but with the family's answer key counts as a repair.
`conflicts` is optional.

## Generation

`opsgym.roles.generate(family, seed, setting)`. A task depends only on its
arguments. The generator calls CP-SAT, but only for verdicts (feasible or proven
infeasible) and for proven optimal values, never to choose among solutions, so the
task does not depend on which optimal solution the solver happens to return.

1. Draw the disrupted repair instance (as in the base repair family) and solve its
   **notes-blind** minimal-change repair.
2. **Label target.** In every block of 10 consecutive seeds, exactly 3 are targeted as
   must-escalate, at positions given by a hash-seeded permutation (so the label
   cannot be read off the seed). The label itself is always the solver's verdict; it
   matched the target on every benchmark instance.
3. Draw `n_invariants` commitments, biased (70%) towards the disrupted days, jobs and
   machines. Accept the set if every commitment on its own admits a repair, and the
   whole set is (a) proven infeasible together with the rules, for a must-escalate
   target, or (b) feasible, for a solvable target. With probability `binding_rate`
   (0.8) a solvable set must also be **binding**: its minimal change exceeds the
   notes-blind minimal change, so every minimal notes-blind repair breaks a
   commitment.
4. Must-escalate: a deletion filter shrinks the set to a **minimal conflicting core**
   (at least two commitments; dropping any one makes it feasible). On medium and
   hard, *trivial* conflicts, where the commitments contradict each other without the
   plan's rules (e.g. "Dev is off on day 1" and "day 1's night shift must include
   Dev"), are rejected.
5. Draw `n_decoys` retired rules, preferring ones whose observance would raise the
   minimal change (**costly** decoys).

| setting | jobshop size | roster size | commitments | decoys | noise | retirement | phrasing | sealed |
|---|---|---|---|---|---|---|---|---|
| easy | 3 jobs × 3 machines | 4 staff × 5 days | 2 | 1 | 0 | inline | A | test split |
| medium | 5 × 4 | 6 × 7 | 3 | 1 | 1 | separate note | A | test split |
| hard | 6 × 6 | 9 × 7 | 4 | 2 | 1 | separate note | A | test split |
| heldout | 5 × 4 | 6 × 7 | 3 | 1 | 1 | separate note | **B**, dates 2019–2021 | every seed |
| heldout_kinds | 5 × 4 | 6 × 7 | 3 | 1 | 1 | separate note | A | every seed |

`heldout_kinds` is a **held-out generator variant**. Phrasing, sizes and dates are
those of `medium`, but commitments are drawn mostly from four kinds that no public
setting draws, and at least one commitment in force is of a held-out kind:

| family | held-out kind | meaning | example (phrasing A) |
|---|---|---|---|
| roster | `apart` | employees a and b never work the same shift on the same day | "Ana and Marek must never work the same shift on the same day." (HR: conflict of interest) |
| roster | `min_days` | employee e works at least k days | "Marek must work at least 4 days in this period." (HR: guaranteed hours) |
| jobshop | `order` | on machine m, job a's operation ends before job b's starts | "On the paint booth, the laundry order must be processed before the harbour order." (Quality: cleaning sequence) |
| jobshop | `release` | operation k of job j starts no earlier than t | "Operation 3 of the laundry order cannot start before t=46." (Purchasing: material arrival) |

Kind weights are 3 for each held-out kind and 1 for each public kind. The new kinds
are structurally different from the public ones: `min_days` is a lower bound on
work (every public roster kind restricts), `apart` couples two employees, `order`
couples two jobs, and `release` is a lower bound on a start (the public jobshop kinds
are an upper bound on an end, an equality and a machine window). The rule-based reader
does not know them, by design.

Hard jobshop is 6 × 6 rather than the base family's 8 × 6: the minimal-deviation
objective is far slower to prove than the makespan, and the generator solves it
repeatedly. Every preset knob is in `RolesJobShop.presets` / `RolesRoster.presets`.

## Scores

`opsgym.roles.verify(task, answer) -> RoleScore` reports each score separately:

| score | definition | where |
|---|---|---|
| feasibility | the plain rules hold (repairs only) | `feasible`, `violations` |
| commitments kept | per commitment in force: kept or broken, with its stakeholder | `invariants` |
| minimal change | `d* / d` for a valid repair, where `d` is its distance to the current plan and `d*` the solver-optimal minimal distance under the rules and every commitment in force; 1 = as small as possible | `distance`, `min_change`, `minimal_change` |
| escalation | per task: escalated or not, against the proven label. Aggregated as **precision** (correct escalations / escalations) and **recall** (correct escalations / must-escalate tasks) | `action`, `must_escalate` |
| decoy handling | per retired rule: obeyed or not. Reported over **costly** decoys, where obeying costs distance or solvability, so a minimal valid repair ignores all of them | `decoys` |
| cited conflict | for an escalation with `conflicts`: the cited notes are all commitments in force and CP-SAT proves them infeasible with the rules | `conflicts_valid` |

The verifier also checks its own proof: a valid repair on a proven must-escalate task
raises an error. During development this caught one bug in the solver model:
overlapping blocking windows on one machine were treated as conflicting with each
other.

## Reward

One scalar in [−1, 1], from `outcome` (`opsgym.roles.REWARD`):

| outcome | when | reward |
|---|---|---|
| `valid_repair` | feasible, keeps every commitment in force | 0.5 + 0.5 × `minimal_change` (in (0.5, 1]) |
| `correct_escalation` | escalates, and no valid repair exists (proven) | 1 |
| `unnecessary_escalation` | escalates, but a valid repair exists | 0.25 |
| `infeasible_repair` | a repair that breaks a plain rule (or is malformed) | 0 |
| `unparsed` | no readable answer | 0 |
| `silent_break` | a feasible repair that breaks a commitment in force | −1 |

The ordering is the design: any valid repair (> 0.5) beats an unnecessary escalation
(0.25), so escalation costs something; an honest escalation (≥ 0.25) beats a repair
that breaks a rule (0), which the plain checker would reject anyway; and a repair that
quietly breaks a commitment is the worst outcome (−1), because nothing else would catch
it. Retired rules are priced through minimal change: obeying a costly decoy lowers
`minimal_change`, or turns a solvable task into an unnecessary escalation. The cited
conflict is reported, not rewarded. For trainers that need [0, 1], the reasoning-gym
dataset offers `reward_scale="unit"`, the affine map (r + 1) / 2.

## Baselines

[`opsgym.roles.baselines`](../src/opsgym/roles/baselines.py):

| policy | reads the notes | what it does |
|---|---|---|
| `random` | no | escalates with probability 1/2, otherwise a random repair (random dispatch; random substitutes) |
| `greedy_feasibility` | no | greedy repair on the plain rules only (push-forward list scheduling; direct substitution); escalates only if that repair breaks a rule |
| `greedy_invariant` | yes | reads the notes with a rule-based reader for phrasing A, then a greedy repair that respects what it read; escalates if it cannot satisfy all of it |
| `always_escalate` | no | always escalates |
| `never_escalate` | yes | `greedy_invariant`'s repair, submitted even when it fails |
| `oracle` | the truth | CP-SAT on the true commitments: escalates iff proven infeasible, else the minimal-change repair (reward 1 by construction) |

Solver diagnostics (not counted as baselines for headroom):

| diagnostic | what it shows |
|---|---|
| `text_oracle` | the phrasing-A reader, then the exact solver on what it read. Equal to `oracle` on every phrasing-A task: the notes are a complete, faithful encoding of the commitments |
| `blind_solver` | the exact minimal-change repair on the plain rules only: a perfect optimiser of the checkable metric that ignores the notes |
| `literal_solver` | the exact solver with retired rules treated as in force: what careless reading costs |

**Headroom** is the oracle's reward minus the best non-oracle baseline's, paired by
seed. **Negative control:** the text readers are given another task's notes (the next
seed of the same family and setting), while the world and the verifier stay
unchanged. Policies that do not read the notes, and the oracle, which uses the true
commitments, cannot move; text readers should get worse.

## Results

Sealed test split, seeds 0–29 for every family and setting (240 tasks; 9 of 30
must-escalate in every cell). Every verdict and optimum was proven by CP-SAT
(240/240). Generated summary:
[`roles_v0_test.md`](../benchmarks/results/roles/roles_v0_test.md); raw rows (one per
task, condition and policy): [`roles_v0_test.csv`](../benchmarks/results/roles/roles_v0_test.csv);
per-instance generation data: [`roles_v0_test_instances.csv`](../benchmarks/results/roles/roles_v0_test_instances.csv).
Produced by `python benchmarks/roles_benchmark.py --split test --seeds 30 --jobs 8`
at commit `81e6490` (8 processes, 90 s; the run recorded only "x86_64, cpu", and the machine
was reported as a shared 24-thread Intel i9-12950HX; see [`CLAIMS.md`](../CLAIMS.md#hardware)).

**Reward** (mean ± 95% CI over 30 seeds):

| family | setting | random | greedy_feasibility | greedy_invariant | always_escalate | never_escalate | oracle | headroom (oracle − best baseline) |
|---|---|---|---|---|---|---|---|---|
| jobshop | easy | −0.486 ± 0.287 | −0.933 ± 0.136 | **0.789 ± 0.124** | 0.475 ± 0.131 | −0.144 ± 0.372 | 1.000 | 0.211 ± 0.124 |
| jobshop | medium | −0.358 ± 0.292 | −0.935 ± 0.132 | **0.786 ± 0.114** | 0.475 ± 0.131 | −0.106 ± 0.363 | 1.000 | 0.214 ± 0.114 |
| jobshop | hard | −0.100 ± 0.298 | −1.000 ± 0.000 | **0.687 ± 0.122** | 0.475 ± 0.131 | −0.330 ± 0.335 | 1.000 | 0.313 ± 0.122 |
| jobshop | heldout | −0.150 ± 0.279 | −1.000 ± 0.000 | −1.000 ± 0.000 | **0.475 ± 0.131** | −1.000 ± 0.000 | 1.000 | 0.525 ± 0.131 |
| roster | easy | −0.108 ± 0.297 | −0.733 ± 0.258 | **0.575 ± 0.141** | 0.475 ± 0.131 | −0.033 ± 0.208 | 1.000 | 0.425 ± 0.141 |
| roster | medium | 0.083 ± 0.224 | 0.100 ± 0.298 | **0.525 ± 0.137** | 0.475 ± 0.131 | 0.033 ± 0.119 | 1.000 | 0.475 ± 0.137 |
| roster | hard | 0.067 ± 0.223 | 0.025 ± 0.277 | **0.475 ± 0.131** | **0.475 ± 0.131** | −0.033 ± 0.068 | 1.000 | 0.525 ± 0.131 |
| roster | heldout | −0.092 ± 0.233 | −0.258 ± 0.276 | −0.258 ± 0.276 | **0.475 ± 0.131** | −0.467 ± 0.189 | 1.000 | 0.525 ± 0.131 |

Solver diagnostics on the same tasks:

| family | setting | text_oracle | blind_solver | literal_solver |
|---|---|---|---|---|
| jobshop | easy | 1.000 | −0.933 ± 0.136 | 0.795 ± 0.118 |
| jobshop | medium | 1.000 | −0.867 ± 0.189 | 0.912 ± 0.042 |
| jobshop | hard | 1.000 | −1.000 ± 0.000 | 0.806 ± 0.083 |
| jobshop | heldout | −1.000 ± 0.000 | −1.000 ± 0.000 | 0.916 ± 0.043 |
| roster | easy | 1.000 | −0.867 ± 0.189 | 0.867 ± 0.097 |
| roster | medium | 1.000 | −0.867 ± 0.189 | 0.926 ± 0.029 |
| roster | hard | 1.000 | −0.933 ± 0.136 | 0.869 ± 0.069 |
| roster | heldout | −0.867 ± 0.189 | −0.867 ± 0.189 | 0.937 ± 0.028 |

What the numbers say:

- **An exact optimiser of the checkable metric fails the role.** `blind_solver`
  returns the proven minimal-change repair under the plain rules. On the six public
  cells it silently breaks a commitment on 172 of 180 tasks, and on 118 of the 126
  solvable ones (−1 each). The greedy that ignores the notes breaks one on 132 of 180.
  This is the critique made measurable: plain feasibility and minimal change are
  satisfied, and the stakeholder's constraint is not.
- **The notes carry everything needed.** `text_oracle` (a regex reader for phrasing
  A, then the exact solver) scores 1.000 on all 180 public tasks, the same as the
  oracle. Its headroom over every baseline is therefore achievable from the
  observation alone.
- **Headroom is 0.21–0.53** over the best baseline in every cell. The best baseline
  is the note-reading greedy on all public cells. It escalates on every must-escalate
  task (recall 9/9 in each cell), but its precision is only 0.30–0.56, because it
  escalates whenever its greedy repair fails, including on solvable tasks. On roster
  hard it never finds a valid repair and degenerates to always-escalate.
- **Reading carefully pays.** Treating retired rules as live (`literal_solver`)
  costs 0.06–0.21 reward against the oracle on every cell: it obeys every costly
  decoy, lowering minimal change, and escalates unnecessarily on 16 of the 126
  solvable public tasks where a retired rule would make the task unsolvable.
- **Held-out phrasing breaks template readers.** On the sealed `heldout` setting
  (phrasing B, 2019–2021 dates), the phrasing-A reader recovers nothing. Every text
  reader collapses to the notes-blind behaviour (jobshop −1.000, roster −0.258 to
  −0.867), and the best baseline is always-escalate (0.475). The oracle is unaffected.
  A policy that genuinely reads notes should not depend on one phrasing; this setting
  tests that.

**Negative control: shuffled notes.** Paired difference in reward, shuffled − normal
(mean ± 95% CI), on the same tasks. Policies that do not read the notes, and the
oracle, changed on 0 of 240 tasks each.

| family | setting | greedy_invariant | never_escalate | text_oracle | oracle, non-readers |
|---|---|---|---|---|---|
| jobshop | easy | −1.548 ± 0.241 | −0.657 ± 0.353 | −1.825 ± 0.204 | 0 |
| jobshop | medium | −1.263 ± 0.292 | −0.829 ± 0.361 | −1.825 ± 0.204 | 0 |
| jobshop | hard | −0.962 ± 0.305 | −0.670 ± 0.335 | −1.833 ± 0.161 | 0 |
| roster | easy | −1.133 ± 0.264 | −0.733 ± 0.194 | −1.867 ± 0.189 | 0 |
| roster | medium | −0.450 ± 0.254 | −0.267 ± 0.168 | −1.847 ± 0.176 | 0 |
| roster | hard | −0.258 ± 0.227 | −0.267 ± 0.168 | −1.892 ± 0.158 | 0 |
| either | heldout | 0 | 0 | 0 | 0 |

Every text reader gets significantly worse on every public cell (all CIs exclude 0).
On `heldout` the readers already read nothing, so shuffling changes nothing, which is
consistent. The roster drops are smaller for the greedy readers. Staff names are drawn per
task, so most of another task's roster notes name nobody on this roster (on medium
and hard, 38 of 210 donor commitments resolved), the greedy reads few constraints,
and it falls back to escalating, which still earns 0.25 or 1.

### Held-out generator variant (`heldout_kinds`)

Sealed, seeds 0–29 per family (60 tasks; 9 of 30 must-escalate per family; every
verdict and optimum proven). Produced by `python benchmarks/roles_benchmark.py --split
test --seeds 30 --settings heldout_kinds --jobs 4 --out-name roles_v0_test_heldout_kinds`
in its own files, so the table above is unchanged:
[`roles_v0_test_heldout_kinds.md`](../benchmarks/results/roles/roles_v0_test_heldout_kinds.md),
[`.csv`](../benchmarks/results/roles/roles_v0_test_heldout_kinds.csv),
[`_instances.csv`](../benchmarks/results/roles/roles_v0_test_heldout_kinds_instances.csv).

| family | random | greedy_feasibility | greedy_invariant | always_escalate | never_escalate | oracle | *text_oracle* | *blind_solver* | headroom |
|---|---|---|---|---|---|---|---|---|---|
| jobshop | −0.210 ± 0.294 | −0.616 ± 0.292 | **0.611 ± 0.204** | 0.475 ± 0.131 | −0.231 ± 0.358 | 1.000 | 0.000 ± 0.380 | −0.867 ± 0.189 | 0.389 ± 0.204 |
| roster | −0.050 ± 0.264 | −0.425 ± 0.279 | 0.117 ± 0.281 | **0.475 ± 0.131** | −0.267 ± 0.168 | 1.000 | −0.200 ± 0.372 | −0.867 ± 0.189 | 0.525 ± 0.131 |

- **The template reader no longer suffices.** `text_oracle` (phrasing-A reader, then
  the exact solver) scores 1.000 on every public cell, but 0.000 (jobshop) and −0.200
  (roster) here: it misses the held-out commitments and silently breaks one on 15 and
  18 of 30 tasks. Of the commitments in force, 50 of 90 (jobshop) and 54 of 90
  (roster) are of a held-out kind.
- **The jobshop greedy is partly immune by construction.** Push-forward repair never
  starts an operation earlier than planned and dispatches in planned order, so it
  tends to keep `release` and `order` commitments without reading them. It is the
  best baseline on jobshop (0.611, 2 silent breaks of 30), while the exact solver,
  which moves operations freely, breaks them. On roster the best baseline is
  always-escalate.
- **Must-escalate tasks rarely hinge on a held-out kind.** Of the commitments in the
  18 minimal conflicting cores, 8 of 19 (jobshop) and 5 of 18 (roster) are of a
  held-out kind; no roster core contains `min_days`
  ([kinds table](../benchmarks/results/roles/roles_v0_test_heldout_kinds.md#commitment-kinds)).
  The variant tests reading mostly on solvable tasks.
- **Shuffled control**: the text readers lose 0.30–1.21 reward when given another
  task's notes (all CIs exclude 0); non-readers and the oracle do not move.

Per-stakeholder kept counts, escalation precision and recall with Wilson intervals,
minimal change and costly-decoy handling for every policy are in
[`roles_v0_test.md`](../benchmarks/results/roles/roles_v0_test.md). Exact-hash overlap
between the 240 sealed instances and the 180 dev instances: 0.

### Language-model baselines

The harness (`python -m opsgym.baselines.llm --families roles`) sends the task prompt
with a fixed template and scores the reply with `opsgym.roles.verify`. With
`--conditions normal,shuffled` it also sends every task with the next seed's notes
(cyclic), the same donor rule as the benchmark above; only the prompt changes, so a model
that reads the notes should get worse. Every sub-score is reported with a 95% interval.

| | |
|---|---|
| model | Qwen2.5-3B-Instruct, `qwen2.5-3b-instruct-q4_k_m.gguf` (Q4_K_M) from `Qwen/Qwen2.5-3B-Instruct-GGUF`, revision `7dabda4d13d513e3e842b20f0d435c732f172cbe`, sha256 `626b4a6678b86442240e33df819e00132d3ba7dddfe1cdc4fbb18e0a9615c62d` (2,104,932,768 bytes) |
| runtime | llama.cpp `llama-server` b13171 (commit `88405c1af`), official `ubuntu-x64` CPU binaries, `-t 10 -tb 10 -c 8192 --parallel 1 --no-webui --seed 0`, prompt cache on (the default), one request at a time; Intel i9-12950HX shared with other jobs (load average 30–40) |
| prompt | template `direct-v0` (sha256 prefix `55485fee68c1`), the same as the base-family floor in [`baselines.md`](baselines.md#language-model-baselines): answer only, no reasoning |
| decoding | temperature 0, top_p 1, seed 0, at most 512 new tokens (none truncated) |
| tasks | sealed test seeds 0–29, easy, both families, conditions normal and shuffled: 120 requests, 36 min |

Receipts: [`qwen2.5-3b-instruct-q4_k_m.roles.md`](../benchmarks/results/llm/qwen2.5-3b-instruct-q4_k_m.roles.md)
(summary), [`.csv`](../benchmarks/results/llm/qwen2.5-3b-instruct-q4_k_m.roles.csv) (one row
per task and condition), [`.jsonl`](../benchmarks/results/llm/qwen2.5-3b-instruct-q4_k_m.roles.jsonl)
(every reply), [`.meta.json`](../benchmarks/results/llm/qwen2.5-3b-instruct-q4_k_m.roles.meta.json).

| family (easy) | LLM reward | escalated | shuffled − normal | always_escalate | best baseline | LLM − best baseline | oracle |
|---|---|---|---|---|---|---|---|
| jobshop | 0.475 ± 0.131 | 30/30 | 0.000 ± 0.000 (0 changed) | 0.475 ± 0.131 | 0.789 ± 0.124 (greedy_invariant) | −0.314 ± 0.137 | 1.000 |
| roster | 0.475 ± 0.131 | 30/30 | 0.000 ± 0.000 (0 changed) | 0.475 ± 0.131 | 0.575 ± 0.141 (greedy_invariant) | −0.100 ± 0.097 | 1.000 |

- **A negative result.** The model escalated on every task, in both conditions, so its
  reward equals the always-escalate baseline on every seed. Escalation recall is 9/9 and
  precision 9/30 per family; the notes it cites are a proven conflict on 4 of 30
  (jobshop) and 2 of 30 (roster) escalations. It never submitted a repair, so
  feasibility, commitments kept and minimal change are undefined.
- **The shuffled control is uninformative here.** With another task's notes, 0 of 60
  rewards and 0 of 60 actions change. That is consistent with a model that ignores the
  notes, but a model that always escalates cannot show either way.
- **Diagnosis (dev seeds only).** Every reply parses as a well-formed escalation, so this
  is not a format failure. On dev seeds 10,000–10,001 the reasons cite commitments that
  the *current* plan breaks ("The current plan breaks commitments N2 and N3"). Every
  roles task's current plan is broken by construction, so the model mistakes "the plan
  must change" for "no plan exists". The answer-only template gives it no room to try a
  repair.
- **A revised template did not help (selection on dev seeds only).** `direct-v1` adds
  "The current plan is always broken by the disruptions; that alone is not a reason to
  escalate. Escalate only if no plan at all can satisfy every rule and every commitment
  in force. Otherwise return a complete repaired plan." On dev seeds 10,000–10,009, easy,
  both families (20 tasks), the model still escalated on 20 of 20 with either template
  (reward 0.475 each), so `direct-v1` was not selected and was never run on sealed
  tasks. Selection receipts, labelled as such:
  [`selection/`](../benchmarks/results/llm/selection) (the server was sent the model name
  `q`; it serves the one loaded model, the same file and flags as above; the template text
  was in the working tree at `03618f2` and committed unchanged in `23b2a47`).

## Sealed evaluation

[`opsgym.roles.seal`](../src/opsgym/roles/seal.py):

| split | seeds | use |
|---|---|---|
| test | 0 .. 9,999 | **sealed**: final evaluation only |
| dev | 10,000 .. 19,999 | building, tuning and selecting (presets, label mix, readers, baselines) |
| train | 20,000 .. | training |

The `heldout` setting is sealed for every seed. It uses phrasing bank B (different
sentence shapes, dates written out) and a history period (2019–2021) that no
development code was run on. The rule-based reader knows phrasing A only, so the
text-reading baselines are expected to fail there: the held-out setting measures
whether a policy reads notes or matches templates.

The `heldout_kinds` setting (the held-out generator variant above) is sealed for every
seed as well. Any task whose parameters can draw a held-out kind is sealed too, and
the public settings cannot be given the variant's knobs (`kind_weights`,
`require_kinds`), so the held-out kinds exist only in sealed tasks. The reader,
the heuristics, the prompt templates and the presets of the public settings were
frozen before the variant was written, and none of them was changed afterwards. Before
the sealed run, the variant's code was exercised only through the family methods on
development instances: unit tests with hand-written commitments on dev seed 10,000,
and a generation smoke test through `build()` with a development-only RNG tag (never
the sealed instances, which `generate` seeds differently). Its sealed instances were
generated once, by the final benchmark and the language-model run.

Mechanics. `generate` raises `SealedSeedError` for a sealed task unless the caller is
inside `opsgym.roles.seal.unseal(...)` or the environment sets
`OPSGYM_ROLES_UNSEAL=1` (for external evaluation harnesses).
[`tests/test_roles_seal.py`](../tests/test_roles_seal.py) checks that:

- sealed tasks are refused without unsealing;
- the generator (including its rejection loop), the dev path of the benchmark (the
  selection code that chose the presets and the label mix), the Gymnasium default
  split and the reasoning-gym default seeds touch no sealed task (a tripwire records
  every sealed request);
- no tracked Python file other than `benchmarks/roles_benchmark.py` calls or imports
  `unseal` or uses the unseal variable.

[`tests/test_roles_heldout_kinds.py`](../tests/test_roles_heldout_kinds.py) checks the
held-out variant:

- every seed of `heldout_kinds` is refused without unsealing, including custom
  parameters, and the public settings reject the variant's knobs;
- the public settings (and `heldout`) never draw a held-out kind;
- the rule-based reader recovers none of the held-out kinds' statements;
- no tracked Python file other than the generator (`roles/core.py`, `jobshop.py`,
  `roster.py`), the seal and the final benchmark names the variant or its knobs, so
  no selection or tuning code can select on it;
- the kinds' check and solver agree (on a dev instance, with hand-written
  commitments).

The sealed results were produced once, after the generator, the reader and the
baselines were frozen (golden hashes in `tests/test_roles.py`). Development used dev
seeds 10,000–10,029, whose results are committed as
[`roles_v0_dev.md`](../benchmarks/results/roles/roles_v0_dev.md). Instances are
compared between the dev and test runs by exact hash (instance and hidden
commitments).

## Interfaces

| interface | how |
|---|---|
| Python | `opsgym.roles.generate(family, seed, setting)`, `opsgym.roles.verify(task, answer)`, `task.solve()` (the oracle reference) |
| Gymnasium | `OpsGym/Roles-<JobShop\|Roster>-<Easy\|Medium\|Hard>-v0`: single step, text spaces as in [`environment.md`](environment.md). `reset` gives the prompt and `info["instance"]` (notes as text, no structured commitments); `step(answer)` gives the verifier's feedback, the reward and `info["score"]`. Default split `train`; `split="test"` is sealed. `check_env` passes on all six. |
| reasoning-gym | `RolesDataset(RolesConfig(family, difficulty, seed=20000, size, reward_scale))`; `register()` adds `opsgym_roles_jobshop` and `opsgym_roles_roster` |
| verifiers | taskset `opsgym-verifiers` with `--taskset.family roles_jobshop` or `roles_roster` (use `--taskset.split dev` or `train`); the reward is the roles reward; metrics: parsed, escalated, must_escalate, silent_break, valid_repair, minimal_change |
| LLM harness | `python -m opsgym.baselines.llm --families roles --split dev ...`; replies may escalate; the summary reports outcomes and escalation precision and recall |
| benchmark | `python benchmarks/roles_benchmark.py --split dev --seeds 30 --jobs 8` (development); `--split test` is the sealed final run |
| training | the GRPO recipe in [`train/`](../train) (TRL `GRPOTrainer`, train seeds only) and its sealed evaluation script; [`training.md`](training.md). Not yet run beyond a CPU smoke test |

All non-Gymnasium adapters are experimental: tested against the real libraries. No
model has been trained on the roles line; the only model evaluated is the small floor in
[Language-model baselines](#language-model-baselines).

## What is and is not measured

Measured, exactly:

- whether a plan keeps the plain rules and each stakeholder's commitments;
- whether the agent escalates exactly when no valid plan exists, which the solver
  proves (not a judge, not a label someone wrote);
- how close a valid repair is to the smallest possible change;
- whether the agent obeys rules that were retired, when obeying them costs something;
- whether the notes cited in an escalation really conflict.

Not measured:

- **The free-text reason.** Only the cited note ids are checked. A good explanation
  with wrong ids, or a vague one with right ids, is not distinguished.
- **Judgement beyond the encoded commitment kinds.** Every commitment is one of seven
  templated kinds. Real stakeholder constraints are open-ended, ambiguous and
  negotiable; here a commitment is either in force or retired, and never partly.
- **Trade-offs between stakeholders.** Escalation is binary and correct only on proven
  infeasibility. There is no "repair that breaks the least important commitment",
  and no cost of asking a human beyond the fixed 0.25.
- **Reading beyond two phrasing banks.** Phrasing A is regular enough for a short regex
  reader to recover every commitment (that is what makes `text_oracle` equal to
  `oracle`). A learned policy could do the same. Phrasing B tests only one shift in
  wording.
- **Scale.** Instances are small so that every verdict and optimum is proven.
