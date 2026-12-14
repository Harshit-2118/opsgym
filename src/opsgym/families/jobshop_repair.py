"""Perturb-and-repair for job-shop schedules.

A feasible base plan (the best of the greedy schedule and a fixed number of seeded
random dispatches; pure Python) is computed for a job-shop instance. Then seeded
disruptions are injected, each of which on its own makes the plan infeasible:

* ``slowdown``: one operation now takes longer;
* ``maintenance``: a machine is unavailable during a window that overlaps one of
  the plan's operations on that machine.

The agent receives the disrupted instance and the now-infeasible plan and must
return a feasible schedule; the objective is the makespan, checked by the same
verifier as ``jobshop`` (maintenance windows are blocking intervals).
"""

from __future__ import annotations

import copy
import random
from typing import Any, Dict, List, Tuple

from ..core import Check, Family, Reference, register_family
from ._util import ANSWER_FOOTER
from .jobshop import (
    JobShop,
    RULES,
    answer_format,
    best_dispatch_plan,
    changed_operations,
    check_schedule,
    random_schedule,
    render_instance,
    right_shift_repair,
    solve_jobshop,
)

Instance = Dict[str, Any]


def _inject(rng: random.Random, base: Instance, inst: Instance, plan: List[List[int]], kind: str, dmax: int):
    """Try to add one disruption of ``kind`` to ``inst`` that on its own breaks
    ``plan``. Returns a description dict or None."""
    jobs = inst["jobs"]
    ops = [(j, k) for j in range(len(jobs)) for k in range(len(jobs[j]))]
    rng.shuffle(ops)
    for j, k in ops:
        m, d = jobs[j][k]
        s = plan[j][k]
        if kind == "slowdown":
            if base["jobs"][j][k][1] != d:
                continue  # at most one slowdown per operation
            new_d = d + rng.randint(max(1, d // 2), d + 2)
            single = copy.deepcopy(base)
            single["jobs"][j][k][1] = new_d
            if check_schedule(single, {"start_times": plan}).violations:
                jobs[j][k][1] = new_d
                return {"type": "slowdown", "job": j, "operation": k, "machine": m, "old_duration": d, "new_duration": new_d}
        else:
            a = s + rng.randint(0, d - 1)
            b = a + rng.randint(2, max(2, dmax // 2 + 2))
            if any(mm == m and a < bb and aa < b for mm, aa, bb in inst["maintenance"]):
                continue
            single = copy.deepcopy(base)
            single["maintenance"] = [[m, a, b]]
            if check_schedule(single, {"start_times": plan}).violations:
                inst["maintenance"].append([m, a, b])
                return {"type": "maintenance", "machine": m, "start": a, "end": b}
    return None


def describe(dis: Dict[str, Any]) -> str:
    if dis["type"] == "slowdown":
        return (
            f"Operation {dis['operation']} of job {dis['job']} (machine {dis['machine']}) now takes "
            f"{dis['new_duration']} instead of {dis['old_duration']}."
        )
    return f"Machine {dis['machine']} is unavailable during [{dis['start']}, {dis['end']}) for maintenance."


class JobShopRepair(Family):
    name = "jobshop_repair"
    title = "Job-shop schedule repair"
    sense = "min"
    objective_name = "makespan"
    repair = True
    presets = {
        "easy": {**JobShop.presets["easy"], "n_disruptions": 1, "plan_trials": 50, "show_violations": True},
        "medium": {**JobShop.presets["medium"], "n_disruptions": 2, "plan_trials": 50, "show_violations": True},
        "hard": {**JobShop.presets["hard"], "n_disruptions": 3, "plan_trials": 50, "show_violations": False},
    }

    def generate_instance(self, rng: random.Random, p: Dict[str, Any]) -> Instance:
        base = JobShop().generate_instance(rng, p)
        plan = best_dispatch_plan(base, rng, p["plan_trials"])["start_times"]
        inst = copy.deepcopy(base)
        disruptions = []
        for i in range(p["n_disruptions"]):
            kind = "slowdown" if i % 2 == 0 else "maintenance"
            if rng.random() < 0.5:
                kind = "maintenance" if kind == "slowdown" else "slowdown"
            dis = _inject(rng, base, inst, plan, kind, p["max_duration"])
            if dis is None:
                other = "maintenance" if kind == "slowdown" else "slowdown"
                dis = _inject(rng, base, inst, plan, other, p["max_duration"])
            if dis is not None:
                disruptions.append(dis)
        if not disruptions:  # cannot happen for n_disruptions >= 1: a window always overlaps its operation
            raise RuntimeError("could not inject a disruption")
        inst["current_plan"] = plan
        inst["disruptions"] = disruptions
        inst["show_violations"] = bool(p["show_violations"])
        return inst

    def render_prompt(self, inst: Instance) -> str:
        plan_lines = "\n".join(f"Job {j}: {row}" for j, row in enumerate(inst["current_plan"]))
        parts = [
            f"Job-shop schedule repair. A shop has {inst['n_jobs']} jobs and {inst['n_machines']} machines "
            "(numbered from 0). Operations are listed as (machine, duration), with current durations:",
            render_instance(inst),
            "Disruptions since the plan was made:\n" + "\n".join("- " + describe(d) for d in inst["disruptions"]),
            "Current plan (start time of each operation, per job):\n" + plan_lines,
        ]
        if inst["show_violations"]:
            viol = check_schedule(inst, {"start_times": inst["current_plan"]}).violations
            parts.append("The current plan is no longer feasible:\n" + "\n".join("- " + x for x in viol))
        else:
            parts.append("The current plan is no longer feasible.")
        windows = (
            " A machine under maintenance cannot process any operation that overlaps the window."
            if inst["maintenance"]
            else ""
        )
        parts += [
            RULES + windows,
            "Task: return a feasible schedule. Objective: minimise the makespan (the time at which the last "
            "operation finishes). You may change any start time.",
            answer_format(inst),
            ANSWER_FOOTER,
        ]
        return "\n\n".join(parts)

    def answer_keys(self) -> Tuple[str, ...]:
        return ("start_times",)

    def check(self, inst: Instance, answer: Any) -> Check:
        c = check_schedule(inst, answer)
        changed = changed_operations(inst["current_plan"], answer) if c.objective is not None else None
        if changed is not None:
            c.metrics["changed_operations"] = changed
        return c

    def solve(self, inst: Instance, time_limit: float) -> Reference:
        return solve_jobshop(inst, time_limit)

    def heuristic(self, inst: Instance) -> Dict[str, Any]:
        """Right-shift repair: keep the plan's order on every machine, recompute start times."""
        return right_shift_repair(inst, inst["current_plan"])

    def random_solution(self, inst: Instance, rng: random.Random) -> Dict[str, Any]:
        return random_schedule(inst, rng)

    def baselines(self):
        return {"noop": lambda inst, rng=None: {"start_times": copy.deepcopy(inst["current_plan"])}}


register_family(JobShopRepair())
