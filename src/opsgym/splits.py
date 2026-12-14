"""Fixed train/dev/test splits by seed range.

A task is identified by (family, difficulty, seed); its split depends only on the
seed. The ranges are disjoint and fixed for every ``-v0`` family:

========  =========================
split     seeds
========  =========================
test      0 .. 9_999
dev       10_000 .. 19_999
train     20_000 .. 2**31 - 1
========  =========================

The baselines in docs/baselines.md use test seeds 0..29.
"""

from __future__ import annotations

from typing import Dict, Iterator, Tuple

SPLITS: Dict[str, Tuple[int, int]] = {
    "test": (0, 10_000),
    "dev": (10_000, 20_000),
    "train": (20_000, 2**31),
}


def split_of(seed: int) -> str:
    for name, (lo, hi) in SPLITS.items():
        if lo <= seed < hi:
            return name
    raise ValueError(f"seed {seed} is outside every split")


def split_seeds(split: str, n: int, offset: int = 0) -> Iterator[int]:
    """The first ``n`` seeds of ``split`` (after skipping ``offset``)."""
    if split not in SPLITS:
        raise ValueError(f"unknown split {split!r}; choose one of {sorted(SPLITS)}")
    lo, hi = SPLITS[split]
    if n < 0 or offset < 0 or lo + offset + n > hi:
        raise ValueError(f"split {split!r} has only {hi - lo} seeds")
    return iter(range(lo + offset, lo + offset + n))
