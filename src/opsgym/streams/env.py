"""Gymnasium stream environments: ``OpsGym/Stream-<Name>-v0``.

Each episode is a single-step opsgym task (prompt -> answer -> verifier reward),
exactly as in ``OpsGym/<Family>-<Difficulty>-v0``. Across episodes the task
distribution follows the stream's phases on a fixed schedule:

* ``reset(seed=s)`` starts the stream over: stream seed ``s``, stream episode 0.
* ``reset()`` without a seed moves to the next stream episode (on the very first
  reset without a seed, the stream seed is drawn from the env's RNG).
* ``reset(options={"episode": k})`` jumps to stream episode ``k`` (to resume).
* Stream episode ``e`` belongs to phase ``p`` where ``p`` is the first phase with
  ``e < episodes_per_phase[0] + ... + episodes_per_phase[p]``; after the last
  phase's budget the stream stays in the last phase.
* The task of episode ``e`` is ``stream.train_spec(p, stream_seed, e - start_p)``:
  training seeds only. Evaluation sets are reached through the Python API
  (``Stream.eval_specs``), never through this environment.

``info`` carries ``phase``, ``phase_name``, ``n_phases``, ``stream_episode``,
``phase_episode``, ``stream_seed``, ``component`` and ``constraints`` besides the
usual task keys. The contract is in docs/streams.md#gymnasium.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import gymnasium as gym
from gymnasium import spaces

from ..api import REWARD_MODES, verify
from ..core import DEFAULT_TIME_LIMIT, Task
from ..envs import CHARSET, MAX_TEXT, _ascii, format_score
from .catalog import STREAMS, get_stream
from .spec import TaskSpec

#: Default number of episodes per phase.
DEFAULT_EPISODES_PER_PHASE = 1000


def stream_env_id(name: str) -> str:
    return f"OpsGym/Stream-{name}-v0"


class OpsGymStreamEnv(gym.Env):
    """Single-step text episodes whose task distribution drifts by phase."""

    metadata = {"render_modes": ["ansi"]}

    def __init__(
        self,
        stream: str,
        episodes_per_phase: Union[int, Sequence[int]] = DEFAULT_EPISODES_PER_PHASE,
        reward_mode: str = "linear",
        time_limit: float = DEFAULT_TIME_LIMIT,
        pool: Optional[int] = None,
        render_mode: Optional[str] = None,
    ) -> None:
        self.stream = get_stream(stream)
        T = self.stream.n_phases
        lengths = [int(episodes_per_phase)] * T if isinstance(episodes_per_phase, int) else [int(x) for x in episodes_per_phase]
        if len(lengths) != T or min(lengths) < 1:
            raise ValueError(f"episodes_per_phase must be a positive int or {T} positive ints")
        if reward_mode not in REWARD_MODES:
            raise ValueError(f"reward_mode must be one of {REWARD_MODES}")
        if render_mode is not None and render_mode not in self.metadata["render_modes"]:
            raise ValueError(f"render_mode must be None or one of {self.metadata['render_modes']}")
        self.episodes_per_phase: List[int] = lengths
        self.starts = [sum(lengths[:p]) for p in range(T)]
        self.reward_mode = reward_mode
        self.time_limit = time_limit
        self.pool = pool
        self.render_mode = render_mode
        self.observation_space = spaces.Text(max_length=MAX_TEXT, min_length=0, charset=CHARSET)
        self.action_space = spaces.Text(max_length=MAX_TEXT, min_length=0, charset=CHARSET)
        self.stream_seed: Optional[int] = None
        self.episode = -1
        self.task_spec: Optional[TaskSpec] = None
        self.task: Optional[Task] = None
        self._done = True
        self._last_obs = ""

    def phase_of(self, episode: int) -> int:
        """The phase of stream episode ``episode`` under this env's schedule."""
        for p in range(self.stream.n_phases - 1, -1, -1):
            if episode >= self.starts[p]:
                return p
        raise ValueError("episode must be >= 0")

    def reset(
        self, *, seed: Optional[int] = None, options: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, Dict[str, Any]]:
        super().reset(seed=seed)
        if seed is not None:
            self.stream_seed, self.episode = int(seed), 0
        elif self.stream_seed is None:
            self.stream_seed, self.episode = int(self.np_random.integers(0, 2**31)), 0
        else:
            self.episode += 1
        if options and "episode" in options:
            self.episode = int(options["episode"])
            if self.episode < 0:
                raise ValueError("options['episode'] must be >= 0")
        p = self.phase_of(self.episode)
        self.task_spec = self.stream.train_spec(p, self.stream_seed, self.episode - self.starts[p], pool=self.pool)
        self.task = self.task_spec.task()
        self._done = False
        self._last_obs = _ascii(self.task.prompt)
        return self._last_obs, self._info()

    def _info(self) -> Dict[str, Any]:
        assert self.task is not None and self.task_spec is not None
        ph = self.stream.phases[self.task_spec.phase]
        return {
            "task_id": self.task.id,
            "family": self.task.family,
            "difficulty": self.task.difficulty,
            "task_seed": self.task.seed,
            "instance": self.task.instance,
            "stream": self.stream.name,
            "stream_seed": self.stream_seed,
            "stream_episode": self.episode,
            "phase": self.task_spec.phase,
            "phase_name": ph.name,
            "n_phases": self.stream.n_phases,
            "phase_episode": self.episode - self.starts[self.task_spec.phase],
            "component": self.task_spec.component,
            "constraints": list(ph.component(self.task_spec.component).constraints),
            "task_spec": self.task_spec.to_dict(),
        }

    def step(self, action: str) -> Tuple[str, float, bool, bool, Dict[str, Any]]:
        if self.task is None or self._done:
            raise RuntimeError("call reset() before step()")
        score = verify(self.task, action, reward_mode=self.reward_mode, time_limit=self.time_limit)
        self._done = True
        self._last_obs = format_score(score)
        info = {"task_id": self.task.id, "phase": self.task_spec.phase, "score": score.to_dict()}
        return self._last_obs, float(score.reward), True, False, info

    def render(self) -> Optional[str]:
        if self.render_mode == "ansi":
            return self._last_obs
        return None


def register_stream_envs() -> None:
    for name in STREAMS:
        eid = stream_env_id(name)
        if eid not in gym.registry:
            gym.register(id=eid, entry_point="opsgym.streams.env:OpsGymStreamEnv", kwargs={"stream": name})


def all_stream_env_ids() -> List[str]:
    return [stream_env_id(n) for n in STREAMS]


register_stream_envs()
