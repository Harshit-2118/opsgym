"""Stream interfaces for language-model trainers (experimental).

Three shapes, all built on the same training generators and the same verifier:

* **Rows** (:func:`stream_rows`, :func:`stream_dataset`): one dict per training
  step, in stream order, with a ``prompt`` column (conversational by default) and
  a ``task_spec`` column. Any trainer that consumes a dataset in order can use
  them; :func:`reward_func` scores completions in the TRL reward-function
  signature (``completions`` plus dataset columns as keyword arguments).
* **A TRL** ``environment_factory`` (:func:`environment_factory`): returns a
  zero-argument factory of :class:`StreamToolEnv` instances. Each instance has
  ``reset(**row)``, two tools (``check`` and ``submit``) and ``get_reward()``,
  following the contract of TRL's ``GRPOTrainer(environment_factory=...)``
  (checked against TRL 1.20). All instances from one factory share one
  :class:`~opsgym.streams.sampler.StreamFeed`, so the phase advances with the
  number of rollouts, and rewards are fed back to the sampler.
* **A reasoning-gym-style dataset** (:class:`PhaseDataset`): sized and indexable,
  ``{"question", "answer", "metadata"}`` entries and ``score_answer``.

None of these read evaluation sets. Evaluate with ``Stream.eval_specs`` (or
``PhaseDataset(..., split="eval")``) outside training. TRL is not a dependency
and is not run in CI; the tests exercise the contract directly.
"""

from __future__ import annotations

import json
import threading
from typing import Any, Callable, Dict, Iterator, List, Optional, Sequence, Tuple, Union

from ..api import verify
from ..core import DEFAULT_TIME_LIMIT, get_family
from ..envs import format_score
from .catalog import get_stream
from .sampler import PrioritizedConfig, StreamFeed
from .spec import EVAL_SIZE, TaskSpec


def _schedule(episodes_per_phase: Union[int, Sequence[int]], T: int) -> List[int]:
    lengths = [int(episodes_per_phase)] * T if isinstance(episodes_per_phase, int) else [int(x) for x in episodes_per_phase]
    if len(lengths) != T or min(lengths) < 1:
        raise ValueError(f"episodes_per_phase must be a positive int or {T} positive ints")
    return lengths


def stream_rows(
    stream: str,
    stream_seed: int = 0,
    episodes_per_phase: Union[int, Sequence[int]] = 1000,
    pool: Optional[int] = None,
    conversational: bool = True,
) -> Iterator[Dict[str, Any]]:
    """Training rows in stream order: the same tasks, in the same order, as
    ``OpsGym/Stream-<stream>-v0`` reset with ``seed=stream_seed``."""
    s = get_stream(stream)
    lengths = _schedule(episodes_per_phase, s.n_phases)
    episode = 0
    for p, n in enumerate(lengths):
        for k in range(n):
            spec = s.train_spec(p, stream_seed, k, pool=pool)
            task = spec.task()
            yield {
                "prompt": [{"role": "user", "content": task.prompt}] if conversational else task.prompt,
                "task_spec": spec.to_json(),
                "task_id": task.id,
                "stream": s.name,
                "stream_episode": episode,
                "phase": p,
                "phase_name": s.phases[p].name,
                "family": task.family,
                "component": spec.component,
            }
            episode += 1


def stream_dataset(stream: str, **kwargs: Any):
    """:func:`stream_rows` as a ``datasets.Dataset`` (needs the ``hf`` extra).
    Keep the order: pass ``shuffle_dataset=False`` (or equivalent) to the trainer."""
    try:
        import datasets
    except ImportError as e:  # pragma: no cover
        raise ImportError("stream_dataset needs the `datasets` package: pip install 'opsgym[hf]'") from e
    rows = list(stream_rows(stream, **kwargs))
    return datasets.Dataset.from_list(rows)


def _completion_text(c: Any) -> str:
    if isinstance(c, str):
        return c
    if isinstance(c, list):  # conversational: a list of messages
        for m in reversed(c):
            if isinstance(m, dict) and m.get("role") == "assistant":
                content = m.get("content", "")
                return content if isinstance(content, str) else json.dumps(content)
        return ""
    if isinstance(c, dict):
        return str(c.get("content", ""))
    return str(c)


def reward_func(completions: List[Any], task_spec: List[str], **kwargs: Any) -> List[float]:
    """TRL-style reward function: the verifier's linear reward for each completion
    against the task in its row's ``task_spec`` column."""
    out = []
    for c, spec_json in zip(completions, task_spec):
        task = TaskSpec.from_dict(json.loads(spec_json)).task()
        out.append(float(verify(task, _completion_text(c)).reward))
    return out


class _SharedFeed:
    """A thread-safe stream feed shared by all environments of one factory."""

    def __init__(self, stream: str, stream_seed: int, sampler: str, episodes_per_phase, pool, config) -> None:
        self.stream = get_stream(stream)
        self.lengths = _schedule(episodes_per_phase, self.stream.n_phases)
        self.feed = StreamFeed(self.stream, stream_seed, sampler=sampler, pool=pool, config=config)
        self.episodes = 0
        self.lock = threading.Lock()

    def next(self) -> Tuple[TaskSpec, int]:
        """The next training task spec and the stream phase it was drawn in."""
        with self.lock:
            e, p, acc = self.episodes, 0, 0
            for p, n in enumerate(self.lengths):
                acc += n
                if e < acc:
                    break
            if p != self.feed.phase:
                self.feed.set_phase(p)
            self.episodes += 1
            return next(self.feed), p

    def update(self, spec: TaskSpec, reward: float) -> None:
        with self.lock:
            self.feed.update(spec, reward)


class StreamToolEnv:
    """One rollout's environment for TRL's ``environment_factory`` contract.

    ``reset(**row)`` returns the task prompt and the tool protocol. If the row has
    a ``task_spec`` column, that task is used; otherwise the next task comes from
    the shared stream feed. ``check`` gives verifier feedback without the
    reference; ``submit`` scores and ends the episode; ``get_reward`` returns the
    submitted reward (0 if nothing was submitted).
    """

    def __init__(self, shared: _SharedFeed, max_checks: int = 8, time_limit: float = DEFAULT_TIME_LIMIT) -> None:
        self._shared = shared
        self._max_checks = max_checks
        self._time_limit = time_limit
        self._spec: Optional[TaskSpec] = None
        self._task = None
        self._reward = 0.0
        self._submitted = False
        self._checks = 0
        self._from_feed = False
        self._stream_phase: Optional[int] = None

    def reset(self, **kwargs: Any) -> str:
        spec_json = kwargs.get("task_spec")
        if spec_json:
            self._spec = TaskSpec.from_dict(json.loads(spec_json) if isinstance(spec_json, str) else spec_json)
            self._stream_phase = self._spec.phase
            self._from_feed = False
        else:
            self._spec, self._stream_phase = self._shared.next()
            self._from_feed = True
        self._task = self._spec.task()
        self._reward, self._submitted, self._checks = 0.0, False, 0
        protocol = (
            "Use the check tool to test a candidate answer (feasibility, violations and objective; "
            f"at most {self._max_checks} checks) and the submit tool once to submit your final answer. "
            "Pass the answer as a JSON object string."
        )
        return self._task.prompt + "\n\n" + protocol

    def check(self, answer: str) -> str:
        """Check a candidate answer without ending the episode.

        Args:
            answer: The candidate answer as a JSON object string, in the format the task asks for.

        Returns:
            Whether the answer is feasible, its rule violations and, if feasible, its objective value.
        """
        if self._task is None or self._submitted:
            return "No open task."
        if self._checks >= self._max_checks:
            return "Check limit reached; submit your answer."
        self._checks += 1
        from ..parsing import extract_answer

        fam = get_family(self._task.family)
        obj, err = extract_answer(answer, fam.answer_keys())
        if obj is None:
            return "Could not read an answer: " + (err or "unparseable")
        c = fam.check(self._task.instance, obj)
        lines = ["Feasible: " + ("yes" if c.feasible else "no")]
        lines += ["- " + v for v in c.violations]
        if c.feasible:
            lines.append(f"Objective: {c.objective}")
        return "\n".join(lines)

    def submit(self, answer: str) -> str:
        """Submit the final answer; it is scored against the exact optimum and the episode ends.

        Args:
            answer: The final answer as a JSON object string, in the format the task asks for.

        Returns:
            The verifier's feedback, including the reward.
        """
        if self._task is None or self._submitted:
            return "No open task."
        score = verify(self._task, answer, time_limit=self._time_limit)
        self._reward, self._submitted = float(score.reward), True
        if self._from_feed:
            self._shared.update(self._spec, self._reward)
        return format_score(score)

    def get_reward(self) -> float:
        return self._reward

    @property
    def phase(self) -> Optional[int]:
        """The stream phase this rollout belongs to (from the shared schedule)."""
        return self._stream_phase

    @property
    def task_spec(self) -> Optional[TaskSpec]:
        """The current task. With a replay sampler its ``phase`` may be an earlier phase."""
        return self._spec


def environment_factory(
    stream: str,
    stream_seed: int = 0,
    sampler: str = "sequential",
    episodes_per_phase: Union[int, Sequence[int]] = 1000,
    pool: Optional[int] = None,
    config: Optional[PrioritizedConfig] = None,
    max_checks: int = 8,
) -> Callable[[], StreamToolEnv]:
    """A zero-argument factory for ``GRPOTrainer(environment_factory=...)``.

    The phase advances every ``episodes_per_phase`` rollouts (counted across all
    instances). ``sampler="sequential"`` trains on the current phase only;
    ``"uniform"`` and ``"curriculum"`` replay earlier phases' domains too."""
    shared = _SharedFeed(stream, stream_seed, sampler, episodes_per_phase, pool, config)

    def factory() -> StreamToolEnv:
        return StreamToolEnv(shared, max_checks=max_checks)

    factory.shared = shared  # type: ignore[attr-defined]
    return factory


class PhaseDataset:
    """A reasoning-gym-style dataset of one stream phase.

    ``split="train"``: item ``i`` is ``stream.train_spec(phase, stream_seed, i)``.
    ``split="eval"``: the phase's sealed evaluation set (``size`` is ignored);
    reading it inside ``opsgym.streams.sealed()`` raises.
    """

    def __init__(self, stream: str, phase: int, split: str = "train", stream_seed: int = 0, size: int = 500,
                 pool: Optional[int] = None, time_limit: float = DEFAULT_TIME_LIMIT) -> None:
        self.stream = get_stream(stream)
        self.phase, self.split, self.stream_seed, self.pool = phase, split, stream_seed, pool
        self.time_limit = time_limit
        if split == "eval":
            self._specs: Optional[List[TaskSpec]] = self.stream.eval_specs(phase, EVAL_SIZE)
            self.size = len(self._specs)
        elif split == "train":
            self._specs, self.size = None, size
        else:
            raise ValueError("split must be 'train' or 'eval'")

    def __len__(self) -> int:
        return self.size

    def __iter__(self):
        for i in range(self.size):
            yield self[i]

    def spec(self, idx: int) -> TaskSpec:
        if not 0 <= idx < self.size:
            raise IndexError(idx)
        if self._specs is not None:
            return self._specs[idx]
        return self.stream.train_spec(self.phase, self.stream_seed, idx, pool=self.pool)

    def __getitem__(self, idx: int) -> Dict[str, Any]:
        spec = self.spec(idx)
        task = spec.task()
        ref = task.solve(self.time_limit)
        return {
            "question": task.prompt,
            "answer": json.dumps(ref.solution),
            "metadata": {"task_id": task.id, "task_spec": spec.to_dict(), "reference_objective": ref.objective,
                         "task": task.to_dict()},
        }

    def score_answer(self, answer: Optional[str], entry: Dict[str, Any]) -> float:
        from ..core import Task

        task = Task.from_dict(entry["metadata"]["task"])
        return float(verify(task, answer or "").reward)
