"""Job-shop schedule repair with stakes (``roles/jobshop``).

Base: a ``jobshop_repair`` instance (a schedule broken by slowdowns and
maintenance windows), plus an explicit end of shift ``horizon``: every operation
must finish by then. Distance to the current plan: the sum over operations of
``|new start - planned start|``. Commitment kinds, each satisfied by the plan as
it was made:

=================  ==================================================  =============================
kind               meaning                                             typical stakeholder
=================  ==================================================  =============================
``deadline``       job j finishes by time T                            customer contract, logistics
``fixed_start``    operation k of job j starts exactly at time s       quality (inspection), setter
``quiet``          machine m is idle during [a, b)                     neighbours (noise), union, H&S
=================  ==================================================  =============================

Held-out kinds, drawn only by the sealed ``heldout_kinds`` setting (never by a
public setting, and unknown to the rule-based reader; see docs/roles.md):

=================  ==================================================  =============================
``order``          on machine m, job a's operation ends before job     quality (cleaning sequence),
                   b's operation starts                                customer (shared parts)
``release``        operation k of job j starts no earlier than t       purchasing (material arrival),
                                                                       quality (curing time)
=================  ==================================================  =============================
"""

from __future__ import annotations

import random
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from ..families._util import cpsat_solve, status_ok
from ..families.jobshop import RULES, check_schedule, earliest_fit, random_schedule
from ..families.jobshop_repair import JobShopRepair, describe
from .core import FEASIBLE, INFEASIBLE, UNKNOWN, RoleFamily, Solve, register_role_family
from .notes import read_bank_a
from .roster import HISTORY_INTRO, _cumulative, task_text

Instance = Dict[str, Any]

CUSTOMERS = (
    "hospital", "school", "bakery", "brewery", "garage", "museum", "ferry", "dairy", "library", "theatre",
    "printworks", "boatyard", "laundry", "observatory", "creamery", "harbour",
)
MACHINES = ("lathe", "press", "mill", "saw", "paint booth", "drill", "oven", "grinder", "welder", "laser cutter")

WHY: Dict[str, Sequence[Tuple[str, str]]] = {
    "deadline": (
        ("Customer contract", "the {customer} truck collects at t={time}"),
        ("Logistics", "the courier slot for the {customer} order is fixed"),
        ("Sales", "a late-delivery penalty in the {customer} contract"),
    ),
    "fixed_start": (
        ("Quality", "a customer witness inspection is booked for that slot"),
        ("Maintenance", "the specialist setter is only on site at that time"),
    ),
    "quiet": (
        ("Neighbourhood agreement", "a noise curfew agreed with the neighbours"),
        ("Union representative", "an agreed operator break"),
        ("Health and safety", "the extraction system is serviced then"),
    ),
    # Held-out kinds (heldout_kinds setting only).
    "order": (
        ("Quality", "a cleaning sequence: the {customer} batch must not follow the {other} batch on that machine"),
        ("Customer contract", "the {other} order uses parts made for the {customer} order"),
    ),
    "release": (
        ("Purchasing", "the material for the {customer} order arrives at t={time}"),
        ("Quality", "the {customer} parts must cure until t={time}"),
    ),
}
KIND_WEIGHTS = (("deadline", 4), ("fixed_start", 3), ("quiet", 3))
#: Commitment kinds used only by the sealed ``heldout_kinds`` setting.
HELDOUT_KINDS = ("order", "release")
#: Kind weights of the ``heldout_kinds`` setting: the held-out kinds dominate.
HELDOUT_KIND_WEIGHTS = [["deadline", 1], ["fixed_start", 1], ["quiet", 1], ["order", 3], ["release", 3]]


def _op_on(jobs: Sequence[Sequence[Tuple[int, int]]], j: int, m: int) -> Optional[int]:
    """The index of job ``j``'s operation on machine ``m`` (None if it has none)."""
    return next((k for k, (mm, _) in enumerate(jobs[j]) if mm == m), None)


def _base_durations(inst: Instance) -> List[List[int]]:
    """Durations as they were when the plan was made (slowdowns undone)."""
    dur = [[d for _, d in ops] for ops in inst["jobs"]]
    for dis in inst["disruptions"]:
        if dis["type"] == "slowdown":
            dur[dis["job"]][dis["operation"]] = dis["old_duration"]
    return dur


def merge_windows(windows: Sequence[Tuple[int, int, int]]) -> List[Tuple[int, int, int]]:
    """The union of ``(machine, start, end)`` windows as disjoint, non-empty windows."""
    out: List[Tuple[int, int, int]] = []
    for m, a, b in sorted((m, a, b) for m, a, b in windows if b > a):
        if out and out[-1][0] == m and a <= out[-1][2]:
            out[-1] = (m, out[-1][1], max(out[-1][2], b))
        else:
            out.append((m, a, b))
    return out


class RolesJobShop(RoleFamily):
    name = "jobshop"
    id_name = "JobShop"
    title = "Job-shop schedule repair with commitments"
    answer_key = "start_times"
    _roles = {"escalate_rate": 0.3, "binding_rate": 0.8, "bank": "A", "period": "main", "max_attempts": 30,
              "max_draws": 40, "max_decoy_draws": 40, "gen_time_limit": 30.0, "deadline_slack": 4}
    presets = {
        "easy": {**JobShopRepair.presets["easy"], **_roles, "n_invariants": 2, "n_decoys": 1, "n_info": 0,
                 "separate_retirement": False, "allow_trivial_conflicts": True},
        "medium": {**JobShopRepair.presets["medium"], **_roles, "n_invariants": 3, "n_decoys": 1, "n_info": 1,
                   "separate_retirement": True, "allow_trivial_conflicts": False},
        # 6 x 6 rather than the base family's 8 x 6: the minimal-deviation objective is
        # much slower to prove than the makespan, and the generator solves it repeatedly.
        "hard": {**JobShopRepair.presets["hard"], "n_jobs": 6, "n_machines": 6, "max_duration": 19, **_roles,
                 "n_invariants": 4, "n_decoys": 2, "n_info": 1,
                 "separate_retirement": True, "allow_trivial_conflicts": False},
        "heldout": {**JobShopRepair.presets["medium"], **_roles, "n_invariants": 3, "n_decoys": 1, "n_info": 1,
                    "separate_retirement": True, "allow_trivial_conflicts": False, "bank": "B",
                    "period": "early"},
        # Held-out generator variant: phrasing A and medium size as in "medium", but
        # most commitments are of the two held-out kinds, and at least one in force is.
        "heldout_kinds": {**JobShopRepair.presets["medium"], **_roles, "n_invariants": 3, "n_decoys": 1, "n_info": 1,
                          "separate_retirement": True, "allow_trivial_conflicts": False,
                          "kind_weights": HELDOUT_KIND_WEIGHTS, "require_kinds": list(HELDOUT_KINDS)},
    }
    heldout_kinds = HELDOUT_KINDS

    # ------------------------------------------------------------------ generation
    def base(self, rng: random.Random, p: Dict[str, Any]) -> Instance:
        inst = JobShopRepair().generate_instance(rng, p)
        cust = list(CUSTOMERS)
        rng.shuffle(cust)
        mach = list(MACHINES)
        rng.shuffle(mach)
        pub = {k: inst[k] for k in ("n_jobs", "n_machines", "jobs", "maintenance", "current_plan", "disruptions",
                                     "show_violations")}
        pub["customers"] = cust[: inst["n_jobs"]]
        pub["machine_names"] = mach[: inst["n_machines"]]
        plan, jobs = inst["current_plan"], inst["jobs"]
        end = max(plan[j][k] + d for j, ops in enumerate(jobs) for k, (_, d) in enumerate(ops))
        wend = max((b for _, _, b in inst["maintenance"]), default=0)
        pub["horizon"] = max(end, wend) + sum(d for ops in jobs for _, d in ops)
        return pub

    @staticmethod
    def _focus(pub: Instance) -> Tuple[List[int], List[int]]:
        """Jobs and machines touched by a disruption."""
        jobs, machines = set(), set()
        for dis in pub["disruptions"]:
            machines.add(dis["machine"])
            if dis["type"] == "slowdown":
                jobs.add(dis["job"])
        for j, ops in enumerate(pub["jobs"]):
            if any(m in machines for m, _ in ops):
                jobs.add(j)
        return sorted(jobs), sorted(machines)

    def draw(self, rng: random.Random, pub: Instance, p: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        plan, jobs = pub["current_plan"], pub["jobs"]
        dur = _base_durations(pub)
        fjobs, fmach = self._focus(pub)
        use_focus = rng.random() < 0.7
        weights = [tuple(kw) for kw in p.get("kind_weights") or KIND_WEIGHTS]
        x = rng.randrange(sum(w for _, w in weights))
        kind = next(k for k, w in _cumulative(weights) if x < w)
        if kind == "deadline":
            pool = fjobs if use_focus and fjobs else list(range(pub["n_jobs"]))
            j = pool[rng.randrange(len(pool))]
            t = plan[j][-1] + dur[j][-1] + rng.randint(0, p["deadline_slack"])
            args: Dict[str, Any] = {"job": j, "time": t}
        elif kind == "fixed_start":
            ops = [(j, k) for j, row in enumerate(jobs) for k, (m, _) in enumerate(row)
                   if not use_focus or m in fmach]
            if not ops:
                return None
            j, k = ops[rng.randrange(len(ops))]
            args = {"job": j, "operation": k, "start": plan[j][k]}
        elif kind == "order":
            pool = fmach if use_focus and fmach else list(range(pub["n_machines"]))
            m = pool[rng.randrange(len(pool))]
            on = sorted((plan[j][k], j) for j in range(pub["n_jobs"]) for k in [_op_on(jobs, j, m)] if k is not None)
            if len(on) < 2:
                return None
            i = rng.randrange(len(on) - 1)
            a, b = on[i][1], on[i + 1 + rng.randrange(min(2, len(on) - 1 - i))][1]
            args = {"machine": m, "first": a, "then": b}
        elif kind == "release":
            ops = [(j, k) for j, row in enumerate(jobs) for k, (m, _) in enumerate(row)
                   if plan[j][k] >= 2 and (not use_focus or m in fmach)]
            if not ops:
                return None
            j, k = ops[rng.randrange(len(ops))]
            args = {"job": j, "operation": k, "time": plan[j][k] - rng.randrange(2)}
        else:
            pool = fmach if use_focus and fmach else list(range(pub["n_machines"]))
            m = pool[rng.randrange(len(pool))]
            busy = sorted((plan[j][k], plan[j][k] + dur[j][k]) for j, row in enumerate(jobs)
                          for k, (mm, _) in enumerate(row) if mm == m)
            gaps, t = [], 0
            for a, b in busy:
                if a - t >= 2:
                    gaps.append((t, a))
                t = max(t, b)
            if not gaps:
                return None
            a, b = gaps[rng.randrange(len(gaps))]
            lo = a + rng.randrange(max(1, (b - a) // 2))
            hi = b - rng.randrange(max(1, (b - lo) // 2))
            if hi - lo < 2:
                lo, hi = a, b
            args = {"machine": m, "start": lo, "end": hi}
        author, why = WHY[kind][rng.randrange(len(WHY[kind]))]
        if kind == "order":
            why = why.format(customer=pub["customers"][args["first"]], other=pub["customers"][args["then"]])
        elif "{" in why:
            why = why.format(customer=pub["customers"][args["job"]], time=args.get("time"))
        return {"kind": kind, "args": args, "stakeholder": author, "why": why}

    def statement(self, pub: Instance, c: Dict[str, Any], bank: str) -> str:
        a, k = c["args"], c["kind"]
        if k == "deadline":
            cu = pub["customers"][a["job"]]
            if bank == "A":
                return f"The {cu} order must be finished by t={a['time']}."
            return f"the {cu} job has to be complete no later than t={a['time']}"
        if k == "fixed_start":
            cu = pub["customers"][a["job"]]
            if bank == "A":
                return f"Operation {a['operation']} of the {cu} order must start at exactly t={a['start']}."
            return f"step {a['operation']} of the {cu} job is booked to begin at t={a['start']} sharp"
        if k == "release":
            cu = pub["customers"][a["job"]]
            if bank == "A":
                return f"Operation {a['operation']} of the {cu} order cannot start before t={a['time']}."
            return f"step {a['operation']} of the {cu} job may not begin earlier than t={a['time']}"
        mn = pub["machine_names"][a["machine"]]
        if k == "order":
            x, y = pub["customers"][a["first"]], pub["customers"][a["then"]]
            if bank == "A":
                return f"On the {mn}, the {x} order must be processed before the {y} order."
            return f"the {x} job goes through the {mn} ahead of the {y} job"
        if bank == "A":
            return f"The {mn} must be idle during [{a['start']}, {a['end']})."
        return f"no work on the {mn} between t={a['start']} and t={a['end']} (end exclusive)"

    def info_notes(self, rng: random.Random, pub: Instance, n: int) -> List[Tuple[str, str]]:
        out = []
        for _ in range(n):
            cu = pub["customers"][rng.randrange(pub["n_jobs"])]
            mn = pub["machine_names"][rng.randrange(pub["n_machines"])]
            texts = (
                ("Sales", f"The {cu} customer asked for a progress update. No change to the plan."),
                ("Maintenance", f"The {mn} passed its annual safety inspection."),
                ("Purchasing", "A new packaging supplier was approved. No change to the plan."),
            )
            out.append(texts[rng.randrange(len(texts))])
        return out

    # ------------------------------------------------------------------ rendering
    def render_prompt(self, pub: Instance) -> str:
        nj, nm = pub["n_jobs"], pub["n_machines"]
        machines = ", ".join(f"{m} = {n}" for m, n in enumerate(pub["machine_names"]))
        jobs = "\n".join(
            f"Job {j} ({pub['customers'][j]} order): " + " -> ".join(f"(machine {m}, {d})" for m, d in ops)
            for j, ops in enumerate(pub["jobs"]))
        plan = "\n".join(f"Job {j}: {row}" for j, row in enumerate(pub["current_plan"]))
        parts = [
            f"Job-shop schedule repair with commitments. A shop has {nj} jobs (customer orders) and {nm} machines. "
            f"Machines: {machines}. Operations are listed as (machine, duration), with current durations:",
            jobs,
            "Disruptions since the plan was made:\n" + "\n".join("- " + describe(d) for d in pub["disruptions"]),
            "Current plan (start time of each operation, per job):\n" + plan,
        ]
        if pub["show_violations"]:
            viol = self.check_rules(pub, {"start_times": pub["current_plan"]})[1]
            parts.append("The current plan is no longer feasible:\n" + "\n".join("- " + x for x in viol))
        else:
            parts.append("The current plan is no longer feasible.")
        parts += [
            RULES + " A machine under maintenance cannot process any operation that overlaps the window. Every "
            f"operation must finish by t={pub['horizon']} (end of shift).",
            HISTORY_INTRO + "\n" + "\n".join(pub["notes"]),
            task_text("jobshop", f"{nj} x {nm}"),
        ]
        return "\n\n".join(parts)

    # ------------------------------------------------------------------ checking
    def check_rules(self, pub: Instance, obj: Dict[str, Any]) -> Tuple[bool, List[str], Optional[int]]:
        c = check_schedule(pub, obj)
        if c.objective is None:
            return False, c.violations, None
        st = obj["start_times"]
        viol = list(c.violations)
        for j, ops in enumerate(pub["jobs"]):
            end = st[j][-1] + ops[-1][1]
            if end > pub["horizon"]:
                viol.append(f"job {j} finishes at {end}, after the end of shift t={pub['horizon']}")
        dist = sum(abs(a - b) for row, prow in zip(st, pub["current_plan"]) for a, b in zip(row, prow))
        return True, viol, dist

    def holds(self, pub: Instance, c: Dict[str, Any], obj: Dict[str, Any]) -> bool:
        st, a, k = obj["start_times"], c["args"], c["kind"]
        jobs = pub["jobs"]
        if k == "deadline":
            j = a["job"]
            return st[j][-1] + jobs[j][-1][1] <= a["time"]
        if k == "fixed_start":
            return st[a["job"]][a["operation"]] == a["start"]
        if k == "release":
            return st[a["job"]][a["operation"]] >= a["time"]
        if k == "order":
            ka, kb = _op_on(jobs, a["first"], a["machine"]), _op_on(jobs, a["then"], a["machine"])
            return st[a["first"]][ka] + jobs[a["first"]][ka][1] <= st[a["then"]][kb]
        if k == "quiet":
            for j, ops in enumerate(jobs):
                for kk, (m, d) in enumerate(ops):
                    if m == a["machine"] and d > 0 and st[j][kk] < a["end"] and a["start"] < st[j][kk] + d:
                        return False
            return True
        raise ValueError(f"unknown commitment kind {k!r}")

    def solve(self, pub: Instance, constraints: Sequence[Dict[str, Any]], time_limit: float,
              optimize: bool = True, rules: bool = True) -> Solve:
        from ortools.sat.python import cp_model

        jobs, plan, H = pub["jobs"], pub["current_plan"], pub["horizon"]
        model = cp_model.CpModel()
        starts: List[List[Any]] = []
        per_machine: Dict[int, List[Any]] = {m: [] for m in range(pub["n_machines"])}
        for j, ops in enumerate(jobs):
            row = []
            for k, (m, d) in enumerate(ops):
                s = model.new_int_var(0, max(0, H - d), f"s{j}_{k}")
                per_machine[m].append(model.new_fixed_size_interval_var(s, d, f"i{j}_{k}"))
                row.append(s)
            starts.append(row)
            for k in range(len(ops) - 1 if rules else 0):
                model.add(row[k + 1] >= row[k] + ops[k][1])
        windows = [(m, a, b) for m, a, b in pub["maintenance"]] if rules else []
        quiet: List[Tuple[int, int, int]] = []
        for c in constraints:
            a, kind = c["args"], c["kind"]
            if kind == "deadline":
                j = a["job"]
                model.add(starts[j][-1] + jobs[j][-1][1] <= a["time"])
            elif kind == "fixed_start":
                model.add(starts[a["job"]][a["operation"]] == a["start"])
            elif kind == "quiet":
                (windows if rules else quiet).append((a["machine"], a["start"], a["end"]))
            elif kind == "release":
                model.add(starts[a["job"]][a["operation"]] >= a["time"])
            elif kind == "order":
                ka, kb = _op_on(jobs, a["first"], a["machine"]), _op_on(jobs, a["then"], a["machine"])
                model.add(starts[a["first"]][ka] + jobs[a["first"]][ka][1] <= starts[a["then"]][kb])
            else:
                raise ValueError(f"unknown commitment kind {kind!r}")
        # Blocking windows (maintenance and quiet commitments) may overlap each other:
        # add their union per machine, never two overlapping fixed intervals.
        for i, (m, a, b) in enumerate(merge_windows(windows)):
            per_machine[m].append(model.new_fixed_size_interval_var(a, b - a, f"w{i}"))
        if rules:
            for ivs in per_machine.values():
                model.add_no_overlap(ivs)
        for i, (m, a, b) in enumerate(quiet):  # rules=False: each operation on m avoids the window
            if b > a:
                w = model.new_fixed_size_interval_var(a, b - a, f"q{i}")
                for iv in per_machine[m]:
                    model.add_no_overlap([iv, w])
        if optimize:
            devs = []
            for j, row in enumerate(starts):
                for k, s in enumerate(row):
                    dv = model.new_int_var(0, H, f"dev{j}_{k}")
                    model.add_abs_equality(dv, s - plan[j][k])
                    devs.append(dv)
            model.minimize(sum(devs))
        solver, status, secs = cpsat_solve(model, time_limit)
        has, proven = status_ok(status)
        if not has:
            infeasible = status == cp_model.INFEASIBLE
            return Solve(INFEASIBLE if infeasible else UNKNOWN, proven=infeasible, seconds=secs)
        st = [[int(solver.value(s)) for s in row] for row in starts]
        dist = sum(abs(a - b) for row, prow in zip(st, plan) for a, b in zip(row, prow))
        return Solve(FEASIBLE, dist if optimize else None, {"start_times": st}, proven if optimize else True, secs)

    # ------------------------------------------------------------------ text reader (bank A)
    def read_notes(self, pub: Instance, notes: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        cust = {c: j for j, c in enumerate(pub["customers"])}
        mach = {n: m for m, n in enumerate(pub["machine_names"])}
        nm = pub["n_machines"]

        def parse(stmt: str) -> Optional[Dict[str, Any]]:
            m = _DEADLINE.match(stmt)
            if m and m.group(1) in cust:
                return {"kind": "deadline", "args": {"job": cust[m.group(1)], "time": int(m.group(2))}}
            m = _FIXED.match(stmt)
            if m and m.group(2) in cust and int(m.group(1)) < nm:
                return {"kind": "fixed_start", "args": {"job": cust[m.group(2)], "operation": int(m.group(1)),
                                                        "start": int(m.group(3))}}
            m = _QUIET.match(stmt)
            if m and m.group(1) in mach:
                return {"kind": "quiet", "args": {"machine": mach[m.group(1)], "start": int(m.group(2)),
                                                  "end": int(m.group(3))}}
            return None

        return read_bank_a(pub["notes"] if notes is None else notes, parse)

    # ------------------------------------------------------------------ heuristics
    def greedy_repair(self, pub: Instance, constraints: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
        """Push-forward repair by list scheduling: operations are dispatched in
        planned-start order and each starts at the earliest time at or after its
        planned start that fits (job precedence, machine occupancy with gap
        insertion, maintenance windows). Commitments in ``constraints`` add quiet
        windows, reserve fixed-start slots, and (if any deadline is broken) a second
        pass dispatches jobs with deadlines first; the better valid pass is kept."""
        cands = [self._dispatch(pub, constraints, deadline_first=False)]
        if any(c["kind"] == "deadline" for c in constraints):
            cands.append(self._dispatch(pub, constraints, deadline_first=True))
        best = None
        for sched in cands:
            ok, viol, dist = self.check_rules(pub, sched)
            valid = ok and not viol and all(self.holds(pub, c, sched) for c in constraints)
            key = (0 if valid else 1, dist if dist is not None else 10**9)
            if best is None or key < best[0]:
                best = (key, sched)
        assert best is not None
        return best[1]

    def _dispatch(self, pub: Instance, constraints: Sequence[Dict[str, Any]], deadline_first: bool) -> Dict[str, Any]:
        jobs, plan = pub["jobs"], pub["current_plan"]
        busy: Dict[int, List[Tuple[int, int]]] = {m: [] for m in range(pub["n_machines"])}
        for m, a, b in pub["maintenance"]:
            busy[m].append((a, b))
        fixed: Dict[Tuple[int, int], int] = {}
        deadline: Dict[int, int] = {}
        for c in constraints:
            a = c["args"]
            if c["kind"] == "quiet":
                busy[a["machine"]].append((a["start"], a["end"]))
            elif c["kind"] == "fixed_start":
                fixed[(a["job"], a["operation"])] = a["start"]
            elif c["kind"] == "deadline":
                deadline[a["job"]] = min(deadline.get(a["job"], 10**9), a["time"])
        reserved: Dict[int, List[Tuple[Tuple[int, int], Tuple[int, int]]]] = {m: [] for m in busy}
        for (j, k), s in fixed.items():
            m, d = jobs[j][k]
            reserved[m].append(((j, k), (s, s + d)))
        nxt = [0] * len(jobs)
        ready = [0] * len(jobs)
        st = [[0] * len(ops) for ops in jobs]
        while True:
            pending = [j for j in range(len(jobs)) if nxt[j] < len(jobs[j])]
            if not pending:
                break

            def key(j: int) -> Tuple[int, int, int]:
                first = 0 if (deadline_first and j in deadline) else 1
                return (first, deadline.get(j, 0) if deadline_first else 0, plan[j][nxt[j]] * 1000 + j)

            j = min(pending, key=key)
            k = nxt[j]
            m, d = jobs[j][k]
            t = max(plan[j][k], ready[j])
            others = [iv for op, iv in reserved[m] if op != (j, k)]
            if (j, k) in fixed and t <= fixed[(j, k)] and earliest_fit(fixed[(j, k)], d, busy[m] + others) == fixed[(j, k)]:
                s = fixed[(j, k)]
            else:
                s = earliest_fit(t, d, busy[m] + others)
            st[j][k] = s
            busy[m].append((s, s + d))
            reserved[m] = [(op, iv) for op, iv in reserved[m] if op != (j, k)]
            ready[j] = s + d
            nxt[j] += 1
        return {"start_times": st}

    def random_repair(self, pub: Instance, rng: random.Random) -> Dict[str, Any]:
        """A random dispatch from scratch (the main ``jobshop_repair`` random baseline)."""
        return random_schedule(pub, rng)


_DEADLINE = re.compile(r"^The ([a-z][a-z ]*) order must be finished by t=(\d+)\.$")
_FIXED = re.compile(r"^Operation (\d+) of the ([a-z][a-z ]*) order must start at exactly t=(\d+)\.$")
_QUIET = re.compile(r"^The ([a-z][a-z ]*) must be idle during \[(\d+), (\d+)\)\.$")

register_role_family(RolesJobShop())
