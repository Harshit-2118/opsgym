"""Retention metrics from a per-phase evaluation matrix.

``R[i][j]`` is the evaluation score on phase ``j`` after training through phase
``i`` (``0 <= i, j < T``). ``b[j]`` is the score on phase ``j`` before any
training. Scores are whatever the caller measures; in opsgym they are the mean
verifier reward on the phase's sealed evaluation set, in ``[0, 1]``.

With ``T`` phases (formulas in docs/streams.md#metrics):

* average accuracy (Lopez-Paz & Ranzato, 2017):
  ``ACC = (1/T) * sum_j R[T-1][j]``
* backward transfer (Lopez-Paz & Ranzato, 2017):
  ``BWT = 1/(T-1) * sum_{j<T-1} (R[T-1][j] - R[j][j])``
* forward transfer (Lopez-Paz & Ranzato, 2017):
  ``FWT = 1/(T-1) * sum_{j>=1} (R[j-1][j] - b[j])``
* forgetting (Chaudhry et al., 2018):
  ``F = 1/(T-1) * sum_{j<T-1} (max_{j<=l<T-1} R[l][j] - R[T-1][j])``
* area under the retention curve: phase ``j``'s retention curve is
  ``R[j][j], R[j+1][j], ..., R[T-1][j]``; its normalised area is the mean of
  those values, and ``AURC`` is the mean over phases:
  ``AURC = (1/T) * sum_j (1/(T-j)) * sum_{i>=j} R[i][j]``
* time-to-decay with tolerance ``delta``: for ``j < T-1``,
  ``d_j = min{i - j : i > j, R[i][j] < R[j][j] - delta}``. If phase ``j`` never
  decays within the stream, ``d_j`` is censored at ``T - j`` (one more than the
  number of later phases observed), so the mean is a lower bound when any phase
  is censored. ``decayed`` counts the uncensored phases.

Every function is exact arithmetic on the given floats; there is no smoothing.
"""

from __future__ import annotations

import math
import statistics
from dataclasses import asdict, dataclass
from typing import List, Optional, Sequence, Tuple

Matrix = Sequence[Sequence[float]]


def _square(R: Matrix) -> List[List[float]]:
    T = len(R)
    if T == 0:
        raise ValueError("R must have at least one phase")
    rows = [[float(x) for x in row] for row in R]
    if any(len(row) != T for row in rows):
        raise ValueError("R must be a square T x T matrix")
    if any(math.isnan(x) for row in rows for x in row):
        raise ValueError("R contains NaN")
    return rows


def average_accuracy(R: Matrix) -> float:
    R = _square(R)
    T = len(R)
    return sum(R[T - 1]) / T


def backward_transfer(R: Matrix) -> Optional[float]:
    R = _square(R)
    T = len(R)
    if T < 2:
        return None
    return sum(R[T - 1][j] - R[j][j] for j in range(T - 1)) / (T - 1)


def forward_transfer(R: Matrix, b: Sequence[float]) -> Optional[float]:
    R = _square(R)
    T = len(R)
    if len(b) != T:
        raise ValueError("b must have one entry per phase")
    if T < 2:
        return None
    return sum(R[j - 1][j] - float(b[j]) for j in range(1, T)) / (T - 1)


def forgetting(R: Matrix) -> Optional[float]:
    R = _square(R)
    T = len(R)
    if T < 2:
        return None
    return sum(max(R[k][j] for k in range(j, T - 1)) - R[T - 1][j] for j in range(T - 1)) / (T - 1)


def retention_curve(R: Matrix, j: int) -> List[float]:
    R = _square(R)
    return [R[i][j] for i in range(j, len(R))]


def area_under_retention(R: Matrix) -> float:
    R = _square(R)
    T = len(R)
    return sum(sum(R[i][j] for i in range(j, T)) / (T - j) for j in range(T)) / T


def time_to_decay(R: Matrix, delta: float = 0.05) -> Tuple[List[Optional[int]], float, int]:
    """Per-phase time-to-decay (``None`` if censored), the mean with censored
    phases counted as ``T - j``, and the number of phases that decayed.
    The last phase has no later phases and is excluded."""
    R = _square(R)
    T = len(R)
    if delta < 0:
        raise ValueError("delta must be >= 0")
    per: List[Optional[int]] = []
    values: List[int] = []
    for j in range(T - 1):
        d = next((i - j for i in range(j + 1, T) if R[i][j] < R[j][j] - delta), None)
        per.append(d)
        values.append(d if d is not None else T - j)
    mean = sum(values) / len(values) if values else float("nan")
    return per, mean, sum(d is not None for d in per)


@dataclass
class RetentionMetrics:
    T: int
    acc: float
    bwt: Optional[float]
    fwt: Optional[float]
    forgetting: Optional[float]
    aurc: float
    ttd: float
    ttd_decayed: int
    ttd_per_phase: List[Optional[int]]
    delta: float

    def to_dict(self) -> dict:
        return asdict(self)


def retention_metrics(R: Matrix, b: Optional[Sequence[float]] = None, delta: float = 0.05) -> RetentionMetrics:
    """All retention metrics for one evaluation matrix ``R`` (and initial scores ``b``)."""
    per, ttd, decayed = time_to_decay(R, delta)
    return RetentionMetrics(
        T=len(R),
        acc=average_accuracy(R),
        bwt=backward_transfer(R),
        fwt=forward_transfer(R, b) if b is not None else None,
        forgetting=forgetting(R),
        aurc=area_under_retention(R),
        ttd=ttd,
        ttd_decayed=decayed,
        ttd_per_phase=per,
        delta=delta,
    )


# Two-sided 95% Student t critical values (same table as benchmarks/benchmark.py).
_T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
        11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093,
        20: 2.086, 21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048,
        29: 2.045, 30: 2.042}


def mean_ci95(xs: Sequence[float]) -> Tuple[float, Optional[float]]:
    """Mean and the half-width of its two-sided 95% Student t interval."""
    xs = [float(x) for x in xs]
    if not xs:
        raise ValueError("no values")
    m = statistics.fmean(xs)
    if len(xs) < 2:
        return m, None
    df = len(xs) - 1
    # Beyond the table, interpolate in 1/df between df = 30 and the normal limit.
    t = _T95[df] if df in _T95 else 1.960 + (_T95[30] - 1.960) * 30 / df
    return m, t * statistics.stdev(xs) / math.sqrt(len(xs))
