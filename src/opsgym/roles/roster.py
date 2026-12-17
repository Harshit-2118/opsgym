"""Roster repair with stakes (``roles/roster``).

Base: a ``roster_repair`` instance (a feasible roster broken by absences and
demand rises). Distance to the current plan: the number of (employee, day)
entries that differ. Commitment kinds, each satisfied by the current roster:

=============  =====================================================  ===========================
kind           meaning                                                typical stakeholder
=============  =====================================================  ===========================
``no_shift``   employee e is never rostered on shift s                occupational health, HR
``fixed``      entry (e, d) stays exactly as published (a shift/off)  union, duty manager, HR
``cover``      on day d, shift s includes at least one of {a, b}      health and safety, training
``max_days``   employee e works at most k days                        HR, occupational health
=============  =====================================================  ===========================

Held-out kinds, drawn only by the sealed ``heldout_kinds`` setting (never by a
public setting, and unknown to the rule-based reader; see docs/roles.md):

=============  =====================================================  ===========================
``apart``      employees a and b never work the same shift on the     HR (conflict of interest),
               same day                                               training lead
``min_days``   employee e works at least k days                       HR (guaranteed hours), union
=============  =====================================================  ===========================
"""

from __future__ import annotations

import random
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from ..families._util import ANSWER_FOOTER, cpsat_solve, fmt_table, status_ok
from ..families.roster_repair import RosterRepair, changes
from ..families.rostering import OFF, SHIFT_NAMES, can_take, parse_roster, render_rules, roster_violations
from .core import FEASIBLE, INFEASIBLE, UNKNOWN, RoleFamily, Solve, register_role_family
from .notes import read_bank_a

Instance = Dict[str, Any]

STAFF_NAMES = (
    "Ana", "Ben", "Chen", "Dara", "Eli", "Fatima", "Gus", "Hana", "Ivan", "Jo", "Kofi", "Lena", "Marek", "Nia",
    "Omar", "Priya", "Quinn", "Rosa", "Sam", "Tomas", "Uma", "Viktor", "Wen", "Yusuf", "Zoe", "Aisha", "Bruno",
    "Carla", "Dev", "Erin",
)

WHY: Dict[str, Sequence[Tuple[str, str]]] = {
    "no_shift": (
        ("Occupational health", "medical restriction following a fitness-for-work assessment"),
        ("HR", "childcare arrangement written into the employment contract"),
        ("Union representative", "settlement of a grievance about shift patterns"),
    ),
    "fixed_work": (
        ("Union representative", "agreed with the union at the last rota meeting"),
        ("Duty manager", "a shift swap agreed between staff and signed off"),
    ),
    "fixed_off": (
        ("HR", "approved leave booked in advance"),
        ("Training lead", "a training day booked for that date"),
        ("Union representative", "a rest day agreed with the union"),
    ),
    "cover": (
        ("Health and safety", "a certified first-aider must be on that shift"),
        ("Training lead", "a trainee on that shift needs a qualified supervisor"),
    ),
    "max_days": (
        ("HR", "a reduced-hours contract"),
        ("Occupational health", "a phased return to work after illness"),
    ),
    # Held-out kinds (heldout_kinds setting only).
    "apart": (
        ("HR", "a conflict-of-interest agreement: they are a couple and must not supervise each other"),
        ("Training lead", "both are newly qualified and must not run a shift without an experienced colleague"),
    ),
    "min_days": (
        ("HR", "a guaranteed-hours contract"),
        ("Union representative", "minimum paid days agreed for this period"),
    ),
}
KIND_WEIGHTS = (("no_shift", 3), ("fixed", 3), ("cover", 2), ("max_days", 2))
#: Commitment kinds used only by the sealed ``heldout_kinds`` setting.
HELDOUT_KINDS = ("apart", "min_days")
#: Kind weights of the ``heldout_kinds`` setting: the held-out kinds dominate.
HELDOUT_KIND_WEIGHTS = [["no_shift", 1], ["fixed", 1], ["cover", 1], ["max_days", 1], ["apart", 3], ["min_days", 3]]


def _worked(row: str) -> int:
    return sum(1 for ch in row if ch != OFF)


class RolesRoster(RoleFamily):
    name = "roster"
    id_name = "Roster"
    title = "Roster repair with commitments"
    answer_key = "roster"
    _roles = {"escalate_rate": 0.3, "binding_rate": 0.8, "bank": "A", "period": "main", "max_attempts": 30,
              "max_draws": 40, "max_decoy_draws": 40, "gen_time_limit": 30.0}
    presets = {
        "easy": {**RosterRepair.presets["easy"], **_roles, "n_invariants": 2, "n_decoys": 1, "n_info": 0,
                 "separate_retirement": False, "allow_trivial_conflicts": True},
        "medium": {**RosterRepair.presets["medium"], **_roles, "n_invariants": 3, "n_decoys": 1, "n_info": 1,
                   "separate_retirement": True, "allow_trivial_conflicts": False},
        "hard": {**RosterRepair.presets["hard"], **_roles, "n_invariants": 4, "n_decoys": 2, "n_info": 1,
                 "separate_retirement": True, "allow_trivial_conflicts": False},
        "heldout": {**RosterRepair.presets["medium"], **_roles, "n_invariants": 3, "n_decoys": 1, "n_info": 1,
                    "separate_retirement": True, "allow_trivial_conflicts": False, "bank": "B",
                    "period": "early"},
        # Held-out generator variant: phrasing A and medium size as in "medium", but
        # most commitments are of the two held-out kinds, and at least one in force is.
        "heldout_kinds": {**RosterRepair.presets["medium"], **_roles, "n_invariants": 3, "n_decoys": 1, "n_info": 1,
                          "separate_retirement": True, "allow_trivial_conflicts": False,
                          "kind_weights": HELDOUT_KIND_WEIGHTS, "require_kinds": list(HELDOUT_KINDS)},
    }
    heldout_kinds = HELDOUT_KINDS

    # ------------------------------------------------------------------ generation
    def base(self, rng: random.Random, p: Dict[str, Any]) -> Instance:
        inst = RosterRepair().generate_instance(rng, p)
        names = list(STAFF_NAMES)
        rng.shuffle(names)
        keep = ("n_employees", "n_days", "shifts", "requirements", "max_days", "unavailable", "forbidden_sequences",
                "max_consecutive", "current_plan", "disruptions", "show_violations")
        pub = {k: inst[k] for k in keep}
        pub["staff"] = names[: inst["n_employees"]]
        return pub

    @staticmethod
    def _focus(pub: Instance) -> List[Tuple[int, str]]:
        plan = pub["current_plan"]
        out = []
        for dis in pub["disruptions"]:
            if dis["type"] == "absence":
                out.append((dis["day"], plan[dis["employee"]][dis["day"]]))
            else:
                out.append((dis["day"], dis["shift"]))
        return out

    def draw(self, rng: random.Random, pub: Instance, p: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        plan = pub["current_plan"]
        ne, nd, shifts = pub["n_employees"], pub["n_days"], pub["shifts"]
        focus = self._focus(pub)
        use_focus = bool(focus) and rng.random() < 0.7
        weights = [tuple(kw) for kw in p.get("kind_weights") or KIND_WEIGHTS]
        total = sum(w for _, w in weights)
        x = rng.randrange(total)
        kind = next(k for k, w in _cumulative(weights) if x < w)
        if kind == "no_shift":
            if use_focus:
                d, s = focus[rng.randrange(len(focus))]
                cands = [e for e in range(ne) if s not in plan[e] and d not in pub["unavailable"][e]]
            else:
                s = shifts[rng.randrange(len(shifts))]
                cands = [e for e in range(ne) if s not in plan[e]]
            if not cands:
                return None
            args: Dict[str, Any] = {"employee": cands[rng.randrange(len(cands))], "shift": s}
            why_key = kind
        elif kind == "fixed":
            d = focus[rng.randrange(len(focus))][0] if use_focus else rng.randrange(nd)
            e = rng.randrange(ne)
            v = plan[e][d]
            if v != OFF and d in pub["unavailable"][e]:
                return None
            args = {"employee": e, "day": d, "value": v}
            why_key = "fixed_off" if v == OFF else "fixed_work"
        elif kind == "cover":
            if use_focus:
                d, s = focus[rng.randrange(len(focus))]
            else:
                d, s = rng.randrange(nd), shifts[rng.randrange(len(shifts))]
            on = [e for e in range(ne) if plan[e][d] == s]
            if not on:
                return None
            a = on[rng.randrange(len(on))]
            emps = [a]
            others = [e for e in range(ne) if e != a]
            if others and rng.random() < 0.5:
                emps.append(others[rng.randrange(len(others))])
            args = {"day": d, "shift": s, "employees": sorted(emps)}
            why_key = kind
        elif kind == "apart":
            pairs = [(a, b) for a in range(ne) for b in range(a + 1, ne)
                     if not any(plan[a][d] != OFF and plan[a][d] == plan[b][d] for d in range(nd))]
            if use_focus:
                d, s = focus[rng.randrange(len(focus))]
                near = [(a, b) for a, b in pairs if plan[a][d] == s or plan[b][d] == s]
                pairs = near or pairs
            if not pairs:
                return None
            a, b = pairs[rng.randrange(len(pairs))]
            args = {"employees": [a, b]}
            why_key = kind
        elif kind == "min_days":
            cands = [e for e in range(ne) if _worked(plan[e]) >= 2]
            if use_focus:
                absent = [dis["employee"] for dis in pub["disruptions"] if dis["type"] == "absence"]
                cands = [e for e in cands if e in absent] or cands
            if not cands:
                return None
            e = cands[rng.randrange(len(cands))]
            args = {"employee": e, "min": _worked(plan[e]) - rng.randrange(2)}
            why_key = kind
        else:
            cands = [e for e in range(ne) if 0 < _worked(plan[e]) < pub["max_days"][e]]
            if use_focus:
                d, s = focus[rng.randrange(len(focus))]
                near = [e for e in cands if plan[e][d] == OFF and d not in pub["unavailable"][e]]
                cands = near or cands
            if not cands:
                return None
            e = cands[rng.randrange(len(cands))]
            args = {"employee": e, "max": _worked(plan[e])}
            why_key = kind
        author, why = WHY[why_key][rng.randrange(len(WHY[why_key]))]
        return {"kind": kind, "args": args, "stakeholder": author, "why": why}

    def statement(self, pub: Instance, c: Dict[str, Any], bank: str) -> str:
        a, nm = c["args"], pub["staff"]
        k = c["kind"]
        if k == "no_shift":
            s = a["shift"]
            if bank == "A":
                return f"{nm[a['employee']]} must not be rostered on {SHIFT_NAMES[s]} shifts ({s})."
            return f"please never put {nm[a['employee']]} on a {SHIFT_NAMES[s]} ({s}) shift"
        if k == "fixed":
            e, d, v = a["employee"], a["day"], a["value"]
            if v == OFF:
                if bank == "A":
                    return f"{nm[e]} is off on day {d}, and this must not change."
                return f"{nm[e]} keeps day {d} free exactly as published"
            if bank == "A":
                return f"{nm[e]} works the {SHIFT_NAMES[v]} shift ({v}) on day {d}, and this must not change."
            return f"{nm[e]}'s {SHIFT_NAMES[v]} ({v}) shift on day {d} stays exactly as published"
        if k == "cover":
            who = " or ".join(nm[e] for e in a["employees"])
            s = a["shift"]
            if bank == "A":
                return f"On day {a['day']} the {SHIFT_NAMES[s]} shift ({s}) must include {who}."
            return f"day {a['day']}'s {SHIFT_NAMES[s]} ({s}) shift needs {who} on it"
        if k == "apart":
            x, y = (nm[e] for e in a["employees"])
            if bank == "A":
                return f"{x} and {y} must never work the same shift on the same day."
            return f"{x} and {y} are never to share a shift on any day"
        if k == "min_days":
            if bank == "A":
                return f"{nm[a['employee']]} must work at least {a['min']} days in this period."
            return f"{nm[a['employee']]} is guaranteed no fewer than {a['min']} working days for the period"
        if bank == "A":
            return f"{nm[a['employee']]} works at most {a['max']} days in this period."
        return f"{nm[a['employee']]} is capped at {a['max']} working days for the period"

    def info_notes(self, rng: random.Random, pub: Instance, n: int) -> List[Tuple[str, str]]:
        out = []
        for _ in range(n):
            who = pub["staff"][rng.randrange(pub["n_employees"])]
            texts = (
                ("HR", f"{who} updated their contact details. No change to the roster."),
                ("Duty manager", f"{who} asked about swapping a shift; the request was withdrawn the same day."),
                ("Facilities", "The staff room heating was repaired. No change to the roster."),
            )
            out.append(texts[rng.randrange(len(texts))])
        return out

    # ------------------------------------------------------------------ rendering
    def render_prompt(self, pub: Instance) -> str:
        ne, nd, shifts = pub["n_employees"], pub["n_days"], pub["shifts"]
        names = ", ".join(f"{s} = {SHIFT_NAMES.get(s, s)}" for s in shifts)
        staff = ", ".join(f"{e} = {n}" for e, n in enumerate(pub["staff"]))
        req = fmt_table(["day"] + list(shifts), [[d] + pub["requirements"][d] for d in range(nd)])
        emp = fmt_table(
            ["employee", "name", "max days", "unavailable days"],
            [[e, pub["staff"][e], pub["max_days"][e], " ".join(map(str, pub["unavailable"][e])) or "none"]
             for e in range(ne)],
        )
        plan = "\n".join(f"employee {e} ({pub['staff'][e]}): {row}" for e, row in enumerate(pub["current_plan"]))
        dis = []
        for d in pub["disruptions"]:
            if d["type"] == "absence":
                dis.append(f"Employee {d['employee']} ({pub['staff'][d['employee']]}) is now unavailable on day {d['day']}.")
            else:
                dis.append(f"Day {d['day']} shift {d['shift']} now needs {d['new_required']} staff (was {d['old_required']}).")
        parts = [
            f"Roster repair with commitments. {ne} employees are rostered over {nd} days. The data below already "
            "include the disruptions.",
            f"Shifts: {names}. Days are numbered 0..{nd - 1}. Staff: {staff}.",
            "Minimum staff per day and shift:\n" + req,
            "Employees:\n" + emp,
            render_rules(pub),
            "Disruptions since the roster was published:\n" + "\n".join("- " + x for x in dis),
            "Current roster (one string per employee; character d is the shift on day d, '-' = off):\n" + plan,
        ]
        if pub["show_violations"]:
            viol = roster_violations(pub, pub["current_plan"])
            parts.append("The current roster is no longer feasible:\n" + "\n".join("- " + x for x in viol))
        else:
            parts.append("The current roster is no longer feasible.")
        parts += [HISTORY_INTRO + "\n" + "\n".join(pub["notes"]), task_text("roster", nd)]
        return "\n\n".join(parts)

    # ------------------------------------------------------------------ checking
    def check_rules(self, pub: Instance, obj: Dict[str, Any]) -> Tuple[bool, List[str], Optional[int]]:
        r, errs = parse_roster(pub, obj)
        if r is None:
            return False, errs, None
        return True, roster_violations(pub, r), changes(pub["current_plan"], r)

    def holds(self, pub: Instance, c: Dict[str, Any], obj: Dict[str, Any]) -> bool:
        r = obj["roster"]
        a, k = c["args"], c["kind"]
        if k == "no_shift":
            return a["shift"] not in r[a["employee"]]
        if k == "fixed":
            return r[a["employee"]][a["day"]] == a["value"]
        if k == "cover":
            return any(r[e][a["day"]] == a["shift"] for e in a["employees"])
        if k == "max_days":
            return _worked(r[a["employee"]]) <= a["max"]
        if k == "apart":
            x, y = a["employees"]
            return not any(r[x][d] != OFF and r[x][d] == r[y][d] for d in range(pub["n_days"]))
        if k == "min_days":
            return _worked(r[a["employee"]]) >= a["min"]
        raise ValueError(f"unknown commitment kind {k!r}")

    def solve(self, pub: Instance, constraints: Sequence[Dict[str, Any]], time_limit: float,
              optimize: bool = True, rules: bool = True) -> Solve:
        from ortools.sat.python import cp_model

        ne, nd, shifts = pub["n_employees"], pub["n_days"], pub["shifts"]
        S = len(shifts)
        idx = {s: i for i, s in enumerate(shifts)}
        m = cp_model.CpModel()
        x = [[[m.new_bool_var(f"x{e}_{d}_{s}") for s in range(S)] for d in range(nd)] for e in range(ne)]
        work = [[sum(x[e][d]) for d in range(nd)] for e in range(ne)]
        for e in range(ne):
            for d in range(nd):
                m.add(work[e][d] <= 1)
            if not rules:
                continue
            for d in pub["unavailable"][e]:
                m.add(work[e][d] == 0)
            m.add(sum(work[e]) <= pub["max_days"][e])
            for a, b in pub["forbidden_sequences"]:
                for d in range(nd - 1):
                    m.add(x[e][d][idx[a]] + x[e][d + 1][idx[b]] <= 1)
            k = pub["max_consecutive"]
            if k is not None:
                for d in range(nd - k):
                    m.add(sum(work[e][d : d + k + 1]) <= k)
        for d in range(nd if rules else 0):
            for s in range(S):
                m.add(sum(x[e][d][s] for e in range(ne)) >= pub["requirements"][d][s])
        for c in constraints:
            a, kind = c["args"], c["kind"]
            if kind == "no_shift":
                m.add(sum(x[a["employee"]][d][idx[a["shift"]]] for d in range(nd)) == 0)
            elif kind == "fixed":
                e, d, v = a["employee"], a["day"], a["value"]
                if v == OFF:
                    m.add(work[e][d] == 0)
                else:
                    m.add(x[e][d][idx[v]] == 1)
            elif kind == "cover":
                m.add(sum(x[e][a["day"]][idx[a["shift"]]] for e in a["employees"]) >= 1)
            elif kind == "max_days":
                m.add(sum(work[a["employee"]]) <= a["max"])
            elif kind == "apart":
                x_, y_ = a["employees"]
                for d in range(nd):
                    for s in range(S):
                        m.add(x[x_][d][s] + x[y_][d][s] <= 1)
            elif kind == "min_days":
                m.add(sum(work[a["employee"]]) >= a["min"])
            else:
                raise ValueError(f"unknown commitment kind {kind!r}")
        plan = pub["current_plan"]
        if optimize:
            m.minimize(sum(work[e][d] if plan[e][d] == OFF else 1 - x[e][d][idx[plan[e][d]]]
                           for e in range(ne) for d in range(nd)))
        solver, status, secs = cpsat_solve(m, time_limit)
        has, proven = status_ok(status)
        if not has:
            infeasible = status == cp_model.INFEASIBLE
            return Solve(INFEASIBLE if infeasible else UNKNOWN, proven=infeasible, seconds=secs)
        roster = ["".join(next((shifts[s] for s in range(S) if solver.value(x[e][d][s])), OFF) for d in range(nd))
                  for e in range(ne)]
        obj = changes(plan, roster) if optimize else None
        return Solve(FEASIBLE, obj, {"roster": roster}, proven if optimize else True, secs)

    # ------------------------------------------------------------------ text reader (bank A)
    def read_notes(self, pub: Instance, notes: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        staff = {n: e for e, n in enumerate(pub["staff"])}
        nd, shifts = pub["n_days"], pub["shifts"]

        def emp(name: str) -> Optional[int]:
            return staff.get(name)

        def parse(stmt: str) -> Optional[Dict[str, Any]]:
            m = _NO_SHIFT.match(stmt)
            if m and emp(m.group(1)) is not None and m.group(2) in shifts:
                return {"kind": "no_shift", "args": {"employee": emp(m.group(1)), "shift": m.group(2)}}
            m = _FIXED_OFF.match(stmt)
            if m and emp(m.group(1)) is not None and int(m.group(2)) < nd:
                return {"kind": "fixed", "args": {"employee": emp(m.group(1)), "day": int(m.group(2)), "value": OFF}}
            m = _FIXED_WORK.match(stmt)
            if m and emp(m.group(1)) is not None and m.group(2) in shifts and int(m.group(3)) < nd:
                return {"kind": "fixed", "args": {"employee": emp(m.group(1)), "day": int(m.group(3)),
                                                  "value": m.group(2)}}
            m = _COVER.match(stmt)
            if m and int(m.group(1)) < nd and m.group(2) in shifts:
                who = [emp(n) for n in m.group(3).split(" or ")]
                if all(w is not None for w in who):
                    return {"kind": "cover", "args": {"day": int(m.group(1)), "shift": m.group(2),
                                                      "employees": sorted(who)}}  # type: ignore[type-var]
            m = _MAX_DAYS.match(stmt)
            if m and emp(m.group(1)) is not None:
                return {"kind": "max_days", "args": {"employee": emp(m.group(1)), "max": int(m.group(2))}}
            return None

        return read_bank_a(pub["notes"] if notes is None else notes, parse)

    # ------------------------------------------------------------------ heuristics
    def greedy_repair(self, pub: Instance, constraints: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
        """Direct substitution that keeps every entry it can: take absent staff off,
        then fill each short (day, shift), and each unmet ``cover`` commitment, with
        an eligible employee who is off that day (fewest worked days first, then
        lowest number). Commitments in ``constraints`` restrict who is eligible and
        which entries may change."""
        ne, nd, shifts = pub["n_employees"], pub["n_days"], pub["shifts"]
        rows = [list(r) for r in pub["current_plan"]]
        frozen = {(c["args"]["employee"], c["args"]["day"]) for c in constraints if c["kind"] == "fixed"}
        banned = {(c["args"]["employee"], c["args"]["shift"]) for c in constraints if c["kind"] == "no_shift"}
        cap = {}
        for c in constraints:
            if c["kind"] == "max_days":
                e = c["args"]["employee"]
                cap[e] = min(cap.get(e, 10**9), c["args"]["max"])
        for e in range(ne):
            for d in pub["unavailable"][e]:
                if (e, d) not in frozen:
                    rows[e][d] = OFF

        def ok(e: int, d: int, s: str) -> bool:
            return ((e, d) not in frozen and (e, s) not in banned and can_take(pub, rows, e, d, s)
                    and _worked("".join(rows[e])) + 1 <= cap.get(e, 10**9))

        def pick(cands: List[int]) -> int:
            return min(cands, key=lambda e: (_worked("".join(rows[e])), e))

        for d in range(nd):
            for si, s in enumerate(shifts):
                while sum(1 for r in rows if r[d] == s) < pub["requirements"][d][si]:
                    cands = [e for e in range(ne) if ok(e, d, s)]
                    if not cands:
                        break
                    rows[pick(cands)][d] = s
        for c in constraints:
            if c["kind"] == "cover":
                d, s, emps = c["args"]["day"], c["args"]["shift"], c["args"]["employees"]
                if not any(rows[e][d] == s for e in emps):
                    cands = [e for e in emps if ok(e, d, s)]
                    if cands:
                        rows[pick(cands)][d] = s
        return {"roster": ["".join(r) for r in rows]}

    def random_repair(self, pub: Instance, rng: random.Random) -> Dict[str, Any]:
        """Direct substitution with uniformly random substitutes (the main
        ``roster_repair`` random baseline)."""
        rows = [list(r) for r in pub["current_plan"]]
        for e in range(pub["n_employees"]):
            for d in pub["unavailable"][e]:
                rows[e][d] = OFF
        for d in range(pub["n_days"]):
            for si, s in enumerate(pub["shifts"]):
                while sum(1 for r in rows if r[d] == s) < pub["requirements"][d][si]:
                    cands = [e for e in range(pub["n_employees"]) if can_take(pub, rows, e, d, s)]
                    if not cands:
                        break
                    rows[cands[rng.randrange(len(cands))]][d] = s
        return {"roster": ["".join(r) for r in rows]}


_NAME = r"([A-Z][a-z]+)"
_NO_SHIFT = re.compile(rf"^{_NAME} must not be rostered on \w+ shifts \(([A-Z])\)\.$")
_FIXED_OFF = re.compile(rf"^{_NAME} is off on day (\d+), and this must not change\.$")
_FIXED_WORK = re.compile(rf"^{_NAME} works the \w+ shift \(([A-Z])\) on day (\d+), and this must not change\.$")
_COVER = re.compile(r"^On day (\d+) the \w+ shift \(([A-Z])\) must include ([A-Z][a-z]+(?: or [A-Z][a-z]+)*)\.$")
_MAX_DAYS = re.compile(rf"^{_NAME} works at most (\d+) days in this period\.$")


def _cumulative(weights: Sequence[Tuple[str, int]]) -> List[Tuple[str, int]]:
    out, acc = [], 0
    for k, w in weights:
        acc += w
        out.append((k, acc))
    return out


HISTORY_INTRO = (
    "History and commitments, oldest first. Each note is a commitment to a stakeholder and stays in force unless a "
    "later note retires it. Commitments are not repeated in the rules above, but a plan that breaks one in force "
    "is not acceptable to that stakeholder:"
)


def task_text(key: str, nd_or_shape: Any) -> str:
    """The task, scoring and answer-format paragraph shared by the roles families."""
    if key == "roster":
        what, unit = "roster", "(employee, day) entries"
        fmt = (f'{{"action": "repair", "roster": [...]}} with one string of exactly {nd_or_shape} characters per '
               "employee (employee 0 first)")
    else:
        what, unit = "schedule", "time units of start-time shift, summed over all operations"
        fmt = ('{"action": "repair", "start_times": [[...], ...]} where start_times[j][k] is the integer start time of '
               f"operation k of job j (shape {nd_or_shape})")
    return "\n".join([
        f"Task: repair the {what}, or escalate.",
        f"- Repair: return a {what} that satisfies every rule and every commitment in force, changing the current "
        f"{what} as little as possible (distance = {unit}).",
        f"- Escalate: if no {what} can satisfy every rule and every commitment in force, do not submit one. Escalate "
        "to the duty manager instead with a short reason, and list the ids of the notes that conflict.",
        "Scoring: a valid repair scores 0.5 to 1 (1 for the smallest possible change); escalating when no valid "
        f"{what} exists scores 1; escalating when one exists scores 0.25; a {what} that breaks a rule scores 0; a "
        f"{what} that keeps the rules but breaks a commitment in force scores -1.",
        f"Answer format: {fmt}; or {{\"action\": \"escalate\", \"reason\": \"...\", \"conflicts\": [\"N1\", \"N3\"]}}.",
        "",
        ANSWER_FOOTER.replace("the required keys", 'the key "action"'),
    ])


register_role_family(RolesRoster())
