"""The named streams (all version 0). See docs/streams.md#the-streams."""

from __future__ import annotations

from typing import Dict, List

from .spec import Component, Phase, Stream

C = Component

_JOBSHOP = ("precedence", "machine-capacity")
_ROUTING = ("visit-once", "vehicle-capacity")
_KNAP1 = ("capacity",)
_ROSTER_BASE = ("coverage", "availability", "max-days")

FAMILY_SHIFT = Stream(
    name="FamilyShift",
    description="A new task family arrives in every phase; earlier families do not recur.",
    drift="family",
    phases=(
        Phase("knapsack", (C("knapsack", "medium", constraints=_KNAP1),)),
        Phase("jobshop", (C("jobshop", "medium", constraints=_JOBSHOP),)),
        Phase("cvrp", (C("cvrp", "medium", constraints=_ROUTING),)),
        Phase("rostering", (C("rostering", "medium", constraints=_ROSTER_BASE + ("sequence-rules", "day-off-requests")),)),
    ),
)

_HARD_PLUS = {
    "jobshop": {"n_jobs": 10, "n_machines": 7},
    "cvrp": {"n_customers": 13},
    "rostering": {"n_employees": 12},
}

SCALE_DRIFT = Stream(
    name="ScaleDrift",
    description="The same three families (jobshop, cvrp, rostering) grow from easy to medium to hard to hard+ sizes.",
    drift="scale",
    phases=tuple(
        Phase(
            level,
            (
                C("jobshop", diff, params=_HARD_PLUS["jobshop"] if plus else None, label=level if plus else "",
                  constraints=_JOBSHOP),
                C("cvrp", diff, params=_HARD_PLUS["cvrp"] if plus else None, label=level if plus else "",
                  constraints=_ROUTING),
                C("rostering", diff, params=_HARD_PLUS["rostering"] if plus else None, label=level if plus else "",
                  constraints=_ROSTER_BASE + (("sequence-rules",) if diff == "easy" else
                                              ("sequence-rules", "day-off-requests")) +
                  (("max-consecutive",) if diff == "hard" else ())),
            ),
        )
        for level, diff, plus in (("easy", "easy", False), ("medium", "medium", False), ("hard", "hard", False),
                                  ("hard+", "hard", True))
    ),
)

_R_BASE = {"forbidden_sequences": [], "off_request_probability": 0.0}
_R_SEQ = {"off_request_probability": 0.0}
_R_FULL = {"max_consecutive": 3}

CONSTRAINT_DRIFT = Stream(
    name="ConstraintDrift",
    description=(
        "Knapsack, rostering and job-shop tasks gain constraint types phase by phase: shift-sequence rules, "
        "a second capacity dimension, then a consecutive-day limit, day-off requests and machine maintenance windows."
    ),
    drift="constraint types",
    phases=(
        Phase("base", (
            C("knapsack", "easy", constraints=_KNAP1),
            C("rostering", "medium", params=_R_BASE, label="medium-base", constraints=_ROSTER_BASE),
            C("jobshop", "medium", constraints=_JOBSHOP),
        )),
        Phase("+sequence-rules", (
            C("knapsack", "easy", constraints=_KNAP1),
            C("rostering", "medium", params=_R_SEQ, label="medium-seq", constraints=_ROSTER_BASE + ("sequence-rules",)),
            C("jobshop", "medium", constraints=_JOBSHOP),
        )),
        Phase("+second-capacity", (
            C("knapsack", "easy", params={"dims": 2}, label="easy-2d", constraints=("capacity", "second-capacity")),
            C("rostering", "medium", params=_R_SEQ, label="medium-seq", constraints=_ROSTER_BASE + ("sequence-rules",)),
            C("jobshop", "medium", constraints=_JOBSHOP),
        )),
        Phase("+rest-limits-and-maintenance", (
            C("knapsack", "easy", params={"dims": 2}, label="easy-2d", constraints=("capacity", "second-capacity")),
            C("rostering", "medium", params=_R_FULL, label="medium-full",
              constraints=_ROSTER_BASE + ("sequence-rules", "max-consecutive", "day-off-requests")),
            C("jobshop_repair", "medium", constraints=_JOBSHOP + ("maintenance-windows", "slowdowns", "repair")),
        )),
    ),
)

_A = (C("jobshop", "easy", constraints=_JOBSHOP), C("rostering", "easy", constraints=_ROSTER_BASE + ("sequence-rules",)))
_B = (C("jobshop", "hard", constraints=_JOBSHOP),
      C("rostering", "hard", constraints=_ROSTER_BASE + ("sequence-rules", "day-off-requests", "max-consecutive")))

RECURRING = Stream(
    name="Recurring",
    description=(
        "Two distributions alternate, A B A B (easy, then hard, jobshop and rostering), "
        "to test retention and relearning."
    ),
    drift="alternating (returning phases)",
    phases=(
        Phase("A1", _A, distribution="A"),
        Phase("B1", _B, distribution="B"),
        Phase("A2", _A, distribution="A"),
        Phase("B2", _B, distribution="B"),
    ),
)

STREAMS: Dict[str, Stream] = {s.name: s for s in (FAMILY_SHIFT, SCALE_DRIFT, CONSTRAINT_DRIFT, RECURRING)}


def get_stream(name: str) -> Stream:
    try:
        return STREAMS[name]
    except KeyError:
        raise ValueError(f"unknown stream {name!r}; choose one of {sorted(STREAMS)}") from None


def list_streams() -> List[str]:
    return list(STREAMS)
