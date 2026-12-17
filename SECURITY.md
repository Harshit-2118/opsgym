# Security Policy

## Supported versions

opsgym has no tagged releases yet. Security fixes land on the `main` branch;
please reproduce issues against the latest `main` before reporting.

## Reporting a vulnerability

Report vulnerabilities privately through
[GitHub private vulnerability reporting](https://github.com/skelf-labs/opsgym/security/advisories/new).
Do not include vulnerability details in public issues, pull requests or discussions.

Please include:

- a description of the vulnerability and the affected component (generators,
  verifiers and answer parsing, Gymnasium environments, the roles line, streams,
  integrations, CLI)
- steps to reproduce, ideally with a family, difficulty, seed and answer text
- the potential impact
- a suggested fix, if you have one

We will acknowledge the report on the advisory thread, keep you updated while we
investigate, and credit you in the published advisory unless you prefer to remain
anonymous.

## Scope

In scope:

- the `opsgym` and `opsgym_verifiers` packages in this repository
- verifier bugs that let an answer earn more reward than it deserves (for example
  an infeasible answer scored as feasible, or a wrong objective). We treat these as
  security-relevant for RL use, because a policy trained on the reward will find
  and exploit them; report them privately in the same way.

Out of scope:

- vulnerabilities in upstream dependencies themselves (OR-Tools, Gymnasium,
  verifiers, reasoning-gym, datasets); please report those upstream
- third-party services and harnesses that run models against these tasks

## Safe use

- The verifier never executes model output. Answers are parsed as JSON with the
  Python standard library and checked by pure-Python code; the reference solver
  (OR-Tools CP-SAT or dynamic programming) only ever sees generated instances.
- Answer parsing bounds its work (`opsgym/parsing.py`: at most the last 100,000
  characters and 2,000 decode attempts per searched region), and violation lists
  are capped at 20 entries, so hostile answers cannot produce unbounded output.
- Reference solves are bounded by a wall-clock time limit. Very large custom
  parameters (`params=`) can still make generation or exact solving slow; the
  routing and batching families refuse sizes above 16.

## Disclosure

We follow coordinated disclosure: a report is received privately, we investigate and
prepare a fix, the fix lands with a GitHub security advisory, and details are made
public after users have had time to update.
