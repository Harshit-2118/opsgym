"""Core types: tasks, references, scores, the family base class and the registry."""

from __future__ import annotations

import copy
import hashlib
import json
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

DIFFICULTIES: Tuple[str, ...] = ("easy", "medium", "hard")

#: Default wall-clock limit (seconds) for one reference solve.
DEFAULT_TIME_LIMIT = 30.0


def derive_seed(*parts: Any) -> int:
    """A 64-bit integer seed from a tuple of parts, stable across Python versions
    and platforms (SHA-256 of the parts joined with ``:``)."""
    text = ":".join(str(p) for p in parts)
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


def make_rng(*parts: Any) -> random.Random:
    """A ``random.Random`` seeded from :func:`derive_seed`. Only ``random()``,
    ``randint``, ``randrange``, ``choice`` and ``shuffle`` are used by the
    generators; their output for an integer seed is stable across CPython 3.x."""
    return random.Random(derive_seed(*parts))


@dataclass
class Reference:
    """The best known solution of a task, computed by an exact method."""

    objective: int
    solution: Dict[str, Any]
    proven_optimal: bool
    solver: str
    bound: Optional[int] = None
    seconds: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "objective": self.objective,
            "solution": self.solution,
            "proven_optimal": self.proven_optimal,
            "solver": self.solver,
            "bound": self.bound,
            "seconds": self.seconds,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Reference":
        return cls(
            objective=d["objective"],
            solution=d["solution"],
            proven_optimal=bool(d["proven_optimal"]),
            solver=d["solver"],
            bound=d.get("bound"),
            seconds=d.get("seconds"),
        )


@dataclass
class Check:
    """What a family's checker returns for one parsed answer."""

    violations: List[str]
    objective: Optional[int]
    metrics: Dict[str, Any] = field(default_factory=dict)

    @property
    def feasible(self) -> bool:
        return not self.violations and self.objective is not None


@dataclass
class Score:
    """The verifier's verdict on one answer. See ``docs/tasks.md#reward``."""

    parsed: bool
    feasible: bool
    objective: Optional[int]
    reference_objective: Optional[int]
    reference_proven_optimal: Optional[bool]
    gap: Optional[float]
    reward: float
    optimal: bool
    violations: List[str]
    metrics: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "parsed": self.parsed,
            "feasible": self.feasible,
            "objective": self.objective,
            "reference_objective": self.reference_objective,
            "reference_proven_optimal": self.reference_proven_optimal,
            "gap": self.gap,
            "reward": self.reward,
            "optimal": self.optimal,
            "violations": list(self.violations),
            "metrics": dict(self.metrics),
        }


@dataclass
class Task:
    """One generated problem: a structured instance plus its natural-language prompt.

    ``reference`` is filled lazily by :meth:`solve` (or carried over from an
    exported row) and is only needed to compute the optimality gap.
    """

    family: str
    version: int
    difficulty: str
    seed: int
    params: Dict[str, Any]
    instance: Dict[str, Any]
    prompt: str
    sense: str
    objective_name: str
    custom: bool = False
    reference: Optional[Reference] = field(default=None, compare=False, repr=False)

    @property
    def id(self) -> str:
        base = f"opsgym/{self.family}-v{self.version}/{self.difficulty}/{self.seed}"
        if self.custom:
            digest = hashlib.sha256(
                json.dumps(self.params, sort_keys=True).encode()
            ).hexdigest()[:8]
            base += f"+custom-{digest}"
        return base

    def solve(self, time_limit: float = DEFAULT_TIME_LIMIT) -> Reference:
        """Compute (once) and return the reference solution."""
        if self.reference is None:
            self.reference = get_family(self.family).solve(self.instance, time_limit)
        return self.reference

    def to_dict(self, include_reference: bool = True, include_timing: bool = False) -> Dict[str, Any]:
        """A JSON-serialisable dict. The reference's wall-clock ``seconds`` is left out
        unless ``include_timing``, so the dict is deterministic for a given task."""
        d = {
            "id": self.id,
            "family": self.family,
            "version": self.version,
            "difficulty": self.difficulty,
            "seed": self.seed,
            "params": copy.deepcopy(self.params),
            "custom": self.custom,
            "sense": self.sense,
            "objective_name": self.objective_name,
            "instance": copy.deepcopy(self.instance),
            "prompt": self.prompt,
        }
        if include_reference and self.reference is not None:
            ref = self.reference.to_dict()
            if not include_timing:
                ref.pop("seconds")
            d["reference"] = ref
        return d

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Task":
        def load(v: Any) -> Any:
            return json.loads(v) if isinstance(v, str) else v

        ref = load(d.get("reference"))
        if isinstance(ref, dict) and "solution" in ref:
            ref = dict(ref, solution=load(ref["solution"]))
        return cls(
            family=d["family"],
            version=int(d["version"]),
            difficulty=d["difficulty"],
            seed=int(d["seed"]),
            params=load(d["params"]),
            instance=load(d["instance"]),
            prompt=d["prompt"],
            sense=d["sense"],
            objective_name=d["objective_name"],
            custom=bool(d.get("custom", False)),
            reference=Reference.from_dict(ref) if ref else None,
        )


class Family:
    """Base class for a task family. Subclasses implement the generator, the
    renderer, the checker, an exact solver and two baseline constructors."""

    name: str = ""
    title: str = ""
    version: int = 0
    sense: str = "min"  # "min" or "max"
    objective_name: str = ""
    presets: Dict[str, Dict[str, Any]] = {}
    repair: bool = False

    # --- generation -------------------------------------------------------
    def generate_instance(self, rng: random.Random, params: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError

    def render_prompt(self, instance: Dict[str, Any]) -> str:
        raise NotImplementedError

    # --- verification -----------------------------------------------------
    def check(self, instance: Dict[str, Any], answer: Any) -> Check:
        """Feasibility and objective of a parsed answer. Must never raise on
        malformed input; malformed answers are reported as violations."""
        raise NotImplementedError

    def answer_keys(self) -> Tuple[str, ...]:
        """Top-level keys an answer object must have (used by the parser to pick
        the right JSON object out of free text)."""
        raise NotImplementedError

    # --- reference and baselines ------------------------------------------
    def solve(self, instance: Dict[str, Any], time_limit: float) -> Reference:
        raise NotImplementedError

    def heuristic(self, instance: Dict[str, Any]) -> Dict[str, Any]:
        """The family's greedy heuristic (documented in docs/tasks.md)."""
        raise NotImplementedError

    def random_solution(self, instance: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
        """A random solution, feasible whenever the randomised constructor finds one."""
        raise NotImplementedError

    def baselines(self) -> Dict[str, Callable[..., Dict[str, Any]]]:
        """Named non-learned baselines beyond ``random`` and ``greedy``."""
        return {}

    def resolve_params(self, difficulty: str, overrides: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        if difficulty not in self.presets:
            raise ValueError(
                f"unknown difficulty {difficulty!r} for {self.name}; "
                f"choose one of {sorted(self.presets)}"
            )
        params = copy.deepcopy(self.presets[difficulty])
        for k, v in (overrides or {}).items():
            if k not in params:
                raise ValueError(f"unknown parameter {k!r} for {self.name}; known: {sorted(params)}")
            params[k] = v
        return params


_REGISTRY: Dict[str, Family] = {}


def register_family(family: Family) -> Family:
    if family.name in _REGISTRY:
        raise ValueError(f"family {family.name!r} already registered")
    _REGISTRY[family.name] = family
    return family


def get_family(name: str) -> Family:
    try:
        return _REGISTRY[name]
    except KeyError:
        raise ValueError(f"unknown family {name!r}; choose one of {sorted(_REGISTRY)}") from None


def list_families() -> List[str]:
    return list(_REGISTRY)
