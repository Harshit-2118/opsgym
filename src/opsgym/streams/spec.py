"""Stream definitions: components, phases, streams and task specs.

A **stream** is a fixed sequence of **phases**. A phase is a task distribution: a
weighted mixture of **components**, each a (family, difficulty, parameter
overrides) cell of the opsgym generators. Every phase has two generators:

* a **train generator**, ``Stream.train_spec(phase, stream_seed, n)``: the n-th
  training task. Its seed is a hash of (stream, stream seed, phase, component, n)
  mapped into the ``train`` seed range (20,000 and up);
* an **evaluation generator**, ``Stream.eval_specs(phase)``: a fixed list of
  tasks per component whose seeds are drawn from the ``test`` range (0..9,999).
  It does not depend on the stream seed, and reads are sealed (see ``seal.py``).

Phases with the same ``distribution`` (a returning phase in ``Recurring``) share
their evaluation set; their training seeds still differ, because the phase index
is part of the training hash.

Everything here is a pure function of its arguments. See docs/streams.md.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple

from ..api import generate
from ..core import DIFFICULTIES, Task, derive_seed, get_family, make_rng
from . import seal

#: Evaluation tasks per component in every phase's sealed evaluation set.
EVAL_SIZE = 30


@dataclass(frozen=True)
class Component:
    """One cell of a phase's mixture: a family, a difficulty preset and optional
    parameter overrides (``opsgym.generate(..., params=...)``)."""

    family: str
    difficulty: str
    params: Optional[Dict[str, Any]] = field(default=None, hash=False)
    weight: float = 1.0
    #: Short label used in keys when ``params`` is set (e.g. ``"medium-nofs"``).
    label: str = ""
    #: Constraint types present in this component's tasks (documentation and ``info``).
    constraints: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        get_family(self.family)
        if self.difficulty not in DIFFICULTIES:
            raise ValueError(f"difficulty must be one of {DIFFICULTIES}")
        if self.params and not self.label:
            raise ValueError("a component with parameter overrides needs a label")
        if self.weight <= 0:
            raise ValueError("component weight must be positive")

    @property
    def key(self) -> str:
        return f"{self.family}/{self.label or self.difficulty}"

    def describe(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "family": self.family,
            "difficulty": self.difficulty,
            "params": copy.deepcopy(self.params) if self.params else None,
            "weight": self.weight,
            "constraints": list(self.constraints),
        }


@dataclass(frozen=True)
class Phase:
    name: str
    components: Tuple[Component, ...]
    #: Phases with the same distribution are the same task distribution (and share
    #: their evaluation set). Defaults to the phase name.
    distribution: str = ""

    def __post_init__(self) -> None:
        if not self.components:
            raise ValueError("a phase needs at least one component")
        keys = [c.key for c in self.components]
        if len(set(keys)) != len(keys):
            raise ValueError(f"duplicate component keys in phase {self.name!r}: {keys}")
        if not self.distribution:
            object.__setattr__(self, "distribution", self.name)

    def component(self, key: str) -> Component:
        for c in self.components:
            if c.key == key:
                return c
        raise KeyError(key)


@dataclass(frozen=True)
class TaskSpec:
    """A pointer to one generated task inside a stream. ``task()`` builds it."""

    stream: str
    stream_version: int
    phase: int
    phase_name: str
    distribution: str
    component: str
    family: str
    difficulty: str
    seed: int
    params: Optional[Dict[str, Any]] = field(default=None, hash=False, compare=True)
    split: str = "train"
    index: int = 0

    @property
    def domain(self) -> str:
        """The sampler's domain key: distribution and component. A returning phase
        maps to the same domains as its first occurrence."""
        return f"{self.distribution}:{self.component}"

    def task(self) -> Task:
        if self.split == "eval":
            seal.record_eval_read("TaskSpec.task(eval)")
        else:
            seal.check_train_seed(self.seed)
        return generate(self.family, self.seed, self.difficulty, params=copy.deepcopy(self.params) or None)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "stream": self.stream,
            "stream_version": self.stream_version,
            "phase": self.phase,
            "phase_name": self.phase_name,
            "distribution": self.distribution,
            "component": self.component,
            "family": self.family,
            "difficulty": self.difficulty,
            "seed": self.seed,
            "params": copy.deepcopy(self.params),
            "split": self.split,
            "index": self.index,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "TaskSpec":
        if isinstance(d, str):
            d = json.loads(d)
        return cls(
            stream=d["stream"],
            stream_version=int(d["stream_version"]),
            phase=int(d["phase"]),
            phase_name=d["phase_name"],
            distribution=d["distribution"],
            component=d["component"],
            family=d["family"],
            difficulty=d["difficulty"],
            seed=int(d["seed"]),
            params=d.get("params"),
            split=d.get("split", "train"),
            index=int(d.get("index", 0)),
        )


def _choose(weights: Sequence[float], u: float) -> int:
    total = sum(weights)
    acc = 0.0
    for i, w in enumerate(weights):
        acc += w / total
        if u < acc:
            return i
    return len(weights) - 1


@dataclass(frozen=True)
class Stream:
    """A named, versioned sequence of phases. See docs/streams.md."""

    name: str
    description: str
    phases: Tuple[Phase, ...]
    version: int = 0
    #: What drifts between phases (documentation).
    drift: str = ""

    def __post_init__(self) -> None:
        if not self.phases:
            raise ValueError("a stream needs at least one phase")
        by_dist: Dict[str, Tuple[str, ...]] = {}
        for p in self.phases:
            keys = tuple(c.key for c in p.components)
            if p.distribution in by_dist and by_dist[p.distribution] != keys:
                raise ValueError(f"phases with distribution {p.distribution!r} must have the same components")
            by_dist[p.distribution] = keys

    @property
    def n_phases(self) -> int:
        return len(self.phases)

    def _tag(self) -> Tuple[str, str]:
        return ("opsgym-streams", f"{self.name}-v{self.version}")

    def _check_phase(self, phase: int) -> Phase:
        if not 0 <= phase < len(self.phases):
            raise IndexError(f"phase {phase} out of range for {self.name} ({len(self.phases)} phases)")
        return self.phases[phase]

    # -- training generator -------------------------------------------------
    def train_spec(
        self,
        phase: int,
        stream_seed: int,
        n: int,
        component: Optional[str] = None,
        pool: Optional[int] = None,
    ) -> TaskSpec:
        """The ``n``-th training task of ``phase`` for ``stream_seed``.

        The component is drawn from the phase's weights (or fixed by ``component``).
        With ``pool``, the task seed repeats with period ``pool`` per component
        (a finite training pool); otherwise every ``n`` gives a fresh seed.
        """
        ph = self._check_phase(phase)
        if n < 0 or stream_seed < 0:
            raise ValueError("n and stream_seed must be non-negative")
        if component is None:
            u = make_rng(*self._tag(), "mix", stream_seed, phase, n).random()
            comp = ph.components[_choose([c.weight for c in ph.components], u)]
        else:
            comp = ph.component(component)
        k = n % pool if pool else n
        lo, hi = seal.TRAIN_RANGE
        seed = lo + derive_seed(*self._tag(), "train", stream_seed, phase, comp.key, k) % (hi - lo)
        return TaskSpec(
            stream=self.name, stream_version=self.version, phase=phase, phase_name=ph.name,
            distribution=ph.distribution, component=comp.key, family=comp.family, difficulty=comp.difficulty,
            seed=seed, params=copy.deepcopy(comp.params), split="train", index=n,
        )

    def iter_train(
        self, phase: int, stream_seed: int, start: int = 0, component: Optional[str] = None, pool: Optional[int] = None
    ) -> Iterator[TaskSpec]:
        n = start
        while True:
            yield self.train_spec(phase, stream_seed, n, component=component, pool=pool)
            n += 1

    # -- evaluation generator (sealed) --------------------------------------
    def _eval_seeds(self, distribution: str, comp_key: str, size: int) -> List[int]:
        lo, hi = seal.EVAL_RANGE
        if size > hi - lo:
            raise ValueError("evaluation set larger than the test range")
        rng = make_rng(*self._tag(), "eval", distribution, comp_key)
        seen: Dict[int, None] = {}
        while len(seen) < size:
            seen.setdefault(rng.randrange(lo, hi))
        return list(seen)

    def eval_specs(self, phase: int, size: int = EVAL_SIZE) -> List[TaskSpec]:
        """The sealed evaluation set of ``phase``: ``size`` tasks per component,
        in component order. Raises ``SealedSeedError`` inside ``seal.sealed()``."""
        seal.record_eval_read(f"{self.name}.eval_specs({phase})")
        ph = self._check_phase(phase)
        out = []
        for comp in ph.components:
            for i, s in enumerate(self._eval_seeds(ph.distribution, comp.key, size)):
                out.append(TaskSpec(
                    stream=self.name, stream_version=self.version, phase=phase, phase_name=ph.name,
                    distribution=ph.distribution, component=comp.key, family=comp.family,
                    difficulty=comp.difficulty, seed=s, params=copy.deepcopy(comp.params), split="eval", index=i,
                ))
        return out

    # -- structure ----------------------------------------------------------
    def domains(self, upto: Optional[int] = None) -> List[Tuple[int, str]]:
        """(first phase index, component key) of every distinct domain in phases
        ``0..upto`` (inclusive; all phases by default), in order of first appearance."""
        last = len(self.phases) - 1 if upto is None else upto
        seen: Dict[str, Tuple[int, str]] = {}
        for i in range(last + 1):
            ph = self.phases[i]
            for c in ph.components:
                seen.setdefault(f"{ph.distribution}:{c.key}", (i, c.key))
        return list(seen.values())

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "drift": self.drift,
            "phases": [
                {"index": i, "name": p.name, "distribution": p.distribution,
                 "components": [c.describe() for c in p.components]}
                for i, p in enumerate(self.phases)
            ],
        }
