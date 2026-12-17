"""Retention metrics on hand-computed matrices (docs/streams.md#metrics)."""

import math

import pytest

from opsgym.streams import (
    area_under_retention,
    average_accuracy,
    backward_transfer,
    forgetting,
    forward_transfer,
    mean_ci95,
    retention_metrics,
    time_to_decay,
)

# R[i][j]: score on phase j after training through phase i.
R = [
    [0.8, 0.1, 0.2],
    [0.6, 0.9, 0.3],
    [0.5, 0.7, 0.95],
]
B = [0.1, 0.2, 0.1]


def test_average_accuracy():
    # (0.5 + 0.7 + 0.95) / 3
    assert average_accuracy(R) == pytest.approx(2.15 / 3)


def test_backward_transfer():
    # ((0.5 - 0.8) + (0.7 - 0.9)) / 2
    assert backward_transfer(R) == pytest.approx(-0.25)


def test_forward_transfer():
    # ((R[0][1] - b[1]) + (R[1][2] - b[2])) / 2 = ((0.1 - 0.2) + (0.3 - 0.1)) / 2
    assert forward_transfer(R, B) == pytest.approx(0.05)


def test_forgetting():
    # phase 0: max(0.8, 0.6) - 0.5 = 0.3; phase 1: 0.9 - 0.7 = 0.2
    assert forgetting(R) == pytest.approx(0.25)


def test_area_under_retention():
    # phase 0: (0.8 + 0.6 + 0.5) / 3; phase 1: (0.9 + 0.7) / 2; phase 2: 0.95
    expected = (1.9 / 3 + 0.8 + 0.95) / 3
    assert area_under_retention(R) == pytest.approx(expected)


def test_time_to_decay_default_delta():
    # delta 0.05: phase 0 drops below 0.75 at i=1; phase 1 drops below 0.85 at i=2.
    per, mean, decayed = time_to_decay(R, 0.05)
    assert per == [1, 1] and mean == 1.0 and decayed == 2


def test_time_to_decay_censoring():
    # delta 0.25: phase 0 drops below 0.55 only at i=2 (d=2); phase 1 never drops below 0.65,
    # so it is censored at T - j = 2.
    per, mean, decayed = time_to_decay(R, 0.25)
    assert per == [2, None] and mean == 2.0 and decayed == 1


def test_flat_matrix_has_zero_transfer():
    """A policy with no state gives identical rows: BWT, FWT and forgetting are exactly 0."""
    row = [0.5, 0.7, 0.9]
    flat = [row, row, row]
    m = retention_metrics(flat, b=row)
    assert m.bwt == 0.0 and m.fwt == 0.0 and m.forgetting == 0.0
    assert m.acc == pytest.approx(0.7) and m.aurc == pytest.approx(0.7)
    assert m.ttd_per_phase == [None, None] and m.ttd == 2.5 and m.ttd_decayed == 0  # censored at 3 and 2


def test_single_phase():
    m = retention_metrics([[0.4]], b=[0.1])
    assert m.acc == 0.4 and m.aurc == 0.4
    assert m.bwt is None and m.fwt is None and m.forgetting is None
    assert m.ttd_per_phase == [] and math.isnan(m.ttd)


def test_bundle_matches_functions():
    m = retention_metrics(R, B)
    assert m.T == 3
    assert (m.acc, m.bwt, m.fwt, m.forgetting, m.aurc) == (
        average_accuracy(R), backward_transfer(R), forward_transfer(R, B), forgetting(R), area_under_retention(R))
    assert m.to_dict()["ttd_per_phase"] == [1, 1]


@pytest.mark.parametrize("bad", [[], [[0.1, 0.2]], [[0.1, 0.2], [0.3]], [[float("nan")]]])
def test_rejects_malformed_matrices(bad):
    with pytest.raises(ValueError):
        average_accuracy(bad)


def test_rejects_wrong_b_length():
    with pytest.raises(ValueError):
        forward_transfer(R, [0.1, 0.2])


def test_mean_ci95():
    # mean 2, sample sd 1, t(2) = 4.303: half-width 4.303 / sqrt(3)
    m, hw = mean_ci95([1, 2, 3])
    assert m == 2.0 and hw == pytest.approx(4.303 / math.sqrt(3))
    assert mean_ci95([0.5]) == (0.5, None)
    assert mean_ci95([0.2] * 30) == (pytest.approx(0.2), 0.0)
