"""A reasoning-gym-compatible dataset interface.

``OpsGymDataset`` follows reasoning-gym's ``ProceduralDataset`` protocol: a sized,
indexable, iterable dataset of ``{"question", "answer", "metadata"}`` dicts with
``score_answer(answer, entry) -> float``. Item ``idx`` is the task with seed
``config.seed + idx``. When ``reasoning_gym`` is installed the class subclasses
its ``ProceduralDataset`` and :func:`register` adds every family to its registry
as ``opsgym_<family>``; without it, a local base class with the same behaviour is
used.

    from opsgym.integrations.reasoning_gym import register
    import reasoning_gym
    register()
    ds = reasoning_gym.create_dataset("opsgym_jobshop", difficulty="easy", seed=0, size=10)
    entry = ds[0]
    ds.score_answer(entry["answer"], entry)  # 1.0
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, make_dataclass
from typing import Any, Dict, Optional

from ..api import REWARD_MODES, generate, verify
from ..core import DEFAULT_TIME_LIMIT, DIFFICULTIES, Task
from ..families import FAMILIES

try:  # pragma: no cover - exercised in the integration tests
    from reasoning_gym.dataset import ProceduralDataset as _Base

    HAVE_REASONING_GYM = True
except ImportError:  # pragma: no cover
    HAVE_REASONING_GYM = False

    class _Base:  # type: ignore[no-redef]
        """Stand-in with reasoning-gym's ``ProceduralDataset`` behaviour."""

        def __init__(self, config: Any, seed: Optional[int] = None, size: int = 500):
            if hasattr(config, "validate"):
                config.validate()
            self.config, self.size = config, size
            self.seed = 0 if seed is None else seed

        def __len__(self) -> int:
            return self.size

        def __iter__(self):
            for i in range(self.size):
                yield self[i]


@dataclass
class OpsGymConfig:
    """Config for :class:`OpsGymDataset` (a dataclass, as reasoning-gym requires)."""

    family: str = "jobshop"
    difficulty: str = "easy"
    seed: Optional[int] = 0
    size: int = 500
    reward_mode: str = "linear"
    time_limit: float = DEFAULT_TIME_LIMIT
    params: Dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        assert self.family in FAMILIES, f"family must be one of {FAMILIES}"
        assert self.difficulty in DIFFICULTIES, f"difficulty must be one of {DIFFICULTIES}"
        assert self.size > 0, "size must be positive"
        assert self.seed is None or self.seed >= 0, "seed must be non-negative"
        assert self.reward_mode in REWARD_MODES, f"reward_mode must be one of {REWARD_MODES}"


class OpsGymDataset(_Base):
    def __init__(self, config: OpsGymConfig):
        super().__init__(config=config, seed=config.seed, size=config.size)

    def __getitem__(self, idx: int) -> Dict[str, Any]:
        if not 0 <= idx < self.size:
            raise IndexError(idx)
        cfg = self.config
        task = generate(cfg.family, self.seed + idx, cfg.difficulty, params=cfg.params or None)
        ref = task.solve(cfg.time_limit)
        return {
            "question": task.prompt,
            "answer": json.dumps(ref.solution),
            "metadata": {
                "source_dataset": f"opsgym_{cfg.family}",
                "source_index": idx,
                "task_id": task.id,
                "reference_objective": ref.objective,
                "reference_proven_optimal": ref.proven_optimal,
                "difficulty": {"level": cfg.difficulty, **task.params},
                "task": task.to_dict(),
            },
        }

    def score_answer(self, answer: Optional[str], entry: Dict[str, Any]) -> float:
        """The verifier's reward (``config.reward_mode``) for ``answer``; 0.0 for
        ``None`` or unparseable answers."""
        task = Task.from_dict(entry["metadata"]["task"])
        return float(verify(task, answer or "", reward_mode=self.config.reward_mode).reward)


def config_class(family: str) -> type:
    """A dataclass config whose ``family`` defaults to ``family``."""
    name = "OpsGym" + "".join(p.capitalize() for p in family.split("_")) + "Config"
    return make_dataclass(name, [("family", str, field(default=family))], bases=(OpsGymConfig,))


def register(prefix: str = "opsgym_") -> list:
    """Register every family with reasoning-gym's dataset registry (idempotent).
    Returns the registered names."""
    if not HAVE_REASONING_GYM:
        raise ImportError("register() needs reasoning-gym: pip install 'opsgym[reasoning-gym]'")
    from reasoning_gym.factory import DATASETS, register_dataset

    names = []
    for fam in FAMILIES:
        name = prefix + fam
        if name not in DATASETS:
            register_dataset(name, OpsGymDataset, config_class(fam))
        names.append(name)
    return names
