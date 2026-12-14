"""The verifiers taskset, task and configs for opsgym."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Iterator

import verifiers.v1 as vf

import opsgym
from opsgym.core import DEFAULT_TIME_LIMIT


class OpsGymTaskData(vf.TaskData):
    opsgym: Dict[str, Any]
    """The opsgym task (``opsgym.Task.to_dict()``), including its reference."""


class OpsGymTaskConfig(vf.TaskConfig):
    reward_mode: str = "linear"
    """opsgym reward mode: linear, binary or feasibility (docs/tasks.md#reward)."""


class OpsGymTask(vf.Task[OpsGymTaskData, vf.State, OpsGymTaskConfig]):
    def opsgym_task(self) -> opsgym.Task:
        return opsgym.Task.from_dict(self.data.opsgym)

    def _score(self, trace: vf.Trace) -> Dict[str, Any]:
        reply = trace.last_reply or ""
        key = hashlib.sha256(reply.encode()).hexdigest()
        cached = trace.info.get("opsgym")
        if isinstance(cached, dict) and cached.get("reply_sha256") == key:
            return cached
        score = opsgym.verify(self.opsgym_task(), reply, reward_mode=self.config.reward_mode).to_dict()
        score["reply_sha256"] = key
        trace.info["opsgym"] = score
        return score

    @vf.metric
    async def opsgym_metrics(self, trace: vf.Trace) -> Dict[str, float]:
        s = self._score(trace)
        out = {"feasible": float(s["feasible"]), "optimal": float(s["optimal"]), "parsed": float(s["parsed"])}
        if s["gap"] is not None:
            out["gap"] = float(s["gap"])
        return out

    @vf.reward
    async def opsgym_reward(self, trace: vf.Trace) -> float:
        return float(self._score(trace)["reward"])

    async def validate(self) -> bool:
        """Gold check: the stored reference solution must score reward 1."""
        task = self.opsgym_task()
        answer = "```json\n" + json.dumps(task.reference.solution) + "\n```"
        return opsgym.verify(task, answer, reward_mode=self.config.reward_mode).reward == 1.0


class OpsGymTasksetConfig(vf.TasksetConfig):
    family: str = "jobshop"
    """An opsgym family, or "all" for every family (interleaved by seed)."""
    difficulty: str = "easy"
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
