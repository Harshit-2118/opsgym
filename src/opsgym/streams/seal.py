"""Sealing of evaluation seeds.

Every stream phase has a held-out evaluation set drawn from the ``test`` seed range
(0..9,999). Training generators only ever draw from the ``train`` range
(20,000 and up), so the two are disjoint by construction. This module adds a
run-time guard on top of that, so that a training loop or a sampler that reaches
for evaluation tasks fails loudly instead of silently leaking them:

    with opsgym.streams.sealed():
        ...  # training and selection code; any read of an evaluation set raises

Every read of an evaluation set (inside or outside :func:`sealed`) is counted, so
a test can also assert that a piece of code performed no reads at all.
"""

from __future__ import annotations

import threading
from contextlib import contextmanager
from typing import Iterator

from ..splits import SPLITS

_state = threading.local()
_reads = {"n": 0}

#: Seed range of training generators: the ``train`` split.
TRAIN_RANGE = SPLITS["train"]
#: Seed range of evaluation generators: the ``test`` split.
EVAL_RANGE = SPLITS["test"]


class SealedSeedError(RuntimeError):
    """Raised when code running under :func:`sealed` reads an evaluation set."""


def _depth() -> int:
    return getattr(_state, "depth", 0)


@contextmanager
def sealed() -> Iterator[None]:
    """Run the enclosed block with evaluation sets sealed (re-entrant, per thread)."""
    _state.depth = _depth() + 1
    try:
        yield
    finally:
        _state.depth = _depth() - 1


def is_sealed() -> bool:
    return _depth() > 0


def record_eval_read(what: str) -> None:
    """Called by every function that returns evaluation tasks or seeds."""
    if is_sealed():
        raise SealedSeedError(
            f"{what}: evaluation seeds are sealed here; training and selection code must use train generators only"
        )
    _reads["n"] += 1


def eval_reads() -> int:
    """How many evaluation-set reads have happened in this process."""
    return _reads["n"]


def check_train_seed(seed: int) -> None:
    lo, hi = TRAIN_RANGE
    if not lo <= seed < hi:
        raise SealedSeedError(f"training task seed {seed} is outside the train range [{lo}, {hi})")
