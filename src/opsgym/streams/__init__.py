"""Continual-learning streams: drifting, seeded sequences of opsgym task phases
with sealed evaluation sets, retention metrics, a curriculum sampler, baselines
and trainer interfaces. See docs/streams.md.

    from opsgym.streams import get_stream, StreamFeed, retention_metrics
    stream = get_stream("ScaleDrift")
    spec = stream.train_spec(phase=0, stream_seed=0, n=0)   # a TaskSpec
    task = spec.task()                                      # an opsgym.Task

Importing this package registers ``OpsGym/Stream-<Name>-v0``.
"""

from .baselines import ARMS, HeuristicBandit, run_learner
from .catalog import STREAMS, get_stream, list_streams
from .metrics import (
    RetentionMetrics,
    area_under_retention,
    average_accuracy,
    backward_transfer,
    forgetting,
    forward_transfer,
    mean_ci95,
    retention_metrics,
    time_to_decay,
)
from .sampler import PrioritizedConfig, PrioritizedSampler, SequentialSampler, StreamFeed, UniformSampler
from .seal import SealedSeedError, eval_reads, sealed
from .spec import EVAL_SIZE, Component, Phase, Stream, TaskSpec
from .env import OpsGymStreamEnv, all_stream_env_ids, stream_env_id

__all__ = [
    "ARMS",
    "EVAL_SIZE",
    "STREAMS",
    "Component",
    "HeuristicBandit",
    "OpsGymStreamEnv",
    "Phase",
    "PrioritizedConfig",
    "PrioritizedSampler",
    "RetentionMetrics",
    "SealedSeedError",
    "SequentialSampler",
    "Stream",
    "StreamFeed",
    "TaskSpec",
    "UniformSampler",
    "all_stream_env_ids",
    "area_under_retention",
    "average_accuracy",
    "backward_transfer",
    "eval_reads",
    "forgetting",
    "forward_transfer",
    "get_stream",
    "list_streams",
    "mean_ci95",
    "retention_metrics",
    "run_learner",
    "sealed",
    "stream_env_id",
    "time_to_decay",
]
