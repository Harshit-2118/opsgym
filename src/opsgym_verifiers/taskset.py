"""The verifiers taskset, task and configs for opsgym."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Iterator

import verifiers.v1 as vf

import opsgym
from opsgym import roles
from opsgym.core import DEFAULT_TIME_LIMIT

ROLES_PREFIX = "roles_"


class OpsGymTaskData(vf.TaskData):
    opsgym: Dict[str, Any]
    """The opsgym task (``opsgym.Task.to_dict()``), including its reference."""


class OpsGymTaskConfig(vf.TaskConfig):
    reward_mode: str = "linear"
    """opsgym reward mode: linear, binary or feasibility (docs/tasks.md#reward)."""


class OpsGymTask(vf.Task[OpsGymTaskData, vf.State, OpsGymTaskConfig]):
    @property
    def is_roles(self) -> bool:
        return self.data.opsgym.get("kind") == "roles"

    def opsgym_task(self) -> Any:
        if self.is_roles:
            return roles.RoleTask.from_dict(self.data.opsgym)
        return opsgym.Task.from_dict(self.data.opsgym)

    def _score(self, trace: vf.Trace) -> Dict[str, Any]:
        reply = trace.last_reply or ""
        key = hashlib.sha256(reply.encode()).hexdigest()
        cached = trace.info.get("opsgym")
        if isinstance(cached, dict) and cached.get("reply_sha256") == key:
            return cached
        if self.is_roles:  # the roles reward (docs/roles.md#reward); reward_mode does not apply
            score = roles.verify(self.opsgym_task(), reply).to_dict()
        else:
            score = opsgym.verify(self.opsgym_task(), reply, reward_mode=self.config.reward_mode).to_dict()
        score["reply_sha256"] = key
        trace.info["opsgym"] = score
        return score

    @vf.metric
    async def opsgym_metrics(self, trace: vf.Trace) -> Dict[str, float]:
        s = self._score(trace)
        if self.is_roles:
            out = {"parsed": float(s["parsed"]), "escalated": float(s["action"] == "escalate"),
                   "must_escalate": float(s["must_escalate"]),
                   "silent_break": float(s["outcome"] == "silent_break"),
                   "valid_repair": float(s["outcome"] == "valid_repair")}
            if s["minimal_change"] is not None:
                out["minimal_change"] = float(s["minimal_change"])
            return out
        out = {"feasible": float(s["feasible"]), "optimal": float(s["optimal"]), "parsed": float(s["parsed"])}
        if s["gap"] is not None:
            out["gap"] = float(s["gap"])
        return out

    @vf.reward
    async def opsgym_reward(self, trace: vf.Trace) -> float:
        return float(self._score(trace)["reward"])

    async def validate(self) -> bool:
        """Gold check: the stored reference answer must score reward 1."""
        task = self.opsgym_task()
        answer = "```json\n" + json.dumps(task.reference.solution) + "\n```"
        if self.is_roles:
            return roles.verify(task, answer).reward == 1.0
        return opsgym.verify(task, answer, reward_mode=self.config.reward_mode).reward == 1.0


class OpsGymTasksetConfig(vf.TasksetConfig):
    family: str = "jobshop"
    """An opsgym family, "all" for every family (interleaved by seed), or a roles family
    ("roles_jobshop", "roles_roster"; docs/roles.md). Roles tasks use the roles
    reward in [-1, 1]; their test split is sealed (set OPSGYM_ROLES_UNSEAL=1 only for
    a final evaluation)."""
    difficulty: str = "easy"
    """easy, medium or hard."""
    split: str = "test"
    """Seed range: test (0..9999), dev (10000..19999) or train (20000..)."""
    num_tasks: int = 100
    """Seeds per family."""
    offset: int = 0
    """Seeds skipped at the start of the split."""
    time_limit: float = DEFAULT_TIME_LIMIT
    """Wall-clock limit (s) for each reference solve."""
    task: OpsGymTaskConfig = OpsGymTaskConfig()


class OpsGymTaskset(vf.Taskset[OpsGymTask, OpsGymTasksetConfig]):
    def load(self) -> Iterator[OpsGymTask]:
        cfg = self.config
        families = list(opsgym.FAMILIES) if cfg.family == "all" else [cfg.family]
        for seed in opsgym.split_seeds(cfg.split, cfg.num_tasks, cfg.offset):
            for fam in families:
                task: Any
                if fam.startswith(ROLES_PREFIX):
                    task = roles.generate(fam[len(ROLES_PREFIX):], seed, cfg.difficulty)
                    task.solve(cfg.time_limit)
                else:
                    task = opsgym.generate(fam, seed, cfg.difficulty, solve=True, time_limit=cfg.time_limit)
                yield OpsGymTask(
                    OpsGymTaskData(
                        prompt=task.prompt,
                        id=task.id,
                        name=task.id,
                        opsgym=task.to_dict(),
                    ),
                    cfg.task,
                )
