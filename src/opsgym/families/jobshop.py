"""Job-shop scheduling (minimise makespan).

Instance: ``n_jobs`` jobs, each visiting every one of ``n_machines`` machines
exactly once in its own order. ``jobs[j][k] = [machine, duration]`` is operation
``k`` of job ``j``. ``maintenance`` lists ``[machine, start, end]`` windows during
which a machine cannot process anything (empty for the base family; used by the
repair family).
"""

from __future__ import annotations

import random
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from ..core import Check, Family, Reference, register_family
from ._util import ANSWER_FOOTER, Violations, cpsat_solve, int_list, status_ok

Instance = Dict[str, Any]


# --------------------------------------------------------------------------- checker
def check_schedule(inst: Instance, answer: Any) -> Check:
    v = Violations()
    if not isinstance(answer, dict) or "start_times" not in answer:
        return Check(['answer must be a JSON object with key "start_times"'], None)
    st = answer["start_times"]
    jobs = inst["jobs"]
    if not isinstance(st, list) or len(st) != len(jobs):
        return Check([f'"start_times" must be a list of {len(jobs)} lists (one per job)'], None)
    for j, (row, ops) in enumerate(zip(st, jobs)):
        if not int_list(row) or len(row) != len(ops):
            return Check(
                [f'"start_times"[{j}] must be a list of {len(ops)} integers (one per operation of job {j})'],
                None,
            )
        for k, s in enumerate(row):
            if s < 0:
                v.add(f"job {j} operation {k} starts at {s} < 0")
    if v.total:
        return Check(v.finish(), None)
    # Job precedence.
    for j, ops in enumerate(jobs):
        for k in range(len(ops) - 1):
            end = st[j][k] + ops[k][1]
            if st[j][k + 1] < end:
                v.add(
                    f"job {j}: operation {k + 1} starts at {st[j][k + 1]} before operation {k} ends at {end}"
                )
    # Machine capacity (including maintenance windows as blocking intervals).
    per_machine: Dict[int, List[Tuple[int, int, str]]] = {m: [] for m in range(inst["n_machines"])}
    for j, ops in enumerate(jobs):
        for k, (m, d) in enumerate(ops):
            per_machine[m].append((st[j][k], st[j][k] + d, f"job {j} operation {k}"))
    for m, a, b in inst.get("maintenance", []):
        per_machine[m].append((a, b, f"maintenance window [{a}, {b})"))
    for m, items in per_machine.items():
        items.sort()
        for i in range(len(items)):
            s1, e1, n1 = items[i]
            for s2, e2, n2 in items[i + 1 :]:
                if s2 >= e1:
                    break
                if e1 > s1 and e2 > s2:  # zero-length intervals never overlap
                    v.add(f"machine {m}: {n1} [{s1}, {e1}) overlaps {n2} [{s2}, {e2})")
    makespan = max((st[j][k] + ops[k][1] for j, ops in enumerate(jobs) for k in range(len(ops))), default=0)
    return Check(v.finish(), makespan)


# --------------------------------------------------------------------------- solver
def solve_jobshop(inst: Instance, time_limit: float) -> Reference:
    from ortools.sat.python import cp_model

    jobs = inst["jobs"]
    windows = inst.get("maintenance", [])
    horizon = sum(d for ops in jobs for _, d in ops) + max((b for _, _, b in windows), default=0)
    model = cp_model.CpModel()
    starts: List[List[Any]] = []
    per_machine: Dict[int, List[Any]] = {m: [] for m in range(inst["n_machines"])}
    ends = []
    for j, ops in enumerate(jobs):
        row = []
        for k, (m, d) in enumerate(ops):
            s = model.new_int_var(0, horizon, f"s{j}_{k}")
            per_machine[m].append(model.new_fixed_size_interval_var(s, d, f"i{j}_{k}"))
            row.append(s)
        starts.append(row)
        for k in range(len(ops) - 1):
            model.add(row[k + 1] >= row[k] + ops[k][1])
        ends.append(row[-1] + ops[-1][1])
    for m, a, b in windows:
        per_machine[m].append(model.new_fixed_size_interval_var(a, b - a, f"w{m}_{a}"))
    for ivs in per_machine.values():
        model.add_no_overlap(ivs)
    makespan = model.new_int_var(0, horizon, "makespan")
    model.add_max_equality(makespan, ends)
    model.minimize(makespan)
    solver, status, secs = cpsat_solve(model, time_limit)
    has, proven = status_ok(status)
    if not has:
        raise RuntimeError(f"CP-SAT found no schedule within {time_limit}s (status {status})")
    sol = [[int(solver.value(s)) for s in row] for row in starts]
    return Reference(
        objective=int(solver.value(makespan)),
        solution={"start_times": sol},
        proven_optimal=proven,
        solver="cp-sat",
        bound=int(round(solver.best_objective_bound)),
        seconds=round(secs, 4),
    )


# --------------------------------------------------------------------------- heuristics
def earliest_fit(t: int, d: int, windows: Sequence[Tuple[int, int]]) -> int:
    """Earliest start >= t such that [start, start + d) avoids every window."""
    moved = True
    while moved:
        moved = False
        for a, b in windows:
            if t < b and a < t + d and b > a:
                t = b
                moved = True
    return t


def dispatch(inst: Instance, choose: Callable[[List[Tuple[int, int, int]]], int]) -> Dict[str, Any]:
    """List scheduling: repeatedly schedule the next operation of one job at its
    earliest start after its job predecessor and everything already on its machine.
    ``choose`` gets ``[(job, earliest_start, work_remaining), ...]`` and returns a job."""
    jobs = inst["jobs"]
    win: Dict[int, List[Tuple[int, int]]] = {}
    for m, a, b in inst.get("maintenance", []):
        win.setdefault(m, []).append((a, b))
    nxt = [0] * len(jobs)
    job_ready = [0] * len(jobs)
    mach_ready = [0] * inst["n_machines"]
    st = [[0] * len(ops) for ops in jobs]
    remaining = [sum(d for _, d in ops) for ops in jobs]
    while True:
        cands = []
        for j, ops in enumerate(jobs):
            if nxt[j] < len(ops):
                m, d = ops[nxt[j]]
                s = earliest_fit(max(job_ready[j], mach_ready[m]), d, win.get(m, []))
                cands.append((j, s, remaining[j]))
        if not cands:
            break
        j = choose(cands)
        k = nxt[j]
        m, d = jobs[j][k]
        s = next(c[1] for c in cands if c[0] == j)
        st[j][k] = s
        job_ready[j] = mach_ready[m] = s + d
        remaining[j] -= d
        nxt[j] += 1
    return {"start_times": st}


def greedy_choice(cands: List[Tuple[int, int, int]]) -> int:
    """Earliest start first; ties: most work remaining, then lowest job index."""
    return min(cands, key=lambda c: (c[1], -c[2], c[0]))[0]


def greedy_schedule(inst: Instance) -> Dict[str, Any]:
    return dispatch(inst, greedy_choice)


def random_schedule(inst: Instance, rng: random.Random) -> Dict[str, Any]:
    return dispatch(inst, lambda cands: cands[rng.randrange(len(cands))][0])


# --------------------------------------------------------------------------- rendering
def render_instance(inst: Instance) -> str:
    lines = []
    for j, ops in enumerate(inst["jobs"]):
        seq = " -> ".join(f"(machine {m}, {d})" for m, d in ops)
        lines.append(f"Job {j}: {seq}")
    return "\n".join(lines)


def answer_format(inst: Instance) -> str:
    nj, nm = inst["n_jobs"], inst["n_machines"]
    example = ", ".join("[" + ", ".join(f"s{j}{k}" for k in range(nm)) + "]" for j in range(min(nj, 2)))
    more = ", ..." if nj > 2 else ""
    return (
        'Answer format: {"start_times": [[...], ...]} where start_times[j][k] is the integer '
        f"start time of operation k of job j (shape {nj} x {nm}), e.g. "
        f'{{"start_times": [{example}{more}]}} with numbers in place of the s-placeholders.'
    )


RULES = (
    "Rules: each job's operations run in the order listed, and an operation can start only "
    "after the job's previous operation has finished; each machine processes at most one "
    "operation at a time; operations run without interruption; start times are integers >= 0."
)


class JobShop(Family):
    name = "jobshop"
    title = "Job-shop scheduling"
    sense = "min"
    objective_name = "makespan"
    presets = {
        "easy": {"n_jobs": 3, "n_machines": 3, "max_duration": 9},
        "medium": {"n_jobs": 5, "n_machines": 4, "max_duration": 19},
        "hard": {"n_jobs": 8, "n_machines": 6, "max_duration": 29},
    }

    def generate_instance(self, rng: random.Random, params: Dict[str, Any]) -> Instance:
        nj, nm, dmax = params["n_jobs"], params["n_machines"], params["max_duration"]
        if nj < 1 or nm < 1 or dmax < 1:
            raise ValueError("n_jobs, n_machines and max_duration must be >= 1")
        jobs = []
        for _ in range(nj):
            order = list(range(nm))
            rng.shuffle(order)
            jobs.append([[m, rng.randint(1, dmax)] for m in order])
        return {"n_jobs": nj, "n_machines": nm, "jobs": jobs, "maintenance": []}

    def render_prompt(self, inst: Instance) -> str:
        return "\n\n".join(
            [
                f"Job-shop scheduling. There are {inst['n_jobs']} jobs and {inst['n_machines']} machines "
                f"(numbered from 0). Each job is a sequence of operations; each operation needs one "
                f"machine for a fixed duration. Operations are listed as (machine, duration):",
                render_instance(inst),
                RULES,
                "Objective: minimise the makespan, the time at which the last operation finishes.",
                answer_format(inst),
                ANSWER_FOOTER,
            ]
        )

    def answer_keys(self) -> Tuple[str, ...]:
        return ("start_times",)

    def check(self, inst: Instance, answer: Any) -> Check:
        return check_schedule(inst, answer)

    def solve(self, inst: Instance, time_limit: float) -> Reference:
        return solve_jobshop(inst, time_limit)

    def heuristic(self, inst: Instance) -> Dict[str, Any]:
        return greedy_schedule(inst)

    def random_solution(self, inst: Instance, rng: random.Random) -> Dict[str, Any]:
        return random_schedule(inst, rng)


register_family(JobShop())


def best_dispatch_plan(inst: Instance, rng: random.Random, trials: int) -> Dict[str, Any]:
    """The best of the greedy schedule and ``trials`` random dispatches (pure Python,
    deterministic for a given ``rng`` state). Used as the repair family's base plan."""
    best = greedy_schedule(inst)
    best_ms = check_schedule(inst, best).objective
    for _ in range(trials):
        cand = random_schedule(inst, rng)
        ms = check_schedule(inst, cand).objective
        if ms is not None and best_ms is not None and ms < best_ms:
            best, best_ms = cand, ms
    return best


def right_shift_repair(inst: Instance, plan: List[List[int]]) -> Dict[str, Any]:
    """Keep the plan's operation order on every machine and recompute the earliest
    feasible start times (classic right-shift rescheduling). Ties in the plan's
    machine order are broken by job then operation index."""
    jobs = inst["jobs"]
    win: Dict[int, List[Tuple[int, int]]] = {}
    for m, a, b in inst.get("maintenance", []):
        win.setdefault(m, []).append((a, b))
    seq: Dict[int, List[Tuple[int, int]]] = {m: [] for m in range(inst["n_machines"])}
    for j, ops in enumerate(jobs):
        for k, (m, _) in enumerate(ops):
            seq[m].append((plan[j][k], j, k))  # type: ignore[arg-type]
    order = {m: [(j, k) for _, j, k in sorted(items)] for m, items in seq.items()}  # type: ignore[misc]
    pos = {m: 0 for m in order}
    nxt = [0] * len(jobs)
    job_ready = [0] * len(jobs)
    mach_ready = [0] * inst["n_machines"]
    st = [[0] * len(ops) for ops in jobs]
    total = sum(len(ops) for ops in jobs)
    done = 0
    while done < total:
        progressed = False
        for m in order:
            while pos[m] < len(order[m]):
                j, k = order[m][pos[m]]
                if nxt[j] != k:
                    break
                d = jobs[j][k][1]
                s = earliest_fit(max(job_ready[j], mach_ready[m]), d, win.get(m, []))
                st[j][k] = s
                job_ready[j] = mach_ready[m] = s + d
                nxt[j] += 1
                pos[m] += 1
                done += 1
                progressed = True
        if not progressed:  # cyclic order (cannot happen for orders taken from a feasible plan)
            raise RuntimeError("machine sequences are cyclic")
    return {"start_times": st}


def changed_operations(plan: List[List[int]], answer: Optional[Dict[str, Any]]) -> Optional[int]:
    try:
        st = answer["start_times"]  # type: ignore[index]
        return sum(1 for a, b in zip(plan, st) for x, y in zip(a, b) if x != y)
    except Exception:
        return None
