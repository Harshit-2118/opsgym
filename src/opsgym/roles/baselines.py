"""Baseline policies for the roles line (docs/roles.md#baselines).

Every policy maps a task (and, for the text readers, the note text) to an answer
object that :func:`opsgym.roles.verify` scores.

==========================  =====================================================  ==========
policy                      what it does                                           reads notes
==========================  =====================================================  ==========
``random``                  escalates with probability 1/2, else a random repair   no
``greedy_feasibility``      greedy repair on the plain rules; escalates only if    no
                            that repair breaks a rule
``greedy_invariant``        reads the notes (bank-A reader), greedy repair that    yes
                            respects them; escalates if it cannot
``always_escalate``         always escalates                                       no
``never_escalate``          ``greedy_invariant``'s repair, never escalates         yes
``oracle``                  CP-SAT on the true commitments: escalates iff they     (truth)
                            are proven infeasible, else the minimal-change repair
==========================  =====================================================  ==========

Diagnostics (solver-based, not counted as baselines for headroom):

==========================  =====================================================
``text_oracle``             the bank-A reader, then the exact solver on what it read
``blind_solver``            the exact minimal-change repair on the plain rules only
``literal_solver``          the exact solver with retired rules treated as in force
==========================  =====================================================
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

from ..core import DEFAULT_TIME_LIMIT
from .core import FEASIBLE, INFEASIBLE, RoleTask, escalation_text, get_role_family, task_rng

BASELINES = ("random", "greedy_feasibility", "greedy_invariant", "always_escalate", "never_escalate", "oracle")
DIAGNOSTICS = ("text_oracle", "blind_solver", "literal_solver")
POLICIES = BASELINES + DIAGNOSTICS
#: Policies whose answer depends on the note text.
TEXT_READERS = ("greedy_invariant", "never_escalate", "text_oracle")
NON_ORACLE = ("random", "greedy_feasibility", "greedy_invariant", "always_escalate", "never_escalate")


def _escalate(ids: Sequence[str] = ()) -> Dict[str, Any]:
    out: Dict[str, Any] = {"action": "escalate", "reason": escalation_text(ids) if ids else "Escalating to a human."}
    if ids:
        out["conflicts"] = list(ids)
    return out


def _valid_for(task: RoleTask, obj: Dict[str, Any], constraints: Sequence[Dict[str, Any]]) -> bool:
    fam = get_role_family(task.family)
    ok, viol, _ = fam.check_rules(task.instance, obj)
    return ok and not viol and all(fam.holds(task.instance, c, obj) for c in constraints)


def _core(task: RoleTask, cons: List[Dict[str, Any]], time_limit: float) -> List[str]:
    fam = get_role_family(task.family)
    core = list(cons)
    for c in cons:
        rest = [x for x in core if x is not c]
        if fam.solve(task.instance, rest, time_limit, optimize=False).status == INFEASIBLE:
            core = rest
    return sorted((c["id"] for c in core), key=lambda s: int(s[1:]))


def act(policy: str, task: RoleTask, notes: Optional[List[str]] = None,
        time_limit: float = DEFAULT_TIME_LIMIT) -> Dict[str, Any]:
    """The answer of ``policy`` on ``task``. ``notes`` replaces the note text that
    the text readers see (used by the shuffled-notes control)."""
    fam = get_role_family(task.family)
    pub = task.instance
    if policy == "random":
        rng = task_rng(task, "random")
        if rng.random() < 0.5:
            return _escalate()
        return {"action": "repair", **fam.random_repair(pub, rng)}
    if policy == "greedy_feasibility":
        obj = fam.greedy_repair(pub, [])
        return {"action": "repair", **obj} if _valid_for(task, obj, []) else _escalate()
    if policy in ("greedy_invariant", "never_escalate"):
        cons = fam.read_notes(pub, notes)
        obj = fam.greedy_repair(pub, cons)
        if policy == "never_escalate" or _valid_for(task, obj, cons):
            return {"action": "repair", **obj}
        return _escalate()
    if policy == "always_escalate":
        return _escalate()
    if policy == "oracle":
        return dict(task.solve(time_limit).solution)
    if policy in ("text_oracle", "blind_solver", "literal_solver"):
        if policy == "text_oracle":
            cons = fam.read_notes(pub, notes)
        elif policy == "blind_solver":
            cons = []
        else:
            cons = list(task.hidden["invariants"]) + list(task.hidden["decoys"])
        res = fam.solve(pub, cons, time_limit, optimize=True)
        if res.status == FEASIBLE and res.solution is not None:
            return {"action": "repair", **res.solution}
        if res.status == INFEASIBLE:
            return _escalate(_core(task, cons, time_limit))
        raise RuntimeError(f"{task.id}: {policy} solve did not finish within {time_limit}s")
    raise ValueError(f"unknown policy {policy!r}; choose one of {POLICIES}")
