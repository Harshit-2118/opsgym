"""Seed splits for the roles line, and the seal on its evaluation sets.

The roles line has its own split table (same ranges as the main families):

========  =========================  ==============================================
split     seeds                      use
========  =========================  ==============================================
test      0 .. 9_999                 **sealed**: final evaluation only
dev       10_000 .. 19_999           building, tuning and selecting (presets, rates,
                                     baselines, parsers)
train     20_000 .. 2**31 - 1        training
========  =========================  ==============================================

In addition, two generator settings are sealed for **every** seed: ``heldout`` (a
note phrasing and a history period that no development code was run on) and
``heldout_kinds`` (a held-out generator variant: commitment kinds that no public
setting draws and that the rule-based reader does not know). Any task whose
parameters can draw a held-out kind (custom ``params`` included) is sealed too.

Sealed tasks can only be generated inside :func:`unseal` (or with the environment
variable ``OPSGYM_ROLES_UNSEAL=1``, for external evaluation harnesses). Anything
else raises :class:`SealedSeedError`. ``tests/test_roles_seal.py`` checks that
the generator and the selection code never touch a sealed task, and that no file
other than the final benchmark calls :func:`unseal`.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Dict, Iterator, List, Tuple

SPLITS: Dict[str, Tuple[int, int]] = {
    "test": (0, 10_000),
    "dev": (10_000, 20_000),
    "train": (20_000, 2**31),
}
SEALED_SPLIT = "test"
#: Generator settings that are sealed for every seed.
SEALED_SETTINGS = ("heldout", "heldout_kinds")
UNSEAL_ENV = "OPSGYM_ROLES_UNSEAL"

_depth = 0
_watchers: List[List[Tuple[str, str, int]]] = []


class SealedSeedError(RuntimeError):
    """Raised when a sealed roles task is generated outside :func:`unseal`."""


def split_of(seed: int) -> str:
    for name, (lo, hi) in SPLITS.items():
        if lo <= seed < hi:
            return name
    raise ValueError(f"seed {seed} is outside every split")


def split_seeds(split: str, n: int, offset: int = 0) -> Iterator[int]:
    if split not in SPLITS:
        raise ValueError(f"unknown split {split!r}; choose one of {sorted(SPLITS)}")
    lo, hi = SPLITS[split]
    if n < 0 or offset < 0 or lo + offset + n > hi:
        raise ValueError(f"split {split!r} has only {hi - lo} seeds")
    return iter(range(lo + offset, lo + offset + n))


def is_sealed(seed: int, setting: str, heldout_variant: bool = False) -> bool:
    return heldout_variant or setting in SEALED_SETTINGS or split_of(seed) == SEALED_SPLIT


def is_unsealed() -> bool:
    return _depth > 0 or os.environ.get(UNSEAL_ENV) == "1"


@contextmanager
def unseal(purpose: str) -> Iterator[None]:
    """Allow sealed tasks to be generated inside this block. ``purpose`` is
    required so that every call site says why (it is not otherwise used)."""
    global _depth
    if not purpose:
        raise ValueError("unseal() needs a purpose")
    _depth += 1
    try:
        yield
    finally:
        _depth -= 1


@contextmanager
def watch() -> Iterator[List[Tuple[str, str, int]]]:
    """Record every sealed task that is requested inside this block (whether or
    not it is unsealed). Used by the seal tests as a tripwire."""
    seen: List[Tuple[str, str, int]] = []
    _watchers.append(seen)
    try:
        yield seen
    finally:
        _watchers.remove(seen)


def guard(family: str, setting: str, seed: int, heldout_variant: bool = False) -> None:
    """Called by the generator before any work on ``(family, setting, seed)``.
    ``heldout_variant``: the resolved parameters can draw a held-out commitment kind."""
    if not is_sealed(seed, setting, heldout_variant):
        return
    for w in _watchers:
        w.append((family, setting, seed))
    if not is_unsealed():
        raise SealedSeedError(
            f"roles task ({family}, {setting}, seed {seed}) is sealed: the test split (seeds 0..9999), the "
            f"heldout and heldout_kinds settings and the held-out commitment kinds are for final evaluation only. "
            f"Use dev seeds (10000..19999) of the public settings for development; "
            f"evaluation harnesses set {UNSEAL_ENV}=1 (see docs/roles.md#sealed-evaluation)."
        )
