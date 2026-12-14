"""Shift rostering with hard labour rules (minimise cost).

Instance: employees x days, a set of shift codes (``E`` early, ``L`` late, ``N``
night), minimum staffing per (day, shift), per-employee costs per shift, maximum
working days, unavailable days, soft day-off requests, forbidden shift sequences
on consecutive days, and an optional limit on consecutive working days.
Instances are feasible by construction (a hidden feasible roster is drawn first).
"""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Tuple

from ..core import Check, Family, Reference, register_family
from ._util import ANSWER_FOOTER, Violations, cpsat_solve, fmt_table, status_ok

Instance = Dict[str, Any]
OFF = "-"
SHIFT_NAMES = {"E": "early", "L": "late", "N": "night"}


# --------------------------------------------------------------------------- generation
def generate_with_witness(rng: random.Random, p: Dict[str, Any]) -> Tuple[Instance, List[str]]:
    ne, nd, shifts = p["n_employees"], p["n_days"], list(p["shifts"])
    forbidden = [list(x) for x in p["forbidden_sequences"] if x[0] in shifts and x[1] in shifts]
    kmax = p["max_consecutive"]
    if ne < 1 or nd < 1 or not shifts:
        raise ValueError("need n_employees >= 1, n_days >= 1 and at least one shift")
    hidden: List[str] = []
    for _ in range(ne):
        row: List[str] = []
        run = 0
        for d in range(nd):
            prev = row[d - 1] if d else OFF
            allowed = [s for s in shifts if [prev, s] not in forbidden]
            if (kmax is not None and run >= kmax) or not allowed or rng.random() >= p["work_probability"]:
                row.append(OFF)
                run = 0
            else:
                row.append(allowed[rng.randrange(len(allowed))])
                run += 1
        hidden.append("".join(row))
    req = []
    for d in range(nd):
        day = []
        for s in shifts:
            c = sum(1 for e in range(ne) if hidden[e][d] == s)
            if c > 0 and rng.random() < p["slack_probability"]:
                c -= 1
            day.append(c)
        req.append(day)
    worked = [sum(1 for ch in r if ch != OFF) for r in hidden]
    max_days = [min(nd, w + (1 if rng.random() < 0.5 else 0)) for w in worked]
    unavailable = [[d for d in range(nd) if hidden[e][d] == OFF and rng.random() < 0.3] for e in range(ne)]
    off_requests = [
        [d for d in range(nd) if d not in unavailable[e] and rng.random() < p["off_request_probability"]]
        for e in range(ne)
    ]
    costs = [[rng.randint(1, 5) for _ in shifts] for _ in range(ne)]
    inst = {
        "n_employees": ne,
        "n_days": nd,
        "shifts": shifts,
        "requirements": req,
        "costs": costs,
        "max_days": max_days,
        "unavailable": unavailable,
        "off_requests": off_requests,
        "off_request_penalty": p["off_request_penalty"],
        "forbidden_sequences": forbidden,
        "max_consecutive": kmax,
    }
    return inst, hidden


# --------------------------------------------------------------------------- checker
def roster_cost(inst: Instance, roster: List[str]) -> int:
    idx = {s: i for i, s in enumerate(inst["shifts"])}
    total = 0
    for e, row in enumerate(roster):
        req_off = set(inst["off_requests"][e])
        for d, ch in enumerate(row):
            if ch != OFF:
                total += inst["costs"][e][idx[ch]]
                if d in req_off:
                    total += inst["off_request_penalty"]
    return total


def parse_roster(inst: Instance, answer: Any) -> Tuple[Optional[List[str]], List[str]]:
    if not isinstance(answer, dict) or "roster" not in answer:
        return None, ['answer must be a JSON object with key "roster"']
    r = answer["roster"]
    ne, nd = inst["n_employees"], inst["n_days"]
    if not isinstance(r, list) or len(r) != ne or not all(isinstance(x, str) for x in r):
        return None, [f'"roster" must be a list of {ne} strings (one per employee)']
    valid = set(inst["shifts"]) | {OFF}
    for e, row in enumerate(r):
        if len(row) != nd:
            return None, [f'"roster"[{e}] must have exactly {nd} characters (one per day)']
        bad = sorted(set(row) - valid)
        if bad:
            return None, [f'"roster"[{e}] contains {bad}; use only {sorted(valid)}']
    return r, []


def roster_violations(inst: Instance, r: List[str]) -> List[str]:
    v = Violations()
    ne, nd, shifts = inst["n_employees"], inst["n_days"], inst["shifts"]
    forb = {(a, b) for a, b in inst["forbidden_sequences"]}
    kmax = inst["max_consecutive"]
    for e, row in enumerate(r):
        for d in inst["unavailable"][e]:
            if row[d] != OFF:
                v.add(f"employee {e} works on day {d} but is unavailable")
        worked = sum(1 for ch in row if ch != OFF)
        if worked > inst["max_days"][e]:
            v.add(f"employee {e} works {worked} days, more than the maximum {inst['max_days'][e]}")
        for d in range(nd - 1):
            if (row[d], row[d + 1]) in forb:
                v.add(f"employee {e} works {row[d]} on day {d} then {row[d + 1]} on day {d + 1} (forbidden sequence)")
        if kmax is not None:
            run = 0
            for d, ch in enumerate(row):
                run = run + 1 if ch != OFF else 0
                if run == kmax + 1:
                    v.add(f"employee {e} works more than {kmax} consecutive days (ending day {d})")
    for d in range(nd):
        for si, s in enumerate(shifts):
            have = sum(1 for e in range(ne) if r[e][d] == s)
            need = inst["requirements"][d][si]
            if have < need:
                v.add(f"day {d} shift {s}: {have} staff assigned, at least {need} required")
    return v.finish()


def check_roster(inst: Instance, answer: Any) -> Check:
    r, errs = parse_roster(inst, answer)
    if r is None:
        return Check(errs, None)
    viol = roster_violations(inst, r)
    return Check(viol, roster_cost(inst, r), {"assignments": sum(1 for row in r for ch in row if ch != OFF)})


# --------------------------------------------------------------------------- solver
def solve_roster(
    inst: Instance,
    time_limit: float,
    plan: Optional[List[str]] = None,
    change_cost: int = 0,
) -> Reference:
    """CP-SAT. With ``plan`` and ``change_cost`` > 0 the objective also charges
    ``change_cost`` per employee-day whose entry differs from ``plan``."""
    from ortools.sat.python import cp_model

    ne, nd, shifts = inst["n_employees"], inst["n_days"], inst["shifts"]
    S = len(shifts)
    m = cp_model.CpModel()
    x = [[[m.new_bool_var(f"x{e}_{d}_{s}") for s in range(S)] for d in range(nd)] for e in range(ne)]
    work = [[sum(x[e][d]) for d in range(nd)] for e in range(ne)]
    idx = {s: i for i, s in enumerate(shifts)}
    for e in range(ne):
        for d in range(nd):
            m.add(work[e][d] <= 1)
        for d in inst["unavailable"][e]:
            m.add(work[e][d] == 0)
        m.add(sum(work[e]) <= inst["max_days"][e])
        for a, b in inst["forbidden_sequences"]:
            for d in range(nd - 1):
                m.add(x[e][d][idx[a]] + x[e][d + 1][idx[b]] <= 1)
        k = inst["max_consecutive"]
        if k is not None:
            for d in range(nd - k):
                m.add(sum(work[e][d : d + k + 1]) <= k)
    for d in range(nd):
        for s in range(S):
            m.add(sum(x[e][d][s] for e in range(ne)) >= inst["requirements"][d][s])
    terms = []
    for e in range(ne):
        req_off = set(inst["off_requests"][e])
        for d in range(nd):
            for s in range(S):
                c = inst["costs"][e][s] + (inst["off_request_penalty"] if d in req_off else 0)
                terms.append(c * x[e][d][s])
    if plan is not None and change_cost:
        for e in range(ne):
            for d in range(nd):
                ch = plan[e][d]
                changed = work[e][d] if ch == OFF else 1 - x[e][d][idx[ch]]
                terms.append(change_cost * changed)
    m.minimize(sum(terms))
    solver, status, secs = cpsat_solve(m, time_limit)
    has, proven = status_ok(status)
    if not has:
        raise RuntimeError(f"CP-SAT found no roster within {time_limit}s (status {status})")
    roster = [
        "".join(next((shifts[s] for s in range(S) if solver.value(x[e][d][s])), OFF) for d in range(nd))
        for e in range(ne)
    ]
    return Reference(
        objective=int(round(solver.objective_value)),
        solution={"roster": roster},
        proven_optimal=proven,
        solver="cp-sat",
        bound=int(round(solver.best_objective_bound)),
        seconds=round(secs, 4),
    )


# --------------------------------------------------------------------------- heuristics
def can_take(inst: Instance, rows: List[List[str]], e: int, d: int, s: str) -> bool:
    """Whether employee ``e`` may take shift ``s`` on day ``d`` given the partial
    roster ``rows`` (all hard rules except coverage)."""
    row = rows[e]
    if row[d] != OFF or d in inst["unavailable"][e]:
        return False
    if sum(1 for ch in row if ch != OFF) + 1 > inst["max_days"][e]:
        return False
    forb = {(a, b) for a, b in inst["forbidden_sequences"]}
    if d > 0 and (row[d - 1], s) in forb:
        return False
    if d + 1 < len(row) and (s, row[d + 1]) in forb:
        return False
    k = inst["max_consecutive"]
    if k is not None:
        left = d
        while left > 0 and row[left - 1] != OFF:
            left -= 1
        right = d
        while right + 1 < len(row) and row[right + 1] != OFF:
            right += 1
        if right - left + 1 > k:
            return False
    return True


def marginal_cost(inst: Instance, e: int, d: int, s: str) -> int:
    c = inst["costs"][e][inst["shifts"].index(s)]
    return c + (inst["off_request_penalty"] if d in inst["off_requests"][e] else 0)


def build_roster(inst: Instance, rng: Optional[random.Random]) -> List[str]:
    """Fill each (day, shift) requirement in day order with eligible employees:
    cheapest first (ties: most remaining allowed days, then index), or in random
    order when ``rng`` is given. May leave requirements uncovered."""
    ne, nd = inst["n_employees"], inst["n_days"]
    rows = [[OFF] * nd for _ in range(ne)]
    for d in range(nd):
        for si, s in enumerate(inst["shifts"]):
            need = inst["requirements"][d][si]
            for _ in range(need):
                cands = [e for e in range(ne) if can_take(inst, rows, e, d, s)]
                if not cands:
                    break
                if rng is None:
                    left = lambda e: inst["max_days"][e] - sum(1 for ch in rows[e] if ch != OFF)  # noqa: E731
                    e = min(cands, key=lambda e: (marginal_cost(inst, e, d, s), -left(e), e))
                else:
                    e = cands[rng.randrange(len(cands))]
                rows[e][d] = s
    return ["".join(r) for r in rows]


def greedy_roster(inst: Instance) -> Dict[str, Any]:
    return {"roster": build_roster(inst, None)}


RANDOM_RESTARTS = 100


def random_roster(inst: Instance, rng: random.Random) -> Dict[str, Any]:
    """Randomised construction, restarted up to ``RANDOM_RESTARTS`` times; returns the
    first feasible roster, or the last attempt if none was feasible."""
    r: List[str] = []
    for _ in range(RANDOM_RESTARTS):
        r = build_roster(inst, rng)
        if not roster_violations(inst, r):
            break
    return {"roster": r}


# --------------------------------------------------------------------------- rendering
def render_rules(inst: Instance) -> str:
    rules = [
        "each employee works at most one shift per day",
        "nobody works on a day they are unavailable",
        "nobody works more days than their maximum",
        "each (day, shift) has at least the required number of staff",
    ]
    if inst["forbidden_sequences"]:
        seqs = ", ".join(f"{a} then {b}" for a, b in inst["forbidden_sequences"])
        rules.append(f"forbidden on consecutive days for the same employee: {seqs}")
    if inst["max_consecutive"] is not None:
        rules.append(f"nobody works more than {inst['max_consecutive']} days in a row")
    return "Rules: " + "; ".join(rules) + "."


def render_data(inst: Instance) -> str:
    shifts = inst["shifts"]
    names = ", ".join(f"{s} = {SHIFT_NAMES.get(s, s)}" for s in shifts)
    req = fmt_table(["day"] + shifts, [[d] + inst["requirements"][d] for d in range(inst["n_days"])])
    emp_rows = []
    for e in range(inst["n_employees"]):
        emp_rows.append(
            [e]
            + inst["costs"][e]
            + [
                inst["max_days"][e],
                " ".join(map(str, inst["unavailable"][e])) or "none",
                " ".join(map(str, inst["off_requests"][e])) or "none",
            ]
        )
    emp = fmt_table(
        ["employee"] + [f"cost {s}" for s in shifts] + ["max days", "unavailable days", "day-off requests"],
        emp_rows,
    )
    return "\n\n".join(
        [
            f"Shifts: {names}. Days are numbered 0..{inst['n_days'] - 1}, employees 0..{inst['n_employees'] - 1}.",
            "Minimum staff per day and shift:\n" + req,
            "Employees:\n" + emp,
        ]
    )


def roster_answer_format(inst: Instance) -> str:
    nd = inst["n_days"]
    ex = (inst["shifts"][0] + OFF) * nd
    return (
        f'Answer format: {{"roster": [...]}}, one string of exactly {nd} characters per employee '
        f"(employee 0 first); character d is the shift code worked on day d, or \"{OFF}\" for a day off, "
        f'e.g. "{ex[:nd]}".'
    )


class Rostering(Family):
    name = "rostering"
    title = "Shift rostering"
    sense = "min"
    objective_name = "roster cost"
    presets = {
        "easy": {
            "n_employees": 4, "n_days": 5, "shifts": "EL", "forbidden_sequences": [["L", "E"]],
            "max_consecutive": None, "work_probability": 0.65, "slack_probability": 0.25,
            "off_request_probability": 0.0, "off_request_penalty": 5,
        },
        "medium": {
            "n_employees": 6, "n_days": 7, "shifts": "ELN",
            "forbidden_sequences": [["L", "E"], ["N", "E"], ["N", "L"]],
            "max_consecutive": None, "work_probability": 0.65, "slack_probability": 0.25,
            "off_request_probability": 0.15, "off_request_penalty": 5,
        },
        "hard": {
            "n_employees": 9, "n_days": 7, "shifts": "ELN",
            "forbidden_sequences": [["L", "E"], ["N", "E"], ["N", "L"]],
            "max_consecutive": 4, "work_probability": 0.7, "slack_probability": 0.25,
            "off_request_probability": 0.15, "off_request_penalty": 5,
        },
    }

    def generate_instance(self, rng: random.Random, p: Dict[str, Any]) -> Instance:
        return generate_with_witness(rng, p)[0]

    def render_prompt(self, inst: Instance) -> str:
        return "\n\n".join(
            [
                f"Shift rostering. Assign {inst['n_employees']} employees to shifts over {inst['n_days']} days.",
                render_data(inst),
                render_rules(inst),
                "Objective: minimise the total cost, the sum of each worked shift's cost for that employee, "
                f"plus {inst['off_request_penalty']} for every worked day that the employee asked to have off.",
                roster_answer_format(inst),
                ANSWER_FOOTER,
            ]
        )

    def answer_keys(self) -> Tuple[str, ...]:
        return ("roster",)

    def check(self, inst: Instance, answer: Any) -> Check:
        return check_roster(inst, answer)

    def solve(self, inst: Instance, time_limit: float) -> Reference:
        return solve_roster(inst, time_limit)

    def heuristic(self, inst: Instance) -> Dict[str, Any]:
        return greedy_roster(inst)

    def random_solution(self, inst: Instance, rng: random.Random) -> Dict[str, Any]:
        return random_roster(inst, rng)


register_family(Rostering())
