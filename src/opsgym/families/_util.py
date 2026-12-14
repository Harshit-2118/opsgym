"""Small helpers shared by the families."""

from __future__ import annotations

import os
import time
from typing import Any, List, Tuple

MAX_VIOLATIONS = 20


def is_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def int_list(x: Any) -> bool:
    return isinstance(x, list) and all(is_int(v) for v in x)


class Violations(list):
    """A list of violation messages, capped at ``MAX_VIOLATIONS`` entries plus a
    final count line, so a badly broken answer cannot produce huge feedback."""

    def __init__(self) -> None:
        super().__init__()
        self.total = 0

    def add(self, msg: str) -> None:
        self.total += 1
        if self.total <= MAX_VIOLATIONS:
            self.append(msg)

    def finish(self) -> List[str]:
        out = list(self)
        if self.total > MAX_VIOLATIONS:
            out.append(f"... and {self.total - MAX_VIOLATIONS} more violations")
        return out


def solver_workers() -> int:
    """CP-SAT worker count: ``OPSGYM_SOLVER_WORKERS`` or 1. One worker keeps the
    returned reference solution reproducible for a given OR-Tools version."""
    try:
        return max(1, int(os.environ.get("OPSGYM_SOLVER_WORKERS", "1")))
    except ValueError:
        return 1


def cpsat_solve(model: Any, time_limit: float) -> Tuple[Any, int, float]:
    """Solve a CP-SAT model; returns ``(solver, status, seconds)``."""
    from ortools.sat.python import cp_model

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = float(time_limit)
    solver.parameters.num_workers = solver_workers()
    solver.parameters.random_seed = 0
    # Full LP linearisation: with a single worker this proves the rostering optima in
    # well under a second where the default left some unproven after 60 s.
    solver.parameters.linearization_level = 2
    t0 = time.perf_counter()
    status = solver.solve(model)
    return solver, status, time.perf_counter() - t0


def status_ok(status: int) -> Tuple[bool, bool]:
    """``(has_solution, proven_optimal)`` for a CP-SAT status."""
    from ortools.sat.python import cp_model

    return status in (cp_model.OPTIMAL, cp_model.FEASIBLE), status == cp_model.OPTIMAL


def fmt_table(header: List[str], rows: List[List[Any]]) -> str:
    """A plain-text, fixed-width table (ASCII only)."""
    cells = [header] + [[str(c) for c in r] for r in rows]
    widths = [max(len(r[i]) for r in cells) for i in range(len(header))]
    lines = ["  ".join(c.rjust(w) for c, w in zip(r, widths)) for r in cells]
    return "\n".join(lines)


ANSWER_FOOTER = (
    "Give your final answer as a single JSON object inside a ```json code block "
    "(you may reason before it). Only the last JSON object with the required keys is read."
)
