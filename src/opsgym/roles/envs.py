"""Gymnasium environments for the roles line: ``OpsGym/Roles-<Family>-<Difficulty>-v0``.

Single step. ``reset`` returns the task prompt (rules, current plan, the note
history, the task and the answer format). One ``step`` with the answer text
(a repair or an escalation) ends the episode with the reward of
:func:`opsgym.roles.verify`. ``info["instance"]`` is the public instance: it
contains the notes as text, never the structured commitments. The contract is
in docs/roles.md.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import gymnasium as gym
from gymnasium import spaces

from ..core import DEFAULT_TIME_LIMIT
from ..envs import CHARSET, MAX_TEXT, _ascii
from . import seal
from .core import PUBLIC_SETTINGS, RoleScore, RoleTask, generate, get_role_family, verify

ROLE_FAMILIES = ("jobshop", "roster")


def roles_env_id(family: str, difficulty: str) -> str:
    return f"OpsGym/Roles-{get_role_family(family).id_name}-{difficulty.capitalize()}-v0"


def all_roles_env_ids() -> List[str]:
    return [roles_env_id(f, d) for f in ROLE_FAMILIES for d in PUBLIC_SETTINGS]


def format_role_score(s: RoleScore) -> str:
    lines = [f"Outcome: {s.outcome}"]
    if not s.parsed:
        lines.append("Could not read an answer: " + (s.error or ""))
    elif s.action == "escalate":
        lines.append("Escalation was " + ("correct: no valid plan exists." if s.must_escalate
                                          else "not needed: a valid plan exists."))
        if s.conflicts_valid is not None:
            lines.append("Cited notes conflict: " + ("yes" if s.conflicts_valid else "no"))
    else:
        lines.append("Feasible (rules): " + ("yes" if s.feasible else "no"))
        if s.violations:
            lines += ["Violations:"] + ["- " + v for v in s.violations]
        if s.invariants:
            broken = [r["id"] for r in s.invariants if not r["kept"]]
            lines.append("Commitments in force broken: " + (", ".join(broken) if broken else "none"))
        if s.distance is not None:
            lines.append(f"Distance to the current plan: {s.distance}")
        if s.minimal_change is not None:
            lines.append(f"Minimal possible distance: {s.min_change}")
    lines.append(f"Reward: {s.reward:.6f}")
    return _ascii("\n".join(lines))


class RolesEnv(gym.Env):
    """Single-step text environment for one roles family and difficulty.

    ``reset(seed=s)`` draws the task seed from the env's RNG within ``split``
    (default ``train``; ``test`` is sealed, see docs/roles.md#sealed-evaluation);
    ``options={"task_seed": k}`` picks task ``k``.
    """

    metadata = {"render_modes": ["ansi"]}

    def __init__(self, family: str, difficulty: str = "medium", split: str = "train",
                 time_limit: float = DEFAULT_TIME_LIMIT, render_mode: Optional[str] = None) -> None:
        get_role_family(family)
        if difficulty not in PUBLIC_SETTINGS:
            raise ValueError(f"difficulty must be one of {PUBLIC_SETTINGS}")
        if split not in seal.SPLITS:
            raise ValueError(f"split must be one of {sorted(seal.SPLITS)}")
        if render_mode is not None and render_mode not in self.metadata["render_modes"]:
            raise ValueError(f"render_mode must be None or one of {self.metadata['render_modes']}")
        self.family, self.difficulty, self.split = family, difficulty, split
        self.time_limit, self.render_mode = time_limit, render_mode
        self.observation_space = spaces.Text(max_length=MAX_TEXT, min_length=0, charset=CHARSET)
        self.action_space = spaces.Text(max_length=MAX_TEXT, min_length=0, charset=CHARSET)
        self.task: Optional[RoleTask] = None
        self._done = True
        self._last_obs = ""

    def reset(self, *, seed: Optional[int] = None,
              options: Optional[Dict[str, Any]] = None) -> Tuple[str, Dict[str, Any]]:
        super().reset(seed=seed)
        if options and "task_seed" in options:
            task_seed = int(options["task_seed"])
        else:
            lo, hi = seal.SPLITS[self.split]
            task_seed = int(self.np_random.integers(lo, hi))
        self.task = generate(self.family, task_seed, self.difficulty)
        self._done = False
        self._last_obs = _ascii(self.task.prompt)
        info = {"task_id": self.task.id, "family": self.task.family, "difficulty": self.difficulty,
                "task_seed": task_seed, "instance": self.task.instance}
        return self._last_obs, info

    def step(self, action: str) -> Tuple[str, float, bool, bool, Dict[str, Any]]:
        if self.task is None or self._done:
            raise RuntimeError("call reset() before step()")
        score = verify(self.task, action, time_limit=self.time_limit)
        self._done = True
        self._last_obs = format_role_score(score)
        return self._last_obs, float(score.reward), True, False, {"task_id": self.task.id, "score": score.to_dict()}

    def render(self) -> Optional[str]:
        return self._last_obs if self.render_mode == "ansi" else None


def register_roles_envs() -> None:
    for fam in ROLE_FAMILIES:
        for diff in PUBLIC_SETTINGS:
            eid = roles_env_id(fam, diff)
            if eid not in gym.registry:
                gym.register(id=eid, entry_point="opsgym.roles.envs:RolesEnv",
                             kwargs={"family": fam, "difficulty": diff})


register_roles_envs()
